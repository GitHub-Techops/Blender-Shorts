"""lightning ch10 'What He Did Wrong': rewind, four wrong answers, then the car and the thirty minutes."""
import math
import random

import bpy
from mathutils import Vector as V

from lib import anim, outdoor
from shots import lightning_set as L
from shots import lightning_chg as G
from shots import lightning_ch02 as c2
from shots import lightning_ch06 as c6

P0 = V((0.9, -0.3, 0.0))
CAR = V((2.6, 0.5, 0.0))


def shelter(at, f0, f1):
    """Small wooden picnic shelter: four posts, beams, a plank gable roof."""
    wood = outdoor.pbr_material("weathered_planks", 1.2, name="ShelterWood")
    out = []
    for x in (-1.0, 1.0):
        for y in (-0.6, 0.8):
            out.append(L.box(f"Post{x}{y}", (at.x + x - 0.05, at.y + y - 0.05, 0), (at.x + x + 0.05, at.y + y + 0.05, 2.15), wood, bevel=0.008))
    for y in (-0.6, 0.8):
        out.append(L.box(f"Beam{y}", (at.x - 1.15, at.y + y - 0.04, 2.15), (at.x + 1.15, at.y + y + 0.04, 2.28), wood, bevel=0.006))
    rnd = random.Random(1)
    for sgn in (-1, 1):
        for k in range(9):                                       # overlapping planks, ridge along X
            t = k / 8
            o = L.box(f"Plank{sgn}{k}", (-1.35 + rnd.uniform(-0.03, 0.03), -0.085, -0.012), (1.35 + rnd.uniform(-0.03, 0.03), 0.085, 0.012), wood, bevel=0.004)
            o.location = (at.x, at.y + 0.1 + sgn * 1.05 * (1 - t), 2.26 + 0.55 * t)
            o.rotation_euler.x = -sgn * math.radians(27) + rnd.uniform(-0.01, 0.01)
            out.append(o)
    L.windows(out, [(f0, f1)])
    return out


def tent(at, f0, f1):
    """A-frame canvas tent, open toward the camera, with sag, hems, poles and guy ropes."""
    import bmesh
    me = bpy.data.meshes.new("Tent")
    bm = bmesh.new()
    n, m, H, Wd, D = 30, 24, 1.35, 1.0, 2.1
    for sgn in (-1, 1):
        g = []
        for i in range(n + 1):
            u = i / n
            row = []
            for j in range(m + 1):
                v = j / m
                z = H * (1 - u) - 0.05 * math.sin(math.pi * u) * (0.6 + 0.4 * math.sin(v * 9)) - 0.05 * math.sin(math.pi * v) * (1 - u)
                row.append(bm.verts.new((sgn * (Wd * u + 0.10 * u * (u - 1)), (v - 0.25) * D, z)))
            g.append(row)
        for i in range(n):
            for j in range(m):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
    bm.to_mesh(me)
    for q in me.polygons:
        q.use_smooth = True
    o = bpy.data.objects.new("Tent", me)
    L.sc().collection.objects.link(o)
    canvas = L.principled("Canvas", (0.62, 0.22, 0.05), rough=0.85)
    nt = canvas.node_tree
    nz, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    nz.inputs["Scale"].default_value, bp.inputs["Strength"].default_value = 60, 0.25
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    me.materials.append(canvas)
    sd = o.modifiers.new("S", "SOLIDIFY")
    sd.thickness = 0.006
    o.location = at
    out = [o]
    rope, pole = L.principled("Rope", (0.8, 0.75, 0.6), rough=0.9), L.principled("TPole", (0.35, 0.2, 0.1), rough=0.6)
    y0 = -0.25 * D
    for sx in (-1, 1):
        out.append(L.cyl(f"TP{sx}", 0.016, 1.75, at + V((sx * 0.52, y0, 0.69)), (-sx * 1.0, 0, 1.36), pole, verts=16))
        out.append(L.poly(f"TR{sx}", [at + V((0, y0, H)), at + V((sx * 1.5, y0 - 0.5, 0.02))], 0.004, rope, taper=False))
        out.append(L.poly(f"TH{sx}", [at + V((sx * Wd, (j / 12 - 0.25) * D, 0.012)) for j in range(13)], 0.009, rope, taper=False))
    L.windows(out, [(f0, f1)])
    return out


