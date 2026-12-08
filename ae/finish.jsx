// finish.jsx - builds the whole finishing project of the JRCATS hype edit in After Effects and renders it.
// Run:  AfterFX.com -noui -r finish.jsx        (settings: finish.cfg.json next to this file; relative paths are relative to it)
//       "mode": "final" renders the whole picture, "stills" single frames, "range" a frame range, "project" only saves the .aep
//
// Input: the conform (picture-only ProRes of the cut, made by render7.py conform), the events file (make_edl_v8.py)
//        the Premiere Pro Object Mask matte of the hero player
//        (hero_matte_4444.mov) and its outline per frame (matte_path.py).
// Comps:
//   SABER_HERO  the bass-gap shot: the rink goes to night, a line of light traces the player (Video Copilot Saber on the
//               animated outline), and when the bass comes back it erupts into fire energy.
//   TITLE       "CORAL SPRINGS / JR CATS", Saber on the text outlines, over the last shot.
//   MASTER      conform + hero + black-and-white breath + hits (exposure flashes, dims, bloom) + impact shake (motion-blurred)
//               + the look (split tone, contrast, vignette) + fade + title + grain.
(function () {
    var here = (new File($.fileName)).parent.fsName.split(String.fromCharCode(92)).join("/") + "/";
    var log = [];
    function say(s) { log.push(String(s)); }
    function readText(p) { var f = new File(p); f.encoding = "UTF-8"; f.open("r"); var s = f.read(); f.close(); return s; }
    function writeLog() { var f = new File(here + "finish.log"); f.encoding = "UTF-8"; f.open("w"); f.write(log.join("\n")); f.close(); }
    function abs(p) { return (p.charAt(1) === ":" || p.charAt(0) === "/") ? p : here + p; }
    try {
        var cfg = eval("(" + readText(here + "finish.cfg.json") + ")");
        var ev = eval("(" + readText(abs(cfg.events)) + ")");
        var path = eval("(" + readText(abs(cfg.path)) + ")");
        var W = 1080, H = 1920, FPS = 30, NF = ev.total, LK = cfg.look, SB = cfg.saber, TI = cfg.title;
        var T = function (f) { return f / FPS; };
        say("After Effects " + app.version);

        app.newProject();
        var proj = app.project;
        proj.bitsPerChannel = 16;
        var foot = proj.importFile(new ImportOptions(new File(abs(cfg.conform))));
        say("conform: " + foot.width + "x" + foot.height + " " + foot.frameRate + " fps, " + Math.round(foot.duration * foot.frameRate) + " frames");

        // ---------- helpers
        function fx(layer, match) { return layer.property("ADBE Effect Parade").addProperty(match); }
        function adj(comp, name) { var a = comp.layers.addSolid([1, 1, 1], name, W, H, 1, comp.duration); a.adjustmentLayer = true; return a; }
        function perFrame(prop, f0, f1, fn, off) {       // one key per frame f0..f1-1, at comp frame f - off
            var times = [], vals = [], f;
            for (f = f0; f < f1; f++) { times.push(T(f - (off || 0))); vals.push(fn(f)); }
            prop.setValuesAtTimes(times, vals);
        }
        function sparse(arr, zero) {                      // frames where a per-frame array changes -> [times, values]
            var times = [], vals = [], f, same = function (a, b) { return Math.abs(a - b) < 1e-6; };
            for (f = 0; f < arr.length; f++) {
                var p = f > 0 ? arr[f - 1] : zero, n = f + 1 < arr.length ? arr[f + 1] : arr[f];
                if (f === 0 || !same(arr[f], p) || !same(arr[f], n)) { times.push(T(f)); vals.push(arr[f]); }
            }
            return [times, vals];
        }
        function setArr(prop, arr, zero) { var s = sparse(arr, zero); prop.setValuesAtTimes(s[0], s[1]); }
        function env(j, n) { return j < 0 || j >= n ? 0 : Math.pow(1 - j / n, 2.2); }
        var FL = [1.00, 0.74, 0.95, 0.82, 1.00, 0.87, 0.97, 0.80, 0.94, 0.89, 1.00, 0.84, 0.96, 0.90];
        function saberOn(layer, preset, coreType) {
            var s = fx(layer, "VIDEOCOPILOT LightSaber");
            s.property("VIDEOCOPILOT LightSaber-0114").setValue(preset);
            s.property("VIDEOCOPILOT LightSaber-0109").setValue(coreType);
            return s;
        }
        var S_GLOWI = "VIDEOCOPILOT LightSaber-0004", S_COLOR = "VIDEOCOPILOT LightSaber-0003", S_START = "VIDEOCOPILOT LightSaber-0111",
            S_END = "VIDEOCOPILOT LightSaber-0008", S_CORE = "VIDEOCOPILOT LightSaber-0005", S_TEXT = "VIDEOCOPILOT LightSaber-0132";

        // ================= SABER_HERO
        // The player's shape is Premiere Pro's Object Mask (tracked, exported with alpha): it is the matte that puts him in
        // front of the fire, and its edge is the path the Saber follows.
        var h0 = ev.saber[0], h1 = ev.saber[1], HN = h1 - h0, G = SB.ignite;
        var matteFoot = proj.importFile(new ImportOptions(new File(abs(cfg.matte))));
        var hero = proj.items.addComp("SABER_HERO", W, H, 1, HN / FPS, FPS);
        hero.bgColor = [0, 0, 0];
        function shapeAt(k, closed) {
            var p = path.frames[Math.min(k, path.frames.length - 1)], n = p.length, v = [], it = [], ot = [], i;
            for (i = 0; i < n; i++) {
                var a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, n - 1)];
                var tx = (b[0] - a[0]) / 6, ty = (b[1] - a[1]) / 6;
                v.push([p[i][0], p[i][1]]); it.push([-tx, -ty]); ot.push([tx, ty]);
            }
            if (closed) { v.push([p[n - 1][0], H + 400]); it.push([0, 0]); ot.push([0, 0]); v.push([p[0][0], H + 400]); it.push([0, 0]); ot.push([0, 0]); }
            var s = new Shape(); s.vertices = v; s.inTangents = it; s.outTangents = ot; s.closed = closed; return s;
        }
        function keyPath(prop, closed) { var times = [], vals = [], k; for (k = 0; k < HN; k++) { times.push(T(k)); vals.push(shapeAt(k, closed)); } prop.setValuesAtTimes(times, vals); }
        function flick(k) { return k < G ? 1 : FL[(k - G) % FL.length]; }
        function pulse(k, n) { return k < G ? 0 : Math.pow(Math.max(0, 1 - (k - G) / (n || 6)), 2); }
        var pre = function (k) { return Math.min(1, k / (G - 1)); };

        // the rink at night
        var rink = hero.layers.add(foot); rink.name = "rink (night)"; rink.startTime = -T(h0);
        var rex = fx(rink, "ADBE Exposure2");
        perFrame(rex.property("ADBE Exposure2-0003"), 0, HN, function (k) {
            return k < G ? SB.rink_dark + (SB.rink_pre - SB.rink_dark) * pre(k) : SB.rink_lit + SB.rink_pulse * pulse(k, 7) + 0.12 * (flick(k) - 0.9);
        });
        var rt = fx(rink, "ADBE Tint");
        rt.property("ADBE Tint-0001").setValue([SB.night_black[0], SB.night_black[1], SB.night_black[2], 1]);
        rt.property("ADBE Tint-0002").setValue([SB.night_white[0], SB.night_white[1], SB.night_white[2], 1]);
        rt.property("ADBE Tint-0003").setValue(SB.night_amount);

        // the fire's light on the ice around him
        var spill = hero.layers.addSolid([SB.color[0], SB.color[1], SB.color[2]], "fire light on the ice", W, H, 1, HN / FPS);
        var spm = spill.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
        keyPath(spm.property("ADBE Mask Shape"), true);
        spm.property("ADBE Mask Feather").setValue([SB.spill_feather, SB.spill_feather]);
        spm.property("ADBE Mask Offset").setValue(SB.spill_expand);
        spill.blendingMode = BlendingMode.ADD;
        perFrame(spill.property("ADBE Transform Group").property("ADBE Opacity"), 0, HN, function (k) { return k < G ? SB.spill_pre * pre(k) : SB.spill * flick(k) * (1 + 1.5 * pulse(k, 6)); });

        function saberLayer(name, preset) {
            var sol = hero.layers.addSolid([0, 0, 0], name, W, H, 1, HN / FPS);
            var sm = sol.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
            keyPath(sm.property("ADBE Mask Shape"), false); sm.maskMode = MaskMode.NONE;
            var s = saberOn(sol, preset, 2);
            sol.blendingMode = BlendingMode.ADD;
            return [sol, s];
        }
        // the tracer: a thin line of light that runs from the helmet down both sides while the bass is out
        var tr = saberLayer("Saber - tracer", SB.tracer_preset), trS = tr[1], trBase = trS.property(S_GLOWI).value;
        trS.property(S_COLOR).setValue([SB.color[0], SB.color[1], SB.color[2], 1]);
        var grow = function (k) { var u = Math.min(1, (k + 1) / G); return 1 - Math.pow(1 - u, 1.7); };
        perFrame(trS.property(S_START), 0, HN, function (k) { return 50 * (1 - grow(k)); });
        perFrame(trS.property(S_END), 0, HN, function (k) { return 100 - 50 * (1 - grow(k)); });
        perFrame(trS.property(S_GLOWI), 0, HN, function (k) { return trBase * SB.tracer_glow * (0.55 + 0.45 * pre(k)); });
        tr[0].outPoint = T(G + 1);
        // the fire that stays
        var fr = saberLayer("Saber - fire", SB.fire_preset), frS = fr[1], frBase = frS.property(S_GLOWI).value;
        frS.property(S_COLOR).setValue([SB.color[0], SB.color[1], SB.color[2], 1]);
        perFrame(frS.property(S_GLOWI), 0, HN, function (k) { return frBase * SB.fire_glow * flick(k) * (1 + SB.fire_pulse * pulse(k, 6)); });
        fr[0].inPoint = T(G);
        // the eruption: big flames for a few frames when it lights
        var er = saberLayer("Saber - eruption", SB.erupt_preset), erS = er[1], erBase = erS.property(S_GLOWI).value;
        erS.property(S_COLOR).setValue([SB.color[0], SB.color[1], SB.color[2], 1]);
        perFrame(er[0].property("ADBE Transform Group").property("ADBE Opacity"), 0, HN, function (k) { return k < G ? 0 : 100 * Math.max(0, 1 - (k - G) / SB.erupt_len); });
        perFrame(erS.property(S_GLOWI), 0, HN, function (k) { return erBase * SB.erupt_glow * (1 + pulse(k, 4)); });
        er[0].inPoint = T(G); er[0].outPoint = T(Math.min(HN, G + SB.erupt_len + 1));
        // anamorphic streak off the fire
        var st = fr[0].duplicate(); st.name = "Saber - streak"; st.moveToBeginning();
        var db = fx(st, "ADBE Motion Blur"); db.property("ADBE Motion Blur-0001").setValue(90); db.property("ADBE Motion Blur-0002").setValue(SB.streak_len);
        perFrame(st.property("ADBE Transform Group").property("ADBE Opacity"), 0, HN, function (k) { return k < G ? 0 : SB.streak_opacity * (1 + 1.2 * pulse(k, 5)); });
        st.blendingMode = BlendingMode.ADD;

        // the player, in front of all of it
        var player = hero.layers.add(foot); player.name = "player"; player.startTime = -T(h0);
        var mt = hero.layers.add(matteFoot); mt.name = "Premiere Object Mask (matte)";
        if (SB.matte_choke > 0) { var ck = fx(mt, "ADBE Simple Choker"); ck.property(2).setValue(SB.matte_choke); }
        player.setTrackMatte(mt, TrackMatteType.ALPHA);
        var pex = fx(player, "ADBE Exposure2");
        perFrame(pex.property("ADBE Exposure2-0003"), 0, HN, function (k) {
            return k < G ? SB.player_pre0 + (SB.player_pre1 - SB.player_pre0) * pre(k) : SB.player_lit + SB.player_pulse * pulse(k, 5) + 0.06 * (flick(k) - 0.9);
        });
        var lcb = fx(player, "ADBE Color Balance 2");        // the fire warms him once it is lit
        var warm = function (k) { return k < G ? 0 : 1; };
        perFrame(lcb.property("ADBE Color Balance 2-0004"), 0, HN, function (k) { return SB.warm * warm(k); });
        perFrame(lcb.property("ADBE Color Balance 2-0006"), 0, HN, function (k) { return -SB.warm * warm(k); });
        perFrame(lcb.property("ADBE Color Balance 2-0007"), 0, HN, function (k) { return 0.6 * SB.warm * warm(k); });
        perFrame(lcb.property("ADBE Color Balance 2-0009"), 0, HN, function (k) { return -0.8 * SB.warm * warm(k); });
        // the fire's glow wrapping onto his edges
        var wrap = fr[0].duplicate(); wrap.name = "fire light wrapping the player"; wrap.moveToBeginning();
        fx(wrap, "ADBE Gaussian Blur 2").property(1).setValue(SB.wrap_blur);
        wrap.setTrackMatte(mt, TrackMatteType.ALPHA);
        perFrame(wrap.property("ADBE Transform Group").property("ADBE Opacity"), 0, HN, function (k) { return k < G ? 0 : Math.min(100, SB.wrap * (1 + SB.wrap_pulse * pulse(k, 5))); });
        wrap.blendingMode = BlendingMode.ADD;
        // a few wisps cross in front of him
        var front = fr[0].duplicate(); front.name = "Saber - wisps in front"; front.moveToBeginning();
        perFrame(front.property("ADBE Transform Group").property("ADBE Opacity"), 0, HN, function (k) { return k < G ? 0 : SB.front * (1 + SB.front_pulse * pulse(k, 5)); });
        front.blendingMode = BlendingMode.ADD;

        // ================= TITLE
        // The fire only (on black, added over the picture). The letters themselves are laid on top of it in MASTER, so they stay crisp.
        var t0 = TI.start, TN = NF - t0, TG = TI.ignite;
        var title = proj.items.addComp("TITLE", W, H, 1, TN / FPS, FPS);
        title.bgColor = [0, 0, 0];
        function textLayer(comp, str, font, size, tracking, y, stroke) {
            var tl = comp.layers.addText(str), tp = tl.property("ADBE Text Properties").property("ADBE Text Document"), td = tp.value;
            td.font = font; td.fontSize = size; td.applyFill = true; td.fillColor = [1, 1, 1]; td.tracking = tracking;
            if (stroke) { td.applyStroke = true; td.strokeColor = stroke.color; td.strokeWidth = stroke.width; td.strokeOverFill = false; } else { td.applyStroke = false; }
            td.justification = ParagraphJustification.CENTER_JUSTIFY;
            tp.setValue(td);
            tl.property("ADBE Transform Group").property("ADBE Position").setValue([W / 2, y]);
            return tl;
        }
        var main = textLayer(title, TI.text, TI.font, TI.size, TI.tracking, TI.y, null); main.name = "JR CATS (shape the Saber reads)";
        say("title font: " + main.property("ADBE Text Properties").property("ADBE Text Document").value.font);
        var cover = title.layers.addSolid([0, 0, 0], "black (hides the reference letters)", W, H, 1, TN / FPS);
        var tgrow = function (k) { var u = Math.min(1, (k + 1) / TI.write); return 1 - Math.pow(1 - u, 1.6); };
        var tfl = function (k) { return k < TG ? 1 : FL[(k - TG) % FL.length]; };
        var tpulse = function (k) { return k < TG ? 0 : Math.pow(Math.max(0, 1 - (k - TG) / 6), 2); };
        var tsol = title.layers.addSolid([0, 0, 0], "Saber - title", W, H, 1, TN / FPS);
        var tS = saberOn(tsol, TI.preset, 3), tBase = tS.property(S_GLOWI).value;
        tS.property(S_TEXT).setValue(main.index);
        tS.property(S_COLOR).setValue([SB.color[0], SB.color[1], SB.color[2], 1]);
        perFrame(tS.property(S_START), 0, TN, function (k) { return 50 * (1 - tgrow(k)); });
        perFrame(tS.property(S_END), 0, TN, function (k) { return 100 - 50 * (1 - tgrow(k)); });
        perFrame(tS.property(S_GLOWI), 0, TN, function (k) { return tBase * TI.glow * (k < TG ? 0.8 : tfl(k)) * (1 + TI.pulse * tpulse(k)); });
        tsol.blendingMode = BlendingMode.ADD;
        var ter = title.layers.addSolid([0, 0, 0], "Saber - title eruption", W, H, 1, TN / FPS);
        var terS = saberOn(ter, TI.erupt_preset, 3);
        terS.property(S_TEXT).setValue(main.index);
        terS.property(S_COLOR).setValue([SB.color[0], SB.color[1], SB.color[2], 1]);
        perFrame(ter.property("ADBE Transform Group").property("ADBE Opacity"), 0, TN, function (k) { return k < TG ? 0 : TI.erupt_opacity * Math.max(0, 1 - (k - TG) / TI.erupt_len); });
        ter.blendingMode = BlendingMode.ADD; ter.inPoint = T(TG); ter.outPoint = T(Math.min(TN, TG + TI.erupt_len + 1));
        var tst = tsol.duplicate(); tst.name = "Saber - title streak"; tst.moveToBeginning();
        var tdb = fx(tst, "ADBE Motion Blur"); tdb.property("ADBE Motion Blur-0001").setValue(90); tdb.property("ADBE Motion Blur-0002").setValue(TI.streak_len);
        perFrame(tst.property("ADBE Transform Group").property("ADBE Opacity"), 0, TN, function (k) { return k < TG ? 0 : TI.streak_opacity * (1 + 1.5 * tpulse(k)); });

        // ================= MASTER
        var M = proj.items.addComp("MASTER", W, H, 1, NF / FPS, FPS);
        M.bgColor = [0, 0, 0];
        var base = M.layers.add(foot); base.name = "conform";
        var hl = M.layers.add(hero); hl.startTime = T(h0); hl.name = "SABER_HERO";

        // black and white breath (second bass gap)
        var i, f, b;
        for (i = 0; i < ev.bw.length; i++) {
            var bwl = adj(M, "black and white"); bwl.inPoint = T(ev.bw[i][0]); bwl.outPoint = T(ev.bw[i][1]);
            fx(bwl, "ADBE Tint");
            var bc = fx(bwl, "ADBE Brightness & Contrast 2"); bc.property(1).setValue(LK.bw_brightness); bc.property(2).setValue(LK.bw_contrast);
            var bg2 = fx(bwl, "ADBE Glo2");
            bg2.property("ADBE Glo2-0002").setValue(bg2.property("ADBE Glo2-0002").value * LK.bw_glow_threshold / 60);
            bg2.property("ADBE Glo2-0003").setValue(LK.bw_glow_radius); bg2.property("ADBE Glo2-0004").setValue(LK.bw_glow);
        }

        // the look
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

        // hits: exposure (stops) and bloom per frame
        var E = [], B = [], PX = [], PY = [], SC = [], WH = [];
        for (f = 0; f < NF; f++) { E.push(0); B.push(0); PX.push(0); PY.push(0); SC.push(100); WH.push(0); }
        var flashes = ev.flashes.concat(cfg.extra_flashes || []);
        for (i = 0; i < flashes.length; i++) {
            b = flashes[i];
            for (f = b.f; f < Math.min(NF, b.f + b.len); f++) { var a = env(f - b.f, b.len), a2 = b.f === 0 ? a : Math.pow(a, LK.flash_decay); E[f] += b.stops * a2 * LK.flash_gain; B[f] = Math.max(B[f], a2 * Math.min(1, b.stops / 2.8)); WH[f] = Math.max(WH[f], (b.f === 0 ? 100 : Math.min(100, LK.flash_white * b.stops)) * Math.pow(a2, 1.15)); }
        }
        for (i = 0; i < ev.dims.length; i++) {
            b = ev.dims[i];
            for (f = b.f; f < b.until; f++) { var u = Math.min(1, (f - b.f + 1) / b.len); E[f] += Math.log(1 + (b.to - 1) * Math.pow(u, 1.6)) / Math.LN2; }
        }
        if (TI.enabled) for (f = t0; f < NF; f++) E[f] += TI.dim_stops * Math.min(1, Math.max(0, (f - t0 - 2) / (TG - 2)));
        var hits = adj(M, "hits (flash / dim / bloom)");
        var hx = fx(hits, "ADBE Exposure2"); setArr(hx.property("ADBE Exposure2-0003"), E, 0);
        var hg = fx(hits, "ADBE Glo2");
        hg.property("ADBE Glo2-0002").setValue(hg.property("ADBE Glo2-0002").value * LK.flash_glow_threshold / 60);
        hg.property("ADBE Glo2-0003").setValue(LK.flash_glow_radius);
        for (f = 0; f < NF; f++) B[f] = B[f] * LK.flash_glow;
        setArr(hg.property("ADBE Glo2-0004"), B, 0);
        var fw = M.layers.addSolid([1, 1, 1], "flash (white)", W, H, 1, NF / FPS);
        setArr(fw.property("ADBE Transform Group").property("ADBE Opacity"), WH, 0);

        // impact shake: a push-in that snaps back, with a decaying jolt, motion-blurred by the Transform effect
        var JX = [1, -0.8, 0.55, -0.45, 0.3, -0.22, 0.15, -0.1, 0.06, -0.03, 0, 0], JY = [-0.7, 0.9, -0.5, 0.35, -0.3, 0.2, -0.12, 0.08, -0.05, 0.02, 0, 0];
        for (i = 0; i < cfg.shakes.length; i++) {
            b = cfg.shakes[i];
            for (f = b.f; f < Math.min(NF, b.f + b.len); f++) {
                var j = f - b.f, z = b.zoom * Math.pow(1 - j / b.len, 1.5), sgn = (i % 2 ? -1 : 1);
                SC[f] = 100 * (1 + z);
                PX[f] = sgn * JX[Math.min(j, 11)] * z * (W / 2) * 0.8;
                PY[f] = JY[Math.min(j, 11)] * z * (H / 2) * 0.45;
            }
        }
        var shake = adj(M, "impact shake");
        var sg = fx(shake, "ADBE Geometry2");
        var pos = [], k2;
        for (f = 0; f < NF; f++) pos.push([W / 2 + PX[f], H / 2 + PY[f]]);
        (function () {
            var times = [], vals = [], sv = [];
            for (f = 0; f < NF; f++) {
                var act = SC[f] !== 100 || (f > 0 && SC[f - 1] !== 100) || (f + 1 < NF && SC[f + 1] !== 100);
                if (f === 0 || act) { times.push(T(f)); vals.push(pos[f]); sv.push(SC[f]); }
            }
            sg.property("ADBE Geometry2-0002").setValuesAtTimes(times, vals);
            sg.property("ADBE Geometry2-0003").setValuesAtTimes(times, sv);
        })();
        sg.property("ADBE Geometry2-0009").setValue(0); sg.property("ADBE Geometry2-0010").setValue(cfg.shake_shutter);


        // fade to black under the title
        var fo = M.layers.addSolid([0, 0, 0], "fade out", W, H, 1, NF / FPS);
        var FO = []; for (f = 0; f < NF; f++) FO.push(f < NF - 1 - ev.fade_out ? 0 : 100 * (1 - (NF - 1 - f) / ev.fade_out));
        setArr(fo.property("ADBE Transform Group").property("ADBE Opacity"), FO, 0);

        if (TI.enabled) {
            var tlr = M.layers.add(title); tlr.startTime = T(t0); tlr.blendingMode = BlendingMode.ADD; tlr.name = "TITLE (fire)";
            var TO = [], TF = [], TS = []; 
            for (f = 0; f < NF; f++) {
                var k3 = f - t0, endFade = f < NF - TI.fade ? 1 : (NF - 1 - f) / TI.fade;
                TO.push(100 * endFade);
                TF.push(k3 < TG - 1 ? 0 : (k3 < TG ? 55 : 100) * endFade);
                TS.push(k3 < TG ? 0 : Math.min(TI.sub_opacity, TI.sub_opacity * (k3 - TG + 1) / 5) * endFade);
            }
            setArr(tlr.property("ADBE Transform Group").property("ADBE Opacity"), TO, 100);
            var tfill = textLayer(M, TI.text, TI.font, TI.size, TI.tracking, TI.y, {color: TI.stroke_color, width: TI.stroke_width}); tfill.name = "JR CATS";
            tfill.inPoint = T(t0);
            setArr(tfill.property("ADBE Transform Group").property("ADBE Opacity"), TF, 0);
            var sub = textLayer(M, TI.sub, TI.sub_font, TI.sub_size, TI.sub_tracking, TI.sub_y, null); sub.name = "CORAL SPRINGS";
            sub.inPoint = T(t0);
            setArr(sub.property("ADBE Transform Group").property("ADBE Opacity"), TS, 0);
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
            // build and save the project only (nothing rendered)
        } else if (cfg.mode === "stills") {
            for (i = 0; i < cfg.frames.length; i++) queue(M, cfg.frames[i], 1, "TIFF Sequence with Alpha", abs(cfg.out_dir) + "/" + cfg.tag + i + "_[#####].tif");
        } else if (cfg.mode === "range") {
            queue(M, cfg.range[0], cfg.range[1] - cfg.range[0], "TIFF Sequence with Alpha", abs(cfg.out_dir) + "/" + cfg.tag + "_[#####].tif");
        } else {
            var fr0 = cfg.final_range ? cfg.final_range[0] : 0, fr1 = cfg.final_range ? cfg.final_range[1] : NF;
            queue(M, fr0, fr1 - fr0, cfg.final_template, abs(cfg.final_file));
        }
        proj.save(new File(abs(cfg.project)));
        if (cfg.mode !== "project") {
            rq.render();
            say("render status of last item " + item.status + " (done = " + RQItemStatus.DONE + ")");
            proj.save(new File(abs(cfg.project)));
        } else say("project saved (mode project: no render)");
        say("OK");
    } catch (err) {
        say("ERROR line " + err.line + ": " + err.toString());
    }
    writeLog();
    try { app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES); } catch (e2) {}
    app.quit();
})();
