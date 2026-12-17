"""Video 6: 'What Happens When You Get A Fever' - custom and hybrid shots (frames from timeline.json).

Manifest-only shots (5, 13) are built by lib/director.py; the rest are "custom": true in script.json and built
here, several on top of director.build_shot (the shot's manifest fields build the set, this file adds the acting).
Improves on the wrinkles review (2026-12-10): a real person acting (the man), the signature LIGHT blue stage
(config palette light_blue, not navy), a close moving opening, graphic devices (red flush, 3D numbers, dial).
"""
import json
import math
import os
import random

import bpy
from mathutils import Euler, Vector

from lib import anim, character, common, config, director, fx, motion, room, skin, stage, xray

ROOT = common.ROOT
VDIR = os.path.join(ROOT, "videos", "fever")
_SP = os.path.join(VDIR, "script.json")   # old video folders are archived in git tag old-videos
SCRIPT = json.load(open(_SP, encoding="utf-8")) if os.path.exists(_SP) else {"beats": []}
MANIFEST = director.flat_shots(SCRIPT)
FPS = config.output()["fps"]

RED = (1.0, 0.10, 0.04)
HOT = (1.0, 0.38, 0.06)
MESSENGER = (1.0, 0.85, 0.20)
MAGENTA = (1.0, 0.15, 0.75)
CALM = (0.35, 0.75, 1.0)
GREEN = (0.30, 1.0, 0.45)
UNWELL = {"browInnerUp": 0.55, "eyeBlinkLeft": 0.35, "eyeBlinkRight": 0.35, "mouthPressLeft": 0.2,
          "mouthPressRight": 0.2, "jawOpen": 0.06, "eyeLookDownLeft": 0.2, "eyeLookDownRight": 0.2}


# ================================================================ helpers
def word_frame(n, word, occurrence=1):
    """Frame (1-based, within shot n) where `word` starts in the aligned voice."""
    tl = json.load(open(os.path.join(VDIR, "timeline.json"), encoding="utf-8"))
    s = next(x for x in tl["shots"] if x["shot"] == n)
    k = 0
    for w in tl["words"]:
        if s["start"] - 1e-3 <= w["start"] < s["end"] and w["word"].strip(".,!?").lower() == word.lower():
            k += 1
            if k == occurrence:
                return max(1, round((w["start"] - s["start"]) * FPS) + 1)
    raise KeyError(f"word '{word}' not in shot {n}")


def light_blue_stage(target, scale=1.0, floor_z=None, lighting="studio_soft"):
    """Big light-blue cyclorama (config palette) with the studio lights scaled to the subject; rim light kept off
    the backdrop (light linking). floor_z: where the floor sits (default 6 m below the target, scaled)."""
    t = Vector(target)
    stage.cyclorama(width=200 * scale, depth=80 * scale, height=120 * scale, radius=12 * scale,
                    color=config.color("light_blue"))
    bd = bpy.data.objects["Backdrop"]
    bd.location = (t.x, t.y + 25 * scale, floor_z if floor_z is not None else t.z - 6 * scale)
    key, fill, rim = stage.studio_lights(target=tuple(t), scale=scale, preset=lighting)
    col = bpy.data.collections.new("RimSkips")
    col.objects.link(bd)
    rim.light_linking.receiver_collection = col
    col.collection_objects[0].light_linking.link_state = "EXCLUDE"
    bsdf = bd.data.materials[0].node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Emission Color"].default_value = (*config.color("light_blue")[:3], 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.45          # stays light blue however small the lights are
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.3)
    return key, fill, rim


def face_grade():
    """Skin keeps its tones in close-ups (brainfreeze grade: contrast look, exposure down)."""
    vs = bpy.context.scene.view_settings
    try:
        vs.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    vs.exposure = -0.6


def cam_line(frames, start, end, look, look_end=None, lens=50, clip=0.01):
    cam, tgt = common.add_camera(tuple(start), tuple(look), lens=lens)
    cam.data.clip_start = clip
    anim.dolly(cam, tgt, tuple(start), tuple(end), 1, frames,
               target_start=tuple(look), target_end=tuple(look_end if look_end is not None else look))
    return cam, tgt


def face_light(look, offset=(0.35, -0.55, 0.30), power=30, size=0.45):
    """Extra soft key on the face (papercut review: skin read washed out)."""
    o = Vector(look)
    return common.add_area_light(tuple(o + Vector(offset)), tuple(o), power=power, size=size,
                                 color=(1.0, 0.95, 0.9), name="FaceKey")


def the_man(face=True, stand=True):
    """The man standing at the origin facing -Y (his left = +X). Returns body, rig, eye centre."""
    body, rig = character.build_character("man")
    if face:
        character.load_face_units(body)
    if stand:
        character.arms_down(rig)
    bpy.context.view_layer.update()
    eye = (room.bone_world(rig, "eye.L") + room.bone_world(rig, "eye.R")) / 2
    return body, rig, eye


