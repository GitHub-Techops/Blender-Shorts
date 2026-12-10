"""Video 2: 'Why Your Fingers Wrinkle In Water' - one build function per shot (frames from timeline.json)."""
import importlib
import math
import random

import bpy
from mathutils import Vector

from lib import anim, character, common, hand, room, skin, stage, xray
for _m in (anim, common, character, room, xray, hand, stage, skin):
    importlib.reload(_m)
from shots import knuckles as k1          # shared sets from video 1 (cutaway stage, x-ray hand, woman)
importlib.reload(k1)

WRINKLED = 0.1                             # fingertip wrinkle depth (Displace strength) when fully pruney


def macro_stage():
    k1.cutaway_stage(light_target=(0, 0, 0.8), light_scale=1.2)


def macro_camera(frames, d0=8.5, d1=7.0, z=0.9, look=(0, 0, 0.8), lens=50, x=0.0):
    cam, tgt = common.add_camera((x, -d0, z), look, lens=lens)
    cam.data.clip_start = 0.05
    anim.dolly(cam, tgt, (x, -d0, z), (x * 0.7, -d1, z * 0.9), 1, frames)
    return cam, tgt


def bubbles(n, area, frames, seed=3, z0=-3.0, z1=4.0):
    random.seed(seed)
    mat = skin.drop_mat("BubbleMat")
    for i in range(n):
        r = random.uniform(0.03, 0.09)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=r)
        b = bpy.context.active_object
        b.name = f"Bubble.{i}"
        bpy.ops.object.shade_smooth()
        xray.assign(b, mat)
        x, y = random.uniform(-area, area), random.uniform(-1.5, 1.5)
        start = random.uniform(-frames, frames * 0.5)
        anim.keys(b, "location", [(int(start), (x, y, z0)), (int(start + frames * 1.2), (x + 0.3, y, z1))])
        for fc in _fcurves(b):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _fcurves(obj):
    ad = obj.animation_data
    try:
        return [fc for layer in ad.action.layers for strip in layer.strips
                for fc in strip.channelbag(ad.action_slot).fcurves]
    except AttributeError:
        return list(ad.action.fcurves)


# ---------------------------------------------------------------- 1: hands into a bowl of water
def shot01(frames):
    """'When your hands stay in water for a few minutes,': three fingers plunge into a tank of water."""
    macro_stage()
    water = skin._principled("TankWater", (0.6, 0.85, 1.0), rough=0.04, transmission=1.0, ior=1.33)
    tank = skin._box("Tank", (9.0, 3.0, 6.0), (0, 0.6, -3.0), water)        # water surface at z = 0
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.6, 0.002))
    surf = bpy.context.active_object
    surf.name = "Surface"
    surf.scale = (9.0, 3.0, 1)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=120)
    bpy.ops.object.mode_set(mode="OBJECT")
    tex = bpy.data.textures.new("SplashRings", "WOOD")
    tex.wood_type = "RINGS"
    tex.noise_basis_2 = "SIN"
    tex.noise_scale = 0.12
    rip = surf.modifiers.new("Ripple", "DISPLACE")
    rip.texture = tex
    rip.texture_coords = "LOCAL"
    rip.strength = 0.0
    xray.assign(surf, water)
    f_in = int(frames * 0.35)
    for i, (x, top) in enumerate(((-1.0, 0.0), (0.0, 0.45), (1.0, 0.1))):
        f, disp = skin.fingertip(name=f"Finger.{i}", length=7.0)
        f.rotation_euler = (math.radians(180), 0, math.radians(20))          # pointing down
        anim.keys(f, "location", [(1, (x, 0.6, 5.6 + top)), (f_in, (x, 0.6, 0.2 + top)),
                                  (frames, (x, 0.6, -0.3 + top))])
    anim.keys(rip, "strength", [(f_in - 3, 0.0), (f_in + 2, 0.045), (frames, 0.012)])
    anim.keys(tex, "noise_scale", [(f_in, 0.08), (frames, 0.2)])
    mat = skin.drop_mat("BubbleMat")
    random.seed(5)
    for i in range(40):                                  # bubbles burst off the fingers as they go in
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=random.uniform(0.04, 0.12))
        b = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        xray.assign(b, mat)
        x = random.uniform(-1.6, 1.6)
        f0 = f_in + random.randint(-2, 8)
        anim.keys(b, "location", [(f0, (x, 0.2, random.uniform(-2.6, -0.8))),
                                  (f0 + 30, (x + random.uniform(-0.3, 0.3), 0.2, -0.05))])
        anim.keys(b, "scale", [(f0 - 1, (0.001, 0.001, 0.001)), (f0, (1, 1, 1)), (f0 + 29, (1, 1, 1)),
                               (f0 + 31, (0.001, 0.001, 0.001))])
    cam, tgt = common.add_camera((0.4, -14.0, 1.6), (0, 0.6, 0.6), lens=45)
    anim.dolly(cam, tgt, (0.5, -14.5, 1.8), (0.3, -12.0, 1.2), 1, frames)
    anim.shake(cam, f_in, f_in + 8, amount=0.03)


