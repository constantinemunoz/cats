"""Frame-grid EDL builder for v4.
Song conformed so one hi-hat (8th note) = 7 frames; a trumpet hit every 28 frames.
frame 0            video starts (first trumpet hit lands on frame 1)
frames 1+28i       intro cuts, one per trumpet hit (i = 1..15)
frame 449          THE DROP; drop slot h (0..63) starts at 449 + 7h, each slot is one hi-hat
frame 897          end of the 8 drop bars, + 30 frame tail with fade out -> 927 frames (30.9 s)
"""
import json
FPS, DROP_F, HAT, TRUMPET, TAIL = 30, 449, 7, 28, 30
TOTAL = DROP_F + 64 * HAT + TAIL


def S(src, t, z=1.0, cx=0.5, cy=0.5, speed=1.0, pan=0.0, whip=False, note="", **kw):
    d = dict(src=src, **{"in": t}, zoom=z, cx=cx, cy=cy, speed=speed, pan=pan, note=note, **kw)
    if whip:
        d["whip"] = True
    return d


def I(src, t, z=1.0, cx=0.5, cy=0.5, note="", wb=0.6, **kw):
    return S(src, t, z, cx, cy, speed=0.5, note=note, wb_auto=wb, **kw)


def build(intro, drop, audio, big=None):
    """intro: 16 shots. drop: 64 entries (shot or None = hold the previous shot through this hi-hat).
    big: transition into the first drop shot, e.g. {"type":"whipthru","dir":"left","frames":11,"lead":9,"via":[...]}"""
    assert len(intro) == 16 and len(drop) == 64
    plan = []
    for i, d in enumerate(intro):
        plan.append((0 if i == 0 else 1 + TRUMPET * i, dict(d)))
    first_drop = len(plan)
    for h, d in enumerate(drop):
        if d is not None:
            plan.append((DROP_F + HAT * h, dict(d, ice=d.get("ice", True))))
    starts = [f for f, _ in plan] + [TOTAL]
    shots = []
    for i, (f0, d) in enumerate(plan):
        d["f0"], d["f1"] = f0, starts[i + 1]
        if d.pop("whip", False):
            a, b = plan[i - 1][1]["pan"], d["pan"]
            assert a * b > 0 and min(abs(a), abs(b)) >= 7, f"whip into shot {i} ({d['note']}) has mismatched camera pans {a} {b}"
            assert d["f1"] - f0 >= HAT and f0 - plan[i - 1][0] >= HAT
            d["trans"] = {"type": "whip", "dir": "left" if b > 0 else "right", "frames": 4, "lead": 3}
        shots.append(d)
    if big:
        shots[first_drop]["trans"] = big
    return {"fps": FPS, "drop_frame": DROP_F, "total_frames": TOTAL, "fade_out_frames": 21, "audio": audio, "shots": shots}


def dump(edl, path):
    json.dump(edl, open(path, "w"), indent=1)
    for i, s in enumerate(edl["shots"]):
        tr = s.get("trans", {})
        lab = "cut" if not tr else (tr["type"] + " " + tr.get("dir", ""))
        print(f"{i:2d} f{s['f0']:3d}-{s['f1']:3d} ({s['f1'] - s['f0']:2d}) {s['src']} in={s['in']:6.2f} x{s['speed']} z{s['zoom']} {lab:14s} {s['note']}")
    n = len(edl["shots"])
    print("frames", edl["total_frames"], "=", round(edl["total_frames"] / 30, 2), "s; shots", n, "whips", sum(1 for s in edl["shots"] if s.get("trans", {}).get("type") == "whip"))
