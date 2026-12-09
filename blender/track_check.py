"""Overlay check for the corner-pin data: warps out/logo_ice_crop.png onto rendered frames with the json corners.
python -I track_check.py <frames_dir> <track.json> <out.jpg> f1,f2,..."""
import sys, json, cv2, numpy as np
d, tj, out, fl = sys.argv[1], sys.argv[2], sys.argv[3], [int(x) for x in sys.argv[4].split(",")]
tr = json.load(open(tj)); crop = cv2.imread("out/logo_ice_crop.png"); mask = cv2.imread("out/logo_ice_mask.png", 0)
h, w = crop.shape[:2]; src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
tiles = []
for f in fl:
    im = cv2.imread("%s/cg2_%04d.png" % (d, f + 1000), cv2.IMREAD_UNCHANGED)
    if im is None:
        im = cv2.imread("%s/cg2_%04d.jpg" % (d, f + 1000))
    if im.dtype == np.uint16: im = (im / 257).astype(np.uint8)
    H, W = im.shape[:2]
    c = np.float32(tr["corners"][tr["frames"].index(f)]) * (W / 1080.0)
    M = cv2.getPerspectiveTransform(src, c)
    edges = cv2.Canny(mask, 50, 150); edges = cv2.dilate(edges, np.ones((3, 3), np.uint8))
    we = cv2.warpPerspective(edges, M, (W, H), flags=cv2.INTER_LINEAR)
    o = im.copy(); o[we > 60] = (0, 255, 0)
    cv2.polylines(o, [np.int32(c)], True, (255, 0, 255), 2, cv2.LINE_AA)
    for i, p in enumerate(c):
        cv2.putText(o, "TL TR BR BL".split()[i], (int(np.clip(p[0], 5, W - 60)), int(np.clip(p[1], 25, H - 8))), cv2.FONT_HERSHEY_SIMPLEX, 0.9 * W / 1080 + 0.3, (255, 0, 255), 2, cv2.LINE_AA)
    cv2.putText(o, str(f), (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3, cv2.LINE_AA)
    tiles.append(cv2.resize(o, (432, 768), interpolation=cv2.INTER_AREA))
cv2.imwrite(out, np.hstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out)
