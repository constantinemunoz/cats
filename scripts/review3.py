"""review3.py video.mp4 edl.json out_prefix
Contact sheets from a render: middle frame of every shot; every frame of each whip; the drop transition;
plus residual camera motion of the intro shots (should be ~0 when locked off)."""
import sys, json, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

vid, edl_path, out = sys.argv[1:4]
edl = json.load(open(edl_path))
FPS = 30
TW, TH = 270, 480
r = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", f"scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, TH, TW, 3)
font = ImageFont.truetype("arial.ttf", 17)


def sheet(items, path, cols=10):
    rows = math.ceil(len(items) / cols)
    im = Image.new("RGB", (cols * TW, rows * TH))
    for j, (f, label) in enumerate(items):
        t = Image.fromarray(fr[min(max(f, 0), len(fr) - 1)])
        ImageDraw.Draw(t).text((4, 4), label, font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        im.paste(t, ((j % cols) * TW, (j // cols) * TH))
    im.save(path, quality=84)


T = 0.0
mids, whips, warp = [], [], []
win = cv2.createHanningWindow((TW, TH), cv2.CV_32F)
for i, s in enumerate(edl["shots"]):
    f0, f1 = int(round(T * FPS)), int(round((T + s["dur"]) * FPS))
    mids.append(((f0 + f1) // 2 if f1 - f0 < 20 else f0 + (f1 - f0) // 2, f"{i} {s['src'][-4:]}@{s['in']:.1f}"))
    tr = s.get("trans")
    if tr and tr["type"] == "whip":
        whips += [(f0 - 2 + k, f"{i} {tr['dir']} {k}") for k in range(-1, 5)]
    if tr and tr["type"] == "lightwarp":
        warp = [(f0 - tr["pre"] - 1 + k, f"f{f0 - tr['pre'] - 1 + k}") for k in range(tr["pre"] + tr["post"] + 3)]
    if s.get("speed") == 0.5 and f1 - f0 > 20 and i < 16:
        g = [cv2.cvtColor(fr[f], cv2.COLOR_RGB2GRAY).astype(np.float32) for f in range(f0 + 1, f1 - 1)]
        d = np.array([cv2.phaseCorrelate(a, b, win)[0] for a, b in zip(g, g[1:])])
        tot = np.abs(d.sum(0)) / [TW, TH] * 100
        print(f"intro {i:2d} {s['src']}@{s['in']:.1f} stab={s.get('stab')}: net drift x {tot[0]:.1f}% y {tot[1]:.1f}%  jitter {d.std(0).sum():.2f}")
    T += s["dur"]
for n in range(math.ceil(len(mids) / 30)):
    sheet(mids[n * 30:(n + 1) * 30], f"{out}_shots{n}.jpg")
for n in range(math.ceil(len(whips) / 42)):
    sheet(whips[n * 42:(n + 1) * 42], f"{out}_whips{n}.jpg", cols=6)
if warp:
    sheet(warp, f"{out}_warp.jpg", cols=10)
print("frames", len(fr))
