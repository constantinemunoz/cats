"""peek.py out.jpg spec [spec ...]
spec = CLIP@t[:zoom[:cx[:cy]]]   e.g. CON_7076@14.0:1.5:0.4:0.35
Renders each requested crop (as it would appear in the 1080x1920 output) at 360x640 and tiles them with labels.
"""
import sys, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from render import src_path, src_geom

out = sys.argv[1]
tiles = []
font = ImageFont.truetype("arial.ttf", 22)
for spec in sys.argv[2:]:
    clip, rest = spec.split("@")
    parts = rest.split(":")
    t = float(parts[0]); z = float(parts[1]) if len(parts) > 1 else 1.0
    cx = float(parts[2]) if len(parts) > 2 else 0.5; cy = float(parts[3]) if len(parts) > 3 else 0.5
    sw, sh, zmax = src_geom(clip)
    vf = ("transpose=2," if clip.startswith("CON_") else "") + "format=rgb24"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src_path(clip), "-frames:v", "1", "-vf", vf,
                        "-f", "rawvideo", "-"], capture_output=True)
    img = np.frombuffer(r.stdout[:sw * sh * 3], np.uint8).reshape(sh, sw, 3)
    z = min(max(z, 1), zmax)
    cw = sw / z; ch = cw * 16 / 9
    if ch > sh: ch = sh; cw = ch * 9 / 16
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw); y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    crop = img[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    tile = Image.fromarray(cv2.resize(crop, (360, 640), interpolation=cv2.INTER_AREA))
    ImageDraw.Draw(tile).text((6, 6), f"{clip[-4:]}@{t} z{z}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    tiles.append(tile)
cols = min(6, len(tiles)); rows = math.ceil(len(tiles) / cols)
sheet = Image.new("RGB", (cols * 360, rows * 640), (0, 0, 0))
for i, tl in enumerate(tiles):
    sheet.paste(tl, ((i % cols) * 360, (i // cols) * 640))
sheet.save(out, quality=88)
print("ok", out)