def xray_body(body, rig):
    """Glassy x-ray shell: clothes/hair hidden, fresnel skin."""
    for o in rig.children:
        if o.type == "MESH" and o is not body:
            o.hide_render = True
    for m in body.modifiers:
        if m.type == "MASK" and m.name.startswith("Delete."):    # keep "Hide helpers" (hair/skirt helpers)
            m.show_render = False
    xray.assign(body, xray.xray_skin(edge_glow=1.2, opacity=0.0, blend=0.25))


def heat_up(mat, f0, f1, color=(1.0, 0.10, 0.02)):
    """X-ray shell heats: tint goes from cool blue to red-orange, edges glow harder, the body fills with haze."""
    nt = mat.node_tree
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    add = next(n for n in nt.nodes if n.type == "MATH" and n.operation == "ADD")
    c0 = tuple(em.inputs["Color"].default_value)
    anim.socket_keys(em.inputs["Color"], [(f0, c0), (f1, (*color, 1.0))])
    anim.socket_keys(em.inputs["Strength"], [(f0, em.inputs["Strength"].default_value), (f1, 5.0)])
    anim.socket_keys(add.inputs[1], [(f0, add.inputs[1].default_value), (f1, 0.10)])


def glow_blob(name, location, scale, color, keys, alpha=0.9):
    """Soft glowing ellipsoid; keys = [(frame, strength), ...] on its emission."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16, location=tuple(location))
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    mat = xray.glow(name + ".mat", color, strength=keys[0][1], alpha=alpha)
    xray.assign(o, mat)
    em = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
    anim.socket_keys(em.inputs["Strength"], keys)
    return o, mat


def bend_wrist_to(rig, side, f_on, f_end, point):
    """Bend the wrist (searching its rotation) so the middle fingertip lies on `point` (from brainfreeze)."""
    sc = bpy.context.scene
    sc.frame_set(f_on)
    wb = rig.pose.bones[f"wrist.{side}"]
    wb.rotation_mode = "XYZ"
    best = None
    for ax in range(-90, 91, 15):
        for az in range(-90, 91, 15):
            for ay in (-60, -30, 0, 30, 60):
                wb.rotation_euler = (math.radians(ax), math.radians(ay), math.radians(az))
                bpy.context.view_layer.update()
                tip = room.bone_world(rig, f"finger3-3.{side}", tail=True)
                d = (tip - point).length
                if best is None or d < best[0]:
                    best = (d, wb.rotation_euler.copy())
    wb.rotation_euler = (0, 0, 0)
    wb.keyframe_insert("rotation_euler", frame=max(1, f_on - 8))
    wb.rotation_euler = best[1]
    wb.keyframe_insert("rotation_euler", frame=f_on)
    wb.keyframe_insert("rotation_euler", frame=f_end)
    sc.frame_set(1)


def hand_on_forehead(rig, eye, f_lift, f_press, frames):
    """His left palm rises to the forehead and stays there."""
    neck = room.bone_world(rig, "neck01")
    forehead = eye + Vector((0, -0.005, 0.06))
    rest = neck + Vector((0.12, -0.25, -0.42))
    press = forehead + Vector((0.14, 0.01, 0.01))
    sh = room.bone_world(rig, "upperarm01.L")
    tl = character.arm_ik(rig, "L", rest, pole=sh + Vector((0.55, 0.45, 0.1)), pole_angle=90)
    anim.keys(tl, "location", [(1, tuple(rest)), (f_lift, tuple(rest + Vector((0.05, -0.08, 0.2)))),
                               (f_press, tuple(press)), (frames, tuple(press + Vector((0, 0, 0.004))))])
    character.curl_fingers(rig, "L", 12, frame=1)
    character.curl_fingers(rig, "L", 8, frame=f_press)
    bend_wrist_to(rig, "L", f_press, frames, forehead + Vector((-0.03, -0.04, 0.02)))
    return forehead


# ================================================================ x-ray head (from brainfreeze, for the man)
class Head:
    """Glassy head on light blue: see-through skull, brain. Faces +X (profile from a camera on -Y).
    p(u, v, w): skull-box point (u lateral -1..1, v 0 front -> 1 back, w 0 chin -> 1 crown), unturned frame."""

    def __init__(self, frames):
        body, rig = character.build_character("man")
        character.arms_down(rig)
        bpy.context.view_layer.update()
        xray_body(body, rig)
        gi = body.vertex_groups["head"].index
        be = body.evaluated_get(bpy.context.evaluated_depsgraph_get())   # with the body-shape keys applied
        me = be.to_mesh()
        hv = [body.matrix_world @ v.co for v in me.vertices
              if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
        be.to_mesh_clear()
        mn = Vector([min(v[i] for v in hv) for i in range(3)])
        mx = Vector([max(v[i] for v in hv) for i in range(3)])
        self.root = bpy.data.objects.new("HeadRoot", None)
        bpy.context.scene.collection.objects.link(self.root)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "skull", "scene.gltf"))
        new = [o for o in bpy.data.objects if o not in before]
        sk = bpy.data.objects[next(o.name for o in new if o.name.startswith("Object_3"))]
        w = sk.matrix_world.copy()
        sk.parent = None
        sk.matrix_world = w
        for o in new:
            if o is not sk:
                bpy.data.objects.remove(o)
        eye_z = (room.bone_world(rig, "eye.L").z + room.bone_world(rig, "eye.R").z) / 2
        crown = mx.z
        cran = [v for v in hv if v.z > eye_z]
        back = max(v.y for v in cran)
        smn, smx = self._bounds(sk)
        s = 2 * (crown - eye_z) * 0.97 / (smx.z - smn.z)       # eye line ~ half the head height
        sk.scale = sk.scale * s
        smn, smx = self._bounds(sk)
        hc = (mn + mx) / 2
        sk.location += Vector((hc.x - (smn.x + smx.x) / 2, back - 0.007 - smx.y, crown - 0.007 - smx.z))
        self.smn, self.smx = self._bounds(sk)
        xray.assign(sk, self._ghost_bone())
        sk.parent = self.root
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "brain", "scene.gltf"))
        br = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
        w = br.matrix_world.copy()
        br.parent = None
        br.matrix_world = w
        br.matrix_world = Euler((0, math.radians(-90), math.radians(180))).to_matrix().to_4x4() @ br.matrix_world
        bpy.context.view_layer.update()
        bmn, bmx = self._bounds(br)
        br.scale = br.scale * ((self.smx.x - self.smn.x) * 0.80 / (bmx.x - bmn.x))
        bmn, bmx = self._bounds(br)
        top = self.p(0, 0.55, 0.965)
        br.location += Vector((top.x - (bmn.x + bmx.x) / 2, top.y - (bmn.y + bmx.y) / 2, top.z - bmx.z))
        br.parent = self.root
        self.brain = br
        self.body, self.rig = body, rig
        self.hypo = self.p(0, 0.47, 0.50)             # hypothalamus: deep, just above the skull base, mid-line
        self.neck = [room.bone_world(rig, "spine03"), room.bone_world(rig, "neck01"),
                     room.bone_world(rig, "neck02"), self.p(0, 0.62, 0.30), self.p(0, 0.52, 0.42), self.hypo]
        rig.rotation_euler = (0, 0, math.radians(90))
        self.root.rotation_euler = (0, 0, math.radians(90))
        bpy.context.view_layer.update()
        self.centre = self.w(hc)
        light_blue_stage(self.centre, scale=0.35)

    @staticmethod
    def _bounds(o):
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))

    @staticmethod
    def _ghost_bone():
        m = xray.bone("GhostBone")
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Strength"].default_value = 0.05
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.45
        mix = nt.nodes.new("ShaderNodeMixShader")
        amt = nt.nodes.new("ShaderNodeMath")
        amt.operation = "MULTIPLY_ADD"
        amt.inputs[1].default_value = 0.85
        amt.inputs[2].default_value = 0.06
        amt.use_clamp = True
        nt.links.new(lw.outputs["Facing"], amt.inputs[0])
        nt.links.new(amt.outputs[0], mix.inputs["Fac"])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(b.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        return m

    def p(self, u, v, w):
        cx = (self.smn.x + self.smx.x) / 2
        hw = (self.smx.x - self.smn.x) / 2
        return Vector((cx + u * hw, self.smn.y + v * (self.smx.y - self.smn.y), self.smn.z + w * (self.smx.z - self.smn.z)))

    def w(self, local):
        return self.root.matrix_world @ Vector(local)

    def add(self, obj):
        obj.parent = self.root
        return obj

    def pulse(self, pts, f0, f1, name, color=MESSENGER, size=0.006):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=size, segments=16, ring_count=8)
        b = bpy.context.active_object
        b.name = name
        xray.assign(b, xray.glow(name + ".mat", color, strength=25.0, alpha=1.0))
        self.add(b)
        seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
        tot, acc, keys = sum(seg), 0.0, []
        for i, p in enumerate(pts):
            keys.append((round(f0 + (f1 - f0) * acc / tot), tuple(p)))
            if i < len(seg):
                acc += seg[i]
        anim.keys(b, "location", keys)
        anim.keys(b, "scale", [(max(1, f0 - 1), (0.01, 0.01, 0.01)), (f0, (1, 1, 1)), (f1, (1, 1, 1)),
                               (f1 + 3, (0.01, 0.01, 0.01))])
        return b

    def hypo_glow(self, keys, color=MAGENTA):
        """Magenta glow at the hypothalamus. It sits inside the opaque brain, so the bead is pulled to the camera
        side of the mid-line (the camera looks from -Y) and a magenta light tints the brain around it."""
        spot = self.w(self.hypo) + Vector((0, -0.035, 0))
        o, mat = glow_blob("Hypothalamus", spot, (0.017, 0.017, 0.014), color, keys, alpha=1.0)
        bpy.ops.object.light_add(type="POINT", location=tuple(spot + Vector((0, -0.01, 0))))
        lt = bpy.context.active_object
        lt.data.color = color
        lt.data.shadow_soft_size = 0.01
        lt.visible_camera = False
        anim.keys(lt.data, "energy", [(f, v * 0.4) for f, v in keys])
        return o, mat


# ================================================================ 1-2: hook
def shot01(frames, shot):
    """'When you catch the flu,': ECU, low angle: his face flushes red from frame 1, eyes heavy, head droops."""
    body, rig, eye = the_man()
    light_blue_stage(eye, scale=0.3)
    face_grade()
    face = eye + Vector((0, -0.03, -0.03))
    character.face_keys(body, [(1, {**UNWELL, "eyeBlinkLeft": 0.25, "eyeBlinkRight": 0.25}),
                               (int(frames * 0.45), {**UNWELL, "eyeBlinkLeft": 0.8, "eyeBlinkRight": 0.8}),
                               (int(frames * 0.65), {**UNWELL, "eyeBlinkLeft": 0.45, "eyeBlinkRight": 0.45}),
                               (frames, {**UNWELL, "eyeBlinkLeft": 0.5, "eyeBlinkRight": 0.5})])
    fx.skin_flush(body, face, 0.11, -3, 1, color=(0.75, 0.02, 0.0), strength=1.0)      # already hot at frame 1
    hb = rig.pose.bones["head"]
    hb.rotation_mode = "XYZ"
    anim.keys(hb, "rotation_euler", [(1, (0, 0, 0)), (frames, (math.radians(7), 0, math.radians(-3)))])
    look = eye + Vector((0, -0.01, -0.035))
    face_light(look, offset=(0.25, -0.45, 0.15))
    cam_line(frames, look + Vector((0.07, -0.30, -0.10)), look + Vector((0.05, -0.215, -0.07)), look, lens=24)


def shot02(frames, shot):
    """'your body temperature can shoot up to thirty-nine degrees.': palm to forehead; a glowing number beside
    his head counts 37.0 -> 39.0 and turns red, landing on 'thirty-nine'."""
    body, rig, eye = the_man()
    light_blue_stage(eye, scale=0.45)
    face_grade()
    f39 = word_frame(2, "thirty-nine")
    hand_on_forehead(rig, eye, f_lift=6, f_press=26, frames=frames)
    character.face_keys(body, [(1, UNWELL), (26, {**UNWELL, "eyeBlinkLeft": 0.6, "eyeBlinkRight": 0.6,
                                                  "browDownLeft": 0.3, "browDownRight": 0.3}), (frames, UNWELL)])
    fx.skin_flush(body, eye + Vector((0, -0.03, -0.02)), 0.11, 1, 2, color=(0.75, 0.02, 0.0), strength=1.0)
    values = [37.0 + 0.2 * i for i in range(11)]
    f0 = max(8, f39 - 34)
    fr = [f0 + round((f39 - f0) * i / 10) for i in range(11)]
    yellow, red = Vector(config.color("text_yellow")), Vector(RED)
    cols = [tuple(yellow.lerp(red, (i / 10) ** 1.5)) for i in range(11)]
    nums = fx.count_up("Temp", values, fr, tuple(eye + Vector((-0.03, -0.10, 0.21))), size=0.085, colors=cols,
                       strength=4.0, fmt="{:.1f}°")
    motion.scale_pop(nums[0], f0, f0 + 8, overshoot=0.2)
    motion.scale_pop(nums[-1], f39, f39 + 8, overshoot=0.3, start=0.7)
    look = eye + Vector((0, 0, -0.02))
    face_light(eye, offset=(-0.3, -0.6, 0.25))
    cam_line(frames, look + Vector((-0.45, -1.15, 0.02)), look + Vector((-0.36, -0.92, 0.0)), look, lens=50)


# ================================================================ 3-4: on purpose
def shot03(frames, shot):
    """'But your body isn't overheating by accident.': x-ray man on light blue; red heat glows up inside him."""
    body, rig, eye = the_man(face=False)
    xray_body(body, rig)
    chest = room.bone_world(rig, "spine03")
    up = int(frames * 0.8)
    heat_up(body.active_material, 4, up)
    centre = chest + Vector((0, 0, 0.12))
    light_blue_stage(centre, scale=1.0, floor_z=0.0)
    cam_line(frames, centre + Vector((0.35, -2.3, 0.05)), centre + Vector((0.25, -1.75, 0.05)), centre, lens=50)


