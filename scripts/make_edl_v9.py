"""make_edl_v9.py edl_v8.json out_edl_v9.json

v9 = an edit list for After Effects. Nothing is baked in Python any more except reframing and per-shot colour:
every shot is exported as its own clip with handles (render9.py plates) and After Effects does the retiming and transitions.

Shot kinds
  "clip"  a finished clip (Blender rink shots; the approved huddle with its whip into the drop, taken from the v8 conform)
  "tl"    real-time footage, plate at 30 fps with handles
  "src"   retimed footage: plate holds every source frame; "steps" gives source frames per timeline frame
          (1 = half speed on the 60 fps cameras, 2 = real time), control points eased, "anchor" = [local frame, source frame]

Pacing and music rules are untouched: the intro cuts sit on the trumpet hits, every intro shot is twice the old length and
ramps (slow - fast - slow, landing on the second hit), the huddle and its ramp are the v8 frames, the drop cuts sit on the hats.
"""
import json, sys

FPS, SRC = 30, 60000 / 1001
v8 = json.load(open(sys.argv[1]))
by = {s["f0"]: s for s in v8["shots"]}


def geo(s, **over):
    d = {k: s[k] for k in ("src", "zoom", "cx", "cy", "g")}
    d.update(over)
    return d


def idx(t):
    return int(round(t * SRC))


def ramp_ab(n, a, land, t_a0, t_b):
    """slow from frame 0 to a, burst from a to `land` (eased up and down), slow after. Source time t_a0 at frame 0, t_b at `land`."""
    i_a = idx(t_a0) + a                      # source frame at the end of the first slow part
    travel = idx(t_b) - i_a                  # source frames the burst has to cover
    b = land - a
    peak = 2.0 * travel / b - 1.0            # eased up and down: mean step = (1 + peak) / 2
    mid = a + b / 2.0
    return dict(steps=[[0, 1], [a, 1], [mid, round(peak, 4)], [land, 1], [n, 1]], anchor=[land, idx(t_b)], peak_x=round(peak / 2, 2))


def from_v8_ramp(s):
    """v8 ramp points (frame, speed x) -> steps (source frames per timeline frame), same positions at the control points."""
    return dict(steps=[[k, round(v * 2, 4)] for k, v in s["ramp"]], anchor=[0, idx(s["in"])])


shots = []
CG = "../blender/out/"        # clip paths are relative to the folder of the edit list
# ---------------- intro: 8 slots on the trumpet hits
shots.append(dict(id="cg1", kind="clip", f0=0, f1=58, clip=CG + "cg1.mov", first=-6, note="CG: the house lights strike on, chase toward the camera"))
d = by[0]
shots.append(dict(id="i058", kind="src", f0=58, f1=115, hb=2, ha=4, note="skating out, back view (no faces): wide rink -> #75's back",
                  **geo(d), **ramp_ab(57, 17, 29, 7.05, 9.05)))
shots.append(dict(id="cg2", kind="clip", f0=115, f1=172, clip=CG + "cg2.mov", first=115 - 6, note="CG: centre-ice logo, Saber ignites on the hit"))
d = by[172]
shots.append(dict(id="i172", kind="src", f0=172, f1=230, hb=2, ha=4, note="camera whip from the far crease to goalie #33",
                  **geo(d, zoom=1.3, cy=0.36), **ramp_ab(58, 17, 29, 51.28, 52.98)))   # tighter than v8: keeps the helmets on the bench out of the bottom edge
d = by[230]
shots.append(dict(id="i230", kind="src", f0=230, f1=287, hb=2, ha=4, note="player passes the lens: front -> name and number",
                  **geo(d), **ramp_ab(57, 16, 28, 15.76, 17.55)))
d = by[344]
shots.append(dict(id="i287", kind="src", f0=287, f1=344, hb=2, ha=4, note="the captain skates up to the lens",
                  **geo(d), **ramp_ab(57, 16, 28, 32.20, 34.08)))
shots.append(dict(id="cg3", kind="clip", f0=344, f1=401, clip=CG + "cg3.mov", first=344 - 6, note="CG: centre ice, the camera tilts up into the lights"))
shots.append(dict(id="huddle", kind="clip", f0=401, f1=465, clip="v8/conform.mov", first=0,
                  note="HUDDLE with its ramp and the whip into the drop: the v8 frames, untouched (ends on player A, 458-465)"))

# ---------------- drop: the v8 shots, each as a plate with handles
# three shots build up as slanted strips (551, 558, 565) and stay until the bar line at 572
PANEL = {551: dict(role="panel"), 558: dict(role="panel", ha=18), 565: dict(role="panel", ha=22)}      # the strips hold until 572, so they need longer handles
for s in v8["shots"]:
    f0, f1 = s["f0"], s["f1"]
    if f0 < 465:
        continue
    base = dict(id=f"s{f0}", f0=f0, f1=f1, note=s.get("note", ""), **geo(s))
    if "ramp" in s:
        shots.append(dict(base, kind="src", hb=6, ha=6, **from_v8_ramp(s)))
    elif abs(s.get("speed", 1.0) - 0.5) < 1e-6:
        shots.append(dict(base, kind="src", hb=8, ha=8, steps=[[0, 1], [f1 - f0, 1]], anchor=[0, idx(s["in"])]))
    else:
        extra = PANEL.get(f0, {})
        shots.append(dict(dict(base, kind="tl", hb=8, ha=8, speed=1.0, **{"in": s["in"]}), **extra))
    if "alt" in s:                                    # strobe intercut partner
        a = s["alt"]
        shots.append(dict(id=f"s{f0}b", kind="tl", f0=f0, f1=f1, hb=2, ha=2, speed=1.0, alt_of=f"s{f0}", note="strobe partner", **geo(a), **{"in": a["in"]}))

# body wipe on the bar line at 744: in DJI_0143 a red Jr Cats jersey crosses right in front of the lens (11.5 - 12.4 s).
# Played at 2.5x it covers the frame from 743 to 745. Only the jersey is used (Premiere Object Mask matte): no faces.
shots.append(dict(id="wipe", kind="src", role="wipe", f0=739, f1=749, hb=1, ha=1, src="DJI_0143", zoom=1.0, cx=0.5, cy=0.5, g=by[0]["g"],
                  steps=[[0, 5], [10, 5]], anchor=[0, 692], note="BODY WIPE: jersey crosses the lens"))

edl = dict(fps=FPS, total=945, drop=458, shots=shots)
json.dump(edl, open(sys.argv[2], "w"), indent=1)
for s in shots:
    extra = ""
    if s["kind"] == "src":
        extra = " steps " + str(s["steps"]) + (" peak %sx" % s["peak_x"] if "peak_x" in s else "")
    print("%-7s %-4s %3d-%3d %-9s %s%s" % (s["id"], s["kind"], s["f0"], s["f1"], s.get("src", ""), s["note"][:46], extra))
