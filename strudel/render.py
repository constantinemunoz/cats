"""render.py [options] pattern.strudel.js [more ...]
Render Strudel pattern files to WAV through the render page (which must be open in the browser pane: http://localhost:8765/).

Each pattern file is plain Strudel code (pasteable into strudel.cc) with a comment header:
    // @name    whoosh_short__1
    // @what    short noise whoosh ...
    // @cps     0.525          tempo (cycles per second) - also set in the code with setcps()
    // @seconds 0.60           length to render, counted from cycle 0 (tails included)
    // @cycles  1              events whose onset lies in cycles [0, cycles) are rendered (default: all cycles starting within @seconds)
    // @sync    0.120          designed sync point in seconds from cycle 0 (documentation, checked later)
Options (override the header): --seconds S --cycles C --cps X --sr 48000 --lead 0.25 --name NAME --port 8765 --timeout 180
Output: render/<name>.wav  (32-bit float stereo, cycle 0 at sample lead*sr) and render/<name>.json (what the page reports).
"""
import sys, os, re, json, time, struct, argparse, urllib.request
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(ROOT, "render")


def header(code):
    h = {}
    for m in re.finditer(r"^\s*//\s*@(\w+)\s+(.*?)\s*$", code, re.M):
        h[m.group(1)] = m.group(2)
    return h


def post(port, path, data):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


def get(port, path):
    return json.loads(urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=30).read())


def read_float_wav(path):
    b = open(path, "rb").read()
    assert b[:4] == b"RIFF" and b[8:12] == b"WAVE"
    i, fmt, data = 12, None, None
    while i < len(b) - 8:
        cid, n = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        if cid == b"fmt ":
            fmt = struct.unpack("<HHIIHH", b[i + 8:i + 24])
        if cid == b"data":
            data = b[i + 8:i + 8 + n]
        i += 8 + n + (n & 1)
    tag, ch, sr, _, _, bits = fmt
    assert tag == 3 and bits == 32, fmt
    return np.frombuffer(data, "<f4").reshape(-1, ch).astype(np.float64), sr


def check(name, meta):
    """What is really on disk."""
    x, sr = read_float_wav(os.path.join(RENDER, name + ".wav"))
    lead = meta["lead_samples"]
    a = np.abs(x).max(1)
    nz = np.nonzero(a > 1e-5)[0]
    first = int(nz[0]) if len(nz) else None
    last = int(nz[-1]) if len(nz) else None
    return dict(sr=sr, channels=x.shape[1], frames=len(x), seconds=round(len(x) / sr, 4), peak_dbfs=round(20 * np.log10(a.max() + 1e-12), 2), non_finite=int((~np.isfinite(x)).sum()),
                pre_roll_silent=bool(np.abs(x[:max(lead - 2, 0)]).max() < 1e-6) if lead > 2 else None,
                first_sound_ms_after_cycle0=round((first - lead) / sr * 1000, 3) if first is not None else None,
                last_sound_ms_after_cycle0=round((last - lead) / sr * 1000, 1) if last is not None else None,
                level_at_end_db=round(20 * np.log10(np.abs(x[-int(0.005 * sr):]).max() + 1e-12), 1), dc=[round(float(v), 6) for v in x.mean(0)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--cycles", type=float)
    ap.add_argument("--cps", type=float)
    ap.add_argument("--sr", type=int, default=48000)
    ap.add_argument("--lead", type=float, default=0.25)
    ap.add_argument("--name")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--timeout", type=float, default=180)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    st = get(a.port, "/status")
    if st["last_poll_age_s"] is None or st["last_poll_age_s"] > 45:
        print("WARNING: the render page has not asked for work recently (last poll age: %s s). Is http://localhost:%d/ open in the browser pane?" % (st["last_poll_age_s"], a.port), file=sys.stderr)
    ids = {}
    for f in a.files:
        code = open(f, encoding="utf-8").read()
        h = header(code)
        name = a.name if (a.name and len(a.files) == 1) else h.get("name") or os.path.basename(f).replace(".strudel.js", "").replace(".js", "")
        seconds = a.seconds if a.seconds is not None else float(h.get("seconds", "2").split()[0])
        cycles = a.cycles if a.cycles is not None else (float(h["cycles"].split()[0]) if "cycles" in h else None)
        cps = a.cps if a.cps is not None else float(h.get("cps", "0.5").split()[0])
        job = dict(name=name, code=code, seconds=seconds, cycles=cycles, cps=cps, sr=a.sr, lead=a.lead)
        for p in (os.path.join(RENDER, name + ".wav"), os.path.join(RENDER, name + ".json")):
            if os.path.exists(p):
                os.remove(p)
        ids[post(a.port, "/enqueue", job)["id"]] = name
    t0, failed, done = time.time(), 0, set()
    while len(done) < len(ids) and time.time() - t0 < a.timeout:
        st = get(a.port, "/status")["jobs"]
        for i, name in ids.items():
            j = st.get(str(i))
            if i in done or not j or j["state"] not in ("done", "failed"):
                continue
            done.add(i)
            if j["state"] == "failed":
                failed += 1
                print("FAILED %s: %s" % (name, (j.get("error") or "")[:600]))
                continue
            m = j["meta"]
            c = check(name, m)
            ok = c["non_finite"] == 0 and c["frames"] == m["frames"] and not m["hap_errors"]
            failed += 0 if ok else 1
            extra = dict(c)
            json.dump(dict(json.load(open(os.path.join(RENDER, name + ".json"))), on_disk=extra), open(os.path.join(RENDER, name + ".json"), "w"), indent=1)
            if not a.quiet or not ok:
                print("%s %-28s cps %.4f  %d ev  %.3f s  peak %6.1f dBFS  first sound %+.2f ms  end %.0f dB  %d ms%s%s" % (
                    "ok  " if ok else "BAD ", name, m["cps"], m["scheduled"], c["seconds"] - m["lead_s"], c["peak_dbfs"], c["first_sound_ms_after_cycle0"] if c["first_sound_ms_after_cycle0"] is not None else float("nan"),
                    c["level_at_end_db"], m["render_wall_ms"], ("  errors: %s" % m["hap_errors"]) if m["hap_errors"] else "", ("  strudel: %s" % m["strudel_messages"]) if m["strudel_messages"] else ""))
        time.sleep(0.25)
    if len(done) < len(ids):
        print("TIMEOUT: %d of %d jobs not finished" % (len(ids) - len(done), len(ids)))
        failed += len(ids) - len(done)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
