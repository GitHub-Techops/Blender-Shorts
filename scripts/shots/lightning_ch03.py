"""lightning ch03 'The Sky Picks A Spot': charge in the cloud, the hair warning, stepped leader, streamers."""
import math
import random

import bpy
from mathutils import Matrix, Vector as V

from lib import anim
from shots import lightning_set as L

BASE = 15.0                                              # height of the cloud base over the park


def crystal(name, r, mat):
    """Six-armed snow crystal (one mesh)."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()

    def bar(a, p, q, t):
        R = Matrix.Rotation(a, 3, "Z")
        p, q = V(p), V(q)
        d = (q - p).normalized()
        n = V((-d.y, d.x, 0)) * t
        vs = [bm.verts.new(R @ (v + V((0, 0, z)))) for z in (-t * 0.6, t * 0.6) for v in (p - n, q - n * 0.5, q + n * 0.5, p + n)]
        for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            bm.faces.new([vs[i] for i in f])
    for k in range(6):
        a = k * math.pi / 3
        bar(a, (0, 0, 0), (r, 0, 0), r * 0.07)
        for x, l_ in ((0.45, 0.32), (0.7, 0.22)):
            for sg in (1, -1):
                bar(a, (r * x, 0, 0), (r * (x + l_ * 0.6), sg * r * l_, 0), r * 0.05)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def cloud_interior(i, f0, f1):
    """Ice crystals rising, soft hail falling, a spark and a pair of charge signs at every bump."""
    c = L.stage(i, r=7.0, color=(0.20, 0.27, 0.40), strength=0.8, key=520)
    rnd = random.Random(8)
    ice = L.principled("Ice", (0.75, 0.9, 1.0), rough=0.08, emit=0.25)
    ice.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.5
    hail = L.principled("Hail", (0.82, 0.87, 0.93), rough=0.6)
    hail.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.4
    tex = bpy.data.textures.new("HailT", "CLOUDS")
    tex.noise_scale = 0.06
    spark = L.glow_mat("Spark", (0.85, 0.92, 1.0), 22)
    n = 0
    for k in range(40):
        x, y = rnd.uniform(-2.6, 2.6), rnd.uniform(-1.4, 2.4)
        o = crystal(f"Ice{k}", rnd.uniform(0.07, 0.14), ice)
        z0, v = rnd.uniform(-1.5, 2.2), rnd.uniform(0.5, 1.0)
        anim.keys(o, "location", [(f0, c + V((x, y, z0))), (f1, c + V((x + 0.2, y, z0 + v)))])
        anim.keys(o, "rotation_euler", [(f0, (rnd.uniform(0, 3), rnd.uniform(0, 3), 0)), (f1, (rnd.uniform(0, 5), rnd.uniform(0, 5), 3))])
    for k in range(16):
        x, y = rnd.uniform(-2.3, 2.3), rnd.uniform(-1.4, 1.8)
        o = L.ball(f"Hail{k}", rnd.uniform(0.07, 0.15), (0, 0, 0), hail, seg=32)
        L.smooth(o)
        d = o.modifiers.new("D", "DISPLACE")
        d.texture, d.strength = tex, 0.05
        z0, v = rnd.uniform(0.0, 3.4), rnd.uniform(1.4, 2.4)
        anim.keys(o, "location", [(f0, c + V((x, y, z0))), (f1, c + V((x, y, z0 - v)))])
    # staged collisions in front of the camera
    for k in range(9):
        fh = f0 + 14 + k * 19
        if fh + 20 > f1:
            break
        p = c + V(((-0.9, 0.7, 0.0, -1.3, 1.25, -0.4, 0.95, -0.8, 0.3)[k], -1.1 + 0.2 * (k % 3), (1.25, 0.95, 1.4, 0.8, 1.35, 1.0, 1.5, 1.1, 0.9)[k]))
        ic, ha = crystal(f"HitIce{k}", 0.15, ice), L.ball(f"HitHail{k}", 0.15, (0, 0, 0), hail, seg=32)
        L.smooth(ha)
        d = ha.modifiers.new("D", "DISPLACE")
        d.texture, d.strength = tex, 0.05
        sg = 1 if k % 2 else -1
        anim.keys(ic, "location", [(fh - 34, p + V((sg * 0.5, 0, -1.1))), (fh, p + V((sg * 0.13, 0, -0.03))), (fh + 46, p + V((sg * 0.75, 0, 1.2)))])
        anim.keys(ic, "rotation_euler", [(fh - 34, (1.2, 0.2, 0)), (fh, (1.3, 0.5, 0.4)), (fh + 46, (2.8, 2.6, 2))])
        anim.keys(ha, "location", [(fh - 34, p + V((-sg * 0.25, 0, 1.1))), (fh, p + V((-sg * 0.1, 0, 0.03))), (fh + 46, p + V((-sg * 0.35, 0, -1.5)))])
        for o in (ic, ha):
            anim.set_interpolation(o, "LINEAR", "location")
        fl = L.ball(f"HitSpark{k}", 0.06, p, spark, seg=16)
        anim.keys(fl, "scale", [(fh, (0.2,) * 3), (fh + 2, (1.5,) * 3), (fh + 6, (0.1,) * 3)])
        L.windows([fl], [(fh, fh + 6)])
        for nm, t, o, col, off in (("P", "+", ic, L.RED, V((0.02, -0.25, 0.1))), ("M", "−", ha, L.SKYBLUE, V((0, -0.25, 0.0)))):
            sg_ = L.sign(f"Hit{nm}{k}", t, (0, 0, 0), 0.32, col, 3.0)
            end = V(o.animation_data and (p + (V((sg * 0.75, 0, 1.2)) if nm == "P" else V((-sg * 0.35, 0, -1.5)))))
            anim.keys(sg_, "location", [(fh + 2, p + off), (fh + 46, end + off)])
            anim.set_interpolation(sg_, "LINEAR", "location")
            L.windows([sg_], [(fh + 2, f1 + 2)])
        n += 1
    return c


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    L.park([(1, 1.0), (T, 1.0)])
    L.rain(T, spans=[(s[2][0], T + 1)])
    leo, maya = L.cast(w)
    L.blanket()
    bowl = L.salad_bowl(L.BLANKET + V((0, -0.4, 0.1)), size=0.36)
    c = cloud_interior(0, 1, s[1][1])
    # ---- the cloud over the park (four dark slabs)
    L.storm_deck()
    # ---- 2: minus signs under the cloud, plus signs out of the ground
    rnd = random.Random(5)
    f_neg, f_pos, f_tree, f_leo = W("negative", 2), W("positive", 2), W("tree", 2), W("leo", 2)
    for k in range(30):
        o = L.sign(f"Neg{k}", "−", (rnd.uniform(-10, 8), rnd.uniform(0, 5), BASE - 2.2 + rnd.uniform(-0.7, 0.7)), 1.3, L.SKYBLUE, 3.2)
        L.pop_in([o], f_neg - 22 + k, s[4][0])
    for k in range(34):
        a = V((rnd.uniform(-9, 8), rnd.uniform(-0.5, 5), 0.25))
        o = L.sign(f"Pos{k}", "+", a, 0.6, L.RED, 3.0)
        L.pop_in([o], f_pos - 10 + k, s[4][0])
    for k in range(16):
        p = L.trunk_point(L.TREE + V((rnd.uniform(-1.5, 1.5), -2, 0)), 0.3 + 0.35 * k, 0.65 + 0.35 * k)
        o = L.sign(f"PosT{k}", "+", p + V((rnd.uniform(-0.2, 0.2), -0.25, 0)), 0.42, L.RED, 3.0)
        L.pop_in([o], f_tree - 4 + k * 2, s[4][0])
    spot = V((0.9, 0.3, 0))                                  # Leo in the open, before he runs for the tree
    for k in range(10):
        o = L.sign(f"PosL{k}", "+", spot + V((rnd.uniform(-0.3, 0.3), -0.35, 0.1 + 0.17 * k)), 0.13, L.RED, 3.0)
        L.pop_in([o], f_leo - 6 + 2 * k, s[2][1] + 4)
    # ---- people: Leo by the blanket, Maya beside him
    mp = V((2.0, 0.1, 0))
    leo.stand(1, spot, math.radians(18), head=(0, 0, 10))
    L.alive(leo, 4, W("funny", 3) - 12, head=(-4, 0, 8), seed=3)
    maya.stand(1, mp, math.radians(-12), head=(0, 0, -8))
    f_hair = W("hair", 3)
    L.alive(maya, 4, f_hair, head=(0, 0, -6), seed=4)
    maya.P.pose(f_hair + 18, head=(-8, 0, -16))
    maya.reach(f_hair + 4, "r", maya.bone_w("hand_r", f_hair), pole=(-1, 0.5, -0.6))
    maya.reach(f_hair + 26, "r", maya.head_w(f_hair + 18) + V((-0.23, -0.05, -0.12)), pole=(-1, 0.2, -0.6))
    # floating strands: thin hairs rooted on the crown, rising and swaying
    L.sc().frame_set(f_hair + 18)
    hd = maya.head_w(f_hair + 18)
    hm = L.principled("Strand", (0.16, 0.055, 0.025), rough=0.4)
    from shots import mosquito_magnet as mm
    head_b = maya.p.bone("head")
    for k in range(130):
        a = rnd.uniform(0, 6.28)
        r = 0.085 * math.sqrt(rnd.random())
        root = hd + V((r * math.cos(a), 0.025 + r * math.sin(a), 0.175 - r * 0.5))
        ln = rnd.uniform(0.10, 0.30)
        bend = V((math.cos(a) * rnd.uniform(0.5, 1.3) + rnd.uniform(-0.3, 0.3), math.sin(a) * 0.6, 0))
        pts = [V((0, 0, 0)) + V((bend.x * ln * u * u, bend.y * ln * u * u, ln * (u - 0.35 * u * u))) + V((rnd.gauss(0, 0.003), rnd.gauss(0, 0.003), 0)) for u in [j / 9 for j in range(10)]]
        o = L.poly(f"Strand{k}", pts, 0.0006, hm)
        o.location = root
        bpy.context.view_layer.update()
        sw = rnd.uniform(-0.25, 0.25)
        st_ = f_hair + rnd.randint(0, 30)
        ks = [(st_, (0.4, 0, 0)), (st_ + 26, (0, sw, 0)), (st_ + 60, (0.06, -sw * 0.6, 0)), (st_ + 100, (0, sw * 0.7, 0)), (s[3][1] + 10, (0.05, 0, 0))]
        anim.keys(o, "scale", [(st_, (1, 1, 0.05)), (st_ + 24, (1, 1, 1))])
        mm.pin(o, maya.rig, head_b, f_hair + 18)
        anim.keys(o, "rotation_euler", sorted(ks))
        L.windows([o], [(st_, s[4][1])])
    # Leo points and laughs, then looks at his own arm
    f_fun, f_warn = W("funny", 3), W("warnings", 3)
    L.sc().frame_set(f_fun - 10)
    leo.put(f_fun - 12, spot, math.radians(18))
    leo.put(f_fun, spot, math.radians(62))
    leo.P.pose(f_fun, head=(-6, 0, 8), spine_02=(-5, 0, 0))
    leo.reach(f_fun, "l", leo.bone_w("upperarm_l", f_fun) + V((0.44, -0.16, 0.0)), pole=(0, 0.4, -1))
    for k in range(4):                                          # laughing shoulders
        ff = f_fun + 5 + k * 7
        leo.P.pose(ff, spine_02=((-8, -2)[k % 2], 0, 0), head=((-10, -2)[k % 2], 0, 8))
    leo.P.hold(f_warn - 6)
    leo.P.pose(f_warn + 12, head=(26, 0, 16), spine_02=(4, 0, 0))
    leo.reach(f_warn + 12, "l", spot + V((0.30, -0.26, 1.20)), pole=(0.5, 0.4, -1))
    leo.P.hold(s[3][1])
    # Leo's own arm hair standing up
    # ---- 4, 5: the stepped leader
    f4, f5, f6 = W("started", 4), s[5][0], s[6][0]
    vio = L.glow_mat("Leader", (0.42, 0.28, 1.0), 4.5)
    rl = random.Random(17)
    p = V((4.2, -0.6, BASE + 0.6))
    tips = [p]
    span = s[5][1] - 30 - f4
    nstep = 15
    for k in range(nstep):
        ff = f4 + round(span * k / nstep)
        new = []
        for t in tips[:4]:
            q = t + V((rl.uniform(-0.75, 0.75), rl.uniform(-0.3, 0.3), -0.5 * rl.uniform(0.8, 1.15)))
            seg = L.poly(f"Lead{k}_{len(new)}", L.jag(t, q, rl, 0.13, 3), 0.032, vio, taper=False)
            L.windows([seg], [(ff, T + 1)])
            ball = L.ball(f"Tip{k}_{len(new)}", 0.09, q, L.glow_mat("TipM", (0.9, 0.88, 1), 40) if not bpy.data.materials.get("TipM") else bpy.data.materials["TipM"], seg=12)
            L.windows([ball], [(ff, ff + max(4, round(span / nstep)) - 3)])
            new.append(q)
            if rl.random() < 0.34 and len(tips) + len(new) < 8:
                q2 = t + V((rl.uniform(-1.3, 1.3), rl.uniform(-0.3, 0.3), -0.6))
                side = L.poly(f"Fork{k}_{len(new)}", L.jag(t, q2, rl, 0.13, 3), 0.02, vio)
                L.windows([side], [(ff + 1, T + 1)])
                if k > 6:
                    new.append(q2)
        tips = new
        if k == nstep - 1:
            low = min(tips, key=lambda v: v.z)
            print("[lightning] lowest leader tip", tuple(round(v, 1) for v in low), flush=True)
    glow = L.light("LeaderL", (4.2, -1.5, 12), 0, 0.5, (0.65, 0.6, 1.0), kind="POINT", keys=[(1, 0), (f4 - 1, 0), (f4 + 4, 500), (T, 900)])
    anim.keys(glow, "location", [(f4, (4.2, -1.6, 14)), (s[5][1], (3.6, -1.6, 9))])
    # ---- 6: streamers
    tops = {"tree": L.TREE + V((0.3, 0, 10.0)), "lamp": L.LAMP + V((0, 0, 0))}
    lamp = max((o.matrix_world @ V(b)).z for o in bpy.data.objects if o.type == "MESH" and (o.matrix_world.translation - L.LAMP).length < 3 and "amp" in o.name for b in o.bound_box)
    f_t, f_lamp, f_l = W("spark", 6), W("lamp", 6), W("leo", 6)
    ls = L.LEO
    f_run = s[4][0]
    leo.freeze(f_run - 1)
    leo.stand(f_run, ls, math.radians(24), head=(-4, 0, -6))
    L.hold_bowl(leo, bowl, f_run)
    bowl.keyframe_insert("location", frame=f_run)
    anim.set_interpolation(bowl, "CONSTANT", "location")
    b0 = L.BLANKET + V((0, -0.4, 0.1))
    bowl.location = b0
    bowl.keyframe_insert("location", frame=1)
    for nm, a, b, ff, rad in (("StrTree", tops["tree"], tops["tree"] + V((0.3, 0.1, 2.1)), f_t, 0.02),
                              ("StrLamp", V((L.LAMP.x, L.LAMP.y, lamp)), V((L.LAMP.x - 0.25, L.LAMP.y, lamp + 1.1)), f_lamp, 0.012),
                              ("StrLeo", leo.head_w(f_run) + V((0, 0.02, 0.17)), leo.head_w(f_run) + V((0.04, 0, 0.5)), f_l, 0.006)):
        cs = L.bolt(nm, a, b, seed=len(nm) * 7, rough=0.22, radius=rad, branches=5, energy=(160 if rad > 0.015 else 60 if rad > 0.01 else 6), color=L.VIOLET)
        for cu in cs["curves"]:
            cu.data.materials.clear()
            cu.data.materials.append(vio)
        L.grow(cs, ff, ff + 18)
        L.fire(cs, [(ff, T + 1)])
    f_h = W("hands", 6)
    L.alive(leo, f_run + 4, T, head=(-6, 0, -6), seed=12)
    maya.freeze(f_run - 1)
    maya.stand(f_run, L.MAYA, math.radians(-70), head=(-10, 0, 0))
    L.alive(maya, f_run + 4, T, head=(-10, 0, 0), seed=13)
    L.light("FaceA", V((1.0, -2.6, 2.1)), 42, 1.2, (0.85, 0.9, 1.0), aim=V((1.5, 0.2, 1.4)), keys=[(1, 42), (f_run - 1, 42), (f_run, 0)])
    L.light("FaceB", L.LEO + V((0.9, -1.9, 1.9)), 0, 0.9, (0.85, 0.9, 1.0), aim=L.LEO + V((0, 0, 1.5)), keys=[(1, 0), (f_run - 1, 0), (f_run, 26)])

    L.faces(leo, T, squint=[(f_fun, f_warn)], wide=[(f_warn + 8, s[4][0])], seed=5)
    L.faces(maya, T, wide=[(f_warn, s[4][0])], seed=6)
    w.anchor("cloud_in", tuple(c + V((0, -1.0, 1.1))), 0.95)
    w.anchor("hit", tuple(c + V((0, -1.1, 1.3))), 0.55)
    w.anchor("base", (-1, 3, BASE - 1.8), 4.2)
    w.anchor("all", (-0.6, 2, 6.6), 8.0)
    w.anchor("grass", (0.5, 1, 1.4), 2.6)
    w.anchor("tree_mid", (-1.6, 1.4, 3.0), 2.8)
    w.anchor("leo_mid", tuple(spot + V((0, 0, 1.0))), 0.95)
    w.anchor("maya_head", tuple(mp + V((-0.03, 0, 1.72))), 0.3)
    w.anchor("maya_tree", tuple(mp + V((-0.4, 0, 1.35))), 0.75)
    w.anchor("leo_laugh", tuple(spot + V((0.1, 0, 1.4))), 0.55)
    w.anchor("lead_top", (4.0, -0.5, BASE - 1.6), 3.4)
    w.anchor("lead_mid", (3.4, -0.4, BASE - 3.2), 4.2)
    w.anchor("lead_low", (3.0, -0.3, 10.2), 4.4)
    w.anchor("treetop", tuple(tops["tree"] + V((0.2, 0, 0.8))), 2.2)
    w.anchor("lamptop", (L.LAMP.x - 0.1, L.LAMP.y, lamp + 0.3), 1.2)
    w.anchor("leo_top", tuple(L.LEO + V((0, 0, 1.95))), 0.5)
    w.anchor("pair", (1.6, 2, 7.4), 8.0)
