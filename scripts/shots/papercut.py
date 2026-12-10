"""Video 4: 'Why Paper Cuts Hurt So Much' - one build function per shot (frames from timeline.json).

Improves on video 3 (goosebumps review in PLAN.md):
  - opens on a close, moving macro (frame 1 already in motion), no static wide opener;
  - a real textured hand model ('Human Left hand 3d model free' by iGauravRajput, CC BY) for the macros,
    with our own fingerprint ridges, instead of the popsicle-like procedural fingertip;
  - a HAIRLESS fingertip skin block (fingertip pads have no hair) with fingerprint ridges and a dense
    forest of nerve endings; a ragged groove cut by the paper (Boolean);
  - lighter signature blue (CUTAWAY_BLUE was navy after the grade);
  - the woman always acts (flinch + grip, turning a letter, shaking and blowing on her finger);
  - left hand everywhere (the hand model is a left hand)."""
import importlib
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from lib import anim, character, common, joint, room, skin, stage, xray
for _m in (anim, common, character, room, xray, joint, stage, skin):
    importlib.reload(_m)
from shots import knuckles as k1
from shots import wrinkles as k2
importlib.reload(k1)
importlib.reload(k2)

BLUE = (0.45, 0.70, 1.0)           # lighter signature blue (goosebumps read navy)
k1.CUTAWAY_BLUE = BLUE             # x-ray hand set reads it at call time
PAIN = (1.0, 0.08, 0.04)
CUT_RED = (0.32, 0.0, 0.01)
AIR = (0.6, 0.88, 1.0)
INDEX_TIP = Vector((0.17, 0.14, 0.95))   # textured hand, imported: palm faces +Y, thumb at +X, fingers +Z


# ================================================================ stage
def blue_stage(target=(0, 0, 0), scale=1.0, flip=False):
    stage.cyclorama(width=200 * scale, depth=80 * scale, height=120 * scale, radius=12 * scale, color=BLUE)
    for o in bpy.data.objects:
        if o.name == "Backdrop":
            o.location = (0, 25 * scale, -6 * scale + target[2])
            if flip:                                   # camera on the +Y side looking towards -Y
                o.location.y = -25 * scale
                o.rotation_euler = (0, 0, math.pi)
    for o in bpy.data.objects:
        if o.name == "Backdrop":
            b = o.data.materials[0].node_tree.nodes["Principled BSDF"]
            b.inputs["Emission Strength"].default_value = 0.45
    stage.studio_lights(target=target, scale=scale)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.3)


def cam_line(frames, start, end, look, look_end=None, lens=50, clip=0.01):
    cam, tgt = common.add_camera(tuple(start), tuple(look), lens=lens)
    cam.data.clip_start = clip
    anim.dolly(cam, tgt, tuple(start), tuple(end), 1, frames,
               target_start=tuple(look), target_end=tuple(look_end if look_end is not None else look))
    return cam, tgt


def glow_keys(mat, frames_values):
    emit = next((n for n in mat.node_tree.nodes if n.type == "EMISSION"), None)
    sock = emit.inputs["Strength"] if emit else skin.emission_socket(mat)
    anim.socket_keys(sock, frames_values)


def emissive(name, color, strength=0.0, rough=0.4):
    m = skin._principled(name, color, rough=rough)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


