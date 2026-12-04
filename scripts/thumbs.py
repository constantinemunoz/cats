import subprocess, json, os, sys, glob, datetime
from concurrent.futures import ThreadPoolExecutor
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402
out = sys.argv[1]
files = sorted(glob.glob(os.path.join(paths.DCIM, "**", "*.MOV"), recursive=True))
today = datetime.date(2026,12,3)
files = [f for f in files if datetime.date.fromtimestamp(os.path.getmtime(f)) == today]
def dur(f):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True)
    return float(r.stdout.strip())
def thumb(f):
    d = dur(f)
    name = os.path.splitext(os.path.basename(f))[0]
    for i,frac in enumerate([0.15,0.5,0.85]):
        t = d*frac
        subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{t:.2f}","-i",f,"-frames:v","1","-vf",f"scale=320:180,drawtext=text='{name} {d:.0f}s':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6",os.path.join(out,f"{name}_{i}.jpg")])
    return name, d
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(thumb, files))
json.dump(res, open(os.path.join(out,"durations.json"),"w"), indent=1)
print(len(res), sum(d for _,d in res))
