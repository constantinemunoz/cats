"""ov_tr.py file[@t0-t1] ... : transient times (ms, level dB re file peak) and band levels (sub<90, low 90-300, mid 300-2k, hi 2k-6k, air 6k+) of each."""
import sys, subprocess
import numpy as np
SR = 48000
for a in sys.argv[1:]:
    p, _, rng = a.partition("@")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f64le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.float64)
    t0 = 0.0
    if rng:
        t0, t1 = [float(v) for v in rng.split("-")]
        x = x[int(t0 * SR):int(t1 * SR)]
    n = int(0.002 * SR)
    e = np.sqrt(np.convolve(x ** 2, np.ones(n) / n, mode="same") + 1e-14)
    pk = e.max()
    tr, last = [], -1e9
    for i in np.argsort(-e):
        if e[i] < pk * 10 ** (-14 / 20):
            break
        if all(abs(i - j) > 0.012 * SR for j, _ in tr):
            tr.append((i, e[i]))
        if len(tr) >= 14:
            break
    tr.sort()
    F = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    tot = F.sum() + 1e-20
    bands = [10 * np.log10(F[(f >= lo) & (f < hi)].sum() / tot + 1e-12) for lo, hi in ((0, 90), (90, 300), (300, 2000), (2000, 6000), (6000, 24000))]
    above = np.nonzero(e > pk * 10 ** (-30 / 20))[0]
    print(f"{p.split('/')[-1]:24s}{rng:10s} span {t0 + above[0] / SR:.3f}-{t0 + above[-1] / SR:.3f}s  bands " + " ".join(f"{b:5.1f}" for b in bands)
          + "  | " + " ".join(f"{(t0 + i / SR) * 1000:.0f}({20 * np.log10(v / pk):.0f})" for i, v in tr))
