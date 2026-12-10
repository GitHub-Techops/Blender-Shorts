"""Video 8: 'What Happens When You Get A Bruise' (frames from timeline.json).

Built for speed from the fever kit (2026-12-10): light-blue stage, face grade, the man, x-ray body, glow blobs,
skin block, white cell; 12 shots. Shots 8-9 are hybrid (director builds env_cellular + cells, this adds acting).
Bruise colours are skin flushes (multiply) around one spot on his left forearm, held still while it shows.
"""
import json
import math
import os
import random

import bpy
from mathutils import Vector

from lib import anim, character, common, config, director, fx, motion, room, skin
from shots import fever as fv

ROOT = common.ROOT
VDIR = os.path.join(ROOT, "videos", "bruise")
SCRIPT = json.load(open(os.path.join(VDIR, "script.json"), encoding="utf-8"))
MANIFEST = director.flat_shots(SCRIPT)
FPS = config.output()["fps"]

PURPLE = (0.30, 0.10, 0.42)
GREEN = (0.55, 0.70, 0.30)
YELLOW = (0.95, 0.80, 0.35)
BLOOD = (0.35, 0.0, 0.02)
ARROW = config.color("arrow_yellow")
PAIN = {"browDownLeft": 0.8, "browDownRight": 0.8, "eyeSquintLeft": 0.9, "eyeSquintRight": 0.9,
        "eyeBlinkLeft": 0.6, "eyeBlinkRight": 0.6, "mouthStretchLeft": 0.6, "mouthStretchRight": 0.6, "jawOpen": 0.1}
CALM = {k: 0.0 for k in PAIN}


def word_frame(n, word, occurrence=1):
    """Frame (1-based, within shot n) where `word` starts in the aligned voice."""
    tl = json.load(open(os.path.join(VDIR, "timeline.json"), encoding="utf-8"))
    s = next(x for x in tl["shots"] if x["shot"] == n)
    k = 0
    for w in tl["words"]:
        if s["start"] - 1e-3 <= w["start"] < s["end"] and w["word"].strip(".,!?:").lower() == word.lower():
            k += 1
            if k == occurrence:
                return max(1, round((w["start"] - s["start"]) * FPS) + 1)
    raise KeyError(f"word '{word}' not in shot {n}")


# ================================================================ the man and his forearm
def man_with_forearm(face=True, xray_shell=False):
    """The man (facing -Y, his left = +X) holding his left forearm across his belly to look at it.
    Returns body, rig, eye centre, bruise spot (on the skin, camera side), forearm axis (unit, elbow->wrist)."""
    body, rig, eye = fv.the_man(face=face)
    if xray_shell:
        fv.xray_body(body, rig)
    sh = room.bone_world(rig, "upperarm01.L")
    wrist = Vector((0.02, sh.y - 0.33, sh.z - 0.34))
    character.arm_ik(rig, "L", wrist, pole=sh + Vector((0.5, 0.25, -0.45)), pole_angle=90)
    bpy.context.view_layer.update()
    a = room.bone_world(rig, "lowerarm01.L")
    b = room.bone_world(rig, "wrist.L")
    axis = (b - a).normalized()
    mid = a.lerp(b, 0.5)
    spot = skin_point(body, mid + Vector((0, -0.10, 0.07)))
    return body, rig, eye, spot, axis


def skin_point(body, probe):
    """Closest point on the posed skin to a probe point (world)."""
    be = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    ok, loc, _, _ = be.closest_point_on_mesh(body.matrix_world.inverted() @ probe)
    return body.matrix_world @ loc if ok else probe


def grab_forearm(rig, spot, f0, f1):
    """His right hand moves from his side onto the bruise spot (f0 -> f1) and holds it."""
    sh = room.bone_world(rig, "upperarm01.R")
    rest = sh + Vector((-0.06, -0.12, -0.55))
    hold = spot + Vector((-0.03, -0.035, 0.03))
    t = character.arm_ik(rig, "R", rest, pole=sh + Vector((-0.5, 0.2, -0.4)), pole_angle=90)
    anim.keys(t, "location", [(1, tuple(rest)), (f0, tuple(rest)), (f1, tuple(hold))])
    character.curl_fingers(rig, "R", 10, frame=f0)
    character.curl_fingers(rig, "R", 45, frame=f1)


