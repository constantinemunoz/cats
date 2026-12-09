"""kit_report.py [--no-sheets]
Measures every file of the kit (kit/wav/*.wav) and checks it against what its design says. Writes kit/kit_report.json and one
spectrogram contact sheet per category under kit/sheets/. Nobody listens: everything here is measured from the files on disk."""
import sys, os, json, math, subprocess
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from alib import *

ROOT = os.path.dirname(os.path.abspath(__file__))
WAV = os.path.join(ROOT, "kit", "wav")
plan = json.load(open(os.path.join(ROOT, "kit", "kit_plan.json")))
build = json.load(open(os.path.join(ROOT, "kit", "kit_build.json")))
BAR = plan["bar_s"]
FRAME = 1 / 30
REP = dict(kit="Strudel-designed sound kit for the v9 hype edit", format="48 kHz, stereo, 24-bit PCM WAV", tempo_bpm=plan["bpm"], cps=plan["cps"], tonal_centre=plan["tonal_centre"],
           sounds={}, problems=[])


def first_above(a, thr):
    i = np.nonzero(a > thr)[0]
    return int(i[0]) if len(i) else None


def quarters(x, f):
    n = len(x) // 4
    return [f(x[i * n:(i + 1) * n]) for i in range(4)]


def rms_db(x):
    return round(todb(math.sqrt(float((x ** 2).mean()) + 1e-30)), 1)


