"""Measure the centre-ice logo in ice_lines.png, write crop / mask / emission textures and logo.json.
Usage: python -I logo_prep.py <ice_lines.png> <out_dir> <tex_dir>"""
import sys, json, os
import cv2, numpy as np
src, out_dir, tex_dir = sys.argv[1:4]
RINK_X, RINK_Y = 60.96, 25.9            # ice extents in metres (UV 0..1)
im = cv2.imread(src, cv2.IMREAD_COLOR)
H, W = im.shape[:2]
cx, cy = W // 2, H // 2
bg = im[10, W // 4].astype(np.int16)                      # plain ice colour (uniform in this texture)
diff = np.abs(im.astype(np.int16) - bg).max(axis=2)
nonbg = diff > 6
# keep only what lies inside the blue centre circle (radius 4.57 m) so the circle itself is excluded
r_circle = 4.57 / RINK_X * W
yy, xx = np.mgrid[0:H, 0:W]
rr = np.hypot(xx - (W - 1) / 2, yy - (H - 1) / 2)
inside = rr < (r_circle - 14)
m = nonbg & inside
# centre red line: learn its cross-section from rows between logo and circle, remove pixels that match it
hw = 40
strip = im[:, cx - hw:cx + hw].astype(np.int16)
ref_rows = np.r_[cy - int(r_circle) + 30:cy - int(r_circle) + 150]
refs = np.unique(strip[ref_rows].reshape(len(ref_rows), -1), axis=0).reshape(-1, 2 * hw, 3)
print("line reference patterns:", len(refs))
d = np.abs(strip[:, None, :, :] - refs[None]).max(axis=3)       # rows x refs x cols
is_line = d.min(axis=1) <= 12                                     # pixel equals the line (or bg) in some reference row
sm = m[:, cx - hw:cx + hw]
sm &= ~is_line
# tidy: drop specks, keep the logo component(s), fill holes
m8 = m.astype(np.uint8)
m8 = cv2.morphologyEx(m8, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(m8, 8)
keep = np.zeros_like(m8)
big = stats[1:, cv2.CC_STAT_AREA].max()
for i in range(1, n):
    if stats[i, cv2.CC_STAT_AREA] > 0.002 * big:
        keep[lab == i] = 1
ff = keep.copy(); ff = cv2.copyMakeBorder(ff, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
cv2.floodFill(ff, None, (0, 0), 2)
filled = (ff[1:-1, 1:-1] != 2).astype(np.uint8)
ys, xs = np.nonzero(filled)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
print("logo bbox px x %d..%d y %d..%d  (%d x %d)" % (x0, x1, y0, y1, x1 - x0, y1 - y0))
bw, bh = x1 - x0, y1 - y0
pw, ph = bw * 1.10, bh * 1.10          # 5 % padding on every side
side = int(round(max(pw, ph)))
mx, my = (x0 + x1) / 2, (y0 + y1) / 2
sx0 = int(round(mx - side / 2)); sy0 = int(round(my - side / 2)); sx1, sy1 = sx0 + side, sy0 + side
print("square px x %d..%d y %d..%d side %d" % (sx0, sx1, sy0, sy1, side))
def px2world(px, py):      # pixel-edge coordinates -> metres; image row 0 is +Y
    return [px / W * RINK_X - RINK_X / 2, RINK_Y / 2 - py / H * RINK_Y, 0.0]
world_square = [px2world(sx0, sy0), px2world(sx1, sy0), px2world(sx1, sy1), px2world(sx0, sy1)]   # TL TR BR BL
crop = im[sy0:sy1, sx0:sx1]
mask = filled[sy0:sy1, sx0:sx1] * 255
os.makedirs(out_dir, exist_ok=True); os.makedirs(tex_dir, exist_ok=True)
cv2.imwrite(os.path.join(out_dir, "logo_ice_crop.png"), crop)
cv2.imwrite(os.path.join(out_dir, "logo_ice_mask.png"), mask)
# emission textures for Blender: a bigger crop (room for the halo)
pad = int(side * 0.25)
ex0, ey0, ex1, ey1 = sx0 - pad, sy0 - pad, sx1 + pad, sy1 + pad
em = filled[ey0:ey1, ex0:ex1].astype(np.float32)
soft = cv2.GaussianBlur(em, (0, 0), 1.2)
rgb = (im[ey0:ey1, ex0:ex1].astype(np.float32) * soft[..., None]).astype(np.uint8)
halo = cv2.GaussianBlur(em, (0, 0), 38) * 0.6 + cv2.GaussianBlur(em, (0, 0), 12) * 0.4
halo *= (1.0 - 0.8 * soft)                      # mostly outside the artwork: a rim of light spilling into the ice
hh, ww = halo.shape
ex = np.minimum(np.arange(ww), np.arange(ww)[::-1])[None, :]; ey = np.minimum(np.arange(hh), np.arange(hh)[::-1])[:, None]
edge = np.minimum(ex, ey)
halo *= np.clip(edge / 40.0, 0, 1)
cv2.imwrite(os.path.join(tex_dir, "logo_emit_rgb.png"), rgb)
cv2.imwrite(os.path.join(tex_dir, "logo_emit_halo.png"), (np.clip(halo, 0, 1) * 255).astype(np.uint8))
info = {"texture_size": [W, H], "bbox_px": [int(x0), int(y0), int(x1), int(y1)], "square_px": [sx0, sy0, sx1, sy1],
        "world_square": world_square, "emit_px": [ex0, ey0, ex1, ey1],
        "emit_uv": [ex0 / W, 1 - ey1 / H, ex1 / W, 1 - ey0 / H],
        "logo_world_size": [bw / W * RINK_X, bh / H * RINK_Y], "logo_world_centre": px2world(mx, my)[:2]}
json.dump(info, open(os.path.join(tex_dir, "logo.json"), "w"), indent=1)
print(json.dumps(info))
# preview
prev = np.hstack([crop, cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR), (crop * (mask[..., None] / 255.0)).astype(np.uint8)])
cv2.imwrite(os.path.join(tex_dir, "logo_prep_preview.jpg"), cv2.resize(prev, (1800, 600), interpolation=cv2.INTER_AREA))
