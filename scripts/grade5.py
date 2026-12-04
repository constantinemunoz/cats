"""v5 colour. Two stages.
1. Per-shot match (params solved per shot by gradepass.py and stored in the EDL): white balance + exposure on the ice,
   black point, mid-tone gamma so the jersey red sits at the same brightness, saturation and red hue so the red is the same red.
2. One look for the whole film: contrast curve, clean cool whites, deep navy, rich reds, light sharpening.
"""
import colorsys
import numpy as np, cv2

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
ICE_T = 0.86                      # ice level before the look
BLK_T = 0.09                      # black level before the look
COOL = np.array([0.985, 1.0, 1.03], np.float32)
PIVOT, CONTRAST = 0.42, 1.22
SAT, SAT_RED = 1.10, 0.10
SHARP = 0.45
_K = np.array([[0, -1, 1], [1, 0, -1], [-1, 1, 0]], np.float32) / np.sqrt(3)


def hue_matrix(deg):
    t = np.deg2rad(deg)
    return (np.cos(t) * np.eye(3) + (1 - np.cos(t)) / 3 * np.ones((3, 3)) + np.sin(t) * _K).astype(np.float32)


def ice_mask(f):
    mx, mn = f.max(2), f.min(2)
    luma = f @ LUMA
    sat = (mx - mn) / (mx + 1e-4)
    return (luma > max(np.percentile(luma, 55), 0.5)) & (sat < 0.22)


def red_mask(f):
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    return (r > 0.22) & (r > 1.45 * g) & (r > 1.45 * b)


def red_stats(fs):
    """Pooled jersey-red stats of a list of float frames: (frac, luma, hue_deg, sat) or None."""
    px = np.concatenate([f[red_mask(f)] for f in fs])
    n = sum(f.shape[0] * f.shape[1] for f in fs)
    if len(px) < 0.012 * n:
        return None
    m = np.median(px, 0)
    h, s, v = colorsys.rgb_to_hsv(*[float(x) for x in np.clip(m, 0, 1)])
    return len(px) / n, float(m @ LUMA), (h * 360 + 180) % 360 - 180, s


def wb_ice(fs):
    px = np.concatenate([f[ice_mask(f)] for f in fs])
    n = sum(f.shape[0] * f.shape[1] for f in fs)
    if len(px) < 0.12 * n:
        return None
    mean = px.mean(0)
    wb = mean.mean() / mean * COOL
    return np.clip(wb * (ICE_T / float((mean * wb) @ LUMA)), 0.6, 1.7).astype(np.float32)


def wb_soft(fs, strength=0.6):
    px = []
    for f in fs:
        mx, mn = f.max(2), f.min(2)
        luma = f @ LUMA
        px.append(f[((mx - mn) / (mx + 1e-4) < 0.25) & (luma > 0.2) & (luma < 0.95)])
    px = np.concatenate(px)
    if len(px) < 500:
        return np.ones(3, np.float32)
    mean = px.mean(0)
    wb = (mean.mean() / mean) ** strength
    return np.clip(wb / float(wb @ LUMA), 0.8, 1.25).astype(np.float32)


def black_level(fs):
    return float(np.percentile(np.concatenate([(f @ LUMA).ravel() for f in fs]), 1.5))


def normalize(f, p, upto=9):
    """Per-shot match. f float RGB 0..1 (source values). upto limits the steps (used by the solver)."""
    f = f * np.asarray(p["gains"], np.float32)
    if upto >= 2:
        f = ICE_T - (ICE_T - f) * p.get("k", 1.0)
    if upto >= 3 and abs(p.get("gamma", 1.0) - 1) > 1e-3:
        # brightness-only mid-tone curve between black and ice: every channel scaled by the same ratio, so hue and
        # saturation stay put (a per-channel curve lifts the low channels of the red and washes it out)
        y = f @ LUMA
        x = np.clip((y - BLK_T) / (ICE_T - BLK_T), 0, 1)
        y2 = BLK_T + np.power(np.maximum(x, 1e-6), p["gamma"]) * (ICE_T - BLK_T)
        r = np.where((x > 0) & (x < 1), y2 / np.maximum(y, 1e-3), 1.0).astype(np.float32)
        f = f * r[..., None]
    if upto >= 4 and abs(p.get("sat", 1.0) - 1) > 1e-3:
        y = (f @ LUMA)[..., None]
        f = y + (f - y) * p["sat"]
    if upto >= 5 and abs(p.get("hue", 0.0)) > 0.05:
        w = np.clip((f[..., 0] - np.maximum(f[..., 1], f[..., 2])) * 5, 0, 1)[..., None]
        f = f + w * (f @ hue_matrix(p["hue"]).T - f)
    return f


