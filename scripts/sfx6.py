"""sfx6.py edl.json music.wav out_dir [custom_dir]
Sound design for the v6 edit. Every sound is placed on the frame grid straight from the EDL, so it moves with the cut:
  intro cut            -> camera shutter
  whip pan             -> whoosh that travels the way the picture slides
  big whip into drop   -> riser + long whoosh
  impact frames        -> shutter + sub hit (the body check gets a heavier one), with a short suck-in before it
  3D freeze            -> shutter + soft thump (the frame is "taken")
  clone trail          -> shutter burst, one per clone
  roto fade            -> airy swell
  speed-ramp lurch     -> small swish
Writes out_dir/mix.wav (music + effects, limited), out_dir/sfx_stem.wav (effects only, same length) and
out_dir/oneshots/*.wav. Files custom_dir/<name>.wav or <name>__1.wav, <name>__2.wav, ... (shutter, shutter_big, burstframe,
whoosh, whoosh_big, swish, impact, impact_hit, thump, riser, suck, swell) replace the built-in sound of that name; several
variants are rotated, each instance a hair different in speed. The built-in sounds are synthesised (noise, resonators,
sweeps) and are only used for names that have no file.
"""
import sys, os, json, math, subprocess
import numpy as np

SR, FPS = 48000, 30
MUSIC_GAIN = 10 ** (-2.0 / 20)        # 2 dB of room for the effects
CEIL = 10 ** (-1.0 / 20)


def rs(seed):
    return np.random.RandomState(seed % (2 ** 31))


def db(x):
    return 10 ** (x / 20)


def band_noise(n, lo, hi, seed, tilt=0.0):
    """Unit-RMS noise, flat from lo to hi (raised-cosine edges, half an octave), tilt in dB/octave around 1 kHz."""
    n2 = max(n, 256)
    X = np.fft.rfft(rs(seed).standard_normal(n2))
    lf = np.log2(np.maximum(np.fft.rfftfreq(n2, 1 / SR), 1.0))
    a = np.clip((lf - np.log2(lo) + 0.25) / 0.5, 0, 1)
    b = np.clip((np.log2(hi) + 0.25 - lf) / 0.5, 0, 1)
    w = np.sin(a * np.pi / 2) ** 2 * np.sin(b * np.pi / 2) ** 2
    if tilt:
        w = w * 10 ** (tilt * (lf - np.log2(1000)) / 20)
    y = np.fft.irfft(X * w, n2)[:n]
    return y / (np.sqrt((y ** 2).mean()) + 1e-12)


def fftconv(x, h):
    n = len(x) + len(h) - 1
    N = 1 << int(np.ceil(np.log2(n)))
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(h, N), N)[:n]


def norm(x, peak=1.0):
    return x * (peak / (np.abs(x).max() + 1e-12))


def stereo(x):
    return x if x.ndim == 2 else np.stack([x, x], 1)


def pan(x, p):
    """Equal-power pan of a stereo signal, p in -1..1 (number or per-sample array)."""
    a = (np.asarray(p, np.float64) + 1) * np.pi / 4
    out = stereo(x).copy()
    out[:, 0] *= np.cos(a) * math.sqrt(2)
    out[:, 1] *= np.sin(a) * math.sqrt(2)
    return out


def room(x, seed, rt=0.16, wet=-21.0, lo=250, hi=7000):
    """Small room: a few early reflections and a short diffuse tail, different left and right."""
    x = stereo(x)
    n = int(rt * 2.2 * SR)
    t = np.arange(n) / SR
    out = np.zeros((len(x) + n, 2))
    out[:len(x)] = x
    for c in range(2):
        ir = band_noise(n, lo, hi, seed * 13 + c) * np.exp(-t * 6.9 / rt)
        ir[:int(0.004 * SR)] = 0
        r = rs(seed * 17 + c)
        for _ in range(5):
            ir[int(r.uniform(0.005, 0.03) * SR)] += r.uniform(2, 5) * r.choice([-1, 1])
        ir /= np.sqrt((ir ** 2).sum())
        w = fftconv(x[:, c], ir)[:len(out)]
        out[:len(w), c] += db(wet) * w
    return out


