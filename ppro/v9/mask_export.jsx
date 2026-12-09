// Premiere Pro, step 2 of a player matte: open the mask project and export the sequence with its alpha
// (the tracked Object Mask assigned to Opacity) as ProRes 4444. After Effects uses it as the track matte of the wipe (finish9.jsx).
// Run with Premiere closed (same command as mask_setup.jsx).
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
var out = new File(rp("mask_export_out.txt")); out.open("w");
try {
    app.openDocument(rp(cfg.mask_project));
    out.writeln("project " + app.project.name + ", sequences " + app.project.sequences.numSequences);
    var seq = app.project.sequences[0];
    app.project.activeSequence = seq;
    out.writeln("preset exists " + new File(rp(cfg.alpha_preset)).exists);
    var r = seq.exportAsMediaDirect(rp(cfg.matte), rp(cfg.alpha_preset), 0);      // native (backslash) paths are required
    out.writeln("export: " + r);
    out.writeln("OK");
} catch (e) { out.writeln("ERR " + e.toString()); }
out.close();
