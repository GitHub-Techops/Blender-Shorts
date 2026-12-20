"""lightning ch08 'The Morning After': lost memory, legs that went silent, the fern on his shoulder."""
import math
import random

import bpy
from mathutils import Vector as V

from lib import anim, character
from shots import lightning_set as L
from shots import lightning_chg as G

LC, MC = V((-0.55, 0.0, 0.0)), V((0.75, 0.15, 0.0))


def fern(start, right, up, normal, snap, seed=4):
    """Lichtenberg figure: recursive branching strokes (points, radius, order) snapped onto the skin."""
    rnd = random.Random(seed)
    strokes = []

    def grow(p, ang, length, r, depth, t0):
        pts, q, a = [p], p, ang
        n = max(3, int(length / 0.007))
        for i in range(n):
            a += rnd.gauss(0, 0.13)
            q = q + (right * math.cos(a) + up * math.sin(a)) * (length / n)
            pts.append(q)
            if depth and i > 1 and rnd.random() < (0.42 if depth > 1 else 0.3):
                grow(q, a + rnd.choice((-1, 1)) * rnd.uniform(0.45, 0.95), length * rnd.uniform(0.32, 0.55) * (1 - 0.5 * i / n), r * 0.6, depth - 1,
                     t0 + length * (i / n))
        good = []
        for x in pts:                                             # stop where the stroke leaves the visible skin
            y = snap(x)
            if y is None:
                break
            good.append(y)
        if len(good) > 2:
            strokes.append((good, r, t0, length))
    for k in range(5):
        grow(start, math.radians(-150 + 48 * k) + rnd.gauss(0, 0.15), rnd.uniform(0.10, 0.16), 0.0016, 3, 0.0)
    return strokes


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    G.garden()
    leo, maya = L.cast(w)
    _, m1 = G.chair(LC, 12, "ChairA")
    _, m2 = G.chair(MC, -14, "ChairB")
    h = G.seat_height(m1, LC)
    f2, f3, f4, f5 = (s[i][0] for i in (2, 3, 4, 5))
    ya, yb = math.radians(12), math.radians(-14)
    leo.sit(1, LC + V((0, 0.05, 0)), ya, seat=h - 0.02, chair=True, spine=(-6, 0, 0), head=(0, 0, 20))
    maya.sit(1, MC + V((0, 0.05, 0)), yb, seat=h - 0.02, chair=True, spine=(2, 0, 0), head=(0, 0, -22))
    kn = leo.bone_w("lowerleg_l", 1)
    for p in (leo, maya):                                         # hands rest on the thighs
        for side, sx in (("l", 1), ("r", -1)):
            k = p.bone_w(f"upperleg_{side}", 1).lerp(p.bone_w(f"lowerleg_{side}", 1), 0.62)
            p.reach(1, side, k + V((0, 0, 0.11)), pole=(sx * 0.7, 1, -0.6))
            p.curl(1, side, 14)
    # ---- 1: the same question nine times
    f_no, f_q, f_ans = W("happened", 1), W("question", 1), W("answers", 1)
    tag = (LC + MC) / 2 + V((-0.02, -0.1, 1.72))
    span = max(27, s[1][1] - f_q - 4)
    stp = span / 9
    for k in range(9):
        a = round(f_q + k * stp)
        e = round(f_q + (k + 1) * stp) if k < 8 else s[1][1] + 2
        o = L.label(f"Ask{k}", f"Question {k + 1}", tag, 0.085)
        L.windows(o, [(a, e)])
        leo.P.pose(a, head=(-4, 0, 30))
        leo.P.pose(a + max(2, round(stp / 2)), head=(6, 0, 24))
        maya.P.pose(a + 1, head=(0, 0, -26))
        maya.P.pose(a + max(3, round(stp / 2)) + 1, head=(12, 0, -20))
    L.alive(leo, 10, f_q - 8, head=(2, 0, 4), spine=(-6, 0, 0), seed=1)
    L.alive(maya, 10, f_q - 8, head=(2, 0, -22), spine=(2, 0, 0), seed=2)
    # ---- 5 (second half): trying to see his own back
    f_gone, f_miss = W("gone", 5), W("miss", 5)
    leo.freeze(f5)
    maya.freeze(f5)
    f_only = W("only", 5)
    leo.P.pose(f_only, head=(4, 0, 0), spine_02=(-6, 0, 0))
    for k, (df, yaw, sp) in enumerate(((10, -62, -20), (22, -70, -28), (34, 60, 22), (46, 66, 28), (58, -70, -26), (70, -40, -10))):
        if f_only + df < T:
            leo.P.pose(f_only + df, head=(10, 0, yaw), spine_02=(-4, 0, sp))
    maya.P.pose(f_only + 14, head=(4, 0, -24))
    L.faces(leo, T, seed=21)
    L.faces(maya, T, squint=[(round(f_q + 5 * stp), s[1][1])], seed=22)
    L.light("Fill8", (0.2, -3.6, 2.2), 70, 2.2, (1, 0.96, 0.9), aim=(0.1, 0, 1.0))

    # ================= stage 0: the legs
    key = w.script["roster"]["male"]
    c = L.stage(0, r=9.0, key=420)
    g = L.Figure(key, c, 1.82, name="LegGlass")
    g.stand(1, c, 0.0, upperleg_l=(0, 0, 3), upperleg_r=(0, 0, -3))
    e = next(n for n in g.mat.node_tree.nodes if n.type == "EMISSION").inputs["Color"]
    f_blue, f_limp, f_clamp, f_sil = W("blue", 2), W("limp", 2), W("clamp", 2), W("silent", 2)
    f_back = W("back", 3)
    for f, col in ((f2, (0.80, 0.42, 0.36)), (f_blue - 8, (0.80, 0.42, 0.36)), (f_blue + 12, (0.25, 0.38, 0.72)), (f_back, (0.25, 0.38, 0.72)), (f_back + 44, (0.85, 0.42, 0.34))):
        e.default_value = (*col, 1)
        e.keyframe_insert("default_value", frame=f)
    rnd = random.Random(5)
    red = L.principled("LegBlood", (0.65, 0.01, 0.012), rough=0.35, emit=0.35)
    rb = red.node_tree.nodes["Principled BSDF"]
    for nm in ("Base Color", "Emission Color"):
        for f, col in ((f2, (0.65, 0.01, 0.012)), (f_clamp - 6, (0.65, 0.01, 0.012)), (f_clamp + 26, (0.10, 0.07, 0.28)), (f_back - 2, (0.10, 0.07, 0.28)), (f_back + 40, (0.75, 0.012, 0.012))):
            rb.inputs[nm].default_value = (*col, 1)
            rb.inputs[nm].keyframe_insert("default_value", frame=f)
    nmat = L.glow_mat("LegNerve", (1.0, 0.82, 0.1), 1.5)
    anim.socket_keys(L.emit_sock(nmat), [(f2, 1.5), (f_sil - 6, 1.5), (f_sil + 8, 0.04), (f_back + 20, 0.04), (f_back + 44, 2.2)])
    for sd in "lr":
        a, b_, d = g.chain((f"upperleg_{sd}", f"lowerleg_{sd}", f"foot_{sd}"), 1)
        for j in range(9):
            off = V((rnd.uniform(-0.035, 0.035), rnd.uniform(-0.045, 0.0), 0))
            pts = []
            for u in range(34):
                t = u / 33
                p = a.lerp(b_, t * 2) if t < 0.5 else b_.lerp(d, (t - 0.5) * 2)
                fl = 1 - 0.45 * t
                pts.append(p + off * fl * (1 + 0.3 * math.sin(t * 9 + j)) + V((0.006 * math.sin(t * 23 + j), 0, 0)))
            toe = d + V((off.x * 0.8, -0.13, -0.045))
            pts += [d.lerp(toe, 0.5) + V((0, 0, 0.01)), toe]
            o = L.poly(f"Leg{sd}{j}", pts, 0.0062 if j < 2 else 0.0032, red if j % 3 else red)
            r0 = o.data.bevel_depth
            for f, k in ((f2, 1.0), (f_clamp - 4, 1.0), (f_clamp + 10, 0.16), (f_back, 0.16), (f_back + 34, 1.15)):
                o.data.bevel_depth = r0 * k
                o.data.keyframe_insert("bevel_depth", frame=f)
            o.data.bevel_depth = r0
        npts = [a.lerp(b_, t / 10) if t <= 10 else b_.lerp(d, (t - 10) / 10) for t in range(21)]
        L.poly(f"LegN{sd}", [p + V((0.02 if sd == "l" else -0.02, 0.02, 0)) for p in npts], 0.004, nmat, taper=False)
    f_toe = W("hours", 3) + 34
    g.freeze(f_back + 30)
    for k in range(6):
        g.P.pose(f_back + 36 + k * 6, foot_l=((-14 if k % 2 else 4), 0, 0))
    big = L.label("Kera", "KERAUNOPARALYSIS", c + V((0.0, -0.75, 1.22)), 0.125)
    L.pop_in(big, W("keraunoparalysis", 3), f4)
    L.drift(big[0], W("keraunoparalysis", 3) + 8, f4, (0, 0, 0.0))

    # ================= stage 1: the shoulder
    c2 = L.stage(1, r=9.0, key=300)
    before = set(bpy.data.objects)
    body, rig = character.build_character("man")
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH" and any(k in o.name.lower() for k in ("suit", "shoe", "cloth")):
            L.windows([o], [(99998, 99999)])
    print("[lightning] masks", [(m.name, m.vertex_group, m.invert_vertex_group) for m in body.modifiers if m.type == "MASK"], flush=True)
    for m in body.modifiers:                                      # clothes hide the skin under them with masks
        if m.type == "MASK" and "help" not in (m.name + m.vertex_group).lower():
            m.show_render = m.show_viewport = False
    root = rig or body
    root.location = c2
    root.rotation_euler.z = math.radians(180)                     # his back to the camera
    bpy.context.view_layer.update()
    L.sc().frame_set(1)
    dg = bpy.context.evaluated_depsgraph_get()
    zs = [(body.matrix_world @ V(b)).z for b in body.bound_box]
    H = max(zs) - min(zs)
    sh = c2 + V((-0.10, 0, 0)) + V((0, 0, min(zs) + H * 0.785))

    def snap(p, off=0.0007):
        # the body alone: a scene ray would stop at the suit, which is only hidden in renders
        hit, loc, nor, _i = be.ray_cast(inv @ V((p.x, c2.y - 1.2, p.z)), inv.to_3x3() @ V((0, 1, 0)))
        loc, nor = be.matrix_world @ loc, (inv.to_3x3().transposed() @ nor).normalized()
        return (loc + nor * off) if hit and nor.y < -0.12 else None
    dg = bpy.context.evaluated_depsgraph_get()
    be = body.evaluated_get(dg)
    inv = be.matrix_world.inverted()
    st = fern(sh, V((1, 0, 0)), V((0, 0, 1)), None, snap)
    fm = L.principled("FernM", (0.62, 0.045, 0.05), rough=0.5)
    nt = fm.node_tree
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(nt.nodes["Principled BSDF"].outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    f_fern, f_hrs, f_days = W("fern", 4), W("hours", 5), W("gone", 5)
    anim.socket_keys(mx.inputs["Fac"], [(1, 0.9), (f_days - 10, 0.9), (f_days + 34, 0.0)])
    Lmax = max(t0 + ln for _, _, t0, ln in st)
    a0, a1 = f4 + 4, f_fern + 34
    for k, (pts, r, t0, ln) in enumerate(st):
        o = L.poly(f"Fern{k}", pts, r, fm)
        u0, u1 = t0 / Lmax, (t0 + ln) / Lmax
        for f, v in ((a0 + (a1 - a0) * u0, 0.0), (a0 + (a1 - a0) * u1, 1.0)):
            o.data.bevel_factor_end = v
            o.data.keyframe_insert("bevel_factor_end", frame=f)
        anim.set_interpolation(o.data, "LINEAR")
    print(f"[lightning] fern: {len(st)} strokes, body height {H:.2f}", flush=True)
    # red haze where the tiny vessels leak
    leak = L.glow_mat("Leak", (0.75, 0.05, 0.05), 0.5, 0.35)
    f_leak = W("leaking", 5)
    for k in range(60):
        pts, r, *_ = st[rnd.randrange(len(st))]
        p = pts[rnd.randrange(len(pts))]
        o = L.ball(f"Leak{k}", 0.0028, p, leak, seg=10)
        o.visible_shadow = False
        ff = f_leak - 20 + rnd.randint(0, 30)
        anim.keys(o, "scale", [(ff, (0.05,) * 3), (ff + 22, (rnd.uniform(0.9, 1.7),) * 3), (f_days - 6, (1.2,) * 3), (f_days + 20, (0.02,) * 3)])
        L.windows([o], [(ff, f_days + 20)])
    for t, a, b_ in (("HOUR 3", f_hrs - 4, f_days - 6), ("DAY 2", f_days - 5, f_only)):
        L.pop_in(L.label("When" + t, t, sh + V((0.24, -0.16, 0.12)), 0.035), a, b_)

    w.anchor("garden", (0.2, 1.0, 1.2), 2.3)
    w.anchor("pair", tuple((LC + MC) / 2 + V((0, 0, 1.0))), 0.85)
    w.anchor("pair_tag", tuple((LC + MC) / 2 + V((0, 0, 1.28))), 0.62)
    w.anchor("leo_face", tuple(leo.head_w(1) + V((0, 0, 0.06))), 0.26)
    w.anchor("leo_back", tuple(LC + V((0, 0, 1.1))), 0.55)
    w.anchor("legs", tuple(c + V((0, 0, 0.5))), 0.58)
    w.anchor("thigh", tuple(c + V((0, 0, 0.72))), 0.3)
    w.anchor("feet", tuple(c + V((0, -0.05, 0.12))), 0.24)
    w.anchor("word", tuple(c + V((0, -0.6, 0.95))), 0.9)
    w.anchor("shoulder", tuple(sh + V((0.0, 0, 0.0))), 0.24)
    w.anchor("fern", tuple(sh), 0.13)
    w.anchor("fern_macro", tuple(snap(sh + V((0.03, 0, 0.02)))), 0.045)
