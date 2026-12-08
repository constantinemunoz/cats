"""sfx8_report.py out_dir source_music.wav reference_mix.wav credits.json credits_before.json [-v]
Measures the finished v8 audio from the files on disk (nobody can listen to it) and writes out_dir/report.json:
  format of the three wavs; integrated loudness (BS.1770-4) and true peak of the mix, by this script and by ffmpeg's ebur128;
  loudness against the reference (v6) mix; the music in the mix against the source excerpt (lag by cross-correlation, in
  several places, and its gain); where each effect really sits in sfx_stem.wav against the frame it was meant for;
  the hard cut after the fire shot; which recordings were downloaded for this version.
It reads events.json only for the intended frames; everything else is measured from audio.
"""
import sys, os, json, math, subprocess, re
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sfx8 import SR, FPS, load, lufs, true_peak_db, stereo, CEIL_DBTP

out_dir, music_path, ref_path, cred_path, cred_before = sys.argv[1:6]
VERB = "-v" in sys.argv
TOL = 1.0                                                   # frames


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate,channels,bits_per_raw_sample,duration_ts", "-of", "json", p], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    return dict(codec=s["codec_name"], sample_rate=int(s["sample_rate"]), channels=s["channels"], samples=int(s["duration_ts"]), seconds=int(s["duration_ts"]) / int(s["sample_rate"]))


