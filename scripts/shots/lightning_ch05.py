"""lightning ch05 'The First Second': flashover, nerves, muscles, the heart stops, thunder, current in the ground."""
import math
import random

import bpy
from mathutils import Vector as V

from lib import anim
from shots import lightning_set as L
from shots import lightning_ch01 as c1


def ecg(c, f0, f_stop, f1, beats, name="Ecg"):
    """A heart-monitor line drawn from left to right: beats, then flat. Lies in the plane facing -Y at c."""
    mat = L.glow_mat(name + "M", (0.15, 1.0, 0.35), 2.2)
    W_ = 2.6
    pts = []
    n = 420
    for i in range(n + 1):
        f = f0 + (f1 - f0) * i / n
        z = 0.0
        for b in beats:
            t = (f - b) / 24
            z += 0.05 * math.exp(-((t + 0.17) / 0.04) ** 2) - 0.07 * math.exp(-((t + 0.03) / 0.012) ** 2) \
                + 0.42 * math.exp(-(t / 0.016) ** 2) - 0.12 * math.exp(-((t - 0.035) / 0.014) ** 2) + 0.08 * math.exp(-((t - 0.25) / 0.06) ** 2)
        pts.append(c + V((-W_ / 2 + W_ * i / n, 0, z)))
    o = L.poly(name, pts, 0.011, mat, taper=False)
    for f, v in ((f0, 0.0), (f1, 1.0)):
        o.data.bevel_factor_end = v
        o.data.keyframe_insert("bevel_factor_end", frame=f)
    anim.set_interpolation(o.data, "LINEAR")
    L.windows([o], [(f0, f1 + 1)])
    return o


