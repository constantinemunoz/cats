"""final_checks.py tif_dir movie.mov   checks of the finished v9 picture, by script:
  - frame count of the movie (945)
  - consecutive identical frames in the TIFF render (mean abs difference below a threshold), listed with the shot
  - huddle 401-457 against edit/v8/conform.mov: per frame a per-channel gain/offset fit (the v9 look sits on top),
    then the residual; also which conform frame matches best (must be the same frame: the ramp is untouched)
"""
import json, os, subprocess, sys
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
tif_dir, movie = sys.argv[1], sys.argv[2]
edl = json.load(open(os.path.join(ROOT, "edit", "edl_v9.json")))
NF = edl["total"]


def shot_at(f):
    for s in edl["shots"]:
        if not s.get("role") and not s.get("alt_of") and s["f0"] <= f < s["f1"]:
            return s["id"]
    return "?"


def tif(f, w=270):
    im = cv2.imread(os.path.join(tif_dir, "m_%05d.tif" % f), cv2.IMREAD_UNCHANGED)
    if im is None:
        return None
    im = im[:, :, :3].astype(np.float32) / (257.0 if im.dtype == np.uint16 else 1.0)
    return cv2.resize(im, (w, int(w * 16 / 9)), interpolation=cv2.INTER_AREA)


rep = {}
n = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
                        "-of", "csv=p=0", movie], capture_output=True, text=True).stdout.strip().strip(",") or 0)
rep["movie_frames"] = n
missing = [f for f in range(NF) if not os.path.exists(os.path.join(tif_dir, "m_%05d.tif" % f))]
rep["missing_tifs"] = missing

# consecutive identical frames (the fade's last frames are black by design)
dups, prev, diffs = [], None, []
for f in range(NF):
    cur = tif(f)
    if prev is not None and cur is not None:
        d = float(np.abs(cur - prev).mean())
        diffs.append(d)
        if d < 0.35:
            dups.append([f - 1, f, round(d, 3), shot_at(f), "black" if cur.mean() < 3 else ""])
    prev = cur
rep["identical_pairs"] = dups

# huddle against the v8 conform
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "edit", "v8", "conform.mov"), "-vf",
                      "select='between(n" + chr(92) + ",398" + chr(92) + ",460)',scale=270:480", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                     capture_output=True).stdout
C = np.frombuffer(raw, np.uint8).reshape(-1, 480, 270, 3).astype(np.float32)   # conform frames 398..460


def fit_err(a, b):
    """residual after fitting a to b per channel with gain + offset (0..255 scale)"""
    e = 0
    for ch in range(3):
        x, y = a[..., ch].ravel(), b[..., ch].ravel()
        A = np.stack([x, np.ones_like(x)], 1)
        k, *_ = np.linalg.lstsq(A, y, rcond=None)
        e += np.abs(A @ k - y).mean()
    return e / 3


hud = []
for f in range(401, 458):
    v = tif(f)
    errs = {o: fit_err(C[f - 398 + o], v) for o in (-1, 0, 1)}
    best = min(errs, key=errs.get)
    hud.append([f, round(float(errs[0]), 2), int(best)])
rep["huddle_max_err"] = max(h[1] for h in hud)
rep["huddle_mean_err"] = round(float(np.mean([h[1] for h in hud])), 2)
rep["huddle_offsets_not_zero"] = [h for h in hud if h[2] != 0]
print(json.dumps(rep, indent=1))
