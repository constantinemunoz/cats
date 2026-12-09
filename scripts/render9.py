"""render9.py - shot plates for the After Effects edit (v9).

v9 no longer bakes the cut in Python. Every shot becomes its own clip ("plate"): reframed and colour-matched exactly as
before (render5/grade5), but with handles, so After Effects can do the retiming (Timewarp / frame-blended time remap with
real motion blur) and the transitions natively.

  render9.py plates edl_v9.json out_dir [only_id ...]    one ProRes 422 HQ file per shot + plates.json

Shot kinds in the EDL:
  "tl"   timeline-rate plate (30 fps): frame k of the file is timeline frame f0 - hb + k. Constant speed shots.
  "src"  source-rate plate: every source frame from s0 to s1 (source frame numbers), to be retimed in After Effects.
         The plate is conformed to 60 fps there, so "half speed" is exactly one source frame per timeline frame.
  "clip" a finished clip (Blender render, earlier conform): not rendered here, only listed.
"""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render7 as R7
from render7 import Shot7, W, H, FPS
from src5 import src_fps, src_path


_dur = {}


def src_dur(name):
    if name not in _dur:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src_path(name)], capture_output=True, text=True)
        _dur[name] = float(r.stdout.strip())
    return _dur[name]


def encoder(out_path, rate):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", rate, "-i", "-",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv422p10le",
           "-c:v", "prores_ks", "-profile:v", "3", "-vendor", "apl0", "-qscale:v", "5",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", out_path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def base_dict(d):
    return {k: v for k, v in d.items() if k in ("src", "in", "speed", "zoom", "cx", "cy", "g", "f0", "f1")}


def plate_tl(d, out_path):
    hb, ha = d.get("hb", 8), d.get("ha", 8)
    s = Shot7(base_dict(d))
    while hb > 0 and s.src_time(d["f0"] - hb) <= 0.02:      # no source before the start of the file
        hb -= 1
    while ha > 0 and s.src_time(d["f1"] + ha) >= src_dur(d["src"]) - 0.1:
        ha -= 1
    enc = encoder(out_path, str(FPS))
    for f in range(d["f0"] - hb, d["f1"] + ha):
        enc.stdin.write(np.ascontiguousarray(s.base(f)).tobytes())
    s.close(); enc.stdin.close(); enc.wait()
    return dict(file=os.path.basename(out_path), kind="tl", fps=FPS, hb=hb, ha=ha, frames=d["f1"] + ha - d["f0"] + hb)


def _ease(u):
    return u * u * (3 - 2 * u)


