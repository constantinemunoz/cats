"""kit_def.py
Writes the Strudel source of every sound of the kit to kit/patterns/<name>.strudel.js and the build plan kit/kit_plan.json
(what to render, where the sync point is meant to be, how the tail is finished, what has to be verified).
All sounds are synthesis only (Strudel / superdough oscillators, noise, filters, envelopes, FM, crush, reverb).
Tempo of the song: 126.00 BPM -> one bar = one cycle at cps 0.525. Tonal centre of the song: C# (bass on C#1 = 34.65 Hz / C#2 = 69.3 Hz).
"""
import os, json, math

ROOT = os.path.dirname(os.path.abspath(__file__))
PAT = os.path.join(ROOT, "kit", "patterns")
CPS = 0.525
BAR = 1 / CPS                 # 1.904762 s
HAT = BAR / 8                 # eighth note 0.238095 s
K = []                        # the plan


def n(x):
    s = ("%.6f" % x).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def hz(x):
    return ("%d Hz" % round(x)) if x < 1000 else ("%s kHz" % n(round(x / 100) / 10))


def cyc(sec):
    """seconds -> cycles at the song tempo"""
    return n(sec * CPS)


def add(name, cat, what, seconds, layers, post="", sync=0.0, cycles=1, end=("tail",), checks=(), tuned=None, norm=-3.0, cps=CPS, raw=None, notes=(), every=0, meta=None):
    """layers: list of (comment, strudel expression). raw: complete code body instead of a stack of layers."""
    head = ["// @name    %s" % name, "// @what    %s" % what, "// @cps     %s   (%s)" % (n(cps), "1 cycle = 1 bar at 126 BPM, the tempo of the song" if abs(cps - CPS) < 1e-9 else "1 cycle = %s s" % n(1 / cps)),
            "// @seconds %s" % n(seconds), "// @cycles  %s" % n(cycles), "// @sync    %s   (seconds from the start of the cycle to the sync point)" % n(sync)]
    for t in notes:
        head.append("// " + t)
    head.append("// Strudel (https://strudel.cc): paste everything and press play. Synthesis only, no samples.")
    if raw is None:
        body = "$: stack(\n" + ",\n".join("  // %s\n  %s" % (c, code) for c, code in layers) + "\n)" + post
        if (seconds > BAR and cycles == 1) or every:
            k = max(int(seconds / BAR) + 1, every)
            body += '\n  .mask("<1 %s>")   // let the tail ring out: fires on every %s cycle only' % (" ".join(["0"] * (k - 1)), {2: "2nd", 3: "3rd"}.get(k, "%dth" % k))
    else:
        body = raw
    code = "\n".join(head) + "\nsetcps(%s)\n\n" % n(cps) + body + "\n"
    with open(os.path.join(PAT, name + ".strudel.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write(code)
    K.append(dict(name=name, cat=cat, what=what, seconds=seconds, cycles=cycles, cps=cps, sync_design_ms=round(sync * 1000, 2), end=list(end), checks=list(checks), tuned=tuned, norm_db=norm, meta=meta))


# =============================================================================================== 1. WHOOSHES
def copies(mode, P, T):
    """How a noise layer is laid out in the stereo field. Strudel's noise is one shared 2-second buffer, so two copies of the
    same layer are the same signal - which makes real panning possible with nothing but two copies.
    centre: two copies a little left and right of centre, their filters tuned a third of an octave apart and 16 ms apart in
            time (width without losing mono compatibility).
    lr/rl : two identical copies, one on each side, each with a very slow triangle 'tremolo' of full depth: one copy fades
            out while the other fades in, half a tremolo period takes the sound from one side to the other and the phase is
            set so that it crosses the centre exactly at the pass-by. tremolosync is a multiple of 0.5, so the movement
            repeats identically every second cycle (the pattern is masked to play on every second cycle)."""
    if mode == "c":
        return [dict(a=P, d=T - P, pan=0.25, fmul=0.85, dp=-0.008, g=1, fx="", tag=" (left of centre, tuned lower)"), dict(a=P, d=T - P, pan=0.75, fmul=1.18, dp=0.008, g=1, fx="", tag=" (right of centre, tuned higher)")]
    sync = math.floor(1 / (2 * max(P, T - P) * CPS)) / 2          # tremolo periods per cycle
    D = 1 / (2 * sync * CPS)                                      # seconds from one side to the other (half a period)
    ph = 0.25 - P / (2 * D)                                       # phase of the copy that fades in: half way up at the pass-by
    src, dst = (0.08, 0.92) if mode == "lr" else (0.92, 0.08)
    ns, nd = ("left", "right") if mode == "lr" else ("right", "left")
    fx = lambda phase: '.tremolosync(%s).tremoloshape("tri").tremolophase(%s).tremolodepth(1)' % (n(sync), n(phase))
    return [dict(a=P, d=T - P, pan=src, fmul=1, dp=0, g=1.8, fx=fx(ph + 0.5), tag=" (%s copy: fades out as the sound crosses over, %s ms from side to side)" % (ns, n(round(D * 1000)))),
            dict(a=P, d=T - P, pan=dst, fmul=1, dp=0, g=1.8, fx=fx(ph), tag=" (%s copy: fades in)" % nd)]


def whoosh(name, cat, what, T, P, sweep, bed=None, accent=0.5, tone=None, extra=(), room=(0.25, 0.4), mode="c", hp=320, top=12000, falls=False, notes=()):
    """sweep: dict(kind='bp'|'lp'|'hp'|'bpfall', f=, oct=, q=, gain=, src=, phaser=(rate, depth))   bed: (f, oct, gain)   tone: (note, semis, gain, lpf)"""
    L = []
    for c in copies(mode, P, T):
        k, src, f, pp = sweep["kind"], sweep.get("src", "white"), sweep["f"] * c["fmul"], P + c["dp"]
        if k == "bp":
            filt = '.hpf(%s).bpf(%s).bpq(%s).bpenv(%s).bpattack(%s).bpdecay(%s).bpsustain(0).lpf(%s)' % (n(hp), n(round(f)), n(sweep["q"]), n(sweep["oct"]), n(pp), n(T - pp), n(top))
            desc = "sweep: %s noise through a band-pass that runs %s -> %s -> back, peak at %s ms" % (src, hz(f), hz(f * 2 ** sweep["oct"]), n(P * 1000))
        elif k == "bpfall":
            filt = '.hpf(%s).bpf(%s).bpq(%s).bpenv(%s).bpattack(%s).lpf(%s)' % (n(hp), n(round(f)), n(sweep["q"]), n(-sweep["oct"]), n(T + c["dp"]), n(top))
            desc = "sweep: %s noise through a band-pass falling %s -> %s over the whole sound" % (src, hz(f * 2 ** sweep["oct"]), hz(f))
        elif k == "lp":
            filt = '.hpf(%s).lpf(%s).lpq(%s).lpenv(%s).lpattack(%s).lpdecay(%s).lpsustain(0)' % (n(hp), n(round(f)), n(sweep["q"]), n(sweep["oct"]), n(pp), n(T - pp))
            desc = "sweep: %s noise through a resonant low-pass opening %s -> %s and closing again" % (src, hz(f), hz(f * 2 ** sweep["oct"]))
        else:
            filt = '.hpf(%s).hpq(%s).hpenv(%s).hpattack(%s).hpdecay(%s).hpsustain(0).lpf(%s)' % (n(round(f)), n(sweep["q"]), n(sweep["oct"]), n(pp), n(T - pp), n(top))
            desc = "sweep: %s noise, high-pass rising %s -> %s and falling back (thin, airy)" % (src, hz(f), hz(f * 2 ** sweep["oct"]))
        ph = ".phaser(%s).phaserdepth(%s)" % (n(sweep["phaser"][0]), n(sweep["phaser"][1])) if sweep.get("phaser") else ""
        L.append((desc + c["tag"], 's("%s")%s.attack(%s).decay(%s).sustain(0)%s.gain(%s).pan(%s)%s' % (src, filt, n(c["a"]), n(c["d"]), ph, n(sweep.get("gain", 1.4) * c["g"]), n(c["pan"]), c["fx"])))
    for s2 in extra:
        L.append((s2[0], s2[1]))
    if bed:
        for c in ([dict(a=P, d=T - P, pan=0.5, tag="", g=1, fx="")] if mode == "c" else copies(mode, P, T)):
            L.append(("bed: pink noise, steep low-pass opening %s -> %s and closing (the body of the whoosh)%s" % (hz(bed[0]), hz(bed[0] * 2 ** bed[1]), c["tag"]),
                      's("pink").hpf(%s).lpf(%s).lpenv(%s).lpattack(%s).lpdecay(%s).lpsustain(0).ftype("24db").attack(%s).decay(%s).sustain(0).gain(%s).pan(%s)%s' % (
                          n(hp), n(bed[0]), n(bed[1]), n(P * 0.9), n((T - P) * 0.9), n(c["a"] * 0.9), n(c["d"]), n(bed[2] * c["g"]), n(c["pan"]), c["fx"])))
    if accent:
        w = min(0.045, P * 0.5)
        L.append(("pass-by accent: a short bright burst centred on the peak (%s ms)" % n(P * 1000),
                  's("white").hpf(2500).lpf(%s).attack(%s).decay(%s).sustain(0).gain(%s).late(%s)' % (n(top), n(w), n(1.6 * w), n(accent), cyc(P - w))))
    if tone:
        note, semis, g, lp = tone
        for c in ([dict(tag="", g=1, fx="", pan=None)] if mode == "c" else copies(mode, P, T)):
            L.append(("tone: detuned saws falling %s semitones through the pass-by (doppler), kept low in level%s" % (n(semis), c["tag"]),
                      'note("%s").s("supersaw").unison(7).detune(0.4).spread(0.85).penv(%s).pattack(%s).hpf(%s).lpf(%s).lpenv(2.5).lpattack(%s).lpdecay(%s).lpsustain(0).ftype("24db").attack(%s).decay(%s).sustain(0).gain(%s)%s%s' % (
                          note, n(-semis), n(T), n(hp), n(lp), n(P), n(T - P), n(P), n(T - P), n(g * c["g"]), "" if c["pan"] is None else ".pan(%s)" % n(c["pan"]), c["fx"])))
    post = ".room(%s).roomsize(%s).roomlp(9000)" % (n(room[0]), n(room[1])) if room else ""
    checks = ["whoosh"] + ({"lr": ["pan_lr"], "rl": ["pan_rl"], "c": []}[mode]) + (["falls"] if falls else [])
    add(name, cat, what, T + (room[1] if room else 0) + 0.3, L, post=post, sync=P, checks=checks, notes=notes, every=0 if mode == "c" else 2, meta=dict(T=T, P=P))


SHORT = [
    # T, P, sweep, bed, accent, tone, room, falls, what
    (0.25, 0.110, dict(kind="bp", f=600, oct=3.6, q=2.5), (250, 3.5, 0.9), 0.45, None, (0.25, 0.35), False, "short whoosh, bell shaped: band-pass noise sweep up and back"),
    (0.24, 0.130, dict(kind="lp", f=380, oct=4.4, q=5, gain=1.1), None, 0.4, None, (0.22, 0.35), False, "short whoosh, darker 'fwip': resonant low-pass opens and closes"),
    (0.22, 0.165, dict(kind="bp", f=450, oct=4.2, q=3), (220, 4, 0.8), 0.6, None, (0.2, 0.3), False, "short swish in: builds to a late peak and stops quickly (whip in)"),
    (0.28, 0.050, dict(kind="bpfall", f=500, oct=4.0, q=2.5), (300, 3, 0.7), 0.5, None, (0.25, 0.4), True, "short swish out: early peak, band-pass falling away (whip out)"),
    (0.20, 0.095, dict(kind="hp", f=1300, oct=2.9, q=1.5, gain=1.2), None, 0.35, None, (0.22, 0.3), False, "short airy flick: thin high-passed noise, light"),
    (0.30, 0.125, dict(kind="bp", f=700, oct=3.2, q=2, gain=1.3), (260, 3.2, 0.7), 0.4, ("c#4", 7, 0.35, 1400), (0.25, 0.4), False, "short whoosh with a tonal doppler layer (detuned saws dropping a fifth)"),
]
MED = [
    (0.55, 0.250, dict(kind="bp", f=450, oct=4.0, q=2.5), (200, 4, 0.9), 0.45, None, (0.25, 0.55), False, "medium whoosh, bell shaped band-pass sweep"),
    (0.60, 0.300, dict(kind="lp", f=300, oct=4.8, q=6, gain=1.1, phaser=(3, 0.6)), (220, 3.5, 0.6), 0.4, None, (0.25, 0.55), False, "medium whoosh, resonant low-pass sweep with a slow phaser (jet-like movement)"),
    (0.55, 0.420, dict(kind="bp", f=350, oct=4.6, q=3.5), (180, 4.5, 0.9), 0.65, None, (0.2, 0.4), False, "medium build-and-stop: slow rise, fast fall (for landing on a cut)"),
    (0.65, 0.120, dict(kind="bpfall", f=380, oct=4.4, q=3), (260, 3.5, 0.8), 0.55, None, (0.28, 0.65), True, "medium fly-away: fast attack, long tail with the band-pass falling away"),
    (0.60, 0.280, dict(kind="bp", f=500, oct=3.6, q=4, gain=1.3), (200, 3.8, 0.7), 0.4, None, (0.25, 0.55), False, "medium double whoosh: a second, lower sweep follows 60 ms behind the first (comb-like motion)"),
    (0.70, 0.300, dict(kind="bp", f=500, oct=3.4, q=2, gain=1.2), (220, 3.5, 0.7), 0.4, ("c#4", 9, 0.4, 1100), (0.28, 0.65), False, "medium heavy pass-by with tonal doppler (detuned saws dropping a sixth)"),
]
for i, (T, P, sw, bed, acc, tone, room, falls, what) in enumerate(SHORT, 1):
    whoosh("whoosh_short__%d" % i, "whoosh_short", what, T, P, sw, bed, acc, tone, room=room, falls=falls)
    if i in (1, 2, 6):
        whoosh("whoosh_short_lr__%d" % i, "whoosh_short_lr", what + " - travelling LEFT to RIGHT", T, P, sw, bed, acc, tone, room=room, mode="lr", falls=falls)
        whoosh("whoosh_short_rl__%d" % i, "whoosh_short_rl", what + " - travelling RIGHT to LEFT", T, P, sw, bed, acc, tone, room=room, mode="rl", falls=falls)
for i, (T, P, sw, bed, acc, tone, room, falls, what) in enumerate(MED, 1):
    extra = ()
    if i == 5:
        extra = (("second sweep: pink noise, band-pass 260 Hz -> 3.6 kHz -> back, starting 60 ms later, right of centre",
                  's("pink").hpf(300).bpf(260).bpq(4).bpenv(3.8).bpattack(0.26).bpdecay(0.28).bpsustain(0).attack(0.26).decay(0.28).sustain(0).gain(2.2).pan(0.65).late(%s)' % cyc(0.06)),)
    whoosh("whoosh_med__%d" % i, "whoosh_med", what, T, P, sw, bed, acc, tone, extra=extra, room=room, falls=falls)
    if i in (1, 2, 6):
        whoosh("whoosh_med_lr__%d" % i, "whoosh_med_lr", what + " - travelling LEFT to RIGHT", T, P, sw, bed, acc, tone, room=room, mode="lr", falls=falls)
        whoosh("whoosh_med_rl__%d" % i, "whoosh_med_rl", what + " - travelling RIGHT to LEFT", T, P, sw, bed, acc, tone, room=room, mode="rl", falls=falls)

# long builds: layers enter one after the other, so the level keeps climbing right up to a late pass-by; short fall
add("whoosh_long__1", "whoosh_long", "long build whoosh (1.25 s): noise sweep climbing for a second, pass-by at 1.0 s, short fall", 1.25 + 1.2, [
    ("sweep: white noise, band-pass 255 Hz -> 5.8 kHz over one second, back down in a quarter (left of centre)",
     's("white").hpf(320).bpf(255).bpq(3).bpenv(4.5).bpattack(0.992).bpdecay(0.25).bpsustain(0).lpf(12000).attack(1.0).decay(0.25).sustain(0).gain(1.3).pan(0.25)'),
    ("the same sweep tuned a third of an octave higher (right of centre)",
     's("white").hpf(320).bpf(354).bpq(3).bpenv(4.5).bpattack(1.008).bpdecay(0.25).bpsustain(0).lpf(12000).attack(1.0).decay(0.25).sustain(0).gain(1.3).pan(0.75)'),
    ("bed: pink noise, steep low-pass opening 150 Hz -> 4.8 kHz",
     's("pink").hpf(320).lpf(150).lpenv(5).lpattack(0.95).lpdecay(0.25).lpsustain(0).ftype("24db").attack(0.95).decay(0.3).sustain(0).gain(0.8)'),
    ("second stage: brighter noise (above 2.5 kHz) entering at 0.5 s", 's("white").hpf(2500).lpf(12000).attack(0.5).decay(0.2).sustain(0).gain(0.8).late(%s)' % cyc(0.5)),
    ("third stage: air (above 6 kHz) entering at 0.75 s", 's("white").hpf(6000).lpf(13000).attack(0.25).decay(0.14).sustain(0).gain(0.9).late(%s)' % cyc(0.75)),
    ("pass-by accent at 1.0 s", 's("white").hpf(2500).lpf(12000).attack(0.045).decay(0.08).sustain(0).gain(0.6).late(%s)' % cyc(0.955)),
], post=".room(0.25).roomsize(0.9).roomlp(9000)", sync=1.0, checks=["whoosh", "build"])
add("whoosh_long__2", "whoosh_long", "long build whoosh (1.45 s) with a rising tone: detuned saws climb an octave into the pass-by at 1.2 s", 1.45 + 1.3, [
    ("sweep: pink noise through a steep resonant low-pass opening 200 Hz -> 9 kHz",
     's("pink").hpf(320).lpf(200).lpq(4).lpenv(5.5).lpattack(1.2).lpdecay(0.25).lpsustain(0).ftype("24db").attack(1.2).decay(0.25).sustain(0).gain(1.3)'),
    ("tone: detuned saws rising one octave (C#4 -> C#5), low-pass opening with them",
     'note("c#4").s("supersaw").unison(7).detune(0.35).spread(0.9).penv(12).pattack(1.2).hpf(320).lpf(400).lpenv(3.8).lpattack(1.2).lpdecay(0.2).lpsustain(0).ftype("24db").attack(1.2).decay(0.22).sustain(0).gain(0.5)'),
    ("second stage: noise above 2 kHz entering at 0.6 s (left of centre)", 's("white").hpf(2000).lpf(12000).attack(0.6).decay(0.2).sustain(0).gain(0.8).pan(0.3).late(%s)' % cyc(0.6)),
    ("third stage: air above 5 kHz entering at 0.9 s (right of centre)", 's("white").hpf(5000).lpf(13000).attack(0.3).decay(0.16).sustain(0).gain(0.9).pan(0.7).late(%s)' % cyc(0.9)),
    ("pass-by accent at 1.2 s", 's("white").hpf(2500).lpf(12000).attack(0.045).decay(0.09).sustain(0).gain(0.6).late(%s)' % cyc(1.155)),
], post=".room(0.25).roomsize(1.0).roomlp(9000)", sync=1.2, checks=["whoosh", "build"])
add("whoosh_long__3", "whoosh_long", "long build whoosh (1.1 s) with phaser and a sixteenth-note flutter, pass-by at 0.85 s", 1.1 + 1.1, [
    ("sweep: white noise, band-pass 340 Hz -> 5.4 kHz with a phaser moving through it (left of centre)",
     's("white").hpf(320).bpf(340).bpq(2.5).bpenv(4).bpattack(0.842).bpdecay(0.25).bpsustain(0).lpf(12000).attack(0.85).decay(0.25).sustain(0).phaser(2).phaserdepth(0.7).gain(1.4).pan(0.25)'),
    ("the same sweep tuned higher (right of centre)",
     's("white").hpf(320).bpf(472).bpq(2.5).bpenv(4).bpattack(0.858).bpdecay(0.25).bpsustain(0).lpf(12000).attack(0.85).decay(0.25).sustain(0).phaser(2).phaserdepth(0.7).gain(1.4).pan(0.75)'),
    ("flutter: pink noise bed with a tremolo on sixteenth notes of the song (8.4 Hz)",
     's("pink").hpf(320).lpf(180).lpenv(4.6).lpattack(0.8).lpdecay(0.25).lpsustain(0).ftype("24db").attack(0.8).decay(0.28).sustain(0).tremolosync(16).tremoloshape("tri").tremolodepth(0.7).gain(1.0)'),
    ("second stage: air above 4 kHz entering at 0.45 s", 's("white").hpf(4000).lpf(13000).attack(0.4).decay(0.16).sustain(0).gain(0.9).late(%s)' % cyc(0.45)),
    ("pass-by accent at 0.85 s", 's("white").hpf(2500).lpf(12000).attack(0.045).decay(0.08).sustain(0).gain(0.6).late(%s)' % cyc(0.805)),
], post=".room(0.25).roomsize(0.8).roomlp(9000)", sync=0.85, checks=["whoosh", "build"])

# =============================================================================================== 2. IMPACTS
def SUB(note, decay, pdecay, penv, gain):
    return ("sub: synth bass drum tuned to %s (%s Hz), %s s decay" % (note.upper(), {"c#1": "34.6", "c#2": "69.3"}[note], n(decay)), 's("sbd").note("%s").decay(%s).pdecay(%s).penv(%s).gain(%s)' % (note, n(decay), n(pdecay), n(penv), n(gain)))


def BODY(wave, note, lp, env, lpdecay, decay, gain, fx=""):
    return ("body: %s on %s through a low-pass snapping shut %s -> %s%s" % (wave, note.upper(), hz(lp * 2 ** env), hz(lp), ", driven" if fx else ""),
            'note("%s").s("%s").lpf(%s).lpenv(%s).lpattack(0.001).lpdecay(%s).lpsustain(0).attack(0.001).decay(%s).sustain(0)%s.gain(%s)' % (note, wave, n(lp), n(env), n(lpdecay), n(decay), fx, n(gain)))


def RUMBLE(src, hp, lp, env, lpdecay, decay, gain, fx=""):
    return ("rumble: %s noise, low-pass closing %s -> %s" % (src, hz(lp * 2 ** env), hz(lp)),
            's("%s").hpf(%s).lpf(%s).lpenv(%s).lpattack(0.001).lpdecay(%s).lpsustain(0).attack(0.001).decay(%s).sustain(0).gain(%s)%s' % (src, n(hp), n(lp), n(env), n(lpdecay), n(decay), n(gain), fx))


def CRACK(f, q, decay, gain, fx=""):
    return ("crack: white noise band-passed around %s, %s ms" % (hz(f), n(decay * 1000)), 's("white").bpf(%s).bpq(%s).attack(0).decay(%s).sustain(0).gain(%s)%s' % (n(f), n(q), n(decay), n(gain), fx))


def CLICK(hp, decay, gain, fx=""):
    return ("transient: %s ms of white noise above %s" % (n(decay * 1000), hz(hp)), 's("white").hpf(%s).lpf(12000).attack(0).decay(%s).sustain(0).gain(%s)%s' % (n(hp), n(decay), n(gain), fx))


add("impact__1", "impact", "light punch: short sub thump on C#2, saw knock on C#3, 12 ms click", 0.7, [
    SUB("c#2", 0.17, 0.035, 18, 0.45),
    BODY("sawtooth", "c#3", 300, 2, 0.05, 0.09, 1.5, ".shape(0.4)"),
    ("knock: pink noise band-passed around 500 Hz, 50 ms", 's("pink").bpf(500).bpq(1).attack(0).decay(0.05).sustain(0).gain(3.5)'),
    CLICK(3500, 0.012, 1.3),
], checks=["impact"], tuned=dict(note="c#2", lo=50, hi=95, t0=0.05, t1=0.17))
add("impact__2", "impact", "punch with snap: sub on C#2, saw knock on C#3, band-passed crack", 0.8, [
    SUB("c#2", 0.23, 0.04, 24, 0.5),
    BODY("sawtooth", "c#3", 240, 2.6, 0.06, 0.13, 1.7, ".shape(0.5)"),
    CRACK(2200, 0.8, 0.035, 4),
    CLICK(6000, 0.008, 1.2),
], checks=["impact"], tuned=dict(note="c#2", lo=50, hi=95, t0=0.06, t1=0.22))
R3 = ".room(0.22).roomsize(0.7).roomlp(6000)"
add("impact__3", "impact", "medium hit: sub on C#2 over C#1, driven saw body, noise rumble, short dark room", 1.5, [
    SUB("c#2", 0.34, 0.05, 24, 0.3),
    SUB("c#1", 0.3, 0.05, 24, 0.18),
    BODY("sawtooth", "c#2", 200, 3, 0.1, 0.24, 1.5, '.distort("2:0.5")'),
    RUMBLE("pink", 120, 400, 2.5, 0.12, 0.2, 3, R3),
    CRACK(1500, 0.7, 0.06, 3.5, R3),
    CLICK(4000, 0.014, 0.9),
], checks=["impact"], tuned=dict(note="c#2", lo=50, hi=95, t0=0.07, t1=0.3))
R4 = ".room(0.28).roomsize(1.1).roomlp(7000).roomdim(1500)"
add("impact__4", "impact", "heavy hit: C#1 + C#2 sub, driven saw body, noise rumble and crack, one-second room", 2.1, [
    SUB("c#1", 0.55, 0.06, 30, 0.32),
    SUB("c#2", 0.42, 0.05, 24, 0.26),
    BODY("sawtooth", "c#2", 180, 3, 0.14, 0.36, 1.7, '.distort("2.5:0.5")'),
    RUMBLE("pink", 130, 300, 4, 0.2, 0.36, 3.5, R4),
    CRACK(1200, 0.7, 0.08, 3.5, R4),
    CLICK(3000, 0.02, 1.2, R4),
], checks=["impact"], tuned=dict(note="c#1", lo=27, hi=48, t0=0.12, t1=0.5))
R5 = ".room(0.3).roomsize(1.2).roomlp(7000)"
add("impact__5", "impact", "slam with metal: C#1 + C#2 sub, inharmonic FM clang, driven body, noise crack, room", 2.1, [
    SUB("c#1", 0.5, 0.05, 30, 0.32),
    SUB("c#2", 0.36, 0.045, 24, 0.26),
    BODY("square", "c#2", 180, 3, 0.1, 0.28, 1.2, '.distort("2:0.5")'),
    ("clang: FM sine on C#3 with an inharmonic ratio (2.76), index falling fast - a short metallic crunch", 'note("c#3").s("sine").fm(7).fmh(2.76).fmattack(0.001).fmdecay(0.09).fmsustain(0).hpf(180).attack(0.001).decay(0.22).sustain(0).gain(1.3)' + R5),
    ("second partial on G#4, shorter, a little to the right", 'note("g#4").s("sine").fm(5).fmh(1.41).fmattack(0.001).fmdecay(0.05).fmsustain(0).attack(0.001).decay(0.12).sustain(0).gain(0.6).pan(0.62)' + R5),
    CRACK(1800, 0.7, 0.06, 3, ".shape(0.4)" + R5),
    CLICK(4500, 0.015, 1.0),
], checks=["impact"], tuned=dict(note="c#1", lo=27, hi=48, t0=0.12, t1=0.45))
R6 = ".room(0.4).roomsize(1.8).roomlp(5500).roomdim(1200)"
add("impact__6", "impact", "heaviest slam: long C#1 sub with a deep pitch drop, driven square body, big noise burst, 1.8 s room", 3.1, [
    SUB("c#1", 0.9, 0.09, 36, 0.34),
    SUB("c#2", 0.6, 0.06, 28, 0.26),
    BODY("square", "c#2", 140, 3.6, 0.2, 0.55, 1.5, '.distort("3:0.45")'),
    RUMBLE("pink", 130, 220, 5, 0.3, 0.6, 4, R6),
    CRACK(1400, 0.6, 0.1, 3.5, ".shape(0.4)" + R6),
    CLICK(2800, 0.025, 1.4),
], checks=["impact"], tuned=dict(note="c#1", lo=27, hi=48, t0=0.15, t1=0.8))
RB1 = ".room(0.5).roomsize(4).roomlp(5000).roomdim(900)"
add("boom__1", "boom", "boom with tail for THE DROP (about 2.5 s): C#1/C#2 sub that rings, driven low body, rumble and debris in a dark 4-second room", 3.9, [
    SUB("c#1", 2.0, 0.12, 34, 0.3),
    SUB("c#2", 1.4, 0.08, 24, 0.26),
    ("sub tail: plain sine on C#1 fading over 1.9 s", 'note("c#1").s("sine").attack(0.04).decay(1.85).sustain(0).gain(0.9)'),
    BODY("sawtooth", "c#2", 110, 3.4, 0.7, 1.4, 2.4, '.distort("2.5:0.5")'),
    ("low rumble: brown noise below 700 Hz closing to 90 Hz", 's("brown").hpf(40).lpf(90).lpenv(3).lpattack(0.002).lpdecay(0.9).lpsustain(0).attack(0.002).decay(1.6).sustain(0).gain(4)'),
    RUMBLE("pink", 150, 200, 4.5, 1.0, 1.5, 4, RB1),
    CRACK(1100, 0.6, 0.12, 3.5, RB1),
    CLICK(1800, 0.05, 1.5, RB1),
], checks=["impact", "tail"], tuned=dict(note="c#1", lo=27, hi=48, t0=0.25, t1=1.4))
RB2 = ".room(0.45).roomsize(3).roomlp(9000).roomdim(2500)"
add("boom__2", "boom", "boom with tail for A GOAL (about 2.2 s): C#1/C#2 sub, driven body, bright burst and an airy shimmer tail in a 3-second room", 3.6, [
    SUB("c#1", 1.4, 0.1, 32, 0.3),
    SUB("c#2", 0.9, 0.07, 24, 0.26),
    BODY("sawtooth", "c#2", 150, 4, 0.35, 0.9, 1.7, '.distort("2.5:0.5")'),
    RUMBLE("pink", 150, 300, 5, 0.5, 0.9, 3.5, RB2),
    CRACK(1600, 0.6, 0.09, 3, RB2),
    ("air: white noise above 5 kHz fading over 1.4 s (the shimmer of the tail)", 's("white").hpf(5000).lpf(13000).attack(0.004).decay(1.4).sustain(0).gain(0.45)' + RB2),
    ("glint: detuned saws on C#5 + G#5, high-passed, fading", 'note("[c#5,g#5]").s("supersaw").unison(5).detune(0.3).spread(0.9).hpf(1500).attack(0.01).decay(1.2).sustain(0).gain(0.4)' + RB2),
    CLICK(2500, 0.03, 1.3),
], checks=["impact", "tail"], tuned=dict(note="c#1", lo=27, hi=48, t0=0.2, t1=1.0))

# =============================================================================================== 3. SUB DROPS
add("subdrop__1", "subdrop", "sub drop (1.1 s): sine falling two octaves C#3 -> C#1 in 0.7 s, then resting on the tonic", 1.6, [
    ("sub: sine falling 24 semitones into C#1 (34.65 Hz), linear in pitch", 'note("c#1").s("sine").penv(-24).pattack(0.7).attack(0.012).decay(1.08).sustain(0).gain(1.6)'),
    ("octave above (ends on C#2), triangle", 'note("c#2").s("triangle").penv(-24).pattack(0.7).lpf(500).attack(0.012).decay(0.95).sustain(0).gain(0.8)'),
    ("two octaves above (ends on C#3), low-passed saw: the part of the drop a phone speaker can play", 'note("c#3").s("sawtooth").penv(-24).pattack(0.7).lpf(450).attack(0.012).decay(0.85).sustain(0).gain(0.35)'),
], sync=0.0, checks=["subdrop"], tuned=dict(note="c#1", lo=27, hi=48, t0=0.74, t1=1.0))
add("subdrop__2", "subdrop", "sub drop (1.5 s): slow fall of one octave C#2 -> C#1 over 1.2 s, shaped for harmonics", 2.0, [
    ("sub: sine falling 12 semitones into C#1, lightly shaped", 'note("c#1").s("sine").penv(-12).pattack(1.2).attack(0.02).decay(1.48).sustain(0).shape(0.35).gain(1.2)'),
    ("octave above (ends on C#2)", 'note("c#2").s("sine").penv(-12).pattack(1.2).attack(0.02).decay(1.35).sustain(0).gain(1.0)'),
    ("two octaves above (ends on C#3), low-passed saw", 'note("c#3").s("sawtooth").penv(-12).pattack(1.2).lpf(450).attack(0.02).decay(1.25).sustain(0).gain(0.5)'),
], sync=0.0, checks=["subdrop"], tuned=dict(note="c#1", lo=27, hi=48, t0=1.24, t1=1.42))
add("subdrop__3", "subdrop", "sub drop (1.2 s), 808 style: soft thump, a fast dive of 19 semitones (G#2 -> C#1) in 0.45 s, then the tonic rings out, driven", 1.7, [
    ("sub: sine diving 19 semitones into C#1 in 0.45 s, driven", 'note("c#1").s("sine").penv(-19).pattack(0.45).attack(0.006).decay(1.18).sustain(0).shape(0.45).gain(1.3)'),
    ("octave above, triangle", 'note("c#2").s("triangle").penv(-19).pattack(0.45).lpf(600).attack(0.006).decay(1.1).sustain(0).gain(1.3)'),
    ("two octaves above, low-passed saw", 'note("c#3").s("sawtooth").penv(-19).pattack(0.45).lpf(500).attack(0.006).decay(1.0).sustain(0).gain(0.8)'),
    ("soft thump at the start", 's("sbd").note("c#2").decay(0.14).pdecay(0.03).penv(12).gain(0.25)'),
], sync=0.0, checks=["subdrop"], tuned=dict(note="c#1", lo=27, hi=48, t0=0.5, t1=1.0))

# =============================================================================================== 4. RISERS
add("riser_2bar__1", "riser_2bar", "riser, exactly 2 bars (3.810 s): noise opening up + tone climbing two octaves from C#4, stutter that speeds up with the hats (8ths, 16ths, 32nds); layers enter in stages, peak on the last instant, then silence",
    2 * BAR + 0.05, None, cycles=2, sync=2 * BAR, end=("cut", 2 * BAR), checks=["riser"], raw="""// two cycles = two bars; the riser ends exactly on the bar line (cut there)
$: stack(
  // air: white noise for two bars, low-pass opening 400 Hz -> 12.8 kHz, level rising all the way
  s("<white ~>").slow(2).hpf(350).lpf(400).lpenv(5).lpattack(3.83).attack(3.8).sustain(1).release(0.003).gain(0.7),
  // band: pink noise through a resonant band-pass climbing 500 Hz -> 8 kHz
  s("<pink ~>").slow(2).hpf(350).bpf(500).bpq(4).bpenv(4).bpattack(3.83).attack(3.7).sustain(1).release(0.003).gain(2.2),
  // second stage: bright noise (above 4 kHz) that only enters in bar 2 and swells to the end
  s("<~ white ~ ~>").hpf(4000).lpf(13000).attack(1.9).sustain(1).release(0.003).gain(0.8).pan(0.35),
  // third stage: air (above 7 kHz) for the last half bar
  s("<~ [~ white] ~ ~>").hpf(7000).lpf(14000).attack(0.95).sustain(1).release(0.003).gain(0.9).pan(0.65),
  // stutter: noise ticks on the hi-hat grid that double up: bar 1 eighths, then sixteenths, then thirty-seconds
  s("<[white*8 [white*8 white*16]] ~>").slow(2)
    .hpf(saw.range(700, 7500).slow(2)).lpf(saw.range(2200, 15000).slow(2))
    .attack(0.002).decay(saw.range(0.11, 0.024).slow(2)).sustain(0)
    .gain(saw.range(0.25, 1.8).slow(2)).pan(sine.range(0.3, 0.7).fast(2)),
  // tone: detuned saws on the same grid, pitch climbing two octaves C#4 -> C#6 (one step per tick), low-pass opening
  s("<[supersaw*8 [supersaw*8 supersaw*16]] ~>").slow(2)
    .note(saw.range(61, 85).slow(2)).unison(5).detune(0.25).spread(0.7)
    .hpf(300).lpf(saw.range(700, 9000).slow(2))
    .attack(0.003).decay(saw.range(0.13, 0.027).slow(2)).sustain(0)
    .gain(saw.range(0.2, 1.0).slow(2))
)
""")
add("riser_1bar__1", "riser_1bar", "riser, exactly 1 bar (1.905 s): noise opening up + tone climbing an octave and a fifth from C#4, stutter 8ths -> 16ths -> 32nds; peak on the last instant, then silence",
    BAR + 0.05, None, cycles=1, sync=BAR, end=("cut", BAR), checks=["riser"], raw="""// one cycle = one bar; the riser ends exactly on the bar line (cut there)
$: stack(
  // air: white noise, low-pass opening 450 Hz -> 12.7 kHz, level rising all the way
  s("white").hpf(350).lpf(450).lpenv(4.8).lpattack(1.92).attack(1.9).sustain(1).release(0.003).gain(0.7),
  // band: pink noise through a resonant band-pass climbing 600 Hz -> 8 kHz
  s("pink").hpf(350).bpf(600).bpq(4).bpenv(3.75).bpattack(1.92).attack(1.85).sustain(1).release(0.003).gain(2.2),
  // second stage: bright noise (above 4 kHz) entering at half the bar
  s("[~ white]").hpf(4000).lpf(13000).attack(0.95).sustain(1).release(0.003).gain(0.8).pan(0.35),
  // third stage: air (above 7 kHz) for the last quarter
  s("[~ ~ ~ white]").hpf(7000).lpf(14000).attack(0.475).sustain(1).release(0.003).gain(0.9).pan(0.65),
  // stutter on the hi-hat grid: half a bar of eighths, a quarter of sixteenths, a quarter of thirty-seconds
  s("white*4 [white*4 white*8]")
    .hpf(saw.range(800, 7500)).lpf(saw.range(2500, 15000))
    .attack(0.002).decay(saw.range(0.1, 0.024)).sustain(0)
    .gain(saw.range(0.3, 1.8)).pan(sine.range(0.3, 0.7).fast(4)),
  // tone: detuned saws on the same grid, pitch climbing C#4 -> G#5, low-pass opening
  s("supersaw*4 [supersaw*4 supersaw*8]")
    .note(saw.range(61, 80)).unison(5).detune(0.25).spread(0.7)
    .hpf(300).lpf(saw.range(800, 9000))
    .attack(0.003).decay(saw.range(0.12, 0.027)).sustain(0)
    .gain(saw.range(0.25, 1.0))
)
""")
add("riser_short__1", "riser_short", "short riser, 2 hats long (0.476 s): noise opening up with a thirty-second-note tremolo, saws rising an octave; cut at the end",
    2 * HAT + 0.05, [
    ("air: white noise, low-pass opening 500 Hz -> 12 kHz, tremolo on 32nd notes", 's("white").clip(0.25).hpf(350).lpf(500).lpenv(4.6).lpattack(0.48).attack(0.47).sustain(1).release(0.003).tremolosync(32).tremolodepth(0.6).gain(1.3)'),
    ("second stage: air above 6 kHz for the second hat", 's("white").clip(0.125).hpf(6000).lpf(14000).attack(0.235).sustain(1).release(0.003).gain(0.9).late(0.125)'),
    ("tone: detuned saws rising one octave C#4 -> C#5, low-pass opening 700 Hz -> 9 kHz", 'note("c#4").s("supersaw").clip(0.25).unison(5).detune(0.3).spread(0.8).penv(12).pattack(0.476).hpf(300).lpf(700).lpenv(3.7).lpattack(0.48).attack(0.46).sustain(1).release(0.003).gain(0.55)'),
    ], sync=2 * HAT, end=("cut", 2 * HAT), checks=["riser"])
add("riser_short__2", "riser_short", "short riser, 3 hats long (0.714 s): six sixteenth-note pulses climbing in pitch and brightness over a noise swell; cut at the end",
    3 * HAT + 0.05, None, sync=3 * HAT, end=("cut", 3 * HAT), checks=["riser"], raw="""$: stack(
  // swell: white noise, low-pass opening 450 Hz -> 11.5 kHz over the 3 hats (0.375 cycle), level rising to the cut
  s("white").clip(0.375).hpf(350).lpf(450).lpenv(4.7).lpattack(0.72).attack(0.71).sustain(1).release(0.003).gain(1.1),
  // second stage: air above 6 kHz for the last hat and a half
  s("white").clip(0.1875).hpf(6000).lpf(14000).attack(0.355).sustain(1).release(0.003).gain(0.9).late(0.1875),
  // pulses: six sixteenths of band-passed noise, brighter and louder each time, each one held until the next
  s("pink*16").mask("1@6 0@10").clip(0.92)
    .hpf(350).bpf(saw.fast(8/3).range(900, 6000)).bpq(2.5).attack(0.003).decay(0.05).sustain(0.55).release(0.008)
    .gain(saw.fast(8/3).range(1.2, 4.5)),
  // tone: detuned saws on the same sixteenths, a whole tone higher each time (C#4 D#4 F4 G4 A4 B4), low-pass opening
  s("supersaw*16").mask("1@6 0@10").clip(0.92)
    .note(saw.fast(8/3).range(61, 73)).unison(5).detune(0.25).spread(0.7)
    .hpf(300).lpf(saw.fast(8/3).range(1200, 9000)).attack(0.003).decay(0.05).sustain(0.6).release(0.008)
    .gain(saw.fast(8/3).range(0.25, 0.8))
)
""")
add("riser_short__3", "riser_short", "short riser, 4 hats long (0.952 s): noise swell with sixteenth then thirty-second ticks, saws rising an octave; cut at the end",
    4 * HAT + 0.05, None, sync=4 * HAT, end=("cut", 4 * HAT), checks=["riser"], raw="""$: stack(
  // air: white noise for half a bar, low-pass opening 450 Hz -> 12 kHz, level rising to the cut
  s("white").clip(0.5).hpf(350).lpf(450).lpenv(4.75).lpattack(0.96).attack(0.95).sustain(1).release(0.003).gain(1.0),
  // second stage: air above 6 kHz for the last two hats
  s("white").clip(0.25).hpf(6000).lpf(14000).attack(0.475).sustain(1).release(0.003).gain(0.9).late(0.25),
  // ticks: a quarter bar of sixteenths, then a quarter bar of thirty-seconds
  s("[white*4 white*8] ~")
    .hpf(saw.fast(2).range(900, 8000)).lpf(saw.fast(2).range(2500, 15000)).attack(0.002).decay(saw.fast(2).range(0.07, 0.024)).sustain(0)
    .gain(saw.fast(2).range(0.4, 1.8)).pan(sine.range(0.3, 0.7).fast(8)),
  // tone: detuned saws rising one octave C#4 -> C#5 in one glide, low-pass opening 700 Hz -> 9 kHz
  note("c#4").s("supersaw").clip(0.5).unison(5).detune(0.3).spread(0.8).penv(12).pattack(0.952).hpf(300).lpf(700).lpenv(3.7).lpattack(0.96).attack(0.93).sustain(1).release(0.003).gain(0.5)
)
""")
add("suckback__1", "suckback", "suck-back / reverse swell (0.6 s): noise swelling while a resonant band is pulled downward, stops dead", 0.65, [
    ("swell: white noise, low-pass opening 300 Hz -> 9.6 kHz, level rising to the cut", 's("white").clip(0.315).hpf(250).lpf(300).lpenv(5).lpattack(0.6).attack(0.6).sustain(1).release(0.002).gain(1.0)'),
    ("pull: pink noise through a resonant band-pass falling 12 kHz -> 1.5 kHz (the 'sucked in' motion)", 's("pink").clip(0.315).hpf(250).bpf(1500).bpq(5).bpenv(-3).bpattack(0.6).attack(0.58).sustain(1).release(0.002).gain(2.6)'),
    ("last stage: full-band noise rushing in over the final 150 ms", 's("white").clip(%s).hpf(600).lpf(13000).attack(0.15).sustain(1).release(0.002).gain(1.0).late(%s)' % (cyc(0.15), cyc(0.45))),
    ], sync=0.6, end=("cut", 0.6), checks=["suck"])
add("suckback__2", "suckback", "suck-back / reverse swell (1.0 s), tonal: C# / G# saws and noise swelling like a reversed hit, stops dead", 1.05, [
    ("reverse tone: detuned saws C#3 + G#3 + C#4, steep low-pass opening 150 Hz -> 6.8 kHz, level rising to the cut", 'note("[c#3,g#3,c#4]").s("supersaw").clip(0.525).unison(5).detune(0.25).spread(0.9).hpf(200).lpf(150).lpenv(5.5).lpattack(1.0).ftype("24db").attack(1.0).sustain(1).release(0.002).gain(0.6)'),
    ("second stage of the tone: the same chord an octave higher (C#4 + G#4 + C#5) entering at 0.5 s and swelling to the cut", 'note("[c#4,g#4,c#5]").s("supersaw").clip(%s).unison(5).detune(0.25).spread(0.9).hpf(300).lpf(500).lpenv(4).lpattack(0.5).ftype("24db").attack(0.5).sustain(1).release(0.002).gain(0.9).late(%s)' % (cyc(0.5), cyc(0.5))),
    ("air: white noise, steep low-pass opening 300 Hz -> 11 kHz", 's("white").clip(0.525).hpf(300).lpf(300).lpenv(5.2).lpattack(1.0).ftype("24db").attack(1.0).sustain(1).release(0.002).gain(0.8)'),
    ("second stage: noise above 3 kHz entering at 0.5 s", 's("white").clip(%s).hpf(3000).lpf(13000).attack(0.5).sustain(1).release(0.002).gain(0.8).late(%s)' % (cyc(0.5), cyc(0.5))),
    ("pull: resonant band falling 9.6 kHz -> 1.2 kHz in the last 0.4 s", 's("pink").clip(0.21).hpf(250).bpf(1200).bpq(5).bpenv(-3).bpattack(0.4).attack(0.4).sustain(1).release(0.002).gain(2.4).late(%s)' % cyc(0.6)),
    ], sync=1.0, end=("cut", 1.0), checks=["suck"])

# =============================================================================================== 5. GLITCH / STUTTER
F64 = BAR / 64
add("glitch__1", "glitch", "stutter burst: three 1/32-note square blips on C#6, bit-crushed (179 ms = 5.4 frames)", 3 * BAR / 32 + 0.08, None, end=("tail",), checks=["glitch"], raw="""$: s("square*32").mask("1@3 0@29")
  .note("c#6").lpf(9000).attack(0).decay(0.04).sustain(0).crush(4).gain(0.7).pan("[0.35 0.65]*16")
""")
add("glitch__2", "glitch", "stutter burst: four 1/64-note noise ticks, crushed and down-sampled (119 ms = 3.6 frames)", 4 * F64 + 0.06, None, checks=["glitch"], raw="""$: s("white*64").mask("1@4 0@60")
  .hpf(1200).attack(0).decay(0.018).sustain(0).crush(3).coarse(6).gain(1).pan("[0.25 0.75]*32")
""")
add("glitch__3", "glitch", "data chirp: six 1/64-note square blips stepping down C#7 G#6 C#6 G#5 C#5 G#4, crushed (179 ms = 5.4 frames)", 6 * F64 + 0.06, None, checks=["glitch"], raw="""$: note("[c#7 g#6 c#6 g#5 c#5 g#4]@6 ~@58").s("square")
  .lpf(10000).attack(0).decay(0.022).sustain(0).crush(5).gain(0.7).pan("[0.3 0.7 0.4 0.6 0.3 0.7]@6 ~@58")
""")
add("glitch__4", "glitch", "broken stutter: 1/64 grid with gaps (x.xx.x), crushed noise ticks with a digital tone under them (179 ms = 5.4 frames)", 6 * F64 + 0.06, None, checks=["glitch"], raw="""$: stack(
  // crushed noise ticks on an uneven 1/64 pattern
  s("white*64").mask("[1 0 1 1 0 1]@6 0@58").hpf(900).attack(0).decay(0.02).sustain(0).crush(3).gain(1).pan("[0.3 0.7]*32"),
  // digital tone: square on G#5 held under the ticks, heavily down-sampled
  note("g#5").s("square").clip(0.09).attack(0).sustain(1).release(0.004).coarse(14).lpf(7000).gain(0.25)
)
""")
add("glitch__5", "glitch", "data burst: five 1/64-note FM chirps sweeping up three octaves each, crushed (149 ms = 4.5 frames)", 5 * F64 + 0.06, None, checks=["glitch"], raw="""$: note("c#4*64").mask("1@5 0@59").s("sine")
  .penv(36).pattack(0.024).fm(6).fmh(1.5)
  .hpf(400).attack(0).decay(0.024).sustain(0).crush(6).gain(1.2).pan("[0.7 0.3]*32")
""")
add("glitch__6", "glitch", "tear: one 1/32-note burst (60 ms = 1.8 frames, 2 frames with its fade) - saw falling two octaves plus crushed noise, hard down-sampled", BAR / 32 + 0.15, None, checks=["glitch"], raw="""$: stack(
  // saw falling 24 semitones in 55 ms, down-sampled and crushed
  note("c#4").s("sawtooth").clip(0.03125).penv(-24).pattack(0.055).attack(0).sustain(1).release(0.006).coarse(10).crush(4).lpf(9000).gain(0.6),
  // crushed noise for the same 1/32 note
  s("white").clip(0.03125).hpf(1500).attack(0).sustain(1).release(0.006).crush(3).coarse(5).gain(0.5)
)
""")

# =============================================================================================== 6. POWER-ON
def strike(i, thunk, ping, ratio, pingdec, buzz, buzzhz, pan):
    add("lampstrike__%d" % i, "lampstrike", "arena lamp strike %d: relay clunk on %s, electrical ping on %s, %d ms of lamp buzz" % (i, thunk.upper(), ping.upper(), 90), 0.9, [
        ("contact click: 6 ms of noise", 's("white").hpf(2500).lpf(10000).attack(0).decay(0.006).sustain(0).gain(1.6)'),
        ("relay body: short low thunk on %s" % thunk.upper(), 's("sbd").note("%s").decay(0.075).pdecay(0.02).penv(14).gain(0.3)' % thunk),
        ("clack: pink noise band-passed around 900 Hz, 40 ms - the mechanical knock", 's("pink").bpf(900).bpq(1).attack(0).decay(0.04).sustain(0).shape(0.3).gain(5)'),
        ("second knock: white noise band-passed around 2.4 kHz, 20 ms", 's("white").bpf(2400).bpq(1.2).attack(0).decay(0.02).sustain(0).gain(2.5)'),
        ("electrical ping: FM bell on %s (ratio %s), into a small room" % (ping.upper(), n(ratio)), 'note("%s").s("sine").fm(1.6).fmh(%s).fmattack(0.001).fmdecay(0.05).fmsustain(0).attack(0.001).decay(%s).sustain(0).gain(0.4).pan(%s).room(0.2).roomsize(0.6).roomlp(8000)' % (ping, n(ratio), n(pingdec), n(pan))),
        ("lamp buzz: filtered saw on %s flickering at %s Hz, 10 ms after the strike" % (buzz.upper(), n(buzzhz)), 'note("%s").s("sawtooth").hpf(600).lpf(5000).attack(0.01).decay(0.09).sustain(0).tremolo(%s).tremolodepth(0.8).gain(0.8).late(%s)' % (buzz, n(buzzhz), cyc(0.01))),
    ], checks=["impact"])


strike(1, "c#3", "g#6", 3.51, 0.16, "c#3", 55, 0.45)
strike(2, "d#3", "c#7", 2.41, 0.13, "c#3", 60, 0.55)
strike(3, "g#2", "d#7", 3.14, 0.11, "g#2", 50, 0.4)
strike(4, "c#3", "a#6", 4.07, 0.18, "c#3", 65, 0.6)
strike(5, "a#2", "g#7", 2.76, 0.09, "g#2", 58, 0.5)
strike(6, "f#2", "c#8", 3.86, 0.07, "c#3", 70, 0.5)
add("lamphum_rise__1", "lamphum_rise", "electrical hum / buzz bed rising for 2 s: saw hum on C#2 + C#3 opening up, rising whine, crackle; ends at its loudest", 2.05, None, sync=2.0, end=("cut", 2.0), checks=["rise"],
    tuned=dict(note="c#2", lo=55, hi=90, t0=0.6, t1=1.9), raw="""$: stack(
  // hum: saw on C#2 (69.3 Hz), low-pass opening 120 Hz -> 2.7 kHz, level rising for 2 s (gate 1.05 cycles = 2 s)
  note("c#2").s("sawtooth").clip(1.05).lpf(120).lpenv(4.5).lpattack(2.0).attack(1.95).sustain(1).release(0.01).gain(1.0),
  // buzz: square an octave up, band-passed, with a 60 Hz flicker
  note("c#3").s("square").clip(1.05).hpf(300).lpf(300).lpenv(3.6).lpattack(2.0).attack(1.95).sustain(1).release(0.01).tremolo(60).tremolodepth(0.5).gain(0.45),
  // whine: thin saw rising a fifth G#6 -> D#7
  note("g#6").s("sawtooth").clip(1.05).penv(7).pattack(2.0).hpf(2500).lpf(9000).attack(1.95).sustain(1).release(0.01).gain(0.12).pan(0.6),
  // fizz: crackle noise getting denser
  s("crackle*8").density(saw.range(0.02, 0.25)).hpf(1500).attack(0.001).sustain(1).release(0.005).gain(saw.range(0.3, 1.2)).pan(0.4)
)
  .mask("<1 0>")   // fires on every 2nd cycle only
""")
add("lampson__1", "lampson", "all lights on: big relay thunk on C#1/C#2 with clack, then a bright shimmer of high saws and air decaying over about 1.5 s", 3.0, [
    ("thunk: bass drum on C#2", 's("sbd").note("c#2").decay(0.4).pdecay(0.05).penv(26).gain(0.4)'),
    ("thunk: bass drum on C#1", 's("sbd").note("c#1").decay(0.45).pdecay(0.05).penv(26).gain(0.25)'),
    BODY("sawtooth", "c#2", 180, 3, 0.12, 0.3, 1.5, '.distort("2:0.5")'),
    ("breaker clack: band-passed noise 1.1 kHz + click", 's("pink").bpf(1100).bpq(1).attack(0).decay(0.06).sustain(0).shape(0.4).gain(5)'),
    CLICK(3000, 0.012, 1.3),
    ("shimmer: detuned saws on C#6 + G#6 + D#7, high-passed, fast tremolo, long fade into a 2.5 s room", 'note("[c#6,g#6,d#7]").s("supersaw").unison(7).detune(0.3).spread(1).hpf(2000).lpf(12000).attack(0.02).decay(1.5).sustain(0).tremolo(11).tremolodepth(0.45).gain(0.5).room(0.5).roomsize(2.5).roomlp(11000).roomdim(4000)'),
    ("air: high-passed white noise fading over 1.3 s", 's("white").hpf(6000).lpf(14000).attack(0.01).decay(1.3).sustain(0).gain(0.45).room(0.5).roomsize(2.5).roomlp(11000).roomdim(4000)'),
    ("hum settling: saw on C#3, band-limited, fading", 'note("c#3").s("sawtooth").hpf(250).lpf(2200).attack(0.02).decay(0.9).sustain(0).tremolo(60).tremolodepth(0.4).gain(0.22)'),
], checks=["impact", "tail"], tuned=dict(note="c#2", lo=50, hi=95, t0=0.08, t1=0.35))

# =============================================================================================== 7. LOGO IGNITE
ZAP = 4 / 30                                     # 4 frames
SHIM = ".room(0.45).roomsize(2.2).roomlp(11000).roomdim(3500)"
add("logoignite__1", "logoignite", "logo ignite 1: 4-frame zap rising three octaves, low boom on C#1/C#2 at 133 ms, airy shimmer tail (about 1.5 s)", ZAP + 2.9, [
    ("zap: FM saw rising 36 semitones (C#3 -> C#6) in 4 frames, then cut", 'note("c#3").s("sawtooth").clip(%s).penv(36).pattack(%s).fm(3).fmh(2.01).hpf(500).lpf(11000).attack(%s).sustain(1).release(0.008).gain(0.6)' % (cyc(ZAP), n(ZAP), n(ZAP * 0.9))),
    ("zap air: white noise, band-pass rising 800 Hz -> 9 kHz in the same 4 frames", 's("white").clip(%s).hpf(500).bpf(800).bpq(3).bpenv(3.5).bpattack(%s).attack(%s).sustain(1).release(0.008).gain(2.0)' % (cyc(ZAP), n(ZAP), n(ZAP * 0.9))),
    ("boom: bass drum on C#1 at 133 ms", 's("sbd").note("c#1").decay(0.9).pdecay(0.08).penv(30).gain(0.5).late(%s)' % cyc(ZAP)),
    ("boom: bass drum on C#2", 's("sbd").note("c#2").decay(0.6).pdecay(0.06).penv(24).gain(0.4).late(%s)' % cyc(ZAP)),
    ("ignition burst: pink noise, low-pass 6.4 kHz -> 200 Hz", ('s("pink").hpf(150).lpf(200).lpenv(5).lpattack(0.001).lpdecay(0.25).lpsustain(0).attack(0.001).decay(0.4).sustain(0).gain(1.4).late(%s)' % cyc(ZAP)) + SHIM),
    ("shimmer: high-passed white noise with a 24 Hz neon flutter, fading over 1.5 s", ('s("white").hpf(5500).lpf(14000).attack(0.005).decay(1.5).sustain(0).tremolo(24).tremolodepth(0.5).gain(0.5).late(%s)' % cyc(ZAP)) + SHIM),
    ("glow: detuned saws C#5 + G#5 + C#6, high-passed, phaser, fading", ('note("[c#5,g#5,c#6]").s("supersaw").unison(7).detune(0.3).spread(1).hpf(1200).lpf(11000).attack(0.01).decay(1.4).sustain(0).phaser(1.5).phaserdepth(0.6).gain(0.45).late(%s)' % cyc(ZAP)) + SHIM),
], sync=ZAP, checks=["ignite", "tail"], tuned=dict(note="c#1", lo=27, hi=48, t0=ZAP + 0.15, t1=ZAP + 0.8))
add("logoignite__2", "logoignite", "logo ignite 2: electric arc - 4 frames of crushed FM falling into the hit, boom on C#2 at 133 ms, brighter neon tail", ZAP + 2.9, [
    ("arc: FM square falling 24 semitones in 4 frames, crushed", 'note("c#4").s("square").clip(%s).penv(-24).pattack(%s).fm(8).fmh(3.3).hpf(700).lpf(10000).attack(%s).sustain(1).release(0.006).crush(6).gain(0.45)' % (cyc(ZAP), n(ZAP), n(ZAP * 0.85))),
    ("arc air: white noise, high-pass rising 1 kHz -> 8 kHz, 40 Hz flutter", 's("white").clip(%s).hpf(1000).hpenv(3).hpattack(%s).lpf(13000).attack(%s).sustain(1).release(0.006).tremolo(40).tremolodepth(0.7).gain(1.4)' % (cyc(ZAP), n(ZAP), n(ZAP * 0.9))),
    ("boom: bass drum on C#2 at 133 ms", 's("sbd").note("c#2").decay(0.7).pdecay(0.06).penv(26).gain(0.5).late(%s)' % cyc(ZAP)),
    ("boom: bass drum on C#1", 's("sbd").note("c#1").decay(0.7).pdecay(0.07).penv(28).gain(0.35).late(%s)' % cyc(ZAP)),
    ("snap: band-passed noise 2 kHz on the hit", ('s("white").bpf(2000).bpq(0.8).attack(0).decay(0.05).sustain(0).gain(1.5).late(%s)' % cyc(ZAP)) + SHIM),
    ("neon tail: saws on G#5 + C#6 + G#6 with a 30 Hz flutter, fading over 1.5 s", ('note("[g#5,c#6,g#6]").s("supersaw").unison(5).detune(0.25).spread(1).hpf(1500).lpf(12000).attack(0.005).decay(1.5).sustain(0).tremolo(30).tremolodepth(0.5).gain(0.5).late(%s)' % cyc(ZAP)) + SHIM),
    ("air: high-passed white noise fading over 1.2 s", ('s("white").hpf(6500).lpf(14000).attack(0.005).decay(1.2).sustain(0).gain(0.4).late(%s)' % cyc(ZAP)) + SHIM),
], sync=ZAP, checks=["ignite", "tail"], tuned=dict(note="c#2", lo=50, hi=95, t0=ZAP + 0.1, t1=ZAP + 0.6))
add("logoignite__3", "logoignite", "logo ignite 3: two flickers (1/32 notes) then the zap and a heavier boom on C#1 at 133 ms, long airy tail", ZAP + 3.1, [
    ("flicker 1: 25 ms of bright noise at the start", 's("white").hpf(4000).lpf(13000).attack(0.001).decay(0.025).sustain(0).gain(0.8).pan(0.35)'),
    ("flicker 2: the same a 1/32 note (60 ms) later", 's("white").hpf(4000).lpf(13000).attack(0.001).decay(0.025).sustain(0).gain(1.0).pan(0.65).late(0.03125)'),
    ("zap: detuned saws rising 24 semitones in the last 70 ms before the hit", 'note("c#4").s("supersaw").clip(%s).unison(5).detune(0.3).penv(24).pattack(0.07).hpf(600).lpf(11000).attack(0.065).sustain(1).release(0.006).gain(0.9).late(%s)' % (cyc(0.07), cyc(ZAP - 0.07))),
    ("boom: bass drum on C#1 at 133 ms, long", 's("sbd").note("c#1").decay(1.2).pdecay(0.1).penv(34).gain(0.55).late(%s)' % cyc(ZAP)),
    ("boom: bass drum on C#2", 's("sbd").note("c#2").decay(0.8).pdecay(0.07).penv(26).gain(0.4).late(%s)' % cyc(ZAP)),
    ("ignition burst: pink noise, low-pass 9.6 kHz -> 300 Hz", ('s("pink").hpf(150).lpf(300).lpenv(5).lpattack(0.001).lpdecay(0.35).lpsustain(0).attack(0.001).decay(0.55).sustain(0).gain(1.5).late(%s)' % cyc(ZAP)) + ".room(0.5).roomsize(3).roomlp(11000).roomdim(3000)"),
    ("shimmer: high-passed white noise, 18 Hz flutter, fading over 1.7 s", ('s("white").hpf(5000).lpf(14000).attack(0.005).decay(1.7).sustain(0).tremolo(18).tremolodepth(0.45).gain(0.5).late(%s)' % cyc(ZAP)) + ".room(0.5).roomsize(3).roomlp(11000).roomdim(3000)"),
    ("glow: saws on C#5 + G#5 + D#6, fading", ('note("[c#5,g#5,d#6]").s("supersaw").unison(7).detune(0.3).spread(1).hpf(1200).lpf(11000).attack(0.01).decay(1.6).sustain(0).gain(0.4).late(%s)' % cyc(ZAP)) + ".room(0.5).roomsize(3).roomlp(11000).roomdim(3000)"),
], sync=ZAP, checks=["ignite", "tail"], tuned=dict(note="c#1", lo=27, hi=48, t0=ZAP + 0.2, t1=ZAP + 1.0))
add("neonhum_loop__1", "neonhum_loop", "steady quiet neon hum, 2.000 s seamless loop: saw hum on 69.5 Hz (C#2) + 139 Hz buzz, soft filtered noise; every component repeats exactly every 2 s",
    6.5, None, cycles=4, cps=0.5, sync=0.0, end=("loop", 4.0, 6.0), norm=-14.0, checks=["loop"], tuned=dict(note="c#2", lo=55, hi=90, t0=0.0, t1=2.0), raw="""// one long note; the loop is the stretch from 4 s to 6 s of it (cycle 2), when the reverb has settled.
// 69.5 Hz, 139 Hz, 6 Hz and Strudel's 2-second noise buffer all repeat exactly every 2 s, so the loop is seamless.
$: stack(
  // hum: saw on 69.5 Hz (C#2 +5 cents - the song's bass sits at 69.5 Hz), low-passed
  s("<sawtooth ~ ~ ~>").slow(4).freq(69.5).lpf(420).attack(0.3).sustain(1).release(0.2).gain(0.8),
  // buzz: square on 139 Hz, band-limited, with a slow 6 Hz shimmer in level
  s("<square ~ ~ ~>").slow(4).freq(139).hpf(500).lpf(3200).attack(0.3).sustain(1).release(0.2).tremolosync(12).tremolodepth(0.25).gain(0.2).pan(0.42),
  // tube noise: band-passed pink noise around 5 kHz
  s("<pink ~ ~ ~>").slow(4).bpf(5000).bpq(1.2).attack(0.3).sustain(1).release(0.2).gain(0.5).pan(0.6)
).room(0.15).roomsize(0.5)
""", notes=("cps 0.5 here: 1 cycle = 2 s, so the tremolo (12 per cycle = 6 Hz) is periodic in the loop.",))

# =============================================================================================== 8. FLICKERS and AIR BEDS
def flicker(i, T, hp, trem, depth, glint, gg, room, what, pan=0.5, a=0.004):
    L = [("air: high-passed white noise (%s Hz up) with a %s Hz flutter, %s ms" % (n(hp), n(trem), n(T * 1000)), 's("white").hpf(%s).lpf(14000).attack(%s).decay(%s).sustain(0).tremolo(%s).tremolodepth(%s).gain(1.0).pan(%s)' % (n(hp), n(a), n(T - a), n(trem), n(depth), n(pan)))]
    if glint:
        L.append(("glint: sines on %s, very short" % glint.upper().replace(",", " + "), 'note("[%s]").s("sine").attack(0.002).decay(%s).sustain(0).gain(%s).pan(%s)' % (glint, n(T * 0.7), n(gg), n(1 - pan))))
    add("flicker__%d" % i, "flicker", what, T + room[1] + 0.2, L, post=".room(%s).roomsize(%s).roomlp(12000)" % (n(room[0]), n(room[1])), sync=0.0, checks=["flicker"])


flicker(1, 0.16, 6000, 38, 0.7, "c#7,g#7", 0.18, (0.2, 0.35), "energy flicker 1 (160 ms): bright air with a 38 Hz flutter and a tiny glint")
flicker(2, 0.22, 4500, 27, 0.8, None, 0, (0.2, 0.4), "energy flicker 2 (220 ms): air burst with a slower 27 Hz flutter", pan=0.4)
flicker(3, 0.30, 7000, 45, 0.6, "g#7,d#8", 0.14, (0.25, 0.5), "energy flicker 3 (300 ms): thin, very high, 45 Hz flutter")
flicker(4, 0.18, 3500, 55, 0.9, None, 0, (0.18, 0.3), "energy flicker 4 (180 ms): harder 55 Hz buzz-flutter, fuller", pan=0.6)
flicker(5, 0.36, 5500, 21, 0.75, "c#7,d#7,g#7", 0.16, (0.3, 0.6), "energy flicker 5 (360 ms): soft light leak, slow 21 Hz flutter, glint chord", a=0.03)
flicker(6, 0.25, 8000, 32, 0.5, "c#8", 0.1, (0.25, 0.45), "energy flicker 6 (250 ms): the lightest, mostly above 8 kHz", pan=0.45)
add("airbed__1", "airbed", "soft air bed 1 (1 s): reversed-reverb-like swell of filtered noise, peaks at 0.75 s and falls away", 1.0 + 1.8, [
    ("swell: pink noise, steep low-pass opening 300 Hz -> 4.8 kHz, slow rise and quicker fall (left of centre)", 's("pink").hpf(300).lpf(300).lpenv(4).lpattack(0.75).lpdecay(0.25).lpsustain(0).ftype("24db").attack(0.75).decay(0.25).sustain(0).gain(1.4).pan(0.35)'),
    ("air: white noise above 4 kHz, entering at 0.15 s and swelling with it (right of centre)", 's("white").hpf(4000).lpf(12000).attack(0.6).decay(0.25).sustain(0).gain(0.5).pan(0.65).late(%s)' % cyc(0.15)),
], post=".room(0.5).roomsize(1.6).roomlp(9000).roomdim(3000)", sync=0.75, checks=["bed"])
add("airbed__2", "airbed", "soft air bed 2 (1 s), tonal: sines on C#5 + G#5 under breathy noise, swelling to 0.7 s", 1.0 + 2.6, [
    ("tone: sines on C#5 + G#5 with a slow vibrato, swelling", 'note("[c#5,g#5]").s("sine").vib(5).vibmod(0.15).attack(0.7).decay(0.3).sustain(0).gain(0.5)'),
    ("breath: pink noise through a band-pass around 2 kHz, swelling", 's("pink").hpf(300).bpf(2000).bpq(0.8).attack(0.7).decay(0.3).sustain(0).gain(1.6)'),
    ("air: white noise above 5 kHz, entering at 0.15 s and swelling with it", 's("white").hpf(5000).lpf(12000).attack(0.55).decay(0.3).sustain(0).gain(0.3).late(%s)' % cyc(0.15)),
], post=".room(0.6).roomsize(2).roomlp(8000).roomdim(2500)", sync=0.7, checks=["bed"])
add("airbed__3", "airbed", "soft air bed 3 (1 s): darker wind - band-pass drifting down 2.4 kHz -> 600 Hz under a slow swell", 1.0 + 2.0, [
    ("wind: pink noise through a band-pass falling 2.4 kHz -> 600 Hz", 's("pink").hpf(300).bpf(600).bpq(1.5).bpenv(-2).bpattack(1.0).ftype("24db").attack(0.6).decay(0.4).sustain(0).gain(2.6).pan(0.5)'),
    ("air: quiet white noise above 5 kHz, entering at 0.15 s", 's("white").hpf(5000).lpf(12000).attack(0.45).decay(0.4).sustain(0).gain(0.3).late(%s)' % cyc(0.15)),
], post=".room(0.5).roomsize(1.8).roomlp(7000).roomdim(2000)", sync=0.6, checks=["bed"])

# =============================================================================================== 9. TEMPO-LOCKED TICK LAYERS
TICKS = [
    ("ticks A: sixteenth-note noise ticks doubling the hi-hat grid, off-beat sixteenths accented",
     's("white*16").hpf(8500).lpf(14000).attack(0.001).decay("[0.014 0.02]*8").sustain(0).gain("[0.35 0.9 0.5 1]*4").pan("[0.42 0.58]*8")',
     's("white*16").hpf(8500).lpf(14000).attack(0.001).decay("[0.014 0.02]*8").sustain(0).gain("<[0.35 0.9 0.5 1]*4 [0.35 0.9 0.5 1 0.35 1 0.5 0.9 0.35 0.9 0.5 1 0.6 1 0.8 1.1]>").pan("[0.42 0.58]*8")'),
    ("ticks B: syncopated clicks (11 of 16 sixteenths) - band-passed noise tick plus a tiny sine blip on C#7",
     'stack(\n  s("white").struct("x(11,16)").bpf(6000).bpq(2).attack(0.001).decay(0.012).sustain(0).gain(1.6).pan(0.45),\n  note("c#7").s("sine").struct("x(5,16,2)").attack(0.001).decay(0.01).sustain(0).gain(0.25).pan(0.6)\n)',
     'stack(\n  s("white").struct("<x(11,16) x(11,16,2)>").bpf(6000).bpq(2).attack(0.001).decay(0.012).sustain(0).gain(1.6).pan(0.45),\n  note("<c#7 g#7>").s("sine").struct("<x(5,16,2) x(7,16,3)>").attack(0.001).decay(0.01).sustain(0).gain(0.25).pan(0.6)\n)'),
    ("ticks C: sixteenths with a thirty-second-note roll in the last quarter of the bar",
     's("white*4 white*4 white*4 white*8").hpf(7000).lpf(13000).attack(0.001).decay(0.012).sustain(0).gain("[0.5 1]*8").pan("[0.55 0.45]*8").crush(8)',
     's("<[white*4 white*4 white*4 white*4] [white*4 white*4 white*8 white*8]>").hpf(7000).lpf(13000).attack(0.001).decay(0.012).sustain(0).gain("[0.5 1]*8").pan("[0.55 0.45]*8").crush(8)'),
]
for i, (what, one, two) in enumerate(TICKS, 1):
    add("ticks_1bar__%d" % i, "ticks_1bar", what + " - exactly 1 bar (1.905 s) at 126 BPM", BAR, None, cycles=1, sync=0.0, end=("exact", BAR), norm=-9.0, checks=["ticks"], raw="$: " + one + "\n")
    add("ticks_2bar__%d" % i, "ticks_2bar", what + " - exactly 2 bars (3.810 s) at 126 BPM, second bar varied", 2 * BAR, None, cycles=2, sync=0.0, end=("exact", 2 * BAR), norm=-9.0, checks=["ticks"], raw="$: " + two + "\n")

json.dump(dict(cps=CPS, bpm=126.0, bar_s=BAR, tonal_centre="C#", sounds=K), open(os.path.join(ROOT, "kit", "kit_plan.json"), "w"), indent=1)
print("%d patterns written to %s" % (len(K), PAT))
from collections import Counter
print(dict(Counter(k["cat"] for k in K)))
