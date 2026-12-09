"""Coral Springs Jr Cats intro - three CG shots (CG1 house lights, CG2 centre ice, CG3 look up).

Run on the working copy of the client's rink scene:

  blender -b work/rink.blend --python shots.py -- [options]

Options
  --save PATH            save the set-up scene (all three shots on one timeline) to PATH
  --shot cg1|cg2|cg3     shot to render / export
  --frames SPEC          local frames, e.g. "-6:65" (inclusive), "-6:65:4" (step) or "0,22,30"; default = full range with handles
  --res WxH              default 1080x1920
  --samples N            default 112
  --out DIR              output folder
  --fmt png16|jpg        default png16
  --track PATH           (cg2) write corner-pin tracking json for every frame of the range
  --no-mb / --no-dof / --haze 0|1 / --overwrite / --threshold X / --exposure X
  --set key=value        override a tuning constant in CFG (float)

Timeline: scene frame = shot base + local frame (cg1 1000, cg2 2000, cg3 3000). Local frame 0 is the cut.
Output files are numbered local + 1000 (local -6 -> 0994).
"""
import bpy, sys, os, json, math, time, random
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
FPS = 30
PRE, POST = 6, 8
SHOTS = {
    "cg1": dict(base=1000, n=58, hit=30),
    "cg2": dict(base=2000, n=57, hit=29),
    "cg3": dict(base=3000, n=57, hit=28),
}

# ----------------------------------------------------------------------------- tuning constants
CFG = dict(
    exposure=1.0,
    # dark-state fill
    fill_power=220.0,          # W, cool area light under the roof (invisible to camera / reflections)
    strip_dark=1.0,            # under-mezzanine strips level in the dark state
    # cg1
    cg1_x0=-26.6, cg1_z=0.33, cg1_dz=-0.10, cg1_dash=9.0, cg1_pitch=5.0, cg1_dpitch=7.0, cg1_lens=16.0, cg1_fstop=2.0, cg1_focus=9.0,
    cg1_warm=0.75,             # lamp level after striking, until the hit
    cg1_over=0.25, cg1_haze=0.0, cg1_puck=1.0, cg1_puck_dx=1.35, cg1_puck_y=0.30,
    # cg2
    cg2_h0=6.2, cg2_h20=5.6, cg2_r_land=5.3, cg2_el_land=30.0, cg2_r_end=4.8, cg2_el_end=29.0,
    cg2_roll20=10.0, cg2_az_after=0.09, cg2_tilt_land=11.0, cg2_tilt_after=1.0, cg2_lens=20.0, cg2_fstop=2.8,
    cg2_dip=0.035, cg2_dip_end=27.0, cg2_glow_peak=2.2, cg2_glow_rest=0.28, cg2_halo=0.10, cg2_glow_gamma=1.25, cg2_glow_sat=1.3,
    # cg3
    cg3_x0=-0.42, cg3_z=0.30, cg3_pitch0=4.0, cg3_lens=14.0, cg3_fstop=1.2, cg3_focus=9.0, cg3_roll=12.0, cg3_rise=0.16,
    cg3_over=0.20,
    haze_density=0.004, haze_aniso=0.45,
)

# ----------------------------------------------------------------------------- small maths

