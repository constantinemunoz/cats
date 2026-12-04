"""ov_get.py out_dir credits.json id_prefix[=label] ...
Downloads the Openverse preview (the `url` field of saved search results in ov/q_*.json) for each id prefix into out_dir.
Only CC0 / public-domain items are accepted. Writes credits.json (title, creator, licence, landing page, bytes)."""
import sys, os, json, glob, subprocess, re
out, cred = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
seen = {}
for f in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ov", "q_*.json")):
    d = json.load(open(f, encoding="utf-8"))
    for r in (d["results"] if isinstance(d, dict) else d):
        seen[r["id"]] = r
credits = json.load(open(cred, encoding="utf-8")) if os.path.exists(cred) else {}
for a in sys.argv[3:]:
    pre, _, label = a.partition("=")
    m = [r for i, r in seen.items() if i.startswith(pre)]
    if len(m) != 1:
        print("?? ", pre, len(m)); continue
    r = m[0]
    if r.get("license") not in ("cc0", "pdm"):
        print("skip (licence)", pre, r.get("license")); continue
    url = r["url"]
    if not re.match(r"^https://cdn\.freesound\.org/previews/\d+/[\w\-]+\.mp3$", url):
        print("skip (unexpected url)", pre, url); continue
    name = f"{label or 'snd'}_{pre}.mp3"
    path = os.path.join(out, name)
    if not os.path.exists(path):
        subprocess.run(["curl", "-sS", "-L", "--max-filesize", "20000000", "-A", "sfx-search/1.0", "-o", path, url], check=False)
    size = os.path.getsize(path) if os.path.exists(path) else 0
    credits[name] = dict(title=r["title"], creator=r.get("creator"), licence="CC0 1.0" if r["license"] == "cc0" else "Public Domain Mark",
                         page=r.get("foreign_landing_url"), openverse=r.get("detail_url"), bytes=size, duration_ms=r.get("duration"))
    print(f"{name:34s} {size:8d} B  {r['title'][:60]}".encode("ascii", "replace").decode())
json.dump(credits, open(cred, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
