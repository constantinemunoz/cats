"""Render a vertical 1080x1920@30 edit from an EDL json.

EDL shots are laid out back to back on the timeline. Each shot:
  src        clip name (CON_xxxx or DJI_xxxx)
  in         source time (s) that maps to the shot's first timeline frame
  dur        timeline duration (s)
  speed      constant speed (0.5 = 50% slow-mo, 1 = real time)   [default 1]
  ramp       optional [[u, speed], ...] u = 0..1 over the shot, overrides speed
  zoom, cx, cy            crop zoom (1 = full frame) and crop center (0..1, upright frame)
  zoom2, cx2, cy2         optional end values (linear push / drift over the shot)
  trans      transition INTO this shot: {"type": "cut"|"whip"|"flash"|"zoomwhip", "dir": "left|right|up|down", "frames": 8}
  punch      list of timeline times (s, absolute) where a zoom punch + shake hits
  flash      list of timeline times (s, absolute) for a white flash
"""
import json, math, os, subprocess, sys
import numpy as np
import cv2
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402

W, H, FPS = 1080, 1920, 30
ROOT = paths.FOOTAGE
SRC_FPS = 60000 / 1001


def src_path(name):
    if name.startswith("CON_"):
        return os.path.join(ROOT, "nikon", name + ".MOV")
    import glob
    num = name.split("_")[1]
    return glob.glob(os.path.join(ROOT, "dji", f"DJI_*_{num}_D_CON.MP4"))[0]


def src_geom(name):
    # upright frame size + max zoom (so we never upscale more than allowed)
    if name.startswith("CON_"):
        return 2160, 3840, 2.0
    return 1728, 3072, 1.6


class Reader:
    def __init__(self, name, t0):
        self.name = name
        self.w, self.h, _ = src_geom(name)
        self.start_idx = max(0, int(math.floor(t0 * SRC_FPS)) - 1)
        ss = self.start_idx / SRC_FPS
        vf = "transpose=2," if name.startswith("CON_") else ""
        vf += "format=rgb24"
        cmd = ["ffmpeg", "-v", "error", "-threads", "16", "-ss", f"{ss:.4f}", "-i", src_path(name),
               "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10 ** 8)
        self.cur_idx = self.start_idx - 1
        self.frame = None
        self.nbytes = self.w * self.h * 3

    def get(self, t):
        idx = max(self.start_idx, int(round(t * SRC_FPS)))
        while self.cur_idx < idx:
            buf = self.p.stdout.read(self.nbytes)
            if len(buf) < self.nbytes:
                break  # end of clip: hold last frame
            self.frame = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3)
            self.cur_idx += 1
        return self.frame

    def close(self):
        try:
            self.p.stdout.close()
            self.p.kill()
        except Exception:
            pass


def ease_whip(u):
    # very fast in the middle, smooth at the ends
    lo = 1 / (1 + math.exp(6))
    return (1 / (1 + math.exp(-12 * (u - 0.5))) - lo) / (1 - 2 * lo)


class Shot:
    def __init__(self, d, T0):
        self.d = d
        self.T0 = T0
        self.dur = d["dur"]
        self.name = d["src"]
        self.sw, self.sh, self.zmax = src_geom(self.name)
        self.reader = None

    # source time for timeline-relative time tr (may be negative / beyond dur for handles)
    def src_time(self, tr):
        d = self.d
        if "ramp" not in d:
            return d["in"] + tr * d.get("speed", 1.0)
        pts = d["ramp"]
        def spd(u):
            if u <= pts[0][0]:
                return pts[0][1]
            for (u0, s0), (u1, s1) in zip(pts, pts[1:]):
                if u <= u1:
                    return s0 + (s1 - s0) * (u - u0) / (u1 - u0)
            return pts[-1][1]
        if tr <= 0:
            return d["in"] + tr * spd(0)
        # integrate speed numerically
        n = max(8, int(tr * 240))
        acc = 0.0
        for i in range(n):
            u = ((i + 0.5) / n * tr) / self.dur
            acc += spd(min(u, 1.0)) * tr / n
        return d["in"] + acc

    def crop_params(self, tr):
        # fixed framing per shot (no synthetic push-ins)
        d = self.d
        return d.get("zoom", 1.0), d.get("cx", 0.5), d.get("cy", 0.5)

    def frame(self, t_abs):
        tr = t_abs - self.T0
        if self.reader is None:
            first = min(self.src_time(-0.4), self.src_time(0))
            self.reader = Reader(self.name, max(0, first))
        img = self.reader.get(self.src_time(tr))
        z, cx, cy = self.crop_params(tr)
        z = max(min(z, self.zmax), 1.0)
        cw, ch = self.sw / z, self.sw / z * H / W
        if ch > self.sh:
            ch = self.sh
            cw = ch * W / H
        x0 = cx * self.sw - cw / 2
        y0 = cy * self.sh - ch / 2
        x0 = min(max(x0, 0), self.sw - cw)
        y0 = min(max(y0, 0), self.sh - ch)
        # sub-pixel accurate crop+scale via affine warp
        sx = W / cw
        M = np.array([[sx, 0, -x0 * sx], [0, sx, -y0 * sx]], np.float32)
        interp = cv2.INTER_AREA if sx < 0.999 else cv2.INTER_CUBIC
        if sx < 0.999:
            ix0, iy0 = int(x0), int(y0)
            ix1, iy1 = min(self.sw, int(math.ceil(x0 + cw)) + 1), min(self.sh, int(math.ceil(y0 + ch)) + 1)
            sub = img[iy0:iy1, ix0:ix1]
            # resize sub-region then fine shift
            out = cv2.resize(sub, (int(round((ix1 - ix0) * sx)), int(round((iy1 - iy0) * sx))), interpolation=cv2.INTER_AREA)
            ox, oy = (x0 - ix0) * sx, (y0 - iy0) * sx
            M2 = np.array([[1, 0, -ox], [0, 1, -oy]], np.float32)
            return cv2.warpAffine(out, M2, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)

    def close(self):
        if self.reader:
            self.reader.close()
            self.reader = None


