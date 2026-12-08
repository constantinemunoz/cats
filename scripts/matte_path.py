"""matte_path.py matte.mov plate.mov out_dir [points]

Turns the matte Premiere Pro exported (Object Mask on Opacity, ProRes 4444 with alpha) into the path After Effects' Saber follows:
  out_dir/path.json   one outline per frame, open where the player leaves the picture at the bottom, N points
  out_dir/check.jpg   every frame of the plate with the matte edge and the path drawn on it
The shape is Premiere's; this only reads its edge (no keying, no guessing) and evens out the point spacing.
"""
import json, os, subprocess, sys
import numpy as np, cv2

matte, plate, out = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 150
os.makedirs(out, exist_ok=True)


def read(path, pix, ch, vf=None):
    w, h = [int(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                                           capture_output=True, text=True).stdout.strip().split(",")[:2]]
    cmd = ["ffmpeg", "-v", "error", "-i", path] + (["-vf", vf] if vf else []) + ["-f", "rawvideo", "-pix_fmt", pix, "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.uint8)
    return a.reshape(-1, h, w, ch) if ch > 1 else a.reshape(-1, h, w)


alpha = read(matte, "gray", 1, "alphaextract")
frames = read(plate, "bgr24", 3)
assert len(alpha) == len(frames), f"matte {len(alpha)} frames, plate {len(frames)}"
H, W = alpha.shape[1:]
PAD = 60


def outline(a):
    m = (a > 127).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    m = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)       # the player, not stray specks
    big = cv2.copyMakeBorder(m, 0, PAD, PAD, PAD, cv2.BORDER_REPLICATE)               # carry him past the edges he leaves by
    cs, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32) - [PAD, 0]
    below = c[:, 1] >= H + PAD - 2
    assert below.any(), "the matte does not reach the bottom edge"
    i0 = int(np.argmax(below))
    c = np.roll(c, -i0, axis=0); below = np.roll(below, -i0)
    keep = np.nonzero(~below)[0]
    c = c[keep[0]:keep[-1] + 1]
    if c[0, 0] > c[-1, 0]:
        c = c[::-1]
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    u = np.linspace(0, d[-1], N)
    return np.stack([np.interp(u, d, c[:, 0]), np.interp(u, d, c[:, 1])], 1), m


def smooth(P, s_space=1.3, s_time=0.7):
    def g(n, s):
        x = np.arange(-n, n + 1); k = np.exp(-x * x / (2 * s * s)); return k / k.sum()
    ks, kt = g(4, s_space), g(3, s_time)
    Q = np.pad(P, ((0, 0), (4, 4), (0, 0)), mode="edge")
    Q = np.stack([np.convolve(Q[f, :, a], ks, "valid") for f in range(len(P)) for a in (0, 1)]).reshape(len(P), 2, -1).transpose(0, 2, 1)
    R = np.pad(Q, ((3, 3), (0, 0), (0, 0)), mode="edge")
    return np.stack([sum(kt[j] * R[f + j] for j in range(7)) for f in range(len(P))])


raw, masks = zip(*[outline(a) for a in alpha])
Pth = smooth(np.stack(raw))
json.dump({"w": W, "h": H, "n": N, "source": "Premiere Pro Object Mask", "frames": [[[round(float(x), 2), round(float(y), 2)] for x, y in p] for p in Pth]},
          open(os.path.join(out, "path.json"), "w"))
tiles = []
for k, (img, a, p) in enumerate(zip(frames, alpha, Pth)):
    v = (img.astype(np.float32) * (0.35 + 0.65 * (a[..., None] / 255.0))).astype(np.uint8)
    cv2.polylines(v, [p.astype(np.int32)], False, (60, 220, 255), 3, cv2.LINE_AA)
    cv2.putText(v, str(k), (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 255, 255), 5)
    tiles.append(cv2.resize(v, (W // 4, H // 4), interpolation=cv2.INTER_AREA))
while len(tiles) % 7:
    tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(os.path.join(out, "check.jpg"), np.concatenate([np.concatenate(tiles[i:i + 7], 1) for i in range(0, len(tiles), 7)], 0), [cv2.IMWRITE_JPEG_QUALITY, 88])
print("frames", len(frames), "points", N, "coverage per frame (% of picture):", [round(float(m.mean()) * 100, 1) for m in masks])
