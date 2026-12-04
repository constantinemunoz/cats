"""Build the final EDL on the song's beat grid.
Song start 16.25s -> video 0. Drop (808 entry) at song 30.569 -> video 14.319.
Beat = 60/126 s. Intro cuts land on bar lines (every 4 beats back from the drop).
"""
import json, sys
import sys, os  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402

BEAT = 60 / 126
DROP = 30.569 - 16.25          # 14.319
def B(k):                      # beat k relative to the drop (k may be negative)
    return DROP + k * BEAT

MP3 = paths.SONG_MP3

def W(d="left", n=8):
    return {"type": "whip", "dir": d, "frames": n}

# (start_beat, shot dict)  -- end of each shot = start of the next; first starts at video 0
plan = [
    # ---------------- INTRO: slow, cinematic, 50% slow-mo, cuts on bar lines ----------------
    (None, dict(src="DJI_0140", **{"in": 5.5}, speed=0.5, zoom=1.2, zoom2=1.35, cx=0.5, cy=0.45)),            # follow LAGOS #22 down the tunnel
    (-24, dict(src="CON_7070", **{"in": 9.85}, speed=0.5, zoom=1.3, zoom2=1.42, cx=0.55, cy=0.45, trans=W("right"))),  # "A" walks out of tunnel
    (-20, dict(src="CON_7087", **{"in": 8.0}, speed=0.5, zoom=1.4, zoom2=1.5, cx=0.5, cy=0.45, trans=W("left"))),     # KIRCHNER #18 jersey back
    (-16, dict(src="CON_7096", **{"in": 3.6}, speed=0.5, zoom=1.5, zoom2=1.62, cx=0.5, cy=0.42, trans=W("up"))),     # blond player walking at camera
    (-12, dict(src="CON_7076", **{"in": 13.6}, speed=0.5, zoom=1.35, zoom2=1.45, cx=0.38, cy=0.42, trans=W("left"))),  # NEWMAN #20 profile, shallow focus
    (-8,  dict(src="CON_7099", **{"in": 6.2}, speed=0.5, zoom=1.4, zoom2=1.5, cx=0.5, cy=0.45, trans=W("right"))),    # ASMAR #55 down the corridor
    (-4,  dict(src="CON_7163", **{"in": 0.3}, speed=0.5, zoom=1.3, zoom2=1.45, cx=0.55, cy=0.45, trans=W("down"))),   # helmet + cage close-up on bench
    (-2,  dict(src="CON_7088", **{"in": 18.2}, speed=1.0, zoom=1.4, cx=0.5, cy=0.5, trans=W("left", 6))),            # KOKORIN #86 skating (build)
    (-1,  dict(src="CON_7089", **{"in": 20.0}, speed=1.0, zoom=1.4, cx=0.4, cy=0.5, trans=W("right", 6))),          # NEWMAN #20 skating (build)
    # ---------------- DROP ----------------
    (0,   dict(src="CON_7168", **{"in": 10.25}, speed=0.5, zoom=1.4, zoom2=1.65, cx=0.45, cy=0.52, cy2=0.45,
               flash=[B(0)], punch=[B(0)])),                                                                   # NEWMAN #20 "A" skating straight at camera
    (2,   dict(src="CON_7153", **{"in": 23.87}, speed=1.0, zoom=1.5, cx=0.38, cy=0.5, trans=W("left", 6))),         # KOKORIN #86 hard stride
    (3,   dict(src="CON_7142", **{"in": 21.03}, speed=1.0, zoom=1.5, cx=0.5, cy=0.5, trans=W("up", 6))),            # player driving at camera
    (4,   dict(src="CON_7116", **{"in": 21.8}, speed=0.75, zoom=1.5, cx=0.5, cy=0.5, trans=W("right", 6),
               punch=[B(4)])),                                                                                  # net-front battle KIRCHNER/LAGOS
    (6,   dict(src="CON_7155", **{"in": 18.4}, speed=1.0, zoom=1.5, cx=0.5, cy=0.6, trans=W("left", 6))),           # ISREL #96
    (7,   dict(src="CON_7157", **{"in": 64.5}, speed=1.0, zoom=1.4, cx=0.5, cy=0.5)),                              # ROZENBLAT #27
    (8,   dict(src="CON_7157", **{"in": 51.8}, speed=0.5, zoom=1.5, zoom2=1.6, cx=0.5, cy=0.5, trans=W("down", 6),
               punch=[B(8)])),                                                                                  # goalie scramble at the net
    (10,  dict(src="CON_7194", **{"in": 1.2}, speed=0.5, zoom=1.45, zoom2=1.6, cx=0.42, cy=0.45)),           # bass gap: CARPENTER #56 cage close-up, slow
    (11,  dict(src="CON_7138", **{"in": 8.0}, speed=1.0, zoom=1.4, cx=0.4, cy=0.6, trans=W("left", 6),
               flash=[B(11)], punch=[B(11)])),                                                                  # VERGOS/LORBACH at the crease
    (12,  dict(src="CON_7121", **{"in": 85.13}, speed=1.0, zoom=1.5, cx=0.55, cy=0.42)),                       # KOKORIN #86 with the puck
    (13,  dict(src="CON_7137", **{"in": 31.5}, speed=1.0, zoom=1.4, cx=0.6, cy=0.5, trans=W("right", 6))),       # #86 leaning into a turn
    (14,  dict(src="CON_7117", **{"in": 20.37}, speed=0.5, zoom=1.2, zoom2=1.3, cx=0.4, cy=0.45, trans=W("up", 6),
               punch=[B(16 - 2)])),                                                                             # NEWMAN skating hard, slow
    (16,  dict(src="CON_7144", **{"in": 7.0}, speed=1.0, zoom=1.5, cx=0.5, cy=0.5, trans=W("left", 6))),          # #96 with the puck
    (17,  dict(src="CON_7116", **{"in": 67.5}, speed=1.0, zoom=1.6, cx=0.5, cy=0.5)),                          # #86 + ISREL
    (18,  dict(src="CON_7137", **{"in": 36.1}, speed=1.0, zoom=1.35, cx=0.42, cy=0.62, trans=W("right", 6),
               punch=[B(18)])),                                                                                 # LORBACH with puck, VERGOS foreground
    (20,  dict(src="CON_7135", **{"in": 11.43}, speed=1.0, zoom=1.5, cx=0.6, cy=0.6, trans=W("left", 6))),       # #56 skating, LAGOS foreground
    (21,  dict(src="CON_7114", **{"in": 13.13}, speed=1.0, zoom=1.4, cx=0.5, cy=0.6)),                         # WHITE #61
    (22,  dict(src="CON_7136", **{"in": 34.37}, speed=0.5, zoom=1.5, zoom2=1.7, cx=0.5, cy=0.42, trans=W("down", 6))),  # captain "C" staring down
    (24,  dict(src="CON_7116", **{"in": 61.6}, speed=0.75, zoom=1.6, cx=0.5, cy=0.5, trans=W("right", 6),
               punch=[B(24)])),                                                                                 # LORBACH battle behind net
    (26,  dict(src="CON_7095", **{"in": 0.0}, speed=0.5, zoom=1.3, zoom2=1.45, cx=0.4, cy=0.5)),               # bass gap: helmets on bench
    (27,  dict(src="CON_7166", **{"in": 26.03}, speed=1.0, zoom=1.6, cx=0.5, cy=0.6, trans=W("left", 6),
               flash=[B(27)], punch=[B(27)])),                                                                  # KIRCHNER #18
    (28,  dict(src="CON_7186", **{"in": 1.2}, speed=1.0, zoom=1.5, cx=0.5, cy=0.5, trans=W("up", 6))),           # KIRCHNER #18 at the net, goalie down
    (29,  dict(src="CON_7140", **{"in": 41.5}, speed=0.5, zoom=1.3, zoom2=1.55, cx=0.5, cy=0.47, cy2=0.42, trans=W("right", 8),
               punch=[B(29)])),                                                                                 # FINAL: #66 "A" skating at camera, slow
]
END = B(32) - 0.02   # cut to black right as the bass drops out (song 45.81)

def build(plan, overrides=None):
    shots = []
    starts = [0.0 if k is None else B(k) for k, _ in plan] + [END]
    for i, (k, d) in enumerate(plan):
        d = dict(d)
        d["dur"] = round(starts[i + 1] - starts[i], 4)
        if overrides and i in overrides:
            d.update(overrides[i])
        shots.append(d)
    return {"audio": {"file": MP3, "start": 16.25, "fade_out": 0.08}, "total": END, "shots": shots}

if __name__ == "__main__":
    edl = build(plan)
    json.dump(edl, open(sys.argv[1], "w"), indent=1)
    t = 0
    for i, s in enumerate(edl["shots"]):
        print(f"{i:2d} {t:6.3f} {s['dur']:.3f} {s['src']} in={s['in']} spd={s.get('speed',1)} src_end={s['in']+s['dur']*s.get('speed',1):.2f} {s.get('trans',{}).get('type','cut')}")
        t += s["dur"]
    print("total", round(t, 3))
