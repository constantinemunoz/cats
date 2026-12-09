// Premiere Pro, step 1 of a player matte (v9: the jersey that crosses the lens, for the body wipe at 744): new project, the plate imported and laid on a sequence.
// Then, by hand or by computer use: select the clip, Object Mask tool, click the player, track forward,
// "Assign to Opacity", save. Step 2 is mask_export.jsx.
// Run with Premiere closed:
//   Start-Process "C:\Program Files\Adobe\Adobe Premiere Pro 2027\Adobe Premiere Pro.exe" -ArgumentList '/C','es.processFile','"<full path>\mask_setup.jsx"'
// ---- shared: settings file ppro.cfg.txt beside this script (key=value; relative paths are relative to that file)
var HERE = new File($.fileName).parent.fsName;
function readCfg() {
    var f = new File(HERE + "/ppro.cfg.txt"), c = {};
    f.open("r");
    while (!f.eof) { var l = f.readln(); var i = l.indexOf("="); if (i > 0 && l.charAt(0) != "#") c[l.substring(0, i)] = l.substring(i + 1); }
    f.close(); return c;
}
function rp(p) { return new File((p.charAt(1) == ":" || p.charAt(0) == "/" || p.charAt(0) == "\\") ? p : HERE + "/" + p).fsName; }
var cfg = readCfg();
var out = new File(rp("mask_setup_out.txt")); out.open("w");
try {
    app.newProject(rp(cfg.mask_project));
    out.writeln("project " + app.project.name + " | " + app.project.path);
    var ok = app.project.importFiles([rp(cfg.plate)], true, app.project.rootItem, false);
    out.writeln("import " + ok + ", items " + app.project.rootItem.children.numItems);
    var item = app.project.rootItem.children[0];
    var seq = app.project.createNewSequenceFromClips("WIPE_MASK", [item], app.project.rootItem);
    out.writeln("sequence " + seq.name + " " + seq.frameSizeHorizontal + "x" + seq.frameSizeVertical + " clips " + seq.videoTracks[0].clips.numItems);
    app.project.save();
    out.writeln("OK");
} catch (e) { out.writeln("ERR " + e.toString()); }
out.close();
