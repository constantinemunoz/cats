import subprocess, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402
out = sys.argv[1]
durs = json.load(open(os.path.join(out,"durations.json")))
def thumb(nd):
    name, d = nd
    f = os.path.join(paths.DCIM, "101NZ6_2", f"{name}.MOV")
    if not os.path.exists(f):
        import glob; f = glob.glob(os.path.join(paths.DCIM, "**", f"{name}.MOV"), recursive=True)[0]
    for i,frac in enumerate([0.1,0.5,0.9]):
        subprocess.run(["ffmpeg","-v","quiet","-y","-ss",f"{d*frac:.2f}","-i",f,"-frames:v","1","-vf","scale=320:180",os.path.join(out,f"{name}_{i}.jpg")])
with ThreadPoolExecutor(8) as ex: list(ex.map(thumb, durs))
# contact sheets: each row = one clip (3 frames), 4 clips per row-group -> 12 cols
font = ImageFont.truetype("arial.ttf", 20)
per_sheet = 32
for s in range(0, len(durs), per_sheet):
    chunk = durs[s:s+per_sheet]
    cols = 4  # clips per row
    rows = (len(chunk)+cols-1)//cols
    W = cols*(3*160+10); H = rows*(90+4)
    sheet = Image.new("RGB",(W,H),(30,30,30))
    for k,(name,d) in enumerate(chunk):
        r,c = divmod(k,cols)
        x0 = c*(3*160+10); y0 = r*94
        for i in range(3):
            p = os.path.join(out,f"{name}_{i}.jpg")
            if os.path.exists(p):
                im = Image.open(p).resize((160,90)); sheet.paste(im,(x0+i*160,y0))
        ImageDraw.Draw(sheet).text((x0+3,y0+2),f"{name[4:]} {d:.0f}s",font=font,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
    sheet.save(os.path.join(out,f"sheet_{s//per_sheet}.jpg"),quality=85)
print("ok")
