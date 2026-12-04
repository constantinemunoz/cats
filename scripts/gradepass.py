"""gradepass.py edl.json out_prefix
Solves the per-shot colour match for every shot (and whip-through via shot) and writes it into the EDL as "g".
Targets for the jersey red are the medians over the on-ice shots, so every shot is pulled to the same red.
Then writes sheets of every shot's middle frame, graded, plus a table of what ice / black / red ended up as."""
import sys, os, json, math, colorsys
import numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade5 as G
from src5 import tile, ramp_time

edl_path, out = sys.argv[1], sys.argv[2]
edl = json.load(open(edl_path))
shots = edl["shots"]
items = [(s, s["f1"] - s["f0"]) for s in shots]
for s in shots:
    for v in s.get("trans", {}).get("via", []):
        items.append((v, 8))
TW, TH = 270, 480


def sample(it):
    s, n = it
    n = min(n, 58)
    ks = [0, 12, 30, 40, 50] if "ramp" in s and n >= 52 else sorted(set([0, n // 2, n - 1]))
    return [tile(s["src"], ramp_time(s, k), s["zoom"], s["cx"], s["cy"], TW, TH).astype(np.float32) / 255 for k in ks]


with ThreadPoolExecutor(8) as ex:
    frames = list(ex.map(sample, items))
base = [G.solve_base(fs, s.get("mode", "auto"), s.get("wb", 0.6)) for (s, _), fs in zip(items, frames)]
L = G.LUMA
rows = []
for (s, _), fs, p in zip(items, frames, base):
    G.solve_red(fs, p, strength=s.get("red_strength", 1.0 if p["mode"] == "ice" else 0.6), roi=s.get("roi"))
    gx = s.get("gx", {})
    if "gain" in gx:
        p["gains"] = [x * gx["gain"] for x in p["gains"]]
    p.update({k: v for k, v in gx.items() if k != "gain"})
    s["g"] = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()}
    s["g"]["gains"] = [round(float(x), 4) for x in p["gains"]]
    mid = np.clip(G.look(G.normalize(fs[len(fs) // 2], p), sharpen=0), 0, 1)
    im = mid[G.ice_mask(mid)] if p["mode"] == "ice" else None
    rm = mid[G.red_mask(mid)]
    ice = im.mean(0) * 255 if im is not None and len(im) > 500 else [np.nan] * 3
    red = np.median(rm, 0) if len(rm) > 300 else None
    hsv = colorsys.rgb_to_hsv(*[float(x) for x in red]) if red is not None else (np.nan,) * 3
    rows.append((ice, float(np.percentile(mid @ L, 1.5)) * 255, None if red is None else red * 255, (hsv[0] * 360 + 180) % 360 - 180, hsv[1], np.nan if red is None else float(red @ L) * 255))
json.dump(edl, open(edl_path, "w"), indent=1)
font = ImageFont.truetype("arial.ttf", 15)
tiles = []
for i, ((s, _), fs, r) in enumerate(zip(items, frames, rows)):
    g = s["g"]
    img = G.apply((fs[len(fs) // 2] * 255).astype(np.uint8), g, sharpen=0.25)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    lab = f"i{s['beat']}" if "beat" in s else (f"h{s['slot']}" if "slot" in s else "via")
    d.text((4, 4), f"{lab} {s['src'][-4:]}@{s['in']}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    d.text((4, 22), f"k{g['k']:.2f} g{g['gamma']:.2f} s{g['sat']:.2f} h{g['hue']:+.1f}", font=font, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    tiles.append(im)
    rr = r[2]
    print(f"{lab:4s} {s['src'][-4:]}@{s['in']:6.2f} {g['mode']:3s} gains {g['gains'][0]:.2f} {g['gains'][1]:.2f} {g['gains'][2]:.2f} k {g['k']:.2f} gam {g['gamma']:.2f} sat {g['sat']:.2f} hue {g['hue']:+.1f} | ice [{r[0][0]:4.0f} {r[0][1]:4.0f} {r[0][2]:4.0f}] blk {r[1]:3.0f} red " + ("-" if rr is None else f"[{rr[0]:4.0f} {rr[1]:4.0f} {rr[2]:4.0f}] hue {r[3]:+5.1f} sat {r[4]:.2f} Y {r[5]:3.0f}"))
per = 40
for n in range(math.ceil(len(tiles) / per)):
    chunk = tiles[n * per:(n + 1) * per]
    sh = Image.new("RGB", (10 * TW, math.ceil(len(chunk) / 10) * TH))
    for j, im in enumerate(chunk):
        sh.paste(im, ((j % 10) * TW, (j // 10) * TH))
    sh.save(f"{out}_{n}.jpg", quality=88)
a = np.array([[r[1], r[3], r[4], r[5]] for r, (s, _) in zip(rows, items) if s["g"]["mode"] == "ice"], float)
for nm, c in (("black", 0), ("red hue", 1), ("red sat", 2), ("red luma", 3)):
    v = a[:, c]; v = v[~np.isnan(v)]
    print(f"after: {nm}: mean {v.mean():.2f} sd {v.std():.2f} min {v.min():.2f} max {v.max():.2f}")