def shot04(frames, shot):
    """'It's cranking up the heat on purpose.': the thermostat dial; the needle is cranked from 37 to 39."""
    c = Vector((0, 0, 1.0))
    root, needle = fx.thermostat_dial("Dial", size=0.6, value=37.0, location=tuple(c))
    fc = word_frame(4, "cranking")
    fx.dial_to(needle, [(1, 37.0), (fc, 37.0), (fc + 18, 39.0)])
    light_blue_stage(c, scale=0.4)
    cam_line(frames, c + Vector((0.28, -1.75, 0.10)), c + Vector((0.18, -1.35, 0.06)), c, lens=50)


# ================================================================ 5-8: messengers to the brain
def shot06(frames, shot):
    """'they release tiny chemical messengers into your blood.': the white blood cell puffs out glowing dots."""
    director.build_shot(shot, frames, script=SCRIPT)
    wbc = bpy.data.objects["wbc"]
    bpy.context.view_layer.update()
    lo = [wbc.matrix_world @ Vector(c) for c in wbc.bound_box]
    cen = sum(lo, Vector()) / 8
    bpy.ops.mesh.primitive_ico_sphere_add(radius=(lo[6] - lo[0]).length * 0.33, subdivisions=3, location=tuple(cen))
    src = bpy.context.active_object
    src.name = "MessengerSource"
    bpy.ops.mesh.primitive_ico_sphere_add(radius=0.012, subdivisions=2, location=(0, 0, -50))
    dot = bpy.context.active_object
    dot.name = "Messenger"
    xray.assign(dot, xray.glow("Messenger.mat", MESSENGER, strength=18.0, alpha=1.0))
    f0 = word_frame(6, "release")
    ps = motion.emit(src, dot, f0, f0 + int(frames * 0.4), count=70, lifetime=frames, speed=0.06, size=1.0,
                     size_random=0.4)
    ps.settings.use_rotations = False


