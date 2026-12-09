"""server.py [port=8765]
Local job server for the Strudel -> WAV renderer (Python standard library only, listens on 127.0.0.1).

  GET  /                 the render page (page/index.html); it loads Strudel and works through the job queue
  GET  /config           {"strudel_url": ...}   which Strudel build the page loads (config.json)
  GET  /next             long poll: the next queued job as JSON, or {} after 20 s
  POST /enqueue          JSON {name, code, seconds, cycles, cps, sr, lead}  -> {"id": n}
  POST /save?id=&name=&sr=&ch=   body = raw interleaved float32 little-endian PCM  -> writes render/<name>.wav (32-bit float WAV)
  POST /done             JSON {id, name, ok, error, meta}     -> writes render/<name>.json, marks the job finished
  POST /log              text line from the page -> render/page.log
  GET  /status           queue, finished jobs, when the page last asked for work
"""
import sys, os, json, time, struct, threading, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
RENDER = os.path.join(ROOT, "render")
os.makedirs(RENDER, exist_ok=True)
LOCK = threading.Condition()
QUEUE, JOBS, STATE = [], {}, {"next_id": 1, "last_poll": 0.0, "worker": None}


def wav_float32(path, raw, sr, ch):
    n = len(raw) - len(raw) % (4 * ch)
    raw = raw[:n]
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 4 + 26 + 12 + 8 + n) + b"WAVE")
        f.write(b"fmt " + struct.pack("<IHHIIHHH", 18, 3, ch, sr, sr * ch * 4, ch * 4, 32, 0))
        f.write(b"fact" + struct.pack("<II", 4, n // (4 * ch)))
        f.write(b"data" + struct.pack("<I", n))
        f.write(raw)
    return n // (4 * ch)


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length", "0"))
        return self.rfile.read(n) if n else b""

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self.send(200, open(os.path.join(ROOT, "page", "index.html"), "rb").read(), "text/html; charset=utf-8")
        if u.path == "/config":
            return self.send(200, open(os.path.join(ROOT, "config.json"), "rb").read())
        if u.path == "/next":
            q = urllib.parse.parse_qs(u.query)
            with LOCK:
                STATE["last_poll"] = time.time()
                STATE["worker"] = q.get("worker", [None])[0]
                end = time.time() + 20
                while not QUEUE and time.time() < end:
                    LOCK.wait(timeout=end - time.time())
                STATE["last_poll"] = time.time()
                if QUEUE:
                    job = QUEUE.pop(0)
                    job["state"] = "rendering"
                    job["t_start"] = time.time()
                    return self.send(200, {k: job[k] for k in ("id", "name", "code", "seconds", "cycles", "cps", "sr", "lead")})
            return self.send(200, {})
        if u.path == "/status":
            with LOCK:
                return self.send(200, dict(queued=[j["name"] for j in QUEUE], last_poll_age_s=round(time.time() - STATE["last_poll"], 1) if STATE["last_poll"] else None,
                                           worker=STATE["worker"], jobs={str(i): {k: v for k, v in j.items() if k != "code"} for i, j in JOBS.items()}))
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        data = self.body()
        if u.path == "/enqueue":
            j = json.loads(data.decode("utf-8"))
            with LOCK:
                j["id"] = STATE["next_id"]
                STATE["next_id"] += 1
                j.setdefault("sr", 48000)
                j.setdefault("lead", 0.25)
                j.setdefault("cycles", None)
                j["state"] = "queued"
                JOBS[j["id"]] = j
                QUEUE.append(j)
                LOCK.notify_all()
            return self.send(200, {"id": j["id"]})
        if u.path == "/save":
            name = os.path.basename(q["name"])
            assert name and all(c.isalnum() or c in "._-" for c in name), name
            frames = wav_float32(os.path.join(RENDER, name + ".wav"), data, int(q["sr"]), int(q["ch"]))
            return self.send(200, {"frames": frames})
        if u.path == "/done":
            d = json.loads(data.decode("utf-8"))
            with LOCK:
                j = JOBS.get(int(d["id"]))
                if j:
                    j["state"] = "done" if d.get("ok") else "failed"
                    j["error"] = d.get("error")
                    j["wall_s"] = round(time.time() - j.get("t_start", time.time()), 2)
                    j["meta"] = d.get("meta")
                    LOCK.notify_all()
            name = os.path.basename(d.get("name", "job%s" % d["id"]))
            json.dump(d, open(os.path.join(RENDER, name + ".json"), "w"), indent=1)
            return self.send(200, {"ok": True})
        if u.path == "/log":
            with open(os.path.join(RENDER, "page.log"), "a", encoding="utf-8") as f:
                f.write(time.strftime("%H:%M:%S ") + data.decode("utf-8", "replace").rstrip() + "\n")
            return self.send(200, {"ok": True})
        return self.send(404, {"error": "not found"})


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    srv.daemon_threads = True
    print("strudel render server on http://127.0.0.1:%d/  (render dir %s)" % (port, RENDER), flush=True)
    srv.serve_forever()
