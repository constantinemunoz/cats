"""ov_search.py out.json "query" [pages]   Openverse audio search, CC0 / public domain only. Prints a table, saves the raw results."""
import sys, json, subprocess, urllib.parse
out, q = sys.argv[1], sys.argv[2]
pages = int(sys.argv[3]) if len(sys.argv) > 3 else 1
res = []
for p in range(1, pages + 1):
    url = "https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode(dict(q=q, license="cc0,pdm", page_size=20, page=p))
    r = subprocess.run(["curl", "-s", "-m", "40", "-A", "sfx-search/1.0", url], capture_output=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        print("bad answer", r.stdout[:200]); break
    res += d.get("results", [])
    if p >= d.get("page_count", 1):
        break
json.dump(res, open(out, "w"))
print(f"== {q}: {len(res)} results")
for r in res:
    tags = ",".join(t["name"] for t in (r.get("tags") or [])[:7])
    print(f'{r["id"][:8]} {r.get("duration") or 0:6d}ms {r.get("license"):4s} {r.get("source", "")[:10]:10s} {r["title"][:46]:46s} | {tags[:70]}')