def shot07(frames, shot):
    """'They travel up to a small spot in your brain': x-ray head and neck; glowing dots rise up the neck into
    the brain; the camera tilts up with them."""
    h = Head(frames)
    vessel = skin._tube("NeckVessel", [tuple(p) for p in h.neck], 0.006, xray.glow("Vessel.mat", RED, 1.2, 0.8))
    h.add(vessel)
    for i in range(8):
        f0 = 1 + i * 4
        h.pulse(h.neck, f0, f0 + int(frames * 0.55), f"Messenger{i}", size=0.009)
    neck_mid = h.w(h.neck[1])
    hypo = h.w(h.hypo)
    cam_line(frames, neck_mid + Vector((0.02, -0.62, 0.0)), hypo + Vector((0.02, -0.55, 0.0)), neck_mid,
             look_end=hypo, lens=50)


def shot08(frames, shot):
    """'called the hypothalamus, your body's built-in thermostat.': push in on the brain; a small spot deep in
    the middle lights magenta; the thermostat dial pops up beside the head."""
    h = Head(frames)
    fh = word_frame(8, "hypothalamus")
    ft = word_frame(8, "thermostat")
    h.hypo_glow([(1, 0.0), (fh, 0.2), (fh + 10, 14.0), (frames, 10.0)])
    spot = h.w(h.hypo) + Vector((0, -0.035, 0))
    fx.chevron_row("ToHypo", tuple(spot + Vector((0.065, -0.03, -0.05))), tuple(Vector((-1, 0, 0.8))), n=3,
                   size=0.014, gap=0.012, color=config.color("arrow_yellow"), f0=fh + 2, frames=frames, period=14)
    dial, needle = fx.thermostat_dial("Dial", size=0.08, value=37.0,
                                      location=tuple(h.centre + Vector((0.09, -0.12, 0.12))))
    motion.scale_pop(dial, ft, ft + 10, overshoot=0.2)
    c, hypo = h.centre, h.w(h.hypo)
    cam_line(frames, c + Vector((0.03, -0.85, 0.03)), hypo + Vector((0.05, -0.62, 0.05)), c,
             look_end=hypo + Vector((0.05, 0, 0.05)), lens=50)


