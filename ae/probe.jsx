// probe: AE version, is Saber there, can a script build a comp without UI
(function () {
    var out = new File((new File($.fileName)).parent.fsName + "/probe.txt");
    var lines = [];
    try {
        lines.push("version " + app.version + " build " + app.buildName);
        var hits = [];
        for (var i = 0; i < app.effects.length; i++) {
            var e = app.effects[i];
            if (/saber|video ?copilot|glow|turbulent|cc light|optical|roto/i.test(e.displayName + " " + e.matchName)) hits.push(e.displayName + " [" + e.matchName + "] (" + e.category + ")");
        }
        lines.push("effects total " + app.effects.length);
        lines.push(hits.join("\n"));
    } catch (err) { lines.push("ERROR " + err.toString()); }
    out.encoding = "UTF-8"; out.open("w"); out.write(lines.join("\n")); out.close();
})();
