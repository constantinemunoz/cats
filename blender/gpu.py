import bpy
p = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA", "HIP", "ONEAPI", "NONE"):
    try:
        p.compute_device_type = t
        p.get_devices()
        devs = [(d.name, d.type, d.use) for d in p.devices]
        print("TYPE", t, devs)
    except Exception as e:
        print("TYPE", t, "no", e)
s = bpy.context.scene
print("cycles: samples", s.cycles.samples, "preview", s.cycles.preview_samples, "adaptive", s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold, "denoise", s.cycles.use_denoising, s.cycles.denoiser, "device", s.cycles.device, "bounces", s.cycles.max_bounces, "volume", s.cycles.volume_bounces, "motion blur", s.render.use_motion_blur, "film transparent", s.render.film_transparent, "exposure", s.view_settings.exposure, "gamma", s.view_settings.gamma)
print("compositor nodes", bool(s.compositing_node_group) if hasattr(s, "compositing_node_group") else getattr(s, "use_nodes", None))
for o in bpy.data.objects:
    if o.name in ("Ice Surface", "Scoreboard + Flags", "Wall Banners", "Dasher Panels", "Puck"):
        print(o.name, "loc", tuple(round(x, 2) for x in o.location), "custom props", {k: o[k] for k in o.keys()})
for t in bpy.data.texts: print("TEXT", t.name, len(t.as_string()))