# ================================================================ 9-12: set point up, cold, shivers
def shot09(frames, shot):
    """'The messengers tell it to turn the setting up, from thirty-seven degrees to thirty-nine.': the dial
    in front of the glowing hypothalamus; needle 37 -> 39; a big number swaps 37 -> 39."""
    h = Head(frames)
    h.hypo_glow([(1, 10.0), (frames, 12.0)])
    dc = h.centre + Vector((0.14, -0.12, -0.02))
    dial, needle = fx.thermostat_dial("Dial", size=0.14, value=37.0, location=tuple(dc))
    f37 = word_frame(9, "thirty-seven")
    f39 = word_frame(9, "thirty-nine")
    fx.dial_to(needle, [(1, 37.0), (f39 - 10, 37.0), (f39 + 6, 39.0)])
    fx.count_up("Big", [37, 39], [f37, f39 + 6], tuple(dc + Vector((0, 0, 0.115))), size=0.045,
                colors=[config.color("text_yellow"), RED], strength=4.0, fmt="{:.0f}°")
    look = h.w(h.hypo).lerp(dc, 0.5) + Vector((0, 0, -0.03))
    cam_line(frames, look + Vector((0.0, -0.95, 0.02)), look + Vector((0.0, -0.80, 0.02)), look, lens=50)


