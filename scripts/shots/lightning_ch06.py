"""lightning ch06 'Maya': ground current, her knees buckle, is he safe to touch, the call, compressions."""
import math

from mathutils import Vector as V

from lib import anim
from shots import lightning_set as L
from shots import lightning_ch01 as c1

LAND = L.LEO + V((1.35, -1.25, 0))                          # where Leo's feet lie; his head points to +X
LYAW = math.radians(-90)


def lying_leo(leo, f, head=(0, 0, 0)):
    leo.lie(f, LAND, LYAW, head=head)


def beside(chest):
    """Where Maya kneels: behind him as the camera sees it, facing the camera."""
    return V((chest.x, chest.y + 0.38, 0))


def hands_on(maya, f, p, lift=0.0):
    for side, dx in (("l", 0.025), ("r", -0.025)):
        maya.reach(f, side, p + V((dx, 0.03 if side == "l" else 0.05, 0.12 + lift)), pole=(0.5 if side == "l" else -0.5, 0.2, 0.3))


def compressions(maya, leo, f0, f1, at, chest, lean=56, head=(-16, 0, 0), step=6):
    """About two a second, arms straight, from the hips."""
    for k, f in enumerate(range(f0, f1 + 1, step)):
        down = k % 2
        maya.kneel(f, at, 0.0, lean=lean + (5 if down else 0), head=head)
        hands_on(maya, f, chest, lift=-0.045 if down else 0.0)
        leo.P.pose(f, spine_03=(0, 0, 0))


