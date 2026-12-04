import json, sys, os
import numpy as np
S = sys.argv[1]
for spec in sys.argv[2:]:
    clip, rng, need = spec.split("@")[0], spec.split("@")[1].split("+")[0], float(spec.split("+")[1])
    a, b = map(float, rng.split("-"))
    d = json.load(open(os.path.join(S, "metrics", clip + ".json")))
    sh = np.array(d["sharp"]); mo = np.array([0] + d["motion"])
    n = int(round(need * 30))
    best = None
    for s in range(int(a * 30), int(b * 30) - n + 1):
        sc = sh[s:s + n].min() * 0.5 + sh[s:s + n].mean() * 0.5
        if best is None or sc > best[0]:
            best = (sc, s)
    if best is None:
        print(clip, "range too short"); continue
    s = best[1]
    print(f"{clip} {a}-{b} need {need}s -> best start {s/30:.2f}  sharp mean {sh[s:s+n].mean():.0f} min {sh[s:s+n].min():.0f} (clip median {np.median(sh):.0f})  motion {mo[s:s+n].mean():.1f}")
