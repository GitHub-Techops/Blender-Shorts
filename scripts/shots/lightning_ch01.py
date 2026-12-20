"""lightning ch01 'Frozen': time stands still one moment before the side flash reaches Leo; then everything rewinds."""
import math

from mathutils import Vector as V

from shots import lightning_set as L


def frozen_pair(leo, maya, bowl, f, yaw=math.radians(24)):
    """The strike tableau: Leo at the trunk with the bowl, Maya some steps away, mid-turn."""
    leo.stand(f, L.LEO, yaw, head=(2, 0, -14), spine=(3, 0, 0), upperleg_l=(-9, 0, 4), lowerleg_l=(12, 0, 0),
              upperleg_r=(3, 0, -4))
    at = L.hold_bowl(leo, bowl, f)
    maya.stand(f, L.MAYA, math.radians(-82), head=(0, 0, -10), spine=(4, 0, -8), upperleg_l=(-22, 0, 0),
               lowerleg_l=(16, 0, 0), upperleg_r=(18, 0, 0), lowerleg_r=(20, 0, 0),
               **maya.off("l", 0.35, 0.5, -0.55), **maya.off("r", 0.25, -0.25, -0.88))
    return at


def side_flash(name="Side", seed=3, **kw):
    """The arc from the trunk to Leo's shoulder."""
    a = L.trunk_point(L.LEO + V((-0.5, 0, 1.95)), 1.75, 2.2, left_of=L.LEO.x - 0.3)
    return L.bolt(name, a, L.LEO + V((-0.2, -0.04, 1.47)), seed=seed, radius=0.007, branches=7, energy=45, lights=2,
                  rough=0.17, **kw)


def main_bolt(name="Main", seed=5, **kw):
    """Cloud to treetop."""
    return L.bolt(name, L.TREE + V((2.5, 3, 30)), L.TREE + V((0.2, -0.1, 10.2)), seed=seed, radius=0.055, branches=12,
                  energy=5000, rough=0.1, **kw)


def down_trunk(name="Down", seed=8, **kw):
    """The channel that runs down the outside of the trunk."""
    p = L.trunk_path()[::-1]
    return L.bolt(name, p[0], p[-1], seed=seed, radius=0.012, branches=6, energy=170, path=p, **kw)