def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def smoother(x):
    x = clamp01(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def css_bezier(x1, y1, x2, y2):
    """CSS style cubic-bezier easing. With y1=0 and y2=1 the slope is zero at both ends."""
    def f(x):
        if x <= 0:
            return 0.0
        if x >= 1:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(48):
            t = (lo + hi) / 2
            bx = 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3
            if bx < x:
                lo = t
            else:
                hi = t
        t = (lo + hi) / 2
        return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3
    return f


BURST = css_bezier(0.50, 0.0, 0.22, 1.0)      # speed ramp: quick attack, long landing


def drift(t, t_a, t_b, v_a, v_b):
    """Integral of a drift speed that is v_a before t_a, v_b after t_b and blends smoothly in between. drift(0)=0."""
    def integ(u):       # integral from t_a to u of the blended speed
        if u <= t_a:
            return (u - t_a) * v_a
        if u >= t_b:
            return (t_b - t_a) * (v_a + v_b) / 2 + (u - t_b) * v_b
        x = (u - t_a) / (t_b - t_a)
        s = x ** 3 - x ** 4 / 2        # integral of smoothstep
        return (t_b - t_a) * (v_a * x + (v_b - v_a) * s)
    return integ(t) - integ(0.0)


def look_rot(forward, up):
    """Camera rotation (camera looks down -Z, +Y up) as a quaternion."""
    f = forward.normalized()
    r = f.cross(up)
    if r.length < 1e-8:
        r = Vector((1, 0, 0))
    r.normalize()
    u = r.cross(f)
    m = Matrix((r, u, -f)).transposed()
    return m.to_quaternion()


# ----------------------------------------------------------------------------- camera paths
# every function returns dict(loc, rot(quaternion), lens, focus, fstop) for a (fractional) local frame

def cg1_pose(t):
    c = CFG
    b = BURST((t - 22.0) / 8.0)
    x = c["cg1_x0"] + drift(t, 22.0, 30.0, 0.5 / 22.0, 0.7 / 28.0) + c["cg1_dash"] * b
    z = c["cg1_z"] + c["cg1_dz"] * b + drift(t, 28.0, 36.0, 0.0, 0.0015)
    pitch = math.radians(c["cg1_pitch"] + c["cg1_dpitch"] * smooth((t - 22.0) / 8.0))
    fwd = Vector((math.cos(pitch), 0, math.sin(pitch)))
    up = Vector((-math.sin(pitch), 0, math.cos(pitch)))
    return dict(loc=Vector((x, 0.0, z)), rot=look_rot(fwd, up), lens=c["cg1_lens"], focus=c["cg1_focus"], fstop=c["cg1_fstop"])


def cg2_pose(t):
    c = CFG
    b = BURST((t - 20.0) / 9.0)
    # azimuth (deg): slow roll before the burst, one full corkscrew turn, slow drift afterwards
    v_roll, v_after = c["cg2_roll20"] / 20.0, c["cg2_az_after"]
    az = drift(t, 20.0, 29.0, v_roll, v_after)
    az += (360.0 - drift(29.0, 20.0, 29.0, v_roll, v_after)) * b
    # elevation: straight down until the burst, low three-quarter view on the hit, then a slow sink
    el = 90.0 + (c["cg2_el_land"] - 90.0) * b + (c["cg2_el_end"] - c["cg2_el_land"]) * smooth((t - 29.0) / 36.0)
    # distance from the logo centre
    v_pre, v_post = (c["cg2_h20"] - c["cg2_h0"]) / 20.0, (c["cg2_r_end"] - c["cg2_r_land"]) / 28.0
    r = c["cg2_h0"] + drift(t, 20.0, 29.0, v_pre, v_post)
    r += (c["cg2_r_land"] - (c["cg2_h0"] + drift(29.0, 20.0, 29.0, v_pre, v_post))) * b
    a, e = math.radians(az), math.radians(el)
    rz = Matrix.Rotation(a, 3, "Z")
    loc = rz @ Vector((0.0, -r * math.cos(e), r * math.sin(e)))
    up = rz @ Vector((0.0, math.sin(e), math.cos(e)))
    q = look_rot(-loc, up)
    tilt = math.radians(c["cg2_tilt_land"]) * smoother((t - 20.5) / 8.5) + math.radians(c["cg2_tilt_after"]) * smooth((t - 29.0) / 30.0)
    q = q @ Quaternion((1, 0, 0), tilt)
    return dict(loc=loc, rot=q, lens=c["cg2_lens"], focus=max(2.0, loc.length), fstop=c["cg2_fstop"])


def cg3_pose(t):
    c = CFG
    b = BURST((t - 18.0) / 10.0)
    v = 0.4 / 18.0
    x = c["cg3_x0"] + drift(t, 18.0, 28.0, v, 0.0)
    x += (0.0 - (c["cg3_x0"] + 0.4 + v * 5.0)) * smooth((t - 18.0) / 10.0)      # settle exactly on centre ice
    z = c["cg3_z"] + drift(t, 22.0, 32.0, 0.0, c["cg3_rise"] / 27.0)
    pitch = math.radians(c["cg3_pitch0"] + (90.0 - c["cg3_pitch0"]) * b)
    roll = math.radians(drift(t, 22.0, 30.0, 0.0, c["cg3_roll"] / 29.0))
    fwd = Vector((math.cos(pitch), 0, math.sin(pitch)))
    up = Vector((-math.sin(pitch), 0, math.cos(pitch)))
    q = look_rot(fwd, up) @ Quaternion((0, 0, 1), roll)
    return dict(loc=Vector((x, 0.0, z)), rot=q, lens=c["cg3_lens"], focus=c["cg3_focus"], fstop=c["cg3_fstop"])


POSE = {"cg1": cg1_pose, "cg2": cg2_pose, "cg3": cg3_pose}

# ----------------------------------------------------------------------------- lighting cues
# LAMPS: list of dict(name, x, y, row (0 = far +X end), rnd) filled in by setup

CG1_ROW_STRIKE = [0, 0, 3, 5, 8, 11, 13, 16, 19, 22, 24, 27]     # row 0 = x +32.55 (far end), row 11 = behind camera
FLICKERS = [
    [1.00, 0.22, 1.00],
    [0.80, 0.12, 0.95, 1.00],
    [1.00, 0.30, 0.85, 1.00],
    [0.65, 1.00, 0.25, 1.00],
    [1.00, 1.00, 0.35, 1.00],
]


def lamp_level(shot, lamp, f):
    """House-light multiplier for one lamp at integer local frame f."""
    c = CFG
    if shot == "cg1":
        hit = 30
        if f >= hit:
            return 1.0 + (c["cg1_over"] * math.exp(-(f - hit) / 1.9) if f < hit + 7 else 0.0)
        s = CG1_ROW_STRIKE[lamp["row"]]
        if f < s:
            return 0.0
        pat = FLICKERS[lamp["pat"]]
        k = f - s
        v = pat[k] if k < len(pat) else 1.0
        if f >= hit - 1:
            v = 1.0                      # everything steady on the frame before the hit
        return v * c["cg1_warm"]
    if shot == "cg2":
        return 1.0 + (c["cg2_dip"] - 1.0) * smooth((f - 20.0) / (c["cg2_dip_end"] - 20.0))
    if shot == "cg3":
        hit = 28
        return 1.0 + (c["cg3_over"] * math.exp(-(f - hit) / 1.9) if hit <= f < hit + 7 else 0.0)
    return 1.0


def strip_level(shot, f):
    if shot == "cg1":
        return CFG["strip_dark"] if f < 0 else 1.0
    return 1.0


def logo_glow(shot, f):
    """Emission strength of the centre-ice logo (cg2 only)."""
    if shot != "cg2":
        return 0.0
    c = CFG
    pk, rest = c["cg2_glow_peak"], c["cg2_glow_rest"]
    if f < 27:
        return 0.0
    if f <= 29:
        return pk * {27: 0.12, 28: 0.45, 29: 1.0}[int(f)]
    if f == 30:
        return pk * 0.97
    if f >= 41:
        return rest
    x = (f - 30) / 11.0
    return rest + (pk * 0.97 - rest) * (1 - smooth(x)) * math.exp(-1.6 * x)


# ----------------------------------------------------------------------------- animation helpers

def _channelbag(idb):
    from bpy_extras import anim_utils
    ad = idb.animation_data
    return anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)


