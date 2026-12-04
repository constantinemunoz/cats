"""make_edl_v5.py check out_prefix   -> contact sheets (first + last frame of every shot at its crop) + measured pans (edit/pans5.json)
make_edl_v5.py build out.json     -> EDL on the original-speed hi-hat grid (uses the measured pans for the whip checks)

v5: the song at its original speed; a new intro (the six off-ice openers and the confused-face shot are gone, on-ice
slow motion instead) that ends on the huddle, held for two trumpet hits with a speed ramp into the break; the goal
(clip 7121) closes the drop.
"""
import sys, os, json, math
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edl5lib import S, I, build, dump, FPS, DROP_F
from src5 import src_path, src_geom, src_fps, tile, ramp_time
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "edit", "v5_audio.wav")
PANS = os.path.join(ROOT, "edit", "pans5.json")
C = "CON_"


def huddle(t_in, t_break, a=19, r=10):
    """The huddle from below, two trumpet hits long: slow motion for `a` frames, a quick speed-up over `r` frames that
    jumps to t_break (they start to leave), then slow motion again."""
    need = (t_break - (t_in + a * 0.5 / FPS)) * FPS            # source frames the ramp has to cover
    peak = 0.5 + (need - r * 0.5) / (r / 2)
    return dict(src="DJI_0139", **{"in": t_in}, zoom=1.0, cx=.5, cy=.5, speed=0.5, pan=0.0, blend=True, mode="off",
                ramp=[[0, 0.5], [a, 0.5], [a + r / 2, round(peak, 3)], [a + r, 0.5]], note="HUDDLE: slow, speed-up, they leave")


INTRO = [
    (1, I(C + "7099", 17.43, 1.25, .5, .55, note="ASMAR walks to the rink", mode="off")),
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
    (1, I(C + "7180", 14.45, 1.4, .5, .42, note="#18 walks at the camera")),
    (1, I(C + "7178", 54.77, 1.7, .6, .66, note="#5 looks up")),
    (1, I(C + "7136", 34.37, 2.0, .56, .45, note="captain C stare", pan=9)),
    (2, huddle(37.05, 39.60, a=18, r=12)),
]

FINAL_KW = dict(whip=True, land=True)

