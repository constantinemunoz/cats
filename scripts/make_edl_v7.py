"""make_edl_v7.py out.json [audio.wav]

v7 = the v6 cut with
  intro : seven shots of two trumpet hits each (was fourteen of one), every one with the huddle's speed ramp
          (slow, a burst, and it lands slow again ON the second trumpet hit); the huddle itself is untouched
  hype  : every v6 effect gone (impact frames, parallax freezes, clone trail, roto fades, shakes, time holds / lurches).
          In their place, full-frame photographic effects only, repeated on the music's structure:
            flash   exposure pop that settles in a few frames      - bar downbeats that are not whips, the hit, the final
            dim     the picture falls to dark                      - the shot before each bass gap
            bw      black-and-white slow motion with a soft glow   - the second bass gap
            alt     strobe intercut of two shots, 2 frames each    - the two hats before bar 5 and before bar 8
            ramps   one smooth ramp per shot, never a hold
          and one After Effects shot (Saber) over the first bass gap.
Grades ("g") are carried over from v6 / v5 for every shot whose clip and crop did not change.
"""
import sys, os, json, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src5 import ramp_time
from edl5lib import TOTAL, DROP_F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v6 = json.load(open(os.path.join(ROOT, "edit", "edl_v6.json")))
v5 = json.load(open(os.path.join(ROOT, "edit", "edl_v5.json")))
C = "CON_"


def at(edl, f0):
    return copy.deepcopy(next(s for s in edl["shots"] if s["f0"] == f0))


def grade_of(src, zoom, cx, cy):
    for e in (v6, v5):
        for s in e["shots"]:
            if s["src"] == src and abs(s["zoom"] - zoom) < 1e-6 and abs(s["cx"] - cx) < 1e-6 and abs(s["cy"] - cy) < 1e-6:
                return copy.deepcopy(s["g"])
    return None


def consumed(ramp, k):
    return ramp_time({"in": 0.0, "ramp": ramp}, k)


def plain(s):
    """A shot with nothing on it: no effect, no hold, no v6 transition."""
    for k in ("fx", "mkeep", "ramp", "blend", "slot", "slots"):
        s.pop(k, None)
    if s.get("trans", {}).get("type") == "roto":
        del s["trans"]
    return s


def ramped(s, ramp, anchor, t_anchor, note=None):
    """Smooth ramp; source time t_anchor sits on frame offset `anchor`."""
    s["ramp"] = ramp
    s["blend"] = True
    s["in"] = round(t_anchor - consumed(ramp, anchor), 5)
    s["speed"] = 1.0
    if note:
        s["note"] = note
    return s


# ------------------------------------------------------------------ intro
CUTS = [0, 58, 115, 172, 230, 287, 344, 401]
HITS = [30, 87, 144, 201, 258, 315, 372]                   # the second trumpet hit inside each shot
INTRO = [  # src, zoom, cx, cy, source time ON the second hit, peak speed of the burst, note
    ("DJI_0143", 1.3, .62, .45, 9.40, 3.0, "back view skating out (no faces)"),
    (C + "7078", 1.0, .50, .50, 31.10, 4.0, "warm-up: along the line, BUZZARD + LORBACH"),
    (C + "7170", 1.5, .50, .42, 19.00, 4.0, "#13 squares up to the camera"),
    (C + "7082", 1.15, .45, .40, 54.28, 3.0, "goalie #33"),
    (C + "7088", 1.15, .54, .43, 18.90, 4.0, "KOKORIN skating away"),
    (C + "7081", 1.0, .50, .50, 21.35, 7.2, "helmets close -> MORRIS"),
    (C + "7136", 2.0, .56, .45, 34.30, 4.0, "captain C stare"),
]
shots = []
for i, (src, z, cx, cy, t_land, peak, note) in enumerate(INTRO):
    f0, f1 = CUTS[i], CUTS[i + 1]
    h = HITS[i] - f0
    ramp = [[0, 0.5], [h - 12, 0.5], [h - 6, peak], [h, 0.5]]          # the huddle's shape
    d = dict(src=src, zoom=z, cx=cx, cy=cy, speed=0.5, pan=0.0, blend=True, ramp=ramp, note=note, f0=f0, f1=f1, beat=2 * i)
    d["in"] = round(t_land - consumed(ramp, h), 5)
    g = grade_of(src, z, cx, cy)
    if g:
        d["g"] = g
    shots.append(d)
shots[0]["fx"] = [dict(type="flash", at=0, len=8, stops=4.5)]            # the film opens out of white
shots.append(at(v6, 401))                                               # THE HUDDLE: exactly as it was

# ------------------------------------------------------------------ hype
FL = dict(type="flash", at=0, len=6, stops=1.6)                         # light: a bar starts
FS = dict(type="flash", at=0, len=7, stops=2.8)                         # strong
drop = at(v6, 458); plain(drop); drop.update({"in": 10.38, "speed": 1.0}); drop["fx"] = [dict(FS)]
drop["note"] = "THE DROP: NEWMAN A"
shots.append(drop)
for f0 in (465, 472, 479):
    shots.append(plain(at(v6, f0)))

