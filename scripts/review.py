"""review.py video.mp4 edl.json out_prefix
Contact sheets: the middle frame of every shot, and every frame of each whip (centred on the cut)."""
import sys, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

vid, edl_path, out = sys.argv[1:4]
edl = json.load(open(edl_path))
W, H, FPS = 1080, 1920, 30
r = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", "scale=270:480", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                   capture_output=True)
fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, 480, 270, 3)
font = ImageFont.truetype("arial.ttf", 18)


def sheet(items, path, cols=8):
    rows = math.ceil(len(items) / cols)
    im = Image.new("RGB", (cols * 270, rows * 480))
    for j, (f, label) in enumerate(items):
        t = Image.fromarray(fr[min(f, len(fr) - 1)])
        ImageDraw.Draw(t).text((4, 4), label, font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        im.paste(t, ((j % cols) * 270, (j // cols) * 480))
    im.save(path, quality=85)


T = 0.0
mids, whips = [], []
for i, s in enumerate(edl["shots"]):
    mids.append((int((T + s["dur"] / 2) * FPS), f"{i} {s['src'][-4:]} {T:.2f}"))
    if s.get("trans"):
        k0 = int(round(T * FPS)) - 3
        whips.append([(k0 + k, f"{i} {s['trans']['dir']} f{k}") for k in range(-1, 7)])
    T += s["dur"]
sheet(mids[:24], out + "_shots0.jpg")
sheet(mids[24:], out + "_shots1.jpg")
flat = [x for w in whips for x in w]
for n in range(math.ceil(len(flat) / 32)):
    sheet(flat[n * 32:(n + 1) * 32], out + f"_whips{n}.jpg")
print("frames", len(fr), "whips", len(whips))
