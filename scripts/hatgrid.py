"""hatgrid.py audio.wav|video.mp4 [drop_frame=449] -> hi-hat onsets in the file vs the frame grid (drop_frame + 7h)/30; also trumpet-slot check"""
import sys, subprocess, io, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, find_peaks
src = sys.argv[1]; F0 = int(sys.argv[2]) if len(sys.argv) > 2 else 449
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", "48000", "-f", "wav", "-"], capture_output=True).stdout
sr, a = wavfile.read(io.BytesIO(raw)); a = a.astype(np.float32) / 32768
hp = sosfiltfilt(butter(6, 7000, "hp", fs=sr, output="sos"), a)
n = sr // 1000
m = np.abs(hp)[:len(hp) // n * n].reshape(-1, n).max(1)
ms = np.convolve(m, np.ones(3) / 3, "same")
d = np.convolve(np.maximum(np.diff(ms, prepend=ms[0]), 0), np.ones(4), "same")
t_drop = F0 / 30
seg = d.copy(); seg[:int((t_drop - 0.05) * 1000)] = 0
pk, _ = find_peaks(seg, height=0.12 * seg.max(), distance=45)
hits = []
for p in pk:
    lo, hi = max(0, p - 12), min(len(ms), p + 25)
    peak, base = ms[p:hi].max(), ms[lo:p].min()
    j = p - 12
    while j < hi and ms[j] < base + 0.3 * (peak - base): j += 1
    hits.append((j + 0.5) / 1000)
dev = []
for h in range(64):
    tg = (F0 + 7 * h) / 30
    near = [x for x in hits if abs(x - tg) < 0.03]
    if near:
        dev.append((min(near, key=lambda x: abs(x - tg)) - tg) * 1000)
dev = np.array(dev)
print(f"{src.split('/')[-1]}: {len(dev)}/64 hats found on the grid; hat minus cut-frame time: mean {dev.mean():+.1f} ms, min {dev.min():+.1f}, max {dev.max():+.1f}, sd {dev.std():.1f}")