# ================================================================ the real (textured) left hand
def _fingerprint(mat, centre):
    """Fingerprint ridges: rings of a Wave texture centred on the index pad, faded out away from it."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = tuple(centre)
    nt.links.new(coord.outputs["Object"], sub.inputs[0])
    sq = nt.nodes.new("ShaderNodeMapping")            # rings slightly oval, like a real whorl
    sq.inputs["Scale"].default_value = (1.0, 1.0, 0.7)
    nt.links.new(sub.outputs[0], sq.inputs["Vector"])
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.inputs["Scale"].default_value = 110.0
    wave.inputs["Distortion"].default_value = 2.0
    wave.inputs["Detail"].default_value = 1.0
    nt.links.new(sq.outputs[0], wave.inputs["Vector"])
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "LENGTH"
    nt.links.new(sub.outputs[0], dist.inputs[0])
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 0.025
    fade.inputs["From Max"].default_value = 0.055
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    nt.links.new(dist.outputs["Value"], fade.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(wave.outputs["Color"], mul.inputs[0])
    nt.links.new(fade.outputs["Result"], mul.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.0015
    nt.links.new(mul.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def real_hand(name="LeftHand"):
    """Import the textured left hand, smooth it, lighten the skin to match the woman, add fingerprint ridges.
    Returns (pivot, mesh, pad, normal): pivot is an empty at the index-finger pad; the mesh is its child,
    pad/normal are in the mesh's own coordinates (palm side of the index fingertip)."""
    bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "hand_textured", "scene.gltf"))
    mesh = next(o for o in bpy.context.selected_objects if o.type == "MESH")
    mw = mesh.matrix_world.copy()
    for o in list(bpy.context.selected_objects):
        if o is not mesh:
            bpy.data.objects.remove(o, do_unlink=True)
    mesh.parent = None
    mesh.matrix_world = mw
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mesh.name = name
    import bmesh                                        # close the scan's tiny holes (they read as black specks)
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=16)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh.data)
    bm.free()
    bpy.ops.object.shade_smooth()
    # pad: palm-side vertices around the index fingertip
    probe = INDEX_TIP - Vector((0, 0, 0.035))
    near = [v for v in mesh.data.vertices if (v.co - probe).length < 0.04 and v.normal.y > 0.35]
    pad = sum((v.co for v in near), Vector()) / len(near)
    normal = sum((v.normal for v in near), Vector()).normalized()
    hit, loc, nrm, _ = mesh.ray_cast(pad + normal * 0.05, -normal)
    if hit:
        pad, normal = loc, nrm.normalized()
    sub = mesh.modifiers.new("Smooth", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    mat = mesh.data.materials[0]
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    link = bsdf.inputs["Base Color"].links[0]
    tex_out = link.from_socket
    hs = nt.nodes.new("ShaderNodeHueSaturation")       # lighter, less tanned: matches the woman's skin
    hs.inputs["Saturation"].default_value = 0.95
    hs.inputs["Value"].default_value = 1.12
    lift = nt.nodes.new("ShaderNodeMix")                # hide the texture's black specks (Lighten)
    lift.data_type = "RGBA"
    lift.blend_type = "LIGHTEN"
    lift.inputs["Factor"].default_value = 1.0
    lift.inputs[7].default_value = (0.42, 0.27, 0.21, 1.0)
    nt.links.new(tex_out, lift.inputs[6])
    tex_out = lift.outputs[2]
    nt.links.new(tex_out, hs.inputs["Color"])
    nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Subsurface Weight"].default_value = 0.25
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    bsdf.inputs["Subsurface Scale"].default_value = 0.004
    bsdf.inputs["Specular IOR Level"].default_value = 0.4
    _fingerprint(mat, pad)
    pivot = bpy.data.objects.new(name + ".pivot", None)
    bpy.context.scene.collection.objects.link(pivot)
    mesh.parent = pivot
    mesh.location = -pad
    return pivot, mesh, pad, normal


def orient(pivot, pad_dir, finger_dir, normal, roll=0.0, pitch=0.0):
    """Turn the hand so its pad normal points along pad_dir and the finger (mesh +Z) along finger_dir."""
    n = normal.normalized()
    f = Vector((0, 0, 1))
    f = (f - n * f.dot(n)).normalized()
    local = Matrix((f.cross(n), f, n)).transposed()                # columns: side, finger, normal
    pd, fd = Vector(pad_dir).normalized(), Vector(finger_dir).normalized()
    world = Matrix((fd.cross(pd), fd, pd)).transposed()
    rot = Euler((pitch, roll, 0)).to_matrix() @ world @ local.inverted()
    pivot.rotation_mode = "QUATERNION"
    pivot.rotation_quaternion = rot.to_quaternion()


def touch_offset(pivot, mesh, pad):
    """Height to add to the pivot so the lowest skin point near the index pad (within 2.5 cm along the edge
    line y=0) rests at z=0: the pad, not the pivot guess, meets the paper."""
    pivot.location = (0, 0, 0)
    bpy.context.view_layer.update()
    mw = mesh.matrix_world
    low = min((mw @ v.co).z for v in mesh.data.vertices
              if (v.co - pad).length < 0.05 and abs((mw @ v.co).y) < 0.006)
    return -low


def cut_line(mesh, pad, normal, half=0.03, depth=-0.0002, radius=0.0005, n=14):
    """Thin red cut across the pad (mesh side direction), snapped onto the skin by ray casts."""
    side = Vector((0, 0, 1)).cross(normal).normalized()
    pts = []
    for i in range(n):
        t = -half + 2 * half * i / (n - 1)
        o = pad + side * t + normal * 0.03
        hit, loc, nrm, _ = mesh.ray_cast(o, -normal)
        if hit:
            pts.append(tuple(loc + nrm * depth + Vector((0, 0, 0.0004 * math.sin(i * 1.7)))))
    c = skin._tube("Cut", pts, radius, emissive("CutMat", CUT_RED, 0.0, rough=0.2), resolution=8)
    c.parent = mesh
    return c


def paper_mat(name="Paper"):
    m = skin._principled(name, (0.93, 0.93, 0.9), rough=0.75, sss=0.1)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 400.0
    noise.inputs["Detail"].default_value = 8.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def sheet(width=1.0, height=1.4, thick=0.004, name="Sheet"):
    """Upright sheet in the XZ plane, top edge at z=0, origin at its bottom edge (so it can rock)."""
    bpy.ops.mesh.primitive_plane_add(size=1)
    s = bpy.context.active_object
    s.name = name
    s.scale = (width, height, 1)
    s.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for v in s.data.vertices:
        v.co.z += height / 2
    s.location = (0, 0, -height)
    sol = s.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = thick
    sol.offset = 0
    xray.assign(s, paper_mat())
    return s


# ---------------------------------------------------------------- 1: finger slides along the paper edge
def shot01(frames):
    """'When you slide your finger along a sheet of paper,': macro, already moving in frame 1; the pad
    drags along the top edge, the sheet bends and snaps back, the red line starts on the pad."""
    blue_stage(target=(0, 0, 0), scale=0.08, flip=True)
    pivot, mesh, pad, normal = real_hand()
    orient(pivot, (0, 0, -1), (0, 1, 0), normal, roll=math.radians(22), pitch=math.radians(-4))
    drop = touch_offset(pivot, mesh, pad)
    s = sheet()
    f_on, f_off = 1, int(frames * 0.66)
    anim.keys(pivot, "location", [(1, (-0.10, 0.0, drop - 0.003)), (f_off, (0.07, 0.0, drop - 0.004)),
                                  (f_off + 8, (0.10, 0.0, drop + 0.04)), (frames, (0.12, 0.0, drop + 0.09))])
    anim.keys(s, "rotation_euler", [(1, (math.radians(3.0), 0, 0)), (f_off - 4, (math.radians(4.0), 0, 0)),
                                    (f_off + 3, (math.radians(-2.5), 0, 0)), (f_off + 9, (math.radians(1.0), 0, 0)),
                                    (f_off + 15, (0, 0, 0))])
    c = cut_line(mesh, pad, normal)
    c.data.bevel_factor_end = 0.0
    c.data.keyframe_insert("bevel_factor_end", frame=int(frames * 0.2))
    c.data.bevel_factor_end = 1.0
    c.data.keyframe_insert("bevel_factor_end", frame=f_off)
    glow_keys(c.data.materials[0], [(f_off, 0.0), (frames, 1.5)])
    cam_line(frames, (0.47, 0.37, 0.13), (0.37, 0.29, 0.10), (-0.01, 0.0, 0.0), (0.02, 0.0, 0.0), lens=50)


# ---------------------------------------------------------------- 2: the cut opens on the pad
def shot02(frames):
    """'a tiny cut': extreme close, pad towards the camera, the thin red line opens and glows."""
    blue_stage(target=(0, 0, 0), scale=0.08)
    pivot, mesh, pad, normal = real_hand()
    orient(pivot, (0, -1, 0), (0, 0, 1), normal, roll=0, pitch=0)
    c = cut_line(mesh, pad, normal)
    anim.keys(c.data, "bevel_depth", [(1, 0.0003), (frames, 0.0008)])
    glow_keys(c.data.materials[0], [(1, 0.2), (frames, 0.9)])
    cam_line(frames, (0.0, -0.26, 0.005), (0.0, -0.17, 0.0), (0, 0, 0), lens=60)
    anim.shake(bpy.context.scene.camera, 2, 8, amount=0.002)


# ================================================================ the woman (left hand cut)
def woman(face=True):
    body, rig = k1.woman_on_sofa(face=face)
    neck = room.bone_world(rig, "neck01")
    return body, rig, neck


def letter(location, rotation=(0, 0, 0), size=(0.21, 0.15)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=location, rotation=rotation)
    p = bpy.context.active_object
    p.name = "Letter"
    p.scale = (*size, 1)
    sol = p.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.0008
    xray.assign(p, paper_mat("LetterPaper"))
    return p


def palm_dir(rig, side="L"):
    """World direction the index pad faces: where the fingertip moves when the finger curls."""
    b2 = rig.pose.bones[f"finger2-2.{side}"]
    b2.rotation_mode = "XYZ"
    bpy.context.view_layer.update()
    t0 = room.bone_world(rig, f"finger2-3.{side}", tail=True)
    old = b2.rotation_euler.copy()
    b2.rotation_euler = (math.radians(40), 0, 0)
    bpy.context.view_layer.update()
    t1 = room.bone_world(rig, f"finger2-3.{side}", tail=True)
    b2.rotation_euler = old
    bpy.context.view_layer.update()
    return (t1 - t0).normalized()


def finger_cut(rig, side="L"):
    """Small red cut on the index pad, parented to the last finger bone so it bends with the finger."""
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    head = room.bone_world(rig, f"finger2-3.{side}")
    tail = room.bone_world(rig, f"finger2-3.{side}", tail=True)
    pd = palm_dir(rig, side)
    axis = (tail - head).normalized()
    across = axis.cross(pd).normalized()
    centre = head.lerp(tail, 0.55) + pd * 0.0062
    pts = [tuple(centre + across * t + pd * (-0.0018 * (t / 0.006) ** 2)) for t in (-0.006, -0.003, 0, 0.003, 0.006)]
    c = skin._tube("FingerCut", pts, 0.0006, emissive("FingerCutMat", CUT_RED, 1.0, rough=0.2), resolution=8)
    follow_bone(c, rig, f"finger2-3.{side}")
    return c, centre, pd


def follow_bone(obj, rig, bone):
    """Stick an object to a bone where it is now (Child Of with the current bone matrix as inverse)."""
    con = obj.constraints.new("CHILD_OF")
    con.target = rig
    con.subtarget = bone
    con.inverse_matrix = (rig.matrix_world @ rig.pose.bones[bone].matrix).inverted()


def pain_rings(parent_obj, centre, pd, f0, frames, every=12):
    """Red glowing rings that swell out of the fingertip and fade (the sting), repeating."""
    mat = xray.glow("PainRing", PAIN, strength=6.0, alpha=0.8)
    i = 0
    for start in range(f0, frames, every):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.01, minor_radius=0.0012, location=tuple(centre))
        r = bpy.context.active_object
        r.name = f"Pain.{i}"
        r.rotation_euler = pd.to_track_quat("Z", "Y").to_euler()
        xray.assign(r, mat if i == 0 else mat.copy())
        m = r.data.materials[0]
        anim.keys(r, "scale", [(start, (0.4, 0.4, 0.4)), (start + every + 4, (3.2, 3.2, 3.2))])
        mix = next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER")
        anim.socket_keys(mix.inputs["Fac"],
                         [(start - 1, 0.0), (start, 0.85), (start + every + 4, 0.0)])
        if parent_obj is not None:
            r.parent = parent_obj
            r.location = (0, 0, 0)
            r.rotation_euler = (pd.to_track_quat("Z", "Y") @ parent_obj.matrix_world.to_quaternion().inverted()).to_euler()
        i += 1


