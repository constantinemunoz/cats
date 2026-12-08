"""render7.py edl.json out.mp4 [preview [f_start f_end]]     render the edit
render7.py export edl.json f0 out_dir [pad]               graded frames of the shot that starts on frame f0 (PNG), for After Effects
render7.py still edl.json out_prefix f f f ...             full-size frames of the edit as PNG (to look at an effect properly)

v7 renderer = render5 (frame grid, whips, ramps with shutter blend, per-shot colour) + full-frame photographic effects.
Nothing here cuts anything out of the picture; every effect acts on the whole frame, the way a camera or a lab would.
Per shot, "fx" list (frame offsets from the shot's f0):
  {"type":"flash","at":k,"len":n,"stops":s}   exposure pop: s stops over on frame k, settling over n frames, highlights bloom
  {"type":"dim","at":k,"len":n,"to":x}        exposure falls to x (linear light) over n frames and stays there
  {"type":"bw","glow":g}                      black and white with a soft highlight glow, whole shot
"alt": {shot}, "alt_step": 2                  strobe intercut: the shot alternates with a second one every alt_step frames
"clip": dir or file                           the shot is a finished clip (After Effects): frame k of the clip on frame f0 + k
"""
import glob, json, math, os, subprocess, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render5 as R5
from render5 import W, H, FPS, whip_frame
from src5 import src_path, src_fps, src_geom
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402


