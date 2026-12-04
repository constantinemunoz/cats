import sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from render import src_path, src_geom
import grade
out = sys.argv[1]; font = ImageFont.truetype("arial.ttf", 18)
tiles = []
for spec in sys.argv[2:]:
    clip, rest = spec.split("@"); p = rest.split(":")
    t = float(p[0]); z = float(p[1]) if len(p) > 1 else 1.0
    cx = float(p[2]) if len(p) > 2 else .5; cy = float(p[3]) if len(p) > 3 else .5
    sw, sh, zmax = src_geom(clip)
    vf = ("transpose=2," if clip.startswith("CON_") else "") + "format=rgb24"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src_path(clip), "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-"], capture_output=True)
    img = np.frombuffer(r.stdout[:sw * sh * 3], np.uint8).reshape(sh, sw, 3)
    z = min(max(z, 1), zmax); cw = sw / z; ch = cw * 16 / 9
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw); y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    crop = cv2.resize(img[int(y0):int(y0 + ch), int(x0):int(x0 + cw)], (1080, 1920), interpolation=cv2.INTER_AREA)
    g = grade.auto_gains(crop)
    gr = grade.apply(crop, g)
    lab = f"{clip[-4:]}@{t} " + ("no ice" if g is None else "g=%.2f %.2f %.2f" % tuple(g))
    for im in (crop, gr):
        tl = Image.fromarray(cv2.resize(im, (300, 533), interpolation=cv2.INTER_AREA))
        ImageDraw.Draw(tl).text((4, 4), lab, font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        tiles.append(tl)
    print(lab)
n = len(tiles) // 2
sheet = Image.new("RGB", (n * 300, 2 * 533))
for i in range(n):
    sheet.paste(tiles[2 * i], (i * 300, 0)); sheet.paste(tiles[2 * i + 1], (i * 300, 533))
sheet.save(out, quality=88)
