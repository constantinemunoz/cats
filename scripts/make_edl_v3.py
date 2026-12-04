"""v3 EDL.
Music: video 0 = song 15.31 s, a hair before the trumpet chord that enters just ahead of the vocal (15.335).
The trumpets hit every 2 beats (0.952 s at 126 BPM); the 808 drop is at song 30.569 = video 15.259.
INTRO  16 shots, one cut on every trumpet hit, all 50% slow motion, locked off (static or stabilised).
DROP   a cut every half beat (8 a bar); the two bars where the bass drops out get a one-beat slow close-up.
       Whips: horizontal only, between on-ice shots whose real camera pans go the same way.
       Punch-ins ("p") continue the same play a half beat later on a tighter frame.
The huddle launches up into the rink lights and lands on the first drop shot (lightwarp).
"""
import json, sys
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402

BEAT = 60 / 126
START = 15.31
DROP = 30.569 - START
TAIL = 1.0
END = DROP + 32 * BEAT + TAIL
MP3 = paths.SONG_MP3


def S(src, t, z=1.0, cx=0.5, cy=0.5, speed=1.0, pan=0.0, whip=False, note="", **kw):
    d = dict(src=src, **{"in": t}, zoom=z, cx=cx, cy=cy, speed=speed, pan=pan, note=note, **kw)
    if whip:
        d["trans"] = {"type": "whip", "frames": 4}
    return d


def I(src, t, z=1.0, cx=0.5, cy=0.5, note="", stab=None, wb=0.6, **kw):
    d = S(src, t, z, cx, cy, speed=0.5, note=note, wb_auto=wb, **kw)
    if stab:
        d["stab"] = stab
    return d


intro = [
    I("CON_7099", 52.40, 1.3, 0.5, 0.5, "BUZZARD #10 lacing up, top-down"),
    I("CON_7099", 53.50, 2.0, 0.5, 0.73, "hands on the laces"),
    I("CON_7095", 1.00, 1.3, 0.4, 0.5, "helmet detail"),
    I("CON_7163", 1.00, 1.3, 0.55, 0.45, "helmet + cage profile", stab="all"),
    I("CON_7074", 5.30, 1.3, 0.5, 0.45, "goalie mask, crest", stab="all"),
    I("CON_7074", 5.85, 2.0, 0.5, 0.28, "goalie eyes through the cage", stab="all"),
    I("CON_7096", 3.60, 1.4, 0.5, 0.42, "walking out through the locker hall"),
    I("CON_7070", 9.85, 1.3, 0.55, 0.45, "the A coming down the tunnel", stab="bg"),
    I("CON_7106", 3.00, 1.3, 0.5, 0.5, "SANDER #33 from behind", stab="all"),
    I("CON_7076", 13.60, 1.35, 0.38, 0.42, "NEWMAN profile, shallow focus", stab="all"),
    I("CON_7134", 2.30, 1.6, 0.38, 0.42, "helmets down the bench", stab="all"),
    I("CON_7090", 5.50, 1.2, 0.5, 0.5, "team huddle on the ice", stab="all"),
    I("CON_7090", 6.20, 1.9, 0.55, 0.42, "arms locked in the huddle", stab="all"),
    I("DJI_0139", 24.00, 1.0, 0.5, 0.5, "inside the huddle, looking up", wb=0.4),
    I("DJI_0139", 30.00, 1.5, 0.5, 0.66, "faces in the huddle", wb=0.4),
    I("DJI_0139", 33.00, 1.0, 0.5, 0.5, "huddle, then up into the lights", wb=0.4),
]
assert len(intro) == 16

