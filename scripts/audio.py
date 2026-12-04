import numpy as np, sys
from scipy.io import wavfile
from scipy.signal import stft, find_peaks
sr, x = wavfile.read(sys.argv[1]); x = x.astype(np.float32)/32768
hop=256; n=1024
f,t,Z = stft(x, sr, nperseg=n, noverlap=n-hop, boundary=None)
M = np.abs(Z)
# band energies
def band(lo,hi): 
    idx=(f>=lo)&(f<hi); return M[idx].sum(0)
low = band(20,150); mid=band(150,2000); high=band(2000,11000)
rms = np.sqrt((M**2).mean(0))
# per-second summary 0..60s
fps = sr/hop
print("sec  rms   low   mid   high")
for s in range(0,60):
    a=int(s*fps); b=int((s+1)*fps)
    print(f"{s:3d} {rms[a:b].mean()*1000:6.2f} {low[a:b].mean():7.2f} {mid[a:b].mean():7.2f} {high[a:b].mean():7.2f}")
# onset envelope (spectral flux on log mag)
L = np.log1p(100*M)
flux = np.maximum(0, np.diff(L,axis=1)).sum(0)
flux = np.concatenate([[0],flux])
np.save(sys.argv[2], np.stack([t, flux, low]))
# tempo via autocorrelation over 10-60s
a=int(10*fps); b=int(60*fps)
o = flux[a:b]-flux[a:b].mean()
ac = np.correlate(o,o,'full')[len(o)-1:]
lags = np.arange(len(ac))/fps
bpm = 60/lags[1:]
sel = (bpm>60)&(bpm<200)
cands = np.argsort(ac[1:][sel])[::-1][:8]
print("tempo candidates:", [(round(bpm[sel][i],1), round(ac[1:][sel][i],1)) for i in cands])
