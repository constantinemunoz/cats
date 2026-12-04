"""make_edl_v6.py check out_prefix   -> contact sheets (frames of every shot at its crop) + measured pans (edit/pans6.json)
make_edl_v6.py build out.json     -> EDL on the original-speed hi-hat grid

v6: intro shots 1, 12 and 13 replaced (the opener is the new DJI clip, a back view, no faces); the drop keeps the hi-hat
grid, but a hat is now either a cut or an effect beat: time lurches (speed ramps), impact frames, 2.5D parallax freezes,
roto fades across the white ice, a clone trail. Whips stay where the camera really pans that way.
"""
import sys, os, json, math
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edl5lib import S, I, hat_frame, BEATS, TOTAL, DROP_F, SONG_START, FPS, dump
from src5 import tile, ramp_time, src_fps
from make_edl_v5 import flow, key, label, huddle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "edit", "v5_audio.wav")
PANS = os.path.join(ROOT, "edit", "pans6.json")
C = "CON_"
SLOW = 0.5


def rt(ramp, k):
    return ramp_time({"in": 0.0, "ramp": ramp}, k)


def snap(src, t):
    """Time of the source frame nearest t (a frozen frame is one exact source frame, so a hand-made matte fits it)."""
    fps = src_fps(src)
    return round(round(t * fps) / fps, 5)


def lurch(offs, fast=2.8, burst=2, slow=SLOW):
    """One time-lurch per hi-hat: `burst` frames at `fast` right on the hat, then slow motion until the next one."""
    pts = []
    for a, b in zip(offs, offs[1:]):
        pts += [[a, fast], [a + burst - 1, fast], [a + burst, slow], [b - 1, slow]]
    return pts


def kicks(offs, amp=7, split=3, n=2):
    return [dict(type="shake", at=a, len=n, amp=amp, split=split) for a in offs[:-1]]


def ramped(src, t, z, cx, cy, note, fast=2.8, burst=2, anchor=0, **kw):
    """Shot over several hats, one lurch per hat. Source time `t` sits on the start of slot `anchor`."""
    d = S(src, t, z, cx, cy, note=note, blend=True, **kw)

    def make(offs):
        r = lurch(offs, fast, burst)
        return dict(ramp=r, **{"in": round(t - rt(r, offs[anchor]), 5)}, fx=kicks(offs))
    d["make"] = make
    return d


def frozen(src, t, z, cx, cy, note, roi=None, keep="big", **kw):
    """Freeze frame with a 2.5D camera push for the whole shot."""
    t = snap(src, t)
    d = S(src, t, z, cx, cy, speed=0.0, note=note, **kw)

    def make(offs):
        n = offs[-1]
        return dict(ramp=[[0, 0.0], [n, 0.0]], fx=[dict(type="parallax", at=0, len=n, keep=keep, roi=roi)])
    d["make"] = make
    return d


def hit(src, t_contact, z, cx, cy, note, center, **kw):
    """Three hats: run-up, CONTACT on hat 2 (time stops for two impact frames), slow-motion fall with one more lurch on hat 3."""
    t_contact = snap(src, t_contact)
    d = S(src, t_contact, z, cx, cy, note=note, blend=True, **kw)

    def make(offs):
        a1, a2, end = offs[1], offs[2], offs[3]
        r = [[0, 0.8], [a1 - 3, 0.8], [a1 - 2, 2.4], [a1 - 0.01, 2.4], [a1, 0.0], [a1 + 1.99, 0.0], [a1 + 2, SLOW],
             [a2 - 1, SLOW], [a2, 2.2], [a2 + 1, 2.2], [a2 + 2, SLOW], [end, SLOW]]
        fx = [dict(type="impact", at=a1, styles=["neg", "ink"], center=center, seed=7),
              dict(type="shake", at=a1 + 2, len=6, amp=24, split=9),
              dict(type="shake", at=a2, len=2, amp=8, split=3)]
        return dict(ramp=r, **{"in": round(t_contact - rt(r, a1), 5)}, fx=fx)
    d["make"] = make
    return d