def shot03(frames):
    """'can hurt more than a much bigger wound.': opening a letter, she flinches, yanks her left hand back
    and grips the finger with her right hand, wincing."""
    body, rig, neck = woman()
    f = int(frames * 0.18)
    hold_l = neck + Vector((0.36, 0.10, -0.42))
    back_l = neck + Vector((0.24, 0.06, -0.24))
    tl = character.arm_ik(rig, "L", hold_l, pole=neck + Vector((-0.2, 0.6, -0.5)), pole_angle=90)
    anim.keys(tl, "location", [(1, tuple(hold_l)), (f, tuple(hold_l + Vector((0.01, 0, 0.01)))),
                               (f + 6, tuple(back_l)), (frames, tuple(back_l + Vector((0, 0, -0.02))))])
    hold_r = neck + Vector((0.36, -0.08, -0.43))
    grip_r = back_l + Vector((0.035, -0.05, -0.005))
    tr = character.arm_ik(rig, "R", hold_r, pole=neck + Vector((-0.2, -0.6, -0.5)), pole_angle=90)
    anim.keys(tr, "location", [(1, tuple(hold_r)), (f + 4, tuple(hold_r)), (f + 14, tuple(grip_r)),
                               (frames, tuple(grip_r + Vector((0, 0, -0.02))))])
    character.curl_fingers(rig, "L", 12, fingers=(2,), frame=1)
    character.curl_fingers(rig, "L", 35, fingers=(3, 4, 5), frame=1)
    character.curl_fingers(rig, "R", 25, frame=1)
    character.curl_fingers(rig, "R", 25, frame=f + 6)
    character.curl_fingers(rig, "R", 65, frame=f + 14)
    let = letter(tuple(hold_l + Vector((0.07, 0.0, -0.02))), rotation=(0, math.radians(-15), 0))
    anim.keys(let, "location", [(1, tuple(let.location)), (f, tuple(let.location)),
                                (f + 14, tuple(let.location + Vector((0.05, 0.02, -0.32))))])
    anim.keys(let, "rotation_euler", [(f, tuple(let.rotation_euler)), (f + 14, (0.6, -0.9, 0.4))])
    character.face_keys(body, [
        (1, {"browDownLeft": 0, "browDownRight": 0, "eyeSquintLeft": 0, "eyeSquintRight": 0,
             "mouthStretchLeft": 0, "mouthStretchRight": 0, "noseSneerLeft": 0, "noseSneerRight": 0,
             "jawOpen": 0, "browInnerUp": 0.1}),
        (f, {"browDownLeft": 0, "browDownRight": 0, "jawOpen": 0.0}),
        (f + 5, {"browDownLeft": 0.8, "browDownRight": 0.8, "eyeSquintLeft": 0.8, "eyeSquintRight": 0.8,
                 "mouthStretchLeft": 0.7, "mouthStretchRight": 0.7, "noseSneerLeft": 0.5, "noseSneerRight": 0.5,
                 "jawOpen": 0.25, "browInnerUp": 0.5}),
        (frames, {"browDownLeft": 0.6, "browDownRight": 0.6, "eyeSquintLeft": 0.6, "eyeSquintRight": 0.6,
                  "mouthStretchLeft": 0.5, "mouthStretchRight": 0.5, "jawOpen": 0.1}),
    ])
    look = neck + Vector((0.12, 0.04, -0.12))
    s = look + Vector((1.25, 0.55, 0.06))
    e = look + Vector((1.0, 0.44, 0.04))
    cam, _ = cam_line(frames, s, e, look, lens=45, clip=0.05)
    anim.shake(cam, f + 4, f + 14, amount=0.008)


