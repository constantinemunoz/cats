"""spec.py out.jpg a.wav[@t0-t1] ...  spectrograms (0-12 kHz, 70 dB range) with the waveform under each, same time scale per tile."""
import sys, subprocess
import numpy as np, cv2
SR = 48000
tiles = []
for a in sys.argv[2:]:
    path, _, rng = a.partition("@")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.float32)
    t0 = 0.0
    if rng:
        t0, t1 = [float(v) for v in rng.split("-")]
        x = x[int(t0 * SR):int(t1 * SR)]
    nf, hop = 1024, 96
    w = np.hanning(nf)
    fr = np.lib.stride_tricks.sliding_window_view(np.pad(x, (nf // 2, nf // 2)), nf)[::hop] * w
    S = 20 * np.log10(np.abs(np.fft.rfft(fr, axis=1))[:, :256].T + 1e-6)
    S = np.clip((S - S.max() + 70) / 70, 0, 1)[::-1]
    img = cv2.applyColorMap((S * 255).astype(np.uint8), cv2.COLORMAP_MAGMA)
    W = max(200, int(len(x) / SR * 900))
    img = cv2.resize(img, (W, 256), interpolation=cv2.INTER_AREA)
    wav = np.full((90, W, 3), 20, np.uint8)
    env = np.abs(x)
    for i in range(W):
        seg = env[int(i * len(x) / W):int((i + 1) * len(x) / W) + 1]
        h = int(min(1.0, seg.max() if len(seg) else 0) * 88)
        wav[89 - h:, i] = (120, 220, 120)
    for k in range(int(len(x) / SR * 30) + 1):                      # frame ticks (30 fps)
        xk = int(k / 30 * SR * W / len(x))
        cv2.line(wav, (xk, 0), (xk, 6), (255, 255, 255), 1)
    tile = np.concatenate([img, wav], 0)
    cv2.putText(tile, f"{path.split('/')[-1]} {rng} pk {np.abs(x).max():.2f} {len(x) / SR:.2f}s", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
    tiles.append(tile)
rows, cur, wsum = [], [], 0
for t in tiles:
    if wsum + t.shape[1] > 2400 and cur:
        rows.append(cur); cur, wsum = [], 0
    cur.append(t); wsum += t.shape[1] + 6
rows.append(cur)
Wm = max(sum(t.shape[1] + 6 for t in r) for r in rows)
out = []
for r in rows:
    line = np.concatenate([np.pad(t, ((0, 0), (0, 6), (0, 0))) for t in r], 1)
    out.append(np.pad(line, ((0, 6), (0, Wm - line.shape[1]), (0, 0))))
cv2.imwrite(sys.argv[1], np.concatenate(out, 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("wrote", sys.argv[1])