# ---------------------------------------------------------------- 2, 3: macro fingertip
def shot02(frames):
    """'your fingertips turn wrinkly,': time-lapse, the pad buckles into folds."""
    macro_stage()
    f, disp = skin.fingertip()
    anim.keys(disp, "strength", [(1, 0.0), (int(frames * 0.85), WRINKLED)])
    anim.keys(f, "rotation_euler", [(1, (0, 0, math.radians(-55))), (frames, (0, 0, math.radians(-38)))])
    macro_camera(frames, 8.0, 6.4)


def shot03(frames):
    """'but it's not because they're soaking up water.': drops land on the wrinkled tip and roll off."""
    macro_stage()
    f, disp = skin.fingertip()
    disp.strength = WRINKLED
    f.rotation_euler = (0, 0, math.radians(-45))
    mat = skin.drop_mat()
    random.seed(7)
    for i in range(7):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=random.uniform(0.12, 0.2))
        d = bpy.context.active_object
        d.name = f"Drop.{i}"
        bpy.ops.object.shade_smooth()
        xray.assign(d, mat)
        x = random.uniform(-0.6, 0.6)
        f0 = int(random.uniform(0, frames * 0.5))
        land = (x, -0.75, random.uniform(0.6, 1.4))
        anim.keys(d, "location", [(f0, (x, -1.2, 4.5)), (f0 + 8, land),
                                  (f0 + 30, (x * 1.6, -0.9, land[2] - 1.6))])
        anim.keys(d, "scale", [(f0 + 7, (1, 1, 1)), (f0 + 9, (1.25, 1.25, 0.7)), (f0 + 14, (1, 1, 1.1))])
    macro_camera(frames, 6.8, 6.0, z=1.0, look=(0, 0, 1.0))


# ---------------------------------------------------------------- 4, 6: x-ray hand nerves
def nerve_hand():
    pivot, skin_obj, bones, knuckle = k1.xray_hand_set()
    curves, wrist, tips, mat = skin.hand_nerves(bones)
    return pivot, bones, curves, wrist, tips, mat


def shot04(frames):
    """'This is actually your nerves at work,': yellow nerves light up along every finger."""
    pivot, bones, curves, wrist, tips, mat = nerve_hand()
    for c in curves:
        skin.grow(c, 3, int(frames * 0.6))
    cam, tgt = common.add_camera((0, -0.75, 1.03), (0, 0, 1.0), lens=50)
    anim.dolly(cam, tgt, (0, -0.75, 1.03), (0, -0.55, 1.02), 1, frames)
    anim.keys(pivot, "rotation_euler", [(1, (0, math.pi, math.radians(-15))), (frames, (0, math.pi, math.radians(8)))])


def shot06(frames):
    """'tells your body that your hands are wet.': a bright pulse races from a fingertip to the wrist."""
    pivot, bones, curves, wrist, tips, mat = nerve_hand()
    pulse_mat = xray.glow("PulseGlow", (1.0, 0.95, 0.6), strength=30.0, alpha=1.0)
    for i, c in enumerate(curves):            # one pulse per finger, slightly staggered, tip -> wrist
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.0045)
        p = bpy.context.active_object
        p.name = f"Pulse.{i}"
        xray.assign(p, pulse_mat)
        con = p.constraints.new("FOLLOW_PATH")
        con.target = c
        con.use_fixed_location = True
        f0 = 6 + i * 3
        p.constraints["Follow Path"].offset_factor = 1.0
        p.constraints["Follow Path"].keyframe_insert("offset_factor", frame=f0)
        p.constraints["Follow Path"].offset_factor = 0.0
        p.constraints["Follow Path"].keyframe_insert("offset_factor", frame=f0 + int(frames * 0.55))
    anim.socket_keys(mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"],
                     [(1, 3.0), (int(frames * 0.7), 8.0), (frames, 5.0)])
    cam, tgt = common.add_camera((0, -0.6, 1.0), (0, 0, 1.0), lens=50)
    anim.dolly(cam, tgt, (0.03, -0.6, 1.05), (0, -0.66, 0.95), 1, frames,
               target_start=(0.02, 0, 1.06), target_end=(0, 0, 0.93))
    pivot.rotation_euler = (0, math.pi, math.radians(4))


