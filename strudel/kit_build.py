"""kit_build.py [name ...]
Raw Strudel renders (render/<name>.wav, 32-bit float, cycle 0 at the lead offset) -> finished kit files kit/wav/<name>.wav
(48 kHz, stereo, 24-bit PCM). Nothing is added to the sound here; the steps are only:
  1. cut the pre-roll exactly (cycle 0 of the pattern = sample 0 of the file)
  2. 20 Hz high-pass (2nd order, causal: no pre-ringing) - removes DC and subsonic content
  3. if the band below 120 Hz is not mono: sum it to mono (4th-order Linkwitz-Riley split at 120 Hz), highs untouched
  4. finish the end as the plan says: 'tail' (stop where the tail is 66 dB under the peak, short fade), 'cut' (hard stop at an
     exact time, 2 ms fade), 'exact' (exact length, 3 ms fade), 'loop' (a whole number of periods, no fades)
  5. one gain so that the true peak (4x oversampled) sits at the planned level (-3 dBFS unless noted)
Writes kit/kit_build.json with what was done to each file."""
import sys, os, json, math
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from alib import *

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "kit", "wav")
os.makedirs(OUT, exist_ok=True)
plan = json.load(open(os.path.join(ROOT, "kit", "kit_plan.json")))
only = set(sys.argv[1:])
logp = os.path.join(ROOT, "kit", "kit_build.json")
LOG = json.load(open(logp)) if os.path.exists(logp) else {}
HP = signal.butter(2, 20, "hp", fs=SR, output="sos")
LR_LO = signal.butter(2, 120, "lp", fs=SR, output="sos")
LR_HI = signal.butter(2, 120, "hp", fs=SR, output="sos")


def lr4(x, sos):
    return signal.sosfilt(sos, signal.sosfilt(sos, x, axis=0), axis=0)


for snd in plan["sounds"]:
    name = snd["name"]
    if only and name not in only:
        continue
    raw, sr = read_wav(os.path.join(ROOT, "render", name + ".wav"))
    meta = json.load(open(os.path.join(ROOT, "render", name + ".json")))["meta"]
    assert sr == SR and raw.shape[1] == 2 and meta["non_finite"] == 0
    lead = meta["lead_samples"]
    pre = float(np.abs(raw[:lead - 4]).max())
    x = raw[lead:].copy()
    info = dict(render=dict(engine="%s %s" % (meta["engine"]["name"], meta["engine"]["version"]), cps=meta["cps"], events=meta["scheduled"], offline=meta["offline"], lead_samples_removed=lead,
                            pre_roll_peak=pre, raw_peak_dbfs=round(todb(np.abs(x).max()), 2), raw_dc=[round(float(v), 6) for v in x.mean(0)]))
    x = signal.sosfilt(HP, x, axis=0)
    # --- low band mono?
    lo = lr4(x, LR_LO)
    e_lo, e_all = float((lo ** 2).sum()), float((x ** 2).sum()) + 1e-30
    c_lo = correlation(lo)
    info["low_band"] = dict(share_below_120=round(e_lo / e_all, 4), correlation_before=round(c_lo, 4), summed_to_mono=False)
    if e_lo / e_all > 0.003 and c_lo < 0.995:
        hi = lr4(x, LR_HI)
        x = hi + lo.mean(1, keepdims=True)
        info["low_band"]["summed_to_mono"] = True
    # --- the end
    mode = snd["end"][0]
    if mode == "tail":
        e = env_rms(x, 5)
        thr = e.max() * 10 ** (-66 / 20)
        last = int(np.nonzero(e > thr)[0][-1])
        endi = min(len(x), last + int(0.02 * SR))
        x = x[:endi]
        nf = int(min(max(0.1 * len(x), 0.010 * SR), 0.12 * SR, len(x)))
        x[-nf:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nf)))[:, None]
        info["end"] = dict(mode="tail", tail_reached_minus66dB=bool(last + int(0.02 * SR) < len(raw) - lead), fade_ms=round(nf / SR * 1000, 1))
    elif mode in ("cut", "exact"):
        nlen = int(round(snd["end"][1] * SR))
        if len(x) < nlen:
            x = np.concatenate([x, np.zeros((nlen - len(x), 2))])
        x = x[:nlen]
        nf = int((0.002 if mode == "cut" else 0.003) * SR)
        x[-nf:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nf)))[:, None]
        info["end"] = dict(mode=mode, at_s=snd["end"][1], fade_ms=nf / SR * 1000)
    elif mode == "loop":
        a, b = int(round(snd["end"][1] * SR)), int(round(snd["end"][2] * SR))
        n2 = min(int(0.4 * SR), len(x) - b)
        per = float(np.abs(x[b:b + n2] - x[a:a + n2]).max())               # how exactly the signal repeats after one loop length
        x = x[a:b]
        info["end"] = dict(mode="loop", from_s=snd["end"][1], to_s=snd["end"][2], repeat_error_db_re_peak=round(todb(per / (np.abs(x).max() + 1e-12)), 1))
    # --- level
    tp = true_peak(x)
    g = 10 ** (snd["norm_db"] / 20) / tp
    x = x * g
    info["gain_db"] = round(todb(g), 2)
    info["true_peak_dbfs"] = round(todb(true_peak(x)), 2)
    info["sample_peak_dbfs"] = round(todb(np.abs(x).max()), 2)
    info["samples"] = len(x)
    write_wav24(os.path.join(OUT, name + ".wav"), x)
    LOG[name] = info
json.dump(LOG, open(logp, "w"), indent=1)
print("built %d files in %s" % (len(only) or len(plan["sounds"]), OUT))
mono = [k for k, v in LOG.items() if v["low_band"]["summed_to_mono"]]
print("low band summed to mono in:", mono)
short = [k for k, v in LOG.items() if v["end"]["mode"] == "tail" and not v["end"]["tail_reached_minus66dB"]]
print("tail did not reach -66 dB inside the render (render longer):", short)
