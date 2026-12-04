import subprocess, os, sys, json, time, glob
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402
S = sys.argv[1]
ROOT = paths.FOOTAGE
names = [l.strip() for l in open(os.path.join(S,"nikon_list.txt")) if l.strip()]
jobs = []
for p in sorted(glob.glob(os.path.join(ROOT,"dji","*.MP4"))):
    jobs.append(("dji", p, None))
for i,n in enumerate(names):
    nxt = os.path.join(ROOT,"nikon",names[i+1]) if i+1 < len(names) else None
    jobs.append(("nikon", os.path.join(ROOT,"nikon",n), nxt))
font = ImageFont.truetype("arial.ttf", 22)
fontb = ImageFont.truetype("arialbd.ttf", 26)
def robocopy_running():
    r = subprocess.run(["tasklist","/FI","IMAGENAME eq robocopy.exe"],capture_output=True,text=True)
    return "robocopy.exe" in r.stdout.lower()
def wait_ready(path, nxt):
    while True:
        if os.path.exists(path) and ((nxt and os.path.exists(nxt)) or (not robocopy_running())):
            return
        time.sleep(5)
TW,TH = 180,320   # tile
MW,MH = 72,128    # metric size
def run(job):
    kind, path, nxt = job
    wait_ready(path, nxt)
    name = os.path.splitext(os.path.basename(path))[0]
    short = name if kind=="nikon" else "DJI_"+name.split("_")[2]
    outjson = os.path.join(S,"metrics",short+".json")
    if os.path.exists(outjson): return short
    rot = "transpose=2," if kind=="nikon" else ""
    fdir = os.path.join(S,"frames",short); os.makedirs(fdir, exist_ok=True)
    # pass: 30fps upright; output A: raw gray small for metrics; output B: jpg every 0.5s
    cmd = ["ffmpeg","-v","error","-i",path,"-filter_complex",
           f"[0:v]{rot}fps=30,split=2[a][b];[a]scale={MW}:{MH},format=gray[m];[b]select='not(mod(n\,15))',scale={TW}:{TH}[g]",
           "-map","[m]","-f","rawvideo","-",
           "-map","[g]","-fps_mode","passthrough","-q:v","3",os.path.join(fdir,"f%05d.jpg")]
    p = subprocess.run(cmd, capture_output=True)
    raw = np.frombuffer(p.stdout, np.uint8)
    nf = raw.size // (MW*MH)
    fr = raw[:nf*MW*MH].reshape(nf, MH, MW).astype(np.float32)
    diff = np.abs(np.diff(fr,axis=0)).mean((1,2)) if nf>1 else np.zeros(0)
    # sharpness: laplacian var
    lap = (fr[:,1:-1,1:-1]*4 - fr[:,:-2,1:-1]-fr[:,2:,1:-1]-fr[:,1:-1,:-2]-fr[:,1:-1,2:])
    sharp = lap.var((1,2))
    bright = fr.mean((1,2))
    json.dump({"name":short,"src":path,"kind":kind,"frames30":int(nf),"dur":nf/30,
               "motion":[round(float(x),2) for x in diff],"sharp":[round(float(x),1) for x in sharp],
               "bright":[round(float(x),1) for x in bright]}, open(outjson,"w"))
    # grids: 8x3 tiles = 12s per image
    jpgs = sorted(glob.glob(os.path.join(fdir,"f*.jpg")))
    per = 24
    for gi in range(0, len(jpgs), per):
        chunk = jpgs[gi:gi+per]
        cols=8; rows=(len(chunk)+cols-1)//cols
        img = Image.new("RGB",(cols*TW, rows*TH+40),(20,20,20))
        d = ImageDraw.Draw(img)
        t0 = gi*0.5; t1=(gi+len(chunk)-1)*0.5
        d.text((8,6),f"{short}   frames {t0:.1f}s - {t1:.1f}s  (one frame every 0.5s, read left->right, top->bottom)",font=fontb,fill=(255,255,255))
        for k,j in enumerate(chunk):
            r,c = divmod(k,cols)
            im = Image.open(j)
            img.paste(im,(c*TW, 40+r*TH))
            ts = (gi+k)*0.5
            d.text((c*TW+5,40+r*TH+4),f"{ts:.1f}s",font=font,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
        img.save(os.path.join(S,"grids",f"{short}_g{gi//per:02d}.jpg"),quality=82)
    return short
with ThreadPoolExecutor(5) as ex:
    for r in ex.map(run, jobs):
        print("done", r, flush=True)
print("ALL DONE")
