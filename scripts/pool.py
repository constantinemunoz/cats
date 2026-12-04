"""pool.py cands.txt out_prefix
cands.txt lines: CLIP a b zoom cx cy [note]
For each: best 0.5 s window by sharpness (metrics), camera pan/tilt on that window, and a contact-sheet tile
at the window middle. Writes out_prefix.json and out_prefix_sheetN.jpg (18 tiles per sheet).
"""
import sys, os, json, math, subprocess
import numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import src_path, src_geom

S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEED = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
FW, FH = 216, 384


def bestwin(clip, a, b):
    d = json.load(open(os.path.join(S, "metrics", clip + ".json")))
    sh = np.array(d["sharp"])
    n = int(round(NEED * 30))
    best = None
    for s in range(int(a * 30), max(int(a * 30) + 1, int(b * 30) - n + 1)):
        w = sh[s:s + n]
        if len(w) == 0:
            continue
        sc = w.min() * 0.5 + w.mean() * 0.5
        if best is None or sc > best[0]:
            best = (sc, s)
    s = best[1]
    return s / 30, float(sh[s:s + n].mean()), float(np.median(sh))


def flow(clip, a, b):
    vf = ("transpose=2," if clip.startswith("CON_") else "") + f"fps=30,scale={FW}:{FH},format=gray"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src_path(clip),
                        "-vf", vf, "-f", "rawvideo", "-"], capture_output=True)
    n = len(r.stdout) // (FW * FH)
    fr = np.frombuffer(r.stdout[:n * FW * FH], np.uint8).reshape(n, FH, FW).astype(np.float32)
    win = cv2.createHanningWindow((FW, FH), cv2.CV_32F)
    dx, dy = [], []
    for i in range(1, n):
        (sx, sy), _ = cv2.phaseCorrelate(fr[i - 1], fr[i], win)
        dx.append(sx); dy.append(sy)
    dx = np.array(dx); dy = np.array(dy)
    return -np.median(dx) / FW * 30 * 100, -np.median(dy) / FH * 30 * 100, float(np.std(dx) + np.std(dy))


def tile(clip, t, z, cx, cy):
    sw, sh, zmax = src_geom(clip)
    vf = ("transpose=2," if clip.startswith("CON_") else "") + "format=rgb24"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src_path(clip), "-frames:v", "1", "-vf", vf,
                        "-f", "rawvideo", "-"], capture_output=True)
    img = np.frombuffer(r.stdout[:sw * sh * 3], np.uint8).reshape(sh, sw, 3)
    z = min(max(z, 1), zmax)
    cw = sw / z; ch = cw * 16 / 9
    if ch > sh:
        ch = sh; cw = ch * 9 / 16
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw); y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    crop = img[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    return Image.fromarray(cv2.resize(crop, (360, 640), interpolation=cv2.INTER_AREA))


def work(item):
    i, (clip, a, b, z, cx, cy, note) = item
    t0, shm, med = bestwin(clip, a, b)
    pan, tilt, jit = flow(clip, t0, t0 + NEED)
    im = tile(clip, t0 + NEED / 2, z, cx, cy)
    return dict(i=i, clip=clip, t=round(t0, 2), z=z, cx=cx, cy=cy, note=note, sharp=round(shm), med=round(med),
                pan=round(pan, 1), tilt=round(tilt, 1), jit=round(jit, 2)), im


cands = []
for ln in open(sys.argv[1]):
    ln = ln.strip()
    if not ln or ln.startswith("#"):
        continue
    p = ln.split(None, 6)
    cands.append((p[0], float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5]), p[6] if len(p) > 6 else ""))
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(work, enumerate(cands)))
out = sys.argv[2]
json.dump([r for r, _ in res], open(out + ".json", "w"), indent=1)
font = ImageFont.truetype("arial.ttf", 22)
for si in range(math.ceil(len(res) / 18)):
    chunk = res[si * 18:(si + 1) * 18]
    sheet = Image.new("RGB", (6 * 360, math.ceil(len(chunk) / 6) * 640))
    for j, (r, im) in enumerate(chunk):
        d = ImageDraw.Draw(im)
        d.text((6, 6), f"#{r['i']} {r['clip'][-4:]}@{r['t']}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        d.text((6, 34), f"pan {r['pan']:+.0f} tilt {r['tilt']:+.0f} sh {r['sharp']}/{r['med']}", font=font, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.paste(im, ((j % 6) * 360, (j // 6) * 640))
    sheet.save(f"{out}_sheet{si}.jpg", quality=85)
for r, _ in res:
    print(f"#{r['i']:2d} {r['clip']}@{r['t']:6.2f} z{r['z']} pan {r['pan']:+6.1f} tilt {r['tilt']:+5.1f} jit {r['jit']:.2f} sharp {r['sharp']}/{r['med']}  {r['note']}")
