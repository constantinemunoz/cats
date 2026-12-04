"""render6.py edl.json out.mp4 [preview [f_start f_end]]     render the edit
render6.py mattes edl.json                                  export the frames that want a hand-made matte (+ manifest, README)

v6 renderer = render5 (frame grid, whips, ramps with shutter blend, per-shot colour) + effects per shot ("fx" list, frame
offsets from the shot's f0):
  {"type":"impact","at":k,"styles":["neg","ink"],"center":[x,y],"seed":n}   two-tone impact frames (time is held by the ramp)
  {"type":"parallax","at":k,"len":n,"keep":"big","roi":..}                   freeze frame, 2.5D camera push
  {"type":"shake","at":k,"len":n,"amp":a,"split":s}                          decaying shake + red/blue split
  {"type":"echo","step":2,"n":4}                                             clone trail locked to the ice
and one more transition INTO a shot:
  {"type":"roto","pre":3,"post":4}        roto fade: the players cross over on the shared white ice
Mattes: a hand-made matte (mattes/done, listed in mattes/manifest.json, keyed by clip + crop + SOURCE frame) is used where
one exists; otherwise the matte comes from the picture (anything that is not ice).
"""
import json, math, os, re, subprocess, sys
import numpy as np
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render5 as R5, fx6
from render5 import W, H, FPS, whip_frame
from src5 import src_path, src_fps, src_geom
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402

MDIR = paths.MATTES


