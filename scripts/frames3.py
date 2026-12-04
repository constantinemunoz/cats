"""frames3.py video.mp4 edl.json out.jpg idx[:pos] ...   pos = s|m|e (start/mid/end) default m; tiles at 540x960"""
import sys, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
vid, edl_path, out = sys.argv[1:4]
edl = json.load(open(edl_path)); FPS = 30
starts = []; T = 0.0
for s in edl["shots"]:
    starts.append((int(round(T * FPS)), int(round((T + s["dur"]) * FPS)))); T += s["dur"]
want = []
for spec in sys.argv[4:]:
    p = spec.split(":"); i = int(p[0]); pos = p[1] if len(p) > 1 else "m"
    f0, f1 = starts[i]
    f = {"s": f0 + 1, "m": (f0 + f1) // 2, "e": f1 - 2}[pos]
    want.append((f, f"{i}{pos} {edl['shots'][i]['src'][-4:]}"))
font = ImageFont.truetype("arial.ttf", 24)
tiles = []
for f, lab in want:
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{f / FPS:.4f}", "-i", vid, "-frames:v", "1", "-vf", "scale=540:960", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    t = Image.fromarray(np.frombuffer(r.stdout, np.uint8).reshape(960, 540, 3))
    ImageDraw.Draw(t).text((6, 6), lab, font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    tiles.append(t)
cols = min(5, len(tiles)); rows = math.ceil(len(tiles) / cols)
sh = Image.new("RGB", (cols * 540, rows * 960))
for j, t in enumerate(tiles):
    sh.paste(t, ((j % cols) * 540, (j // cols) * 960))
sh.save(out, quality=88)