# ------------------------------------------------------------------ camera shutter
def clack(seed, pitch=1.0, dur=0.085, body=1.0):
    """One mechanical event: a few micro-impacts within some milliseconds ringing a set of short metal/plastic modes."""
    r = rs(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    freqs = np.exp(r.uniform(np.log(420), np.log(7800), 18)) * pitch
    taus = 0.0085 * (1000 / freqs) ** 0.6 * r.uniform(0.6, 1.4, 18)
    amps = r.uniform(0.35, 1.0, 18) * (freqs / 1800) ** 0.30
    phs = r.uniform(0, 2 * np.pi, 18)
    hits = [(0.0, 1.0)] + [(r.uniform(0.0012, 0.0085), r.uniform(0.22, 0.5)) for _ in range(3)]
    grit = band_noise(n, 1800, 11000, seed + 5, tilt=0.0)
    y = np.zeros(n)
    for t0, a in hits:
        i0 = int(t0 * SR)
        tt = t[:n - i0]
        ring = (amps[:, None] * np.exp(-tt[None] / taus[:, None]) * np.sin(2 * np.pi * freqs[:, None] * tt[None] + phs[:, None])).sum(0)
        y[i0:] += a * (ring / 6.0 + 0.75 * grit[:n - i0] * np.exp(-tt / 0.0035))
    y += body * 0.22 * np.exp(-t / 0.014) * np.sin(2 * np.pi * 250 * pitch * t) * np.clip(t / 0.0015, 0, 1)  # a little body
    y *= np.clip((dur - t) / 0.01, 0, 1)
    return y


def shutter(seed, burst=False):
    """Focal-plane shutter: mirror/first curtain, a small tick, second curtain/mirror return, a breath of motor."""
    r = rs(seed * 101 + 3)
    n = int(0.30 * SR)
    y = np.zeros(n)

    def put(t0, x, a):
        i = int(t0 * SR)
        y[i:i + len(x)] += a * x[:n - i]
    gap = r.uniform(0.036, 0.044) if burst else r.uniform(0.058, 0.070)
    p = r.uniform(0.96, 1.05)
    put(0.0, clack(seed * 7 + 1, 1.08 * p), 0.80)
    if not burst:
        put(0.5 * gap - 0.003, clack(seed * 7 + 2, 1.7 * p, dur=0.03, body=0.0), 0.20)
    put(gap, clack(seed * 7 + 3, 0.90 * p, body=1.3), 1.0)
    m = int(0.045 * SR)                                            # motor / spring: a short ratchet after the second event
    tm = np.arange(m) / SR
    whirr = band_noise(m, 900, 4200, seed + 9) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 230 * tm))) * np.exp(-tm / 0.016)
    put(gap + 0.012, whirr, 0.10)
    return norm(room(y, seed, rt=0.14, wet=-22))


def shutter_burst(seed, count=4, step=0.1):
    n = int((count * step + 0.4) * SR)
    out = np.zeros((n, 2))
    for i in range(count):
        s = shutter(seed + 11 * i, burst=True) * (1.0 - 0.07 * i)
        k = int(i * step * SR)
        out[k:k + len(s)] += s[:n - k]
    return norm(out)


# ------------------------------------------------------------------ whooshes
BANDS = [170 * 2 ** (k * 0.5) for k in range(12)]


def sweep_noise(n, lc, env, seed, width=1.05, side=0.6, tilt=0.0):
    """Noise whose centre (lc = log2 Hz per sample) moves: a bank of half-octave bands crossfaded along lc."""
    out = np.zeros((n, 2))
    for k, fc in enumerate(BANDS):
        w = np.exp(-0.5 * ((np.log2(fc) - lc) / width) ** 2) * 10 ** (tilt * (np.log2(fc) - np.log2(1000)) / 20)
        if w.max() < 1e-3:
            continue
        m = band_noise(n, fc / 2 ** 0.25, fc * 2 ** 0.25, seed * 31 + k)
        s = band_noise(n, fc / 2 ** 0.25, fc * 2 ** 0.25, seed * 31 + k + 400)
        out[:, 0] += (m + side * s) * w
        out[:, 1] += (m - side * s) * w
    return out * env[:, None]


def flange(x, d0, d1, d2, tp, mix=0.65):
    """Short moving delay (ms) mixed back in: the 'air being cut' colour of a pass-by."""
    n = len(x)
    t = np.arange(n) / n
    d = np.where(t < tp, d0 + (d1 - d0) * np.clip(t / tp, 0, 1) ** 1.3, d1 + (d2 - d1) * np.clip((t - tp) / (1 - tp), 0, 1) ** 0.8) * SR / 1000
    idx = np.arange(n) - d
    out = x.copy()
    for c in range(2):
        out[:, c] += mix * np.interp(idx, np.arange(n), x[:, c], left=0)
    return out