def ramp_freeze(src, t_freeze, z, cx, cy, note, fast=2.6, **kw):
    """Four hats: two lurches toward the camera, then the frame freezes on hat 3 and the camera pushes in (2.5D)."""
    t_freeze = snap(src, t_freeze)
    d = S(src, t_freeze, z, cx, cy, note=note, blend=True, **kw)

    def make(offs):
        r = [[-0.01, SLOW]] + lurch(offs[:3], fast, 2) + [[offs[2] - 0.01, SLOW], [offs[2], 0.0], [offs[4], 0.0]]
        fx = kicks(offs[:3]) + [dict(type="parallax", at=offs[2], len=offs[4] - offs[2], keep="big")]
        return dict(ramp=r, **{"in": round(t_freeze - rt(r, offs[2]), 5)}, fx=fx)
    d["make"] = make
    return d


def punch_in(src, t, z, cx, cy, note, center, speed=1.0, seed=3, izoom=1.05, to=None, **kw):
    """Shot that opens on two impact frames (time held), then plays."""
    t = snap(src, t)
    d = S(src, t, z, cx, cy, speed=speed, note=note, **kw)

    def make(offs):
        n = offs[-1]
        return dict(ramp=[[0, 0.0], [1.99, 0.0], [2, speed], [n, speed]],
                    fx=[dict(type="impact", at=0, styles=["neg", "ink"], center=center, seed=seed, zoom=izoom, **({"to": to} if to else {})),
                        dict(type="shake", at=2, len=5, amp=18, split=7)])
    d["make"] = make
    return d


INTRO = [
    (1, I("DJI_0143", 9.15, 1.3, .62, .45, note="back view skating out (new clip, no faces)")),
    (1, I(C + "7078", 29.93, 1.0, .5, .5, note="warm-up: BUZZARD + LORBACH")),
    (1, I(C + "7087", 8.80, 1.3, .5, .5, note="KIRCHNER back on the ice")),
    (1, I(C + "7082", 53.75, 1.15, .45, .40, note="goalie #33")),
    (1, I(C + "7081", 21.13, 1.0, .5, .5, note="MORRIS close")),
    (1, I(C + "7076", 14.80, 1.25, .42, .45, note="NEWMAN profile")),
    (1, I(C + "7087", 5.50, 1.3, .5, .5, note="KIRCHNER bent forward")),
    (1, I(C + "7078", 23.10, 1.0, .5, .5, note="the squad, crest")),
    (1, I(C + "7088", 17.97, 1.15, .54, .43, note="KOKORIN skating away")),
    (1, I(C + "7181", 22.60, 1.5, .49, .56, note="#20 A, stick across")),
    (1, I(C + "7140", 41.85, 1.35, .5, .5, note="#66 A, stick upright")),
    (1, I(C + "7170", 18.33, 1.5, .5, .42, note="#13 squares up to the camera")),
    (1, I(C + "7079", 30.15, 1.2, .4, .42, note="hand to the helmet, face through the cage")),
    (1, I(C + "7136", 34.37, 2.0, .56, .45, note="captain C stare", pan=9)),
    (2, huddle(37.05, 39.60, a=18, r=12)),
]

