"""Video 1: 'What Happens When You Crack Your Knuckles' - one build function per shot.

Each build(frames) starts from an empty scene, builds the set, animates it over frames 1..frames and leaves
a camera ready. The frame counts come from videos/knuckles/timeline.json (set by the voice timing).
"""
import importlib
import math

import bpy
from mathutils import Vector

from lib import anim, character, common, hand, joint, room, stage, xray
for _m in (anim, common, character, room, xray, hand, joint, stage):
    importlib.reload(_m)

CUTAWAY_BLUE = (0.22, 0.45, 0.85)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.node_groups, bpy.data.actions,
                 bpy.data.cameras, bpy.data.lights):
        for block in list(coll):
            if block.users == 0:
                coll.remove(block)


def cutaway_stage(light_target=(0, 0, 0), light_scale=2.2):
    stage.cyclorama(width=200, depth=80, height=120, radius=12, color=CUTAWAY_BLUE)
    for o in bpy.data.objects:
        if o.name == "Backdrop":
            o.location = (0, 25, -6)
    stage.studio_lights(target=light_target, scale=light_scale)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.25)
    bpy.context.scene.view_settings.exposure = -0.35


# ---------------------------------------------------------------- joint cutaways (shots 4-8, 10)

def joint_set(bones_apart=0.0, fluid=1.0, capsule_glow=3.0, bubble=0.0):
    """Common joint cutaway in a given state (used to start each shot where the last one ended)."""
    cutaway_stage()
    j = joint.build_joint()
    j["root"].rotation_euler = (0, 0, math.radians(-20))
    j["upper"].location.z = bones_apart * 0.6
    j["lower"].location.z = -bones_apart * 0.4
    j["capsule"].scale = (1.05, 1.05, 1.55 + bones_apart * 0.5)
    j["fluid"].scale = (0.78 * fluid + 0.001, 0.78 * fluid + 0.001, 0.32 * fluid + 0.001)
    joint.emission_socket(j["capsule"]).default_value = capsule_glow
    b = max(bubble, 0.001)
    j["bubble"].scale = (0.55 * b, 0.55 * b, 0.45 * b)
    return j


def joint_camera(dist0, dist1, frames, height=0.3):
    cam, tgt = common.add_camera((0, -dist0, height), (0, 0, 0.1), lens=50)
    cam.data.clip_start = 0.05
    anim.dolly(cam, tgt, (0, -dist0, height), (0, -dist1, height * 0.6), 1, frames)
    return cam


def shot04(frames):
    """'This is because each joint is wrapped in a capsule': capsule glows up around the joint."""
    j = joint_set(fluid=0.0, capsule_glow=0.0)
    s = joint.emission_socket(j["capsule"])
    anim.socket_keys(s, [(1, 0.0), (int(frames * 0.55), 3.5), (frames, 3.0)])
    anim.keys(j["capsule"], "scale", [(1, (0.8, 0.8, 1.2)), (int(frames * 0.55), (1.05, 1.05, 1.55))])
    anim.keys(j["root"], "rotation_euler", [(1, (0, 0, math.radians(-35))), (frames, (0, 0, math.radians(-15)))])
    joint_camera(13.0, 10.0, frames)


def shot05(frames):
    """'filled with a slippery fluid that keeps the bones from grinding': blue fluid fills, the joint flexes."""
    j = joint_set(fluid=0.0)
    anim.keys(j["fluid"], "scale", [(1, (0.001, 0.001, 0.001)), (int(frames * 0.35), (0.78, 0.78, 0.32))])
    anim.socket_keys(joint.emission_socket(j["fluid"]), [(1, 0.0), (int(frames * 0.35), 3.0), (frames, 2.0)])
    # The upper bone bends a little at the joint and back, gliding on the fluid.
    pivot = j["upper"]
    flip = math.pi                                       # the real bone is stored flipped (fingers +Z)
    anim.keys(pivot, "rotation_euler", [(int(frames * 0.4), (flip, 0, 0)),
                                        (int(frames * 0.7), (flip + math.radians(14), 0, 0)),
                                        (frames, (flip + math.radians(4), 0, 0))])
    anim.keys(j["root"], "rotation_euler", [(1, (0, 0, math.radians(-15))), (frames, (0, 0, math.radians(5)))])
    joint_camera(10.0, 8.0, frames)