def whoosh(seed, dur=0.46, tp=0.56, f=(260, 2600, 700), direction=1, depth=0.75, rise=2.4, fall=0.30):
    """Pass-by whoosh. tp = where the peak sits (0..1). direction +1: left to right."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    T = tp * dur
    env = np.where(t < T, np.clip(t / T, 0, 1) ** rise, np.exp(-np.clip(t - T, 0, None) / (fall * (dur - T))))
    env *= np.clip((dur - t) / 0.04, 0, 1)
    l0, l1, l2 = np.log2(f[0]), np.log2(f[1]), np.log2(f[2])
    lc = np.where(t < T, l0 + (l1 - l0) * np.clip(t / T, 0, 1) ** 1.4, l1 + (l2 - l1) * np.clip((t - T) / (dur - T), 0, 1) ** 0.7)
    y = sweep_noise(n, lc, env, seed)
    y += 0.35 * sweep_noise(n, lc - 2.3, env ** 0.8, seed + 77, width=0.8, side=0.2)     # low air under it
    y = flange(y, 3.2, 0.25, 1.8, tp)
    u = np.clip((t - T) / (0.55 * dur) + 0.5, 0, 1)
    return norm(pan(y, direction * depth * (2 * (u * u * (3 - 2 * u)) - 1)))


def swish(seed, direction=1):
    return whoosh(seed, dur=0.17, tp=0.45, f=(500, 1900, 800), direction=direction, depth=0.45, rise=1.6, fall=0.35)


def riser(seed, dur=1.35):
    """Builds into the drop and stops dead on it."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    env = u ** 3.2 * np.clip((dur - t) / 0.012, 0, 1)
    lc = np.log2(350) + (np.log2(6500) - np.log2(350)) * u ** 1.6
    y = sweep_noise(n, lc, env, seed, width=0.9, side=0.8)
    trem = 1 - 0.35 * u * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(6 + 26 * u ** 2) / SR))   # flutter that speeds up
    return norm(flange(y * trem[:, None], 4.0, 1.5, 0.3, 0.5, mix=0.5))


def suck(seed, dur=0.26):
    """Reverse swell that ends on an impact."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    env = u ** 2.6 * np.clip((dur - t) / 0.006, 0, 1)
    lc = np.log2(900) + (np.log2(5200) - np.log2(900)) * u
    return norm(sweep_noise(n, lc, env, seed, width=0.9, side=0.7))


def swell(seed, dur=0.62, tp=0.36):
    """Airy bloom for the roto fade: bright, soft, no attack."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    T = tp * dur
    env = np.where(t < T, (0.5 - 0.5 * np.cos(np.pi * np.clip(t / T, 0, 1))) ** 1.5, np.exp(-np.clip(t - T, 0, None) / (0.32 * (dur - T))))
    env *= np.clip((dur - t) / 0.05, 0, 1)
    lc = np.log2(3200) + 0.8 * np.sin(np.pi * t / dur)
    y = sweep_noise(n, lc, env, seed, width=0.85, side=0.9, tilt=1.0)
    return norm(flange(y, 2.2, 0.6, 2.6, tp, mix=0.55))


# ------------------------------------------------------------------ hits
def impact(seed, heavy=False, size=1.0):
    """Sub drop + thud + crack. heavy = the body check (longer, with a rattle of boards and gear)."""
    dur = (0.95 if heavy else 0.8) * (0.6 + 0.4 * size)
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 40 + (135 - 40) * np.exp(-t / 0.042)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.clip(t / 0.004, 0, 1) * np.exp(-t / (0.20 * size))
    sub = np.tanh(1.7 * sub) / np.tanh(1.7)
    thud = band_noise(n, 90, 650, seed + 1) * np.exp(-t / 0.070) * 0.95
    crack = band_noise(n, 1200, 9000, seed + 2, tilt=-2) * np.exp(-t / 0.011) * 0.75
    y = stereo(sub + thud + crack)
    tail = np.stack([band_noise(n, 90, 1300, seed + 3 + c, tilt=-3) for c in range(2)], 1) * (np.exp(-t / 0.30) * np.clip(t / 0.02, 0, 1))[:, None]
    y = y + 0.10 * tail
    if heavy:
        rat = band_noise(n, 260, 2600, seed + 8) * np.exp(-t / 0.11) * (0.55 + 0.45 * np.sin(2 * np.pi * 37 * t)) * np.clip(t / 0.01, 0, 1)
        k = int(0.012 * SR)
        y[k:] += 0.30 * stereo(rat)[:-k]
        for c, d in ((0, 0.055), (1, 0.061)):                       # a second, duller knock: gear and boards
            x = clack(seed + 4, 0.55, dur=0.12, body=2.0)
            k2 = int(d * SR)
            y[k2:k2 + len(x), c] += 0.5 * x
    y *= np.clip((dur - t) / 0.05, 0, 1)[:, None]
    return norm(y)


