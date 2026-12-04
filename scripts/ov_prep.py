"""ov_prep.py dl_dir out_dir
Cuts the Openverse recordings (CC0, see credits) into mix-ready one-shots: trim to the sound itself, clean the lows,
bring out the air, layer the hits, short fades, a touch of room on the dry mono ones. Writes out_dir/<name>__<k>.wav
(48 kHz stereo) and out_dir/sources.json (which recording and which processing went into each one-shot).
sfx6.py picks these up as its custom sounds: <name>__1, __2, ... are variants it rotates through.
"""
import sys, os, json, math
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sfx6 import SR, load, save, norm, stereo, room, db

DL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
SRC = {}


def L(fn, t0=0.0, t1=None):
    x = load(os.path.join(DL, fn))
    return x[int(t0 * SR):int(t1 * SR) if t1 else None].copy()


def hp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "highpass", fs=SR, output="sos"), x, axis=0)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, "lowpass", fs=SR, output="sos"), x, axis=0)


def shelf(x, f, gain, q=0.707):
    """High shelf (RBJ): +gain dB above f."""
    A = 10 ** (gain / 40)
    w = 2 * math.pi * f / SR
    al = math.sin(w) / (2 * q)
    c = math.cos(w)
    b = [A * ((A + 1) + (A - 1) * c + 2 * math.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - 2 * math.sqrt(A) * al)]
    a = [(A + 1) - (A - 1) * c + 2 * math.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - 2 * math.sqrt(A) * al]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


def fade(x, fin=0.002, fout=0.03, pin=1.0, pout=1.0):
    n = len(x)
    t = np.arange(n) / SR
    e = np.clip(t / max(fin, 1e-6), 0, 1) ** pin * np.clip((n / SR - t) / max(fout, 1e-6), 0, 1) ** pout
    return x * e[:, None]


def speed(x, r):
    """Play r times faster (pitch and length change together, like a varispeed)."""
    n = int(len(x) / r)
    idx = np.arange(n) * r
    return np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(2)], 1)


def span(x, down=30, pre=0.008, post=0.04):
    m = np.abs(x).max(1)
    n = int(0.002 * SR)
    e = np.sqrt(np.convolve(m ** 2, np.ones(n) / n, mode="same"))
    on = np.nonzero(e > e.max() * 10 ** (-down / 20))[0]
    return x[max(0, on[0] - int(pre * SR)):on[-1] + int(post * SR)]


def dense(x, drive=2.0):
    """Soft clip of the tallest spikes so a click carries more body at the same peak (what a clipper does on a transient)."""
    x = norm(x)
    return np.tanh(drive * x) / math.tanh(drive)


def at(x, k):
    """x delayed by k samples (zero padded in front)."""
    return np.concatenate([np.zeros((k, 2)), x])


