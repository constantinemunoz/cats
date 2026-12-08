"""sfx8.py edl.json events.json music.wav out_dir custom_dir [reference_mix.wav]
Sound design for the v8 edit. Every sound is placed on the frame grid straight from the cut (edl.json) and the finishing
events (events.json: flashes, dims, whips, ramps, strobes, the fire shot), so it moves with the picture:
  opening flash, intro cuts, light flashes  -> camera shutter (recordings, rotated; the loud clack sits on the frame)
  drop / body check / last hit              -> bigger shutter + impact (the body check is a real check into the boards)
  strobe passages                           -> a three-frame camera burst, not one click per alternation
  whip pan                                  -> whoosh that travels the way the picture slides; riser + long whoosh into the drop
  speed ramp                                -> swish that builds through the burst and stops dead on the frame the shot lands on
  dims                                      -> a small pull that ends where the picture is black
  fire shot                                 -> electric sizzle rising along the line, ignition + low hit on the eruption,
                                               fire bed until the hard cut (10 ms fade)
  black-and-white breath                    -> one soft low swell that ends where the bass returns
  title                                     -> small fire whoosh on the ignition, ember crackle that fades with the picture
The sounds are the one-shots in custom_dir (cut from CC0 recordings by ov_prep8.py; <name>__1.wav, __2.wav ... are variants
that are rotated, each instance a hair different in speed). They are processed with the VST3 plug-ins through pedalboard:
FabFilter Pro-Q 4 (keeps each sound out of the music's way), FabFilter Saturn 2 (a little saturation), ValhallaRoom (one short
room for all of them, as a send), FabFilter Pro-L 2 (true-peak limiter on the mix).
The music is only scaled and faded at the very end: never retimed, pitched or edited.
Writes out_dir/mix.wav, sfx_stem.wav, music_stem.wav (48 kHz stereo, 24 bit, exactly the length of the edit), events.json (every
placed sound), chain.json (plug-in settings and what was measured through them) and out_dir/oneshots/*.wav (the processed sounds).
"""
import sys, os, json, math, subprocess
import numpy as np
from scipy import signal

SR, FPS = 48000, 30
MUSIC_GAIN_DB = -2.0                   # as in v6: 2 dB of room for the effects
CEIL_DBTP = -1.0                       # true-peak ceiling of the mix
VST3 = "C:/Program Files/Common Files/VST3/"
PLUG = {"eq": VST3 + "FabFilter/FabFilter Pro-Q 4.vst3", "sat": VST3 + "FabFilter/FabFilter Saturn 2.vst3",
        "room": VST3 + "ValhallaDSP/ValhallaRoom.vst3", "lim": VST3 + "FabFilter/FabFilter Pro-L 2.vst3"}


def db(x):
    return 10 ** (x / 20)


def todb(x):
    return 20 * math.log10(max(float(x), 1e-12))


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


def varispeed(x, r):
    """Recording played r times faster (pitch and length together)."""
    idx = np.arange(int(len(x) / r)) * r
    return np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(2)], 1)


def envelope(x, ms=10.0):
    n = max(1, int(ms / 1000 * SR))
    return np.sqrt(np.convolve((stereo(x) ** 2).mean(1), np.ones(n) / n, mode="same") + 1e-14)


def travel(x, direction, depth):
    """Move a recorded whoosh across the picture: it crosses the centre at its loudest point."""
    x = stereo(x)
    env = envelope(x, 10)
    on = np.nonzero(env > 0.1 * env.max())[0]
    u = np.clip((np.arange(len(x)) - np.argmax(env)) / max(on[-1] - on[0], 1) + 0.5, 0, 1)
    mid = x.mean(1, keepdims=True)
    return pan(0.8 * mid + 0.2 * x, direction * depth * (2 * (u * u * (3 - 2 * u)) - 1)) + 0.2 * (x - mid)


def burst_of(frames, count, step):
    """Camera burst from single recorded frames: each frame is cut short where the next one fires, the last rings out."""
    n = int((count - 1) * step * SR) + max(len(f) for f in frames)
    out = np.zeros((n, 2))
    for i in range(count):
        f = frames[i % len(frames)].copy() * db(-1.5 * i)
        if i < count - 1:
            a, b = int((step - 0.004) * SR), int((step + 0.030) * SR)
            f = f[:b]
            f[a:] *= np.linspace(1, 0, len(f) - a)[:, None]
        k = int(round(i * step * SR))
        out[k:k + len(f)] += f
    return out


def load(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f64le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float64).reshape(-1, 2).copy()


