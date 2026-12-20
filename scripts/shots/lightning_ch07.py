"""lightning ch07 'The Trap Inside His Chest': the heart restarts by itself, the breathing does not."""
import math
import random

import bpy
from mathutils import Vector as V

from lib import anim
from shots import lightning_set as L
from shots import lightning_ch05 as c5
from shots import lightning_ch06 as c6


def vessel(c, f0, f1, keys_color, slow, name="Ves"):
    """A glass vessel along X with red cells flowing to the right; one keyed colour for all the blood."""
    glass = L.xray.xray_skin(name + "Glass", tint=(0.75, 0.18, 0.22), edge_glow=1.1, opacity=0.35, blend=0.35)
    tube = L.cyl(name + "Tube", 0.42, 4.4, c + V((0, 0, 1.0)), (1, 0, 0), glass, verts=64)
    L.smooth(tube)
    tube.visible_shadow = False
    blood = L.principled(name + "Blood", keys_color[0][1], rough=0.35)
    b = blood.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.2
    for nm in ("Base Color", "Emission Color"):
        for f, col in keys_color:
            b.inputs[nm].default_value = (*col, 1)
            b.inputs[nm].keyframe_insert("default_value", frame=f)
    b.inputs["Emission Strength"].default_value = 0.25
    rnd = random.Random(6)
    proto = L.ball(name + "Cell", 0.085, (0, 0, 0), blood, seg=24)
    for v in proto.data.vertices:                                # biconcave disc
        r = math.hypot(v.co.x, v.co.y) / 0.085
        v.co.z *= 0.30 + 0.35 * min(1, r * r)
    L.smooth(proto)
    from shots import mosquito_magnet as mm
    fr = list(range(f0, f1 + 1, 2))
    cells = []
    for k in range(95):
        o = bpy.data.objects.new(f"{name}C{k}", proto.data)
        bpy.context.scene.collection.objects.link(o)
        r, a = 0.33 * math.sqrt(rnd.random()), rnd.uniform(0, 6.28)
        x0, sp = rnd.uniform(0, 4.4), rnd.uniform(0.8, 1.15) * (1.1 - r)
        x, vals = x0, []
        for f in fr:
            x += 2 * 0.030 * sp * slow(f)
            vals.append(tuple(c + V((x % 4.4 - 2.2, r * math.cos(a), 1.0 + r * math.sin(a)))))
        mm.write_keys(o, "location", fr, vals)
        o.cycles.use_motion_blur = False
        r0 = [rnd.uniform(0, 6.28) for _ in range(3)]
        anim.keys(o, "rotation_euler", [(f0, r0), (f1, [v + rnd.uniform(-4, 4) for v in r0])])
        cells.append(o)
    L.windows([proto], [(99998, 99999)])
    return tube, cells


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    L.park([(1, 1.0), (T, 1.0)])
    L.rain(T)
    L.storm_deck()
    leo, maya = L.cast(w)
    c6.lying_leo(leo, 1, head=(0, 0, 14))
    chest = leo.bone_w("spine_03", 1) + V((0, 0, 0.14))
    k0 = c6.beside(chest)
    f2, f3, f4, f5, f6, f7, f8 = (s[i][0] for i in range(2, 9))
    maya.kneel(1, k0, 0.0, lean=30, head=(0, 0, 6))
    # ---- 2: the daydream: he sits up and asks about the salad; the picture pops
    f_mov, f_sit, f_pop = W("movie", 2), W("sit", 2), s[2][1] - 9
    bowl = L.salad_bowl((0, 0, -5), size=0.34)
    for f, z in ((1, -5.0), (f_mov - 5, -5.0)):
        bowl.location = (0, 0, z)
        bowl.keyframe_insert("location", frame=f)
    leo.freeze(f_mov - 5)
    seat = chest + V((-0.25, 0.0, -chest.z))
    maya.freeze(f_mov - 5)
    maya.kneel(f_mov - 4, seat + V((0.75, 0.42, 0)), math.radians(-40), lean=8, head=(0, 0, -20))
    leo.sit(f_mov - 4, seat, math.radians(12), spine=(16, 0, 0), head=(14, 0, 0))
    lap = leo.bone_w("spine_02", f_mov - 4) + V((0.03, -0.36, -0.02))

    def offer(f, up):
        at = lap + V((0.02 * up, -0.05 * up, 0.10 * up))
        bowl.location = at
        bowl.keyframe_insert("location", frame=f)
        for side, sx in (("l", 1), ("r", -1)):
            leo.reach(f, side, at + V((sx * 0.18, 0.14, 0.0)), pole=(sx * 0.5, 1, -0.7))
            leo.curl(f, side, 20)
    offer(f_mov - 4, 0)
    leo.P.pose(f_sit, head=(-4, 0, 18))
    offer(f_sit, 0.2)
    f_ask = W("ask", 2)
    leo.P.pose(f_ask, head=(-6, 0, 24))
    offer(f_ask, 1.0)
    offer(f_pop - 1, 1.0)
    bub = L.xray.xray_skin("Bubble", tint=(0.80, 0.9, 1.0), edge_glow=1.2, opacity=0.04, blend=0.14)
    dream = L.ball("Dream", 1.0, seat + V((0.2, 0.1, 0.7)), bub, seg=64)
    dream.scale = (1.22,) * 3
    dream.visible_shadow = False
    L.windows([dream], [(f_mov - 4, f_pop)])
    for k in range(26):                                           # droplets where the bubble was
        a, b_ = 2 * math.pi * k / 26, random.Random(k).uniform(-0.5, 1.2)
        d = V((math.cos(a) * math.cos(b_), -abs(math.sin(a)) * math.cos(b_), math.sin(b_)))
        o = L.ball(f"Drop{k}", 0.014, (0, 0, 0), bub, seg=10)
        p = dream.location + d * 1.22
        anim.keys(o, "location", [(f_pop, p), (f_pop + 9, p + d * 0.35 - V((0, 0, 0.08)))])
        L.windows([o], [(f_pop, f_pop + 9)])
    leo.freeze(f_pop - 1)
    c6.lying_leo(leo, f_pop, head=(0, 0, 14))
    bowl.location = (0, 0, -5)
    bowl.keyframe_insert("location", frame=f_pop)
    for f in (f_mov - 5, f_pop - 1):
        anim.set_interpolation(bowl, "CONSTANT", "location", f0=f, f1=f)
    maya.freeze(f_pop - 1)
    maya.kneel(f_pop, k0, 0.0, lean=30, head=(0, 0, 6))
    # ---- 5, 6: Maya does not know
    f_see, f_stop = W("see", 6), W("stop", 6)
    c6.phone_prop(V((chest.x + 0.30, chest.y - 0.36, 0.10)), 1, yaw=0.3 + math.pi)
    c6.compressions(maya, leo, f4, s[6][1] - 2, k0, chest)
    # ---- 7: head tilt, two breaths, back to pushing
    f_tilt, f_br, f_back = W("tilts", 7), W("breathes", 7), W("pushing", 7)
    hd = leo.head_w(1)
    khead = V((hd.x - 0.06, hd.y + 0.36, 0))
    maya.freeze(f7)
    maya.kneel(f7 + 14, khead, 0.0, lean=56, head=(6, 0, 0))
    maya.reach(f7 + 14, "l", hd + V((0.14, 0.10, 0.12)), pole=(0.7, 0.4, 0.2))
    maya.reach(f7 + 14, "r", hd + V((-0.16, 0.12, 0.10)), pole=(-0.7, 0.4, 0.2))
    leo.freeze(f_tilt)
    leo.P.pose(f_tilt + 12, head=(-16, 0, 4))
    for f, ln, h in ((f_tilt + 4, 58, 8), (f_br - 2, 76, 16), (f_br + 14, 76, 16), (f_br + 26, 60, 4), (f_br + 38, 76, 16), (f_back - 12, 60, 2)):
        maya.kneel(f, khead, 0.0, lean=ln, head=(h, 0, 0))
        maya.reach(f, "l", hd + V((0.14, 0.10, 0.12)), pole=(0.7, 0.4, 0.2))
        maya.reach(f, "r", hd + V((-0.16, 0.12, 0.10)), pole=(-0.7, 0.4, 0.2))
    c6.compressions(maya, leo, f_back + 2, s[8][0] - 2, k0, chest)
    # ---- 8: hands in the air, his ribs rise on their own
    f_four, f_mov8 = W("four", 8), W("moves", 8)
    maya.kneel(f8 + 6, k0, 0.0, lean=48, head=(-10, 0, 0))
    for k, f in enumerate(range(f8 + 6, T + 1, 6)):
        for side, dx in (("l", 0.17), ("r", -0.17)):
            maya.reach(f, side, chest + V((dx, -0.04, 0.48 + 0.008 * (-1) ** k)), pole=(0.25 if side == "l" else -0.25, 0.3, -1))
            maya.curl(f, side, 12)
    maya.P.pose(T, head=(-18, 0, 0))
    for f, v in ((f8, 0), (f_mov8 - 10, 0), (f_mov8 + 10, 1), (f_mov8 + 30, 0.1), (f_mov8 + 52, 1), (T + 20, 0.2)):
        leo.P.pose(f, spine_02=(-7 * v, 0, 0), spine_03=(-5 * v, 0, 0), head=(-4 + 10 * v, 0, 10))

    # ================= stages
    key = w.script["roster"]["male"]
    c = L.stage(0, r=9.0, key=420)
    g = L.Figure(key, c, 1.82)
    g.stand(1, c, 0.0)
    org = g.organs(1)
    nv, em, _ = g.nerves(1, strength=0.55)
    heart, hm = org["heart"]
    lungs, lm = org["lungs"]
    brain, bm = org["brain"]
    f_sp, f_one, f_an = W("spark", 1), W("starts", 1), W("beat", 2)
    beats = [f_one + 6, f_an]
    f = W("another", 2)
    while f < f4 - 6:
        beats.append(f)
        f += 21
    L.beat(heart, beats, amp=0.13)
    ks = [(1, 0.0)]
    for b in beats:
        ks += [(b - 1, 0.0), (b + 3, 0.8), (b + 12, 0.05)]
    L.tint_emit(hm, (1.0, 0.16, 0.08), ks)
    hp = heart.matrix_world.translation.copy()
    sm = L.glow_mat("Pacer", (1.0, 0.85, 0.25), 16)
    for k, ff in enumerate((f_sp, f_sp + 16, f_one)):
        o = L.ball(f"Pace{k}", 0.017, hp + V((-0.022, -0.055, 0.045)), sm, seg=16)
        anim.keys(o, "scale", [(ff, (0.3,) * 3), (ff + 3, (1.7,) * 3), (ff + 9, (0.2,) * 3)])
        L.windows([o], [(ff, ff + 9)])
    # 3: the brainstem is dark; the lungs hang still
    hb = brain.matrix_world.translation.copy()
    stem_at = hb + V((0, 0.005, -0.085))
    dark = L.principled("StemOff", (0.05, 0.05, 0.09), rough=0.5)
    on = L.glow_mat("StemRing", (1.0, 0.08, 0.06), 1.6)
    sp = [stem_at + V((0, 0.012 - 0.02 * u, 0.065 - 0.16 * u)) for u in [k / 20 for k in range(21)]]
    stem = L.poly("Stem", sp, 0.0145, dark, taper=False)
    for k, q in enumerate(stem.data.splines[0].points):           # pons bulge, then the thin cord
        u = k / 20
        q.radius = 0.75 + 0.75 * math.exp(-((u - 0.28) / 0.16) ** 2) - 0.25 * u
    f_stem = W("base", 3)
    ring = L.sr.tube("StemRingO", [stem_at + V((0.055 * math.cos(a), -0.03, 0.055 * math.sin(a))) for a in [k * math.pi / 24 for k in range(49)]], 0.0035, on)
    L.pop_in([ring], f_stem, f5)
    lab = L.label("StemOffL", "OFF", stem_at + V((0.16, -0.04, -0.012)), 0.042, plate=(0.55, 0.0, 0.0), ink=(1, 1, 1))
    L.pop_in(lab, W("knocked", 3), f5)
    # orders that never leave
    path = [stem_at, *g.chain(("neck", "spine_03"), 1)]
    stay = L.glow_mat("Order", (1.0, 0.2, 0.1), 4)
    L.travel_balls("Order", [stem_at, stem_at + V((0, -0.01, -0.06))], f_stem + 8, f4, 4, 0.006, stay, every=20, dur=14)
    # 4: the blood fades
    c4 = L.stage(1, r=9.0, key=420)
    slow = lambda f: (1.0 if f < f4 else max(0.16, 1 - 0.9 * (f - f4) / max(1, f5 - f4))) * (1.0 + 0.8 * max(0.0, math.sin(f * 0.26)) ** 3)  # noqa: E731
    red, blue = (0.62, 0.012, 0.015), (0.07, 0.09, 0.34)
    vessel(c4, f4 - 4, f5 + 2, [(f4, red), (f4 + 30, red), (f5 - 6, blue)], slow)
    # 7: air fills the lungs, the blood turns red again
    c7 = L.stage(2, r=9.0, key=420)
    big, bl = L.organ("lungs", c7 + V((0, 0, 1.15)), 2.0, name="BigLungs")
    fb = f_br + 8
    anim.keys(big, "scale", [(f7, (0.93, 0.93, 0.93)), (fb, (0.93,) * 3), (fb + 14, (1.06, 1.06, 1.04)), (fb + 24, (0.94,) * 3), (fb + 38, (1.06, 1.06, 1.04)), (fb + 52, (0.95,) * 3)])
    L.tint_emit(bl, (0.10, 0.45, 1.0), [(f7, 0.0), (fb, 0.0), (fb + 14, 0.35), (fb + 24, 0.08), (fb + 38, 0.4), (fb + 52, 0.15)])
    air = L.glow_mat("Air", (0.45, 0.8, 1.0), 1.6, 0.85)
    rnd = random.Random(2)
    for k in range(42):
        a = fb - 4 + (k % 21) + (24 if k >= 21 else 0)
        o = L.ball(f"AirB{k}", rnd.uniform(0.014, 0.028), (0, 0, 0), air, seg=12)
        sx = 1 if k % 2 else -1
        p = c7 + V((0, -0.12, 1.15))
        anim.keys(o, "location", [(a, p + V((rnd.uniform(-0.05, 0.05), 0, 1.25))), (a + 8, p + V((0, 0, 0.45))),
                                  (a + 18, p + V((sx * rnd.uniform(0.2, 0.5), -0.28, rnd.uniform(-0.6, 0.15))))])
        L.windows([o], [(a, a + 19)])
        o.visible_shadow = False
    L.faces(leo, T, closed=[(1, f_mov - 4), (f_pop, T + 9)], seed=3)
    L.faces(maya, T, wide=[(f4, f7), (f8, T)], seed=5)
    L.light("FaceM", k0 + V((0.6, -2.4, 1.7)), 40, 1.0, (0.85, 0.9, 1.0), aim=k0 + V((0, 0, 0.8)))
    L.light("Dream", seat + V((-1.0, -2.4, 2.0)), 0, 1.2, (1.0, 0.9, 0.75), aim=seat + V((0, 0, 0.8)), keys=[(1, 0), (f_mov - 5, 0), (f_mov - 4, 110), (f_pop - 1, 110), (f_pop, 0)])

    w.anchor("chest_x", tuple(c + V((0, 0, 1.32))), 0.34)
    w.anchor("heart", tuple(hp), 0.13)
    w.anchor("fig_top", tuple(c + V((0, 0, 1.42))), 0.5)
    w.anchor("stem", tuple(stem_at + V((0.04, 0, 0.02))), 0.16)
    w.anchor("lungs_x", tuple(c + V((0, 0, 1.28))), 0.3)
    w.anchor("vessel", tuple(c4 + V((0, 0, 1.0))), 0.62)
    w.anchor("big_lungs", tuple(c7 + V((0, 0, 1.05))), 0.85)
    w.anchor("dream", tuple(seat + V((0.2, 0, 0.72))), 1.15)
    w.anchor("dream_bowl", tuple(lap + V((0.02, 0, 0.2))), 0.5)
    w.anchor("leo_face", tuple(hd + V((0.02, 0, 0.04))), 0.22)
    w.anchor("cpr", tuple(chest + V((0, 0.1, 0.42))), 0.72)
    w.anchor("maya_face", tuple(k0 + V((0, -0.36, 0.95))), 0.3)
    w.anchor("phone", tuple(V((chest.x + 0.30, chest.y - 0.36, 0.15))), 0.25)
    w.anchor("breath", tuple(hd + V((-0.08, 0.1, 0.34))), 0.55)
    w.anchor("ribs", tuple(chest + V((0, 0.05, 0.34))), 0.62)
