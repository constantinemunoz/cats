"""Source access shared by the v5 scripts."""
import os, glob, subprocess
import numpy as np, cv2
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402
ROOT = paths.FOOTAGE
_fps = {}


def src_path(name):
    if name.startswith("CON_"):
        return os.path.join(ROOT, "nikon", name + ".MOV")
    return glob.glob(os.path.join(ROOT, "dji", f"DJI_*_{name.split('_')[1]}_D_CON.MP4"))[0]


def src_fps(name):
    if name not in _fps:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", src_path(name)],
                           capture_output=True, text=True).stdout.strip().strip(",")
        a, b = r.split("/")
        _fps[name] = float(a) / float(b)
    return _fps[name]


def src_geom(name):
    """upright width, height, max zoom"""
    return (2160, 3840, 2.0) if name.startswith("CON_") else (1728, 3072, 1.6)


def grab(clip, t):
    """One upright RGB frame of the source at time t."""
    sw, sh, _ = src_geom(clip)
    vf = ("transpose=2," if clip.startswith("CON_") else "") + "format=rgb24"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", src_path(clip), "-frames:v", "1", "-vf", vf,
                        "-f", "rawvideo", "-"], capture_output=True)
    return np.frombuffer(r.stdout[:sw * sh * 3], np.uint8).reshape(sh, sw, 3)


def crop_box(clip, z, cx, cy):
    sw, sh, zmax = src_geom(clip)
    z = min(max(z, 1), zmax)
    cw = sw / z; ch = cw * 16 / 9
    if ch > sh:
        ch = sh; cw = ch * 9 / 16
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw); y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    return x0, y0, cw, ch


def tile(clip, t, z, cx, cy, w=216, h=384):
    img = grab(clip, t)
    x0, y0, cw, ch = crop_box(clip, z, cx, cy)
    return cv2.resize(img[int(y0):int(y0 + ch), int(x0):int(x0 + cw)], (w, h), interpolation=cv2.INTER_AREA)


def ramp_time(d, k, fps=30):
    """Source time of a shot at k frames after its f0. d['ramp'] = [[frame_offset, speed], ...] (piecewise linear), else d['speed']."""
    if "ramp" not in d:
        return d["in"] + k / fps * d.get("speed", 1.0)
    pts = d["ramp"]

    def spd(x):
        if x <= pts[0][0]:
            return pts[0][1]
        for (a, sa), (b, sb) in zip(pts, pts[1:]):
            if x <= b:
                return sa + (sb - sa) * (x - a) / (b - a)
        return pts[-1][1]
    if k <= 0:
        return d["in"] + k / fps * pts[0][1]
    n = int(k); acc = sum(spd(j + 0.5) for j in range(n)) + (k - n) * spd(n + (k - n) / 2)
    return d["in"] + acc / fps


def ramp_speed(d, k):
    return (ramp_time(d, k + 1) - ramp_time(d, k)) * 30