def shot11(frames):
    """'Every time you bend your finger,': close on her left hand turning a letter page; the cut finger bends."""
    body, rig, neck = woman(face=False)
    hand_at = neck + Vector((0.36, 0.10, -0.30))
    character.arm_ik(rig, "L", hand_at, pole=neck + Vector((-0.2, 0.6, -0.5)), pole_angle=90)
    character.curl_fingers(rig, "L", 30, fingers=(3, 4, 5))
    bpy.context.view_layer.update()
    c, centre, pd = finger_cut(rig, "L")
    seq = [(1, 5), (int(frames * 0.35), 70), (int(frames * 0.6), 70), (frames, 15)]
    for fr, deg in seq:
        character.curl_fingers(rig, "L", deg, fingers=(2,), frame=fr)
    let = letter(tuple(hand_at + Vector((0.08, 0.0, -0.05))), rotation=(0, math.radians(-8), math.radians(5)))
    page = letter(tuple(hand_at + Vector((0.08, 0.0, -0.045))), rotation=(0, math.radians(-8), math.radians(5)))
    page.name = "Page"
    anim.keys(page, "rotation_euler", [(int(frames * 0.3), tuple(page.rotation_euler)),
                                       (int(frames * 0.75), (math.radians(35), math.radians(-8), math.radians(5)))])
    s = centre + Vector((0.24, 0.14, 0.22))
    e = centre + Vector((0.18, 0.10, 0.17))
    cam_line(frames, s, e, centre, lens=50, clip=0.01)


def shot13(frames):
    """'which is why it keeps stinging.': she shakes her left hand and blows on the fingertip, red pain
    pulses swell from it; eased pull-out."""
    body, rig, neck = woman()
    near_mouth = neck + Vector((0.22, 0.14, -0.07))
    tl = character.arm_ik(rig, "L", near_mouth, pole=neck + Vector((-0.1, 0.6, -0.6)), pole_angle=90)
    k1._driver(tl, "location", 1, f"{near_mouth.y:.4f} + 0.018 * sin(frame * 1.3)")
    character.curl_fingers(rig, "L", 8, fingers=(2,))
    character.curl_fingers(rig, "L", 30, fingers=(3, 4, 5))
    bpy.context.view_layer.update()
    c, centre, pd = finger_cut(rig, "L")
    tip_empty = bpy.data.objects.new("TipFollow", None)
    bpy.context.scene.collection.objects.link(tip_empty)
    tip_empty.location = centre
    follow_bone(tip_empty, rig, "finger2-3.L")
    pain_rings(tip_empty, centre, pd, 2, frames, every=13)
    character.face_keys(body, [
        (1, {"mouthPucker": 0.2, "mouthFunnel": 0.2, "cheekPuff": 0.0, "eyeSquintLeft": 0.5,
             "eyeSquintRight": 0.5, "browDownLeft": 0.4, "browDownRight": 0.4}),
        (int(frames * 0.3), {"mouthPucker": 0.85, "mouthFunnel": 0.7, "cheekPuff": 0.6}),
        (int(frames * 0.7), {"mouthPucker": 0.8, "mouthFunnel": 0.6, "cheekPuff": 0.5}),
        (frames, {"mouthPucker": 0.3, "mouthFunnel": 0.2, "cheekPuff": 0.1}),
    ])
    head = room.bone_world(rig, "head")
    look = head.lerp(centre, 0.5)
    s = look + Vector((0.55, 0.22, 0.02))
    e = look + Vector((0.95, 0.38, 0.05))
    cam_line(frames, s, e, look, lens=45, clip=0.02)


