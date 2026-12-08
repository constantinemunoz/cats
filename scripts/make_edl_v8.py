"""make_edl_v8.py edl_v7.json out_edl.json out_events.json

v8 = the v7 cut (same shots, same speed ramps, same whips) with every light effect taken OUT of the Python render.
The Python renderer only conforms (retime, reframe, per-shot colour, whip pans, strobe intercuts);
flashes, dims, black and white, Saber, title, lens look and grain are built natively in After Effects from the events file.
"""
import json, sys

src, out_edl, out_ev = sys.argv[1:4]
edl = json.load(open(src))
ev = dict(fps=edl["fps"], total=edl["total_frames"], drop=edl["drop_frame"], fade_out=edl.get("fade_out_frames", 21),
          flashes=[], dims=[], bw=[], saber=None, cuts=[], whips=[], ramps=[], strobes=[])
for s in edl["shots"]:
    f0, f1 = s["f0"], s["f1"]
    ev["cuts"].append(f0)
    for e in s.pop("fx", []):
        if e["type"] == "flash":
            ev["flashes"].append(dict(f=f0 + e["at"], len=e["len"], stops=e["stops"]))
        elif e["type"] == "dim":
            ev["dims"].append(dict(f=f0 + e["at"], len=e["len"], to=e["to"], until=f1))
        elif e["type"] == "bw":
            ev["bw"].append([f0, f1])
    if s.pop("ae", None) == "saber":
        ev["saber"] = [f0, f1]
    tr = s.get("trans")
    if tr:
        ev["whips"].append(dict(f=f0, dir=tr["dir"], lead=tr.get("lead", 3), frames=tr.get("frames", 4), type=tr["type"]))
    if "ramp" in s:
        r = s["ramp"]
        peak = max(r, key=lambda p: p[1]); slow = min(r, key=lambda p: p[1])
        ev["ramps"].append(dict(f0=f0, f1=f1, pts=[[f0 + p[0], p[1]] for p in r]))
    if "alt" in s:
        ev["strobes"].append([f0, f1, s.get("alt_step", 2)])
edl["fade_out_frames"] = 0
edl.pop("audio", None)
json.dump(edl, open(out_edl, "w"), indent=1)
json.dump(ev, open(out_ev, "w"), indent=1)
print(len(edl["shots"]), "shots;", len(ev["flashes"]), "flashes,", len(ev["dims"]), "dims,", len(ev["whips"]), "whips,", len(ev["ramps"]), "ramps")
