"""fsheet.py out.jpg cols tile_w file file ...   contact sheet of full frames, labelled with the frame number in the file name"""
import sys, re, cv2, numpy as np
out, cols, tw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
files = sys.argv[4:]
files.sort(key=lambda f: int(re.findall(r"(\d+)\.\w+$", f)[0]))
tiles = []
for f in files:
    im = cv2.imread(f)
    th = round(im.shape[0] * tw / im.shape[1])
    im = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
    n = str(int(re.findall(r"(\d+)\.\w+$", f)[0]))
    cv2.putText(im, n, (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 5); cv2.putText(im, n, (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
    tiles.append(im)
while len(tiles) % cols: tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(out, np.vstack([np.hstack(tiles[r:r + cols]) for r in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
