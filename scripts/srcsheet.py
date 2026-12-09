"""srcsheet.py out.jpg clip t0 dur fps zoom cx cy [cols] [tile_w]   contact sheet of a source clip at a given crop, each tile labelled with its source time"""
import subprocess, sys, os
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src5 import src_path, crop_box


def sheet(out, clip, t0, dur, fps, z, cx, cy, cols=14, tw=180):
    th = tw * 16 // 9
    x0, y0, cw, ch = crop_box(clip, z, cx, cy)
    vf = ("transpose=2," if clip.startswith("CON_") else "") + f"crop={int(cw)}:{int(ch)}:{int(x0)}:{int(y0)},scale={tw}:{th},fps={fps}"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", src_path(clip), "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    a = np.frombuffer(r.stdout, np.uint8)
    n = len(a) // (tw * th * 3)
    a = a[:n * tw * th * 3].reshape(n, th, tw, 3).copy()
    for i in range(n):
        s = f"{t0 + i / fps:.2f}"
        cv2.putText(a[i], s, (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3); cv2.putText(a[i], s, (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    rows = []
    for i in range(0, n, cols):
        row = list(a[i:i + cols])
        while len(row) < cols:
            row.append(np.zeros((th, tw, 3), np.uint8))
        rows.append(np.hstack(row))
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(out, n, "tiles")


if __name__ == "__main__":
    a = sys.argv
    sheet(a[1], a[2], float(a[3]), float(a[4]), float(a[5]), float(a[6]), float(a[7]), float(a[8]), int(a[9]) if len(a) > 9 else 14, int(a[10]) if len(a) > 10 else 180)
