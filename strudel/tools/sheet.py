"""sheet.py out.png title file1.wav [file2.wav ...] [--cols N] [--lead-from-json] [--sync name=ms,...]
Labelled contact sheet: for every file a waveform strip (L above, R below) and a log-frequency spectrogram (30 Hz - 22 kHz, 80 dB range).
Raw renders in render/ are shown from cycle 0 (the pre-roll is removed using the render's json)."""
import sys, os, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import read_wav, env_rms, todb


def spec_img(m, sr, fmin=30.0, fmax=22000.0, nbins=220, tcols=420):
    """Log-frequency spectrogram: short windows for the highs, long for the lows (two STFTs merged)."""
    out = np.full((nbins, tcols), -200.0)
    fcs = np.geomspace(fmin, fmax, nbins)
    dur = len(m) / sr
    tt = (np.arange(tcols) + 0.5) / tcols * dur
    nlow = 8192 if len(m) > 0.9 * sr else 4096 if len(m) > 0.4 * sr else 2048      # short files: shorter window for the lows (less smearing in time)
    for nfft, flo, fhi in ((nlow, 0, 300), (2048, 300, 2500), (512, 2500, 1e9)):
        if len(m) < nfft:
            mm = np.concatenate([m, np.zeros(nfft - len(m))])
        else:
            mm = m
        hop = max(16, min(nfft // 8, int(len(mm) / tcols) or 16))
        f, t, Z = signal.stft(mm, sr, window="hann", nperseg=nfft, noverlap=nfft - hop, boundary="zeros", padded=True)
        P = 20 * np.log10(np.abs(Z) * 2 * math.sqrt(nfft / 2048.0) + 1e-10)   # dB; scaled so that noise reads the same in all three window lengths
        ti = np.clip(np.searchsorted(t, tt), 0, len(t) - 1)
        for bi, fc in enumerate(fcs):
            if not (flo <= fc < fhi):
                continue
            # band of +-1/2 bin width in log frequency, at least one FFT bin
            lo, hi = fc * (fcs[1] / fcs[0]) ** -0.5, fc * (fcs[1] / fcs[0]) ** 0.5
            k0, k1 = int(np.floor(lo / (sr / nfft))), int(np.ceil(hi / (sr / nfft)))
            k1 = max(k1, k0 + 1)
            out[bi] = P[k0:k1 + 1, :].max(0)[ti]
    return out, fcs, dur


def main():
    args = sys.argv[1:]
    cols, syncs = 3, {}
    if "--cols" in args:
        i = args.index("--cols")
        cols = int(args[i + 1])
        del args[i:i + 2]
    if "--sync" in args:
        i = args.index("--sync")
        syncs = json.load(open(args[i + 1]))
        del args[i:i + 2]
    out, title, files = args[0], args[1], args[2:]
    rows = int(math.ceil(len(files) / cols))
    H = rows * 2.75 + 0.45
    fig = plt.figure(figsize=(cols * 5.3, H), dpi=100)
    fig.suptitle(title, fontsize=11, y=1 - 0.12 / H)
    outer = fig.add_gridspec(rows, cols, hspace=0.32, wspace=0.13, left=0.04, right=0.995, top=1 - 0.6 / H, bottom=0.25 / H)
    for k, path in enumerate(files):
        r, c = divmod(k, cols)
        x, sr = read_wav(path)
        mj = path[:-4] + ".json"
        if os.path.basename(os.path.dirname(os.path.abspath(path))) == "render" and os.path.exists(mj):
            x = x[json.load(open(mj))["meta"]["lead_samples"]:]
        if x.shape[1] == 1:
            x = np.repeat(x, 2, 1)
        name = os.path.basename(path)[:-4]
        t = np.arange(len(x)) / sr * 1000
        inner = outer[r, c].subgridspec(2, 1, height_ratios=[1, 3.6], hspace=0.03)
        ax = fig.add_subplot(inner[0])
        step = max(1, len(x) // 4000)
        pk = max(np.abs(x).max(), 1e-9)
        ax.plot(t[::step], x[::step, 0] / pk * 0.5 + 0.5, lw=0.4, color="#1f77b4")
        ax.plot(t[::step], x[::step, 1] / pk * 0.5 - 0.5, lw=0.4, color="#d62728")
        ax.set_ylim(-1.05, 1.05)
        ax.set_xlim(0, t[-1])
        ax.set_yticks([])
        ax.set_xticks([])
        ax.set_title("%s   %.0f ms   peak %.1f dBFS   (L blue / R red)" % (name, t[-1], todb(pk)), fontsize=8, pad=2)
        img, fcs, dur = spec_img(x.mean(1), sr)
        ax2 = fig.add_subplot(inner[1])
        top = max(img.max(), -60)
        ax2.imshow(img, origin="lower", aspect="auto", extent=[0, dur * 1000, 0, len(fcs)], vmin=top - 80, vmax=top, cmap="magma", interpolation="nearest")
        ticks = [30, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 16000]
        ax2.set_yticks([np.log(f / fcs[0]) / np.log(fcs[-1] / fcs[0]) * len(fcs) for f in ticks])
        ax2.set_yticklabels(["30", "60", "120", "250", "500", "1k", "2k", "4k", "8k", "16k"], fontsize=6)
        ax2.tick_params(axis="x", labelsize=6, pad=1)
        s = syncs.get(name)
        if s is not None:
            for a in (ax, ax2):
                a.axvline(s, color="#00e5ff", lw=0.8, ls="--")
    fig.savefig(out, dpi=100)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    main()
