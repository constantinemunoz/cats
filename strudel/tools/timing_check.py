"""timing_check.py : where the 16 clicks of tests/t_timing land against (lead + k/8/cps)*sr."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from render import read_float_wav
x, sr = read_float_wav("render/t_timing.wav")
m = json.load(open("render/t_timing.json"))["meta"]
lead, cps = m["lead_samples"], m["cps"]
a = np.abs(x).max(1)
out = []
for k in range(16):
    exp = lead + k / 8 / cps * sr
    lo = int(exp) - 200
    seg = a[lo:lo + 600]
    first = lo + int(np.argmax(seg > 1e-6))
    out.append((k, exp, first, first - exp))
    print("click %2d expected sample %10.2f  first non-zero sample %7d  diff %+.2f samples (%+.3f ms)" % (k, exp, first, first - exp, (first - exp) / sr * 1000))
d = np.array([o[3] for o in out])
print("first non-zero sample minus exact event time: min %+.2f, max %+.2f samples; i.e. events start on the first sample at or after the exact time (+1 for the envelope's first non-zero value)" % (d.min(), d.max()))
print("silence before cycle 0: max |x| in pre-roll = %g" % np.abs(x[:lead]).max())
print("total frames %d (expected %d)" % (len(x), round((m["lead_s"] + m["seconds"]) * sr)))
json.dump(dict(max_abs_error_samples=float(np.abs(d).max()), max_abs_error_ms=float(np.abs(d).max() / sr * 1000), diffs_samples=[round(float(v), 3) for v in d], engine=m["engine"]), open("work/timing_accuracy.json", "w"), indent=1)
