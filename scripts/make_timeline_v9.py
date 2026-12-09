"""make_timeline_v9.py out.json hero_matte.mov

Everything After Effects adds on top of the shots in v9: which transition sits on which cut, flashes, shakes, the look.
Bars of the drop: 458 515 572 629 686 744 801 858. The big moves sit on bar lines, small accents on some hats in between,
the rest stay hard cuts (a move on every single cut would turn into noise).
"""
import json, os, subprocess, sys
import numpy as np

out, hero_matte = sys.argv[1], sys.argv[2]

look = {"sh": [-7, 1, 9], "mid": [0, 0, 0], "hi": [5, 1, -6], "in_black": 0.012, "in_white": 1.0, "gamma": 0.94, "contrast": 12,
        "vibrance": 14, "saturation": 0, "sharpen": 35, "sharpen_radius": 1.1, "vignette": 22, "vignette_angle": 45, "grain": 3.2,
        "flash_gain": 0.24, "flash_glow": 0.35, "flash_glow_threshold": 88, "flash_glow_radius": 110, "flash_white": 11, "flash_decay": 1.7,
        "bw_brightness": -4, "bw_contrast": 28, "bw_glow": 0.55, "bw_glow_threshold": 62, "bw_glow_radius": 70}

flashes = [dict(f=f, len=5, stops=0.9) for f in (58, 115, 172, 230, 287, 344)]
flashes += [dict(f=144, len=6, stops=0.35)]                # the crest ignites (cg2): the rink catches its light
flashes += [dict(f=30, len=6, stops=0.6), dict(f=372, len=6, stops=0.6)]   # second trumpet hits inside cg1 / cg3 (lamps strike, light pulse)
flashes += [dict(f=458, len=7, stops=2.8), dict(f=515, len=6, stops=1.4), dict(f=615, len=6, stops=1.8), dict(f=636, len=5, stops=2.4),
            dict(f=686, len=5, stops=1.2), dict(f=801, len=5, stops=1.2), dict(f=858, len=6, stops=1.4), dict(f=886, len=6, stops=2.2),
            dict(f=901, len=7, stops=2.6)]
shakes = [dict(f=458, len=10, zoom=0.06), dict(f=515, len=6, zoom=0.022), dict(f=615, len=8, zoom=0.04), dict(f=636, len=9, zoom=0.05),
          dict(f=686, len=6, zoom=0.022), dict(f=746, len=7, zoom=0.03), dict(f=801, len=6, zoom=0.022), dict(f=844, len=6, zoom=0.022),
          dict(f=858, len=6, zoom=0.022), dict(f=886, len=8, zoom=0.04), dict(f=901, len=10, zoom=0.05)]

T = lambda f, type, **kw: dict(f=f, type=type, **kw)
trans = [
    T(465, "punch", amt=9, len=5),
    T(472, "rgb", amt=14, len=4, punch=5),
    T(487, "zoom", dir=1, pre=4, post=5),                 # into the #86 ramp (it starts fast)
    T(515, "warp", pre=4, post=5),                        # bar 2
    # 522: hard cut
    T(537, "slide", dir=1, pre=3, post=3),
    T(544, "glitch", len=3, amt=70),
    # 551 - 572: panels
    T(572, "spin", dir=1, pre=3, post=4),                 # bar 3
    T(587, "stretch", dir=1, pre=3, post=3),
    T(594, "punch", amt=6, len=5),                        # small: the luma fade 7 frames later is the move
    T(601, "lumafade", shot="s594", len=6, op_curve=1.0), # bass gap: the ice lets go first (faster overall fade: fewer ghosts)
    # 615: the bass comes back on a flash and a shake (no extra gimmick)
    T(629, "zoomblur", pre=4, post=3),                    # bar 4, into the hit
    T(636, "rgb", amt=20, len=5),                         # contact
    T(651, "slide", dir=-1, pre=3, post=3),
    T(658, "punch", amt=8, len=5),
    T(686, "zoom", dir=-1, pre=3, post=4),                # bar 5, out of the strobe
    T(701, "glitch", len=3, amt=70),
    T(715, "slide", dir=1, pre=3, post=4),                # into the ramp
    # 744: body wipe (bar 6)
    T(751, "punch", amt=8, len=5),
    T(765, "slide", dir=-1, pre=3, post=3),
    T(772, "rgb", amt=12, len=4, punch=5),
    # 786: hard cut
    T(801, "spin", dir=-1, pre=4, post=4),                # bar 7
    # 815: hard cut (a stretch here only smeared white ice)
    # 822: hard cut, so the luma fade into the bass gap lands
    T(829, "lumafade", shot="s822", len=6),               # second bass gap, black and white
    T(844, "invert", len=1),
    T(858, "zoom", dir=1, pre=3, post=4),                 # bar 8, velocity cuts
    T(872, "slide", dir=1, pre=3, post=3),
    T(886, "warp", pre=3, post=5),                        # the goal
    T(901, "zoomblur", pre=3, post=4),                    # the scorer
]

