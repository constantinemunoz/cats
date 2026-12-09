"""Contact sheet: python -I sheet.py <folder> <out.jpg> [cols] [thumb_w] [step] ; labels = local frame numbers (file number - 1000)"""
import sys, os, glob, re
import cv2, numpy as np
folder, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 12
tw = int(sys.argv[4]) if len(sys.argv) > 4 else 216
step = int(sys.argv[5]) if len(sys.argv) > 5 else 1
files = sorted(f for f in glob.glob(os.path.join(folder, "*")) if re.search(r"_\d{4}\.(png|jpg)$", f))
files = files[::step]
tiles = []
for f in files:
    im = cv2.imread(f, cv2.IMREAD_UNCHANGED)
    if im.dtype == np.uint16:
        im = (im / 257).astype(np.uint8)
    im = im[..., :3]
    th = int(round(im.shape[0] * tw / im.shape[1]))
    im = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
    n = int(re.search(r"_(\d{4})\.", os.path.basename(f)).group(1)) - 1000
    lab = "%d" % n
    fs = tw / 216 * 0.75
    cv2.putText(im, lab, (6, int(26 * tw / 216)), cv2.FONT_HERSHEY_SIMPLEX, fs, (0, 0, 0), max(3, int(4 * fs)), cv2.LINE_AA)
    cv2.putText(im, lab, (6, int(26 * tw / 216)), cv2.FONT_HERSHEY_SIMPLEX, fs, (60, 255, 255), max(1, int(2 * fs)), cv2.LINE_AA)
    tiles.append(im)
rows = []
for i in range(0, len(tiles), cols):
    row = tiles[i:i + cols]
    while len(row) < cols:
        row.append(np.zeros_like(tiles[0]))
    rows.append(np.hstack(row))
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(out, len(tiles), "tiles")
