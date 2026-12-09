"""hitprof.py prefix... [--raw] : per-band envelope profile of hits: peak of the 10 ms RMS envelope in each band (dB re the loudest band) and its level later on"""
import sys, os, glob, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANDS = [("sub 25-90", 25, 90), ("body 90-400", 90, 400), ("mid 400-2k", 400, 2000), ("high 2k-16k", 2000, 16000)]
plan = {s["name"]: s for s in json.load(open(os.path.join(ROOT, "kit", "kit_plan.json")))["sounds"]}
args = [a for a in sys.argv[1:] if not a.startswith("--")]
for p in sorted(glob.glob(os.path.join(ROOT, "kit", "wav", "*.wav"))):
    name = os.path.basename(p)[:-4]
    if not any(name.startswith(a) for a in args):
        continue
    x, sr = read_wav(p)
    s0 = plan[name]["sync_design_ms"] / 1000 if name in plan else 0
    rows, ref = [], 0
    for label, lo, hi in BANDS:
        e = env_rms(band(x, lo, hi, order=2), 10)
        rows.append((label, e))
        ref = max(ref, e.max())
    print("%-18s (sync %.0f ms) " % (name, s0 * 1000) + " | ".join("%s: pk %5.1f @%4.0fms, +0.1s %5.1f, +0.3s %5.1f, +0.8s %5.1f" % (
        label.split()[0], todb(e.max() / ref), np.argmax(e) / sr * 1000, *[todb(e[min(int((s0 + t) * sr), len(e) - 1)] / ref) for t in (0.1, 0.3, 0.8)]) for label, e in rows))