def set_curve(idb, owner, prop, frames, values, interp="LINEAR", index=-1):
    """Replace the f-curve of owner.prop (owner belongs to ID idb) by the given keys."""
    path = owner.path_from_id(prop) if owner != idb else prop
    owner.keyframe_insert(prop, frame=frames[0], index=index)          # creates action / slot / channelbag as needed
    cb = _channelbag(idb)
    fc = cb.fcurves.find(path, index=max(index, 0))
    if fc is None:
        raise RuntimeError("no fcurve for %s" % path)
    kp = fc.keyframe_points
    kp.clear()
    kp.add(len(frames))
    co = [0.0] * (2 * len(frames))
    co[0::2] = frames
    co[1::2] = values
    kp.foreach_set("co", co)
    for p in kp:
        p.interpolation = interp
    fc.update()
    return fc


def frange(a, b, step):
    n = int(round((b - a) / step))
    return [a + i * step for i in range(n + 1)]


# ----------------------------------------------------------------------------- scene set-up

def enable_gpu(scene):
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = (d.type == "OPTIX")
    scene.cycles.device = "GPU"


def setup_compositor(scene):
    """Keep the scene's bloom / streak glare, drop mist veil, lens distortion + dispersion and vignette
    (they would break the corner-pin track and are grading decisions for After Effects)."""
    ng = getattr(scene, "compositing_node_group", None)
    if ng is None:
        return
    n = ng.nodes
    try:
        rl, g1, g2, out = n["Render Layers.001"], n["Glare"], n["Glare.001"], n["Group Output"]
        for l in list(ng.links):
            if l.to_node in (g1, out):
                ng.links.remove(l)
        ng.links.new(rl.outputs["Image"], g1.inputs["Image"])
        ng.links.new(g2.outputs["Image"], out.inputs[0])
    except Exception as e:      # unknown layout: render without compositing rather than guess
        print("COMPOSITOR: unexpected layout (%s) - compositing disabled" % e)
        scene.render.use_compositing = False


