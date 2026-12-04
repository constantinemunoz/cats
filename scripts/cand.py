"""cand.py out.jpg [raw] CLIP@t[:zoom[:cx[:cy]]] ...   candidate tiles, colour-matched exactly as the grade pass would (unless raw)."""
import sys, os, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade5 as G
from src5 import tile

out = sys.argv[1]
args = sys.argv[2:]
raw = args and args[0] == "raw"
if raw:
    args = args[1:]
TW, TH = 324, 576


def work(a):
    clip, _, rest = a.partition("@")
    if not clip.startswith(("CON_", "DJI_")):
        clip = "CON_" + clip
    p = rest.split(":")
    t = float(p[0]); z = float(p[1]) if len(p) > 1 else 1.0
    cx = float(p[2]) if len(p) > 2 else .5; cy = float(p[3]) if len(p) > 3 else .5
    im = tile(clip, t, z, cx, cy, TW, TH)
    if not raw:
        f = im.astype(np.float32) / 255
        g = G.solve_base([f])
        G.solve_red([f], g, strength=1.0 if g["mode"] == "ice" else 0.6)
        im = G.apply(im, g, sharpen=0.3)
        lab2 = f"{g['mode']} k{g['k']:.2f} g{g['gamma']:.2f} s{g['sat']:.2f}"
    else:
        lab2 = "raw"
    im = Image.fromarray(im)
    d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype("arial.ttf", 17)
    d.text((4, 4), f"{clip[-4:]}@{t} z{z} {cx} {cy}", font=f1, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    d.text((4, 24), lab2, font=f1, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    return im


with ThreadPoolExecutor(8) as ex:
    tiles = list(ex.map(work, args))
cols = min(len(tiles), 8)
sh = Image.new("RGB", (cols * TW, math.ceil(len(tiles) / cols) * TH))
for j, im in enumerate(tiles):
    sh.paste(im, ((j % cols) * TW, (j // cols) * TH))
sh.save(out, quality=88)