W = dict(whip=True)
R = dict(roto=True)
RED_TOP = dict(roi=[0, .28, 1, 1])
DROP = [
    # bar 1 - they come at you: impact frames on the drop, then #86 charges the lens in four lurches
    punch_in(C + "7168", 10.38, 1.5, .45, .5, "THE DROP: NEWMAN A, impact frames", center=(.42, .45), pan=26),
    S(C + "7140", 13.17, 1.8, .36, .52, pan=40, note="#27 at camera"),
    S(C + "7082", 27.07, 1.25, .55, .6, pan=17, note="#58 toward camera"),
    S(C + "7089", 21.97, 1.5, .33, .44, pan=76, note="A stickhandling at camera"),
    ramped(C + "7116", 73.05, 1.5, .5, .62, "RAMP: #86 charges the camera", fast=2.6, pan=80, **W), None, None, None,
    # bar 2 - speed: clone trail, cuts
    S(C + "7153", snap(C + "7153", 23.87), 1.5, .38, .5, pan=-38, note="CLONE TRAIL: KOKORIN stride",
      fx=[dict(type="echo", step=3, n=4, pre=8, alphas=[0.52, 0.36, 0.22, 0.12])]), None,
    S(C + "7142", 21.03, 1.5, .5, .5, pan=-25, note="chased stride"),
    S(C + "7115", 13.00, 1.4, .5, .5, pan=31, note="A facing"),
    S(C + "7171", 28.30, 1.6, .69, .45, pan=50, note="WHITE", **W),
    S(C + "7144", 8.73, 1.7, .39, .45, pan=21, note="ISREL leaning turn"),
    S(C + "7157", 65.60, 1.8, .47, .42, pan=41, note="ROZENBLAT along the boards"),
    S(C + "7121", 28.40, 1.4, .5, .5, pan=-60, note="LAGOS back"),
    # bar 3 - names, then the bass gap: freeze + camera push on the captain
    S(C + "7131", 7.87, 1.3, .56, .5, pan=-32, note="CARPENTER back", **W),
    S(C + "7114", 13.10, 1.4, .36, .62, pan=-31, note="WHITE back"),
    S(C + "7089", 15.33, 1.3, .48, .45, pan=-10, note="NEWMAN back"),
    S(C + "7155", 20.50, 1.4, .5, .5, pan=-19, note="ISREL"),
    frozen(C + "7168", 46.95, 1.4, .50, .645, "BASS GAP: 3D freeze, #22 C", pan=0, **R), None,
    S(C + "7166", 26.03, 1.6, .5, .6, pan=41, note="KIRCHNER back"),
    S(C + "7189", 27.73, 1.3, .42, .55, pan=78, note="KIRCHNER back fast"),
    # bar 4 - THE HIT: run-up, impact frames on contact, slow-motion fall; then the net
    hit(C + "7182", 16.48, 1.5, .6, .5, "THE HIT: ramp + impact frames", center=(.47, .56), pan=58, **W), None, None,
    S(C + "7155", 24.37, 1.6, .6, .5, pan=28, note="LAGOS"),
    S(C + "7155", 56.27, 1.9, .42, .52, pan=18, note="#24 A at camera", **W),
    S(C + "7137", 5.00, 1.5, .5, .5, pan=12, note="two Cats at the net"),
    S(C + "7191", 26.70, 1.3, .55, .6, pan=15, note="VALLEE + net scramble", **RED_TOP),
    S(C + "7109", 27.13, 1.6, .37, .43, pan=30, note="KIRCHNER net front", **RED_TOP),
    # bar 5 - at the net, then ramp into a freeze: the frame stops and the camera pushes through it
    S(C + "7186", 1.20, 1.5, .5, .5, pan=11, note="net scramble", **RED_TOP, **W),
    S(C + "7145", 4.70, 1.7, .40, .47, pan=15, note="#18 facing"),
    S(C + "7138", 7.83, 1.6, .42, .52, pan=0, note="crease"),
    S(C + "7175", 19.70, 1.35, .39, .63, pan=-52, note="GILLAN + NEWMAN"),
    ramp_freeze(C + "7158", 11.378, 1.6, .31, .56, "RAMP -> 3D freeze: toward camera", pan=70, mkeep="red", **R), None, None, None,
    # bar 6
    S(C + "7187", 8.27, 1.9, .55, .385, pan=52, note="MCGEE profile"),
    S(C + "7177", 39.70, 1.6, .41, .52, pan=44, note="#66 toward camera"),
    S(C + "7178", 17.83, 2.0, .65, .50, pan=-11, note="#55 toward camera"),
    S(C + "7117", 20.33, 1.3, .4, .45, pan=-18, note="NEWMAN skating hard"),
    S(C + "7187", 11.20, 1.5, .36, .5, pan=-27, note="MCGEE back", **W),
    S(C + "7135", 12.00, 1.5, .5, .5, pan=-6, note="#56 crouched"),
    S(C + "7079", 2.74, 1.0, .5, .5, pan=30, note="MORRIS back"),
    S(C + "7091", 2.23, 1.3, .55, .6, pan=28, note="BUZZARD stride"),
    # bar 7 - cuts, the second bass gap is the second 3D freeze
    S(C + "7139", 23.73, 1.6, .41, .5, pan=22, note="#27 profile", **W),
    S(C + "7142", 20.00, 1.5, .5, .5, pan=11, note="#10 at camera"),
    S(C + "7172", 56.60, 1.6, .5, .55, pan=2, note="MCGEE + KIRCHNER battle"),
    S(C + "7137", 31.37, 1.4, .6, .5, pan=7, note="#86 leaning into a turn"),
    frozen(C + "7171", 35.183, 1.3, .42, .55, "BASS GAP: 3D freeze, #86", pan=0, **R), None,
    S(C + "7139", 28.47, 1.5, .34, .62, pan=-22, note="SHOATS profile"),
    S(C + "7141", 19.17, 1.6, .48, .5, pan=-32, note="#22"),
    # bar 8 - attack, score, celebrate (the one goal: clip 7121)
    ramped(C + "7123", 14.05, 1.7, .6, .6, "RAMP: VALLEE on the goalie", fast=2.4, pan=4), None,
    ramped(C + "7143", 16.98, 1.8, .72, .42, "RAMP: goalie down, Cat skates away", fast=2.2, pan=-48, **RED_TOP), None,
    S(C + "7121", 17.55, 1.7, .36, .42, speed=0.5, pan=0, note="GOAL: the line celebrates", whip=True, land=True), None,
    punch_in(C + "7121", 10.52, 1.6, .32, .42, "FINAL: impact frames, scorer, stick in the air", center=(.27, .47), speed=0.5, seed=11, izoom=1.75, to=(.45, .5), pan=0, gx=dict(gamma=0.54, sat=0.44)), None,
]

