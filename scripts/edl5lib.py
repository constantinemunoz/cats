"""Timeline for v5: the song plays at its ORIGINAL speed, so the beat does not sit on whole frames.
Measured in the song: hi-hats every 237.999 ms, the first drop hat at 30.5759 s.
Every cut goes on the frame nearest its hi-hat / trumpet hit (never more than half a frame = 17 ms away).
The audio starts so that the first drop hat falls 5 ms after a frame boundary (frame 458).
frame 0          video starts; trumpet hit i (one every 4 hats) -> intro cut i
frame 458        THE DROP; drop slot h (0..63) starts at round(458 + 7.14 h)
"""
import json
FPS = 30
P, HAT0 = 0.237999, 30.5759            # hi-hat period (s), song time of the first drop hat (s)
LEAD = 0.005                           # the picture leads the hit by a hair
DROP_F = 458
SONG_START = HAT0 - DROP_F / FPS - LEAD
TAIL = 30


def hat_frame(h):
    """Frame of drop hat h (h may be negative: the intro runs from h = -64)."""
    return int(round(DROP_F + h * P * FPS))


BEATS = [0] + [hat_frame(-64 + 4 * i) for i in range(1, 16)]       # intro cut frames, one per trumpet hit
END_F = hat_frame(64)
TOTAL = END_F + TAIL


def hat_error_ms(h):
    """How far after the cut the hi-hat lands (ms)."""
    return ((DROP_F / FPS + LEAD + h * P) - hat_frame(h) / FPS) * 1000


def S(src, t, z=1.0, cx=0.5, cy=0.5, speed=1.0, pan=0.0, whip=False, note="", **kw):
    d = dict(src=src, **{"in": t}, zoom=z, cx=cx, cy=cy, speed=speed, pan=pan, note=note, **kw)
    if whip:
        d["whip"] = True
    return d


def I(src, t, z=1.0, cx=0.5, cy=0.5, note="", **kw):
    return S(src, t, z, cx, cy, speed=0.5, note=note, **kw)


def build(intro, drop, audio, big=None):
    """intro: list of (beats, shot) covering 16 beats. drop: 64 entries (shot or None = hold the previous shot)."""
    assert sum(b for b, _ in intro) == 16 and len(drop) == 64
    plan, beat = [], 0
    for b, d in intro:
        plan.append((BEATS[beat], dict(d), beat)); beat += b
    first_drop = len(plan)
    for h, d in enumerate(drop):
        if d is not None:
            plan.append((hat_frame(h), dict(d, slot=h), None))
    starts = [f for f, _, _ in plan] + [TOTAL]
    shots = []
    for i, (f0, d, bt) in enumerate(plan):
        d["f0"], d["f1"] = f0, starts[i + 1]
        if bt is not None:
            d["beat"] = bt
        if d.pop("whip", False):
            a, b = plan[i - 1][1]["pan"], d["pan"]
            assert a * b > 0 and min(abs(a), abs(b)) >= 7, f"whip into shot {i} ({d['note']}) has mismatched camera pans {a} {b}"
            d["trans"] = {"type": "whip", "dir": "left" if b > 0 else "right", "frames": 4, "lead": 3}
        shots.append(d)
    if big:
        shots[first_drop]["trans"] = big
    return {"fps": FPS, "drop_frame": DROP_F, "total_frames": TOTAL, "fade_out_frames": 21, "audio": audio,
            "song_start": SONG_START, "shots": shots}


def dump(edl, path):
    json.dump(edl, open(path, "w"), indent=1)
    for i, s in enumerate(edl["shots"]):
        tr = s.get("trans", {})
        lab = "cut" if not tr else (tr["type"] + " " + tr.get("dir", ""))
        sp = "ramp" if "ramp" in s else f"x{s['speed']}"
        print(f"{i:2d} f{s['f0']:3d}-{s['f1']:3d} ({s['f1'] - s['f0']:2d}) {s['src']} in={s['in']:6.2f} {sp} z{s['zoom']} {lab:14s} {s['note']}")
    n = len(edl["shots"])
    print("frames", edl["total_frames"], "=", round(edl["total_frames"] / 30, 2), "s; shots", n, "whips", sum(1 for s in edl["shots"] if s.get("trans", {}).get("type") == "whip"))


if __name__ == "__main__":
    import numpy as np
    e = np.array([hat_error_ms(h) for h in range(-64, 64)])
    print("song start", round(SONG_START, 5), "beats", BEATS, "end", END_F, "total", TOTAL)
    print("slot lengths", sorted(set(hat_frame(h + 1) - hat_frame(h) for h in range(64))))
    print(f"hat lands after its cut by {e.min():+.1f} .. {e.max():+.1f} ms (mean {e.mean():+.1f})")
