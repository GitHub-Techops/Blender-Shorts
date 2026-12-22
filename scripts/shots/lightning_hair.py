"""'If Your Hair Stands Up Outside, Do This' (lightning_hair): one meadow under a storm (lib/story.py helpers).
The woman's hair rises at the origin; the man hides under the big tree (TREE), then lies flat (FLAT); both run to the car (CAR)."""
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, effects as fx, outdoor, story
from shots import power_line as pl
from shots import stuck_ring as sr

TREE = Vector((-7.0, 6.0, 0))
TRUNK = TREE + Vector((0.38, 0.02, 0))
FLAT = Vector((3.2, -0.6, 0))
CAR = Vector((9.5, 3.0, 0))
UNDER = TRUNK + Vector((0.62, -0.55, 0))


def far_strikes(f):
    """Three strikes on the horizon, each closer and brighter, while the sky is in frame."""
    for i, (top, foot, df, wd) in enumerate((((19, 70, 50), (14, 60, 0), 0, 0.3), ((9, 60, 46), (5, 48, 0), 11, 0.34), ((21, 46, 44), (17, 36, 0), 22, 0.36))):
        story.sky_bolt(f"Far{i}", top, foot, f + df, dur=12, width=wd, seed=4 + 3 * i, branches=9, light=26000)


