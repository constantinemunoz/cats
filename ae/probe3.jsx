(function () {
    var base = (new File($.fileName)).parent.fsName.split(String.fromCharCode(92)).join("/") + "/";
    var lines = [], all = [];
    function w(name, arr) { var f = new File(base + name); f.encoding = "UTF-8"; f.open("w"); f.write(arr.join("\n")); f.close(); }
    try {
        for (var i = 0; i < app.effects.length; i++) { var e = app.effects[i]; all.push(e.category + " | " + e.displayName + " | " + e.matchName); }
        all.sort();
        w("effects_all.txt", all);
        lines.push("AE " + app.version + " build " + app.buildName);
        var proj = app.newProject();
        var comp = app.project.items.addComp("probe", 1080, 1920, 1, 2, 30);
        var sol = comp.layers.addSolid([0, 0, 0], "s", 1080, 1920, 1);
        var fx = sol.property("ADBE Effect Parade");
        lines.push("canAdd Saber: " + fx.canAddProperty("VIDEOCOPILOT LightSaber"));
        var sb = fx.addProperty("VIDEOCOPILOT LightSaber");
        function dump(p, depth) {
            for (var k = 1; k <= p.numProperties; k++) {
                var q = p.property(k), pad = ""; for (var d = 0; d < depth; d++) pad += "  ";
                var s = pad + k + " " + q.name + " [" + q.matchName + "]";
                if (q.propertyType == PropertyType.PROPERTY) {
                    try { s += " type=" + q.propertyValueType + " val=" + q.value.toString(); } catch (e1) { s += " (no value)"; }
                    try { if (q.hasMin) s += " min=" + q.minValue; if (q.hasMax) s += " max=" + q.maxValue; } catch (e2) {}
                    lines.push(s);
                } else { lines.push(s + " {group}"); dump(q, depth + 1); }
            }
        }
        dump(sb, 0);
    } catch (err) { lines.push("ERROR " + err.toString() + " line " + err.line); }
    w("probe3.txt", lines);
    app.project.close(CloseOptions.DO_NOT_SAVE_CHANGES);
    app.quit();
})();
