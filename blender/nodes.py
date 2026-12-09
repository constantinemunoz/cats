import bpy, sys
out = sys.argv[sys.argv.index("--") + 1]
L = []
def dump_tree(name, nt):
    L.append("=== %s" % name)
    for n in nt.nodes:
        L.append("  NODE %s [%s] label=%r" % (n.name, n.bl_idname, n.label))
        for a in ("operation","blend_type","data_type","interpolation","extension","projection","clamp","use_clamp","mode","space"):
            if hasattr(n, a):
                try: L.append("      .%s = %s" % (a, getattr(n, a)))
                except Exception as e: pass
        if n.bl_idname == "ShaderNodeTexImage":
            L.append("      image=%s cs=%s" % (n.image.name if n.image else None, n.image.colorspace_settings.name if n.image else None))
        for i in n.inputs:
            if not i.is_linked and hasattr(i, "default_value"):
                try:
                    v = i.default_value
                    v = [round(x,4) for x in v] if hasattr(v, "__len__") else (round(v,4) if isinstance(v,float) else v)
                except Exception: v = "?"
                L.append("      in %s (%s) = %s" % (i.name, i.identifier, v))
    for l in nt.links:
        L.append("  LINK %s.%s(%s) -> %s.%s(%s)" % (l.from_node.name, l.from_socket.name, l.from_socket.identifier, l.to_node.name, l.to_socket.name, l.to_socket.identifier))
for m in ["LED Lens.001","Bell Reflector","LED Strip","Exit Sign","Ice.001","Mezzanine Window Lit","Mezzanine Window","Scoreboard Face","Rink Glass.001","Protective Netting"]:
    dump_tree(m, bpy.data.materials[m].node_tree)
dump_tree("WORLD", bpy.context.scene.world.node_tree)
s = bpy.context.scene
L.append("--- high bays")
for o in sorted([o for o in bpy.data.objects if o.name.startswith("High Bay")], key=lambda o: (o.matrix_world.translation.x, o.matrix_world.translation.y)):
    t = o.matrix_world.translation
    L.append("  %-14s loc %.2f %.2f %.2f color %s idx %d parent %s data %s users %d rot %s scale %s" % (o.name, t.x, t.y, t.z, [round(c,3) for c in o.color], o.pass_index, o.parent.name if o.parent else None, o.data.name, o.data.users, [round(a,3) for a in o.rotation_euler], [round(a,3) for a in o.scale]))
for n in ["Ice Surface","Under-Mezzanine Lights","Exit Signs","Goal Frames","Goal Nets","Puck"]:
    o = bpy.data.objects[n]
    L.append("OBJ %s loc %s rot %s scale %s uvlayers %s" % (n, list(o.location), list(o.rotation_euler), list(o.scale), [u.name for u in o.data.uv_layers]))
o = bpy.data.objects["Ice Surface"]
me = o.data
for p in me.polygons:
    for li in p.loop_indices:
        v = me.vertices[me.loops[li].vertex_index]
        uv = me.uv_layers.active.data[li].uv if me.uv_layers.active else None
        L.append("   ice vert %s world %s uv %s" % (list(v.co), list(o.matrix_world @ v.co), list(uv) if uv else None))
c = s.cycles
L.append("cycles: samples %s adaptive %s thr %s min %s denoiser %s denoise_input %s prefilter %s max_bounces %s diffuse %s glossy %s trans %s transp %s vol %s clamp_dir %s clamp_ind %s caustics r %s refl %s blur_glossy %s light_tree %s light_thr %s" % (c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples, c.denoiser, c.denoising_input_passes, c.denoising_prefilter, c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces, c.volume_bounces, c.sample_clamp_direct, c.sample_clamp_indirect, c.caustics_refractive, c.caustics_reflective, c.blur_glossy, c.use_light_tree, c.light_sampling_threshold))
L.append("render: mb %s shutter %s film_transparent %s filter %s persistent %s" % (s.render.use_motion_blur, s.render.motion_blur_shutter, s.render.film_transparent, c.filter_width, s.render.use_persistent_data))
L.append("view: exposure %s gamma %s look %s vt %s display %s seq %s" % (s.view_settings.exposure, s.view_settings.gamma, s.view_settings.look, s.view_settings.view_transform, s.display_settings.display_device, s.sequencer_colorspace_settings.name))
L.append("markers %s" % [(m.name, m.frame, m.camera.name if m.camera else None) for m in s.timeline_markers])
L.append("compositor: use_nodes %s" % getattr(s, "use_nodes", None))
L.append("view layers: %s" % [(vl.name, vl.use) for vl in s.view_layers])
L.append("props on scene: %s" % list(s.keys()))
open(out, "w", encoding="utf-8").write("\n".join(L))
