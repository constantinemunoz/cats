"""sfx9_report.py - measures what sfx9.py wrote (reads the WAVs back from disk) and writes report.json next to events.json."""
import sys, os, json, math, subprocess, re
import numpy as np

S = "<USER_HOME>/AppData/Local/Temp/claude/s/770134434055/scratchpad"
sys.path.insert(0, S + "/scripts")
import sfx8 as v

SR, SPF = 48000, 1600
OUT, A9 = S + "/premiere9", S + "/edit/v9/audio9"
V8 = "<USER_HOME>/OneDrive/Documents/JRCATS/edit_project/v8/premiere/"
ev = json.load(open(S + "/edit/v9/events_v9.json"))
N = ev["frames"] * SPF
todb = v.todb


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,sample_rate,channels,duration_ts", "-of", "json", p], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    return dict(codec=s["codec_name"], sample_rate=int(s["sample_rate"]), channels=s["channels"], samples=int(s["duration_ts"]), frames_30fps=int(s["duration_ts"]) / SPF)


def ff_loud(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True)
    t = r.stderr[r.stderr.rfind("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", t).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", t).group(1))


def kw(x):
    """K-weighted level (BS.1770 filters, no gating) of a stretch, LUFS scale."""
    from scipy import signal
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585], x, axis=0)
    y = signal.lfilter([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621], y, axis=0)
    return y


mix, mus, sfx = v.load(OUT + "/mix.wav"), v.load(OUT + "/music_stem.wav"), v.load(OUT + "/sfx_stem.wav")
mix8, mus8 = v.load(V8 + "mix.wav"), v.load(V8 + "music_stem.wav")
pre = np.load(A9 + "/_pre_limiter.npy").astype(np.float64)
E = json.load(open(A9 + "/events.json"))
R = {}
R["files"] = {n: probe(OUT + "/" + n) for n in ("mix.wav", "music_stem.wav", "sfx_stem.wav")}
R["files"]["all_pcm_s24le_48k_stereo_945_frames"] = all(f["codec"] == "pcm_s24le" and f["sample_rate"] == 48000 and f["channels"] == 2 and f["samples"] == N for f in R["files"].values())
fi, fp = ff_loud(OUT + "/mix.wav")
f8, _ = ff_loud(V8 + "mix.wav")
R["loudness"] = dict(mix_lufs=round(v.lufs(mix), 2), mix_lufs_ffmpeg=fi, v8_mix_lufs=round(v.lufs(mix8), 2), v8_mix_lufs_ffmpeg=f8, difference_to_v8_lu=round(v.lufs(mix) - v.lufs(mix8), 2),
                     mix_true_peak_dbtp=round(v.true_peak_db(mix), 2), mix_true_peak_dbtp_ffmpeg=fp, mix_sample_peak_dbfs=round(todb(np.abs(mix).max()), 2),
                     music_stem_lufs=round(v.lufs(mus), 2), sfx_stem_lufs=round(v.lufs(sfx), 2), sfx_stem_sample_peak_dbfs=round(todb(np.abs(sfx).max()), 2), sfx_stem_true_peak_dbtp=round(v.true_peak_db(sfx), 2),
                     music_stem_sample_peak_dbfs=round(todb(np.abs(mus).max()), 2), pre_limiter_sum_peak_dbfs=round(todb(np.abs(pre).max()), 2),
                     samples_at_full_scale={"mix": int((np.abs(mix) >= 0.999999).sum()), "music_stem": int((np.abs(mus) >= 0.999999).sum()), "sfx_stem": int((np.abs(sfx) >= 0.999999).sum())})
d = np.abs(mus - mus8[:N])
R["music"] = dict(source="JRCATS_hype_edit_music_no_fade.wav (the aligned 31.5 s file the v8 music stem was made from), -2.0 dB, 3 ms fade-in, v8 final fade over the last 21 frames",
                  v9_music_stem_minus_v8_music_stem_max_abs=float(d.max()), one_lsb_24bit=1 / 8388607, samples_that_differ=int((d > 0).any(1).sum()), sample_identical_to_v8_music_stem=bool(d.max() == 0.0),
                  note="<USER_HOME>/Downloads/jrcats.wav is NOT what the v8 stem was made from: 1 511 911 samples (89 short of 945 frames), 2-3 samples early and not bit-identical (residual -22..-52 dB); it was not used.")
