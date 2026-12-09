r"""One-off: make the repo copies of the scripts portable (run with the repo folder as argument)."""
import re, os, json, glob, sys

R = sys.argv[1]
IMP = "import sys, os  # noqa: E401\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import paths  # noqa: E402"


def patch(fn, subs):
    p = os.path.join(R, "scripts", fn)
    s = open(p, encoding="utf-8").read()
    for a, b in subs:
        assert a in s, (fn, a)
        s = s.replace(a, b)
    if "import paths" not in s:
        lines = s.split("\n")
        last = 0
        in_doc = False
        for i, l in enumerate(lines[:80]):
            if re.match(r"^(import|from) ", l):
                last = i
        lines.insert(last + 1, IMP)
        s = "\n".join(lines)
    open(p, "w", encoding="utf-8").write(s)
    print("patched", fn)


FOOT = r'r"<USER_HOME>\OneDrive\Documents\JRCATS\footage"'
for fn in ("analyze.py", "mkgrids.py", "render.py", "render3.py", "render4.py", "src5.py"):
    patch(fn, [(FOOT, "paths.FOOTAGE")])
patch("render6.py", [(r'r"<USER_HOME>\OneDrive\Documents\JRCATS\mattes"', "paths.MATTES")])
MP3 = '"<USER_HOME>/OneDrive/Documents/JRCATS/music/Molly Santana - 2 Rich (Official Music Video).mp3"'
for fn in ("make_edl.py", "make_edl_v2.py", "make_edl_v3.py"):
    patch(fn, [(MP3, "paths.SONG_MP3")])
patch("thumbs.py", [(r'r"G:\DCIM\**\*.MOV"', 'os.path.join(paths.DCIM, "**", "*.MOV")')])
patch("thumbs2.py", [(r'rf"G:\DCIM\101NZ6_2\{name}.MOV"', 'os.path.join(paths.DCIM, "101NZ6_2", f"{name}.MOV")'),
                     (r'rf"G:\DCIM\**\{name}.MOV"', 'os.path.join(paths.DCIM, "**", f"{name}.MOV")')])
for fn in ("render.py", "render3.py"):
    patch(fn, [('"-i", a["file"]', '"-i", paths.resolve(a["file"])')])
for fn in ("render4.py", "render5.py", "render6.py", "render7.py"):
    patch(fn, [('"-i", edl["audio"]', '"-i", paths.resolve(edl["audio"])')])

# data files: absolute paths of the first computer -> relative / portable
for p in glob.glob(os.path.join(R, "edit", "*.json")):
    txt = open(p, encoding="utf-8").read()
    e = json.loads(txt)
    if not isinstance(e, dict):
        continue
    ch = False
    a = e.get("audio")
    if isinstance(a, str) and "/scratchpad/" in a.replace("\\", "/"):
        e["audio"] = a.replace("\\", "/").split("/scratchpad/", 1)[1]; ch = True
    if isinstance(a, dict) and "/JRCATS/" in a.get("file", ""):
        a["file"] = "../" + a["file"].split("/JRCATS/", 1)[1]; ch = True       # relative to the repo: JRCATS/music/...
    if ch:
        json.dump(e, open(p, "w"), indent=1 if "\n" in txt else None)
        print("edl", os.path.basename(p), "->", e["audio"] if isinstance(e["audio"], str) else e["audio"]["file"])
for p in glob.glob(os.path.join(R, "metrics", "*.json")):
    e = json.load(open(p))
    if "src" in e:
        e["src"] = "footage/" + e["src"].replace("\\", "/").split("/footage/", 1)[1]
        json.dump(e, open(p, "w"))
print("metrics done")
