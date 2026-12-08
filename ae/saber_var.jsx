// Saber look exploration: one frame of the hero plate, one comp per preset, rendered as stills.
(function () {
    var here = (new File($.fileName)).parent.fsName.split(String.fromCharCode(92)).join("/") + "/";
    var log = []; var f0 = new File(here + "saber_var.log"); f0.open("w"); f0.write("started"); f0.close();
    function say(s) { log.push(String(s)); }
    function readText(p) { var f = new File(p); f.encoding = "UTF-8"; f.open("r"); var s = f.read(); f.close(); return s; }
    try {
        var data = eval("(" + readText(here + "saber_prep/path.json") + ")");
        var K = 18, W = 1080, H = 1920;
        app.newProject(); var proj = app.project; proj.bitsPerChannel = 16;
        var foot = proj.importFile(new ImportOptions(new File(here + "saber_src/f_0018.png")));
        function shapeAt(k, closed) {
            var p = data.frames[k], n = p.length, v = [], it = [], ot = [], i;
            for (i = 0; i < n; i++) {
                var a = p[Math.max(i - 1, 0)], b = p[Math.min(i + 1, n - 1)];
                var tx = (b[0] - a[0]) / 6, ty = (b[1] - a[1]) / 6;
                v.push([p[i][0], p[i][1]]); it.push([-tx, -ty]); ot.push([tx, ty]);
            }
            if (closed) { v.push([p[n - 1][0], H + 400]); it.push([0, 0]); ot.push([0, 0]); v.push([p[0][0], H + 400]); it.push([0, 0]); ot.push([0, 0]); }
            var s = new Shape(); s.vertices = v; s.inTangents = it; s.outTangents = ot; s.closed = closed; return s;
        }
        var presets = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24];
        for (var q = 0; q < presets.length; q++) {
            var comp = proj.items.addComp("v" + presets[q], W, H, 1, 1 / 30, 30);
            var rink = comp.layers.add(foot);
            var ex = rink.property("ADBE Effect Parade").addProperty("ADBE Exposure2"); ex.property(3).setValue(-3.2);
            var tint = rink.property("ADBE Effect Parade").addProperty("ADBE Tint");
            tint.property(1).setValue([0, 0.004, 0.012, 1]); tint.property(2).setValue([0.62, 0.8, 1, 1]); tint.property(3).setValue(55);
            var light = comp.layers.add(foot);
            var mk = light.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
            mk.property("ADBE Mask Shape").setValue(shapeAt(K, true)); mk.property("ADBE Mask Feather").setValue([120, 120]);
            light.property("ADBE Transform Group").property("ADBE Opacity").setValue(66);
            var sol = comp.layers.addSolid([0, 0, 0], "Saber", W, H, 1, 1);
            var sm = sol.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
            sm.property("ADBE Mask Shape").setValue(shapeAt(K, false)); sm.maskMode = MaskMode.NONE;
            var sab = sol.property("ADBE Effect Parade").addProperty("VIDEOCOPILOT LightSaber");
            sab.property("VIDEOCOPILOT LightSaber-0109").setValue(2);
            sab.property("VIDEOCOPILOT LightSaber-0114").setValue(presets[q]);
            sab.property("VIDEOCOPILOT LightSaber-0109").setValue(2);
            var g = sab.property("VIDEOCOPILOT LightSaber-0003").value;
            say("preset " + presets[q] + ": core " + sab.property("VIDEOCOPILOT LightSaber-0005").value + " glowI " + sab.property("VIDEOCOPILOT LightSaber-0004").value +
                " col " + [g[0].toFixed(2), g[1].toFixed(2), g[2].toFixed(2)].join("/") + " dist " + sab.property("VIDEOCOPILOT LightSaber-0094").value + "/" + sab.property("VIDEOCOPILOT LightSaber-1094").value +
                " type " + sab.property("VIDEOCOPILOT LightSaber-0080").value + "/" + sab.property("VIDEOCOPILOT LightSaber-1080").value + " flick " + sab.property("VIDEOCOPILOT LightSaber-0018").value +
                " coretype " + sab.property("VIDEOCOPILOT LightSaber-0109").value + " spread " + sab.property("VIDEOCOPILOT LightSaber-0073").value + " bias " + sab.property("VIDEOCOPILOT LightSaber-0123").value);
            sol.blendingMode = BlendingMode.ADD;
            var item = proj.renderQueue.items.add(comp), om = item.outputModule(1);
            om.applyTemplate("TIFF Sequence with Alpha");
            om.file = new File(here + "var_out/v" + (presets[q] < 10 ? "0" : "") + presets[q] + "_[#].tif");
        }
        proj.renderQueue.render();
        say("OK");
    } catch (err) { say("ERROR line " + err.line + ": " + err.toString()); }
    var f = new File(here + "saber_var.log"); f.encoding = "UTF-8"; f.open("w"); f.write(log.join("\n")); f.close();
    try { app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES); } catch (e2) {}
    app.quit();
})();
