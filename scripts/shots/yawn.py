"""Video 11: 'What Happens When You Yawn' - the first FUNNY + informative video (single-set, lib/world.py).

ONE scene: the white living room. The dad (the man) sits on the sofa and keeps yawning; the boy (our recurring
kid from ear_water) stands at the dad's right holding his homework, catches the yawn and loses.
Both face +X; their left is +Y.

Gags (jokes, not claims; see research.md): the room leans toward the yawning mouth, an oxygen police line-up
with a NOT GUILTY stamp, the dad yawning INSIDE the oxygen mask, a little window that opens in the skull, a
REBOOTING loading bar over the stretch, homework that just says YAWN YAWN YAWN, and an endless yawn ping-pong
with a loop icon (the running gag ending).

X-ray parts (CC BY, Sketchfab): skull + brain (as sneeze), heart + lungs (neshallads) in a ChestFrame on the
dad's spine; the clinical oxygen mask (Keith_Pamment). All arms through lib/limb.py (natural arms), all head and
spine turns through Turns (one merged pass per bone: two limb.bend() calls on a bone overwrite each other).
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, character, common, fx, limb, room, xray
from shots import ear_water as ew
from shots import sneeze

FLOOR = room.FLOOR_Z
BOY_DY = -0.62                     # the boy sits 62 cm to the dad's right on the sofa
FWD = Vector((1, 0, 0))            # both face +X
LEFT = Vector((0, 1, 0))           # their own left
UP = Vector((0, 0, 1))
YELLOW = (1.0, 0.82, 0.18)
MAGENTA = (1.0, 0.15, 0.75)
RED = (1.0, 0.18, 0.08)
BLUE = (0.35, 0.75, 1.0)
GREEN = (0.25, 1.0, 0.35)
O2 = (0.55, 0.85, 1.0)

YAWN = {"jawOpen": 1.0, "eyeSquintLeft": 0.75, "eyeSquintRight": 0.75, "eyeBlinkLeft": 0.6, "eyeBlinkRight": 0.6,
        "browInnerUp": 0.55, "mouthStretchLeft": 0.35, "mouthStretchRight": 0.35, "noseSneerLeft": 0.35,
        "noseSneerRight": 0.35, "cheekSquintLeft": 0.4, "cheekSquintRight": 0.4}
SLEEPY = {"eyeBlinkLeft": 0.3, "eyeBlinkRight": 0.3, "browInnerUp": 0.12}
FIGHT = {"mouthPressLeft": 0.8, "mouthPressRight": 0.8, "mouthRollLower": 0.4, "noseSneerLeft": 0.55,
         "noseSneerRight": 0.55, "eyeWideLeft": 0.45, "eyeWideRight": 0.45, "cheekPuff": 0.3}
LOOK_DOWN = {"eyeLookDownLeft": 0.6, "eyeLookDownRight": 0.6}
UNITS = sorted(set(YAWN) | set(SLEEPY) | set(FIGHT) | set(LOOK_DOWN) | {"mouthSmileLeft", "mouthSmileRight"})


def _log(msg):
    print(f"[yawn] {msg}", flush=True)


def face(units=None, **extra):
    """A full face-unit dict (every unit used in this video, 0 unless given)."""
    d = {k: 0.0 for k in UNITS}
    d.update(units or {})
    d.update(extra)
    return d


def mix(a, b, k):
    return {u: a.get(u, 0.0) * (1 - k) + b.get(u, 0.0) * k for u in UNITS}


# ================================================================ merged bone turns
class Turns:
    """Collect turns about world axes per bone, key them in ONE pass (limb.bend overwrites on a second call).
    Channels are interpolated linearly between their own keys and composed per frame."""

    def __init__(self):
        self.ch = {}

    def add(self, rig, bone, axis, keys):
        self.ch.setdefault((rig.name, bone), (rig, []))[1].append((Vector(axis).normalized(), sorted(keys)))

    @staticmethod
    def _at(ks, f):
        if f <= ks[0][0]:
            return ks[0][1]
        for (f0, v0), (f1, v1) in zip(ks, ks[1:]):
            if f0 <= f <= f1:
                return v0 + (v1 - v0) * (f - f0) / max(1e-6, f1 - f0)
        return ks[-1][1]

    def flush(self):
        sc = bpy.context.scene
        for (_, bone), (rig, chs) in self.ch.items():
            sc.frame_set(1)
            b = rig.pose.bones[bone]
            if b.rotation_mode != "QUATERNION":
                q0 = b.rotation_euler.to_quaternion()
                b.rotation_mode = "QUATERNION"
                b.rotation_quaternion = q0
            q0 = b.rotation_quaternion.copy()
            bpy.context.view_layer.update()
            m = (rig.matrix_world @ b.matrix).to_quaternion()
            frames = sorted({f for _, ks in chs for f, _ in ks})
            for f in frames:
                qw = Matrix.Identity(3).to_quaternion()
                for axis, ks in chs:
                    qw = Matrix.Rotation(math.radians(self._at(ks, f)), 4, axis).to_quaternion() @ qw
                b.rotation_quaternion = (m.inverted() @ qw @ m) @ q0
                b.keyframe_insert("rotation_quaternion", frame=f)
            b.rotation_quaternion = q0


# ================================================================ assets
def load_model(folder, kind, name):
    """Import a glTF asset under one root empty (bounds-fitted later). Returns (root, meshes)."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset(kind, folder, "scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            mw = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = mw
    return root, [o for o in new if o.type == "MESH"]


def bounds(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)]))


def fit(root, meshes, centre, size, axis=2):
    """Scale root so the meshes' extent along `axis` is `size`, then centre them on `centre`."""
    mn, mx = bounds(meshes)
    root.scale = root.scale * (size / max(1e-6, (mx - mn)[axis]))
    mn, mx = bounds(meshes)
    root.location += Vector(centre) - (mn + mx) / 2


def parent_keep(o, parent):
    mw = o.matrix_world.copy()
    o.parent = parent
    o.matrix_parent_inverse.identity()
    o.matrix_world = mw


def bone_frame(rig, bone, name):
    """Empty on a bone that is the identity at the current (fit) pose: children placed in world coordinates now
    follow the bone afterwards (as sneeze's HeadFrame)."""
    fr = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(fr)
    fr.parent = rig
    fr.parent_type = "BONE"
    fr.parent_bone = bone
    bpy.context.view_layer.update()
    fr.matrix_world = Matrix.Identity(4)
    return fr


def in_frame(fr, p, f):
    bpy.context.scene.frame_set(f)
    return fr.matrix_world @ Vector(p)


