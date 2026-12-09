"""bands.py prefix... : band energy shares (%) and transient figures of kit files"""
import sys, os, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGES = [0, 45, 90, 180, 400, 1000, 2500, 6000, 12000, 24000]
print("%-22s " % "name" + " ".join("%6s" % ("<%d" % e if e < 1000 else "<%dk" % (e // 1000)) for e in EDGES[1:]) + "   first5ms/peak dB   hi-band(>2k) peak dB re peak   crest dB")
for p in sorted(glob.glob(os.path.join(ROOT, "kit", "wav", "*.wav"))):
    name = os.path.basename(p)[:-4]
    if not any(name.startswith(a) for a in sys.argv[1:]):
        continue
    x, sr = read_wav(p)
    m = x.mean(1)
    f, F = spectrum(m, sr)
    tot = F.sum()
    sh = [100 * F[(f >= a) & (f < b)].sum() / tot for a, b in zip(EDGES[:-1], EDGES[1:])]
    a = np.abs(x).max(1)
    hi = np.abs(band(x, 2000, None, order=2)).max(1)
    print("%-22s " % name + " ".join("%6.1f" % v for v in sh) + "   %6.1f   %6.1f   %6.1f" % (todb(a[:240].max() / a.max()), todb(hi.max() / a.max()), todb(a.max() / np.sqrt((x ** 2).mean()))))