def forearm_camera(frames, spot, axis, dist=0.24, glide=0.05, lens=50):
    """Extreme close-up on the forearm skin, gliding along the arm (towards the wrist)."""
    side = axis.cross(Vector((0, 0, 1))).normalized()
    if side.y > 0:
        side = -side                                    # camera on the -Y (front) side
    view = (side + Vector((0, 0, 0.45))).normalized()
    s = spot - axis * glide
    e = spot + axis * glide
    return fv.cam_line(frames, s + view * dist, e + view * dist * 0.9, s, look_end=e, lens=lens)


def bruise_colors(body, spot, keys, radius=0.055):
    """keys: [(color, on, peak, off_or_None, strength)] -> one flush each (they multiply)."""
    for col, on, peak, off, k in keys:
        fx.skin_flush(body, spot, radius, on, peak, f_off=off, color=col, strength=k)


# ================================================================ skin block (fever shot 11 set)
def block(frames):
    fv.light_blue_stage((0, 0, -1.0), scale=1.6, floor_z=-6.0)
    b = skin.skin_block()
    for o in b["ducts"] + b["drops"]:
        o.hide_render = True
    return b


def block_cam(frames, start=(-1.0, -6.0, -0.7), end=(-0.8, -5.0, -0.8), look=(-0.4, 0, -1.0), look_end=None):
    cam, tgt = fv.cam_line(frames, start, end, look, look_end=look_end, lens=40, clip=0.05)
    return cam


def vessel_point(b, x=-0.5):
    """A point on the first vessel's axis near world x (the break)."""
    v = b["vessels"][0]
    sp = v.data.splines[0]
    pts = [v.matrix_world @ (p.co.xyz if hasattr(p, "co") and len(p.co) == 4 else p.co) for p in
           (sp.points if len(sp.points) else sp.bezier_points)]
    return min(pts, key=lambda p: abs(p.x - x)) if pts else Vector((x, 0, -1.0))


def leak(b, f0, f1, n=70, seed=3, settled=False):
    """Dark blood beads flow out of the vessel break into the layers around it (or sit there, settled)."""
    rnd = random.Random(seed)
    src = vessel_point(b)
    mat = skin._principled("Blood", BLOOD, rough=0.3, sss=0.2, coat=0.6, emit=0.05)
    beads = []
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.25, 1.1) ** 0.8
        end = src + Vector((math.cos(a) * r * 1.3, rnd.uniform(-0.5, 0.3), math.sin(a) * r * 0.45))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.035, 0.07), segments=16, ring_count=8,
                                             location=tuple(end if settled else src))
        o = bpy.context.active_object
        o.name = f"Leak{i}"
        bpy.ops.object.shade_smooth()
        o.data.materials.append(mat)
        if not settled:
            s = f0 + int((f1 - f0) * 0.6 * i / n)
            anim.keys(o, "scale", [(max(1, s - 1), (0.01, 0.01, 0.01)), (s + 2, (1, 1, 1))])
            anim.keys(o, "location", [(s, tuple(src)), (min(f1, s + int((f1 - f0) * 0.4)) + 1, tuple(end))])
        beads.append(o)
    return beads, src


def glass_cube(name, size, location):
    bpy.ops.mesh.primitive_cube_add(size=size, location=tuple(location))
    c = bpy.context.active_object
    c.name = name
    bev = c.modifiers.new("Bevel", "BEVEL")
    bev.width = size * 0.12
    bev.segments = 4
    bpy.ops.object.shade_smooth()
    c.data.materials.append(skin._principled(name + ".mat", (0.85, 0.95, 1.0), rough=0.06, transmission=1.0,
                                             ior=1.31, coat=1.0, emit=0.05))
    return c


# ================================================================ 1-3: hook
def shot01(frames, shot):
    """'When you bang your arm on something hard,': he winces and grabs his forearm; a pain burst pops."""
    body, rig, eye, spot, axis = man_with_forearm()
    fv.light_blue_stage(eye, scale=0.45)
    fv.face_grade()
    fb = word_frame(1, "bang")
    grab_forearm(rig, spot, fb, fb + 6)
    character.face_keys(body, [(1, CALM), (fb, CALM), (fb + 4, PAIN), (frames, {**PAIN, "jawOpen": 0.05})])
    fx.pain_burst("Ouch", tuple(spot + Vector((0.04, -0.06, 0.05))), radius=0.05, f0=fb, beats=(),
                  facing=(0, -1, 0.3))
    look = eye.lerp(spot, 0.5)
    fv.face_light(eye, offset=(0.3, -0.6, 0.25))
    cam, _ = fv.cam_line(frames, look + Vector((0.25, -1.25, 0.05)), look + Vector((0.2, -1.05, 0.03)), look, lens=50)
    anim.shake(cam, fb, fb + 8, amount=0.006)