# ================================================================ 4: x-ray hand, dense nerve endings at the tips
def shot04(frames):
    """'This is because your fingertips are packed': x-ray hand on blue, nerves light up, a dense bright web
    blooms at every fingertip; the camera pushes in towards the tips."""
    pivot, skin_obj, bones, knuckle = k1.xray_hand_set()
    curves, wrist, tips, mat = skin.hand_nerves(bones)
    for c in curves:
        skin.grow(c, 1, int(frames * 0.45))
    web = xray.glow("TipWeb", skin.NERVE, strength=0.0, alpha=1.0)
    random.seed(4)
    for k, t in enumerate(tips):
        for j in range(14):
            d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 0.3))).normalized()
            p0 = t + Vector((0, -0.007, 0))
            p1 = p0 + d * random.uniform(0.004, 0.009)
            p2 = p1 + (d + Vector((random.uniform(-.5, .5), random.uniform(-.5, .5), 0))).normalized() * 0.004
            br = skin._tube(f"Web.{k}.{j}", [tuple(p0), tuple(p1), tuple(p2)], 0.0006, web, resolution=6)
            br.parent = bones
    glow_keys(web, [(int(frames * 0.35), 0.0), (int(frames * 0.7), 12.0), (frames, 9.0)])
    bpy.context.view_layer.update()
    wt = [bones.matrix_world @ t for t in tips]
    look0 = sum(wt, Vector()) / len(wt)
    top = max(wt, key=lambda p: p.z)
    cam_line(frames, look0 + Vector((0, -0.75, -0.06)), top.lerp(look0, 0.4) + Vector((0, -0.22, -0.01)),
             look0 + Vector((0, 0, -0.06)), top.lerp(look0, 0.4), lens=50)
    pivot.rotation_euler = (0, math.pi, math.radians(4))


# ================================================================ fingertip skin block (hairless)
def tip_block(res=(260, 160), endings=True, groove=None):
    """Cut-open block of fingertip pad skin (cutaway scale, 6 x 3.6, top at z=0, cut face towards -Y).
    No hairs. Fingerprint ridges on top, epidermis / dermis / fat, two blood vessels, a nerve trunk and many
    nerve endings rising to just under the ridges (the ones on the cut face show).
    groove: None or dict(width=0.35, depth=0.85) - a ragged Boolean groove along Y at x=0, grown by
    out['cutter'].scale.y (0..1) from the back towards the face."""
    w, d = 6.0, 3.6
    out = {}
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=res[0], y_subdivisions=res[1], size=1)
    top = bpy.context.active_object
    top.name = "Epidermis"
    top.scale = (w, d, 1)
    bpy.ops.object.transform_apply(scale=True)
    tex = bpy.data.textures.new("Ridges", "WOOD")       # fingerprint ridges running along Y
    tex.wood_type = "BANDS"
    tex.noise_basis_2 = "SIN"
    tex.noise_scale = 0.4
    tex.turbulence = 0.4
    rid = top.modifiers.new("Ridges", "DISPLACE")
    rid.texture = tex
    rid.texture_coords = "LOCAL"
    rid.direction = "Z"
    rid.strength = 0.045
    rid.mid_level = 0.5
    ex = bpy.data.objects.new("RidgeAxis", None)        # bands vary along X
    bpy.context.scene.collection.objects.link(ex)
    ex.rotation_euler = (0, 0, math.radians(90))
    rid.texture_coords = "OBJECT"
    rid.texture_coords_object = ex
    sol = top.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.4
    sol.offset = -1
    bpy.ops.object.shade_smooth()
    xray.assign(top, skin._principled("EpidermisMat", (0.88, 0.64, 0.55), rough=0.5, sss=0.15))
    out["top"] = top
    dermis = skin._box("Dermis", (w, d, 1.45), (0, 0, -0.4 - 0.725),
                       skin._principled("DermisMat", (0.9, 0.5, 0.5), rough=0.6, sss=0.2))
    skin._box("Fat", (w, d, 1.0), (0, 0, -1.85 - 0.5), skin._principled("FatMat", skin.FAT, rough=0.5, sss=0.2))
    y0 = -d / 2
    vmat = skin._principled("VesselMat", skin.VESSEL, rough=0.25, coat=0.5, emit=0.35)
    out["vessel_mat"] = vmat
    out["vessels"] = [
        skin._tube("Vessel.1", [(-w / 2 - 0.1, y0, -1.1), (-1.5, y0, -1.2), (0.5, y0, -1.05), (w / 2 + 0.1, y0, -1.15)], 0.16, vmat),
        skin._tube("Vessel.2", [(-w / 2 - 0.1, y0 + 0.8, -1.35), (-0.5, y0 + 0.8, -1.3), (1.5, y0 + 0.8, -1.4), (w / 2 + 0.1, y0 + 0.8, -1.3)], 0.13, vmat),
    ]
    nmat = skin._principled("TrunkMat", skin.NERVE, rough=0.35, emit=1.0)
    out["trunk_mat"] = nmat
    out["trunk"] = skin._tube("NerveTrunk", [(-w / 2 - 0.1, y0, -1.62), (-1.6, y0, -1.55),
                                             (0.2, y0, -1.68), (1.6, y0, -1.55),
                                             (w / 2 + 0.1, y0, -1.6)], 0.085, nmat)
    out["endings"] = []
    if endings:
        random.seed(12)
        xs = [-2.7 + 5.4 * i / 33 for i in range(34)]
        for i, x in enumerate(xs):                       # a dense forest on the cut face
            x += random.uniform(-0.05, 0.05)
            yy = y0 - random.uniform(0.03, 0.07)
            ztop = -0.47 + random.uniform(-0.04, 0.03)
            pts = [(x + random.uniform(-0.25, 0.25), yy, -1.58), (x + random.uniform(-0.12, 0.12), yy, -1.05),
                   (x, yy, ztop)]
            out["endings"].append(_ending(f"End.{i}", pts, i))
        for i in range(10):                              # a line of endings along the groove path (x ~ 0)
            yy = y0 + 0.4 + i * 0.32
            x = random.uniform(-0.12, 0.12)
            pts = [(x + random.uniform(-0.3, 0.3), yy, -1.58), (x * 0.5, yy, -1.0), (x, yy, -0.5)]
            e = _ending(f"GrooveEnd.{i}", pts, 100 + i)
            e["y"] = yy
            out.setdefault("groove_endings", []).append(e)
    grooves = groove if isinstance(groove, list) else ([groove] if groove else [])
    out["cutters"] = []
    for k, g in enumerate(grooves):
        c = _groove_cutter(g.get("width", 0.35), g.get("depth", 0.85), d,
                           ragged=g.get("ragged", True), name=g.get("name", "Cutter"))
        c.location.x = g.get("x", 0.0)
        out["cutters"].append(c)
        for o in (top, dermis):
            b = o.modifiers.new(f"Groove.{k}", "BOOLEAN")
            b.operation = "DIFFERENCE"
            b.solver = "MANIFOLD"
            b.object = c
    if out["cutters"]:
        out["cutter"] = out["cutters"][0]
    return out


