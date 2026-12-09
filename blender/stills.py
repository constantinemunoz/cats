import bpy, sys, time
out = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = (d.type == "OPTIX")
s.cycles.device = "GPU"; s.cycles.samples = 64
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 960, 540, 100
s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 90
for o in bpy.data.objects:
    if o.type == "CAMERA":
        s.camera = o; s.render.filepath = out + "/" + o.name + ".jpg"
        t = time.time(); bpy.ops.render.render(write_still=True); print("RENDERED", o.name, round(time.time() - t, 1), "s")
