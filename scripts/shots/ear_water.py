"""Video 10: 'Why Water Gets Stuck In Your Ear' - single-set (lib/world.py), the natural-hands video.

ONE scene: the white living room on a bright afternoon. The dad (the man) sits on the sofa; the boy, just back
from swimming (wet hair, towel round his neck), stands in front of the sofa at the dad's right, facing +X.
The water is in the boy's LEFT ear (+Y side, towards the dad), so every hand move stays close: his own left
hand (finger near the ear, earlobe tug, cupped palm, cotton swab) and the dad's right hand (on his shoulder,
the hair dryer, catching his wrist).

All arm and hand motion goes through lib/limb.py (arcs, overshoot and settle, shoulder lead, wrist trail,
real hand shapes, idle drift and breathing): the sneeze review asked for natural hands.

The ear canal x-ray: the boy's skin turns to glass (as in sneeze), skull and brain fitted to his head, and an
S-shaped canal tube (shape key 'straight' for the earlobe tug) with a water bead at its narrowest point,
a golden wax lining and the eardrum. Canal parts live in HeadFrame space (coordinates of the fit pose: the
boy standing at the origin facing -Y, his left ear at +X) and follow the head bone.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from lib import anim, character, common, fx, limb, room, xray
from shots import sneeze

FLOOR = room.FLOOR_Z
BOY_AT = Vector((-1.25, -0.55, FLOOR))        # 25 cm clear of the dad: the dryer fits at his right
YELLOW = (1.0, 0.82, 0.18)
MAGENTA = (1.0, 0.15, 0.75)
RED = (1.0, 0.12, 0.08)
BLUE = (0.35, 0.7, 1.0)
WAX = (1.0, 0.62, 0.12)
WATER = (0.7, 0.88, 1.0)
OUT = Vector((0, 1, 0))          # the boy's left (wet) ear faces +Y
FWD = Vector((1, 0, 0))          # both people face +X
UP = Vector((0, 0, 1))
WINCE = {"eyeSquintLeft": 0.7, "eyeSquintRight": 0.4, "browDownLeft": 0.6, "browInnerUp": 0.3,
         "mouthStretchLeft": 0.3, "mouthFrownLeft": 0.3}
SHAKE_FACE = {"eyeBlinkLeft": 0.9, "eyeBlinkRight": 0.9, "browDownLeft": 0.5, "browDownRight": 0.5, "jawOpen": 0.05}
CALM = {k: 0.0 for k in set(WINCE) | set(SHAKE_FACE)}


def _log(msg):
    print(f"[ear_water] {msg}", flush=True)


# ================================================================ small helpers
def windows_hide(objs, windows, visible_inside=True):
    """hide_render keys from a list of (f_on, f_off) windows: inside a window the objects are visible
    (visible_inside) or hidden (not visible_inside)."""
    keys = [(1, visible_inside)]
    for a, b in windows:
        keys += [(a, not visible_inside), (b, visible_inside)]
    sneeze.hide_keys(objs, keys)


def glass_water(name="Water"):
    """Clear water bead: transmission, a faint cool tint and a little self-glow so it reads inside the glass head
    (sneeze note: the old drops read as flat white discs: rounder, less emission, a highlight)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*WATER, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Emission Color"].default_value = (*WATER, 1)
    b.inputs["Emission Strength"].default_value = 1.2
    return m


