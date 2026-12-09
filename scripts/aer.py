"""aer.py  build the After Effects project with finish9.jsx, then render it with several aerender processes at once.

  aer.py bake  base_cfg.json [shot ...]            retimed shots -> <baked>/<shot>.mov (one aerender per shot)
  aer.py range base_cfg.json out_dir f0 f1 [...]   MASTER frames f0..f1-1 (more ranges allowed) -> TIFF sequence m_#####.tif, in chunks
  options: --procs N (default 6)   --chunk N frames per process (default 40)   --set key=json (override a cfg value)

After Effects itself renders on two or three cores; this machine has 32, so the work is split across processes.
"""
import json, os, subprocess, sys, time

AE = r"C:\Program Files\Adobe\Adobe After Effects 2027\Support Files"
HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ae9"))


def build(cfg):
    json.dump(cfg, open(os.path.join(HERE, "finish9.cfg.json"), "w"), indent=1)
    log = os.path.join(HERE, "finish9.log")
    if os.path.exists(log):
        os.remove(log)
    subprocess.run([os.path.join(AE, "AfterFX.com"), "-noui", "-r", os.path.join(HERE, "finish9.jsx")], capture_output=True)
    txt = open(log, encoding="utf-8").read() if os.path.exists(log) else "no log"
    if "OK" not in txt.split("\n")[-1]:
        print(txt); sys.exit("build failed")
    return txt


def run_all(jobs, procs):
    """jobs: (label, args, logfile). Runs them with at most `procs` at a time."""
    t0, running, todo, bad = time.time(), [], list(jobs), []
    while todo or running:
        while todo and len(running) < procs:
            label, args, logf = todo.pop(0)
            running.append((label, subprocess.Popen([os.path.join(AE, "aerender.exe")] + args, stdout=open(logf, "w"), stderr=subprocess.STDOUT), logf))
        time.sleep(1.0)
        for r in list(running):
            if r[1].poll() is not None:
                running.remove(r)
                tail = open(r[2], errors="replace").read()[-400:]
                ok = r[1].returncode == 0 and "Finished composition" in open(r[2], errors="replace").read()
                print("%-14s %s  %4.0f s" % (r[0], "ok" if ok else "FAILED", time.time() - t0), flush=True)
                if not ok:
                    bad.append(r[0]); print(tail)
    return bad


def main():
    a = sys.argv[1:]
    procs, chunk, over = 6, 40, {}
    while "--procs" in a:
        i = a.index("--procs"); procs = int(a[i + 1]); del a[i:i + 2]
    while "--chunk" in a:
        i = a.index("--chunk"); chunk = int(a[i + 1]); del a[i:i + 2]
    while "--set" in a:
        i = a.index("--set"); k, v = a[i + 1].split("=", 1); over[k] = json.loads(v); del a[i:i + 2]
    mode, cfg = a[0], json.load(open(a[1]))
    cfg.update(over)
    win = lambda p: os.path.normpath(p)
    proj = win(os.path.join(HERE, cfg["project"]))
    logs = os.path.join(HERE, "aer_logs"); os.makedirs(logs, exist_ok=True)
    if mode == "bake":
        cfg["mode"] = "bake"
        if a[2:]:
            cfg["only_shots"] = a[2:]
        txt = build(cfg)
        names = [l for l in txt.split("\n") if l.startswith("BAKE ")][0].split()[1:]
        baked = win(os.path.join(HERE, cfg.get("baked", "../edit/v9/baked/"))); os.makedirs(baked, exist_ok=True)
        jobs = []
        for n in names:
            o = os.path.join(baked, n + ".mov")
            if os.path.exists(o):
                os.remove(o)
            jobs.append((n, ["-project", proj, "-comp", "S_" + n, "-OMtemplate", cfg.get("final_template", "High Quality"), "-output", o], os.path.join(logs, "bake_%s.txt" % n)))
        bad = run_all(jobs, procs)
    else:
        out = win(os.path.join(HERE, a[2])); os.makedirs(out, exist_ok=True)
        rng = [(int(a[i]), int(a[i + 1])) for i in range(3, len(a) - 1, 2)]
        cfg["mode"] = "project"
        build(cfg)
        jobs = []
        for f0, f1 in rng:
            for c0 in range(f0, f1, chunk):
                c1 = min(f1, c0 + chunk) - 1
                for f in range(c0, c1 + 1):
                    p = os.path.join(out, "m_%05d.tif" % f)
                    if os.path.exists(p):
                        os.remove(p)
                jobs.append(("%d-%d" % (c0, c1), ["-project", proj, "-comp", "MASTER", "-s", str(c0), "-e", str(c1), "-OMtemplate", "TIFF Sequence with Alpha",
                                                   "-output", os.path.join(out, "m_[#####].tif")], os.path.join(logs, "range_%d.txt" % c0)))
        bad = run_all(jobs, procs)
    print("FAILED: " + " ".join(bad) if bad else "all done")


if __name__ == "__main__":
    main()