def thump(seed):
    return impact(seed, size=0.45)


def varispeed(x, r):
    """Recording played r times faster (pitch and length together)."""
    idx = np.arange(int(len(x) / r)) * r
    return np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(2)], 1)


def travel(x, direction, depth):
    """Move a recorded whoosh across the picture: it crosses the centre at its loudest point."""
    x = stereo(x)
    env = np.convolve(np.abs(x).max(1), np.ones(480) / 480, mode="same")
    on = np.nonzero(env > 0.1 * env.max())[0]
    u = np.clip((np.arange(len(x)) - np.argmax(env)) / max(on[-1] - on[0], 1) + 0.5, 0, 1)
    mid = x.mean(1, keepdims=True)
    return pan(0.8 * mid + 0.2 * x, direction * depth * (2 * (u * u * (3 - 2 * u)) - 1)) + 0.2 * (x - mid)


def burst_of(frames, count, step):
    """Burst from single recorded frames, one per clone: each frame is cut short where the next one fires, the last rings out."""
    n = int((count - 1) * step * SR) + max(len(f) for f in frames)
    out = np.zeros((n, 2))
    for i in range(count):
        f = frames[i % len(frames)].copy() * (1.0 - 0.06 * i)
        if i < count - 1:
            a, b = int((step - 0.004) * SR), int((step + 0.030) * SR)
            f = f[:b]
            f[a:] *= np.linspace(1, 0, len(f) - a)[:, None]
        k = int(i * step * SR)
        out[k:k + len(f)] += f
    return norm(out)


BUILTIN = {
    "shutter": lambda s: shutter(s), "shutter_big": lambda s: shutter(s), "shutter_burst": lambda s: shutter_burst(s), "whoosh": lambda s: whoosh(s),
    "whoosh_big": lambda s: whoosh(s, dur=0.62, tp=0.6, f=(200, 3400, 500), depth=0.9, rise=2.0, fall=0.26),
    "swish": lambda s: swish(s), "riser": lambda s: riser(s), "suck": lambda s: suck(s), "swell": lambda s: swell(s),
    "impact": lambda s: impact(s), "impact_hit": lambda s: impact(s, heavy=True), "thump": lambda s: thump(s),
}


# ------------------------------------------------------------------ mix
def load(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f64le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float64).reshape(-1, 2).copy()


def save(path, x, bits=24):
    x = np.clip(stereo(x), -1, 1).astype("<f4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", f"pcm_s{bits}le", path],
                   input=x.tobytes(), check=True)