def mixdown(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros((n, 2))
    for p in parts:
        out[:len(p)] += p
    return out


def onset(x, thr=0.05):
    m = np.abs(x).max(1)
    return int(np.argmax(m > thr * m.max()))


def put(name, x, files, how):
    save(os.path.join(OUT, name + ".wav"), db(-1) * norm(x))
    SRC[name] = dict(files=files if isinstance(files, list) else [files], processing=how)
    print(f"{name:16s} {len(x) / SR * 1000:5.0f} ms")


# ---- camera shutters: seven takes of one DSLR for the intro cuts
for k, f in enumerate(["a989371c", "20cf9ceb", "0bf26df4", "6eadd45a", "318d3f9f", "b3fe5e5a", "6dc74f1c"], 1):
    x = dense(fade(hp(span(L(f"shut_{f}.mp3")), 260), 0.002, 0.03))
    put(f"shutter__{k}", room(x, 40 + k, rt=0.12, wet=-25), f"shut_{f}.mp3", "trimmed, high-pass 260 Hz, soft clip of the spikes, short fades, a trace of small room")
# a heavier body for the freeze frames and impact frames: Nikon D800 frames and a Nikon D750 single
for k, (f, t0, t1) in enumerate([("burst_ed096d23.mp3", 0.400, 0.652), ("shut_043daf6b.mp3", 0.180, 0.420), ("burst_ed096d23.mp3", 0.905, 1.157)], 1):
    x = dense(fade(hp(L(f, t0, t1), 160), 0.002, 0.05))
    put(f"shutter_big__{k}", room(x, 60 + k, rt=0.14, wet=-23), f, f"{t0:.3f}-{t1:.3f} s, high-pass 160 Hz, soft clip of the spikes, short fades, a trace of small room")
# single frames of the Nikon D800 burst: sfx6 re-spaces them to the clone spacing
for k, t0 in enumerate([0.400, 0.653, 0.905, 1.157, 1.410], 1):
    put(f"burstframe__{k}", dense(fade(hp(L("burst_ed096d23.mp3", t0, t0 + 0.245), 160), 0.002, 0.04)), "burst_ed096d23.mp3",
        f"frame at {t0:.3f} s, high-pass 160 Hz, soft clip of the spikes")

# ---- whooshes for the whip pans (pan movement is added per whip in the mix)
for k, (f, t0, t1, fhp, g, fs, fo) in enumerate([("c1b6b14f", 0.20, 0.50, 220, 7, 2500, 0.14), ("34ba7605", 0.11, 0.47, 220, 9, 2000, 0.08),
                                                 ("518ead89", 0.00, 0.31, 250, 10, 2000, 0.09), ("b7ae7822", 0.00, 0.30, 250, 10, 2000, 0.09)], 1):
    x = fade(shelf(hp(L(f"whoosh_{f}.mp3", t0, t1), fhp), fs, g), 0.015, fo)
    put(f"whoosh__{k}", x, f"whoosh_{f}.mp3", f"{t0:.2f}-{t1:.2f} s, high-pass {fhp} Hz, +{g} dB shelf above {fs} Hz")
# the long one into the drop: two of them slowed down and stacked on their peaks
a = fade(shelf(hp(speed(L("whoosh_34ba7605.mp3", 0.09, 0.50), 0.60), 150), 1500, 8), 0.03, 0.15)
b = fade(shelf(hp(speed(fade(L("whoosh_c1b6b14f.mp3", 0.18, 0.50), 0.001, 0.12), 0.72), 150), 1800, 6), 0.03, 0.2)
pa, pb = [int(np.argmax(np.convolve(np.abs(v).max(1), np.ones(480) / 480, mode="same"))) for v in (a, b)]
p = max(pa, pb)
put("whoosh_big__1", mixdown(at(norm(a), p - pa), at(0.8 * norm(b), p - pb)), ["whoosh_34ba7605.mp3", "whoosh_c1b6b14f.mp3"],
    "slowed to 60 % and 72 %, stacked on their peaks, high-pass 150 Hz, +8/+6 dB shelf")
# small swishes for the speed-ramp lurches
for k, (f, t0, t1, fhp, g) in enumerate([("c13b364e", 0.00, 0.21, 300, 10), ("d6290f9e", 0.02, 0.20, 300, 8), ("30084be0", 0.06, 0.18, 350, 12),
                                         ("416a411f", 0.06, 0.27, 300, 10)], 1):
    x = fade(shelf(hp(L(f"whoosh_{f}.mp3", t0, t1), fhp), 2000, g), 0.008, 0.06)
    if f == "416a411f":                                                              # a flat block of air: give it the rise and fall of a swish
        pkk = int(np.argmax(np.convolve(np.abs(x).max(1), np.ones(480) / 480, mode="same")))
        x = x * (np.exp(-0.5 * ((np.arange(len(x)) - pkk) / (0.030 * SR)) ** 2))[:, None]
    put(f"swish__{k}", x, f"whoosh_{f}.mp3", f"{t0:.2f}-{t1:.2f} s, high-pass {fhp} Hz, +{g} dB shelf above 2 kHz")

# ---- hits
crack = fade(L("punch_c5e1b337.mp3", 0.348, 0.62), 0.001, 0.12)                       # sharp front
boom = L("impact_2e291c8c.mp3", 0.262, 0.86)                                         # body; cut before its first echo
t = np.arange(len(boom)) / SR
boom = fade(boom * np.exp(-np.clip(t - 0.30, 0, None) / 0.11)[:, None], 0.004, 0.08)
sub = L("sub_6bd636ed.mp3", 0.0, 0.75)
t = np.arange(len(sub)) / SR
sub = fade(lp(sub, 130) * np.exp(-t / 0.20)[:, None], 0.003, 0.1)
k0 = onset(crack)
hit = mixdown(norm(crack), at(db(-6) * norm(boom), k0), at(db(-12) * norm(sub), k0))
put("impact__1", np.tanh(1.25 * norm(hit)), ["punch_c5e1b337.mp3", "impact_2e291c8c.mp3", "sub_6bd636ed.mp3"],
    "punch (front) + cinematic impact (body, cut before its echoes) at -6 dB + sub boom below 130 Hz at -12 dB, soft saturation")
check = fade(hp(L("hockey_20fefc86.mp3", 1.205, 1.86), 45), 0.004, 0.18)             # a real check into the boards
hit = mixdown(at(norm(check), max(0, k0 - onset(check))), db(-5) * norm(crack), at(db(-6) * norm(boom), k0), at(db(-10) * norm(sub), k0))
put("impact_hit__1", np.tanh(1.25 * norm(hit)), ["hockey_20fefc86.mp3", "punch_c5e1b337.mp3", "impact_2e291c8c.mp3", "sub_6bd636ed.mp3"],
    "player checked into the boards (1.205-1.86 s) + punch front at -5 dB + cinematic body at -6 dB + sub at -10 dB, soft saturation")
put("thump__1", fade(lp(L("punch_2651c4ac.mp3", 0.212, 0.40), 1800), 0.002, 0.08), "punch_2651c4ac.mp3", "first hit only, low-pass 1.8 kHz")

# ---- builds
x = hp(speed(L("riser_466dddae.mp3", 6.20, 7.25), 0.75), 400)
n = int(0.03 * SR)                                                                  # the recording climbs in steps: level it, then draw one smooth rise
x = x / np.sqrt(np.convolve((x ** 2).mean(1), np.ones(n) / n, mode="same") + 1e-9)[:, None]
u = np.arange(len(x)) / len(x)
put("riser__1", fade(x * (u ** 2.4)[:, None], 0.01, 0.010), "riser_466dddae.mp3", "6.20-7.25 s slowed to 75 %, its stepped level evened out, one smooth rise drawn to the end, stops dead")
x = shelf(hp(L("whoosh_99eb6767.mp3", 0.30, 0.598), 250), 1500, 12)
u = np.arange(len(x)) / len(x)
put("suck__1", fade(x * (u ** 1.2)[:, None], 0.01, 0.006), "whoosh_99eb6767.mp3", "last 0.3 s of a reversed whoosh, high-pass 250 Hz, +12 dB shelf above 1.5 kHz")
x = fade(shelf(hp(L("whoosh_24b9c60c.mp3", 0.20, 0.90), 400, order=4), 3000, 6), 0.16, 0.28, pin=1.5)
put("swell__1", room(x, 77, rt=0.30, wet=-15), "whoosh_24b9c60c.mp3", "soft swish, high-pass 400 Hz, +6 dB shelf above 3 kHz, slow fades, short room")
json.dump(SRC, open(os.path.join(OUT, "sources.json"), "w"), indent=1)
