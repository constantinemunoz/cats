"""render5.py edl.json out.mp4 [preview]
v5 renderer. Vertical 1080x1920 @ 30 fps, everything on the frame grid (each shot has integer f0/f1).
Shot: src, in (source s at f0), speed | ramp [[frame_offset, speed], ...], blend, zoom, cx, cy, f0, f1, g (per-shot colour match),
      trans (INTO this shot): {"type":"whip","dir":"left|right","frames":4,"lead":3}
                              {"type":"whipthru","dir":..,"frames":11,"lead":9,"via":[shot,...]}
A whip occupies frames [f0-lead, f0-lead+frames): it is nearly finished ON the cut frame, so the new shot lands on the beat.
dir "left" = picture slides left = the camera whips right.
A ramped shot with "blend" averages the source frames each output frame covers while it runs faster than real time
(a 60 % shutter), so the speed-up smears like a real fast camera move instead of stuttering.
No stabilisation, no zoom effects, no flashes. Audio is a ready-made WAV of exactly the right length.
"""
import json, math, os, subprocess, sys
import numpy as np
import cv2
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade5 as G
from src5 import src_path, src_fps, src_geom, ramp_time
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402

W, H, FPS = 1080, 1920, 30
SHUTTER = 0.6
POOL = ThreadPoolExecutor(8)
STRIPS = [(i * H // 8, (i + 1) * H // 8) for i in range(8)]


def grade(img, p):
    """grade5.apply, in strips on threads (numpy releases the GIL), sharpening on the whole frame."""
    out = np.empty((H, W, 3), np.float32)

    def work(ab):
        a, b = ab
        out[a:b] = G.look(G.normalize(img[a:b].astype(np.float32) / 255, p), sharpen=0)
    list(POOL.map(work, STRIPS))
    out += G.SHARP * (out - cv2.GaussianBlur(out, (0, 0), 1.2))
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


class Reader:
    def __init__(self, name, t0):
        self.w, self.h, _ = src_geom(name)
        self.fps = src_fps(name)
        self.start_idx = max(0, int(math.floor(t0 * self.fps)) - 1)
        vf = ("transpose=2," if name.startswith("CON_") else "") + "format=rgb24"
        cmd = ["ffmpeg", "-v", "error", "-threads", "16", "-ss", f"{self.start_idx / self.fps:.4f}", "-i", src_path(name),
               "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10 ** 8)
        self.cur_idx = self.start_idx - 1
        self.frame = None
        self.nbytes = self.w * self.h * 3

    def get_idx(self, idx):
        while self.cur_idx < idx:
            buf = self.p.stdout.read(self.nbytes)
            if len(buf) < self.nbytes:
                break
            self.frame = np.frombuffer(buf, np.uint8).reshape(self.h, self.w, 3)
            self.cur_idx += 1
        return self.frame

    def get(self, t):
        return self.get_idx(max(self.start_idx, int(round(t * self.fps))))

    def get_avg(self, t0, t1):
        i0 = max(self.start_idx, int(round(t0 * self.fps)))
        i1 = max(i0, int(round(t1 * self.fps)))
        if i1 == i0:
            return self.get_idx(i0)
        acc = np.zeros((self.h, self.w, 3), np.float32)
        for i in range(i0, i1 + 1):
            acc += self.get_idx(i)
        return np.clip(acc / (i1 - i0 + 1) + 0.5, 0, 255).astype(np.uint8)

    def close(self):
        try:
            self.p.stdout.close(); self.p.kill()
        except Exception:
            pass


class Shot:
    def __init__(self, d, f0=None):
        self.d, self.name = d, d["src"]
        self.f0 = d.get("f0", f0)
        self.f1 = d.get("f1", self.f0 + 1)
        self.sw, self.sh, self.zmax = src_geom(self.name)
        z = max(min(d.get("zoom", 1.0), self.zmax), 1.0)
        cw = self.sw / z; ch = cw * H / W
        if ch > self.sh:
            ch = self.sh; cw = ch * W / H
        self.cw, self.ch = cw, ch
        self.x0 = min(max(d.get("cx", 0.5) * self.sw - cw / 2, 0), self.sw - cw)
        self.y0 = min(max(d.get("cy", 0.5) * self.sh - ch / 2, 0), self.sh - ch)
        self.reader = None
        self.cache = (None, None)

    def src_time(self, f):
        return max(0.0, ramp_time(self.d, f - self.f0))

    def frame(self, f):
        if self.cache[0] == f:
            return self.cache[1]
        t0 = self.src_time(f)
        if self.reader is None:
            self.reader = Reader(self.name, max(0, t0 - 0.05))
        t1 = self.src_time(f + 1)
        if self.d.get("blend") and (t1 - t0) * FPS > 1.2:
            img = self.reader.get_avg(t0, t0 + (t1 - t0) * SHUTTER)
        else:
            img = self.reader.get(t0)
        x0, y0, cw, ch = self.x0, self.y0, self.cw, self.ch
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
        out = grade(out, self.d["g"])
        self.cache = (f, out)
        return out

    def close(self):
        if self.reader:
            self.reader.close(); self.reader = None
        self.cache = (None, None)


def ease(u, k=12.0):
    lo = 1 / (1 + math.exp(k / 2))
    return (1 / (1 + math.exp(-k * (u - 0.5))) - lo) / (1 - 2 * lo)


def hblur(img, L):
    """Horizontal motion blur. Two box passes (a triangle kernel) so the streaks taper instead of ending in hard edges."""
    if L < 2:
        return img
    n = max(2, int(round(L * 0.7)))
    k = (np.ones(n, np.float32) / n).reshape(1, -1)
    img = cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REPLICATE)
    return cv2.filter2D(img, -1, k, borderType=cv2.BORDER_REPLICATE)


def whip_frame(frames, u0, u1, direction, k=12.0, blur=1.0, first=False, last=False):
    """frames: list of images in travel order (outgoing first). The virtual camera sweeps across them.
    The first frame is the outgoing shot alone and the last frame the incoming shot alone (just starting / just settling),
    so no sliver of the other shot shows at the picture edge."""
    nseg = len(frames) - 1
    p0, p1 = ease(u0, k) * nseg * W, ease(u1, k) * nseg * W
    pm = (p0 + p1) / 2
    L = int(round(min(abs(p1 - p0) * blur, W * 1.6)))
    if first or last:
        c = hblur((frames[0] if first else frames[-1]).astype(np.float32), L)
        return np.clip(c, 0, 255).astype(np.uint8)
    strip = np.concatenate(frames if direction == "left" else frames[::-1], axis=1).astype(np.float32)
    x = pm if direction == "left" else nseg * W - pm
    x = int(round(min(max(x, 0), nseg * W)))
    a, b = max(0, x - L), min(strip.shape[1], x + W + L)
    c = hblur(strip[:, a:b], L)
    return np.clip(c[:, x - a:x - a + W], 0, 255).astype(np.uint8)


def main(edl_path, out_path, preview=False, fs=0, fe=None):
    edl = json.load(open(edl_path))
    shots = [Shot(d) for d in edl["shots"]]
    nfr = edl["total_frames"]
    fe = nfr if fe is None else fe          # fs/fe: render only this frame range (for checks)
    fade_v = edl.get("fade_out_frames", 0)
    vias = {}
    for j, s in enumerate(shots):
        tr = s.d.get("trans")
        if tr and tr["type"] == "whipthru":
            start = s.f0 - tr["lead"]
            vias[j] = [Shot(v, start) for v in tr.get("via", [])]
    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-ss", f"{fs / FPS:.5f}", "-i", paths.resolve(edl["audio"]),
           "-filter_complex", "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]",
           "-map", "[v]", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast" if preview else "slow", "-crf", "19" if preview else "14",
           "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-t", f"{(fe - fs) / FPS:.5f}", out_path]
    encp = subprocess.Popen(enc, stdin=subprocess.PIPE)
    i = 0
    for f in range(fs, fe):
        while i + 1 < len(shots) and shots[i + 1].f0 <= f:
            i += 1
        frame = None
        for j in (i, i + 1):
            if j <= 0 or j >= len(shots):
                continue
            tr = shots[j].d.get("trans")
            if not tr:
                continue
            n = tr.get("frames", 4)
            k = f - (shots[j].f0 - tr.get("lead", 3))
            if 0 <= k < n:
                first, last = k == 0, k == n - 1
                if first:
                    seq = [shots[j - 1].frame(f), None]
                elif last:
                    seq = [None, shots[j].frame(f)]
                else:
                    seq = [shots[j - 1].frame(f)] + [v.frame(f) for v in vias.get(j, [])] + [shots[j].frame(f)]
                if first or last:
                    nseg = 1 + len(vias.get(j, []))
                    seq = [seq[0]] + [None] * (nseg - 1) + [seq[1]]
                frame = whip_frame(seq, k / n, (k + 1) / n, tr["dir"], k=tr.get("k", 12.0), blur=tr.get("blur", 1.0), first=first, last=last)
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
    for vs in vias.values():
        for v in vs:
            v.close()
    encp.stdin.close(); encp.wait()
    print("wrote", out_path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], preview=len(sys.argv) > 3 and sys.argv[3] == "preview",
         fs=int(sys.argv[4]) if len(sys.argv) > 5 else 0, fe=int(sys.argv[5]) if len(sys.argv) > 5 else None)
