"""platesheet.py out.jpg plates_dir id [id ...] [--locals 0,8,16,...] [--tw 200]
Quick look at retimed or real-time shots straight from their plates: one row per shot, tiles at the given local frames."""
import sys, os, json, subprocess, cv2, numpy as np


def frames(path, idxs, w=1080, h=1920):
    sel = "+".join("eq(n\,%d)" % i for i in sorted(set(idxs)))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "select='%s'" % sel, "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    return dict(zip(sorted(set(idxs)), a))


def row(pdir, idx, sid, locs, tw):
    p = idx[sid]
    if p["kind"] == "src":
        want = [(k, int(round(p["sf"][k + p["hb"]])) - p["s0"]) for k in locs if 0 <= k + p["hb"] < len(p["sf"])]
    else:
        want = [(k, k + p["hb"]) for k in locs if 0 <= k + p["hb"] < p["frames"]]
    fr = frames(os.path.join(pdir, p["file"]), [w for _, w in want])
    tiles = []
    for k, w in want:
        im = cv2.resize(fr[w], (tw, int(tw * 1920 / 1080)), interpolation=cv2.INTER_AREA)
        lab = "%s %d" % (sid, k)
        cv2.putText(im, lab, (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3); cv2.putText(im, lab, (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        tiles.append(im)
    return tiles


if __name__ == "__main__":
    a = sys.argv[1:]
    locs, tw = [0, 8, 16, 19, 21, 23, 25, 27, 29, 33, 40, 48, 56], 200
    if "--locals" in a:
        i = a.index("--locals"); locs = [int(x) for x in a[i + 1].split(",")]; del a[i:i + 2]
    if "--tw" in a:
        i = a.index("--tw"); tw = int(a[i + 1]); del a[i:i + 2]
    out, pdir, ids = a[0], a[1], a[2:]
    idx = json.load(open(os.path.join(pdir, "plates.json")))
    rows = [row(pdir, idx, s, locs, tw) for s in ids]
    n = max(len(r) for r in rows)
    for r in rows:
        while len(r) < n:
            r.append(np.zeros_like(r[0]))
    cv2.imwrite(out, np.vstack([np.hstack(r) for r in rows]), [cv2.IMWRITE_JPEG_QUALITY, 86])
    print(out)