def _ending(name, pts, seed):
    mat = skin._principled(name + ".mat", skin.NERVE, rough=0.35)
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*skin.NERVE, 1)
    b.inputs["Emission Strength"].default_value = 0.4
    t = skin._tube(name, pts, 0.03, mat, resolution=8)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.075, location=pts[-1])
    bulb = bpy.context.active_object
    bulb.name = name + ".bulb"
    bulb.scale = (0.8, 0.8, 1.3)
    bpy.ops.object.shade_smooth()
    xray.assign(bulb, mat)
    return {"tube": t, "bulb": bulb, "mat": mat, "x": pts[-1][0]}


def _groove_cutter(width, depth, d, ragged=True, name="Cutter"):
    """Ragged V-shaped cutter along Y. Origin at the back edge (y=+d/2); scale.y 0..1 extends it to the face."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    c = bpy.context.active_object
    c.name = name
    c.scale = (width, d + 0.4, depth + 0.4)
    bpy.ops.object.transform_apply(scale=True)
    for v in c.data.vertices:
        v.co.y -= (d + 0.4) / 2                         # from y=0 back to y=-(d+0.4)
        v.co.z = v.co.z - (depth + 0.4) / 2 + 0.4       # top at +0.4, bottom at -depth
        if v.co.z < 0:
            v.co.x *= 0.35                              # V-ish bottom
    if ragged:
        sub = c.modifiers.new("Sub", "SUBSURF")
        sub.subdivision_type = "SIMPLE"
        sub.levels = sub.render_levels = 5
        tex = bpy.data.textures.new(name + ".rag", "CLOUDS")
        tex.noise_scale = 0.12
        dis = c.modifiers.new("Rag", "DISPLACE")
        dis.texture = tex
        dis.strength = 0.12
    else:                                               # clean blade slit (a tiny wobble keeps the Boolean happy)
        sub = c.modifiers.new("Sub", "SUBSURF")
        sub.subdivision_type = "SIMPLE"
        sub.levels = sub.render_levels = 3
        tex = bpy.data.textures.new(name + ".rag", "CLOUDS")
        dis = c.modifiers.new("Rag", "DISPLACE")
        dis.texture = tex
        dis.strength = 0.004
    c.location = (0, d / 2, 0)
    c.display_type = "WIRE"
    c.hide_render = True
    return c


def block_stage():
    blue_stage(target=(0, 0, -0.9), scale=1.6)
    bpy.context.scene.view_settings.exposure = 0.0


# ---------------------------------------------------------------- 5: nerve endings light up one by one
def shot05(frames):
    """'with more nerve endings than almost anywhere else on your body.': the hairless fingertip block, its
    nerve endings flicker on one after another along the cut face."""
    block_stage()
    b = tip_block()
    glow_keys(b["trunk_mat"], [(1, 1.0), (int(frames * 0.2), 6.0)])
    order = sorted(b["endings"], key=lambda e: e["x"])
    for i, e in enumerate(order):
        f0 = 6 + int(i * frames * 0.6 / len(order))
        glow_keys(e["mat"], [(f0, 0.4), (f0 + 3, 14.0), (f0 + 8, 6.0)])
    cam_line(frames, (1.2, -8.6, 0.9), (0.9, -7.2, 0.55), (0, -1.6, -0.9), (0, -1.6, -0.95), lens=40, clip=0.05)


# ================================================================ jagged paper edge
def paper_slab(length=4.0, height=1.6, thick=0.22, fibres=160, seed=3, name="Slab"):
    """Paper seen under a microscope: a slab (length along X, thickness along Y) whose top edge (z=0) is torn
    into saw-like teeth with loose cellulose fibres sticking out. Origin at the middle of the top edge."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    s = bpy.context.active_object
    s.name = name
    s.scale = (length, thick, height)
    s.location = (0, 0, -height / 2)
    bpy.ops.object.transform_apply(location=True, scale=True)
    sub = s.modifiers.new("Sub", "SUBSURF")
    sub.subdivision_type = "SIMPLE"
    sub.levels = sub.render_levels = 6
    vg = s.vertex_groups.new(name="Edge")               # only the top edge is torn
    vg.add([v.index for v in s.data.vertices if v.co.z > -0.01], 1.0, "REPLACE")
    random.seed(seed)
    tex = bpy.data.textures.new(name + ".teeth", "VORONOI")
    tex.noise_scale = 0.16
    teeth = s.modifiers.new("Teeth", "DISPLACE")
    teeth.texture = tex
    teeth.direction = "Z"
    teeth.vertex_group = "Edge"
    teeth.strength = 0.4
    tex2 = bpy.data.textures.new(name + ".fuzz", "CLOUDS")
    tex2.noise_scale = 0.05
    fuzz = s.modifiers.new("Fuzz", "DISPLACE")
    fuzz.texture = tex2
    fuzz.strength = 0.06
    xray.assign(s, paper_mat(name + ".mat"))
    fmat = skin._principled(name + ".fibre", (0.95, 0.94, 0.9), rough=0.6, sss=0.3)
    for i in range(fibres):
        x = random.uniform(-length / 2, length / 2)
        y = random.uniform(-thick / 2, thick / 2)
        z = random.uniform(-0.12, 0.05)
        d = Vector((random.uniform(-0.8, 0.8), random.uniform(-0.6, 0.6), random.uniform(0.3, 1.0))).normalized()
        L = random.uniform(0.08, 0.3)
        mid = Vector((x, y, z)) + d * L * 0.5 + Vector((random.uniform(-.03, .03), random.uniform(-.03, .03), 0))
        f = skin._tube(f"{name}.fib.{i}", [(x, y, z), tuple(mid), tuple(Vector((x, y, z)) + d * L)],
                       random.uniform(0.005, 0.011), fmat, resolution=6)
        f.parent = s
    return s


