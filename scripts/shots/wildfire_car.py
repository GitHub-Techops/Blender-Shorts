"""'Never Leave Your Car In A Wildfire' (wildfire_car): a forest road with a big paved pull-off under an orange smoke sky.
The fire front stands behind (+Y); the car (front toward -X) is parked in the middle of the pavement; HILL = a burning slope far
to the side; the car's body turns to glass for the shots inside."""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, effects as fx, outdoor, story
from shots import power_line as pl
from shots import quicksand as qs
from shots import stuck_ring as sr

CAR = Vector((0, 0, 0.0))
HILL = Vector((-90, 0, 0))
SLOPE = math.radians(24)
RUN0, RUN1 = Vector((-2.2, -1.9, 0)), Vector((-8.2, -2.4, 0))
MELT = Vector((-8.4, -2.5, 0))


def ghost_car(meshes, keys):
    """The car body turns into tinted glass with a bright rim (keys = [(frame, 0-1)]) so the people inside show."""
    done = {}
    for o in meshes:
        for sl in o.material_slots:
            if not sl.material:
                continue
            if sl.material.name in done:
                sl.material = done[sl.material.name]
                continue
            m = sl.material.copy()
            done[sl.material.name] = m
            sl.material = m
            q = fx.Nodes.__new__(fx.Nodes)
            q.m, q.nt = m, m.node_tree
            out = next(n for n in q.nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
            src = out.inputs["Surface"].links[0].from_socket
            v = q.n("ShaderNodeValue")
            for f, x in keys:
                v.outputs[0].default_value = x
                v.outputs[0].keyframe_insert("default_value", frame=f)
            lw = q.n("ShaderNodeLayerWeight")
            lw.inputs["Blend"].default_value = 0.4
            em, tr, add, mx = (q.n(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeMixShader"))
            em.inputs["Color"].default_value = (1.0, 0.72, 0.2, 1)
            q.link(q.math("MULTIPLY", q.math("POWER", lw.outputs["Facing"], 2.6), 0.75), em.inputs["Strength"])
            tr.inputs["Color"].default_value = (0.97, 0.95, 0.9, 1)
            q.link(em.outputs[0], add.inputs[0])
            q.link(tr.outputs[0], add.inputs[1])
            q.link(q.math("MULTIPLY", v.outputs[0], 0.93), mx.inputs[0])
            q.link(src, mx.inputs[1])
            q.link(add.outputs[0], mx.inputs[2])
            q.link(mx.outputs[0], out.inputs["Surface"])


def wool(name="Wool"):
    """Grandma's plaid: red and navy checks, fuzzy sheen, coarse weave bump."""
    q = fx.Nodes(name)
    tc, sep = q.n("ShaderNodeTexCoord"), q.n("ShaderNodeSeparateXYZ")
    q.link(tc.outputs["UV"], sep.inputs[0])
    M = q.math
    band = lambda c, k, w: M("GREATER_THAN", M("FRACT", M("MULTIPLY", c, k)), 1 - w)                    # noqa: E731
    a = M("ADD", band(sep.outputs["X"], 7, 0.42), band(sep.outputs["Y"], 5, 0.42))
    thin = M("MAXIMUM", band(M("ADD", sep.outputs["X"], 0.05), 7, 0.06), band(M("ADD", sep.outputs["Y"], 0.07), 5, 0.06))
    col = q.ramp(M("DIVIDE", a, 2.0), [(0.0, (0.42, 0.02, 0.025)), (0.5, (0.12, 0.015, 0.05)), (1.0, (0.012, 0.016, 0.06))])
    mix = q.n("ShaderNodeMix", data_type="RGBA")
    q.link(thin, mix.inputs[0])
    q.link(col, mix.inputs[6])
    mix.inputs[7].default_value = (0.75, 0.6, 0.3, 1)
    nz = q.n("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 320.0, 3.0
    q.link(tc.outputs["UV"], nz.inputs["Vector"])
    bp = q.n("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.6, 0.006
    q.link(nz.outputs["Fac"], bp.inputs["Height"])
    b, out = q.n("ShaderNodeBsdfPrincipled"), q.n("ShaderNodeOutputMaterial")
    b.inputs["Roughness"].default_value, b.inputs["Sheen Weight"].default_value = 0.95, 0.6
    q.link(mix.outputs[2], b.inputs["Base Color"])
    q.link(bp.outputs[0], b.inputs["Normal"])
    q.link(b.outputs[0], out.inputs[0])
    return q.m


def blanket(name, x0, x1, bodies, floor, mat, rnd):
    """A draped blanket: height = a soft tent over the bodies (y, height) lying along x, with folds; edges rest on the floor."""
    nx, ny, y0, y1 = 90, 60, -0.78, 0.78
    vs, fs, uv = [], [], []
    ph = [rnd.uniform(0, 6) for _ in range(6)]
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
            z = 0.0
            for yb, h in bodies:
                taper = 0.72 + 0.28 * math.sin(math.pi * min(1.0, u * 1.15 + 0.1))
                z = max(z, h * taper * math.exp(-((y - yb) / 0.27) ** 4))
            z = z + 0.06 * math.exp(-(y / 0.2) ** 2)
            z += 0.014 * math.sin(9 * x + 5 * y + ph[0]) + 0.01 * math.sin(17 * y - 6 * x + ph[1]) + 0.008 * math.sin(23 * x + ph[2])
            vs.append((x, y, floor + max(0.012, z)))
            uv.append((u, v))
    for i in range(nx):
        for j in range(ny):
            a = i * (ny + 1) + j
            fs.append((a, a + ny + 1, a + ny + 2, a + 1))
    o = qs.mesh_obj(name, vs, fs, mat)
    lay = o.data.uv_layers.new(name="UV")
    for lp in o.data.loops:
        lay.data[lp.index].uv = uv[lp.vertex_index]
    o.data.shade_smooth()
    sol = o.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.012
    return o


def marshmallow(at, r=0.3, h=0.62):
    """A human-size toasted marshmallow on a stick."""
    q = fx.Nodes("Mallow")
    nz = q.n("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 3.5, 6.0
    tc = q.n("ShaderNodeTexCoord")
    q.link(tc.outputs["Object"], nz.inputs["Vector"])
    b, out = q.n("ShaderNodeBsdfPrincipled"), q.n("ShaderNodeOutputMaterial")
    q.link(q.ramp(nz.outputs["Fac"], [(0.36, (0.93, 0.87, 0.76)), (0.5, (0.8, 0.52, 0.22)), (0.62, (0.38, 0.15, 0.04)), (0.74, (0.07, 0.025, 0.012))]), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value, b.inputs["Subsurface Weight"].default_value = 0.6, 0.25
    b.inputs["Subsurface Scale"].default_value = 0.04
    bp = q.n("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.5, 0.02
    q.link(nz.outputs["Fac"], bp.inputs["Height"])
    q.link(bp.outputs[0], b.inputs["Normal"])
    q.link(b.outputs[0], out.inputs[0])
    e = story.empty("MallowRoot", at)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=h, location=tuple(Vector(at) + Vector((0, 0, 1.3))))
    c = bpy.context.active_object
    c.name = "Mallow"
    c.data.materials.append(q.m)
    bv = c.modifiers.new("B", "BEVEL")
    bv.width, bv.segments, bv.limit_method = r * 0.45, 8, "ANGLE"
    ss = c.modifiers.new("S", "SUBSURF")
    ss.levels = ss.render_levels = 2
    tx = bpy.data.textures.new("MallowT", "CLOUDS")
    tx.noise_scale = 0.35
    d = c.modifiers.new("D", "DISPLACE")
    d.texture, d.strength, d.mid_level = tx, 0.07, 0.5
    c.data.shade_smooth()
    wood = story.principled("Stick", (0.2, 0.11, 0.05), rough=0.8)
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.022, depth=1.75, location=tuple(Vector(at) + Vector((0, 0, 0.86))))
    k = bpy.context.active_object
    k.name = "MallowStick"
    k.data.materials.append(wood)
    for o in (c, k):
        story.keep(o, e)
    return e


def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    W = lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end)   # noqa: E731
    cast = w.script["roster"]
    rnd = random.Random(9)
    st = story.clean_set("forest", keep_trees=lambda p: p.y > 11.5, seed=6, hdri="industrial_sunset_puresky", hdri2="kloofendal_48d_partly_cloudy_puresky",
                         sky=0.55, sky_turn=120, sun=(68, 150), sun_power=1.6, fill=0.55)
    st["sun"].data.color = (1.0, 0.55, 0.25)
    sun, sky, fill = st["sun"].data, st["sky"], st["fill"]
    fill.color = (1.0, 0.9, 0.8)
    f12, f13 = s[12]
    f13 = s[13][0]
    fires = lambda f: not (f12 <= f < f13)                                                         # noqa: E731
    for f in (1, f12 - 1, f12, f13 - 1, f13, total):
        a = fires(f)
        sun.energy, sky.default_value, st["mix"].default_value, fill.energy = (1.6, 0.75, 0.0, 1.5) if a else (3.0, 1.0, 1.0, 0.6)
        sun.color = (1.0, 0.55, 0.25) if a else (1.0, 0.95, 0.86)
        for d, p in ((sun, "energy"), (sky, "default_value"), (st["mix"], "default_value"), (fill, "energy"), (sun, "color")):
            d.keyframe_insert(p, frame=f)

    smoky, clear = (1.2, 0.68, 0.42), (1.0, 1.0, 1.0)
    story.sky_tint([(1, smoky), (f12 - 1, smoky), (f12, clear), (f13 - 1, clear), (f13, smoky), (total, smoky)])

    # ---------------------------------------------------------------- pavement, painted lines, shrubs
    asph = outdoor.pbr_material("asphalt_02", 3.5, name="LotAsphalt")
    outdoor.plane("Lot", 0, asph, loc=(0, 0.2, 0.012), sx=60, sy=9.6)
    paint = story.principled("Paint", (0.8, 0.78, 0.7), rough=0.7)
    for x in (-3.0, 3.0):
        story.box(f"Bay{x}", (x - 0.05, -1.5, 0.012), (x + 0.05, 1.7, 0.018), paint)
    for i, (x, y, k) in enumerate(((7.4, 3.6, 1.2), (8.8, 4.2, 1.5), (6.4, 4.7, 1.2), (-9, 5.4, 1.2), (10.6, 3.4, 1.4), (4.5, 5.6, 1.0), (-4.4, 5.7, 1.1))):
        outdoor._place(("shrub_02", "shrub_03", "shrub_04")[i % 3], f"Bush{i}", (x, y), i * 70, k)

    # ---------------------------------------------------------------- the fire front
    fm = story.flame_mat(total)
    burn = [(1, 0.8), (s[1][1], 1.0), (f12 - 1, 1.0), (f12, 0.0), (f13 - 1, 0.0), (f13, 1.0)]
    for i in range(64):
        x = -17 + 34 * i / 63 + rnd.uniform(-0.5, 0.5)
        y = rnd.uniform(7.6, 12.5)
        h = rnd.uniform(1.6, 3.8) * (1 + 0.1 * (y - 7.6))
        story.flame(f"Front{i}", (x, y, -0.15), h * rnd.uniform(0.6, 0.95), h, fm, burn)
    for i in range(26):                                                         # burning crowns
        x, y = rnd.uniform(-20, 20), rnd.uniform(13, 21)
        h = rnd.uniform(6, 11)
        story.flame(f"Crown{i}", (x, y, rnd.uniform(-0.2, 3.5)), h * rnd.uniform(0.5, 0.75), h, fm, burn)
    for i in range(30):                                                         # grass fire at the edge of the pavement
        x = rnd.uniform(-14, 14)
        h = rnd.uniform(0.4, 1.1)
        story.flame(f"Edge{i}", (x, rnd.uniform(5.3, 7.0), -0.05), h * 1.1, h, fm, burn)
    smk = story.smoke_mat(total)
    for i, (x, y, z, ww, h) in enumerate(((-12, 24, 2, 34, 24), (12, 26, 3, 36, 26), (0, 22, 7, 40, 20), (-20, 15, 5, 22, 16), (20, 15, 5, 22, 16), (3, 13, 5.5, 22, 12))):
        o = story.flame(f"Smoke{i}", (x, y, z), ww, h, smk, burn)
        o.visible_diffuse = True
    for i, x in enumerate((-11, -4, 3, 10)):
        ld = bpy.data.lights.new(f"FireLight{i}", "AREA")
        ld.shape, ld.size, ld.size_y, ld.color = "RECTANGLE", 7, 4, (1.0, 0.44, 0.14)
        o = bpy.data.objects.new(f"FireLight{i}", ld)
        sc.collection.objects.link(o)
        o.location, o.rotation_euler = (x, 7.4, 2.2), (math.radians(-80), 0, 0)
        o.visible_camera = o.visible_glossy = o.visible_transmission = False
        for f in range(1, total + 1, 4):
            ld.energy = (620 * rnd.uniform(0.75, 1.25)) if fires(f) else 0.0
            ld.keyframe_insert("energy", frame=f)
        for f in (f12 - 1, f12, f13 - 1, f13):
            ld.energy = 620 if fires(f) else 0.0
            ld.keyframe_insert("energy", frame=f)
    wind = (1.3, -0.9, 0.7)
    story.embers("Ember", 230, ((-10, 8), (-0.6, 7.5), (0.1, 4.5)), 1, f12 - 1, rnd, wind)
    story.embers("EmberB", 60, ((-4, 4), (0, 6), (0.1, 3.5)), f13, total, rnd, wind)
    # the front passes (11): fire sweeps by on the camera side as well, then dies down
    f_ps = W("passes", 11)
    for i in range(18):
        x = -6.5 + 13 * i / 17 + rnd.uniform(-0.3, 0.3)
        h = rnd.uniform(0.7, 1.5)
        story.flame(f"Pass{i}", (x, rnd.uniform(3.0, 4.6), 0), h, h, fm, [(1, 0.0), (s[11][0] - 2, 0.0), (s[11][0] + 14 + i, 1.0), (f_ps + 14 + i, 1.0), (f_ps + 40 + i, 0.25), (f12 - 1, 0.25), (f12, 0.0)])

    # ---------------------------------------------------------------- car
    car, cm = story.see_through_car(CAR)
    f9, f_then = s[9][0], W("Then", 9)
    f7 = s[7][0]
    ghost_car(cm, [(1, 0.0), (f_then - 6, 0.0), (f_then + 4, 1.0), (s[11][1], 1.0), (f12, 0.0)])
    base = car.location.copy()
    f_park = W("park", 7)
    k = lambda f, d: (car.__setattr__("location", base + Vector(d)), car.keyframe_insert("location", frame=f))          # noqa: E731
    k(1, (0, 0, 0)), k(f7 - 2, (0, 0, 0)), k(f7 - 1, (4.3, 1.3, 0)), k(f_park, (4.1, 1.3, 0))
    k(W("trees", 7) + 14, (0, 0, 0)), k(f12 - 1, (0, 0, 0))
    k(f12, (1.6, -0.6, 0)), k(f13 - 1, (-5.2, -0.6, 0)), k(f13, (-60, -40, 0))
    no = sr.pop_in if False else None
    del no

    # ---------------------------------------------------------------- people in the seats (1, 2, 9)
    man = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    wom = story.person(cast["female"], (0, 0, 0), 1.68)
    f_dont = W("don't", 2)
    grab = lambda a: a.off("l", 0.2, 0.75, -0.25)                                                 # noqa: E731
    for a, seat in ((man, "driver"), (wom, "other")):
        for f in (1, s[2][1], f9 - 2, f_then + 2):
            story.sit_in_car(a, f, CAR, seat, dz=-0.42, **a.off("l", 0.12, 0.72, -0.2), **a.off("r", 0.12, 0.72, -0.2))
    man.P.pose(s[2][0], head=(0, 0, 48))
    man.P.pose(f_dont - 2, head=(0, 0, 60), **grab(man))
    man.P.pose(f_dont + 8, head=(0, 0, 40), **man.off("l", 0.12, 0.72, -0.2))
    for i, f in enumerate(range(f_dont + 12, W("Your", 2), 5)):                    # no, no
        man.P.pose(f, head=(0, 0, 30 if i % 2 else 52))
    man.P.pose(W("shield", 2), head=(0, 0, 62))
    man.P.pose(s[2][1], head=(0, 0, 58))
    wom.P.pose(s[2][0], head=(0, 0, 30))
    wom.P.pose(s[2][1], head=(4, 0, 50))
    man.yelp(1, 6), man.yelp(s[2][0] + 6, 14), man.yelp(f_dont, 3), man.yelp(s[2][1], 0)
    wom.yelp(1, 9), wom.yelp(s[2][1], 6)
    f_win = W("windows", 9)
    man.P.pose(f9, head=(8, 0, 0))
    man.P.pose(f_win, head=(14, 0, -14), **man.off("r", 0.05, 0.62, -0.05))
    for a in (man, wom):
        story.seen(a, [(1, s[2][1]), (f9, f_then + 2)])
    cool = []
    for i in range(12):                                                            # recirculating air: a loop inside the cabin
        y, z0 = rnd.uniform(-0.55, 0.55), rnd.uniform(0, 0.14)
        cool.append([CAR + Vector((-0.72, y, 0.86 + z0)), CAR + Vector((-0.2, y, 1.12 + z0 * 0.6)), CAR + Vector((0.6, y, 1.14 + z0 * 0.4)),
                     CAR + Vector((1.1, y, 0.95 + z0 * 0.5)), CAR + Vector((0.9, y, 0.66 + z0))])
    f_air = W("air", 9)
    story.flow("Recirc", cool, total, f_air, f_then + 6, [(0, (0.05, 0.5, 1.0)), (1, (0.3, 0.85, 1.0))], width=0.016, speed=1.0, strength=11)
    # exhaust shimmer = engine on: a few warm puffs at the tail pipe (+X)
    story.flow("Engine", [[CAR + Vector((2.0, 0.35, 0.3)), CAR + Vector((2.6, 0.4 + 0.1 * i, 0.34)), CAR + Vector((3.2, 0.3 + 0.25 * i, 0.5 + 0.1 * i))] for i in range(3)],
               total, W("Engine", 9), f_then, [(0, (0.8, 0.8, 0.9)), (1, (0.5, 0.5, 0.6))], width=0.03, speed=1.2, strength=3)

    # ---------------------------------------------------------------- under the blanket (9 end - 11)
    fl = 0.36
    lm = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    lw = story.person(cast["female"], (0, 0, 0), 1.68)
    f_wool, f10, f11 = W("wool", 9), s[10][0], s[11][0]
    prop = lambda a: {**a.off("l", 0.2, 0.24, 0.5), **a.off("r", 0.2, 0.24, 0.5)}           # noqa: E731
    for a, y, hd in ((lm, -0.34, 1), (lw, 0.34, 1)):
        at = CAR + Vector((0.38, y, fl))
        for f in (f_then - 4, f10, f11, f12 - 1):
            story.lie(a, f, at, -math.pi / 2, face_down=True, lift=0.02, **prop(a), head=(-42, 0, 50 * hd), spine_02=(-14, 0, 0))
        story.seen(a, [(f_then + 3, f12 - 1)])
    f_itch, f_gr = W("itchy", 10), W("right", 10)
    scr = lambda x: lm.arm("r", lm.headp + Vector((-0.06 + x, 0.09, 0.19)), pole=(-1, 0.3, 0.2))          # noqa: E731
    lm.P.pose(f_itch - 8, **prop(lm), head=(-40, 0, 50))
    for i, f in enumerate(range(f_itch - 2, f_gr + 10, 3)):
        lm.P.pose(f, **scr(0.03 if i % 2 else -0.02), head=(-40, 0, 52 + (3 if i % 2 else -3)))
    lm.P.pose(f_gr + 16, **prop(lm), head=(-40, 0, 48))
    f_911 = W("911", 11)
    hear = {**lm.off("l", 0.2, 0.24, 0.5), **lm.arm("r", lm.headp + Vector((-0.1, -0.05, -0.02)), pole=(-1, 0.2, -0.2))}
    lm.P.pose(f11 + 2, **prop(lm), head=(-40, 0, 48))
    lm.P.pose(f_911, **hear, head=(-40, 0, 44))
    lm.P.pose(f12 - 1, **hear, head=(-42, 0, 46))
    for f, d in ((f10, 0), (f_itch, 8), (f_gr + 6, 2), (f_911, 0), (f_911 + 8, 9), (f_911 + 14, 2), (f_911 + 20, 8), (f_ps, 2)):
        lm.yelp(f, d)
    lw.P.pose(f_gr, head=(-34, 0, 40))
    lw.P.pose(f_gr + 8, head=(-22, 0, 36))
    lw.P.pose(f_gr + 16, head=(-36, 0, 36))
    ph = pl.phone("Phone")
    sc.frame_set(f_911 + 4)
    bpy.context.view_layer.update()
    ph.location = lm.bone_w("middle_01_r")
    ph.rotation_euler = (0.2, 1.2, 0.2)
    bpy.context.view_layer.update()
    pl.mm.pin(ph, lm.rig, lm.p.bone("hand_r"), f_911 + 4)
    story.hide_keys([ph, *ph.children_recursive], [(1, True), (f_911 - 6, False), (f12 - 1, True)])
    bl = blanket("Blanket", CAR.x - 0.1, CAR.x + 1.35, ((-0.34, 0.36), (0.34, 0.34)), fl - 0.02, wool(), rnd)
    anim.keys(bl, "location", [(f_wool - 8, (0.25, 0, 0.62)), (f_wool + 4, (0, 0, 0))])
    pl.show([bl], f_wool - 8, f12 - 1)
    floor = story.box("CarFloor", CAR + Vector((-0.75, -0.72, fl - 0.05)), CAR + Vector((1.45, 0.72, fl - 0.02)), story.principled("CarFloorM", (0.03, 0.03, 0.035), rough=0.9))
    pl.show([floor], f_then + 3, f12 - 1)
    ld = bpy.data.lights.new("CabinGlow", "AREA")
    ld.size, ld.color = 0.9, (1.0, 0.86, 0.7)
    lo = bpy.data.objects.new("CabinGlow", ld)
    sc.collection.objects.link(lo)
    lo.location, lo.rotation_euler = CAR + Vector((-0.4, -1.5, 1.5)), (math.radians(50), 0, 0)
    lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
    for f, e in ((f_then - 2, 0.0), (f_then + 6, 26.0), (f12 - 1, 26.0), (f12, 0.0)):
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)

    # ---------------------------------------------------------------- the runner (3, 4)
    rn = story.person(cast["male"], (0, 0, 0), 1.8, tee=True)
    f3, f4 = s[3][0], s[4][0]
    story.run(rn, f3 - 5, f4 - 2, RUN0, RUN1)
    story.stand(rn, f4 + 6, MELT, 0.1, head=(10, 0, 0))
    f_mm = W("marshmallow", 4)
    fan = lambda x: {**rn.off("l", 0.45, 0.45 + x, -0.35), **rn.off("r", 0.45, 0.45 - x, -0.35)}  # noqa: E731
    for i, f in enumerate(range(f4 + 8, f_mm, 5)):
        rn.P.pose(f, **fan(0.12 if i % 2 else -0.12), head=(4, 0, 0))
    rn.relaxed(f_mm + 5, head=(4, 0, 0))
    rn.relaxed(f_mm + 11, head=(8, 0, 42))
    rn.relaxed(s[4][1] - 1, head=(-6, 0, 0))
    story.warm(rn, [(1, 0.0), (f3 + 6, 0.1), (W("heat", 3), 0.6), (s[4][1], 0.9), (s[5][0], 0.0), (total, 0.0)], color=(1.0, 0.16, 0.01), strength=0.55)
    for f, d in ((f3, 12), (f4, 14), (f_mm, 6), (f_mm + 10, 0), (s[5][0], 12), (s[6][1], 14)):
        rn.yelp(f, d)
    rays = []
    for i in range(34):
        x, z = rnd.uniform(-9.6, -2.4), rnd.uniform(0.35, 1.75)
        rays.append([Vector((x + rnd.uniform(-1, 1), 6.6, z + rnd.uniform(0, 0.8))), Vector((x, 2.0, z + 0.05)), Vector((x, -2.1, z))])
    story.flow("HeatRays", rays, total, W("heat", 3) - 4, s[4][1], [(0, (1.0, 0.5, 0.08)), (0.6, (1.0, 0.18, 0.02)), (1, (1.0, 0.05, 0.01))], width=0.013, speed=1.5, strength=9, fade=5)
    mal = marshmallow(MELT + Vector((0.95, 0.12, 0)))
    anim.keys(mal, "scale", [(f_mm - 3, (0.01,) * 3), (f_mm + 2, (1.12,) * 3), (f_mm + 5, (1, 1, 1))])
    pl.show([mal, *mal.children_recursive], f_mm - 3, s[4][1] + 1)

    # ---------------------------------------------------------------- the hill (5, 6)
    up = Vector((math.cos(SLOPE) * -1, 0, math.sin(SLOPE)))                          # uphill = toward -X
    dry = outdoor.pbr_material("sparse_grass", 3.0, name="DryHill", tint=(0.47, 0.8, 0.62))
    hill = outdoor.plane("Hill", 0, dry, loc=tuple(HILL + up * 6), sx=44, sy=40)
    hill.rotation_euler = (0, SLOPE, 0)
    P = lambda d, y=0.0, z=0.0: HILL + up * d + Vector((0, y, z))                     # noqa: E731
    for i in range(16):
        r0, _ = outdoor._place(("shrub_02", "shrub_03", "grass_medium_01", "fir_sapling")[i % 4], f"HB{i}", (0, 0), i * 50, rnd.uniform(0.8, 1.5))
        r0.location = P(rnd.uniform(-6, 24), rnd.uniform(1.6, 9))
    clumps = []
    for i in range(3):                                                              # dry grass all over the slope
        r0, ms = outdoor._place(("grass_medium_01", "grass_medium_02", "grass_bermuda_01")[i], f"HG{i}", (-90, -60), 0, 1.0)
        clumps += [m for m in ms if m.type == "MESH"]
    for i in range(420):
        m = rnd.choice(clumps)
        o = bpy.data.objects.new(f"HGrass{i}", m.data)
        sc.collection.objects.link(o)
        k_ = rnd.uniform(1.0, 2.2)
        o.matrix_world = Matrix.Translation(P(rnd.uniform(-7, 22), rnd.uniform(-4.5, 11))) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(k_, 4)
    f5, f6b = s[5][0], s[6][1]
    front = lambda f: -3.6 + 6.6 * (f - f5) / (f6b - f5)                              # noqa: E731
    for i in range(70):
        y = -9 + 18 * (i % 24) / 23 + rnd.uniform(-0.4, 0.4)
        back = rnd.uniform(0, 7) if i > 23 else rnd.uniform(0, 0.8)
        h = rnd.uniform(0.9, 2.2) * (1 + 0.28 * back)
        o = story.flame(f"HillFire{i}", (0, 0, 0), h * rnd.uniform(0.7, 1.0), h, fm)
        for f in (f5 - 6, f6b + 6):
            o.location = P(front(f) - back, y, -0.1)
            o.keyframe_insert("location", frame=f)
        for fc in fx.fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        pl.show([o], f5 - 6, f6b + 5)
    for i, (d, y, z, ww, h) in enumerate(((-14, 6, 0, 26, 20), (-14, -8, 1, 24, 18), (-8, 11, 2, 22, 16))):
        o = story.flame(f"HillSmoke{i}", P(d, y, z), ww, h, smk)
        pl.show([o], f5 - 6, f6b + 5)
    for i, y in enumerate((-4, 4)):
        ld = bpy.data.lights.new(f"HillLight{i}", "AREA")
        ld.size, ld.color = 5, (1.0, 0.36, 0.08)
        o = bpy.data.objects.new(f"HillLight{i}", ld)
        sc.collection.objects.link(o)
        o.rotation_euler = (0, math.radians(75), 0)                                   # shines uphill (-X)... from the fire
        o.visible_camera = o.visible_glossy = False
        for f in range(f5 - 6, f6b + 7, 3):
            o.location = P(front(f) - 0.5, y, 1.6)
            o.keyframe_insert("location", frame=f)
            ld.energy = 520 * rnd.uniform(0.75, 1.25)
            ld.keyframe_insert("energy", frame=f)
    hx = [HILL + up * d for d in (-6, 24)]
    story.embers("HillEmber", 120, ((hx[1].x + 14, hx[0].x + 2), (-4, 4), (0.2, 6)), f5 - 4, f6b + 4, rnd, (-2.2, 0, 1.6))
    rn.put(f5 - 1, MELT, 0.1)
    story.run(rn, f5, f6b + 6, P(-1.6, -0.6, 0.12), P(4.4, -0.6, 0.12))
    story.seen(rn, [(f3, s[4][1]), (f5, f6b)])

    # ---------------------------------------------------------------- signs
    f_bare = W("Bare", 7)
    story.sign("LabBare", "NO TREES", (0, -1.9, 1.0), 0.42, plate=(0.08, 0.7, 0.25), ink=(1, 1, 1), f0=f_bare, f1=s[7][1] + 1, tilt=math.radians(-38))
    f_wors = W("worst", 8)
    story.sign("LabWorst", "WORST SPOT", (0, -2.2, 0.9), 0.36, f0=f_wors - 2, f1=s[8][1] + 2, tilt=math.radians(-38))
    gold = pl.principled("Gold", (1.0, 0.68, 0.08), metal=0.6, rough=0.25, emit=0.7)
    fw = W("wins", 8)
    for i in range(3):
        o = story.star(f"WinStar{i}", (-0.7 + 0.7 * i, -2.1, 1.75 + (0.14 if i == 1 else 0)), 0.3, gold)
        o.rotation_euler = (math.radians(-30), 0, 0)
        sr.pop_in([o], fw - 2 + i * 3, s[8][1] + 2)
    story.sign("Lab911", "CALL 911", CAR + Vector((-0.2, -0.95, 1.95)), 0.24, plate=(0.85, 0.05, 0.05), ink=(1, 1, 1), f0=f_911 - 2, f1=W("stay", 11) + 14)

    # ---------------------------------------------------------------- 13: the empty bay, a fire in it, a marshmallow over it
    for i in range(9):
        a = i * 0.7
        h = rnd.uniform(0.6, 1.25)
        o = story.flame(f"BayFire{i}", (0.42 * math.cos(a) * (i % 3) / 2, 0.1 + 0.3 * math.sin(a), 0.0), h * 0.8, h, fm)
        pl.show([o], f13, total + 1)
    for i in range(4):
        r0, k_ = outdoor._place("dry_branches_medium_01", f"Wood{i}", (0.1 * i - 0.15, 0.1), i * 47, 0.8)
        pl.show([r0, *r0.children_recursive], f13, total + 1)
    m2 = marshmallow(Vector((0, 0, 0)), 0.16, 0.34)
    m2.location, m2.rotation_euler = (1.45, -0.15, -0.12), (0, math.radians(-52), 0)
    pl.show([m2, *m2.children_recursive], f13, total + 1)
    fx.point_light("BayLight", Vector((0, -0.3, 0.8)), (1.0, 0.4, 0.1), 0.25, [(f13 - 1, 0.0)] + [(f, 170 * rnd.uniform(0.7, 1.3)) for f in range(f13, total + 1, 3)])
    story.sign("LabP", "PARKING", (-0.85, 0.75, 1.6), 0.24, plate=(0.03, 0.16, 0.75), ink=(1, 1, 1), f0=f13 - 6, f1=total + 2)
    post = story.cyl("SignPost", 0.03, 1.45, (-0.85, 0.79, 0.72), (0, 0, 1), story.principled("Post", (0.5, 0.5, 0.52), metal=0.9, rough=0.4))
    pl.show([post], f13, total + 1)

    # ---------------------------------------------------------------- camera anchors
    w.anchor("car", tuple(CAR + Vector((0, 0, 0.95))), 1.95)
    w.anchor("car_window", tuple(CAR + Vector((0.12, -0.4, 1.08))), 0.55)
    w.anchor("cabin", tuple(CAR + Vector((0.25, -0.2, 0.75))), 0.85)
    w.anchor("itch", story.tracker(lm, (0.12, 0, 0.0)), 0.36)
    w.anchor("runner", story.tracker(rn, height=None, bone="hip", off=(0, 0, 0.05)), 0.95)
    w.anchor("melt", tuple(MELT + Vector((0.45, 0, 1.15))), 0.85)
    w.anchor("front", tuple(P(1.5, 0, 1.6)), 3.4)
    w.anchor("fire", (0.5, 6.5, 2.4), 3.2)
    w.anchor("car_wide", tuple(CAR + Vector((0, 0.4, 0.7))), 2.9)
    w.anchor("drive", tuple(CAR + Vector((0, -0.4, 0.95))), 2.4)
    w.anchor("bay", (0, 0, 0.85), 1.35)


def effects(w):
    story.face_camera()
