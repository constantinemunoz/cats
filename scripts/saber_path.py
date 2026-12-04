"""saber_path.py frames_dir out_dir [hand_matte_dir]

Prepares the After Effects (Saber) shot from its graded frames:
  out_dir/path.json   one outline per frame: the player's silhouette, open where he leaves the picture at the bottom,
                      N points, smoothed along the outline and over time so it glides instead of crawling
  out_dir/check.jpg   every frame with its outline and the pool of light the comp puts on him, to look at
Nothing is cut out with this: the outline is the Saber's path, and (feathered wide) the shape of a soft pool of light.
A hand-made matte (white player on black, same frame count, PNGs in hand_matte_dir) replaces the automatic silhouette.
"""
import glob, json, os, sys
import numpy as np, cv2

src, out = sys.argv[1], sys.argv[2]
hand = sys.argv[3] if len(sys.argv) > 3 else None
N = 110
files = sorted(glob.glob(os.path.join(src, "f_*.png")))
os.makedirs(out, exist_ok=True)
LEAD_IN = 4            # the first frames are smeared by the camera move: their outline is the first clean one, moved with the player
LUMA = np.array([0.114, 0.587, 0.299], np.float32)          # BGR


def ice_like(f):
    """1 on ice (bright, colourless), 0 on anything a player wears."""
    mx, mn = f.max(2), f.min(2)
    sat = (mx - mn) / (mx + 1e-4)
    y = f @ LUMA
    return np.clip((y - 0.50) / 0.18, 0, 1) * np.clip((0.24 - sat) / 0.10, 0, 1)


def silhouette(img):
    """Binary silhouette at half size: the red player, white bands bridged, holes filled."""
    h2, w2 = img.shape[0] // 2, img.shape[1] // 2
    s = cv2.resize(img, (w2, h2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    solid = (ice_like(s) < 0.5).astype(np.uint8)
    solid = cv2.morphologyEx(solid, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    m = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29)))
    b, g, r = s[..., 0], s[..., 1], s[..., 2]
    red = (r > 0.22) & (r > 1.45 * g) & (r > 1.45 * b)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    best = max(range(1, n), key=lambda i: int(red[lab == i].sum()) * (2 if st[i, cv2.CC_STAT_TOP] + st[i, cv2.CC_STAT_HEIGHT] >= h2 - 2 else 1))
    m = (lab == best).astype(np.uint8)
    pad = cv2.copyMakeBorder(1 - m, 1, 0, 1, 1, cv2.BORDER_CONSTANT, value=1)       # open at the bottom: he leaves the frame there
    pad = cv2.copyMakeBorder(pad, 0, 1, 0, 0, cv2.BORDER_CONSTANT, value=0)
    cv2.floodFill(pad, np.zeros((pad.shape[0] + 2, pad.shape[1] + 2), np.uint8), (0, 0), 2)
    m = (pad[1:-1, 1:-1] != 2).astype(np.uint8)
    return m, solid


def outline(m):
    """Open outline of the silhouette from where it meets the bottom edge on the left to where it does on the right, N points, full-size coordinates."""
    h2, w2 = m.shape
    big = cv2.copyMakeBorder(m, 0, 40, 40, 40, cv2.BORDER_REPLICATE)                # carry him past the edges he leaves by
    cs, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32) - [40, 0]
    below = c[:, 1] >= h2 + 38
    i0 = int(np.argmax(below))                                                     # rotate so the run along the bottom is at the end
    c = np.roll(c, -i0, axis=0); below = np.roll(below, -i0)
    keep = np.nonzero(~below)[0]
    c = c[keep[0]:keep[-1] + 1]
    if c[0, 0] > c[-1, 0]:
        c = c[::-1]                                                                # always left foot of the outline first
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    u = np.linspace(0, d[-1], N)
    return np.stack([np.interp(u, d, c[:, 0]), np.interp(u, d, c[:, 1])], 1) * 2 + 1


def smooth(P, s_space=2.2, s_time=1.3):
    """P: frames x N x 2."""
    def g(n, s):
        x = np.arange(-n, n + 1); k = np.exp(-x * x / (2 * s * s)); return k / k.sum()
    ks = g(6, s_space); kt = g(4, s_time)
    Q = np.pad(P, ((0, 0), (6, 6), (0, 0)), mode="edge")
    Q = np.stack([np.convolve(Q[f, :, a], ks, "valid") for f in range(len(P)) for a in (0, 1)]).reshape(len(P), 2, -1).transpose(0, 2, 1)
    R = np.pad(Q, ((4, 4), (0, 0), (0, 0)), mode="edge")
    return np.stack([sum(kt[j] * R[f + j] for j in range(9)) for f in range(len(P))])


frames = [cv2.imread(f) for f in files]
H, W = frames[0].shape[:2]
sil, sol = zip(*[silhouette(f) for f in frames])
if hand:
    hf = sorted(glob.glob(os.path.join(hand, "*.png")))
    assert len(hf) == len(frames), f"hand-made matte: {len(hf)} frames, need {len(frames)}"
    sil = [(cv2.resize(cv2.imread(f, cv2.IMREAD_GRAYSCALE), (W // 2, H // 2), interpolation=cv2.INTER_AREA) > 127).astype(np.uint8) for f in hf]
raw = [outline(m) for m in sil]
if not hand:
    def centre(img):
        b, g, r = [img[..., i].astype(np.float32) for i in range(3)]
        ys, xs = np.nonzero((r > 56) & (r > 1.45 * g) & (r > 1.45 * b))
        return np.array([np.median(xs), np.median(ys)], np.float32)
    c = [centre(f) for f in frames[:LEAD_IN + 1]]
    for k in range(LEAD_IN):
        raw[k] = raw[LEAD_IN] + (c[k] - c[LEAD_IN])
P = smooth(np.stack(raw))
json.dump({"w": W, "h": H, "n": N, "frames": [[[round(float(x), 2), round(float(y), 2)] for x, y in p] for p in P]}, open(os.path.join(out, "path.json"), "w"))

tiles = []
for k, (img, p) in enumerate(zip(frames, P)):
    poly = np.r_[p, [[p[-1, 0], H + 300], [p[0, 0], H + 300]]].astype(np.int32)
    inside = np.zeros((H, W), np.float32); cv2.fillPoly(inside, [poly], 1.0)
    pool = cv2.GaussianBlur(inside, (0, 0), 45)
    v = (img.astype(np.float32) * (0.2 + 0.5 * pool[..., None])).astype(np.uint8)
    cv2.polylines(v, [p.astype(np.int32)], False, (255, 220, 60), 4, cv2.LINE_AA)
    cv2.putText(v, str(k), (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 255, 255), 5)
    tiles.append(cv2.resize(v, (W // 4, H // 4), interpolation=cv2.INTER_AREA))
while len(tiles) % 7:
    tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(os.path.join(out, "check.jpg"), np.concatenate([np.concatenate(tiles[i:i + 7], 1) for i in range(0, len(tiles), 7)], 0), [cv2.IMWRITE_JPEG_QUALITY, 90])
print("frames", len(frames), "points", N, "->", out)