def shot10(frames, shot):
    """'Now your normal temperature suddenly feels too cold,': on the sofa he hugs himself and shivers; a cold
    blue light creeps over him; he looks down, worried."""
    room.import_room()
    room.daylight()
    body, rig = character.build_character("man")
    character.load_face_units(body)
    room.seat(rig)
    S = {s: room.bone_world(rig, f"upperarm01.{s}").copy() for s in "LR"}
    for side, other in (("L", "R"), ("R", "L")):
        out = 1 if side == "L" else -1
        rub = S[other] + Vector((0.19, 0.13 * out, -0.10 + (0.03 if side == "L" else -0.02)))
        tgt = character.arm_ik(rig, side, rub, pole=S[side] + Vector((0.8, 0.1 * out, -0.3)), pole_angle=90)
        anim.keys(tgt, "location", [(f, tuple(rub + Vector((0, 0, 0.022 * math.sin(f * 0.6 + (0 if side == "L" else 1.6))))))
                                    for f in range(1, frames + 1, 2)])
        character.curl_fingers(rig, side, 50)
        wb = rig.pose.bones[f"wrist.{side}"]
        wb.rotation_mode = "XYZ"
        wb.rotation_euler = (math.radians(-40), 0, 0)
    character.face_keys(body, [(1, {"browInnerUp": 0.2, "mouthStretchLeft": 0.0, "mouthStretchRight": 0.0,
                                    "eyeLookDownLeft": 0.0, "eyeLookDownRight": 0.0}),
                               (int(frames * 0.4), {"browInnerUp": 0.75, "eyeSquintLeft": 0.4, "eyeSquintRight": 0.4,
                                                    "mouthStretchLeft": 0.45, "mouthStretchRight": 0.45,
                                                    "eyeLookDownLeft": 0.5, "eyeLookDownRight": 0.5})])
    motion.wiggle(rig, int(frames * 0.2), frames, amount=0.0035, freq=11.0)
    head = room.bone_world(rig, "head")
    chest = room.bone_world(rig, "spine01")
    look = head.lerp(chest, 0.5)
    cold = common.add_area_light(tuple(look + Vector((0.6, -0.9, 0.6))), tuple(look), power=0.0, size=0.8,
                                 color=(0.45, 0.7, 1.0), name="ColdLight")
    cold.data.color = (0.35, 0.6, 1.0)
    anim.keys(cold.data, "energy", [(1, 40.0), (int(frames * 0.6), 700.0)])
    cam_s, cam_e = look + Vector((1.45, 0.5, 0.05)), look + Vector((1.05, 0.36, 0.0))
    cam, ct = common.add_camera(tuple(cam_s), tuple(look), lens=45)
    anim.dolly(cam, ct, tuple(cam_s), tuple(cam_e), 1, frames)


def shot11(frames, shot):
    """'so the vessels in your skin narrow to trap heat,': skin cross-section; the red vessels squeeze thinner,
    yellow chevrons press in from above and below."""
    light_blue_stage((0, 0, -1.0), scale=1.6, floor_z=-6.0)
    b = skin.skin_block()
    for duct in b["ducts"]:
        duct.hide_render = True
    for drop in b["drops"]:
        drop.hide_render = True
    fn = word_frame(11, "narrow")
    skin.shrink_tube(b["vessels"][0], [(1, 0.2), (fn, 0.2), (fn + int(frames * 0.45), 0.085)])
    skin.shrink_tube(b["vessels"][1], [(1, 0.17), (fn, 0.17), (fn + int(frames * 0.45), 0.07)])
    for v in b["vessels"]:
        mn, mx = Head._bounds(v)
        mid = (mn + mx) / 2
        mid.x = -0.6                               # over the part of the vessel the camera sees
        fx.chevron_row(f"{v.name}.in_top", tuple(mid + Vector((0, -0.6, 0.55))), (0, 0, -1), n=2, size=0.22, gap=0.2,
                       color=config.color("arrow_yellow"), f0=fn - 4, frames=frames, period=14)
        fx.chevron_row(f"{v.name}.in_bot", tuple(mid + Vector((0, -0.6, -0.42))), (0, 0, 1), n=2, size=0.22, gap=0.2,
                       color=config.color("arrow_yellow"), f0=fn - 4, frames=frames, period=14)
        break                                      # one vessel's chevrons read; two rows clutter
    cam, tgt = common.add_camera((-1.0, -6.0, -0.7), (-0.4, 0, -1.0), lens=40)
    cam.data.clip_start = 0.05
    anim.dolly(cam, tgt, (-1.0, -6.0, -0.7), (-0.8, -5.0, -0.8), 1, frames)


