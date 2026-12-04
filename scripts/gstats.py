"""gstats.py video.mp4 edl.json -> per-shot colour stats of the finished video (mid frame): ice RGB, black level, jersey red."""
import sys, json, subprocess, colorsys
import numpy as np
vid, edl = sys.argv[1], json.load(open(sys.argv[2]))
W, H = 270, 480
r = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
rows = []
for i, s in enumerate(edl["shots"]):
    f = fr[min((s["f0"] + s["f1"]) // 2, len(fr) - 1)].astype(np.float32) / 255
    mx, mn = f.max(2), f.min(2); luma = f @ L; sat = (mx - mn) / (mx + 1e-4)
    ice = (luma > max(np.percentile(luma, 55), 0.5)) & (sat < 0.2)
    red = (f[..., 0] > 0.35) & (f[..., 0] > 1.6 * f[..., 1]) & (f[..., 0] > 1.6 * f[..., 2])
    im = f[ice].mean(0) if ice.mean() > 0.08 else np.full(3, np.nan)
    rm = f[red].mean(0) if red.mean() > 0.01 else np.full(3, np.nan)
    hsv = colorsys.rgb_to_hsv(*rm) if not np.isnan(rm[0]) else (np.nan,) * 3
    hue = (hsv[0] * 360 + 180) % 360 - 180
    rows.append((i, s["src"][-4:], s["in"], ice.mean(), *im, np.percentile(luma, 1.5), red.mean(), *rm, hue, hsv[1], rm @ L))
    print(f"{i:2d} {s['src'][-4:]}@{s['in']:6.2f} ice {ice.mean():4.2f} [{im[0]*255:5.0f} {im[1]*255:5.0f} {im[2]*255:5.0f}] blk {np.percentile(luma,1.5)*255:4.0f}  red {red.mean():4.2f} [{rm[0]*255:4.0f} {rm[1]*255:4.0f} {rm[2]*255:4.0f}] hue {hue:+5.1f} sat {hsv[1]:.2f} Y {rm@L*255:4.0f}")
a = np.array([[x if isinstance(x, (int, float, np.floating)) else np.nan for x in r] for r in rows], float)
for name, c in (("iceR", 4), ("iceG", 5), ("iceB", 6), ("blk", 7), ("redHue", 12), ("redSat", 13), ("redY", 14)):
    v = a[:, c]; v = v[~np.isnan(v)]
    sc = 255 if name in ("iceR", "iceG", "iceB", "blk", "redY") else 1
    print(f"{name}: mean {v.mean()*sc:.2f} sd {v.std()*sc:.2f} min {v.min()*sc:.2f} max {v.max()*sc:.2f}")
