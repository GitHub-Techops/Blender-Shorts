"""lightning ch11 'One In A Million': the ranger hit seven times, then one soft rumble a year later."""
import math
import random

import bpy
from mathutils import Vector as V

from lib import anim
from shots import lightning_set as L
from shots import lightning_chg as G
from shots import lightning_ch02 as c2

RP = V((0.4, -0.6, 0.0))
CAR = V((6.2, 2.4, 0.0))


def meshes(o):
    return [x for x in L.everything(o) if x.type == "MESH"]


def hat_on(p, f, name="Hat"):
    """The Poly Haven hat as the ranger's, fitted on the head and pinned to it."""
    L.sc().frame_set(f)
    h = L.polyprop("fishermans_hat", name, (0, 0, 0), size=0.36)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    top = max((m.matrix_world @ v.co).z for m in p.p.meshes for v in m.evaluated_get(dg).data.vertices)
    hd = p.bone_w("head")
    h.location += V((hd.x, hd.y - 0.005, top - 0.115))
    bpy.context.view_layer.update()
    L.mm.pin(h, p.rig, p.p.bone("head"), f)
    return h


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    f2, f3, f4, f5 = (s[i][0] for i in range(2, 6))
    f_roy = W("unless", 1)
    cut = W("leaves", 5)
    L.park([(1, 0.0), (f3, 0.0), (f3 + 1, 0.05), (f4, 0.3), (cut - 1, 0.45), (cut, 0.95), (T, 1.0)])
    leo, maya = L.cast(w)
    L.hide_keys(leo.objs() + maya.objs(), [(1, True), (f3, False), (cut, True)])
    pal_at = RP + V((0.75, 0.1, 0))
    roy = L.Person("mike", RP, 1.8)
    pal = L.Person("claudia", pal_at, 1.7)
    L.hide_keys(roy.objs() + pal.objs(), [(1, True), (f2, False), (f3, True)])
    roy.stand(1, RP, math.radians(4), head=(0, 0, 0))
    pal.stand(1, pal_at, math.radians(-4), head=(0, 0, 0))
    ma, mb = G.baked(roy, 1), G.baked(pal, 1)
    hat = hat_on(roy, 1)
    mn, mx = L.yw.bounds(meshes(hat))
    hat_rel = V(((mn.x + mx.x) / 2 - RP.x, (mn.y + mx.y) / 2 - RP.y, mn.z))
    L.windows(L.everything(hat), [(f2, f3)])
    # ---- 2: seven strikes out of one private cloud
    n0, n1 = W("seven", 2), W("all", 2) + 12
    hits = [round(n0 + (n1 - n0) * k / 6) for k in range(7)]
    cl = L.cloud("Private", RP + V((0, 0.05, 2.75)), 1.25, color=(0.07, 0.075, 0.10), seed=9, emit=0.4)
    L.windows([cl], [(f2, f3)])
    anim.keys(cl, "location", [(f2, tuple(RP + V((-0.12, 0.05, 2.75)))), ((f2 + f3) // 2, tuple(RP + V((0.10, 0.05, 2.80)))), (f3, tuple(RP + V((-0.05, 0.05, 2.75))))])
    top = RP + V((0, -0.02, 1.86))
    puff = L.glow_mat("Smoke", (0.75, 0.75, 0.78), 0.5, 0.06)
    rnd = random.Random(5)
    yrs = ["1942"] + [f"# {k}" for k in range(2, 7)] + ["1977"]
    for k, f in enumerate(hits):
        b = L.bolt(f"Roy{k}", RP + V((rnd.uniform(-0.2, 0.2), 0, 2.7)), top, seed=60 + k, radius=0.012, branches=4, energy=120, lights=2)
        L.fire(b, [(f, f + 4), (f + 6, f + 8)])
        e = hits[k + 1] if k < 6 else W("after", 2) + 4
        L.pop_in(L.label(f"Hit{k}", yrs[k], RP + V((-0.72, -0.05, 1.95)), 0.16), f, e)
        roy.P.hold(f - 1)
        roy.P.pose(f + 2, head=(-8, 0, rnd.uniform(-8, 8)), spine_02=(-5, 0, 0), **roy.off("l", 0.55, 0.05, -0.7), **roy.off("r", 0.55, 0.05, -0.7))
        roy.P.pose(min(e - 2, f + 10), head=(4 - k, 0, 0), spine_02=(0, 0, 0), **roy.arms_down())
        for j in range(2 + k):                                   # a little smokier each time
            o = L.ball(f"Sm{k}_{j}", 0.07, (0, 0, 0), puff, seg=20)
            a = f + 4 + 3 * j
            p = top + V((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.05, 0.05), 0))
            anim.keys(o, "location", [(a, tuple(p)), (a + 34, tuple(p + V((rnd.uniform(-0.2, 0.2), 0, 0.75))))])
            anim.keys(o, "scale", [(a, (0.3,) * 3), (a + 34, (2.2,) * 3)])
            L.windows([o], [(a, min(f3, a + 34))])
            o.visible_shadow = False
    f_nerv = W("nervous", 2)
    roy.P.hold(f_nerv - 10)
    roy.P.pose(f_nerv + 6, head=(0, 0, 34))
    roy.P.pose(f_nerv + 30, head=(6, 0, 0))
    L.alive(pal, f2 + 6, hits[0] - 4, seed=4)
    pal.P.pose(hits[0] + 6, head=(-4, 0, -44), spine_02=(-3, 0, 0))
    pal.freeze(f_nerv - 26)
    pal.shuffle(f_nerv - 22, f3 - 1, pal_at, pal_at + V((1.3, 0.1, 0)), yaw=math.radians(-4))
    pal.P.pose(f3, head=(0, 0, -40))
    # ---- 3: the same park, one year later, under nothing at all
    bl = L.blanket()
    basket = L.polyprop("wicker_basket_01", "Basket", L.BLANKET + V((1.0, 0.5, 0.1)), size=0.5, rot=20)
    bowl = L.salad_bowl(L.BLANKET + V((0.02, -0.5, 0.1)), size=0.42)
    L.windows([bl] + L.everything(basket), [(f3, cut)])
    leo.sit(f3, c2.A, c2.YA, head=(0, 0, 18))
    maya.sit(f3, c2.B, c2.YB, head=(2, 0, -16))
    L.alive(maya, f3 + 4, f4 - 2, head=(2, 0, -14), spine=(8, 0, 0), seed=5)
    f_soft = W("rumble", 3)
    L.alive(leo, f3 + 4, f_soft, head=(4, 0, 16), spine=(8, 0, 0), seed=6)
    leo.P.pose(f_soft + 12, head=(-12, 0, -16))                  # he hears it
    leo.freeze(f4 - 1)
    # ---- 4: the blanket beside her is empty
    root, _ = L.car(tuple(CAR), 180)
    L.windows(L.everything(root), [(f3, cut)])
    f_car = W("already", 4)
    G.in_car(leo, f4, CAR, head=(0, 0, 30))
    G.seatbelt(leo, f4, [(f4, cut)])
    sh = leo.bone_w("upperarm_l", f4)
    for k, f in enumerate(range(f_car, f5 + 40, 7)):              # waves her over, through the glass
        leo.reach(f, "l", sh + V((-0.16 + 0.05 * (-1) ** k, -0.02, 0.22)), pole=(0.3, -0.4, -1))
        leo.P.pose(f, head=(0, 0, 34))
    maya.P.hold(f4)
    maya.P.pose(f4 + 14, head=(4, 0, -42))                       # an empty spot
    maya.P.pose(f_car + 4, head=(0, 0, 34))                      # the car
    L.alive(maya, f_car + 22, f5 - 1, head=(0, 0, 34), spine=(8, 0, 0), seed=7)
    # ---- 5: she packs up, in no rush
    maya.freeze(f5 - 1)
    a0, a1 = L.BLANKET + V((1.3, 0.2, 0)), L.BLANKET + V((3.4, 1.2, 0))
    maya.walk(f5, cut + 2, a0, a1, step=11, swing=17, **maya.hang("l"), **maya.off("r", 0.2, 0.25, -0.85))
    for k, f in enumerate(range(f5, cut, 12)):
        maya.P.pose(f, head=(2, 0, 10 * (-1) ** k))              # enjoying the afternoon
    b0 = basket.location.copy()
    mn, mx = L.yw.bounds(meshes(basket))
    grip = V(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mx.z - 0.04))
    for f in (f3, f5 - 1):
        basket.location = b0
        basket.keyframe_insert("location", frame=f)
    for f in range(f5, cut + 1, 2):
        L.sc().frame_set(f)
        basket.location = b0 + (maya.bone_w("hand_r") + V((0, 0, -0.07)) - grip)
        basket.keyframe_insert("location", frame=f)
    # the bowl alone on the grass, and one bolt
    f_hit = T - 22
    L.windows(L.storm_deck(), [(cut, T + 1)])
    bat = L.BLANKET + V((0.02, -0.5, 0.0))
    z = bowl.location.z
    for f, dz in ((f3, 0.0), (cut - 1, 0.0), (cut, -0.06)):
        bowl.location.z = z + dz
        bowl.keyframe_insert("location", frame=f)
    anim.set_interpolation(bowl, "CONSTANT", "location")
    hit = L.bolt("Last", bat + V((1.5, 2.0, 15.5)), bat + V((0, 0, 0.18)), seed=77, radius=0.018, branches=12, energy=420)
    L.fire(hit, [(f_hit, f_hit + 6), (f_hit + 8, f_hit + 13)])
    L.flash([f_hit], at=(0, -5, 9), energy=9000)
    pot = bpy.data.materials.get("Potato")
    L.windows(L.everything(bowl), [(f3, f_hit + 5)])
    fr = list(range(f_hit + 4, T + 2))
    for k in range(60):                                           # potato salad, everywhere
        q = rnd.uniform(0.010, 0.020)
        o = L.box(f"Boom{k}", (-q, -q * 0.8, -q * 0.7), (q, q * 0.8, q * 0.7), pot, bevel=q * 0.4)
        a, v, vz = rnd.uniform(0, 6.28), rnd.uniform(0.02, 0.075), rnd.uniform(0.06, 0.15)
        L.mm.write_keys(o, "location", fr, [(bat.x + math.cos(a) * v * t, bat.y + math.sin(a) * v * t, max(0.04, 0.2 + vz * t - 0.0085 * t * t))
                                            for t in [f - fr[0] for f in fr]])
        r0 = [rnd.uniform(0, 6) for _ in range(3)]
        anim.keys(o, "rotation_euler", [(fr[0], r0), (T + 1, [x + rnd.uniform(-5, 5) for x in r0])])
        L.windows([o], [(fr[0], T + 1)])
    L.faces(leo, T, wide=[(f4, f5 + 40)], seed=51)
    L.faces(maya, T, seed=52)
    L.faces(roy, T, wide=[(hits[0], hits[0] + 12)], squint=[(hits[3], f_nerv)], seed=53)
    L.faces(pal, T, wide=[(hits[0], f3)], seed=54)
    L.light("FacePicnic", L.BLANKET + V((-0.4, -3.2, 2.2)), 45, 1.6, (1.0, 0.96, 0.9), aim=L.BLANKET + V((0, 0, 0.9)))
    L.light("CarIn", CAR + V((-0.6, -2.2, 1.7)), 60, 1.0, (1.0, 0.92, 0.82), aim=CAR + V((0.1, 0, 1.0)))

    # ================= stage 0: one in a million, from above
    c = L.stage(0, r=34.0, key=0)
    L.light("CrowdKey", c + V((-12, -14, 22)), 9000, 9.0, (1, 0.97, 0.92), aim=c)
    L.cyl("CrowdFloor", 26, 0.04, c + V((0, 6, -0.02)), (0, 0, 1), L.principled("CrowdF", (0.42, 0.62, 0.85), rough=0.7), verts=96)
    clay = [L.principled(f"CrowdC{k}", col, rough=0.6) for k, col in enumerate(((0.22, 0.42, 0.78), (0.30, 0.52, 0.85), (0.16, 0.33, 0.68)))]
    n = 0
    for i in range(-19, 20):
        for j in range(-8, 24):
            if i == 0 and j == 0:
                continue
            p = c + V((i * 0.95 + rnd.uniform(-0.16, 0.16) + 0.45 * (j % 2), j * 0.95 + rnd.uniform(-0.16, 0.16), 0))
            G.stamp(ma if rnd.random() < 0.5 else mb, f"C{n}", p, yaw=rnd.uniform(-0.7, 0.7), scale=rnd.uniform(0.92, 1.04), mat=clay[n % 3])
            n += 1
    print(f"[lightning] crowd {n}", flush=True)
    G.stamp(ma, "TinyRoy", c, yaw=math.radians(4))
    h2 = L.polyprop("fishermans_hat", "HatTiny", (0, 0, 0), size=0.36)
    h2.location += c + hat_rel
    z0 = c + V((0, 0.05, 2.5))
    tc = L.cloud("TinyCloud", z0, 1.0, color=(0.07, 0.075, 0.10), seed=9, emit=0.4)
    anim.keys(tc, "scale", [(f_roy - 2, (0.02,) * 3), (f_roy + 16, (1, 1, 1))])
    L.windows([tc], [(f_roy - 2, f2)])
    tb = L.bolt("TinyBolt", z0, c + V((0, 0, 1.86)), seed=5, radius=0.010, branches=3, energy=60, lights=1)
    f_nm = W("sullivan", 1)
    L.fire(tb, [(f_nm, f_nm + 4), (f_nm + 6, f_nm + 9)])

    w.anchor("crowd", tuple(c + V((0, 2, 0.8))), 5.5)
    w.anchor("tiny_roy", tuple(c + V((0, 0, 1.6))), 1.2)
    w.anchor("roy", tuple(RP + V((-0.05, 0, 1.72))), 1.35)
    w.anchor("roy_face", tuple(RP + V((0, -0.05, 1.66))), 0.34)
    w.anchor("walkers", tuple(RP + V((0.75, 0, 1.35))), 1.15)
    w.anchor("wide", (0.8, 0.6, 2.3), 3.2)
    w.anchor("picnic", tuple(L.BLANKET + V((0.1, 0, 0.75))), 1.0)
    w.anchor("leo", tuple(c2.A + V((0, -0.05, 0.8))), 0.5)
    w.anchor("maya", tuple(L.BLANKET + V((0.3, 0, 0.75))), 0.8)
    w.anchor("cabin", tuple(CAR + V((0.0, -0.3, 1.02))), 0.5)
    w.anchor("pack", tuple(L.BLANKET + V((2.1, 0.5, 0.95))), 1.05)
    w.anchor("salad", tuple(bat + V((0, 0, 0.25))), 0.55)
