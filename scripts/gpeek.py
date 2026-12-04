"""gpeek.py edl.json out.jpg label[:k] ...   label = i<beat> | h<slot> ; k = frame offset in the shot (default middle)
Raw | graded pairs at 405x720 for a close look at the colour match."""
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade5 as G
from src5 import tile, ramp_time

edl = json.load(open(sys.argv[1]))
by = {}
for s in edl["shots"]:
    by[f"i{s['beat']}" if "beat" in s else f"h{s['slot']}"] = s
font = ImageFont.truetype("arial.ttf", 20)
tiles = []
for a in sys.argv[3:]:
    lab, _, k = a.partition(":")
    s = by[lab]
    k = int(k) if k else (s["f1"] - s["f0"]) // 2
    raw = tile(s["src"], ramp_time(s, k), s["zoom"], s["cx"], s["cy"], 405, 720)
    gr = G.apply(raw, s["g"], sharpen=0.3)
    for im, t in ((raw, "raw"), (gr, "graded")):
        im = Image.fromarray(im)
        ImageDraw.Draw(im).text((6, 6), f"{lab}:{k} {t}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        tiles.append(im)
cols = min(len(tiles), 6)
rows = (len(tiles) + cols - 1) // cols
sh = Image.new("RGB", (cols * 405, rows * 720))
for j, im in enumerate(tiles):
    sh.paste(im, ((j % cols) * 405, (j // cols) * 720))
sh.save(sys.argv[2], quality=90)