def shot02(frames, shot):
    """'the skin doesn't even break,': ECU, the camera glides along his smooth, unbroken forearm skin."""
    body, rig, eye, spot, axis = man_with_forearm(face=False)
    fv.light_blue_stage(spot, scale=0.3)
    fv.face_grade()
    fv.face_light(spot, offset=(0.15, -0.3, 0.25))
    forearm_camera(frames, spot, axis)


def shot03(frames, shot):
    """'but soon a dark purple patch shows up.': the purple patch spreads under the skin."""
    body, rig, eye, spot, axis = man_with_forearm(face=False)
    fv.light_blue_stage(spot, scale=0.3)
    fv.face_grade()
    fv.face_light(spot, offset=(0.15, -0.3, 0.25))
    fp = word_frame(3, "purple")
    bruise_colors(body, spot, [(PURPLE, max(2, fp - 10), fp + 14, None, 0.95)])
    bruise_colors(body, spot, [((0.6, 0.15, 0.25), max(2, fp - 14), fp + 4, None, 0.5)], radius=0.075)
    forearm_camera(frames, spot, axis, dist=0.28, glide=0.02)


# ================================================================ 4-6: under the skin
def shot04(frames, shot):
    """'the hit crushed tiny blood vessels,': arrows slam down, a pain burst on the vessel, which pinches."""
    b = block(frames)
    fc = word_frame(4, "crushed")
    p = vessel_point(b)
    fx.chevron_row("Hit", tuple(p + Vector((0, -0.6, 1.45))), (0, 0, -1), n=3, size=0.3, gap=0.28, color=ARROW,
                   f0=max(1, fc - 8), frames=frames, period=10)
    fx.pain_burst("Crush", tuple(p + Vector((0, -0.45, 0.05))), radius=0.35, f0=fc, beats=(fc + 8,),
                  facing=(0, -1, 0))
    skin.shrink_tube(b["vessels"][0], [(1, 0.2), (fc, 0.2), (fc + 4, 0.12), (fc + 14, 0.17)])
    cam = block_cam(frames, start=(-0.6, -6.2, -0.4), end=(-0.55, -5.3, -0.5), look=(-0.5, 0, -0.9))
    anim.shake(cam, fc, fc + 8, amount=0.03)


def shot05(frames, shot):
    """'and blood started leaking out into the tissue around them.': dark beads stream out and spread."""
    b = block(frames)
    fl = word_frame(5, "leaking")
    leak(b, max(1, fl - 6), frames)
    block_cam(frames, start=(-0.6, -5.4, -0.5), end=(-0.55, -4.6, -0.6), look=(-0.5, 0, -1.0))


def shot06(frames, shot):
    """'Your body quickly plugs the holes,': glowing plugs pop into the break; the leak has stopped."""
    b = block(frames)
    beads, src = leak(b, 1, 2, settled=True)
    fp = word_frame(6, "plugs")
    for i, off in enumerate((Vector((-0.12, -0.17, 0.05)), Vector((0.1, -0.18, -0.04)), Vector((0.0, -0.2, 0.12)))):
        o, _ = fv.glow_blob(f"Plug{i}", src + off, (0.07, 0.05, 0.06), (1.0, 0.85, 0.25), [(1, 6.0), (frames, 6.0)],
                            alpha=1.0)
        motion.scale_pop(o, fp + i * 4, fp + i * 4 + 8, overshoot=0.3)
    block_cam(frames, start=(-0.5, -3.4, -0.75), end=(-0.5, -2.8, -0.8), look=src)


