"""'When Your Ring Won't Come Off' (stuck_ring): single set, one camera path (lib/world.py).

Two places in one scene: the backyard (bee_attack / tornado street and lawn) with the man, the woman, a patio table
and the cat for the hook and the ending; and a light-blue macro stage far away with a big textured LEFT hand
(papercut's model, fingers +Z, palm +Y, camera at -Y sees the back) for the fix steps: swelling, ice, soap,
floss, the warning signs and the ring cutter.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from lib import anim, character, common, fx, limb, stage, xray
from shots import ear_water as ew
from shots import papercut as pc
from shots import saw_stop as st
from shots import sneeze
from shots import tornado as tn

principled, box, ball, cyl, empty = st.principled, st.box, st.ball, st.cyl, st.empty
key, show = tn.key, tn.show

MAN_AT = Vector((-0.35, 0.0, 0.0))
WOMAN_AT = Vector((0.4, 0.3, 0.0))
TABLE = Vector((0.1, -0.55, 0.0))
TABLE_Z = 0.76
MACRO = Vector((40.0, -40.0, 5.0))       # where the big hand stands
RING_Z = 0.705                           # ring height on the hand model (proximal phalanx)
YELLOW = (1.0, 0.82, 0.18)
NAVY = (0.004, 0.012, 0.07)
DEEP_RED = (0.55, 0.004, 0.002)
AMBER = (1.0, 0.45, 0.02)
BLUE = (0.35, 0.7, 1.0)
RED = (1.0, 0.1, 0.06)
FRONT = Vector((0, -1, 0))


# ================================================================ materials
def gold():
    m = principled("Gold", (1.0, 0.66, 0.18), metal=1.0, rough=0.22)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.1, 1)
    b.inputs["Emission Strength"].default_value = 0.06
    return m


def glass(name, color, rough=0.05, ior=1.31, emit=0.15):
    m = principled(name, color, rough=rough)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Transmission Weight"].default_value = 0.95
    b.inputs["IOR"].default_value = ior
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = emit
    return m


def torus(name, major, minor, mat, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=96, minor_segments=20,
                                     location=tuple(loc))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def tube(name, pts, radius, mat, res=12):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 4, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (*c, 1)
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def arrow_arc(name, centre, radius, a0, a1, mat, thick=0.008, n=24):
    """Curved arrow in the horizontal plane round `centre` (angles in degrees)."""
    pts = [centre + Vector((math.cos(math.radians(a)) * radius, math.sin(math.radians(a)) * radius, 0))
           for a in (a0 + (a1 - a0) * i / n for i in range(n + 1))]
    t = tube(name, pts, thick, mat)
    d = (pts[-1] - pts[-2]).normalized()
    bpy.ops.mesh.primitive_cone_add(radius1=thick * 3.2, depth=thick * 7, location=tuple(pts[-1] + d * thick * 2.5))
    h = bpy.context.active_object
    h.name = name + ".head"
    h.rotation_mode = "QUATERNION"
    h.rotation_quaternion = d.to_track_quat("Z", "Y")
    h.data.materials.append(mat)
    return [t, h]


def straight_arrow(name, tail, tip, mat, thick=0.012):
    d = (tip - tail).normalized()
    t = tube(name, [tail, tip - d * thick * 5], thick, mat)
    bpy.ops.mesh.primitive_cone_add(radius1=thick * 3, depth=thick * 6, location=tuple(tip - d * thick * 3))
    h = bpy.context.active_object
    h.name = name + ".head"
    h.rotation_mode = "QUATERNION"
    h.rotation_quaternion = d.to_track_quat("Z", "Y")
    h.data.materials.append(mat)
    return [t, h]


def label(name, text, loc, size=0.085, color=NAVY, strength=1.0):
    return fx.upright_text(name, text, tuple(loc), size=size, color=color, strength=strength)


def pop_in(objs, f0, f1=None):
    """Visible from f0 (to f1), popping up to full size."""
    show(objs, f0, f1)
    for o in objs:
        s = Vector(o.scale)
        anim.keys(o, "scale", [(f0, tuple(s * 0.3)), (f0 + 4, tuple(s * 1.18)), (f0 + 7, tuple(s))])


# ================================================================ the big hand
class Hand:
    """The textured hand on the macro stage. Model space: fingers +Z (length 1), ring finger at x -0.09."""

    def __init__(self):
        pivot, mesh, pad, normal = pc.real_hand("BigHand")
        mesh.parent = None
        mesh.location = (0, 0, 0)
        bpy.data.objects.remove(pivot)
        self.mesh = mesh
        self.root = empty("BigHand.root", tuple(MACRO))
        mesh.parent = self.root
        mesh.matrix_parent_inverse.identity()
        self.prof = self._profile()
        self._weights()
        self._paint()

    def _profile(self):
        """Centre and radii of the ring finger every 1 cm of model height."""
        prof = {}
        co = [v.co for v in self.mesh.data.vertices]
        for i in range(64, 98):
            z = i / 100
            band = [p for p in co if abs(p.z - z) < 0.018 and -0.155 < p.x < -0.04]
            if len(band) < 6:
                continue
            x0, x1 = min(p.x for p in band), max(p.x for p in band)
            y0, y1 = min(p.y for p in band), max(p.y for p in band)
            prof[z] = ((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2)
        print("[stuck_ring] ring finger at %.2f: %s" % (RING_Z, [round(v, 3) for v in self._at(prof, RING_Z)]),
              flush=True)
        return prof

    @staticmethod
    def _at(prof, z):
        ks = sorted(prof)
        z = max(ks[0], min(ks[-1], z))
        hi = next(k for k in ks if k >= z - 1e-9)
        lo = max(k for k in ks if k <= z + 1e-9)
        u = 0 if hi == lo else (z - lo) / (hi - lo)
        return tuple(a + (b - a) * u for a, b in zip(prof[lo], prof[hi]))

    def at(self, z):
        return self._at(self.prof, z)

    def centre(self, z):
        cx, cy, _, _ = self.at(z)
        return Vector((cx, cy, z))

    def world(self, z, dy=0.0, dx=0.0):
        """World point on the finger axis (hand at rest)."""
        return MACRO + self.centre(z) + Vector((dx, dy, 0))

    def axis(self, z=RING_Z):
        return (self.centre(z + 0.08) - self.centre(z - 0.05)).normalized()

    def _weights(self):
        """Shape key 'swell' (puffy above and below the ring) and per-vertex masks for redness and blueness."""
        me = self.mesh.data
        self.mesh.shape_key_add(name="Basis")
        sk = self.mesh.shape_key_add(name="swell")
        red = me.attributes.new("swell_w", "FLOAT", "POINT")
        blue = me.attributes.new("tip_w", "FLOAT", "POINT")
        for v in me.vertices:
            p = v.co
            cx, cy, rx, ry = self.at(p.z)
            inside = -0.155 < p.x < -0.035 and p.z > 0.60
            side = max(0.0, 1.0 - max(0.0, abs(p.x - cx) - rx - 0.004) / 0.012) if inside else 0.0
            w = 0.0
            if side:
                up = math.exp(-((p.z - (RING_Z + 0.075)) / 0.05) ** 2)
                down = math.exp(-((p.z - (RING_Z - 0.05)) / 0.028) ** 2)
                w = side * min(1.0, up + 0.7 * down) * min(1.0, abs(p.z - RING_Z) / 0.022)
                r = Vector((p.x - cx, p.y - cy, 0))
                sk.data[v.index].co = p + r * 0.42 * w
                red.data[v.index].value = side * math.exp(-((p.z - (RING_Z + 0.06)) / 0.14) ** 2)
                blue.data[v.index].value = side * max(0.0, min(1.0, (p.z - 0.76) / 0.1))
        sk.value = 0.0
        self.swell = sk

    def _paint(self):
        """Mix pink (swelling) and blue-white (no blood) into the skin colour by the vertex masks."""
        nt = self.mesh.data.materials[0].node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        src = bsdf.inputs["Base Color"].links[0].from_socket
        self.fac = {}
        for attr, colour in (("swell_w", (0.55, 0.045, 0.035, 1)), ("tip_w", (0.16, 0.22, 0.5, 1))):
            a = nt.nodes.new("ShaderNodeAttribute")
            a.attribute_name = attr
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            nt.links.new(a.outputs["Fac"], mul.inputs[0])
            mul.inputs[1].default_value = 0.0
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            nt.links.new(mul.outputs[0], mix.inputs["Factor"])
            nt.links.new(src, mix.inputs[6])
            mix.inputs[7].default_value = colour
            src = mix.outputs[2]
            self.fac[attr] = mul.inputs[1]
        nt.links.new(src, bsdf.inputs["Base Color"])

    def ring(self, name="BigRing", z=RING_Z, grow=1.13):
        cx, cy, rx, ry = self.at(z)
        o = torus(name, rx * grow, 0.0115, gold(), loc=tuple(MACRO + Vector((cx, cy, z))))
        o.scale = (1.0, ry / rx, 1.0)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = self.axis(z).to_track_quat("Z", "Y")
        return o

    def ring_pose(self, ring, frame, z, spin=0.0, grow=1.13):
        """Key the ring at height z on the finger, turned `spin` degrees about the finger."""
        cx, cy, rx, ry = self.at(z)
        a = self.axis(z)
        ring.location = MACRO + Vector((cx, cy, z))
        ring.rotation_quaternion = Quaternion(a, math.radians(spin)) @ a.to_track_quat("Z", "Y")
        k = rx * grow / (self.at(RING_Z)[2] * 1.13)
        ring.scale = (k, k * (ry / rx), k)
        for p in ("location", "rotation_quaternion", "scale"):
            ring.keyframe_insert(p, frame=frame)


# ================================================================ props on the macro stage
def doormat(at):
    mat = principled("Mat", (0.33, 0.17, 0.06), rough=0.95)
    edge = principled("MatEdge", (0.12, 0.3, 0.1), rough=0.9)
    parts = [box("Doormat.edge", at + Vector((-0.17, -0.03, -0.05)), at + Vector((0.17, 0.0, 0.05)), edge, bevel=0.012),
             box("Doormat", at + Vector((-0.155, -0.042, -0.038)), at + Vector((0.155, -0.028, 0.038)), mat, bevel=0.008)]
    t = label("Doormat.text", "HOME SWEET HOME", at + Vector((0, -0.047, 0)), size=0.028, color=(1.0, 0.95, 0.75),
              strength=1.0)
    return parts + [t]


def ice_bag(at):
    """A clear bag of ice cubes pressed to the finger's side."""
    ice = glass("Ice", (0.45, 0.8, 1.0), rough=0.04, emit=0.12)
    root = empty("IceBag", tuple(at))
    r = random.Random(5)
    parts = []
    for i in range(9):
        p = Vector((r.uniform(-0.05, 0.05), r.uniform(-0.045, 0.045), (i // 3 - 1) * 0.075 + r.uniform(-0.01, 0.01)))
        c = box(f"Cube.{i}", at + p - Vector((0.033,) * 3), at + p + Vector((0.033,) * 3), ice, bevel=0.012)
        parts.append(c)
    bpy.context.view_layer.update()
    for p in parts:
        st.keep(p, root)
    return root, parts


def bubbles(centre, f0, f1, n=26, seed=3):
    film = glass("Soap", (0.85, 0.95, 1.0), rough=0.0, ior=1.08, emit=0.22)
    r = random.Random(seed)
    out = []
    for i in range(n):
        a = r.uniform(0, 6.283)
        d = r.uniform(0.06, 0.13)
        p = centre + Vector((math.cos(a) * d, math.sin(a) * d * 0.8, r.uniform(-0.06, 0.09)))
        o = ball(f"Bubble.{i}", r.uniform(0.008, 0.024), p, film, seg=20)
        f = f0 + int(r.uniform(0, max(1, (f1 - f0) * 0.4)))
        show([o], f, f1)
        anim.keys(o, "location", [(f, tuple(p)), (f1, tuple(p + Vector((r.uniform(-0.02, 0.02), 0, r.uniform(0.03, 0.1)))))])
        anim.keys(o, "scale", [(f, (0.2, 0.2, 0.2)), (f + 5, (1, 1, 1))])
        out.append(o)
    return out


def floss_points(hand, z_top, z_ring, turns_pitch=0.0165, n_turn=28):
    """A snug coil from z_top down to just above the ring."""
    pts = []
    turns = (z_top - z_ring) / turns_pitch
    n = int(turns * n_turn)
    for i in range(n + 1):
        u = i / n
        z = z_top - (z_top - z_ring) * u
        a = u * turns * 2 * math.pi + math.pi / 2
        cx, cy, rx, ry = hand.at(z)
        pts.append(MACRO + Vector((cx + math.cos(a) * (rx + 0.006), cy + math.sin(a) * (ry + 0.006), z)))
    return pts


def ring_cutter(at):
    """Small hand cutter: two dark handles, a jaw under the band and a toothed wheel. Origin at the jaw."""
    steel = principled("Steel", (0.75, 0.77, 0.8), metal=1.0, rough=0.25)
    grip = principled("Grip", (0.04, 0.12, 0.4), rough=0.45)
    root = empty("Cutter", tuple(at))
    parts = [box("Jaw", at + Vector((-0.015, -0.02, -0.022)), at + Vector((0.11, 0.0, -0.006)), steel, bevel=0.004),
             box("Head", at + Vector((0.07, -0.028, -0.028)), at + Vector((0.14, 0.0, 0.045)), steel, bevel=0.01),
             tube("Handle.a", [at + Vector((0.13, -0.014, 0.025)), at + Vector((0.34, -0.03, 0.07))], 0.018, grip),
             tube("Handle.b", [at + Vector((0.13, -0.014, -0.012)), at + Vector((0.34, -0.03, -0.075))], 0.018, grip)]
    wheel = cyl("Wheel", 0.038, 0.007, at + Vector((0.035, -0.014, 0.028)), (0, 1, 0), steel)
    bpy.context.view_layer.update()
    teeth = []
    for i in range(20):
        a = i / 20 * 6.283
        c = wheel.location + Vector((math.cos(a) * 0.04, 0, math.sin(a) * 0.04))
        t = box(f"Tooth.{i}", c - Vector((0.004, 0.0035, 0.004)), c + Vector((0.004, 0.0035, 0.004)), steel)
        teeth.append(t)
    bpy.context.view_layer.update()
    for t in teeth:
        st.keep(t, wheel)
    for p in parts + [wheel]:
        st.keep(p, root)
    return root, wheel, parts + [wheel] + teeth


def arc_band(name, hand, z, gap_deg, mat, grow=1.13):
    """The ring after the cut: the same band with a gap facing the camera-right side."""
    cx, cy, rx, ry = hand.at(z)
    pts = []
    for i in range(72 + 1):
        a = math.radians(-60 + gap_deg / 2 + (360 - gap_deg) * i / 72)
        pts.append(MACRO + Vector((cx + math.cos(a) * rx * grow, cy + math.sin(a) * ry * grow, z)))
    return tube(name, pts, 0.0115, mat)


# ================================================================ people
def build_man():
    body, rig = character.build_character("man")
    character.load_face_units(body)
    character.arms_down(rig, degrees=8.0)
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.004, 0.0
    bpy.context.view_layer.update()
    st.tee_print(rig, "@WhyInsideFilms", size=0.036)
    return body, tn.Body(rig, "Man", MAN_AT, 0.95)


def patio_table():
    wood = principled("TableWood", (0.55, 0.3, 0.13), rough=0.5)
    leg = principled("TableLeg", (0.12, 0.12, 0.13), rough=0.35, metal=0.8)
    cyl("Table.top", 0.46, 0.04, TABLE + Vector((0, 0, TABLE_Z - 0.02)), (0, 0, 1), wood)
    cyl("Table.leg", 0.035, TABLE_Z - 0.04, TABLE + Vector((0, 0, (TABLE_Z - 0.04) / 2)), (0, 0, 1), leg)
    cyl("Table.foot", 0.25, 0.03, TABLE + Vector((0, 0, 0.015)), (0, 0, 1), leg)
    glass_ = glass("Glass", (0.95, 0.98, 1.0), ior=1.45, emit=0.0)
    cyl("Glass.cup", 0.035, 0.12, TABLE + Vector((0.27, 0.1, TABLE_Z + 0.06)), (0, 0, 1), glass_)


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.15)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.2, (1.0, 0.93, 0.82), math.radians(4)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(46), 0, math.radians(-26))
    tn.build_ground()
    ramp = next(n for n in bpy.data.materials["Lawn"].node_tree.nodes if n.type == "VALTORGB")
    ramp.color_ramp.elements[0].color = (0.05, 0.13, 0.016, 1)
    ramp.color_ramp.elements[1].color = (0.14, 0.27, 0.045, 1)
    tn.build_street()
    tn.fence()
    patio_table()
    common.add_area_light((0.3, -2.6, 2.2), (0.0, 0.0, 1.3), power=35, size=1.5, color=(1.0, 0.94, 0.86), name="FaceFill")

    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot: w.word(word, shot=shot)          # noqa: E731

    # ------------------------------------------------ people
    body, man = build_man()
    woman = tn.build_woman()
    man.relaxed(1)
    man.move(1, MAN_AT, (0, 0, 0))
    woman.move(1, WOMAN_AT, (0, 0, -14))
    woman.relaxed(1)
    f_end = s[8][0]
    face, face_of = st.face, st.face_of
    strain = face_of(st.FOCUS, mouthPressLeft=0.7, mouthPressRight=0.7, eyeSquintLeft=0.6, eyeSquintRight=0.6,
                     browDownLeft=0.6, browDownRight=0.6)
    f_pull = W("pull", 1)
    character.face_keys(body, [(1, strain), (f_pull, strain), (f_pull + 8, face_of(strain, jawOpen=0.3)),
                               (s[1][1], strain), (f_end - 4, face()), (f_end + 2, face_of(st.PEEK)),
                               (total, face_of(st.STARE))])
    # hands meet at the lower chest and tug (IK with arcs: lib/limb.py)
    mL, mR = limb.Arm(man.rig, "L"), limb.Arm(man.rig, "R")
    chest = MAN_AT + Vector((0.02, -0.27, 1.22))
    for arm, at, pole in ((mL, chest + Vector((0.035, 0, 0)), Vector((0.45, 0.05, -0.3))),
                          (mR, chest + Vector((-0.075, -0.02, 0.0)), Vector((-0.45, 0.05, -0.3)))):
        arm.pole_offset = pole
        arm._key_target(1, at)
        arm._key_pole(1)
        arm.last = (1, at)
    limb.hand_shape(man.rig, "L", "relaxed", 1)
    limb.hand_shape(man.rig, "R", "pinch", 1)
    mR.wrist_keys([(1, (0, 0, 0))])
    base_l, base_r = mL.last[1].copy(), mR.last[1].copy()
    f, i = 1, 0
    while f < s[1][1] + 6:                                  # yank, settle, yank harder
        k = 0.045 if f < f_pull else 0.075
        out = i % 2
        mR._key_target(f, base_r + Vector((-k * out, 0, 0.018 * out)))
        mR._key_pole(f)
        mL._key_target(f, base_l + Vector((k * 0.45 * out, 0, -0.008 * out)))
        mL._key_pole(f)
        man.pose(f, spine03=(5 + 4 * out, 0, 3 * out), head=(12, 0, -3))
        f += 6 if f < f_pull else 5
        i += 1
    for arm, side in ((mL, "L"), (mR, "R")):                 # ending: arms back down at his sides
        arm._key_target(f_end - 8, arm.rest_point(f_end - 8))
        arm._key_pole(f_end - 8)
        arm.last = (f_end - 8, arm.rest_point(f_end - 8))
        arm.idle(f_end - 6, total)
    limb.hand_shape(man.rig, "R", "relaxed", f_end - 8)
    man.pose(f_end - 4, spine03=(0, 0, 0), head=(0, 0, 0))
    f_put = W("put", 8)
    man.pose(f_put - 8, head=(6, 0, -24))
    man.pose(f_put + 6, head=(6, 0, -24))
    man.pose(min(total, f_put + 18), head=(20, 0, 18))
    # the ring on his left hand (hook) and its yellow marker
    sc.frame_set(1)
    bpy.context.view_layer.update()
    a = man.bone("finger4-1.L", 1)
    b = man.bone("finger4-1.L", 1, tail=True)
    small = torus("SmallRing", 0.0135, 0.0058, gold(), loc=tuple(a.lerp(b, 0.6)))
    small.rotation_mode = "QUATERNION"
    small.rotation_quaternion = (b - a).normalized().to_track_quat("Z", "Y")
    bpy.context.view_layer.update()
    ew.bake_follow(small, man.rig, "finger4-1.L", 1, s[1][1] + 8)
    show([small], None, s[1][1] + 9)

    # woman: watches, then raises a brow; at the end points at the table
    woman.pose(1, head=(0, 0, 22))
    woman.pose(f_pull + 6, head=(0, 6, 26))
    woman.pose(f_end, head=(0, 0, -14))
    woman.pose(total, head=(0, 5, -10))

    # ------------------------------------------------ ending: the ring flies, the cat takes it
    fly = torus("FlyRing", 0.05, 0.014, gold())
    f_land = f_put - 6
    start = MAN_AT + Vector((0.05, -0.3, 1.35))
    land = TABLE + Vector((-0.08, -0.12, TABLE_Z + 0.015))
    for i in range(13):
        u = i / 12
        fr = f_end - 6 + round((f_land - (f_end - 6)) * u)
        p = start.lerp(land, u) + Vector((0, 0, 0.5 * math.sin(math.pi * u)))
        key(fly, "location", fr, p)
        key(fly, "rotation_euler", fr, Euler((u * 12, u * 5, 0)))
    key(fly, "rotation_euler", f_land + 4, Euler((0, 0, 0)))
    f_bat = min(total - 14, f_put + 10)
    key(fly, "location", f_bat, land)
    key(fly, "location", f_bat + 6, land + Vector((0.4, -0.12, 0.03)))
    key(fly, "location", f_bat + 14, land + Vector((0.66, -0.2, -0.7)))
    show([fly], f_end - 6)
    sneeze.ring_pop("Glint", tuple(land + Vector((0, 0, 0.005))), 0.09, f_land)
    cat_root, cat_parts = tn.load_model(["models", "cat", "scene.gltf"], "Cat",
                                        TABLE + Vector((-0.3, -0.08, TABLE_Z)), size=0.3, axis=2, rot=55)
    cat_at = cat_root.location.copy()
    key(cat_root, "location", f_bat - 7, cat_at)
    key(cat_root, "location", f_bat, cat_at + Vector((0.19, -0.04, 0.06)))
    key(cat_root, "location", f_bat + 8, cat_at + Vector((0.13, -0.02, 0.0)))
    show(tn.tree_of(cat_root), f_end - 20)

    # ================================================ macro stage
    stage.cyclorama(width=30, depth=10, height=20, color=(0.16, 0.45, 0.95), name="MacroBack")
    back = bpy.data.objects["MacroBack"]
    back.location = MACRO + Vector((0, 2.2, -3.0))
    common.add_area_light(tuple(MACRO + Vector((-1.6, -2.0, 1.9))), tuple(MACRO + Vector((-0.08, 0.1, 0.7))),
                          power=30, size=1.0, color=(1.0, 0.93, 0.85), name="MacroKey")
    common.add_area_light(tuple(MACRO + Vector((2.0, -1.4, 0.8))), tuple(MACRO + Vector((-0.08, 0.1, 0.7))),
                          power=7, size=2.0, color=(0.8, 0.9, 1.0), name="MacroFill")
    common.add_area_light(tuple(MACRO + Vector((1.0, 1.0, 1.8))), tuple(MACRO + Vector((-0.08, 0.1, 0.75))),
                          power=18, size=0.8, name="MacroRim")
    hand = Hand()
    ring = hand.ring()
    ring_c = hand.world(RING_Z)

    f_person = W("personally", 2)
    f_swell, f_lives = W("swell", 3), W("lives", 3)
    f_raise, f_ice = W("raise", 4), W("ice", 4)
    f_cold = W("cold", 4)
    f_soap, f_twist, f_yank = W("soapy", 5), W("twist", 5), W("yank", 5)
    f_unscrew = W("unscrewing", 5)
    f_wrap, f_under = W("Wrap", 6), W("slip", 6)
    f_unwind = f_under + 14
    f_blue, f_help, f_cut, f_ring = W("blue", 7), W("help", 7), W("cut", 7), W("ring", 7)

    f_snap = W("off", 7)                                   # the band opens with room to be seen

    # swelling: up in shots 2-3, down with the ice
    fac = hand.fac["swell_w"]
    sk = hand.swell
    for f, v, red in ((1, 0.25, 0.2), (s[2][0], 0.3, 0.25), (f_person, 0.75, 0.55), (f_swell, 0.8, 0.6),
                      (f_swell + 8, 1.0, 0.75), (f_ice, 1.0, 0.75), (s[4][1], 0.3, 0.2), (s[5][0], 0.3, 0.2),
                      (f_unwind, 0.3, 0.2), (s[6][1], 0.12, 0.1), (f_blue - 2, 0.6, 0.3), (f_snap, 0.6, 0.3),
                      (f_snap + 14, 0.2, 0.1), (total, 0.2, 0.1)):
        sk.value = v
        sk.keyframe_insert("value", frame=f)
        fac.default_value = red
        fac.keyframe_insert("default_value", frame=f)
    anim.socket_keys(hand.fac["tip_w"], [(s[7][0] - 2, 0.0), (f_blue - 4, 0.0), (f_blue + 6, 0.92), (total, 0.92)])

    # the hand twitches and the ring jumps when the finger "takes it personally"
    home = Vector(hand.root.location)
    anim.keys(hand.root, "location", [(s[2][0], tuple(home + Vector((0, 0, -0.03)))), (s[2][0] + 10, tuple(home)),
                                      (f_person, tuple(home)), (f_person + 3, tuple(home + Vector((0.02, 0, 0.012)))),
                                      (f_person + 7, tuple(home + Vector((-0.015, 0, 0)))), (f_person + 11, tuple(home)),
                                      # shot 4: raised above where it was (the camera stays put, so it reads)
                                      (f_raise - 8, tuple(home + Vector((0, 0, -0.14)))),
                                      (f_raise + 10, tuple(home + Vector((0, 0, 0.012)))), (f_raise + 15, tuple(home))])
    burst = fx.pain_burst("Burst", tuple(hand.world(RING_Z + 0.09, dy=-0.02, dx=-0.17)), radius=0.07, f0=f_person,
                          beats=(f_person + 10,))
    burst.data.materials[0] = xray.glow("Burst.red", (1.0, 0.02, 0.01), strength=1.4, alpha=1.0)
    show([burst], f_person - 1, s[3][0])

    ring.rotation_mode = "QUATERNION"
    hand.ring_pose(ring, 1, RING_Z)
    for k, (df, dz) in enumerate(((0, 0), (4, 0.022), (8, -0.004), (12, 0.016), (17, 0.0))):
        hand.ring_pose(ring, f_person - 6 + df, RING_Z + dz)

    # shot 3: the doormat drops in front of the ring
    mat_parts = doormat(ring_c + Vector((0.0, -0.095, -0.13)))
    show(mat_parts, f_lives - 4, s[4][0])
    for o in mat_parts:
        p = Vector(o.location)
        anim.keys(o, "location", [(f_lives - 4, tuple(p + Vector((0, 0, 0.3)))), (f_lives + 3, tuple(p)),
                                  (f_lives + 6, tuple(p + Vector((0, 0, 0.018)))), (f_lives + 9, tuple(p))])

    # shot 4: up arrow, ice bag against the finger, steam of cold
    green = xray.glow("UpArrow.mat", (0.01, 0.45, 0.08), strength=1.2, alpha=1.0)
    ar = straight_arrow("UpArrow", ring_c + Vector((0.17, -0.12, -0.16)), ring_c + Vector((0.17, -0.12, 0.17)), green, thick=0.016)
    pop_in(ar, f_raise, s[5][0])
    ib, ib_parts = ice_bag(ring_c + Vector((-0.17, -0.07, 0.04)))
    show(ib_parts, f_ice - 10, s[5][0])
    anim.keys(ib, "location", [(f_ice - 10, tuple(ib.location + Vector((-0.22, -0.05, 0)))),
                               (f_ice + 2, tuple(ib.location + Vector((0.012, 0, 0)))), (f_ice + 7, tuple(ib.location))])
    l1 = label("Step1", "1. UP", ring_c + Vector((0.04, -0.1, 0.47)))
    l2 = label("Step2", "2. ICE", ring_c + Vector((0.04, -0.1, 0.37)))
    pop_in([l1], f_raise, s[5][0])
    pop_in([l2], f_ice, s[5][0])

    # shot 5: soap, twist (the ring turns and climbs a little), yank = crossed out
    bubbles(ring_c, f_soap - 6, s[6][0])
    yellow = xray.glow("TwistArrow.mat", AMBER, strength=1.3, alpha=1.0)
    arcs = arrow_arc("TwistA", ring_c + Vector((0, 0, 0.005)), 0.1, 190, 335, yellow) + \
        arrow_arc("TwistB", ring_c + Vector((0, 0, 0.005)), 0.1, 20, 150, yellow)
    pop_in(arcs, f_twist - 2, s[6][0])
    l3 = label("Step3", "3. SOAP", ring_c + Vector((0.04, -0.1, 0.47)))
    l4 = label("Step4", "4. TWIST", ring_c + Vector((0.04, -0.1, 0.37)))
    pop_in([l3], f_soap, s[6][0])
    pop_in([l4], f_twist, s[6][0])
    f = f_twist
    hand.ring_pose(ring, f - 2, RING_Z)
    spin, z = 0.0, RING_Z
    while f < s[5][1] - 8:
        spin += 70
        z = min(RING_Z + 0.05, z + 0.008)
        f += 6
        hand.ring_pose(ring, f, z, spin)
    hand.ring_pose(ring, s[6][0], RING_Z)

    # shot 6: floss coil from above the knuckle down to the ring, end under, unwind: the ring walks up
    white = principled("Floss", (0.02, 0.75, 0.55), rough=0.35, emit=0.5)
    coil = tube("FlossCoil", floss_points(hand, 0.855, RING_Z + 0.02), 0.0042, white)
    cx, cy, rx, ry = hand.at(RING_Z)
    tail = tube("FlossTail", [hand.world(RING_Z + 0.02, dy=-ry - 0.008), hand.world(RING_Z, dy=-ry - 0.006),
                              hand.world(RING_Z - 0.035, dy=-ry - 0.016), hand.world(RING_Z - 0.12, dy=-ry - 0.04, dx=0.06),
                              hand.world(RING_Z - 0.2, dy=-ry - 0.05, dx=0.14)], 0.0042, white)
    show([coil], f_wrap - 2, s[7][0])
    show([tail], f_under, s[7][0])
    cu = coil.data
    for f, v in ((f_wrap - 2, 0.0), (f_under - 4, 1.0), (f_unwind - 2, 1.0), (s[6][1] - 4, 0.0)):
        cu.bevel_factor_end = v
        cu.keyframe_insert("bevel_factor_end", frame=f)
    tu = tail.data
    for f, v in ((f_under, 0.0), (f_under + 10, 1.0)):
        tu.bevel_factor_end = v
        tu.keyframe_insert("bevel_factor_end", frame=f)
    hand.ring_pose(ring, f_unwind - 2, RING_Z)
    span = s[6][1] - 4 - (f_unwind - 2)
    for i in range(1, 9):
        u = i / 8
        hand.ring_pose(ring, f_unwind - 2 + round(span * u), RING_Z + 0.15 * u, spin=200 * u)
    anim.keys(tail, "location", [(f_unwind - 2, (0, 0, 0)), (s[6][1] - 4, (0.07, -0.02, -0.05))])
    l5 = label("Step5", "5. FLOSS", ring_c + Vector((0.04, -0.1, 0.42)))
    pop_in([l5], f_wrap, s[7][0])

    # shot 7: blue-white tip, warning, cutter saws the band open
    hand.ring_pose(ring, s[7][0] + 1, RING_Z + 0.15, spin=200)
    hand.ring_pose(ring, s[7][0] + 16, RING_Z)
    warn = label("Warn", "GET HELP NOW", ring_c + Vector((0.04, -0.1, 0.43)), size=0.072, color=DEEP_RED)
    pop_in([warn], f_help - 2)
    jaw = ring_c + Vector((rx * 1.13 - 0.02, -0.03, 0.0))
    cutter, wheel, cparts = ring_cutter(jaw)
    show(cparts, f_cut - 8, f_snap + 12)
    anim.keys(cutter, "location", [(f_cut - 8, tuple(Vector(cutter.location) + Vector((0.45, -0.1, 0)))),
                                   (f_cut + 4, tuple(cutter.location)), (f_snap + 2, tuple(cutter.location)),
                                   (f_snap + 12, tuple(Vector(cutter.location) + Vector((0.45, -0.1, 0))))])
    for i in range(0, max(2, f_snap - f_cut), 3):
        key(wheel, "rotation_euler", f_cut + i, Euler((0, i * 0.7, 0)))
    anim.set_interpolation(wheel, "LINEAR")
    opened = arc_band("CutRing", hand, RING_Z, 55, gold())
    show([ring], s[2][0] - 2, f_snap)
    show([opened], f_snap)
    spark = fx.pain_burst("Spark", tuple(jaw + Vector((0, -0.04, 0.02))), radius=0.05, color=(1.0, 0.8, 0.2), f0=f_snap)
    show([spark], f_snap - 1, f_snap + 10)
    anim.keys(opened, "location", [(f_snap, (0, 0, 0)), (f_snap + 8, (0.05, -0.05, -0.02))])
    l6 = label("TheRing", "the RING", ring_c + Vector((0.06, -0.12, -0.2)), color=DEEP_RED)
    pop_in([l6], f_snap + 3)

    # ------------------------------------------------ camera targets
    w.anchor("hook", tuple(MAN_AT + Vector((0.01, -0.27, 1.31))), 0.16)
    w.anchor("finger", tuple(ring_c + Vector((0.015, 0, 0.03))), 0.18)
    w.anchor("finger_text", tuple(ring_c + Vector((0.03, 0, 0.12))), 0.22)
    w.anchor("tip", tuple(ring_c + Vector((0.04, 0, 0.1))), 0.22)
    w.anchor("ending", tuple(TABLE + Vector((0.0, 0.0, 1.08))), 0.58)

    sc.view_settings.exposure = -0.05
    try:
        sc.view_settings.look = "None"
    except TypeError:
        pass


SHOTS = {}
