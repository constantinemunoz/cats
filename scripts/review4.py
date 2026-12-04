"""review4.py video.mp4 edl.json out_prefix
Sheets: middle frame of every shot (30 per sheet); every frame around each whip; the drop transition.
Checks: each hard cut really happens on its f0 frame; hi-hat onsets in the file's own audio vs the cut frames."""
import sys, json, math, subprocess, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, find_peaks

vid, edl_path, out = sys.argv[1:4]
edl = json.load(open(edl_path))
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


g = fr[:, ::4, ::4].astype(np.float32).mean(3)
diff = np.abs(g[1:] - g[:-1]).mean((1, 2))          # diff[i] = change going INTO frame i+1
mids, whips, big, bad = [], [], [], []
shots = edl["shots"]
for i, s in enumerate(shots):
    f0, f1 = s["f0"], s["f1"]
    mids.append(((f0 + f1) // 2, f"{i} {s['src'][-4:]}@{s['in']:.1f}"))
    tr = s.get("trans")
    if tr and tr["type"] == "whip":
        whips += [(f0 + k, f"{i} {tr['dir']} {k:+d}") for k in range(-4, 3)]
    elif tr and tr["type"] == "whipthru":
        big = [(f0 + k, f"{k:+d}") for k in range(-tr["lead"] - 1, tr["frames"] - tr["lead"] + 2)]
    elif i > 0:
        w = range(max(1, f0 - 2), min(len(fr), f0 + 3))
        j = max(w, key=lambda f: diff[f - 1])
        if j != f0:
            bad.append((i, f0, j, round(float(diff[f0 - 1]), 1), round(float(diff[j - 1]), 1)))
for n in range(math.ceil(len(mids) / 30)):
    sheet(mids[n * 30:(n + 1) * 30], f"{out}_shots{n}.jpg")
for n in range(math.ceil(len(whips) / 42)):
    sheet(whips[n * 42:(n + 1) * 42], f"{out}_whips{n}.jpg", cols=7)
if big:
    sheet(big, f"{out}_drop.jpg", cols=8)
print("frames", len(fr), "expected", edl["total_frames"])
print("hard cuts whose biggest picture change is NOT on their cut frame (shot, f0, actual, diff@f0, diff@actual):", bad if bad else "none")

# hi-hats in the file's own audio vs the drop cut frames
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vn", "-ac", "1", "-ar", "48000", "-f", "wav", "-"], capture_output=True).stdout
sr, a = wavfile.read(io.BytesIO(raw)); a = a.astype(np.float32) / 32768
hp = sosfiltfilt(butter(6, 7000, "hp", fs=sr, output="sos"), a)
n = sr // 1000
m = np.abs(hp)[:len(hp) // n * n].reshape(-1, n).max(1)
ms = np.convolve(m, np.ones(3) / 3, "same")
d = np.convolve(np.maximum(np.diff(ms, prepend=ms[0]), 0), np.ones(4), "same")
F0 = edl["drop_frame"]
d[:int((F0 / 30 - 0.05) * 1000)] = 0
pk, _ = find_peaks(d, height=0.12 * d.max(), distance=45)
hits = []
for p in pk:
    lo, hi = max(0, p - 12), min(len(ms), p + 25)
    peak, base = ms[p:hi].max(), ms[lo:p].min()
    j = p - 12
    while j < hi and ms[j] < base + 0.3 * (peak - base): j += 1
    hits.append((j + 0.5) / 1000)
cuts = [s["f0"] for s in shots if s["f0"] >= F0]
dev = []
for c in cuts:
    near = [x for x in hits if abs(x - c / 30) < 0.03]
    if near:
        dev.append((min(near, key=lambda x: abs(x - c / 30)) - c / 30) * 1000)
dev = np.array(dev)
print(f"drop cuts {len(cuts)}; hi-hat found at {len(dev)} of them; hat lands after the cut by mean {dev.mean():+.1f} ms (min {dev.min():+.1f}, max {dev.max():+.1f})")
