"""lightning ch02 'Half An Hour Earlier': sunny picnic, a rumble, the ten-mile ring on a map, counting seconds."""
import math
import random

import bpy
from mathutils import Vector as V

from lib import anim, outdoor
from shots import lightning_set as L

A, B = L.BLANKET + V((-0.5, 0.0, 0.09)), L.BLANKET + V((0.55, 0.12, 0.09))
YA, YB = math.radians(22), math.radians(-25)


def picnic_props():
    """Blanket, basket and the bowl in the middle. Returns the bowl."""
    L.blanket()
    b = L.polyprop("wicker_basket_01", "Basket", L.BLANKET + V((1.0, 0.5, 0.1)), size=0.5, rot=20)
    bowl = L.salad_bowl(L.BLANKET + V((0.02, -0.5, 0.1)), size=0.42)
    return bowl, b


def map_stage(i):
    """A round model landscape (radius 2.6 = about twelve miles) with the storm at its centre."""
    c = L.stage(i, r=20.0, key=700)
    rng = random.Random(3)
    disc = L.cyl("MapDisc", 2.75, 0.16, c + V((0, 0, -0.08)), (0, 0, 1), outdoor.pbr_material("leafy_grass", 0.55, name="MapGrass",
                                                                                          tint=(0.6, 1.3, 0.75)), verts=128)
    disc.data.materials[0] = bpy.data.materials["MapGrass"]
    for k in range(70):
        a, r = rng.uniform(0, 6.28), 2.6 * math.sqrt(rng.random())
        if (V((r * math.cos(a), r * math.sin(a), 0)) - V((1.72, -0.95, 0))).length < 0.55:
            continue
        outdoor.scatter_one(("jacaranda_tree", "island_tree_01")[k % 2], f"maptree{k}", (c.x + r * math.cos(a), r * math.sin(a)),
                            rng.uniform(0, 360), rng.uniform(0.010, 0.018), rng)
    return c


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    f_rumble = W("rumble", 2)
    L.park([(1, 0.0), (s[4][0], 0.12), (s[6][0], 0.25), (s[7][0] + 20, 0.4), (T, 0.85)])
    leo, maya = L.cast(w)
    bowl, basket = picnic_props()
    # Leo sits for the whole chapter; Maya sits, then packs
    leo.sit(1, A, YA, head=(0, 0, 18))
    L.alive(leo, 1, s[2][0] - 4, head=(0, 0, 16), seed=1)
    maya.sit(1, B, YB, head=(2, 0, -16))
    L.alive(maya, 1, s[4][0] - 4, head=(2, 0, -14), seed=2)
    # ---- 2: he pats his stomach
    f = f_rumble + 12
    belly = leo.bone_w("spine_02", 1) + V((-0.04, -0.17, -0.03))
    leo.P.pose(f_rumble - 2, head=(0, 0, 10))
    leo.P.hold(f_rumble - 2)
    leo.P.pose(f, head=(26, 0, 6))
    for k, dz in enumerate((0.0, 0.05, 0.0, 0.05, 0.0)):
        leo.reach(f + k * 9, "r", belly + V((0, -0.02 - dz, 0)), pole=(-1, 0.5, -0.4))
    leo.P.pose(s[2][1] + 10, head=(20, 0, 8))
    leo.P.pose(s[3][1], head=(4, 0, 12), **leo.hang("r"))
    # ---- 4: Maya looks at the sky, Leo at the salad
    g = W("rule", 4)
    maya.P.pose(g, head=(2, 0, -14))
    maya.P.pose(g + 14, head=(-26, 0, 12), spine_02=(2, 0, 4))
    maya.P.pose(s[4][1] - 4, head=(-28, 0, 16))
    leo.P.pose(g + 10, head=(4, 0, 12))
    leo.P.pose(g + 26, head=(30, 0, 14))
    leo.P.pose(s[4][1], head=(28, 0, 14))
    # ---- 5: she stands with the basket, he negotiates from the blanket
    f5 = s[5][0] + 6
    at_m = L.BLANKET + V((1.55, -0.1, 0))
    maya.freeze(f5 - 1)
    maya.stand(f5, at_m, math.radians(-70), head=(14, 0, 6))
    L.hide_keys(maya.objs(), [(1, False)])
    bm = [o for o in L.everything(basket)]
    hold = at_m + V((-0.33, -0.12, 0.74))
    for ff, p in ((1, basket.location.copy()), (f5 - 1, basket.location.copy()), (f5, basket.location + (hold - (L.BLANKET + V((1.0, 0.5, 0.1)))))):
        basket.location = p
        basket.keyframe_insert("location", frame=ff)
    anim.set_interpolation(basket, "CONSTANT", "location")
    for side, dy in (("l", -0.2), ("r", 0.2)):
        maya.reach(f5, side, hold + V((0.08, dy * 0.9, 0.2)), pole=(0, 1, -0.6))
        maya.curl(f5, side, 40)
    L.alive(maya, f5, T, head=(16, 0, 8), seed=5)
    f_neg = W("negotiating", 5)
    leo.P.pose(f_neg - 10, head=(0, 0, 40))
    L.alive(leo, f_neg, s[6][0] - 10, head=(-8, 0, 42), seed=7)
    palm = leo.bone_w("upperarm_l", f_neg) + V((0.2, -0.3, -0.12))
    for k in range(5):                                          # open palm bouncing with each argument
        ff = f_neg + k * 22
        if ff < s[6][0] - 12:
            leo.reach(ff, "l", palm + V((0, 0, 0.05 if k % 2 else 0)), pole=(0.6, 0.6, -1))
    leo.P.pose(s[6][0] - 6, **leo.hang("l"))
    # ---- 6: the flash and the count
    f_flash = W("flash", 6)
    L.flash([f_flash], at=(6, 30, 18), energy=90000)
    far = L.bolt("Far", (16, 60, 34), (13, 62, 0), seed=12, radius=0.09, branches=9, energy=0, rough=0.12)
    L.fire(far, [(f_flash, f_flash + 4), (f_flash + 6, f_flash + 10)])
    f_cnt = W("count", 6)
    hand = leo.bone_w("upperarm_l", f_cnt) + V((0.04, -0.29, -0.06))
    leo.P.pose(f_flash - 2, head=(0, 0, 20))
    leo.P.pose(f_flash + 10, head=(-4, 0, 34))
    leo.reach(f_cnt, "l", hand, pole=(0.35, 0.2, -1))
    L.alive(leo, f_cnt + 2, s[7][0], head=(8, 0, 12), seed=9)
    for k, ff in enumerate((W("seconds", 6, 2), W("mile", 6), W("fifteen", 6))):
        leo.reach(ff - 4, "l", hand + V((0, 0, 0.0)), pole=(0.35, 0.2, -1))
        leo.reach(ff, "l", hand + V((0.0, -0.02, 0.06)), pole=(0.35, 0.2, -1))
    leo.reach(T, "l", hand + V((0.02, 0, -0.02)), pole=(0.35, 0.2, -1))
    tag = A + V((-0.95, 0.2, 1.25))
    yaw = L.cam_yaw((0.3, -1))
    cnt = [("5", W("seconds", 6, 2)), ("10", W("mile", 6, 1) + 10), ("15", W("fifteen", 6))]
    for k, (t, ff) in enumerate(cnt):
        end = cnt[k + 1][1] if k + 1 < len(cnt) else W("three", 6) - 1
        L.pop_in(L.label(f"Count{t}", f"{t} sec", tag, 0.17, yaw=yaw), ff, end)
    miles = L.label("Miles", "3 MILES", tag + V((-0.1, 0, 0)), 0.17, yaw=yaw)
    L.pop_in(miles, W("three", 6), W("wrong", 7) - 4)
    leo.P.pose(W("wrong", 7), head=(6, 0, 12))
    leo.P.pose(W("wrong", 7) + 14, head=(-22, 0, -10))
    leo.P.pose(T, head=(-26, 0, -14))
    # ---- 3: the map
    c = map_stage(0)
    f3 = s[3][0]
    storm = L.cloud("MapStorm", c + V((0, 0, 0.75)), 1.25, color=(0.05, 0.055, 0.075), seed=4, emit=0.1)
    storm.rotation_euler = (0, 0, 0)
    storm.keyframe_insert("rotation_euler", frame=f3)
    storm.rotation_euler = (0, 0, 0.5)
    storm.keyframe_insert("rotation_euler", frame=s[3][1])
    f_ten = W("ten", 3)
    ring = L.pl.ring("MapRing", V((0, 0, 0)), 2.1, 0.07, L.glow_mat("RingY", L.YELLOW, 2.5))
    ring.location = c + V((0, 0, 0.02))
    anim.keys(ring, "scale", [(f_ten - 6, (0.02, 0.02, 1)), (f_ten + 16, (1.06, 1.06, 1)), (f_ten + 22, (1, 1, 1))])
    L.windows([ring], [(f_ten - 6, T)])
    lab = L.label("TenMiles", "10 MILES", c + V((0.0, -1.75, 0.30)), 0.2, tilt=math.radians(-25))
    L.pop_in(lab, f_ten + 8)
    pic = c + V((1.72, -0.75, 0.0))
    red = L.principled("MapRed", (0.75, 0.02, 0.03), rough=0.6)
    L.box("MapBlanket", pic + V((-0.1, -0.08, 0.02)), pic + V((0.1, 0.08, 0.035)), red)
    pin = L.ball("MapPin", 0.05, pic + V((0, 0, 0.3)), L.glow_mat("PinM", (1, 0.12, 0.05), 1.6))
    cone = L.cyl("MapPinS", 0.012, 0.28, pic + V((0, 0, 0.15)), (0, 0, 1), red)
    for o in (pin, cone):
        o.visible_shadow = False
    f_l = W("lightning", 3)
    f_storm = W("storm", 3)
    strike = L.bolt("MapBolt", c + V((0.35, -0.15, 0.95)), pic + V((0.28, 0.0, 0.0)), seed=21, radius=0.012, branches=8, energy=40)
    L.grow(strike, f_l, f_storm)
    L.fire(strike, [(f_l, s[3][1] + 1)])
    for k, ff in enumerate((W("rumble", 3), W("useful", 3), W("thunder", 3))):
        small = L.bolt(f"MapSmall{k}", c + V((-0.2 + 0.2 * k, -0.2, 0.7)), c + V((-0.35 + 0.3 * k, -0.3, 0)), seed=30 + k, radius=0.007,
                       branches=4, energy=25)
        L.fire(small, [(ff, ff + 4), (ff + 6, ff + 9)])
    L.faces(leo, T, squint=[(s[2][0], s[2][1])], wide=[(W("wrong", 7), T)], seed=3)
    L.faces(maya, T, seed=4)
    # soft front light on the two faces (they sit half in tree shade)
    L.light("FacePicnic", L.BLANKET + V((-0.4, -3.2, 2.2)), 45, 1.6, (1.0, 0.96, 0.9), aim=L.BLANKET + V((0, 0, 0.9)))

    w.anchor("wide", (0.2, 0.6, 2.3), 3.4)
    w.anchor("sky", (0.0, 10, 9.0), 4.0)
    w.anchor("picnic", tuple(L.BLANKET + V((0, 0, 0.6))), 0.95)
    w.anchor("bowl", tuple(L.BLANKET + V((0.02, -0.5, 0.2))), 0.3)
    w.anchor("leo", tuple(A + V((0, -0.05, 0.75))), 0.5)
    w.anchor("leo_face", leo.face(), 0.2)
    w.anchor("belly", tuple(belly), 0.35)
    w.anchor("maya", tuple(B + V((0, -0.05, 0.72))), 0.5)
    w.anchor("maya_face", maya.face(), 0.2)
    w.anchor("both", tuple(L.BLANKET + V((0.45, 0, 0.85))), 1.05)
    w.anchor("count", tuple(A + V((-0.35, -0.1, 0.95))), 0.62)
    w.anchor("horizon", (2.0, 2, 1.9), 2.7)
    w.anchor("map", tuple(c + V((0, 0, 0.2))), 2.5)
    w.anchor("map_storm", tuple(c + V((0, 0, 0.6))), 0.9)
    w.anchor("map_picnic", tuple(pic + V((0.05, 0, 0.2))), 0.7)