W = dict(whip=True)
DROP = [
    # bar 1 - they come at you
    S(C + "7168", 10.38, 1.5, .45, .5, pan=26, note="NEWMAN A at camera"),
    S(C + "7140", 13.17, 1.8, .36, .52, pan=40, note="#27 at camera"),
    S(C + "7082", 27.07, 1.25, .55, .6, pan=17, note="#58 toward camera"),
    S(C + "7089", 21.97, 1.5, .33, .44, pan=76, note="A stickhandling at camera"),
    S(C + "7155", 56.27, 1.9, .42, .52, pan=18, note="#24 A at camera", **W),
    S(C + "7171", 6.20, 1.6, .45, .60, pan=23, note="#86 toward camera"),
    S(C + "7116", 73.70, 1.5, .5, .62, pan=80, note="#86 hard at camera"),
    S(C + "7142", 13.60, 1.5, .45, .5, pan=-21, note="#27 + #13"),
    # bar 2 - speed
    S(C + "7153", 23.87, 1.5, .38, .5, pan=-38, note="KOKORIN stride", **W),
    S(C + "7166", 44.40, 1.5, .37, .58, pan=-30, note="KIRCHNER profile"),
    S(C + "7142", 21.03, 1.5, .5, .5, pan=-25, note="chased stride"),
    S(C + "7115", 13.00, 1.4, .5, .5, pan=31, note="A facing"),
    S(C + "7171", 28.30, 1.6, .69, .45, pan=50, note="WHITE", **W),
    S(C + "7144", 8.73, 1.7, .39, .45, pan=21, note="ISREL leaning turn"),
    S(C + "7157", 65.60, 1.8, .47, .42, pan=41, note="ROZENBLAT along the boards"),
    S(C + "7121", 28.40, 1.4, .5, .5, pan=-60, note="LAGOS back"),
    # bar 3 - names
    S(C + "7131", 7.87, 1.3, .56, .5, pan=-32, note="CARPENTER back", **W),
    S(C + "7114", 13.10, 1.4, .36, .62, pan=-31, note="WHITE back"),
    S(C + "7089", 15.33, 1.3, .48, .45, pan=-10, note="NEWMAN back"),
    S(C + "7155", 20.50, 1.4, .5, .5, pan=-19, note="ISREL"),
    S(C + "7194", 4.20, 1.4, .5, .45, speed=0.5, note="BASS GAP close-up"), None,
    S(C + "7166", 26.03, 1.6, .5, .6, pan=41, note="KIRCHNER back"),
    S(C + "7189", 27.73, 1.3, .42, .55, pan=78, note="KIRCHNER back fast"),
    # bar 4 - battle
    S(C + "7182", 16.50, 1.6, .56, .47, pan=58, note="THE HIT", **W),
    S(C + "7109", 14.37, 1.5, .5, .62, pan=0, note="KIRCHNER battle"),
    S(C + "7177", 24.00, 1.5, .5, .42, pan=-14, note="SHOATS battle"),
    S(C + "7157", 51.67, 1.5, .5, .5, pan=-23, note="ROZENBLAT at the net"),
    S(C + "7168", 46.92, 1.4, .58, .62, pan=-39, note="#22 C toward camera", **W),
    S(C + "7137", 5.00, 1.5, .5, .5, pan=12, note="two Cats at the net"),
    S(C + "7191", 26.70, 1.3, .55, .6, pan=15, note="VALLEE + net scramble", roi=[0, .28, 1, 1]),
    S(C + "7109", 27.13, 1.6, .37, .43, pan=30, note="KIRCHNER net front", roi=[0, .28, 1, 1]),
    # bar 5 - at the net
    S(C + "7186", 1.20, 1.5, .5, .5, pan=11, note="net scramble", roi=[0, .28, 1, 1], **W),
    S(C + "7145", 4.70, 1.7, .40, .47, pan=15, note="#18 facing"),
    S(C + "7138", 7.83, 1.6, .42, .52, pan=0, note="crease"),
    S(C + "7175", 19.70, 1.35, .39, .63, pan=-52, note="GILLAN + NEWMAN"),
    S(C + "7139", 28.47, 1.5, .34, .62, pan=-22, note="SHOATS profile", **W),
    S(C + "7155", 24.37, 1.6, .6, .5, pan=36, note="LAGOS"),
    S(C + "7189", 13.50, 2.0, .42, .45, pan=39, note="7189 facing", roi=[0, .28, 1, 1]),
    S(C + "7172", 68.20, 1.7, .42, .60, pan=29, note="BUZZARD back"),
    # bar 6
    S(C + "7187", 8.27, 1.9, .55, .385, pan=52, note="MCGEE profile", **W),
    S(C + "7177", 39.70, 1.6, .41, .52, pan=44, note="#66 toward camera"),
    S(C + "7178", 17.83, 2.0, .65, .50, pan=-11, note="#55 toward camera"),
    S(C + "7117", 20.33, 1.3, .4, .45, pan=-18, note="NEWMAN skating hard"),
    S(C + "7187", 11.20, 1.5, .36, .5, pan=-27, note="MCGEE back", **W),
    S(C + "7135", 12.00, 1.5, .5, .5, pan=-6, note="#56 crouched"),
    S(C + "7079", 2.74, 1.0, .5, .5, pan=30, note="MORRIS back"),
    S(C + "7091", 2.23, 1.3, .55, .6, pan=28, note="BUZZARD stride"),
    # bar 7
    S(C + "7139", 23.73, 1.6, .41, .5, pan=22, note="#27 profile", **W),
    S(C + "7142", 20.00, 1.5, .5, .5, pan=11, note="#10 at camera"),
    S(C + "7172", 56.60, 1.6, .5, .55, pan=2, note="MCGEE + KIRCHNER battle"),
    S(C + "7137", 31.37, 1.4, .6, .5, pan=7, note="#86 leaning into a turn"),
    S(C + "7171", 35.15, 1.3, .42, .55, speed=0.5, note="BASS GAP #86 portrait"), None,
    S(C + "7158", 11.47, 1.6, .31, .56, pan=70, note="toward camera fast"),
    S(C + "7141", 19.17, 1.6, .48, .5, pan=-32, note="#22"),
    # bar 8 - attack, score, celebrate (the one goal: clip 7121)
    S(C + "7182", 48.23, 1.6, .31, .52, pan=-7, note="#66 driving low", **W),
    S(C + "7123", 14.70, 1.7, .6, .6, pan=4, note="VALLEE on the goalie"),
    S(C + "7143", 17.30, 1.8, .72, .42, pan=-48, note="goalie down, Cat skates away", roi=[0, .28, 1, 1]),
    S(C + "7121", 17.62, 1.7, .36, .42, pan=0, note="GOAL: the line celebrates"),
    S(C + "7121", 10.40, 1.6, .36, .42, speed=0.5, pan=0, note="FINAL: scorer, stick in the air", **FINAL_KW), None, None, None,
]