def phone_prop(at, f_on, yaw=0.0):
    ph = L.pl.phone("GroundPhone")
    ph.location = at
    ph.rotation_euler = (math.radians(-90), 0, yaw)
    m = next(o for o in L.everything(ph) if "Screen" in o.name).data.materials[0]
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (0.35, 0.9, 0.5, 1)
    anim.socket_keys(b.inputs["Emission Strength"], [(1, 0.0), (f_on - 1, 0.0), (f_on, 1.0)])
    for t, z, q in (("112", 0.020, 0.034), ("calling...", -0.018, 0.014)):
        e = L.sr.label("Dial" + t, t, (0, 0, 0), size=q, color=(0.01, 0.03, 0.02), strength=0.0)
        e.data.offset = e.data.bevel_depth = 0.0                 # the big labels' fattening fills tiny letters
        e.parent = ph
        e.matrix_parent_inverse.identity()
        e.location = (0.0, -0.0062, z)
    return ph


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    L.park([(1, 1.0), (T, 1.0)])
    L.rain(T)
    leo, maya = L.cast(w)
    L.storm_deck()
    bowl = L.salad_bowl(LAND + V((-0.9, -0.5, 0.06)), size=0.34)
    bowl.rotation_euler = (1.0, 0.5, 0)
    lying_leo(leo, 1, head=(0, 0, 14))
    chest = leo.bone_w("spine_03", 1) + V((0, 0, 0.14))
    # ---- 1: the line, and the circle
    f2, f_up = s[2][0], W("leg", 2)
    f_pic = W("line", 1)
    f_hurts, f_this = W("hurts", 1), W("this", 1)
    main, down = c1.main_bolt(), c1.down_trunk()
    L.fire(main, [(1, f_this + 20)])
    L.fire(down, [(1, f_this + 20)])
    L.flash([4], at=(-1, -6, 12), energy=5000)
    L.field(L.TREE + V((0.4, -0.3, 0)), 13.0, [(1, 0.0), (f_hurts - 10, 0.0), (f_hurts + 14, 1.0), (f2 + 20, 0.9), (f_up + 50, 0.0)], 1, f_up + 60)
    # ---- 2: up one leg and down the other
    my = math.radians(-82)
    maya.stand(1, L.MAYA, my, head=(6, 0, 0))
    maya.freeze(f_up + 6)
    legs = []
    from mathutils import Matrix
    for sd in "lr":
        legs.append([maya.bone_w(f"{b}_{sd}", 1) + V((0, -0.11, 0)) for b in ("foot", "lowerleg", "upperleg")])
    hipm = (legs[0][2] + legs[1][2]) / 2 + V((0, 0, 0.1))
    route = [legs[0][0] - V((0, 0, 0.07)), *legs[0][1:], hipm, *legs[1][::-1][:2], legs[1][0] - V((0, 0, 0.07))]
    hot = L.glow_mat("LegGlow", (1.0, 0.12, 0.55), 6)
    import random
    rnd = random.Random(3)
    pts = []
    for a, b in zip(route, route[1:]):
        pts += L.jag(a, b, rnd, 0.05, 3)[:-1]
    pts.append(route[-1])
    o = L.poly("LegPath", pts, 0.013, hot, taper=False)
    for f, v in ((f_up - 6, 0.0), (f_up + 12, 1.0)):
        o.data.bevel_factor_end = v
        o.data.keyframe_insert("bevel_factor_end", frame=f)
    L.windows([o], [(f_up - 6, f_up + 16)])
    f_b = W("buckle", 2)
    maya.freeze(f_b - 6)
    maya.kneel(f_b + 9, L.MAYA + V((-0.12, 0, 0)), my, lean=40, head=(26, 0, 0))
    maya.kneel(f_b + 26, L.MAYA + V((-0.12, 0, 0)), my, lean=24, head=(14, 0, 0))
    f_ear = W("ears", 2)
    for sd, dx in (("l", 1), ("r", -1)):
        maya.P.pose(f_ear - 6, **maya.hang(sd))
        maya.P.pose(f_ear + 8, **maya.ear(sd))
    L.alive(maya, f_ear + 10, s[3][0] - 2, head=(12, 0, 0), spine=(11, 0, 0), seed=3)
    # ---- 3: over him, hand stops short
    f3 = s[3][0]
    k0 = beside(chest)
    maya.freeze(f3 - 1)
    maya.kneel(f3, k0, 0.0, lean=26, head=(6, 0, 8))
    f_th, f_touch = W("thought", 3), W("touch", 3)
    L.alive(maya, f3 + 10, f_touch - 18, head=(6, 0, 8), spine=(11, 0, 0), seed=4)
    sh = leo.bone_w("upperarm_r", 1)
    if (leo.bone_w("upperarm_l", 1)).y > sh.y:
        sh = leo.bone_w("upperarm_l", 1)
    stop = chest + V((0.10, 0.10, 0.34))
    maya.P.hold(f_touch - 16)
    maya.kneel(f_touch, k0, 0.0, lean=44, head=(-4, 0, 14))
    near = "l"
    maya.reach(f_touch, near, stop, pole=(0.6, 0.6, -0.3))
    for k in range(6):                                           # a small tremble
        maya.reach(f_touch + 8 + 6 * k, near, stop + V((0.008 * (-1) ** k, 0, 0.012 * (k % 2))), pole=(0.6, 0.6, -0.3))
    # ---- 4: it will not
    f_safe, f_dark, f_none = W("safe", 4), W("store", 4), W("wondering", 4)
    maya.reach(W("safe", 4) - 14, near, stop, pole=(0.6, 0.6, -0.3))
    maya.reach(f_safe, near, chest + V((0.10, 0.06, 0.15)), pole=(0.6, 0.6, -0.3))
    maya.freeze(s[5][0] - 2)
    g = L.Figure(w.script["roster"]["male"], (0, 0, 0), 1.82, tint=(0.10, 0.28, 0.6), edge=0.8, opacity=0.5)
    lying_leo(g, 1, head=(0, 0, 14))
    org = g.organs(1)
    nv, em, _ = g.nerves(1, color=(0.10, 0.13, 0.2), strength=0.6)
    f_body = W("body", 4)
    xo = g.objs() + nv + [x for e, _ in org.values() for x in L.everything(e)]
    L.windows(xo, [(f_body, f_safe - 8)])
    L.hide_keys(leo.objs(), [(1, False), (f_body, True), (f_safe - 8, False)])
    # ---- 5: she looks up
    f_up5, f_kn = W("up", 5), W("knowing", 5)
    maya.kneel(f_up5 + 8, k0, 0.0, lean=8, head=(-34, 0, 14))
    L.alive(maya, f_up5 + 30, f_kn - 10, head=(-34, 0, 10), spine=(4, 0, 0), seed=6)
    maya.P.pose(f_kn + 8, head=(4, 0, 6))
    far = L.bolt("Sky5", (9, 30, 17), (12, 34, 2), seed=14, radius=0.07, branches=12, energy=0, rough=0.13)
    fs = W("storm", 5)
    L.fire(far, [(fs, fs + 4), (fs + 7, fs + 12)])
    L.flash([fs], at=(4, 12, 16), energy=16000)
    # ---- 6: phone, then compressions
    f6, f_sp, f_push = s[6][0], W("speaker", 6), W("pushing", 6)
    spot = V((chest.x + 0.30, chest.y - 0.36, 0.10))
    ph = phone_prop(spot, f6 + 8, yaw=0.3)
    L.windows(L.everything(ph), [(f6 + 1, T + 1)])
    maya.freeze(f6)
    maya.kneel(f6 + 12, k0, 0.0, lean=50, head=(0, 0, -16))
    maya.reach(f6 + 12, "l", spot + V((-0.06, 0.2, 0.26)), pole=(0.6, 0.6, -0.2))
    maya.freeze(f_sp + 6)
    compressions(maya, leo, f_push - 4, T, k0, chest)
    L.light("FaceM", k0 + V((0.6, -2.4, 1.7)), 40, 1.0, (0.85, 0.9, 1.0), aim=k0 + V((0, 0, 0.8)))
    L.light("FaceM2", L.MAYA + V((-1.0, -2.2, 1.7)), 30, 1.0, (0.85, 0.9, 1.0), aim=L.MAYA + V((0, 0, 1.0)), keys=[(1, 30), (f3 - 1, 30), (f3, 0)])

    L.faces(leo, T, closed=[(1, T + 9)])
    L.faces(maya, T, squint=[(f_b, s[3][0])], wide=[(s[3][0], s[4][1]), (fs - 2, f_kn)], seed=12)
    w.anchor("strike", (-1.2, 1.5, 6.5), 7.0)
    w.anchor("circle", (0.2, 1.2, 0.6), 4.6)
    w.anchor("maya_legs", tuple(L.MAYA + V((0, 0, 0.5))), 0.62)
    w.anchor("maya_mid", tuple(L.MAYA + V((-0.1, 0, 0.8))), 0.85)
    w.anchor("maya_low", tuple(L.MAYA + V((-0.25, 0, 0.75))), 0.6)
    hd = leo.head_w(1)
    w.anchor("leo_face", tuple(hd + V((0.02, 0, 0.04))), 0.22)
    w.anchor("leo_body", tuple(chest + V((-0.35, 0, 0.1))), 0.85)
    w.anchor("leo_lying", tuple(chest + V((-0.4, 0, 0.05))), 0.75)
    w.anchor("pair", tuple(chest + V((0, 0.1, 0.42))), 0.75)
    w.anchor("hand", tuple(stop + V((0, 0, -0.06))), 0.3)
    w.anchor("maya_face", tuple(k0 + V((0, -0.22, 1.12))), 0.3)
    w.anchor("sky", (8, 22, 10), 6.5)
    w.anchor("phone", tuple(spot + V((0, 0, 0.05))), 0.22)
    w.anchor("cpr", tuple(chest + V((0, 0.1, 0.4))), 0.7)
    w.anchor("cpr_hands", tuple(chest + V((0, 0.05, 0.08))), 0.35)
