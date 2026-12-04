import numpy as np, sys
from scipy.signal import find_peaks
t, flux, low = np.load(sys.argv[1])
fps = 1/(t[1]-t[0])
# precise first big onset after 15s
seg = (t>14.5)&(t<17)
print("flux 15.0-16.6 (top):")
idx = np.where(seg)[0]
pk,_ = find_peaks(flux[idx], height=np.percentile(flux,90))
for p in pk: print(f"  {t[idx][p]:.3f} {flux[idx][p]:.1f}")
# low-band onset near 30
seg = (t>29)&(t<31.5)
idx = np.where(seg)[0]
d = np.diff(low[idx])
for i in np.argsort(d)[::-1][:5]: print(f"  low jump at {t[idx][i]:.3f} {d[i]:.2f}")
# beat tracking: fine tempo search over 16-60s using comb
a=int(16*fps); b=int(60*fps)
o = flux[a:b]; o=(o-o.mean())/o.std()
best=None
for bpm in np.arange(60,180,0.05):
    per = 60/bpm*fps
    # phase search
    for ph in np.linspace(0,per,40,endpoint=False):
        pos = np.arange(ph, len(o)-1, per).astype(int)
        sc = o[pos].mean()
        if best is None or sc>best[0]: best=(sc,bpm,ph)
sc,bpm,ph=best
print("best bpm",round(bpm,2),"phase t=",round(16+ph/fps,3),"score",round(sc,3))
for cand in [bpm/2,bpm*2,bpm*2/3,bpm*3/2]:
    per=60/cand*fps; s=max(o[np.arange(p,len(o)-1,per).astype(int)].mean() for p in np.linspace(0,per,60,endpoint=False))
    print(" cand",round(cand,2),round(s,3))