def shot12(frames, shot):
    """'and your muscles start shivering to make more.': x-ray upper body, red glowing arm muscles trembling
    fast, warm heat waves rising off them."""
    body, rig, eye = the_man(face=False)
    xray_body(body, rig)
    fs = word_frame(12, "shivering")
    muscles = []
    for side in "LR":
        for bone, r in (("upperarm01", 0.030), ("upperarm02", 0.028), ("lowerarm01", 0.024)):
            a = room.bone_world(rig, f"{bone}.{side}")
            t = room.bone_world(rig, f"{bone}.{side}", tail=True)
            m, _ = glow_blob(f"Muscle.{bone}.{side}", (a + t) / 2, (r, r, (t - a).length * 0.62), RED,
                             [(1, 1.2), (fs, 1.4), (fs + 8, 2.6), (frames, 2.4)], alpha=0.9)
            m.rotation_mode = "QUATERNION"
            m.rotation_quaternion = (t - a).normalized().to_track_quat("Z", "Y")
            motion.wiggle(m, fs, frames, amount=0.004, freq=13.0, seed=len(muscles))
            muscles.append(m)
    sh = room.bone_world(rig, "upperarm01.L")
    for i, m in enumerate(muscles[:2]):                # warm "heat rising" cues beside his left arm
        fx.chevron_row(f"Heat{i}", tuple(m.location + Vector((0.09, -0.06, -0.02))), (0, 0, 1), n=3, size=0.035,
                       gap=0.032, color=HOT, f0=fs + 2, frames=frames, period=12)
    motion.wiggle(rig, fs, frames, amount=0.0025, freq=11.0)
    look = sh + Vector((0.02, 0, -0.16))
    light_blue_stage(look, scale=0.5, floor_z=0.0)
    cam_line(frames, look + Vector((0.55, -1.05, 0.12)), look + Vector((0.42, -0.82, 0.08)), look, lens=50)


# ================================================================ 14-17: why, and the fever breaks
def shot14(frames, shot):
    """'while your immune cells get faster at hunting them down.': the white cell darts in and swallows the virus."""
    director.build_shot(shot, frames, script=SCRIPT)
    wbc, vir = bpy.data.objects["wbc"], bpy.data.objects["virus"]
    fh = word_frame(14, "hunting")
    bpy.context.scene.frame_set(1)
    target = vir.location.copy() + Vector((0, 0, -0.05))
    motion.move(wbc, max(2, fh - 14), fh + 4, offset=tuple((target - wbc.location) * 0.92), easing="expo_out")
    motion.move(vir, fh + 2, fh + 16, offset=(0, 0, 0.02), easing="in")
    anim.keys(vir, "scale", [(fh + 2, tuple(vir.scale)), (fh + 16, (0.05, 0.05, 0.05))])
    motion.pulse(wbc, fh + 14, frames, bpm=90, amount=0.05)


def shot15(frames, shot):
    """'And once the infection is beaten, the thermostat drops back down,': needle 39 -> 37; the hot glow behind
    the dial cools to blue."""
    c = Vector((0, 0, 1.0))
    root, needle = fx.thermostat_dial("Dial", size=0.6, value=39.0, location=tuple(c))
    fd = word_frame(15, "drops")
    fx.dial_to(needle, [(1, 39.0), (fd, 39.0), (fd + 20, 37.0)])
    o, mat = glow_blob("DialGlow", c + Vector((0, 0.12, 0)), (0.42, 0.02, 0.42), RED, [(1, 5.0), (fd, 5.0), (fd + 24, 3.0)],
                       alpha=0.6)
    em = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
    anim.socket_keys(em.inputs["Color"], [(fd, (*RED, 1.0)), (fd + 24, (*CALM, 1.0))])
    light_blue_stage(c, scale=0.4)
    cam_line(frames, c + Vector((-0.22, -1.40, 0.05)), c + Vector((-0.30, -1.70, 0.08)), c, lens=50)