def setup_lamps(scene):
    """Give every high bay its own (object-linked) emission materials so each lamp can be keyed.
    Constant, unlinked strengths keep Cycles' light-tree estimates exact (dark lamps cost nothing)."""
    lens_src = bpy.data.materials["LED Lens.001"]
    bell_src = bpy.data.materials["Bell Reflector"]
    objs = [o for o in bpy.data.objects if o.name.startswith("High Bay")]
    xs = sorted({round(o.matrix_world.translation.x, 2) for o in objs}, reverse=True)
    rnd = random.Random(7)
    lamps = []
    for o in sorted(objs, key=lambda o: (-o.matrix_world.translation.x, o.matrix_world.translation.y)):
        t = o.matrix_world.translation
        lamp = dict(name=o.name, x=t.x, y=t.y, row=xs.index(round(t.x, 2)), pat=rnd.randrange(len(FLICKERS)), mats=[])
        for slot in o.material_slots:
            src = slot.material
            if src not in (lens_src, bell_src):
                continue
            m = src.copy()
            m.name = ("Lens " if src == lens_src else "Bell ") + o.name
            slot.link = "OBJECT"
            slot.material = m
            em = m.node_tree.nodes["Emission"]
            lamp["mats"].append((m.name, em.inputs["Strength"].default_value))
        lamps.append(lamp)
    return lamps