def _curve_lut():
    x = np.linspace(0, 1.5, 1536, dtype=np.float32)
    xc = np.clip(x, 0, 1)
    lo = PIVOT * (xc / PIVOT) ** CONTRAST
    hi = 1 - (1 - PIVOT) * ((1 - xc) / (1 - PIVOT)) ** CONTRAST
    y = np.where(xc < PIVOT, lo, hi)
    return np.clip((y - 0.012) / (1 - 0.012), 0, 1)

_LUT = _curve_lut()


def look(f, sharpen=SHARP):
    f = _LUT[np.clip((f * (1536 / 1.5)).astype(np.int32), 0, 1535)]
    luma = f @ LUMA
    red = np.clip((f[..., 0] - np.maximum(f[..., 1], f[..., 2])) * 3, 0, 1)
    s = (SAT + SAT_RED * red)[..., None]
    f = luma[..., None] + (f - luma[..., None]) * s
    sh = ((1 - luma) ** 2)[..., None]
    f = f + sh * np.array([-0.008, 0.0, 0.012], np.float32)
    if sharpen:
        f = f + sharpen * (f - cv2.GaussianBlur(f, (0, 0), 1.2))
    return f


def apply(img, p, sharpen=SHARP):
    f = look(normalize(img.astype(np.float32) / 255, p), sharpen)
    return np.clip(f * 255 + 0.5, 0, 255).astype(np.uint8)


def solve_base(fs, mode="auto", wb=0.6):
    """Steps 1-2: gains and black point. fs: list of float frames (small). Returns params dict."""
    g = wb_ice(fs) if mode != "off" else None
    p = {"mode": "ice" if g is not None else "off"}
    p["gains"] = [float(x) for x in (g if g is not None else wb_soft(fs, wb))]
    b = black_level([normalize(f, p, upto=1) for f in fs])
    p["blk"] = b
    p["k"] = float(np.clip((ICE_T - BLK_T) / max(ICE_T - b, 1e-3), 0.92, 1.45))
    return p


RED_T = (0.250, -4.5, 0.82)       # jersey red AFTER the look: luma, hue (deg), HSV saturation  ~ RGB (188, 34, 46)


def _post(fs, masks, p):
    px = np.concatenate([np.clip(look(normalize(f, p), sharpen=0), 0, 1)[m] for f, m in zip(fs, masks)])
    m = np.median(px, 0)
    h, sv, _ = colorsys.rgb_to_hsv(*[float(x) for x in m])
    return float(m @ LUMA), (h * 360 + 180) % 360 - 180, sv


def _bisect(fs, masks, p, key, lo, hi, idx, target, increasing):
    for _ in range(9):
        mid = (lo + hi) / 2
        p[key] = mid
        v = _post(fs, masks, p)[idx]
        if (v < target) == increasing:
            lo = mid
        else:
            hi = mid
    p[key] = float((lo + hi) / 2)


def solve_red(fs, p, target=RED_T, strength=1.0, roi=None):
    """Steps 3-5: mid-tone gamma, saturation and red hue so the jersey red comes out of the LOOK at `target`.
    The same jersey pixels are measured before and after, so the answer does not depend on the mask moving."""
    p.update(gamma=1.0, sat=1.0, hue=0.0)
    masks = [red_mask(normalize(f, p, upto=2)) for f in fs]
    if roi:                                 # measure the jersey only (a red wall behind the glass is not the jersey)
        for m in masks:
            h, w = m.shape
            keep = np.zeros_like(m)
            keep[int(roi[1] * h):int(roi[3] * h), int(roi[0] * w):int(roi[2] * w)] = True
            m &= keep
    n = sum(int(m.sum()) for m in masks)
    p["redfrac"] = round(n / sum(m.size for m in masks), 4)
    if p["redfrac"] < 0.012:
        p["sat"] = 0.72                     # no jersey to measure: use the typical value
        return p
    y0, h0, s0 = _post(fs, masks, p)
    ty = y0 + (target[0] - y0) * strength
    for _ in range(2):
        _bisect(fs, masks, p, "gamma", 0.6, 1.5, 0, ty, increasing=False)
        _bisect(fs, masks, p, "sat", 0.45, 1.45, 2, target[2], increasing=True)
    for _ in range(2):
        p["hue"] = float(np.clip(p["hue"] + (target[1] - _post(fs, masks, p)[1]), -7, 7))
    return p
