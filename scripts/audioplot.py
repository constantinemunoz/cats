import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
t, flux, low = np.load(sys.argv[1])
t0,t1=15.0,48.0; W=2400; H=500
sel=(t>=t0)&(t<=t1); tt=t[sel]; ff=flux[sel]/np.percentile(flux[sel],99.5); ll=low[sel]/low[sel].max()
im=Image.new("RGB",(W,H),"white"); d=ImageDraw.Draw(im); font=ImageFont.truetype("arial.ttf",14)
X=lambda x:(x-t0)/(t1-t0)*W
per=60/126
k=np.arange(-40,60); grid=30.569+k*per
for i,g in zip(k,grid):
    if t0<=g<=t1:
        d.line([(X(g),0),(X(g),H)],fill=(255,0,0) if i%4==0 else (220,220,255),width=1)
for s in range(int(t0),int(t1)+1):
    d.text((X(s)+2,H-16),str(s),fill="black",font=font)
for a,b,c,e in zip(tt[:-1],ff[:-1],tt[1:],ff[1:]):
    d.line([(X(a),250-min(b,1)*240),(X(c),250-min(e,1)*240)],fill="black")
for a,b,c,e in zip(tt[:-1],ll[:-1],tt[1:],ll[1:]):
    d.line([(X(a),480-b*220),(X(c),480-e*220)],fill=(0,140,0))
im.save(sys.argv[2])
