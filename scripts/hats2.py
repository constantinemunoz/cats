"""Precise high-band transient times over the drop. 1 ms envelope of the >7 kHz signal; onset = time the envelope crosses 30% of the local peak."""
import sys, json, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, find_peaks
sr, a = wavfile.read(sys.argv[1]); a = a.astype(np.float32).mean(1) / 32768
t0, t1 = float(sys.argv[2]), float(sys.argv[3])
i0 = int((t0 - 0.3) * sr); seg = a[i0:int((t1 + 0.3) * sr)]
hp = sosfiltfilt(butter(6, 7000, "hp", fs=sr, output="sos"), seg)
env = np.abs(hp)
# 1 ms rms-ish envelope (max over 1 ms), then light smoothing
n = sr // 1000
m = env[:len(env) // n * n].reshape(-1, n).max(1)
ms = np.convolve(m, np.ones(3) / 3, "same")
te = i0 / sr + (np.arange(len(m)) + 0.5) * n / sr
d = np.maximum(np.diff(ms, prepend=ms[0]), 0)
d = np.convolve(d, np.ones(4), "same")
pk, _ = find_peaks(d, height=0.12 * d.max(), distance=45)
BEAT = 60 / 126; G0 = 30.569
hits = []
for p in pk:
    lo = max(0, p - 12); hi = min(len(ms), p + 25)
    peak = ms[p:hi].max(); base = ms[lo:p].min()
    thr = base + 0.3 * (peak - base)
    j = p - 12
    while j < hi and ms[j] < thr: j += 1
    hits.append((float(te[j]), float(peak)))
hits = [h for h in hits if t0 <= h[0] <= t1]
pm = max(h[1] for h in hits)
on = []
for tm, pkv in hits:
    k = (tm - G0) / (BEAT / 2)
    dev = (k - round(k)) * BEAT / 2 * 1000
    tag = "8th" if abs(dev) < 22 else "   "
    if tag == "8th": on.append((round(k), tm))
    print(f"{tm:8.4f} amp {pkv / pm:.2f}  8th#{k:6.2f} {tag} dev {dev:+6.1f} ms")
ks = np.array([k for k, _ in on]); ts = np.array([t for _, t in on])
A = np.polyfit(ks, ts, 1)
print(f"fit: 8th period {A[0] * 1000:.3f} ms (126 BPM = {BEAT / 2 * 1000:.3f}) -> {30 / A[0]:.3f} BPM, 8th#0 at {A[1]:.4f}; residual sd {np.std(ts - np.polyval(A, ks)) * 1000:.1f} ms")
miss = sorted(set(range(0, int(round((t1 - G0) / (BEAT / 2))))) - set(ks.tolist()))
print("8th slots with no hat detected:", miss)
json.dump({"hits": hits, "fit": [float(A[0]), float(A[1])]}, open(sys.argv[4], "w"))