W_ = True
H_ = None   # hold previous shot through this half beat
drop = [
    # bar 1
    S("CON_7168", 10.38, 1.5, 0.45, 0.50, pan=+26, note="NEWMAN #20 A at camera"),
    S("CON_7168", 10.62, 2.0, 0.40, 0.40, pan=+26, note="p NEWMAN"),
    S("CON_7137", 31.37, 1.4, 0.60, 0.50, pan=+32, note="KOKORIN #86 lean"),
    S("CON_7115", 13.00, 1.4, 0.50, 0.50, pan=+31, note="BILOTTA #66 A"),
    S("CON_7166", 26.03, 1.6, 0.50, 0.60, pan=+41, whip=W_, note="KIRCHNER #18"),
    S("CON_7116", 21.93, 1.5, 0.50, 0.50, pan=+16, note="LAGOS/KIRCHNER net front"),
    S("CON_7116", 22.17, 1.9, 0.62, 0.50, pan=+16, note="p net front"),
    S("CON_7171", 28.30, 1.4, 0.55, 0.50, pan=+50, note="WHITE #61"),
    # bar 2
    S("CON_7187", 8.27, 1.5, 0.45, 0.50, pan=+52, whip=W_, note="MCGEE #5 close"),
    S("CON_7142", 20.00, 1.5, 0.50, 0.50, pan=+11, note="BUZZARD #10 drive"),
    S("CON_7142", 20.24, 2.0, 0.43, 0.45, pan=+11, note="p BUZZARD"),
    S("CON_7142", 21.03, 1.5, 0.50, 0.50, pan=-25, note="BUZZARD through #19"),
    S("CON_7153", 23.87, 1.5, 0.38, 0.50, pan=-38, whip=W_, note="KOKORIN stride"),
    S("CON_7153", 24.11, 2.0, 0.55, 0.48, pan=-38, note="p KOKORIN"),
    S("CON_7114", 13.10, 1.4, 0.50, 0.60, pan=-31, note="WHITE #61"),
    S("CON_7117", 20.33, 1.3, 0.40, 0.45, pan=-18, note="NEWMAN profile"),
    # bar 3
    S("CON_7166", 46.77, 1.4, 0.50, 0.50, pan=-44, whip=W_, note="KIRCHNER"),
    S("CON_7157", 51.67, 1.5, 0.50, 0.50, pan=-23, note="ROZENBLAT net scramble"),
    S("CON_7157", 51.91, 2.0, 0.53, 0.50, pan=-23, note="p scramble"),
    S("CON_7142", 13.60, 1.5, 0.62, 0.50, pan=-21, note="ROZENBLAT profile"),
    S("CON_7194", 4.20, 1.4, 0.50, 0.45, speed=0.5, pan=+4, note="BASS GAP: #56 cage profile, slow"),
    H_,
    S("CON_7138", 7.83, 1.4, 0.40, 0.60, pan=0, note="VERGOS #77 at the crease"),
    S("CON_7155", 9.30, 1.5, 0.50, 0.50, pan=+22, note="KOKORIN vs #29"),
    # bar 4
    S("CON_7135", 11.40, 1.5, 0.60, 0.60, pan=+21, whip=W_, note="CARPENTER #56 drive"),
    S("CON_7144", 8.60, 1.4, 0.50, 0.50, pan=+16, note="ISREL #96 turn"),
    S("CON_7116", 61.90, 1.6, 0.50, 0.50, pan=+17, note="LORBACH battle"),
    S("CON_7141", 9.00, 1.5, 0.50, 0.60, pan=+36, note="FORD #57 to the net"),
    S("CON_7186", 1.20, 1.5, 0.50, 0.50, pan=+11, whip=W_, note="KIRCHNER at the net"),
    S("CON_7186", 1.44, 2.0, 0.52, 0.45, pan=+11, note="p at the net"),
    S("CON_7137", 5.00, 1.5, 0.50, 0.50, pan=+12, note="two Cats at the net"),
    S("CON_7154", 17.10, 1.5, 0.50, 0.58, pan=+17, note="ROZENBLAT face"),
    # bar 5
    S("CON_7140", 41.30, 1.3, 0.50, 0.47, pan=+21, whip=W_, note="BILOTTA #66 A"),
    S("CON_7156", 39.10, 1.4, 0.50, 0.50, pan=+16, note="FORD #57"),
    S("CON_7155", 20.50, 1.4, 0.50, 0.50, pan=-19, note="ISREL battle"),
    S("CON_7155", 20.74, 1.9, 0.57, 0.54, pan=-19, note="p ISREL battle"),
    S("CON_7187", 11.20, 1.4, 0.50, 0.50, pan=-27, whip=W_, note="MCGEE #5"),
    S("CON_7139", 30.00, 1.5, 0.50, 0.50, pan=-44, note="SHOATS #13"),
    S("CON_7109", 14.37, 1.5, 0.50, 0.62, pan=-9, note="KIRCHNER vs #74"),
    S("CON_7109", 14.61, 1.9, 0.50, 0.66, pan=-9, note="p KIRCHNER vs #74"),
    # bar 6
    S("CON_7143", 17.30, 1.8, 0.72, 0.42, pan=-48, whip=W_, note="ISREL at the net"),
    S("CON_7143", 6.30, 2.0, 0.62, 0.38, pan=-10, note="ISREL board battle"),
    S("CON_7143", 5.33, 2.0, 0.45, 0.32, pan=-9, note="KOKORIN with the puck"),
    S("CON_7121", 28.40, 1.4, 0.50, 0.50, pan=-60, note="LAGOS #22"),
    S("CON_7140", 32.00, 1.4, 0.50, 0.50, pan=-57, whip=W_, note="BILOTTA + MCGEE"),
    S("CON_7135", 12.00, 1.5, 0.50, 0.50, pan=-28, note="CARPENTER #56"),
    S("CON_7182", 33.43, 1.5, 0.50, 0.45, pan=-30, note="BILOTTA #66"),
    S("CON_7166", 54.00, 1.4, 0.50, 0.50, pan=-14, note="KIRCHNER"),
    # bar 7
    S("CON_7168", 9.10, 1.8, 0.66, 0.47, pan=-10, whip=W_, note="NEWMAN"),
    S("CON_7168", 10.90, 1.5, 0.50, 0.50, pan=+37, note="NEWMAN close"),
    S("CON_7157", 50.70, 1.5, 0.50, 0.50, pan=+24, note="ROZENBLAT #27"),
    S("CON_7116", 67.57, 1.6, 0.50, 0.50, pan=+14, note="ISREL + KOKORIN"),
    S("CON_7194", 1.03, 1.45, 0.42, 0.45, speed=0.5, pan=-9, note="BASS GAP: #56 close, slow"),
    H_,
    S("CON_7137", 36.23, 1.35, 0.55, 0.60, pan=-1, note="LORBACH + VERGOS"),
    S("CON_7155", 7.10, 1.4, 0.45, 0.50, pan=+20, note="KOKORIN + captain"),
    # bar 8
    S("CON_7153", 17.03, 1.6, 0.66, 0.45, pan=+10, whip=W_, note="KOKORIN + LORBACH"),
    S("CON_7121", 34.23, 1.5, 0.50, 0.50, pan=+3, note="KIRCHNER + teammate"),
    S("CON_7157", 45.50, 1.4, 0.50, 0.50, pan=-7, note="net front"),
    S("CON_7155", 18.37, 1.5, 0.50, 0.60, pan=+7, note="ISREL #96"),
    S("CON_7136", 34.37, 1.7, 0.53, 0.57, speed=0.5, pan=+9, whip=W_, note="FINAL: the captain, slow, fades out"),
    H_, H_, H_,
]
assert len(drop) == 64


