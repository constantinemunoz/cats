"""sync.py song44.wav render.wav expected_start  -> actual song time of the render's audio start (cross-correlation)"""
import sys, numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve
sr, a = wavfile.read(sys.argv[1]); _, b = wavfile.read(sys.argv[2])
a = a.astype(np.float32).mean(1); b = b.astype(np.float32).mean(1)
exp = float(sys.argv[3])
for t0, n in ((1.0, 6.0), (16.0, 8.0), (24.0, 6.0)):
    seg = b[int(t0 * sr):int((t0 + n) * sr)]
    lo = int((exp + t0 - 0.5) * sr); ref = a[lo:lo + len(seg) + sr]
    c = fftconvolve(ref, seg[::-1], mode="valid")
    k = int(np.argmax(c))
    print(f"render t={t0:5.1f}s matches song t={(lo + k) / sr:.4f}  => render 0 = song {(lo + k) / sr - t0:.4f}  (expected {exp}, error {((lo + k) / sr - t0 - exp) * 1000:+.1f} ms)")
