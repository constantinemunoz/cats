"""cmp_renders.py dirA dirB [threshold]   per-frame mean abs difference (0..255, 270 px wide) of two TIFF renders; ranges above threshold"""
import os, sys
import cv2, numpy as np

a, b = sys.argv[1], sys.argv[2]
thr = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0


def load(d, f):
    im = cv2.imread(os.path.join(d, "m_%05d.tif" % f), cv2.IMREAD_UNCHANGED)
    im = im[:, :, :3].astype(np.float32) / (257.0 if im.dtype == np.uint16 else 1.0)
    return cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA)


d = []
for f in range(945):
    d.append(float(np.abs(load(a, f) - load(b, f)).mean()))
d = np.array(d)
print("median %.3f  max %.2f at %d" % (np.median(d), d.max(), d.argmax()))
runs, cur = [], None
for f in range(945):
    if d[f] > thr:
        if cur and f == cur[1] + 1:
            cur[1] = f; cur[2] = max(cur[2], d[f])
        else:
            cur = [f, f, d[f]]; runs.append(cur)
for r in runs:
    print("%d-%d  max %.2f" % (r[0], r[1], r[2]))
