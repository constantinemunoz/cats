import bpy, sys, time, json, mathutils
args = sys.argv[sys.argv.index("--") + 1:]
out, views = args[0], json.load(open(args[1]))
s = bpy.context.scene
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = (d.type == "OPTIX")
s.cycles.device = "GPU"; s.cycles.samples = int(args[2]) if len(args) > 2 else 48
print("MARKERS", [(m.name, m.frame, m.camera.name if m.camera else None) for m in s.timeline_markers])
for m in list(s.timeline_markers): s.timeline_markers.remove(m)
W, H = (int(args[3]), int(args[4])) if len(args) > 4 else (432, 768)
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 90
cam_data = bpy.data.cameras.new("explore"); cam = bpy.data.objects.new("explore", cam_data); s.collection.objects.link(cam); s.camera = cam
cam_data.sensor_fit = "HORIZONTAL"; cam_data.sensor_width = 36.0; cam_data.clip_start = 0.02; cam_data.clip_end = 300
for v in views:
    loc = mathutils.Vector(v["loc"]); tgt = mathutils.Vector(v["to"])
    cam.location = loc
    q = (tgt - loc).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler()
    if "roll" in v:
        cam.rotation_euler.rotate_axis("Z", v["roll"] * 3.14159265 / 180)
    cam_data.lens = v.get("lens", 18)
    s.render.filepath = out + "/" + v["name"] + ".jpg"
    t = time.time(); bpy.ops.render.render(write_still=True); print("RENDERED", v["name"], round(time.time() - t, 1), "s")