# hero player: where he is in every frame (centre of the Premiere Object Mask matte), smoothed
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", hero_matte, "-vf", "alphaextract,scale=270:480", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                     capture_output=True).stdout
a = np.frombuffer(raw, np.uint8).reshape(-1, 480, 270) > 128
cen = np.array([[np.nonzero(m)[1].mean() * 4, np.nonzero(m)[0].mean() * 4] for m in a])
k = np.ones(7) / 7
pad = np.pad(cen, ((3, 3), (0, 0)), mode="edge")
cen = np.stack([np.convolve(pad[:, i], k, mode="valid") for i in (0, 1)], axis=1)
# The matte was made on the v8 picture, which sits one source frame (1/60 s) earlier than the v9 clip: matte frame k + 1
# belongs to timeline frame 601 + k. The cut-out player is only used during the bass gap (601 - 615).
# Contra-zoom: the rink pushes in while the player eases back, and both meet exactly on the bass hit at 615.
hero = dict(shot="s601", f0=601, f1=615, hit=615, matte=hero_matte.replace(chr(92), "/"), matte_first=600, choke=1.5,
            centers=[[round(x, 1), round(y, 1)] for x, y in cen[1:]],
            bg_keys=[[601, 100], [615, 102], [629, 105.5]], fg_keys=[[601, 106.5], [615, 102]],
            bg_desat=100, bg_stops=-0.55, bg_blur=7)

# panels: three backs, one per strip, each strip opening on a hat. Every player is kept in the middle of his strip
# (red-jersey centroid per frame, track_red.py). first = frame of the shot's clip that plays when the strip opens.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import track_red
pdir = os.path.join(os.path.dirname(os.path.abspath(out)), "v9", "plates")
strips = []
for shot, on, first, seed, scale in (("s558", 551, 0, (820, 640), 1.04), ("s565", 558, 8, (380, 470), 1.0), ("s551", 565, 8, (432, 860), 1.06)):
    n = 572 - on + 1
    strips.append(dict(shot=shot, on=on, first=first, scale=100 * scale, track=track_red.track(os.path.join(pdir, shot + ".mov"), first, n, seed)))
panels = dict(f0=551, f1=572, slant=230, gap=14, push=4, drift=0.03, shutter=220, close=567, close_len=2, close_gap=-6, strips=strips)
wipe = dict(shot="wipe", matte="../edit/v9/mattes/wipe_matte.mov", choke=0, soften=14, luma=False)

# crest ignite on cg2: the mask paths come from After Effects' Auto-trace of logo_ice_mask.png (ae9/crest_masks.json, crop
# pixels); every frame they are mapped onto the ice through the Blender camera track (cg2_track.json: corners of the
# crop square in comp pixels, TL TR BR BL), so the Saber outline sits on the crest through the camera move.
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
crest = None
cm, ct = os.path.join(root, "ae9", "crest_masks.json"), os.path.join(root, "blender", "out", "cg2_track.json")
if os.path.exists(cm) and os.path.exists(ct):
    import cv2
    masks, trk = json.load(open(cm)), json.load(open(ct))
    def area(m):
        v = np.array(m["vertices"]); return 0.5 * abs(np.dot(v[:, 0], np.roll(v[:, 1], 1)) - np.dot(v[:, 1], np.roll(v[:, 0], 1)))
    masks = [m for m in masks if len(m["vertices"]) > 2 and area(m) > 952 * 952 * 0.004]       # no specks
    sz = trk["crop"]["size_px"][0]
    src = np.float32([[0, 0], [sz, 0], [sz, sz], [0, sz]])
    T0 = 115                                                     # track frame 0 = first frame of the cg2 slot
    frames = []
    for k, cor in zip(trk["frames"], trk["corners"]):
        Hm = cv2.getPerspectiveTransform(src, np.float32(cor))
        mp = lambda P: cv2.perspectiveTransform(np.float32(P).reshape(-1, 1, 2), Hm).reshape(-1, 2)
        fm = []
        for m in masks:
            v = np.array(m["vertices"], np.float32)
            V, I, O = mp(v), mp(v + np.array(m["inTangents"], np.float32)), mp(v + np.array(m["outTangents"], np.float32))
            fm.append(dict(v=np.round(V, 2).tolist(), i=np.round(I - V, 2).tolist(), o=np.round(O - V, 2).tolist(), c=bool(m["closed"])))
        frames.append(dict(f=T0 + k, masks=fm))
    # cg2 local 21-26 is the lights-down whip (heavy rotational blur): the outline zips on over local 27-28 and is
    # complete and ignites on local 29 = timeline 144, the trumpet hit (the crest's own emission peaks there too)
    crest = dict(frames=frames, write0=142, hit=144, out=172, red=[0.784, 0.059, 0.180], gold=[0.725, 0.592, 0.353],
                 core=1.4, glow=28, glow_hit=55, decay=8, spread=0.26, flicker=14, gold_glow=14, comet=30)
    print("crest:", len(masks), "traced masks,", len(frames), "frames")

json.dump(dict(look=look, flashes=flashes, shakes=shakes, bw=[[829, 844]], dims=[], fade_out=21, strobe_step=2, ramp_shutter=180,
               shake_shutter=180, trans=trans, hero=hero, panels=panels, wipe=wipe, crest=crest,
               cg_dim=[dict(shot="cg2", f0=136, f1=172, stops=-1.3, y1=640, feather=520)],
               cg_grade=[dict(f0=0, f1=28, sat=-45)],
               cg3_hold=dict(shot="cg3", f0=366, f1=400, push=4.5, hats=[372, 380, 387, 394], glow_threshold=92, glow_radius=60,
                             glow_base=0.15, glow_pulse=0.35, stops=0.07)), open(out, "w"), indent=1)   # cg1 before the lamps strike: less electric blue
print(len(trans), "transitions,", len(flashes), "flashes,", len(shakes), "shakes")