def save(path, x, bits=24):
    x = np.clip(stereo(x), -1, 1).astype("<f8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", f"pcm_s{bits}le", path],
                   input=x.tobytes(), check=True)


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


# ------------------------------------------------------------------ measuring (ITU-R BS.1770)
def lufs(x):
    """Integrated loudness, BS.1770-4 (K-weighting, 400 ms blocks, gates at -70 LUFS and -10 LU)."""
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585], stereo(x), axis=0)
    y = signal.lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], y, axis=0)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    c = np.concatenate([[0.0], np.cumsum((y ** 2).sum(1))])
    idx = np.arange(0, len(y) - blk + 1, hop)
    p = (c[idx + blk] - c[idx]) / blk
    l = -0.691 + 10 * np.log10(p + 1e-20)
    p = p[l > -70]
    if not len(p):
        return -120.0
    p = p[-0.691 + 10 * np.log10(p) > -0.691 + 10 * math.log10(p.mean()) - 10]
    return float(-0.691 + 10 * math.log10(p.mean()))


def true_peak_db(x, over=8):
    """Highest inter-sample peak (dBTP), by `over` times oversampling."""
    x = stereo(x)
    pk = 0.0
    for a in range(0, len(x), SR * 4):
        seg = x[max(0, a - 2048):a + SR * 4 + 2048]
        pk = max(pk, float(np.abs(signal.resample_poly(seg, over, 1, axis=0)).max()))
    return todb(pk)


