// Premiere Pro: the master timeline. Finished picture from After Effects on V1; the mastered mix on A1; the music stem
// on A2 and the sound-effects stem on A3, both muted (unmute them and mute A1 to rebalance: music + SFX summed
// without the limiter peaks above 0 dBFS). Then the H.264 master export (preset: scripts/make_h264_preset.py).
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
var out = new File(rp("assemble_out.txt")); out.open("w");
function find(path) {
    var name = new File(path).name.split("%20").join(" "), ch = app.project.rootItem.children;
    for (var i = 0; i < ch.numItems; i++) if (ch[i].name == name) return ch[i];
    return null;
}
try {
    app.newProject(rp(cfg.project));
    out.writeln("project " + app.project.name);
    var ok = app.project.importFiles([rp(cfg.picture), rp(cfg.mix), rp(cfg.music), rp(cfg.sfx)], true, app.project.rootItem, false);
    out.writeln("import " + ok + ", items " + app.project.rootItem.children.numItems);
    var pic = find(rp(cfg.picture)), mix = find(rp(cfg.mix)), mus = find(rp(cfg.music)), sfx = find(rp(cfg.sfx));
    out.writeln("items " + (pic ? pic.name : "-") + " | " + (mix ? mix.name : "-") + " | " + (mus ? mus.name : "-") + " | " + (sfx ? sfx.name : "-"));
    var seq = app.project.createNewSequenceFromClips(cfg.sequence || "MASTER", [pic], app.project.rootItem);
    app.project.activeSequence = seq;
    out.writeln("sequence " + seq.name + " " + seq.frameSizeHorizontal + "x" + seq.frameSizeVertical + ", video tracks " + seq.videoTracks.numTracks + ", audio tracks " + seq.audioTracks.numTracks);
    function lay(track, item, label) {
        track.overwriteClip(item, 0);
        var c = track.clips.numItems ? track.clips[track.clips.numItems - 1] : null;
        out.writeln(label + ": clips " + track.clips.numItems + (c ? ", start " + c.start.seconds + " end " + c.end.seconds : ""));
    }
    try { seq.audioTracks[0].name = "MIX (mastered)"; seq.audioTracks[1].name = "MUSIC stem"; seq.audioTracks[2].name = "SFX stem"; } catch (e0) {}
    lay(seq.audioTracks[0], mix, "mix A1");
    lay(seq.audioTracks[1], mus, "music A2");
    lay(seq.audioTracks[2], sfx, "sfx A3");
    try {
        seq.audioTracks[1].setMute(1); seq.audioTracks[2].setMute(1);
        out.writeln("muted: A1 " + seq.audioTracks[0].isMuted() + ", A2 " + seq.audioTracks[1].isMuted() + ", A3 " + seq.audioTracks[2].isMuted());
    } catch (e1) { out.writeln("MUTE FAILED " + e1.toString()); }
    out.writeln("video V1 clips " + seq.videoTracks[0].clips.numItems);
    app.project.save();
    out.writeln("preset exists " + new File(rp(cfg.preset)).exists);
    var r = seq.exportAsMediaDirect(rp(cfg.out), rp(cfg.preset), 0);               // 0 = entire sequence
    out.writeln("export: " + r + " -> " + rp(cfg.out));
    app.project.save();
    out.writeln("OK");
} catch (e) { out.writeln("ERR " + e.toString() + " line " + e.line); }
out.close();
