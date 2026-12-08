"""ov_prep8.py dl_dir out_dir
Cuts the Openverse recordings (all CC0, see ov/credits_all.json) into the dry one-shots of the v8 sound design.
Only trimming, layering, fades, level shaping and plain filtering happen here; EQ, saturation, room and limiting are done
with the VST plug-ins in sfx8.py. Writes out_dir/<name>__<k>.wav (48 kHz stereo, peak -1 dBFS) and out_dir/sources.json
(which recording, which part, what was done). sfx8.py rotates through the variants <name>__1, __2, ...

  shutter, shutter_big, burstframe      camera recordings (cuts, flashes, strobe bursts)
  whoosh, whoosh_big, riser, suck       whip pans, the build into the drop, the pull into the dims
  ramp                                  speed-ramp swish: builds through the burst and stops dead where the shot lands
  impact, bodycheck, boom, lowswell     the drop / last hit, the body check, the low hit under the fire, the swell in the breath
  sizzle, ignite, firebed               hero shot: electric line, ignition, burning
  titlefire, embers                     title: small ignition, crackle tail
"""
import sys, os, json, math
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sfx6 import SR, load, save, norm, stereo, db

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
    """Soft clip of the tallest spikes so a click carries more body at the same peak."""
    x = norm(x)
    return np.tanh(drive * x) / math.tanh(drive)


def at(x, k):
    """x delayed by k samples (zero padded in front)."""
    return np.concatenate([np.zeros((max(0, int(k)), 2)), x])