BIG = {"type": "whipthru", "dir": "left", "frames": 11, "lead": 11,
       "via": [dict(src=C + "7166", **{"in": 2.97}, speed=1.0, zoom=1.2, cx=.56, cy=.53),
               dict(src=C + "7089", **{"in": 24.30}, speed=1.0, zoom=1.24, cx=.6, cy=.5)]}


def build6(intro, drop, audio, big=None, check_whips=True):
    assert sum(b for b, _ in intro) == 16 and len(drop) == 64
    plan, beat = [], 0
    for b, d in intro:
        plan.append((BEATS[beat], dict(d), beat)); beat += b
    first_drop = len(plan)
    h = 0
    while h < 64:
        d = drop[h]; assert d is not None, h
        m = 1
        while h + m < 64 and drop[h + m] is None:
            m += 1
        offs = [hat_frame(h + j) - hat_frame(h) for j in range(m + 1)]
        if h + m == 64:
            offs[-1] = TOTAL - hat_frame(h)
        d = dict(d, slot=h, slots=m)
        mk = d.pop("make", None)
        if mk:
            d.update(mk(offs))
        plan.append((hat_frame(h), d, None)); h += m
    starts = [f for f, _, _ in plan] + [TOTAL]
    shots = []
    for i, (f0, d, bt) in enumerate(plan):
        d["f0"], d["f1"] = f0, starts[i + 1]
        if bt is not None:
            d["beat"] = bt
        d.pop("land", None)
        if d.pop("whip", False):
            a, b = plan[i - 1][1]["pan"], d["pan"]
            assert not check_whips or (a * b > 0 and min(abs(a), abs(b)) >= 7), f"whip into shot {i} ({d['note']}) has mismatched camera pans {a} {b}"
            d["trans"] = {"type": "whip", "dir": "left" if b > 0 else "right", "frames": 4, "lead": 3}
        if d.pop("roto", False):
            d["trans"] = {"type": "roto", "pre": 3, "post": 4}
        shots.append(d)
    if big:
        shots[first_drop]["trans"] = big
    return {"fps": FPS, "drop_frame": DROP_F, "total_frames": TOTAL, "fade_out_frames": 21, "audio": audio,
            "song_start": SONG_START, "shots": shots}


def strip_flags(lst):
    return [None if d is None else {k: v for k, v in d.items() if k not in ("whip", "land", "roto")} for d in lst]