def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    cast = w.script["roster"]
    st = story.clean_set("park", lambda p: p.y > 13 and abs(p.x + 7) > 5, seed=5, hdri="kloofendal_overcast_puresky", hdri2="approaching_storm",
                         sky=0.62, sky_turn=20, sun=(52, -32), sun_power=0.9, fill=0.7, ground_value=0.4)
    outdoor.lawn("LawnGap", sx=2.5, center=(1.2, 12.0), seed=9)
    sun, sky = st["sun"].data, st["sky"]
    f_sun = s[13][0]
    for f, a, b in ((1, 0.9, 0.62), (f_sun - 2, 0.9, 0.62), (f_sun + 6, 3.4, 1.35)):
        sun.energy, sky.default_value, st["mix"].default_value = a, b, float(f > f_sun)
        st["mix"].keyframe_insert("default_value", frame=f)
        sun.keyframe_insert("energy", frame=f)
        sky.keyframe_insert("default_value", frame=f)
    rng = random.Random(4)
    m, mat = outdoor._variants("jacaranda_tree")[0]
    tree = bpy.data.objects.new("BigTree", m.data)
    sc.collection.objects.link(tree)
    tree.matrix_world = Matrix.Translation(TREE) @ Matrix.Scale(0.55, 4) @ mat
    car, car_meshes = story.see_through_car(CAR)
    hat, _ = outdoor._place("fishermans_hat", "Hat", (0, 0))
    hat2, _ = outdoor._place("fishermans_hat", "HatTree", (0, 0), 0, 1.5)

    # ---- people
    wom = story.person(cast["female"], (0, 0, 0), 1.68)
    story.hair_up(wom, [(1, 0.3), (18, 1.0), (W("Run", 2), 1.0)], total)
    man = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    crown = wom.head_w(1) + Vector((0, 0.0, 0.13))
    # shots 1-4: her hair rises, she pats it, looks up, then the charge climbs through her
    story.stand(wom, 1, (0, 0, 0), 0.0, head=(-2, 0, 0))
    story.stand(wom, s[1][1] - 6, (0, 0, 0), 0.0, head=(-10, 0, 4))
    pat = dict(l=wom.headp + Vector((0.13, 0.0, 0.17)), r=wom.headp + Vector((-0.13, 0.0, 0.17)))
    f_fix, f_run = W("fix", 2), W("Run", 2)
    story.reach(wom, f_fix, **pat, head=(6, 0, 0))
    story.reach(wom, f_fix + 6, l=pat["l"] + Vector((0, 0, -0.05)), r=pat["r"] + Vector((0, 0, -0.05)), head=(8, 0, 0))
    story.reach(wom, f_run + 2, l=pat["l"] + Vector((0.14, -0.05, 0.02)), r=pat["r"] + Vector((-0.14, -0.05, 0.02)), head=(-6, 0, 0))
    wom.relaxed(W("Lightning", 2) + 6, head=(-16, 0, 12))
    wom.relaxed(s[2][1], head=(-8, 0, -6))
    story.stand(wom, s[3][0], (0, 0, 0), 0.0, head=(8, 0, 0), **wom.off("l", 0.4, 0.1, -0.8), **wom.off("r", 0.4, 0.1, -0.8))
    wom.relaxed(s[3][1], head=(8, 0, 0), **wom.off("l", 0.45, 0.1, -0.76), **wom.off("r", 0.45, 0.1, -0.76))
    wom.relaxed(s[4][0] + 10, head=(-4, 0, 8))
    wom.relaxed(W("Free", 4) + 6, head=(4, 0, -4))
    wom.relaxed(s[4][1], head=(10, 0, 4))
    wom.yelp(1, 0)
    for f, d in ((s[1][0] + 8, 9), (s[2][0], 3), (W("Lightning", 2) + 5, 15), (s[2][1], 4), (s[4][0], 0)):
        wom.yelp(f, d)
    # hat: sits on the rising hair, then floats off
    k = anim.keys
    k(hat, "location", [(1, tuple(crown + Vector((0, 0, 0.09)))), (22, tuple(crown + Vector((0.01, 0.02, 0.24)))),
                        (s[1][1], tuple(crown + Vector((0.14, 0.05, 0.36)))), (f_fix, tuple(crown + Vector((0.6, 0.4, 0.5)))), (f_run, tuple(crown + Vector((2.4, 1.2, 0.2))))])
    k(hat, "rotation_euler", [(1, (0, 0, 0)), (22, (0.1, 0.05, 0.2)), (s[1][1], (0.35, 0.3, 0.8)), (f_run, (1.4, 2.0, 3))])
    kids = lambda o: [o, *o.children_recursive]                                              # noqa: E731
    story.hide_keys(kids(hat), [(1, False), (f_run + 2, True)])
    hat2.location = TRUNK + Vector((1.0, -0.9, 3.15))
    hat2.rotation_euler = (0.25, 0.35, 0.4)
    story.hide_keys(kids(hat2), [(1, True), (s[14][0] - 4, False)])

    # shots 5-6: he hugs the trunk; it is struck and the bolt jumps to him
    yaw_h = story.yaw_to(TRUNK - UNDER)
    hug = lambda z: dict(l=(0.2, -0.42, z), r=(-0.24, -0.4, z + 0.12))                        # noqa: E731
    f_hit, f_side = W("hits", 5), W("sideways", 6)
    story.stand(man, 1, UNDER, yaw_h)
    story.stand(man, s[5][0] - 6, UNDER, yaw_h, head=(0, 0, 30))
    story.reach(man, s[5][0] - 6, **hug(1.3))
    story.reach(man, f_hit, **hug(1.38), head=(4, 0, 45))
    story.reach(man, f_hit + 5, l=(0.45, -0.3, 1.6), r=(-0.45, -0.3, 1.6), head=(-22, 0, 10), spine_02=(-8, 0, 0))
    man.put(s[6][0] + 6, UNDER, yaw_h)
    man.put(f_side - 4, UNDER + Vector((0.25, -0.1, 0)), 0.5)
    shock = dict(l=(0.6, -0.25, 1.42), r=(-0.6, -0.2, 1.5))
    story.reach(man, f_side - 3, **shock, head=(-10, 0, 0), spine_02=(-6, 0, 0))
    man.put(s[6][1] - 14, UNDER + Vector((0.25, -0.1, 0)), 0.5)
    story.reach(man, s[6][1] - 16, **shock, head=(-10, 0, 0), spine_02=(-6, 0, 0))
    man.relaxed(s[6][1], head=(6, 0, -20))
    for f, d in ((f_hit, 0), (f_hit + 5, 16), (s[6][0], 4), (f_side - 3, 18), (s[6][1] - 14, 18), (s[6][1] - 4, 2)):
        man.yelp(f, d)
    # shots 7-8: another copy lies flat
    flat = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    story.lie(flat, 1, FLAT, 0.5, **story.starfish(flat))
    story.lie(flat, s[7][1], FLAT, 0.5, **story.starfish(flat))
    f_more = W("more", 8)
    flat.P.pose(f_more + 14, head=(0, 0, 0))
    flat.P.pose(W("mat", 8), head=(22, 0, 0))
    story.seen(flat, [(s[7][0] - 8, s[8][1] + 4)])
    # shots 9-10: the crouch
    ears = lambda: {**wom.arm("l", wom.headp + Vector((0.12, -0.3, -0.12)), pole=(1, -0.4, -0.6)),          # noqa: E731
                    **wom.arm("r", wom.headp + Vector((-0.12, -0.3, -0.12)), pole=(-1, -0.4, -0.6))}
    story.crouch(wom, s[9][0] - 6, (0, 0, 0), 0.0, **ears())
    story.crouch(wom, s[9][1], (0, 0, 0), 0.0, **ears())
    for i, f in enumerate(range(s[10][0] + 3, s[10][1], 5)):
        story.crouch(wom, f, (0, 0, 0), 0.0, sway=6 if i % 2 else -6, **ears(), head=(2, 0, 5 if i % 2 else -5))
    # shot 11: both run for the car
    f11 = s[11][0]
    a0, b0 = CAR + Vector((-7.6, -3.4, 0)), CAR + Vector((-7.0, -2.3, 0))
    story.seen(wom, [(1, s[10][1] - 1)])
    story.seen(man, [(1, s[6][1] + 1)])
    rw, rm = story.person(cast["female"], (0, 0, 0), 1.68), story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    story.run(rm, f11 - 8, s[11][1] + 4, a0, CAR + Vector((-0.9, -1.75, 0)))
    story.run(rw, f11 - 6, s[11][1] + 4, b0, CAR + Vector((-0.1, -1.3, 0)))
    for a in (rw, rm):
        story.seen(a, [(f11 - 8, s[11][1])])
    # shots 12-14: inside
    iw, im = story.person(cast["female"], (0, 0, 0), 1.68), story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    f_met = W("metal", 12)
    lap = lambda a: {**a.off("l", -0.05, 0.42, -0.62), **a.off("r", -0.05, 0.42, -0.62)}     # noqa: E731
    for a, seat, dz in ((iw, "driver", -0.42), (im, "other", -0.5)):
        for f, hd in ((1, (0, 0, 0)), (f_met, (0, 0, 0)), (f_met + 4, (-12, 0, 0)), (f_met + 22, (4, 0, 14)), (s[12][1], (2, 0, 20)),
                      (s[13][0] + 10, (0, 0, 24)), (W("Your", 14), (0, 0, 40)), (total, (4, 0, 44))):
            story.sit_in_car(a, f, CAR, seat, dz=dz, head=hd, **lap(a))
        story.seen(a, [(s[12][0], total)])

    # ---- lightning and current
    far_strikes(W("Lightning", 2))
    tt = TRUNK + Vector((0.2, -0.3, 9.6))
    story.sky_bolt("TreeHit", tt + Vector((3, 2, 24)), tt, f_hit, width=0.05, seed=8, light=9000)
    story.sky_bolt("Trunk", tt, TRUNK + Vector((0.1, -0.4, 1.5)), f_hit, width=0.03, seed=9, branches=3, light=2500)
    chest = UNDER + Vector((0.2, -0.2, 1.45))
    rnd = random.Random(6)
    for i, f in enumerate(range(f_side - 2, s[6][1] - 16, 2)):
        a = TRUNK + Vector((0.16, -0.12, 1.55 + rnd.uniform(-0.3, 0.5)))
        o = fx.tubes(f"Side{i}", [fx.strand(fx.bolt(a, chest + Vector((rnd.uniform(-0.1, 0.1), 0, rnd.uniform(-0.15, 0.15))), rnd, rough=0.3), 0.0045, 0.0025)
                                  for _ in range(3)], story.bolt_mat(45.0))
        fx.visible(o, [(f, f + 1)])
    fx.point_light("SideLight", chest + Vector((-0.1, -0.5, 0.2)), (0.5, 0.7, 1.0), 0.1,
                   [(f_side - 4, 0.0)] + [(f, rnd.uniform(20, 90)) for f in range(f_side - 2, s[6][1] - 16, 2)] + [(s[6][1] - 14, 0.0)])
    story.body_current(man, "ManZap", total, f_side - 2, s[6][1] - 16, start="hand_r")
    f_cl = W("climbs", 3)
    story.body_current(wom, "Charge", total, f_cl - 6, s[3][1] - 2, start="head")
    fx.ground_rings("ChargeRings", (0, 0, 0.05), total, [(1, 0.0), (W("charges", 3) - 4, 0.0), (W("charges", 3) + 6, 0.9), (s[4][0], 0.6), (s[4][1], 0.0)], radius=5.0, spacing=0.7)
    f_gr = W("ground", 7)
    fx.ground_rings("FlatRings", FLAT + Vector((-3.0, 1.2, 0.05)), total, [(1, 0.0), (f_gr - 8, 0.0), (f_gr, 1.0), (s[8][1], 1.0), (s[8][1] + 4, 0.0)], radius=7.0, spacing=0.8, period=16)
    story.sky_bolt("GroundHit", FLAT + Vector((-4, 5, 26)), FLAT + Vector((-3.0, 1.2, 0)), f_gr - 8, width=0.05, seed=21, light=3000)
    story.body_current(flat, "FlatZap", total, s[8][0] - 2, s[8][1] - 8, start="head")
    # the car: bolt on the roof, current over the shell
    roof = CAR + Vector((0.3, -0.05, 1.47))
    story.sky_bolt("CarHit", roof + Vector((3, 6, 24)), roof, f_met, width=0.05, seed=31, dur=12, light=1800)
    ctr = CAR + Vector((0, 0, 0.75))
    for i, (x0, x1) in enumerate(((-0.1, -1.35), (0.3, 0.25), (0.6, 1.3), (-0.5, -0.45))):
        raw = [CAR + Vector((x0, -0.1, 2.2)), CAR + Vector((x0 + (x1 - x0) * 0.25, -0.5, 2.0))]
        raw += [CAR + Vector((x0 + (x1 - x0) * (0.25 + 0.75 * k / 9), -1.6, 1.4 - 1.15 * k / 9)) for k in range(10)]
        path = story.hug_path(raw, ctr, car_meshes)
        path = fx.smooth([roof, *path, Vector((path[-1].x, path[-1].y - 0.03, 0.03))], 2)
        fx.current_along(f"Shell{i}", path, total, f_met + 1, f_met + 44, random.Random(i))
    fx.ground_rings("CarRings", CAR + Vector((0, 0, 0.05)), total, [(1, 0.0), (f_met + 2, 0.0), (f_met + 6, 1.0), (f_met + 30, 0.7), (f_met + 44, 0.0)], radius=6.0, spacing=0.8, period=14)

    # ---- signs
    story.cross("NoCrouch", (0, -0.42, 0.5), 0.33, (0.25, -1, 0), W("out", 9) - 2, s[9][1] - 4)
    story.sign("Lab30", "30 MIN", CAR + Vector((-0.15, -1.05, 1.5)), 0.1, f0=W("thirty", 13) - 2, f1=s[13][1] + 2)

    # ---- camera anchors
    w.anchor("hair", story.tracker(wom, (0, 0, 0.17)), 0.24)
    w.anchor("woman", story.tracker(wom, height=1.18, bone="hip"), 0.56)
    w.anchor("body", story.tracker(wom, height=0.98, bone="hip"), 0.62)
    w.anchor("woman_face", story.tracker(iw, (-0.03, 0, 0.05)), 0.24)
    w.anchor("her_face", story.tracker(wom, (0, 0, 0.12)), 0.24)
    w.anchor("sky", (15.0, 55.0, 20.0), 17.0)
    w.anchor("tree", tuple(TRUNK + Vector((0.5, 0, 1.6))), 1.45)
    w.anchor("treetop", tuple(TRUNK + Vector((0.5, 0, 6.2))), 4.4)
    w.anchor("trunk", tuple(UNDER + Vector((0.0, 0.1, 1.12))), 0.66)
    w.anchor("man", story.tracker(man, (0, 0, -0.05)), 0.4)
    w.anchor("flat", tuple(FLAT + Vector((0, 0, 0.15))), 0.92)
    w.anchor("rings", tuple(FLAT + Vector((-0.9, 0.4, 0.1))), 1.7)
    w.anchor("crouch", (0, -0.15, 0.5), 0.5)
    w.anchor("run", story.tracker(rw, height=0.95, bone="hip"), 0.85)
    w.anchor("car", tuple(CAR + Vector((-0.2, -0.6, 0.95))), 1.75)
    w.anchor("car_window", story.tracker(iw, (0, 0, 0.02)), 0.42)
    w.anchor("hat", tuple(TRUNK + Vector((1.0, -0.9, 3.2))), 0.42)