class Reader6(R5.Reader):
    """Same reader, but the seek lands half a frame BEFORE the wanted frame, so frame numbers are exact however the
    reader was started (a frozen frame is then the same source frame in the export and in the render)."""

    def __init__(self, name, t0):
        self.w, self.h, _ = src_geom(name)
        self.fps = src_fps(name)
        self.start_idx = max(0, int(math.floor(t0 * self.fps)) - 1)
        vf = ("transpose=2," if name.startswith("CON_") else "") + "format=rgb24"
        cmd = ["ffmpeg", "-v", "error", "-threads", "16", "-ss", f"{max(0.0, (self.start_idx - 0.5) / self.fps):.5f}", "-i", src_path(name),
               "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        self.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10 ** 8)
        self.cur_idx = self.start_idx - 1
        self.frame = None
        self.nbytes = self.w * self.h * 3


R5.Reader = Reader6
R5.SHUTTER = 0.85          # ramp bursts: average nearly the whole span, so the speed-up smears instead of strobing


# ---------------------------------------------------------------- hand-made mattes
class Mattes:
    def __init__(self, root=MDIR):
        self.root, self.map, self.cache, self.items = root, {}, {}, []

    def load(self, verbose=True):
        mf = os.path.join(self.root, "manifest.json")
        if not os.path.exists(mf):
            return
        self.items = json.load(open(mf))["items"]
        done = os.path.join(self.root, "done")
        files = []
        for dp, _, fns in os.walk(done):
            files += [os.path.join(dp, fn) for fn in fns]
        for it in self.items:
            ck = (it["src"], it["zoom"], it["cx"], it["cy"])
            nm = it["name"].lower()
            mine = [p for p in files if os.path.basename(p).lower().startswith(nm) or os.path.basename(os.path.dirname(p)).lower().startswith(nm)]
            img = sorted([p for p in mine if p.lower().endswith((".png", ".tif", ".tiff", ".jpg", ".jpeg"))],
                         key=lambda p: (int((re.findall(r"(\d+)\D*$", os.path.splitext(os.path.basename(p))[0][len(nm):]) or ["0"])[-1]), p))
            vid = [p for p in mine if p.lower().endswith((".mp4", ".mov", ".avi", ".mxf"))]
            n = len(it["idx"])
            got = 0
            if len(img) == n:
                for p, idx in zip(img, it["idx"]):
                    self.map[(ck, idx)] = ("img", p); got = n
            elif vid:
                for i, idx in enumerate(it["idx"]):
                    self.map[(ck, idx)] = ("vid", vid[0], i, n); got = n
            if verbose:
                print(f"  matte {it['name']:28s} {'hand-made' if got else 'automatic'}" + (f"  (found {len(img)} images, need {n})" if img and not got else ""), flush=True)

    def get(self, ckey, idx):
        key = (ckey, idx)
        if key not in self.map:
            return None
        if key not in self.cache:
            e = self.map[key]
            if e[0] == "img":
                im = cv2.imread(e[1], cv2.IMREAD_UNCHANGED)
                self.cache[key] = self._gray(im)
            else:
                r = subprocess.run(["ffmpeg", "-v", "error", "-i", e[1], "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True)
                fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W)
                for (ck, ix), ee in self.map.items():
                    if ee[0] == "vid" and ee[1] == e[1]:
                        self.cache[(ck, ix)] = fr[min(ee[2], len(fr) - 1)].astype(np.float32) / 255
        return self.cache[key]

    @staticmethod
    def _gray(im):
        if im.dtype == np.uint16:
            im = (im / 257).astype(np.uint8)
        if im.ndim == 3 and im.shape[2] == 4 and im[..., 3].min() < 250:
            g = im[..., 3]                                   # a cut-out on transparency: the alpha is the matte
        elif im.ndim == 3:
            g = im[..., :3].max(2)
        else:
            g = im
        if g.shape != (H, W):
            g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        return g.astype(np.float32) / 255


MATTES = Mattes()


def bg_shift(a, b, ma, mb):
    """How far the rink moved in the picture between two frames (px at full size). a, b: small gray float frames; ma, mb: subject mattes."""
    h, w = a.shape
    keep = 1 - np.maximum(ma, mb)
    fa = (a - (a * keep).sum() / max(keep.sum(), 1)) * keep
    fb = (b - (b * keep).sum() / max(keep.sum(), 1)) * keep
    win = cv2.createHanningWindow((w, h), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(fa.astype(np.float32), fb.astype(np.float32), win)
    return dx * W / w, dy * H / h, resp


class Shot6(R5.Shot):
    def __init__(self, d, f0=None):
        super().__init__(d, f0)
        self.fx = d.get("fx", [])
        self.ckey = (self.name, round(d.get("zoom", 1.0), 3), round(d.get("cx", 0.5), 3), round(d.get("cy", 0.5), 3))
        self.fps = src_fps(self.name)
        self.hist, self.par, self.out = {}, {}, (None, None)

    def base(self, f):
        """Graded frame, no effects."""
        return R5.Shot.frame(self, f)

    def src_idx(self, f):
        return int(round(self.src_time(f) * self.fps))

    def hand(self, f):
        return MATTES.get(self.ckey, self.src_idx(f))

    def matte(self, f, img=None, **kw):
        m = self.hand(f)
        return m if m is not None else fx6.subject_matte(self.base(f) if img is None else img, **kw)

    # ---- effects
    def _par(self, i, e, f):
        if i not in self.par:
            self.par[i] = fx6.Parallax(self.base(f).copy(), roi=e.get("roi"), keep=e.get("keep", "big"), matte=self.hand(f))
        return self.par[i]

    def _echo(self, f, e):
        """Clone trail: where the skater was 1, 2, 3, 4 steps ago stays on the ice behind him, fading."""
        step, n = e.get("step", 3), e.get("n", 4)
        first = self.f0 - e.get("pre", step * n)          # the trail starts here (it fills up over the first frames)
        for g in range(max(first, f - step * n), f + 1):
            if g not in self.hist:
                img = self.base(g).copy()
                self.hist[g] = (img, self.matte(g, img, close=41, grow=5, feather=3.5, keep="red", vclose=70))
        for g in [g for g in self.hist if g < f - step * n]:
            del self.hist[g]
        cur, cm = self.hist[f]
        alphas = e.get("alphas", (0.60, 0.42, 0.28, 0.16))
        ghosts = [(self.hist[f - step * i], alphas[i - 1]) for i in range(1, n + 1) if f - step * i in self.hist]
        return fx6.echo(cur, cm, [g for g, _ in ghosts], tuple(a for _, a in ghosts))

    def frame(self, f):
        if self.out[0] == f:
            return self.out[1]
        k = f - self.f0
        img = None
        for e in self.fx:
            if e["type"] == "echo":
                img = self._echo(f, e)
        if img is None:
            img = self.base(f)
        for i, e in enumerate(self.fx):
            t = e["type"]
            if t == "parallax" and e["at"] <= k < e["at"] + e["len"]:
                x = (k - e["at"] + 1) / e["len"]
                img = self._par(i, e, f).frame(1 - (1 - x) ** 2)          # quick push that settles
            elif t == "impact" and e["at"] <= k < e["at"] + len(e["styles"]):
                j = k - e["at"]
                img = fx6.impact_frame(img, e["styles"][j], tuple(e["center"]), seed=e.get("seed", 1) + j, matte=self.hand(f),
                                       zoom=e.get("zoom", 1.05) + 0.07 * j, to=e.get("to"))
            elif t == "shake" and e["at"] <= k < e["at"] + e["len"]:
                j = k - e["at"]
                dcy = 1 - j / e["len"]
                img = fx6.shake_rgb(img, e["amp"] * dcy ** 1.3 * (-1) ** j, e["split"] * dcy, angle=0.6 + 2.4 * j, zoom=1 + 0.035 * dcy)
        self.out = (f, img)
        return img

    def matte_fx(self, f):
        """Subject matte that fits frame(f) (for the roto fade)."""
        k = f - self.f0
        for i, e in enumerate(self.fx):
            if e["type"] == "parallax":
                if e["at"] <= k < e["at"] + e["len"]:
                    self.frame(f)
                    return self._par(i, e, f).alpha
                if e["at"] == 0 and k < 0:
                    return self._par(i, e, f).m
        return self.matte(f, None, close=41, grow=6, feather=4, keep=self.d.get("mkeep", "players"), vclose=70)

    def close(self):
        super().close()
        self.hist, self.par, self.out = {}, {}, (None, None)


def main(edl_path, out_path, preview=False, fs=0, fe=None):
    edl = json.load(open(edl_path))
    MATTES.load()
    shots = [Shot6(d) for d in edl["shots"]]
    nfr = edl["total_frames"]
    fe = nfr if fe is None else fe
    fade_v = edl.get("fade_out_frames", 0)
    vias = {}
    for j, s in enumerate(shots):
        tr = s.d.get("trans")
        if tr and tr["type"] == "whipthru":
            start = s.f0 - tr["lead"]
            vias[j] = [Shot6(v, start) for v in tr.get("via", [])]
    enc = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-ss", f"{fs / FPS:.5f}", "-i", paths.resolve(edl["audio"]),
           "-filter_complex", "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]",
           "-map", "[v]", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast" if preview else "slow", "-crf", "19" if preview else "14",
           "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-t", f"{(fe - fs) / FPS:.5f}", out_path]
    encp = subprocess.Popen(enc, stdin=subprocess.PIPE)
    i = 0
    for f in range(fs, fe):
        while i + 1 < len(shots) and shots[i + 1].f0 <= f:
            i += 1
        frame = None
        for j in (i, i + 1):
            if j <= 0 or j >= len(shots):
                continue
            tr = shots[j].d.get("trans")
            if not tr:
                continue
            if tr["type"] == "roto":
                k = f - shots[j].f0
                if -tr["pre"] <= k < tr["post"]:
                    A, B = shots[j - 1], shots[j]
                    a, b = A.frame(f), B.frame(f)
                    frame = fx6.roto_mix(a, b, A.matte_fx(f), B.matte_fx(f), k, tr["pre"], tr["post"])
                    break
                continue
            n = tr.get("frames", 4)
            k = f - (shots[j].f0 - tr.get("lead", 3))
            if 0 <= k < n:
                first, last = k == 0, k == n - 1
                if first:
                    seq = [shots[j - 1].frame(f), None]
                elif last:
                    seq = [None, shots[j].frame(f)]
                else:
                    seq = [shots[j - 1].frame(f)] + [v.frame(f) for v in vias.get(j, [])] + [shots[j].frame(f)]
                if first or last:
                    nseg = 1 + len(vias.get(j, []))
                    seq = [seq[0]] + [None] * (nseg - 1) + [seq[1]]
                frame = whip_frame(seq, k / n, (k + 1) / n, tr["dir"], k=tr.get("k", 12.0), blur=tr.get("blur", 1.0), first=first, last=last)
                break
        if frame is None:
            frame = shots[i].frame(f)
        if fade_v and f >= nfr - fade_v:
            g = ((nfr - 1 - f) / fade_v) ** 1.5
            frame = (frame.astype(np.float32) * g).astype(np.uint8)
        encp.stdin.write(frame.tobytes())
        for s in shots[:max(0, i - 1)]:
            s.close()
        if f % 60 == 0:
            print(f"frame {f}/{nfr}", flush=True)
    for s in shots:
        s.close()
    for vs in vias.values():
        for v in vs:
            v.close()
    encp.stdin.close(); encp.wait()
    print("wrote", out_path)


# ---------------------------------------------------------------- export of the frames that want a hand-made matte
TAG = {"h0": "drop_newman", "h8": "kokorin", "h19": "isrel", "h20": "22C", "h24": "the_hit_v2", "h35": "gillan", "h36": "to_camera",
       "h51": "86_turn", "h52": "86", "h62": "goal_scorer_v2"}
WHO = {("freeze", "h20"): "#22 (the C) with his stick. Nothing else.",
       ("freeze", "h36"): "The Cat skating at the camera, with his stick. Not the opponents behind him, not the boards.",
       ("freeze", "h52"): "#86 with his stick. Not the legs of the player behind him.",
       ("impact", "h0"): "NEWMAN (#20, the A) with his stick. Not the blurred opponent behind him.",
       ("impact", "h24"): "Both players of the collision as ONE shape: the Cat and the opponent he is hitting, sticks included. Not the players behind.",
       ("impact", "h62"): "The scorer with his raised stick. Not the opponent on the right, not the boards.",
       ("echo", "h8"): "KOKORIN #86 with his stick, on every frame. Not the opponents behind him.",
       ("roto_out", "h19"): "Every player in the picture, Cats and opponents. Not the boards.",
       ("roto_out", "h35"): "Every player in the picture.",
       ("roto_out", "h51"): "Every player in the picture.",
       ("roto_in", "h36"): "The Cat skating at the camera, with his stick. Not the opponents behind him, not the boards."}
WHAT = {"freeze": "3D parallax freeze", "impact": "impact frames", "echo": "clone trail", "roto_out": "roto fade (outgoing shot)", "roto_in": "roto fade (incoming shot)"}


def label(d):
    return f"i{d['beat']}" if "beat" in d else f"h{d['slot']}"


def export_mattes(edl_path):
    edl = json.load(open(edl_path))
    shots = edl["shots"]
    want = []
    for j, d in enumerate(shots):
        for e in d.get("fx", []):
            if e["type"] == "parallax":
                want.append(("freeze", j, [d["f0"] + e["at"]]))
            elif e["type"] == "impact":
                want.append(("impact", j, [d["f0"] + e["at"]]))
            elif e["type"] == "echo":
                want.append(("echo", j, list(range(d["f0"] - e.get("pre", e.get("step", 3) * e.get("n", 4)), d["f1"]))))
        tr = d.get("trans", {})
        if tr.get("type") == "roto":
            want.append(("roto_out", j - 1, list(range(d["f0"], d["f0"] + tr["post"]))))
            if not any(e["type"] == "parallax" and e["at"] == 0 for e in d.get("fx", [])):
                want.append(("roto_in", j, list(range(d["f0"] - tr["pre"], d["f0"]))))
    order = ["freeze", "impact", "echo", "roto_out", "roto_in"]
    want.sort(key=lambda w: (order.index(w[0]), w[1]))
    todo = os.path.join(MDIR, "todo")
    os.makedirs(todo, exist_ok=True)
    os.makedirs(os.path.join(MDIR, "done"), exist_ok=True)
    items, lines = [], []
    for n, (kind, j, fr) in enumerate(want, 1):
        d = shots[j]
        lab = label(d)
        name = f"{n:02d}_{kind}_{TAG.get(lab, lab)}"
        s = Shot6(d)
        files, idx = [], []
        sub = todo if len(fr) == 1 else os.path.join(todo, name)
        os.makedirs(sub, exist_ok=True)
        for q, f in enumerate(fr):
            img = s.base(f)
            fn = f"{name}.png" if len(fr) == 1 else f"{name}_{q:03d}.png"
            cv2.imwrite(os.path.join(sub, fn), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            files.append(fn if len(fr) == 1 else f"{name}/{fn}"); idx.append(s.src_idx(f))
        s.close()
        items.append(dict(name=name, kind=kind, shot=lab, src=d["src"], zoom=s.ckey[1], cx=s.ckey[2], cy=s.ckey[3], idx=idx, files=files,
                          subject=WHO.get((kind, lab), "")))
        lines.append(f"{name}   ({len(fr)} frame{'s' if len(fr) > 1 else ''}, {WHAT[kind]})\n    mask: {WHO.get((kind, lab), '')}")
        print(name, len(fr), "frames", idx[0], "-", idx[-1], flush=True)
    json.dump({"items": items}, open(os.path.join(MDIR, "manifest.json"), "w"), indent=1)
    open(os.path.join(MDIR, "README.txt"), "w").write(
        "Frames that want a hand-made matte (v6 hype edit)\n"
        "=================================================\n"
        "todo\\  the frames, 1080x1920, exactly as they sit in the edit (graded, before any effect)\n"
        "done\\  put the mattes here\n\n"
        "Matte = white subject on black (or the subject cut out on transparency), 1080x1920, same framing, no scaling or cropping.\n"
        "Stills: one PNG with the same name as the frame.\n"
        "Sequences: the same number of frames as in the folder, as PNGs in a folder of the same name (any numbering, they are taken in order),\n"
        "           or one video file with the same name (30 fps, first frame = first frame, nothing trimmed).\n"
        "Anything that is missing falls back to the automatic matte, so do as many or as few as you like. Most valuable first.\n\n"
        + "\n".join(lines) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "mattes":
        export_mattes(sys.argv[2])
    else:
        main(sys.argv[1], sys.argv[2], preview=len(sys.argv) > 3 and sys.argv[3] == "preview",
             fs=int(sys.argv[4]) if len(sys.argv) > 5 else 0, fe=int(sys.argv[5]) if len(sys.argv) > 5 else None)
