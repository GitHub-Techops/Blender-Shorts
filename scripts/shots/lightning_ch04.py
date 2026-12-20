"""lightning ch04 'Under The Tree': the leader picks the tree; a tree is a terrible wire; the side flash."""
import math
import random

import bpy
from mathutils import Vector as V

from lib import anim
from shots import lightning_set as L
from shots import lightning_ch01 as c1


def steam(name, at, f0, rnd, mat, n=9):
    """A short jet of steam puffs from the bark."""
    for k in range(n):
        o = L.ball(f"{name}{k}", 0.05, at, mat, seg=20)
        o.visible_shadow = False
        ff = f0 + k * 3
        d = V((rnd.uniform(-0.5, 0.5), rnd.uniform(-1.0, -0.4), rnd.uniform(0.1, 0.6))) * 0.8
        anim.keys(o, "location", [(ff, at), (ff + 22, at + d * 0.75), (ff + 60, at + d * 1.1 + V((0, 0, 0.35)))])
        anim.keys(o, "scale", [(ff, (0.3,) * 3), (ff + 22, (rnd.uniform(1.4, 3.2),) * 3), (ff + 60, (0.2,) * 3)])
        L.windows([o], [(ff, ff + 60)])


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    L.park([(1, 1.0), (T, 1.0)])
    f_froz = W("moment", 6) - 2
    L.rain(T, speed=lambda f: 0.36 if f < s[4][0] else 0.05 if f < s[6][0] else max(0.0, 0.05 * (f_froz - f) / 60))
    L.storm_deck()
    leo, maya = L.cast(w)
    bowl = L.salad_bowl()
    yaw = math.radians(24)
    c1.frozen_pair(leo, maya, bowl, 1)
    f2, f3 = s[2][0], s[3][0]
    L.alive(leo, 4, f2 - 2, head=(2, 0, -14), spine=(3, 0, 0), seed=1)
    # ---- 2: he jogs in from the blanket with the bowl
    a, b = L.LEO + V((4.1, -0.9, 0)), L.LEO + V((0.15, -0.12, 0))
    f_in = W("almost", 2)
    bowl.keyframe_insert("location", frame=f2 - 1)
    leo.freeze(f2 - 1)
    maya.freeze(f2 - 1)
    maya.stand(f2, L.BLANKET + V((2.6, 0.6, 0)), math.radians(-60))
    maya.freeze(s[4][0] - 1)
    leo.walk(f2, f_in, a, b, step=7, swing=34)
    L.carry(leo, bowl, f2, f_in, step=3)
    leo.stand(f_in + 10, L.LEO, yaw, head=(-4, 0, 6))
    L.carry(leo, bowl, f_in + 3, f_in + 10, step=3)
    for f in range(f_in + 12, f3 + 12, 24):                      # proud of his dry shirt
        leo.P.pose(f, head=(6 if (f // 24) % 2 else -6, 0, 8), spine_02=(-3, 0, 0))
        L.hold_bowl(leo, bowl, f)
    # ---- 3: one hand pats the trunk, the bowl rests on the other arm
    f_roof = W("roof", 3)
    bark = L.trunk_point(L.LEO + V((-0.6, 0.1, 1.5)), 1.38, 1.6, left_of=L.LEO.x - 0.25)
    L.hold_bowl(leo, bowl, f_roof - 16)
    keep_l = bowl.location + V((-0.02, 0.05, -0.02))
    for k in range(5):
        f = f_roof - 4 + k * 8
        leo.P.pose(f, head=(-2, 0, -38), spine_02=(0, 0, -6))
        leo.reach(f, "r", bark + V((0.14, -0.1, 0.0)) + (V((0.08, -0.06, 0)) if k % 2 else V((0, 0, 0))), pole=(-0.5, 1, -0.7))
        leo.reach(f, "l", keep_l + V((0.0, 0.11, -0.03)), pole=(0.5, 1, -0.5))
        leo.curl(f, "r", 4)
    bowl.keyframe_insert("location", frame=f_roof + 40)
    f_tall = W("tallest", 3)
    leo.P.pose(f_tall + 10, head=(-34, 0, -10), spine_02=(-3, 0, 0))
    leo.P.hold(s[3][1] - 8)
    c1.frozen_pair(leo, maya, bowl, s[4][0] + 8)
    c1.frozen_pair(leo, maya, bowl, T)
    # ---- 1: the leader reaches the treetop
    vio = L.glow_mat("Leader", (0.42, 0.28, 1.0), 4.5)
    f_it = W("tree", 1)
    lead = L.bolt("Lead", L.TREE + V((1.8, -2, 16)), L.TREE + V((0.2, -0.1, 10.9)), seed=5, radius=0.03, branches=12, energy=900, rough=0.1,
                  color=L.VIOLET)
    for c in lead["curves"]:
        c.data.materials[0] = vio
    L.grow(lead, 1, f_it)
    L.fire(lead, [(1, f_it + 30)])
    stream = L.bolt("Str", L.TREE + V((0.2, -0.1, 10.2)), L.TREE + V((0.25, 0, 11.6)), seed=15, radius=0.018, rough=0.22, branches=5, energy=200, color=L.VIOLET)
    for c in stream["curves"]:
        c.data.materials[0] = vio
    L.fire(stream, [(1, f_it + 30)])
    L.flash([f_it + 1], at=(-1, -6, 12), energy=6000)
    # ---- 4: current down the trunk, steam, bark strips
    f_cur, f_boil, f_bark = W("current", 4), W("boiling", 4), W("bark", 4)
    path = L.trunk_path()[::-1]
    down = L.bolt("Down", path[0], path[-1], seed=8, radius=0.012, branches=6, energy=170, path=path)
    L.grow(down, f_cur, f_cur + 34)
    L.fire(down, [(f_cur, T + 1)])
    main = c1.main_bolt()
    L.fire(main, [(f_cur - 4, T + 1)])
    rnd = random.Random(6)
    sm = bpy.data.materials.new("Steam")
    sm.use_nodes = True
    nt = sm.node_tree
    tr, df, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    lw, inv = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMapRange")
    lw.inputs["Blend"].default_value = 0.5
    inv.inputs["To Min"].default_value, inv.inputs["To Max"].default_value = 0.07, 0.0
    df.inputs["Color"].default_value, df.inputs["Strength"].default_value = (0.93, 0.95, 1, 1), 0.8
    nt.links.new(lw.outputs["Facing"], inv.inputs["Value"])
    nt.links.new(inv.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(df.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    for k in range(13):
        p = path[-1 - (1 + k) * max(1, len(path) // 15)] if (1 + k) * max(1, len(path) // 15) < len(path) else path[0]
        steam(f"Steam{k}_", p.copy(), f_boil + k * 3, rnd, sm)
    trunk_m = L.principled("BarkOut", (0.17, 0.105, 0.06), rough=0.95)
    wood = L.principled("RawWood", (0.72, 0.5, 0.27), rough=0.7)
    for k in range(34):                                          # strips of real bark material, pale inside
        p = path[rnd.randrange(len(path) // 4, len(path))] + V((rnd.uniform(-0.12, 0.12), 0, rnd.uniform(-0.1, 0.1)))
        ln, wd = rnd.uniform(0.12, 0.42), rnd.uniform(0.025, 0.06)
        vs, fs = [], []
        for j in range(7):
            u = j / 6
            bow = 0.05 * math.sin(math.pi * u) + rnd.uniform(-0.006, 0.006)
            q = wd * (0.5 + 0.5 * math.sin(math.pi * min(1, max(0.08, u)))) * rnd.uniform(0.8, 1.1)
            vs += [(-q, bow, ln * (u - 0.5)), (q, bow, ln * (u - 0.5))]
        for j in range(6):
            fs.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
        me = bpy.data.meshes.new(f"Bark{k}")
        me.from_pydata(vs, [], fs)
        uv = me.uv_layers.new()
        for lp in me.loops:
            v = me.vertices[lp.vertex_index].co
            uv.data[lp.index].uv = (0.3 + v.x * 2 + 0.01 * k, 0.3 + v.z)
        me.materials.append(trunk_m)
        me.materials.append(wood)
        o = bpy.data.objects.new(f"Bark{k}", me)
        bpy.context.scene.collection.objects.link(o)
        so = o.modifiers.new("S", "SOLIDIFY")
        so.thickness, so.material_offset, so.material_offset_rim = 0.018, 1, 1
        v = V((rnd.uniform(-1.4, 1.1), rnd.uniform(-2.4, -0.9), rnd.uniform(0.2, 1.4)))
        ks, ro = [], []
        f_end = s[4][1] + 6
        for j, ff in enumerate(range(f_bark, f_end + 1, 6)):
            t = (ff - f_bark) / 24 * 0.62                        # slow motion
            ks.append((ff, p + v * t + V((0, 0, -2.2 * t * t))))
            ro.append((ff, tuple(math.radians(x) * t for x in (v.x * 160, v.y * 90, v.z * 70))))
        anim.keys(o, "location", ks)
        anim.keys(o, "rotation_euler", ro)
        L.windows([o], [(f_bark, f_end)])
    L.flash([f_bark], at=(-2.5, -3, 3), energy=500)
    # ---- 5: Leo is mostly salt water
    f_bet, f_bowl = W("better", 5), s[6][0]
    g = L.Figure(w.script["roster"]["male"], (0, 0, 0), 1.82, tint=(0.02, 0.28, 0.85), edge=1.3, opacity=0.7, name="Water")
    g.stand(1, L.LEO, yaw, head=(2, 0, -14), spine=(3, 0, 0), upperleg_l=(-9, 0, 4), lowerleg_l=(12, 0, 0), upperleg_r=(3, 0, -4))
    keep_at = bowl.location.copy()
    L.hold_bowl(g, bowl, 1)
    for fc in list(anim.fcurves(bowl, "location")):                # the figure's pose must not move the real bowl
        for kp in list(fc.keyframe_points):
            if kp.co.x == 1:
                kp.co.y = keep_at[fc.array_index]
    wm = L.glow_mat("Bubble", (0.75, 0.92, 1.0), 1.3, 0.75)
    for k in range(46):                                           # bubbles rising inside the water body
        bone, r = (("spine_02", 0.11), ("spine_01", 0.11), ("spine_03", 0.12), ("upperleg_l", 0.05), ("upperleg_r", 0.05), ("head", 0.05))[k % 6]
        p = g.bone_w(bone, 1) + V((rnd.uniform(-r, r), rnd.uniform(-0.05, 0.02), rnd.uniform(-0.18, 0.1)))
        o = L.ball(f"Bub{k}", rnd.uniform(0.004, 0.012), p, wm, seg=12)
        L.drift(o, f_bet, f_bowl, (rnd.uniform(-0.02, 0.02), 0, rnd.uniform(0.08, 0.22)))
        L.windows([o], [(f_bet, f_bowl)])
    L.windows(g.objs(), [(f_bet, f_bowl)])
    L.hide_keys(leo.objs(), [(1, False), (f_bet, True), (f_bowl, False)])
    # ---- 6: the jump
    f_j = W("jumps", 6)
    side = c1.side_flash()
    L.grow(side, f_j - 4, f_j + 10)
    L.fire(side, [(f_j - 4, T + 1)])
    L.light("FaceLeo", L.LEO + V((0.9, -1.9, 1.9)), 26, 0.9, (0.85, 0.9, 1.0), aim=L.LEO + V((0, 0, 1.5)))

    L.faces(leo, T, wide=[(s[4][0], T)], seed=7)
    L.faces(maya, T, seed=8)
    w.anchor("treetop", tuple(L.TREE + V((0.6, 0, 12.2))), 3.4)
    w.anchor("trunk_mid", tuple(L.TREE + V((-0.1, -0.2, 2.2))), 1.5)
    w.anchor("trunk_low", tuple(L.TREE + V((0.05, -0.3, 1.1))), 1.0)
    w.anchor("leo_mid", tuple(L.LEO + V((-0.1, 0, 1.2))), 0.72)
    w.anchor("leo_water", tuple(L.LEO + V((0, 0, 1.15))), 0.8)
    w.anchor("leo_face", tuple(leo.head_w(f_roof) + V((-0.1, 0, 0.03))), 0.3)
    w.anchor("leo_proud", tuple(L.LEO + V((0, 0, 1.45))), 0.5)
    run = lambda f: leo.p.root.matrix_world.translation * 1.0      # noqa: E731
    w.anchor("run", lambda f: (L.sc().frame_set(f), V((run(f).x, run(f).y, 1.1)))[1], 1.0)
    w.anchor("tree_all", (-1.8, 1.5, 6.0), 6.4)
    w.anchor("gap", tuple(L.LEO + V((-0.35, 0.0, 1.45))), 0.62)
    w.anchor("bowl", tuple(keep_at + V((0, 0, 0.08))), 0.2)
    w.anchor("shoulder", tuple(L.LEO + V((-0.2, -0.1, 1.48))), 0.3)
    w.anchor("arc", tuple(L.LEO + V((-0.32, 0.1, 1.62))), 0.4)
