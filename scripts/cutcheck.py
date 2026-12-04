"""cutcheck.py render.mp4 song_start [fit_period fit_t0] -> real cut frames in the file vs the hi-hat times of the song"""
import sys, subprocess, numpy as np
vid, start = sys.argv[1], float(sys.argv[2])
per = float(sys.argv[3]) if len(sys.argv) > 3 else 0.237999
t00 = float(sys.argv[4]) if len(sys.argv) > 4 else 30.5759
r = subprocess.run(["ffmpeg", "-v", "error", "-i", vid, "-vf", "scale=90:160,format=gray", "-f", "rawvideo", "-"], capture_output=True)
fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, 160, 90).astype(np.float32)
d = np.abs(fr[1:] - fr[:-1]).mean((1, 2))          # d[i] = change going into frame i+1
hat0 = t00 - start
f_drop = int(hat0 * 30)
rows = []
for h in range(0, 64):
    th = hat0 + h * per
    c = int(round(th * 30))
    w = range(c - 3, c + 4)
    j = max(w, key=lambda f: d[f - 1] if 0 < f < len(fr) else -1)   # frame whose content changed most
    rows.append((h, th, j, d[j - 1], (j / 30 - th) * 1000))
errs = []
for h, th, j, dv, e in rows:
    flag = "" if dv > 12 else "  (weak change: hold/whip/punch?)"
    if dv > 12: errs.append(e)
    print(f"hat {h:2d} t={th:7.3f}  new-shot frame {j} shown at {j / 30:7.3f}  cut-vs-hat {e:+6.1f} ms  diff {dv:5.1f}{flag}")
errs = np.array(errs)
print(f"clear cuts: {len(errs)}  mean {errs.mean():+.1f} ms  min {errs.min():+.1f}  max {errs.max():+.1f}  sd {errs.std():.1f}")