def bake_rel(obj, rig, bone, f_ref, f0, f1, step=1):
    """obj keeps the pose it has at f_ref relative to a bone, baked from f0 to f1."""
    sc = bpy.context.scene
    sc.frame_set(f_ref)
    want = obj.matrix_world.copy()
    bm = rig.matrix_world @ rig.pose.bones[bone].matrix
    rel = bm.inverted() @ want
    obj.rotation_mode = "QUATERNION"
    with limb.bones_only():
        for f in range(f0, f1 + 1, step):
            sc.frame_set(f)
            loc, rot, _ = (rig.matrix_world @ rig.pose.bones[bone].matrix @ rel).decompose()
            obj.location, obj.rotation_quaternion = loc, rot
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_quaternion", frame=f)


def mat_solid(name, color, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def ink_text(name, body, size, color=(0.04, 0.06, 0.2)):
    """Opaque dark 'handwritten' text (Montserrat) lying in its local XY plane, facing +Z."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = 0.0004
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.space_line = 1.05
    cu.font = bpy.data.fonts.load(os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf"),
                                  check_existing=True)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat_solid(name + ".mat", color, rough=0.8))
    return o


def facing(o, cam_dir):
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(cam_dir).normalized().to_track_quat("Z", "Y")


def pop_in(o, f, scale=1.0, f_out=None):
    ks = [(f - 1, (0.001,) * 3), (f + 3, (scale * 1.18,) * 3), (f + 7, (scale,) * 3)]
    if f_out:
        ks += [(f_out - 4, (scale,) * 3), (f_out, (0.001,) * 3)]
    anim.keys(o, "scale", ks)
    sneeze.hide_keys([o] + list(o.children_recursive), [(1, True), (f - 1, False)] + ([(f_out + 1, True)] if f_out else []))


# ================================================================ people
def build_dad():
    body, rig = character.build_character("man")
    character.load_face_units(body)
    bpy.context.view_layer.update()
    head = sneeze.xray_head(body, rig)                       # fit pose: standing at the origin facing -Y
    chest = chest_organs(rig)
    room.seat(rig)
    bpy.context.view_layer.update()
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.004, 0.0
    return body, rig, head, chest


def chest_organs(rig):
    """Heart + lungs fitted in the chest at the fit pose (facing -Y, his left = +X), following spine04."""
    nk = room.bone_world(rig, "neck01")
    s4 = room.bone_world(rig, "spine04")
    fr = bone_frame(rig, "spine04", "ChestFrame")
    lroot, lungs = load_model("lungs", "anatomy", "Lungs")
    lc = nk.lerp(s4, 0.5) + Vector((0, -0.01, 0))
    fit(lroot, lungs, lc, 0.27, axis=2)
    hroot, heart = load_model("heart", "anatomy", "Heart")
    hc = nk.lerp(s4, 0.68) + Vector((0.025, -0.05, 0))
    fit(hroot, heart, hc, 0.115, axis=2)
    for r in (lroot, hroot):
        parent_keep(r, fr)
    _log(f"chest: lungs at {tuple(round(v, 3) for v in lc)}, heart at {tuple(round(v, 3) for v in hc)}")
    return {"frame": fr, "lungs": lroot, "heart": hroot, "lung_meshes": lungs, "heart_meshes": heart,
            "heart_c": hc.copy(), "lung_c": lc.copy()}


def build_boy():
    """The kid sits on the sofa at the dad's right (so he can turn and SEE the yawn, then read his homework)."""
    body, rig = character.build_character("child")
    character.load_face_units(body)
    bpy.context.view_layer.update()
    head = sneeze.xray_head(body, rig)
    room.seat(rig)
    rig.location += Vector((0.0, BOY_DY, 0.0))
    bpy.context.view_layer.update()
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.009, 0.0
    return body, rig, head


def xray_body(body, rig, name, windows, extra_hidden=()):
    """Glass copy of the body shown in the windows; clothes, hair and the normal body hidden there."""
    xb = body.copy()
    xb.data = body.data.copy()
    xb.name = name
    bpy.context.scene.collection.objects.link(xb)
    for m in xb.modifiers:
        if m.type == "MASK" and m.name.startswith("Delete."):
            m.show_render = False
    xb.data.materials.clear()
    xray.assign(xb, xray.xray_skin(edge_glow=1.3, opacity=0.0, blend=0.25))
    normal = [o for o in rig.children if o.type == "MESH" and o is not xb] + list(extra_hidden)
    ew.windows_hide(normal, windows, visible_inside=False)
    ew.windows_hide([xb], windows, visible_inside=True)
    return xb


def yawn(turns, rig, body, f0, fpk, f1, back=12.0, base=None, hold=None, share=None):
    """A yawn: the jaw opens slowly, eyes squeeze, brows lift, the head tips back; closes with a little
    mouth-press and a blink. back = head tilt in degrees (turn about the person's left axis)."""
    base = base or face()
    hold = hold if hold is not None else max(fpk + 4, f1 - 14)
    character.face_keys(body, [(f0 - 2, base), (f0 + (fpk - f0) // 2, mix(base, YAWN, 0.45)), (fpk, face(YAWN)),
                               (hold, face(YAWN, jawOpen=0.92)), (f1 - 4, face(mouthPressLeft=0.3, mouthPressRight=0.3,
                                                                              eyeBlinkLeft=0.7, eyeBlinkRight=0.7)),
                               (f1 + 4, base)])
    share = share or (("spine04", 0.15), ("neck01", 0.35), ("head", 0.5))
    ks = [(f0, 0.0), (fpk, -back), (hold, -back * 0.85), (f1 + 6, 0.0)]
    for bone, k in share:
        turns.add(rig, bone, LEFT, [(f, d * k) for f, d in ks])


# ================================================================ props
def o2_molecule(name, r=0.011, mat=None, eyes=True):
    """Two glowing atoms + tiny black eyes (the line-up suspects)."""
    mat = mat or xray.glow("O2.mat", O2, strength=3.5, alpha=0.95)
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for i, dx in enumerate((-0.62, 0.62)):
        a = sneeze.sphere(f"{name}.atom{i}", r, (dx * r, 0, 0), mat, seg=24)
        a.parent = root
    if eyes:
        em = bpy.data.materials.get("O2Eye.mat") or mat_solid("O2Eye.mat", (0.01, 0.01, 0.02), rough=0.2)
        for i, dx in enumerate((-0.32, 0.32)):
            e = sneeze.sphere(f"{name}.eye{i}", r * 0.2, (dx * r * 1.6, -r * 0.9, r * 0.35), em, seg=12)
            e.parent = root
    return root


def window_gag(hf, centre, normal, size=0.034):
    """A little white window frame with two shutters that swing open and a fluttering curtain (HeadFrame
    space, fit coordinates)."""
    wm = mat_solid("WinFrame.mat", (0.95, 0.95, 0.92), rough=0.4, emit=0.6)
    gm = mat_solid("WinGlass.mat", (0.6, 0.85, 1.0), rough=0.05, emit=1.2)
    cm = mat_solid("Curtain.mat", (1.0, 0.45, 0.55), rough=0.7, emit=0.8)
    root = bpy.data.objects.new("WindowGag", None)
    bpy.context.scene.collection.objects.link(root)
    root.parent = hf
    root.matrix_parent_inverse.identity()
    root.location = centre
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = Vector(normal).normalized().to_track_quat("Z", "Y")
    s, t = size, size * 0.08

    def box(name, loc, dims, mat, parent):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
        o = bpy.context.active_object
        o.name = name
        o.scale = dims
        o.data.materials.append(mat)
        o.parent = parent
        o.matrix_parent_inverse.identity()
        o.location = loc
        return o
    for i, (loc, dims) in enumerate((((0, s / 2, 0), (s + t, t, t)), ((0, -s / 2, 0), (s + t, t, t)),
                                     ((s / 2, 0, 0), (t, s + t, t)), ((-s / 2, 0, 0), (t, s + t, t)))):
        box(f"WinBar.{i}", loc, dims, wm, root)
    shutters = []
    for side in (-1, 1):
        hinge = bpy.data.objects.new(f"WinHinge.{side}", None)
        bpy.context.scene.collection.objects.link(hinge)
        hinge.parent = root
        hinge.matrix_parent_inverse.identity()
        hinge.location = (side * s / 2, 0, t / 2)
        box(f"WinPane.{side}", (-side * s / 4, 0, 0), (s / 2 - t * 0.5, s - t, t * 0.4), gm, hinge)
        shutters.append((hinge, side))
    # curtain: a plane with a wave modifier, coming out of the opening
    bpy.ops.mesh.primitive_plane_add(size=1)
    cur = bpy.context.active_object
    cur.name = "WinCurtain"
    cur.scale = (s * 0.42, s * 0.9, 1)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=10)
    bpy.ops.object.mode_set(mode="OBJECT")
    cur.data.materials.append(cm)
    cur.parent = root
    cur.matrix_parent_inverse.identity()
    cur.location = (-s * 0.18, 0, t)
    cur.rotation_euler = (0, math.radians(-70), 0)
    wv = cur.modifiers.new("Flutter", "WAVE")
    wv.height, wv.width, wv.speed, wv.narrowness = 0.004, 0.012, 0.25, 1.5
    return root, shutters, cur


def loading_bar(centre, cam_dir, w=0.3, h=0.045):
    """REBOOTING... + a bar that fills (facing the camera)."""
    root = bpy.data.objects.new("LoadBar", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = centre
    facing(root, cam_dir)
    dark = mat_solid("LoadBarBack.mat", (0.02, 0.03, 0.05), rough=0.4)
    fill_m = xray.glow("LoadBarFill.mat", GREEN, strength=6.0, alpha=1.0)
    rim_m = xray.glow("LoadBarRim.mat", (1, 1, 1), strength=4.0, alpha=1.0)
    for nm, dims, m, z in (("LoadBarRim", (w + 0.012, h + 0.012, 0.002), rim_m, -0.002),
                           ("LoadBarBack", (w, h, 0.003), dark, 0.0)):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.active_object
        o.name, o.scale = nm, dims
        o.data.materials.append(m)
        o.parent = root
        o.matrix_parent_inverse.identity()
        o.location = (0, 0, z)
    fill_root = bpy.data.objects.new("LoadBarFillRoot", None)
    bpy.context.scene.collection.objects.link(fill_root)
    fill_root.parent = root
    fill_root.location = (-w / 2 + 0.006, 0, 0.003)
    bpy.ops.mesh.primitive_cube_add(size=1)
    fill = bpy.context.active_object
    fill.name = "LoadBarFill"
    fill.scale = (w - 0.012, h - 0.012, 0.003)
    fill.data.materials.append(fill_m)
    fill.parent = fill_root
    fill.location = ((w - 0.012) / 2, 0, 0)
    txt = fx.text3d("LoadBarText", "REBOOTING...", (0, 0, 0), size=0.045, color=(1, 1, 1), strength=5.0,
                    extrude=0.003, font=os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf"))
    txt.parent = root
    txt.rotation_quaternion = (1, 0, 0, 0)
    txt.location = (0, h * 1.25, 0)
    return root, fill_root


def loop_icon(centre, cam_dir, r=0.07):
    """Two curved yellow arrows chasing each other (the endless yawn loop)."""
    root = bpy.data.objects.new("LoopIcon", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = centre
    facing(root, cam_dir)
    spin = bpy.data.objects.new("LoopSpin", None)
    bpy.context.scene.collection.objects.link(spin)
    spin.parent = root
    m = xray.glow("Loop.mat", YELLOW, strength=7.0, alpha=1.0)
    for k in range(2):
        cu = bpy.data.curves.new(f"LoopArc{k}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = r * 0.09
        cu.bevel_resolution = 4
        sp = cu.splines.new("POLY")
        n = 24
        sp.points.add(n - 1)
        a0 = k * math.pi + 0.35
        for i in range(n):
            a = a0 + (math.pi - 0.7) * i / (n - 1)
            sp.points[i].co = (r * math.cos(a), r * math.sin(a), 0, 1)
        arc = bpy.data.objects.new(f"LoopArc{k}", cu)
        bpy.context.scene.collection.objects.link(arc)
        arc.data.materials.append(m)
        arc.parent = spin
        a = a0 + math.pi - 0.7
        bpy.ops.mesh.primitive_cone_add(radius1=r * 0.22, depth=r * 0.4, vertices=16)
        tip = bpy.context.active_object
        tip.name = f"LoopTip{k}"
        tip.data.materials.append(m)
        tip.parent = spin
        tip.location = (r * math.cos(a), r * math.sin(a), 0)
        tip.rotation_mode = "QUATERNION"
        tip.rotation_quaternion = Vector((-math.sin(a), math.cos(a), 0)).to_track_quat("Z", "Y")
    return root, spin


def lean(obj, toward, f0, f_peak, f_back, deg=7.0):
    """The room 'gets swallowed': obj tips toward a point about its base, then springs back."""
    bpy.context.view_layer.update()
    mn, mx = bounds([obj])
    base = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    d = Vector(toward) - base
    d.z = 0
    axis = UP.cross(d.normalized())
    obj.rotation_mode = "QUATERNION"
    m0 = obj.matrix_world.copy()
    for f, a in ((f0, 0.0), (f_peak, deg), (f_peak + 10, deg), (f_back, -deg * 0.25), (f_back + 6, deg * 0.1),
                 (f_back + 11, 0.0)):
        R = Matrix.Translation(base) @ Matrix.Rotation(math.radians(a), 4, axis) @ Matrix.Translation(-base)
        obj.matrix_world = R @ m0                 # world space: the room objects sit under rotated parents
        bpy.context.view_layer.update()
        obj.keyframe_insert("rotation_quaternion", frame=f)
        obj.keyframe_insert("location", frame=f)
    obj.matrix_world = m0


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    room.import_room()
    room.daylight()
    vs = sc.view_settings
    try:
        vs.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    vs.exposure = -0.75
    common.add_area_light((-0.2, -1.2, 2.4), (-1.4, 0.0, 0.8), power=240, size=1.6,
                          color=(1.0, 0.86, 0.68), name="WarmKey")
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, **k: w.word(word, shot=shot, **k)   # noqa: E731
    T = w.total
    font = os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf")

    # ---- people
    body, man, head, chest = build_dad()
    bbody, boy, bhead = build_boy()
    hf, bhf = head["frame"], bhead["frame"]
    sc.frame_set(1)
    eyes_fit = head["p"](0, 0.0, 0.5)
    mouth_fit = head["p"](0, -0.02, 0.24)
    beyes_fit = bhead["p"](0, 0.0, 0.5)
    bmouth_fit = bhead["p"](0, -0.02, 0.24)
    mouth = lambda f: in_frame(hf, mouth_fit, f)                       # noqa: E731
    bmouth = lambda f: in_frame(bhf, bmouth_fit, f)                    # noqa: E731
    character.face_keys(body, [(1, face(SLEEPY))])
    character.face_keys(bbody, [(1, face())])
    limb.breathe(man, 1, T, period=110, degrees=0.8, axis=(0, 1, 0), phase=1.3, bones=("spine01",))
    limb.breathe(boy, 1, T, period=84, degrees=1.0, axis=(0, 1, 0), bones=("spine01",))

    # ================= 1. the whole head/spine + face timeline (hands are placed on it afterwards)
    turns = Turns()
    f_y0, f_ypk, f_y1 = W("drops", 1), W("wide", 1), s[2][1] - 4
    yawn(turns, man, body, f_y0, f_ypk, f_y1, back=14, base=face(SLEEPY), hold=W("breath", 2) + 8)
    yawn(turns, man, body, W("They", 4), W("yawned", 4) + 8, W("much", 4) + 10, back=3, base=face(SLEEPY))
    yawn(turns, man, body, W("The", 7), W("breath", 7) + 6, W("stretch", 7) + 20, back=8, base=face(SLEEPY))
    f_st0 = W("shoot", 11) - 6
    f_top = W("up", 11) + 4
    f_dn0 = W("muscles", 11) - 2
    f_dn1 = f_dn0 + 20
    yawn(turns, man, body, f_st0 - 4, f_top + 10, f_dn0 + 8, back=10, base=face(SLEEPY))
    arch = [(1, 0.0), (f_st0, 0.0), (f_top + 4, -7.0), (f_dn0, -6.0), (f_dn1, 0.0)]
    for bone, k in (("spine03", 0.5), ("spine04", 0.5)):
        turns.add(man, bone, LEFT, [(f, d * k) for f, d in arch])
    f_we = W("weird", 12)
    yawn(turns, man, body, f_we - 6, f_we + 14, s[12][1] - 2, back=10, base=face(SLEEPY))
    f_dy = W("yawned", 15) + 2
    yawn(turns, man, body, f_dy, f_dy + 14, f_dy + 44, back=12, base=face(SLEEPY))
    # the boy: turns to look at the dad (left = +Y), back to the homework, loses, yawns again at the end
    f_rd = W("reading", 14) - 2
    look = [(1, 0.0), (f_we - 12, 0.0), (f_we + 2, 48.0), (s[13][1] - 8, 45.0), (f_rd - 6, 45.0), (f_rd + 4, 0.0),
            (f_dy + 2, 0.0), (f_dy + 12, 40.0), (T, 40.0)]
    for bone, k in (("spine03", 0.12), ("neck01", 0.38), ("head", 0.5)):
        turns.add(boy, bone, UP, [(f, d * k) for f, d in look])
    nod = [(1, 0.0), (f_rd - 6, 0.0), (f_rd + 4, 22.0), (W("yawning", 14) - 2, 22.0), (W("yawning", 14) + 6, 0.0)]
    for bone, k in (("neck01", 0.45), ("head", 0.55)):
        turns.add(boy, bone, LEFT, [(f, d * k) for f, d in nod])
    character.face_keys(bbody, [(1, face()), (s[13][0] - 4, face()),
                                (W("adults", 13), face(FIGHT, eyeWideLeft=0.2, eyeWideRight=0.2)),
                                (W("else", 13), face(FIGHT)), (W("Even", 14), face(FIGHT, cheekPuff=0.45)),
                                (f_rd + 2, face(FIGHT, **LOOK_DOWN))])
    f_by0, f_bpk = W("yawning", 14) - 2, W("can", 14) + 4
    yawn(turns, boy, bbody, f_by0, f_bpk, s[15][0] + 26, back=12, base=face(FIGHT))
    f_by2 = W("part", 15) - 4
    yawn(turns, boy, bbody, f_by2, f_by2 + 12, T + 20, back=10, base=face())
    turns.flush()

    # ================= 2. arms (natural: lib/limb.py)
    mR = limb.Arm(man, "R", rest_bend=0.75, forward=0.25, out=0.02, pole=Vector((-0.2, -0.45, -0.2)))
    mL = limb.Arm(man, "L", rest_bend=0.75, forward=0.25, out=0.02, pole=Vector((-0.2, 0.45, -0.2)))
    bL = limb.Arm(boy, "L", rest_bend=0.72, forward=0.24, out=0.0, pole=Vector((-0.2, 0.4, -0.2)))
    bR = limb.Arm(boy, "R", rest_bend=0.72, forward=0.22, out=0.02, pole=Vector((-0.2, -0.4, -0.2)))
    for a in (mR, mL, bL, bR):
        a.rest(1)
    for rig_, side in ((man, "L"), (man, "R"), (boy, "R")):
        limb.hand_shape(rig_, side, "relaxed", 1)
    limb.hand_shape(boy, "L", "pinch", 1)                                # holds the homework on his lap

    def mpole_R(f, fwd=0.1):
        return mR.shoulder_point(f) + Vector((0, -0.35, 0)) - UP * 0.45 + FWD * fwd

    def bpole_L(f):
        return bL.shoulder_point(f) + LEFT * 0.3 + FWD * 0.2 - UP * 0.5

    def bpole_R(f):
        return bR.shoulder_point(f) - LEFT * 0.3 + FWD * 0.3 - UP * 0.5

    # dad right: pat at the end of yawn 1, the mask (4), the stretch (11), the cover in the ping-pong (15)
    f_pat = f_y1 - 10
    limb.hand_shape(man, "R", "cup", f_pat - 4)
    tgt, wr = limb.place_hand(mR, f_pat, mouth(f_pat) + FWD * 0.045, hand_point="palm", normal=FWD, pole=mpole_R(f_pat))
    mR.idle(2, f_pat - 16, drift=0.005)
    mR.go(f_pat - 14, f_pat, tgt, arc=0.2, wrist_to=wr, shape_from="relaxed", shape_to="cup", pole=mpole_R(f_pat))
    mR.hold(f_pat + 5, f_pat + 12, drift=0.003)
    mR.go_rest(f_pat + 13, f_pat + 28, wrist_to=(0, 0, 0), shape_to="relaxed")

    # ---- the oxygen mask (shot 4): strapped on, a tube down to the (off-screen) tank; he yawns INSIDE it
    mroot, mmesh = load_model("oxygen_mask", "models", "OxyMask")
    mn, mx = bounds(mmesh)
    dims = mx - mn
    depth_axis = min(range(3), key=lambda i: dims[i])
    fit(mroot, mmesh, (0, 0, 0), 0.13, axis=max(range(3), key=lambda i: dims[i]))
    ax = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))][depth_axis]
    fwd_fit = Vector((0, -1, 0))                                       # fit pose: he faces -Y
    mroot.rotation_mode = "QUATERNION"
    mroot.rotation_quaternion = ax.rotation_difference(fwd_fit)
    bpy.context.view_layer.update()
    mn, mx = bounds(mmesh)
    mask_fit = mouth_fit + Vector((0, -0.035, 0.015))
    mroot.location += mask_fit - (mn + mx) / 2
    bpy.context.view_layer.update()
    mroot.parent = hf
    mroot.matrix_parent_inverse.identity()
    _log(f"mask dims {tuple(round(v, 3) for v in dims)}, depth axis {depth_axis}")
    strap = ew.torus("MaskStrap", 0.098, 0.0025, head["p"](0, 0.55, 0.4), (0, 0.25, 1),
                     mat_solid("Strap.mat", (0.85, 0.9, 0.95), rough=0.5))
    ew.parent_frame(strap, hf)
    strap.location = head["p"](0, 0.52, 0.36)
    tube_fit = [mask_fit + Vector((0, -0.02, -0.06)), mask_fit + Vector((0, -0.07, -0.2)),
                mask_fit + Vector((0.03, -0.12, -0.42)), mask_fit + Vector((0.05, -0.16, -0.75))]
    otube = bpy.data.objects.new("O2Tube", ew.tube_mesh("O2Tube", tube_fit, 0.006, res=16))
    sc.collection.objects.link(otube)
    otube.data.materials.append(mat_solid("O2Tube.mat", (0.55, 0.85, 0.65), rough=0.25, emit=0.3))
    ew.parent_frame(otube, hf)
    f_on = s[4][0]
    o2m = xray.glow("O2.mat", O2, strength=3.5, alpha=0.95)
    o2_parts = []
    for i in range(14):
        mol = o2_molecule(f"MaskO2.{i}", r=0.007, mat=o2m, eyes=False)
        ew.parent_frame(mol, hf)
        f_s = W("oxygen", 4) - 8 + i * 3
        ks = []
        for st in range(f_s, s[4][1] - 2, 21):
            ks += [(st + k * 5, tuple(ew.bezier_eval(tube_fit, 1 - k / 4) + Vector((0, -0.012, 0)))) for k in range(5)]
        if ks:
            anim.keys(mol, "location", ks)
            anim.set_interpolation(mol, "LINEAR", "location")
        o2_parts += [mol] + list(mol.children)
        sneeze.hide_keys([mol] + list(mol.children), [(1, True), (f_s, False), (s[4][1] + 1, True)])
    sneeze.hide_keys([mroot, strap, otube] + list(mroot.children_recursive),
                     [(1, True), (f_on, False), (s[4][1] + 1, True)])
    mR.idle(f_pat + 34, s[11][0], drift=0.005)
    f_off = s[4][1]

    # ---- the stretch (shot 11): both arms up on arcs, elbows out, hands open; then down
    mL.idle(1, f_st0 - 2, drift=0.006, period=90, seed=2.0)
    for arm, sgn, side_l in ((mR, -1, "R"), (mL, 1, "L")):
        sh = arm.shoulder_point(f_top)
        side = LEFT * sgn
        top = sh + UP * arm.length * 0.92 + side * 0.13 + FWD * 0.06
        pole = sh + side * 0.55 + UP * 0.1 + FWD * 0.15
        arm.go(f_st0, f_top, top, arc=0.12, overshoot=0.05, settle=6, lead_deg=12, pole=pole,
               shape_from="relaxed", shape_to="open_soft", wrist_to=(0, 0, 0))
        arm.hold(f_top + 7, f_dn0, drift=0.012, period=20, seed=sgn)
        arm.go_rest(f_dn0, f_dn1, shape_to="relaxed", wrist_to=(0, 0, 0))
    mL.idle(f_dn1 + 6, T, drift=0.006, period=90, seed=2.0)

    # ---- ping-pong (15): the dad covers his yawn
    f_cov = f_dy + 14
    mR.idle(f_dn1 + 6, f_cov - 14, drift=0.005)
    limb.hand_shape(man, "R", "cup", f_cov - 4)
    tgt, wr = limb.place_hand(mR, f_cov, mouth(f_cov) + FWD * 0.045, hand_point="palm", normal=FWD, pole=mpole_R(f_cov))
    mR.go(f_cov - 12, f_cov, tgt, arc=0.2, wrist_to=wr, shape_from="relaxed", shape_to="cup", pole=mpole_R(f_cov))
    mR.hold(f_cov + 5, f_dy + 36, drift=0.003)
    mR.go_rest(f_dy + 37, f_dy + 52, wrist_to=(0, 0, 0), shape_to="relaxed")
    if f_dy + 58 < T:
        mR.idle(f_dy + 58, T)

    # ---- the boy: homework in his left hand on his lap; lifts it to read (14); right fist to mouth (14-15)
    f_rd0 = s[14][0] - 6
    bL.idle(2, f_rd0 - 2, drift=0.003)
    sc.frame_set(f_rd)
    read_at = bL.shoulder_point(f_rd) + FWD * 0.3 - UP * 0.14 - LEFT * 0.1
    tgt, wr = limb.place_hand(bL, f_rd, read_at, hand_point="pinch", pole=bpole_L(f_rd), normal=(0.3, 0.5, -0.5))
    bL.go(f_rd0, f_rd, tgt, arc=0.15, wrist_to=wr, pole=bpole_L(f_rd))
    bL.hold(f_rd + 5, T, drift=0.004)
    bR.idle(2, f_by0 - 2, drift=0.003)
    f_fist = f_bpk
    limb.hand_shape(boy, "R", "loose_fist", f_fist - 4)
    tgt, wr = limb.place_hand(bR, f_fist, bmouth(f_fist) + FWD * 0.045, hand_point="palm", normal=FWD,
                              pole=bpole_R(f_fist))
    bR.go(f_by0, f_fist, tgt, arc=0.22, wrist_to=wr, shape_from="relaxed", shape_to="loose_fist", pole=bpole_R(f_fist))
    bR.hold(f_fist + 5, s[15][0] + 16, drift=0.003)
    bR.go_rest(s[15][0] + 18, s[15][0] + 34, wrist_to=(0, 0, 0), shape_to="relaxed")
    f_by2_hand = f_by2 + 6
    bR.idle(s[15][0] + 40, f_by2_hand - 12)
    tgt, wr = limb.place_hand(bR, f_by2_hand + 6, bmouth(f_by2_hand + 6) + FWD * 0.045, hand_point="palm",
                              normal=FWD, pole=bpole_R(f_by2_hand + 6))
    bR.go(f_by2_hand - 10, f_by2_hand + 6, tgt, arc=0.2, wrist_to=wr, shape_from="relaxed", shape_to="loose_fist",
          pole=bpole_R(f_by2_hand + 6))
    bR.hold(f_by2_hand + 11, T, drift=0.003)

    # the homework: built at the reading pose (tilted up toward his eyes), then follows the left hand all video
    bpy.ops.mesh.primitive_plane_add(size=1)
    paper = bpy.context.active_object
    paper.name = "Homework"
    paper.scale = (0.15, 0.2, 1)
    bpy.ops.object.transform_apply(scale=True)
    paper.data.materials.append(mat_solid("Paper.mat", (0.96, 0.96, 0.92), rough=0.85, emit=0.25))
    paper.modifiers.new("Thick", "SOLIDIFY").thickness = 0.0008
    txt = ink_text("HomeworkText", "YAWN\nYAWN\nYAWN", 0.034)
    txt.parent = paper
    txt.location = (0, -0.01, 0.0012)
    lines_m = mat_solid("Lines.mat", (0.55, 0.7, 0.95), rough=0.8)
    for k in range(9):
        bpy.ops.mesh.primitive_plane_add(size=1)
        ln = bpy.context.active_object
        ln.name = f"PaperLine.{k}"
        ln.scale = (0.13, 0.0012, 1)
        ln.data.materials.append(lines_m)
        ln.parent = paper
        ln.location = (0, -0.085 + k * 0.021, 0.0006)
    sc.frame_set(f_rd)
    pin = (limb._vw(boy, "finger1-3.L", True) + limb._vw(boy, "finger2-3.L", True)) / 2
    eye_b = in_frame(bhf, beyes_fit, f_rd)
    cam14 = Vector(w.shots[13]["world_cam"]["dir"]).normalized()
    nrm = ((eye_b - pin).normalized() + cam14 * 1.3).normalized()       # readable for him AND the viewer
    up_on_paper = (UP - nrm * UP.dot(nrm)).normalized()              # text upright for the VIEWER (the gag)
    rot = Matrix((up_on_paper.cross(nrm), up_on_paper, nrm)).transposed().to_quaternion()
    paper.rotation_mode = "QUATERNION"
    paper.rotation_quaternion = rot
    paper.location = pin + (rot @ Vector((-0.06, 0.08, 0)))          # held near its lower-right corner
    bpy.context.view_layer.update()
    bake_rel(paper, boy, "wrist.L", f_rd, 1, T)

    # ================= 3. the room leans toward his yawning mouth (shot 1)
    f_sw = W("swallow", 1)
    mpt = mouth(f_sw)
    for nm, deg in (("Plant__0", 9.0), ("Pillows_Pillows_0", 3.5), ("Lamp_Lamp_0", 5.0)):
        o = bpy.data.objects.get(nm)
        if o is not None:
            lean(o, mpt, f_sw - 8, f_sw + 6, W("and", 2) + 2, deg=deg)

    # ================= 4. x-ray windows for the dad: line-up (3), then 5-10
    xw = [(s[3][0] - 2, s[4][0]), (s[5][0], s[10][1] + 2)]          # the mask shot (4) stays normal
    xray_body(body, man, "ManXray", xw)
    ew.windows_hide([head["skull"], head["brain"]], [(s[6][0] - 2, s[8][1] + 2), (s[10][0] - 2, s[10][1] + 2)])
    ew.windows_hide([chest["lungs"]] + list(chest["lungs"].children_recursive) + [chest["heart"]]
                    + list(chest["heart"].children_recursive), xw)

    # ---- the oxygen line-up (3, 5) + NOT GUILTY
    chest_c = in_frame(chest["frame"], chest["lung_c"], s[3][0])
    line_c = chest_c + FWD * 0.24 + UP * 0.02
    suspects = []
    for i in range(5):
        mol = o2_molecule(f"Suspect{i}", r=0.016, mat=o2m)
        mol.location = line_c + LEFT * (i - 2) * 0.066
        mol.rotation_mode = "QUATERNION"
        mol.rotation_quaternion = FWD.to_track_quat("-Y", "Z")          # eyes (local -Y) toward the camera
        base = mol.location.copy()
        anim.keys(mol, "location", [(f, tuple(base + UP * 0.003 * math.sin(f * 0.5 + i * 1.7)
                                               + LEFT * 0.0015 * math.sin(f * 0.9 + i)))
                                    for f in range(s[3][0] - 2, s[5][1] + 4, 6)])
        suspects.append(mol)
    f_inn = W("innocent", 5)
    for m in suspects:
        anim.keys(m, "scale", [(f_inn, (1, 1, 1)), (f_inn + 3, (1.15, 1.15, 0.85)), (f_inn + 7, (1, 1, 1))])
    ew.windows_hide([p for m in suspects for p in [m] + list(m.children)], [xw[0], (s[5][0], s[5][1] + 2)])
    sweat = sneeze.sphere("Sweat", 0.0024, (0, 0, 0), ew.glass_water("SweatMat"), seg=16)
    sweat.parent = suspects[2]
    anim.keys(sweat, "location", [(W("blamed", 3), (0.007, -0.011, 0.012)), (W("oxygen", 3) + 6, (0.008, -0.011, -0.006))])
    ew.windows_hide([sweat], [(W("blamed", 3) - 1, s[3][1] + 2)])
    cam3 = Vector(w.shots[2]["world_cam"]["dir"]).normalized()
    label = fx.text3d("Lineup", "SUSPECTS", tuple(line_c + UP * 0.07), size=0.03, color=YELLOW, strength=5.0,
                      extrude=0.002, font=font)
    facing(label, cam3)
    pop_in(label, W("blamed", 3), f_out=s[3][1] + 1)
    stamp = fx.text3d("NotGuilty", "NOT GUILTY", tuple(line_c + FWD * 0.03), size=0.042, color=GREEN,
                      strength=7.0, extrude=0.003, font=font)
    facing(stamp, Vector(w.shots[4]["world_cam"]["dir"]))
    stamp.rotation_quaternion = stamp.rotation_quaternion @ Matrix.Rotation(math.radians(9), 4, "Z").to_quaternion()
    anim.keys(stamp, "scale", [(f_inn - 3, (2.2,) * 3), (f_inn, (0.92,) * 3), (f_inn + 3, (1.0,) * 3)])
    sneeze.hide_keys([stamp], [(1, True), (f_inn - 3, False), (s[5][1] + 2, True)])

    # ---- the brain cools (6-8): red -> blue, cool air in, the jaw glows, blood pumps up the neck
    f_cool = W("cools", 6)
    bm = head["brain_mid"]
    hot = sneeze.glow_keys("BrainHot", bm, 0.05, RED, [(1, 0.0), (s[6][0], 0.0), (f_cool - 6, 2.2),
                                                          (W("blood", 7), 2.2), (W("away", 7) + 4, 0.0)], parent=hf)
    cool = sneeze.glow_keys("BrainCool", bm, 0.05, BLUE, [(1, 0.0), (W("blood", 7), 0.0), (W("away", 7) + 4, 2.4),
                                                            (s[8][1], 2.0), (s[8][1] + 4, 0.0)], parent=hf)
    ew.windows_hide([hot, cool], [(s[6][0] - 2, s[8][1] + 2)])
    air_m = xray.glow("CoolAir", (0.6, 0.85, 1.0), strength=3.0, alpha=0.5)
    top = head["p"](0, 0.5, 0.7)
    for i in range(10):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.008, segments=16, ring_count=8)
        a = bpy.context.active_object
        a.name = f"CoolAir.{i}"
        a.scale = (1, 1, 2.2)
        bpy.ops.object.shade_smooth()
        xray.assign(a, air_m)
        ew.parent_frame(a, hf)
        off = Vector((random.Random(i).uniform(-0.02, 0.02), 0, 0))
        f_s = W("pulls", 7) - 4 + i * 3
        ks = []
        for st in range(f_s, W("in", 7) + 24, 22):
            ks += [(st, tuple(mouth_fit + Vector((0, -0.03, 0)) + off)),
                   (st + 10, tuple(head["p"](0, 0.25, 0.42) + off)), (st + 20, tuple(top + off * 1.5))]
        if ks:
            anim.keys(a, "location", ks)
        sneeze.hide_keys([a], [(1, True), (f_s, False), (W("in", 7) + 40, True)])
    jaw = sneeze.glow_keys("JawGlow", head["p"](0.78, 0.3, 0.16), 0.024, MAGENTA,
                           [(1, 0.0), (W("jaw", 7) - 2, 0.0), (W("jaw", 7) + 4, 7.0), (W("pumps", 7) + 6, 5.0),
                            (W("skull", 7), 0.0)], parent=hf)
    ew.windows_hide([jaw], [(s[6][0] - 2, s[8][1] + 2)])
    f_pu = W("pumps", 7)
    sc.frame_set(f_pu)
    neck = room.bone_world(man, "neck01") + FWD * 0.03 + LEFT * 0.03
    cam7 = Vector(w.shots[6]["world_cam"]["dir"]).normalized()
    chev = fx.chevron_row("BloodUp", (0, 0, 0), (0, 0, 1), n=3, size=0.011, gap=0.012, color=RED,
                          f0=f_pu, frames=W("away", 7) + 6, period=10, facing=tuple(cam7))
    chev.location = neck
    sneeze.hide_keys([chev] + list(chev.children_recursive), [(1, True), (f_pu - 1, False), (W("away", 7) + 4, True)])
    # the window in the skull (his left temple, fit +X side)
    f_win = W("window", 8)
    f_op = W("opens", 8)
    win, shutters, curtain = window_gag(hf, head["p"](1.03, 0.42, 0.66), (1, 0, 0.15), size=0.058)
    for hinge, side in shutters:
        hinge.rotation_mode = "XYZ"
        anim.keys(hinge, "rotation_euler", [(f_win - 2, (0, 0, 0)), (f_win + 4, (0, math.radians(side * 118), 0)),
                                            (f_win + 8, (0, math.radians(side * 100), 0)),
                                            (f_win + 12, (0, math.radians(side * 108), 0))])
    anim.keys(curtain, "scale", [(f_win, (1, 0.05, 1)), (f_win + 6, (1, 1, 1))])
    anim.keys(win, "scale", [(f_op - 4, (0.01,) * 3), (f_op, (1.15,) * 3), (f_op + 4, (1, 1, 1))])
    sneeze.hide_keys([win] + list(win.children_recursive), [(1, True), (f_op - 4, False), (s[8][1] + 2, True)])

    # ---- the heart beats, faster after 'speeds' (9)
    hr = chest["heart"]
    hs0 = hr.scale.copy()
    f_sp = W("speeds", 9)
    f, ks, beats = 1, [], []
    while f < T:
        ks += [(f, tuple(hs0)), (f + 2, tuple(hs0 * 1.07)), (f + 4, tuple(hs0 * 0.98)), (f + 6, tuple(hs0))]
        beats.append(f + 2)
        f += 20 if f < f_sp else 11
    anim.keys(hr, "scale", ks)
    for fb in beats:
        if s[9][0] - 2 <= fb <= s[9][1]:
            r_ = sneeze.ring_pop(f"HeartRing.{fb}", in_frame(chest["frame"], chest["heart_c"], fb) + FWD * 0.08,
                                 0.05, fb, color=(1.0, 0.3, 0.35), normal_z=False)
            r_.rotation_euler = (0, math.radians(90), 0)
    sneeze.glow_keys("HeartGlow", chest["heart_c"], 0.045, RED,
                     [(1, 0.0), (W("heart", 9) - 2, 0.0), (W("heart", 9) + 4, 1.4), (s[9][1], 1.0),
                      (s[9][1] + 4, 0.0)], parent=chest["frame"])

    # ---- the ear tube pops open (10): his left ear (fit +X)
    tube_pts = [head["p"](0.9, 0.55, 0.42), head["p"](0.66, 0.48, 0.36), head["p"](0.4, 0.38, 0.3),
                head["p"](0.18, 0.3, 0.24)]
    tube = bpy.data.objects.new("EarTube", ew.tube_mesh("EarTube", tube_pts, 0.0028, res=16))
    sc.collection.objects.link(tube)
    tm = xray.glow("EarTube.mat", BLUE, strength=2.0, alpha=0.85)
    xray.assign(tube, tm)
    ew.parent_frame(tube, hf)
    f_pop = W("pop", 10)
    sneeze.glow_fade(tm, [(1, 2.0), (W("tubes", 10), 2.0), (W("tubes", 10) + 4, 6.0), (f_pop - 2, 4.0),
                          (f_pop + 3, 10.0), (s[10][1], 5.0)], alpha=0.85)
    bulge = sneeze.sphere("TubeBulge", 0.0055, tube_pts[-1], xray.glow("Bulge.mat", (0.85, 0.95, 1.0), strength=8.0),
                          seg=20)
    ew.parent_frame(bulge, hf)
    anim.keys(bulge, "location", [(f_pop - 8 + k * 2, tuple(ew.bezier_eval(tube_pts, 1 - k / 5))) for k in range(6)])
    ring = sneeze.ring_pop("EarPop", in_frame(hf, tube_pts[0], f_pop), 0.03, f_pop + 2, color=(0.8, 0.95, 1.0),
                           normal_z=False)
    ring.rotation_euler = (math.radians(90), 0, 0)
    ew.windows_hide([tube], [(s[10][0] - 2, s[10][1] + 2)])
    sneeze.hide_keys([bulge], [(1, True), (f_pop - 8, False), (f_pop + 3, True)])

    # ---- REBOOTING bar over the stretch (11)
    f_rb = W("rebooting", 11)
    cam11 = Vector(w.shots[10]["world_cam"]["dir"]).normalized()
    bar, fill = loading_bar(in_frame(hf, eyes_fit, f_rb) + UP * 0.22, cam11, w=0.36, h=0.05)
    pop_in(bar, f_rb - 14, f_out=s[11][1] + 8)
    anim.keys(fill, "scale", [(f_rb - 10, (0.001, 1, 1)), (f_rb - 2, (0.7, 1, 1)), (f_rb + 1, (0.72, 1, 1)),
                              (f_rb + 5, (1, 1, 1))])

    # ---- the boy's x-ray (13): the yawn goes in through his eyes, his brain lights up
    bx = [(s[13][0] - 2, s[13][1] + 2)]
    xray_body(bbody, boy, "BoyXray", bx, extra_hidden=[paper])
    ew.windows_hide([bhead["skull"], bhead["brain"]], bx)
    f_wa = W("watching", 13)
    spark = sneeze.sphere("SeeSpark", 0.006, beyes_fit, xray.glow("SeeSpark.mat", MAGENTA, strength=14.0, alpha=1.0),
                          seg=16)
    ew.parent_frame(spark, bhf)
    anim.keys(spark, "location", [(f_wa - 2 + k * 3, tuple(bhead["p"](0, 0.02 + k * 0.1, 0.5 + k * 0.05)))
                                  for k in range(6)])
    sneeze.hide_keys([spark], [(1, True), (f_wa - 2, False), (f_wa + 17, True)])
    bglow = sneeze.glow_keys("BoyBrainGlow", bhead["brain_mid"], 0.06, MAGENTA,
                             [(1, 0.0), (f_wa + 14, 0.0), (f_wa + 19, 6.0), (s[13][1], 4.5), (s[13][1] + 3, 0.0)],
                             parent=bhf)
    ew.windows_hide([bglow], bx)

    # ---- the loop icon (15): the endless yawn ping-pong
    f_ex = W("experiment", 15)
    mid = (in_frame(hf, eyes_fit, f_ex) + in_frame(bhf, beyes_fit, f_ex)) / 2 + UP * 0.22
    cam15 = Vector(w.shots[14]["world_cam"]["dir"]).normalized()
    loop, spin = loop_icon(mid, cam15, r=0.14)
    pop_in(loop, f_ex - 6)
    spin.rotation_mode = "XYZ"
    anim.keys(spin, "rotation_euler", [(f_ex - 6, (0, 0, 0)), (T, (0, 0, math.radians(-200)))])
    anim.set_interpolation(spin, "LINEAR", "rotation_euler")

    # ---- markers for the thumbnail script (scripts/thumbs/yawn_hero.py)
    for nm, fr, pt in (("DadMouth", hf, mouth_fit), ("DadEyes", hf, eyes_fit), ("BoyEyes", bhf, beyes_fit)):
        e = bpy.data.objects.new(nm, None)
        sc.collection.objects.link(e)
        e.parent = fr
        e.matrix_parent_inverse.identity()
        e.location = pt

    # ---- face lights
    sc.frame_set(1)
    sneeze.face_light(sneeze.eyes(man).copy(), (0.9, 0.45, 0.35), 18, "ManFaceKey")
    sneeze.face_light(sneeze.eyes(boy).copy(), (0.9, -0.5, 0.35), 20, "BoyFaceKey")

    # ---- camera anchors
    w.anchor("man_face", lambda f: in_frame(hf, eyes_fit + Vector((0, -0.01, -0.035)), f), 0.13)
    w.anchor("man_head", lambda f: in_frame(hf, head["p"](0, 0.45, 0.55), f), 0.15)
    w.anchor("window", lambda f: in_frame(hf, head["p"](0.75, 0.45, 0.62), f), 0.11)
    w.anchor("lineup", line_c + UP * 0.015, 0.15)
    w.anchor("man_chest", lambda f: in_frame(chest["frame"], chest["heart_c"], f) + LEFT * 0.03, 0.15)
    w.anchor("man_ear", lambda f: in_frame(hf, ew.bezier_eval(tube_pts, 0.4), f), 0.1)
    w.anchor("man_upper", lambda f: (sc.frame_set(f), sneeze.eyes(man).lerp(room.bone_world(man, "spine01"), 0.4))[1]
             + UP * 0.12, 0.45)
    w.anchor("boy_face", lambda f: in_frame(bhf, bhead["p"](0, 0.0, 0.45), f), 0.12)
    w.anchor("boy_head", lambda f: in_frame(bhf, bhead["p"](0, 0.45, 0.55), f), 0.14)
    w.anchor("homework", lambda f: (sc.frame_set(f), paper.matrix_world.translation.lerp(sneeze.eyes(boy), 0.35))[1],
             0.15)
    w.anchor("both", lambda f: (sc.frame_set(f), (sneeze.eyes(boy) + sneeze.eyes(man)) / 2 + Vector((0, 0, -0.1)))[1],
             0.45)
    sc.frame_set(1)
    _log(f"x-ray {xw}, mask {f_on}, window {f_win}, stretch {f_st0}-{f_dn1}, boy yawn {f_by0}, ping-pong {f_dy}")