# ---------------------------------------------------------------- 5, 7, 8, 9: skin cross-section
def block_set(wrinkle=0.0):
    k1.cutaway_stage(light_target=(0, 0, -1.0), light_scale=1.6)
    b = skin.skin_block()
    b["wrinkles"].strength = wrinkle
    return b


def block_camera(frames, start, end, look=(0, 0, -0.9), lens=40):
    cam, tgt = common.add_camera(start, look, lens=lens)
    cam.data.clip_start = 0.05
    anim.dolly(cam, tgt, start, end, 1, frames)
    return cam


def shot05(frames):
    """'since water seeping into tiny sweat pores': blue water trickles down into the pores."""
    b = block_set()
    for i, (duct, drop) in enumerate(zip(b["ducts"], b["drops"])):
        f0 = 4 + i * 4
        anim.keys(duct, "scale", [(f0, (1, 1, 0.001)), (f0 + int(frames * 0.6), (1, 1, 1.3))])
        anim.keys(drop, "scale", [(f0, (1, 1, 0.6)), (f0 + int(frames * 0.6), (0.3, 0.3, 0.15))])
    block_camera(frames, (1.6, -7.0, 2.2), (1.1, -5.8, 1.5), look=(0, -1.2, -0.5))


def shot07(frames):
    """'These nerves then tell the blood vessels under the skin to shrink,': the nerve lights up, pulses."""
    b = block_set()
    for duct in b["ducts"]:
        duct.scale = (1, 1, 1.3)
    for drop in b["drops"]:
        drop.hide_render = True
    anim.socket_keys(skin.emission_socket(b["nerve_mat"]), [(1, 0.6), (int(frames * 0.3), 9.0), (frames, 6.0)])
    pulse_mat = xray.glow("BlockPulse", (1.0, 0.95, 0.6), strength=25.0, alpha=1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.16)
    p = bpy.context.active_object
    xray.assign(p, pulse_mat)
    con = p.constraints.new("FOLLOW_PATH")
    con.target = b["nerve"]
    con.use_fixed_location = True
    for f, v in ((int(frames * 0.15), 0.0), (int(frames * 0.6), 1.0)):
        con.offset_factor = v
        con.keyframe_insert("offset_factor", frame=f)
    block_camera(frames, (0.0, -9.5, 0.2), (0.0, -7.8, -0.2), look=(0, 0, -1.0))


def shot08(frames):
    """'and as they lose volume,': the red vessels squeeze thinner."""
    b = block_set()
    for duct in b["ducts"]:
        duct.scale = (1, 1, 1.3)
    for drop in b["drops"]:
        drop.hide_render = True
    skin.emission_socket(b["nerve_mat"]).default_value = 5.0
    skin.shrink_tube(b["vessels"][0], [(1, 0.2), (int(frames * 0.85), 0.085)])
    skin.shrink_tube(b["vessels"][1], [(1, 0.17), (int(frames * 0.85), 0.07)])
    block_camera(frames, (-1.0, -6.0, -0.7), (-0.8, -5.0, -0.8), look=(-0.4, 0, -1.0))


def shot09(frames):
    """'the skin on top collapses into folds.': the surface sinks and buckles into wrinkles."""
    b = block_set()
    for duct in b["ducts"]:
        duct.scale = (1, 1, 1.3)
    for drop in b["drops"]:
        drop.hide_render = True
    for v, r in zip(b["vessels"], (0.085, 0.07)):
        v.data.bevel_depth = r
    anim.keys(b["wrinkles"], "strength", [(1, 0.0), (int(frames * 0.75), 0.18)])
    for p in b["pores"]:
        p.hide_render = True
    block_camera(frames, (2.8, -7.5, 3.4), (2.2, -6.4, 2.6), look=(0, 0, -0.6))