def setup_fill(scene):
    ld = bpy.data.lights.new("Dark Fill", "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = 58.0, 24.0
    ld.color = (0.42, 0.62, 1.0)
    ld.energy = CFG["fill_power"]
    ob = bpy.data.objects.new("Dark Fill", ld)
    ob.location = (0.0, 0.0, 7.25)
    scene.collection.objects.link(ob)
    ob.visible_camera = False
    ob.visible_glossy = False
    return ob


def setup_logo_emission():
    info = json.load(open(os.path.join(TEX, "logo.json")))
    mat = bpy.data.materials["Ice.001"]
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    bsdf, tc = N["Principled BSDF"], N["Texture Coordinate"]
    u0, v0, u1, v1 = info["emit_uv"]
    mp = N.new("ShaderNodeMapping"); mp.name = "Logo Mapping"; mp.vector_type = "POINT"
    mp.inputs["Scale"].default_value = (1 / (u1 - u0), 1 / (v1 - v0), 1)
    mp.inputs["Location"].default_value = (-u0 / (u1 - u0), -v0 / (v1 - v0), 0)
    L.new(tc.outputs["UV"], mp.inputs["Vector"])
    def tex(name, fn, cs):
        img = bpy.data.images.load(os.path.join(TEX, fn), check_existing=True)
        img.colorspace_settings.name = cs
        img.pack()
        t = N.new("ShaderNodeTexImage"); t.name = name; t.image = img; t.extension = "CLIP"; t.interpolation = "Cubic"
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    t_rgb = tex("Logo Emit RGB", "logo_emit_rgb.png", "sRGB")
    t_halo = tex("Logo Emit Halo", "logo_emit_halo.png", "Non-Color")
    # a little extra saturation / lift so navy areas still read as lit from below
    gam = N.new("ShaderNodeGamma"); gam.inputs["Gamma"].default_value = CFG["cg2_glow_gamma"]
    L.new(t_rgb.outputs["Color"], gam.inputs["Color"])
    hsv = N.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = CFG["cg2_glow_sat"]; hsv.inputs["Value"].default_value = 1.0
    L.new(gam.outputs["Color"], hsv.inputs["Color"])
    halo_gain = N.new("ShaderNodeValue"); halo_gain.name = "Logo Halo Gain"; halo_gain.outputs[0].default_value = CFG["cg2_halo"]
    hc = N.new("ShaderNodeVectorMath"); hc.operation = "SCALE"
    hc.inputs[0].default_value = (0.55, 0.78, 1.0)
    L.new(t_halo.outputs["Color"], hc.inputs["Scale"])
    hs = N.new("ShaderNodeVectorMath"); hs.operation = "SCALE"
    L.new(hc.outputs["Vector"], hs.inputs[0]); L.new(halo_gain.outputs[0], hs.inputs["Scale"])
    lift = N.new("ShaderNodeVectorMath"); lift.operation = "ADD"
    L.new(hsv.outputs["Color"], lift.inputs[0]); L.new(hs.outputs["Vector"], lift.inputs[1])
    glow = N.new("ShaderNodeValue"); glow.name = "Logo Glow"; glow.label = "Logo Glow (keyed)"; glow.outputs[0].default_value = 0.0
    L.new(lift.outputs["Vector"], bsdf.inputs["Emission Color"])
    L.new(glow.outputs[0], bsdf.inputs["Emission Strength"])
    mat.cycles.emission_sampling = "NONE"      # big plane, small glowing area: never sample it as a lamp
    return info, nt, glow


def setup_haze(scene):
    me = bpy.data.meshes.new("Haze")
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Haze", me)
    ob.location = (0, -1.75, 5.2); ob.scale = (69.0, 38.4, 10.3)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("Haze")
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.bl_idname != "ShaderNodeOutputMaterial":
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"][0]
    vs = nt.nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Density"].default_value = CFG["haze_density"]
    vs.inputs["Anisotropy"].default_value = CFG["haze_aniso"]
    vs.inputs["Color"].default_value = (0.9, 0.94, 1.0, 1.0)
    nt.links.new(vs.outputs[0], out.inputs["Volume"])
    me.materials.append(mat)
    ob.visible_shadow = True
    ob.hide_render = True
    return ob


def build(scene):
    r = scene.render
    r.fps, r.fps_base = FPS, 1.0
    for m in list(scene.timeline_markers):          # the stock markers bind the six stock cameras to frames 1-6
        scene.timeline_markers.remove(m)
    scene.frame_start, scene.frame_end = 1000 - PRE, 3000 + 57 + POST - 1
    scene.view_settings.exposure = CFG["exposure"]
    setup_compositor(scene)
    lamps = setup_lamps(scene)
    fill = setup_fill(scene)
    info, ice_nt, glow = setup_logo_emission()
    haze = setup_haze(scene)
    puck = bpy.data.objects.get("Puck")
    if puck is not None:
        if CFG["cg1_puck"] > 0:
            # park the client's puck prop just ahead of where the CG1 dash lands (foreground scale / parallax cue)
            me = puck.data
            cx = sum(v.co.x for v in me.vertices) / len(me.vertices); cyy = sum(v.co.y for v in me.vertices) / len(me.vertices)
            land = cg1_pose(30.0)["loc"]
            puck.location = (land.x + CFG["cg1_puck_dx"] - cx, CFG["cg1_puck_y"] - cyy, 0.0)
        else:
            puck.hide_render = True

    # ---- cameras
    cams = {}
    for shot, sd in SHOTS.items():
        cd = bpy.data.cameras.new(shot.upper() + "_cam")
        cd.sensor_fit, cd.sensor_width = "HORIZONTAL", 36.0
        cd.clip_start, cd.clip_end = 0.02, 300.0
        cd.dof.use_dof = True
        cd.dof.aperture_blades = 0
        ob = bpy.data.objects.new(shot.upper() + "_cam", cd)
        ob.rotation_mode = "QUATERNION"
        scene.collection.objects.link(ob)
        cams[shot] = ob
        base, n = sd["base"], sd["n"]
        ts = frange(-PRE - 2.0, n + POST + 1.0, 0.25)
        poses = [POSE[shot](t) for t in ts]
        fr = [base + t for t in ts]
        prev = None
        quats = []
        for p in poses:
            q = p["rot"].copy()
            if prev is not None and q.dot(prev) < 0:
                q.negate()
            quats.append(q); prev = q
        for i in range(3):
            set_curve(ob, ob, "location", fr, [p["loc"][i] for p in poses], index=i)
        for i in range(4):
            set_curve(ob, ob, "rotation_quaternion", fr, [q[i] for q in quats], index=i)
        set_curve(cd, cd, "lens", fr, [p["lens"] for p in poses])
        set_curve(cd, cd.dof, "focus_distance", fr, [p["focus"] for p in poses])
        set_curve(cd, cd.dof, "aperture_fstop", fr, [p["fstop"] for p in poses])
        ob.cycles.motion_steps = 3
        mk = scene.timeline_markers.new(shot.upper(), frame=base - PRE - 2)
        mk.camera = ob

    # ---- lighting cues (stepped keys on whole frames)
    frames, key_shot = [], []
    for shot, sd in SHOTS.items():
        for f in range(-PRE - 2, sd["n"] + POST + 2):
            frames.append(sd["base"] + f); key_shot.append((shot, f))
    for lamp in lamps:
        for mname, base_strength in lamp["mats"]:
            m = bpy.data.materials[mname]
            sock = m.node_tree.nodes["Emission"].inputs["Strength"]
            set_curve(m.node_tree, sock, "default_value", frames, [base_strength * lamp_level(s, lamp, f) for s, f in key_shot], interp="CONSTANT")
    strip = bpy.data.materials["LED Strip"]
    sock = strip.node_tree.nodes["Emission"].inputs["Strength"]
    s0 = sock.default_value
    set_curve(strip.node_tree, sock, "default_value", frames, [s0 * strip_level(s, f) for s, f in key_shot], interp="CONSTANT")
    set_curve(ice_nt, glow.outputs[0], "default_value", frames, [logo_glow(s, f) for s, f in key_shot], interp="CONSTANT")
    scene["cg_lamps"] = json.dumps([{k: v for k, v in l.items() if k != "mats"} for l in lamps])
    return dict(cams=cams, lamps=lamps, info=info, haze=haze, fill=fill)


# ----------------------------------------------------------------------------- render / export

def parse_frames(spec, shot):
    n = SHOTS[shot]["n"]
    if not spec:
        return list(range(-PRE, n + POST))
    if ":" in spec:
        p = [int(x) for x in spec.split(":")]
        return list(range(p[0], p[1] + 1, p[2] if len(p) > 2 else 1))
    return [int(x) for x in spec.split(",")]


def project(scene, cam, pts, W, H):
    """World points -> pixel coordinates (x right, y down) for the scene's current frame."""
    dg = bpy.context.evaluated_depsgraph_get()
    ce = cam.evaluated_get(dg)
    inv = ce.matrix_world.inverted()
    k = ce.data.lens / ce.data.sensor_width * W           # sensor fit horizontal
    out = []
    for p in pts:
        c = inv @ Vector(p)
        out.append([W / 2 + k * c.x / -c.z, H / 2 - k * c.y / -c.z])
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(res="1080x1920", samples="112", fmt="png16", haze=None)
    flags = set()
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--no-mb", "--no-dof", "--overwrite"):
            flags.add(a); i += 1
        elif a == "--set":
            k, v = argv[i + 1].split("="); CFG[k] = float(v); i += 2
        else:
            opt[a[2:]] = argv[i + 1]; i += 2
    scene = bpy.context.scene
    ctx = build(scene)
    enable_gpu(scene)
    r, cy = scene.render, scene.cycles
    W, H = [int(x) for x in opt["res"].split("x")]
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
    cy.samples = int(opt["samples"])
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = float(opt.get("threshold", 0.02))
    cy.adaptive_min_samples = max(16, int(cy.samples * 0.3))
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.denoising_prefilter = "ACCURATE"
    try:
        cy.denoising_use_gpu = True
    except Exception:
        pass
    r.use_motion_blur = "--no-mb" not in flags
    r.motion_blur_shutter = 0.5
    r.motion_blur_position = "CENTER"
    r.use_persistent_data = True
    r.film_transparent = False
    if "exposure" in opt:
        scene.view_settings.exposure = float(opt["exposure"])
    if "--no-dof" in flags:
        for c in ctx["cams"].values():
            c.data.dof.use_dof = False
    r.image_settings.color_management = "FOLLOW_SCENE"
    if opt["fmt"] == "jpg":
        r.image_settings.file_format = "JPEG"; r.image_settings.quality = 92; r.image_settings.color_mode = "RGB"; ext = "jpg"
    else:
        r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "16"; r.image_settings.compression = 15; ext = "png"

    if "save" in opt:
        r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "16"
        scene.frame_set(SHOTS["cg1"]["base"])
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt["save"]), compress=True)
        print("SAVED", opt["save"])

    if "check" in opt:
        clearance_report(scene, ctx, opt["check"])
    shot = opt.get("shot")
    if not shot:
        return
    sd = SHOTS[shot]
    cam = ctx["cams"][shot]
    frames = parse_frames(opt.get("frames"), shot)
    haze_on = (CFG["cg1_haze"] > 0 and shot == "cg1") if opt["haze"] is None else opt["haze"] == "1"
    ctx["haze"].hide_render = not haze_on
    if haze_on:
        cy.volume_bounces = 0
    print("SHOT %s frames %s..%s (%d) res %dx%d samples %d haze %s" % (shot, frames[0], frames[-1], len(frames), W, H, cy.samples, haze_on))

    if "track" in opt:
        sq = ctx["info"]["world_square"]
        fr = parse_frames(opt.get("trackframes"), shot)
        corners = []
        for f in fr:
            scene.frame_set(sd["base"] + f)
            corners.append([[round(v, 3) for v in p] for p in project(scene, cam, sq, 1080, 1920)])
        json.dump({"shot": shot, "fps": FPS, "resolution": [1080, 1920], "order": "TL,TR,BR,BL of the upright logo; x right, y down, pixels",
                   "frames": fr, "corners": corners, "world_square": sq,
                   "crop": {"files": ["logo_ice_crop.png", "logo_ice_mask.png"], "size_px": [ctx["info"]["square_px"][2] - ctx["info"]["square_px"][0], ctx["info"]["square_px"][3] - ctx["info"]["square_px"][1]],
                            "crop_rect_in_ice_lines_png": ctx["info"]["square_px"],
                            "corner_positions_in_crop_px": [[0, 0], [ctx["info"]["square_px"][2] - ctx["info"]["square_px"][0], 0], [ctx["info"]["square_px"][2] - ctx["info"]["square_px"][0], ctx["info"]["square_px"][3] - ctx["info"]["square_px"][1]], [0, ctx["info"]["square_px"][3] - ctx["info"]["square_px"][1]]],
                            "note": "the four corners are the outer corners of the full crop image (pixel edges, not pixel centres): corner-pin the whole 952x952 crop/mask to them"},
                   "camera": [dict(frame=f, **cam_dump(scene, cam, sd["base"] + f)) for f in fr]},
                  open(opt["track"], "w"), indent=0)
        print("TRACK", opt["track"], len(fr))

    if "out" not in opt:
        return
    os.makedirs(opt["out"], exist_ok=True)
    log_dir = os.path.join(os.path.dirname(os.path.abspath(opt["out"])), "render_logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "%s_%s_%d.json" % (os.path.basename(os.path.abspath(opt["out"])), time.strftime("%H%M%S"), os.getpid()))
    log = []
    for f in frames:
        path = os.path.join(opt["out"], "%s_%04d.%s" % (shot, f + 1000, ext))
        if os.path.exists(path) and "--overwrite" not in flags:
            continue
        scene.frame_set(sd["base"] + f)
        scene.camera = cam
        r.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        log.append(dict(frame=f, seconds=round(dt, 2)))
        print("RENDERED %s local %d in %.1f s" % (shot, f, dt), flush=True)
        json.dump(dict(shot=shot, samples=cy.samples, res=[W, H], haze=haze_on, frames=log), open(log_path, "w"))
    if log:
        print("AVERAGE %.2f s/frame over %d frames" % (sum(l["seconds"] for l in log) / len(log), len(log)))


def clearance_report(scene, ctx, path):
    """Distance from the camera to the nearest geometry along each path (0.25-frame steps)."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for o in scene.objects:
        if o.type != "MESH" or o.name in ("Haze",) or o.hide_render:
            continue
        trees.append((o.name, BVHTree.FromObject(o, dg), o.matrix_world.inverted(), o.matrix_world.copy()))
    rep = {}
    for shot, sd in SHOTS.items():
        worst = (1e9, None, None, None)
        zmin = 1e9
        rows = []
        for t in frange(-PRE - 0.25, sd["n"] + POST - 0.75, 0.25):
            p = POSE[shot](t)["loc"]
            zmin = min(zmin, p.z)
            best = (1e9, None)
            for name, tree, inv, mw in trees:
                loc, nor, idx, dist = tree.find_nearest(inv @ p)
                if loc is not None:
                    d = ((mw @ loc) - p).length
                    if d < best[0]:
                        best = (d, name)
            if best[0] < worst[0]:
                worst = (best[0], best[1], t, tuple(round(v, 3) for v in p))
            if abs(t - round(t)) < 1e-6 and int(round(t)) % 2 == 0:
                rows.append(dict(frame=int(round(t)), loc=[round(v, 3) for v in p], nearest=best[1], dist=round(best[0], 3)))
        rep[shot] = dict(min_clearance=round(worst[0], 3), nearest_object=worst[1], at_frame=worst[2], at_loc=worst[3], min_height=round(zmin, 3), samples=rows)
        print("CLEARANCE %s: min %.3f m to '%s' at local frame %s loc %s ; min height above ice %.3f" % (shot, worst[0], worst[1], worst[2], worst[3], zmin))
    json.dump(rep, open(path, "w"), indent=1)


def cam_dump(scene, cam, frame):
    scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    ce = cam.evaluated_get(dg)
    m = ce.matrix_world
    return dict(loc=[round(v, 4) for v in m.translation], fwd=[round(v, 4) for v in (m.to_3x3() @ Vector((0, 0, -1)))],
                up=[round(v, 4) for v in (m.to_3x3() @ Vector((0, 1, 0)))], lens=round(ce.data.lens, 3))


main()
