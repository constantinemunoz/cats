// finish9.jsx - builds the whole JRCATS v9 edit natively in After Effects and renders it.
// Run:  AfterFX.com -noui -r finish9.jsx      (settings: finish9.cfg.json next to this file; relative paths are relative to it)
//
// Input:  edl_v9.json (shots), plates/ + plates.json (one clip per shot with handles: render9.py plates),
//         v9_timeline.json (transitions, hits, look), Blender rink clips, Premiere Pro Object Mask mattes.
// Unlike v8 the cut itself lives here: every shot is a layer, speed ramps are time remapping with Pixel Motion and
// CC Force Motion Blur (real integrated blur, no ghost copies), transitions are built from native effects.
(function () {
    var here = (new File($.fileName)).parent.fsName.split(String.fromCharCode(92)).join("/") + "/";
    var log = [];
    function say(s) { log.push(String(s)); }
    function readText(p) { var f = new File(p); f.encoding = "UTF-8"; f.open("r"); var s = f.read(); f.close(); return s; }
    function readJson(p) { return eval("(" + readText(p) + ")"); }
    function writeLog() { var f = new File(here + (cfgName || "finish9") + ".log"); f.encoding = "UTF-8"; f.open("w"); f.write(log.join("\n")); f.close(); }
    function abs(p) { return (p.charAt(1) === ":" || p.charAt(0) === "/") ? p : here + p; }
    function dirOf(p) { return p.substring(0, p.lastIndexOf("/") + 1); }
    var cfgName = "finish9";
    try {
        var cfg = readJson(here + "finish9.cfg.json");
        var edlPath = abs(cfg.edl), edl = readJson(edlPath), TL = readJson(abs(cfg.timeline));
        var platesDir = abs(cfg.plates), plates = readJson(platesDir + "plates.json");
        var W = 1080, H = 1920, FPS = 30, NF = edl.total, LK = TL.look;
        var T = function (f) { return f / FPS; };
        say("After Effects " + app.version);
        app.newProject();
        var proj = app.project;
        proj.bitsPerChannel = 16;

        // ---------- helpers
        var footCache = {};
        function imp(p) { if (!footCache[p]) footCache[p] = proj.importFile(new ImportOptions(new File(p))); return footCache[p]; }
        function fx(layer, match) { return layer.property("ADBE Effect Parade").addProperty(match); }
        function adj(comp, name, fa, fb) {
            var a = comp.layers.addSolid([1, 1, 1], name, W, H, 1, comp.duration); a.adjustmentLayer = true;
            if (fa !== undefined) { a.inPoint = T(fa); a.outPoint = T(fb); }
            return a;
        }
        function keys(prop, fa, fb, fn) {              // one key per frame fa..fb inclusive
            var times = [], vals = [], f;
            for (f = fa; f <= fb; f++) { times.push(T(f)); vals.push(fn(f)); }
            prop.setValuesAtTimes(times, vals);
        }
        function hold(prop) { var i; for (i = 1; i <= prop.numKeys; i++) prop.setInterpolationTypeAtKey(i, KeyframeInterpolationType.HOLD, KeyframeInterpolationType.HOLD); }
        function sparse(arr, zero) {
            var times = [], vals = [], f, same = function (a, b) { return Math.abs(a - b) < 1e-6; };
            for (f = 0; f < arr.length; f++) {
                var p = f > 0 ? arr[f - 1] : zero, n = f + 1 < arr.length ? arr[f + 1] : arr[f];
                if (f === 0 || !same(arr[f], p) || !same(arr[f], n)) { times.push(T(f)); vals.push(arr[f]); }
            }
            return [times, vals];
        }
        function setArr(prop, arr, zero) { var s = sparse(arr, zero); prop.setValuesAtTimes(s[0], s[1]); }
        function env(j, n) { return j < 0 || j >= n ? 0 : Math.pow(1 - j / n, 2.2); }
        function acc(u, p) { return u <= 0 ? 0 : Math.pow(u, p); }                 // ease in: slow start, fastest at the cut
        function dec(u, p) { return u >= 1 ? 0 : Math.pow(1 - u, p); }             // what is left of an ease out (1 at the cut, 0 when settled)
        var TR = "ADBE Geometry2", TR_ANCHOR = "ADBE Geometry2-0001", TR_POS = "ADBE Geometry2-0002", TR_SCALE = "ADBE Geometry2-0003", TR_ROT = "ADBE Geometry2-0007",
            TR_COMPSH = "ADBE Geometry2-0009", TR_SH = "ADBE Geometry2-0010";
        function tile(layer, w, h) {
            var m = fx(layer, "ADBE Tile");
            m.property("ADBE Tile-0004").setValue(w); m.property("ADBE Tile-0005").setValue(h); m.property("ADBE Tile-0006").setValue(1);
            return m;
        }
        function transform(layer, shutter) {
            var t = fx(layer, TR);
            t.property(TR_COMPSH).setValue(0); t.property(TR_SH).setValue(shutter);
            return t;
        }

        // ================= MASTER: the cut
        var M = proj.items.addComp("MASTER", W, H, 1, NF / FPS, FPS);
        M.bgColor = [0, 0, 0];
        M.frameBlending = true; M.motionBlur = true; M.shutterAngle = 180; M.shutterPhase = -90;
        // the Transform-effect whips move half a frame width per frame: with the default 16 samples their blur breaks
        // into visible stepped copies, so the comp gets the maximum sample count (only frames with motion pay for it)
        function hiSamples(c) { try { c.motionBlurSamplesPerFrame = 64; c.motionBlurAdaptiveSampleLimit = 256; } catch (eS) { say("samples: " + eS); } }
        hiSamples(M);
        var L = {}, SH = {}, i, j, f, b;
        for (i = 0; i < edl.shots.length; i++) SH[edl.shots[i].id] = edl.shots[i];

        // retimed footage: per-frame time remap; in-between frames by Pixel Motion; frames faster than real time are
        // integrated over the shutter with CC Force Motion Blur (real motion blur, no ghost copies)
        function retime(tag, foot, p, n, noBlur) {
            var total = n + p.hb + p.ha, R = proj.items.addComp("R_" + tag, W, H, 1, total / FPS, FPS), pl = R.layers.add(foot);
            pl.timeRemapEnabled = true;
            var tr = pl.property("ADBE Time Remapping"), times = [], vals = [], frac = false, q;
            for (q = 0; q <= total; q++) { times.push(T(q)); vals.push((p.sf[q] - p.s0) / 60); if (Math.abs(p.sf[q] - Math.round(p.sf[q])) > 1e-6) frac = true; }
            tr.setValuesAtTimes(times, vals);
            while (tr.numKeys > times.length) tr.removeKey(tr.numKeys);
            pl.inPoint = 0; pl.outPoint = R.duration;
            R.frameBlending = true;
            if (frac) pl.frameBlendingType = FrameBlendingType.PIXEL_MOTION;
            var S = proj.items.addComp("S_" + tag, W, H, 1, total / FPS, FPS); S.frameBlending = true;
            S.layers.add(R);
            var q0 = -1, maxStep = 0;
            for (q = 0; q <= total; q++) {
                var fast = !noBlur && q < total && p.step[q] > 2.05;
                if (fast && q0 < 0) { q0 = q; maxStep = 0; }
                if (fast) maxStep = Math.max(maxStep, p.step[q]);
                if (!fast && q0 >= 0) {
                    var bl = S.layers.add(R); bl.name = "motion blur " + q0 + "-" + q; bl.inPoint = T(q0); bl.outPoint = T(q);
                    var mb = fx(bl, "CC Force Motion Blur");
                    mb.property("CC Force Motion Blur-0001").setValue(Math.max(12, Math.min(72, Math.round(maxStep * 5))));
                    mb.property("CC Force Motion Blur-0002").setValue(1);
                    mb.property("CC Force Motion Blur-0003").setValue(TL.ramp_shutter || 180);
                    mb.property("CC Force Motion Blur-0004").setValue(1);
                    q0 = -1;
                }
            }
            return S;
        }
        function addShot(d, noBlur) {
            var p = plates[d.id], lay, foot, n = d.f1 - d.f0;
            if (p.kind === "clip") {
                foot = imp(dirOf(edlPath) + p.file);
                lay = M.layers.add(foot); lay.startTime = T(p.first);
            } else if (p.kind === "tl") {
                foot = imp(platesDir + p.file);
                lay = M.layers.add(foot); lay.startTime = T(d.f0 - p.hb);
            } else {
                // a retimed shot is rendered once on its own ("bake") and reused: its motion-blurred frames are slow to compute
                var bf = new File(bakedDir + d.id + ".mov");
                if (cfg.mode !== "bake" && bf.exists) lay = M.layers.add(imp(bakedDir + d.id + ".mov"));
                else {
                    foot = imp(platesDir + p.file); foot.mainSource.conformFrameRate = 60;
                    var sc = retime(d.id, foot, p, n, noBlur);
                    if (cfg.mode === "bake") toBake.push([d.id, sc]);
                    lay = M.layers.add(sc);
                }
                lay.startTime = T(d.f0 - p.hb);
            }
            lay.name = d.id; lay.inPoint = T(d.f0); lay.outPoint = T(d.f1);
            L[d.id] = lay;
            return lay;
        }
        var bakedDir = abs(cfg.baked || "../edit/v9/baked/"), toBake = [];
        var only = cfg.only_shots ? {} : null, nskip = 0;
        if (only) for (i = 0; i < cfg.only_shots.length; i++) only[cfg.only_shots[i]] = 1;
        for (i = 0; i < edl.shots.length; i++) {
            var d = edl.shots[i];
            if (!plates[d.id] || (only && !only[d.id])) { nskip++; continue; }
            if (d.role) continue;                              // panels and the wipe are placed further down
            if (plates[d.id].kind === "clip" && !(new File(dirOf(edlPath) + plates[d.id].file)).exists) { say("clip not there yet: " + d.id); continue; }
            addShot(d);
        }
        if (nskip) say(nskip + " shots left out");
        // strobe intercuts: the partner shot flickers in every `step` frames
        for (i = 0; i < edl.shots.length; i++) {
            d = edl.shots[i];
            if (!d.alt_of || !L[d.id]) continue;
            var op = L[d.id].property("ADBE Transform Group").property("ADBE Opacity"), st = (TL.strobe_step || 2);
            keys(op, d.f0, d.f1 - 1, function (f) { return (Math.floor((f - d.f0) / st) % 2 === 1) ? 100 : 0; });
            hold(op);
        }
        // ================= composite moments and transitions (all native effects; players are only ever cut out with
        //                   Premiere Pro Object Mask mattes)
        function dupShot(id, name, fa, fb) {              // a second layer of the same shot, same timing, visible fa..fb
            var lay = M.layers.add(L[id].source);
            lay.startTime = L[id].startTime; lay.name = name; lay.inPoint = T(fa); lay.outPoint = T(fb);
            return lay;
        }
        function xf(name, fa, fb, shutter, fn, tw, th) {  // adjustment layer fa..fb: mirror tiling + Transform keyed per frame
            var a = adj(M, name, fa, fb);
            tile(a, tw || 300, th || 300);
            var t = transform(a, shutter), times = [], pos = [], sc = [], rot = [], f, v, anyR = false;
            for (f = fa; f <= fb; f++) {
                v = fn(f); times.push(T(f));
                pos.push([W / 2 + (v.x || 0), H / 2 + (v.y || 0)]); sc.push(v.s === undefined ? 100 : v.s); rot.push(v.r || 0);
                if (v.r) anyR = true;
            }
            t.property(TR_POS).setValuesAtTimes(times, pos);
            t.property(TR_SCALE).setValuesAtTimes(times, sc);
            if (anyR) t.property(TR_ROT).setValuesAtTimes(times, rot);
            return a;
        }
        var TX = {};
        // scale pop on the first frames of a shot
        TX.punch = function (t) {
            var c = t.f, n = t.len || 5, amt = t.amt || 10;
            xf("punch-in " + c, c, c + n, 150, function (f) { return { s: 100 + amt * dec((f - c) / n, 2.4) }; });
        };
        // whip / slide, side to side: the outgoing shot accelerates off, the incoming one lands
        // The Transform effect's own blur samples a fast translation only ~20 times (visible stepped copies), so the
        // slide moves unblurred and a Directional Blur, keyed to the speed of every frame, does the motion blur.
        TX.slide = function (t) {
            var c = t.f, P = t.pre || 3, Q = t.post || 4, D = (t.dist || 0.85) * W, dir = t.dir || 1, sh = (t.shutter || 340) / 360;
            var xo = function (f) { return -dir * D * acc((f - (c - P)) / P, 2.6); }, xi = function (f) { return dir * D * dec((f - c) / Q, 2.6); };
            var part = function (name, fa, fb, X) {
                var a = xf(name, fa, fb, 0, function (f) { return { x: X(f) }; });
                var db = fx(a, "ADBE Motion Blur"); db.property(1).setValue(90);
                keys(db.property(2), fa, fb, function (f) { return Math.min(1000, Math.abs(X(f + 0.5) - X(f - 0.5)) * sh); });
            };
            part("slide out " + c, c - P, c, xo);
            part("slide in " + c, c, c + Q, xi);
        };
        // smooth zoom through the cut (dir 1 = pushing in, -1 = pulling out)
        TX.zoom = function (t) {
            var c = t.f, P = t.pre || 4, Q = t.post || 4, zin = (t.dir || 1) > 0, sh = t.shutter || 320;
            // the incoming shot starts at most ~30 % small, so the mirror tiles never read as copies of the player
            var a = zin ? (t.out_scale || 2.6) : 1 / (t.out_scale || 1.7), b = zin ? (t.in_scale || 0.72) : 1 / (t.in_scale || 0.42);
            var so = function (f) { return Math.pow(a, acc((f - (c - P)) / P, 2.4)); }, si = function (f) { return Math.pow(b, dec((f - c) / Q, 2.4)); };
            var part = function (name, fa, fb, S, floor) {
                var l = xf(name, fa, fb, sh, function (f) { return { s: 100 * S(f) }; });
                // a radial blur keyed to the zoom speed of every frame smooths what the Transform blur steps; on the
                // incoming shot it also peaks on the cut frame, where it hides the mirrored tile edges
                var rb = fx(l, "CC Radial Fast Blur"); rb.property(1).setValue([W / 2, H / 2]);
                keys(rb.property(2), fa, fb, function (f) { return Math.min(t.max_blur || 80, Math.max(floor(f), (t.blur_k || 150) * Math.abs(Math.log(S(f + 0.5) / S(f - 0.5))))); });
            };
            part("zoom out-shot " + c, c - P, c, so, function () { return 0; });
            part("zoom in-shot " + c, c, c + Q, si, function (f) { return zin ? (t.in_blur || 60) * dec((f - c) / Q, 2.0) : 0; });
        };
        // spin
        TX.spin = function (t) {
            // rotation moves the frame edge ~40 degrees a frame: the Transform blur steps it, so the rotation itself is
            // blurred by Radial Blur (spin) and the scale part by CC Radial Fast Blur, each keyed to that frame's speed
            var c = t.f, P = t.pre || 4, Q = t.post || 4, R = t.deg || 75, dir = t.dir || 1, zs = t.scale || 45, sh = (t.shutter || 320) / 360;
            var wo = function (f) { return acc((f - (c - P)) / P, 2.5); }, wi = function (f) { return dec((f - c) / Q, 2.5); };
            var part = function (name, fa, fb, w, sgn) {
                // tiles only as wide as the rotated frame needs (<= 160 %): the spin blur's cost grows with the buffer
                var l = xf(name, fa, fb, 0, function (f) { var v = w(f); return { r: sgn * dir * R * v, s: 100 + zs * v }; }, 170, 115);
                var rb = fx(l, "ADBE Radial Blur");
                rb.property("ADBE Radial Blur-0002").setValue([W / 2, H / 2]); rb.property("ADBE Radial Blur-0003").setValue(1); rb.property("ADBE Radial Blur-0004").setValue(2);
                keys(rb.property("ADBE Radial Blur-0001"), fa, fb, function (f) { return Math.min(t.max_spin || 60, R * Math.abs(w(f + 0.5) - w(f - 0.5)) * sh); });
                var zb = fx(l, "CC Radial Fast Blur"); zb.property(1).setValue([W / 2, H / 2]);
                keys(zb.property(2), fa, fb, function (f) { return Math.min(60, 150 * Math.abs(Math.log((100 + zs * w(f + 0.5)) / (100 + zs * w(f - 0.5))))); });
            };
            part("spin out " + c, c - P, c, wo, 1);
            part("spin in " + c, c, c + Q, wi, -1);
        };
        // lens bounce: the picture bulges through the cut (Optics Compensation, reverse lens distortion)
        TX.warp = function (t) {
            var c = t.f, P = t.pre || 4, Q = t.post || 5, F = t.fov || 105, zs = t.scale || 22;
            var w = function (f) { return f <= c ? acc((f - (c - P)) / P, 2.2) : dec((f - c) / Q, 2.0); };
            var a = adj(M, "lens bounce " + c, c - P, c + Q);
            tile(a, 200, 200);
            var oc = fx(a, "ADBE Optics Compensation");
            oc.property("ADBE Optics Compensation-0002").setValue(1);
            keys(oc.property("ADBE Optics Compensation-0001"), c - P, c + Q, function (f) { return F * w(f); });
            var tr = transform(a, 200);
            keys(tr.property(TR_SCALE), c - P, c + Q, function (f) { return 100 + zs * w(f); });
        };
        // stretch (CC Scale Wipe), side to side
        TX.stretch = function (t) {
            var c = t.f, P = t.pre || 3, Q = t.post || 4, A = t.amt || 5, dir = t.dir || 1;
            var x1 = t.out_x === undefined ? (dir > 0 ? 0 : W) : t.out_x, x2 = t.in_x === undefined ? (dir > 0 ? W : 0) : t.in_x;
            var a = adj(M, "stretch out " + c, c - P, c); tile(a, 300, 100);
            var s1 = fx(a, "CC Scale Wipe");
            s1.property("CC Scale Wipe-0002").setValue([x1, H / 2]); s1.property("CC Scale Wipe-0003").setValue(dir > 0 ? 90 : -90);
            keys(s1.property("CC Scale Wipe-0001"), c - P, c, function (f) { return A * acc((f - (c - P)) / P, 2.2); });
            var b2 = adj(M, "stretch in " + c, c, c + Q); tile(b2, 300, 100);
            var s2 = fx(b2, "CC Scale Wipe");
            s2.property("CC Scale Wipe-0002").setValue([x2, H / 2]); s2.property("CC Scale Wipe-0003").setValue(dir > 0 ? -90 : 90);
            keys(s2.property("CC Scale Wipe-0001"), c, c + Q, function (f) { return A * dec((f - c) / Q, 2.2); });
        };
        // zoom-blur punch-through: push in with a radial blur that peaks on the cut
        TX.zoomblur = function (t) {
            var c = t.f, P = t.pre || 4, Q = t.post || 4, A = t.amt || 70;
            var w = function (f) { return f < c ? acc((f - (c - P) + 1) / P, 2.2) : dec((f - c) / Q, 2.0); };
            var a = adj(M, "zoom blur " + c, c - P, c + Q);
            var rb = fx(a, "CC Radial Fast Blur");
            rb.property(1).setValue(t.center || [W / 2, H * 0.45]);
            keys(rb.property(2), c - P, c + Q, function (f) { return A * w(f); });
            xf("zoom blur push out " + c, c - P, c, 200, function (f) { return { s: 100 * Math.pow(1.7, acc((f - (c - P)) / P, 2.4)) }; });
            xf("zoom blur push in " + c, c, c + Q, 200, function (f) { return { s: 100 * Math.pow(0.66, dec((f - c) / Q, 2.4)) }; });
        };
        // RGB split hit
        TX.rgb = function (t) {
            var c = t.f, n = t.len || 4, A = t.amt || 14;
            var a = adj(M, "rgb split " + c, c, c + n);
            var ca = fx(a, "Mettle SkyBox Chromatic Aberrat");
            keys(ca.property("Mettle SkyBox Chromatic Aberrat-0004"), c, c + n, function (f) { return A * dec((f - c) / n, 1.6); });
            keys(ca.property("Mettle SkyBox Chromatic Aberrat-0006"), c, c + n, function (f) { return -A * dec((f - c) / n, 1.6); });
            if (t.falloff !== undefined) ca.property("Mettle SkyBox Chromatic Aberrat-0007").setValue(t.falloff);
            if (t.punch) TX.punch({ f: c, len: n + 1, amt: t.punch });
        };
        // digital glitch, a few frames
        // slice glitch: hard horizontal bands shifted sideways (Wave Warp, noise wave travelling vertically), new
        // every frame, with a small colour split; it straddles the cut and dies in three frames
        TX.glitch = function (t) {
            var c = t.f, n = t.len || 3, pre = t.pre === undefined ? 1 : t.pre, A = t.amt || 70, fa = c - pre, fb = c + n;
            var env2 = function (f) { return f < c ? 0.55 : Math.pow(1 - (f - c) / (n + 1), 1.3); };
            var a = adj(M, "glitch " + c, fa, fb);
            tile(a, 140, 100);
            var ww = fx(a, "ADBE Wave Warp");
            ww.property(1).setValue(2);                                    // square: hard-edged bands
            ww.property(4).setValue(0); ww.property(5).setValue(0); ww.property(6).setValue(1);
            keys(ww.property(2), fa, fb, function (f) { return A * env2(f) * (0.7 + 0.6 * ((f * 7919) % 13) / 13); });
            keys(ww.property(3), fa, fb, function (f) { return 40 + ((f * 104729) % 9) * 22; });
            keys(ww.property(7), fa, fb, function (f) { return (f * 137) % 360; });
            hold(ww.property(2)); hold(ww.property(3)); hold(ww.property(7));
            var w2 = fx(a, "ADBE Wave Warp");                              // a second, wider square wave: irregular bands
            w2.property(1).setValue(2); w2.property(4).setValue(180); w2.property(5).setValue(0); w2.property(6).setValue(1);
            keys(w2.property(2), fa, fb, function (f) { return 0.6 * A * env2(f); });
            keys(w2.property(3), fa, fb, function (f) { return 150 + ((f * 7907) % 7) * 37; });
            keys(w2.property(7), fa, fb, function (f) { return (f * 211) % 360; });
            hold(w2.property(2)); hold(w2.property(3)); hold(w2.property(7));
            var ca = fx(a, "Mettle SkyBox Chromatic Aberrat");
            keys(ca.property("Mettle SkyBox Chromatic Aberrat-0004"), fa, fb, function (f) { return (t.rgb || 12) * env2(f); });
            keys(ca.property("Mettle SkyBox Chromatic Aberrat-0006"), fa, fb, function (f) { return -(t.rgb || 12) * env2(f); });
        };
        // negative flash
        TX.invert = function (t) {
            var a = adj(M, "invert " + t.f, t.f, t.f + (t.len || 1));
            fx(a, "ADBE Invert");
        };
        // luma fade: the outgoing shot stays on top and dissolves in order of brightness (the ice lets go first, the
        // darkest parts last). The matte is the shot's own luminance, blurred and with a wide soft ramp, so it reads as
        // a dissolve and never as a hard-edged cut-out (a plain Luma Key left ragged player-shaped blobs).
        TX.lumafade = function (t) {
            var c = t.f, n = t.len || 6, soft = t.soft || 0.45, p = t.curve || 0.85;
            var lay = dupShot(t.shot, "luma fade " + c, c, c + n);
            var mat = dupShot(t.shot, "luma fade matte " + c, c, c + n);
            fx(mat, "ADBE Tint");
            var bl = fx(mat, "ADBE Box Blur2"); bl.property(1).setValue(t.blur || 24); bl.property(2).setValue(2); bl.property(4).setValue(1);
            var lv = fx(mat, "ADBE Pro Levels2");
            var thr = function (f) { return 1 - Math.pow((f - c) / (n - 1), p); };      // 1 on the cut frame, 0 on the last one
            keys(lv.property("ADBE Pro Levels2-0004"), c, c + n - 1, function (f) { return Math.max(0, thr(f) - soft); });
            keys(lv.property("ADBE Pro Levels2-0005"), c, c + n - 1, function (f) { return Math.max(0.02, thr(f)); });
            lay.setTrackMatte(mat, TrackMatteType.LUMA_INVERTED);
            // and an overall fade, so the darkest parts never linger as isolated pieces
            keys(lay.property("ADBE Transform Group").property("ADBE Opacity"), c, c + n - 1, function (f) { return 100 * (1 - Math.pow((f - c) / (n - 1), t.op_curve || 1.6)); });
        };

        // ---- hero: the player (Premiere Object Mask matte) in colour and sharp, the rink behind him black and white, soft,
        //      and scaling at its own rate (parallax); everything snaps back on the bass hit
        var HERO = TL.hero;
        function interp(ks, f) {                           // piecewise linear through [frame, value] keys
            if (f <= ks[0][0]) return ks[0][1];
            for (var q = 1; q < ks.length; q++) if (f <= ks[q][0]) return ks[q - 1][1] + (ks[q][1] - ks[q - 1][1]) * (f - ks[q - 1][0]) / (ks[q][0] - ks[q - 1][0]);
            return ks[ks.length - 1][1];
        }
        if (HERO && L[HERO.shot] && !cfg.no_trans) {
            (function () {
                var h0 = HERO.f0, h1 = HERO.f1, bgL = L[HERO.shot], tg = bgL.property("ADBE Transform Group"), hEnd = HERO.bg_keys[HERO.bg_keys.length - 1][0];
                var cen = function (f) { return HERO.centers[Math.max(0, Math.min(HERO.centers.length - 1, f - h0))]; };
                keys(tg.property("ADBE Anchor Point"), h0, hEnd, cen); keys(tg.property("ADBE Position"), h0, hEnd, cen);
                keys(tg.property("ADBE Scale"), h0, hEnd, function (f) { var v = interp(HERO.bg_keys, f); return [v, v]; });
                var ha = adj(M, "hero: rink treatment", h0, HERO.hit);
                var ht = fx(ha, "ADBE Tint"); ht.property("ADBE Tint-0003").setValue(HERO.bg_desat);
                var hx2 = fx(ha, "ADBE Exposure2"); hx2.property("ADBE Exposure2-0003").setValue(HERO.bg_stops);
                var hb = fx(ha, "ADBE Box Blur2"); hb.property(1).setValue(HERO.bg_blur); hb.property(2).setValue(3); hb.property(4).setValue(1);
                var hfg = proj.items.addComp("HERO_FG", W, H, 1, (h1 - h0) / FPS, FPS);
                var hp = hfg.layers.add(bgL.source); hp.startTime = bgL.startTime - T(h0);
                var hm = hfg.layers.add(imp(abs(HERO.matte))); hm.startTime = T(HERO.matte_first - h0); hm.name = "Premiere Object Mask (matte)";
                if (HERO.choke) { var ck = fx(hm, "ADBE Simple Choker"); ck.property(2).setValue(HERO.choke); }
                hp.setTrackMatte(hm, TrackMatteType.ALPHA);
                var fgL = M.layers.add(hfg); fgL.name = "hero: player"; fgL.startTime = T(h0); fgL.inPoint = T(h0); fgL.outPoint = T(h1);
                var fg = fgL.property("ADBE Transform Group");
                keys(fg.property("ADBE Anchor Point"), h0, h1, cen); keys(fg.property("ADBE Position"), h0, h1, cen);
                keys(fg.property("ADBE Scale"), h0, h1, function (f) { var v = interp(HERO.fg_keys, f); return [v, v]; });
            })();
        }

        // ---- panels: three slanted strips, one player each, building on the hats
        var PAN = TL.panels;
        if (PAN && !cfg.no_trans) {
            (function () {
                // The split builds up: the first player fills the frame, then on each hat the next strip pushes in from the
                // right and every open strip slides over to make room (content and slanted edges move together, motion-blurred).
                var p0 = PAN.f0, p1 = PAN.f1, NQ = p1 - p0, pc = proj.items.addComp("PANELS", W, H, 1, NQ / FPS, FPS), k, n = PAN.strips.length;
                pc.bgColor = [0, 0, 0]; pc.motionBlur = true; pc.shutterAngle = PAN.shutter || 220; pc.shutterPhase = -(PAN.shutter || 220) / 2; hiSamples(pc);
                var sl = PAN.slant, gap = PAN.gap, EX = sl + 60, ok = true, R2 = PAN.push || 4;
                for (k = 0; k < n; k++) if (!plates[PAN.strips[k].shot]) ok = false;
                if (!ok) { say("panels skipped: plates missing"); return; }
                // the gaps close (strips overlap a few px) before the spin-out, so the spin blurs one clean full frame
                var gapAt = function (q) {
                    if (PAN.close === undefined) return gap;
                    var u = Math.max(0, Math.min(1, (q - (PAN.close - p0)) / (PAN.close_len || 2)));
                    return gap + ((PAN.close_gap || -6) - gap) * (u * u * (3 - 2 * u));
                };
                function stateEdges(m, gap) {                  // m strips on screen: [a, b] of every strip at mid-height
                    var e = [], kk;
                    for (kk = 0; kk < n; kk++) {
                        if (kk >= m) { e.push([W + EX + gap, W + 2 * EX + gap]); continue; }
                        e.push([kk === 0 ? -EX : kk * W / m + gap / 2, kk === m - 1 ? W + EX : (kk + 1) * W / m - gap / 2]);
                    }
                    return e;
                }
                function edgesAt(q) {                          // local frame q -> eased layout
                    var m = 1, u = 1, kk;
                    for (kk = 1; kk < n; kk++) {
                        var on2 = PAN.strips[kk].on - p0;
                        if (q >= on2) { m = kk + 1; u = Math.min(1, 1 - dec((q - on2 + 1) / (R2 + 1), 2.4)); }
                    }
                    var A = stateEdges(m - 1 < 1 ? 1 : m - 1, gapAt(q)), B = stateEdges(m, gapAt(q)), out = [];
                    if (m === 1) return B;
                    for (kk = 0; kk < n; kk++) out.push([A[kk][0] + (B[kk][0] - A[kk][0]) * u, A[kk][1] + (B[kk][1] - A[kk][1]) * u]);
                    return out;
                }
                for (k = 0; k < n; k++) {
                    var ps = PAN.strips[k], pp = plates[ps.shot], on = ps.on - p0;
                    var lay = pc.layers.add(imp(platesDir + pp.file)); lay.startTime = T(on - ps.first);
                    lay.inPoint = T(on); lay.outPoint = pc.duration; lay.motionBlur = true;
                    var tg = lay.property("ADBE Transform Group");
                    var mt = pc.layers.addSolid([1, 1, 1], "strip " + k, W, H, 1, pc.duration); mt.motionBlur = true;
                    var ms = mt.property("ADBE Mask Parade").addProperty("ADBE Mask Atom").property("ADBE Mask Shape");
                    var times = [], av = [], pv = [], sv = [], mv = [], q;
                    for (q = on; q <= NQ; q++) {
                        var ed = edgesAt(q)[k], a = ed[0], b = ed[1];
                        var drift = (q - on) / Math.max(1, NQ - on), s = ps.scale / 100 * (1 + (PAN.drift || 0.02) * drift);
                        var lo = Math.max(0, a - sl / 2), hi = Math.min(W, b + sl / 2), pos = (Math.max(0, Math.min(W, a)) + Math.max(0, Math.min(W, b))) / 2;
                        if (hi < lo) hi = lo;
                        var tr = ps.track[Math.min(ps.track.length - 1, q - on)], ax = tr[0];
                        ax = Math.max((pos - lo) / s, Math.min(W - (hi - pos) / s, ax));     // never uncover the plate's edge
                        times.push(T(q)); av.push([ax, H / 2]); pv.push([pos, H / 2]); sv.push([100 * s, 100 * s]);
                        var sp = new Shape();
                        sp.vertices = [[a + sl / 2, 0], [b + sl / 2, 0], [b - sl / 2, H], [a - sl / 2, H]]; sp.closed = true;
                        mv.push(sp);
                    }
                    tg.property("ADBE Anchor Point").setValuesAtTimes(times, av);
                    tg.property("ADBE Position").setValuesAtTimes(times, pv);
                    tg.property("ADBE Scale").setValuesAtTimes(times, sv);
                    ms.setValuesAtTimes(times, mv);
                    mt.inPoint = T(on);
                    lay.setTrackMatte(mt, TrackMatteType.ALPHA);
                }
                var pl = M.layers.add(pc); pl.name = "panels"; pl.startTime = T(p0); pl.inPoint = T(p0); pl.outPoint = T(p1);
            })();
        }

        // ---- body wipe: a red jersey crosses the lens (real footage, cut out with a Premiere Object Mask matte) and takes the cut with it
        var WIPE = TL.wipe;
        if (WIPE && plates[WIPE.shot] && !cfg.no_trans && (new File(abs(WIPE.matte))).exists) {
            (function () {
                var wd = SH[WIPE.shot], wp = plates[WIPE.shot];
                // no integrated blur here: on whole-frame 2.5x steps it doubled the jersey's edges; the source's own blur is enough
                var wl = addShot(wd, true);
                var mfoot = imp(abs(WIPE.matte)); mfoot.mainSource.conformFrameRate = 60;
                var ms = retime("wipe_matte", mfoot, wp, wd.f1 - wd.f0, true);
                var ml = M.layers.add(ms); ml.startTime = wl.startTime; ml.inPoint = wl.inPoint; ml.outPoint = wl.outPoint; ml.name = "wipe matte (Premiere Object Mask)";
                if (WIPE.choke) { var ck = fx(ml, "ADBE Simple Choker"); ck.property(2).setValue(WIPE.choke); }
                if (WIPE.soften) { var bb = fx(ml, "ADBE Box Blur2"); bb.property(1).setValue(WIPE.soften); bb.property(2).setValue(3); }
                wl.setTrackMatte(ml, WIPE.luma ? TrackMatteType.LUMA : TrackMatteType.ALPHA);
            })();
        } else if (WIPE) say("body wipe skipped (no plate or matte yet)");

        // ---- crest ignite (cg2): a neon Saber outline of the crest. The paths are After Effects' own Auto-trace of the crest
        //      silhouette (trace_crest.jsx), mapped onto the ice every frame through the Blender camera track. It writes on in
        //      gold and ignites red exactly on the trumpet hit, then holds with a modest flicker until the cut.
        var CR = TL.crest;
        if (CR && L.cg2 && !cfg.no_trans) {
            (function () {
                var fr = CR.frames, S_PRESET = "VIDEOCOPILOT LightSaber-0114", S_TYPE = "VIDEOCOPILOT LightSaber-0109", S_COLOR = "VIDEOCOPILOT LightSaber-0003",
                    S_GLOW = "VIDEOCOPILOT LightSaber-0004", S_SPREAD = "VIDEOCOPILOT LightSaber-0073", S_CORE = "VIDEOCOPILOT LightSaber-0005",
                    S_START = "VIDEOCOPILOT LightSaber-0111", S_END = "VIDEOCOPILOT LightSaber-0008", S_FLICK = "VIDEOCOPILOT LightSaber-0018";
                var w0 = CR.write0, hit = CR.hit, out = CR.out;
                var wr = function (f) { return Math.max(0, Math.min(1, (f - w0 + 1) / (hit - w0 + 1))); };   // a fast zip: a third of the outline a frame
                function saberLayer(name, color, core, spread) {
                    var sl = M.layers.addSolid([0, 0, 0], name, W, H, 1, M.duration);
                    var mp = sl.property("ADBE Mask Parade"), q, m, nm = fr[0].masks.length;
                    for (m = 0; m < nm; m++) {
                        var mk = mp.addProperty("ADBE Mask Atom"); mk.maskMode = MaskMode.NONE;
                        var times = [], vals = [];
                        for (q = 0; q < fr.length; q++) {
                            if (fr[q].f < w0 - 1 || fr[q].f > out + 1) continue;
                            var d = fr[q].masks[m], sp = new Shape();
                            sp.vertices = d.v; sp.inTangents = d.i; sp.outTangents = d.o; sp.closed = d.c;
                            times.push(T(fr[q].f)); vals.push(sp);
                        }
                        mk.property("ADBE Mask Shape").setValuesAtTimes(times, vals);
                    }
                    var sb = fx(sl, "VIDEOCOPILOT LightSaber");
                    sb.property(S_PRESET).setValue(1);
                    sb.property(S_TYPE).setValue(2);                                   // Layer Masks
                    sb.property(S_COLOR).setValue([color[0], color[1], color[2], 1]);
                    sb.property(S_CORE).setValue(core);
                    sb.property(S_SPREAD).setValue(spread);
                    sl.blendingMode = BlendingMode.ADD;
                    sl.inPoint = T(w0); sl.outPoint = T(out);
                    return sb;
                }
                var red = saberLayer("crest Saber (red)", CR.red, CR.core, CR.spread);
                keys(red.property(S_END), w0, hit, function (f) { return 100 * wr(f); });
                keys(red.property(S_GLOW), w0, out - 1, function (f) {
                    return f < hit ? CR.glow * 0.45 : CR.glow + (CR.glow_hit - CR.glow) * dec((f - hit) / (CR.decay || 8), 2.2);
                });
                keys(red.property(S_FLICK), hit - 1, hit + 6, function (f) { return f < hit + 6 ? 0 : CR.flicker; });
                var gold = saberLayer("crest Saber (gold)", CR.gold, CR.core * 0.7, CR.spread * 0.6);
                keys(gold.property(S_START), w0, hit, function (f) { return f < hit ? Math.max(0, 100 * wr(f) - (CR.comet || 30)) : 0; });
                keys(gold.property(S_END), w0, hit, function (f) { return f < hit ? Math.min(100, 100 * wr(f) + 1) : 100; });
                keys(gold.property(S_GLOW), w0, out - 1, function (f) { return f < hit ? CR.gold_glow * 2.2 : CR.gold_glow * (1 + 2 * dec((f - hit) / 6, 2)); });
                say("crest: " + fr[0].masks.length + " traced masks");
            })();
        }

        // ---- CG grade helpers: darken the top of a CG shot (lamp heads, lit mezzanine) with a feathered exposure mask
        var CGD = TL.cg_dim || [];
        for (i = 0; i < CGD.length; i++) {
            if (!L[CGD[i].shot]) continue;
            var dl = adj(M, "darken top " + CGD[i].shot, CGD[i].f0, CGD[i].f1);
            var dx = fx(dl, "ADBE Exposure2"); dx.property("ADBE Exposure2-0003").setValue(CGD[i].stops);
            var dm = dl.property("ADBE Mask Parade").addProperty("ADBE Mask Atom"), dsp = new Shape();
            dsp.vertices = [[-400, -600], [W + 400, -600], [W + 400, CGD[i].y1], [-400, CGD[i].y1]]; dsp.closed = true;
            dm.property("ADBE Mask Shape").setValue(dsp); dm.property("ADBE Mask Feather").setValue([CGD[i].feather, CGD[i].feather]);
        }

        // ---- CG grade: per-range saturation / exposure trims so the Blender shots sit in the same film as the footage
        var CGG = TL.cg_grade || [];
        for (i = 0; i < CGG.length; i++) {
            var gl = adj(M, "CG grade " + CGG[i].f0 + "-" + CGG[i].f1, CGG[i].f0, CGG[i].f1);
            if (CGG[i].sat) { var gv = fx(gl, "ADBE Vibrance"); gv.property(2).setValue(CGG[i].sat); }
            if (CGG[i].stops) { var gx = fx(gl, "ADBE Exposure2"); gx.property("ADBE Exposure2-0003").setValue(CGG[i].stops); }
        }

        // ---- cg3 hold: a slow continuous push-in, and the lamps breathe on the hi-hats (highlight-only glow + a touch of exposure)
        var HOLD = TL.cg3_hold;
        if (HOLD && L[HOLD.shot]) {
            var hl = L[HOLD.shot], hs = hl.property("ADBE Transform Group").property("ADBE Scale");
            keys(hs, HOLD.f0, HOLD.f1, function (f) { var u = (f - HOLD.f0) / (HOLD.f1 - HOLD.f0), v = 100 + HOLD.push * (u < 0.5 ? 2 * u * u : 1 - 2 * (1 - u) * (1 - u)) * 0.5 + HOLD.push * 0.5 * u; return [v, v]; });
            var br = adj(M, "cg3 lamps breathe", HOLD.f0, HOLD.f1 + 1);
            var bg3 = fx(br, "ADBE Glo2");
            bg3.property("ADBE Glo2-0002").setValue(bg3.property("ADBE Glo2-0002").value * HOLD.glow_threshold / 60);
            bg3.property("ADBE Glo2-0003").setValue(HOLD.glow_radius);
            var pulse = function (f) { var p = 0, k; for (k = 0; k < HOLD.hats.length; k++) p = Math.max(p, env(f - HOLD.hats[k], 4)); return p; };
            keys(bg3.property("ADBE Glo2-0004"), HOLD.f0, HOLD.f1, function (f) { return HOLD.glow_base + HOLD.glow_pulse * pulse(f); });
            var bx3 = fx(br, "ADBE Exposure2");                           // added after the glow is keyed (adding an effect invalidates bg3)
            keys(bx3.property("ADBE Exposure2-0003"), HOLD.f0, HOLD.f1, function (f) { return HOLD.stops * pulse(f); });
        }

        var TRS = TL.trans || [];
        if (!cfg.no_trans) for (i = 0; i < TRS.length; i++) {
            if (TRS[i].off) continue;
            if (TRS[i].shot && !L[TRS[i].shot]) { say("transition skipped (shot missing): " + TRS[i].type + " " + TRS[i].f); continue; }
            if (!TX[TRS[i].type]) throw new Error("unknown transition " + TRS[i].type);
            TX[TRS[i].type](TRS[i]);
        }

        // ================= finishing (as v8): hits, shake, look, grain
        var E = [], B = [], PX = [], PY = [], SC = [], WH = [];
        for (f = 0; f < NF; f++) { E.push(0); B.push(0); PX.push(0); PY.push(0); SC.push(100); WH.push(0); }
        var flashes = TL.flashes || [];
        for (i = 0; i < flashes.length; i++) {
            b = flashes[i];
            for (f = b.f; f < Math.min(NF, b.f + b.len); f++) { var a = env(f - b.f, b.len), a2 = Math.pow(a, LK.flash_decay); E[f] += b.stops * a2 * LK.flash_gain; B[f] = Math.max(B[f], a2 * Math.min(1, b.stops / 2.8)); WH[f] = Math.max(WH[f], Math.min(100, LK.flash_white * b.stops) * Math.pow(a2, 1.15)); }
        }
        var dims = TL.dims || [];
        for (i = 0; i < dims.length; i++) {
            b = dims[i];
            for (f = b.f; f < b.until; f++) { var u = Math.min(1, (f - b.f + 1) / b.len); E[f] += Math.log(1 + (b.to - 1) * Math.pow(u, 1.6)) / Math.LN2; }
        }
        var bws = TL.bw || [];
        for (i = 0; i < bws.length; i++) {
            var bwl = adj(M, "black and white", bws[i][0], bws[i][1]);
            fx(bwl, "ADBE Tint");
            var bc = fx(bwl, "ADBE Brightness & Contrast 2"); bc.property(1).setValue(LK.bw_brightness); bc.property(2).setValue(LK.bw_contrast);
            var bg2 = fx(bwl, "ADBE Glo2");
            bg2.property("ADBE Glo2-0002").setValue(bg2.property("ADBE Glo2-0002").value * LK.bw_glow_threshold / 60);
            bg2.property("ADBE Glo2-0003").setValue(LK.bw_glow_radius); bg2.property("ADBE Glo2-0004").setValue(LK.bw_glow);
        }
        var look = adj(M, "look");
        var cb = fx(look, "ADBE Color Balance 2");
        cb.property("ADBE Color Balance 2-0001").setValue(LK.sh[0]); cb.property("ADBE Color Balance 2-0002").setValue(LK.sh[1]); cb.property("ADBE Color Balance 2-0003").setValue(LK.sh[2]);
        cb.property("ADBE Color Balance 2-0004").setValue(LK.mid[0]); cb.property("ADBE Color Balance 2-0005").setValue(LK.mid[1]); cb.property("ADBE Color Balance 2-0006").setValue(LK.mid[2]);
        cb.property("ADBE Color Balance 2-0007").setValue(LK.hi[0]); cb.property("ADBE Color Balance 2-0008").setValue(LK.hi[1]); cb.property("ADBE Color Balance 2-0009").setValue(LK.hi[2]);
        cb.property("ADBE Color Balance 2-0010").setValue(1);
        var lv = fx(look, "ADBE Pro Levels2");
        lv.property("ADBE Pro Levels2-0004").setValue(LK.in_black); lv.property("ADBE Pro Levels2-0005").setValue(LK.in_white); lv.property("ADBE Pro Levels2-0006").setValue(LK.gamma);
        var lc = fx(look, "ADBE Brightness & Contrast 2"); lc.property(2).setValue(LK.contrast);
        var vb = fx(look, "ADBE Vibrance"); vb.property(1).setValue(LK.vibrance); vb.property(2).setValue(LK.saturation);
        if (LK.sharpen > 0) { var us = fx(look, "ADBE Unsharp Mask2"); us.property("ADBE Unsharp Mask2-0001").setValue(LK.sharpen); us.property("ADBE Unsharp Mask2-0002").setValue(LK.sharpen_radius); }
        if (LK.vignette > 0) { var vg = fx(look, "CC Vignette"); vg.property(1).setValue(LK.vignette); vg.property(2).setValue(LK.vignette_angle); }
        if (cfg.look_off) look.enabled = false;

        var hits = adj(M, "hits (flash / dim / bloom)");
        var hx = fx(hits, "ADBE Exposure2"); setArr(hx.property("ADBE Exposure2-0003"), E, 0);
        var hg = fx(hits, "ADBE Glo2");
        hg.property("ADBE Glo2-0002").setValue(hg.property("ADBE Glo2-0002").value * LK.flash_glow_threshold / 60);
        hg.property("ADBE Glo2-0003").setValue(LK.flash_glow_radius);
        for (f = 0; f < NF; f++) B[f] = B[f] * LK.flash_glow;
        setArr(hg.property("ADBE Glo2-0004"), B, 0);
        var fw = M.layers.addSolid([1, 1, 1], "flash (white)", W, H, 1, NF / FPS);
        setArr(fw.property("ADBE Transform Group").property("ADBE Opacity"), WH, 0);

        // impact shake: a push-in that snaps back with a decaying jolt, motion-blurred by the Transform effect
        var JX = [1, -0.8, 0.55, -0.45, 0.3, -0.22, 0.15, -0.1, 0.06, -0.03, 0, 0], JY = [-0.7, 0.9, -0.5, 0.35, -0.3, 0.2, -0.12, 0.08, -0.05, 0.02, 0, 0];
        var shakes = TL.shakes || [];
        for (i = 0; i < shakes.length; i++) {
            b = shakes[i];
            for (f = b.f; f < Math.min(NF, b.f + b.len); f++) {
                var jj = f - b.f, z = b.zoom * Math.pow(1 - jj / b.len, 1.5), sgn = (i % 2 ? -1 : 1);
                SC[f] = 100 * (1 + z);
                PX[f] = sgn * JX[Math.min(jj, 11)] * z * (W / 2) * 0.8;
                PY[f] = JY[Math.min(jj, 11)] * z * (H / 2) * 0.45;
            }
        }
        var shake = adj(M, "impact shake");
        var sg = transform(shake, TL.shake_shutter || 180);
        (function () {
            var times = [], vals = [], sv = [];
            for (f = 0; f < NF; f++) {
                var act = SC[f] !== 100 || (f > 0 && SC[f - 1] !== 100) || (f + 1 < NF && SC[f + 1] !== 100);
                if (f === 0 || act) { times.push(T(f)); vals.push([W / 2 + PX[f], H / 2 + PY[f]]); sv.push(SC[f]); }
            }
            sg.property(TR_POS).setValuesAtTimes(times, vals);
            sg.property(TR_SCALE).setValuesAtTimes(times, sv);
        })();

        // fade to black with the music
        if (TL.fade_out) {
            var fo = M.layers.addSolid([0, 0, 0], "fade out", W, H, 1, NF / FPS);
            var FO = []; for (f = 0; f < NF; f++) FO.push(f < NF - 1 - TL.fade_out ? 0 : 100 * (1 - (NF - 1 - f) / TL.fade_out));
            setArr(fo.property("ADBE Transform Group").property("ADBE Opacity"), FO, 0);
        }
        var grain = adj(M, "grain");
        var gn = fx(grain, "ADBE Noise"); gn.property(1).setValue(LK.grain); gn.property(2).setValue(0); gn.property(3).setValue(1);
        if (cfg.look_off) grain.enabled = false;

        // ================= render
        var rq = proj.renderQueue, item, om, outDir = new Folder(abs(cfg.out_dir));
        if (!outDir.exists) outDir.create();
        function queue(comp, f0, n, template, file) {
            item = rq.items.add(comp); item.timeSpanStart = T(f0); item.timeSpanDuration = n / FPS;
            om = item.outputModule(1); om.applyTemplate(template); om.file = new File(file);
        }
        if (cfg.mode === "project") {
        } else if (cfg.mode === "bake") {
            // nothing queued: aer.py renders each S_<shot> comp of the saved project with its own aerender process
            var names = []; for (i = 0; i < toBake.length; i++) names.push(toBake[i][0]);
            say("BAKE " + names.join(" "));
        } else if (cfg.mode === "stills") {
            for (i = 0; i < cfg.frames.length; i++) queue(M, cfg.frames[i], 1, "TIFF Sequence with Alpha", abs(cfg.out_dir) + "/" + cfg.tag + i + "_[#####].tif");
        } else if (cfg.mode === "ranges") {
            for (i = 0; i < cfg.ranges.length; i++) queue(M, cfg.ranges[i][0], cfg.ranges[i][1] - cfg.ranges[i][0], "TIFF Sequence with Alpha", abs(cfg.out_dir) + "/" + cfg.tag + i + "_[#####].tif");
        } else {
            var fr0 = cfg.final_range ? cfg.final_range[0] : 0, fr1 = cfg.final_range ? cfg.final_range[1] : NF;
            queue(M, fr0, fr1 - fr0, cfg.final_template, abs(cfg.final_file));
        }
        proj.save(new File(abs(cfg.project)));
        if (cfg.mode !== "project" && cfg.mode !== "bake") {
            var t0 = new Date().getTime();
            rq.render();
            say("render " + Math.round((new Date().getTime() - t0) / 1000) + " s, last item status " + item.status + " (done = " + RQItemStatus.DONE + ")");
            proj.save(new File(abs(cfg.project)));
        } else say("project saved (no render here)");
        say("OK");
    } catch (err) {
        say("ERROR line " + err.line + ": " + err.toString());
    }
    writeLog();
    try { app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES); } catch (e2) {}
    app.quit();
})();
