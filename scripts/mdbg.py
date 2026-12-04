"""mdbg.py edl.json out.jpg mode shot:f[,f...] ...   automatic matte check: frame | matte | cut-out, per frame.
mode: echo | roto  (the two fallback mattes the renderer uses)"""
import sys, json
import numpy as np, cv2
sys.path.insert(0, __import__("os").path.dirname(__file__))
import render6 as R6, fx6
from render5 import FPS
edl = json.load(open(sys.argv[1]))
out, mode = sys.argv[2], sys.argv[3]
f0s, T = [], 0
for d in edl["shots"]:
    f0s.append(d.get("f0", T)); T = f0s[-1] + d.get("frames", 0)
tiles = []
for a in sys.argv[4:]:
    i, fs = a.split(":")
    sh = R6.Shot6(edl["shots"][int(i)], edl["shots"][int(i)].get("f0"))
    for f in [int(x) for x in fs.split(",")]:
        img = sh.base(f).copy()
        if mode == "echo":
            m = fx6.subject_matte(img, close=41, grow=5, feather=3.5, keep="red", vclose=70)
        else:
            m = fx6.subject_matte(img, close=41, grow=6, feather=4, keep=sh.d.get("mkeep", "players"), vclose=70)
        cut = (img * m[..., None] + np.array([40, 200, 60]) * (1 - m[..., None])).astype(np.uint8)
        t = np.concatenate([img, cut], 1)
        t = cv2.resize(t, (540, 480), interpolation=cv2.INTER_AREA)
        cv2.putText(t, f"s{i} f{f}", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        tiles.append(t)
    sh.close()
rows = [np.concatenate(tiles[k:k + 5] + [np.zeros_like(tiles[0])] * (5 - len(tiles[k:k + 5])), 1) for k in range(0, len(tiles), 5)]
cv2.imwrite(out, cv2.cvtColor(np.concatenate(rows, 0), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
print("wrote", out)
