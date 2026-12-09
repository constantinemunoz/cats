"""alib.py - measuring helpers for the Strudel kit (numpy/scipy only)."""
import os, sys, json, math, struct, subprocess
import numpy as np
from scipy import signal

SR = 48000
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def todb(x):
    return 20 * math.log10(max(float(x), 1e-12))


def read_wav(path):
    """Any WAV -> float64 (n, ch), sample rate. Float32 and PCM 16/24/32 handled directly."""
    b = open(path, "rb").read()
    assert b[:4] == b"RIFF" and b[8:12] == b"WAVE", path
    i, fmt, data = 12, None, None
    while i < len(b) - 8:
        cid, n = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", b[i + 8:i + 24])
            if fmt[0] == 0xFFFE:
                fmt = (struct.unpack("<H", b[i + 32:i + 34])[0],) + fmt[1:]
        if cid == b"data":
            data = b[i + 8:i + 8 + n]
        i += 8 + n + (n & 1)
    tag, ch, sr, _, _, bits = fmt
    if tag == 3 and bits == 32:
        x = np.frombuffer(data, "<f4").astype(np.float64)
    elif tag == 1 and bits == 16:
        x = np.frombuffer(data, "<i2").astype(np.float64) / 32768
    elif tag == 1 and bits == 24:
        a = np.frombuffer(data[:len(data) // 3 * 3], np.uint8).reshape(-1, 3).astype(np.int32)
        v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16)
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        x = v.astype(np.float64) / 8388608
    elif tag == 1 and bits == 32:
        x = np.frombuffer(data, "<i4").astype(np.float64) / 2147483648
    else:
        raise ValueError("unsupported wav %s" % (fmt,))
    return x.reshape(-1, ch), sr


def write_wav24(path, x, sr=SR):
    x = np.asarray(x, np.float64)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    v = np.round(np.clip(x, -1, 1) * 8388607).astype(np.int32)
    raw = np.empty((v.size, 3), np.uint8)
    f = v.reshape(-1)
    raw[:, 0], raw[:, 1], raw[:, 2] = f & 255, (f >> 8) & 255, (f >> 16) & 255
    n = raw.size
    ch = x.shape[1]
    with open(path, "wb") as fh:
        fh.write(b"RIFF" + struct.pack("<I", 36 + n) + b"WAVE")
        fh.write(b"fmt " + struct.pack("<IHHIIHH", 16, 1, ch, sr, sr * ch * 3, ch * 3, 24))
        fh.write(b"data" + struct.pack("<I", n))
        fh.write(raw.tobytes())


def env_rms(x, ms=10.0, sr=SR):
    """RMS envelope (per sample, centred window) of a mono or stereo signal."""
    p = (x ** 2).mean(1) if x.ndim == 2 else x ** 2
    n = max(1, int(ms / 1000 * sr))
    return np.sqrt(np.convolve(p, np.ones(n) / n, mode="same") + 1e-20)


def band(x, lo, hi, sr=SR, order=4):
    if lo and hi:
        sos = signal.butter(order, [lo, hi], "bp", fs=sr, output="sos")
    elif hi:
        sos = signal.butter(order, hi, "lp", fs=sr, output="sos")
    else:
        sos = signal.butter(order, lo, "hp", fs=sr, output="sos")
    return signal.sosfiltfilt(sos, x, axis=0)


def spectrum(m, sr=SR):
    n = max(len(m), 2048)
    w = np.hanning(len(m))
    F = np.abs(np.fft.rfft(m * w, n)) ** 2
    return np.fft.rfftfreq(n, 1 / sr), F


def centroid(m, sr=SR, fmin=20.0):
    if len(m) < 64 or np.abs(m).max() < 1e-7:
        return None
    f, F = spectrum(m, sr)
    s = f >= fmin
    return float((f[s] * F[s]).sum() / (F[s].sum() + 1e-30))


def centroid_at(x, t, win=0.04, sr=SR):
    """Spectral centroid of a window of `win` seconds centred on t (clamped to the file)."""
    m = x.mean(1) if x.ndim == 2 else x
    n = int(win * sr)
    a = int(min(max(t * sr - n / 2, 0), max(len(m) - n, 0)))
    return centroid(m[a:a + n], sr)


def low_share(x, fc=120.0, sr=SR):
    m = x.mean(1) if x.ndim == 2 else x
    f, F = spectrum(m, sr)
    return float(F[f < fc].sum() / (F.sum() + 1e-30))


def share_below(x, fc, sr=SR):
    return low_share(x, fc, sr)


def correlation(x):
    if x.ndim != 2 or x.shape[1] < 2:
        return 1.0
    l, r = x[:, 0], x[:, 1]
    d = math.sqrt(float((l * l).sum() * (r * r).sum()))
    return float((l * r).sum() / d) if d > 1e-20 else 1.0


def f0_peak(m, lo, hi, sr=SR):
    """Strongest spectral peak between lo and hi Hz, parabolic interpolation (long zero-padded FFT)."""
    if len(m) < 256 or np.abs(m).max() < 1e-7:
        return None
    n = 1 << int(math.ceil(math.log2(max(len(m) * 8, 1 << 17))))
    F = np.abs(np.fft.rfft(m * np.hanning(len(m)), n))
    f = np.fft.rfftfreq(n, 1 / sr)
    s = np.nonzero((f >= lo) & (f <= hi))[0]
    k = s[int(np.argmax(F[s]))]
    if 0 < k < len(F) - 1:
        a, b, c = np.log(F[k - 1] + 1e-30), np.log(F[k] + 1e-30), np.log(F[k + 1] + 1e-30)
        k = k + 0.5 * (a - c) / (a - 2 * b + c)
    return float(k * sr / n)


def f0_track(x, lo, hi, win=0.06, hop=0.01, sr=SR):
    """(times, Hz, level) of the strongest peak between lo and hi over time."""
    m = x.mean(1) if x.ndim == 2 else x
    n, h = int(win * sr), int(hop * sr)
    ts, fs, ls = [], [], []
    for a in range(0, max(len(m) - n, 1), h):
        seg = m[a:a + n]
        ts.append((a + n / 2) / sr)
        fs.append(f0_peak(seg, lo, hi, sr) or 0.0)
        ls.append(float(np.sqrt((seg ** 2).mean())))
    return np.array(ts), np.array(fs), np.array(ls)


def note_of(hz):
    midi = 69 + 12 * math.log2(hz / 440.0)
    k = int(round(midi))
    return NOTE[k % 12] + str(k // 12 - 1), round(100 * (midi - k), 1)


def hz_of(name):
    n = name.strip().lower().replace("s", "#")
    pc = {"c": 0, "c#": 1, "db": 1, "d": 2, "d#": 3, "eb": 3, "e": 4, "f": 5, "f#": 6, "gb": 6, "g": 7, "g#": 8, "ab": 8, "a": 9, "a#": 10, "bb": 10, "b": 11}
    i = 2 if len(n) > 2 and n[1] in "#b" else 1
    return 440.0 * 2 ** ((pc[n[:i]] + 12 * (int(n[i:]) + 1) - 69) / 12)


def true_peak(x, over=4):
    return float(np.abs(signal.resample_poly(x, over, 1, axis=0)).max())


def pan_position(x, ms=20.0, sr=SR):
    """Per-sample pan estimate -1 (left) .. +1 (right) from the channel RMS envelopes."""
    n = max(1, int(ms / 1000 * sr))
    k = np.ones(n) / n
    l = np.sqrt(np.convolve(x[:, 0] ** 2, k, "same") + 1e-20)
    r = np.sqrt(np.convolve(x[:, 1] ** 2, k, "same") + 1e-20)
    return (r - l) / (r + l)


def lufs_ffmpeg(path):
    """Integrated loudness by ffmpeg's ebur128 (None when the file is too short for a 400 ms block)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    out = r.stderr
    k = out.rfind("Integrated loudness")
    if k < 0:
        return None
    for line in out[k:].splitlines():
        if line.strip().startswith("I:"):
            v = line.split()[1]
            try:
                v = float(v)
            except ValueError:
                return None
            return v if v > -69.9 else None
    return None
