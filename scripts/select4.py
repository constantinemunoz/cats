"""select4.py scores.json out_prefix
scores.json = list of per-clip results from the Haiku scoring workflow.
Ranks every scored moment for its section (5 criteria, each 1-5, max 25), turns the subject hints into a crop,
and writes <out>_drop.txt / <out>_intro.txt candidate lists for pool.py (CLIP a b zoom cx cy note), best first."""
import sys, json
res = json.load(open(sys.argv[1])); out = sys.argv[2]
rows = []
for r in res:
    for m in r.get("moments", []):
        sec = m["section"]
        fifth = m["energy"] if sec == "drop" else m["mood"]
        score = m["subject"] + m["sharp"] + m["framing"] + fifth + m["hype"]
        zmax = 2.0 if r["clip"].startswith("CON_") else 1.6
        target = 0.62 if sec == "drop" else 0.75
        z = min(max(target / max(m.get("subj_h", 0.6), 0.2), 1.0), zmax)
        z = round(min(z, 1.9 if sec == "drop" else zmax), 2)
        lo, hi = 1 / (2 * z), 1 - 1 / (2 * z)
        cx = round(min(max(m.get("subj_x", 0.5), lo), hi), 2)
        cy = round(min(max(m.get("subj_y", 0.5), lo), hi), 2)
        rows.append(dict(clip=r["clip"], t=m["t"], sec=sec, score=score, z=z, cx=cx, cy=cy, what=m["what"], issues=m.get("issues", ""),
                         parts=f"S{m['subject']} F{m['sharp']} C{m['framing']} {'E' if sec == 'drop' else 'M'}{fifth} H{m['hype']}", camera=m.get("camera", "")))
json.dump(rows, open(out + "_ranked.json", "w"), indent=1)
import collections
for sec, need, pre, post in (("drop", 0.25, 0.3, 0.5), ("intro", 0.47, 0.4, 0.9)):
    sel = sorted([x for x in rows if x["sec"] == sec], key=lambda x: -x["score"])
    print(sec, len(sel), "moments; score histogram", sorted(collections.Counter(x["score"] for x in sel).items(), reverse=True))
    with open(f"{out}_{sec}.txt", "w") as f:
        for x in sel:
            f.write(f"{x['clip']} {max(0, x['t'] - pre):.2f} {x['t'] + post:.2f} {x['z']} {x['cx']} {x['cy']} [{x['score']} {x['parts']}] {x['what'][:70]}\n")