# ---------------------------------------------------------------- 10, 11: nerve vs damaged nerve
def two_fingers(frames, wrinkle_end_frame):
    macro_stage()
    out = []
    for x, healthy in ((-1.15, True), (1.15, False)):
        f, disp = skin.fingertip(name="Healthy" if healthy else "Damaged")
        f.location = (x, 0, 0)
        f.scale = (0.85, 0.85, 0.85)
        f.rotation_euler = (0, 0, math.radians(-30))
        nerve_mat = skin._principled("NerveIn" + str(healthy), skin.NERVE if healthy else (0.35, 0.35, 0.35),
                                     rough=0.4, emit=5.0 if healthy else 0.0)
        if healthy:
            pts = [(x, -0.4, -4.5), (x, -0.45, -2.8), (x, -0.5, -1.6)]
            anim.keys(disp, "strength", [(1, 0.0), (wrinkle_end_frame, WRINKLED)])
            skin._tube("NerveIn.ok", pts, 0.09, nerve_mat)
        else:
            skin._tube("NerveIn.cut1", [(x, -0.4, -4.5), (x, -0.45, -3.3)], 0.09, nerve_mat)
            skin._tube("NerveIn.cut2", [(x + 0.08, -0.45, -2.9), (x, -0.5, -1.6)], 0.09, nerve_mat)
        out.append((f, disp))
    bubbles(30, 3.2, frames)
    return out


def shot10(frames):
    """'This is why a finger with a damaged nerve stays completely smooth,'."""
    two_fingers(frames, int(frames * 0.6))
    macro_camera(frames, 11.5, 10.0, z=0.0, look=(0, 0, -0.2), lens=45)


def shot11(frames):
    """'no matter how long it's in water.': time-lapse, the damaged-nerve finger never changes."""
    (h, hd), (d, dd) = two_fingers(frames, 2)
    macro_camera(frames, 9.0, 6.8, z=0.4, look=(0.9, 0, 0.3), x=1.4)


# ---------------------------------------------------------------- 12, 13: grip
def shot12(frames):
    """'Well, scientists think the wrinkles work like tire treads,': fingertip next to a rolling tyre."""
    macro_stage()
    f, disp = skin.fingertip()
    disp.strength = WRINKLED
    f.location = (-1.3, 0, 0)
    f.rotation_euler = (0, 0, math.radians(-10))
    hub = skin.tyre()
    hub.location = (1.6, 0.4, 0.2)
    anim.keys(hub, "rotation_euler", [(1, (0, 0, 0)), (frames, (math.radians(-140), 0, 0))])
    for fc in _fcurves(hub):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    macro_camera(frames, 11.0, 9.5, z=0.6, look=(0.15, 0, 0.3), lens=45)


def shot13(frames):
    """'pushing water away so you can grip wet things without slipping.': the tip presses on wet glass."""
    macro_stage()
    glass = skin._principled("PaneGlass", (0.9, 0.96, 1.0), rough=0.03, transmission=1.0, ior=1.5)
    pane = skin._box("Pane", (7.0, 4.0, 0.12), (0, 0.4, -0.06), glass)
    f, disp = skin.fingertip()
    disp.strength = WRINKLED
    f.rotation_euler = (math.radians(90), 0, math.radians(90))        # pad down, finger points +X
    f_touch = int(frames * 0.35)
    anim.keys(f, "location", [(1, (-1.2, 0.4, 2.2)), (f_touch, (-1.2, 0.4, 0.72)), (frames, (-1.2, 0.4, 0.66))])
    mat = skin.drop_mat()
    random.seed(11)
    for i in range(14):
        a = 2 * math.pi * i / 14 + random.uniform(-0.2, 0.2)
        r0 = random.uniform(0.3, 0.9)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=random.uniform(0.07, 0.14))
        d = bpy.context.active_object
        d.name = f"GlassDrop.{i}"
        d.scale = (1, 1, 0.45)
        bpy.ops.object.shade_smooth()
        xray.assign(d, mat)
        c = Vector((-0.4, 0.4, 0.04))
        p0 = c + Vector((math.cos(a) * r0 * 1.6, math.sin(a) * r0, 0))
        p1 = c + Vector((math.cos(a) * (r0 + 1.2) * 1.6, math.sin(a) * (r0 + 0.9), 0))
        anim.keys(d, "location", [(f_touch - 2, tuple(p0)), (f_touch + 14, tuple(p1))])
    macro_camera(frames, 7.8, 6.6, z=2.4, look=(-0.5, 0.4, 0.4), lens=45)


SHOTS = {1: shot01, 2: shot02, 3: shot03, 4: shot04, 5: shot05, 6: shot06, 7: shot07, 8: shot08, 9: shot09,
         10: shot10, 11: shot11, 12: shot12, 13: shot13}


def build(n, frames, quality="final"):
    k1.clear()
    common.setup_render("CYCLES", samples=48)
    SHOTS[n](frames)
    anim.shot_render_settings(frames, quality=quality)
