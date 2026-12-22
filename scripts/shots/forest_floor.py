"""'Never Sleep On The Forest Floor' (forest_floor): a fir wood at dusk + a soil cutaway stage (STG) + a small Earth (GLOBE).
The man lies on bare ground (M), on the stage his body heat streams into cold soil, then he builds a leaf bed (BED)."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, common, effects as fx, outdoor, story
from shots import power_line as pl
from shots import quicksand as qs
from shots import stuck_ring as sr

M = Vector((0, 0, 0))
BED = Vector((-3.6, 0.6, 0))
STG = Vector((80, 0, 40))
GLOBE = Vector((110, 0, 40))
R_G = 2.6
SIDE = -1.35                                 # lying across the picture, head to the right


def build_stage(rnd):
    """A slab of forest floor cut open: litter on top, dark soil face toward the camera."""
    soil = outdoor.pbr_material("dirt_floor", 1.1, name="SoilFace", tint=(0.5, 0.9, 0.55))
    for n in soil.node_tree.nodes:
        if n.type == "MAPPING":
            n.inputs["Rotation"].default_value = (math.radians(90), 0, 0)
    story.box("Soil", STG + Vector((-3.2, -0.5, -2.2)), STG + Vector((3.2, 3.0, -0.012)), soil)
    top = outdoor.pbr_material("forest_ground_04", 1.6, name="StageTop")
    outdoor.plane("StageTop", 0, top, loc=tuple(STG + Vector((0, 1.25, -0.006))), sx=6.4, sy=3.5)
    pts = [STG + Vector((rnd.uniform(-2.4, 2.4), rnd.uniform(-0.49, 1.6), 0.006)) for _ in range(900)]
    story.leaves("StageLeaf", pts, rnd)
    stones = story.principled("SoilStone", (0.2, 0.18, 0.16), rough=0.85)
    for i in range(26):
        b = story.ball(f"Stone{i}", rnd.uniform(0.02, 0.07), STG + Vector((rnd.uniform(-2, 2), -0.49, rnd.uniform(-1.5, -0.12))), stones, seg=14)
        b.scale = (rnd.uniform(0.8, 1.5), 0.5, rnd.uniform(0.6, 1))
    root = story.principled("RootM", (0.16, 0.09, 0.05), rough=0.8)
    for i in range(9):
        x = rnd.uniform(-1.9, 1.9)
        p = [STG + Vector((x + 0.16 * k * rnd.uniform(-1, 1), -0.505, -0.03 - k * 0.12)) for k in range(6)]
        sr.tube(f"Root{i}", fx.smooth(p, 3), rnd.uniform(0.004, 0.012), root)


def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    cast = w.script["roster"]
    rnd = random.Random(7)
    st = story.clean_set("forest", lambda p: p.y > 4.2, seed=6, sky=0.4, sun=(58, -38), sun_power=1.0)
    sun, sky = st["sun"].data, st["sky"]
    dawn = s[12][0]
    for f, e, k, c in ((1, 1.1, 0.34, (0.55, 0.7, 1.0)), (dawn - 1, 1.1, 0.34, (0.55, 0.7, 1.0)), (dawn, 4.2, 1.15, (1.0, 0.83, 0.6))):
        sun.energy, sky.default_value, sun.color = e, k, c
        for d, p in ((sun, "energy"), (sun, "color"), (sky, "default_value")):
            d.keyframe_insert(p, frame=f)
    build_stage(rnd)
    qs.world_switch(sc, [(s[3][0], s[3][1]), (s[4][0], s[8][1])], total)
    story.leaves("Litter", [Vector((rnd.uniform(-5.5, 2.5), rnd.uniform(-2.5, 3.0), 0.008)) for _ in range(1500)], rnd)

    # ---------------------------------------------------------------- the ground steals his heat (shots 1-2)
    man = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    arms = {**man.off("l", 0.5, 0.05, -0.55), **man.off("r", 0.5, 0.05, -0.55)}
    for f, z in ((1, 0.1), (4, 0.0), (7, 0.035), (11, 0.0), (s[2][1], 0.0)):
        story.lie(man, f, M, SIDE, lift=z, **arms)
    f_steal = W("steal", 2)
    man.P.pose(f_steal, head=(0, 0, 0))
    man.P.pose(f_steal + 7, head=(16, 0, -10))
    story.seen(man, [(1, s[2][1])])
    story.warm(man, [(1, 0.75), (f_steal - 4, 0.6), (s[2][1], 0.18)])
    ax = Matrix.Rotation(SIDE, 3, "Z") @ Vector((0, 1, 0))                     # from the hips to the head
    sd = Matrix.Rotation(SIDE, 3, "Z") @ Vector((1, 0, 0))
    ps = []
    for i in range(46):
        u, v = rnd.uniform(-0.75, 0.7), rnd.choice((-1, 1)) * rnd.uniform(0.16, 0.26)
        a = M + ax * u + sd * v
        ps.append([a + Vector((0, 0, 0.12)), a + sd * v * 0.5 + Vector((0, 0, 0.05)), a + sd * v * rnd.uniform(1.2, 2.6) + Vector((0, 0, 0.02)),
                   a + sd * v * rnd.uniform(2.6, 4.6) + ax * rnd.uniform(-0.2, 0.2) + Vector((0, 0, 0.015))])
    story.flow("HeatOut", ps, total, 1, s[2][1], [(0, (1, 0.35, 0.03)), (0.5, (1, 0.1, 0.02)), (1, (0.25, 0.05, 0.6))], width=0.014, speed=0.7, strength=9, fade=1)

    # ---------------------------------------------------------------- cutaway stage (3, 5-8)
    big = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    A = STG + Vector((0, -0.16, 0))
    f_sq, f_soup = W("squashes", 5), W("tucked", 8)
    lift = [(s[3][0], 0.0), (s[4][1], 0.0), (s[5][0] - 1, 0.0), (s[5][0], 0.11), (f_sq - 2, 0.11), (f_sq + 8, 0.02), (s[6][1], 0.02), (s[7][0], 0.0), (s[8][1], 0.0)]
    for f, z in lift:
        story.lie(big, f, A, -math.pi / 2, lift=z, **arms)
    big.P.pose(W("zipper", 6), head=(6, 0, 0))
    big.P.pose(W("zipper", 6) + 6, head=(30, 0, 0))
    big.P.pose(s[6][1], head=(24, 0, 0))
    story.warm(big, [(s[3][0], 1.0), (s[3][1], 0.45), (s[5][0], 1.0), (f_sq, 1.0), (s[6][1], 0.35), (s[7][0], 0.6), (s[8][1], 0.1)])
    story.seen(big, [(s[3][0], s[3][1]), (s[5][0], s[8][1])])
    down = []
    for i in range(34):
        x = -0.82 + 1.62 * (i + rnd.random()) / 34
        z1 = -rnd.uniform(0.7, 1.5)
        down.append([A + Vector((x, -0.37, 0.1))] + [A + Vector((x + rnd.uniform(-0.07, 0.07), -0.36, z1 * k / 5)) for k in range(1, 6)])
    st_heat = [(0, (1, 0.4, 0.04)), (0.35, (1, 0.12, 0.02)), (0.7, (0.4, 0.05, 0.7)), (1, (0.02, 0.15, 1.0))]
    story.flow("Drain3", down, total, s[3][0], s[3][1], st_heat, width=0.02, speed=0.6, strength=8, fade=2)
    story.flow("Drain5", down[::2], total, f_sq + 4, s[6][1], st_heat, width=0.02, speed=0.6, strength=7)
    story.flow("Drain7", down, total, s[7][0], s[8][1], [(0, (0.9, 0.35, 0.1)), (0.25, (0.1, 0.4, 1.0)), (1, (0.0, 0.15, 1.0))], width=0.024, speed=2.4, strength=10, fade=2)
    # the puffy jacket layer under him: baffles that go flat, air that leaves
    nylon = story.principled("Nylon", (0.75, 0.09, 0.03), rough=0.32, coat=0.25)
    cells = []
    for i in range(12):
        b = story.ball(f"Baffle{i}", 1.0, STG + Vector((-0.34 + i * 0.098, -0.2, 0.0)), nylon, seg=40)
        b.modifiers.new("Folds", "DISPLACE")
        tx = bpy.data.textures.get("NylonFolds") or bpy.data.textures.new("NylonFolds", "CLOUDS")
        tx.noise_scale = 0.35
        b.modifiers["Folds"].texture, b.modifiers["Folds"].strength = tx, 0.12
        d = i * 0.3
        for f, zz, xx in ((s[5][0], 0.075, 0.056), (f_sq - 2 + d, 0.075, 0.056), (f_sq + 7 + d, 0.014, 0.066), (s[6][1], 0.012, 0.066)):
            b.scale, b.location.z = (xx, 0.3, zz), STG.z + zz * 0.9
            b.keyframe_insert("scale", frame=f)
            b.keyframe_insert("location", frame=f)
        cells.append(b)
    pl.show(cells, s[5][0], s[6][1] + 1)
    air = qs.clear_mat("AirBubble", (0.75, 0.9, 1.0), 0.28, rough=0.05, emit=0.5)
    for i in range(30):
        f0 = f_sq + rnd.randint(0, 44)
        x = rnd.uniform(-0.35, 0.72)
        b = story.ball(f"Air{i}", rnd.uniform(0.012, 0.03), STG + Vector((x, -0.52, 0.05)), air, seg=20)
        anim.keys(b, "location", [(f0, tuple(STG + Vector((x, -0.53, 0.04)))), (f0 + 12, tuple(STG + Vector((x + rnd.uniform(-0.1, 0.1), -0.6, 0.2)))),
                                  (f0 + 30, tuple(STG + Vector((x + rnd.uniform(-0.25, 0.25), -0.62, 0.62))))])
        pl.show([b], f0, min(f0 + 30, s[6][1] + 1))
    # wet leaves and drops (7-8)
    wet = story.leaves("Wet", [STG + Vector((rnd.uniform(-1.1, 1.2), rnd.uniform(-0.5, -0.33), rnd.uniform(0.012, 0.05))) for _ in range(150)], rnd, wet=True)
    drop_m = story.principled("DropM", (0.6, 0.8, 0.95), rough=0.02)
    dn = drop_m.node_tree.nodes["Principled BSDF"].inputs
    dn["Transmission Weight"].default_value, dn["IOR"].default_value = 1.0, 1.33
    drops = []
    for i in range(110):
        b = story.ball(f"Drop{i}", rnd.uniform(0.004, 0.011), STG + Vector((rnd.uniform(-1.0, 1.1), rnd.uniform(-0.51, -0.33), rnd.uniform(0.03, 0.065))), drop_m, seg=16)
        b.scale.z = 0.75
        drops.append(b)
    pl.show(wet + drops, s[7][0], s[8][1] + 1)
    # shot 8: a wet leaf on his face, he peels it off
    face = lambda: big.head_w(s[8][0]) + Vector((0.09, -0.02, 0.135))                         # noqa: E731
    fl = story.leaves("FaceLeaf", [face()], rnd, scale=(2.2, 2.2), wet=True, tilt=0.05)[0]
    fl.rotation_euler = (0.3, 0.25, 0.5)
    p0, p1 = Vector(fl.location), Vector(fl.location) + Vector((-0.12, -0.22, 0.24))
    anim.keys(fl, "location", [(s[8][0], tuple(p0)), (f_soup + 4, tuple(p0)), (f_soup + 16, tuple(p1)), (s[8][1], tuple(p1 + Vector((-0.03, 0, 0.02))))])
    pl.show([fl], s[7][0], s[8][1] + 1)
    hand = dict(r=big.headp + Vector((-0.06, -0.2, 0.07)))
    big.P.pose(s[8][0], **arms)
    story.reach(big, f_soup + 3, **hand, **big.grip("r", 35, 15))
    story.reach(big, f_soup + 16, r=big.headp + Vector((-0.2, -0.42, -0.08)))
    story.reach(big, s[8][1], r=big.headp + Vector((-0.2, -0.44, -0.08)), head=(6, 0, 0))

    # ---------------------------------------------------------------- warming an entire planet (4)
    em = bpy.data.materials.new("EarthM")
    em.use_nodes = True
    nt, b = em.node_tree, em.node_tree.nodes["Principled BSDF"]
    pic = common.asset("textures", "earth_blue_marble", "earth_day.jpg")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(pic)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R_G, location=tuple(GLOBE))
    g = bpy.context.active_object
    g.name = "Globe"
    g.data.shade_smooth()
    g.data.materials.append(em)
    anim.keys(g, "rotation_euler", [(s[4][0], (math.radians(50), 0, 0.4)), (s[4][1], (math.radians(50), 0, 0.75))])
    tiny = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    T = GLOBE + Vector((0, -0.1, R_G - 0.06))
    for f in (s[4][0], s[4][1]):
        story.lie(tiny, f, T, -math.pi / 2, **{**arms, "upperleg_l": (14, 0, 0), "upperleg_r": (14, 0, 0)})
    tiny.P.pose(W("thank", 4), head=(0, 0, 0))
    tiny.P.pose(W("thank", 4) + 8, head=(10, 0, -30))
    story.warm(tiny, [(1, 0.9), (s[4][1], 0.5)])
    story.seen(tiny, [(s[4][0], s[4][1])])
    rays = []
    for i in range(40):
        a, r0 = rnd.uniform(-0.38, 0.38), R_G + 0.03
        yb = rnd.uniform(-0.05, 0.5)
        rays.append([GLOBE + Vector((math.sin(a) * r0 * math.cos(yb * k), -math.sin(yb * k) * r0, math.cos(a) * r0 * math.cos(yb * k))) * 1.0 for k in (0.4, 1.0, 1.7, 2.4)])
    story.flow("PlanetHeat", rays, total, s[4][0], s[4][1], st_heat, width=0.025, speed=0.6, strength=7, fade=2)

    # ---------------------------------------------------------------- the bed (9-13)
    f_pile, f_on, f_more, f_two = W("Pile", 9), W("top", 9), W("add", 10), W("two", 10)
    hgt = [(s[9][0], 0.12), (f_pile, 0.2), (f_on - 6, 0.5), (f_on + 4, 0.36), (s[10][0] + 4, 0.34), (f_more, 0.34), (f_more + 12, 0.6), (total, 0.6)]
    H = lambda f: story.anim_eval(hgt, f)                                                    # noqa: E731
    pile = story.empty("Pile", BED)
    shape = lambda u, v: max(0.0, (1 - abs(u) ** 3.2) * (1 - abs(v) ** 2.6)) ** 0.5            # noqa: E731
    base = outdoor.pbr_material("forest_leaves_02", 1.1, name="PileBase")
    nx, ny = 60, 30
    vs = [(-1.2 + 2.4 * i / nx, -0.62 + 1.24 * j / ny, shape(-1 + 2 * i / nx, -1 + 2 * j / ny) * (0.93 + 0.1 * rnd.random())) for j in range(ny + 1) for i in range(nx + 1)]
    mound = qs.mesh_obj("Mound", vs, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)], base, smooth=True)
    mound.location = BED
    pts = []
    for _ in range(2600):
        u, v = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
        pts.append((u * 1.2, v * 0.62, shape(u, v)))
    lv = story.leaves("BedLeaf", [BED + Vector((x, y, 0)) for x, y, _ in pts], rnd, scale=(0.8, 1.7), tilt=0.6)
    for f in sorted({f for f, _ in hgt} | set(range(f_pile, f_on + 6, 4)) | set(range(f_more, f_more + 14, 4))):
        mound.scale = (1, 1, H(f))
        mound.keyframe_insert("scale", frame=f)
    # leaves ride on the mound: one shared empty with a z scale (their own size stays because they sit on its surface)
    pile.scale = (1, 1, 1)
    for o, (x, y, z) in zip(lv, pts):
        for f in (s[9][0], f_pile, f_on - 6, f_on + 4, f_more, f_more + 12):
            o.location.z = z * H(f) + 0.012
            o.keyframe_insert("location", index=2, frame=f)
    br, brm = [], outdoor._variants("dry_branches_medium_01")
    for i in range(16):
        o = outdoor.scatter_one("dry_branches_medium_01", f"BedBranch{i}", (BED.x + rnd.uniform(-0.8, 0.8), BED.y + rnd.uniform(-0.45, 0.45)), rnd.uniform(0, 360), rnd.uniform(0.5, 0.8), rnd)
        z = shape((o.location.x - BED.x) / 1.2, (o.location.y - BED.y) / 0.62)
        f0 = f_pile - 6 + i * 3
        for f, dz in ((f0, 1.3), (f0 + 9, 0.0)):
            o.location.z = z * H(f) * 0.8 + dz
            o.keyframe_insert("location", index=2, frame=f)
        for f in (f_on - 6, f_on + 4, f_more, f_more + 12):
            if f > f0 + 9:
                o.location.z = z * H(f) * 0.8
                o.keyframe_insert("location", index=2, frame=f)
        pl.show([o], max(f0, s[9][0]))
        br.append(o)
    for i, y in enumerate((-0.8, 0.8)):                                       # log frame
        outdoor._place("dead_tree_trunk", f"BedLog{i}", (BED.x, BED.y + y), 0, 0.42)
    guy = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    B0 = BED + Vector((0.2, 1.35, 0))
    up = lambda k: dict(l=(0.25, -0.45, 1.15 + 0.45 * k), r=(-0.25, -0.45, 1.15 + 0.45 * k))  # noqa: E731
    story.stand(guy, s[9][0], B0, 0.0, head=(20, 0, 0))
    for i, f in enumerate(range(s[9][0], f_on - 16, 9)):
        story.reach(guy, f, **up(i % 2), head=(24, 0, 0), spine_02=(14 - 10 * (i % 2), 0, 0))
    story.reach(guy, f_on - 14, **up(0), head=(16, 0, 0), spine_02=(4, 0, 0))
    guy.put(f_on - 14, B0, 0.0)
    lay = lambda f, z, **k: story.lie(guy, f, BED + Vector((0.05, 0, 0)), -math.pi / 2, lift=z, **{**arms, **k})   # noqa: E731
    e0 = guy.p.root.rotation_euler.copy()
    guy.put_hip(f_on - 6, BED + Vector((0.05, 0.5, 1.15)), -0.8, story.rad(-45))
    lay(f_on, H(f_on) * 0.9)
    for f in (f_on + 4, s[10][0] + 4, f_more, f_more + 12, s[11][0] - 8):
        lay(f, H(f) * 0.93 - 0.02)
    del e0
    f11, f12 = s[11][0], s[12][0]
    sit = dict(upperleg_l=(-80, 0, 0), lowerleg_l=(8, 0, 0), upperleg_r=(-74, 0, 0), lowerleg_r=(16, 0, 0))
    seat = BED + Vector((0.0, 0, 0.6 * 0.95 + 0.1))
    knees = {**guy.off("l", 0.05, 0.55, -0.35), **guy.off("r", 0.05, 0.55, -0.35)}
    f_resc = W("rescuers", 11)
    for f, hd in ((f11, (6, 0, 0)), (f_resc - 6, (6, 0, 0)), (f_resc + 4, (0, 0, -40)), (s[11][1], (0, 0, -46))):
        guy.put_hip(f, seat, -math.pi / 2 + 1.0, story.rad(-14))
        guy.P.pose(f, **sit, **knees, head=hd, spine_02=(6, 0, 0))
    stretch = {**guy.off("l", 0.62, 0.1, 0.72), **guy.off("r", 0.62, 0.1, 0.72)}
    f_bug = W("bugs", 12)
    guy.put_hip(f12, seat, -math.pi / 2 + 1.1, story.rad(-14))
    guy.P.pose(f12, **sit, **knees, head=(10, 0, 0), spine_02=(8, 0, 0))
    guy.P.pose(f12 + 16, **stretch, head=(-14, 0, 0), spine_02=(-10, 0, 0))
    guy.P.pose(f_bug - 6, **stretch, head=(-8, 0, 0), spine_02=(-8, 0, 0))
    guy.P.pose(f_bug + 8, **knees, head=(24, 0, 0), spine_02=(4, 0, 0))
    guy.put_hip(total, seat, -math.pi / 2 + 1.1, story.rad(-14))
    guy.P.pose(total, **sit, **knees, head=(20, 0, 0), spine_02=(4, 0, 0))
    story.warm(guy, [(s[9][0], 0.0), (f_on, 0.0), (s[10][0] + 8, 0.55), (f_two, 0.9), (s[10][1], 0.9), (s[11][0] + 8, 0.25), (f12 - 1, 0.25), (f12, 0.0)])
    story.seen(guy, [(s[9][0], total)])
    mk = pl.principled("TwoFt", story.YELLOW, rough=0.5, emit=0.6)
    ruler = sr.straight_arrow("Ruler", BED + Vector((0.95, -1.0, 0.02)), BED + Vector((0.95, -1.0, 0.61)), mk, thick=0.018)
    for o in ruler:
        o.visible_shadow = False
    pl.show(ruler, f_two - 2, s[10][1] + 4)
    story.sign("Lab2ft", "2 FEET", BED + Vector((0.55, -1.02, 0.85)), 0.17, f0=f_two - 1, f1=s[10][1] + 4)
    # hat, lantern, searcher
    hat, _ = outdoor._place("fishermans_hat", "Hat", (0, 0), 0, 1.13)
    hat.location = guy.head_w(f11) + Vector((0, 0.0, 0.145))
    from shots import mosquito_magnet as mm
    hat.rotation_euler.z = -0.6
    bpy.context.view_layer.update()
    mm.pin(hat, guy.rig, guy.p.bone("head"), f11)
    pl.show([hat, *hat.children_recursive], f11, total + 1)
    lan, _ = outdoor._place("Lantern_01", "Lantern", (BED.x + 1.35, BED.y - 0.75))
    fx.point_light("LanternLight", BED + Vector((1.3, -0.95, 0.35)), (1.0, 0.6, 0.25), 0.05, [(1, 14.0), (f12 - 1, 14.0), (f12, 0.0)])
    pl.show([lan, *lan.children_recursive], s[9][0], total + 1)
    her = story.person(cast["female"], (0, 0, 0), 1.68)
    H0, H1 = BED + Vector((-1.2, 9.5, 0)), BED + Vector((-0.6, 5.6, 0))
    torch = {**her.off("r", 0.05, 0.75, -0.1)}
    her.walk(f11 - 4, s[11][1] + 6, H0, H1, step=10, swing=20, **torch, **her.off("l", 0.3, 0.3, 0.75))
    story.seen(her, [(f11 - 4, s[11][1])])
    ld = bpy.data.lights.new("Torch", "SPOT")
    ld.color, ld.spot_size, ld.shadow_soft_size, ld.energy = (1.0, 0.93, 0.8), math.radians(34), 0.03, 900.0
    lo = bpy.data.objects.new("Torch", ld)
    sc.collection.objects.link(lo)
    for i, f in enumerate(range(f11 - 4, s[11][1] + 8, 12)):
        sc.frame_set(f)
        p = her.bone_w("hand_r") + Vector((0, -0.08, 0.02))
        lo.location = p
        d = BED + Vector((1.2 * math.sin(i * 1.3), -0.5, 0.8)) - p
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        lo.keyframe_insert("location", frame=f)
        lo.keyframe_insert("rotation_euler", frame=f)
    pl.show([lo], f11 - 4, s[11][1] + 1)
    bulb = story.ball("TorchBulb", 0.03, (0, 0, 0), fx.arc_material("TorchM", (1.0, 0.95, 0.85), 1.0), seg=16)
    bulb.data.materials[0] = pl.xray.glow("TorchGlow", (1.0, 0.95, 0.85), strength=60, alpha=1.0)
    bulb.parent = lo
    pl.show([bulb], f11 - 4, s[11][1] + 1)

    # ---------------------------------------------------------------- bugs (12-13)
    sc.frame_set(s[13][0])
    bpy.context.view_layer.update()
    chest = guy.bone_w("spine_03") + (guy.bone_w("spine_03") - guy.bone_w("hip")).normalized() * 0.02
    fwd = Matrix.Rotation(-math.pi / 2 + 1.1, 3, "Z") @ Vector((0, -1, 0))
    hero = chest + fwd * 0.17
    root, meshes = pl.import_scaled(("models", "bee", "scene.gltf"), "Bee", 0.035, tuple(hero))
    hit, loc, nrm, *_ = sc.ray_cast(bpy.context.view_layer.depsgraph, hero + fwd * 0.5, -fwd)
    if hit:
        hero = loc
    root.location += hero + fwd * 0.012 - Vector(root.matrix_world.translation) if False else Vector((0, 0, 0))
    bug = story.empty("BugHero", hero)
    pivot_all = []
    import mathutils
    mn, mx = pl.yw.bounds(meshes)
    c = (Vector(mn) + Vector(mx)) / 2
    holder = story.empty("BeeHold", c)
    story.keep(root, holder)
    holder.location = hero + fwd * 0.012
    q = fwd.to_track_quat("Z", "Y")
    holder.rotation_euler = q.to_euler()
    pivot_all.append(holder)
    objs = [holder, *holder.children_recursive]
    for i in range(16):                                                           # a column of them over the bed and his legs
        h2 = story.empty(f"BeeWalk{i}", (0, 0, 0))
        for m_ in meshes:
            d = m_.copy()
            d.animation_data_clear()
            bpy.context.scene.collection.objects.link(d)
            d.parent = h2
            d.matrix_parent_inverse.identity()
            d.matrix_basis = Matrix.Translation(-c) @ m_.matrix_world.copy() if False else (mathutils.Matrix.Translation(-(holder.matrix_world.inverted() @ holder.matrix_world.translation)) @ holder.matrix_world.inverted() @ m_.matrix_world)
            objs.append(d)
        k = i / 16
        a = rnd.uniform(-0.5, 0.5)
        y = -0.56 + 0.18 * (i % 3)
        zf = lambda x: shape(x / 1.2, y / 0.62) * 0.6 + 0.045                                    # noqa: E731
        for f in range(f12, total + 1, 6):
            x = -1.05 + ((k * 2.1 + (f - f12) * 0.0045) % 2.1)
            h2.location = BED + Vector((x, y, zf(x)))
            h2.rotation_euler = (0, -0.2 * x, math.pi / 2 + a * 0.3 + 0.2 * math.sin(f * 0.6 + i))
            h2.keyframe_insert("location", frame=f)
            h2.keyframe_insert("rotation_euler", frame=f)
    pl.show(objs, f12, total + 1)
    anim.keys(holder, "scale", [(s[13][0], (1, 1, 1)), (W("Five", 13), (1.15,) * 3), (total, (1.15,) * 3)])
    gold = pl.principled("Gold", (1.0, 0.68, 0.08), metal=0.6, rough=0.25, emit=0.7)
    right = Vector((0, 0, 1)).cross(-fwd)
    f5 = W("Five", 13)
    for i in range(5):
        o = story.star(f"Star{i}", tuple(hero + fwd * 0.05 + Vector((0, 0, 0.085)) + Vector((1, 0.1, 0)).normalized() * (i - 2) * 0.034), 0.016, gold)
        o.rotation_euler = (0, 0, story.yaw_to(Vector((0.25, -1, 0))))
        sr.pop_in([o], f5 - 2 + i * 3, total + 1)

    # ---------------------------------------------------------------- camera anchors
    w.anchor("ground_heat", tuple(M + ax * 0.38 + Vector((0, -0.05, 0.12))), 0.6)
    w.anchor("man", tuple(M + ax * 0.1 + Vector((0, 0, 0.12))), 1.0)
    w.anchor("cut_man", tuple(STG + Vector((-0.02, -0.4, -0.3))), 1.0)
    w.anchor("cut_soil", tuple(STG + Vector((0.1, -0.5, -0.35))), 0.6)
    w.anchor("planet", tuple(GLOBE + Vector((0, 0, 1.5))), 2.1)
    w.anchor("jacket", tuple(STG + Vector((0.2, -0.45, 0.07))), 0.36)
    w.anchor("man_face", story.tracker(big, (0.08, 0, 0.03)), 0.27)
    w.anchor("leaves", tuple(STG + Vector((0.2, -0.45, 0.04))), 0.3)
    w.anchor("bed", tuple(BED + Vector((0, 0, 0.62))), 1.25)
    w.anchor("guy", tuple(BED + Vector((0.1, -0.1, 0.95))), 0.95)
    w.anchor("searcher", tuple(H1 + Vector((-0.2, 1.4, 1.2))), 1.2)
    w.anchor("bug", tuple(hero + Vector((-0.02, 0, 0.13))), 0.2)
