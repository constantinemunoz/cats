"""make_events_v9.py out.json [cg_json]   cue sheet for the sound designer, from the EDL and the After Effects timeline.

Frames are timeline frames at 30 fps (frame / 30 = seconds). Every picture event that could carry a sound:
cuts, transitions (with their whoosh window pre..post and direction), flashes, shakes, strobe flips, the bass gaps,
the hero contra-zoom, the panel pushes, the body wipe, and the CG moments of the intro.
cg_json (optional) overrides the CG moments: {"cg1_lights_strike": f, "cg2_crest_ignite": f, "cg3_look_up": [f0, f1]}.
"""
import json, os, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
edl = json.load(open(os.path.join(ROOT, "edit", "edl_v9.json")))
tl = json.load(open(os.path.join(ROOT, "edit", "v9_timeline.json")))
FPS = 30
sec = lambda f: round(f / FPS, 3)

DIRS = {"slide": {1: "picture moves right to left (whip left)", -1: "picture moves left to right (whip right)"},
        "zoom": {1: "push in", -1: "pull out"}, "spin": {1: "clockwise", -1: "counter-clockwise"},
        "stretch": {1: "horizontal stretch", -1: "horizontal stretch"}}

cuts = []
for s in edl["shots"]:
    if s.get("role") or s.get("alt_of"):
        continue
    cuts.append(dict(f=s["f0"], t=sec(s["f0"]), shot=s["id"], note=s.get("note", "")))
cuts.append(dict(f=458, t=sec(458), shot="huddle", note="THE DROP: the huddle whip (449-457, v8 frames) lands on player A; flash + shake"))
cuts.sort(key=lambda c: c["f"])

trans = []
for t in tl["trans"]:
    if t.get("off"):
        continue
    e = dict(f=t["f"], t=sec(t["f"]), type=t["type"])
    if "dir" in t:
        e["direction"] = DIRS.get(t["type"], {}).get(t["dir"], t["dir"])
    pre, post = t.get("pre", 0), t.get("post", t.get("len", 0))
    e["window"] = [t["f"] - pre, t["f"] + post]
    trans.append(e)
pan = tl.get("panels")
if pan:
    for k, st in enumerate(pan["strips"]):
        trans.append(dict(f=st["on"], t=sec(st["on"]), type="split panels" if k == 0 else "panel push-in",
                          direction="" if k == 0 else "new strip slides in from the right", window=[st["on"], st["on"] + pan.get("push", 4)]))
if tl.get("wipe") and os.path.exists(os.path.join(ROOT, "edit", "v9", "mattes", "wipe_matte.mov")):
    trans.append(dict(f=744, t=sec(744), type="body wipe", direction="a red jersey crosses the lens right to left", window=[739, 749]))
trans.append(dict(f=458, t=sec(458), type="whip pan into the drop (part of the v8 huddle frames)", direction="horizontal", window=[449, 458]))
trans.sort(key=lambda e: e["f"])

strobes = []
for s in edl["shots"]:
    if s.get("alt_of"):
        st = tl.get("strobe_step", 2)
        strobes.append(dict(f0=s["f0"], f1=s["f1"], flips=list(range(s["f0"] + st, s["f1"], st)), shots=[s["alt_of"], s["id"]]))

cg = dict(cg1_lights_strike=None, cg2_crest_ignite=(tl.get("crest") or {}).get("hit", 144), cg2_crest_write_on=None, cg3_look_up=[344, 401])
if tl.get("crest"):
    cg["cg2_crest_write_on"] = [tl["crest"]["write0"], tl["crest"]["hit"]]
if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
    cg.update(json.load(open(sys.argv[2])))

ev = dict(fps=FPS, frames=edl["total"], drop=edl.get("drop", 458),
          trumpet_hits=[0, 58, 115, 172, 230, 287, 344, 401], bars=[458, 515, 572, 629, 686, 744, 801, 858],
          bass_gaps=[dict(f0=601, f1=615, picture="luma fade into the hero contra-zoom: player in colour, rink black and white, all snaps back on 615"),
                     dict(f0=829, f1=844, picture="luma fade into black and white; negative flash on 844 as the bass returns")],
          cg=cg, cuts=cuts, transitions=trans,
          flashes=[dict(f=b["f"], t=sec(b["f"]), frames=b["len"], stops=b["stops"]) for b in tl["flashes"]],
          shakes=[dict(f=b["f"], t=sec(b["f"]), frames=b["len"], zoom=b["zoom"]) for b in tl["shakes"]],
          strobes=strobes, hero=dict(f0=601, f1=615, hit=615),
          fade_out=[edl["total"] - 1 - tl.get("fade_out", 21), edl["total"] - 1])
json.dump(ev, open(sys.argv[1], "w"), indent=1)
print(len(cuts), "cuts,", len(trans), "transitions,", len(ev["flashes"]), "flashes,", len(ev["shakes"]), "shakes")
