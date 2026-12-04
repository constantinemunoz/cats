"""v2 EDL on the song's beat grid.
Song start 16.25 s -> video 0. Drop (808 entry) at song 30.569 -> video 14.319. Beat = 60/126 s.
INTRO: every shot 50% slow motion, static camera, hard cuts on bar lines; DJI on-ice huddle breaks on the drop.
DROP: one shot per beat (4 cuts a bar). Whips are horizontal only and only between on-ice shots whose real
camera pan (measured with phase correlation, + = camera panning right) goes the same way:
camera panning right -> whip "left" (picture slides left); camera panning left -> whip "right".
"""
import json, sys
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402

BEAT = 60 / 126
DROP = 30.569 - 16.25
def B(k):
    return DROP + k * BEAT
MP3 = paths.SONG_MP3

def S(src, t, z, cx=0.5, cy=0.5, speed=1.0, pan=0.0, whip=False, note=""):
    d = dict(src=src, **{"in": t}, zoom=z, cx=cx, cy=cy, speed=speed, pan=pan, note=note)
    if whip:
        d["trans"] = {"type": "whip", "frames": 6}
    return d

intro = [  # (start time, shot)
    (0.0,    S("CON_7099", 52.40, 1.3, 0.5, 0.5, 0.5, note="BUZZARD #10 lacing skates, top-down")),
    (B(-24), S("CON_7095", 1.00, 1.3, 0.4, 0.5, 0.5, note="helmet detail, shallow focus")),
    (B(-20), S("CON_7074", 5.30, 1.3, 0.5, 0.45, 0.5, note="goalie mask stare + crest")),
    (B(-16), S("CON_7096", 3.60, 1.4, 0.5, 0.42, 0.5, note="walking out through the locker hall")),
    (B(-12), S("CON_7090", 5.50, 1.2, 0.5, 0.5, 0.5, note="team huddle on the ice, kneeling")),
    (B(-8),  S("DJI_0139", 38.855 - 8 * BEAT * 0.5, 1.0, 0.5, 0.5, 0.5, note="inside the huddle looking up; breaks on the drop")),
]
W_ = True
drop = [  # beat k -> shot
    S("CON_7168", 10.38, 1.5, 0.45, 0.5, pan=+26, note="NEWMAN #20 A at camera"),
    S("CON_7137", 31.37, 1.4, 0.6, 0.5, pan=+32, whip=W_, note="KOKORIN #86"),
    S("CON_7116", 21.93, 1.5, 0.5, 0.5, pan=+16, note="LAGOS/KIRCHNER net front"),
    S("CON_7114", 13.10, 1.4, 0.5, 0.6, pan=-31, note="WHITE #61"),
    S("CON_7153", 23.87, 1.5, 0.38, 0.5, pan=-38, whip=W_, note="KOKORIN stride"),
    S("CON_7140", 41.30, 1.3, 0.5, 0.47, pan=+21, note="#66 A"),
    S("CON_7157", 51.67, 1.5, 0.5, 0.5, pan=-23, note="ROZENBLAT net scramble"),
    S("CON_7117", 20.33, 1.3, 0.4, 0.45, pan=-18, whip=W_, note="NEWMAN close"),
    S("CON_7135", 11.40, 1.5, 0.6, 0.6, pan=+21, note="#56 driving"),
    S("CON_7144", 8.60, 1.4, 0.5, 0.5, pan=+16, whip=W_, note="ISREL #96 sweeping turn"),
    S("CON_7194", 1.03, 1.45, 0.42, 0.45, speed=0.5, pan=-9, note="bass gap: #56 cage close-up, slow"),
    S("CON_7138", 7.83, 1.4, 0.4, 0.6, pan=0, note="VERGOS #77 at the crease"),
    S("CON_7155", 20.50, 1.4, 0.5, 0.5, pan=-19, note="ISREL battle"),
    S("CON_7166", 46.77, 1.4, 0.5, 0.5, pan=-44, whip=W_, note="KIRCHNER #18"),
    S("CON_7121", 28.40, 1.4, 0.5, 0.5, pan=-60, note="LAGOS #22"),
    S("CON_7157", 64.80, 1.6, 0.55, 0.45, pan=+12, note="ROZENBLAT #27"),
    S("CON_7115", 13.00, 1.4, 0.5, 0.5, pan=+31, note="#66 A skating"),
    S("CON_7166", 26.03, 1.6, 0.5, 0.6, pan=+41, whip=W_, note="KIRCHNER #18 back"),
    S("CON_7137", 36.23, 1.35, 0.55, 0.6, pan=-1, note="LORBACH + VERGOS"),
    S("CON_7116", 61.90, 1.6, 0.5, 0.5, pan=+17, note="LORBACH battle"),
    S("CON_7171", 28.30, 1.4, 0.55, 0.5, pan=+50, whip=W_, note="WHITE #61"),
    S("CON_7186", 1.20, 1.5, 0.5, 0.5, pan=+11, whip=W_, note="KIRCHNER at the net, goalie down"),
    S("CON_7157", 45.50, 1.4, 0.5, 0.5, pan=-7, note="net-front"),
    S("CON_7142", 21.03, 1.5, 0.5, 0.5, pan=-25, note="driving at camera"),
    S("CON_7187", 11.20, 1.4, 0.5, 0.5, pan=-27, whip=W_, note="MCGEE #5"),
    S("CON_7088", 17.97, 1.4, 0.5, 0.5, pan=-18, note="KOKORIN #86 back"),
    S("CON_7163", 0.30, 1.3, 0.55, 0.45, speed=0.5, pan=+10, note="bass gap: helmet close, slow"),
    S("CON_7116", 67.57, 1.6, 0.5, 0.5, pan=+14, note="ISREL + KOKORIN"),
    S("CON_7153", 17.03, 1.6, 0.66, 0.45, pan=+10, whip=W_, note="KOKORIN + LORBACH"),
    S("CON_7156", 39.10, 1.4, 0.5, 0.5, pan=+16, note="FORD #57"),
    S("CON_7136", 34.37, 1.5, 0.5, 0.42, speed=0.5, pan=+9, whip=W_, note="FINAL: captain C, slow, held 2 beats"),
    None,  # hold the final shot through the last beat
]
assert len(drop) == 32
END = B(32) - 0.02

def build():
    plan = intro + [(B(k), d) for k, d in enumerate(drop) if d is not None]
    starts = [t for t, _ in plan] + [END]
    shots = []
    for i, (t, d) in enumerate(plan):
        d = dict(d)
        d["dur"] = round(starts[i + 1] - t, 4)
        tr = d.get("trans")
        if tr:
            a, b = plan[i - 1][1]["pan"], d["pan"]
            assert a * b > 0 and min(abs(a), abs(b)) >= 7, f"whip into shot {i} has mismatched pans {a} {b}"
            tr["dir"] = "left" if b > 0 else "right"
        shots.append(d)
    return {"audio": {"file": MP3, "start": 16.25, "fade_out": 0.08}, "total": END, "shots": shots}

if __name__ == "__main__":
    edl = build()
    json.dump(edl, open(sys.argv[1], "w"), indent=1)
    t = 0
    for i, s in enumerate(edl["shots"]):
        tr = s.get("trans", {})
        print(f"{i:2d} {t:6.3f} {s['dur']:.3f} {s['src']} in={s['in']:.2f} spd={s['speed']} {('WHIP ' + tr['dir']) if tr else 'cut':10s} {s['note']}")
        t += s["dur"]
    print("total", round(t, 3), "whips", sum(1 for s in edl["shots"] if s.get("trans")))