def box_blur_axis(img, L, axis):
    L = int(round(L))
    if L < 2:
        return img
    k = np.ones(L, np.float32) / L
    if axis == 1:
        return cv2.filter2D(img, -1, k.reshape(1, -1), borderType=cv2.BORDER_REPLICATE)
    return cv2.filter2D(img, -1, k.reshape(-1, 1), borderType=cv2.BORDER_REPLICATE)


def whip(fa, fb, u, direction, vel):
    """Horizontal whip pan only. u in [0,1] progress, vel = pixels/frame at this point -> blur length.
    direction "left": picture slides left (camera whips RIGHT); "right": picture slides right (camera whips LEFT)."""
    p = ease_whip(u)
    canvas = np.concatenate([fa, fb], axis=1) if direction == "left" else np.concatenate([fb, fa], axis=1)
    off = p * W if direction == "left" else (1 - p) * W
    blur = min(vel * 1.6, W * 0.9)
    c = box_blur_axis(canvas.astype(np.float32), blur, 1)
    x = int(round(off))
    return np.clip(c[:, x:x + W], 0, 255).astype(np.uint8)


def main(edl_path, out_path, preview=False):
    edl = json.load(open(edl_path))
    shots = []
    T = 0.0
    for d in edl["shots"]:
        shots.append(Shot(d, T))
        T += d["dur"]
    total = edl.get("total", T)
    nfr = int(round(total * FPS))

    a = edl["audio"]
    grade = edl.get("grade", "curves=master='0/0 0.12/0.07 0.5/0.49 0.88/0.92 1/0.97',"
                             "colorbalance=rs=-0.04:gs=0.0:bs=0.05:rh=-0.03:gh=0.01:bh=0.02,"
                             "eq=saturation=1.2:contrast=1.04,vignette=angle=0.5,noise=alls=5:allf=t")
    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-ss", f"{a['start']:.3f}", "-t", f"{total:.3f}", "-i", paths.resolve(a["file"]),
           "-filter_complex", f"[0:v]{grade},format=yuv420p[v];[1:a]afade=t=in:d=0.02,afade=t=out:st={total - a.get('fade_out', 0.12):.3f}:d={a.get('fade_out', 0.12)}[a]",
           "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "veryfast" if preview else "slow", "-crf", "20" if preview else "14",
           "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", out_path]
    encp = subprocess.Popen(enc, stdin=subprocess.PIPE)

    for f in range(nfr):
        t = f / FPS
        # which shot
        i = 0
        while i + 1 < len(shots) and shots[i + 1].T0 <= t + 1e-9:
            i += 1
        cur = shots[i]
        # transitions: hard cuts, or a horizontal whip centred on the cut
        frame = None
        for j in (i, i + 1):
            if j <= 0 or j >= len(shots):
                continue
            tr = shots[j].d.get("trans", {"type": "cut"})
            if tr["type"] != "whip":
                continue
            assert tr["dir"] in ("left", "right"), "whips are horizontal only"
            n = tr.get("frames", 6)
            Tb = shots[j].T0
            k0 = int(round(Tb * FPS)) - n // 2
            k = f - k0
            if 0 <= k < n:
                u = (k + 0.5) / n
                fa = shots[j - 1].frame(t)
                fb = shots[j].frame(t)
                du = 1.0 / n
                vel = abs(ease_whip(min(u + du / 2, 1)) - ease_whip(max(u - du / 2, 0))) * W
                frame = whip(fa, fb, u, tr["dir"], vel)
                break
        if frame is None:
            frame = cur.frame(t)
        encp.stdin.write(frame.tobytes())
        # close readers no longer needed
        for s in shots[:max(0, i - 1)]:
            s.close()
        if f % 30 == 0:
            print(f"frame {f}/{nfr}", flush=True)
    for s in shots:
        s.close()
    encp.stdin.close()
    encp.wait()
    print("wrote", out_path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], preview=len(sys.argv) > 3 and sys.argv[3] == "preview")
