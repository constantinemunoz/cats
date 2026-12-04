"""hats.py song44.wav t0 t1 -> onset times per band (hat 7-16k, snare/clap 1.5-5k, kick/808 30-120 Hz) with fine resolution"""
import sys, numpy as np
from scipy.io import wavfile
from scipy.signal import stft, find_peaks
sr, a = wavfile.read(sys.argv[1]); a = a.astype(np.float32).mean(1) / 32768
t0, t1 = float(sys.argv[2]), float(sys.argv[3])
seg = a[int((t0 - 0.5) * sr):int((t1 + 0.5) * sr)]
N, HOP = 512, 64
f, t, Z = stft(seg, sr, nperseg=N, noverlap=N - HOP, window="hann", padded=False, boundary=None)
t = t + t0 - 0.5
M = np.abs(Z)
def flux(lo, hi):
    b = np.log1p(200 * M[(f >= lo) & (f < hi)])
    d = np.maximum(b[:, 1:] - b[:, :-1], 0).sum(0)
    return np.concatenate([[0], d])
BEAT = 60 / 126
out = {}
for name, lo, hi, thr in (("hat", 7000, 16000, 0.30), ("mid", 1500, 5000, 0.35), ("low", 30, 130, 0.35)):
    if name == "low":
        N2, H2 = 4096, 128
        f2, t2, Z2 = stft(seg, sr, nperseg=N2, noverlap=N2 - H2, window="hann", padded=False, boundary=None)
        t2 = t2 + t0 - 0.5; b = np.log1p(200 * np.abs(Z2)[(f2 >= lo) & (f2 < hi)])
        d = np.concatenate([[0], np.maximum(b[:, 1:] - b[:, :-1], 0).sum(0)]); tt = t2
    else:
        d = flux(lo, hi); tt = t
    d = d / d.max()
    pk, pr = find_peaks(d, height=thr, distance=int(0.05 * sr / (HOP if name != "low" else 128)))
    out[name] = [(float(tt[p]), float(d[p])) for p in pk if t0 <= tt[p] <= t1]
G0 = 30.569
for name in ("hat", "mid", "low"):
    print("==", name, len(out[name]))
    for tm, h in out[name]:
        k = (tm - G0) / (BEAT / 4)        # 16th-note index
        print(f"  {tm:8.4f}  s={h:.2f}  16th#{k:7.2f}  dev {((k - round(k)) * BEAT / 4) * 1000:+6.1f} ms")
import json
json.dump(out, open(sys.argv[4], "w"))
