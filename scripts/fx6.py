"""v6 effects. Everything works on graded 1080x1920 RGB uint8 frames.
The white rink is the key: anything that is not ice is the subject, so a matte comes straight from the picture.
  subject_matte   players (and boards) vs ice, cleaned, filled, feathered
  impact_frame    two-tone impact frames (negative / ink with speed lines), jersey red kept
  Parallax        freeze frame split into subject + clean ice plate, moved as two layers in depth (2.5D camera push)
  shake_rgb       decaying shake with a red/blue split
  echo            clone trail of the subject from earlier frames
  roto_mix        roto fade between two rink shots: the players cross over on the shared white ice
"""
import math
import numpy as np, cv2

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
H, W = 1920, 1080


def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ice_likeness(f):
    """f float RGB 0..1 -> 1 where the pixel is rink ice (bright, colourless), 0 on players/boards."""
    luma = f @ LUMA
    chroma = f.max(2) - f.min(2)
    return sstep(luma, 0.60, 0.76) * (1 - sstep(chroma, 0.09, 0.19))


def subject_matte(img, close=31, grow=8, feather=7, roi=None, min_area=0.004, keep=None, vclose=0, reach=0.22):
    """Matte of everything that is not ice. Worked out at half size, returned at full size (float32 0..1).
    close: bridges white jersey bands/socks to the body; grow: loosens the edge (white on white hides it);
    roi (x0,y0,x1,y1 fractions): ignore everything outside; keep='big' keeps only the largest blob,
    keep='noboard' drops blobs that hang from the top edge (boards, glass)."""
    h2, w2 = img.shape[0] // 2, img.shape[1] // 2
    s = cv2.resize(img, (w2, h2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    m = ((1 - ice_likeness(s)) > 0.5).astype(np.uint8)
    if roi:
        z = np.zeros_like(m)
        y0, y1, x0, x1 = int(roi[1] * h2), int(roi[3] * h2), int(roi[0] * w2), int(roi[2] * w2)
        z[y0:y1, x0:x1] = m[y0:y1, x0:x1]; m = z
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    raw = None
    if keep == "players":                        # the yellow kick plate runs along the foot of the boards:
        yel = (s[..., 0] > 0.55) & (s[..., 1] > 0.42) & (s[..., 2] < 0.62 * s[..., 0]) & (s[..., 1] > 0.6 * s[..., 0])
        rows = np.nonzero(yel[:int(h2 * 0.6)].mean(1) > 0.4)[0]           # everything from there up is not a player
        if len(rows):
            m[:rows.max() + 9] = 0
    raw = m.copy()
    k = max(3, close // 2) | 1
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    if vclose:                                   # tall thin closing: joins a leg across its white sock band
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (5, (vclose // 2) | 1)))
    # fill holes: whatever the border flood cannot reach is inside the subject
    ff = np.zeros((h2 + 2, w2 + 2), np.uint8)
    inv = (1 - m).astype(np.uint8)
    pad = cv2.copyMakeBorder(inv, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=1)
    cv2.floodFill(pad, np.zeros((h2 + 4, w2 + 4), np.uint8), (0, 0), 2)
    m = (pad[1:-1, 1:-1] != 2).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    out = np.zeros_like(m)
    comps = [(st[i, cv2.CC_STAT_AREA], i) for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= min_area * h2 * w2]
    if keep in ("noboard", "players"):
        comps = [(a, i) for a, i in comps if not (st[i, cv2.CC_STAT_TOP] <= 1 and st[i, cv2.CC_STAT_WIDTH] > 0.5 * w2)]
    if keep == "big" and comps:
        comps = [max(comps)]
    if keep == "red" and comps:                  # the skater in red only: grown outward from his jersey red
        red = ((s[..., 0] > 0.22) & (s[..., 0] > 1.45 * s[..., 1]) & (s[..., 0] > 1.45 * s[..., 2])).astype(np.uint8)
        red = cv2.morphologyEx(red, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
        cnt = {i: int(red[lab == i].sum()) for _, i in comps}
        best = max(cnt, key=cnt.get)
        bx0, bx1 = st[best, cv2.CC_STAT_LEFT], st[best, cv2.CC_STAT_LEFT] + st[best, cv2.CC_STAT_WIDTH]
        ids = [i for _, i in comps if i == best or (cnt[i] > 0.04 * cnt[best] and st[i, cv2.CC_STAT_LEFT] < bx1
                                                    and st[i, cv2.CC_STAT_LEFT] + st[i, cv2.CC_STAT_WIDTH] > bx0)]
        blob = np.isin(lab, ids)
        ys = np.nonzero((red & (lab == best)).any(1))[0]
        comps = []
        if len(ys):
            hb = np.nonzero(blob.any(1))[0].max() - ys.min()
            mx, mn = s.max(2), s.min(2)
            luma = s @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            green = (s[..., 1] > 1.12 * s[..., 0]) & (s[..., 1] > 1.04 * s[..., 2]) & (mx - mn > 0.06)
            pale = (mx - mn < 0.25 * mx) & (luma > 0.33)
            # his own gear (navy, skin, gold) carries the growth; white is crossed slowly (his cuffs and sock bands are
            # narrow, an opponent's white jersey is not); green stops it (only the other team wears green)
            solid = cv2.morphologyEx(((raw > 0) & ~green & ~pale).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
            soft = (blob & ~green).astype(np.uint8) | solid
            g = (red & blob).astype(np.uint8)
            k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            for it in range(int(reach * hb)):
                g |= cv2.dilate(g, k3) & (soft if it % 4 == 3 else solid)
            kc = int(0.07 * hb) | 1
            g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kc, kc)))
            pad = cv2.copyMakeBorder(1 - g, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=1)
            cv2.floodFill(pad, np.zeros((h2 + 4, w2 + 4), np.uint8), (0, 0), 2)
            out = (pad[1:-1, 1:-1] != 2).astype(np.uint8)
    for _, i in comps:
        out[lab == i] = 1
    if grow:
        g = (grow // 2) * 2 + 1
        out = cv2.dilate(out, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (g, g)))
    m = cv2.resize(out.astype(np.float32), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    if feather:
        m = cv2.GaussianBlur(m, (0, 0), feather)
    return np.clip(m, 0, 1)


# ---------------------------------------------------------------- impact frames
def _speed_lines(center, seed, n=90, r_in=(0.30, 0.62), width=(0.25, 1.5)):
    rng = np.random.RandomState(seed)
    bins = 4096
    rin = np.full(bins, 9.0, np.float32)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi); w = math.radians(rng.uniform(*width)); r0 = rng.uniform(*r_in)
        i0, i1 = int((a - w) / (2 * math.pi) * bins), int((a + w) / (2 * math.pi) * bins)
        for i in range(i0, i1 + 1):
            rin[i % bins] = min(rin[i % bins], r0)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx, dy = xx - center[0] * W, yy - center[1] * H
    r = np.sqrt(dx * dx + dy * dy) / (0.5 * math.hypot(W, H))
    th = ((np.arctan2(dy, dx) % (2 * math.pi)) / (2 * math.pi) * bins).astype(np.int32) % bins
    m = (r > rin[th]).astype(np.float32)
    return cv2.GaussianBlur(m, (0, 0), 1.0)


def _zoom(img, s, center, shift=(0, 0)):
    cx, cy = center[0] * W, center[1] * H
    M = np.array([[s, 0, cx - s * cx + shift[0]], [0, s, cy - s * cy + shift[1]]], np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def board_mask(img):
    """1 on boards / glass / stands (non-ice that hangs from the top edge)."""
    return np.clip(subject_matte(img, grow=0, feather=2) - subject_matte(img, grow=6, feather=2, keep="noboard"), 0, 1)


def impact_frame(img, style, center=(0.5, 0.5), seed=1, zoom=1.06, boards=True, matte=None, to=None):
    """style 'neg': the rink goes black, the players turn to white ink, the jersey red stays red.
    style 'ink': white rink, black ink players, red jerseys, speed lines running into the hit.
    matte (optional, float 0..1): the subject. Everything outside it becomes plain background."""
    shift = (0, 0) if to is None else ((to[0] - center[0]) * W, (to[1] - center[1]) * H)     # the subject moves to `to`
    img = _zoom(img, zoom, center, shift)
    if to is not None:
        center = to
    f = img.astype(np.float32) / 255
    if matte is not None:
        sub = np.clip(_zoom(matte.astype(np.float32), zoom, (center[0] - shift[0] / W, center[1] - shift[1] / H), shift), 0, 1)[..., None]
        luma = cv2.GaussianBlur(f @ LUMA, (0, 0), 1.2)
        red = sstep(f[..., 0] - np.maximum(f[..., 1], f[..., 2]), 0.16, 0.30)[..., None]
        RED = np.array([0.93, 0.07, 0.13], np.float32)
        if style == "neg":
            v = (1 - sstep(luma, 0.36, 0.50))[..., None] * np.ones(3, np.float32)
            out = (v * (1 - red) + RED * red) * sub
        else:
            v = sstep(luma, 0.34, 0.48)[..., None] * np.ones(3, np.float32)
            out = (v * (1 - red) + RED * red) * sub + (1 - sub)
            out = out * (1 - (_speed_lines(center, seed)[..., None] * (1 - sub)))
        return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)
    bd = board_mask(img)[..., None] if boards else 0.0
    luma = cv2.GaussianBlur(f @ LUMA, (0, 0), 1.2)
    red = sstep(f[..., 0] - np.maximum(f[..., 1], f[..., 2]), 0.16, 0.30)
    RED = np.array([0.93, 0.07, 0.13], np.float32)
    if style == "neg":
        v = 1 - sstep(luma, 0.36, 0.50)                     # darks -> white, lights (ice, white trim) -> black
        v = v * (1 - ice_likeness(f) * 0.0)
        out = v[..., None] * np.ones(3, np.float32)
        out = out * (1 - red[..., None]) + RED * red[..., None]
        out = out * (1 - bd)
    else:
        v = sstep(luma, 0.34, 0.48)                         # darks -> black ink on white
        out = v[..., None] * np.ones(3, np.float32)
        out = out * (1 - red[..., None]) + RED * red[..., None]
        out = out * (1 - bd) + bd
        lines = _speed_lines(center, seed)
        keep = np.maximum(sstep(ice_likeness(f), 0.3, 0.7), bd[..., 0] if boards else 0)   # lines over the rink, never over a player
        out = out * (1 - (lines * keep)[..., None])
    return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


def shake_rgb(img, amp, split, angle=0.6, zoom=1.03):
    """amp: shake in px along `angle`; split: red/blue offset in px."""
    dx, dy = amp * math.cos(angle), amp * math.sin(angle)
    base = _zoom(img, zoom, (0.5, 0.5), (dx, dy))
    if split < 0.5:
        return base
    out = base.copy()
    out[..., 0] = _zoom(img[..., 0], zoom, (0.5, 0.5), (dx + split, dy))
    out[..., 2] = _zoom(img[..., 2], zoom, (0.5, 0.5), (dx - split, dy))
    return out


# ---------------------------------------------------------------- 2.5D parallax
class Parallax:
    """Freeze frame as two layers in depth. The subject is cut off the ice, the ice behind it is rebuilt, and a virtual
    camera pushes in: the subject grows faster than the rink, the rink falls out of focus and drifts the other way."""

    def __init__(self, img, roi=None, keep="big", push=0.20, bg_push=0.035, truck=44, tilt=1.8, defocus=8.0, dim=0.0, shadow=0.07, matte=None):
        self.img = img
        if matte is not None:
            self.m = np.clip(cv2.GaussianBlur(matte.astype(np.float32), (0, 0), 1.0), 0, 1)
        else:
            self.m = subject_matte(img, close=41, grow=5, feather=3.5, roi=roi, keep=keep, vclose=130)
        self.alpha = self.m
        hard = (self.m > 0.04).astype(np.uint8)
        ys, xs = np.nonzero(hard)
        self.pivot = (float(xs.mean()), float(ys.max())) if len(xs) else (W / 2, H * 0.8)     # the skates: the layers meet on the ice
        small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        hole = cv2.dilate(cv2.resize(hard, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST), np.ones((9, 9), np.uint8))
        plate = cv2.inpaint(small, hole, 6, cv2.INPAINT_TELEA)
        plate = cv2.resize(cv2.GaussianBlur(plate, (0, 0), 2), (W, H), interpolation=cv2.INTER_CUBIC)
        hm = cv2.GaussianBlur(cv2.resize(hole.astype(np.float32), (W, H)), (0, 0), 10)[..., None]
        self.plate = (img.astype(np.float32) * (1 - hm) + plate.astype(np.float32) * hm)
        self.fg = np.dstack([img.astype(np.float32), self.m * 255])
        self.p = dict(push=push, bg_push=bg_push, truck=truck, tilt=tilt, defocus=defocus, dim=dim, shadow=shadow)

    def _warp(self, src, s, ang, tx, interp=cv2.INTER_LINEAR):
        px, py = self.pivot
        M = cv2.getRotationMatrix2D((px, py), ang, s)
        M[0, 2] += tx
        return cv2.warpAffine(src, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)

    def frame(self, u):
        """u 0..1 = how far the camera has pushed."""
        p = self.p
        bg = self._warp(self.plate, 1 + p["bg_push"] * u, -p["tilt"] * 0.35 * u, -p["truck"] * 0.5 * u)
        if p["defocus"] * u > 0.4:
            bg = cv2.GaussianBlur(bg, (0, 0), p["defocus"] * u)
        bg = bg * (1 - p["dim"] * u)
        fg = self._warp(self.fg, 1 + p["push"] * u, p["tilt"] * u, p["truck"] * u, cv2.INTER_CUBIC)
        a = np.clip(fg[..., 3:4] / 255, 0, 1)
        self.alpha = a[..., 0]
        sh = cv2.GaussianBlur(fg[..., 3], (0, 0), 28) / 255                       # soft depth shadow thrown on the rink
        sh = np.roll(sh, (int(18 * u), int(-14 * u)), (0, 1))[..., None]
        bg = bg * (1 - p["shadow"] * u * sh * (1 - a))
        out = bg * (1 - a) + fg[..., :3] * a
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- echo / roto
def echo(cur, cur_m, ghosts, alphas=(0.55, 0.38, 0.24, 0.13)):
    """ghosts: list of (frame, matte), newest first. They sit on the ice BEHIND the current subject."""
    out = cur.astype(np.float32)
    free = 1 - cur_m[..., None]
    for (g, gm), a in list(zip(ghosts, alphas))[::-1]:
        w = (gm[..., None] * a) * free
        out = out * (1 - w) + g.astype(np.float32) * w
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def roto_mix(a, b, ma, mb, k, pre=3, post=4, glow=0.55):
    """Roto fade A -> B across the cut (k = frames since the cut, negative before it).
    Before the cut B's players arrive on A's ice; on the cut the rink itself swaps (white for white, under a soft bloom);
    after it A's players fade off B's ice."""
    af, bf = a.astype(np.float32), b.astype(np.float32)
    if k < 0:
        w = (1 + (k + 0.5) / pre)                     # 0 -> 1 as the cut approaches
        w = mb[..., None] * (0.25 + 0.75 * w)
        out = af * (1 - w) + bf * w
        pulse = glow * max(0.0, 1 + (k + 0.5) / pre) ** 2
        rink = (1 - np.maximum(ma, mb))[..., None]
    else:
        w = max(0.0, 1 - (k + 0.5) / post)
        w = ma[..., None] * w * (1 - mb[..., None])
        out = bf * (1 - w) + af * w
        pulse = glow * max(0.0, 1 - (k + 0.5) / post) ** 2
        rink = (1 - np.maximum(ma * (1 - (k + 0.5) / post), mb))[..., None]
    out = out + (255 - out) * pulse * np.clip(rink, 0, 1)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)