def tube_mesh(name, pts, radius, res=24):
    """Smooth tube along points (a bevelled poly->bezier curve turned into a mesh). Same pts count and res
    give the same vertex order: used for the canal's 'straight' shape key."""
    cu = bpy.data.curves.new(name + ".cu", "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = res
    cu.bevel_depth = radius
    cu.bevel_resolution = 6
    cu.use_fill_caps = False
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    tmp = bpy.data.objects.new(name + ".tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    for p in me.polygons:
        p.use_smooth = True
    me.name = name
    return me


def bezier_eval(pts, t):
    """Point at t (0..1) on a Catmull-Rom spline through pts (close enough to the AUTO bezier tube)."""
    n = len(pts) - 1
    x = max(0.0, min(0.9999, t)) * n
    i = int(x)
    u = x - i
    p0 = pts[max(0, i - 1)]
    p1, p2 = pts[i], pts[i + 1]
    p3 = pts[min(n, i + 2)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def parent_frame(o, frame):
    o.parent = frame
    o.matrix_parent_inverse.identity()


def torus(name, r, minor, loc, normal, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=minor, location=tuple(loc),
                                     major_segments=48, minor_segments=10)
    o = bpy.context.active_object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector(normal).normalized().to_track_quat("Z", "Y")
    xray.assign(o, mat)
    return o


def facing_text(name, body, loc, cam_dir, size, color=YELLOW, strength=6.0):
    import os
    t = fx.text3d(name, body, tuple(loc), size=size, color=color, strength=strength, extrude=size * 0.06,
                  font=os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf"))
    t.rotation_mode = "QUATERNION"
    t.rotation_quaternion = Vector(cam_dir).normalized().to_track_quat("Z", "Y")
    return t


def bake_follow(obj, rig, bone, f0, f1, step=1):
    """obj keeps its pose relative to a bone from f0 to f1 (baked keys; a Child Of switch would jump)."""
    sc = bpy.context.scene
    sc.frame_set(f0)
    bm = rig.matrix_world @ rig.pose.bones[bone].matrix
    rel = bm.inverted() @ obj.matrix_world
    obj.rotation_mode = "QUATERNION"
    with limb.bones_only():
        for f in range(f0, f1 + 1, step):
            sc.frame_set(f)
            m = rig.matrix_world @ rig.pose.bones[bone].matrix @ rel
            loc, rot, _ = m.decompose()
            obj.location, obj.rotation_quaternion = loc, rot
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_quaternion", frame=f)


# ================================================================ the boy
def build_boy():
    body, rig = character.build_character("child")
    character.load_face_units(body)
    character.arms_down(rig, degrees=6.0)
    bpy.context.view_layer.update()
    head = sneeze.xray_head(body, rig)               # fitted at the origin facing -Y; follows the head bone
    ear = measure_ear(body, rig)
    rig.location = BOY_AT
    rig.rotation_euler = (0, 0, math.radians(90))     # faces +X: his left (+X in rig space) is +Y
    bpy.context.view_layer.update()
    wet_hair(rig)
    for o in rig.children:                            # the tee sits 9 mm out (no skin through the sleeve)
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.009, 0.0
    return body, rig, head, ear


def measure_ear(body, rig):
    """Left ear canal opening in fit-pose coordinates (boy at the origin facing -Y, left ear at +X)."""
    gi = body.vertex_groups["head"].index
    be = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = be.to_mesh()
    hv = [body.matrix_world @ v.co for v in me.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    be.to_mesh_clear()
    e = sneeze.eyes(rig)
    band = [v for v in hv if e.z - 0.055 < v.z < e.z + 0.005 and e.y + 0.035 < v.y < e.y + 0.12]
    mx = max(v.x for v in band)
    rim = [v for v in band if v.x > mx - 0.006]
    c = sum(rim, Vector()) / len(rim)
    opening = Vector((mx - 0.011, c.y + 0.004, c.z - 0.004))
    lobe = Vector((mx - 0.004, c.y - 0.002, c.z - 0.026))
    _log(f"ear: rim x {mx:.3f}, opening {tuple(round(v, 3) for v in opening)}, eyes {tuple(round(v, 3) for v in e)}")
    return {"open": opening, "lobe": lobe, "out": Vector((1, 0, 0))}


def wet_hair(rig):
    """Darker, glossier hair: just out of the pool."""
    for o in rig.children:
        if o.type != "MESH" or "hair" not in o.name.lower() or "eyebrow" in o.name.lower():
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes:
                continue
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Roughness"].default_value = 0.25
                    if not n.inputs["Base Color"].is_linked:
                        c = n.inputs["Base Color"].default_value
                        n.inputs["Base Color"].default_value = (c[0] * 0.45, c[1] * 0.45, c[2] * 0.45, 1)
                    if "Coat Weight" in n.inputs:
                        n.inputs["Coat Weight"].default_value = 0.6
                        n.inputs["Coat Roughness"].default_value = 0.15
            # darken a linked colour texture too
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and bsdf.inputs["Base Color"].is_linked:
                src = bsdf.inputs["Base Color"].links[0].from_socket
                mul = nt.nodes.new("ShaderNodeMix")
                mul.data_type = "RGBA"
                mul.blend_type = "MULTIPLY"
                mul.inputs["Factor"].default_value = 1.0
                mul.inputs[7].default_value = (0.5, 0.5, 0.5, 1)
                nt.links.new(src, mul.inputs[6])
                nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])


def towel(rig):
    """Soft towel draped round the neck (a flattened torus with folds), following the upper spine."""
    sc = bpy.context.scene
    sc.frame_set(1)
    neck = room.bone_world(rig, "neck01")
    bpy.ops.mesh.primitive_torus_add(major_radius=0.095, minor_radius=0.028, location=tuple(neck + Vector((0, 0, -0.035))),
                                     major_segments=64, minor_segments=16)
    t = bpy.context.active_object
    t.name = "Towel"
    t.scale = (1.0, 1.25, 0.55)
    t.rotation_euler = (math.radians(-12), 0, math.radians(90))
    bpy.ops.object.shade_smooth()
    d = t.modifiers.new("Folds", "DISPLACE")
    tex = bpy.data.textures.new("TowelFolds", "STUCCI")
    tex.noise_scale = 0.03
    d.texture = tex
    d.strength = 0.006
    m = bpy.data.materials.new("TowelCloth")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.25, 0.62, 0.95, 1)     # bright pool-towel blue
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Sheen Weight"].default_value = 0.6
    t.data.materials.append(m)
    bpy.context.view_layer.update()
    mw = t.matrix_world.copy()
    t.parent = rig
    t.parent_type = "BONE"
    t.parent_bone = "spine01"
    t.matrix_world = mw
    return t


# ================================================================ the x-ray ear
class Canal:
    """S-shaped ear canal + water bead + wax + eardrum, in HeadFrame space."""

    def __init__(self, head, ear):
        hf = head["frame"]
        E = ear["open"]
        inw = Vector((-1, 0, 0))                     # into the head (left ear at +X)
        # drawn ~1.2x a child's canal so it reads (research.md: simplified)
        self.pts_s = [E + Vector((0.006, 0, 0)), E + Vector((-0.006, -0.0045, 0.003)),
                      E + Vector((-0.015, 0.003, 0.0005)), E + Vector((-0.024, -0.002, -0.002)),
                      E + Vector((-0.029, -0.0015, -0.0025))]
        a, b = self.pts_s[0], self.pts_s[-1]
        self.pts_line = [a.lerp(b, i / (len(self.pts_s) - 1)) for i in range(len(self.pts_s))]
        self.inw = inw
        # canal: glowing blue tube with a shape key that straightens it
        me = tube_mesh("EarCanal", self.pts_s, 0.0033)
        me2 = tube_mesh("EarCanalStraight", self.pts_line, 0.0033)
        self.canal = bpy.data.objects.new("EarCanal", me)
        bpy.context.scene.collection.objects.link(self.canal)
        self.canal.shape_key_add(name="Basis")
        sk = self.canal.shape_key_add(name="straight")
        if len(me2.vertices) == len(me.vertices):
            for i, v in enumerate(me2.vertices):
                sk.data[i].co = v.co
        else:
            _log(f"WARNING canal shape key: {len(me.vertices)} vs {len(me2.vertices)} vertices")
        self.sk = sk
        self.canal_mat = xray.glow("EarCanal.mat", BLUE, strength=3.0, alpha=0.7)
        xray.assign(self.canal, self.canal_mat)
        parent_frame(self.canal, hf)
        # wax lining: slightly bigger golden tube along the outer two thirds
        wax_pts = [self.pts_s[0], self.pts_s[1], self.pts_s[2], bezier_eval(self.pts_s, 0.62)]
        wme = tube_mesh("EarWax", wax_pts, 0.0039)
        self.wax = bpy.data.objects.new("EarWax", wme)
        bpy.context.scene.collection.objects.link(self.wax)
        self.wax_mat = xray.glow("EarWax.mat", WAX, strength=1.6, alpha=0.3)
        xray.assign(self.wax, self.wax_mat)
        parent_frame(self.wax, hf)
        # the water bead at the narrowest point
        self.t_plug = 0.5
        self.bead = sneeze.sphere("WaterBead", 0.0036, bezier_eval(self.pts_s, self.t_plug), glass_water(), seg=48)
        self.bead.scale = (1.0, 1.0, 1.0)
        parent_frame(self.bead, hf)
        self.bead.location = bezier_eval(self.pts_s, self.t_plug)
        # eardrum: thin pink disc at the inner end
        tip, pre = self.pts_s[-1], self.pts_s[-2]
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0042, depth=0.0006, location=tuple(tip), vertices=48)
        dr = bpy.context.active_object
        dr.name = "Eardrum"
        dr.rotation_mode = "QUATERNION"
        dr.rotation_quaternion = (tip - pre).normalized().to_track_quat("Z", "Y")
        self.drum_mat = xray.glow("Eardrum.mat", (1.0, 0.55, 0.6), strength=1.5, alpha=0.8)
        xray.assign(dr, self.drum_mat)
        parent_frame(dr, hf)
        self.drum = dr
        self.frame = hf
        self.parts = [self.canal, self.wax, self.bead, dr]

    def world(self, p, f):
        bpy.context.scene.frame_set(f)
        return self.frame.matrix_world @ Vector(p)

    def tangent(self, t):
        return (bezier_eval(self.pts_s, t + 0.02) - bezier_eval(self.pts_s, t - 0.02)).normalized()


# ================================================================ props
def mat_plastic(name, color, rough=0.35):
    return sneeze.mat_plastic(name, color, rough)


def hair_dryer():
    """Procedural hair dryer: barrel along local +X (nozzle at +X), handle down (-Z). Origin = grip point."""
    parts = []
    body_m = mat_plastic("DryerBody", (0.92, 0.92, 0.94), 0.3)
    dark_m = mat_plastic("DryerDark", (0.08, 0.08, 0.09), 0.4)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.038, depth=0.16, vertices=48, location=(0.0, 0, 0.075),
                                        rotation=(0, math.radians(90), 0))
    barrel = bpy.context.active_object
    barrel.name = "DryerBarrel"
    bev = barrel.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.012, 4
    barrel.data.materials.append(body_m)
    parts.append(barrel)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.024, depth=0.06, vertices=48, location=(0.105, 0, 0.075),
                                        rotation=(0, math.radians(90), 0))
    noz = bpy.context.active_object
    noz.name = "DryerNozzle"
    noz.data.materials.append(dark_m)
    parts.append(noz)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.034, depth=0.012, vertices=48, location=(-0.085, 0, 0.075),
                                        rotation=(0, math.radians(90), 0))
    back = bpy.context.active_object
    back.name = "DryerBack"
    back.data.materials.append(dark_m)
    parts.append(back)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.019, depth=0.12, vertices=32, location=(-0.01, 0, 0.0),
                                        rotation=(0, math.radians(-12), 0))
    handle = bpy.context.active_object
    handle.name = "DryerHandle"
    hb = handle.modifiers.new("Bevel", "BEVEL")
    hb.width, hb.segments = 0.008, 3
    handle.data.materials.append(body_m)
    parts.append(handle)
    root = bpy.data.objects.new("HairDryer", None)
    bpy.context.scene.collection.objects.link(root)
    for p in parts:
        bpy.ops.object.select_all(action="DESELECT")
        p.select_set(True)
        bpy.context.view_layer.objects.active = p
        bpy.ops.object.shade_smooth()
        p.parent = root
    return root, parts