def step_at(pts, x):
    """Source frames per timeline frame at local position x (control points eased into each other)."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if x <= b:
            return va + (vb - va) * _ease((x - a) / (b - a))
    return pts[-1][1]


def ramp_sf(d):
    """Source frame number for every local frame k in [-hb, n + ha]. Whole numbers wherever the speed is half or real time,
    so those frames are real camera frames (nothing interpolated, nothing repeated)."""
    n, hb, ha = d["f1"] - d["f0"], d.get("hb", 6), d.get("ha", 6)
    ks = list(range(-hb, n + ha + 1))
    st = [step_at(d["steps"], k + 0.5) for k in ks[:-1]]            # step from k to k + 1
    lock = [abs(v - round(v)) < 1e-6 for v in st]
    ak, ai = d["anchor"]
    a0 = ks.index(ak)

    def fit(i, j, lo):
        """Scale the steps st[i:j] (their part above lo) so that together they cover a whole number of source frames."""
        tot, m = sum(st[i:j]), j - i
        want = round(tot)
        if abs(want - tot) < 1e-9:
            return
        if tot - lo * m > 1e-6:
            g = (want - lo * m) / (tot - lo * m)
            st[i:j] = [lo + (v - lo) * g for v in st[i:j]]
        else:
            st[i:j] = [v * want / tot for v in st[i:j]]
    # walking away from the anchor (a whole source frame): every stretch of in-between speeds that leads into a
    # half-speed / real-time stretch must end on a whole source frame
    u = None
    for q in range(a0, len(st)):
        if not lock[q]:
            u = q if u is None else u
        elif u is not None:
            fit(u, q, st[q]); u = None
    u = None
    for q in range(a0 - 1, -1, -1):
        if not lock[q]:
            u = q if u is None else u
        elif u is not None:
            fit(q + 1, u + 1, st[q]); u = None
    sf = [0.0] * len(ks)
    sf[a0] = float(ai)
    for q in range(a0 + 1, len(ks)):
        sf[q] = sf[q - 1] + st[q - 1]
    for q in range(a0 - 1, -1, -1):
        sf[q] = sf[q + 1] - st[q]
    sf = [round(v) if abs(v - round(v)) < 1e-4 else round(v, 4) for v in sf]
    return ks, sf, st


def plate_src(d, out_path):
    fps = src_fps(d["src"])
    ks, sf, st = ramp_sf(d)
    assert min(st) >= 1.0 - 1e-6, f"{d['id']}: slower than half speed ({min(st) / 2:.3f}x)"
    nsrc = int(src_dur(d["src"]) * fps) - 2
    s0, s1 = max(0, int(min(sf)) - 2), min(nsrc, int(max(sf)) + 3)   # source frame numbers, inclusive
    dd = dict(base_dict(d), **{"in": s0 / fps, "speed": FPS / fps, "f0": 0, "f1": s1 - s0 + 1})
    s = Shot7(dd)
    enc = encoder(out_path, "60")
    for k in range(s1 - s0 + 1):
        assert s.src_idx(k) == s0 + k, (s.src_idx(k), s0 + k)
        enc.stdin.write(np.ascontiguousarray(s.base(k)).tobytes())
    s.close(); enc.stdin.close(); enc.wait()
    hb = d.get("hb", 6)
    return dict(file=os.path.basename(out_path), kind="src", fps=60, s0=s0, s1=s1, frames=s1 - s0 + 1, hb=hb, ha=d.get("ha", 6),
                sf=sf, step=[round(v, 4) for v in st], max_x=round(max(st) / 2, 2))


def plates(edl_path, out_dir, only=None):
    edl = json.load(open(edl_path))
    os.makedirs(out_dir, exist_ok=True)
    idx_path = os.path.join(out_dir, "plates.json")
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    for d in edl["shots"]:
        sid = d["id"]
        if only and sid not in only:
            continue
        if d["kind"] == "clip":
            idx[sid] = dict(file=d["clip"], kind="clip", fps=FPS, first=d.get("first", 0))
            continue
        out = os.path.join(out_dir, sid + ".mov")
        idx[sid] = plate_tl(d, out) if d["kind"] == "tl" else plate_src(d, out)
        print(sid, idx[sid], flush=True)
        json.dump(idx, open(idx_path, "w"), indent=1)
    json.dump(idx, open(idx_path, "w"), indent=1)


def check(edl_path):
    """Rule check without rendering: speed of every retimed shot, zoom limits."""
    edl = json.load(open(edl_path))
    for d in edl["shots"]:
        if d["kind"] == "src":
            ks, sf, st = ramp_sf(d)
            ok = min(st) >= 1.0 - 1e-6 and all(b > a for a, b in zip(sf, sf[1:]))
            print("%-7s steps %.2f..%.2f (%.2fx..%.2fx) source %s..%s  %s" % (d["id"], min(st), max(st), min(st) / 2, max(st) / 2, sf[0], sf[-1], "ok" if ok else "RULE BREACH"))
        if "zoom" in d:
            lim = 2.0 if d["src"].startswith("CON_") else 1.6
            if d["zoom"] > lim + 1e-6:
                print(d["id"], "ZOOM", d["zoom"], "over", lim)


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(sys.argv[2])
    elif sys.argv[1] == "plates":
        plates(sys.argv[2], sys.argv[3], set(sys.argv[4:]) or None)
