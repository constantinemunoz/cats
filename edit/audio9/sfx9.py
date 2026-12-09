"""sfx9.py  -  sound for the v9 picture. Reuses the v8 pipeline (scripts/sfx8.py: plug-in rack, loudness, helpers, level rule).
  python -I sfx9.py
Music: the same aligned 31.5 s source the v8 music stem was made from, -2 dB, 3 ms fade-in, v8's final fade (21 frames).
Sounds: real recordings (camera shutters, burst frames, the body check) from edit/audio8/custom, everything else from the
Strudel kit (strudel/kit/wav). Each sound goes through FabFilter Pro-Q 4 + Saturn 2, a ValhallaRoom send, and the mix through
Pro-L 2, exactly as in v8. Levels: g dB against the music in the sound's own band where the sound is loudest (v8 rule), capped.
Writes premiere9/mix.wav, music_stem.wav, sfx_stem.wav and edit/v9/audio9/{events.json, chain.json, report.json, oneshots/}.
"""
import sys, os, json, math
import numpy as np

S = "<USER_HOME>/AppData/Local/Temp/claude/s/770134434055/scratchpad"
sys.path.insert(0, S + "/scripts")
import sfx8 as v

SR, FPS = 48000, 30
SPF = SR // FPS
EV = S + "/edit/v9/events_v9.json"
MUSIC = "<USER_HOME>/OneDrive/Documents/JRCATS/JRCATS_hype_edit_music_no_fade.wav"
V8 = "<USER_HOME>/OneDrive/Documents/JRCATS/edit_project/v8/premiere/"
REC = S + "/edit/audio8/custom"
KIT = S + "/strudel/kit/wav"
OUT = S + "/premiere9"
A9 = S + "/edit/v9/audio9"
MUSIC_GAIN_DB, FADE_FRAMES, CEIL_DBTP = -2.0, 21, -1.0
db, todb = v.db, v.todb

# kind: Pro-Q 4 bands | Saturn 2 | bus | band the sound is levelled in
CH = dict(v.SOUND)                                           # shutter, shutter_big, burstframe, bodycheck ... as in v8
CH.update({
    "kwhoosh": dict(eq=[("Low Cut", 300, 0, 0.7, "24 dB/oct"), ("Bell", 800, -3.0, 0.9), ("High Shelf", 5000, 3.0, 0.7)], sat=("Gentle Saturation", 15), bus="air", band=(400, 6000)),
    "kriser":  dict(eq=[("Low Cut", 500, 0, 0.7, "24 dB/oct")], sat=("Gentle Saturation", 10), bus="air", band=(1500, 12000)),
    "ksuck":   dict(eq=[("Low Cut", 320, 0, 0.7, "24 dB/oct"), ("Bell", 800, -3.0, 0.9), ("High Shelf", 5000, 3.0, 0.7)], sat=("Gentle Saturation", 15), bus="air", band=(400, 6000)),
    "kimpact": dict(eq=[("Low Cut", 45, 0, 0.7, "18 dB/oct"), ("Bell", 280, -3.0, 1.0)], sat=("Warm Tape", 25), bus="hit", band=(50, 700)),
    "kbody":   dict(eq=[("Low Cut", 160, 0, 0.7, "24 dB/oct"), ("Bell", 2500, 2.0, 0.8)], sat=("Warm Tape", 25), bus="hit", band=(200, 4000)),
    "kboom":   dict(eq=[("Low Cut", 42, 0, 0.7, "24 dB/oct"), ("Bell", 280, -2.0, 1.0)], sat=("Warm Tape", 20), bus="hit", band=(50, 400)),
    "ksub":    dict(eq=[("Low Cut", 30, 0, 0.7, "18 dB/oct"), ("High Cut", 400, 0, 0.7, "12 dB/oct")], sat=("Gentle Saturation", 10), bus="dry", band=(35, 200)),
    "kglitch": dict(eq=[("Low Cut", 400, 0, 0.7, "24 dB/oct")], sat=("Gentle Saturation", 10), bus="click", band=(1000, 9000)),
    "kflick":  dict(eq=[("Low Cut", 1500, 0, 0.7, "24 dB/oct")], sat=("Gentle Saturation", 10), bus="click", band=(2000, 12000)),
    "klamp":   dict(eq=[("Low Cut", 140, 0, 0.7, "18 dB/oct")], sat=("Gentle Saturation", 10), bus="cg", band=(300, 6000)),
    "klampson": dict(eq=[("Low Cut", 45, 0, 0.7, "18 dB/oct")], sat=("Warm Tape", 15), bus="cg", band=(100, 6000)),
    "khum":    dict(eq=[("Low Cut", 100, 0, 0.7, "18 dB/oct")], sat=("Gentle Saturation", 10), bus="cg", band=(100, 2500)),
    "klogo":   dict(eq=[("Low Cut", 42, 0, 0.7, "24 dB/oct")], sat=("Warm Tape", 15), bus="logo", band=(100, 6000)),
    "kneon":   dict(eq=[("Low Cut", 110, 0, 0.7, "18 dB/oct")], sat=("Gentle Saturation", 10), bus="logo", band=(100, 3000)),
})
CH["kneon3"] = dict(CH["kneon"], bus="cg3")
SEND_DB = {"click": -13.0, "air": -16.0, "hit": -20.0, "cg": -14.0, "logo": -14.0, "cg3": -14.0}      # room send per bus (the kit sounds carry their own room)
REAL = ("shutter", "shutter_big", "burstframe", "bodycheck")
TONAL = ("__6",)                                             # whoosh variants with a pitched layer: never varispeeded


