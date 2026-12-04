import json, glob, os, sys
import numpy as np
S = sys.argv[1]
res = []
for f in sorted(glob.glob(os.path.join(S, "metrics", "*.json"))):
    d = json.load(open(f))
    m = np.array(d["motion"]); sh = np.array(d["sharp"][1:])
    if len(m) < 30: continue
    med = np.median(m)
    hot = m > max(14, 4 * med)
    i = 0
    while i < len(m):
        if hot[i]:
            j = i
            while j < len(m) and hot[j]: j += 1
            L = j - i
            pre = m[max(0, i - 15):i]; post = m[j:j + 15]
            if 2 <= L <= 14 and len(pre) > 5 and len(post) > 5 and pre.mean() < 2.5 * med + 3 and post.mean() < 2.5 * med + 3:
                res.append((d["name"], round(i / 30, 2), round(j / 30, 2), round(float(m[i:j].max()), 1), round(float(med), 1)))
            i = j
        else:
            i += 1
for r in res: print(*r)
print(len(res), "candidate whips")