def shot06(frames):
    """'When you pull the bones apart': bones slide apart, yellow arrows point outwards."""
    j = joint_set()
    anim.keys(j["upper"], "location", [(1, (0, 0, 0)), (int(frames * 0.6), (0, 0, 0.6))])
    anim.keys(j["lower"], "location", [(1, (0, 0, 0)), (int(frames * 0.6), (0, 0, -0.4))])
    anim.keys(j["capsule"], "scale", [(1, (1.05, 1.05, 1.55)), (int(frames * 0.6), (1.0, 1.0, 2.05))])
    up = joint.arrow("Arrow.up", 1.6, location=(1.9, 0, 0.6))
    down = joint.arrow("Arrow.down", 1.6, location=(1.9, 0, -0.6), rotation=(math.radians(180), 0, 0))
    for a, z0, z1 in ((up, 0.4, 1.4), (down, -0.4, -1.4)):
        a.parent = j["root"]
        anim.keys(a, "scale", [(1, (0.001, 0.001, 0.001)), (8, (1, 1, 1))])
        anim.keys(a, "location", [(1, (1.9, 0, z0)), (frames, (1.9, 0, z1))])
    joint_camera(9.5, 8.5, frames)


def shot07(frames):
    """'the pressure inside drops so fast': capsule walls get sucked inward, quick push in."""
    j = joint_set(bones_apart=1.0)
    hit = max(6, int(frames * 0.3))
    anim.keys(j["capsule"], "scale", [(1, (1.0, 1.0, 2.05)), (hit, (0.72, 0.72, 1.85)), (frames, (0.7, 0.7, 1.8))])
    anim.keys(j["fluid"], "scale", [(1, (0.78, 0.78, 0.32)), (hit, (0.6, 0.6, 0.45))])
    cam = joint_camera(12.0, 9.0, frames)
    anim.shake(cam, hit - 2, hit + 8, amount=0.06)


def shot08(frames):
    """'that gas suddenly forms a cavity in the fluid': a bubble bursts into existence with a flash."""
    j = joint_set(bones_apart=1.0, fluid=0.8)
    j["capsule"].scale = (0.7, 0.7, 1.8)
    pop = max(8, int(frames * 0.22))                     # lands on "suddenly"
    anim.keys(j["bubble"], "scale", [(pop - 1, (0.001, 0.001, 0.001)), (pop + 3, (0.62, 0.62, 0.52)),
                                     (pop + 8, (0.5, 0.5, 0.42))])
    flash = bpy.data.lights.new("Flash", "POINT")
    flash.color = (1.0, 0.95, 0.9)
    fl = bpy.data.objects.new("Flash", flash)
    bpy.context.scene.collection.objects.link(fl)
    fl.location = (0, -1.2, 0.1)
    anim.keys(flash, "energy", [(pop - 1, 0.0), (pop + 1, 3000.0), (pop + 10, 0.0)])
    cam = joint_camera(10.5, 9.0, frames)
    anim.shake(cam, pop, pop + 10, amount=0.08)


def shot10(frames):
    """'and since the gas takes time to dissolve again': the bubble slowly shrinks and fades."""
    j = joint_set(bones_apart=0.3, fluid=1.0, bubble=1.0)
    anim.keys(j["bubble"], "scale", [(1, (0.5, 0.5, 0.42)), (frames, (0.08, 0.08, 0.07))])
    anim.socket_keys(joint.emission_socket(j["bubble"]), [(1, 4.0), (frames, 0.8)])
    anim.keys(j["upper"], "location", [(1, (0, 0, 0.18)), (frames, (0, 0, 0))])
    joint_camera(9.0, 12.0, frames)                       # slow pull out while we wait


# ---------------------------------------------------------------- x-ray hand (shots 2, 3, 13)

def xray_hand_set():
    """X-ray hand standing fingers-up at 1 m height on the cutaway stage; returns (pivot, skin, bones, knuckle)."""
    stage.cyclorama(color=CUTAWAY_BLUE)
    stage.studio_lights(target=(0, 0, 1.0), scale=0.6)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.2)
    pivot, skin, bones = hand.xray_hand()
    xray.assign(skin, xray.xray_skin(edge_glow=3.5))
    xray.assign(bones, xray.bone())
    pivot.location = (0, 0, 1.0)
    pivot.rotation_euler = (0, math.pi, math.radians(10))          # fingers up
    centre, *_ = hand.middle_knuckle(bones)
    knuckle = bpy.data.objects.new("Knuckle", None)                  # follows the hand
    bpy.context.scene.collection.objects.link(knuckle)
    knuckle.parent = bones
    knuckle.location = centre
    bpy.context.view_layer.update()
    return pivot, skin, bones, knuckle