def shot06(frames):
    """'Under a microscope, the paper's edge is jagged like a saw,': push along the torn edge, fibres stick
    out; a yellow arrow runs along the teeth."""
    blue_stage(target=(0, 0, -0.3), scale=0.9)
    slab = paper_slab(length=6.0)
    slab.rotation_euler = (0, 0, math.radians(-12))
    arr = joint.arrow("EdgeArrow", length=1.6, location=(-1.1, -0.35, 0.5), rotation=(0, math.radians(90), math.radians(-12)))
    arr.scale = (0.5, 0.5, 0.5)
    anim.keys(arr, "scale", [(int(frames * 0.45), (0.001, 0.001, 0.001)), (int(frames * 0.55), (0.5, 0.5, 0.5))])
    anim.keys(arr, "location", [(int(frames * 0.55), (-1.1, -0.35, 0.5)), (frames, (-0.3, -0.52, 0.5))])
    cam_line(frames, (-3.4, -2.6, 1.5), (-2.5, -1.9, 1.05), (0.6, 0.2, -0.15), (0.5, 0.15, -0.15), lens=40, clip=0.02)


# ---------------------------------------------------------------- 7: the paper rips through the skin
def shot07(frames):
    """'so it rips through these nerves': the jagged edge drags across the fingertip block, leaving a ragged
    groove; the nerve endings in its path flash red."""
    block_stage()
    b = tip_block(groove={"width": 0.42, "depth": 0.85})
    glow_keys(b["trunk_mat"], [(1, 6.0)])
    for e in b["endings"]:
        glow_keys(e["mat"], [(1, 6.0)])
    cutter = b["cutter"]
    f0, f1 = 3, int(frames * 0.85)
    anim.keys(cutter, "scale", [(f0, (1, 0.001, 1)), (f1, (1, 1, 1))])
    slab = paper_slab(length=3.2, height=1.8, thick=0.16, name="CutSlab")
    slab.rotation_euler = (math.pi, 0, math.radians(90))      # along Y, torn edge down
    d = 3.6
    # the slab front (towards the face, -Y) follows the cutter front: y_front = d/2 - (d+0.4) * scale
    def front(sc):
        return d / 2 - (d + 0.4) * sc
    anim.keys(slab, "location", [(f0, (0, front(0.0) + 1.6, -0.62)), (f1, (0, front(1.0) + 1.6, -0.62)),
                                 (frames, (0, front(1.0) + 1.2, -0.3))])
    for e in b.get("groove_endings", []):                # flash red as the edge passes them
        sc = (d / 2 - e["y"]) / (d + 0.4)
        fe = int(f0 + (f1 - f0) * sc)
        bsdf = e["mat"].node_tree.nodes["Principled BSDF"]
        anim.socket_keys(bsdf.inputs["Emission Color"], [(fe - 1, (*skin.NERVE, 1)), (fe + 1, (*PAIN, 1))])
        glow_keys(e["mat"], [(fe - 1, 3.0), (fe + 1, 20.0), (fe + 8, 9.0)])
    for e in b["endings"]:                               # the face ones right under the groove too
        if abs(e["x"]) < 0.3:
            bsdf = e["mat"].node_tree.nodes["Principled BSDF"]
            anim.socket_keys(bsdf.inputs["Emission Color"], [(f1 - 2, (*skin.NERVE, 1)), (f1, (*PAIN, 1))])
            glow_keys(e["mat"], [(f1 - 2, 6.0), (f1, 22.0)])
    cam_line(frames, (2.6, -6.8, 3.6), (2.0, -5.6, 2.8), (0, -0.6, -0.5), (0, -1.0, -0.6), lens=38, clip=0.05)