def shot16(frames, shot):
    """'so your body dumps the heat by sweating.': ECU forehead: sweat beads form and run; the red flush fades."""
    body, rig, eye = the_man()
    light_blue_stage(eye, scale=0.3)
    face_grade()
    fs = word_frame(16, "sweating")
    fx.skin_flush(body, eye + Vector((0, -0.03, -0.02)), 0.11, 1, 2, f_off=fs + 20, color=(0.75, 0.02, 0.0), strength=1.0)
    character.face_keys(body, [(1, UNWELL), (fs + 10, {**UNWELL, "eyeBlinkLeft": 0.7, "eyeBlinkRight": 0.7,
                                                         "browInnerUp": 0.2})])
    rnd = random.Random(6)
    drop_mat = skin._principled("SweatMat", (0.95, 0.97, 1.0), rough=0.02, transmission=1.0, ior=1.33, coat=1.0)
    dg = bpy.context.evaluated_depsgraph_get()
    be = body.evaluated_get(dg)
    inv = body.matrix_world.inverted()
    for i in range(16):
        probe = eye + Vector((rnd.uniform(-0.055, 0.055), -0.15, rnd.uniform(0.035, 0.085)))
        ok, loc, nrm, _ = be.closest_point_on_mesh(inv @ probe)
        if not ok:
            continue
        p = body.matrix_world @ loc
        r = rnd.uniform(0.0012, 0.0024)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=8, location=tuple(p))
        d = bpy.context.active_object
        d.name = f"Sweat{i}"
        d.scale = (1, 0.55, 1.15)
        bpy.ops.object.shade_smooth()
        xray.assign(d, drop_mat)
        f0 = max(2, fs - 14 + rnd.randint(0, 22))
        anim.keys(d, "scale", [(f0, (0.01, 0.01, 0.01)), (f0 + 8, (1, 0.55, 1.15))])
        if rnd.random() < 0.45:                    # some run down a little
            anim.keys(d, "location", [(f0 + 10, tuple(p)), (frames, tuple(p + Vector((0, -0.001, -0.018))))])
    look = eye + Vector((0, -0.02, 0.045))
    face_light(look, offset=(0.25, -0.4, 0.25))
    cam_line(frames, look + Vector((0.06, -0.21, -0.03)), look + Vector((0.04, -0.16, -0.02)), look, lens=35)


def shot17(frames, shot):
    """'That's the moment your fever breaks.': on the sofa he sighs, relaxes and smiles; the camera pulls back;
    a green 37 °C pops up beside him."""
    director.build_shot(shot, frames, script=SCRIPT)
    rig = bpy.data.objects["man"]
    body = next(o for o in rig.children_recursive if o.type == "MESH" and o.data.shape_keys
                and "mouthSmileLeft" in o.data.shape_keys.key_blocks)
    character.face_keys(body, [(1, {"mouthSmileLeft": 0.0, "mouthSmileRight": 0.0, "eyeBlinkLeft": 0.5,
                                    "eyeBlinkRight": 0.5, "browInnerUp": 0.4}),
                               (int(frames * 0.45), {"mouthSmileLeft": 0.7, "mouthSmileRight": 0.7,
                                                     "eyeBlinkLeft": 0.1, "eyeBlinkRight": 0.1, "browInnerUp": 0.1})])
    head = room.bone_world(rig, "head", tail=True)
    cam = bpy.context.scene.camera
    bpy.context.scene.frame_set(frames)                # place it for the pulled-back end frame
    to_cam = (cam.matrix_world.translation - head)
    to_cam.z = 0
    right = cam.matrix_world.to_quaternion() @ Vector((1, 0, 0))
    bpy.context.scene.frame_set(1)
    t = fx.upright_text("Normal", "37 °C", tuple(head - right * 0.19 + to_cam.normalized() * 0.1 + Vector((0, 0, -0.10))),
                        size=0.09, color=(0.15, 0.95, 0.35), strength=2.5)
    t.data.align_x = "CENTER"
    t.rotation_euler = (math.pi / 2, 0, math.atan2(to_cam.x, -to_cam.y))
    fb = word_frame(17, "fever")
    motion.scale_pop(t, fb, fb + 10, overshoot=0.25)


SHOTS = {1: shot01, 2: shot02, 3: shot03, 4: shot04, 6: shot06, 7: shot07, 8: shot08, 9: shot09, 10: shot10,
         11: shot11, 12: shot12, 14: shot14, 15: shot15, 16: shot16, 17: shot17}


NO_BLUR = {6}


def build(n, frames, quality="final"):
    """Custom/hybrid shots. Hybrid ones call director.build_shot (scene reset + render setup there)."""
    common.reset_scene()
    common.setup_render("CYCLES", samples=config.render_profile(quality)["samples"])
    SHOTS[n](frames, MANIFEST[n - 1])
    anim.shot_render_settings(frames, quality=quality)
    if n in NO_BLUR:                     # particle messengers smear into long streaks under motion blur
        bpy.context.scene.render.use_motion_blur = False
        bpy.context.scene["blur_ranges"] = []