def build(ev):
    """The placement. frame = where the sound's sync point goes. mode: onset | main | peak | end | sync (fixed offset) | start."""
    E = []
    add = lambda **k: E.append(k)
    W = lambda f, file, g, cap, why: add(file=file, kind="kwhoosh", frame=f, mode="peak", g=g, cap=cap, why=why)
    big = sorted(f["f"] for f in ev["flashes"] if f["stops"] >= 2.0)                       # 458, 636, 886, 901
    trumpet = [f for f in ev["trumpet_hits"] if any(q["f"] == f for q in ev["flashes"])]     # 58 ... 344
    mid = sorted(f["f"] for f in ev["flashes"] if 1.0 <= f["stops"] < 2.0)                   # 515, 615, 686, 801, 858
    drop = ev["drop"]
    # ---------------- real camera shutters: on the flashes only (not on every cut)
    for i, f in enumerate(trumpet):
        add(file="shutter", kind="shutter", frame=f, mode="main", g=0.0, cap=-5.0, pan=round(0.18 * math.sin(i * 1.9 + 0.5), 3), why="intro cut on a trumpet hit, flash")
    for f in mid:
        add(file="shutter", kind="shutter", frame=f, mode="main", g=-1.0, cap=-5.0, pan=round(0.15 * math.sin(f), 3), why="light flash")
    for f in big:
        add(file="shutter_big", kind="shutter_big", frame=f, mode="main", g=1.0, cap=-7.0, why="flash on a hit")
    for s in ev["strobes"]:
        add(file="burstframe", kind="burstframe", name="strobe", frame=s["f0"], mode="onset", g=-1.0, cap=-6.0, count=3, step=4, pan=round(0.2 * math.sin(s["f0"]), 3),
            why="strobe %d-%d: camera burst of three, every other flip" % (s["f0"], s["f1"]))
    # ---------------- cg1: the house lamps strike on
    c1 = ev["cg"]["cg1_lights_strike"]
    add(file="lamphum_rise__1", kind="khum", frame=c1["hit"], mode="end", dur=c1["hit"] / FPS, g=-2.0, cap=-12.0, ref="body", why="electrical hum rising until the lights are on")
    lamps = list(range(c1["lamps_strike"][0], c1["lamps_strike"][1] + 1, 2))                # 19, 21, 23, 25, 27
    for i, f in enumerate(lamps):
        add(file="lampstrike__%d" % (i + 1 if i < 4 else 6), kind="klamp", frame=f, mode="onset", g=1.0 + 1.2 * i, cap=-10.5 + 0.5 * i, pan=round((-0.55, 0.5, -0.38, 0.3, 0.0)[i], 2),
            why="lamp bank %d of %d strikes on (toward the camera: louder, narrower)" % (i + 1, len(lamps)))
    add(file="lampson__1", kind="klampson", frame=c1["hit"], mode="onset", g=3.0, cap=-8.0, why="cg1 hit: all lights on")
    # ---------------- cg2: lights down, the crest ignites
    c2 = ev["cg"]["cg2_lights_down"]["frames"]
    W((c2[0] + c2[1]) // 2, "whoosh_short__2", 0.0, -11.0, "rotational whip as the house lights go down")
    ig = ev["cg"]["cg2_crest_ignite"]
    add(file="logoignite__1", kind="klogo", frame=ig, mode="sync", sync_ms=4000 / 30, g=2.0, cap=-8.0, why="crest ignites: 4-frame zap over the write-on, boom on the frame, shimmer")
    add(file="neonhum_loop__1", kind="kneon", frame=ig, mode="start", offset_ms=5.0, fade_in=0.15, g=-9.0, cap=-16.0, ref="body", why="neon hum under the lit crest until the cut (5 ms after the boom: no shared noise start)")
    # ---------------- cg3: the camera whips up into the lights
    c3 = ev["cg"]["cg3_look_up"]
    W((c3["tilt_whip"][0] + c3["tilt_whip"][1]) // 2, "whoosh_short__3", -2.0, -9.0, "tilt whip up into the ceiling lights")
    add(file="flicker__5", kind="kflick", frame=c3["hit"], mode="onset", g=0.0, cap=-11.0, why="light pulse")
    add(file="impact__1", kind="kimpact", frame=c3["hit"], mode="onset", offset_ms=4.0, g=-3.0, cap=-14.0, why="soft thump under the light pulse (4 ms after the flicker: two noise-based kit layers never start on the same sample)")
    add(file="neonhum_loop__1", kind="kneon3", frame=c3["hit"], mode="start", offset_ms=5.0, fade_in=0.25, g=-12.0, cap=-20.0, ref="body", why="very soft lamp hum under the slow push-in, ends with the shot")
    for i, f in enumerate(c3.get("lamp_breaths", [])[1:]):                                 # 380, 387, 394: on the hi-hats
        add(file=("flicker__6", "flicker__1", "flicker__6")[i % 3], kind="kflick", frame=f, mode="onset", g=-5.0, cap=-15.0, pan=(-0.3, 0.3, -0.15)[i % 3], why="rink lamps breathe on the hi-hat (very soft)")
    # ---------------- into the drop
    add(file="riser_1bar__1", kind="kriser", frame=drop, mode="end", g=-1.0, cap=-10.0, why="one-bar riser over the huddle, ends on the drop")
    W(drop - 4, "whoosh_med__3", -2.0, -7.0, "whip pan into the drop: builds and stops on the cut")
    # ---------------- hits: the drop, bar-line flashes and shakes, the goal, the final hit
    def hit(f, file, kind, g, cap, why, body=None, maxdur=None, bcap=None):
        add(file=file, kind=kind, frame=f, mode="onset", g=g, cap=cap, why=why, tag="hit%d" % f, **({"maxdur": maxdur} if maxdur else {}))
        if body is not None:
            add(file=file, kind="kbody", frame=f, mode="lock", lock="hit%d" % f, g=body, cap=cap - 3.0 if bcap is None else bcap, why=why + " - body and crack of the same sound (above 160 Hz) so it reads on small speakers", **({"maxdur": min(maxdur, 0.8)} if maxdur else {}))
    hit(drop, "boom__1", "kboom", 3.0, -10.0, "THE DROP: boom (low layer kept under the music's own kick and bass)", body=-2.0, maxdur=1.4, bcap=-11.5)
    hit(515, "impact__3", "kimpact", 0.0, -11.0, "bar line: flash + shake", body=-3.0)
    hit(615, "impact__4", "kimpact", 1.0, -10.0, "the bass returns, colour snaps back: flash + shake", body=-2.0)
    add(file="bodycheck", kind="bodycheck", frame=636, mode="onset", g=4.0, cap=-5.0, why="THE HIT: real body check into the boards")
    hit(636, "impact__5", "kimpact", -1.0, -12.0, "THE HIT: low slam under the recording")
    hit(686, "impact__2", "kimpact", -1.0, -12.0, "bar line: flash + shake", body=-4.0)
    hit(746, "impact__1", "kimpact", -2.0, -13.0, "shake as the jersey crosses the lens", body=-4.0)
    hit(801, "impact__2", "kimpact", -1.0, -12.0, "bar line: flash + shake", body=-4.0)
    hit(844, "impact__3", "kimpact", 0.0, -11.0, "the bass returns: negative flash + shake", body=-3.0)
    hit(858, "impact__3", "kimpact", 0.0, -11.0, "bar line: flash + shake", body=-3.0)
    hit(886, "boom__2", "kboom", 2.0, -11.0, "GOAL: boom with shimmer tail", body=-2.0, maxdur=1.8)
    hit(901, "impact__6", "kimpact", 2.0, -10.0, "FINAL hit", body=-2.0)
    add(file="subdrop__2", kind="ksub", frame=886, mode="start", fixed=-18.0, why="GOAL: slow sub drop under the boom")
    # ---------------- bass gaps: sub drop into the hole, swell back into the bass
    g1, g2 = ev["bass_gaps"]
    add(file="subdrop__3", kind="ksub", frame=g1["f0"], mode="start", fixed=-14.0, cut_at=g1["f1"], why="bass gap opens: sub dive, gone before the bass returns")
    add(file="riser_short__1", kind="kriser", frame=g1["f1"], mode="end", g=-2.0, cap=-11.0, why="two-hat riser through the bass gap, ends where the bass returns")
    add(file="subdrop__1", kind="ksub", frame=g2["f0"], mode="start", fixed=-14.0, cut_at=g2["f1"], why="bass gap opens: sub drop, gone before the bass returns")
    add(file="suckback__2", kind="ksuck", frame=g2["f1"], mode="end", dur=0.55, g=-3.0, cap=-11.0, why="reverse swell through the bass gap, stops dead on the negative flash")
    add(file="suckback__1", kind="ksuck", frame=636, mode="end", g=-3.0, cap=-10.0, why="suck-back as the speed ramp lands on the hit")
    # ---------------- transitions
    rl, lr, n_rl, n_lr = ["whoosh_short_rl__1", "whoosh_short_rl__2"], ["whoosh_short_lr__1", "whoosh_short_lr__2"], 0, 0
    for t in ev["transitions"]:
        f, ty, d = t["f"], t["type"], t.get("direction", "")
        if ty == "slide":
            if "right to left" in d:
                W(f, rl[n_rl % 2], -4.0, -10.0, "slide: " + d); n_rl += 1
            else:
                W(f, lr[n_lr % 2], -4.0, -10.0, "slide: " + d); n_lr += 1
        elif ty == "panel push-in":
            add(file="whoosh_short_rl__2", kind="kwhoosh", frame=f + 1, mode="peak", g=-3.0, cap=-13.0, floor=-16.0, why="panel: " + d + " (small)")
        elif ty == "spin":
            W(f, "whoosh_short_lr__6" if d == "clockwise" else "whoosh_short_rl__6", -3.0, -9.0, "spin " + d)
        elif ty == "zoom":
            W(f, {487: "whoosh_short__1", 686: "whoosh_short__4", 858: "whoosh_short__3"}.get(f, "whoosh_short__1"), -4.0, -10.0, "zoom " + d)
        elif ty == "warp":
            W(f, "whoosh_med__2" if f < 800 else "whoosh_med__5", -3.0, -9.0 if f < 800 else -11.0, "warp")
        elif ty == "body wipe":
            W(f, "whoosh_med_rl__6", -2.0, -8.0, "body wipe: " + d)
        elif ty == "zoomblur" and f > 890:
            W(f, "whoosh_med__4", -3.0, -10.0, "zoom blur into the final shot")
        elif ty == "glitch":
            add(file="glitch__6" if f < 600 else "glitch__5", kind="kglitch", frame=f, mode="onset", g=-3.0, cap=-11.0, maxdur=(t["window"][1] - t["window"][0] + 1.5) / FPS, why="glitch cut")
    E.sort(key=lambda e: (e["frame"], e["file"], e["kind"]))
    return E


def feature(x, mode, e):
    """Where the sync point of the placed sound really is (samples from its start), measured another way than the placement does."""
    a = np.abs(x).max(1)
    if mode == "start":
        return int(np.argmax(a > 0))                                   # a bed / a slow-attack sound: its first sounding sample
    if mode in ("onset", "lock"):
        return int(np.argmax(a >= 0.10 * a.max()))                     # 10 % of the peak (the placement uses 5 %)
    if mode == "peak":
        n = 480                                                        # 10 ms mean-square window, centred, by running sum
        c = np.concatenate([[0.0], np.cumsum((x ** 2).sum(1))])
        i = np.arange(0, len(x) - n)
        return int(np.argmax(c[i + n] - c[i])) + n // 2
    if mode == "main":
        n = 240
        c = np.concatenate([[0.0], np.cumsum(a)])
        i = np.arange(0, len(x) - n)
        return int(np.argmax(c[i + n] - c[i])) + n // 2
    if mode == "end":
        return int(np.nonzero(a > 0)[0][-1]) + 1
    if mode == "sync":
        return int(round(e["sync_ms"] / 1000 * SR))


def main():
    ev = json.load(open(EV))
    total = ev["frames"]
    N = total * SPF
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(A9 + "/oneshots", exist_ok=True)
    E = build(ev)
    rack = v.Rack()
    sources = json.load(open(REC + "/sources.json"))

    # ---- one-shots through Pro-Q 4 + Saturn 2 (per kind)
    need = {}
    for e in E:
        need.setdefault(e["kind"], set()).add(e["file"])
    shots = {}
    for kind, files in need.items():
        spec = CH[kind]
        rack.set_chain(kind, spec["eq"], spec["sat"])
        for f in sorted(files):
            if kind in REAL:
                fns = sorted(q for q in os.listdir(REC) if q.lower().endswith(".wav") and q.split("__")[0] == f)
                shots[(kind, f)] = [(q, rack.shape(v.load(os.path.join(REC, q)))) for q in fns]
            else:
                shots[(kind, f)] = [(f + ".wav", rack.shape(v.load(os.path.join(KIT, f + ".wav"))))]
            for q, y in shots[(kind, f)]:
                v.save(os.path.join(A9, "oneshots", kind + "." + q), db(-3) * y)
    print("one-shots:", ", ".join("%s x%d" % (k, len(s)) for k, s in need.items()))

    # ---- music exactly as in v8
    src = v.load(MUSIC)
    assert len(src) >= N
    t = np.arange(N) / SR
    mfade = np.clip(t / 0.003, 0, 1) * np.clip((N - np.arange(N)) / (FADE_FRAMES / FPS * SR), 0, 1)
    music = db(MUSIC_GAIN_DB) * src[:N] * mfade[:, None]

    # ---- place
    bus = {b: np.zeros((N + SR, 2)) for b in ("click", "air", "hit", "dry", "cg", "logo", "cg3")}
    mus_track, used, log, locks, placed = {}, {}, [], {}, []
    order = sorted(range(len(E)), key=lambda i: E[i]["mode"] == "lock")          # main layers first
    for j in order:
        e = E[j]
        kind, file, spec = e["kind"], e["file"], CH[e["kind"]]
        k0 = int(round(e["frame"] * SPF))
        pool = shots[(kind, file)]
        i = used.get((kind, file), 0)
        rate = 1.0
        if e.get("name") == "strobe":
            fr = [pool[(i + q) % len(pool)][1] for q in range(e["count"])]
            names = [pool[(i + q) % len(pool)][0] for q in range(e["count"])]
            used[(kind, file)] = i + e["count"]
            x = v.burst_of(fr, e["count"], e["step"] / FPS)
        else:
            used[(kind, file)] = i + 1
            names = [pool[i % len(pool)][0]]
            x = pool[i % len(pool)][1]
            if kind in ("shutter", "shutter_big"):
                rate = 1 + 0.015 * math.sin(1.7 * j + 0.6)
            elif kind == "kwhoosh" and not any(s in file for s in TONAL):
                rate = 1 + 0.04 * math.sin(1.7 * j + 0.6)                  # each instance a hair different, as in v8 (noise only: nothing to detune)
            x = v.varispeed(x, rate) if rate != 1.0 else x.copy()
        if "dur" in e and len(x) > int(e["dur"] * SR):                   # keep the end, fade the new start in
            x = x[-int(e["dur"] * SR):].copy()
            k = int(0.35 * len(x))
            x[:k] *= (np.arange(k) / k)[:, None] ** 1.5
        if "maxdur" in e and len(x) > int(e["maxdur"] * SR):             # keep the start, fade the new end out
            x = x[:int(e["maxdur"] * SR)].copy()
            k = min(int(0.4 * len(x)), int(0.5 * SR)) if e["maxdur"] > 0.5 else int(0.008 * SR)
            x[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
        if "fade_in" in e:
            k = int(e["fade_in"] * SR)
            x[:k] *= np.linspace(0, 1, k)[:, None]
        if "pan" in e:
            x = v.pan(x, e["pan"])
        x = v.stereo(x)
        amp = np.abs(x).max(1)
        env = v.envelope(x, 10)
        mode = e["mode"]
        off = int(round(e.get("offset_ms", 0.0) / 1000 * SR))            # deliberate offset from the frame (start / onset modes)
        if mode == "end":
            k = k0 - len(x)
        elif mode == "peak":
            k = k0 - int(np.argmax(env))
        elif mode == "main":
            k = k0 - int(np.argmax(v.envelope(amp, 5)))
        elif mode == "start":
            k = k0 + off
        elif mode == "sync":
            k = k0 - int(round(e["sync_ms"] / 1000 * SR))
        elif mode == "lock":
            k = locks[e["lock"]]
        else:
            k = k0 + off - int(np.argmax(amp > 0.05 * amp.max()))
        if "tag" in e:
            locks[e["tag"]] = k
        if "cut_at" in e:                                                # gone by this frame (60 ms fade)
            kc = int(round(e["cut_at"] * SPF)) - k
            if kc < len(x):
                x = x[:kc].copy()
                q = int(0.06 * SR)
                x[-q:] *= np.linspace(1, 0, q)[:, None]
        lo, hi = spec["band"]
        if (lo, hi) not in mus_track:
            mus_track[(lo, hi)] = v.st_db(v.band_sig(music, lo, hi), 0.08)
        mt = mus_track[(lo, hi)]
        own = v.st_db(v.band_sig(x, lo, hi), 0.03 if kind in ("shutter", "shutter_big", "burstframe", "kglitch") else 0.05)
        if "fixed" in e:
            gain, against = e["fixed"], None
        else:
            if e.get("ref") == "body":
                a, b = max(k, 0), min(k + len(x), N)
                own_l = float(np.percentile(own[a - k + int(0.02 * SR):b - k], 90))
                local = float(np.percentile(mt[a:b], 50))
            else:
                pk = k + int(np.argmax(own))
                seg = mt[max(0, pk - int(0.10 * SR)):max(1, min(N, pk + int(0.12 * SR)))]
                own_l, local = float(own.max()), float(np.percentile(seg, 80)) if len(seg) else -30.0
            want = max(local, -34.0) + e["g"] - own_l
            gain = float(np.clip(want, e.get("floor", -30.0), e["cap"]))
            against = round(e["g"] + gain - want, 1)
        y = db(gain) * x
        a, b = max(k, 0), min(k + len(x), N + SR)
        bus[spec["bus"]][a:b] += y[a - k:b - k]
        fpos = k + feature(x, mode, e)
        target = k0 + (off if mode in ("start", "onset") else 0)
        src_rec = sorted({s for q in names for s in sources[os.path.splitext(q)[0]]["files"]}) if kind in REAL else "Strudel kit (synthesis)"
        L, R = float(np.sqrt((y[:, 0] ** 2).mean())), float(np.sqrt((y[:, 1] ** 2).mean()))
        trav = {}
        if kind == "kwhoosh":                                            # which side the sound is on before and after its pass-by (dry part: 0.2 s either side)
            pk_i = int(np.argmax(env))
            on = np.nonzero(env > 0.1 * env.max())[0]
            ra, fa = pk_i - int(on[0]), int(on[-1]) - pk_i                # rise and fall of the sound (down to 10 % of its peak level)
            bal = lambda seg: round(todb(np.sqrt((seg[:, 1] ** 2).mean()) + 1e-9) - todb(np.sqrt((seg[:, 0] ** 2).mean()) + 1e-9), 1)
            trav = dict(right_minus_left_db_before_passby=bal(y[pk_i - int(0.8 * ra):pk_i - int(0.4 * ra)]), right_minus_left_db_after_passby=bal(y[pk_i + int(0.4 * fa):pk_i + int(0.8 * fa)]),
                        travels=("right to left" if "_rl__" in file else "left to right" if "_lr__" in file else "centre"))
        log.append(dict(frame=e["frame"], sound=file if e.get("name") != "strobe" else "strobe burst", oneshot=names if len(names) > 1 else names[0], kind=kind, source=src_rec, placement=mode,
                        gain_db=round(gain, 1), peak_dbfs=round(todb(np.abs(y).max()), 1), rms_dbfs=round(todb(np.sqrt((y ** 2).mean())), 1), level_vs_music_in_band_db=against, band_hz=[lo, hi],
                        balance_right_minus_left_db=round(todb(R + 1e-9) - todb(L + 1e-9), 1), speed=round(rate, 4), bus=spec["bus"],
                        starts_frame=round(max(k, 0) / SPF, 2), ends_frame=round(min(k + len(x), N) / SPF, 2),
                        sync_point_measured_frame=round(fpos / SPF, 4), sync_error_ms=round((fpos - target) / SR * 1000, 3), what=e["why"], **trav,
                        **({"deliberate_offset_from_the_frame_ms": e["offset_ms"]} if "offset_ms" in e else {}),
                        **({"clicks_at_frames": [e["frame"] + q * e["step"] for q in range(e["count"])]} if e.get("name") == "strobe" else {})))
        placed.append((log[-1], k, y))
    log.sort(key=lambda r: (r["frame"], r["sound"], r["kind"]))

    # ---- room send, picture-driven envelopes
    n = N + SR
    tt = np.arange(n) / SPF
    main_bus = bus["click"] + bus["air"] + bus["hit"] + bus["dry"] + rack.room(sum(db(SEND_DB[b]) * bus[b] for b in ("click", "air", "hit")))
    cut1 = ev["cuts"][1]["f"]                                             # 58: the lamp shimmer is gone by the cut
    cg = (bus["cg"] + rack.room(db(SEND_DB["cg"]) * bus["cg"])) * np.clip((cut1 - tt) / 6.0, 0, 1)[:, None]
    cut3 = next(c["f"] for c in ev["cuts"] if c["f"] > ev["cg"]["cg2_crest_ignite"])       # 172: crest tail and neon end with the shot
    logo = (bus["logo"] + rack.room(db(SEND_DB["logo"]) * bus["logo"])) * np.clip((cut3 - tt) / 1.5, 0, 1)[:, None]
    cut4 = next(c["f"] for c in ev["cuts"] if c["f"] > ev["cg"]["cg3_look_up"]["hit"])          # 401: the lamp hum ends with the shot
    cg3 = (bus["cg3"] + rack.room(db(SEND_DB["cg3"]) * bus["cg3"])) * np.clip((cut4 - tt) / 3.0, 0, 1)[:, None]
    sfx = (main_bus + cg + logo + cg3)[:N] * np.clip((N - np.arange(N)) / (FADE_FRAMES / FPS * SR), 0, 1)[:, None]      # fades with the music and the picture
    sfx[-int(0.005 * SR):] *= np.linspace(1, 0, int(0.005 * SR))[:, None]

    # ---- mix through Pro-L 2
    pre = music + sfx
    ceil = CEIL_DBTP - 0.2
    for _ in range(8):
        mix = rack.limit(pre, ceil)[:N]
        q = np.round(np.clip(mix, -1, 1) * 8388607) / 8388607
        tp = v.true_peak_db(q)
        if tp <= CEIL_DBTP - 0.05:
            break
        ceil -= 0.1
    gr = 20 * np.log10((v.envelope(mix, 5) + 1e-9) / (v.envelope(pre, 5) + 1e-9))[SR // 10:N - SR]
    rack.info["limiter"].update(ceiling_set_dbtp=round(ceil, 2), true_peak_measured_dbtp=round(tp, 2), deepest_gain_change_db=round(float(gr.min()), 2), share_of_time_more_than_half_a_db=round(float((gr < -0.5).mean()), 4))
    v.save(OUT + "/mix.wav", mix)
    v.save(OUT + "/sfx_stem.wav", sfx)
    v.save(OUT + "/music_stem.wav", music)
    # ---- every sound looked up again in the effects stem as written to disk (cross-correlation over +-2 ms)
    dm, LG = v.load(OUT + "/sfx_stem.wav").sum(1), 96
    for row, k, y in placed:
        a, b = max(k, 0), min(k + len(y), N)
        ref = np.zeros(b - a + 2 * LG)
        a2, b2 = max(a - LG, 0), min(b + LG, N)
        ref[a2 - (a - LG):a2 - (a - LG) + (b2 - a2)] = dm[a2:b2]
        c = np.correlate(ref, y[a - k:b - k].sum(1), "valid")
        row["lag_in_sfx_stem_on_disk_samples"] = int(np.argmax(c)) - LG
    json.dump(log, open(A9 + "/events.json", "w"), indent=1)
    rack.info.update(music_gain_db=MUSIC_GAIN_DB, music_source=MUSIC, final_fade_frames=FADE_FRAMES, room_send_db=SEND_DB,
                     bus_envelopes={"cg": "fades to nothing over frames %d-%d" % (cut1 - 6, cut1), "logo": "fades over the last 1.5 frames before the cut at %d" % cut3, "cg3": "fades over the last 3 frames before the cut at %d" % cut4, "all": "v8 final fade, with the music"})
    json.dump(rack.info, open(A9 + "/chain.json", "w"), indent=1)
    np.save(A9 + "/_pre_limiter.npy", pre.astype(np.float32))
    print("%d sounds; mix %.2f LUFS, music stem %.2f, effects stem %.2f; true peak %.2f dBTP (ceiling %.2f); effects peak %.1f dBFS; pre-limiter peak %.2f dBFS; limiter deepest %.1f dB, >0.5 dB on %.2f %% of the time" % (
        len(log), v.lufs(mix), v.lufs(music), v.lufs(sfx), tp, ceil, todb(np.abs(sfx).max()), todb(np.abs(pre).max()), gr.min(), 100 * (gr < -0.5).mean()))
    for r in log:
        print("  f%-6g %-20s %-11s %-6s gain %+6.1f pk %+6.1f vs music %-5s R-L %+5.1f  f%.1f-%.1f sync %+.3f ms  %s" % (
            r["frame"], r["sound"], r["kind"], r["placement"], r["gain_db"], r["peak_dbfs"], r["level_vs_music_in_band_db"], r["balance_right_minus_left_db"], r["starts_frame"], r["ends_frame"], r["sync_error_ms"], r["what"][:46]))


if __name__ == "__main__":
    main()
