"""'Never Swim Straight Back From A Rip Current' (rip_current): a beach seen from the sea. Sand = +Y, open water = -Y (camera side).
Swell and foam lines roll toward the sand everywhere except in the rip lane |x| < 2.3 (as in real life: the calm-looking gap),
where a glowing blue stream runs out to sea."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, effects as fx, outdoor, story
from shots import power_line as pl
from shots import quicksand as qs
from shots import stuck_ring as sr

LANE, LAM, SPEED = 2.3, 5.2, 0.055                         # half width of the rip, wave length (m), wave travel per frame (m)
OUT = Vector((6.2, -8.6, 0))                               # where the pull lets go
SHORE = Vector((3.4, 0.5, 0))


def sand_z(y):
    if y < 0:
        return max(-2.6, 0.13 * y)
    return 1.1 * (1 - math.exp(-y / 9.0))


def build_beach(total, sc):
    mat = outdoor.pbr_material("sand_01", 2.2, name="BeachSand", fade=(44, 62), tint=(0.5, 0.95, 1.15))
    xs = [i * 2.0 for i in range(-32, 33)]
    ys = [-70, -50, -35, -25] + [-22 + 0.75 * i for i in range(80)] + [40, 46, 54, 64]
    vs = [(x, y, sand_z(y)) for y in ys for x in xs]
    n = len(xs)
    fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    o = qs.mesh_obj("Sand", vs, fs, mat)
    o.data.shade_smooth()

    # water: denser grid near the action
    def axis(lo, hi, dense, step, coarse):
        a, x = [], lo
        while x < hi:
            a.append(x)
            x += step if dense[0] <= x < dense[1] else coarse
        return a + [hi]
    xs, ys = axis(-46, 46, (-11, 12), 0.14, 0.7), axis(-60, 2.4, (-16, 2.4), 0.14, 0.6)
    vs = [(x, y, 0.0) for y in ys for x in xs]
    n = len(xs)
    fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    q = fx.Nodes("Sea")
    M = q.math
    geo = q.n("ShaderNodeNewGeometry")
    sep = q.n("ShaderNodeSeparateXYZ")
    q.link(q.n("ShaderNodeTexCoord").outputs["Object"], sep.inputs[0])
    X, Y, clk = sep.outputs["X"], sep.outputs["Y"], fx.clock(q, total)

    def nz(scale, detail, sy=1.0, move=0.0, dist=0.0):
        a, cb = q.n("ShaderNodeTexNoise"), q.n("ShaderNodeCombineXYZ")
        a.inputs["Scale"].default_value, a.inputs["Detail"].default_value, a.inputs["Distortion"].default_value = scale, detail, dist
        q.link(X, cb.inputs[0])
        q.link(M("SUBTRACT", M("MULTIPLY", Y, sy), M("MULTIPLY", clk, move)), cb.inputs[1])
        q.link(M("MULTIPLY", clk, 0.012), cb.inputs[2])
        q.link(cb.outputs[0], a.inputs["Vector"])
        return a.outputs["Fac"]

    wob = M("MULTIPLY", M("SUBTRACT", nz(0.16, 2.0), 0.5), 5.0)
    phase = M("FRACT", M("DIVIDE", M("SUBTRACT", M("ADD", Y, wob), M("MULTIPLY", clk, SPEED)), LAM))    # 0..1, crest at 1 -> front of the wave
    crest = M("POWER", phase, 7.0)
    trail = M("MULTIPLY", M("POWER", phase, 1.6), 0.42)
    out_lane = M("MULTIPLY", M("SUBTRACT", M("ABSOLUTE", M("ADD", X, M("MULTIPLY", M("SUBTRACT", nz(0.5, 2.0), 0.5), 1.4))), LANE - 0.4), 1.3, clamp=True)
    near = M("MULTIPLY", M("ADD", Y, 17.0), 0.11, clamp=True)
    lace = nz(3.4, 8.0, 1.0, SPEED * 0.8, 0.7)
    foam = M("MULTIPLY", M("SUBTRACT", M("ADD", M("ADD", crest, trail), M("MULTIPLY", M("SUBTRACT", lace, 0.5), 2.4)), 0.62), 3.4, clamp=True)
    foam = M("MULTIPLY", foam, M("MULTIPLY", out_lane, near))
    wash = M("MULTIPLY", M("MULTIPLY", M("ADD", Y, 1.4), 0.9, clamp=True), M("MULTIPLY", M("SUBTRACT", lace, 0.4), 4.0, clamp=True))
    foam = M("MAXIMUM", foam, wash)
    deep = q.ramp(M("DIVIDE", M("ADD", Y, 26.0), 26.0, clamp=True), [(0.0, (0.004, 0.075, 0.14)), (0.45, (0.008, 0.17, 0.24)), (0.8, (0.03, 0.34, 0.37)), (1.0, (0.22, 0.52, 0.48))])
    mix = q.n("ShaderNodeMix", data_type="RGBA")
    q.link(foam, mix.inputs[0])
    q.link(deep, mix.inputs[6])
    mix.inputs[7].default_value = (0.88, 0.93, 0.94, 1)
    b, out = q.n("ShaderNodeBsdfPrincipled"), q.n("ShaderNodeOutputMaterial")
    q.link(mix.outputs[2], b.inputs["Base Color"])
    q.link(M("ADD", 0.06, M("MULTIPLY", foam, 0.6)), b.inputs["Roughness"])
    b.inputs["IOR"].default_value = 1.33
    shal = M("MULTIPLY", M("SUBTRACT", 0.0, Y), 0.5, clamp=True)
    q.link(M("MAXIMUM", foam, M("ADD", 0.3, M("MULTIPLY", shal, 0.42))), b.inputs["Alpha"])
    bp = q.n("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.45, 0.09
    q.link(M("ADD", M("ADD", nz(1.7, 5.0, 1.5, 0.03), M("MULTIPLY", nz(7.0, 3.0, 1.3, 0.05), 0.22)), M("MULTIPLY", foam, 0.35)), bp.inputs["Height"])
    q.link(bp.outputs[0], b.inputs["Normal"])
    q.link(b.outputs[0], out.inputs[0])
    del geo
    sea = qs.mesh_obj("SeaSurface", vs, fs, q.m)
    sea.data.shade_smooth()
    # swell: the same phase as the foam, as geometry (Geometry Nodes would do; a driven shape is enough: sine displacement by a moving texture)
    g = sea.vertex_groups.new(name="Swell")
    for v in sea.data.vertices:
        x, y = v.co.x, v.co.y
        k = min(1.0, max(0.12, (abs(x) - LANE + 0.6) / 1.4)) * min(1.0, max(0.0, (1.6 - y) / 3.0)) * min(1.0, max(0.3, (y + 40) / 25))
        g.add([v.index], k, "REPLACE")
    e = bpy.data.objects.new("SwellMover", None)
    sc.collection.objects.link(e)
    size = LAM * 10 * math.sqrt(3) / (2 * math.pi)
    e.scale = (size,) * 3
    e.rotation_mode = "QUATERNION"
    e.rotation_quaternion = Vector((1, 1, 1)).rotation_difference(Vector((0, 1, 0)))
    for f in (1, total):
        e.location = (0, SPEED * f - LAM * 0.2, 0)
        e.keyframe_insert("location", frame=f)
    for fc in fx.fcurves(e):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    tx = bpy.data.textures.new("SwellT", "WOOD")
    tx.noise_basis_2, tx.wood_type = "SIN", "BANDS"
    ch = bpy.data.textures.new("ChopT", "CLOUDS")
    ch.noise_scale, ch.noise_depth = 0.9, 3
    for name, tex, st, grp in (("Swell", tx, 0.3, "Swell"), ("Chop", ch, 0.14, "")):
        d = sea.modifiers.new(name, "DISPLACE")
        d.texture, d.strength, d.mid_level, d.direction = tex, st, 0.5, "Z"
        d.vertex_group = grp
        d.texture_coords, d.texture_coords_object = "OBJECT", e if name == "Swell" else None
        if name == "Chop":
            e2 = bpy.data.objects.new("ChopMover", None)
            sc.collection.objects.link(e2)
            for f in (1, total):
                e2.location = (0.012 * f, SPEED * 0.6 * f, 0.02 * f)
                e2.keyframe_insert("location", frame=f)
            for fc in fx.fcurves(e2):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
            d.texture_coords_object = e2
    return sea


def bob(f, a=0.05):
    return a * math.sin(f * 0.16) + a * 0.5 * math.sin(f * 0.29 + 1)


def tread(a, f, x, y, yaw, up=0.0, i=0, arms=True, **bones):
    """Upright in deep water, head and shoulders out, hands sculling, legs cycling."""
    a.put(f, Vector((x, y, 0)), yaw, dz=-1.47 + up + bob(f))
    k = 1 if i % 2 else -1
    b = dict(upperleg_l=(-28 + 16 * k, 0, 0), lowerleg_l=(34 - 10 * k, 0, 0), upperleg_r=(-28 - 16 * k, 0, 0), lowerleg_r=(34 + 10 * k, 0, 0), head=(-6, 0, 0), spine_02=(0, 0, 0))
    if arms:
        b.update(a.off("l", 0.72 + 0.1 * k, 0.35, 0.06))
        b.update(a.off("r", 0.72 - 0.1 * k, 0.35, 0.06))
    b.update(bones)
    a.P.pose(f, **b)


STROKE = ((0.1, 0.06, 0.97), (0.08, 0.72, 0.35), (0.16, 0.5, -0.6), (0.42, -0.45, 0.1))       # reach, pull, push, recover (out, fwd, up)


def crawl(a, f0, f1, p, q, yaw, step=4, roll=6):
    """Front crawl from p to q (hips): arms a half cycle apart, flutter kick, the head up like a worried swimmer."""
    n = max(2, round((f1 - f0) / step))
    for i in range(n + 1):
        f = f0 + round((f1 - f0) * i / n)
        at = Vector(p).lerp(Vector(q), i / n)
        a.put_hip(f, Vector((at.x, at.y, -0.13 + bob(f, 0.03))), yaw, story.rad(80))
        l, r = STROKE[i % 4], STROKE[(i + 2) % 4]
        k = 1 if i % 2 else -1
        a.P.pose(f, **a.off("l", *l, pole=(0.5, 1, 0)), **a.off("r", *r, pole=(-0.5, 1, 0)), head=(-38, 0, 14 * (1 if i % 4 < 2 else -1)), spine_02=(-8, roll * k, 0),
                 upperleg_l=(11 * k, 0, 0), upperleg_r=(-11 * k, 0, 0), lowerleg_l=(10, 0, 0), lowerleg_r=(10, 0, 0))


def splashes(name, pts, f0, f1, rnd, power=1.0):
    """White drops thrown up at moving points: pts(f) -> list of world points."""
    m = story.principled("Drop", (0.9, 0.97, 1.0), rough=0.05)
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.8, 0.92, 1, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.25
    b = story.ball(name + "Src", 0.016, (0, 0, -90), m, seg=8)
    out = []
    for f in range(f0, f1, 3):
        for p in pts(f):
            for _ in range(5):
                o = bpy.data.objects.new(f"{name}_{f}", b.data)
                bpy.context.scene.collection.objects.link(o)
                k = rnd.uniform(0.4, 1.3)
                o.scale = (k, k, k * 1.4)
                v = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(1.2, 2.7))) * power
                n = 10
                anim.keys(o, "location", [(f + j * 2, tuple(Vector(p) + v * (j * 2 / 24) + Vector((0, 0, -4.9 * (j * 2 / 24) ** 2)))) for j in range(n // 2 + 1)])
                o.visible_shadow = False
                pl.show([o], f, f + n)
                out.append(o)
    return out


def fish(name, mat, belly):
    """A small sea bream: lofted body, forked tail, fins. Faces -X... length 0.3 m."""
    prof = [(0.0, 0.004, 0.006), (0.03, 0.022, 0.03), (0.08, 0.032, 0.055), (0.14, 0.03, 0.062), (0.2, 0.02, 0.045), (0.25, 0.009, 0.02), (0.27, 0.005, 0.016)]
    vs, fs, seg = [], [], 14
    for x, wy, h in prof:
        for k in range(seg):
            a = 2 * math.pi * k / seg
            vs.append((x, wy * math.sin(a), h * math.cos(a) + 0.004))
    for i in range(len(prof) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            fs.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    n = len(vs)
    vs += [(0.265, 0, 0), (0.35, 0.004, 0.062), (0.315, 0, 0.0), (0.35, -0.004, -0.058)]
    fs += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    n = len(vs)
    vs += [(0.07, 0, 0.055), (0.11, 0, 0.092), (0.2, 0, 0.066), (0.21, 0, 0.045), (0.13, 0, -0.055), (0.17, 0, -0.085), (0.2, 0, -0.045)]
    fs += [(n, n + 1, n + 2, n + 3), (n + 4, n + 5, n + 6)]
    o = qs.mesh_obj(name, vs, fs, mat)
    o.data.shade_smooth()
    ss = o.modifiers.new("S", "SUBSURF")
    ss.levels = ss.render_levels = 1
    del belly
    return o


def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    cast = w.script["roster"]
    rnd = random.Random(14)
    st = story.clean_set("beach", seed=4, hdri="spiaggia_di_mondello", sky=1.0, sky_turn=-126, sun=(48, -28), sun_power=2.6, fill=0.7)
    for o in st["objects"]:
        if o.name.startswith("Ground_"):
            o.hide_render = o.hide_viewport = True
    build_beach(total, sc)
    G = lambda x, y: Vector((x, y, sand_z(y)))                                                # noqa: E731
    for i, (fold, x, y, r, k) in enumerate((("coast_rocks_05", -13, 5.5, 30, 1.0), ("sand_rocks_small_01", 9.5, 3.4, 0, 1.0), ("shrub_02", -8, 17, 0, 1.3), ("shrub_03", 5.5, 18, 80, 1.3),
                                            ("shrub_04", 12, 17, 40, 1.4), ("shrub_02", -15, 19, 140, 1.5), ("wicker_basket_01", -4.1, 6.6, 20, 1.0), ("coast_rocks_05", 17, 6, 200, 0.9))):
        r0, _ = outdoor._place(fold, f"B{i}", (x, y), r, k)
        r0.location.z += sand_z(y) - 0.03
    towel_m = story.principled("Towel", (0.9, 0.15, 0.1), rough=0.95)
    tw, tw2 = [], story.principled("Towel2", (0.95, 0.93, 0.88), rough=0.95)
    TOW = G(-5.6, 6.0)
    for i in range(8):
        tw.append(story.box(f"Towel{i}", TOW + Vector((-0.85 + 0.21 * i, -0.45, 0.015)), TOW + Vector((-0.64 + 0.21 * i, 0.45, 0.035)), towel_m if i % 2 else tw2, bevel=0.004))

    # ---------------------------------------------------------------- the rip, made visible
    f_rip = s[2][0]
    lanes = []
    for i in range(26):
        x = rnd.uniform(-1.75, 1.75)
        fan = 1 + rnd.uniform(0.5, 1.6)
        p = [Vector((x * 1.9, -0.7, 0.05)), Vector((x * 1.15, -2.6, 0.09))]
        p += [Vector((x + 0.16 * math.sin(k * 1.1 + i), -2.6 - 1.7 * k, 0.1)) for k in range(1, 7)]
        p += [Vector((x * fan, -14.6, 0.1)), Vector((x * fan * 1.7, -16.4 - rnd.uniform(0, 1), 0.08))]
        lanes.append(p)
    blue = [(0, (0.1, 0.75, 1.0)), (0.5, (0.02, 0.4, 1.0)), (1, (0.02, 0.2, 0.9))]
    story.flow("RipSoft", lanes[::2], total, 1, f_rip + 8, blue, width=0.045, speed=0.35, strength=1.8, fade=3)
    story.flow("RipA", lanes, total, f_rip + 2, s[10][0] + 10, blue, width=0.06, speed=0.42, strength=4.2, packets=4, fade=8)
    story.flow("RipB", lanes[::2], total, s[10][0] + 4, s[11][1], blue, width=0.05, speed=0.35, strength=2.0, fade=6)

    # ---------------------------------------------------------------- the swimmer
    man = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    OUTW = -1.0
    help_ = lambda k: man.off("r", 0.35 + 0.3 * k, 0.05, 0.92, pole=(-1, 0.2, 0))               # noqa: E731
    # 1: dragged out, facing the camera, waving
    for i, f in enumerate(range(1, s[2][0] - 2, 6)):
        t = f / s[1][1]
        tread(man, f, 0.05, -5.2 - 2.6 * t, 0.15, i=i, **help_(1 if i % 2 else -1), head=(-10, 0, 10 - 20 * (i % 2)))
    # 2-3: he fights straight back (+Y) and still drifts out a little
    crawl(man, s[2][0] - 1, s[4][0] - 3, (0, -8.6, 0), (0.0, -9.5, 0), math.pi)
    # 4-6: treading, floaties on, drifting out
    f4, f5, f6, f7 = s[4][0], s[5][0], s[6][0], s[7][0]
    for i, f in enumerate(range(f4 - 2, f6 - 2, 7)):
        t = (f - f4) / (f6 - f4)
        hd = (-4, 0, 38) if f < W("floaties", 4) else ((14, 0, -30) if f < f5 else (6 * (i % 2), 0, 12 * (1 - 2 * (i % 2))))
        tread(man, f, 0.15, -7.6 - 2.2 * t, 0.1, i=i, head=hd)
    bored = {**man.arm("r", man.headp + Vector((-0.02, -0.17, -0.15)), pole=(-0.6, -0.3, -1)), **man.off("l", 0.6, 0.35, 0.05)}
    for i, f in enumerate(range(f6 + 1, f7 - 1, 7)):
        t = (f - f6) / (f7 - f6)
        tread(man, f, 0.15, -9.8 - 1.0 * t, 0.1, up=0.06, i=i, **bored, head=(4, 8, 14 if i % 3 else -10))
    # 7-8: fighting it, going nowhere
    crawl(man, f7, s[9][0] - 1, (0.1, -9.0, 0), (0.1, -9.25, 0), math.pi, step=3)
    # 9: sideways out of the lane
    crawl(man, s[9][0] + 1, s[10][0] - 2, (0.4, -8.8, 0), OUT, math.pi / 2)
    # 10: angle back to the sand
    d = (SHORE - OUT).normalized()
    crawl(man, s[10][0] + 4, s[11][0] - 2, OUT, OUT + d * 5.2, math.atan2(d.x, -d.y))
    # 11: on his back, waving
    f11, f_so = s[11][0], W("someone", 11)
    FL = Vector((0.4, -7.2, 0))
    for i, f in enumerate(range(f11, s[11][1] + 1, 7)):
        man.put_hip(f, FL + Vector((0, -0.6 * (f - f11) / (s[11][1] - f11), -0.13 + bob(f, 0.03))), 1.1, story.rad(-80))
        wv = W("wave", 11) - 4 <= f
        man.P.pose(f, **man.off("l", 0.75, 0.0, 0.25), **(man.off("r", 0.2 + 0.35 * (i % 2), 0.85, 0.35) if wv else man.off("r", 0.75, 0.0, 0.25)), head=(18, 0, 0), spine_02=(4, 0, 0),
                   upperleg_l=(-6, 0, 0), upperleg_r=(-10, 0, 0), lowerleg_l=(8, 0, 0), lowerleg_r=(12, 0, 0))
    # 12-13: up the beach along the water, casual
    f12, f13 = s[12][0], s[13][0]
    A, B = G(-3.0, 2.2), G(2.6, 2.6)
    man.put(f12 - 1, A, math.pi / 2)
    man.relaxed(f12 - 1)
    man.walk(f12, f13 + 14, A, B, step=11, swing=22)
    story.stand(man, f13 + 22, B, 0.35, head=(0, 0, 40))
    f_no = W("Nobody", 13)
    man.relaxed(f_no, head=(0, 0, 60))
    man.relaxed(f_no + 12, head=(4, 0, -38))
    man.relaxed(total, head=(2, 0, -30))
    story.seen(man, [(1, total)])

    # floaties: two orange rings on the upper arms (4-6)
    fl_m = story.principled("Floatie", (1.0, 0.2, 0.02), rough=0.22, coat=0.6)
    fls = []
    f_fl = W("floaties", 4)
    for side in ("l", "r"):
        bpy.context.scene.frame_set(f_fl)
        bpy.context.view_layer.update()
        a, b = man.bone_w(f"upperarm_{side}"), man.bone_w(f"lowerarm_{side}")
        dr = (b - a).normalized()
        for j, u in enumerate((0.42, 0.66)):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.074, minor_radius=0.042, major_segments=40, minor_segments=18, location=tuple(a.lerp(b, u)))
            o = bpy.context.active_object
            o.name = f"Floatie_{side}{j}"
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = dr.to_track_quat("Z", "Y")
            o.data.shade_smooth()
            o.data.materials.append(fl_m)
            bpy.context.view_layer.update()
            pl.mm.pin(o, man.rig, man.p.bone(f"upperarm_{side}"), f_fl)
            fls.append(o)
    pl.show(fls, f4, f7 - 1)
    # the duck overtakes him
    duck, dm = pl.import_scaled(("models", "rubber_duck", "scene.glb"), "Duck", 0.42, Vector((0, 0, 0)))
    dk = story.empty("DuckRide", (0, 0, 0))
    duck.parent = dk
    for f in range(f4 - 4, f7 + 1, 4):
        t = (f - f4) / (f5 - f4)
        dk.location = (0.85 + 0.1 * math.sin(f * 0.1), -5.6 - 2.6 * t if t < 1 else -8.2 - 1.6 * (t - 1), -0.05 + bob(f + 6, 0.04))
        dk.rotation_euler = (0.1 * math.sin(f * 0.2), 0.12 * math.cos(f * 0.17), 0.25 * math.sin(f * 0.07))
        dk.keyframe_insert("location", frame=f)
        dk.keyframe_insert("rotation_euler", frame=f)
    pl.show(dm, f4 - 3, f7 - 1)

    def hands(f):
        sc.frame_set(f)
        return [Vector((p.x, p.y, 0.05)) for p in (man.bone_w("hand_l"), man.bone_w("hand_r")) if -0.25 < p.z < 0.2]
    for n, a, b in (("SpA", s[2][0], s[4][0] - 6), ("SpB", f7, s[9][0] - 6), ("SpC", s[9][0] + 3, s[10][0] - 6), ("SpD", s[10][0] + 5, f11 - 8)):
        splashes(n, hands, a, b, rnd)

    # ---------------------------------------------------------------- arrows, signs, fish
    red = pl.principled("RedArrow", (1.0, 0.04, 0.03), rough=0.4, emit=1.0)
    yel = pl.principled("YelArrow", story.YELLOW, rough=0.4, emit=0.8)
    grn = pl.principled("GrnArrow", (0.05, 0.9, 0.25), rough=0.4, emit=0.9)
    ar = sr.straight_arrow("BackArrow", Vector((0, -7.0, 0.35)), Vector((0, -3.6, 0.35)), red, thick=0.07)
    pl.show(ar, W("straight", 2) - 2, s[2][1])
    story.cross("NoBack", (0, -5.0, 0.6), 0.9, (0.0, -0.75, 0.66), W("back", 2), s[2][1])
    f_8 = W("eight", 3)
    story.sign("Lab8", "8 FEET / SECOND", (0, -11.2, 0.8), 0.62, f0=f_8 - 2, f1=s[3][1] + 3, tilt=math.radians(-40))
    dn = sr.straight_arrow("DownArrow", Vector((-0.95, -8.6, 1.25)), Vector((-0.95, -8.6, 0.25)), red, thick=0.045)
    pl.show(dn, W("under", 5) - 8, W("It", 5, 2) - 1)
    story.cross("NoDown", (-0.95, -8.85, 0.75), 0.36, (-0.3, -1, 0), W("under", 5), W("It", 5, 2) - 1)
    oa = sr.straight_arrow("OutArrow", Vector((-1.15, -7.4, 0.3)), Vector((-1.15, -10.6, 0.3)), yel, thick=0.06)
    pl.show(oa, W("out", 5) - 5, f6 + 2)
    tx = story.sign("LabTaxi", "TAXI", (0, 0, 0), 0.15, f0=W("taxi", 6) - 3, f1=f7 - 1)
    tx0 = [o.location.copy() for o in tx]
    for f in range(f6 - 4, f7 + 1, 4):
        t = (f - f6) / (f7 - f6)
        for o, o0 in zip(tx, tx0):
            o.location = o0 + Vector((0.15, -9.82 - 1.0 * t, 0.47 + bob(f)))
            o.keyframe_insert("location", frame=f)
    story.sign("Lab0", "0 METERS", (0.1, -7.7, 0.55), 0.26, f0=W("nowhere", 7) - 3, f1=s[8][1], tilt=math.radians(-25))
    q = fx.Nodes("FishM")
    sp = q.n("ShaderNodeSeparateXYZ")
    q.link(q.n("ShaderNodeTexCoord").outputs["Object"], sp.inputs[0])
    fb, fo = q.n("ShaderNodeBsdfPrincipled"), q.n("ShaderNodeOutputMaterial")
    col = q.ramp(q.math("ADD", 0.5, q.math("MULTIPLY", sp.outputs["Z"], 9.0)), [(0.1, (0.95, 0.8, 0.45)), (0.45, (1.0, 0.45, 0.05)), (0.9, (0.6, 0.12, 0.01))])
    q.link(col, fb.inputs["Base Color"])
    q.link(col, fb.inputs["Emission Color"])
    fb.inputs["Emission Strength"].default_value, fb.inputs["Roughness"].default_value, fb.inputs["Metallic"].default_value = 0.35, 0.25, 0.3
    q.link(fb.outputs[0], fo.inputs[0])
    f8 = s[8][0]
    shoal = []
    for i in range(13):
        o = fish(f"Fish{i}", q.m, None)
        k = rnd.uniform(1.1, 1.9)
        o.scale = (k,) * 3
        x, y, z = rnd.choice((-1, 1)) * rnd.uniform(0.65, 1.7), -9.2 + rnd.uniform(-1.2, 1.2), rnd.uniform(-0.12, -0.02)
        a = rnd.uniform(0, 6)
        jump = i % 4 == 0
        for f in range(f8 - 8, s[8][1] + 3, 3):
            o.location = (x + 0.08 * math.sin(a + f * 0.12), y + 0.25 * math.sin(a + f * 0.05), z + (max(0.0, 0.55 * math.sin((f - f8) * 0.17 + a)) if jump else 0) + bob(f, 0.02))
            o.rotation_euler = (0, 0, -math.pi / 2 + 0.3 * math.sin(f * 0.9 + a))                     # nose toward the sand
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        pl.show([o], f8 - 8, s[8][1] + 1)
        shoal.append(o)
    f9 = s[9][0]
    side = sr.straight_arrow("SideArrow", Vector((0.6, -7.5, 0.35)), Vector((5.2, -7.5, 0.35)), grn, thick=0.075)
    pl.show(side, W("sideways", 9) - 3, s[9][1])
    f_na = W("narrow", 9)
    nar = sr.straight_arrow("NarA", Vector((0.0, -10.3, 0.35)), Vector((-LANE, -10.3, 0.35)), yel, thick=0.05) + sr.straight_arrow("NarB", Vector((0.0, -10.3, 0.35)), Vector((LANE, -10.3, 0.35)), yel, thick=0.05)
    pl.show(nar, f_na - 6, s[9][1])
    nrm = Vector((-d.y, d.x, 0)) * -1.2
    ba = sr.straight_arrow("AngleArrow", OUT + d * 4.6 + nrm + Vector((0, 0, 0.35)), OUT + d * 7.6 + nrm + Vector((0, 0, 0.35)), grn, thick=0.045)
    pl.show(ba, W("angle", 10) - 3, s[10][1])

    for o in bpy.data.objects:
        if o.name.startswith(("Lab", "BackArrow", "DownArrow", "OutArrow", "SideArrow", "Nar", "AngleArrow")):
            o.visible_shadow = False

    # ---------------------------------------------------------------- the woman with the lifebuoy (11), then as a witness (12-13)
    wom = story.person(cast["female"], (0, 0, 0), 1.68)
    WP = G(0.9, 1.0)
    f_th, f_fl2 = W("throw", 11), W("floats", 11)
    hold = {**wom.off("r", 0.25, 0.4, -0.45), **wom.off("l", 0.1, 0.5, -0.3)}
    story.stand(wom, f_so - 14, WP, 0.0, **hold)
    wom.P.pose(f_th - 6, **wom.off("r", 0.6, -0.55, -0.1), **wom.off("l", 0.3, 0.7, 0.1), spine_02=(-6, 0, -18), head=(0, 0, 10))
    wom.P.pose(f_th + 3, **wom.off("r", 0.15, 0.85, 0.35), **wom.off("l", 0.4, -0.1, -0.6), spine_02=(12, 0, 14), head=(-4, 0, 0))
    wom.P.pose(f_th + 16, **wom.off("r", 0.2, 0.6, -0.1), **wom.hang("l"), spine_02=(4, 0, 0), head=(0, 0, 0))
    wom.put(s[11][1], WP, 0.0)
    buoy, bk = outdoor._place("lifebuoy", "Buoy", (0, 0))
    sc.frame_set(f_th - 6)
    bpy.context.view_layer.update()
    h0 = wom.bone_w("hand_r")
    sc.frame_set(f_so)
    bpy.context.view_layer.update()
    h1 = wom.bone_w("hand_r")
    sc.frame_set(f_th + 2)
    bpy.context.view_layer.update()
    h2 = wom.bone_w("hand_r")
    dz = Vector((0, 0, -0.38))
    land = f_fl2 - 2
    LD = Vector((1.25, -7.0, 0.0))
    ks = [(f_so - 14, h1 + dz), (f_so, h1 + dz), (f_th - 6, h0 + dz), (f_th + 2, h2 + dz * 0.6)]
    T = max(8, land - f_th - 2)
    ks += [(f_th + 2 + round(T * u), (h2 + dz * 0.6).lerp(LD, u) + Vector((0, 0, 2.2 * 4 * u * (1 - u)))) for u in (0.25, 0.5, 0.75, 1.0)]
    ks += [(f, LD + Vector((-0.1 * (f - land) / 24, 0, bob(f, 0.05)))) for f in range(land + 5, s[11][1] + 5, 5)]
    anim.keys(buoy, "location", [(f, tuple(p)) for f, p in ks])
    anim.keys(buoy, "rotation_euler", [(f_so, (0, 0, 0)), (f_th - 4, (0.2, 0, 0.3)), (f_th + 2, (0.5, 0, 0)), (land, (math.pi / 2 + 0.05, 0, 5.2)), (s[11][1], (math.pi / 2 - 0.05, 0, 5.4))])
    pl.show([buoy, *buoy.children_recursive], f_so - 12, s[11][1] + 1)
    sp_ = lambda f: [LD + Vector((0.3 * math.cos(a), 0.3 * math.sin(a), 0)) for a in range(6)]      # noqa: E731
    splashes("BuoySplash", sp_, land - 1, land + 5, rnd, 1.2)
    # witness
    WW = G(4.3, 3.6)
    yaw = story.yaw_to(B - WW)
    film = {**wom.off("r", 0.05, 0.62, 0.12), **wom.off("l", 0.05, 0.62, 0.02)}
    story.stand(wom, f12 - 2, WW, yaw, **film, head=(4, 0, 0))
    story.stand(wom, f_no + 14, WW, yaw, **film, head=(4, 0, 0))
    wom.relaxed(f_no + 24, **film, head=(-6, 0, -34))
    wom.relaxed(total, **film, head=(-4, 0, -36))
    for f, dd in ((1, 0), (f_th - 4, 0), (f_th + 2, 14), (f_th + 14, 3), (f12, 0), (f_no + 14, 0), (f_no + 24, 8), (total, 10)):
        wom.yelp(f, dd)
    ph = pl.phone("Phone")
    sc.frame_set(f12)
    bpy.context.view_layer.update()
    ph.location = (wom.bone_w("middle_01_r") + wom.bone_w("middle_01_l")) / 2 + Vector((0, 0, 0.05))
    ph.rotation_euler = (0, 0, yaw)
    bpy.context.view_layer.update()
    pl.mm.pin(ph, wom.rig, wom.p.bone("hand_r"), f12)
    story.hide_keys([ph, *ph.children_recursive], [(1, True), (f12 - 2, False)])
    story.seen(wom, [(f_so - 12, total)])
    TF = G(-19, 9.0)
    for i, o in enumerate(tw):                                                    # after the swim the towel is far down the beach
        a0 = o.location.copy()
        anim.keys(o, "location", [(f12 - 2, tuple(a0)), (f12 - 1, tuple(a0 + (TF - TOW)))])
    story.sign("LabTowel", "YOUR TOWEL", TF + Vector((0, 0, 1.5)), 0.75, f0=W("towel", 13) - 3, f1=W("Nobody", 13) + 4)

    for o in bpy.data.objects:
        if o.name.startswith("LabTowel"):
            o.visible_shadow = False

    # ---------------------------------------------------------------- camera anchors
    w.anchor("swimmer", story.tracker(man, (0, 0, -0.02)), 0.52)
    w.anchor("body", story.tracker(man, bone="hip", off=(0, 0, 0.1)), 0.85)
    w.anchor("rip", (0, -7.6, 0.0), 3.4)
    w.anchor("lane", (0, -7.2, 0.0), 5.6)
    w.anchor("duck", lambda f: Vector((0.55, story.anim_eval([(f4, -6.9), (f5, -8.9)], f), 0.2)), 0.68)
    w.anchor("pull", lambda f: Vector((-0.25, story.anim_eval([(f5, -8.7), (f6, -9.9)], f), 0.4)), 0.85)
    w.anchor("edge", (2.7, -8.4, 0.0), 3.9)
    w.anchor("woman", tuple(WP + Vector((0, 0, 1.0))), 0.95)
    w.anchor("buoy", (0.9, -7.2, 0.15), 1.1)
    w.anchor("man", story.tracker(man, bone="hip", off=(0.1, 0, 0.2)), 0.85)
    w.anchor("two", tuple((B + WW) / 2 + Vector((0, 0, 1.15))), 1.25)
    w.anchor("towel", tuple(TF + Vector((-0.1, 0, 0.95))), 2.4)
