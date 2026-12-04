"""ov_an.py file... : for each audio file print container facts and a description of what is in it
(length, peak, noise floor, events with their times/lengths, brightness), measured from the decoded audio."""
import sys, os, json, subprocess
import numpy as np
SR = 48000
for p in sys.argv[1:]:
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,codec_type,sample_rate,channels:format=format_name,duration",
                         "-of", "json", p], capture_output=True, text=True)
    try:
        j = json.loads(pr.stdout); st = j["streams"]
    except Exception:
        print(os.path.basename(p), "NOT MEDIA"); continue
    if len(st) != 1 or st[0]["codec_type"] != "audio":
        print(os.path.basename(p), "UNEXPECTED STREAMS", [(s["codec_type"], s["codec_name"]) for s in st]); continue
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f64le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
    x = np.frombuffer(r.stdout, np.float64).reshape(-1, 2)
    m = x.mean(1)
    n = int(0.005 * SR)
    e = np.sqrt(np.convolve(m ** 2, np.ones(n) / n, mode="same") + 1e-14)
    edb = 20 * np.log10(e)
    pk = 20 * np.log10(np.abs(x).max() + 1e-9)
    floor = np.percentile(edb, 10)
    thr = max(edb.max() - 22, floor + 10)
    on = edb > thr
    # events: runs above threshold, merged when closer than 60 ms
    idx = np.nonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))[0].reshape(-1, 2)
    ev = []
    for a, b in idx:
        if ev and a - ev[-1][1] < 0.06 * SR:
            ev[-1][1] = b
        else:
            ev.append([a, b])
    F = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    cen = (F * f).sum() / (F.sum() + 1e-12)
    cum = np.cumsum(F) / (F.sum() + 1e-12)
    f10, f90 = f[np.searchsorted(cum, 0.1)], f[np.searchsorted(cum, 0.9)]
    side = 20 * np.log10(np.sqrt(((x[:, 0] - x[:, 1]) ** 2).mean()) / (np.sqrt(((x[:, 0] + x[:, 1]) ** 2).mean()) + 1e-12) + 1e-9)
    evs = " ".join(f"{a / SR:.2f}+{(b - a) / SR * 1000:.0f}ms" for a, b in ev[:12]) + (" ..." if len(ev) > 12 else "")
    print(f"{os.path.basename(p):24s} {st[0]['codec_name']} {len(m) / SR:6.2f}s pk {pk:5.1f} floor {floor:5.0f} dyn {edb.max() - floor:3.0f} cen {cen:5.0f} [{f10:4.0f}-{f90:5.0f}] side {side:4.0f} | {len(ev)} ev: {evs}")