def squat(p, f, at, yaw, head=(0, 0, 0)):
    p.put(f, at, yaw, dz=-(p.hip - 0.34))
    p.P.pose(f, upperleg_l=(-112, 0, 8), upperleg_r=(-112, 0, -8), lowerleg_l=(140, 0, 0), lowerleg_r=(140, 0, 0), foot_l=(-28, 0, 0), foot_r=(-28, 0, 0),
             spine_01=(20, 0, 0), spine_02=(16, 0, 0), head=head, **p.arms_down())
    for sd, sx in (("l", 1), ("r", -1)):
        k = p.bone_w(f"lowerleg_{sd}", f)
        p.reach(f, sd, k + V((-sx * 0.02, -0.07, 0.02)), pole=(sx * 0.9, 0.2, -0.3))


def up(p, f, at, yaw, head=(0, 0, 0)):
    p.stand(f, at, yaw, head=head, foot_l=(0, 0, 0), foot_r=(0, 0, 0))


def leather_belt():
    pts = [V((0.17 * math.cos(a), 0.12 * math.sin(a) + 0.01 * math.sin(3 * a), 0.012 * math.sin(2 * a))) for a in [k * math.pi / 30 for k in range(58)]]
    belt = L.poly("LeatherBelt", pts, 0.0022, L.principled("Leather", (0.10, 0.035, 0.012), rough=0.45), taper=False)
    belt.data.extrude = 0.018
    st = L.principled("Buckle", (0.75, 0.68, 0.45), rough=0.2)
    st.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1
    frame = ((-0.02, -0.024), (0.025, -0.024), (0.025, 0.024), (-0.02, 0.024), (-0.02, -0.024))
    bk = L.sr.tube("BuckleO", [pts[0] + V((0.004, dx, dz)) for dx, dz in frame], 0.003, st)
    L.keep(bk, belt)
    return belt, bk


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    f2, f3, f4, f5, f6, f7 = (s[i][0] for i in range(2, 8))
    f_back, f_half = W("back", 1), W("real", 7)
    f_thirty = W("thirty", 7)
    L.park([(1, 1.0), (f7 - 6, 1.0), (f_thirty + 10, 0.25), (f_half - 1, 0.05), (f_half, 0.1), (T, 0.25)])
    rew = [(f_back, f_back + 22), (f3 - 12, f3), (f4 - 12, f4), (f5 - 12, f5)]
    L.rain(T, speed=lambda f: -0.5 if any(a <= f < b for a, b in rew) else 0.36, spans=[(1, f7 + 16)])
    deck = L.storm_deck()
    for o in deck:
        at0 = o.location.copy()
        for f, dy in ((f7 - 4, 0.0), (f_half - 1, 60.0), (f_half, 75.0)):
            o.location = at0 + V((0, dy, dy * 0.2))
            o.keyframe_insert("location", frame=f)
    L.windows(deck, [(1, f_half)])
    leo, maya = L.cast(w)
    L.hide_keys(maya.objs(), [(1, True), (f6, False)])
    # ---- 1: rewind him from the grass to his feet, bowl in hand, looking at us
    c6.lying_leo(leo, 1, head=(0, 0, 14))
    leo.freeze(f_back)
    bowl = L.salad_bowl(c6.LAND + V((-0.9, -0.5, 0.06)), size=0.34)
    bowl.keyframe_insert("location", frame=1)
    bowl.keyframe_insert("location", frame=f_back)
    up(leo, f_back + 18, P0, 0.0, head=(2, 0, 0))
    for f in (f_back + 18, f2 - 2):
        L.hold_bowl(leo, bowl, f)
    L.windows(L.everything(bowl), [(1, f2), (f6, T + 1)])

    def strike(k, f, to, seed, bright=12000):
        b = L.bolt(f"Hit{k}", V((to[0] + 1.2, to[1] + 1.5, 15.5)), V(to), seed=seed, radius=0.03, branches=10, energy=500)
        L.fire(b, [(f, f + 5), (f + 7, f + 13)])
        L.flash([f], at=(0, -5, 9), energy=bright)
    # ---- 2: crouch
    f_cr, f_not, f_sh = W("crouch", 2), W("doesn't", 2), W("shorter", 2)
    up(leo, f2, P0, 0.0)
    leo.freeze(f_cr - 2)
    squat(leo, f_cr + 14, P0, 0.0, head=(-20, 0, 0))
    leo.freeze(f_not - 2)
    tape = L.principled("Tape", (1.0, 0.75, 0.03), rough=0.5, emit=0.4)
    x = P0.x + 0.62
    ruler = [L.box("Ruler", (x - 0.03, P0.y - 0.005, 0.02), (x + 0.03, P0.y + 0.005, 2.0), tape, bevel=0.002)]
    ink = L.principled("TapeInk", (0.03, 0.03, 0.05), rough=0.6)
    for k in range(1, 40):
        q = 0.03 if k % 10 == 0 else (0.02 if k % 5 == 0 else 0.012)
        ruler.append(L.box(f"Tk{k}", (x - 0.03, P0.y - 0.0065, 0.05 * k), (x - 0.03 + q, P0.y - 0.0045, 0.05 * k + 0.003), ink))
    L.windows(ruler, [(f_sh - 14, f3)])
    L.pop_in(L.label("Short", "1.1 m", V((x + 0.26, P0.y, 1.08)), 0.11), f_sh - 4, f3)
    leo.P.hold(f_sh - 10)
    leo.P.pose(f_sh, head=(-10, 0, 26))
    strike(1, f_not, L.TREE + V((-0.5, 0, 9.5)), 41)
    L.field(L.TREE + V((0.3, -0.3, 0)), 11.0, [(f2, 0.0), (f_not - 2, 0.0), (f_not + 4, 1.0), (f3 - 14, 0.7), (f3 - 4, 0.0)], f2, f3)
    leo.freeze(f3 - 10)
    # ---- 3: flat as a rug
    up(leo, f3, P0, 0.0, head=(8, 0, 0))
    f_flat, f_w, f_dan = W("flat", 3), W("worse", 3), W("danger", 3)
    leo.lie(f_flat + 10, P0 + V((-0.9, 0, 0)), math.radians(-90), head=(0, 0, 0), foot_l=(0, 0, 0), foot_r=(0, 0, 0))
    strike(2, f_w, L.TREE + V((-0.4, 0, 9.8)), 43)
    L.field(L.TREE + V((0.3, -0.3, 0.002)), 11.5, [(f3, 0.0), (f_w - 2, 0.0), (f_w + 6, 1.0), (f4 - 14, 1.0), (f4 - 3, 0.0)], f3, f4)
    f_look = min(f_dan, f4 - 24)
    leo.P.hold(f_look - 12)
    leo.P.pose(f_look, head=(0, 0, 62))                          # looks at us: really?
    leo.freeze(f4 - 10)
    # ---- 4: small tree, shelter, tent
    up(leo, f4, P0, 0.0, head=(6, 0, 0))
    f_tr, f_she, f_ten, f_rain = W("tree", 4), W("shelter", 4), W("tent", 4), W("never", 4)
    rng = random.Random(3)
    small = outdoor.scatter_one("tree_small_02", "Tiny", (P0.x - 0.05, P0.y + 0.28), 40, 1.0, rng)
    bpy.context.view_layer.update()
    ztop = max((small.matrix_world @ V(b)).z for b in small.bound_box)
    small.scale = tuple(v * 2.15 / ztop for v in small.scale)
    L.windows([small], [(f4, f_she - 6)])
    L.alive(leo, f4 + 4, f_she - 8, head=(-6, 0, 0), step=14, seed=2)
    shelter(P0, f_she - 6, f_ten - 4)
    leo.P.hold(f_she - 4)
    leo.P.pose(f_she + 4, head=(-14, 0, 12))
    tent(P0 + V((0, 0.3, 0)), f_ten - 4, f5)
    leo.freeze(f_ten - 5)
    leo.sit(f_ten - 4, P0 + V((0, 0.35, 0)), 0.0, spine=(14, 0, 0), head=(4, 0, 0), foot_l=(0, 0, 0), foot_r=(0, 0, 0))
    for sd, sx in (("l", 1), ("r", -1)):
        leo.reach(f_ten - 4, sd, leo.bone_w(f"lowerleg_{sd}", f_ten - 4) + V((-sx * 0.04, -0.08, 0.02)), pole=(sx, 0.2, -0.4))
    L.alive(leo, f_ten, f_rain - 8, head=(2, 0, 0), spine=(14, 0, 0), step=18, seed=4)
    leo.P.pose(f_rain + 6, head=(-18, 0, 10))
    strike(3, f_tr + 12, (P0.x + 0.15, P0.y + 0.3, 2.1), 44, 7000)
    strike(4, f_she + 10, (P0.x, P0.y + 0.1, 2.8), 45, 7000)
    strike(5, f_ten + 14, (P0.x, P0.y + 0.1, 1.4), 46, 7000)
    leo.freeze(f5 - 1)
    # ---- 5: everything metal goes
    up(leo, f5, P0, 0.0, head=(8, 0, 0))
    f_thr, f_met, f_bel, f_al = W("throw", 5), W("metal", 5), W("belt", 5), W("alone", 5)
    things = [("digital_wrist_watch", 0.16, f_thr, V((-1.5, -0.2, 0.03)), "r"), ("pipe_wrench", 0.30, f_thr + 18, V((1.5, -0.5, 0.05)), "l"),
              ("metal_toolbox", 0.42, f_thr + 38, V((-1.1, 0.5, 0.0)), "r")]
    for nm, q, f, land, sd in things:
        root = L.polyprop(nm, "Th" + nm, (0, 0, 0), size=q)
        b0 = V(root.location)
        sx = 1 if sd == "l" else -1
        a = P0 + V((sx * 0.22, -0.25, 1.0))
        for k in range(9):
            u = k / 8
            root.location = b0 + a.lerp(P0 + land, u) + V((0, 0, 2.6 * u * (1 - u)))
            root.rotation_euler[2] = 5 * u
            root.keyframe_insert("location", frame=f + 2 * k)
            root.keyframe_insert("rotation_euler", frame=f + 2 * k)
        L.windows(L.everything(root), [(f, f6)])
        leo.P.hold(max(f5 + 1, f - 9))                           # never before his own shot starts
        leo.reach(f - 3, sd, P0 + V((sx * 0.18, -0.16, 1.02)), pole=(sx * 0.7, 0.8, -0.4))
        leo.reach(f + 3, sd, P0 + V((sx * 0.45, -0.38, 1.45)), pole=(sx * 0.6, 0.4, -1))
        leo.P.pose(f + 14, **leo.hang(sd))
    belt, bk = leather_belt()
    fb = f_bel - 2
    for k in range(11):
        u = k / 10
        belt.location = (P0 + V((0.1, -0.3, 1.02))).lerp(P0 + V((0.75, -0.9, 0.06)), u) + V((0, 0, 2.6 * u * (1 - u)))
        belt.rotation_euler = (4 * u, 3 * u, 5 * u)
        belt.keyframe_insert("location", frame=fb + 2 * k)
        belt.keyframe_insert("rotation_euler", frame=fb + 2 * k)
    L.windows([belt, bk], [(fb, f6)])
    leo.P.hold(fb - 8)
    for sd, sx in (("l", 1), ("r", -1)):                          # then holds his trousers up
        leo.reach(fb - 2, sd, P0 + V((sx * 0.10, -0.2, 1.03)), pole=(sx, 0.5, -0.2))
        leo.reach(fb + 6, sd, P0 + V((sx * 0.26, -0.42, 1.12)), pole=(sx, 0.5, -0.2))
        for f in (fb + 20, f6 - 1):
            leo.reach(f, sd, P0 + V((sx * 0.21, -0.10, 1.0)), pole=(sx, 0.8, 0.1))
            leo.curl(f, sd, 60)
    leo.P.pose(f_al - 10, head=(0, 0, 0))
    leo.P.pose(f_al + 4, head=(-24, 0, -10))
    strike(6, W("care", 5), L.TREE + V((-0.4, 0, 9.8)), 47)
    leo.put(f6 - 1, P0, 0.0)
    # ---- 6: the car
    f_cur = W("current", 6)
    root, _ = L.car(tuple(CAR), 180)
    L.windows(L.everything(root), [(f6, f_half)])
    lat = G.in_car(leo, f6, CAR, head=(4, 0, -18))
    G.in_car(maya, f6, CAR, passenger=True, head=(0, 0, -20))
    lap = leo.bone_w("spine_02", f6) + V((-0.30, -0.02, -0.02))
    bowl.keyframe_insert("location", frame=f2)
    bowl.location = lap
    bowl.keyframe_insert("location", frame=f6)
    mouth = leo.bone_w("head", f6) + V((-0.15, -0.02, 0.02))
    f, k = f6, 0
    while f < f7 + 10:                                            # he eats, steadily
        leo.reach(f, "r", lap + V((0.05, 0.13, 0.04)), pole=(0.2, 0.5, -1))
        leo.reach(f, "l", (lap + V((0.06, -0.08, 0.16))) if k % 2 == 0 else (mouth + V((0.02, -0.10, -0.09))), pole=(0.4, -0.7, -1))
        leo.P.pose(f, head=((10, 0, -14) if k % 2 == 0 else (2, 0, -18)))
        f += 15
        k += 1
    L.alive(maya, f6 + 2, f7, head=(0, 0, -22), seed=8)
    b = L.bolt("CarHit", CAR + V((1.4, 1.6, 15.5)), CAR + V((0.35, 0.0, 1.46)), seed=51, radius=0.032, branches=10, energy=350)
    L.fire(b, [(f_cur, f_cur + 6), (f_cur + 9, f_cur + 14), (f_cur + 20, f_cur + 24)])
    L.flash([f_cur], at=(0, -5, 9), energy=8000)
    G.car_current(CAR, f_cur, W("sits", 6) + 18)
    # ---- 7: thirty minutes; he reaches for the door, she locks it
    f_door = W("thunder", 7)
    f_r, f_who = W("rain", 7), W("whole", 7)
    for t, a, e in (("30:00", f_thirty - 2, f_door), ("20:00", f_door, f_r), ("10:00", f_r, f_who), ("0:00", f_who, f_half)):
        L.pop_in(L.label("Clock" + t, t, CAR + V((0.1, -0.5, 1.95)), 0.24), a, e)
    leo.freeze(f_door - 10)
    leo.reach(f_door + 2, "l", lat + V((-0.38, -0.30, 0.80)), pole=(0.3, -0.5, -1))
    leo.P.pose(f_door + 2, head=(6, 0, 24))
    leo.P.hold(f_door + 14)
    leo.P.pose(f_door + 24, head=(2, 0, -50))
    leo.reach(f_door + 32, "l", lap + V((0.06, -0.08, 0.14)), pole=(0.4, -0.7, -1))
    maya.P.hold(f_door + 2)
    maya.P.pose(f_door + 10, head=(0, 0, 40))
    maya.P.pose(f_door + 40, head=(0, 0, 44))
    # the half hour before it: back on the sunny blanket
    leo.freeze(f_half - 1)
    maya.freeze(f_half - 1)
    bl = L.blanket()
    bk2 = L.polyprop("wicker_basket_01", "Basket", L.BLANKET + V((1.0, 0.5, 0.1)), size=0.5, rot=20)
    L.windows([bl] + L.everything(bk2), [(f_half, T + 1)])
    bowl.keyframe_insert("location", frame=f_half - 1)
    bowl.location = L.BLANKET + V((0.02, -0.5, 0.1))
    bowl.keyframe_insert("location", frame=f_half)
    for f in (f2, f_half - 1):
        anim.set_interpolation(bowl, "CONSTANT", "location", f0=f, f1=f)
    leo.sit(f_half, c2.A, c2.YA, head=(22, 0, 14))
    maya.sit(f_half, c2.B, c2.YB, head=(-14, 0, 10))
    L.alive(leo, f_half + 4, T, head=(22, 0, 14), spine=(8, 0, 0), seed=11)
    L.alive(maya, f_half + 4, T, head=(-14, 0, 10), spine=(8, 0, 0), seed=12)
    far = L.bolt("FarStorm", (14, 60, 34), (11, 62, 0), seed=12, radius=0.09, branches=9, energy=0, rough=0.12)
    f_hh = W("half", 7)
    L.fire(far, [(f_hh, f_hh + 4), (f_hh + 6, f_hh + 10)])
    fc = L.cloud("FarCloud", V((12, 58, 30)), 34, color=(0.14, 0.15, 0.19), seed=6, emit=0.5)
    L.windows([fc], [(f_half, T + 1)])
    L.faces(leo, T, closed=[(1, f_back + 10)], squint=[(f_look, f4), (f_bel + 20, f6)], wide=[(f_not - 6, f3 - 12)], seed=41)
    L.faces(maya, T, seed=42)
    L.light("Face10", P0 + V((-0.6, -3.0, 2.0)), 45, 1.4, (0.9, 0.94, 1.0), aim=P0 + V((0, 0, 1.0)))
    L.light("CarIn", CAR + V((-0.5, -2.2, 1.7)), 60, 1.0, (1.0, 0.92, 0.82), aim=CAR + V((0.1, 0, 1.0)),
            keys=[(1, 0), (f6 - 1, 0), (f6, 60), (f_half - 1, 60), (f_half, 20)])

    w.anchor("leo_lying", tuple(c6.LAND + V((0.9, 0, 0.3))), 1.0)
    w.anchor("leo_mid", tuple(P0 + V((0, 0, 1.1))), 0.82)
    w.anchor("leo_all", tuple(P0 + V((0, 0, 0.95))), 1.0)
    w.anchor("crouch", tuple(P0 + V((0.12, -0.1, 0.62))), 0.66)
    w.anchor("wide", (-0.4, 0.8, 2.6), 3.2)
    w.anchor("rug", tuple(P0 + V((0.0, 0, 0.2))), 0.95)
    w.anchor("rug_face", tuple(P0 + V((0.72, 0, 0.16))), 0.3)
    w.anchor("cover", tuple(P0 + V((0, 0, 1.35))), 1.45)
    w.anchor("tent", tuple(P0 + V((0, -0.1, 0.7))), 0.85)
    w.anchor("car", tuple(CAR + V((0.0, 0, 0.8))), 1.25)
    w.anchor("car_high", tuple(CAR + V((0.1, 0, 1.1))), 1.35)
    w.anchor("cabin", tuple(CAR + V((0.0, -0.3, 1.02))), 0.5)
    w.anchor("picnic", tuple(L.BLANKET + V((0.1, 0, 0.75))), 1.05)
    w.anchor("horizon", (2.0, 2, 1.9), 2.7)
