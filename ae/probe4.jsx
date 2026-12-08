(function () {
    var here = (new File($.fileName)).parent.fsName.split(String.fromCharCode(92)).join("/") + "/";
    var lines = [];
    try {
        app.newProject();
        var comp = app.project.items.addComp("probe", 1080, 1920, 1, 2, 30);
        var sol = comp.layers.addSolid([0, 0, 0], "s", 1080, 1920, 1);
        var fx = sol.property("ADBE Effect Parade");
        var names = ["ADBE Exposure2", "ADBE Glo2", "ADBE Tint", "ADBE Color Balance 2", "ADBE Pro Levels2", "ADBE HUE SATURATION", "ADBE Vibrance", "CC Vignette", "ADBE Geometry2", "ADBE Noise", "ADBE Motion Blur", "ADBE Unsharp Mask2", "ADBE Lumetri", "ADBE Brightness & Contrast 2", "CC Light Rays", "ADBE Tritone", "ADBE Photo Filter", "ADBE Linear Wipe", "ADBE Drop Shadow", "ADBE Fractal Noise", "ADBE Turbulent Displace", "ADBE Fill", "ADBE Ramp"];
        function dump(p, depth) {
            for (var k = 1; k <= p.numProperties; k++) {
                var q = p.property(k), pad = ""; for (var d = 0; d < depth; d++) pad += "  ";
                var s = pad + k + " " + q.name + " [" + q.matchName + "]";
                if (q.propertyType == PropertyType.PROPERTY) {
                    try { s += " = " + q.value.toString(); } catch (e1) { s += " (no value)"; }
                    lines.push(s);
                } else { if (q.matchName != "ADBE Effect Built In Params") { lines.push(s + " {"); dump(q, depth + 1); } }
            }
        }
        for (var i = 0; i < names.length; i++) {
            if (!fx.canAddProperty(names[i])) { lines.push("## MISSING " + names[i]); continue; }
            var e = fx.addProperty(names[i]);
            lines.push("## " + e.name + " [" + names[i] + "]");
            dump(e, 1);
        }
        var fonts = [];
        try { var af = app.fonts.allFonts; for (var a = 0; a < af.length; a++) for (var b = 0; b < af[a].length; b++) fonts.push(af[a][b].postScriptName); } catch (e3) { fonts.push("fonts api: " + e3); }
        var ff = new File(here + "fonts.txt"); ff.encoding = "UTF-8"; ff.open("w"); ff.write(fonts.join("\n")); ff.close();
    } catch (err) { lines.push("ERROR " + err.toString() + " line " + err.line); }
    var f = new File(here + "probe4.txt"); f.encoding = "UTF-8"; f.open("w"); f.write(lines.join("\n")); f.close();
    app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
    app.quit();
})();
