"""fxtest.py out_prefix   stills of each effect on real frames."""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade5 as G, fx6
from render5 import Shot
from src5 import tile

out = sys.argv[1]


def gframe(clip, t, z, cx, cy):
    f = tile(clip, t, z, cx, cy, 270, 480).astype(np.float32) / 255
    g = G.solve_base([f]); G.solve_red([f], g)
    s = Shot(dict(src=clip, **{"in": t}, zoom=z, cx=cx, cy=cy, speed=1.0, f0=0, f1=1, g=g))
    im = s.frame(0).copy(); s.close()
    return im


def sheet(tiles, path, cols):
    tw, th = 360, 640
    sh = Image.new("RGB", (cols * tw, -(-len(tiles) // cols) * th))
    font = ImageFont.truetype("arial.ttf", 20)
    for j, (im, lab) in enumerate(tiles):
        im = Image.fromarray(cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA))
        ImageDraw.Draw(im).text((5, 5), lab, font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        sh.paste(im, ((j % cols) * tw, (j // cols) * th))
    sh.save(path, quality=88)


SPECS = {
    "hit": ("CON_7182", 16.44, 1.6, .56, .47),
    "final": ("CON_7121", 10.55, 1.6, .36, .42),
    "newman": ("CON_7168", 10.38, 1.5, .45, .5),
    "to_cam": ("CON_7158", 11.45, 1.6, .31, .56),
    "p86": ("CON_7171", 35.15, 1.3, .42, .55),
    "c22": ("CON_7168", 46.92, 1.4, .58, .62),
}
which = sys.argv[2:] or list(SPECS)
fr = {k: gframe(*SPECS[k]) for k in which}
# mattes
t = []
for k, im in fr.items():
    m = fx6.subject_matte(im, keep=None)
    ov = (im * (0.35 + 0.65 * m[..., None])).astype(np.uint8); ov[..., 1] = np.maximum(ov[..., 1], ((1 - m) * 110).astype(np.uint8))
    t += [(im, k), (ov, "matte")]
sheet(t, out + "_matte.jpg", 6)
# impact frames
t = []
for k in [x for x in ("hit", "final", "newman") if x in fr]:
    im = fr[k]
    t += [(im, k), (fx6.impact_frame(im, "neg", (0.5, 0.5)), "neg"), (fx6.impact_frame(im, "ink", (0.5, 0.5), seed=3), "ink"), (fx6.shake_rgb(im, 16, 7), "shake+split")]
if t:
    sheet(t, out + "_impact.jpg", 4)
# parallax
t = []
for k in [x for x in ("to_cam", "p86", "c22", "newman") if x in fr]:
    P = fx6.Parallax(fr[k], keep="big")
    t += [(P.frame(u), f"{k} u={u}") for u in (0, 0.35, 0.7, 1.0)]
if t:
    sheet(t, out + "_parallax.jpg", 4)
