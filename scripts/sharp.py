"""sharp.py out.jpg CLIP@t0-t1:zoom:cx:cy ...   sharpness of every source frame in the range (inside the subject), strip of the frames."""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render6 as R, fx6, grade5 as G
from src5 import tile

rows = []
for spec in sys.argv[2:]:
    clip, rest = spec.split("@")
    clip = clip if "_" in clip else "CON_" + clip
    p = rest.split(":")
    t0, t1 = [float(x) for x in p[0].split("-")]
    z, cx, cy = float(p[1]), float(p[2]), float(p[3])
    f = tile(clip, (t0 + t1) / 2, z, cx, cy, 270, 480).astype(np.float32) / 255
    g = G.solve_base([f]); G.solve_red([f], g)
    s = R.Shot6(dict(src=clip, **{"in": t0}, zoom=z, cx=cx, cy=cy, speed=0.5, f0=0, f1=1, g=g))      # 0.5x = every source frame
    n = int(round((t1 - t0) * s.fps))
    out = []
    for k in range(n):
        img = s.base(k)
        m = fx6.subject_matte(img, keep="big", grow=0, feather=0) > 0.5
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
        lap = cv2.Laplacian(cv2.GaussianBlur(gray, (0, 0), 1.0), cv2.CV_32F)
        sh = float(np.abs(lap)[m].mean()) if m.sum() > 2000 else 0.0
        out.append((sh, s.src_time(k), float(m.mean()), cv2.resize(img, (216, 384), interpolation=cv2.INTER_AREA)))
    s.close()
    print(spec, " ".join(f"{t:.3f}:{sh:.1f}" for sh, t, a, _ in out))
    step = max(1, len(out) // 12)
    row = []
    for sh, t, a, im in out[::step][:12]:
        im = im.copy()
        for col, th in (((0, 0, 0), 4), ((255, 255, 0), 2)):
            cv2.putText(im, f"{t:.2f} s{sh:.1f}", (4, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, col, th)
        row.append(im)
    while len(row) < 12:
        row.append(np.zeros_like(row[0]))
    rows.append(np.hstack(row))
cv2.imwrite(sys.argv[1], cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 86])