# ---------------------------------------------------------------- 8: blade vs paper
def shot08(frames):
    """'instead of slicing cleanly.': one fingertip block, two cuts side by side: a smooth steel blade leaves
    a clean narrow slit (left), the paper a torn, messy groove (right)."""
    block_stage()
    f0, f1 = 2, int(frames * 0.6)
    b = tip_block(endings=False, groove=[
        {"x": -1.4, "width": 0.1, "depth": 0.75, "ragged": False, "name": "CutterBlade"},
        {"x": 1.4, "width": 0.5, "depth": 0.85, "ragged": True, "name": "CutterPaper"}])
    for c in b["cutters"]:
        anim.keys(c, "scale", [(f0, (1, 0.001, 1)), (f1, (1, 1, 1))])
    steel = skin._principled("Steel", (0.42, 0.44, 0.48), rough=0.3)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.6
    bpy.ops.mesh.primitive_cube_add(size=1)
    blade = bpy.context.active_object
    blade.name = "Blade"
    blade.scale = (0.05, 2.2, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    for v in blade.data.vertices:
        if v.co.z < 0:
            v.co.x = 0.0                                  # sharp bottom edge
    xray.assign(blade, steel)
    slab = paper_slab(length=2.4, height=1.4, thick=0.14, fibres=80, name="CmpSlab")
    slab.rotation_euler = (math.pi, 0, math.radians(90))
    d = 3.6
    for obj, x, z, back in ((blade, -1.4, -0.25, 1.1), (slab, 1.4, -0.62, 1.2)):
        def at(sc):
            return d / 2 - (d + 0.4) * sc + back
        anim.keys(obj, "location", [(f0, (x, at(0.0), z)), (f1, (x, at(1.0), z)), (frames, (x, at(1.0) - 0.3, z + 1.2))])
    cam_line(frames, (0.0, -7.4, 4.0), (0.0, -6.3, 3.3), (0, -0.8, -0.5), lens=32, clip=0.05)


# ---------------------------------------------------------------- 9, 10, 12: the shallow groove
def groove_block(width=0.42, endings_red=True):
    block_stage()
    b = tip_block(groove={"width": width, "depth": 0.85})
    glow_keys(b["trunk_mat"], [(1, 5.0)])
    reds = []
    for e in b["endings"] + b.get("groove_endings", []):
        exposed = abs(e["x"]) < 0.3 or "y" in e
        bsdf = e["mat"].node_tree.nodes["Principled BSDF"]
        if exposed and endings_red:
            bsdf.inputs["Emission Color"].default_value = (*PAIN, 1)
            bsdf.inputs["Base Color"].default_value = (*PAIN, 1)
            reds.append(e)
        bsdf.inputs["Emission Strength"].default_value = 10.0 if exposed else 3.0
    return b, reds


def shot09(frames):
    """'And because the cut is so shallow, it barely bleeds,': close on the face: the groove stops well above
    the red blood vessels; a yellow arrow marks the gap; a single bead of blood swells in the groove."""
    b, reds = groove_block()
    anim.socket_keys(skin.emission_socket(b["vessel_mat"]), [(1, 0.35), (int(frames * 0.5), 1.6), (frames, 0.8)])
    arr = joint.arrow("GapArrow", length=1.0, location=(0.75, -1.85, -0.95), rotation=(0, 0, 0))
    arr.scale = (0.35, 0.35, 0.35)
    anim.keys(arr, "scale", [(int(frames * 0.3), (0.001, 0.001, 0.001)), (int(frames * 0.4), (0.35, 0.35, 0.35))])
    blood = skin._principled("Blood", (0.45, 0.0, 0.01), rough=0.08, coat=1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.17, location=(0.0, -0.9, -0.62))
    bead = bpy.context.active_object
    bead.name = "BloodBead"
    bpy.ops.object.shade_smooth()
    xray.assign(bead, blood)
    anim.keys(bead, "scale", [(int(frames * 0.5), (0.001, 0.001, 0.001)), (int(frames * 0.85), (1, 1, 0.8))])
    cam_line(frames, (1.3, -7.2, 0.4), (1.0, -5.9, 0.1), (0.2, -1.6, -0.8), lens=40, clip=0.05)


def shot10(frames):
    """'so no clot forms to cover the exposed nerves.': an amber clot film tries to form over the groove and
    fades away; the red nerve tips stay bare and pulse."""
    b, reds = groove_block()
    clot = skin._principled("Clot", (0.9, 0.45, 0.1), rough=0.3, alpha=0.0, emit=0.6)
    alpha = clot.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
    c = skin._box("ClotFilm", (0.6, 3.6, 0.05), (0, 0, 0.02), clot)
    anim.socket_keys(alpha, [(1, 0.0), (int(frames * 0.3), 0.55), (int(frames * 0.45), 0.55), (int(frames * 0.7), 0.0)])
    anim.keys(c, "scale", [(1, (0.3, 1, 1)), (int(frames * 0.3), (1, 1, 1)), (int(frames * 0.7), (0.5, 1, 1))])
    for i, e in enumerate(reds):
        anim.socket_keys(skin.emission_socket(e["mat"]),
                         [(1 + i % 3, 8.0), (8 + i % 3, 20.0), (16 + i % 3, 8.0), (24 + i % 3, 20.0),
                          (32 + i % 3, 8.0), (40 + i % 3, 20.0), (48 + i % 3, 8.0), (56 + i % 3, 20.0),
                          (frames, 10.0)])
    cam_line(frames, (2.2, -6.0, 3.2), (1.6, -4.9, 2.4), (0, -0.8, -0.4), lens=38, clip=0.05)


def shot12(frames):
    """'the cut opens again, letting air hit the raw nerves,': the groove widens, light-blue air wisps flow
    into it and touch the nerve tips, which flash red."""
    b, reds = groove_block()
    anim.keys(b["cutter"], "scale", [(1, (1, 1, 1)), (int(frames * 0.4), (1.7, 1, 1.05))])
    from shots import goosebumps as g
    flow = bpy.data.objects.new("AirFlow", None)
    bpy.context.scene.collection.objects.link(flow)
    flow.location = (0, 0, 0)
    flow.rotation_euler = (0, math.radians(35), math.radians(90))     # wisps come down into the groove
    g.cold_air(frames, n=16, x0=-4.0, x1=1.0, y=(-0.25, 0.25), z=(-0.3, 0.3), length=1.2, radius=0.03,
               color=AIR, seed=8, speed=1.4, parent=flow)
    for i, e in enumerate(reds):
        f = int(frames * 0.45) + (i % 5) * 3
        anim.socket_keys(skin.emission_socket(e["mat"]), [(f - 2, 8.0), (f, 30.0), (f + 6, 12.0), (f + 12, 26.0)])
    cam_line(frames, (2.0, -6.4, 2.4), (1.5, -5.2, 1.8), (0, -1.0, -0.5), lens=38, clip=0.05)


SHOTS = {1: shot01, 2: shot02, 3: shot03, 4: shot04, 5: shot05, 6: shot06, 7: shot07, 8: shot08, 9: shot09,
         10: shot10, 11: shot11, 12: shot12, 13: shot13}


def build(n, frames, quality="final"):
    k1.clear()
    common.setup_render("CYCLES", samples=48)
    SHOTS[n](frames)
    anim.shot_render_settings(frames, quality=quality)
