"""peek.py name [name ...] [--f0 lo hi] [--raw]
Quick numbers for rendered files in render/ (raw float renders; cycle 0 = lead) or any wav path: level, envelope, centroid over time, pan, strongest low peak."""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import *

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]
f0r = None
if "--f0" in args:
    i = args.index("--f0")
    f0r = (float(args[i + 1]), float(args[i + 2]))
    del args[i:i + 3]
for name in args:
    path = name if os.path.exists(name) else os.path.join(ROOT, "render", name + ".wav")
    x, sr = read_wav(path)
    lead = 0
    mj = path[:-4] + ".json"
    if os.path.exists(mj) and "render" in os.path.dirname(path):
        lead = json.load(open(mj))["meta"]["lead_samples"]
    x = x[lead:]
    e = env_rms(x, 10)
    pk = int(np.argmax(e))
    a = np.abs(x).max(1)
    on = np.nonzero(e > e.max() * 10 ** (-40 / 20))[0]
    print("== %s: %.3f s, peak %.1f dBFS at %.1f ms, rms-env peak at %.1f ms, audible (-40 dB re peak) %.0f..%.0f ms, corr %.3f, <120 Hz share %.3f, dc %s" % (
        os.path.basename(path), len(x) / sr, todb(a.max()), np.argmax(a) / sr * 1000, pk / sr * 1000, on[0] / sr * 1000, on[-1] / sr * 1000, correlation(x), low_share(x), np.round(x.mean(0), 5)))
    dur = on[-1] / sr
    steps = np.linspace(0, dur, 11)
    pan = pan_position(x)
    row = []
    for t in steps:
        i = min(int(t * sr), len(x) - 1)
        c = centroid_at(x, t, 0.03)
        row.append("%4.0fms:%6.1fdB c=%5.0f p=%+.2f" % (t * 1000, todb(e[i]), c or 0, pan[i]))
    print("   " + "\n   ".join(row))
    if f0r:
        ts, fs, ls = f0_track(x, f0r[0], f0r[1])
        sel = ls > ls.max() * 0.05
        idx = np.nonzero(sel)[0]
        pick = idx[np.linspace(0, len(idx) - 1, min(12, len(idx))).astype(int)]
        print("   f0 track (%g-%g Hz): " % f0r + "  ".join("%.0fms:%.1f" % (ts[i] * 1000, fs[i]) for i in pick))
