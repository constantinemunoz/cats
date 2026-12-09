"""pick.py out.jpg dir f1,f2,... [tile_w] [cols]  labelled sheet of chosen TIFF frames (m_#####.tif)"""
import sys, os, cv2, numpy as np
out, d, fr = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(",")]
tw = int(sys.argv[4]) if len(sys.argv) > 4 else 360; cols = int(sys.argv[5]) if len(sys.argv) > 5 else 4
tiles = []
for f in fr:
    im = cv2.imread(os.path.join(d, "m_%05d.tif" % f), cv2.IMREAD_UNCHANGED)
    if im is None: continue
    if im.dtype == np.uint16: im = (im / 257.0).astype(np.uint8)
    im = cv2.resize(im[:, :, :3], (tw, int(round(im.shape[0] * tw / im.shape[1]))), interpolation=cv2.INTER_AREA)
    cv2.putText(im, str(f), (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4); cv2.putText(im, str(f), (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
    tiles.append(im)
while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(out, len(tiles))