def cotton_swab():
    """Cotton swab along local +X, origin at its middle."""
    stick_m = mat_plastic("SwabStick", (0.97, 0.97, 0.97), 0.4)
    cot_m = mat_plastic("SwabCotton", (1.0, 1.0, 1.0), 0.95)
    cot_m.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 1.0
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0012, depth=0.075, vertices=16, rotation=(0, math.radians(90), 0))
    st = bpy.context.active_object
    st.name = "Swab"
    st.data.materials.append(stick_m)
    parts = [st]
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0035, location=(s * 0.0385, 0, 0), segments=24, ring_count=12)
        c = bpy.context.active_object
        c.name = f"SwabCotton.{'ab'[s > 0]}"
        c.scale = (1.6, 1.0, 1.0)
        bpy.ops.object.shade_smooth()
        c.data.materials.append(cot_m)
        c.parent = st
        parts.append(c)
    return st, parts


# ================================================================ world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    room.import_room()
    room.daylight()
    vs = sc.view_settings
    try:
        vs.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    vs.exposure = -0.75                               # the white room clips easily; warmth comes from the key
    common.add_area_light((-0.2, -1.2, 2.4), (-1.4, 0.0, 0.8), power=220, size=1.6,
                          color=(1.0, 0.88, 0.72), name="WarmKey")

    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, **k: w.word(word, shot=shot, **k)   # noqa: E731

    # ---- people
    body, boy, head, ear = build_boy()
    character.face_keys(body, [(1, CALM)])
    man_body, man = character.build_character("man")
    character.load_face_units(man_body)
    room.seat(man)
    bpy.context.view_layer.update()
    for o in man.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.004, 0.0
    tw = None                                         # the towel read as a swim ring: dropped
    canal = Canal(head, ear)
    T = w.total

    # ---- breathing / idle so nobody is a statue
    limb.breathe(boy, 1, T, period=84, degrees=1.0, axis=(0, 1, 0), bones=("spine04",))
    limb.breathe(man, 1, T, period=110, degrees=0.8, axis=(0, 1, 0), phase=1.3, bones=("spine01",))
    # the dad leans towards the boy whenever he reaches for him (a seated adult never reaches with a stiff
    # straight arm): turn about +X tips him to his right (-Y), about +Y forward (+X)
    f_hu0 = w.word("hurt", shot=8) - 16
    f_ca0 = w.word("swab", shot=14) - 12
    lean = [(1, 0), (f_hu0, 0), (f_hu0 + 12, 1), (s[9][0] + 14, 1), (s[9][0] + 34, 0),
            (s[13][0] - 8, 0), (s[13][0] + 8, 0.8), (s[13][1] - 2, 0.8), (s[13][1] + 16, 0),
            (f_ca0, 0), (f_ca0 + 12, 1), (T, 1)]
    for bone, side_deg, fwd_deg in (("spine04", 7, 5), ("spine03", 7, 6)):
        sc.frame_set(1)                              # one combined axis (two bend() calls would overwrite)
        deg = math.hypot(side_deg, fwd_deg)
        limb.bend(man, bone, (side_deg / deg, fwd_deg / deg, 0), [(f, deg * k) for f, k in lean])
    bL = limb.Arm(boy, "L")
    bR = limb.Arm(boy, "R")
    mR = limb.Arm(man, "R", rest_bend=0.75, forward=0.25, out=0.02,
                  pole=Vector((-0.2, -0.45, -0.2)))    # seated: the hand rests on the thigh
    mL = limb.Arm(man, "L", rest_bend=0.75, forward=0.25, out=0.02, pole=Vector((-0.2, 0.45, -0.2)))
    for a in (bL, bR, mR, mL):
        a.rest(1)
    for rig_, side in ((boy, "L"), (boy, "R"), (man, "L"), (man, "R")):
        limb.hand_shape(rig_, side, "relaxed", 1)

    def ear_pole(f):
        """Elbow out to the side, forward and low: how a relaxed person brings a hand to the ear (hand_actions
        test). Without it the elbow pointed back and the hand came from behind the head."""
        return bL.shoulder_point(f) + OUT * 0.35 + FWD * 0.35 - UP * 0.5

    def man_pole(f):
        """The dad's right elbow: down, out to his right (-Y) and a little back."""
        return mR.shoulder_point(f) + Vector((0, -0.35, 0)) - UP * 0.5 - FWD * 0.1

    # ---- head moves (the boy faces +X; his left = +Y; a nod is a turn about +Y, a tilt about +X)
    def head_turns(axis, keys, share=(("spine02", 0.15), ("neck01", 0.35), ("head", 0.5))):
        sc.frame_set(1)
        for bone, k in share:
            limb.bend(boy, bone, axis, [(f, d * k) for f, d in keys])

    # shot 1: wince, small flinch of the head towards the wet ear, finger comes near the ear
    f_st = W("stuck", 1)
    character.face_keys(body, [(f_st - 4, CALM), (f_st + 4, WINCE), (s[2][0] + 20, WINCE),
                               (s[2][1], {k: v * 0.4 for k, v in WINCE.items()})])
    # x-ray windows (inside the whips)
    x1 = (s[2][0] + 4, s[5][1] + 2)
    x2 = (s[7][0] - 2, s[8][1] - 2)
    x3 = (s[11][0] - 2, s[11][1] + 1)
    x4 = (s[15][0] - 2, s[15][0] + int((s[15][1] - s[15][0]) * 0.55))
    wins = [x1, x2, x3, x4]
    xb = boy_xray(body, boy, head, canal, wins)

    # ---- tilt / shake timeline for the head (one list of keys per axis, built in order)
    tilt_keys = [(1, 0), (f_st - 2, 0), (f_st + 6, -6), (s[2][1], -4), (s[5][1], -3)]
    # shot 6: hard side-to-side shake about the vertical axis (Z) + bounce
    f_sh0 = W("shake", 6) - 2
    f_sh1 = s[8][1] - 10
    shake_keys = [(1, 0), (f_sh0, 0)]
    amp, f = 26.0, f_sh0
    i = 0
    while f < f_sh1:
        f += 3 if f < s[7][0] + 10 else 4            # fast, then a little slower (the x-ray 'freeze' feel)
        i += 1
        k = amp * (1 if i % 2 else -1) * (0.85 if f > s[8][0] else 1.0)
        shake_keys.append((f, k))
    shake_keys.append((f_sh1 + 6, 0))
    head_turns((0, 0, 1), shake_keys, share=(("spine02", 0.05), ("neck01", 0.4), ("head", 0.55)))
    character.face_keys(body, [(f_sh0, CALM), (f_sh0 + 3, SHAKE_FACE), (f_sh1, SHAKE_FACE), (f_sh1 + 8, CALM)])
    # shot 9-11: tilt the wet ear down (towards the dad: +Y down = negative turn about +X), shoulders follow
    f_tilt = W("tilt", 9)
    f_hold_end = s[11][1] + 4
    tilt_keys += [(f_tilt - 4, -2), (f_tilt + 10, -26), (f_tilt + 14, -24), (f_hold_end, -24), (f_hold_end + 14, 0)]
    head_turns((1, 0, 0), tilt_keys, share=(("spine03", 0.08), ("spine02", 0.12), ("neck01", 0.35), ("head", 0.45)))

    # ---- shot 1: left index finger comes near (not into) the ear, on an arc, then back down
    sc.frame_set(f_st + 6)
    hf = head["frame"]
    near = canal.world(ear["open"] + Vector((0.03, 0.0, -0.01)), f_st + 6)
    limb.hand_shape(boy, "L", "point", f_st + 4)
    tgt, wr = limb.place_hand(bL, f_st + 6, near, hand_point="index_tip", pole=ear_pole(f_st + 6), normal=OUT)
    bL.go(f_st - 6, f_st + 6, tgt, arc=0.22, wrist_to=wr, shape_from="relaxed", shape_to="point", pole=ear_pole(f_st + 6))
    bL.hold(f_st + 11, s[2][0] + 6, drift=0.004)
    bL.go_rest(s[2][0] + 8, s[2][0] + 26, wrist_to=(0, 0, 0), shape_to="relaxed")
    bL.idle(s[2][0] + 32, s[6][0])

    # ---- shot 6-8: arms loose and out for balance during the shake (elbows soft, hands open)
    f_b0 = f_sh0 - 2
    for arm, side, sgn in ((bL, "L", 1), (bR, "R", -1)):
        p0 = arm.rest_point(f_b0 + 8) + arm.out_dir * 0.13 + arm.fwd * 0.08 + Vector((0, 0, 0.06))
        arm.go(f_b0, f_b0 + 8, p0, arc=0.1, overshoot=0.06, lead_deg=4, shape_to="open_soft")
        arm.hold(f_b0 + 13, f_sh1 - 4, drift=0.02, period=14, seed=sgn)
        arm.go_rest(f_sh1 - 2, f_sh1 + 14, shape_to="relaxed")
    bR.idle(f_sh1 + 20, T)
    bL.idle(f_sh1 + 20, s[10][0] - 14)

    # ---- dad: right hand onto the boy's left shoulder to stop the shake ("hurt their brain")
    f_hurt = W("hurt", 8)
    sc.frame_set(f_hurt)
    shoulder = room.bone_world(boy, "upperarm01.L") + Vector((-0.02, 0.0, 0.045))
    limb.hand_shape(man, "R", "cup", f_hurt)
    dpole = man_pole(f_hurt)
    tgt, wr = limb.place_hand(mR, f_hurt, shoulder, hand_point="palm", normal=(0, 0, -1), pole=dpole)
    mR.go(f_hurt - 12, f_hurt + 2, tgt, arc=0.2, wrist_to=wr, shape_from="relaxed", shape_to="cup", pole=dpole)
    mR.hold(f_hurt + 7, s[9][0] + 14, drift=0.004)
    mR.go_rest(s[9][0] + 16, s[9][0] + 34, wrist_to=(0, 0, 0), shape_to="relaxed")
    mR.idle(s[9][0] + 40, s[13][0] - 14)
    mL.idle(1, T, drift=0.006, period=90, seed=2.0)

    # ---- shot 10: earlobe pinch and tug back and up (head tilted)
    f_pull = W("pull", 10)
    f_lobe = f_pull - 2
    lobe_w = canal.world(ear["lobe"] + Vector((0.006, 0, 0)), f_lobe)
    limb.hand_shape(boy, "L", "pinch", f_lobe - 2)
    tgt, wr = limb.place_hand(bL, f_lobe, lobe_w, hand_point="pinch", pole=ear_pole(f_lobe), normal=OUT)
    bL.go(f_pull - 16, f_lobe, tgt, arc=0.25, wrist_to=wr, shape_from="relaxed", shape_to="pinch", pole=ear_pole(f_lobe))
    # tug: back (-X world: behind his head) and up, twice, small
    back = Vector((-1, 0, 0))
    up = Vector((0, 0, 1))
    f_back = W("back", 10)
    tug = tgt + back * 0.009 + up * 0.007
    bL.go(f_back - 4, f_back + 4, tug, arc=0.0, overshoot=0.0, lead_deg=0)
    bL.go(f_back + 9, f_back + 14, tgt + back * 0.004 + up * 0.003, arc=0.0, overshoot=0.0, lead_deg=0)
    bL.go(f_back + 18, f_back + 24, tug, arc=0.0, overshoot=0.0, lead_deg=0)
    bL.hold(f_back + 26, s[11][1] - 6, drift=0.002)
    character.face_keys(body, [(f_tilt, CALM), (f_tilt + 8, {"eyeSquintLeft": 0.4, "browDownLeft": 0.3}),
                               (s[11][1], {"eyeSquintLeft": 0.4, "browDownLeft": 0.3}), (s[11][1] + 10, CALM)])
    # ---- shot 11: the canal straightens, the bead slides out and drips
    f_str = W("straightens", 11)
    f_slide = W("slide", 11)
    sk = canal.sk
    sk.value = 0.0
    sk.keyframe_insert("value", frame=1)
    sk.keyframe_insert("value", frame=f_pull)
    sk.value = 0.75
    sk.keyframe_insert("value", frame=f_back + 8)
    sk.value = 1.0
    sk.keyframe_insert("value", frame=f_str + 8)
    sk.keyframe_insert("value", frame=s[11][1] + 6)
    sk.value = 0.0
    sk.keyframe_insert("value", frame=s[11][1] + 30)
    bead = canal.bead
    p_plug = bezier_eval(canal.pts_s, canal.t_plug)
    p_line = bezier_eval(canal.pts_line, canal.t_plug)
    out_pt = canal.pts_line[0] + Vector((0.006, 0, -0.002))
    anim.keys(bead, "location", [(1, tuple(p_plug)), (f_pull, tuple(p_plug)), (f_str + 8, tuple(p_line)),
                                 (f_slide - 2, tuple(p_line)), (f_slide + 10, tuple(out_pt))])
    # the bead wobbles under 'gravity' but stays (shot 4)
    f_grav = W("gravity", 4)
    for k, (df, dz) in enumerate(((0, 0), (4, -0.0007), (8, 0.0003), (12, -0.0005), (16, 0.0002), (22, 0))):
        bead.location = p_plug + Vector((0, 0, dz))
        bead.keyframe_insert("location", frame=f_grav + df)
    anim.keys(bead, "scale", [(f_grav, (1, 1, 1)), (f_grav + 4, (0.96, 0.96, 1.08)), (f_grav + 10, (1.02, 1.02, 0.97)),
                              (f_grav + 18, (1, 1, 1)), (f_slide - 2, (1, 1, 1)), (f_slide + 6, (1.15, 0.9, 0.9))])
    sneeze.hide_keys([bead], [(1, False), (f_slide + 11, True)])
    # the drip: a world-space drop falls from the ear onto the towel
    drop = sneeze.sphere("EarDrip", 0.0045, (0, 0, 0), glass_water("EarDripMat"), seg=32)
    f_d0 = f_slide + 10
    p_out = canal.world(out_pt, f_d0)
    sc.frame_set(f_d0 + 14)
    p_land = room.bone_world(boy, "upperarm01.L") + Vector((0.0, 0.02, 0.03))
    ks = []
    for k in range(15):
        u = k / 14
        ks.append((f_d0 + k, tuple(p_out.lerp(p_land, u) + Vector((0, 0, 0.03 * math.sin(math.pi * u) - 0.0)))))
    anim.keys(drop, "location", [(f, Vector(p) - Vector((0, 0, 0.0))) for f, p in ks])
    anim.keys(drop, "scale", [(f_d0, (0.9, 0.9, 1.2)), (f_d0 + 13, (0.9, 0.9, 1.25)), (f_d0 + 15, (1.6, 1.6, 0.3))])
    sneeze.hide_keys([drop], [(1, True), (f_d0, False), (f_d0 + 30, True)])

    # left hand back down after the tug, then the cupped palm (shot 12)
    f_cup = W("cup", 12)
    bL.go_rest(s[11][1] - 4, s[11][1] + 12, wrist_to=(0, 0, 0), shape_to="relaxed")
    f_palm = W("palm", 12) + 2
    sc.frame_set(f_palm)
    ear_w = canal.world(ear["open"] + Vector((0.016, 0.0, -0.004)), f_palm)
    out_w = (canal.world(ear["open"] + Vector((0.05, 0, 0)), f_palm) - canal.world(ear["open"], f_palm)).normalized()
    limb.hand_shape(boy, "L", "cup", f_palm - 2)
    tgt, wr = limb.place_hand(bL, f_palm, ear_w, hand_point="palm", pole=ear_pole(f_palm), normal=out_w)
    bL.go(f_cup - 6, f_palm, tgt, arc=0.25, wrist_to=wr, shape_from="relaxed", shape_to="cup", pole=ear_pole(f_palm))
    f_pr = W("press", 12)
    f = f_pr
    for _ in range(3):                                # press and release
        bL.go(f, f + 4, tgt - out_w * 0.008, arc=0, overshoot=0, lead_deg=0)
        bL.go(f + 6, f + 10, tgt + out_w * 0.006, arc=0, overshoot=0, lead_deg=0)
        sneeze.ring_pop(f"AirRing.{f}", ear_w + out_w * 0.03, 0.035, f + 4, color=(0.75, 0.9, 1.0))
        f += 12
    bL.go_rest(s[12][1] - 8, s[12][1] + 10, wrist_to=(0, 0, 0), shape_to="relaxed")
    bL.idle(s[12][1] + 16, s[14][0] - 10)

    # ---- shot 13: the dad lifts a hair dryer from the cushion and aims it at the ear from about a foot
    dryer, dparts = hair_dryer()
    f_dr0 = s[13][0] - 6
    f_aim = W("lowest", 13)
    sc.frame_set(f_aim)
    ear_aim = canal.world(ear["open"] + Vector((0.01, 0, 0)), f_aim)
    seat_spot = Vector((room.SEAT[0] - 0.2, room.SEAT[1] - 0.42, room.SEAT[2] + 0.06))   # on the cushion at his right
    nozzle_at = ear_aim + Vector((0.10, 0.27, -0.06))          # ~0.3 m from the ear, at the dad's right
    aim_dir = (ear_aim - nozzle_at).normalized()
    rot_aim = aim_dir.to_track_quat("X", "Z")
    grip_at = nozzle_at - aim_dir * 0.12 + Vector((0, 0, -0.03))
    dryer.rotation_mode = "QUATERNION"
    rot_seat = Vector((1, -0.2, 0)).normalized().to_track_quat("X", "Z")
    mid = seat_spot.lerp(grip_at, 0.5) + Vector((0.05, -0.05, 0.12))
    f_lift = f_dr0 + 14
    anim.keys(dryer, "location", [(1, tuple(seat_spot)), (f_lift, tuple(seat_spot)), (f_lift + 8, tuple(mid)),
                                  (f_aim, tuple(grip_at)), (s[13][1] - 4, tuple(grip_at)),
                                  (s[13][1] + 12, tuple(seat_spot + Vector((0, 0, 0.02))))])
    anim.keys(dryer, "rotation_quaternion", [(1, rot_seat), (f_lift, rot_seat), (f_aim, rot_aim),
                                             (s[13][1] - 4, rot_aim), (s[13][1] + 12, rot_seat)])
    sc.frame_set(f_lift)
    limb.hand_shape(man, "R", "grip", f_lift - 2)
    g0, wr0 = limb.place_hand(mR, f_lift, seat_spot, hand_point="palm", normal=(0, 0, -1), pole=man_pole(f_lift))
    mR.go(f_dr0 - 4, f_lift - 1, g0, arc=0.15, wrist_to=wr0, shape_from="relaxed", shape_to="grip", pole=man_pole(f_lift))
    sc.frame_set(f_aim)
    g1, wr1 = limb.place_hand(mR, f_aim, grip_at, hand_point="palm", pole=man_pole(f_aim))
    mR.go(f_lift + 1, f_aim, g1, arc=0.2, overshoot=0.02, wrist_to=wr1, pole=man_pole(f_aim))
    mR.hold(f_aim + 6, s[13][1] - 4, drift=0.003)
    mR.go(s[13][1] - 3, s[13][1] + 12, g0, arc=0.1, overshoot=0.0, wrist_to=wr0)
    mR.go_rest(s[13][1] + 14, s[13][1] + 26, wrist_to=(0, 0, 0), shape_to="relaxed")
    # warm air ribbons and the 'about a foot' dashed line
    f_air = f_aim + 2
    air_m = xray.glow("WarmAir", (1.0, 0.65, 0.3), strength=2.0, alpha=0.35)
    rnd = random.Random(3)
    for i in range(10):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, segments=16, ring_count=8)
        a = bpy.context.active_object
        a.name = f"WarmAir.{i}"
        a.scale = (2.4, 1, 1)
        bpy.ops.object.shade_smooth()
        xray.assign(a, air_m)
        a.rotation_mode = "QUATERNION"
        a.rotation_quaternion = rot_aim
        off = Vector((0, rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02)))
        ks = []
        for start in range(f_air + i * 3, s[13][1] - 6, 30):
            ks += [(start, tuple(nozzle_at + off)), (start + 26, tuple(ear_aim + off * 2.2 + aim_dir * -0.02))]
        if ks:
            anim.keys(a, "location", ks)
            anim.set_interpolation(a, "LINEAR", "location")
        sneeze.hide_keys([a], [(1, True), (f_air + i * 3, False), (s[13][1] - 4, True)])
    f_foot = W("foot", 13)
    dash_m = xray.glow("FootDash", YELLOW, strength=6.0, alpha=0.95)
    for i in range(9):
        p = nozzle_at.lerp(ear_aim, (i + 0.5) / 9)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.0035, depth=0.016, vertices=12, location=tuple(p))
        d = bpy.context.active_object
        d.name = f"FootDash.{i}"
        d.rotation_mode = "QUATERNION"
        d.rotation_quaternion = aim_dir.to_track_quat("Z", "Y")
        xray.assign(d, dash_m)
        anim.keys(d, "scale", [(f_foot - 6 + i, (0.001,) * 3), (f_foot - 3 + i, (1, 1, 1))])
        sneeze.hide_keys([d], [(1, True), (f_foot - 6 + i, False), (s[13][1] - 2, True)])
    f_txt = f_foot - 2
    sc.frame_set(f_txt)

    # ---- shot 14-15: the boy brings a cotton swab up; the dad's hand catches his wrist; both lower
    swab, sparts = cotton_swab()
    f_sw = W("swab", 14)
    f_sk = W("skip", 14)
    f_up0 = s[14][0] - 8
    sc.frame_set(f_up0)
    hand0 = bL.rest_point(f_up0)
    # pinch the swab: place the swab at the pinch point of the left hand after it shaped (baked follow)
    f_raise = f_sk - 2
    near_ear = canal.world(ear["open"] + Vector((0.045, -0.035, -0.035)), f_raise)
    limb.hand_shape(boy, "L", "pinch", f_up0 - 2)
    sw_pole = ear_pole(f_raise) - UP * 0.1
    tgt, wr = limb.place_hand(bL, f_raise, near_ear, hand_point="pinch", pole=sw_pole, normal=OUT + UP)
    bL.go(f_up0, f_raise, tgt, arc=0.22, wrist_to=wr, pole=sw_pole)
    sc.frame_set(f_up0)
    pin = (limb._vw(boy, "finger1-3.L", True) + limb._vw(boy, "finger2-3.L", True)) / 2
    swab.location = pin
    to_ear = (canal.world(ear["open"], f_up0) - pin).normalized()
    swab.rotation_mode = "QUATERNION"
    swab.rotation_quaternion = (Vector((0.2, 0.3, 1)).normalized()).to_track_quat("X", "Z")
    bpy.context.view_layer.update()
    bake_follow(swab, boy, "finger2-3.L", f_up0, T, step=1)
    sneeze.hide_keys([swab] + sparts[1:], [(1, True), (f_up0 - 3, False)])
    # the dad's hand catches the wrist (shot 14, on 'swab') and lowers it
    f_catch = f_sw + 2
    sc.frame_set(f_catch)
    wrist_b = room.bone_world(boy, "wrist.L")
    limb.hand_shape(man, "R", "grip", f_catch - 2)
    tgt_m, wr_m = limb.place_hand(mR, f_catch, wrist_b + Vector((-0.01, 0.0, -0.012)), hand_point="palm",
                                  pole=man_pole(f_catch))
    mR.go(f_catch - 12, f_catch, tgt_m, arc=0.2, wrist_to=wr_m, shape_from="relaxed", shape_to="grip",
          pole=man_pole(f_catch))
    f_low = s[15][0] + 12
    bL.hold(f_raise + 5, f_catch + 2, drift=0.002)
    lowered = bL.rest_point(f_low) + Vector((0.12, 0.05, 0.16))
    bL.go(f_catch + 4, f_low, lowered, arc=0.05, overshoot=0.02, lead_deg=2)
    sc.frame_set(f_low)
    tgt_m2, _ = limb.place_hand(mR, f_low, room.bone_world(boy, "wrist.L") + Vector((-0.01, 0, -0.012)), hand_point="palm")
    mR.go(f_catch + 4, f_low, tgt_m2, arc=0.05, overshoot=0.02, lead_deg=2)
    mR.hold(f_low + 4, T, drift=0.004)
    bL.hold(f_low + 4, T, drift=0.003)
    character.face_keys(man_body, [(1, {"mouthSmileLeft": 0.15, "mouthSmileRight": 0.15}),
                                   (f_catch, {"browInnerUp": 0.4, "mouthSmileLeft": 0.0, "mouthSmileRight": 0.0}),
                                   (f_low + 10, {"browInnerUp": 0.1, "mouthSmileLeft": 0.35, "mouthSmileRight": 0.35})])
    # ghost swab in the x-ray (shot 15): pushes the wax and the bead deeper, the eardrum flashes red
    f_pl = W("plunger", 15)
    f_deep = W("deeper", 15)
    ghost_m = xray.glow("GhostSwab", (1.0, 1.0, 1.0), strength=2.5, alpha=0.5)
    gsw, gparts = cotton_swab()
    for p in gparts:
        xray.assign(p, ghost_m)
    parent_frame(gsw, hf)
    d_in = (canal.pts_s[2] - canal.pts_s[0]).normalized()
    gsw.rotation_mode = "QUATERNION"
    gsw.rotation_quaternion = (-d_in).to_track_quat("X", "Z")
    start = canal.pts_s[0] - d_in * 0.06               # swab centre; its cotton tip is 4.4 cm ahead of it
    push = canal.pts_s[0] - d_in * 0.022
    anim.keys(gsw, "location", [(s[15][0] - 2, tuple(start)), (f_pl, tuple(start + d_in * 0.012)),
                                (f_deep, tuple(push)), (x4[1], tuple(push))])
    sneeze.hide_keys([gsw] + gparts[1:], [(1, True), (s[15][0] - 2, False), (x4[1], True)])
    deep = bezier_eval(canal.pts_s, 0.86)
    anim.keys(bead, "location", [(s[15][0] - 4, tuple(p_plug)), (W("pushing", 15) + 2, tuple(p_plug)),
                                 (f_deep + 4, tuple(deep))])
    anim.keys(bead, "scale", [(s[15][0] - 4, (1, 1, 1))])
    anim.keys(canal.wax, "location", [(W("pushing", 15) + 2, (0, 0, 0)), (f_deep + 4, tuple(d_in * 0.004))])

    # ---- glows on the words
    cm = canal.canal_mat
    sneeze.glow_fade(cm, [(1, 3.0), (W("canal", 2), 3.0), (W("canal", 2) + 5, 6.0), (s[3][0], 3.2)], alpha=0.7)
    # yellow spark tracing the S on 'bends'
    f_bd = W("bends", 2)
    sp = sneeze.sphere("SSpark", 0.0016, canal.pts_s[0], xray.glow("SSpark.mat", YELLOW, strength=20.0, alpha=1.0), seg=16)
    parent_frame(sp, hf)
    anim.keys(sp, "location", [(f_bd - 2 + k * 2, tuple(bezier_eval(canal.pts_s, k / 10))) for k in range(11)])
    anim.keys(sp, "scale", [(f_bd - 3, (0.01,) * 3), (f_bd - 2, (1, 1, 1)), (f_bd + 18, (1, 1, 1)), (f_bd + 21, (0.01,) * 3)])
    # magenta rim where the bead clings on 'tension'
    f_te = W("tension", 4)
    rim_m = xray.glow("TensionRim", MAGENTA, strength=0.0, alpha=0.95)
    rim = torus("TensionRim", 0.0035, 0.0006, p_plug, canal.tangent(canal.t_plug), rim_m)
    parent_frame(rim, hf)
    rim.location = p_plug
    sneeze.glow_fade(rim_m, [(1, 0.0), (f_te - 1, 0.0), (f_te + 4, 9.0), (s[4][1], 6.0), (s[5][1], 0.0)], alpha=0.95)
    sneeze.hide_keys([rim], [(1, True), (f_te - 2, False), (s[5][1] + 2, True)])
    # down chevrons on 'gravity' (the pull that is not enough)
    sc.frame_set(f_grav)
    chev = fx.chevron_row("GravityArrows", (0, 0, 0), (0, 0, -1), n=3, size=0.0035, gap=0.0034, color=YELLOW,
                          f0=f_grav, frames=s[4][1] + 10, period=12, facing=(0.3, 1, 0.1))
    chev.location = canal.world(p_plug + Vector((0, 0, -0.008)), f_grav)
    sneeze.hide_keys([chev] + list(chev.children), [(1, True), (f_grav, False), (s[4][1] + 2, True)])
    # the wax glows on 'waxy' and the bead's edge pins
    f_wx = W("waxy", 5)
    sneeze.glow_fade(canal.wax_mat, [(1, 1.6), (f_wx - 1, 1.6), (f_wx + 5, 5.0), (s[5][1], 3.5), (s[5][1] + 6, 1.6)],
                     alpha=0.4)
    # the eardrum flashes red on 'deeper'
    em = next(n for n in canal.drum_mat.node_tree.nodes if n.type == "EMISSION")
    anim.socket_keys(em.inputs["Color"], [(1, (1.0, 0.55, 0.6, 1)), (f_deep, (1.0, 0.55, 0.6, 1)),
                                          (f_deep + 4, (*RED, 1))])
    sneeze.glow_fade(canal.drum_mat, [(1, 1.5), (f_deep, 1.5), (f_deep + 4, 9.0), (x4[1], 6.0)], alpha=0.8)

    # brain slosh + '10x' + red flash (shots 7-8)
    br = head["brain"]
    bl0 = br.location.copy()
    ks = [(s[7][0] - 2, tuple(bl0))]
    f = s[7][0]
    k = 0
    while f < f_sh1:                                  # the brain lags the skull: offset opposite to the turn
        k += 1
        ks.append((f, tuple(bl0 + Vector((0.0045 * (1 if k % 2 else -1), 0, 0)))))
        f += 4
    ks.append((f_sh1 + 8, tuple(bl0)))
    anim.keys(br, "location", ks)
    f_ten = W("ten", 7)
    sc.frame_set(f_ten)
    hpos = room.bone_world(boy, "head") + Vector((0, 0, 0.08))
    cam_dir = Vector(w.shots[6]["world_cam"]["dir"]).normalized()
    side = cam_dir.cross(Vector((0, 0, 1))).normalized()
    txt = facing_text("TenX", "10x", hpos + side * -0.085 + Vector((0, 0, 0.06)), cam_dir, size=0.05)
    anim.keys(txt, "scale", [(f_ten - 1, (0.001,) * 3), (f_ten + 3, (1.15,) * 3), (f_ten + 7, (1, 1, 1))])
    sneeze.hide_keys([txt], [(1, True), (f_ten - 1, False), (s[7][1] + 2, True)])
    f_hu = W("hurt", 8)
    flash = sneeze.glow_keys("BrainFlash", head["p"](0.95, 0.5, 0.78), 0.022, RED,
                             [(1, 0.0), (f_hu - 1, 0.0), (f_hu + 4, 8.0), (s[8][1] - 6, 4.0), (s[8][1], 0.0)],
                             parent=hf)
    sneeze.glow_keys("BrainFlash2", head["p"](-0.95, 0.5, 0.78), 0.02, RED,
                     [(1, 0.0), (f_hu + 1, 0.0), (f_hu + 6, 7.0), (s[8][1] - 6, 3.5), (s[8][1], 0.0)], parent=hf)

    # x-ray parts visible only in the windows
    windows_hide(canal.parts + [sp], wins)
    windows_hide([head["skull"], head["brain"]], [x2])

    # ---- faces lights
    sc.frame_set(1)
    face_c = sneeze.eyes(boy).copy()
    sneeze.face_light(face_c, (0.9, 0.5, 0.35), 22, "BoyFaceKey")
    sneeze.face_light(sneeze.eyes(man).copy(), (0.9, -0.4, 0.35), 18, "ManFaceKey")

    # ---- camera anchors
    def ear_pt(dx=0.0):
        return lambda f: canal.world(ear["open"] + Vector((dx, 0, 0)), f)
    w.anchor("boy_face", lambda f: (sc.frame_set(f), sneeze.eyes(boy))[1] + Vector((0, 0.02, -0.03)), 0.13)
    w.anchor("boy_head", lambda f: (sc.frame_set(f), sneeze.eyes(boy))[1] + Vector((-0.03, 0.02, 0.01)), 0.15)
    w.anchor("boy_ear", ear_pt(-0.01), 0.07)
    w.anchor("canal", lambda f: canal.world(bezier_eval(canal.pts_s, 0.45), f), 0.016)
    w.anchor("boy_upper", lambda f: (sc.frame_set(f), sneeze.eyes(boy).lerp(room.bone_world(boy, "spine01"), 0.5))[1], 0.3)
    w.anchor("both", lambda f: (sc.frame_set(f), (sneeze.eyes(boy) + sneeze.eyes(man)) / 2 + Vector((0, 0, -0.12)))[1], 0.42)
    w.anchor("dryer_ear", (nozzle_at + ear_aim) / 2 + Vector((0, 0, -0.02)), 0.2)
    w.anchor("swab_hands", lambda f: (sc.frame_set(f), room.bone_world(boy, "wrist.L").lerp(sneeze.eyes(boy), 0.5))[1], 0.22)
    sc.frame_set(1)
    _log(f"x-ray windows {wins}, shake {f_sh0}-{f_sh1}, tilt {f_tilt}, drip {f_d0}")


def boy_xray(body, rig, head, canal, windows):
    """The boy's skin turns to glass in the windows: a glassy copy of the body, clothes/hair/towel hidden."""
    xb = body.copy()
    xb.data = body.data.copy()
    xb.name = "BoyXray"
    bpy.context.scene.collection.objects.link(xb)
    for m in xb.modifiers:
        if m.type == "MASK" and m.name.startswith("Delete."):
            m.show_render = False
    xb.data.materials.clear()
    xray.assign(xb, xray.xray_skin(edge_glow=1.3, opacity=0.0, blend=0.25))
    normal = [o for o in rig.children if o.type == "MESH" and o is not xb]
    towel_obj = bpy.data.objects.get("Towel")
    if towel_obj is not None:
        normal.append(towel_obj)
    windows_hide(normal, windows, visible_inside=False)
    windows_hide([xb], windows, visible_inside=True)
    return xb
