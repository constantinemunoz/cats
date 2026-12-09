"""tifsheet.py out.jpg dir prefix f0 f1 [step] [cols] [tile_w]   contact sheet of After Effects TIFF frames (prefix_#####.tif), labelled with the frame number"""
import sys, os, glob, cv2, numpy as np


def load(path, tw):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        return None
    if im.dtype == np.uint16:
        im = (im / 257.0).astype(np.uint8)
    im = im[:, :, :3]
    h = int(round(im.shape[0] * tw / im.shape[1]))
    return cv2.resize(im, (tw, h), interpolation=cv2.INTER_AREA)


def sheet(out, d, prefix, f0, f1, step=1, cols=12, tw=200):
    tiles = []
    for f in range(f0, f1, step):
        g = glob.glob(os.path.join(d, "%s*_%05d.tif" % (prefix, f)))
        im = load(g[0], tw) if g else None
        if im is None:
            continue
        cv2.putText(im, str(f), (4, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(im, str(f), (4, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1)
        tiles.append(im)
    if not tiles:
        print("no frames"); return
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(out, len(tiles), "tiles")


if __name__ == "__main__":
    a = sys.argv
    sheet(a[1], a[2], a[3], int(a[4]), int(a[5]), int(a[6]) if len(a) > 6 else 1, int(a[7]) if len(a) > 7 else 12, int(a[8]) if len(a) > 8 else 200)