def knuckle_glow(knuckle, f_on, radius=0.011):
    """Magenta glowing joint capsule at the knuckle, fading in from frame f_on."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius)
    g = bpy.context.active_object
    g.name = "KnuckleGlow"
    bpy.ops.object.shade_smooth()
    g.parent = knuckle
    g.location = (0, 0, 0)
    g.scale = (1, 1, 1.4)
    xray.assign(g, xray.xray_skin("KnuckleGlowMat", tint=joint.MAGENTA, edge_glow=5.0, opacity=0.4, blend=0.3))
    anim.socket_keys(joint.emission_socket(g), [(f_on, 0.0), (f_on + 12, 6.0)])
    return g


def shot02(frames):
    """'that loud pop isn't your bones breaking': fast push in on the x-ray hand, jolt on the pop."""
    pivot, skin, bones, knuckle = xray_hand_set()
    cam, tgt = common.add_camera((0, -0.85, 1.05), (0, 0, 1.0), lens=50)
    anim.dolly(cam, tgt, (0, -0.85, 1.05), (0, -0.5, 1.02), 1, frames)
    anim.keys(pivot, "rotation_euler", [(1, (0, math.pi, math.radians(25))), (frames, (0, math.pi, math.radians(8)))])
    anim.shake(cam, 1, 10, amount=0.01)


def shot03(frames):
    """'it's actually a bubble forming inside the joint': push in to the knuckle, it glows, a bubble forms."""
    pivot, skin, bones, knuckle = xray_hand_set()
    k = knuckle.matrix_world.translation.copy()
    cam, tgt = common.add_camera((k.x, k.y - 0.5, k.z + 0.02), tuple(k), lens=50)
    anim.dolly(cam, tgt, (k.x * 0.5, k.y - 0.5, k.z + 0.03), (k.x, k.y - 0.17, k.z + 0.01), 1, frames,
               target_start=(k.x * 0.5, k.y, k.z), target_end=tuple(k))
    cam.data.clip_start = 0.005
    knuckle_glow(knuckle, int(frames * 0.15))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.004)
    bub = bpy.context.active_object
    bub.name = "KnuckleBubble"
    bpy.ops.object.shade_smooth()
    bub.parent = knuckle
    bub.location = (0, -0.002, 0)
    xray.assign(bub, xray.xray_skin("KBubbleMat", tint=(1, 1, 1), edge_glow=5.0, blend=0.25))
    f = int(frames * 0.6)
    anim.keys(bub, "scale", [(f, (0.01, 0.01, 0.01)), (f + 5, (1.2, 1.2, 1.2)), (f + 9, (1, 1, 1))])


def shot13(frames):
    """'studies have found no clear link ... arthritis': the healthy hand turns slowly, camera eases back."""
    pivot, skin, bones, knuckle = xray_hand_set()
    cam, tgt = common.add_camera((0, -0.5, 1.03), (0, 0, 1.0), lens=50)
    anim.dolly(cam, tgt, (0, -0.48, 1.03), (0, -0.62, 1.05), 1, frames)
    anim.keys(pivot, "rotation_euler", [(1, (0, math.pi, math.radians(-20))), (frames, (0, math.pi, math.radians(35)))])


# ---------------------------------------------------------------- people and props (shots 1, 9, 11, 12)

def woman_on_sofa(face=False):
    room.import_room()
    room.daylight()
    body, rig = character.build_character("woman")
    if face:
        character.load_face_units(body)
    room.seat(rig)
    return body, rig


def hands_together(rig, f_push=None, push=0.12):
    """Both hands meet in front of her chest, fingers curled (laced); optional push forward at f_push."""
    neck = room.bone_world(rig, "neck01")
    base = neck + Vector((0.33, 0.0, -0.16))               # chest height, in front (she faces +X)
    targets = {}
    for side, dy in (("L", 0.03), ("R", -0.03)):
        tgt = character.arm_ik(rig, side, base + Vector((0, dy, 0)))
        targets[side] = tgt
        if f_push:
            anim.keys(tgt, "location", [(1, tuple(base + Vector((-0.04, dy, -0.02)))),
                                        (max(2, f_push - 8), tuple(base + Vector((0, dy, 0)))),
                                        (f_push, tuple(base + Vector((push, dy, 0.02))))])
    for side in "LR":
        character.curl_fingers(rig, side, 55)
    return targets


def shot01(frames):
    """'When you crack your knuckles': she laces her fingers and pushes her hands out; slow push in."""
    body, rig = woman_on_sofa()
    hands_together(rig, f_push=int(frames * 0.75))
    cam, tgt = common.add_camera((0.25, 0.95, 1.0), (-1.55, 0.2, 0.78), lens=40)
    anim.dolly(cam, tgt, (0.25, 0.95, 1.0), (-0.45, 0.6, 0.92), 1, frames)