for snd in plan["sounds"]:
    name = snd["name"]
    path = os.path.join(WAV, name + ".wav")
    x, sr = read_wav(path)
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels,bits_per_sample", "-of", "json", path], capture_output=True, text=True)
    st = json.loads(pr.stdout)["streams"][0]
    m = x.mean(1)
    a = np.abs(x).max(1)
    pk = float(a.max())
    e10 = env_rms(x, 10)
    e1 = env_rms(x, 1)
    dur = len(x) / sr
    aud = np.nonzero(e10 > e10.max() * 10 ** (-40 / 20))[0]
    a0, a1 = aud[0] / sr, aud[-1] / sr
    sync_design = snd["sync_design_ms"]
    env_peak_ms = float(np.argmax(e10)) / sr * 1000
    abs_peak_ms = float(np.argmax(a)) / sr * 1000
    onset_i = first_above(a, 0.1 * pk)
    span = a1 - a0
    cen = [centroid_at(x, a0 + f * span, 0.04) for f in (0.1, 0.5, 0.9)]
    lo = band(x, None, 120)
    f_, F_ = spectrum(m, sr)
    EDGES = [0, 45, 90, 180, 400, 1000, 2500, 6000, 12000, 24001]
    shares = {("%d-%d Hz" % (a_, b_)): round(100 * float(F_[(f_ >= a_) & (f_ < b_)].sum() / (F_.sum() + 1e-30)), 1) for a_, b_ in zip(EDGES[:-1], EDGES[1:])}
    b20 = np.nonzero(e10 > e10.max() * 10 ** (-20 / 20))[0]
    r = dict(category=snd["cat"], what=snd["what"], file="kit/wav/%s.wav" % name, pattern="kit/patterns/%s.strudel.js" % name,
             codec=st["codec_name"], sample_rate=int(st["sample_rate"]), channels=st["channels"], bits=st.get("bits_per_sample"),
             duration_s=round(dur, 4), duration_frames_30fps=round(dur * 30, 2), audible_span_ms=[round(a0 * 1000, 1), round(a1 * 1000, 1)], main_body_span_minus20db_ms=[round(b20[0] / sr * 1000, 1), round(b20[-1] / sr * 1000, 1)],
             band_energy_share_pct=shares,
             peak_dbfs=round(todb(pk), 2), true_peak_dbfs=round(todb(true_peak(x)), 2), rms_dbfs=rms_db(x), integrated_lufs=lufs_ffmpeg(path),
             centroid_hz_start_mid_end=[round(c) if c else None for c in cen],
             low_band_share_below_120hz=round(low_share(x, 120), 4), share_below_30hz=round(low_share(x, 30), 5),
             stereo_correlation=round(correlation(x), 3), low_band_correlation=round(correlation(lo), 4) if low_share(x, 120) > 0.003 else None,
             dc_offset=[round(float(v), 6) for v in x.mean(0)], first_sample_db=round(todb(a[0]), 1), last_sample_db=round(todb(a[-1]), 1),
             non_finite=int((~np.isfinite(x)).sum()), sync_point_design_ms=sync_design, envelope_peak_ms=round(env_peak_ms, 1), sample_peak_ms=round(abs_peak_ms, 2),
             onset_ms=round(onset_i / sr * 1000, 2) if onset_i is not None else None, build=build[name], checks={})
    C = r["checks"]
    ok = lambda k, cond, detail: C.__setitem__(k, dict(ok=bool(cond), detail=detail))
    ok("format", st["codec_name"] == "pcm_s24le" and int(st["sample_rate"]) == 48000 and st["channels"] == 2, "%s %s Hz %s ch" % (st["codec_name"], st["sample_rate"], st["channels"]))
    ok("peak_at_or_below_minus3", r["true_peak_dbfs"] <= -2.95, "true peak %.2f dBFS" % r["true_peak_dbfs"])
    ok("no_dc", max(abs(v) for v in r["dc_offset"]) < 1e-3, "dc %s" % r["dc_offset"])
    ok("nothing_below_30hz", r["share_below_30hz"] < 0.05, "%.2f %% of the energy below 30 Hz" % (100 * r["share_below_30hz"]))
    if snd["end"][0] != "loop":
        ok("ends_in_silence", r["last_sample_db"] < -80, "last sample %.0f dBFS" % r["last_sample_db"])
    if r["low_band_correlation"] is not None:
        ok("sub_mono", r["low_band_correlation"] > 0.98, "correlation below 120 Hz %.3f" % r["low_band_correlation"])
    # ---- tuned sounds
    if snd.get("tuned"):
        t = snd["tuned"]
        seg = m[int(t["t0"] * sr):int(t["t1"] * sr)]
        f0 = f0_peak(seg, t["lo"], t["hi"], sr)
        want = hz_of(t["note"])
        cents = 1200 * math.log2(f0 / want) if f0 else None
        r["tuning"] = dict(intended_note=t["note"].upper(), intended_hz=round(want, 2), measured_hz=round(f0, 2) if f0 else None, cents_off=round(cents, 1) if cents is not None else None, window_s=[t["t0"], t["t1"]])
        ok("in_tune", cents is not None and abs(cents) < 35, "measured %.2f Hz, intended %s = %.2f Hz, %+.0f cents" % (f0 or 0, t["note"].upper(), want, cents or 0))
    ch = snd["checks"]
    # ---- whooshes
    if "whoosh" in ch:
        tol = 30 if dur < 0.9 else 60
        ok("peak_at_sync", abs(env_peak_ms - sync_design) <= tol, "envelope peak %.0f ms, designed pass-by %.0f ms" % (env_peak_ms, sync_design))
        r["sync_point_ms"] = round(env_peak_ms, 1)
        cp = centroid_at(x, env_peak_ms / 1000, 0.04)
        r["centroid_at_peak_hz"] = round(cp)
        falling = "falls" in ch
        if falling:
            ok("spectrum_falls", cen[0] > cen[2] * 1.3, "centroid %d -> %d Hz" % (cen[0], cen[2]))
        else:
            ok("spectrum_rises_to_peak", cp > cen[0] * 1.25, "centroid start %d Hz, at the peak %d Hz, end %d Hz" % (cen[0], cp, cen[2]))
        if "build" in ch:
            q = quarters(x[:int(env_peak_ms / 1000 * sr)], rms_db)
            ok("builds", q[0] < q[1] < q[2] < q[3], "level by quarter up to the peak: %s dB" % q)
    if "pan_lr" in ch or "pan_rl" in ch:
        p = pan_position(x, 20)
        i0, i1 = int((a0 + 0.2 * span) * sr), int((a0 + 0.8 * span) * sr)
        sgn = 1 if "pan_lr" in ch else -1
        ps = [round(float(p[int((a0 + f * span) * sr)]), 2) for f in (0.1, 0.3, 0.5, 0.7, 0.9)]
        psync = float(p[int(env_peak_ms / 1000 * sr)])
        r["pan_over_time_-1L_+1R"] = ps
        r["pan_at_peak"] = round(psync, 2)
        mt = snd.get("meta") or {}
        tP, tT = mt.get("P", env_peak_ms / 1000), mt.get("T", a1)
        t_in, t_out = 0.25 * tP, tP + 0.75 * (tT - tP)             # a quarter of the way into the rise / three quarters down the fall of the dry sound
        p_in, p_out = float(p[int(t_in * sr)]), float(p[min(int(t_out * sr), len(p) - 1)])
        r["pan_in_peak_out"] = [round(p_in, 2), round(psync, 2), round(p_out, 2)]
        ok("travels", sgn * p_in < -0.4 and sgn * p_out > 0.4 and abs(psync) < 0.25,
           "pan (-1 left .. +1 right) early in the rise (%.0f ms): %+.2f, at the pass-by: %+.2f, late in the fall (%.0f ms): %+.2f (%s); at 10/30/50/70/90 %% of the audible span incl. reverb tail: %s" % (
               t_in * 1000, p_in, psync, t_out * 1000, p_out, "left to right" if sgn > 0 else "right to left", ps))
    # ---- impacts
    if "impact" in ch or "ignite" in ch:
        if "ignite" in ch:
            lowe = env_rms(band(x, None, 150, order=2), 2)
            w0 = int((sync_design / 1000 - 0.02) * sr)
            seg = lowe[w0:w0 + int(0.08 * sr)]
            j = first_above(seg, 0.25 * seg.max())
            t_on = (w0 + j) / sr * 1000
            # the full-band transient at the hit
            w = a[int((sync_design / 1000 - 0.01) * sr):int((sync_design / 1000 + 0.03) * sr)]
            t_pk = (int((sync_design / 1000 - 0.01) * sr) + int(np.argmax(w))) / sr * 1000
            r["sync_point_ms"] = round(sync_design, 2)
            r["boom_low_band_onset_ms"] = round(t_on, 2)
            ok("boom_on_sync", abs(t_on - sync_design) <= 10, "low band (<150 Hz) rises at %.1f ms, hit designed at %.1f ms; loudest sample near the hit at %.1f ms" % (t_on, sync_design, t_pk))
            z = x[:int(sync_design / 1000 * sr)]
            h = len(z) // 2
            ok("zap_before_hit", rms_db(z[h:]) > rms_db(z[:h]) and rms_db(z) > r["rms_dbfs"] - 25, "level first / second half of the %d ms before the hit: %.1f / %.1f dBFS" % (sync_design, rms_db(z[:h]), rms_db(z[h:])))
        else:
            r["sync_point_ms"] = round(onset_i / sr * 1000, 2)
            hi_e = env_rms(band(x, 2000, None, order=2), 1)
            r["transient_high_band_peak_ms"] = round(float(np.argmax(hi_e)) / sr * 1000, 2)
            r["transient_peak_db_re_overall_peak"] = round(todb(a[:int(0.010 * sr)].max() / pk), 1)
            ok("sharp_transient_within_10ms", onset_i / sr * 1000 <= 2.0 and r["transient_high_band_peak_ms"] <= 10.0 and r["transient_peak_db_re_overall_peak"] >= -9.0,
               "reaches 10 %% of its peak %.2f ms after the sync point; the band above 2 kHz peaks at %.2f ms; highest sample of the first 10 ms is %.1f dB re the overall peak (which is at %.1f ms)" % (
                   onset_i / sr * 1000, r["transient_high_band_peak_ms"], r["transient_peak_db_re_overall_peak"], abs_peak_ms))
        # per-band profile of the hit: peak of the 10 ms envelope in each band, and what is left later
        s0 = sync_design / 1000 if "ignite" in ch else 0.0
        prof, envs_, ref = {}, [], 0.0
        for label, lo_, hi_ in (("sub_25_90", 25, 90), ("body_90_400", 90, 400), ("mid_400_2k", 400, 2000), ("high_2k_16k", 2000, 16000)):
            e_ = env_rms(band(x, lo_, hi_, order=2), 10)
            envs_.append((label, e_))
            ref = max(ref, float(e_.max()))
        for label, e_ in envs_:
            prof[label] = dict(peak_db=round(todb(e_.max() / ref), 1), peak_ms=round(float(np.argmax(e_)) / sr * 1000), **{"after_%d_ms_db" % int(t_ * 1000): round(todb(e_[min(int((s0 + t_) * sr), len(e_) - 1)] / ref), 1) for t_ in (0.1, 0.3, 0.8)})
        r["hit_profile_db_re_loudest_band"] = prof
    if "tail" in ch:
        r["tail_minus40db_ms"] = round(a1 * 1000)
        ok("has_tail", a1 >= 1.2, "audible (-40 dB re peak) until %.0f ms" % (a1 * 1000))
    # ---- sub drops
    if "subdrop" in ch:
        ts, fs, ls = f0_track(x, 25, 400, win=0.09, hop=0.02)
        sel = ls > ls.max() * 0.15
        ft = fs[sel]
        r["pitch_track_hz"] = [round(float(v), 1) for v in ft[::max(1, len(ft) // 10)]]
        ok("pitch_falls", ft[0] > ft[-1] * 1.5 and np.all(np.diff(ft) < ft[:-1] * 0.03), "strongest low partial over time: %s Hz" % r["pitch_track_hz"])
        r["sync_point_ms"] = 0.0
    # ---- risers, suck-backs, rising hum
    if "riser" in ch or "suck" in ch or "rise" in ch:
        q = quarters(x, rms_db)
        cq = quarters(m, lambda s: round(centroid(s) or 0))
        end_ms = dur * 1000
        r["sync_point_ms"] = round(end_ms, 2)
        r["level_by_quarter_dbfs"] = q
        r["centroid_by_quarter_hz"] = cq
        ok("level_rises", q[0] < q[1] < q[2] < q[3], "RMS by quarter: %s dBFS" % q)
        if "suck" not in ch:
            ok("centroid_rises", cq[0] < cq[1] < cq[2] < cq[3], "centroid by quarter: %s Hz" % cq)
        ok("ends_on_the_instant", abs(end_ms - sync_design) < 0.05, "file length %.3f ms, designed end %.3f ms" % (end_ms, sync_design))
        last50 = e10[-int(0.06 * sr):-int(0.008 * sr)].max()
        e50 = env_rms(x, 50)
        pk50_ms = float(np.argmax(e50)) / sr * 1000
        r["loudness_peak_50ms_window_ms"] = round(pk50_ms, 1)
        ok("loudest_at_the_end", last50 >= 0.7 * e10.max() and pk50_ms > 0.85 * end_ms, "peak of the 50 ms RMS envelope at %.0f ms of %.0f (10 ms envelope: %.0f ms); level in the last 60 ms is %.1f dB re the maximum" % (pk50_ms, end_ms, env_peak_ms, todb(last50 / e10.max())))
        k = int(0.004 * sr)
        ok("sudden_silence", todb(np.abs(x[-k * 2:-k]).max() / pk) > -30 and a[-1] < 1e-4, "4-8 ms before the end still %.1f dB re peak, last sample %.0f dBFS" % (todb(np.abs(x[-k * 2:-k]).max() / pk), todb(a[-1])))
    if "riser" in ch and "stutter" in snd["what"] or name.startswith("riser_"):
        pass
    # ---- glitches
    if "glitch" in ch:
        fr = (a1 - 0) / FRAME
        r["sync_point_ms"] = round(onset_i / sr * 1000, 2)
        r["length_frames_minus40db"] = round(fr, 2)
        ok("length_2_to_6_frames", 1.7 <= fr <= 6.2, "audible for %.0f ms = %.1f frames" % (a1 * 1000, fr))
        ok("tight_start", onset_i / sr * 1000 <= 1.0, "reaches 10 %% of its peak at %.2f ms" % (onset_i / sr * 1000))
        # tick grid: onsets of the 1 ms envelope
        d = np.diff(e1, prepend=0)
        pk_i, _ = signal.find_peaks(d, height=d.max() * 0.25, distance=int(0.012 * sr))
        r["tick_onsets_ms"] = [round(float(i) / sr * 1000, 1) for i in pk_i]
        g64 = BAR / 64 * 1000
        r["tick_onsets_in_64th_notes"] = [round(v / g64, 2) for v in r["tick_onsets_ms"]]
    # ---- flickers, beds
    if "flicker" in ch:
        r["sync_point_ms"] = round(onset_i / sr * 1000, 2)
        ok("short_airy", 0.12 <= a1 <= 0.45 and cen[1] > 4000, "audible for %.0f ms, centroid %d Hz" % (a1 * 1000, cen[1]))
    if "bed" in ch:
        r["sync_point_ms"] = round(env_peak_ms, 1)
        ok("soft_swell", abs(env_peak_ms - sync_design) < 120 and first_above(e10, 0.5 * e10.max()) / sr > 0.2, "envelope peak %.0f ms (designed %.0f), reaches half level at %.0f ms" % (env_peak_ms, sync_design, first_above(e10, 0.5 * e10.max()) / sr * 1000))
    # ---- loops
    if "loop" in ch:
        r["sync_point_ms"] = 0.0
        d = np.abs(np.diff(x, axis=0)).max(1)
        seam = float(np.abs(x[0] - x[-1]).max())
        w = np.concatenate([x[-2400:], x[:2400]])          # the seam in the middle of a 100 ms window
        ok("seamless", seam <= np.percentile(d, 99.9) * 1.5 and build[name]["end"]["repeat_error_db_re_peak"] < -50,
           "step across the seam %.5f (99.9th percentile of all sample-to-sample steps %.5f); the render repeats after one loop length to within %.0f dB of the peak" % (seam, np.percentile(d, 99.9), build[name]["end"]["repeat_error_db_re_peak"]))
        ok("steady", max(quarters(x, rms_db)) - min(quarters(x, rms_db)) < 1.5, "RMS by quarter %s dBFS" % quarters(x, rms_db))
    # ---- tempo-locked ticks
    if "ticks" in ch:
        r["sync_point_ms"] = 0.0
        nb = round(dur / BAR)
        ok("exact_length", abs(len(x) - round(nb * BAR * sr)) <= 1, "%d samples = %.5f bars at 126 BPM" % (len(x), dur / BAR))
        d = np.diff(e1, prepend=0)
        pk_i, _ = signal.find_peaks(d, height=d.max() * 0.08, distance=int(0.02 * sr))
        on = []
        for i in pk_i:                                             # onset = where the tick first exceeds 10 % of its own peak
            seg = a[max(0, i - 96):i + 240]
            j = first_above(seg, 0.1 * seg.max())
            on.append((max(0, i - 96) + j) / sr)
        g = BAR / 32
        dev = [(t - round(t / g) * g) * 1000 for t in on]
        r["ticks_found"] = len(on)
        r["tick_grid"] = "1/32 note = %.3f ms" % (g * 1000)
        r["tick_deviation_ms_max"] = round(max(abs(v) for v in dev), 3)
        ok("on_the_grid", r["tick_deviation_ms_max"] < 0.5, "%d ticks, worst deviation from the 1/32-note grid of 126.00 BPM: %.3f ms" % (len(on), r["tick_deviation_ms_max"]))
        r["ticks_per_bar_on_16ths"] = [int(sum(1 for t in on if int(t / BAR) == b)) for b in range(nb)]
    if "sync_point_ms" not in r:
        r["sync_point_ms"] = round(env_peak_ms, 1)
    bad = [k for k, v in C.items() if not v["ok"]]
    if bad:
        REP["problems"].append(dict(name=name, failed={k: C[k]["detail"] for k in bad}))
    REP["sounds"][name] = r

json.dump(REP, open(os.path.join(ROOT, "kit", "kit_report.json"), "w"), indent=1)
print("%d sounds measured; %d with failed checks" % (len(REP["sounds"]), len(REP["problems"])))
for p in REP["problems"]:
    print("  !! %-22s %s" % (p["name"], p["failed"]))

# ---------------------------------------------------------------- contact sheets
if "--no-sheets" not in sys.argv:
    cats = {}
    for s in plan["sounds"]:
        cats.setdefault(s["cat"], []).append(s["name"])
    groups = [("1_whoosh_short", ["whoosh_short"]), ("1_whoosh_short_panned", ["whoosh_short_lr", "whoosh_short_rl"]), ("1_whoosh_medium", ["whoosh_med"]), ("1_whoosh_medium_panned", ["whoosh_med_lr", "whoosh_med_rl"]),
              ("1_whoosh_long", ["whoosh_long"]), ("2_impacts_booms", ["impact", "boom"]), ("3_subdrops", ["subdrop"]), ("4_risers_suckbacks", ["riser_2bar", "riser_1bar", "riser_short", "suckback"]),
              ("5_glitch", ["glitch"]), ("6_power_on", ["lampstrike", "lamphum_rise", "lampson"]), ("7_logo_ignite", ["logoignite", "neonhum_loop"]), ("8_flickers_airbeds", ["flicker", "airbed"]), ("9_ticks", ["ticks_1bar", "ticks_2bar"])]
    sync = {k: v["sync_point_ms"] for k, v in REP["sounds"].items()}
    sp = os.path.join(ROOT, "work", "sync.json")
    json.dump(sync, open(sp, "w"))
    for title, cs in groups:
        files = [os.path.join(WAV, nm + ".wav") for c in cs for nm in cats.get(c, [])]
        if files:
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "sheet.py"), os.path.join(ROOT, "kit", "sheets", title + ".png"), title + "  (dashed line = sync point)"] + files + ["--cols", "3", "--sync", sp], check=True)
