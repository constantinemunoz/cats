"""render3.py edl.json out.mp4 [preview]
Vertical 1080x1920 @ 30 fps render from an EDL (shots laid back to back).

Shot keys: src, in (source s), dur (timeline s), speed, zoom, cx, cy,
  stab   "all" | "bg"  lock the shot off (cancel the camera's own motion; "bg" tracks the background only)
  ice    true -> white balance + exposure measured on the ice; wb_auto (0..1) -> soft white balance (intro)
  trans  transition INTO the shot: {"type": "whip", "dir": "left"|"right", "frames": n}  horizontal whip pan
                                   {"type": "lightwarp", "pre": n, "post": n, "center": [x, y]}  the drop
EDL keys: audio {file, start, fade_out}, total, fade_out_video
"""
import json, math, os, subprocess, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402

W, H, FPS = 1080, 1920, 30
ROOT = paths.FOOTAGE
SRC_FPS = 60000 / 1001
DEFAULT_ICE = np.array([0.96, 0.955, 0.925], np.float32)


def src_path(name):
    if name.startswith("CON_"):
        return os.path.join(ROOT, "nikon", name + ".MOV")
    import glob
    return glob.glob(os.path.join(ROOT, "dji", f"DJI_*_{name.split('_')[1]}_D_CON.MP4"))[0]


def src_geom(name):
    return (2160, 3840, 2.0) if name.startswith("CON_") else (1728, 3072, 1.6)


class Reader:
    def __init__(self, name, t0):
        self.w, self.h, _ = src_geom(name)
        self.start_idx = max(0, int(math.floor(t0 * SRC_FPS)) - 1)
        vf = ("transpose=2," if name.startswith("CON_") else "") + "format=rgb24"
        cmd = ["ffmpeg", "-v", "error", "-threads", "16", "-ss", f"{self.start_idx / SRC_FPS:.4f}", "-i", src_path(name),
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
                break
            self.frame = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3)
            self.cur_idx += 1
        return self.frame

    def close(self):
        try:
            self.p.stdout.close(); self.p.kill()
        except Exception:
            pass


def cam_motion(prev, cur, mode):
    """Displacement (px) of the scene from prev to cur: tracked corners + RANSAC, phase correlation fallback."""
    mask = None
    if mode == "bg":
        h, w = prev.shape
        mask = np.full(prev.shape, 255, np.uint8)
        mask[int(h * .15):int(h * .95), int(w * .22):int(w * .78)] = 0
    pts = cv2.goodFeaturesToTrack(prev, 500, 0.01, 7, mask=mask)
    if pts is not None and len(pts) >= 25:
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, cur, pts, None, winSize=(21, 21), maxLevel=3)
        ok = st.ravel() == 1
        a, b = pts[ok].reshape(-1, 2), nxt[ok].reshape(-1, 2)
        if len(a) >= 20:
            _, inl = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1.5)
            if inl is not None and inl.sum() >= 15:
                return np.median((b - a)[inl.ravel() == 1], axis=0)
    win = cv2.createHanningWindow((prev.shape[1], prev.shape[0]), cv2.CV_32F)
    (sx, sy), _ = cv2.phaseCorrelate(prev.astype(np.float32), cur.astype(np.float32), win)
    return np.array([sx, sy])