# ================================================================ 7: x-ray arm
def shot07(frames, shot):
    """'...is now trapped under your skin, and that's the bruise you see.': x-ray arm, a purple pool inside."""
    body, rig, eye, spot, axis = man_with_forearm(face=False, xray_shell=True)
    inside = spot + (Vector((0, 0.02, -0.02)))
    pool, mat = fv.glow_blob("Pool", inside, (0.05, 0.03, 0.03), PURPLE, [(1, 1.2), (frames, 2.0)], alpha=0.9)
    pool.rotation_mode = "QUATERNION"
    pool.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(axis)
    pool.scale = (0.03, 0.025, 0.06)
    ft = word_frame(7, "trapped")
    motion.scale_pop(pool, ft - 4, ft + 8, overshoot=0.15, start=0.4)
    look = spot + Vector((-0.02, 0, 0.06))
    fv.light_blue_stage(look, scale=0.5, floor_z=0.0)
    fv.cam_line(frames, look + Vector((0.08, -0.62, 0.12)), look + Vector((0.05, -0.48, 0.09)), look, lens=50)


# ================================================================ 8-9: cleanup cells (hybrid)
def shot08(frames, shot):
    """'Then cleanup cells move in and start eating it.': the white cell glides to a red cell and swallows it."""
    director.build_shot(shot, frames, script=SCRIPT)
    wbc, rbc = bpy.data.objects["wbc"], bpy.data.objects["rbc"]
    fe = word_frame(8, "eating")
    bpy.context.scene.frame_set(1)
    target = rbc.location.copy()
    motion.move(wbc, 2, fe + 4, offset=tuple((target - wbc.location) * 0.85), easing="in_out")
    motion.move(rbc, fe, fe + 14, offset=(0, 0, 0.03), easing="in")
    anim.keys(rbc, "scale", [(fe, tuple(rbc.scale)), (fe + 14, (0.05, 0.05, 0.05))])
    motion.pulse(wbc, fe + 12, frames, bpm=90, amount=0.05)


def shot09(frames, shot):
    """'...it turns green, and then yellow.': pigment beads inside the white cell turn red -> green -> yellow."""
    director.build_shot(shot, frames, script=SCRIPT)
    wbc = bpy.data.objects["wbc"]
    bpy.context.view_layer.update()
    pts = [wbc.matrix_world @ Vector(c) for c in wbc.bound_box]
    cen = sum(pts, Vector()) / 8
    R = (pts[6] - pts[0]).length / 2 / 1.73
    fg, fy = word_frame(9, "green"), word_frame(9, "yellow")
    rnd = random.Random(5)
    for i in range(7):
        p = cen + Vector((rnd.uniform(-1, 1), -0.6 - rnd.uniform(0, 0.25), rnd.uniform(-1, 1) * 0.8)) * R * 0.45
        o, mat = fv.glow_blob(f"Pigment{i}", p, (R * 0.12,) * 3, (0.85, 0.05, 0.05), [(1, 3.0), (frames, 3.0)],
                              alpha=1.0)
        em = next(nd for nd in mat.node_tree.nodes if nd.type == "EMISSION")
        anim.socket_keys(em.inputs["Color"], [(fg - 4, (0.85, 0.05, 0.05, 1)), (fg + 6, (0.2, 0.85, 0.2, 1)),
                                              (fy - 4, (0.2, 0.85, 0.2, 1)), (fy + 6, (1.0, 0.85, 0.1, 1))])
        o.parent = wbc
        o.matrix_parent_inverse = wbc.matrix_world.inverted()
        motion.hover(o, 1, frames, amplitude=R * 0.03, period=30 + i * 3)


# ================================================================ 10: colours fade over two weeks
def shot10(frames, shot):
    """'That's why an old bruise changes color before it fades away, usually in about two weeks.'"""
    body, rig, eye, spot, axis = man_with_forearm(face=False)
    fv.light_blue_stage(spot, scale=0.3)
    fv.face_grade()
    fv.face_light(spot, offset=(0.15, -0.3, 0.25))
    fc = word_frame(10, "color")
    ff = word_frame(10, "fades")
    fw = word_frame(10, "weeks")
    g0, y0 = fc, fc + (ff - fc) // 2
    bruise_colors(body, spot, [
        (PURPLE, -3, 1, g0 + 8, 0.95),
        (GREEN, g0, g0 + 8, y0 + 8, 0.85),
        (YELLOW, y0, y0 + 8, fw, 0.7),
    ])
    days = [1, 3, 5, 8, 11, 14]
    fr = [1] + [g0 + round((fw - g0) * i / 5) for i in range(1, 6)]
    side = axis.cross(Vector((0, 0, 1))).normalized()
    if side.y > 0:
        side = -side
    view = (side + Vector((0, 0, 0.45))).normalized()
    label = spot + view * 0.06 + Vector((0, 0, 0.07))
    objs = fx.count_up("Day", days, fr, tuple(label), size=0.028, colors=[ARROW] * 6, strength=3.0,
                       fmt="Day {:.0f}")
    for o in objs:
        o.data.align_x = "CENTER"
        o.rotation_euler = (math.pi / 2, 0, math.atan2(view.x, -view.y))
    forearm_camera(frames, spot, axis, dist=0.32, glide=0.015)


