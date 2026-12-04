"""Colour pipeline (numpy). Per-shot white balance + exposure matched on the ice, then one global look:
filmic contrast, clean cool-neutral whites, rich reds, deep navy, light sharpening. No vignette, no grain."""
import numpy as np, cv2

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
ICE_TARGET = 0.86
PIVOT, CONTRAST = 0.45, 1.25


def auto_gains(img):
    """img uint8 RGB. Returns per-channel gains that make the ice neutral-cool at a fixed level, or None if
    the frame has no ice to measure."""
    f = img[::4, ::4].astype(np.float32) / 255
    mx, mn = f.max(2), f.min(2)
    luma = f @ LUMA
    sat = (mx - mn) / (mx + 1e-4)
    m = (luma > max(np.percentile(luma, 55), 0.5)) & (sat < 0.22)
    if m.mean() < 0.12:
        return None
    mean = f[m].mean(0)
    wb = mean.mean() / mean
    wb = wb * np.array([0.985, 1.0, 1.03], np.float32)
    gain = ICE_TARGET / float((mean * wb) @ LUMA)
    return np.clip(wb * gain, 0.7, 1.5).astype(np.float32)


def _curve_lut():
    x = np.linspace(0, 1.5, 1536, dtype=np.float32)
    xc = np.clip(x, 0, 1)
    lo = PIVOT * (xc / PIVOT) ** CONTRAST
    hi = 1 - (1 - PIVOT) * ((1 - xc) / (1 - PIVOT)) ** CONTRAST
    y = np.where(xc < PIVOT, lo, hi)
    y = np.clip((y - 0.012) / (1 - 0.012), 0, 1)
    return y

_LUT = _curve_lut()


def apply(img, gains=None, exposure=1.0, wb=None, sharpen=0.45):
    f = img.astype(np.float32) / 255
    g = np.ones(3, np.float32) if gains is None else gains
    if wb is not None:
        g = g * np.asarray(wb, np.float32)
    f = f * (g * exposure)
    # tone curve per channel through LUT (soft clip above 1)
    f = _LUT[np.clip((f * (1536 / 1.5)).astype(np.int32), 0, 1535)]
    luma = f @ LUMA
    red = np.clip((f[..., 0] - np.maximum(f[..., 1], f[..., 2])) * 3, 0, 1)
    s = (1.16 + 0.16 * red)[..., None]
    f = luma[..., None] + (f - luma[..., None]) * s
    sh = ((1 - luma) ** 2)[..., None]
    f = f + sh * np.array([-0.010, 0.0, 0.014], np.float32)
    if sharpen:
        f = f + sharpen * (f - cv2.GaussianBlur(f, (0, 0), 1.2))
    return np.clip(f * 255 + 0.5, 0, 255).astype(np.uint8)


def soft_wb(img, strength=0.6):
    """White-balance only (no exposure change), measured on the low-saturation pixels, applied partially.
    Used for the off-ice intro shots."""
    f = img[::4, ::4].astype(np.float32) / 255
    mx, mn = f.max(2), f.min(2)
    luma = f @ LUMA
    sat = (mx - mn) / (mx + 1e-4)
    m = (sat < 0.25) & (luma > 0.2) & (luma < 0.95)
    if m.mean() < 0.05:
        return None
    mean = f[m].mean(0)
    wb = (mean.mean() / mean) ** strength
    wb = wb / float(wb @ LUMA)
    return np.clip(wb, 0.8, 1.25).astype(np.float32)
