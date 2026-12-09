"""music_analysis.py music.wav out.json
Tempo, time of bar 1 beat 1, and key / tonal centre of the music excerpt, measured from the file.
"""
import sys, json, math, subprocess
import numpy as np
from scipy import signal

SR = 48000
src, out = sys.argv[1], sys.argv[2]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "f64le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
x2 = np.frombuffer(raw, np.float64).reshape(-1, 2)
x = x2.mean(1)
N = len(x)
R = {"file": src, "seconds": N / SR}


def onset_times(sig, lo, hi, t0, t1, rel=0.15, mindist=0.09):
    """Onset times (s) of a band: 1 ms peak envelope, positive slope, 30 % rise point of each attack."""
    if hi:
        sos = signal.butter(6, [lo, hi], "bp", fs=SR, output="sos") if lo else signal.butter(6, hi, "lp", fs=SR, output="sos")
    else:
        sos = signal.butter(6, lo, "hp", fs=SR, output="sos")
    b = signal.sosfiltfilt(sos, sig)
    n = SR // 1000
    m = np.abs(b)[:len(b) // n * n].reshape(-1, n).max(1)
    ms = np.convolve(m, np.ones(3) / 3, "same")
    d = np.convolve(np.maximum(np.diff(ms, prepend=ms[0]), 0), np.ones(4), "same")
    seg = d.copy()
    seg[:int(t0 * 1000)] = 0
    seg[int(t1 * 1000):] = 0
    pk, _ = signal.find_peaks(seg, height=rel * seg.max(), distance=int(mindist * 1000))
    hits = []
    for p in pk:
        lo_, hi_ = max(0, p - 12), min(len(ms), p + 25)
        peak, base = ms[p:hi_].max(), ms[lo_:p].min()
        j = max(0, p - 12)
        while j < hi_ and ms[j] < base + 0.3 * (peak - base):
            j += 1
        hits.append((j + 0.5) / 1000)
    return np.array(hits)


def fit_grid(hits, period0, span=0.02):
    """Least-squares period and phase of a regular grid through onset times (robust: only hits within 25 ms of the grid)."""
    best = None
    for per in np.linspace(period0 * (1 - span), period0 * (1 + span), 801):
        ph = np.angle(np.exp(2j * np.pi * hits / per).mean()) / (2 * np.pi) * per
        k = np.round((hits - ph) / per)
        r = hits - (ph + k * per)
        score = (np.abs(r) < 0.02).sum() - 5 * np.abs(r[np.abs(r) < 0.02]).mean()
        if best is None or score > best[0]:
            best = (score, per, ph)
    _, per, ph = best
    for _ in range(5):
        k = np.round((hits - ph) / per)
        r = hits - (ph + k * per)
        ok = np.abs(r) < 0.02
        A = np.stack([k[ok], np.ones(ok.sum())], 1)
        per, ph = np.linalg.lstsq(A, hits[ok], rcond=None)[0]
    k = np.round((hits - ph) / per)
    r = hits - (ph + k * per)
    ok = np.abs(r) < 0.02
    return float(per), float(ph), int(ok.sum()), float(r[ok].std() * 1000), int(len(hits))


# ---------------------------------------------------------------- tempo from the hi-hats of the second half (eighth notes)
hats = onset_times(x, 7000, None, 15.0, 31.0)
per8, ph8, nfit, sd, ntot = fit_grid(hats, 7.14 / 30)
bpm = 60 / (2 * per8)
bar = 8 * per8
R["hats"] = dict(found=ntot, on_grid=nfit, eighth_note_s=round(per8, 6), residual_sd_ms=round(sd, 2))
# kicks / low band in the second half for a second estimate
kicks = onset_times(x, 0, 150, 15.0, 31.0, rel=0.25, mindist=0.15)
if len(kicks) > 6:
    perk, phk, nk, sdk, nkt = fit_grid(kicks, 2 * per8, span=0.01)
    R["kicks"] = dict(found=nkt, on_grid=nk, beat_s=round(perk, 6), bpm=round(60 / perk, 3), residual_sd_ms=round(sdk, 2), first=[round(float(v), 4) for v in kicks[:6]])
# broadband onsets over the whole piece: a third estimate that includes the intro hits
allo = onset_times(x, 200, 6000, 0.0, 31.0, rel=0.2, mindist=0.2)
per_b, ph_b, nb, sdb, nbt = fit_grid(allo, bar / 2, span=0.01)
R["broadband_half_bar"] = dict(found=nbt, on_grid=nb, half_bar_s=round(per_b, 6), bpm=round(60 / (per_b / 2), 3), residual_sd_ms=round(sdb, 2))

# ---------------------------------------------------------------- where the bars start: the drop (strongest low+broad onset near 15.27 s)
env_n = SR // 1000
full = np.abs(x)[:N // env_n * env_n].reshape(-1, env_n).max(1)
lowb = signal.sosfiltfilt(signal.butter(4, 200, "lp", fs=SR, output="sos"), x)
lowe = np.abs(lowb)[:N // env_n * env_n].reshape(-1, env_n).max(1)
# hat grid phase -> candidates for the downbeat; the drop is the grid line nearest 15.267 s
k_drop = round((458 / 30 - ph8) / per8)
t_drop_grid = ph8 + k_drop * per8
# measured onset of the drop itself
seg = slice(int((458 / 30 - 0.08) * 1000), int((458 / 30 + 0.08) * 1000))
d = np.diff(np.convolve(full, np.ones(3) / 3, "same"))
t_drop_onset = (seg.start + int(np.argmax(d[seg]))) / 1000
bar1 = t_drop_grid - 8 * bar
R["tempo"] = dict(bpm=round(bpm, 4), bar_s=round(bar, 6), beat_s=round(bar / 4, 6), eighth_s=round(per8, 6), cps_one_bar_per_cycle=round(1 / bar, 6),
                  bar_frames_30fps=round(bar * 30, 4))
R["bars"] = dict(drop_on_hat_grid_s=round(t_drop_grid, 4), drop_broadband_onset_s=round(t_drop_onset, 4), drop_frame_30fps=round(t_drop_grid * 30, 2),
                 bar1_beat1_s=round(bar1, 4), bar1_beat1_frame=round(bar1 * 30, 2),
                 bar_lines_s=[round(bar1 + i * bar, 4) for i in range(17)], bar_lines_frames=[round((bar1 + i * bar) * 30, 2) for i in range(17)])
# intro hits against the extrapolated bar grid
intro = onset_times(x, 300, 5000, 0.0, 15.2, rel=0.3, mindist=0.4)
R["intro_onsets_s"] = [round(float(v), 3) for v in intro]
R["intro_onsets_vs_half_bar_grid_ms"] = [round(float((v - bar1) - round((v - bar1) / (bar / 2)) * (bar / 2)) * 1000, 1) for v in intro]

# ---------------------------------------------------------------- key: chroma with tuning estimate, Krumhansl profiles, plus the bass notes
def chroma_of(sig, t0, t1, fmin=55.0, fmax=5000.0, nfft=16384):
    seg = sig[int(t0 * SR):int(t1 * SR)]
    f, t, Z = signal.stft(seg, SR, nperseg=nfft, noverlap=nfft * 3 // 4, window="hann")
    P = np.abs(Z) ** 2
    sel = (f >= fmin) & (f <= fmax)
    return f[sel], P[sel].mean(1), P[sel]


f, P, Pt = chroma_of(x, 0, N / SR)
# tuning: weighted circular mean of the deviation of spectral peaks from the equal-tempered grid (A440)
pk, _ = signal.find_peaks(P, height=P.max() * 1e-4)
dev = 12 * np.log2(f[pk] / 440.0)
dev = dev - np.round(dev)
w = np.sqrt(P[pk])
tune = float(np.angle((w * np.exp(2j * np.pi * dev)).sum()) / (2 * np.pi))          # semitones
R["tuning"] = dict(cents_from_A440=round(100 * tune, 1), a4_hz=round(440 * 2 ** (tune / 12), 2), concentration=round(float(np.abs((w * np.exp(2j * np.pi * dev)).sum()) / w.sum()), 3))
names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def chroma_vec(f, P, tune, power=0.5):
    pc = (np.round(12 * np.log2(f / 440.0) - tune).astype(int) + 9) % 12
    c = np.zeros(12)
    np.add.at(c, pc, P ** power)
    return c / c.sum()


KS_MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KS_MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def keys(c):
    res = []
    for i in range(12):
        res.append((float(np.corrcoef(c, np.roll(KS_MAJ, i))[0, 1]), names[i] + " major"))
        res.append((float(np.corrcoef(c, np.roll(KS_MIN, i))[0, 1]), names[i] + " minor"))
    return sorted(res, reverse=True)


R["key"] = {}
for label, t0, t1 in (("whole", 0, N / SR), ("intro", 0, 15.2), ("drop_section", 15.3, 31.0)):
    f_, P_, _ = chroma_of(x, t0, t1)
    c = chroma_vec(f_, P_, tune)
    ks = keys(c)
    R["key"][label] = dict(chroma={names[i]: round(float(c[i]), 3) for i in range(12)}, best=[(k, round(r, 3)) for r, k in ks[:4]])

# bass: strongest spectral peaks 30-130 Hz in the drop section, by time (which notes the bass plays and for how long)
nfft = 32768
seg = x[int(15.2 * SR):]
fb, tb, Zb = signal.stft(seg, SR, nperseg=nfft, noverlap=nfft - 2048, window="hann")
sel = (fb >= 28) & (fb <= 130)
Pb = np.abs(Zb[sel]) ** 2
fbs = fb[sel]
tot = Pb.mean(1)
pkb, _ = signal.find_peaks(tot, height=tot.max() * 0.03)
bass = []
for p in pkb:
    # parabolic interpolation for the frequency
    a, b_, c_ = np.log(tot[p - 1] + 1e-30), np.log(tot[p] + 1e-30), np.log(tot[p + 1] + 1e-30)
    off = 0.5 * (a - c_) / (a - 2 * b_ + c_)
    fr = fbs[p] + off * (fbs[1] - fbs[0])
    midi = 69 + 12 * math.log2(fr / 440)
    bass.append(dict(hz=round(float(fr), 2), note=names[int(round(midi)) % 12] + str(int(round(midi)) // 12 - 1), cents=round(100 * (midi - round(midi)), 1), rel_db=round(10 * math.log10(tot[p] / tot.max()), 1)))
R["bass_peaks_drop_section"] = sorted(bass, key=lambda b: -b["rel_db"])[:8]
# per-frame dominant bass pitch class -> histogram over time
dom = fbs[np.argmax(Pb, 0)]
lvl = Pb.max(0)
ok = lvl > lvl.max() * 0.02
pcs = (np.round(12 * np.log2(dom[ok] / 440.0) - tune).astype(int) + 9) % 12
hist = np.bincount(pcs, minlength=12) / max(1, ok.sum())
R["bass_dominant_pitch_class_share_of_time"] = {names[i]: round(float(hist[i]), 3) for i in range(12) if hist[i] > 0.01}
# same for the intro (lowest strong partials 40-300 Hz)
seg = x[:int(15.2 * SR)]
fb, tb, Zb = signal.stft(seg, SR, nperseg=nfft, noverlap=nfft - 2048, window="hann")
sel = (fb >= 28) & (fb <= 130)
Pb = np.abs(Zb[sel]) ** 2
tot = Pb.mean(1)
pkb, _ = signal.find_peaks(tot, height=tot.max() * 0.05)
R["bass_peaks_intro"] = sorted([dict(hz=round(float(fb[sel][p]), 2), note=names[int(round(69 + 12 * math.log2(fb[sel][p] / 440))) % 12], rel_db=round(10 * math.log10(tot[p] / tot.max()), 1)) for p in pkb], key=lambda b: -b["rel_db"])[:6]
# last note / sustained ending
json.dump(R, open(out, "w"), indent=1)
print(json.dumps(R, indent=1))