def shot09(frames):
    """'That sudden snap is the sound you hear': close-up, eyes close, satisfied smile."""
    body, rig = woman_on_sofa(face=True)
    hands_together(rig)
    head = room.bone_world(rig, "head")
    look = head + Vector((0, 0, 0.08))
    cam, tgt = common.add_camera(tuple(look + Vector((0.75, 0.25, 0.02))), tuple(look), lens=50)
    anim.dolly(cam, tgt, tuple(look + Vector((0.75, 0.25, 0.02))), tuple(look + Vector((0.5, 0.17, 0.0))), 1, frames)
    s = int(frames * 0.2)
    character.face_keys(body, [
        (1, {"eyeBlinkLeft": 0, "eyeBlinkRight": 0, "mouthSmileLeft": 0, "mouthSmileRight": 0, "browInnerUp": 0}),
        (s, {"eyeBlinkLeft": 0, "eyeBlinkRight": 0, "mouthSmileLeft": 0.1, "mouthSmileRight": 0.1}),
        (s + 10, {"eyeBlinkLeft": 0.85, "eyeBlinkRight": 0.85, "mouthSmileLeft": 0.65, "mouthSmileRight": 0.65,
                  "browInnerUp": 0.35}),
        (frames, {"eyeBlinkLeft": 0.8, "eyeBlinkRight": 0.8, "mouthSmileLeft": 0.7, "mouthSmileRight": 0.7,
                  "browInnerUp": 0.3}),
    ])


def _driver(obj, path, index, expr):
    fc = obj.driver_add(path, index)
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = expr


def shot11(frames):
    """'you have to wait around twenty minutes to crack it again': the clock races through 20 minutes."""
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0.1, 0.5), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.active_object
    wall.name = "Wall"
    xray.assign(wall, stage.flat_material("WallMat", (0.86, 0.86, 0.84), emission=0.0))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("models", "wall_clock", "scene.gltf"))
    parts = {o.name.split("_Wall")[0]: o for o in bpy.data.objects if o not in before and o.type == "MESH"}
    centre = Vector((0.0, -0.047, 0.38))                    # dial centre (live step 260)
    for key, turn in (("wall_clock_arrow_minutes", 2 * math.pi / 3), ("wall_clock_arrow_hour", math.pi / 18)):
        piv = bpy.data.objects.new(key + ".pivot", None)
        bpy.context.scene.collection.objects.link(piv)
        piv.location = centre
        bpy.context.view_layer.update()                     # pivot must be in place before re-parenting
        hand_obj = next(o for k, o in parts.items() if k.startswith(key))
        mw = hand_obj.matrix_world.copy()
        hand_obj.parent = piv
        hand_obj.matrix_world = mw
        _driver(piv, "rotation_euler", 1, f"min(frame, {frames}) / {frames} * {turn:.5f}")   # clockwise
    pend = next(o for k, o in parts.items() if k.startswith("wall_clock_pendulum"))
    _driver(pend, "rotation_euler", 1, "0.14 * sin(frame * 0.2618)")
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.6)
    common.add_area_light((-0.8, -1.2, 1.0), (0, 0, 0.35), power=120, size=1.2, color=(1, 0.96, 0.9), name="Key")
    cam, tgt = common.add_camera((0.06, -0.95, 0.38), (0, 0, 0.33), lens=50)
    anim.dolly(cam, tgt, (0.06, -0.95, 0.38), (0.03, -0.7, 0.37), 1, frames)


def shot12(frames):
    """'Well, despite the warnings,': an older man frowns and wags his finger."""
    room.import_room()
    room.daylight()
    body, rig = character.build_character("older_man")
    character.load_face_units(body)
    rig.location = (0.4, 1.0, room.FLOOR_Z)
    bpy.context.view_layer.update()
    character.relax_arms(rig, degrees=48)
    shoulder = room.bone_world(rig, "upperarm01.R")
    tgt = character.arm_ik(rig, "R", shoulder + Vector((0.02, -0.32, 0.05)))
    _driver(tgt, "location", 0, f"{shoulder.x + 0.02:.4f} + 0.045 * sin(frame * 0.75)")   # the wag
    character.curl_fingers(rig, "R", 75, fingers=(3, 4, 5))
    character.curl_fingers(rig, "R", 35, fingers=(1,))
    character.face_keys(body, [(1, {"browDownLeft": 0.7, "browDownRight": 0.7, "mouthFrownLeft": 0.6,
                                    "mouthFrownRight": 0.6, "eyeSquintLeft": 0.3, "eyeSquintRight": 0.3})])
    head = room.bone_world(rig, "head")
    cam, tgt_c = common.add_camera((head.x + 0.1, head.y - 1.5, head.z - 0.1), (head.x, head.y, head.z - 0.15),
                                   lens=40)
    anim.dolly(cam, tgt_c, (head.x + 0.1, head.y - 1.5, head.z - 0.1), (head.x + 0.05, head.y - 1.15, head.z - 0.08),
               1, frames)


SHOTS = {1: shot01, 9: shot09, 11: shot11, 12: shot12, 2: shot02, 3: shot03, 13: shot13, 4: shot04, 5: shot05, 6: shot06, 7: shot07, 8: shot08, 10: shot10}


def build(n, frames, quality="final"):
    clear()
    common.setup_render("CYCLES", samples=48)
    SHOTS[n](frames)
    anim.shot_render_settings(frames, quality=quality)
