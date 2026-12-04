"""frames.py video.mp4 out.jpg f_start f_end [step] [cols]   contact sheet of exact output frames (270x480 tiles)."""
import sys, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
vid, out, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else 1
cols = int(sys.argv[6]) if len(sys.argv) > 6 else 10
r = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", f"select='between(n,{a},{b})',scale=270:480", "-vsync", "0",
                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, 480, 270, 3)
idx = list(range(0, len(fr), step))
font = ImageFont.truetype("arial.ttf", 18)
sh = Image.new("RGB", (cols * 270, math.ceil(len(idx) / cols) * 480))
for j, i in enumerate(idx):
    im = Image.fromarray(fr[i])
    ImageDraw.Draw(im).text((4, 4), f"f{a + i}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
    sh.paste(im, ((j % cols) * 270, (j // cols) * 480))
sh.save(out, quality=88)
print(len(fr), "frames")