def limiter(x, ceil=CEIL, look=0.004, rel=0.09):
    """Look-ahead peak limiter: gain is already down when the peak arrives, and comes back over `rel`."""
    from numpy.lib.stride_tricks import sliding_window_view
    L = int(look * SR)
    need = np.minimum(1.0, ceil / np.maximum(np.abs(x).max(1), 1e-9))
    pad = np.pad(need, (L, L), mode="edge")
    g = sliding_window_view(pad, 2 * L + 1).min(1)                     # hold the lowest gain around every peak
    g = np.convolve(np.pad(g, (L // 2, L // 2), mode="edge"), np.ones(L) / L, mode="valid")[:len(need)]   # no steps in the gain
    k = 1 - math.exp(-1 / (rel * SR))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(len(g)):
        cur = min(g[i], cur + (1 - cur) * k)
        out[i] = cur
    return x * out[:, None], out


BAND = {"shutter": (1000, 9000), "shutter_big": (1000, 9000), "shutter_burst": (1000, 9000), "swell": (1500, 10000), "riser": (2500, 12000),
        "whoosh": (400, 6000), "whoosh_big": (400, 6000), "swish": (400, 6000), "impact": (90, 700), "impact_hit": (90, 700),
        "thump": (90, 700)}                # where each sound lives; everything else: 700-6000 Hz


def band_sig(x, lo, hi):
    m = stereo(x).mean(1)
    n = max(len(m), 2048)
    F = np.fft.rfft(m, n)
    f = np.fft.rfftfreq(n, 1 / SR)
    F[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(F, n)[:len(m)]


def st_db(x, win):
    n = max(8, int(win * SR))
    return 10 * np.log10(np.convolve(x ** 2, np.ones(n) / n, mode="same") + 1e-12)


def events(edl):
    """[(name, time_s, margin_dB over the music in the sound's own band, kwargs)] from the cut."""
    ev, drop = [], edl["drop_frame"]
    shots = edl["shots"]
    for i, s in enumerate(shots):
        f0, t0 = s["f0"], s["f0"] / FPS
        if 0 < f0 < drop:
            ev.append(("shutter", t0, 2.0 + 1.0 * math.sin(i * 2.4), dict(main=True, cap=-4.0, pan=0.18 * math.sin(i * 1.9))))
        tr = s.get("trans") or {}
        if tr.get("type") == "whip":
            mid = (f0 - tr["lead"] + tr["frames"] / 2) / FPS           # the fastest part of the whip
            ev.append(("whoosh", mid, -1.0, dict(peak=True, direction=-1 if tr["dir"] == "left" else 1)))
        elif tr.get("type") == "whipthru":
            ev.append(("riser", t0, 1.0, dict(end=True)))
            ev.append(("whoosh_big", (f0 - tr["lead"] * 0.42) / FPS, 2.0, dict(peak=True, direction=-1 if tr["dir"] == "left" else 1)))
        elif tr.get("type") == "roto":
            ev.append(("swell", t0, -4.0, dict(peak=True)))
        for e in s.get("fx", []):
            t = (f0 + (e.get("at") or 0)) / FPS
            if e["type"] == "impact":
                heavy = "HIT" in s.get("note", "")
                ev.append(("impact_hit" if heavy else "impact", t, 5.0 if heavy else 4.0, dict(cap=-4.0)))
                ev.append(("shutter_big", t, 3.0, dict(main=True, cap=-7.0)))
                if f0 + (e.get("at") or 0) != drop:
                    ev.append(("suck", t, -3.0, dict(end=True)))
            elif e["type"] == "parallax":
                ev.append(("shutter_big", t, 3.0, dict(main=True, cap=-4.0)))
                ev.append(("thump", t, -2.0, dict(cap=-9.0)))
            elif e["type"] == "echo":
                ev.append(("shutter_burst", t, 1.0, dict(cap=-5.0, count=e.get("n", 4), step=e.get("step", 3) / FPS, pan=0.2)))
            elif e["type"] == "shake" and e.get("len", 9) <= 2:
                ev.append(("swish", t, -7.0, dict(peak=True, cap=-9.0, direction=1 if int(t * FPS) % 2 else -1)))
    return sorted(ev, key=lambda x: x[1])


def main(edl_path, music_path, out_dir, custom=None):
    edl = json.load(open(edl_path))
    total = edl["total_frames"] / FPS
    N = int(round(total * SR))
    os.makedirs(os.path.join(out_dir, "oneshots"), exist_ok=True)
    cust, used = {}, {}
    if custom and os.path.isdir(custom):
        for fn in sorted(os.listdir(custom)):
            base, ext = os.path.splitext(fn)
            name = base.split("__")[0]
            if (name in BUILTIN or name == "burstframe") and ext.lower() in (".wav", ".mp3", ".aif", ".aiff", ".flac", ".m4a"):
                cust.setdefault(name, []).append(norm(load(os.path.join(custom, fn))))
        print("recorded sounds:", ", ".join(f"{k} x{len(v)}" for k, v in cust.items()))
    for name, fn in BUILTIN.items():
        save(os.path.join(out_dir, "oneshots", name + ".wav"), db(-3) * fn(1))
    sfx = np.zeros((N + SR, 2))
    log, mus_track = [], {}
    music = MUSIC_GAIN * load(music_path)
    music = np.pad(music, ((0, max(0, N - len(music))), (0, 0)))[:N]
    for j, (name, t, g, kw) in enumerate(events(edl)):
        seed = 1000 + 37 * j
        if name in cust:
            i = used.get(name, 0)
            used[name] = i + 1
            x = varispeed(cust[name][i % len(cust[name])], 1 + (0.045 if name in ("whoosh", "swish") else 0.015) * math.sin(1.7 * j + 0.6))
            if name in ("whoosh", "swish", "whoosh_big"):
                x = travel(x, kw.get("direction", 1), 0.9 if name == "whoosh_big" else 0.45 if name == "swish" else 0.75)
        elif name == "shutter_burst" and "burstframe" in cust:
            x = burst_of(cust["burstframe"], kw.get("count", 4), kw.get("step", 0.1))
        elif name == "shutter_burst":
            x = shutter_burst(seed, kw.get("count", 4), kw.get("step", 0.1))
        elif name in ("whoosh", "swish", "whoosh_big"):
            d = kw.get("direction", 1)
            x = {"whoosh": lambda: whoosh(seed, dur=rs(seed).uniform(0.40, 0.50), f=(rs(seed + 1).uniform(220, 320), rs(seed + 2).uniform(2100, 3300), 700), direction=d),
                 "swish": lambda: swish(seed, d),
                 "whoosh_big": lambda: whoosh(seed, dur=0.62, tp=0.6, f=(200, 3400, 500), direction=d, depth=0.9, rise=2.0, fall=0.26)}[name]()
        else:
            x = BUILTIN[name](seed)
        x = stereo(x)
        if "pan" in kw:
            x = pan(x, kw["pan"])
        env = np.convolve(np.abs(x).max(1), np.ones(480) / 480, mode="same")
        if kw.get("end"):                                   # the sound ENDS at t
            k = int(round(t * SR)) - len(x)
        elif kw.get("peak"):                                # its loudest point sits at t
            k = int(round(t * SR)) - int(np.argmax(env))
        elif kw.get("main"):                                # shutter: the second, bigger clack lands on t, the first leads in
            k = int(round(t * SR)) - int(np.argmax(np.abs(x).max(1)))
        else:                                               # its first transient sits at t
            k = int(round(t * SR)) - int(np.argmax(np.abs(x).max(1) > 0.05))
        # level: `g` dB above the music in this sound's own band, measured where the sound is loudest
        lo, hi = BAND.get(name, (700, 6000))
        win = 0.03 if "shutter" in name else 0.05
        own = st_db(band_sig(x, lo, hi), win)
        pk = k + int(np.argmax(own))
        if (lo, hi) not in mus_track:
            mus_track[(lo, hi)] = st_db(band_sig(music, lo, hi), 0.08)
        seg = mus_track[(lo, hi)][max(0, pk - int(0.10 * SR)):max(1, min(N, pk + int(0.12 * SR)))]
        local = float(np.percentile(seg, 80)) if len(seg) else -30.0
        want = max(local, -32.0) + g - own.max()
        gain = float(np.clip(want, -26.0, kw.get("cap", -3.0)))
        a, b = max(k, 0), min(k + len(x), len(sfx))
        sfx[a:b] += db(gain) * x[a - k:b - k]
        log.append((round(t * FPS, 2), name, round(gain, 1), round(g + gain - want, 1)))
    sfx = sfx[:N]
    mix, lim = limiter(music + sfx)
    t = np.arange(N) / SR
    fade = np.clip(t / 0.02, 0, 1) * np.clip((total - t) / 1.0, 0, 1)          # same in and out as before
    save(os.path.join(out_dir, "mix.wav"), mix * fade[:, None])
    save(os.path.join(out_dir, "sfx_stem.wav"), sfx * fade[:, None])
    json.dump(log, open(os.path.join(out_dir, "events.json"), "w"))
    print(f"{len(log)} sounds; sfx peak {np.abs(sfx).max():.3f}; limiter worked on {100 * (lim < 0.944).mean():.1f}% of samples by more than 0.5 dB, deepest {20 * math.log10(lim.min()):.1f} dB")
    print("  per sound: frame : gain (level against the music in the sound's own band, dB)")
    for name in sorted(set(r[1] for r in log)):
        rows = [r for r in log if r[1] == name]
        print(f"  {name:14s} x{len(rows):2d}  " + "  ".join(f"f{r[0]:g}:{r[2]:+.0f}dB({r[3]:+.0f})" for r in rows))


if __name__ == "__main__":
    main(*sys.argv[1:5])