# ------------------------------------------------------------------ the plug-ins
class Rack:
    """The four VST3 plug-ins, loaded once and driven without a window. Every setting is checked by measuring through it."""

    def __init__(self):
        import pedalboard
        self.p = {k: pedalboard.load_plugin(v) for k, v in PLUG.items()}
        self.info = {"host": "pedalboard " + pedalboard.__version__, "plugins": {k: os.path.basename(v) for k, v in PLUG.items()}, "eq_sat": {}, "room": {}, "limiter": {}}
        r = self.p["room"]                                  # one short room for everything
        r.type, r.decay, r.predelay, r.mix = "Dense Room", "0.40 s ", 0.0, 100.0
        r.hicut, r.locut, r.latemoddepth, r.earlymoddepth = 9000.0, 250.0, 0.0, 0.0
        self.run("room", np.zeros((SR, 2)))                 # let the new settings settle before anything is rendered
        imp = np.zeros((SR, 2))
        imp[4800] = 0.5
        y = self.run("room", imp)
        e = 10 * np.log10(np.convolve((y ** 2).sum(1), np.ones(240) / 240, mode="same") + 1e-14)
        pk = int(np.argmax(e))
        under = np.nonzero(e[pk:] < e[pk] - 60)[0]
        self.info["room"] = dict(type=str(r.type), decay=str(r.decay).strip(), predelay_ms=float(r.predelay), hicut_hz=float(r.hicut), locut_hz=float(r.locut), mix="100 % wet, used as a send",
                                 measured=dict(silent_before_the_impulse=bool(np.abs(y[:4800]).max() < 1e-6), first_sound_ms=round((int(np.argmax(np.abs(y).max(1) > 1e-5)) - 4800) / 48, 2),
                                               minus60dB_after_ms=round(float(under[0]) / 48, 0) if len(under) else None,
                                               wet_energy_db_re_dry=round(10 * math.log10((y ** 2).sum() / (imp ** 2).sum()), 1)))

    def run(self, key, x, tail=0.0):
        n, padn = len(x), int(tail * SR)
        buf = np.zeros((2, n + padn), np.float32)
        buf[:, :n] = stereo(x).T
        y = self.p[key].process(buf, SR, reset=True)
        assert y.shape == buf.shape, (key, y.shape, buf.shape)
        return y.T.astype(np.float64)

    def set_chain(self, name, eq, sat):
        q, s = self.p["eq"], self.p["sat"]
        for i in range(1, 5):
            if i <= len(eq):
                shape, f, g, qq, slope = (list(eq[i - 1]) + [None])[:5]
                setattr(q, f"band_{i}_used", "Used")
                setattr(q, f"band_{i}_enabled", True)
                setattr(q, f"band_{i}_shape", shape)
                setattr(q, f"band_{i}_frequency", float(f))
                setattr(q, f"band_{i}_gain", float(g))
                setattr(q, f"band_{i}_q", float(qq))
                if slope:
                    setattr(q, f"band_{i}_slope", slope)
            else:
                setattr(q, f"band_{i}_used", "Unused")
        s.band_1_style, s.band_1_drive, s.output_gain, s.mix = sat[0], float(sat[1]), 0.0, 100.0
        self.run("eq", np.zeros((SR // 2, 2)))
        self.run("sat", np.zeros((SR // 2, 2)))
        # what the chain really does: EQ response from an impulse, saturation from a 1 kHz tone at the level the sounds are sent in
        imp = np.zeros((SR, 2))
        imp[4800] = 0.5
        y = self.run("eq", imp)
        F = np.abs(np.fft.rfft(y[:, 0])) / 0.5
        fr = np.fft.rfftfreq(SR, 1 / SR)
        probe = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
        resp = {str(p): round(todb(F[int(np.argmin(np.abs(fr - p)))]), 1) for p in probe}
        for b in eq:                                         # the plug-in must have taken the cuts
            if b[0] == "Low Cut" and b[1] / 2 > 25:
                assert todb(F[int(np.argmin(np.abs(fr - b[1] / 2)))]) < -5, (name, "low cut not active", resp)
            if b[0] == "High Cut" and b[1] * 2 < 20000:
                assert todb(F[int(np.argmin(np.abs(fr - b[1] * 2)))]) < -5, (name, "high cut not active", resp)
        t = np.arange(SR) / SR
        y2 = self.run("sat", stereo(0.5 * np.sin(2 * np.pi * 1000 * t)))[SR // 4:, 0]
        S = np.abs(np.fft.rfft(y2 * np.hanning(len(y2))))
        f2 = np.fft.rfftfreq(len(y2), 1 / SR)
        h = [S[np.abs(f2 - k * 1000) < 20].max() for k in range(1, 8)]
        self.info["eq_sat"][name] = dict(pro_q_4=[dict(shape=b[0], hz=b[1], gain_db=b[2], q=b[3], slope=(list(b) + [None])[4]) for b in eq], eq_delay_samples=int(np.argmax(np.abs(y[:, 0]))) - 4800,
                                         eq_response_db=resp, saturn_2=dict(style=sat[0], drive_pct=sat[1]),
                                         saturation_thd_pct_at_minus6dBFS=round(100 * math.sqrt(sum(v * v for v in h[1:])) / h[0], 2),
                                         saturation_gain_db_at_minus6dBFS=round(todb(math.sqrt(2 * (y2 ** 2).mean()) / 0.5), 2))

    def shape(self, x):
        """One sound through Pro-Q 4 and Saturn 2 (sent in at -6 dBFS peak), same length out."""
        n = len(x)
        y = self.run("eq", norm(x, 0.5), tail=0.05)
        y = self.run("sat", norm(y, 0.5), tail=0.0)[:n]
        k = int(0.002 * SR)
        y[-k:] *= np.linspace(1, 0, k)[:, None]
        return norm(y)

    def room(self, x):
        return self.run("room", x)

    def limit(self, x, ceil_db):
        l = self.p["lim"]
        l.style, l.oversampling, l.true_peak_limiting = "Modern", "4x", True
        l.gain, l.output_level = float(-ceil_db), float(ceil_db)      # unity gain until the ceiling is reached
        self.run("lim", np.zeros((SR // 2, 2)))
        t = np.arange(SR) / SR
        q = stereo(0.1 * np.sin(2 * np.pi * 440 * t))
        unity = todb(np.sqrt((self.run("lim", q)[4800:-4800] ** 2).mean()) / np.sqrt((q[4800:-4800] ** 2).mean()))
        y = self.run("lim", x)
        self.info["limiter"] = dict(pro_l_2=dict(style=str(l.style), oversampling=str(l.oversampling), true_peak_limiting=bool(l.true_peak_limiting), gain_db=float(l.gain),
                                                 output_level_dbtp=float(l.output_level), lookahead_ms=float(l.lookahead)), gain_below_the_ceiling_db=round(unity, 3))
        return y


# ------------------------------------------------------------------ the sounds
# name: Pro-Q 4 bands (shape, Hz, gain dB, Q[, slope]) | Saturn 2 (style, drive %) | bus | band the sound is levelled in (Hz)
# The music is densest at 31-63 Hz (bass), 250-320 Hz, 630-800 Hz and 1.3-1.6 kHz: the cuts and dips sit there.
SOUND = {
    "shutter":     dict(eq=[("Low Cut", 320, 0, 0.7, "24 dB/oct"), ("Bell", 1400, -2.0, 1.2)], sat=("Gentle Saturation", 15), bus="click", band=(1000, 9000)),
    "shutter_big": dict(eq=[("Low Cut", 240, 0, 0.7, "24 dB/oct"), ("Bell", 1400, -2.0, 1.2)], sat=("Gentle Saturation", 15), bus="click", band=(1000, 9000)),
    "burstframe":  dict(eq=[("Low Cut", 320, 0, 0.7, "24 dB/oct"), ("Bell", 1400, -2.0, 1.2)], sat=("Gentle Saturation", 15), bus="click", band=(1000, 9000)),
    "whoosh":      dict(eq=[("Low Cut", 300, 0, 0.7, "24 dB/oct"), ("Bell", 800, -3.0, 0.9), ("High Shelf", 5000, 3.0, 0.7)], sat=("Gentle Saturation", 15), bus="air", band=(400, 6000)),
    "whoosh_big":  dict(eq=[("Low Cut", 220, 0, 0.7, "24 dB/oct"), ("Bell", 800, -3.0, 0.9), ("High Shelf", 5000, 3.0, 0.7)], sat=("Gentle Saturation", 15), bus="air", band=(400, 6000)),
    "ramp":        dict(eq=[("Low Cut", 320, 0, 0.7, "24 dB/oct"), ("Bell", 800, -3.0, 0.9), ("High Shelf", 5000, 3.0, 0.7)], sat=("Gentle Saturation", 15), bus="air", band=(400, 6000)),
    "suck":        dict(eq=[("Low Cut", 320, 0, 0.7, "24 dB/oct"), ("Bell", 800, -3.0, 0.9), ("High Shelf", 5000, 3.0, 0.7)], sat=("Gentle Saturation", 15), bus="air", band=(400, 6000)),
    "riser":       dict(eq=[("Low Cut", 900, 0, 0.7, "24 dB/oct")], sat=("Gentle Saturation", 10), bus="air", band=(2500, 12000)),
    "impact":      dict(eq=[("Low Cut", 45, 0, 0.7, "18 dB/oct"), ("Bell", 280, -3.0, 1.0)], sat=("Warm Tape", 25), bus="hit", band=(50, 700)),
    "bodycheck":   dict(eq=[("Low Cut", 45, 0, 0.7, "18 dB/oct"), ("Bell", 300, -2.0, 1.0), ("Bell", 2500, 2.0, 0.8)], sat=("Warm Tape", 25), bus="hit", band=(50, 3000)),
    "lowswell":    dict(eq=[("Low Cut", 75, 0, 0.7, "18 dB/oct"), ("High Cut", 350, 0, 0.7, "12 dB/oct")], sat=("Gentle Saturation", 10), bus="hit", band=(60, 400)),
    "boom":        dict(eq=[("Low Cut", 42, 0, 0.7, "24 dB/oct"), ("High Cut", 260, 0, 0.7, "12 dB/oct")], sat=("Warm Tape", 20), bus="hero", band=(40, 300)),
    "sizzle":      dict(eq=[("Low Cut", 1800, 0, 0.7, "24 dB/oct")], sat=("Gentle Saturation", 10), bus="hero", band=(2000, 12000)),
    "ignite":      dict(eq=[("Low Cut", 90, 0, 0.7, "18 dB/oct"), ("Bell", 700, -2.5, 1.0), ("High Shelf", 4000, 3.0, 0.7)], sat=("Warm Tape", 20), bus="hero", band=(100, 6000)),
    "firebed":     dict(eq=[("Low Cut", 150, 0, 0.7, "18 dB/oct"), ("Bell", 800, -3.0, 0.8), ("High Shelf", 3500, 4.0, 0.7)], sat=("Gentle Saturation", 15), bus="hero", band=(300, 8000)),
    "titlefire":   dict(eq=[("Low Cut", 110, 0, 0.7, "18 dB/oct"), ("Bell", 700, -2.0, 1.0), ("High Shelf", 4000, 3.0, 0.7)], sat=("Gentle Saturation", 15), bus="title", band=(100, 6000)),
    "embers":      dict(eq=[("Low Cut", 1500, 0, 0.7, "24 dB/oct")], sat=("Gentle Saturation", 10), bus="title", band=(2000, 12000)),
}
SEND_DB = {"click": -13.0, "air": -12.0, "hit": -17.0, "hero": -12.0, "title": -10.0}      # how much of each bus goes to the room


def landing(pts):
    """Frame where a speed-ramped shot lands (first slowest point after the fast part) and the frame its fast part begins to change."""
    sp = [p[1] for p in pts]
    hi = int(np.argmax(sp))
    lo = next(i for i in range(hi + 1, len(pts)) if sp[i] <= min(sp[hi + 1:]) + 1e-9)
    return pts[lo][0], pts[lo - 1][0] if sp[lo - 1] < max(sp) - 1e-9 else pts[lo - 1][0], max(sp)


def build_events(edl, ev):
    """Every sound of the piece: dict(name, frame, mode, g, cap, ...). g = dB against the music in the sound's own band
    (measured where the sound is loudest), cap = highest peak allowed (dBFS). mode: where the frame sits in the sound."""
    E = []
    drop, total = ev["drop"], ev["total"]
    hero0, hero1 = ev["saber"]
    ignite = ev.get("hero_ignite", hero0 + 14)               # the bass returns half a bar in: the line erupts
    title_ignite = ev.get("title_ignite", 915)
    strobe_starts = {s[0] for s in ev["strobes"]}
    big = [f["f"] for f in ev["flashes"] if f["stops"] >= 2.0 and f["f"] > 0]
    hitshot = next((s for s in edl["shots"] if "THE HIT" in s.get("note", "")), None)
    hit = next((f for f in big if hitshot and hitshot["f0"] <= f < hitshot["f1"]), None)
    light = sorted([f["f"] for f in ev["flashes"] if f["stops"] < 2.0] + [hero1] + [b[1] for b in ev.get("bw", [])])

    # --- cameras
    E.append(dict(name="shutter_big", frame=0, mode="onset", fixed=-13.0, why="opening flash"))
    for i, c in enumerate(c for c in ev["cuts"] if 0 < c < drop):
        E.append(dict(name="shutter", frame=c, mode="main", g=0.0, cap=-5.0, pan=round(0.18 * math.sin(i * 1.9 + 0.5), 3), why="intro cut"))
    for f in light:
        if f not in strobe_starts:
            E.append(dict(name="shutter", frame=f, mode="main", g=-1.0, cap=-5.0, pan=round(0.15 * math.sin(f), 3), why="light flash"))
    for f in big:
        E.append(dict(name="shutter_big", frame=f, mode="main", g=1.0, cap=-7.0, why="flash on a hit"))
    for a, b, step in ev["strobes"]:
        E.append(dict(name="strobe", frame=a, mode="onset", g=-1.0, cap=-6.0, count=3, step=2 * step, pan=round(0.2 * math.sin(a), 3), why=f"strobe {a}-{b}: burst of three, every other alternation"))
    # --- hits
    for f in big:
        if f == hit:
            E.append(dict(name="bodycheck", frame=f, mode="onset", g=4.0, cap=-5.0, why="THE HIT: body check"))
        else:
            E.append(dict(name="impact", frame=f, mode="onset", g=5.0 if f == drop else 2.0, cap=-2.5 if f == drop else -5.0, why="the drop" if f == drop else "last hit"))
    # --- whip pans
    for w in ev["whips"]:
        d = -1 if w["dir"] == "left" else 1
        if w["type"] == "whipthru":
            E.append(dict(name="riser", frame=w["f"], mode="end", g=0.0, cap=-9.0, why="build into the drop"))
            E.append(dict(name="whoosh_big", frame=round(w["f"] - w["lead"] * 0.42, 2), mode="peak", g=1.0, cap=-4.0, direction=d, whip=w["f"], why="long whip into the drop"))
        else:
            E.append(dict(name="whoosh", frame=w["f"] - w["lead"] + w["frames"] / 2, mode="peak", g=-2.0, cap=-5.0, direction=d, whip=w["f"], why=f"whip pan {w['dir']}"))
    # --- speed ramps: the swish ends where the shot lands
    for r in ev["ramps"]:
        land, _, top = landing(r["pts"])
        intro = land < drop
        start = r["pts"][1][0] if intro else r["pts"][[p[0] for p in r["pts"]].index(land) - 1][0] - 2
        dur = max(6.0, min(13.0, land - start)) / FPS
        if land == hit:
            E.append(dict(name="suck", frame=land, mode="end", g=-3.0, cap=-7.0, why="speed ramp lands on the hit"))
        else:
            E.append(dict(name="ramp", frame=land, mode="end", dur=round(dur, 3), g=(-4.0 if intro else -5.0) + min(2.0, 0.4 * (top - 3.0)) * intro, cap=-8.0,
                          direction=1 if (land // 7) % 2 else -1, why=f"speed ramp x{top:g} lands"))
    # --- dims: a small pull that stops on black
    for d in ev["dims"]:
        E.append(dict(name="suck", frame=d["until"], mode="end", g=-5.0, cap=-10.0, why="dim to black"))
    # --- the breath: one soft low swell into the bass
    for a, b in ev.get("bw", []):
        E.append(dict(name="lowswell", frame=b, mode="end", dur=0.40, g=-6.0, cap=-12.0, ref="body", why="black-and-white breath: swell into the bass"))
    # --- fire shot
    E.append(dict(name="sizzle", frame=ignite, mode="end", dur=(ignite - hero0) / FPS, g=-6.0, cap=-7.0, ref="body", rise_db=16.0, orbit=0.4, why=f"line of light {hero0}-{ignite}"))
    E.append(dict(name="ignite", frame=ignite, mode="onset", g=-1.5, cap=-9.0, why="the line erupts into fire"))
    E.append(dict(name="boom", frame=ignite, mode="onset", g=-3.5, cap=-11.5, why="low hit under the ignition"))
    E.append(dict(name="firebed", frame=ignite, mode="start", g=-6.5, cap=-10.5, ref="body", why=f"fire burns {ignite}-{hero1}, cut at {hero1}"))
    # --- title
    E.append(dict(name="titlefire", frame=title_ignite, mode="onset", g=-1.0, cap=-8.0, why="title ignites"))
    E.append(dict(name="embers", frame=title_ignite, mode="start", g=-6.0, cap=-9.0, ref="body", why="ember crackle, fades with the picture"))
    E.sort(key=lambda e: (e["frame"], e["name"]))
    return E, dict(hero=(hero0, ignite, hero1), title=(title_ignite, total - ev.get("fade_out", 21), total), hit=hit, drop=drop)


def main(edl_path, ev_path, music_path, out_dir, custom, ref_mix=None):
    edl, ev = json.load(open(edl_path)), json.load(open(ev_path))
    total_frames = ev["total"]
    N = int(round(total_frames / FPS * SR))
    os.makedirs(os.path.join(out_dir, "oneshots"), exist_ok=True)
    rack = Rack()
    sources = json.load(open(os.path.join(custom, "sources.json")))

    # ---- one-shots: recording -> Pro-Q 4 -> Saturn 2
    shots, files = {}, {}
    for name, spec in SOUND.items():
        fns = sorted(f for f in os.listdir(custom) if f.lower().endswith(".wav") and f.split("__")[0] == name)
        assert fns, f"no recording for {name} in {custom}"
        rack.set_chain(name, spec["eq"], spec["sat"])
        for fn in fns:
            y = rack.shape(load(os.path.join(custom, fn)))
            save(os.path.join(out_dir, "oneshots", fn), db(-3) * y)
            shots.setdefault(name, []).append(y)
            files.setdefault(name, []).append(fn)
    print("one-shots through Pro-Q 4 + Saturn 2:", ", ".join(f"{k} x{len(v)}" for k, v in shots.items()))

    # ---- music as it sits in the mix: gain, a 3 ms fade-in against a click on the first sample, the final fade
    src = load(music_path)
    assert len(src) >= N, "music shorter than the edit"
    t = np.arange(N) / SR
    fade_frames = ev.get("fade_out", 21)
    mfade = np.clip(t / 0.003, 0, 1) * np.clip((N - np.arange(N)) / (fade_frames / FPS * SR), 0, 1)
    music = db(MUSIC_GAIN_DB) * src[:N] * mfade[:, None]

    # ---- place
    E, key = build_events(edl, ev)
    bus = {b: np.zeros((N + SR, 2)) for b in SEND_DB}
    mus_track, used, log = {}, {}, []
    for j, e in enumerate(E):
        name, tsec = e["name"], e["frame"] / FPS
        base = "burstframe" if name == "strobe" else name
        spec = SOUND[base]
        i = used.get(base, 0)
        used[base] = i + 1
        var = i % len(shots[base])
        rate = 1.0
        if name == "strobe":
            fr = [shots[base][(i + q) % len(shots[base])] for q in range(e["count"])]
            used[base] = i + e["count"]
            x = burst_of(fr, e["count"], e["step"] / FPS)
        else:
            rate = 1 + (0.045 if name in ("whoosh", "ramp") else 0.0 if name in ("sizzle", "firebed", "embers", "boom", "ignite", "titlefire", "lowswell", "impact", "bodycheck", "riser") else 0.015) * math.sin(1.7 * j + 0.6)
            x = varispeed(shots[base][var], rate) if rate != 1.0 else shots[base][var].copy()
        if "dur" in e and len(x) > int(e["dur"] * SR):       # keep the end, fade the new start in
            x = x[-int(e["dur"] * SR):].copy()
            k = int(0.35 * len(x))
            x[:k] *= (np.arange(k) / k)[:, None] ** 1.5
        if "rise_db" in e:                                   # quiet at first, building to the end
            u = (np.arange(len(x)) + 1) / len(x)
            x = x * db(-e["rise_db"] * (1 - u ** 1.3))[:, None]
            x[-int(0.012 * SR):] *= np.linspace(1, 0, int(0.012 * SR))[:, None]
        if "orbit" in e:                                     # the line runs around the player: once round
            mid = x.mean(1, keepdims=True)
            x = pan(0.6 * mid + 0.4 * x, e["orbit"] * np.sin(2 * np.pi * np.arange(len(x)) / len(x))) + 0.4 * (x - mid)
        if name in ("whoosh", "whoosh_big", "ramp"):
            x = travel(x, e.get("direction", 1), 0.9 if name == "whoosh_big" else 0.35 if name == "ramp" else 0.75)
        if "pan" in e:
            x = pan(x, e["pan"])
        x = stereo(x)
        amp = np.abs(x).max(1)
        env = envelope(x, 10)
        k0 = int(round(tsec * SR))
        if e["mode"] == "end":                               # the sound ENDS on the frame
            k = k0 - len(x)
        elif e["mode"] == "peak":                            # its loudest point sits on the frame
            k = k0 - int(np.argmax(env))
        elif e["mode"] == "main":                            # shutter: the loudest clack (most energy in 5 ms) lands on the frame, the first leads in
            k = k0 - int(np.argmax(envelope(amp, 5)))
        elif e["mode"] == "start":                           # it begins on the frame
            k = k0
        else:                                                # onset: its first transient sits on the frame
            k = k0 - int(np.argmax(amp > 0.05 * amp.max()))
        # level: g dB against the music in this sound's own band
        lo, hi = spec["band"]
        if (lo, hi) not in mus_track:
            mus_track[(lo, hi)] = st_db(band_sig(music, lo, hi), 0.08)
        mt = mus_track[(lo, hi)]
        own = st_db(band_sig(x, lo, hi), 0.03 if base in ("shutter", "shutter_big", "burstframe") else 0.05)
        if "fixed" in e:
            gain, against = e["fixed"], None
        else:
            if e.get("ref") == "body":                       # long sound: its typical level against the music's typical level over the same stretch
                a, b = max(k, 0), min(k + len(x), N)
                if name == "firebed":
                    b = min(b, int(key["hero"][2] / FPS * SR))
                if name == "embers":
                    b = min(b, int(key["title"][1] / FPS * SR))
                own_l = float(np.percentile(own[a - k + int(0.02 * SR):b - k], 60 if name == "firebed" else 90))
                local = float(np.percentile(mt[a:b], 50))
            else:
                pk = k + int(np.argmax(own))
                seg = mt[max(0, pk - int(0.10 * SR)):max(1, min(N, pk + int(0.12 * SR)))]
                own_l, local = float(own.max()), float(np.percentile(seg, 80)) if len(seg) else -30.0
            want = max(local, -34.0) + e["g"] - own_l
            gain = float(np.clip(want, -30.0, e["cap"]))
            against = round(e["g"] + gain - want, 1)
        a, b = max(k, 0), min(k + len(x), N + SR)
        bus[spec["bus"]][a:b] += db(gain) * x[a - k:b - k]
        srcs = sorted({s for q in ([files[base][(i + qq) % len(files[base])] for qq in range(e.get("count", 1))]) for s in sources[os.path.splitext(q)[0]]["files"]})
        log.append(dict(name=name, frame=e["frame"], placement=e["mode"], oneshot=files[base][var] if name != "strobe" else [files[base][(i + q) % len(files[base])] for q in range(e["count"])],
                        source_recordings=srcs, gain_db=round(gain, 1), level_vs_music_in_band_db=against, band_hz=[lo, hi],
                        pan=("travels " + ("right to left" if e["direction"] < 0 else "left to right")) if "direction" in e and name in ("whoosh", "whoosh_big", "ramp") else ("once around, +-%.1f" % e["orbit"]) if "orbit" in e else e.get("pan", 0.0),
                        speed=round(rate, 4), bus=spec["bus"], starts_frame=round(max(k, 0) / SR * FPS, 2), ends_frame=round(min(k + len(x), N) / SR * FPS, 2), what=e["why"],
                        **({"whip_cut_frame": e["whip"]} if "whip" in e else {}), **({"clicks_at_frames": [e["frame"] + q * e["step"] for q in range(e["count"])]} if name == "strobe" else {})))

    # ---- one room for all (send), then the two picture-driven envelopes: hard cut after the fire, title fading with the picture
    h0, hig, h1 = key["hero"]
    tig, tf0, tend = key["title"]
    n = N + SR
    send_main = sum(db(SEND_DB[b]) * bus[b] for b in ("click", "air", "hit"))
    main_bus = bus["click"] + bus["air"] + bus["hit"] + rack.room(send_main)
    hero = bus["hero"] + rack.room(db(SEND_DB["hero"]) * bus["hero"])
    cut = np.ones(n)
    k1, kf = int(round(h1 / FPS * SR)), int(0.010 * SR)
    cut[k1 - kf:k1] = np.linspace(1, 0, kf)
    cut[k1:] = 0
    hero *= cut[:, None]
    title = bus["title"] + rack.room(db(SEND_DB["title"]) * bus["title"])
    tt = np.arange(n) / SR * FPS
    title *= (np.clip((tend - tt) / (tend - tf0), 0, 1) ** 1.2)[:, None]
    sfx = (main_bus + hero + title)[:N]
    sfx[-int(0.005 * SR):] *= np.linspace(1, 0, int(0.005 * SR))[:, None]
    assert np.abs(sfx[k1:k1 + 4800] - main_bus[k1:k1 + 4800]).max() < 1e-9      # nothing of the fire after the cut

    # ---- mix: music + effects through Pro-L 2; the ceiling is lowered until the measured true peak is under the limit
    pre = music + sfx
    ceil = CEIL_DBTP - 0.2
    for _ in range(8):
        mix = rack.limit(pre, ceil)[:N]
        q = np.round(np.clip(mix, -1, 1) * 8388607) / 8388607          # as it will be stored
        tp = true_peak_db(q)
        if tp <= CEIL_DBTP - 0.05:
            break
        ceil -= 0.1
    gr = 20 * np.log10((envelope(mix, 5) + 1e-9) / (envelope(pre, 5) + 1e-9))[SR // 10:N - SR]
    rack.info["limiter"].update(ceiling_set_dbtp=round(ceil, 2), true_peak_measured_dbtp=round(tp, 2), deepest_gain_change_db=round(float(gr.min()), 2),
                                share_of_time_more_than_half_a_db=round(float((gr < -0.5).mean()), 4))
    save(os.path.join(out_dir, "mix.wav"), mix)
    save(os.path.join(out_dir, "sfx_stem.wav"), sfx)
    save(os.path.join(out_dir, "music_stem.wav"), music)
    json.dump(log, open(os.path.join(out_dir, "events.json"), "w"), indent=1)
    rack.info.update(music_gain_db=MUSIC_GAIN_DB, final_fade_frames=fade_frames, room_send_db=SEND_DB, key_frames=key,
                     fire_bus_after_the_cut=dict(cut_frame=h1, fade_ms=10, largest_sample_after_cut=float(np.abs(hero[k1:]).max()), level_10ms_before_cut_dbfs=round(todb(np.abs(bus["hero"][k1 - 2 * kf:k1 - kf]).max()), 1)))
    json.dump(rack.info, open(os.path.join(out_dir, "chain.json"), "w"), indent=1)

    l_mix, l_sfx, l_mus = lufs(mix), lufs(sfx), lufs(music)
    print(f"{len(log)} sounds; mix {l_mix:.2f} LUFS, music stem {l_mus:.2f}, effects stem {l_sfx:.2f}; true peak {tp:.2f} dBTP (Pro-L 2 ceiling {ceil:.2f}); "
          f"effects peak {todb(np.abs(sfx).max()):.1f} dBFS; limiter deepest {gr.min():.1f} dB, working more than 0.5 dB on {100 * (gr < -0.5).mean():.1f} % of the time")
    if ref_mix and os.path.exists(ref_mix):
        print(f"reference mix {lufs(load(ref_mix)):.2f} LUFS")
    print("  per sound: frame : gain dB (level against the music in the sound's own band, dB)")
    for name in sorted(set(r["name"] for r in log)):
        rows = [r for r in log if r["name"] == name]
        print(f"  {name:12s} x{len(rows):2d}  " + "  ".join(f"f{r['frame']:g}:{r['gain_db']:+.0f}" + (f"({r['level_vs_music_in_band_db']:+.0f})" if r["level_vs_music_in_band_db"] is not None else "(set)") for r in rows))


if __name__ == "__main__":
    main(*sys.argv[1:7])
