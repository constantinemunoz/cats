"""sheet.py out.jpg cols scale file file ...   contact sheet of image files (frames of a sequence), labelled with their file number"""
import sys, re, cv2, numpy as np
out, cols, sc = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
tiles = []
for p in sys.argv[4:]:
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    im = cv2.resize(im, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    n = re.findall(r"(\d+)\D*$", p)
    cv2.putText(im, n[-1].lstrip("0") or "0", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 3)
    tiles.append(im)
while len(tiles) % cols:
    tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(out, np.concatenate([np.concatenate(tiles[i:i + cols], 1) for i in range(0, len(tiles), cols)], 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