s = plain(at(v6, 487))                                                  # #86 charges the camera: fast, then slow as he arrives
shots.append(ramped(s, [[0, 2.2], [8, 2.2], [14, 0.5], [28, 0.5]], 14, 73.75, "RAMP: #86 charges the camera"))

s = plain(at(v6, 515)); s["f1"] = 522; s["in"] = 23.87; s["note"] = "KOKORIN stride"; s["fx"] = [dict(FL)]
shots.append(s)
shots.append(plain(at(v5, 522)))
for f0 in (529, 537, 544, 551, 558, 565, 572, 579, 587):
    shots.append(plain(at(v6, f0)))
s = plain(at(v6, 594)); s["fx"] = [dict(type="dim", at=0, len=7, to=0.06)]
shots.append(s)

s = plain(at(v5, 829))                                                   # first bass gap + two hats: the After Effects shot
s.update({"f0": 601, "f1": 629, "in": 35.02, "speed": 0.5, "ae": "saber", "note": "SABER (After Effects): #86 in slow motion"})
shots.append(s)

s = plain(at(v6, 629)); s.pop("trans", None)                            # THE HIT: fast in, slow ON the contact, released
ramped(s, [[0, 1.6], [4, 1.6], [7, 0.35], [13, 0.35], [17, 1.0], [22, 1.0]], 7, 16.46, "THE HIT: ramp, slow on the contact")
s["fx"] = [dict(type="flash", at=7, len=5, stops=2.4)]
shots.append(s)
for f0 in (651, 658, 665):
    shots.append(plain(at(v6, f0)))
s = plain(at(v6, 672)); s["f1"] = 686; s["alt"] = plain(at(v6, 679)); s["alt_step"] = 2
s["note"] = "STROBE: net scramble x KIRCHNER net front"
shots.append(s)
for f0 in (686, 694, 701, 708):
    shots.append(plain(at(v6, f0)))

s = plain(at(v6, 715)); s.pop("trans", None)                            # toward the camera: fast, then slow as he arrives
shots.append(ramped(s, [[0, 1.8], [9, 1.8], [14, 0.5], [29, 0.5]], 14, 11.42, "RAMP: toward the camera"))
s = plain(at(v6, 744)); s["fx"] = [dict(FL)]
shots.append(s)
for f0 in (751, 758, 765, 772, 779, 786, 794, 801, 808, 815):
    shots.append(plain(at(v6, f0)))
s = plain(at(v6, 822)); s["fx"] = [dict(type="dim", at=0, len=7, to=0.06)]
shots.append(s)

s = plain(at(v5, 601)); s.update({"f0": 829, "f1": 844}); s["fx"] = [dict(type="bw", glow=0.45)]   # second bass gap: black and white, slow
s["note"] = "BASS GAP: #56 through the cage, black and white"
shots.append(s)
s = plain(at(v6, 844)); s["f1"] = 858; s["alt"] = plain(at(v6, 851)); s["alt_step"] = 2
s["note"] = "STROBE: SHOATS x #22"
shots.append(s)

s = plain(at(v6, 858))                                                  # the goal: attack, score, celebrate
ramped(s, [[0, 1.6], [5, 1.6], [8, 0.5], [14, 0.5]], 0, 14.05, "RAMP: VALLEE on the goalie")
s["fx"] = [dict(FL)]
shots.append(s)
s = plain(at(v6, 872))
shots.append(ramped(s, [[0, 1.6], [5, 1.6], [8, 0.5], [14, 0.5]], 0, 16.98, "RAMP: goalie down, Cat skates away"))
shots.append(plain(at(v6, 886)))
s = plain(at(v6, 901)); s.update({"in": 10.50, "speed": 0.5}); s["fx"] = [dict(FS)]
s["note"] = "FINAL: scorer, stick in the air"
shots.append(s)

# ------------------------------------------------------------------ checks + write
for a, b in zip(shots, shots[1:]):
    assert a["f1"] == b["f0"], (a["f0"], a["f1"], b["f0"])
assert shots[0]["f0"] == 0 and shots[-1]["f1"] == TOTAL
edl = {k: v for k, v in v6.items() if k != "shots"}
edl["shots"] = shots
if len(sys.argv) > 2:
    edl["audio"] = sys.argv[2]
json.dump(edl, open(sys.argv[1], "w"), indent=1)
for i, s in enumerate(shots):
    n = s["f1"] - s["f0"]
    tr = s.get("trans", {})
    extra = " ".join(f"{e['type']}@{e.get('at', 0)}" for e in s.get("fx", [])) + (" alt:" + s["alt"]["src"][-4:] if "alt" in s else "")
    print(f"{i:2d} f{s['f0']:3d}-{s['f1']:3d} ({n:2d}) {s['src'][-4:]} src {ramp_time(s, 0):6.2f}-{ramp_time(s, n):6.2f} "
          f"{'ramp' if 'ramp' in s else 'x' + str(s['speed']):5s} {tr.get('type', 'cut'):8s} {'g' if 'g' in s else 'NO GRADE'} {extra:16s} {s['note']}")
print(len(shots), "shots")