class Shot:
    def __init__(self, d, T0):
        self.d, self.T0, self.dur, self.name = d, T0, d["dur"], d["src"]
        self.f0 = int(round(T0 * FPS))
        self.f1 = int(round((T0 + d["dur"]) * FPS))
        self.sw, self.sh, self.zmax = src_geom(self.name)
        z = max(min(d.get("zoom", 1.0), self.zmax), 1.0)
        cw = self.sw / z; ch = cw * H / W
        if ch > self.sh:
            ch = self.sh; cw = ch * W / H
        self.cw, self.ch = cw, ch
        self.x0 = d.get("cx", 0.5) * self.sw - cw / 2
        self.y0 = d.get("cy", 0.5) * self.sh - ch / 2
        self.reader = None
        self.path = None
        self.gains = None
        self.gains_done = False

    def src_time(self, tr):
        return self.d["in"] + tr * self.d.get("speed", 1.0)

    def prepare_stab(self):
        mode = self.d["stab"]
        r = Reader(self.name, max(0, self.src_time(-0.3)))
        sc = 4
        prev, D, path = None, np.zeros(2), {}
        for f in range(self.f0 - 3, self.f1 + 4):
            img = r.get(self.src_time(f / FPS - self.T0))
            g = cv2.cvtColor(cv2.resize(img, (self.sw // sc, self.sh // sc), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
            if prev is not None:
                D = D + cam_motion(prev, g, mode) * sc
            path[f] = D.copy()
            prev = g
        r.close()
        ref = path[self.f0].copy()
        xs = np.array([path[f][0] - ref[0] for f in range(self.f0, self.f1)])
        ys = np.array([path[f][1] - ref[1] for f in range(self.f0, self.f1)])
        # slide the whole locked trajectory so it stays inside the source frame
        offx = -min(0, self.x0 + xs.min()); offx += min(0, (self.sw - self.cw) - (self.x0 + xs.max() + offx))
        offy = -min(0, self.y0 + ys.min()); offy += min(0, (self.sh - self.ch) - (self.y0 + ys.max() + offy))
        self.path = {f: (path[f][0] - ref[0] + offx, path[f][1] - ref[1] + offy) for f in path}
        print(f"  stab {self.name}@{self.d['in']:.2f} drift x {xs.min():+.0f}..{xs.max():+.0f} y {ys.min():+.0f}..{ys.max():+.0f} px", flush=True)

    def frame(self, f):
        if self.d.get("stab") and self.path is None:
            self.prepare_stab()
        if self.reader is None:
            self.reader = Reader(self.name, max(0, self.src_time(-0.4)))
        img = self.reader.get(self.src_time(f / FPS - self.T0))
        x0, y0, cw, ch = self.x0, self.y0, self.cw, self.ch
        if self.path is not None:
            p = self.path.get(f) or self.path[min(max(f, min(self.path)), max(self.path))]
            x0 += p[0]; y0 += p[1]
        x0 = min(max(x0, 0), self.sw - cw); y0 = min(max(y0, 0), self.sh - ch)
        sx = W / cw
        if sx < 0.999:
            ix0, iy0 = int(x0), int(y0)
            ix1, iy1 = min(self.sw, int(math.ceil(x0 + cw)) + 1), min(self.sh, int(math.ceil(y0 + ch)) + 1)
            out = cv2.resize(img[iy0:iy1, ix0:ix1], (int(round((ix1 - ix0) * sx)), int(round((iy1 - iy0) * sx))), interpolation=cv2.INTER_AREA)
            M = np.array([[1, 0, -(x0 - ix0) * sx], [0, 1, -(y0 - iy0) * sx]], np.float32)
            out = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        else:
            M = np.array([[sx, 0, -x0 * sx], [0, sx, -y0 * sx]], np.float32)
            out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        if not self.gains_done:
            if self.d.get("ice"):
                g = grade.auto_gains(out)
                self.gains = DEFAULT_ICE if g is None else g
            elif self.d.get("wb_auto"):
                self.gains = grade.soft_wb(out, self.d["wb_auto"])
            self.gains_done = True
        return grade.apply(out, self.gains, exposure=self.d.get("exposure", 1.0), wb=self.d.get("wb"))

    def close(self):
        if self.reader:
            self.reader.close(); self.reader = None


def ease_whip(u):
    lo = 1 / (1 + math.exp(6))
    return (1 / (1 + math.exp(-12 * (u - 0.5))) - lo) / (1 - 2 * lo)


def whip(fa, fb, u, direction, vel):
    """Horizontal whip pan. "left": picture slides left (camera whips right); "right": the opposite."""
    p = ease_whip(u)
    canvas = np.concatenate([fa, fb], axis=1) if direction == "left" else np.concatenate([fb, fa], axis=1)
    off = p * W if direction == "left" else (1 - p) * W
    L = int(round(min(vel * 1.6, W * 0.9)))
    c = canvas.astype(np.float32)
    if L >= 2:
        c = cv2.filter2D(c, -1, (np.ones(L, np.float32) / L).reshape(1, -1), borderType=cv2.BORDER_REPLICATE)
    x = int(round(off))
    return np.clip(c[:, x:x + W], 0, 255).astype(np.uint8)


def zoom_blur(img, s0, s1, center, n=14):
    """Average of n copies scaled s0..s1 about center = the smear of a fast move along the lens axis."""
    cx, cy = center
    acc = np.zeros(img.shape, np.float32)
    for i in range(n):
        s = s0 + (s1 - s0) * (i + 0.5) / n
        M = np.array([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]], np.float32)
        acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return acc / n


def lightwarp_pre(img, k, n, center, smax=10.0):
    s = lambda u: math.exp(u ** 2.0 * math.log(smax))
    u0, u1 = k / n, (k + 1) / n
    out = zoom_blur(img, s(u0), s(u1), center)
    w = min(max((u1 - 0.3) / 0.7, 0), 1) ** 1.6
    return np.clip(out * (1 - w) + 255 * w, 0, 255).astype(np.uint8)


def lightwarp_post(img, k, n, center):
    s = lambda v: 1 + 0.45 * (1 - v) ** 2
    v0, v1 = k / n, (k + 1) / n
    out = zoom_blur(img, s(v0), s(v1), center, n=10)
    w = 0.8 * (1 - v0) ** 2.4
    return np.clip(out * (1 - w) + 255 * w, 0, 255).astype(np.uint8)


def main(edl_path, out_path, preview=False):
    edl = json.load(open(edl_path))
    shots, T = [], 0.0
    for d in edl["shots"]:
        shots.append(Shot(d, T)); T += d["dur"]
    total = edl.get("total", T)
    nfr = int(round(total * FPS))
    fade_v = int(round(edl.get("fade_out_video", 0) * FPS))
    a = edl["audio"]
    fo = a.get("fade_out", 0.1)
    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-ss", f"{a['start']:.3f}", "-t", f"{total:.3f}", "-i", paths.resolve(a["file"]),
           "-filter_complex", f"[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];"
                              f"[1:a]afade=t=in:d=0.02,afade=t=out:st={total - fo:.3f}:d={fo}[a]",
           "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "veryfast" if preview else "slow", "-crf", "19" if preview else "14",
           "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", out_path]
    encp = subprocess.Popen(enc, stdin=subprocess.PIPE)

    i = 0
    for f in range(nfr):
        while i + 1 < len(shots) and shots[i + 1].f0 <= f:
            i += 1
        frame = None
        for j in (i, i + 1):
            if j <= 0 or j >= len(shots):
                continue
            tr = shots[j].d.get("trans")
            if not tr:
                continue
            fb_ = shots[j].f0
            if tr["type"] == "whip":
                n = tr.get("frames", 4)
                k = f - (fb_ - n // 2)
                if 0 <= k < n:
                    u = (k + 0.5) / n
                    du = 1.0 / n
                    vel = abs(ease_whip(min(u + du / 2, 1)) - ease_whip(max(u - du / 2, 0))) * W
                    frame = whip(shots[j - 1].frame(f), shots[j].frame(f), u, tr["dir"], vel)
                    break
            elif tr["type"] == "lightwarp":
                pre, post = tr.get("pre", 11), tr.get("post", 5)
                if fb_ - pre <= f < fb_:
                    c = tr.get("center", [0.5, 0.42])
                    frame = lightwarp_pre(shots[j - 1].frame(f), f - (fb_ - pre), pre, (c[0] * W, c[1] * H))
                    break
                if fb_ <= f < fb_ + post:
                    c = tr.get("center_in", [0.5, 0.45])
                    frame = lightwarp_post(shots[j].frame(f), f - fb_, post, (c[0] * W, c[1] * H))
                    break
        if frame is None:
            frame = shots[i].frame(f)
        if fade_v and f >= nfr - fade_v:
            g = ((nfr - 1 - f) / fade_v) ** 1.5
            frame = (frame.astype(np.float32) * g).astype(np.uint8)
        encp.stdin.write(frame.tobytes())
        for s in shots[:max(0, i - 1)]:
            s.close()
        if f % 60 == 0:
            print(f"frame {f}/{nfr}", flush=True)
    for s in shots:
        s.close()
    encp.stdin.close(); encp.wait()
    print("wrote", out_path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], preview=len(sys.argv) > 3 and sys.argv[3] == "preview")