def ebur(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    pk = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    return i, pk


def bp(x, lo, hi):
    return signal.sosfiltfilt(signal.butter(4, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def rms_env(m, ms):
    n = max(1, int(ms / 1000 * SR))
    c = np.concatenate([[0.0], np.cumsum(m ** 2)])
    e = np.zeros(len(m))
    a = np.arange(len(m))
    lo, hi = np.clip(a - n // 2, 0, len(m)), np.clip(a - n // 2 + n, 0, len(m))
    return np.sqrt((c[hi] - c[lo]) / n + 1e-16)


def dbv(x):
    return 20 * np.log10(np.maximum(x, 1e-9))


mixp, sfxp, musp = [os.path.join(out_dir, f) for f in ("mix.wav", "sfx_stem.wav", "music_stem.wav")]
R = {"files": {os.path.basename(p): probe(p) for p in (mixp, sfxp, musp)}}
mix, sfx, mus, src = load(mixp), load(sfxp), load(musp), load(music_path)
N = len(mix)
R["files"]["all_48k_stereo_1512000_samples"] = bool(all(v["sample_rate"] == 48000 and v["channels"] == 2 and v["samples"] == 1512000 for v in R["files"].values()))

# ---------------------------------------------------------------- loudness, true peak
ref = load(ref_path)
i_ff, tp_ff = ebur(mixp)
i_ref_ff, _ = ebur(ref_path)
L = dict(mix_integrated_lufs=round(lufs(mix), 2), mix_integrated_lufs_ffmpeg=i_ff, reference_v6_mix_lufs=round(lufs(ref), 2), reference_v6_mix_lufs_ffmpeg=i_ref_ff,
         mix_true_peak_dbtp=round(true_peak_db(mix, 8), 2), mix_true_peak_dbtp_ffmpeg=tp_ff, mix_sample_peak_dbfs=round(float(dbv(np.abs(mix).max())), 2),
         sfx_stem_lufs=round(lufs(sfx), 2), music_stem_lufs=round(lufs(mus), 2), sfx_stem_sample_peak_dbfs=round(float(dbv(np.abs(sfx).max())), 2))
L["difference_to_v6_lu"] = round(L["mix_integrated_lufs"] - L["reference_v6_mix_lufs"], 2)
L["pass_loudness_within_0.5_lu"] = bool(abs(L["difference_to_v6_lu"]) <= 0.5 and abs(i_ff - i_ref_ff) <= 0.5)
L["pass_true_peak_at_most_minus_1_dbtp"] = bool(max(L["mix_true_peak_dbtp"], tp_ff) <= CEIL_DBTP)
R["loudness"] = L

# ---------------------------------------------------------------- the music in the mix against the source excerpt
def lag_of(a, b, maxlag=4800):
    """Lag (samples) of a against b: positive = a is late."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    c = np.concatenate([c[-maxlag:], c[:maxlag + 1]])
    return int(np.argmax(c)) - maxlag, float(c.max() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-20))


sm, mm, um = src[:N].mean(1), mix.mean(1), mus.mean(1)
g_lag, g_corr = lag_of(mm, sm)
wins = []
for f0 in (30, 150, 300, 470, 560, 640, 700, 780, 860, 905):
    a, b = int(f0 / FPS * SR), int((f0 + 30) / FPS * SR)
    lg, cc = lag_of(mm[a:b], sm[a:b], 2400)
    lg2, _ = lag_of(um[a:b], sm[a:b], 2400)
    gain = float(np.dot(mm[a:b], sm[a:b]) / np.dot(sm[a:b], sm[a:b]))
    gain2 = float(np.dot(um[a:b], sm[a:b]) / np.dot(sm[a:b], sm[a:b]))
    wins.append(dict(frames=[f0, f0 + 30], lag_samples_mix=lg, correlation_mix=round(cc, 4), lag_samples_music_stem=lg2, music_gain_in_mix_db=round(20 * math.log10(abs(gain)), 2),
                     music_stem_gain_db=round(20 * math.log10(abs(gain2)), 3)))
# music stem = source * gain * fade, exactly?
body = slice(int(0.01 * SR), int((945 - 22) / FPS * SR))
g0 = float(np.dot(mus[body].ravel(), src[:N][body].ravel()) / np.dot(src[:N][body].ravel(), src[:N][body].ravel()))
resid = float(np.abs(mus[body] - g0 * src[:N][body]).max())
k21 = N - int(21 / FPS * SR)
fade_meas = rms_env(um, 20)[k21 - 4800:] / (rms_env(sm, 20)[k21 - 4800:] * g0 + 1e-12)
presum = mus + sfx
dlt = mix - presum
R["music_alignment"] = dict(whole_piece_lag_samples=g_lag, whole_piece_correlation=round(g_corr, 4), windows=wins,
                            all_lags_zero=bool(g_lag == 0 and all(w["lag_samples_mix"] == 0 and w["lag_samples_music_stem"] == 0 for w in wins)),
                            music_stem_gain_db=round(20 * math.log10(g0), 3), music_stem_minus_scaled_source_max_abs=resid,
                            music_stem_is_scaled_source_within_24bit=bool(resid < 2.5 / 8388608),
                            final_fade=dict(starts_frame=round(k21 / SR * FPS, 2), level_re_unfaded_at_frames={str(f): round(float(dbv(fade_meas[int((f - 945 + 21) / FPS * SR) + 4800 - 1])), 1) for f in (924, 930, 935, 940, 944)},
                                            last_sample_abs_mix=float(np.abs(mix[-1]).max()), last_10ms_peak_mix_dbfs=round(float(dbv(np.abs(mix[-480:]).max())), 1)),
                            stems_sum_vs_mix=dict(rms_of_difference_db_re_mix=round(float(dbv(np.sqrt((dlt ** 2).mean()) / np.sqrt((mix ** 2).mean()))), 1),
                                                  largest_difference_dbfs=round(float(dbv(np.abs(dlt).max())), 1), note="difference = what the limiter did"))

# ---------------------------------------------------------------- where the effects sit in the stem
sm_ = sfx.mean(1)
E = json.load(open(os.path.join(out_dir, "events.json")))
e2 = rms_env(sm_, 2)
e5 = rms_env(np.abs(sfx).max(1), 5)
e20 = rms_env(sm_, 20)


def onset_frame(f, before=2.5, after=2.5, sig=None):
    """Steepest rise of level around frame f: energy of the 6 ms after a point against the 6 ms before it."""
    x = sm_ if sig is None else sig
    a, b = max(0, int((f - before) / FPS * SR)), min(N, int((f + after) / FPS * SR))
    w = int(0.006 * SR)
    c = np.concatenate([[0.0], np.cumsum(x ** 2)])
    idx = np.arange(max(a, w), min(b, N - w))
    post, pre = c[idx + w] - c[idx], c[idx] - c[idx - w]
    nov = 10 * np.log10((post + 1e-9) / (pre + 1e-9)) + 0.0 * idx
    floor = post.max() * 10 ** (-25 / 10)                    # ignore rises that stay far below the event itself
    nov[post < floor] = -99
    i = int(idx[int(np.argmax(nov))])
    # refine: first sample in the following 6 ms where the level passes 10 % of the local peak
    seg = np.abs(x[i - w // 2:i + w])
    j = int(np.argmax(seg > 0.1 * seg.max())) + i - w // 2
    return j / SR * FPS, float(nov.max())


LOWB = None


def onset_low(f, before=2.5, after=3.0):
    """Onset of a hit, measured below everything that leads into it (risers, swishes, sizzle live above 300 Hz):
    in the 50-250 Hz level (3 ms), going back from the loudest point to where the level first passed 20 % of it."""
    global LOWB
    if LOWB is None:
        LOWB = rms_env(bp(sm_, 50, 250), 3)
    a, b = max(0, int((f - before) / FPS * SR)), min(N, int((f + after) / FPS * SR))
    seg = LOWB[a:b]
    i = int(np.argmax(seg))
    under = np.nonzero(seg[:i + 1] < 0.2 * seg[i])[0]
    return (a + (int(under[-1]) + 1 if len(under) else 0)) / SR * FPS


HIB = None


def peak_frame(f, before, after, env):
    a, b = max(0, int((f - before) / FPS * SR)), min(N, int((f + after) / FPS * SR))
    i = a + int(np.argmax(env[a:b]))
    return i / SR * FPS, float(dbv(env[i]))


def end_frame(f, before=3.0, after=2.0):
    """Steepest fall of level around frame f (a sound that stops dead)."""
    a, b = max(0, int((f - before) / FPS * SR)), min(N, int((f + after) / FPS * SR))
    w = int(0.006 * SR)
    hpx = bp(sm_, 400, 12000)
    c = np.concatenate([[0.0], np.cumsum(hpx ** 2)])
    idx = np.arange(max(a, w), min(b, N - w))
    post, pre = c[idx + w] - c[idx], c[idx] - c[idx - w]
    nov = 10 * np.log10((pre + 1e-9) / (post + 1e-9))
    nov[pre < pre.max() * 10 ** (-20 / 10)] = -99
    return int(idx[int(np.argmax(nov))]) / SR * FPS


def kl(x, a, b):
    """K-weighted level of a stretch (the 400 ms 'momentary' measure of BS.1770, no gating)."""
    seg = x[max(0, a - 4800):b]
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585], seg, axis=0)
    y = signal.lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], y, axis=0)[a - max(0, a - 4800):]
    return float(-0.691 + 10 * np.log10((y ** 2).mean(0).sum() + 1e-12))


rows, key = [], []
music_e = rms_env(mus.mean(1), 100)
for e in E:
    f, name, mode = e["frame"], e["name"], e["placement"]
    row = dict(name=name, intended_frame=f, placement=mode, gain_db=e["gain_db"])
    if name in ("impact", "bodycheck", "boom", "ignite"):
        row.update(measured="onset (50-250 Hz level passes 20 % of its peak)", measured_frame=round(onset_low(f), 2))
    elif mode in ("onset", "start") and name not in ("firebed", "embers"):
        m, _ = onset_frame(f)
        row.update(measured="onset (steepest rise of level)", measured_frame=round(m, 2))
        if name == "strobe":
            row["clicks"] = [dict(intended_frame=c, measured_onset_frame=round(onset_frame(c, 1.5, 1.5)[0], 2)) for c in e["clicks_at_frames"]]
            row["clicks_within_tolerance"] = bool(all(abs(c["measured_onset_frame"] - c["intended_frame"]) <= TOL for c in row["clicks"]))
    elif mode == "main":
        if HIB is None:
            HIB = rms_env(bp(sm_, 2000, 9000), 5)
        m, _ = peak_frame(f, 2.0, 2.0, HIB)
        row.update(measured="peak (loudest clack: 5 ms level, 2-9 kHz)", measured_frame=round(m, 2))
    elif mode == "peak":
        m, _ = peak_frame(f, 3.0, 3.0, e20)
        row.update(measured="peak (20 ms level)", measured_frame=round(m, 2))
        if "whip_cut_frame" in e:
            row["whip_cut_frame"] = e["whip_cut_frame"]
    elif mode == "end" and name in ("ramp", "suck", "riser", "sizzle", "lowswell"):
        m = end_frame(f) if name != "lowswell" else None
        if name == "lowswell":
            lowb = rms_env(bp(sm_, 60, 250), 10)
            a, b = int((f - 3) / FPS * SR), int((f + 2) / FPS * SR)
            d = dbv(lowb[a + 480:b]) - dbv(lowb[a:b - 480])          # level 10 ms later against now: the steepest fall is where it stops
            m = (a + int(np.argmin(d)) + 240) / SR * FPS
            row.update(measured="end (steepest fall of the 60-250 Hz level)", measured_frame=round(m, 2), level_60_250hz_dbfs={str(q): round(float(dbv(lowb[int(q / FPS * SR)])), 1) for q in (f - 10, f - 7, f - 4, f - 1)})
        else:
            row.update(measured="end (steepest fall of level)", measured_frame=round(m, 2))
    else:
        row.update(measured="start (first sound of the bed)", measured_frame=None)
    if row.get("measured_frame") is not None:
        row["error_frames"] = round(row["measured_frame"] - f, 2)
        row["within_tolerance"] = bool(abs(row["error_frames"]) <= TOL)
    a, b = max(0, int((f - 1.5) / FPS * SR)), min(N, int((f + 1.5) / FPS * SR))
    row["stem_peak_dbfs_within_1.5_frames"] = round(float(dbv(np.abs(sfx[a:b]).max())), 1)
    a = max(0, int((f - (6 if mode in ("peak", "end") else 1)) / FPS * SR))
    b = min(N, a + int(0.4 * SR))
    row["loudness_400ms_effects_lufs"], row["loudness_400ms_music_lufs"] = round(kl(sfx, a, b), 1), round(kl(mus, a, b), 1)
    row["effects_under_music_lu"] = round(row["loudness_400ms_music_lufs"] - row["loudness_400ms_effects_lufs"], 1)
    row["music_level_there_dbfs_rms"] = round(float(dbv(music_e[min(N - 1, int(f / FPS * SR))])), 1)
    rows.append(row)

# key events: 0, the drop, the ignition, the hit, the last hit, the title ignition, every whip
by = {}
for r in rows:
    by.setdefault(r["intended_frame"], []).append(r)
chain = json.load(open(os.path.join(out_dir, "chain.json")))
kf = chain["key_frames"]
want = [(0, "opening flash", ("shutter_big",)), (kf["drop"], "the drop", ("impact", "shutter_big")), (kf["hero"][1], "fire ignition + low hit", ("ignite", "boom")),
        (kf["hit"], "the hit (body check)", ("bodycheck", "shutter_big")), (901, "last hit", ("impact", "shutter_big")), (kf["title"][0], "title ignition", ("titlefire",))]
for f, label, names in want:
    soft = label in ("opening flash", "title ignition")                 # a shutter and a soft fire whoosh: no low front to measure, so the broadband rise is used
    on = onset_frame(f)[0] if soft else onset_low(f)
    pk, lvl = peak_frame(f, 2.0, 2.0, e5)
    ok = abs(on - f) <= TOL
    a = int(round(f / FPS * SR))
    key.append(dict(event=label, intended_frame=f, sounds=[r["name"] for r in by.get(f, []) if r["name"] in names], onset_measured_as="steepest rise of level" if soft else "50-250 Hz level passes 20 % of its peak",
                    measured_onset_frame=round(on, 2), onset_error_frames=round(on - f, 2), within_1_frame=bool(ok),
                    loudest_5ms_frame_for_information=round(pk, 2), loudest_5ms_level_dbfs=round(lvl, 1),
                    level_first_frame_dbfs_rms=round(float(dbv(np.sqrt((sfx[a:a + 1600] ** 2).mean() * 2))), 1), level_second_frame_dbfs_rms=round(float(dbv(np.sqrt((sfx[a + 1600:a + 3200] ** 2).mean() * 2))), 1),
                    level_frame_before_dbfs_rms=round(float(dbv(np.sqrt((sfx[max(0, a - 1600):max(1, a)] ** 2).mean() * 2))), 1)))
for r in rows:
    if "whip_cut_frame" in r:
        key.append(dict(event=f"whip pan at cut {r['whip_cut_frame']} ({r['name']})", intended_frame=r["intended_frame"], intended_is="centre of the whip (fastest travel), as in v6", measured_peak_frame_20ms=r["measured_frame"],
                        peak_error_frames=r["error_frames"], error_against_the_cut_frames=round(r["measured_frame"] - r["whip_cut_frame"], 2), within_1_frame=r["within_tolerance"]))
errs = [abs(k.get("onset_error_frames", k.get("peak_error_frames"))) for k in key]
# how heavy the hits are against each other (the drop first, the body check next, everything else below)
lowh = np.stack([bp(sfx[:, 0], 30, 200), bp(sfx[:, 1], 30, 200)], 1)
c1, c4 = [np.concatenate([[0.0], np.cumsum((sfx ** 2).sum(1))]) for _ in (0, 1)]


def win_db(a, n):
    return float(10 * np.log10((c1[a + n] - c1[a]) / n + 1e-12))


def region_max(f0, f1, n):
    a, b = int(f0 / FPS * SR), min(N - n, int(f1 / FPS * SR))
    v = (c1[a + n:b + n:48] - c1[a:b:48]) / n
    i = int(np.argmax(v))
    return round(float(10 * np.log10(v[i] + 1e-12)), 1), round((a + i * 48) / SR * FPS, 1)


weights = {}
for f, label in ((kf["drop"], "the drop"), (kf["hero"][1], "fire ignition"), (kf["hit"], "the hit (body check)"), (901, "last hit"), (kf["title"][0], "title ignition")):
    a = int(round(f / FPS * SR))
    weights[label] = dict(frame=f, rms_100ms_dbfs=round(win_db(a, 4800), 1), rms_400ms_dbfs=round(win_db(a, 19200), 1),
                          low_30_200hz_100ms_dbfs=round(float(dbv(np.sqrt((lowh[a:a + 4800] ** 2).mean() * 2))), 1), peak_dbfs=round(float(dbv(np.abs(sfx[a:a + 4800]).max())), 1))
d, h = weights["the drop"], weights["the hit (body check)"]
others = [v for k, v in weights.items() if k not in ("the drop", "the hit (body check)")]
m100 = [region_max(a, b, 4800) for a, b in ((0, kf["drop"] - 8), (kf["drop"] + 12, kf["hit"] - 3), (kf["hit"] + 12, 945))]
order = dict(hits=weights, loudest_100ms_of_the_stem_before_the_drop=m100[0], between_drop_and_hit=m100[1], after_the_hit=m100[2],
             drop_at_least_as_heavy_as_the_hit=bool(d["rms_100ms_dbfs"] >= h["rms_100ms_dbfs"] - 0.5 and d["low_30_200hz_100ms_dbfs"] >= h["low_30_200hz_100ms_dbfs"] and d["peak_dbfs"] >= h["peak_dbfs"]),
             hit_heavier_than_everything_but_the_drop=bool(all(h["rms_100ms_dbfs"] >= o["rms_100ms_dbfs"] + 1.0 and h["rms_400ms_dbfs"] >= o["rms_400ms_dbfs"] + 1.0 for o in others)
                                                           and all(h["rms_100ms_dbfs"] >= m[0] + 1.0 for m in m100)),
             measured_as="unweighted level of both channels of sfx_stem.wav from the frame on (100 ms, 400 ms), its 30-200 Hz part, and the sample peak")
allrows = [abs(r["error_frames"]) for r in rows if "error_frames" in r]
R["event_timing"] = dict(tolerance_frames=TOL, key_events=key, key_events_all_within_tolerance=bool(all(k["within_1_frame"] for k in key)), worst_key_event_error_frames=round(max(errs), 2),
                         all_placed_sounds=rows, all_measured_sounds_within_tolerance=bool(all(r.get("within_tolerance", True) and r.get("clicks_within_tolerance", True) for r in rows)),
                         worst_error_any_sound_frames=round(max(allrows), 2), sounds_placed=len(rows), weight_of_the_hits=order,
                         note="Hits are judged by their onset, whooshes by their peak, sounds that stop dead by their end. The loudest 5 ms of a hit is listed for information only: at the drop and the last hit it "
                              "falls on a later cycle of the sub body (one cycle at 50 Hz lasts 20 ms and the body holds for about 100 ms), not on a second hit.")

# ---------------------------------------------------------------- the hard cut after the fire shot
h0, hig, h1 = kf["hero"]
k1 = int(round(h1 / FPS * SR))
lowmid = rms_env(bp(sm_, 100, 220), 5)                       # the fire's body; shutters and swishes are cut below 300 Hz
before = float(dbv(np.sqrt((lowmid[k1 - int(0.10 * SR):k1 - int(0.015 * SR)] ** 2).mean())))
after = float(dbv(np.sqrt((lowmid[k1 + int(0.010 * SR):k1 + int(0.10 * SR)] ** 2).mean())))
j = np.nonzero(lowmid[k1 - 960:k1 + 4800] < 10 ** ((before - 20) / 20))[0]
siz = rms_env(bp(sm_, 2000, 12000), 20)
R["fire_shot"] = dict(frames=dict(line_starts=h0, ignition=hig, cut=h1),
                      sizzle_level_2k_12k_dbfs={str(f): round(float(dbv(siz[int(f / FPS * SR)])), 1) for f in (h0 + 1, h0 + 4, h0 + 7, h0 + 10, hig - 1)},
                      sizzle_rises=bool(siz[int((hig - 1) / FPS * SR)] > siz[int((h0 + 2) / FPS * SR)] * 2),
                      fire_body_100_220hz_before_cut_dbfs=round(before, 1), after_cut_dbfs=round(after, 1), drop_db=round(before - after, 1),
                      fallen_20_db_ms_after_cut=round((int(j[0]) - 960) / 48, 1) if len(j) else None, fire_bus_in_the_mixer=chain.get("fire_bus_after_the_cut"),
                      pass_clean_cut=bool(before - after >= 20 and len(j) and -12 <= (int(j[0]) - 960) / 48 <= 12 and chain["fire_bus_after_the_cut"]["largest_sample_after_cut"] == 0.0))
tig, tf0, tend = kf["title"]
air = rms_env(bp(sm_, 2000, 12000), 100)
R["title"] = dict(frames=dict(ignition=tig, picture_fade_starts=tf0, end=tend), ember_level_2k_12k_dbfs={str(f): round(float(dbv(air[min(N - 1, int(f / FPS * SR))])), 1) for f in (tig + 2, 920, 924, 930, 935, 940, 944)},
                  stem_last_sample_abs=float(np.abs(sfx[-1]).max()))

# ---------------------------------------------------------------- recordings
cred, cb = json.load(open(cred_path, encoding="utf-8")), json.load(open(cred_before, encoding="utf-8"))
used = sorted({s for e in E for s in e["source_recordings"]})
R["recordings"] = dict(source="Openverse audio search (api.openverse.org), licence filter cc0,pdm; files are the Freesound previews", credits_file=os.path.abspath(cred_path),
                       newly_downloaded_for_v8=[dict(file=k, title=v["title"], creator=v["creator"], licence=v["licence"], url=v["page"], openverse=v.get("openverse"), bytes=v["bytes"], used_in_mix=k in used)
                                                for k, v in cred.items() if k not in cb],
                       all_used_in_mix=[dict(file=k, title=cred[k]["title"], creator=cred[k]["creator"], licence=cred[k]["licence"], url=cred[k]["page"], new=k not in cb) for k in used],
                       all_used_are_cc0_or_public_domain=bool(all(cred[k]["licence"] in ("CC0 1.0", "Public Domain Mark") for k in used)))
R["processing"] = chain
R["checks"] = dict(files_format=R["files"]["all_48k_stereo_1512000_samples"], loudness_within_0_5_lu_of_v6=L["pass_loudness_within_0.5_lu"], true_peak_at_most_minus_1_dbtp=L["pass_true_peak_at_most_minus_1_dbtp"],
                   music_sample_aligned_lag_0=R["music_alignment"]["all_lags_zero"], music_stem_is_scaled_source=R["music_alignment"]["music_stem_is_scaled_source_within_24bit"],
                   key_events_within_1_frame=R["event_timing"]["key_events_all_within_tolerance"], every_measured_sound_within_1_frame=R["event_timing"]["all_measured_sounds_within_tolerance"],
                   fire_cut_clean=R["fire_shot"]["pass_clean_cut"], drop_heaviest_then_the_body_check=bool(order["drop_at_least_as_heavy_as_the_hit"] and order["hit_heavier_than_everything_but_the_drop"]), recordings_cc0=R["recordings"]["all_used_are_cc0_or_public_domain"])
R["checks"]["all_pass"] = bool(all(R["checks"].values()))
R["how_measured"] = ("Loudness: ITU-R BS.1770-4 integrated (own implementation, cross-checked with ffmpeg ebur128). True peak: 8x oversampled maximum (and ffmpeg's). "
                     "Music alignment: cross-correlation of the mix (and of the music stem) with the source excerpt, whole piece and ten one-second windows. "
                     "Event timing, all from sfx_stem.wav: onset of a hit = where its 50-250 Hz level (3 ms) first passes 20 % of its peak (that band is free of the risers, swishes and sizzle that lead into the hits); "
                     "onset of a click = steepest rise of level (6 ms after against 6 ms before) within 2.5 frames of the intended frame, refined to the first sample over 10 % of the local peak; "
                     "peak = maximum of the 5 ms level in 2-9 kHz (shutters: the loud clack) or of the 20 ms level (whooshes); end = steepest fall of level (sounds that stop dead). "
                     "Errors are measured minus intended, in frames at 30 fps. The 400 ms loudness figures are K-weighted (BS.1770 momentary measure) for effects and music over the same stretch.")
json.dump(R, open(os.path.join(out_dir, "report.json"), "w"), indent=1)

print("files:", {k: (v["samples"], v["sample_rate"], v["channels"], v["codec"]) for k, v in R["files"].items() if isinstance(v, dict)})
print("loudness:", {k: v for k, v in L.items()})
ma = R["music_alignment"]
print("music: whole lag", ma["whole_piece_lag_samples"], "corr", ma["whole_piece_correlation"], "| window lags", [w["lag_samples_mix"] for w in wins], "| music gain in mix dB", [w["music_gain_in_mix_db"] for w in wins],
      "| stem gain", ma["music_stem_gain_db"], "resid", f"{resid:.2e}", "| fade", ma["final_fade"], "| sum vs mix", ma["stems_sum_vs_mix"])
print("key events:")
for k in key:
    print("   ", {a: b for a, b in k.items() if a not in ("intended_is",)})
print("weights:", json.dumps(order))
print("fire shot:", R["fire_shot"])
print("title:", R["title"])
if VERB:
    print("all sounds:")
    for r in rows:
        print(f"   {r['name']:12s} f{r['intended_frame']:<7g} {r['placement']:6s} gain {r['gain_db']:+6.1f}  measured {str(r.get('measured_frame')):>7s} err {str(r.get('error_frames')):>6s}  stem pk {r['stem_peak_dbfs_within_1.5_frames']:6.1f}  400ms: fx {r['loudness_400ms_effects_lufs']:6.1f} mus {r['loudness_400ms_music_lufs']:6.1f} under {r['effects_under_music_lu']:5.1f}"
              + ("  clicks " + str([c["measured_onset_frame"] for c in r["clicks"]]) if "clicks" in r else ""))
print("new downloads:", len(R["recordings"]["newly_downloaded_for_v8"]), "used:", sum(d["used_in_mix"] for d in R["recordings"]["newly_downloaded_for_v8"]))
print("CHECKS:", R["checks"])
