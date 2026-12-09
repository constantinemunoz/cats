"""crop.py out.jpg dir x0 y0 x1 y1 scale f1,f2,...   side-by-side crops of TIFF frames"""
import sys, os, cv2, numpy as np
out, d = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); sc = float(sys.argv[7]); fr = [int(v) for v in sys.argv[8].split(",")]
ims = []
for f in fr:
    im = cv2.imread(os.path.join(d, "m_%05d.tif" % f), cv2.IMREAD_UNCHANGED)
    if im.dtype == np.uint16: im = (im / 257.0).astype(np.uint8)
    c = cv2.resize(im[y0:y1, x0:x1, :3], None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    cv2.putText(c, str(f), (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2); ims.append(c)
cv2.imwrite(out, np.hstack(ims), [cv2.IMWRITE_JPEG_QUALITY, 85])
