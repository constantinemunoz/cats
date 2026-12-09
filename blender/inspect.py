import bpy, sys, json, mathutils
out = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene
L = []
L.append("file version %s, saved by %s" % (bpy.data.version, bpy.data.filepath))
L.append("scene %s | engine %s | res %dx%d %d%% | fps %s | frames %d-%d | camera %s" % (s.name, s.render.engine, s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage, s.render.fps, s.frame_start, s.frame_end, s.camera.name if s.camera else None))
L.append("unit scale %s %s | view transform %s / look %s | world %s" % (s.unit_settings.system, s.unit_settings.scale_length, s.view_settings.view_transform, s.view_settings.look, s.world.name if s.world else None))
L.append("collections: " + ", ".join("%s(%d)" % (c.name, len(c.all_objects)) for c in bpy.data.collections))
from collections import Counter
L.append("object types: " + str(dict(Counter(o.type for o in bpy.data.objects))))
mn = mathutils.Vector((1e9,) * 3); mx = mathutils.Vector((-1e9,) * 3)
rows = []
for o in bpy.data.objects:
    if o.type == "MESH":
        bb = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
        lo = [min(v[i] for v in bb) for i in range(3)]; hi = [max(v[i] for v in bb) for i in range(3)]
        for i in range(3):
            mn[i] = min(mn[i], lo[i]); mx[i] = max(mx[i], hi[i])
        rows.append((o.name, len(o.data.polygons), [round(x, 2) for x in lo], [round(x, 2) for x in hi], [m.name if m else None for m in o.data.materials][:4], o.hide_render))
L.append("scene bounds min %s max %s" % ([round(x, 2) for x in mn], [round(x, 2) for x in mx]))
L.append("--- meshes (%d), largest first" % len(rows))
for r in sorted(rows, key=lambda r: -((r[3][0] - r[2][0]) * (r[3][1] - r[2][1]) + 1e-6))[:140]:
    L.append("  %-40s polys %-7d lo %s hi %s mats %s%s" % (r[0][:40], r[1], r[2], r[3], r[4], " HIDDEN" if r[5] else ""))
L.append("--- cameras")
for o in bpy.data.objects:
    if o.type == "CAMERA":
        L.append("  %s loc %s rot %s lens %.1f sensor %.1f clip %.2f-%.1f anim %s" % (o.name, [round(x, 2) for x in o.location], [round(x, 2) for x in o.rotation_euler], o.data.lens, o.data.sensor_width, o.data.clip_start, o.data.clip_end, bool(o.animation_data)))
L.append("--- lights")
for o in bpy.data.objects:
    if o.type == "LIGHT":
        d = o.data
        L.append("  %s %s energy %.1f color %s loc %s size %s" % (o.name, d.type, d.energy, [round(c, 2) for c in d.color], [round(x, 2) for x in o.location], getattr(d, "size", getattr(d, "shadow_soft_size", ""))))
L.append("--- materials (%d)" % len(bpy.data.materials))
for m in bpy.data.materials:
    nodes = [n.bl_idname.replace("ShaderNode", "") for n in m.node_tree.nodes] if m.node_tree else []
    L.append("  %-36s users %d nodes %s" % (m.name[:36], m.users, nodes[:12]))
L.append("--- images (%d)" % len(bpy.data.images))
for im in bpy.data.images:
    L.append("  %-40s %dx%d packed %s src %s path %s" % (im.name[:40], im.size[0], im.size[1], bool(im.packed_file), im.source, im.filepath[:80]))
L.append("--- texts: " + ", ".join(t.name for t in bpy.data.texts))
L.append("--- actions: " + ", ".join(a.name for a in bpy.data.actions))
L.append("--- world nodes: " + (", ".join(n.bl_idname for n in s.world.node_tree.nodes) if s.world and s.world.node_tree else "none"))
if s.render.engine == "CYCLES":
    L.append("cycles samples %s device %s denoise %s" % (s.cycles.samples, s.cycles.device, s.cycles.use_denoising))
open(out, "w", encoding="utf-8").write("\n".join(L))
