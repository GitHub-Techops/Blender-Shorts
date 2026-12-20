"""lightning ch09 'The Part Nobody Films': nine in ten, then three months later in the garden."""
import math
import random

import bpy
from mathutils import Matrix
from mathutils import Vector as V

from shots import lightning_set as L
from shots import lightning_chg as G

SPOT = V((-0.4, 0.2, 0.0))
LC, MC = V((-0.55, 0.0, 0.0)), V((0.55, 0.1, 0.0))
PIT = V((1.5, 0.5, 0.0))


def meshes(o):
    return [x for x in L.everything(o) if x.type == "MESH"]


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    f2, f3, f4, f5, f6 = (s[i][0] for i in range(2, 7))
    G.garden()
    leo, maya = L.cast(w)
    L.hide_keys(maya.objs(), [(1, True), (f5, False)])
    maya.put(1, (6, 6, 0), 0.0)
    # ---- 2: into the garden with a watering can, and no idea why
    f_rem, f_sl, f_loud, f_burn = W("remember", 2), W("sleep", 2), W("loud", 2), W("burn", 2)
    start = SPOT + V((-3.4, 0.5, 0))
    f_in = f_rem - 4
    leo.walk(f2 - 10, f_in, start, SPOT)
    leo.put(f_in + 12, SPOT, math.radians(14))
    leo.relaxed(f_in + 12, head=(8, 0, -10))
    L.sc().frame_set(f_in + 12)
    can = L.polyprop("watering_can_metal_01", "Can", (0, 0, 0), size=0.34)
    mn, mx = L.yw.bounds(meshes(can))
    can.location += leo.bone_w("hand_r") + V((-0.02, -0.02, -0.09)) - V(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mx.z - 0.02))
    bpy.context.view_layer.update()
    L.mm.pin(can, leo.rig, leo.p.bone("hand_r"), f_in + 12)
    leo.curl(f2 - 10, "r", 60)
    f_fl = f_loud + 8
    leo.P.pose(f_rem + 14, head=(4, 0, 30))
    leo.P.pose(f_rem + 30, head=(6, 0, -28))
    f_rub = f_sl - 4
    leo.P.hold(f_rub - 8)
    leo.P.pose(f_rub + 6, head=(16, 0, 0))
    face = leo.bone_w("head", f_rub + 6) + V((0.03, -0.15, 0.06))
    for k in range(4):                                           # rubs his eyes
        leo.reach(f_rub + 6 + 6 * k, "l", face + V((0.02 * (-1) ** k, -0.02, 0.0)), pole=(0.8, 0.1, -0.7))
    leo.P.hold(f_fl - 4)
    leo.put(f_fl - 4, SPOT, math.radians(14))
    leo.P.pose(f_fl + 3, head=(22, 0, -18), spine_02=(14, 0, 8), upperleg_l=(-14, 0, 0), upperleg_r=(-14, 0, 0), lowerleg_l=(26, 0, 0),
               lowerleg_r=(26, 0, 0), **leo.ear("l"))
    leo.put(f_fl + 3, SPOT, math.radians(14), dz=-0.05)
    fall = L.polyprop("watering_can_metal_01", "Can2", (0, 0, 0), size=0.34)        # dropped at the bang
    base = V(fall.location)
    L.sc().frame_set(f_fl + 1)
    at = leo.bone_w("hand_r") + V((-0.04, -0.04, -0.38))
    for f, p, r in ((f_fl + 2, at, 0.0), (f_fl + 9, V((at.x - 0.08, at.y - 0.06, 0.10)), 1.2), (f_fl + 13, V((at.x - 0.12, at.y - 0.08, 0.13)), 1.45),
                    (f_fl + 17, V((at.x - 0.14, at.y - 0.09, 0.10)), 1.5)):
        fall.location = base + p
        fall.keyframe_insert("location", frame=f)
        fall.rotation_euler[1] = r
        fall.keyframe_insert("rotation_euler", frame=f)
    L.windows(L.everything(can), [(f2, f_fl + 2)])
    L.windows(L.everything(fall), [(f_fl + 2, f3)])
    f_h = f_burn - 8
    leo.P.hold(f_h - 8)
    leo.put(f_h - 8, SPOT, math.radians(14), dz=-0.05)
    leo.put(f_h + 4, SPOT, math.radians(6))
    leo.relaxed(f_h + 4, head=(26, 0, 0), spine=(4, 0, 0))
    ch = leo.bone_w("spine_03", f_h + 4)
    for sd, sx in (("l", 1), ("r", -1)):
        for f in (f_h + 4, f3 - 1):
            leo.reach(f, sd, ch + V((sx * 0.12, -0.30, -0.02)), pole=(sx * 0.8, 0.2, -1))
            leo.curl(f, sd, 10)
    hot = L.glow_mat("Burn", (1.0, 0.13, 0.03), 2.0, 0.85)
    L.sc().frame_set(f_h + 5)
    lines = []
    for sd in "lr":
        wr, el = leo.bone_w(f"hand_{sd}"), leo.bone_w(f"lowerarm_{sd}")
        for fi in L.FINGERS + ("thumb",):
            try:
                j = [leo.bone_w(f"{fi}_0{k}_{sd}") for k in (1, 2, 3)]
            except (KeyError, AttributeError, StopIteration):
                continue
            lines.append(L.poly(f"Hot{sd}{fi}", [x + V((0, -0.026, 0.030)) for x in (el.lerp(wr, 0.7), wr, *j)], 0.0045, hot))
    print(f"[lightning] burning lines: {len(lines)}", flush=True)
    if lines:
        L.windows(lines, [(f_burn, f_burn + 3), (f_burn + 5, f_burn + 8), (f_burn + 10, f3)])
    # ---- 4: the neighbour asks about powers
    f_pow = W("powers", 4)
    leo.put(f4 - 1, SPOT, math.radians(6))
    leo.stand(f4, SPOT, math.radians(10), head=(2, 0, 0))
    L.alive(leo, f4 + 2, f_pow - 14, head=(2, 0, -16), seed=3)
    n_at = SPOT + V((-0.85, -0.1, 0))
    nb = L.Person("mike", n_at, 1.78)
    L.hide_keys(nb.objs(), [(1, True), (f4, False), (f5, True)])
    nb.stand(f4, n_at, math.radians(62), head=(0, 0, 0))
    nc = nb.bone_w("spine_02", f4)                                # so lucky: open hands, low, in front of the belly
    R = Matrix.Rotation(math.radians(62), 3, "Z")
    for k, f in enumerate(range(f4 + 2, f_pow - 12, 13)):
        up_ = 0.07 if k % 2 else 0.0
        for sd, sx in (("l", 1), ("r", -1)):
            nb.reach(f, sd, nc + R @ V((sx * (0.20 + up_ * 0.6), -0.28, 0.02 + up_)), pole=(sx * 0.6, 0.6, -1))
            nb.curl(f, sd, 12)
        nb.P.pose(f, head=(3 * (-1) ** k, 0, 4 * (-1) ** k))
    nb.P.hold(f_pow - 12)
    nb.P.pose(f_pow, head=(6, 0, 0), spine_02=(16, 0, 0), **nb.arms_down())
    nb.P.pose(f5, head=(4, 0, 8), spine_02=(18, 0, 0))
    leo.P.hold(f_pow - 2)
    leo.P.pose(f_pow + 10, head=(6, 0, 40), spine_02=(0, 0, 12))
    sh = leo.bone_w("upperarm_l", f_pow + 10)
    d = (PIT + V((-0.15, -0.1, 0.5)) - sh).normalized()
    leo.reach(f_pow + 10, "l", sh + d * 0.52, pole=(0.3, 0.3, -1))
    for fi in L.FINGERS[1:]:
        for k in (1, 2, 3):
            try:
                leo.P.pose(f_pow + 10, **{f"{fi}_0{k}_l": (0, 60, 0)})
            except KeyError:
                pass
    leo.P.hold(f5 - 1)
    pit = L.polyprop("stone_fire_pit", "Pit", tuple(PIT), size=0.95)
    L.windows(L.everything(pit), [(f4, f5)])
    # ---- 5: Maya sits down next to him and says nothing
    _, m1 = G.chair(LC, 8, "ChairA")
    _, m2 = G.chair(MC, -8, "ChairB")
    h = 0.43                                                     # measured in ch08
    L.windows(list(m1) + list(m2), [(f5, T + 1)])
    ya, yb = math.radians(8), math.radians(-8)
    f_might = W("might", 5)

    def lap_hands(p, f):
        for sd, sx in (("l", 1), ("r", -1)):
            k = p.bone_w(f"upperleg_{sd}", f).lerp(p.bone_w(f"lowerleg_{sd}", f), 0.62)
            p.reach(f, sd, k + V((0, 0, 0.11)), pole=(sx * 0.7, 1, -0.6))
            p.curl(f, sd, 14)
    leo.put(f5 - 1, SPOT, math.radians(10))
    leo.sit(f5, LC + V((0, 0.05, 0)), ya, seat=h - 0.02, chair=True, spine=(4, 0, 0), head=(14, 0, -6))
    lap_hands(leo, f5)
    L.alive(leo, f5 + 4, f_might - 4, head=(14, 0, -6), spine=(4, 0, 0), seed=6)
    f_sit = f5 + 56
    maya.walk(f5, f_sit - 14, MC + V((2.6, -0.55, 0)), MC + V((0.0, -0.42, 0)))
    maya.put(f_sit - 6, MC + V((0, -0.36, 0)), yb)
    maya.relaxed(f_sit - 6, head=(6, 0, -8), spine=(4, 0, 0))
    maya.sit(f_sit + 8, MC + V((0, 0.05, 0)), yb, seat=h - 0.02, chair=True, spine=(3, 0, 0), head=(4, 0, -20))
    lap_hands(maya, f_sit + 8)
    L.alive(maya, f_sit + 12, f6 + 40, head=(4, 0, -18), spine=(3, 0, 0), seed=7)
    leo.P.pose(f_might + 10, head=(4, 0, 22))
    # ---- 6: the list
    f_list, f_item = W("list", 6), W("item", 6)
    leo.P.hold(f6 - 1)
    tb = L.polyprop("wooden_table_02", "Table", LC + V((0, -0.78, 0)), size=1.1)
    mn, mx = L.yw.bounds(meshes(tb))
    k = 0.66 / (mx.z - mn.z)
    tb.scale = tuple(v * k for v in tb.scale)
    bpy.context.view_layer.update()
    mn, mx = L.yw.bounds(meshes(tb))
    tb.location += V((LC.x - (mn.x + mx.x) / 2, LC.y - 0.42 - mx.y, -mn.z))
    bpy.context.view_layer.update()
    mn, mx = L.yw.bounds(meshes(tb))
    page = V((LC.x + 0.02, mx.y - 0.14, mx.z + 0.002))
    nbk = G.notebook(page, yaw=math.radians(180 + 8))
    L.windows(L.everything(tb) + L.everything(nbk), [(f6, T + 1)])
    for k, f in enumerate(range(f6, f_item - 6, 7)):              # writes
        leo.P.pose(f, head=(28, 0, 2), spine_02=(14, 0, 0))
        leo.reach(f, "r", page + V((-0.10 + 0.012 * (k % 4), 0.08, 0.075 + 0.004 * (k % 2))), pole=(-0.9, 0.6, -0.3))
        leo.curl(f, "r", 40)
    leo.P.hold(f_item - 4)
    leo.P.pose(f_item + 14, head=(12, 0, 18), spine_02=(6, 0, 0))
    leo.reach(f_item + 14, "r", page + V((-0.24, 0.10, 0.07)), pole=(-0.9, 0.6, -0.3))
    maya.P.hold(f_list)
    maya.P.pose(f_list + 14, head=(14, 0, -34), spine_02=(8, 0, -8))
    L.faces(leo, T, closed=[(f_rub + 4, f_rub + 26), (f_fl, f_fl + 12)], squint=[(f2, f_rub)], wide=[(f_fl + 14, f3)], seed=31)
    L.faces(maya, T, seed=32)
    L.faces(nb, T, wide=[(f_pow - 4, f5)], seed=33)
    L.light("Fill9", (0.2, -3.6, 2.2), 70, 2.2, (1, 0.96, 0.9), aim=(0.1, 0, 1.0))

    # ================= stage 0: ten people
    c = L.stage(0, r=14.0, key=230)
    L.cyl("Floor10", 4.6, 0.04, c + V((0, 0.4, -0.02)), (0, 0, 1), L.principled("FloorM", (0.20, 0.36, 0.58), rough=0.6), verts=96)
    a, b_ = G.baked(leo, f4), G.baked(maya, f_sit - 6)
    clay = L.principled("Clay", (0.06, 0.20, 0.55), rough=0.55)
    grey = L.principled("ClayOff", (0.13, 0.14, 0.18), rough=0.7)
    me = c
    for k in range(10):
        row, col = divmod(k, 5)
        p = c + V(((col - 2) * 0.95 + (0.45 if row else 0), 0.95 * row - 0.2, 0.0))
        if k == 2:
            G.stamp(a, "TenLeo", p)
            me = p
        elif k == 8:
            G.stamp(a, "TenDown", c + V((0.35, -1.15, 0.13)), yaw=math.radians(90), mat=grey, lying=True)
        else:
            G.stamp(b_ if k % 2 else a, f"Ten{k}", p, yaw=0.15 * (2 - col), mat=clay)
    # ================= stage 1: a healthy brain, unreliable signals
    c1 = L.stage(1, r=9.0, key=420)
    g = L.Figure(w.script["roster"]["male"], c1, 1.82, name="ScanGlass")
    g.stand(1, c1, 0.0)
    org = g.organs(1)
    g.nerves(1, strength=0.55)
    br, _bm = org["brain"]
    bp = br.matrix_world.translation.copy()
    scan = L.glow_mat("Scan", (0.25, 1.0, 0.55), 1.1, 0.45)
    ring = L.sr.tube("ScanRing", [V((0.15 * math.cos(q), 0.15 * math.sin(q), 0)) for q in [k * math.pi / 32 for k in range(65)]], 0.004, scan)
    for f, z in ((f3, 0.14), (f3 + 22, -0.14), (f3 + 44, 0.14)):
        ring.location = bp + V((0, 0, z))
        ring.keyframe_insert("location", frame=f)
    f_norm, f_sig = W("normal", 3), W("trouble", 3)
    L.windows([ring], [(f3, f_sig)])
    L.pop_in(L.label("Normal", "NORMAL", bp + V((0.28, -0.05, 0.05)), 0.05, plate=(0.1, 0.7, 0.25), ink=(1, 1, 1)), f_norm, f_sig)
    path = g.chain(("neck", "upperarm_r", "lowerarm_r", "hand_r"), 1)
    mat = L.glow_mat("Sig", (1.0, 0.9, 0.35), 8)
    lost = L.glow_mat("SigLost", (1.0, 0.1, 0.05), 3)
    rnd = random.Random(8)
    lens = [0.0]
    for p, q in zip(path, path[1:]):
        lens.append(lens[-1] + (q - p).length)

    def on(u):
        dd = u * lens[-1]
        for i in range(len(path) - 1):
            if dd <= lens[i + 1]:
                return path[i].lerp(path[i + 1], (dd - lens[i]) / (lens[i + 1] - lens[i]))
        return path[-1]
    for k in range(13):
        f, u, die = f_sig - 8 + k * 11, 0.0, (rnd.uniform(0.35, 0.75) if k % 3 == 1 else 2)
        fr, vals, f_s = [], [], f
        while u < 1 and u < die and f < f4:
            fr.append(f)
            vals.append(tuple(on(u) + V((0, -0.012, 0))))
            u += 0.034 * (0.12 if math.sin(f * 0.5 + k * 1.7) > 0.45 else 1.0)       # it stutters
            f += 1
        if len(fr) < 3:
            continue
        o = L.ball(f"Sig{k}", 0.0085, (0, 0, 0), lost if die < 1 else mat, seg=14)
        L.mm.write_keys(o, "location", fr, vals)
        L.windows([o], [(f_s, fr[-1] + (6 if die < 1 else 1))])
        o.visible_shadow = False

    w.anchor("ten", tuple(c + V((0.2, 0.0, 0.8))), 1.75)
    w.anchor("ten_leo", tuple(me + V((0, 0, 1.3))), 0.5)
    w.anchor("walk", tuple(SPOT + V((-0.9, 0, 0.95))), 1.15)
    w.anchor("leo_mid", tuple(SPOT + V((0, 0, 1.15))), 0.72)
    w.anchor("leo_face", tuple(SPOT + V((0, -0.08, 1.62))), 0.24)
    w.anchor("hands", tuple(ch + V((0, -0.30, 0.02))), 0.26)
    w.anchor("brain", tuple(bp + V((0.06, 0, 0))), 0.2)
    w.anchor("arm", tuple(path[2] + V((0.05, 0, 0.12))), 0.34)
    w.anchor("party", tuple(SPOT + V((-0.35, 0, 1.25))), 0.62)
    w.anchor("pointing", tuple(SPOT + V((0.75, 0.1, 0.95))), 0.95)
    w.anchor("pair", tuple((LC + MC) / 2 + V((0, 0, 0.9))), 0.85)
    w.anchor("sit_face", tuple(LC + V((0, 0, 1.18))), 0.3)
    w.anchor("page", tuple(page + V((0, 0, 0.01))), 0.13)
    w.anchor("page_top", tuple(page + V((0, -0.055, 0.01))), 0.055)
    w.anchor("table", tuple(LC + V((0.3, -0.2, 0.95))), 0.6)
