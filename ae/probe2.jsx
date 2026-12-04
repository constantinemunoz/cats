(function () {
    var out = new File((new File($.fileName)).parent.fsName + "/probe2.txt"), lines = [];
    try {
        for (var i = 0; i < app.effects.length; i++) {
            var e = app.effects[i];
            if (/grow|stroke|glow|gaussian|fast box|exposure|tint|turbulent|levels|curves|saber|copilot/i.test(e.displayName + " " + e.matchName)) lines.push(e.displayName + " [" + e.matchName + "] (" + e.category + ")");
        }
    } catch (err) { lines.push("ERROR " + err.toString()); }
    out.encoding = "UTF-8"; out.open("w"); out.write(lines.join("\n")); out.close();
    app.quit();
})();