def build():
    plan = [(0.0 if i == 0 else DROP - (16 - i) * 2 * BEAT, d) for i, d in enumerate(intro)]
    first_drop = len(plan)
    for h, d in enumerate(drop):
        if d is not None:
            d = dict(d, ice=True)
            plan.append((DROP + h * BEAT / 2, d))
    plan[first_drop][1]["trans"] = {"type": "lightwarp", "pre": 11, "post": 5, "center": [0.5, 0.42], "center_in": [0.45, 0.42]}
    starts = [t for t, _ in plan] + [END]
    shots = []
    for i, (t, d) in enumerate(plan):
        d = dict(d)
        d["dur"] = round(starts[i + 1] - t, 5)
        tr = d.get("trans")
        if tr and tr["type"] == "whip":
            a, b = plan[i - 1][1]["pan"], d["pan"]
            assert a * b > 0 and min(abs(a), abs(b)) >= 7, f"whip into shot {i} ({d['note']}) has mismatched pans {a} {b}"
            tr["dir"] = "left" if b > 0 else "right"
        shots.append(d)
    return {"audio": {"file": MP3, "start": START, "fade_out": TAIL}, "total": END, "fade_out_video": 0.7, "shots": shots}


if __name__ == "__main__":
    edl = build()
    json.dump(edl, open(sys.argv[1], "w"), indent=1)
    t = 0
    for i, s in enumerate(edl["shots"]):
        tr = s.get("trans", {})
        lab = "cut" if not tr else (tr["type"] + " " + tr.get("dir", ""))
        print(f"{i:2d} {t:6.3f} {s['dur']:.3f} {s['src']} in={s['in']:6.2f} x{s['speed']} z{s['zoom']} {lab:11s} {s['note']}")
        t += s["dur"]
    print("total", round(t, 3), "shots", len(edl["shots"]), "whips", sum(1 for s in edl["shots"] if s.get("trans", {}).get("type") == "whip"))
