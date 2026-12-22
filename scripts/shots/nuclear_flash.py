"""'If You See A Nuclear Flash, Do This' (nuclear_flash): the wet street set (power_line) with an apartment block; the flash and
the shock wave come from far behind the block, both people drop behind concrete barriers, then shelter in a cut-open brick
building on the light-blue stage (STG): basement and middle floor glow green."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, effects as fx, outdoor, story
from shots import power_line as pl
from shots import quicksand as qs
from shots import stuck_ring as sr

STG = Vector((80, 0, 40))
BLAST = Vector((-14, 150, 0))
MB, WB = Vector((-0.92, 0.42, 0)), Vector((1.12, 0.3, 0))         # where they lie behind the barriers
M0, W0 = Vector((-0.75, -0.9, 0)), Vector((0.75, -0.75, 0))
FACADE = Vector((-10.5, 13.5, 0.13))
DOOR = FACADE + Vector((10.5, 0, 0))


def dome_material(total, f0, f1):
    """The shock front: bent, brightened air at the rim of an expanding dome."""
    q = fx.Nodes("ShockAir")
    lw = q.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    nz = q.n("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 5.0, 6.0
    q.link(q.n("ShaderNodeTexCoord").outputs["Object"], nz.inputs["Vector"])
    v = q.n("ShaderNodeValue")
    for f, x in ((f0 - 1, 0.0), (f0 + 5, 1.0), (f1 - 6, 1.0), (f1, 0.0)):
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    rim = q.math("POWER", lw.outputs["Facing"], 5.0)
    amp = q.math("MULTIPLY", q.math("MULTIPLY", rim, q.math("ADD", 0.45, nz.outputs["Fac"])), v.outputs[0])
    return q.glow((1.0, 0.82, 0.62), q.math("MULTIPLY", amp, 2.4))


def dust_sheet(name, w_, h, color, strength, keys):
    """A soft drifting wall of dust (additive noise), standing in the XZ plane."""
    q = fx.Nodes(name + "M")
    tc = q.n("ShaderNodeTexCoord")
    nz = q.n("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.2, 7.0
    q.link(tc.outputs["Object"], nz.inputs["Vector"])
    sep = q.n("ShaderNodeSeparateXYZ")
    q.link(tc.outputs["Generated"], sep.inputs[0])
    ed = lambda c: q.math("MULTIPLY", q.math("MULTIPLY", c, q.math("SUBTRACT", 1.0, c)), 4.0)          # noqa: E731
    v = q.n("ShaderNodeValue")
    for f, x in keys:
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    a = q.math("MULTIPLY", q.math("POWER", nz.outputs["Fac"], 2.5), q.math("MULTIPLY", ed(sep.outputs["X"]), ed(sep.outputs["Z"])))
    m = q.glow(color, q.math("MULTIPLY", q.math("MULTIPLY", a, v.outputs[0]), strength))
    o = qs.mesh_obj(name, [(-w_ / 2, 0, 0), (w_ / 2, 0, 0), (w_ / 2, 0, h), (-w_ / 2, 0, h)], [(0, 1, 2, 3)], m)
    o.visible_shadow = False
    return o


def green_mat(total, keys):
    q = fx.Nodes("SafeGreen")
    lw = q.n("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.4
    v = q.n("ShaderNodeValue")
    for f, x in keys:
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    return q.glow((0.05, 1.0, 0.3), q.math("MULTIPLY", q.math("ADD", 0.1, q.math("MULTIPLY", lw.outputs["Facing"], 0.5)), v.outputs[0]))


def build_shelter():
    """Three floors and a basement, cut open toward the camera: brick, concrete slabs, earth round the basement."""
    def upright(tid, tile, name, tint=None):
        m = outdoor.pbr_material(tid, tile, name=name, tint=tint)
        for n in m.node_tree.nodes:
            if n.type == "MAPPING":
                n.inputs["Rotation"].default_value = (math.radians(90), 0, 0)
        return m
    brick = upright("red_brick_03", 1.4, "ShelterBrick")
    wall = upright("concrete_pavement", 2.6, "ShelterWall", tint=(0.5, 0.4, 1.35))
    slab = upright("concrete_pavement", 1.2, "ShelterSlab")
    soil = upright("dirt_floor", 1.2, "ShelterSoil", tint=(0.5, 0.95, 0.6))
    B = lambda n, a, b, m: story.box(n, STG + Vector(a), STG + Vector(b), m, bevel=0.012)       # noqa: E731
    floor = outdoor.pbr_material("weathered_planks", 1.6, name="ShelterFloor")
    for i, z in enumerate((-2.6, 0.0, 2.6, 5.2, 7.8)):
        B(f"Slab{i}", (-3.2, -0.9, z - 0.18), (3.2, 2.6, z), slab)
        if i < 4:
            B(f"Back{i}", (-3.2, 2.45, z), (3.2, 2.6, z + 2.42), wall)
            outdoor.plane(f"Floor{i}", 0, floor, loc=tuple(STG + Vector((0, 0.85, z + 0.004))), sx=5.9, sy=3.4)
            for k in (-1, 1):
                B(f"Side{i}{k}", (min(3.2 * k, 2.95 * k), -0.9, z), (max(3.2 * k, 2.95 * k), 2.6, z + 2.42), brick if i else wall)
            for k in (-1, 1):                                                   # inner walls make a middle room
                if i:
                    B(f"Inner{i}{k}", (1.18 * k - 0.05, -0.55, z), (1.18 * k + 0.05, 2.45, z + 2.42), wall)
    for k in (-1, 1):
        B(f"Earth{k}", (min(3.2 * k, 7.5 * k), -0.9, -4.4), (max(3.2 * k, 7.5 * k), 2.6, -0.04), soil)
    B("EarthLow", (-7.5, -0.9, -4.4), (7.5, 2.6, -2.8), soil)
    outdoor.plane("ShelterPave", 0, outdoor.pbr_material("pavement_02", 1.6, name="ShelterPaveM"), loc=tuple(STG + Vector((0, 0.85, -0.03))), sx=15, sy=3.5)
    for i, (fold, x, y, z, r) in enumerate((("painted_wooden_shelves", -2.4, 2.1, -2.6, 0), ("wooden_table_02", 1.9, 1.7, -2.6, 0), ("metal_toolbox", 2.0, 1.7, -1.8, 20),
                                            ("wooden_table_02", 0.2, 1.6, 2.6, 0), ("painted_wooden_chair_01", -0.6, 1.3, 2.6, 60), ("potted_plant_02", 2.3, 1.6, 2.6, 0),
                                            ("painted_wooden_shelves", -2.4, 2.1, 0.0, 0), ("potted_plant_02", 2.2, 1.7, 0.0, 0), ("wooden_table_02", -2.0, 1.5, 5.2, 0))):
        r0, _ = outdoor._place(fold, f"In{i}_{fold}", (0, 0), r)
        r0.location += STG + Vector((x, y, z))
    for i, (x, z, e) in enumerate(((0.0, -0.45, 70.0), (0, 2.2, 16.0), (0, 4.8, 24.0), (0, 7.4, 16.0), (-2.1, 2.2, 10), (2.1, 2.2, 10), (-2.1, 4.8, 10), (2.1, 4.8, 10))):
        ld = bpy.data.lights.new(f"Room{i}", "AREA")
        ld.energy, ld.size, ld.color = e, 1.6 if i == 0 else 0.7, (1.0, 0.88, 0.72)
        o = bpy.data.objects.new(f"Room{i}", ld)
        bpy.context.scene.collection.objects.link(o)
        o.location = STG + Vector((x, 0.4, z))


def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    cast = w.script["roster"]
    rnd = random.Random(3)
    pl.wet_street(sc)
    sky = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"]
    wins = story.apartment(FACADE, cols=7, floors=3, door=3)
    ff = bpy.data.lights.new("FrontFill", "SUN")
    ff.energy, ff.angle = 0.9, math.radians(70)
    fob = bpy.data.objects.new("FrontFill", ff)
    sc.collection.objects.link(fob)
    fob.rotation_euler = (math.radians(62), 0, math.radians(14))
    fob.visible_glossy = False
    for i, (x, y, r) in enumerate(((-0.78, 1.02, 3), (0.82, 0.98, -4))):
        outdoor._place("concrete_road_barrier", f"Barrier{i}", (x, y), r)
    build_shelter()
    stage = [(s[10][0], s[10][1]), (W("inside", 11), s[11][1]), (s[13][0], total)]
    qs.world_switch(sc, stage, total)

    # ---------------------------------------------------------------- light: flash, then an orange glow that fades
    f7, f8 = s[7][0], s[8][0]
    for f, v in ((1, 30.0), (8, 26.0), (18, 10.0), (34, 3.0), (s[2][0] + 6, 1.0), (total, 1.0)):
        sky.default_value = v
        sky.keyframe_insert("default_value", frame=f)
    fl = bpy.data.lights.new("FlashSun", "SUN")
    fl.angle, fl.color = 0.01, (1.0, 0.95, 0.86)
    fo = bpy.data.objects.new("FlashSun", fl)
    sc.collection.objects.link(fo)
    for f, e, el in ((1, 90, 82), (5, 90, 79), (22, 34, 66), (s[2][1], 9, 62), (s[4][1], 5, 62), (f7, 3.5, 62), (s[9][0], 0.8, 62), (total, 0.4, 62)):
        fl.energy = e
        fl.keyframe_insert("energy", frame=f)
        fo.rotation_euler = (math.radians(-el), 0, math.radians(6))                 # shines from +Y (behind the block) toward us
        fo.keyframe_insert("rotation_euler", frame=f)
    heat = [(1, 1.0), (30, 0.85), (s[3][0], 0.55), (s[4][0], 0.42), (f7, 0.25), (s[9][0], 0.08)]
    cap = story.cloud_ball("Fireball", BLAST + Vector((0, 0, 30)), 1.0, heat, rough=0.4)
    anim.keys(cap, "scale", [(1, (12, 12, 11)), (20, (20, 20, 17)), (s[3][0], (27, 27, 18)), (s[3][1], (33, 33, 20)), (s[9][0], (42, 42, 24))])
    anim.keys(cap, "location", [(1, tuple(BLAST + Vector((0, 0, 26)))), (s[3][0], tuple(BLAST + Vector((0, 0, 46)))), (s[9][0], tuple(BLAST + Vector((0, 0, 82))))])
    stem = story.cloud_ball("Stem", BLAST, 1.0, [(f, x * 0.75) for f, x in heat], rough=0.3)
    anim.keys(stem, "scale", [(1, (5, 5, 10)), (s[3][0], (9, 9, 24)), (s[9][0], (12, 12, 44))])
    anim.keys(stem, "location", [(1, tuple(BLAST + Vector((0, 0, 10)))), (s[3][0], tuple(BLAST + Vector((0, 0, 24)))), (s[9][0], tuple(BLAST + Vector((0, 0, 42))))])
    foot = story.cloud_ball("Foot", BLAST + Vector((0, 0, 1)), 1.0, [(f, x * 0.4) for f, x in heat], rough=0.45)
    anim.keys(foot, "scale", [(1, (8, 8, 4)), (s[3][0], (30, 30, 8)), (s[9][0], (52, 52, 12))])
    pl.show([cap, stem, foot], 1, s[9][1] + 1)
    # the expanding dome (shot 3), arriving at the barriers on "shock"
    f_bl, f_sh = W("blast", 3), W("shock", 7)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1.0, location=tuple(BLAST))
    dome = bpy.context.active_object
    dome.name = "ShockDome"
    dome.data.shade_smooth()
    dome.data.materials.append(dome_material(total, s[3][0], f_sh + 6))
    dome.visible_shadow = False
    R = (BLAST - Vector((0, 0, 0))).length
    anim.keys(dome, "scale", [(s[3][0], (26, 26, 26)), (f_bl, (44, 44, 44)), (s[3][1], (80,) * 3), (s[6][1], (R - 30,) * 3), (f_sh + 1, (R,) * 3), (f_sh + 8, (R + 30,) * 3)])
    pl.show([dome], s[3][0], f_sh + 8)

    # ---------------------------------------------------------------- people on the street
    man = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    wom = story.person(cast["female"], (0, 0, 0), 1.68)
    back = math.pi                                                         # facing +Y, toward the flash
    film = lambda k=0.0: man.off("r", -0.1, 0.72, 0.12 + k, pole=(-0.5, 0.2, -1))              # noqa: E731
    yw = back - 0.9
    story.stand(man, 1, M0, yw, head=(0, 0, 0), **film(-0.25), **man.hang("l"))
    shade = man.arm("l", man.headp + Vector((0.02, -0.2, 0.17)), pole=(0.8, 0, -0.6))
    man.P.pose(9, **shade, head=(12, 0, 0), spine_02=(-6, 0, 0))
    man.P.pose(s[2][0] + 8, **shade, **film(0.05), head=(4, 0, 0), spine_02=(0, 0, 0))
    man.P.pose(W("few", 2), **man.hang("l"), **film(0.12), head=(-2, 0, 0))
    man.put(s[3][1], M0, yw)
    man.P.pose(s[3][1], **man.hang("l"), **film(0.12), head=(-2, 0, 0))
    man.put(s[4][0] + 2, M0, 0.75)
    man.P.pose(s[4][0] + 2, **film(0.12), head=(0, 0, 0))
    story.stand(wom, 1, W0, back - 0.4)
    wom.put(12, W0, 0.45)
    eyes = {**wom.arm("l", wom.headp + Vector((0.05, -0.14, 0.06)), pole=(0.8, 0, -0.6)), **wom.arm("r", wom.headp + Vector((-0.05, -0.14, 0.06)), pole=(-0.8, 0, -0.6))}
    wom.P.pose(12, **eyes, head=(18, 0, 0), spine_02=(12, 0, 0))
    wom.P.pose(s[2][0] + 10, **eyes, head=(18, 0, 0), spine_02=(12, 0, 0))
    wom.relaxed(s[3][0], head=(4, 0, 30))
    f_film = W("filming", 4)
    near = M0 + Vector((0.95, -0.25, 0))
    story.stand(wom, s[4][0] - 6, near, story.yaw_to(M0 - near) + 0.3)
    wom.P.pose(f_film - 8, **wom.off("r", 0.1, 0.4, 0.55), **wom.hang("l"), head=(4, 0, 0))
    wom.P.pose(f_film, **wom.off("r", -0.2, 0.85, 0.0), head=(8, 0, 0), spine_02=(10, 0, 0))
    man.P.pose(f_film, **film(0.12))
    man.P.pose(f_film + 5, **man.off("r", 0.15, 0.4, -0.7), head=(16, 0, -20))
    ph = pl.phone("Phone")
    sc.frame_set(W("few", 2))
    bpy.context.view_layer.update()
    ph.location = man.bone_w("middle_01_r") + Vector((0, 0, 0.05))
    ph.rotation_euler = (0, 0, yw)
    bpy.context.view_layer.update()
    pl.mm.pin(ph, man.rig, man.p.bone("hand_r"), W("few", 2))
    fx.curl_hand(man.rig, "r", [(1, 45), (f_film + 3, 45), (f_film + 8, 15)])
    story.hide_keys([ph, *ph.children_recursive], [(1, False), (f_film + 3, True)])
    # shots 5-8: drop and cover
    f5, f_drop = s[5][0], W("Drop", 5)
    cover = lambda a: {**a.arm("l", a.headp + Vector((0.07, 0.1, 0.1)), pole=(1, -0.3, 0.3)), **a.arm("r", a.headp + Vector((-0.07, 0.1, 0.1)), pole=(-1, -0.3, 0.3))}     # noqa: E731
    for a, at, yaw, hgt in ((man, MB, math.pi / 2, 0.85), (wom, WB, -math.pi / 2, 0.8)):
        up = yaw + (0.25 if a is man else -0.25)
        a.put(f5 - 5, at + Vector((-0.5 if a is man else 0.5, -0.1, 0)), up)
        a.relaxed(f5 - 5, **a.off("l", 0.2, 0.6, -0.2), **a.off("r", 0.2, 0.6, -0.2))
        a.put_hip(f_drop + 4, at + Vector((-0.2 if a is man else 0.2, 0, 0.5)), yaw, story.rad(48))
        a.P.pose(f_drop + 4, **a.off("l", 0.25, 0.75, 0.2), **a.off("r", 0.25, 0.75, 0.2), upperleg_l=(-34, 0, 0), lowerleg_l=(60, 0, 0), upperleg_r=(-10, 0, 0), lowerleg_r=(50, 0, 0), head=(-20, 0, 0))
        story.lie(a, f_drop + 11, at, yaw, face_down=True, **a.off("l", 0.35, 0.3, 0.75), **a.off("r", 0.35, 0.3, 0.75), head=(-12, 0, 0))
        a.P.pose(f_drop + 24, **cover(a), head=(0, 0, 0))
        story.lie(a, s[9][0] - 2, at, yaw, face_down=True, **cover(a))
    f_hug = W("Hug", 6)
    spread = {**man.off("l", 0.66, 0.06, 0.45), **man.off("r", 0.66, 0.06, 0.45)}
    man.P.pose(s[6][0], **cover(man))
    man.P.pose(f_hug, **spread, head=(0, 0, 55))
    man.P.pose(s[6][1] - 6, **spread, head=(0, 0, 58))
    man.P.pose(s[7][0] + 8, **cover(man), head=(0, 0, 0))
    man.yelp(1, 0)
    for f, d in ((6, 14), (s[2][1], 8), (s[3][0], 6), (s[4][1], 10), (f5, 14), (s[6][0], 0)):
        man.yelp(f, d)
    # shot 9 on the street: they get up and look at the falling dust; shot 11 he strips off the dust at the door
    f9, f11, f_in = s[9][0], s[11][0], W("inside", 11)
    for a, at in ((man, M0 + Vector((0.2, -0.5, 0))), (wom, W0 + Vector((0, -0.5, 0)))):
        story.stand(a, f9 - 1, at, 0.0, head=(-24, 0, 0))
        a.relaxed(s[9][1], head=(-20, 0, 10))
        a.put(s[9][1] + 4, at, 0.0)
    D = Vector((DOOR.x + 1.5, DOOR.y - 1.5, 0.13))
    story.stand(man, f11 - 5, D, 0.25, head=(10, 0, 0))
    man.put(f_in + 1, D, 0.25)
    for i, f in enumerate(range(f11, f_in, 7)):
        k = i % 2
        story.reach(man, f, l=(0.05 - 0.1 * k, -0.24, 1.05 + 0.35 * k), r=(-0.05 + 0.12 * k, -0.24, 1.38 - 0.35 * k), head=(20, 0, 8 * (1 - 2 * k)))
    story.seen(man, [(1, s[9][1] + 3), (f11 - 4, f_in - 1), (s[12][0], s[12][1])])
    story.seen(wom, [(1, s[9][1] + 3)])
    man.put(s[12][0] + 1, Vector((40, 60, 0)), 0.0)

    # ---------------------------------------------------------------- the wave passes (7), windows (8)
    lv = story.leaves("Fly", [Vector((0, 0, 0))] * 170, rnd, scale=(0.8, 1.8), tilt=3)
    for o in lv:
        x, z, d = rnd.uniform(-5, 5), rnd.uniform(0.15, 3.2), rnd.uniform(-3, 26)
        f0 = f_sh + round(d * 0.7)
        y0, y1 = 10.0, -9.0
        r = Vector(o.rotation_euler)
        dur = rnd.randint(11, 20)
        anim.keys(o, "location", [(f0, (x, y0, z)), (f0 + dur, (x + rnd.uniform(-1, 1), y1, z + rnd.uniform(-0.4, 1.0)))])
        anim.keys(o, "rotation_euler", [(f0, tuple(r)), (f0 + dur, tuple(r + Vector((rnd.uniform(6, 16), rnd.uniform(6, 16), 5))))])
        pl.show([o], f0, f0 + dur)
    for i, (y, z) in enumerate(((6.5, 0.0), (3.0, 0.0), (1.5, 0.0), (-0.4, 0.0), (-1.6, 0))):
        d = dust_sheet(f"Dust{i}", 16, 6.5, (0.85, 0.7, 0.52), 1.5, [(1, 0.0), (f_sh - 3 + i, 0.0), (f_sh + 4 + i, 1.0), (s[8][0], 0.6), (s[9][0], 0.12), (s[9][1], 0.0)])
        anim.keys(d, "location", [(f_sh - 4, (-3 + i, y + 2, z)), (s[9][1], (2 + i, y - 1.5, z))])
        pl.show([d], f_sh - 4, s[9][1] + 1)
    f_sud = W("suddenly", 8)
    glass = story.principled("Shard", (0.75, 0.9, 0.95), rough=0.03)
    gb = glass.node_tree.nodes["Principled BSDF"].inputs
    gb["Transmission Weight"].default_value, gb["Alpha"].default_value = 0.6, 0.75
    for k in range(230):
        o0 = rnd.choice(wins)
        P = [o0.matrix_world @ Vector(c) for c in o0.bound_box]
        mn, mx = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
        p = Vector((rnd.uniform(mn[0], mx[0]), mn[1] - 0.05, rnd.uniform(mn[2], mx[2])))
        r = rnd.uniform(0.05, 0.2)
        me = bpy.data.meshes.new(f"Shard{k}")
        me.from_pydata([(rnd.uniform(-r, r), 0, rnd.uniform(-r, r)), (rnd.uniform(-r, r), 0.004, r), (r, 0, rnd.uniform(-r, r)), (0, 0.006, -r)], [], [(0, 1, 2), (0, 2, 3)])
        me.materials.append(glass)
        o = bpy.data.objects.new(f"Shard{k}", me)
        sc.collection.objects.link(o)
        v = Vector((rnd.uniform(-1.6, 1.6), rnd.uniform(-7.5, -2.0), rnd.uniform(-0.3, 2.4)))
        sp = Vector((rnd.uniform(-7, 7), rnd.uniform(-7, 7), rnd.uniform(-7, 7)))
        ks, rs = [], []
        for f in range(f_sud, s[8][1] + 3, 4):
            t = (f - f_sud) / 24 * 0.45                                    # slow motion
            q = p + v * t + Vector((0, 0, -4.9 * t * t))
            q.z = max(q.z, 0.15)
            ks.append((f, tuple(q)))
            rs.append((f, tuple(sp * t)))
        anim.keys(o, "location", ks)
        anim.keys(o, "rotation_euler", rs)
        pl.show([o], f_sud, s[8][1] + 2)

    # ---------------------------------------------------------------- fallout (9, 11, 12)
    ash = [story.principled("AshA", (0.55, 0.53, 0.46), rough=0.9), pl.xray.glow("AshGlow", (0.55, 1.0, 0.15), strength=2.6, alpha=0.95)]
    kinds = []
    for i, m in enumerate(ash):
        b = story.ball(f"AshSrc{i}", 0.011, (0, 0, -60), m, seg=8)
        kinds.append(b)
    def flakes(name, n, box, f0, f1, fall, extra=None):
        out = []
        for i in range(n):
            o = bpy.data.objects.new(f"{name}{i}", kinds[1 if rnd.random() < 0.45 else 0].data)
            sc.collection.objects.link(o)
            k = rnd.uniform(0.4, 1.3)
            o.scale = (k, k * rnd.uniform(0.5, 1), k * 0.5)
            p = Vector([rnd.uniform(*b) for b in box])
            sw = rnd.uniform(0, 6)
            ks = []
            for f in range(f0, f1 + 9, 8):
                z = p.z - fall * (f - f0) / 24
                ks.append((f, (p.x + 0.12 * math.sin(f * 0.07 + sw), p.y, max(z, 0.02))))
            anim.keys(o, "location", ks)
            o.visible_shadow = False
            pl.show([o], f0, f1 + 1)
            out.append(o)
        return out
    flakes("Fall9", 420, ((-3.2, 3.2), (-1.8, 6), (0.6, 8.5)), f9, s[9][1], 0.45)
    ch = Vector((D.x, D.y - 0.12, 1.1))
    for i in range(170):                                                        # dust knocked off his clothes
        f0 = f11 + rnd.randint(-2, max(4, f_in - f11 - 10))
        o = bpy.data.objects.new(f"Off{i}", kinds[1].data)
        sc.collection.objects.link(o)
        k = rnd.uniform(0.3, 0.8)
        o.scale = (k, k, k)
        p = ch + Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.12, 0), rnd.uniform(-0.3, 0.42)))
        v = Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.6, -0.1), rnd.uniform(0, 0.6)))
        anim.keys(o, "location", [(f0 + j * 4, tuple(p + v * (j / 6) + Vector((0, 0, -2.2 * (j / 6) ** 2)))) for j in range(6)])
        o.visible_shadow = False
        pl.show([o], f0, min(f_in, f0 + 21))
    fd = W("fades", 12)
    street_ash = flakes("Fall12", 520, ((-4.5, 4.5), (-4, 8), (0.02, 3.5)), s[12][0], s[12][1], 0.2)
    ground_glow = fx.ground_rings("Unused", (0, 0, -5), total, [(1, 0.0)], radius=0.5)
    bpy.data.objects.remove(ground_glow)
    q = fx.Nodes("AshField")
    nz = q.n("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 3.0, 8.0
    q.link(q.n("ShaderNodeTexCoord").outputs["Object"], nz.inputs["Vector"])
    gv = q.n("ShaderNodeValue")
    for f, x in ((s[12][0], 1.0), (fd - 4, 1.0), (s[12][1], 0.08)):
        gv.outputs[0].default_value = x
        gv.outputs[0].keyframe_insert("default_value", frame=f)
    am = q.glow((0.4, 1.0, 0.1), q.math("MULTIPLY", q.math("MULTIPLY", q.math("POWER", nz.outputs["Fac"], 4.5), gv.outputs[0]), 2.4))
    fld = [outdoor.plane("AshField", 0, am, loc=(0, 3, 0.02), sx=30, sy=9), outdoor.plane("AshWalk", 0, am, loc=(0, -3.6, 0.142), sx=30, sy=4.6)]
    for o in fld:
        o.visible_shadow = False
    pl.show(fld, s[12][0], s[12][1] + 1)
    for i, o in enumerate(street_ash):                                          # the flakes go out one after another
        if i % 5:
            f = fd + round((s[12][1] - fd) * rnd.random())
            anim.keys(o, "scale", [(f - 5, tuple(o.scale)), (f, (0.001,) * 3)])

    # ---------------------------------------------------------------- signs
    story.sign("LabTimer", "10 MINUTES", (0.05, -1.7, 2.35), 0.23, f0=W("ten", 9) - 2, f1=s[9][1] + 3)
    n_h = 4
    for i, txt in enumerate(("1 HOUR", "7 HOURS", "24 HOURS")):
        a = s[12][0] + 4 if i == 0 else fd + (i - 1) * 14
        b = fd if i == 0 else (fd + 14 if i == 1 else s[12][1] + 4)
        story.sign(f"LabH{i}", txt, (0.0, -1.2, 2.2), 0.3, f0=a, f1=b, tilt=math.radians(-22))
    f_ba, f_mi = W("Basement", 10), W("middle", 10)
    g1 = green_mat(total, [(s[10][0], 0.0), (f_ba - 4, 0.0), (f_ba + 4, 1.0), (s[10][1], 1.0), (s[10][1] + 1, 0.0)])
    g2 = green_mat(total, [(s[10][0], 0.0), (f_mi - 4, 0.0), (f_mi + 4, 1.0), (s[10][1], 1.0), (s[10][1] + 1, 0.0)])
    zone = [story.box("SafeA", STG + Vector((-2.9, -0.8, -2.55)), STG + Vector((2.9, 2.4, -0.25)), g1), story.box("SafeB", STG + Vector((-1.1, -0.5, 2.65)), STG + Vector((1.1, 2.4, 4.95)), g2)]
    for o in zone:
        o.visible_shadow = False
    pl.show(zone, s[10][0], s[10][1] + 1)
    story.sign("LabBase", "BASEMENT", STG + Vector((0, -1.0, -0.95)), 0.34, plate=(0.08, 0.75, 0.25), ink=(1, 1, 1), f0=f_ba - 2, f1=s[10][1] + 1)
    story.sign("LabMid", "MIDDLE", STG + Vector((0, -1.0, 4.2)), 0.34, plate=(0.08, 0.75, 0.25), ink=(1, 1, 1), f0=f_mi - 2, f1=s[10][1] + 1)

    # ---------------------------------------------------------------- in the basement (11, 13)
    im = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    iw = story.person(cast["female"], (0, 0, 0), 1.68)
    base = STG + Vector((0, 0.35, -2.6))
    for a, x, yaw in ((im, -0.5, 0.18), (iw, 0.55, -0.22)):
        for f, hd in ((s[10][0], (0, 0, 0)), (f_in, (4, 0, -14 if a is im else 14)), (s[11][1], (0, 0, 0)), (s[13][0], (0, 0, 20 if a is im else -26))):
            story.stand(a, f, base + Vector((x, 0, 0)), yaw, head=hd)
        story.seen(a, [(s[10][0], s[10][1]), (f_in, s[11][1]), (s[13][0], total)])
    f_can, f_den = W("cancel", 13), W("dentist", 13)
    im.relaxed(f_can, head=(-4, 0, 0), **im.off("l", 0.3, 0.42, -0.42), **im.off("r", 0.3, 0.42, -0.42))
    im.relaxed(f_den - 6, head=(0, 0, 0), **im.off("l", 0.3, 0.42, -0.42), **im.off("r", 0.3, 0.42, -0.42))
    im.relaxed(f_den + 6, head=(-10, 0, 0), **im.arm("r", im.headp + Vector((-0.09, -0.2, -0.02)), pole=(-0.8, 0, -0.6)))
    im.relaxed(total, head=(-12, 0, 6), **im.arm("r", im.headp + Vector((-0.09, -0.2, -0.02)), pole=(-0.8, 0, -0.6)))
    iw.relaxed(f_den + 8, head=(6, 0, -34))
    iw.relaxed(total, head=(8, 0, -36))
    for f, d in ((s[13][0], 2), (f_can, 6), (f_den, 2), (f_den + 5, 9), (total, 10)):
        im.yelp(f, d)

    # ---------------------------------------------------------------- camera anchors
    w.anchor("flash", (0.0, 0.6, 1.35), 1.55)
    w.anchor("man", story.tracker(man, height=1.3, bone="hip"), 0.62)
    w.anchor("both", (0.05, -0.8, 1.2), 1.15)
    w.anchor("wave", (-9.0, 70.0, 26.0), 34.0)
    w.anchor("barrier", (0.1, 0.55, 0.45), 1.35)
    w.anchor("man_face", story.tracker(man, (0.0, 0, 0.0)), 0.33)
    w.anchor("windows", (0.0, 13.4, 5.6), 3.9)
    w.anchor("dust", (0.0, 0.0, 2.2), 1.9)
    w.anchor("timer", (0.05, -1.3, 1.75), 1.15)
    w.anchor("building", tuple(STG + Vector((0, 0, 2.5))), 4.6)
    w.anchor("jacket", tuple(D + Vector((0, 0, 1.15))), 0.62)
    w.anchor("shelter", tuple(base + Vector((0.05, 0, 1.15))), 1.15)
    w.anchor("street", (0.0, -0.6, 1.0), 2.3)
    w.anchor("grin", story.tracker(im, (0.05, 0, 0.02)), 0.33)


def effects(w):
    """The shock wave shakes the camera."""
    f = w.word("shock", shot=7) + 1
    cam, rnd = bpy.context.scene.camera, random.Random(2)
    for i in range(24):
        a = 0.05 * (1 - i / 24) ** 2 if i else 0.0
        cam.delta_location = (rnd.uniform(-a, a), rnd.uniform(-a, a), rnd.uniform(-a, a))
        cam.keyframe_insert("delta_location", frame=f + i)
    cam.delta_location = (0, 0, 0)
    cam.keyframe_insert("delta_location", frame=f - 1)
    cam.keyframe_insert("delta_location", frame=f + 24)
