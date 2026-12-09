import bpy
s = bpy.context.scene
print("VB file", bpy.data.filepath)
print("VB fps", s.render.fps, "res", s.render.resolution_x, s.render.resolution_y, "samples", s.cycles.samples, "mb", s.render.use_motion_blur, s.render.motion_blur_shutter, "exposure", round(s.view_settings.exposure, 3), s.view_settings.view_transform, s.view_settings.look)
print("VB markers", [(m.name, m.frame, m.camera.name if m.camera else None) for m in s.timeline_markers])
for f in (1000, 1030, 2000, 2029, 3000, 3028):
    s.frame_set(f)
    c = s.camera
    dg = bpy.context.evaluated_depsgraph_get(); ce = c.evaluated_get(dg)
    lens_on = sum(1 for o in bpy.data.objects if o.name.startswith("High Bay") and o.material_slots[1].material.node_tree.nodes["Emission"].inputs["Strength"].default_value > 0)
    lv = bpy.data.objects["High Bay.027"].material_slots[1].material.node_tree.nodes["Emission"].inputs["Strength"].default_value
    glow = bpy.data.materials["Ice.001"].node_tree.nodes["Logo Glow"].outputs[0].default_value
    print("VB frame", f, "camera", c.name, "loc", [round(v, 3) for v in ce.matrix_world.translation], "lens", ce.data.lens, "lamps on", lens_on, "lamp027 strength %.1f" % lv, "logo glow %.2f" % glow)
print("VB images packed:", [(i.name, bool(i.packed_file)) for i in bpy.data.images if i.name.startswith("logo_emit")])
print("VB objects:", [o.name for o in bpy.data.objects if o.name in ("Dark Fill", "Haze", "Puck")], "haze hide_render", bpy.data.objects["Haze"].hide_render, "puck loc", [round(v, 2) for v in bpy.data.objects["Puck"].location])