dd = np.abs((mus + sfx) - pre)
lim = mix - pre
R["stems"] = dict(music_plus_sfx_minus_pre_limiter_mix_max_abs=float(dd.max()), stems_sum_to_the_pre_limiter_mix_within_24bit=bool(dd.max() < 3 / 8388607),
                  limiter_change_rms_db_re_mix=round(todb(np.sqrt((lim ** 2).mean()) / np.sqrt((mix ** 2).mean())), 1), limiter_largest_change_dbfs=round(todb(np.abs(lim).max()), 1))
# ---- loudness of music and effects per section
secs = [("cg1 lights strike", 0, 58), ("skate out", 58, 115), ("cg2 crest", 115, 172), ("intro shots", 172, 344), ("cg3 whip + pulse", 344, 376), ("cg3 push-in, lamps breathe", 376, 401), ("huddle into the drop", 401, 458), ("drop, bar 1", 458, 515),
        ("drop, bars 2-3", 515, 601), ("bass gap 1 (hero)", 601, 615), ("after gap 1", 615, 686), ("bars 5-6", 686, 829), ("bass gap 2", 829, 844), ("strobe to the goal", 844, 886), ("goal", 886, 901), ("final + fade", 901, 945)]
km, ks = kw(mus), kw(sfx)
lv = lambda y, a, b: round(-0.691 + 10 * math.log10((y[a * SPF:b * SPF] ** 2).sum(1).mean() + 1e-20), 1)
R["sections_k_weighted_level"] = [dict(section=n, frames=[a, b], music=lv(km, a, b), effects=lv(ks, a, b), effects_minus_music_db=round(lv(ks, a, b) - lv(km, a, b), 1)) for n, a, b in secs]
# ---- sync of every placed sound (measured in sfx9.py on the placed signal with a second method) + from-disk onsets of the big hits
errs = [abs(e["sync_error_ms"]) for e in E]
R["sync"] = dict(sounds=len(E), largest_error_ms=max(errs), over_1_ms=[dict(frame=e["frame"], sound=e["sound"], error_ms=e["sync_error_ms"]) for e in E if abs(e["sync_error_ms"]) > 1.0], all_within_1_ms=max(errs) <= 1.0,
                 how="onset sounds: first sample at 10 % of the sound's peak (placed by 5 %); whooshes: centre of the loudest 10 ms (running sum); shutters: centre of the loudest 5 ms; risers/suck-backs: last sounding sample; crest ignite: zap starts 4 frames (6400 samples) before the boom by construction; beds and sub drops: first sounding sample")
