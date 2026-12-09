import bpy, sys, os
out = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene
L = []
ng = getattr(s, "compositing_node_group", None)
L.append("compositing_node_group: %s" % (ng.name if ng else None))
if ng:
    for n in ng.nodes:
        L.append("  NODE %s [%s] mute=%s" % (n.name, n.bl_idname, n.mute))
        for i in n.inputs:
            if not i.is_linked and hasattr(i, "default_value"):
                try:
                    v = i.default_value
                    v = [round(x,4) for x in v] if hasattr(v, "__len__") and not isinstance(v, str) else v
                except Exception: v = "?"
                L.append("      in %s = %s" % (i.name, v))
    for l in ng.links:
        L.append("  LINK %s.%s -> %s.%s" % (l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name))
L.append("render: fps %s base %s  film filter %s  pixel aspect %s %s  use_compositing %s use_sequencer %s" % (s.render.fps, s.render.fps_base, s.cycles.filter_width, s.render.pixel_aspect_x, s.render.pixel_aspect_y, s.render.use_compositing, s.render.use_sequencer))
L.append("img settings: %s %s %s cm=%s" % (s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.color_depth, s.render.image_settings.color_management))
L.append("passes: %s" % [p for p in dir(s.view_layers[0]) if p.startswith("use_pass") and getattr(s.view_layers[0], p)])
m = bpy.data.materials["LED Lens.001"].node_tree.nodes["Emission"].inputs["Color"].default_value
L.append("lens color default %s" % list(m))
me = bpy.data.objects["High Bay"].data
import collections
c = collections.Counter(p.material_index for p in me.polygons)
L.append("high bay polys per mat idx %s ; area per mat %s" % (dict(c), {i: round(sum(p.area for p in me.polygons if p.material_index==i),4) for i in c}))
for i in set(c):
    zs = [me.vertices[v].co.z for p in me.polygons if p.material_index==i for v in p.vertices]
    rs = [(me.vertices[v].co.x**2+me.vertices[v].co.y**2)**.5 for p in me.polygons if p.material_index==i for v in p.vertices]
    L.append("   mat %d z %.3f..%.3f r max %.3f" % (i, min(zs), max(zs), max(rs)))
for n in ["Under-Mezzanine Lights", "Exit Signs", "Goal Frames", "Goal Nets", "Puck", "Net Cable", "Protective Netting", "Speakers + Conduit", "Roof Bracing"]:
    o = bpy.data.objects[n]; me = o.data
    L.append("%s: area %.3f verts %d" % (n, sum(p.area for p in me.polygons), len(me.vertices)))
# goal frames bbox per side
o = bpy.data.objects["Goal Frames"]
xs = [v.co.x for v in o.data.vertices if v.co.x < 0]
L.append("goal -X side x range %.2f..%.2f" % (min(xs), max(xs)))
xs = [v.co.x for v in bpy.data.objects["Goal Nets"].data.vertices if v.co.x < 0]
L.append("goal net -X side x range %.2f..%.2f" % (min(xs), max(xs)))
# save textures
for nm in ["ice_lines.png.001", "ice_scratch.png.001", "ice_wear.png"]:
    im = bpy.data.images[nm]
    dst = os.path.join(os.path.dirname(out), "tex", nm.replace(".png.001", ".png"))
    im2 = im.copy(); im2.filepath_raw = dst; im2.file_format = "PNG"
    try:
        im2.save(); L.append("saved %s" % dst)
    except Exception as e:
        L.append("save fail %s %s" % (nm, e))
open(out, "w", encoding="utf-8").write("\n".join(L))