def check(prefix):
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image, ImageDraw, ImageFont
    edl = build6([(b, strip_flags([d])[0]) for b, d in INTRO], strip_flags(DROP), AUDIO)
    shots = edl["shots"]

    def work(s):
        n = min(s["f1"] - s["f0"], 60)
        t0, t1 = ramp_time(s, 0), ramp_time(s, n - 1)
        if s.get("slots", 1) > 1 or "ramp" in s and n > 20:
            ks = sorted(set(int(round(x * (n - 1))) for x in np.linspace(0, 1, 6 if n > 20 else 4)))
        else:
            ks = [0, n - 1]
        tiles = [tile(s["src"], ramp_time(s, k), s["zoom"], s["cx"], s["cy"]) for k in ks]
        pan = flow(s["src"], min(t0, t1) - 0.03, max(t1, t0 + 0.26) + 0.03) if t1 - t0 > 0.02 or "ramp" not in s else 0.0
        return tiles, pan, ks

    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(work, shots))
    pans = {key(s): round(r[1], 1) for s, r in zip(shots, res)}
    json.dump(pans, open(PANS, "w"), indent=1)
    font = ImageFont.truetype("arial.ttf", 17)
    cells = []
    for s, (tiles, pan, ks) in zip(shots, res):
        for j, t in enumerate(tiles):
            im = Image.fromarray(t)
            d = ImageDraw.Draw(im)
            if j == 0:
                d.text((4, 4), f"{label(s)} {s['src'][-4:]}@{s['in']}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
                d.text((4, 26), f"pan {pan:+.0f} ({s['f1'] - s['f0']}f)", font=font, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
                d.line([(0, 0), (0, 384)], fill=(255, 255, 0), width=3)
            else:
                d.text((4, 4), f"k{ks[j]} {ramp_time(s, ks[j]):.2f}", font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
            cells.append(im)
    per = 40
    for si in range(math.ceil(len(cells) / per)):
        chunk = cells[si * per:(si + 1) * per]
        sheet = Image.new("RGB", (10 * 216, math.ceil(len(chunk) / 10) * 384))
        for j, im in enumerate(chunk):
            sheet.paste(im, ((j % 10) * 216, (j // 10) * 384))
        sheet.save(f"{prefix}_{si}.jpg", quality=86)
    allshots = [d for _, d in INTRO] + [d for d in DROP if d is not None]
    for i, d in enumerate(allshots):
        if d.get("whip"):
            a, b = pans[key(shots[i - 1])], pans[key(shots[i])]
            ok = a * b > 0 and min(abs(a), abs(b)) >= 7
            print(f"whip into {i:2d} {d['note']:34s} prev {a:+6.1f} this {b:+6.1f} {'ok' if ok or d.get('land') else 'MISMATCH'}{' (land)' if d.get('land') else ''}")
    for s, r in zip(shots, res):
        print(f"{label(s):4s} {s['src']}@{s['in']:6.2f} pan {r[1]:+6.1f} declared {s.get('pan', 0):+5.0f} src {ramp_time(s, 0):.2f}-{ramp_time(s, s['f1'] - s['f0']):.2f}  {s['note']}")


def make(path):
    pans = json.load(open(PANS)) if os.path.exists(PANS) else {}
    probe = build6([(b, strip_flags([d])[0]) for b, d in INTRO], strip_flags(DROP), AUDIO)       # resolves the anchored in-points
    ins = [s["in"] for s in probe["shots"]]

    def fix(lst, it):
        out, prev = [], None
        for d in lst:
            if d is None:
                out.append(None); continue
            d = dict(d)
            d["pan"] = pans.get(f"{d['src']}@{next(it)}", d.get("pan", 0))
            if d.get("land") and prev is not None:             # whip that lands on a (near) static shot
                d["pan"] = math.copysign(max(abs(d["pan"]), 7), prev["pan"])
            out.append(d); prev = d
        return out

    it = iter(ins)
    intro = fix([d for _, d in INTRO], it)
    drop = fix(DROP, it)
    edl = build6([(b, d) for (b, _), d in zip(INTRO, intro)], drop, AUDIO, big=BIG)
    dump(edl, path)
    for s in edl["shots"]:
        if s.get("fx") or s.get("trans", {}).get("type") == "roto":
            print(f"  fx {label(s):4s} {s.get('trans', {}).get('type', ''):6s} {[e['type'] + '@' + str(e.get('at', '')) for e in s.get('fx', [])]}")


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(sys.argv[2])
    else:
        make(sys.argv[2])