low = v.band_sig(sfx, 50, 250)
hits = []
for f in (30, 144, 458, 515, 615, 636, 844, 858, 886, 901):
    a, b = (f - 1) * SPF, (f + 4) * SPF
    e3 = np.sqrt(np.convolve(low[a:b] ** 2, np.ones(144) / 144, mode="same"))
    before = float(e3[:SPF // 2].max())
    k = int(np.argmax(e3 > before + 0.2 * (e3.max() - before)))
    hits.append(dict(frame=f, low_band_onset_frame=round((a + k) / SPF, 3), error_ms=round((a + k - f * SPF) / 48, 2)))
R["big_hits_from_the_stem_on_disk_50_250hz"] = dict(rows=hits, largest_error_ms_low_band=max(abs(h["error_ms"]) for h in hits if h["frame"] != 901), note="coarse cross-check from sfx_stem.wav itself (3 ms level of the 50-250 Hz band passing 20 % of its rise); other sounds overlap, so this is good to a few ms only; at 901 the goal boom is still ringing in that band, so the low-band figure there is not meaningful")
# ---- low end: the effects against the music's bass
bl = lambda x, a, b: round(todb(np.sqrt((v.band_sig(x, 30, 120)[a * SPF:b * SPF] ** 2).mean()) + 1e-9), 1)
R["low_end_30_120hz_rms_dbfs"] = [dict(what=n, frames=[a, b], music=bl(mus, a, b), effects=bl(sfx, a, b), effects_minus_music_db=round(bl(sfx, a, b) - bl(mus, a, b), 1)) for n, a, b in
                                  [("the drop", 458, 473), ("bar-line hit 515", 515, 525), ("bass gap 1", 601, 615), ("bass returns 615", 615, 625), ("the hit 636", 636, 646), ("bass gap 2", 829, 844), ("goal", 886, 901), ("final hit", 901, 916), ("crest boom (no bass in the music)", 144, 154), ("lights on (no bass in the music)", 30, 40)]]
# ---- loudest moments of the effects stem
pk = np.abs(sfx).max(1).reshape(-1, SPF).max(1)
top = np.argsort(pk)[::-1][:8]
R["effects_stem_loudest_frames"] = [dict(frame=int(f), peak_dbfs=round(todb(pk[f]), 1)) for f in top]
ch = json.load(open(A9 + "/chain.json"))
R["limiter"] = ch["limiter"]
kinds = {}
for e in E:
    kinds.setdefault("real recording" if isinstance(e["source"], list) else "Strudel kit", []).append(e["sound"])
R["counts"] = {k: len(x) for k, x in kinds.items()}
R["counts"]["by_sound"] = {s: sum(1 for e in E if e["sound"].split("__")[0] == s) for s in sorted({e["sound"].split("__")[0] for e in E})}
R["checks"] = dict(files_format_and_length=R["files"]["all_pcm_s24le_48k_stereo_945_frames"], true_peak_at_most_minus_1_dbtp=R["loudness"]["mix_true_peak_dbtp"] <= -1.0 and fp <= -1.0,
                   loudness_within_0_5_lu_of_v8=abs(R["loudness"]["difference_to_v8_lu"]) <= 0.5, music_sample_identical_to_v8=R["music"]["sample_identical_to_v8_music_stem"],
                   stems_sum_to_pre_limiter_mix=R["stems"]["stems_sum_to_the_pre_limiter_mix_within_24bit"], no_full_scale_samples=sum(R["loudness"]["samples_at_full_scale"].values()) == 0,
                   every_sync_point_within_1_ms=R["sync"]["all_within_1_ms"])
R["checks"]["all_pass"] = all(R["checks"].values())
json.dump(R, open(A9 + "/report.json", "w"), indent=1)
L = R["loudness"]
print("mix %.2f LUFS (ffmpeg %.1f), v8 %.2f, diff %+.2f LU; true peak %.2f dBTP (ffmpeg %.1f); music stem %.2f, effects stem %.2f LUFS, effects peak %.2f dBFS (true %.2f); pre-limiter peak %.2f" % (
    L["mix_lufs"], fi, L["v8_mix_lufs"], L["difference_to_v8_lu"], L["mix_true_peak_dbtp"], fp, L["music_stem_lufs"], L["sfx_stem_lufs"], L["sfx_stem_sample_peak_dbfs"], L["sfx_stem_true_peak_dbtp"], L["pre_limiter_sum_peak_dbfs"]))
print("music vs v8 stem: max abs diff %g, identical %s; stems sum to pre-limiter mix: max abs %.2g; limiter %s" % (R["music"]["v9_music_stem_minus_v8_music_stem_max_abs"], R["music"]["sample_identical_to_v8_music_stem"], dd.max(), json.dumps(R["limiter"])[:220]))
print("sections (K-weighted): " + "; ".join("%s %d-%d: music %.1f fx %.1f (%+.1f)" % (s["section"], s["frames"][0], s["frames"][1], s["music"], s["effects"], s["effects_minus_music_db"]) for s in R["sections_k_weighted_level"]))
print("sync: %d sounds, largest error %.3f ms, over 1 ms: %s" % (R["sync"]["sounds"], R["sync"]["largest_error_ms"], R["sync"]["over_1_ms"]))
print("big hits from disk (low-band onset ms):", [(h["frame"], h["error_ms"]) for h in hits])
lags = [e["lag_in_sfx_stem_on_disk_samples"] for e in E]
m_, p_ = mix.sum(1), (mus + sfx).sum(1)
cc = [float((m_[458 * SPF + l:520 * SPF + l] * p_[458 * SPF:520 * SPF]).sum()) for l in range(-100, 101)]
R["sync"]["found_again_in_sfx_stem_on_disk"] = dict(how="each placed sound cross-correlated with sfx_stem.wav read back from disk, lags of +-2 ms searched", sounds_at_lag_0=sum(1 for l in lags if l == 0), largest_lag_samples=max(abs(l) for l in lags),
                                                   not_at_lag_0=[dict(frame=e["frame"], sound=e["sound"], kind=e["kind"], lag_samples=e["lag_in_sfx_stem_on_disk_samples"]) for e in E if e["lag_in_sfx_stem_on_disk_samples"] != 0])
R["sync"]["deliberate_offsets"] = [dict(frame=e["frame"], sound=e["sound"], offset_ms=e["deliberate_offset_from_the_frame_ms"], why=e["what"]) for e in E if "deliberate_offset_from_the_frame_ms" in e]
R["sync"]["mix_against_the_sum_of_the_stems_lag_samples"] = int(np.argmax(cc)) - 100
R["picture"] = probe_v = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=codec_name,width,height,r_frame_rate,nb_read_packets", "-of", "json", S + "/ae9/out9/JRCATS_v9_picture.mov"], capture_output=True, text=True).stdout)["streams"][0]
R["checks"]["every_sound_found_in_the_stem_on_disk_within_1_ms"] = max(abs(l) for l in lags) <= 48
R["checks"]["mix_time_aligned_with_the_stems"] = R["sync"]["mix_against_the_sum_of_the_stems_lag_samples"] == 0
R["checks"]["picture_is_945_frames_at_30"] = int(probe_v["nb_read_packets"]) == ev["frames"] and probe_v["r_frame_rate"] == "30/1"
print("found again on disk: %d of %d at lag 0, largest lag %d samples; not at 0: %s; mix vs stems lag %d; picture %s" % (sum(1 for l in lags if l == 0), len(lags), max(abs(l) for l in lags), R["sync"]["found_again_in_sfx_stem_on_disk"]["not_at_lag_0"], R["sync"]["mix_against_the_sum_of_the_stems_lag_samples"], probe_v))
W = [e for e in E if e.get("travels") in ("right to left", "left to right")]
okdir = [(e["right_minus_left_db_before_passby"] > 3 and e["right_minus_left_db_after_passby"] < -3) if e["travels"] == "right to left" else (e["right_minus_left_db_before_passby"] < -3 and e["right_minus_left_db_after_passby"] > 3) for e in W]
R["panned_whooshes"] = dict(count=len(W), rows=[dict(frame=e["frame"], sound=e["sound"], travels=e["travels"], before=e["right_minus_left_db_before_passby"], after=e["right_minus_left_db_after_passby"], picture=e["what"]) for e in W], all_travel_the_stated_way=all(okdir))
R["checks"]["panned_whooshes_travel_with_the_picture"] = all(okdir)
R["checks"]["all_pass"] = all(v_ for k_, v_ in R["checks"].items() if k_ != "all_pass")
json.dump(R, open(A9 + "/report.json", "w"), indent=1)
print("panned whooshes (frame, way, R-L dB before, after):", [(e["frame"], e["travels"][:1] + ">" + e["travels"][-4:-3], e["right_minus_left_db_before_passby"], e["right_minus_left_db_after_passby"]) for e in W], all(okdir))
print("low end:", [(r["what"], r["music"], r["effects"]) for r in R["low_end_30_120hz_rms_dbfs"]])
print("loudest effect frames:", [(r["frame"], r["peak_dbfs"]) for r in R["effects_stem_loudest_frames"]])
print("counts:", R["counts"])
print("checks:", R["checks"])