def mixdown(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros((n, 2))
    for p in parts:
        out[:len(p)] += p
    return out


def onset(x, thr=0.05):
    m = np.abs(x).max(1)
    return int(np.argmax(m > thr * m.max()))


def smooth(x, ms):
    n = max(1, int(ms / 1000 * SR))
    return np.sqrt(np.convolve((stereo(x) ** 2).mean(1), np.ones(n) / n, mode="same") + 1e-12)


def from_onset(x, pre=0.002, thr=0.05):
    """Cut so that the first transient sits `pre` seconds after the start."""
    k = max(0, onset(x, thr) - int(pre * SR))
    return x[k:]


def flatten(x, amount, ms=25):
    """Reduce the dB range of the level curve by `amount` (0..1): a 40 dB climb becomes 40*(1-amount) dB."""
    e = smooth(x, ms)
    g = (e / e.max()) ** (-amount)
    return x * np.minimum(g, 10 ** (30 / 20))[:, None]


def rise(n, p, floor_db=-60.0):
    u = (np.arange(n) + 1) / n
    return np.maximum(u ** p, 10 ** (floor_db / 20))


def pan(x, p):
    a = (p + 1) * math.pi / 4
    out = stereo(x).copy()
    out[:, 0] *= math.cos(a) * math.sqrt(2)
    out[:, 1] *= math.sin(a) * math.sqrt(2)
    return out


def bands_db(x):
    m = stereo(x).mean(1)
    F = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    tot = F.sum() + 1e-20
    return " ".join(f"{10 * np.log10(F[(f >= lo) & (f < hi)].sum() / tot + 1e-12):5.1f}" for lo, hi in ((0, 90), (90, 300), (300, 2000), (2000, 6000), (6000, 24000)))


def put(name, x, files, how):
    x = db(-1) * norm(stereo(x))
    save(os.path.join(OUT, name + ".wav"), x)
    SRC[name] = dict(files=files if isinstance(files, list) else [files], processing=how)
    e = smooth(x, 10)
    print(f"{name:16s} {len(x) / SR * 1000:5.0f} ms  onset {onset(x) / SR * 1000:5.1f} ms  loudest {np.argmax(e) / SR * 1000:5.0f} ms  bands(sub low mid hi air) {bands_db(x)}")


# ================================================================== cameras (dry: the room is added in the mix)
for k, f in enumerate(["a989371c", "20cf9ceb", "0bf26df4", "6eadd45a", "318d3f9f", "b3fe5e5a", "6dc74f1c"], 1):
    put(f"shutter__{k}", dense(fade(hp(span(L(f"shut_{f}.mp3")), 260), 0.002, 0.03)), f"shut_{f}.mp3",
        "trimmed to the shutter, high-pass 260 Hz, soft clip of the spikes, short fades")
for k, (f, t0, t1) in enumerate([("burst_ed096d23.mp3", 0.400, 0.652), ("shut_043daf6b.mp3", 0.180, 0.420), ("burst_ed096d23.mp3", 0.905, 1.157)], 1):
    put(f"shutter_big__{k}", dense(fade(hp(L(f, t0, t1), 160), 0.002, 0.05)), f,
        f"{t0:.3f}-{t1:.3f} s, high-pass 160 Hz, soft clip of the spikes, short fades")
for k, t0 in enumerate([0.400, 0.653, 0.905, 1.157, 1.410], 1):
    put(f"burstframe__{k}", dense(fade(hp(L("burst_ed096d23.mp3", t0, t0 + 0.245), 160), 0.002, 0.04)), "burst_ed096d23.mp3",
        f"single frame of the burst at {t0:.3f} s, high-pass 160 Hz, soft clip of the spikes")

# ================================================================== air: whip pans, build, pulls
for k, (f, t0, t1, fhp, g, fs, fo) in enumerate([("c1b6b14f", 0.20, 0.50, 220, 7, 2500, 0.14), ("34ba7605", 0.11, 0.47, 220, 9, 2000, 0.08),
                                                 ("518ead89", 0.00, 0.31, 250, 10, 2000, 0.09), ("b7ae7822", 0.00, 0.30, 250, 10, 2000, 0.09)], 1):
    put(f"whoosh__{k}", fade(shelf(hp(L(f"whoosh_{f}.mp3", t0, t1), fhp), fs, g), 0.015, fo), f"whoosh_{f}.mp3",
        f"{t0:.2f}-{t1:.2f} s, high-pass {fhp} Hz, +{g} dB shelf above {fs} Hz")
a = fade(shelf(hp(speed(L("whoosh_34ba7605.mp3", 0.09, 0.50), 0.60), 150), 1500, 8), 0.03, 0.15)
b = fade(shelf(hp(speed(fade(L("whoosh_c1b6b14f.mp3", 0.18, 0.50), 0.001, 0.12), 0.72), 150), 1800, 6), 0.03, 0.2)
pa, pb = [int(np.argmax(smooth(v, 10))) for v in (a, b)]
p = max(pa, pb)
put("whoosh_big__1", mixdown(at(norm(a), p - pa), at(0.8 * norm(b), p - pb)), ["whoosh_34ba7605.mp3", "whoosh_c1b6b14f.mp3"],
    "slowed to 60 % and 72 %, stacked on their peaks, high-pass 150 Hz, +8/+6 dB shelf")
x = hp(speed(L("riser_466dddae.mp3", 6.20, 7.25), 0.75), 400)
n = int(0.03 * SR)                              # the recording climbs in steps: level it, then draw one smooth rise
x = x / np.sqrt(np.convolve((x ** 2).mean(1), np.ones(n) / n, mode="same") + 1e-9)[:, None]
put("riser__1", fade(x * rise(len(x), 2.4)[:, None], 0.01, 0.010), "riser_466dddae.mp3",
    "6.20-7.25 s slowed to 75 %, its stepped level evened out, one smooth rise drawn to the end, stops dead")
x = shelf(hp(L("whoosh_99eb6767.mp3", 0.30, 0.598), 250), 1500, 12)
put("suck__1", fade(x * rise(len(x), 1.2)[:, None], 0.01, 0.006), "whoosh_99eb6767.mp3",
    "last 0.3 s of a backwards whoosh, high-pass 250 Hz, +12 dB shelf above 1.5 kHz, stops dead")

# speed-ramp swishes: each climbs for about 0.4 s and stops dead (the end is what lands on the frame)
x = shelf(hp(L("whoosh_99eb6767.mp3", 0.05, 0.515), 250), 1500, 10)                   # recorded backwards already: a natural climb
put("ramp__1", fade(flatten(x, 0.25), 0.03, 0.008), "whoosh_99eb6767.mp3",
    "0.05-0.515 s (the climb of a backwards whoosh), high-pass 250 Hz, +10 dB shelf above 1.5 kHz, climb evened by a quarter, stops dead")
for k, (f, t0, t1, fhp, g, fs) in enumerate([("c1b6b14f", 0.275, 0.700, 220, 7, 2500), ("34ba7605", 0.195, 0.560, 220, 9, 2000),
                                             ("f1dc6045", 0.060, 0.440, 280, 10, 2000)], 2):
    x = shelf(hp(L(f"whoosh_{f}.mp3", t0, t1), fhp), fs, g)[::-1].copy()                 # the die-away of a whoosh, played backwards
    put(f"ramp__{k}", fade(flatten(x, 0.45), 0.03, 0.008), f"whoosh_{f}.mp3",
        f"{t0:.3f}-{t1:.3f} s (the die-away) reversed, high-pass {fhp} Hz, +{g} dB shelf above {fs} Hz, climb evened, stops dead")

# ================================================================== hits
crack = fade(L("punch_c5e1b337.mp3", 0.348, 0.62), 0.001, 0.12)                       # sharp front
boom = L("impact_2e291c8c.mp3", 0.332, 0.86)                                         # body, from the top of its swell; cut before its first echo
t = np.arange(len(boom)) / SR
boom = fade(boom * np.exp(-np.clip(t - 0.23, 0, None) / 0.11)[:, None], 0.006, 0.08)
sub = L("sub_6bd636ed.mp3", 0.0, 0.75)
t = np.arange(len(sub)) / SR
sub = fade(lp(sub, 130) * np.exp(-t / 0.14)[:, None], 0.003, 0.1)
k0 = onset(crack)
hit = mixdown(norm(crack), at(db(-7) * norm(boom), k0), at(db(-13) * norm(sub), k0))
put("impact__1", from_onset(np.tanh(1.25 * norm(hit))), ["punch_c5e1b337.mp3", "impact_2e291c8c.mp3", "sub_6bd636ed.mp3"],
    "punch (front) + cinematic impact from 0.332 s (body from the top of its swell, cut before its echoes) at -7 dB + sub boom below 130 Hz at -13 dB, soft clip")
# the body check: a real check into the boards, a second arena check behind it for glass and boards, the punch for the front
check = hp(L("hockey_20fefc86.mp3", 1.241, 1.86), 45)                                # from the contact itself
t = np.arange(len(check)) / SR
check = fade(check * db(-4.0 * np.clip((t - 0.022) / 0.02, 0, 1))[:, None], 0.002, 0.18)  # the contact stays on top: what follows (boards, gear) sits 4 dB lower
arena = L("hockey_855eb185.mp3", 4.735, 5.02)
t = np.arange(len(arena)) / SR
arena = fade(hp(arena, 180) * np.exp(-np.clip(t - 0.10, 0, None) / 0.07)[:, None], 0.004, 0.05)   # the hit only: the crowd after it is faded away
kc = onset(check)
hit = mixdown(at(norm(check), max(0, k0 - kc)), at(db(-3) * norm(crack), max(0, kc - k0)), at(db(-7) * norm(arena), max(0, max(k0, kc) - onset(arena))),
              at(db(-7) * norm(boom), max(k0, kc)), at(db(-11) * norm(sub), max(k0, kc)))
put("bodycheck__1", from_onset(np.tanh(1.25 * norm(hit))), ["hockey_20fefc86.mp3", "hockey_855eb185.mp3", "punch_c5e1b337.mp3", "impact_2e291c8c.mp3", "sub_6bd636ed.mp3"],
    "player checked into the boards (1.241-1.86 s, from the contact; what follows it 4 dB lower) + arena body check (4.735-5.02 s, high-pass 180 Hz, crowd faded out) at -7 dB "
    "+ punch front at -3 dB + cinematic body at -7 dB + sub at -11 dB, soft clip")
# low hit under the ignition
x = L("impact_0468b911.mp3", 0.0, 0.62)
t = np.arange(len(x)) / SR
put("boom__1", from_onset(fade(lp(x, 240, order=4) * np.exp(-np.clip(t - 0.06, 0, None) / 0.11)[:, None], 0.002, 0.08)), "impact_0468b911.mp3",
    "first 0.62 s, low-pass 240 Hz, die-away shortened")
# soft low swell for the breath: the tail of an impact, played backwards
x = hp(lp(L("impact_2e291c8c.mp3", 0.47, 1.42), 420, order=4), 75)[::-1].copy()
x = flatten(x, 0.9, ms=80)[-int(0.56 * SR):]
put("lowswell__1", fade(x * rise(len(x), 1.8)[:, None], 0.08, 0.012), "impact_2e291c8c.mp3",
    "0.47-1.42 s (the tail) reversed, 75-420 Hz, level evened out, last 0.56 s, one smooth rise drawn to the end, stops dead")

# ================================================================== hero shot
# the line of light: arc-welding crackle (wide), a road flare's sizzle under it, two small electric zaps
weld = dense(hp(L("elec_8ad1a9f1.mp3", 2.74, 3.36), 1500, order=4), 1.5)
flare = hp(L("elec_86bf1748.mp3", 1.42, 2.04), 1500, order=4)
zap = hp(L("elec_4155a188.mp3"), 2500, order=4)
z1 = fade(zap[int(0.415 * SR):int(0.565 * SR)], 0.002, 0.03)
z2 = fade(zap[int(0.852 * SR):int(0.945 * SR)], 0.002, 0.02)
n = len(weld)
x = mixdown(norm(weld), db(-5) * norm(flare)[:n], at(db(-7) * pan(norm(z1), -0.35), 0.21 * SR), at(db(-5) * pan(norm(z2), 0.3), n - len(z2) - int(0.035 * SR)))[:n]
put("sizzle__1", fade(x, 0.02, 0.02), ["elec_8ad1a9f1.mp3", "elec_86bf1748.mp3", "elec_4155a188.mp3"],
    "arc welding 2.74-3.36 s (soft clip of the spikes) + road flare sizzle 1.42-2.04 s at -5 dB + two electric zaps at -7/-5 dB, all high-passed at 1.5-2.5 kHz; level steady (the rise is drawn in the mix)")
# ignition: a gas-flame burst (front), a barbecue igniting (the 'fwoomp'), a flame whoosh blooming behind
burst = fade(hp(L("fire_6e4c3844.mp3", 0.0, 0.30), 70), 0.001, 0.12)
bbq = fade(L("fire_a3609751.mp3", 0.026, 0.66), 0.004, 0.2)
bloom = fade(L("fire_f9f4f88c.mp3", 0.045, 1.05), 0.01, 0.3)
t = np.arange(len(bloom)) / SR
bloom = bloom * np.exp(-np.clip(t - 0.15, 0, None) / 0.20)[:, None]                  # the burning itself is the fire bed's job
x = mixdown(norm(burst), db(-2) * norm(bbq), db(-5) * norm(bloom))
put("ignite__1", from_onset(fade(x, 0.001, 0.25), pre=0.001), ["fire_6e4c3844.mp3", "fire_a3609751.mp3", "fire_f9f4f88c.mp3"],
    "gas-flame burst (front) + barbecue igniting from 0.026 s at -2 dB + flame whoosh from 0.045 s at -5 dB, die-away shortened")
# burning: flame roar + two different stretches of fire crackle left and right
roar = hp(L("bed_541caae3.mp3", 3.30, 4.20), 110)
cr1 = hp(L("bed_4079f51d.mp3", 5.70, 6.60), 600)
cr2 = hp(L("bed_4079f51d.mp3", 3.72, 4.62), 600)
x = mixdown(norm(roar), db(-9) * pan(dense(cr1, 1.5), -0.6), db(-10) * pan(dense(cr2, 1.5), 0.6))
put("firebed__1", fade(x, 0.03, 0.05), ["bed_541caae3.mp3", "bed_4079f51d.mp3"],
    "flame roar 3.30-4.20 s (high-pass 110 Hz) + fire crackle 5.70-6.60 s left and 3.72-4.62 s right at -9/-10 dB (soft clip of the pops)")

# ================================================================== title
bloom = fade(L("fire_f9f4f88c.mp3", 0.045, 1.25), 0.008, 0.4)
bbq = fade(L("fire_a3609751.mp3", 0.026, 0.5), 0.003, 0.2)
t = np.arange(len(bloom)) / SR
bloom = bloom * np.exp(-np.clip(t - 0.20, 0, None) / 0.45)[:, None]                  # the catch stays on top, the burn eases off behind it
x = mixdown(norm(bloom), db(-4) * norm(bbq))
put("titlefire__1", from_onset(x, pre=0.001), ["fire_f9f4f88c.mp3", "fire_a3609751.mp3"], "flame whoosh from 0.045 s, easing off after 0.2 s, + barbecue igniting at -4 dB for the front")
siz = hp(L("ember_8df3561a.mp3", 0.085, 1.16), 1200)
pops = hp(L("bed_4079f51d.mp3", 5.70, 6.75), 600)
x = mixdown(norm(flatten(siz, 0.75, ms=40)), at(db(-6) * dense(pops, 1.5), 0.05 * SR))
put("embers__1", fade(x, 0.004, 0.15), ["ember_8df3561a.mp3", "bed_4079f51d.mp3"],
    "match sizzle 0.085-1.16 s (high-pass 1.2 kHz, its die-away slowed to a quarter) + fire crackle pops 5.70-6.75 s at -6 dB; the fade with the picture is drawn in the mix")

json.dump(SRC, open(os.path.join(OUT, "sources.json"), "w"), indent=1)
