"""make_h264_preset.py out.epr [target_mbps=30] [max_mbps=40]

The H.264 export preset of the master: Adobe's own "Match Source - High bitrate" preset (installed with Media Encoder)
with the bitrate raised, so the grain and the fire do not block up. Premiere Pro exports with it (ppro/assemble.jsx).
"""
import re, sys, glob

out = sys.argv[1]
target, peak = (float(sys.argv[2]) if len(sys.argv) > 2 else 30.0), (float(sys.argv[3]) if len(sys.argv) > 3 else 40.0)
cands = sorted(glob.glob(r"C:\Program Files\Adobe\Adobe Media Encoder 20*\MediaIO\systempresets\4E49434B_48323634\00 - Match Source - High bitrate.epr"))
assert cands, "Adobe Media Encoder system presets not found"
t = open(cands[-1], "rb").read().decode("utf-8")


def setp(t, key, val):
    for m in list(re.finditer(r"<ParamIdentifier>" + key + r"</ParamIdentifier>", t))[::-1]:
        a = t.rfind("<ExporterParam", 0, m.start())
        seg = re.sub(r"<ParamValue>[^<]*</ParamValue>", "<ParamValue>" + val + "</ParamValue>", t[a:m.start()], count=1)
        t = t[:a] + seg + t[m.start():]
    return t


t = setp(t, "ADBEVideoTargetBitrate", f"{target:g}.")
t = setp(t, "ADBEVideoMaxBitrate", f"{peak:g}.")
open(out, "wb").write(t.encode("utf-8"))
print("wrote", out, "from", cands[-1], f"({target:g} / {peak:g} Mbps)")
