"""strip.py out.jpg CLIP@t0-t1[:zoom[:cx[:cy]]] ...   one row of 12 evenly spaced frames per spec (colour-matched on the middle frame)."""
import sys, os
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade5 as G
from src5 import tile

out = sys.argv[1]
N, TW, TH = 12, 180, 320
font = ImageFont.truetype("arial.ttf", 14)


def row(a):
    clip, _, rest = a.partition("@")
    if not clip.startswith(("CON_", "DJI_")):
        clip = "CON_" + clip
    p = rest.split(":")
    t0, t1 = map(float, p[0].split("-"))
    z = float(p[1]) if len(p) > 1 else 1.0
    cx = float(p[2]) if len(p) > 2 else .5; cy = float(p[3]) if len(p) > 3 else .5
    ts = [t0 + (t1 - t0) * i / (N - 1) for i in range(N)]
    ims = [tile(clip, t, z, cx, cy, TW, TH) for t in ts]
    f = ims[N // 2].astype(np.float32) / 255
    g = G.solve_base([f]); G.solve_red([f], g, strength=1.0 if g["mode"] == "ice" else 0.6)
    res = []
    for t, im in zip(ts, ims):
        im = Image.fromarray(G.apply(im, g, sharpen=0.2))
        ImageDraw.Draw(im).text((3, 3), f"{clip[-4:]}@{t:.2f}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        res.append(im)
    return res


with ThreadPoolExecutor(6) as ex:
    rows = list(ex.map(row, sys.argv[2:]))
sh = Image.new("RGB", (N * TW, len(rows) * TH))
for j, r in enumerate(rows):
    for i, im in enumerate(r):
        sh.paste(im, (i * TW, j * TH))
sh.save(out, quality=86)
