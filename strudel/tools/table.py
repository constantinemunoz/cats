"""table.py [prefix ...] : compact table from kit/kit_report.json"""
import sys, json, os
R = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kit", "kit_report.json")))
pre = sys.argv[1:]
print("%-22s %6s %11s %6s %6s %17s %6s %6s %6s %6s %s" % ("name", "dur", "aud.span", "envpk", "sync", "centroid s/m/e", "<120", "corr", "rms", "LUFS", "failed"))
for k, v in R["sounds"].items():
    if pre and not any(k.startswith(p) for p in pre):
        continue
    bad = [c for c, d in v["checks"].items() if not d["ok"]]
    print("%-22s %6.3f %5.0f-%-5.0f %6.0f %6.1f %5s/%5s/%5s %6.3f %6.2f %6.1f %6s %s" % (k, v["duration_s"], v["audible_span_ms"][0], v["audible_span_ms"][1], v["envelope_peak_ms"], v["sync_point_ms"],
          *v["centroid_hz_start_mid_end"], v["low_band_share_below_120hz"], v["stereo_correlation"], v["rms_dbfs"], v["integrated_lufs"], ",".join(bad)))
