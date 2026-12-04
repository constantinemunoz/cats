"""camflow.py spec [spec ...]   spec = CLIP@t0-t1
Estimates the camera's own motion in the upright frame with phase correlation on
consecutive frames (dominant translation = background = camera pan).
Reports pan speed in % of frame width per second (+ = camera panning right,
i.e. background moving left), vertical tilt, and jitter.
"""
import sys, subprocess, json
import numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from render import src_path

W, H = 216, 384


def flow(spec):
    clip, rng = spec.split("@")
    a, b = map(float, rng.split("-"))
    vf = ("transpose=2," if clip.startswith("CON_") else "") + f"fps=30,scale={W}:{H},format=gray"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src_path(clip),
                        "-vf", vf, "-f", "rawvideo", "-"], capture_output=True)
    n = len(r.stdout) // (W * H)
    fr = np.frombuffer(r.stdout[:n * W * H], np.uint8).reshape(n, H, W).astype(np.float32)
    win = cv2.createHanningWindow((W, H), cv2.CV_32F)
    dx, dy = [], []
    for i in range(1, n):
        (sx, sy), resp = cv2.phaseCorrelate(fr[i - 1], fr[i], win)
        dx.append(sx); dy.append(sy)
    dx = np.array(dx); dy = np.array(dy)
    # camera pans right -> image content moves left -> negative dx
    pan = -np.median(dx) / W * 30 * 100
    tilt = -np.median(dy) / H * 30 * 100
    jit = float(np.std(dx) + np.std(dy))
    return clip, a, b, pan, tilt, jit


specs = sys.argv[1:]
with ThreadPoolExecutor(8) as ex:
    for clip, a, b, pan, tilt, jit in ex.map(flow, specs):
        kind = "STATIC" if abs(pan) < 4 and abs(tilt) < 4 and jit < 1.2 else ("PAN R" if pan > 4 else "PAN L" if pan < -4 else "moving")
        print(f"{clip}@{a}-{b}: pan {pan:+6.1f}%/s  tilt {tilt:+6.1f}%/s  jitter {jit:4.2f}  -> {kind}")
