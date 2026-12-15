"""'Your Soda Tab Has Two Jobs' (soda_tab): single set, one camera path (lib/world.py).

Two places in one scene: the backyard picnic table (stuck_ring's man, woman and table, plus the kid) with a real-size
can, and a light-blue macro stage far away with a big can cut in half, so the lid, rivet, tab and flap are seen in
section. Each shot keeps only its own place in the render (hide_sets).
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Vector

from lib import anim, character, common, fx, limb, stage, xray
from shots import papercut as pc
from shots import saw_stop as st
from shots import sneeze
from shots import stuck_ring as sr
from shots import tornado as tn

principled, box, ball, cyl, empty = st.principled, st.box, st.ball, st.cyl, st.empty
key, show = tn.key, tn.show

MAN_AT = Vector((-0.35, 0.0, 0.0))
WOMAN_AT = Vector((0.42, 0.34, 0.0))
KID_AT = Vector((0.62, -0.42, 0.0))
TABLE, TABLE_Z = sr.TABLE, sr.TABLE_Z
CAN_R, CAN_H = 0.033, 0.122                       # the real can on the table
CAN_AT = TABLE + Vector((-0.3, 0.2, TABLE_Z))
MACRO = Vector((40.0, -40.0, 5.0))                # the cut-open can stands here, 15 times real size
R, H = 0.5, 1.5
NAVY, DEEP_RED = (0.004, 0.012, 0.07), (0.55, 0.004, 0.002)


def silver(name="Alu", rough=0.28):
    return principled(name, (0.78, 0.8, 0.83), metal=1.0, rough=rough)


def mesh_obj(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def half_wall(name, centre, r, z0, z1, mat, a0=0.0, a1=180.0, n=40):
    """Curved wall from z0 to z1 over the back half (the front is cut away)."""
    v, f = [], []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        for z in (z0, z1):
            v.append(centre + Vector((r * math.cos(a), r * math.sin(a), z)))
    for i in range(n):
        f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    return mesh_obj(name, v, f, mat, smooth=True)


def half_solid(name, centre, r, z0, z1, mat, n=40):
    """Closed half cylinder (the drink): flat cut face at y=0."""
    ring = [(r * math.cos(math.pi * i / n), r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    v = [centre + Vector((x, y, z0)) for x, y in ring] + [centre + Vector((x, y, z1)) for x, y in ring]
    m = n + 1
    f = [(i, i + 1, m + i + 1, m + i) for i in range(n)] + [(m - 1, 0, m, 2 * m - 1)]
    f += [tuple(range(m - 1, -1, -1)), tuple(range(m, 2 * m))]
    return mesh_obj(name, v, f, mat)


def make_tab(name, at, scale, mat):
    """The pull tab with its rivet at the origin of the returned empty: finger end towards -X, nose towards +X.
    Built in big-can units, then scaled. Turning +Y lifts the finger end and pushes the nose down."""
    root = empty(name, tuple(at))
    root.rotation_mode = "XYZ"
    pts = []
    for i in range(33):                                   # the finger loop
        a = math.pi / 2 + math.pi * i / 32
        pts.append(Vector((-0.24 + 0.13 * math.cos(a), 0.085 * math.sin(a), 0)))
    loop = [Vector((-0.04, 0.085, 0))] + pts + [Vector((-0.04, -0.085, 0)), Vector((-0.04, 0.085, 0))]
    parts = [sr.tube(f"{name}.loop", loop, 0.022, mat)]
    plate = box(f"{name}.plate", (-0.06, -0.075, -0.014), (0.15, 0.075, 0.014), mat, bevel=0.012)
    nose = box(f"{name}.nose", (0.14, -0.045, -0.02), (0.2, 0.045, 0.012), mat, bevel=0.012)
    rivet = cyl(f"{name}.rivet", 0.034, 0.05, Vector((0, 0, 0.01)), (0, 0, 1), silver(f"{name}.rv", 0.15))
    for o in parts + [plate, nose, rivet]:
        o.parent = root                                   # local = built coordinates
        o.matrix_parent_inverse.identity()
    root.scale = (scale,) * 3
    return root, parts + [plate, nose, rivet]


def thumb_hand(name, at, size, direction, fingers):
    """papercut's textured left hand placed by its thumb tip: the tip at `at`, the thumb pointing along
    `direction`, the other fingers leaning towards `fingers`. Returns the empty at the tip (move that)."""
    pivot, mesh, _, _ = pc.real_hand(name)
    mesh.parent = None
    bpy.data.objects.remove(pivot)
    co = [v.co for v in mesh.data.vertices]
    tip = max((p for p in co if p.z < 0.8), key=lambda p: p.x).copy()
    base = Vector((0.08, 0.0, 0.42))

    def basis(a, b):
        e1 = a.normalized()
        e2 = (b - e1 * b.dot(e1)).normalized()
        return Matrix((e1, e2, e1.cross(e2))).transposed()

    rot = basis(Vector(direction), Vector(fingers)) @ basis(tip - base, Vector((0, 0, 1))).inverted()
    root = empty(f"{name}.root", tuple(at))
    mesh.parent = root
    mesh.matrix_parent_inverse.identity()
    mesh.matrix_basis = rot.to_4x4() @ Matrix.Scale(size, 4) @ Matrix.Translation(-tip)
    print(f"[soda_tab] {name}: thumb tip {tuple(round(v, 3) for v in tip)}", flush=True)
    return root, mesh


def can_real(red, alu):
    """The can on the table, real size."""
    c = CAN_AT
    body = cyl("Can.body", CAN_R, CAN_H - 0.012, c + Vector((0, 0, CAN_H / 2 - 0.002)), (0, 0, 1), red)
    band = cyl("Can.band", CAN_R * 1.004, 0.03, c + Vector((0, 0, CAN_H * 0.42)), (0, 0, 1),
               principled("CanBand", (0.9, 0.86, 0.7), rough=0.35))
    lid = cyl("Can.lid", CAN_R * 0.9, 0.006, c + Vector((0, 0, CAN_H - 0.006)), (0, 0, 1), silver("LidSmall", 0.35))
    rim = sr.torus("Can.rim", CAN_R * 0.92, 0.0024, alu, loc=tuple(c + Vector((0, 0, CAN_H - 0.002))))
    bev = body.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments, bev.limit_method = 0.004, 3, "ANGLE"
    return [body, band, lid, rim]


def heart(name, at, size, mat):
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append(Vector((x, 0, z)) * (size / 32))
    o = mesh_obj(name, pts, [tuple(range(48))], mat)
    sol = o.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = size * 0.2
    o.location = tuple(at)
    return o


def peg(name, at, color, parent):
    """A tiny rider: body and head."""
    m = principled(f"{name}.m", color, rough=0.5)
    skin = principled(f"{name}.skin", (0.72, 0.42, 0.3), rough=0.55)
    body = cyl(f"{name}.body", 0.032, 0.085, at + Vector((0, 0, 0.05)), (0, 0, 1), m)
    head = ball(f"{name}.head", 0.03, at + Vector((0, 0, 0.122)), skin)
    arms = [sr.tube(f"{name}.arm{s}", [at + Vector((0, 0, 0.075)), at + Vector((s * 0.06, -0.01, 0.13))], 0.008, skin)
            for s in (-1, 1)]
    out = [body, head] + arms
    for o in out:
        st.keep(o, parent)
    return out


def hide_sets(sets, total):
    """sets = [(objects, [(f0, f1), ...])]: objects with no visibility keys of their own render only there."""
    for objs, spans in sets:
        keys, f = [], 1
        if spans[0][0] > 1:
            keys.append((1, True))
        for a, b in spans:
            keys.append((max(1, a), False))
            if b < total:
                keys.append((b + 1, True))
        for o in objs:
            if o.type in ("EMPTY", "LIGHT", "CAMERA", "ARMATURE"):
                continue
            data = o.animation_data
            if data and data.action and any("hide" in fc.data_path for layer in data.action.layers
                                            for strip in layer.strips for bag in strip.channelbags
                                            for fc in bag.fcurves):
                continue
            sneeze.hide_keys([o], keys)


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot: w.word(word, shot=shot)          # noqa: E731
    face, face_of = st.face, st.face_of

    # light: the noon HDRI, but brighter only where the camera sees it directly (its trees went black)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.15)
    nt = sc.world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY_ADD"
    nt.links.new(lp.outputs["Is Camera Ray"], mul.inputs[0])
    mul.inputs[1].default_value, mul.inputs[2].default_value = 2.6, 1.15
    nt.links.new(mul.outputs[0], bg.inputs["Strength"])
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.2, (1.0, 0.93, 0.82), math.radians(4)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(46), 0, math.radians(-26))
    common.add_area_light((0.3, -2.6, 2.2), (0.0, 0.0, 1.3), power=35, size=1.5, color=(1.0, 0.94, 0.86), name="FaceFill")

    # ------------------------------------------------ backyard
    before = set(bpy.data.objects)
    tn.build_ground()
    ramp = next(n for n in bpy.data.materials["Lawn"].node_tree.nodes if n.type == "VALTORGB")
    ramp.color_ramp.elements[0].color = (0.07, 0.14, 0.03, 1)
    ramp.color_ramp.elements[1].color = (0.19, 0.29, 0.08, 1)
    tn.build_street()
    tn.fence()
    sr.patio_table()
    red = principled("CanRed", (0.62, 0.03, 0.02), metal=0.55, rough=0.3)
    can_real(red, silver())
    tab_small, _ = make_tab("TabSmall", CAN_AT + Vector((0.0005, 0, CAN_H + 0.0012)), CAN_R / R, silver("TabS"))
    body_m, man = sr.build_man()
    woman = tn.build_woman()
    kbody, kid = tn.build_kid()
    for b in (man, woman, kid):
        b.relaxed(1)
    man.move(1, MAN_AT, (0, 0, 0))
    woman.move(1, WOMAN_AT, (0, 0, -14))
    kid.move(1, KID_AT, (0, 0, -42))
    yard = [o for o in bpy.data.objects if o not in before]

    # shot 1: a thumb under the tab, lifting it from the first frame
    def tail_small(deg):
        a = math.radians(deg)
        k = CAN_R / R
        return Vector(tab_small.location) + Vector((-0.33 * k * math.cos(a), 0, 0.33 * k * math.sin(a) - 0.003))

    f_tab = W("tab", 1)
    hand_small, hm = thumb_hand("ThumbSmall", tail_small(0), 0.19, (0.85, 0.25, 0.3), (0.05, 0.45, -1.0))
    # already lifting on frame 1: movement in the first frame, not a still can
    for f, deg in ((1, 10), (8, 17), (14, 13), (f_tab, 24), (f_tab + 6, 19), (s[1][1] - 6, 30), (s[1][1] + 8, 30)):
        key(tab_small, "rotation_euler", f, Euler((0, math.radians(deg), 0)))
        key(hand_small, "location", f, tail_small(deg))
    show([hm], None, s[2][0] - 2)
    puff_small = fx.mist("PuffSmall", tuple(CAN_AT + Vector((0.008, 0, CAN_H + 0.004))), n=26, spread=0.007,
                         rise=0.05, size=0.0022, frames=26)
    show(puff_small if isinstance(puff_small, list) else [puff_small], f_tab, s[2][0])

    # shot 2: he stares at his own thumb
    f_no, f_thumb = s[2][0], W("thumb", 2)
    arm = limb.Arm(man.rig, "R")
    arm.pole_offset = Vector((-0.5, 0.1, -0.35))
    up = MAN_AT + Vector((-0.14, -0.26, 1.34))
    low = arm.rest_point(1)
    for f, p in ((1, low), (f_no - 14, low), (f_no + 4, up + Vector((0, -0.01, 0.03))), (f_no + 10, up),
                 (f_thumb + 10, up + Vector((0.01, -0.02, 0.015))), (s[2][1], up), (s[2][1] + 30, low)):
        arm._key_target(f, p)
        arm._key_pole(f)
        arm.last = (f, p)
    thumbs = dict(limb.SHAPES["loose_fist"], thumb=((0, -6, 16), 0, 0))
    limb.hand_shape(man.rig, "R", "relaxed", f_no - 14)
    limb.hand_shape(man.rig, "R", thumbs, f_no + 4)
    limb.hand_shape(man.rig, "R", thumbs, s[2][1])
    limb.hand_shape(man.rig, "R", "relaxed", s[2][1] + 20)
    arm.wrist_keys([(f_no - 14, (0, 0, 0)), (f_no + 4, (0, 75, 0)), (s[2][1], (0, 75, 0)), (s[2][1] + 20, (0, 0, 0))])
    betrayed = face_of(st.FOCUS, browInnerUp=0.9, mouthFrownLeft=0.6, mouthFrownRight=0.6, eyeWideLeft=0.4,
                       eyeWideRight=0.4)
    man.pose(1, head=(14, 0, -6), spine03=(6, 0, 0))
    man.pose(f_no - 6, head=(14, 0, -6), spine03=(6, 0, 0))
    man.pose(f_no + 8, head=(10, 0, -20), spine03=(0, 0, 0))
    man.pose(f_thumb + 6, head=(10, 0, -20))
    man.pose(f_thumb + 18, head=(2, 0, 2))
    q = sr.label("Question", "?", MAN_AT + Vector((0.2, -0.22, 1.66)), size=0.16, color=(1.0, 0.82, 0.05), strength=2.0)
    sr.pop_in([q], f_thumb, s[3][0])

    # shot 7: it was shaken; the kid backs off, the man takes it in the face
    f_who = W("who", 7)
    f_pop = f_who - 6
    kid.pose(s[7][0] - 10, head=(-8, 0, 0))
    kid.walk(s[7][0] + 2, f_pop + 6, KID_AT, KID_AT + Vector((0.2, 0.12, 0)), step=6)
    character.face_keys(kbody, [(1, face()), (s[7][0] - 4, face_of(st.PEEK, mouthSmileLeft=0.9, mouthSmileRight=0.9)),
                                (total, face_of(st.PEEK, mouthSmileLeft=1.0, mouthSmileRight=1.0, jawOpen=0.3))])
    man.pose(s[7][0] - 12, head=(16, 0, 4), spine03=(20, 0, 0))
    man.pose(f_pop - 1, head=(18, 0, 4), spine03=(22, 0, 0))
    man.pose(f_pop + 7, head=(-22, 0, 0), spine03=(-6, 0, 0))
    man.pose(total, head=(-14, 0, 6), spine03=(0, 0, 0))
    shock = face_of(st.SHOCK)
    character.face_keys(body_m, [(1, face_of(st.FOCUS)), (f_tab, face()), (f_no + 6, betrayed),
                                 (f_thumb + 12, betrayed), (s[7][0] - 8, face()), (f_pop, face()),
                                 (f_pop + 5, shock), (total, face_of(shock, eyeBlinkLeft=0.8, eyeBlinkRight=0.8))])
    woman.pose(1, head=(0, 0, 20))
    woman.pose(f_pop, head=(0, 0, 14))
    woman.pose(f_pop + 9, head=(-10, 0, 30))
    foam = principled("Foam", (0.95, 0.78, 0.55), rough=0.6, emit=0.12)
    drink = sr.glass("Spray", (0.75, 0.3, 0.06), rough=0.02, ior=1.33, emit=0.25)
    rnd = random.Random(11)
    top = CAN_AT + Vector((0, 0, CAN_H))
    face_pt = MAN_AT + Vector((0.02, -0.24, 1.52))
    for i in range(90):
        u0 = rnd.random()
        start = f_pop + int(u0 * u0 * (total - f_pop - 6))
        o = ball(f"Spray.{i}", rnd.uniform(0.008, 0.03), top, foam if i % 2 else drink, seg=14)
        end = face_pt + Vector((rnd.uniform(-0.2, 0.22), rnd.uniform(-0.14, 0.08), rnd.uniform(-0.22, 0.28)))
        dur = rnd.randint(6, 11)
        show([o], start, min(total + 1, start + dur + 4))
        for k in range(5):
            u = k / 4
            p = top.lerp(end, u) + Vector((0, 0, 0.12 * math.sin(math.pi * u)))
            key(o, "location", start + round(dur * u), p)
        key(o, "location", start + dur + 4, end + Vector((0, 0, -0.14)))

    # ------------------------------------------------ macro stage: the can cut in half
    before = set(bpy.data.objects)
    stage.cyclorama(width=30, depth=12, height=24, color=(0.16, 0.45, 0.95), name="MacroBack")
    bpy.data.objects["MacroBack"].location = MACRO + Vector((0, 3.2, -4.0))
    common.add_area_light(tuple(MACRO + Vector((1.6, -2.4, 3.0))), tuple(MACRO + Vector((0, 0, 1.2))), power=60, size=1.4,
                          color=(1.0, 0.95, 0.9), name="MacroKey")
    common.add_area_light(tuple(MACRO + Vector((-2.2, -2.0, 1.2))), tuple(MACRO + Vector((0, 0, 1.0))), power=18, size=2.0,
                          color=(0.8, 0.9, 1.0), name="MacroFill")
    common.add_area_light(tuple(MACRO + Vector((0.6, 1.4, 2.8))), tuple(MACRO + Vector((0, 0, 1.3))), power=35, size=0.9,
                          name="MacroRim")
    alu = silver("AluBig", 0.3)
    inner = principled("Inside", (0.5, 0.53, 0.58), metal=0.9, rough=0.45)
    half_wall("Big.out", MACRO, R, 0.0, H, red)
    half_wall("Big.in", MACRO, R * 0.955, 0.02, H - 0.02, inner)
    for a in (0.0, math.pi):                                  # the cut edges
        p = MACRO + Vector((R * 0.978 * math.cos(a), 0, 0))
        sr.tube(f"Big.edge{int(a)}", [p, p + Vector((0, 0, H + 0.03))], 0.016, alu)
    half_solid("Big.drink", MACRO, R * 0.94, 0.04, H - 0.3, principled("Cola", (0.2, 0.045, 0.008), rough=0.12, emit=0.35))
    half_solid("Big.floor", MACRO, R, -0.04, 0.03, alu)
    lid_m = silver("LidBig", 0.36)
    back = [MACRO + Vector((x, y, H)) for x, y in
            [(R * math.cos(a), R * math.sin(a)) for a in
             [math.asin(0.22 / R) + (math.pi - 2 * math.asin(0.22 / R)) * i / 24 for i in range(25)]]]
    mesh_obj("Big.lidback", back, [tuple(range(len(back)))], lid_m)
    sr.tube("Big.rim", [MACRO + Vector((R * math.cos(math.pi * i / 48), R * math.sin(math.pi * i / 48), H + 0.02))
                        for i in range(49)], 0.024, alu)
    lid = empty("Lid.front", tuple(MACRO + Vector((0, 0, H))))
    slabs = [box("Lid.l", MACRO + Vector((-0.49, 0, H - 0.022)), MACRO + Vector((0.065, 0.22, H + 0.018)), lid_m, bevel=0.006),
             box("Lid.r", MACRO + Vector((0.385, 0, H - 0.022)), MACRO + Vector((0.49, 0.22, H + 0.018)), lid_m, bevel=0.006),
             box("Lid.b", MACRO + Vector((0.065, 0.19, H - 0.022)), MACRO + Vector((0.385, 0.22, H + 0.018)), lid_m)]
    for o in slabs:
        st.keep(o, lid)
    hinge = MACRO + Vector((0.38, 0, H))
    flap = empty("Flap", tuple(hinge))
    flap.rotation_mode = "XYZ"
    flap_m = principled("FlapMat", (0.95, 0.55, 0.06), metal=0.6, rough=0.3, emit=0.12)
    fl = box("Flap.plate", MACRO + Vector((0.07, 0.005, H - 0.022)), MACRO + Vector((0.378, 0.185, H + 0.014)), flap_m,
             bevel=0.006)
    st.keep(fl, flap)
    rivet_at = MACRO + Vector((0.0, 0.085, H + 0.062))
    tab, _ = make_tab("TabBig", rivet_at, 1.0, silver("TabB", 0.2))

    f_gas, f_breath = W("gas", 3), W("breath", 3)
    f_pull, f_rivet, f_seal, f_out = W("pulls", 4), W("rivet", 4), W("seal", 4), W("out", 4)
    f_see, f_up, f_shove, f_in = W("seesaw", 5), W("up", 5), W("shoves", 5), W("in", 5)
    f_fold, f_stay = W("folds", 6), W("stays", 6)

    def tail_big(deg, lift):
        a = math.radians(deg)
        return rivet_at + Vector((-0.33 * math.cos(a), -0.03, lift + 0.33 * math.sin(a) - 0.045))

    hand_big, hb = thumb_hand("ThumbBig", tail_big(0, 0), 2.1, (0.75, 0.2, 0.45), (-0.15, 0.55, -1.0))
    # (frame, tab degrees, rivet lift, flap degrees)
    moves = [(1, 0, 0, 0), (f_pull - 4, 0, 0, 0), (f_rivet + 2, 12, 0.03, 0), (f_seal, 15, 0.035, -5),
             (s[4][1], 15, 0.035, -5), (f_see + 4, 4, 0.02, -5), (f_up + 2, 26, 0.02, -8), (f_up + 14, 8, 0.02, -8),
             (f_shove, 8, 0.02, -8), (f_in, 30, 0.02, -24), (f_in + 8, 27, 0.02, -24), (s[5][1], 27, 0.02, -24),
             (f_fold - 2, 24, 0.02, -26), (f_fold + 8, 14, 0.01, -92), (f_fold + 12, 10, 0.0, -80),
             (f_fold + 16, 3, 0.0, -86), (f_stay, 0, 0.0, -84), (total, 0, 0.0, -84)]
    for f, deg, lift, fdeg in moves:
        key(tab, "rotation_euler", f, Euler((0, math.radians(deg), 0)))
        key(tab, "location", f, rivet_at + Vector((0, 0, lift)))
        key(flap, "rotation_euler", f, Euler((0, math.radians(fdeg), 0)))
        key(hand_big, "location", f, tail_big(deg, lift))
    key(hand_big, "location", f_fold - 2, tail_big(24, 0.02))
    key(hand_big, "location", f_fold + 14, tail_big(0, 0) + Vector((-0.9, -0.2, -0.5)))
    show([hb], s[3][1] + 1, f_fold + 16)

    # shot 3: bubbles crowd under the lid, the lid strains, two arrows push up
    bub = sr.glass("Bubble", (0.95, 0.75, 0.45), rough=0.0, ior=1.1, emit=0.6)
    rnd = random.Random(4)
    for i in range(70):
        x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.012, 0.05)
        z0, z1 = rnd.uniform(0.15, 0.9), rnd.uniform(1.06, 1.18)
        o = ball(f"Fizz.{i}", rnd.uniform(0.012, 0.034), MACRO + Vector((x, y - 0.02, z0)), bub, seg=12)
        t0 = s[3][0] - 8 + rnd.randint(0, 40)
        anim.keys(o, "location", [(t0, tuple(o.location)),
                                  (t0 + rnd.randint(22, 40), tuple(MACRO + Vector((x, y - 0.02, z1))))])
    for f, dz in ((f_gas - 4, 0.0), (f_gas + 2, 0.02), (f_gas + 8, 0.006), (f_breath, 0.028), (f_breath + 6, 0.012),
                  (s[3][1] - 6, 0.03), (s[4][0] + 10, 0.0)):
        key(lid, "location", f, MACRO + Vector((0, 0, H + dz)))
    arrow_m = xray.glow("Press.mat", (1.0, 0.75, 0.02), strength=1.4, alpha=1.0)
    arrows = []
    for i, x in enumerate((-0.24, 0.22)):
        arrows += sr.straight_arrow(f"Press.{i}", MACRO + Vector((x, -0.06, 0.82)), MACRO + Vector((x, -0.06, 1.36)),
                                    arrow_m, thick=0.035)
    sr.pop_in(arrows, f_gas, s[4][0])
    l0 = sr.label("Pressure", "PRESSURE", MACRO + Vector((0, -0.05, H + 0.34)), size=0.19)
    sr.pop_in([l0], f_gas + 4, s[4][0])

    # shot 4: the gas gets out through the slit
    l1 = sr.label("Job1", "JOB 1: VENT", MACRO + Vector((0, -0.05, H + 0.5)), size=0.125)
    sr.pop_in([l1], f_pull, s[5][0])
    puffs = sr.glass("Gas", (0.97, 0.99, 1.0), rough=0.3, ior=1.02, emit=0.75)
    rnd = random.Random(9)
    for i in range(46):
        start = f_seal + rnd.randint(0, 26)
        p0 = MACRO + Vector((0.075, rnd.uniform(-0.02, 0.06), H + 0.01))
        p1 = p0 + Vector((rnd.uniform(-0.04, 0.2), rnd.uniform(-0.08, 0.04), rnd.uniform(0.18, 0.46)))
        o = ball(f"Puff.{i}", rnd.uniform(0.012, 0.04), p0, puffs, seg=12)
        show([o], start, min(s[5][0], start + 16))
        anim.keys(o, "location", [(start, tuple(p0)), (start + 16, tuple(p1))])
        anim.keys(o, "scale", [(start, (0.3, 0.3, 0.3)), (start + 16, (1.5, 1.5, 1.5))])

    # shot 5: the seesaw with two tiny riders
    bpy.context.scene.frame_set(1)
    riders = peg("RiderA", rivet_at + Vector((-0.3, -0.085, 0.016)), (0.01, 0.2, 0.06), tab) + \
        peg("RiderB", rivet_at + Vector((0.13, -0.075, 0.012)), (0.0, 0.3, 0.45), tab)
    show(riders, s[5][0] - 6, s[6][0])
    l2 = sr.label("Job2", "JOB 2: PUSH", MACRO + Vector((0, -0.05, H + 0.5)), size=0.125)
    sr.pop_in([l2], f_see, s[6][0])

    # shot 6: it stays on, hearts
    heart_m = xray.glow("Heart.mat", (1.0, 0.02, 0.09), strength=1.3, alpha=1.0)
    for i, (dx, dz, sz, d) in enumerate(((-0.3, 0.2, 0.13, 0), (-0.06, 0.33, 0.1, 8), (0.2, 0.22, 0.085, 16))):
        h = heart(f"Heart.{i}", rivet_at + Vector((dx, -0.05, dz)), sz, heart_m)
        f0 = f_stay + 8 + d
        sr.pop_in([h], f0, s[7][0])
        anim.keys(h, "location", [(f0, tuple(h.location)), (s[6][1] + 8, tuple(Vector(h.location) + Vector((0, 0, 0.14))))])
    l3 = sr.label("Stays", "IT STAYS", MACRO + Vector((0, -0.05, H + 0.6)), size=0.16)
    sr.pop_in([l3], f_stay, s[7][0])
    macro = [o for o in bpy.data.objects if o not in before]

    # only the place the camera is in gets rendered (margins cover the whips)
    hide_sets([(yard, [(1, s[3][0] + 9), (s[7][0] - 10, total)]),
               (macro, [(s[3][0] - 8, s[7][0] + 8)])], total)

    # ------------------------------------------------ camera targets
    # the hook frame (2026-12-15 analytics: the swipe is decided in the first second): lid, tab and thumb fill
    # the picture from frame 1, seen from above against the plain tabletop
    w.anchor("thumb", tuple(CAN_AT + Vector((-0.006, 0, CAN_H + 0.004))), 0.036)
    w.anchor("betrayed", tuple(MAN_AT + Vector((-0.04, -0.18, 1.47))), 0.23)
    w.anchor("can", tuple(MACRO + Vector((0, 0, H - 0.5))), 0.66)
    w.anchor("lid", tuple(MACRO + Vector((-0.03, 0, H + 0.02))), 0.43)
    w.anchor("erupt", tuple(TABLE + Vector((0.1, 0.2, 1.08))), 0.62)

    sc.view_settings.exposure = -0.05
    try:
        sc.view_settings.look = "None"
    except TypeError:
        pass


SHOTS = {}