def eardrum(i, f_hit, f_tear):
    """Ear canal cut open: skin tunnel, the drum at its end; a pressure front makes it ripple and tear."""
    c = L.stage(i, r=7.0, key=380)
    skin = L.principled("CanalSkin", (0.80, 0.42, 0.32), rough=0.45, coat=0.3)
    skin.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.35
    rnd = random.Random(2)
    # tunnel: open half pipe along X, wavy wall
    vs, fs = [], []
    nx, na = 60, 40
    for a in range(nx + 1):
        x = -1.6 + 2.2 * a / nx
        for b in range(na + 1):
            t = math.radians(-25 + 230 * b / na)
            r = 0.5 + 0.05 * math.sin(3 * x + 1) + 0.02 * math.sin(7 * t + 5 * x) + (0.35 * max(0, -x - 1.2) ** 1.3 if x < -1.2 else 0)
            for k, off in ((0, 0.0), (1, 0.28)):
                pass
            vs.append((x, (r) * math.cos(t), 1.1 + r * math.sin(t) * 0.92))
    for a in range(nx):
        for b in range(na):
            q = a * (na + 1) + b
            fs.append((q, q + 1, q + na + 2, q + na + 1))
    me = bpy.data.meshes.new("Canal")
    me.from_pydata([(x, -y * 0.0 + (z - 1.1) * 0.0 + y, z) for x, y, z in vs], [], fs)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(skin)
    o = bpy.data.objects.new("Canal", me)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(-90), 0, 0)               # opening toward the camera
    o.location = c + V((0, -1.1, 1.1))
    so = o.modifiers.new("S", "SOLIDIFY")
    so.thickness = 0.14
    so.offset = 1
    # the drum: a thin disc across the tunnel's end, with shape keys for ripple and tear
    import bmesh
    bm = bmesh.new()
    rings, seg = 18, 64
    grid = [[bm.verts.new((0, 0.5 * r / rings * math.cos(2 * math.pi * s / seg), 0.47 * r / rings * math.sin(2 * math.pi * s / seg))) for s in range(seg)]
            for r in range(1, rings + 1)]
    tear = {12, 13, 44, 45, 28, 29, 60, 61}
    mid = bm.verts.new((0, 0, 0))
    for s in range(seg):
        bm.faces.new((mid, grid[0][s], grid[0][(s + 1) % seg]))
        for r in range(rings - 1):
            bm.faces.new((grid[r][s], grid[r + 1][s], grid[r + 1][(s + 1) % seg], grid[r][(s + 1) % seg]))
    dm = bpy.data.meshes.new("Drum")
    bm.to_mesh(dm)
    bm.free()
    for p in dm.polygons:
        p.use_smooth = True
    m = L.principled("DrumM", (0.93, 0.80, 0.70), rough=0.3, coat=0.4)
    m.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.5
    dm.materials.append(m)
    d = bpy.data.objects.new("Drum", dm)
    bpy.context.scene.collection.objects.link(d)
    d.location = c + V((0.45, 0.0, 1.1))
    d.rotation_euler = (0, 0, math.radians(38))                 # turned a little so its face is seen
    d.shape_key_add(name="Basis")
    for nm, fn in (("Bulge", lambda q: 0.16 * (1 - (q / 0.5) ** 2)), ("Wave", lambda q: 0.07 * math.cos(q * 26) * (1 - (q / 0.5) ** 2))):
        k = d.shape_key_add(name=nm)
        for v, b in zip(k.data, d.data.vertices):
            q = math.hypot(b.co.y, b.co.z)
            v.co.x = b.co.x + fn(q)
    kb = d.data.shape_keys.key_blocks
    for f, v in ((f_hit - 1, 0.0), (f_hit + 3, 1.0), (f_hit + 8, -0.5), (f_hit + 13, 0.8), (f_tear, 1.2), (f_tear + 6, 0.2)):
        kb["Bulge"].value = v
        kb["Bulge"].slider_min = -2
        kb["Bulge"].slider_max = 2
        kb["Bulge"].value = v
        kb["Bulge"].keyframe_insert("value", frame=f)
    for j, f in enumerate(range(f_hit, f_tear + 20, 3)):
        kb["Wave"].slider_min = -2
        kb["Wave"].value = (1 if j % 2 else -1) * (1.0 if f < f_tear else 0.4)
        kb["Wave"].keyframe_insert("value", frame=f)
    # the tear: a dark ragged opening with a red rim that widens
    dark = L.principled("TearDark", (0.02, 0.004, 0.004), rough=1)
    rim = L.principled("TearRim", (0.6, 0.02, 0.02), rough=0.35)
    for nm, mat, sc_, off in (("Rim", rim, 1.22, 0.0), ("Hole", dark, 1.0, 0.012)):
        pts = []
        rr = random.Random(9)
        for s in range(40):
            a = 2 * math.pi * s / 40
            q = 0.16 * (1 + 0.5 * math.cos(2 * a + 0.5)) * rr.uniform(0.82, 1.15) + 0.03
            pts.append((0, q * 0.62 * math.cos(a), q * math.sin(a) * 1.25))
        hm = bpy.data.meshes.new("Tear" + nm)
        hm.from_pydata(pts, [], [tuple(range(40))])
        hm.materials.append(mat)
        h = bpy.data.objects.new("Tear" + nm, hm)
        bpy.context.scene.collection.objects.link(h)
        h.parent = d
        h.location = (-0.03 - off, 0.02, -0.03)
        anim.keys(h, "scale", [(f_tear, (1, 0.03, 0.1)), (f_tear + 5, (1, 0.9 * sc_, sc_)), (f_tear + 30, (1, 1.1 * sc_, 1.12 * sc_))])
        L.windows([h], [(f_tear, 99999)])
    # the pressure front: curved glassy shells racing down the canal
    sh = L.glow_mat("Front", (0.85, 0.95, 1.0), 1.4, 0.3)
    for k in range(3):
        b = L.cyl(f"Front{k}", 0.46, 0.03, c + V((-2.2, 0, 1.1)), (1, 0, 0), sh, verts=48)
        f = f_hit - 14 + k * 8
        anim.keys(b, "location", [(f, c + V((-2.2, 0, 1.1))), (f + 14, c + V((0.35, 0, 1.1)))])
        anim.set_interpolation(b, "LINEAR", "location")
        L.windows([b], [(f, f + 14)])
        b.visible_shadow = False
    return c


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    L.park([(1, 1.0), (T, 1.0)])
    leo, maya = L.cast(w)
    L.storm_deck()
    bowl = L.salad_bowl()
    yaw = math.radians(24)
    f_run = W("run", 1)
    f_throw = W("throw", 4)
    f7 = s[7][0]
    L.rain(T, speed=lambda f: 0.0 if f < f_run else 0.012 if f < s[2][0] else 0.06 if f < f7 else 0.2)
    c1.frozen_pair(leo, maya, bowl, 1)
    leo.freeze(f_throw - 2)
    maya.freeze(f_throw - 2)
    # ---- 1: connection, a counter in millionths of a second
    side, main, down = c1.side_flash(), c1.main_bolt(), c1.down_trunk()
    f_less = W("less", 1)
    for B in (side, main, down):
        L.fire(B, [(1, s[2][0])], seed=4)
    L.flash([f_run + 2], at=(-1, -5, 4), energy=2600)
    tag = L.LEO + V((0.78, -0.35, 1.72))
    ty = L.cam_yaw((0.35, -1))
    vals = [0, 4, 11, 19, 28, 37, 46, 55, 64, 72, 80, 87, 93]
    step = max(4, (s[2][0] - f_run) // len(vals))
    for k, v in enumerate(vals):
        a = f_run + k * step
        o = L.label(f"Mic{k}", f"{v} millionths of a second", tag, 0.07, yaw=ty)
        L.windows(o, [(a, a + step if k < len(vals) - 1 else s[2][0])])
    # ---- 4: thrown by his own muscles: back and sideways away from the trunk, the bowl flies
    G = L.LEO
    land = L.LEO + V((1.35, -1.25, 0))
    leo.P.pose(f_throw + 3, head=(-24, 0, -10), spine_01=(-14, 0, 0), spine_02=(-16, 0, 0), upperleg_l=(-32, 0, 10), lowerleg_l=(30, 0, 0),
               upperleg_r=(18, 0, -8), lowerleg_r=(44, 0, 0), **leo.off("l", 0.72, 0.35, 0.1), **leo.off("r", 0.75, 0.2, 0.0))
    leo.put(f_throw, G, yaw)
    leo.put(f_throw + 8, G.lerp(land, 0.35) + V((0, 0, 0.28)), yaw - 0.2, pitch=math.radians(-24))
    leo.put(f_throw + 22, G.lerp(land, 0.85) + V((0, 0, 0.16)), math.radians(-70), pitch=math.radians(-70))
    leo.P.pose(f_throw + 22, head=(10, 0, 0), spine_01=(0, 0, 0), spine_02=(4, 0, 0), upperleg_l=(-40, 0, 8), lowerleg_l=(34, 0, 0),
               upperleg_r=(-16, 0, -8), lowerleg_r=(20, 0, 0), **leo.off("l", 0.85, 0.1, -0.1), **leo.off("r", 0.8, 0.2, 0.2))
    leo.lie(f_throw + 32, land, math.radians(-90), head=(0, 0, 14))
    b0 = bowl.location.copy()
    ks, rs = [], []
    for j in range(0, 34):
        t = j / 24 * 0.8
        p = b0 + V((0.7, -1.0, 1.9)) * t + V((0, 0, -4.4 * t * t))
        p.z = max(p.z, 0.12)
        ks.append((f_throw + j, p))
        rs.append((f_throw + j, (min(2.6, 3.0 * t), min(0.9, 1.0 * t), 1.5 * t)))
    bowl.keyframe_insert("location", frame=f_throw - 1)
    anim.keys(bowl, "location", ks)
    anim.keys(bowl, "rotation_euler", [(1, (0, 0, 0)), (f_throw - 1, (0, 0, 0))] + rs)
    rnd = random.Random(4)
    pm = L.principled("PotatoAir", (0.93, 0.74, 0.36), rough=0.35)
    for k in range(16):
        q = rnd.uniform(0.014, 0.022)
        o = L.box(f"Air{k}", (-q, -q * 0.8, -q * 0.75), (q, q * 0.8, q * 0.75), pm, bevel=q * 0.4)
        v = V((rnd.uniform(-0.2, 1.5), rnd.uniform(-1.9, -0.3), rnd.uniform(1.6, 3.0)))
        kk = []
        for j in range(0, 44, 2):
            t = j / 24 * 0.8
            p = b0 + V((0, 0, 0.12)) + v * t + V((0, 0, -4.4 * t * t))
            p.z = max(p.z, 0.05)
            kk.append((f_throw + j, p))
        anim.keys(o, "location", kk)
        anim.keys(o, "rotation_euler", [(f_throw, (0, 0, 0)), (f_throw + 44, (rnd.uniform(3, 9), rnd.uniform(3, 9), 0))])
        L.windows([o], [(f_throw, T + 1)])
    maya.P.pose(f_throw + 10, head=(-8, 0, 12), spine_02=(-6, 0, 0))
    # ---- 7: rings run out to Maya
    f_gr = W("ground", 7)
    L.field(L.TREE + V((0.4, -0.3, 0)), 12.0, [(1, 0), (f_gr - 4, 0), (f_gr + 8, 0.8), (T, 0.85)], f_gr - 4, T)
    d2 = L.bolt("Down2", *[L.trunk_path()[::-1][i] for i in (0, -1)], seed=9, radius=0.012, branches=6, energy=170, path=L.trunk_path()[::-1])
    L.fire(d2, [(s[7][0], f_gr + 14)])
    maya.freeze(f7)
    maya.P.pose(T, head=(16, 0, 10), spine_02=(4, 0, 0))

    # ================= stages
    key = w.script["roster"]["male"]
    c = L.stage(0, r=9.0, key=420)
    g = L.Figure(key, c, 1.82)
    f2, f3, f4, f5 = (s[i][0] for i in (2, 3, 4, 5))
    g.stand(1, c, 0.0, head=(0, 0, 0))
    org = g.organs(1)
    nerv, em, col = g.nerves(1, strength=0.9)
    g.freeze(f2)
    # 2: a sheet of light over the skin: jagged tracks outside the body, shoulder to shoes, and a glowing shell
    f_skim, f_gnd = W("skims", 2), W("ground", 2)
    L.sc().frame_set(1)
    surf = []
    for m in g.p.meshes:
        dg = bpy.context.evaluated_depsgraph_get()
        e = m.evaluated_get(dg)
        mw = e.matrix_world
        surf += [(mw @ v.co, (mw.to_3x3() @ v.normal).normalized()) for v in e.data.vertices]
    surf = [(p, n) for p, n in surf if p.z > c.z - 0.2]
    tracks = []
    for k, (x0, leg) in enumerate(((-0.19, -1), (-0.14, -1), (-0.05, -1), (0.04, 1), (0.12, 1), (-0.17, 1), (0.0, -1), (0.16, 1))):
        pts = []
        for j in range(46):
            z = 1.5 - 1.46 * j / 45
            tx = x0 + (leg * 0.12 - x0) * min(1, j / 24) + rnd.gauss(0, 0.009)
            cand = [(p, n) for p, n in surf if abs(p.z - c.z - z) < 0.03 and n.y < 0.15]
            if not cand:
                continue
            p, n = min(cand, key=lambda q: abs(q[0].x - c.x - tx) + 0.15 * (q[0].y - c.y))
            pts.append(p + n * 0.02)
        tracks.append(pts)
    core = L.glow_mat("SkinArc", (0.88, 0.94, 1.0), 14)
    for k, pts in enumerate(tracks):
        o = L.poly(f"Skim{k}", pts, 0.005, core, taper=False)
        a = f_skim + k * 3
        for rep in range(5):
            b = a + rep * 22
            if b + 18 > f3:
                break
            for f, v in ((b, 0.0), (b + 13, 1.0)):
                o.data.bevel_factor_end = v
                o.data.keyframe_insert("bevel_factor_end", frame=f)
            for f, v in ((b, 0.0), (b + 5, 0.0), (b + 18, 0.98)):
                o.data.bevel_factor_start = v
                o.data.keyframe_insert("bevel_factor_start", frame=f)
        anim.set_interpolation(o.data, "LINEAR")
        L.windows([o], [(a, f3)])
    hit = L.bolt("StHit", c + V((-1.6, 0.5, 2.9)), c + V((-0.2, -0.02, 1.49)), seed=44, radius=0.013, branches=8, energy=60)
    L.fire(hit, [(f2, f3)], seed=8)
    pool = L.light("ShoeGlow", c + V((0, -0.3, 0.12)), 0, 0.3, (0.7, 0.85, 1), kind="POINT", keys=[(f_gnd - 6, 0), (f_gnd, 40), (f3 - 1, 25), (f3, 0)])
    L.keep(pool, L.empty("PoolE", V((0, 0, 0)))) if False else None
    # 3: polite little signals, then the wall
    f_small, f_this = W("small", 3), W("neither", 3)
    path = g.chain(("hand_r", "lowerarm_r", "upperarm_r", "neck", "spine_03", "spine_02", "spine_01"), 1)
    spark = L.glow_mat("Polite", (1.0, 0.95, 0.6), 7)
    L.travel_balls("Sig", path, W("runs", 3) - 12, f_this + 6, 14, 0.011, spark, every=9, dur=70)
    wall = L.bolt("Wall", c + V((-2.2, -0.05, 1.75)), c + V((-0.1, -0.1, 1.42)), seed=61, radius=0.03, branches=14, energy=110, color=L.VIOLET)
    wm = L.glow_mat("WallM", (0.5, 0.32, 1.0), 5)
    for cu in wall["curves"]:
        cu.data.materials.clear()
        cu.data.materials.append(wm)
    L.grow(wall, f_this - 4, f_this + 10)
    L.fire(wall, [(f_this - 4, f4)])
    # 4: every nerve at once, every muscle at once
    f_fire, f_pull = W("fires", 4), W("pulls", 4)
    anim.socket_keys(em, [(1, 0.9), (f_fire - 3, 0.9), (f_fire, 12), (f_fire + 6, 5), (f_fire + 10, 12), (f_pull + 12, 7), (f5 - 1, 7), (f5, 0.8)])
    g.freeze(f_pull - 2)
    g.P.pose(f_pull + 3, head=(-18, 0, 0), spine_01=(-8, 0, 0), spine_02=(-10, 0, 0), **g.off("l", 0.5, 0.42, -0.2, pole=(0.8, 0.3, -1)),
             **g.off("r", 0.5, 0.42, -0.2, pole=(-0.8, 0.3, -1)), upperleg_l=(-10, 0, 8), upperleg_r=(6, 0, -8), lowerleg_l=(16, 0, 0), lowerleg_r=(10, 0, 0))
    L.windows(nerv, [(f2, f_pull - 1)])                       # the net is static: it leaves as the body jerks
    for k in range(6):
        g.put(f_pull + 2 + k * 3, c + V((0.02 * (-1) ** k, 0, 0.02 if k % 2 else 0.05)), 0.0)
    L.windows(g.objs() + [x for e, _ in org.values() for x in L.everything(e)], [(f2, f5)])
    nl = L.light("NerveL", c + V((0, -0.6, 1.3)), 0, 0.5, (1, 0.8, 0.3), kind="POINT", keys=[(f_fire - 3, 0), (f_fire, 60), (f5 - 1, 30), (f5, 0)])
    nl.data.use_shadow = False
    # 5: the heart alone, big, then still
    h0 = L.stage(1, r=8.0, color=(0.42, 0.60, 0.78), key=360)
    heart, hm = L.organ("heart", h0 + V((0, 0, 1.0)), 1.15, name="BigHeart")
    f_same, f_noth, f_flat = W("same", 5, 2), W("nothing", 5), W("flat", 5)
    beats = [f5 + 10 + 20 * k for k in range(20) if f5 + 10 + 20 * k < f_same - 12]
    L.beat(heart, beats, amp=0.06)
    anim.keys(heart, "scale", [(f_same - 2, (1, 1, 1)), (f_same + 4, (0.84, 0.84, 0.86)), (f_noth, (0.85, 0.85, 0.87)), (s[6][0], (0.86, 0.86, 0.88))])
    L.tint_emit(hm, (0.75, 0.6, 1.0), [(1, 0.0), (f_same - 3, 0.0), (f_same, 1.3), (f_same + 10, 0.35), (f_noth, 0.0)])
    arcs = L.bolt("HeartArc", h0 + V((-1.1, -0.35, 1.9)), h0 + V((0.25, -0.5, 0.75)), seed=71, radius=0.010, branches=12, energy=30)
    L.fire(arcs, [(f_same - 3, f_same + 14)])
    ecg(h0 + V((0, -0.75, 0.30)), f5, f_same, s[6][0], beats + [f_same])
    # 6: the shell of air (in the park), then the eardrum
    f_exp, f_tear = W("explodes", 6), W("tear", 6)
    shm = L.xray.xray_skin("Shell", tint=(0.9, 0.96, 1.0), edge_glow=1.0, opacity=0.02, blend=0.12)
    ctr = L.LEO + V((-0.5, 0.2, 1.9))
    for k in range(2):
        o = L.ball(f"Shell{k}", 1.0, ctr, shm, seg=64)
        o.visible_shadow = False
        a = f_exp - 4 + 10 * k
        anim.keys(o, "scale", [(a, (0.05,) * 3), (a + 26, (3.4,) * 3), (a + 52, (9.0,) * 3)])
        L.windows([o], [(a, a + 52)])
    for B, k in ((c1.side_flash("Side6", 31), 0), (c1.main_bolt("Main6", 32), 0), (c1.down_trunk("Down6", 33), 0)):
        L.fire(B, [(s[6][0], f_exp + 10)], seed=6)
    ear = eardrum(2, f_tear - 22, f_tear)
    L.light("FaceLeo", L.LEO + V((0.9, -1.9, 1.9)), 26, 0.9, (0.85, 0.9, 1.0), aim=L.LEO + V((0, 0, 1.5)))
    L.light("FaceMaya", L.MAYA + V((-1.2, -1.8, 1.8)), 26, 0.9, (0.85, 0.9, 1.0), aim=L.MAYA + V((0, 0, 1.2)))

    L.faces(leo, T, wide=[(1, f_throw + 4)], closed=[(f_throw + 5, T + 9)], seed=9)
    L.faces(maya, T, wide=[(f_throw, T)], seed=10)
    w.anchor("arc", tuple(L.LEO + V((-0.15, 0.0, 1.55))), 0.55)
    w.anchor("leo_tag", tuple(L.LEO + V((0.4, 0, 1.45))), 0.62)
    w.anchor("fig", tuple(c + V((0, 0, 0.95))), 1.0)
    w.anchor("fig_top", tuple(c + V((-0.1, 0, 1.4))), 0.5)
    w.anchor("fig_legs", tuple(c + V((0, 0, 0.4))), 0.5)
    w.anchor("arm", tuple(g.bone_w("lowerarm_r", 1) + V((0.05, 0, 0.1))), 0.35)
    w.anchor("throw", tuple(L.LEO + V((1.1, -0.6, 0.85))), 1.45)
    w.anchor("heart", tuple(h0 + V((0, -0.2, 0.86))), 0.95)
    w.anchor("heart_line", tuple(h0 + V((0, -0.4, 0.75))), 1.0)
    w.anchor("shell", tuple(ctr + V((0.6, 0, -0.2))), 2.2)
    w.anchor("tree_far", (-0.5, 1.2, 3.2), 3.8)
    w.anchor("canal", tuple(ear + V((-0.2, 0, 1.1))), 0.85)
    w.anchor("drum", tuple(ear + V((0.42, 0, 1.1))), 0.55)
    w.anchor("rings", (0.5, 0.6, 0.6), 2.6)
    w.anchor("maya_shoes", tuple(L.MAYA + V((-0.2, 0, 0.4))), 0.62)
    w.anchor("maya_mid", tuple(L.MAYA + V((0, 0, 1.0))), 0.95)