BIG = {"type": "whipthru", "dir": "left", "frames": 11, "lead": 9,
       "via": [dict(src=C + "7166", **{"in": 2.97}, speed=1.0, zoom=1.2, cx=.56, cy=.53),
               dict(src=C + "7089", **{"in": 24.30}, speed=1.0, zoom=1.24, cx=.6, cy=.5)]}

FW, FH = 216, 384


def key(d):
    return f"{d['src']}@{d['in']}"


def flow(clip, a, b):
    vf = ("transpose=2," if clip.startswith("CON_") else "") + f"scale={FW}:{FH},format=gray"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, a):.3f}", "-t", f"{b - a:.3f}", "-i", src_path(clip),
                        "-vf", vf, "-f", "rawvideo", "-"], capture_output=True)
    n = len(r.stdout) // (FW * FH)
    fr = np.frombuffer(r.stdout[:n * FW * FH], np.uint8).reshape(n, FH, FW).astype(np.float32)
    win = cv2.createHanningWindow((FW, FH), cv2.CV_32F)
    dx = [cv2.phaseCorrelate(fr[i - 1], fr[i], win)[0][0] for i in range(1, n)]
    return float(-np.median(dx) / FW * src_fps(clip) * 100) if dx else 0.0


def plain(lst):
    out = []
    for d in lst:
        if d is None:
            out.append(None); continue
        d = dict(d); d.pop("whip", None); d.pop("land", None)
        out.append(d)
    return out


def label(s):
    return f"i{s['beat']}" if "beat" in s else f"h{s['slot']}"


def check(prefix):
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image, ImageDraw, ImageFont
    edl = build([(b, plain([d])[0]) for b, d in INTRO], plain(DROP), AUDIO)
    shots = edl["shots"]

    def work(s):
        n = min(s["f1"] - s["f0"], 60)
        t0 = s["in"]; t1 = ramp_time(s, n - 1)
        if "ramp" in s:
            ts = [ramp_time(s, k) for k in (0, 18, 24, 29, 38, 47)]
            return [tile(s["src"], t, s["zoom"], s["cx"], s["cy"]) for t in ts], 0.0
        mid = (t0 + t1) / 2; half = max((t1 - t0) / 2, 0.13)
        return [tile(s["src"], t0, s["zoom"], s["cx"], s["cy"]), tile(s["src"], t1, s["zoom"], s["cx"], s["cy"])], flow(s["src"], mid - half - 0.03, mid + half + 0.03)

    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(work, shots))
    pans = {key(s): round(r[1], 1) for s, r in zip(shots, res)}
    json.dump(pans, open(PANS, "w"), indent=1)
    font = ImageFont.truetype("arial.ttf", 17)
    cells = []
    for s, (tiles, pan) in zip(shots, res):
        for j, t in enumerate(tiles):
            im = Image.fromarray(t)
            if j == 0:
                d = ImageDraw.Draw(im)
                d.text((4, 4), f"{label(s)} {s['src'][-4:]}@{s['in']}", font=font, fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
                d.text((4, 26), f"pan {pan:+.0f} ({s['f1'] - s['f0']}f)", font=font, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
                ImageDraw.Draw(im).line([(0, 0), (0, 384)], fill=(255, 255, 0), width=3)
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
            a, b = pans[key(allshots[i - 1])], pans[key(d)]
            ok = a * b > 0 and min(abs(a), abs(b)) >= 7
            print(f"whip into {i:2d} {d['note']:28s} prev {a:+6.1f} this {b:+6.1f} {'ok' if ok or d.get('land') else 'MISMATCH'}{' (land)' if d.get('land') else ''}")
    for s, r in zip(shots, res):
        print(f"{label(s):4s} {s['src']}@{s['in']:6.2f} pan {r[1]:+6.1f} declared {s.get('pan', 0):+5.0f}  {s['note']}")


def make(path):
    pans = json.load(open(PANS)) if os.path.exists(PANS) else {}

    def fix(lst):
        out, prev = [], None
        for d in lst:
            if d is None:
                out.append(None); continue
            d = dict(d)
            d["pan"] = pans.get(key(d), d.get("pan", 0))
            if d.pop("land", False) and prev is not None:      # whip that lands on a (near) static shot
                d["pan"] = math.copysign(max(abs(d["pan"]), 7), prev["pan"])
            out.append(d); prev = d
        return out

    intro = fix([d for _, d in INTRO])
    drop = fix(DROP)
    edl = build([(b, d) for (b, _), d in zip(INTRO, intro)], drop, AUDIO, big=BIG)
    dump(edl, path)


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check(sys.argv[2])
    else:
        make(sys.argv[2])
