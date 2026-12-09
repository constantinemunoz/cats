import bpy, math
s = bpy.context.scene
print("VC scene", s.render.resolution_x, s.render.resolution_y, s.render.fps, "samples", s.cycles.samples, "mb", s.render.use_motion_blur, s.render.motion_blur_shutter, s.render.motion_blur_position, "view", s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure, "fmt", s.render.image_settings.file_format, s.render.image_settings.color_depth)
print("VC markers", [(m.name, m.frame, m.camera.name if m.camera else None) for m in s.timeline_markers])
for name, base, frames in (("CG1_cam", 1000, (-6, 0, 22, 30, 58, 65)), ("CG2_cam", 2000, (-6, 0, 20, 29, 57, 64)), ("CG3_cam", 3000, (-6, 0, 18, 28, 57, 64))):
    cam = bpy.data.objects[name]
    for f in frames:
        s.frame_set(base + f)
        m = cam.matrix_world
        fwd = -m.col[2].xyz; up = m.col[1].xyz
        print("VC %s local %3d  loc (%.3f, %.3f, %.3f)  fwd (%.3f, %.3f, %.3f)  up (%.3f, %.3f, %.3f)  elev %.1f deg  lens %.1f  fstop %.1f  focus %.2f" % (name, f, m.translation.x, m.translation.y, m.translation.z, fwd.x, fwd.y, fwd.z, up.x, up.y, up.z, math.degrees(math.asin(max(-1, min(1, fwd.z)))), cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance))
print("VC haze hide_render", bpy.data.objects["Haze"].hide_render if "Haze" in bpy.data.objects else "none")
