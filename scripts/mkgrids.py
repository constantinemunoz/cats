"""mkgrids.py scratch_dir -> grids2/<CLIP>_sNN.jpg (10 upright frames per sheet, one every 0.5 s, timestamp printed on each) + grids2/manifest.json"""
import sys, os, glob, json, math, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402
S = sys.argv[1]
ROOT = paths.FOOTAGE
TW, TH, COLS, ROWS, STEP = 312, 555, 5, 2, 0.5
clips = sorted(glob.glob(os.path.join(ROOT, "nikon", "*.MOV"))) + sorted(glob.glob(os.path.join(ROOT, "dji", "*.MP4")))
def name(p):
    b = os.path.basename(p)
    return b[:-4] if b.startswith("CON_") else "DJI_" + b.split("_")[-3]
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())
jobs = []; info = {}
for p in clips:
    n = name(p); d = dur(p)
    ts = [round(i * STEP, 2) for i in range(int(math.floor((d - 0.08) / STEP)) + 1)]
    os.makedirs(os.path.join(S, "frames2", n), exist_ok=True)
    info[n] = {"path": p, "dur": round(d, 2), "times": ts}
    for t in ts:
        jobs.append((p, n, t))
def grab(j):
    p, n, t = j
    out = os.path.join(S, "frames2", n, f"t{int(round(t * 100)):06d}.jpg")
    if os.path.exists(out) and os.path.getsize(out) > 2000:
        return
    vf = ("transpose=2," if n.startswith("CON_") else "") + f"scale={TW}:{TH}:flags=area"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", p, "-frames:v", "1", "-vf", vf, "-q:v", "3", out], capture_output=True)
with ThreadPoolExecutor(12) as ex:
    list(ex.map(grab, jobs))
print("frames", len(jobs), flush=True)
font = ImageFont.truetype("arialbd.ttf", 26)
os.makedirs(os.path.join(S, "grids2"), exist_ok=True)
man = {}
for n, d in info.items():
    sheets = []
    per = COLS * ROWS
    for si in range(math.ceil(len(d["times"]) / per)):
        chunk = d["times"][si * per:(si + 1) * per]
        sh = Image.new("RGB", (COLS * TW, ROWS * TH), (0, 0, 0))
        for j, t in enumerate(chunk):
            fp = os.path.join(S, "frames2", n, f"t{int(round(t * 100)):06d}.jpg")
            try:
                im = Image.open(fp).convert("RGB")
            except Exception:
                continue
            ImageDraw.Draw(im).text((6, 4), f"{t:.1f}s", font=font, fill=(255, 255, 0), stroke_width=3, stroke_fill=(0, 0, 0))
            sh.paste(im, ((j % COLS) * TW, (j // COLS) * TH))
        out = os.path.join(S, "grids2", f"{n}_s{si:02d}.jpg")
        sh.save(out, quality=86)
        sheets.append(out.replace("/", "\\"))
    man[n] = {"dur": d["dur"], "sheets": sheets, "first": d["times"][0], "last": d["times"][-1]}
json.dump(man, open(os.path.join(S, "grids2", "manifest.json"), "w"), indent=1)
print("clips", len(man), "sheets", sum(len(m["sheets"]) for m in man.values()), "max sheets", max(len(m["sheets"]) for m in man.values()))