# ================================================================ 11-12: ice
def shot11(frames, shot):
    """'And it's why ice helps:': he presses an ice cube to his forearm and relaxes."""
    body, rig, eye, spot, axis = man_with_forearm()
    fv.light_blue_stage(eye, scale=0.45)
    fv.face_grade()
    fi = word_frame(11, "ice")
    ice = glass_cube("Ice", 0.045, spot + Vector((0, -0.025, 0.02)))
    ice.rotation_euler = (0.3, 0.2, 0.5)
    anim.keys(ice, "location", [(1, tuple(spot + Vector((-0.15, -0.2, -0.1)))), (fi, tuple(ice.location))])
    grab_forearm(rig, spot + Vector((0, -0.02, 0.03)), 1, fi)
    bruise_colors(body, spot, [(PURPLE, -3, 1, None, 0.95)])
    character.face_keys(body, [(1, PAIN), (fi + 6, {**CALM, "mouthSmileLeft": 0.35, "mouthSmileRight": 0.35,
                                                     "eyeBlinkLeft": 0.3, "eyeBlinkRight": 0.3})])
    cold = common.add_area_light(tuple(spot + Vector((0.2, -0.4, 0.3))), tuple(spot), power=0.0, size=0.3,
                                 color=(0.5, 0.75, 1.0), name="ColdLight")
    anim.keys(cold.data, "energy", [(1, 0.0), (fi + 4, 60.0)])
    look = eye.lerp(spot, 0.55)
    fv.face_light(eye, offset=(0.3, -0.6, 0.25))
    fv.cam_line(frames, look + Vector((0.22, -1.15, 0.05)), look + Vector((0.18, -0.95, 0.03)), look, lens=50)


def shot12(frames, shot):
    """'cold makes the vessels narrow, so less blood leaks out in the first place.'"""
    b = block(frames)
    fn = word_frame(12, "narrow")
    glass_cube("IceBlock", 1.2, (-0.5, 0.2, 0.75))
    p = vessel_point(b)
    fx.chevron_row("Cold", tuple(p + Vector((0, -0.6, 1.1))), (0, 0, -1), n=3, size=0.25, gap=0.24,
                   color=(0.45, 0.8, 1.0), f0=1, frames=frames, period=14)
    fx.chevron_row("PressTop", tuple(p + Vector((0.6, -0.6, 0.55))), (0, 0, -1), n=2, size=0.22, gap=0.2,
                   color=ARROW, f0=fn - 4, frames=frames, period=14)
    fx.chevron_row("PressBot", tuple(p + Vector((0.6, -0.6, -0.42))), (0, 0, 1), n=2, size=0.22, gap=0.2,
                   color=ARROW, f0=fn - 4, frames=frames, period=14)
    skin.shrink_tube(b["vessels"][0], [(1, 0.2), (fn, 0.2), (fn + int(frames * 0.4), 0.085)])
    skin.shrink_tube(b["vessels"][1], [(1, 0.17), (fn, 0.17), (fn + int(frames * 0.4), 0.07)])
    block_cam(frames, start=(-0.2, -7.0, 0.2), end=(-0.1, -6.0, 0.0), look=(-0.2, 0, -0.6))


SHOTS = {1: shot01, 2: shot02, 3: shot03, 4: shot04, 5: shot05, 6: shot06, 7: shot07, 8: shot08, 9: shot09,
         10: shot10, 11: shot11, 12: shot12}


def build(n, frames, quality="final"):
    common.reset_scene()
    common.setup_render("CYCLES", samples=config.render_profile(quality)["samples"])
    SHOTS[n](frames, MANIFEST[n - 1])
    anim.shot_render_settings(frames, quality=quality)