def build_world(w, quality="final"):
    W, s = L.times(w)
    T = w.total
    f_back = W("back", 4)
    L.park([(1, 1.0), (f_back + 4, 1.0), (f_back + 46, 0.0)])
    L.rain(T, speed=lambda f: 0.0 if f < f_back else -0.5, spans=[(1, f_back + 34)])
    for o in L.storm_deck():
        at0 = o.location.copy()
        for f, dy in ((f_back, 0.0), (f_back + 55, 75.0)):
            o.location = at0 + V((0, dy, dy * 0.2))
            o.keyframe_insert("location", frame=f)
    leo, maya = L.cast(w)
    bowl = L.salad_bowl()
    f_heart, f_min = W("heart", 3), W("minute", 3)
    frozen_pair(leo, maya, bowl, 1)
    at = frozen_pair(leo, maya, bowl, f_back)
    # rewind: both walk backwards out of the tableau
    yaw = math.radians(24)
    end = L.LEO + V((1.5, -0.9, 0))
    leo.walk(f_back + 8, T, L.LEO, end, step=9)
    for f in range(f_back + 8, T + 1, 9):                        # feet go backward, face stays to the tree side
        leo.put(f, L.LEO.lerp(end, (f - f_back - 8) / max(1, T - f_back - 8)), yaw + math.pi)
    maya.stand(T, L.MAYA + V((-0.6, -0.3, 0)), math.radians(-60))
    for f in range(f_back + 2, T + 1, 4):
        L.hold_bowl(leo, bowl, f)
    # one potato in the air
    pot = L.box("FlyingPotato", (-0.02, -0.016, -0.015), (0.02, 0.016, 0.015), L.principled("PotatoAir", (0.93, 0.74, 0.36),
                                                                                         rough=0.35), bevel=0.009)
    fly = at + V((0.05, -0.03, 0.36))
    pot.location = fly
    pot.rotation_euler = (0.5, 0.4, 0.2)
    pot.keyframe_insert("location", frame=f_back)
    pot.location = at + V((0.02, 0, 0.14))
    pot.keyframe_insert("location", frame=f_back + 10)
    L.windows([pot], [(1, f_back + 11)])
    # lightning stands in the air, then runs back up
    side, main, down = side_flash(), main_bolt(), down_trunk()
    for B, a, b in ((side, f_back + 2, f_back + 8), (down, f_back + 5, f_back + 12), (main, f_back + 8, f_back + 18)):
        L.fire(B, [(1, b)], flicker=False)
        for c in B["curves"]:
            c.data.bevel_factor_end = 1.0
            c.data.keyframe_insert("bevel_factor_end", frame=a)
            c.data.bevel_factor_end = 0.0
            c.data.keyframe_insert("bevel_factor_end", frame=b)
    # the x-ray moment: a glass Leo with a glowing heart takes his place
    g = L.Figure(w.script["roster"]["male"], (0, 0, 0), 1.82)
    g.stand(1, L.LEO, yaw, head=(2, 0, -14), spine=(3, 0, 0), upperleg_l=(-9, 0, 4), lowerleg_l=(12, 0, 0),
            upperleg_r=(3, 0, -4))
    L.hold_bowl(g, bowl, 1)
    o = g.organs(1, kinds=("lungs", "heart"))
    L.tint_emit(o["heart"][1], (1.0, 0.1, 0.06), [(1, 0.9), (W("stop", 3) - 2, 0.9), (W("stop", 3) + 4, 0.05)])
    L.tint_emit(o["lungs"][1], (0.5, 0.75, 1.0), [(1, 0.12)])
    L.beat(o["heart"][0], [f_heart + 2])
    xr = [(f_heart, f_min)]
    L.windows(g.objs() + L.everything(o["heart"][0]) + L.everything(o["lungs"][0]), xr)
    L.hide_keys(leo.objs(), [(1, False), (f_heart, True), (f_min, False)])
    L.faces(leo, T, wide=[(1, f_back)], seed=1)
    L.faces(maya, T, wide=[(1, f_back)], seed=2)
    # faces need light under a storm sky
    L.light("FaceLeo", L.LEO + V((0.9, -1.9, 1.9)), 26, 0.9, (0.85, 0.9, 1.0), aim=L.LEO + V((0, 0, 1.5)),
            keys=[(1, 26), (f_back, 26), (f_back + 30, 0)])
    L.light("FaceMaya", L.MAYA + V((-1.6, -1.6, 1.8)), 22, 0.9, (0.85, 0.9, 1.0), aim=L.MAYA + V((0, 0, 1.4)),
            keys=[(1, 22), (f_back, 22), (f_back + 30, 0)])

    w.anchor("shoulder", tuple(L.LEO + V((-0.2, -0.1, 1.48))), 0.3)
    w.anchor("arc", tuple(L.LEO + V((-0.32, 0.1, 1.62))), 0.4)
    w.anchor("leo_face", leo.face(), 0.2)
    w.anchor("leo_mid", tuple(L.LEO + V((0, 0, 1.25))), 0.6)
    w.anchor("bowl", tuple(at + V((0, 0, 0.1))), 0.2)
    w.anchor("flying", tuple(fly + V((0, 0, -0.08))), 0.16)
    w.anchor("heart", tuple(g.bone_w("spine_03", 1) + V((0.02, -0.05, 0.02))), 0.16)
    w.anchor("maya_face", maya.face(), 0.2)
    w.anchor("maya_mid", tuple(L.MAYA + V((0, 0, 1.15))), 0.62)
    w.anchor("pair", (0.5, 0.3, 1.2), 1.9)
    w.anchor("wide", (0.3, 0.8, 2.6), 4.0)