class Reader7(R5.Reader):
    """The seek lands half a frame BEFORE the wanted frame, so frame numbers are exact however the reader was started."""

    def __init__(self, name, t0):
        self.w, self.h, _ = src_geom(name)
        self.fps = src_fps(name)
        self.start_idx = max(0, int(math.floor(t0 * self.fps)) - 1)
        vf = ("transpose=2," if name.startswith("CON_") else "") + "format=rgb24"
        cmd = ["ffmpeg", "-v", "error", "-threads", "16", "-ss", f"{max(0.0, (self.start_idx - 0.5) / self.fps):.5f}", "-i", src_path(name),
               "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10 ** 8)
        self.cur_idx = self.start_idx - 1
        self.frame = None
        self.nbytes = self.w * self.h * 3


R5.Reader = Reader7
R5.SHUTTER = 0.85          # ramp bursts: average nearly the whole span, so the speed-up smears instead of strobing
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
_TO_LIN = (np.arange(256, dtype=np.float32) / 255) ** 2.2


def to_lin(img):
    return _TO_LIN[img]


def to_img(lin):
    return (np.clip(lin, 0, 1) ** (1 / 2.2) * 255 + 0.5).astype(np.uint8)


def _blur_small(x, sigma, scale=8):
    """Wide blur done on a small copy (the glow of a lens does not need pixels)."""
    h, w = x.shape[:2]
    s = cv2.resize(x, (w // scale, h // scale), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(s, (0, 0), sigma / scale)
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)


def flash(img, a, stops):
    """Overexposure of strength a (1 = full): exposure up in linear light, the clipped highlights bloom into their surroundings."""
    if a <= 0.003:
        return img
    lin = to_lin(img) * (2.0 ** (stops * a))
    over = np.maximum(lin - 0.85, 0)                         # what the sensor could not hold spills over
    lin = lin + _blur_small(over, 60) * 0.9 + _blur_small(over, 18) * 0.5
    y = (lin @ LUMA)[..., None]
    lin = lin + np.clip((y - 1.0) / 3.0, 0, 1) * (y - lin)    # far over: colour burns out to white, like film
    return to_img(lin)


def dim(img, x):
    """Exposure down to x in linear light."""
    return to_img(to_lin(img) * x)


def bw(img, glow=0.4, contrast=1.18):
    """Black and white: a red-filter mix (ice a touch darker than paper white, jerseys keep their weight), an S-curve, a soft glow off the highlights."""
    f = img.astype(np.float32) / 255
    y = f @ np.array([0.30, 0.55, 0.15], np.float32)
    y = np.clip(0.5 + (y - 0.5) * contrast, 0, 1)
    y = y * y * (3 - 2 * y) * 0.35 + y * 0.65                # gentle S
    y = y * 0.93
    if glow > 0:
        hl = _blur_small(np.maximum(y - 0.55, 0), 42)
        y = 1 - (1 - y) * (1 - glow * hl)                    # screen
    out = (np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8)
    return np.repeat(out[..., None], 3, axis=2)


def env(j, n):
    """Decay of a flash: full on its first frame, gone after n."""
    return max(0.0, 1 - j / n) ** 2.2


class ClipShot:
    """A finished clip (image sequence in a folder, or a video file)."""

    def __init__(self, d):
        self.d, self.f0, self.f1 = d, d["f0"], d["f1"]
        p = d["clip"]
        if os.path.isdir(p):
            files = sorted(glob.glob(os.path.join(p, "*.png")) + glob.glob(os.path.join(p, "*.tif")))
            self.frames = [cv2.cvtColor(cv2.imread(f, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB) for f in files]
        else:
            r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
            a = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)
            self.frames = [a[i] for i in range(len(a))]
        self.off = d.get("clip_start", 0)
        assert len(self.frames) >= self.off + self.f1 - self.f0, f"clip {p}: {len(self.frames)} frames, need {self.off + self.f1 - self.f0}"

    def frame(self, f):
        k = min(max(f - self.f0 + self.off, 0), len(self.frames) - 1)
        return self.frames[k]

    def close(self):
        pass


class Shot7(R5.Shot):
    def __init__(self, d, f0=None):
        super().__init__(d, f0)
        self.fx = d.get("fx", [])
        self.fps = src_fps(self.name)
        self.alt = Shot7(dict(d["alt"], f0=self.f0, f1=self.f1)) if "alt" in d else None
        self.out = (None, None)

    def base(self, f):
        """Graded frame, no effects."""
        return R5.Shot.frame(self, f)

    def src_idx(self, f):
        return int(round(self.src_time(f) * self.fps))

    def frame(self, f):
        if self.out[0] == f:
            return self.out[1]
        k = f - self.f0
        if self.alt is not None and k >= 0 and (k // self.d.get("alt_step", 2)) % 2 == 1:
            img = self.alt.frame(f)
        else:
            img = self.base(f)
        for e in self.fx:
            t = e["type"]
            if t == "bw":
                img = bw(img, e.get("glow", 0.4))
            elif t == "dim" and k >= e["at"]:
                u = min(1.0, (k - e["at"] + 1) / e["len"])
                img = dim(img, 1 + (e["to"] - 1) * u ** 1.6)
            elif t == "flash" and e["at"] <= k < e["at"] + e["len"]:
                img = flash(img, env(k - e["at"], e["len"]), e["stops"])
        self.out = (f, img)
        return img

    def close(self):
        super().close()
        if self.alt is not None:
            self.alt.close()
        self.out = (None, None)


def make_shot(d, f0=None):
    return ClipShot(d) if "clip" in d else Shot7(d, f0)


def frame_at(shots, vias, i, f):
    """Frame f of the edit; i = index of the shot that owns it."""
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
            return whip_frame(seq, k / n, (k + 1) / n, tr["dir"], k=tr.get("k", 12.0), blur=tr.get("blur", 1.0), first=first, last=last)
    return shots[i].frame(f)


def load(edl_path):
    edl = json.load(open(edl_path))
    shots = [make_shot(d) for d in edl["shots"]]
    vias = {}
    for j, s in enumerate(shots):
        tr = s.d.get("trans")
        if tr and tr["type"] == "whipthru":
            vias[j] = [Shot7(v, s.f0 - tr["lead"]) for v in tr.get("via", [])]
    return edl, shots, vias


def main(edl_path, out_path, preview=False, fs=0, fe=None):
    edl, shots, vias = load(edl_path)
    nfr = edl["total_frames"]
    fe = nfr if fe is None else fe
    fade_v = edl.get("fade_out_frames", 0)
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
        frame = frame_at(shots, vias, i, f)
        if fade_v and f >= nfr - fade_v:
            frame = dim(frame, ((nfr - 1 - f) / fade_v) ** 2.2)
        encp.stdin.write(np.ascontiguousarray(frame).tobytes())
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


def conform(edl_path, out_path, fs=0, fe=None):
    """The whole edit as a picture-only ProRes 422 HQ master (no sound, no effects): the plate After Effects finishes."""
    edl, shots, vias = load(edl_path)
    nfr = edl["total_frames"]
    fe = nfr if fe is None else fe
    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le",
           "-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-qscale:v", "5",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", out_path]
    encp = subprocess.Popen(enc, stdin=subprocess.PIPE)
    i = 0
    for f in range(fs, fe):
        while i + 1 < len(shots) and shots[i + 1].f0 <= f:
            i += 1
        encp.stdin.write(np.ascontiguousarray(frame_at(shots, vias, i, f)).tobytes())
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


def export(edl_path, f0, out_dir, pad=0):
    """Graded frames of one shot, exactly as they sit in the edit before any effect."""
    edl = json.load(open(edl_path))
    d = next(s for s in edl["shots"] if s["f0"] == f0)
    s = Shot7({k: v for k, v in d.items() if k not in ("fx", "alt", "clip")})
    os.makedirs(out_dir, exist_ok=True)
    idx = []
    for n, f in enumerate(range(d["f0"] - pad, d["f1"] + pad)):
        cv2.imwrite(os.path.join(out_dir, f"f_{n:04d}.png"), cv2.cvtColor(s.base(f), cv2.COLOR_RGB2BGR))
        idx.append(s.src_idx(f))
    s.close()
    json.dump(dict(src=d["src"], f0=d["f0"], f1=d["f1"], pad=pad, zoom=d["zoom"], cx=d["cx"], cy=d["cy"], src_idx=idx),
              open(os.path.join(out_dir, "frames.json"), "w"))
    print("exported", len(idx), "frames to", out_dir)


def stills(edl_path, prefix, frames):
    edl, shots, vias = load(edl_path)
    i = 0
    for f in sorted(frames):
        while i + 1 < len(shots) and shots[i + 1].f0 <= f:
            i += 1
        cv2.imwrite(f"{prefix}_{f:04d}.png", cv2.cvtColor(frame_at(shots, vias, i, f), cv2.COLOR_RGB2BGR))
    for s in shots:
        s.close()


if __name__ == "__main__":
    if sys.argv[1] == "conform":
        conform(sys.argv[2], sys.argv[3], *[int(x) for x in sys.argv[4:6]])
    elif sys.argv[1] == "export":
        export(sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 0)
    elif sys.argv[1] == "still":
        stills(sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4:]])
    else:
        main(sys.argv[1], sys.argv[2], preview=len(sys.argv) > 3 and sys.argv[3] == "preview",
             fs=int(sys.argv[4]) if len(sys.argv) > 5 else 0, fe=int(sys.argv[5]) if len(sys.argv) > 5 else None)
