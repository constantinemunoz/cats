// saber_shot.jsx  -  builds and renders the Saber shot of the JRCATS hype edit in After Effects.
// Run:  AfterFX.com -noui -r saber_shot.jsx      (settings are read from saber_shot.cfg.json next to this file)
//
// Comp (1080x1920, 30 fps), bottom to top:
//   rink        the graded footage, turned down: the rink goes to night
//   light       the same footage again through the player's outline, feathered very wide: a soft pool of light on him
//               (no cut-out: there is no edge anywhere, the outline only says where the light falls)
//   Saber       the outline itself. Video Copilot Saber on a solid, core = the layer's mask, when the plug-in is installed;
//               otherwise a stand-in made of native shape strokes and blurs with the same path and timing.
// Timing: the line grows from the helmet down both sides while the bass is out (frames 0-13), ignites when it returns (14).
(function () {
    var here = (new File($.fileName)).parent.fsName.replace(/\\/g, "/") + "/";
    var log = [];
    function say(s) { log.push(String(s)); }
    function readText(p) { var f = new File(p); f.encoding = "UTF-8"; f.open("r"); var s = f.read(); f.close(); return s; }
    function writeLog() { var f = new File(here + "saber_shot.log"); f.encoding = "UTF-8"; f.open("w"); f.write(log.join("\n")); f.close(); }
    try {
        var cfg = eval("(" + readText(here + "saber_shot.cfg.json") + ")");
        // paths in the cfg may be relative to this folder (the repo's ae/ folder)
        var abs = function (p) { return (/^([A-Za-z]:|\/)/.test(p)) ? p : here + p; };
        cfg.path = abs(cfg.path); cfg.frames = abs(cfg.frames); cfg.out = abs(cfg.out); cfg.project = abs(cfg.project);
        var data = eval("(" + readText(cfg.path) + ")");
        var W = data.w, H = data.h, NF = data.frames.length, FPS = 30, GAP = cfg.ignite;
        var T = function (k) { return k / FPS; };
        say("After Effects " + app.version + ", frames " + NF);

        app.newProject();
        var proj = app.project;
        proj.bitsPerChannel = 16;
        var io = new ImportOptions(new File(cfg.frames));
        io.sequence = true; io.forceAlphabetical = true;
        var foot = proj.importFile(io);
        foot.mainSource.conformFrameRate = FPS;
        var comp = proj.items.addComp("JRCATS_saber_shot", W, H, 1, NF / FPS, FPS);
        comp.bgColor = [0, 0, 0];

        // ---- the outline as a bezier through the points (Catmull-Rom tangents)
        function shapeAt(k, closed) {
            var p = data.frames[k], n = p.length, v = [], it = [], ot = [], i;
            for (i = 0; i < n; i++) {
                var a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, n - 1)];
                var tx = (b[0] - a[0]) / 6, ty = (b[1] - a[1]) / 6;
                v.push([p[i][0], p[i][1]]); it.push([-tx, -ty]); ot.push([tx, ty]);
            }
            if (closed) {       // close it far below the picture
                v.push([p[n - 1][0], H + 400]); it.push([0, 0]); ot.push([0, 0]);
                v.push([p[0][0], H + 400]); it.push([0, 0]); ot.push([0, 0]);
            }
            var s = new Shape();
            s.vertices = v; s.inTangents = it; s.outTangents = ot; s.closed = closed;
            return s;
        }
        function keyPath(prop, closed) {
            var times = [], vals = [], k;
            for (k = 0; k < NF; k++) { times.push(T(k)); vals.push(shapeAt(k, closed)); }
            prop.setValuesAtTimes(times, vals);
        }
        function keys(prop, pairs) {            // [[frame, value], ...]
            for (var i = 0; i < pairs.length; i++) prop.setValueAtTime(T(pairs[i][0]), pairs[i][1]);
        }
        // a flicker that is the same every time (no random numbers): frames after the ignition
        var FL = [1.00, 0.72, 0.95, 0.80, 1.00, 0.86, 0.97, 0.78, 0.94, 0.88, 1.00, 0.83, 0.96, 0.90];
        function flick(k) { return k < GAP ? 1 : FL[(k - GAP) % FL.length]; }
        function pulse(k) { return k < GAP ? 0 : Math.pow(Math.max(0, 1 - (k - GAP) / 6), 2); }   // 1 on the ignition, gone 6 frames later

        // ---- rink
        var rink = comp.layers.add(foot); rink.name = "rink (night)";
        var o = rink.property("ADBE Transform Group").property("ADBE Opacity"), k;
        for (k = 0; k < NF; k++) o.setValueAtTime(T(k), cfg.rink + cfg.rink_pulse * pulse(k));

        // ---- pool of light
        var light = comp.layers.add(foot); light.name = "light on the player";
        var mk = light.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
        keyPath(mk.property("ADBE Mask Shape"), true);
        mk.property("ADBE Mask Feather").setValue([cfg.feather, cfg.feather]);
        mk.property("ADBE Mask Offset").setValue(cfg.expand);
        o = light.property("ADBE Transform Group").property("ADBE Opacity");
        for (k = 0; k < NF; k++) {
            var grow = Math.min(1, (k + 1) / GAP);
            o.setValueAtTime(T(k), Math.min(100, cfg.light * (0.25 + 0.75 * grow) * (k < GAP ? 1 : 0.92 + 0.08 * flick(k)) + cfg.light_pulse * pulse(k)));
        }

        // ---- the outline
        var haveSaber = false, probe = comp.layers.addSolid([0, 0, 0], "Saber", W, H, 1, NF / FPS);
        try { haveSaber = probe.property("ADBE Effect Parade").canAddProperty("VIDEOCOPILOT LightSaber"); } catch (e) { say("canAddProperty: " + e); }
        if (cfg.force_standin) haveSaber = false;
        say("Saber plug-in: " + (haveSaber ? "found" : "NOT installed in this After Effects"));
        var mode = haveSaber ? "saber" : "standin";
        var half = 50;            // the line starts at the top of the outline (the helmet) and runs down both sides
        if (haveSaber) {
            var sm = probe.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
            keyPath(sm.property("ADBE Mask Shape"), false);
            sm.property("ADBE Mask Mode").setValue(MaskMode.NONE);
            var sab = probe.property("ADBE Effect Parade").addProperty("VIDEOCOPILOT LightSaber");
            (function dump(g, ind) {
                for (var i = 1; i <= g.numProperties; i++) {
                    var p = g.property(i);
                    say(ind + i + " " + p.name + " | " + p.matchName);
                    if (p.propertyType !== PropertyType.PROPERTY) dump(p, ind + "  ");
                }
            })(sab, "  ");
            var find = function (g, name) {
                for (var i = 1; i <= g.numProperties; i++) {
                    var p = g.property(i);
                    if (p.name === name) return p;
                    if (p.propertyType !== PropertyType.PROPERTY) { var r = find(p, name); if (r) return r; }
                }
                return null;
            };
            var setS = function (name, v) { try { var p = find(sab, name); if (!p) { say("no parameter " + name); return null; } if (v !== undefined) p.setValue(v); return p; } catch (e) { say(name + ": " + e); return null; } };
            setS("Core Type", cfg.saber_core_type);          // 2 = Layer Masks
            setS("Glow Color", cfg.color);
            setS("Core Size", cfg.saber_core);
            setS("Glow Spread", cfg.saber_spread);
            setS("Glow Bias", cfg.saber_bias);
            var gi = setS("Glow Intensity"), so = setS("Start Offset"), eo = setS("End Offset");
            for (k = 0; k < NF; k++) {
                var u = Math.min(1, (k + 1) / GAP); u = 1 - Math.pow(1 - u, 1.6);
                if (so) so.setValueAtTime(T(k), cfg.saber_offsets_from_ends ? half * (1 - u) : half * (1 - u));
                if (eo) eo.setValueAtTime(T(k), cfg.saber_end_is_position ? 100 - half * (1 - u) : half * (1 - u));
                if (gi) gi.setValueAtTime(T(k), cfg.saber_glow * (k < GAP ? 0.75 : flick(k)) * (1 + cfg.saber_pulse * pulse(k)));
            }
            probe.blendingMode = BlendingMode.ADD;
        } else {
            probe.remove();
            // stand-in: four strokes of the same path, from a hot core out to a wide haze, added on top of each other
            var specs = [   // name, width, blur, colour, opacity
                ["outline haze", cfg.s_haze_w, cfg.s_haze_b, cfg.color, cfg.s_haze_o],
                ["outline glow", cfg.s_glow_w, cfg.s_glow_b, cfg.color, cfg.s_glow_o],
                ["outline inner glow", cfg.s_in_w, cfg.s_in_b, cfg.color2, cfg.s_in_o],
                ["outline core", cfg.s_core_w, cfg.s_core_b, [1, 1, 1], 100]];
            for (var q = 0; q < specs.length; q++) {
                var sp = specs[q], sl = comp.layers.addShape(); sl.name = sp[0] + " (Saber stand-in)";
                sl.property("ADBE Transform Group").property("ADBE Position").setValue([0, 0]);
                var root = sl.property("ADBE Root Vectors Group");
                var vecs = root.addProperty("ADBE Vector Group").property("ADBE Vectors Group");
                vecs.addProperty("ADBE Vector Shape - Group");
                vecs.addProperty("ADBE Vector Filter - Trim");
                vecs.addProperty("ADBE Vector Graphic - Stroke");
                vecs = sl.property("ADBE Root Vectors Group").property(1).property("ADBE Vectors Group");
                keyPath(vecs.property(1).property("ADBE Vector Shape"), false);
                var st = vecs.property(3);
                st.property("ADBE Vector Stroke Color").setValue([sp[3][0], sp[3][1], sp[3][2], 1]);
                st.property("ADBE Vector Stroke Width").setValue(sp[1]);
                st.property("ADBE Vector Stroke Line Cap").setValue(2);
                st.property("ADBE Vector Stroke Line Join").setValue(2);
                var tr = vecs.property(2), ts = tr.property("ADBE Vector Trim Start"), te = tr.property("ADBE Vector Trim End");
                var op = sl.property("ADBE Transform Group").property("ADBE Opacity");
                for (k = 0; k < NF; k++) {
                    var u2 = Math.min(1, (k + 1) / GAP); u2 = 1 - Math.pow(1 - u2, 1.6);
                    ts.setValueAtTime(T(k), half * (1 - u2));
                    te.setValueAtTime(T(k), 100 - half * (1 - u2));
                    op.setValueAtTime(T(k), Math.min(100, sp[4] * (k < GAP ? 0.8 : flick(k)) * (1 + (q < 3 ? cfg.s_pulse : 0) * pulse(k))));
                }
                if (sp[2] > 0) {
                    var bl = sl.property("ADBE Effect Parade").addProperty("ADBE Gaussian Blur 2");
                    bl.property(1).setValue(sp[2]);
                }
                sl.blendingMode = BlendingMode.ADD;
            }
        }

        // ---- render
        var item = proj.renderQueue.items.add(comp), om = item.outputModule(1), tpl = om.templates, want = null, i;
        say("output templates: " + tpl.join(", "));
        var prefer = ["TIFF Sequence with Alpha", "Lossless"];
        for (i = 0; i < prefer.length && !want; i++) for (var j = 0; j < tpl.length; j++) if (tpl[j] === prefer[i]) { want = prefer[i]; break; }
        om.applyTemplate(want);
        var outDir = new Folder(cfg.out); if (!outDir.exists) outDir.create();
        om.file = new File(cfg.out + (want === "Lossless" ? "/saber.avi" : "/saber_[####].tif"));
        say("template " + want + " -> " + om.file.fsName);
        proj.save(new File(cfg.project));
        proj.renderQueue.render();
        say("render status " + item.status + " (done = " + RQItemStatus.DONE + ")");
        proj.save(new File(cfg.project));
        say("mode " + mode);
        say("OK");
    } catch (err) {
        say("ERROR line " + err.line + ": " + err.toString());
    }
    writeLog();
    try { app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES); } catch (e2) {}
    app.quit();
})();
