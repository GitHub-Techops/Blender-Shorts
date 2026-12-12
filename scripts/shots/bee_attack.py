"""Video 14: 'Never Jump In A Pool To Escape Bees' (bee_attack): single set, one camera path (lib/world.py).

Layout (metres, the camera side is -Y): the tornado street and lawn in noon sun, a pool left of the dad, a fence
behind, and a cut-open house (window + door in its west wall). A swarm of one low-poly bee copied 170 times
changes shape per shot (cloud, queue, giant hand, chase). The stinger is a separate macro block far away.
"""
import math
import random

import bpy
from mathutils import Euler, Vector

from lib import anim, character, common
from shots import ear_water as ew
from shots import goosebumps as gb
from shots import saw_stop as st
from shots import tornado as tn

DAD0 = Vector((-1.2, -0.2, 0.0))
POOL = Vector((-4.0, 1.3, 0.0))
WATER = 0.82
SWAT = Vector((-0.9, -0.3, 0.0))
BONK = Vector((0.2, -1.6, 0.0))
WIN = Vector((1.5, 1.7, 1.5))
SOFA_KID = Vector((3.55, 2.62, -0.05))
MACRO = Vector((30.0, -30.0, 6.0))

principled, box, ball, cyl, empty = st.principled, st.box, st.ball, st.cyl, st.empty
key, show, rng, tree_of = tn.key, tn.show, tn.rng, tn.tree_of


# ================================================================ small helpers
def tube(name, pts, radius, mat, taper=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 4, True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        if taper:
            bp.radius = taper[i]
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    return o


def torus(name, major, minor, loc, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=48, minor_segments=14,
                                     location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def under(parent, objs):
    for o in objs:
        o.parent = parent
        o.matrix_parent_inverse.identity()


def arrow(name, tip, direction, mat, length=0.45):
    d = Vector(direction).normalized()
    shaft = tube(name, [Vector(tip) - d * length, Vector(tip) - d * 0.14], 0.028, mat)
    bpy.ops.mesh.primitive_cone_add(radius1=0.09, depth=0.17, location=Vector(tip) - d * 0.085)
    head = bpy.context.active_object
    head.rotation_mode = "QUATERNION"
    head.rotation_quaternion = d.to_track_quat("Z", "Y")
    head.data.materials.append(mat)
    return [shaft, head]


# ================================================================ house with a door and a window in the west wall
def build_house():
    cream = principled("Cream", (0.8, 0.7, 0.52), rough=0.85)
    siding = principled("Siding", (0.62, 0.2, 0.12), rough=0.65)
    white = principled("Trim", (0.9, 0.9, 0.87), rough=0.45)
    wood = tn.noisy("Floor", (0.32, 0.18, 0.08), (0.45, 0.28, 0.14), 2.5, rough=0.45)
    box("HouseFloor", (1.5, -0.7, 0.0), (6.2, 3.0, 0.03), wood)
    # west wall: door opening y -0.45..0.55 (to z 2.15), window y 1.2..2.2 (z 0.95..2.1)
    for i, (y0, y1, z0, z1) in enumerate(((-0.7, -0.45, 0, 2.5), (-0.45, 0.55, 2.15, 2.5), (0.55, 1.2, 0, 2.5),
                                          (2.2, 3.0, 0, 2.5), (1.2, 2.2, 0, 0.95), (1.2, 2.2, 2.1, 2.5))):
        box(f"Wo{i}", (1.45, y0, z0), (1.51, y1, z1), siding)
        box(f"Wi{i}", (1.51, y0, z0), (1.57, y1, z1), cream)
    for lo, hi in (((1.16, 0.91), (1.2, 2.14)), ((2.2, 0.91), (2.24, 2.14)), ((1.2, 0.91), (2.2, 0.95)),
                   ((1.2, 2.1), (2.2, 2.14)), ((1.69, 0.95), (1.71, 2.1)), ((-0.5, 0.0), (-0.45, 2.2)),
                   ((0.55, 0.0), (0.6, 2.2)), ((-0.45, 2.15), (0.55, 2.2))):
        box("Frame", (1.42, lo[0], lo[1]), (1.6, hi[0], hi[1]), white, bevel=0.004)
    hinge = empty("DoorHinge", (1.5, -0.45, 0.0))
    door = box("Door", (-0.03, 0.0, 0.03), (0.03, 1.0, 2.14), principled("DoorM", (0.05, 0.22, 0.36), rough=0.4), bevel=0.012)
    knob = ball("Knob", 0.035, (-0.06, 0.86, 1.02), principled("Brass", (0.8, 0.6, 0.2), metal=1.0, rough=0.2))
    knob2 = ball("Knob2", 0.035, (0.06, 0.86, 1.02), knob.data.materials[0])
    under(hinge, [door, knob, knob2])
    box("BackWall", (1.57, 3.0, 0.0), (6.2, 3.08, 2.5), cream)
    box("EastWall", (6.15, -0.7, 0.0), (6.25, 3.0, 2.5), cream)
    box("RoofSlab", (1.2, 1.9, 2.55), (6.5, 3.3, 2.68), principled("Roof", (0.13, 0.05, 0.04), rough=0.7))
    sofa = principled("Sofa", (0.08, 0.3, 0.34), rough=0.9)
    box("SofaSeat", (2.7, 2.35, 0.1), (4.5, 2.98, 0.46), sofa, bevel=0.08)
    box("SofaBack", (2.7, 2.78, 0.46), (4.5, 2.98, 0.95), sofa, bevel=0.08)
    box("Art", (3.2, 2.97, 1.45), (4.2, 3.0, 2.05), principled("Art", (0.95, 0.6, 0.12), rough=0.5))
    for x, y, z, p in ((3.0, 0.0, 2.3, 34), (5.0, 1.0, 2.35, 24)):
        common.add_area_light((x, y - 0.4, z), (x, y + 0.6, 0.8), power=p, size=1.3, color=(1.0, 0.93, 0.84),
                              name="HouseLight")
    return hinge


def build_pool():
    wall = principled("PoolWall", (0.05, 0.35, 0.75), rough=0.35)
    rim = principled("PoolRim", (0.9, 0.9, 0.88), rough=0.4)
    n, r_in, r_out, h = 64, 1.3, 1.38, 0.92
    verts, faces = [], []
    for i in range(n):
        a = i / n * 2 * math.pi
        c, s = math.cos(a), math.sin(a)
        verts += [(r_out * c, r_out * s, 0), (r_out * c, r_out * s, h), (r_in * c, r_in * s, h), (r_in * c, r_in * s, 0)]
    for i in range(n):
        j = (i + 1) % n
        faces += [(i * 4 + k, j * 4 + k, j * 4 + k + 1, i * 4 + k + 1) for k in range(3)]
    me = bpy.data.meshes.new("PoolRing")
    me.from_pydata(verts, [], faces)
    me.materials.append(wall)
    o = bpy.data.objects.new("PoolRing", me)
    bpy.context.scene.collection.objects.link(o)
    o.location = POOL
    torus("Rim", 1.34, 0.065, POOL + Vector((0, 0, h)), rim)
    water = tn.noisy("Water", (0.03, 0.3, 0.55), (0.12, 0.55, 0.75), 3.0, rough=0.08, bump=0.25)
    water.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.86
    cyl("Water", r_in, 0.02, POOL + Vector((0, 0, WATER)), (0, 0, 1), water)


# ================================================================ the swarm
def load_bee():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("models", "bee", "scene.gltf"))
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    bpy.context.view_layer.update()
    for m in meshes:
        mw = m.matrix_world.copy()
        m.parent = None
        m.matrix_world = mw
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    bee = bpy.context.view_layer.objects.active
    for o in [o for o in bpy.data.objects if o not in before and o != bee]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    bee.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vs = [v.co for v in bee.data.vertices]
    mn = Vector([min(v[i] for v in vs) for i in range(3)])
    mx = Vector([max(v[i] for v in vs) for i in range(3)])
    c = (mn + mx) / 2
    k = 1.0 / max((mx - mn).x, (mx - mn).y)
    for v in bee.data.vertices:
        v.co = (v.co - c) * k                     # 1 m long, centred
    me = bee.data
    me.name = "BeeMesh"
    bpy.data.objects.remove(bee, do_unlink=True)
    return me


def hand_points(n, r):
    """Points filling a giant cartoon hand in the XZ plane (about 1.3 m tall, centred)."""
    caps = [((0, -0.45), (0, -0.1), 0.28)]
    caps += [((x, 0.02), (x * 1.55, top), 0.052) for x, top in ((-0.24, 0.55), (-0.08, 0.76), (0.09, 0.78), (0.25, 0.6))]
    caps += [((-0.22, -0.32), (-0.66, 0.02), 0.07)]
    weights = [2 * rad * (Vector(b) - Vector(a)).length + math.pi * rad * rad for a, b, rad in caps]
    out = []
    for _ in range(n):
        a, b, rad = r.choices(caps, weights)[0]
        p = Vector(a).lerp(Vector(b), r.random())
        ang, q = r.uniform(0, 6.3), rad * math.sqrt(r.random())
        out.append(Vector((p.x + q * math.cos(ang), r.uniform(-0.04, 0.04), p.y + q * math.sin(ang))))
    return out


def write_keys(o, path, frames, values):
    o.keyframe_insert(path, frame=frames[0])
    for fc in anim.fcurves(o, path):
        kps = fc.keyframe_points
        kps.add(len(frames) - len(kps))
        kps.foreach_set("co", [x for f, v in zip(frames, values) for x in (f, v[fc.array_index])])
        for kp in kps:
            kp.interpolation = "LINEAR"
        fc.update()


class Swarm:
    def __init__(self, me, n=250, seed=12):
        r = self.r = rng(seed)
        self.bees, self.off, self.phase = [], [], []
        for i in range(n):
            o = bpy.data.objects.new(f"Bee.{i}", me)
            bpy.context.scene.collection.objects.link(o)
            o.scale = (r.uniform(0.075, 0.115),) * 3
            self.bees.append(o)
            while True:
                p = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))
                if p.length <= 1:
                    break
            self.off.append(p)
            self.phase.append((r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0.35, 0.8)))
        self.hand = hand_points(n, r)
        self.queue = [Vector(((i % 24) / 23 - 0.5, ((i // 24) % 2) * 0.12, (i // 48) * 0.13)) for i in range(n)]

    def shape(self, i, kind, size):
        if kind == "hand":
            return self.hand[i] * size
        if kind == "queue":
            return Vector((self.queue[i].x * 2.3, self.queue[i].y, self.queue[i].z)) * size
        p = self.off[i]
        return Vector((p.x * size, p.y * size * 0.7, p.z * size * 0.75))

    def bake(self, total, stages, step=2):
        """stages: [(frame, centre(f) or point, kind, size, look_at)] sorted; each morphs in over 9 frames."""
        frames = sorted(set(range(1, total + 1, step)) | {s[0] for s in stages if s[0] <= total} | {total})
        cache = {}

        def where(k, f):                                   # one look-up per stage and frame, shared by all bees
            if (k, f) not in cache:
                _f, c, _kind, _size, look = stages[k]
                cache[k, f] = (Vector(c(f)) if callable(c) else Vector(c),
                               Vector(look(f)) if callable(look) else Vector(look))
            return cache[k, f]

        cur = []
        for f in frames:
            k = max(j for j, s in enumerate(stages) if s[0] <= f or j == 0)
            x = min(1.0, (f - stages[k][0]) / 9.0) if k else 1.0
            cur.append((k, x * x * (3 - 2 * x), f))
        for i, o in enumerate(self.bees):
            a, b, sp = self.phase[i]
            locs, rots = [], []
            for k, x, f in cur:
                c, look = where(k, f)
                p = c + self.shape(i, stages[k][2], stages[k][3])
                if x < 1.0:
                    c0, _l = where(k - 1, f)
                    p = (c0 + self.shape(i, stages[k - 1][2], stages[k - 1][3])).lerp(p, x)
                wig = 0.03 if stages[k][2] == "hand" else 0.085
                p += Vector((math.sin(f * sp + a), math.sin(f * sp * 1.3 + b), math.cos(f * sp * 1.7 + a + b))) * wig
                d = look - p
                locs.append(p)
                rots.append((math.sin(f * sp + b) * 0.25, 0.0, math.atan2(d.y, d.x) + math.pi / 2))
            write_keys(o, "location", frames, locs)
            write_keys(o, "rotation_euler", frames, rots)


# ================================================================ people
def build_dad():
    body, rig = character.build_character("man")
    character.load_face_units(body)
    character.arms_down(rig, degrees=8.0)
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.004, 0.0
    bpy.context.view_layer.update()                       # the print is wrapped onto the pushed-out cloth
    st.tee_print(rig, "@WhyInsideFilms", size=0.036)
    return body, tn.Body(rig, "Dad", DAD0, 0.95)


def run(b, f0, f1, a, c, step=4):
    """A panicked sprint from a to c: long strides, pumping arms, leaning in."""
    n = max(2, round((f1 - f0) / step))
    for i in range(n + 1):
        f = f0 + round((f1 - f0) * i / n)
        sw = 48 if i % 2 else -48
        p = Vector(a).lerp(Vector(c), i / n)
        b.move(f, p + Vector((0, 0, 0.09 if i % 2 else 0.0)))
        b.pose(f, upperleg01_L=(-sw, 0, 0), upperleg01_R=(sw, 0, 0), lowerleg01_L=(95 if sw < 0 else 25, 0, 0),
               lowerleg01_R=(95 if sw > 0 else 25, 0, 0), upperarm01_L=(sw, -8, 0), upperarm01_R=(-sw, 8, 0),
               lowerarm01_L=(-90, 0, 0), lowerarm01_R=(-90, 0, 0), spine03=(14, 0, 0))


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.7)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.1, (1.0, 0.93, 0.8), math.radians(4)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), 0, math.radians(-28))

    tn.build_ground()
    for name in ("Lawn",):
        ramp = next(n for n in bpy.data.materials[name].node_tree.nodes if n.type == "VALTORGB")
        ramp.color_ramp.elements[0].color = (0.045, 0.11, 0.015, 1)
        ramp.color_ramp.elements[1].color = (0.12, 0.23, 0.035, 1)
    tn.build_street()
    tn.fence()
    hinge = build_house()
    build_pool()

    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    f_pool = w.word("pool", shot=1)
    f_wait = w.word("wait", shot=3)
    f_breath = w.word("breath", shot=4)
    f_rent = w.word("rent", shot=4)
    f_fight = w.word("fight", shot=5)
    f_bump = w.word("anything", shot=8)
    f_door = w.word("shut", shot=9) - 3            # slammed while the camera still looks
    f_event = w.word("Eventually", shot=10)
    f_petty = w.word("petty", shot=11)
    f_scrape = w.word("which", shot=11)
    f_call = w.word("call", shot=12)
    f_one = w.word("banana", shot=14)

    dbody, dad = build_dad()
    kbody, kid = tn.build_kid()
    woman = tn.build_woman()
    face, face_of = st.face, st.face_of

    # ------------------------------------------------ dad, shot by shot
    dad.relaxed(1)
    dad.move(1, DAD0, (0, 0, 0))
    dad.pose(8, head=(0, 0, 0), spine03=(0, 0, 0))
    dad.pose(w.word("swarm", shot=1) + 4, head=(-6, 0, 40), spine03=(0, 0, 16))
    dad.pose(f_pool, head=(-14, 6, -6), spine03=(0, 0, 0))
    character.face_keys(dbody, [(1, face()), (w.word("swarm", shot=1), face()), (w.word("hates", shot=1), face_of(st.SHOCK)),
                                (f_pool - 2, face_of(st.SHOCK)), (f_pool + 6, face_of(st.HAPPY))])
    # the thought: a bubble with a pool float, then a brain wearing it
    bub_at = DAD0 + Vector((0.28, 0.0, 2.38))
    bub = principled("Bubble", (0.97, 0.98, 1.0), rough=0.6, emit=0.35)
    bits = [ball(f"Dot.{i}", rad, DAD0 + Vector(off), bub) for i, (rad, off) in enumerate(
        ((0.035, (0.1, 0, 1.87)), (0.06, (0.14, 0, 2.0))))]
    cloud = ball("Cloud", 0.34, bub_at + Vector((0, 0.12, 0)), bub)
    cloud.scale = (1.15, 0.3, 0.9)
    bits.append(cloud)
    for i in range(10):
        a = i / 10 * 6.283
        o = ball(f"Puff.{i}", 0.13, bub_at + Vector((0.34 * math.cos(a), 0.12, 0.27 * math.sin(a))), bub)
        o.scale = (1.0, 0.4, 1.0)
        bits.append(o)
    red = principled("FloatR", (0.85, 0.05, 0.03), rough=0.35)
    yellow = principled("FloatY", (1.0, 0.75, 0.02), rough=0.35)
    pool_icon = [box("IconPool", bub_at + Vector((-0.27, -0.04, -0.19)), bub_at + Vector((0.27, 0.02, -0.04)),
                     principled("IconW", (0.02, 0.4, 0.75), rough=0.15), bevel=0.03)]
    ring = torus("IconFloat", 0.13, 0.05, bub_at + Vector((0, -0.07, 0.03)), red, rot=(math.radians(68), 0, 0))
    pink = tn.noisy("Brain", (0.8, 0.28, 0.33), (0.95, 0.45, 0.47), 26, rough=0.55, bump=0.9)
    brain = []
    for i, (x, z, rad) in enumerate(((-0.07, 0.03, 0.12), (0.07, 0.03, 0.12), (-0.11, -0.04, 0.08), (0.11, -0.04, 0.08))):
        brain.append(ball(f"Lobe.{i}", rad, bub_at + Vector((x, -0.04, z)), pink))
    eyes = []
    for sx in (-0.045, 0.045):
        eyes.append(ball("BEye", 0.026, bub_at + Vector((sx, -0.165, 0.045)), principled("EyeW", (0.95, 0.95, 0.95))))
        eyes.append(ball("BPup", 0.011, bub_at + Vector((sx * 0.7, -0.19, 0.045)), principled("EyeK", (0.01, 0.01, 0.01))))
    worn = torus("WornFloat", 0.17, 0.045, bub_at + Vector((0, -0.04, -0.085)), yellow)
    b0, b1 = w.word("suggest", shot=1) - 3, s[2][1] + 1
    show(bits, b0, b1)
    show(pool_icon + [ring], b0, s[2][0] - 2)
    show(brain + eyes + [worn], s[2][0] - 2, b1)

    # into the pool
    jump = s[3][0] - 2
    dad.relaxed(jump - 8)
    dad.move(jump - 8, DAD0, (0, 0, 0))
    dad.move(jump, DAD0 + Vector((-0.5, 0.3, 0.1)), (0, -20, 0))
    dad.move(jump + 9, DAD0.lerp(POOL, 0.62) + Vector((0, 0, 1.3)), (0, -75, 0))
    dad.move(jump + 17, POOL + Vector((0, 0, -0.55)), (0, 0, 0))
    dad.pose(jump, upperarm01_L=(0, -100, 0), upperarm01_R=(0, 100, 0), upperleg01_L=(-80, 0, 0),
             upperleg01_R=(-80, 0, 0), lowerleg01_L=(110, 0, 0), lowerleg01_R=(110, 0, 0))
    dad.relaxed(jump + 20)
    splash_m = principled("Splash", (0.75, 0.9, 1.0), rough=0.1, emit=0.25)
    r = rng(31)

    def splash(f, n, power):
        for i in range(n):
            o = ball(f"Drop.{f}.{i}", r.uniform(0.018, 0.055), POOL, splash_m)
            a, v = r.uniform(0, 6.3), r.uniform(0.25, 1.0)
            top = Vector((math.cos(a) * v, math.sin(a) * v, r.uniform(0.5, 1.5) * power))
            for df, p in ((0, Vector((0, 0, 0))), (7, Vector((top.x * 0.7, top.y * 0.7, top.z))),
                          (15, Vector((top.x * 1.25, top.y * 1.25, -0.1)))):
                key(o, "location", f + df, POOL + Vector((0, 0, WATER)) + p)
            show([o], f, f + 16)

    splash(jump + 14, 90, 1.0)
    f_up = f_breath - 6
    f_down = min(f_rent + 6, s[5][0] - 14)          # under again before the swat shot takes him
    for f, z in ((f_up - 6, -0.55), (f_up + 3, -0.22), (f_down, -0.22), (f_down + 6, -0.7)):
        dad.move(f, POOL + Vector((0, 0, z)), (0, 0, 0))
    splash(f_up, 30, 0.45)
    splash(f_down + 4, 45, 0.6)
    character.face_keys(dbody, [(jump, face_of(st.HAPPY)), (f_up, face_of(st.RELIEF)), (f_up + 12, face_of(st.STARE)),
                                (f_rent, face_of(st.SHOCK))])

    # swatting
    w0 = s[5][0] - 6
    dad.move(w0 - 1, POOL + Vector((0, 0, -0.7)))
    anim.set_interpolation(dad.pivot, "BEZIER")
    dad.move(w0, SWAT, (0, 0, 0))
    dad.relaxed(w0)
    for i, f in enumerate(range(w0 + 4, s[5][1], 5)):
        a = 1 if i % 2 else -1
        dad.pose(f, upperarm01_L=(-60 - 30 * a, -55, 0), upperarm01_R=(-60 + 30 * a, 55, 0),
                 lowerarm01_L=(-50 - 40 * a, 0, 0), lowerarm01_R=(-50 + 40 * a, 0, 0), spine03=(0, 0, 13 * a), head=(0, 0, -16 * a))
    character.face_keys(dbody, [(w0, face_of(st.FOCUS)), (f_fight, face_of(st.SHOCK))])

    # running down the pavement
    r0, r1 = s[6][0] - 4, s[6][1]
    dad.move(r0 - 1, SWAT, (0, 0, 0))
    dad.move(r0, Vector((3.6, 9.25, 0)), (0, 0, -90))
    run(dad, r0 + 1, r1, Vector((3.6, 9.25, 0)), Vector((-12.0, 9.25, 0)))
    character.face_keys(dbody, [(r0, face_of(st.SHOCK))])
    def dad_pos(f):
        fcs = sorted(anim.fcurves(dad.pivot, "location"), key=lambda c: c.array_index)
        return Vector([c.evaluate(f) for c in fcs])

    tag = empty("CounterAt", (0, 0, 0))
    for f in range(r0, r1 + 1, 2):
        p = dad_pos(f)
        key(tag, "location", f, Vector((p.x, p.y - 0.3, p.z + 1.35)))
    values = [40, 90, 160, 230, 310, 400]
    c0, step_ = s[6][0] + 12, (r1 - s[6][0] - 12) / len(values)
    for i, v in enumerate(values):
        t = ew.facing_text(f"Yd.{v}", f"{v} yd", (0, 0, 0), (0, -1, 0), 0.42, color=st.YELLOW, strength=2.2)
        t.parent = tag
        t.matrix_parent_inverse.identity()
        show([t], round(c0 + i * step_), round(c0 + (i + 1) * step_) if i < len(values) - 1 else r1 + 1)

    # shirt over the face, straight into the fence
    h0 = s[7][0] - 5
    start = Vector((0.2, 1.9, 0))
    dad.move(h0 - 1, Vector((-12.0, 9.25, 0)), (0, 0, -90))
    dad.move(h0, start, (0, 0, 0))                                     # runs toward the camera
    f_hit = f_bump - 2
    run(dad, h0 + 1, f_hit, start, BONK, step=6)
    for f in range(h0 + 1, f_hit, 6):
        dad.pose(f, upperarm01_L=(-115, -22, 0), upperarm01_R=(-115, 22, 0), lowerarm01_L=(-115, 0, 0), lowerarm01_R=(-115, 0, 0))
    dad.move(f_hit + 2, BONK + Vector((0, -0.05, 0)))
    dad.move(f_hit + 10, BONK + Vector((0, 0.55, -0.55)), (-52, 0, 0))
    dad.pose(f_hit + 10, upperarm01_L=(0, -80, 0), upperarm01_R=(0, 80, 0), upperleg01_L=(-50, -12, 0),
             upperleg01_R=(-70, 12, 0), lowerleg01_L=(35, 0, 0), lowerleg01_R=(20, 0, 0), spine03=(0, 0, 0))
    tee_m = principled("Hood", (0.012, 0.19, 0.06), rough=0.85)
    n_, rows = 48, ((-0.16, 0.19), (-0.07, 0.13), (0.01, 0.118), (0.085, 0.122))    # (height, radius) from the head
    verts = [((rad) * math.cos(i / n_ * 6.2832), rad * math.sin(i / n_ * 6.2832) - 0.01,
              z + (0.014 * math.sin(i / n_ * 6.2832 * 5) if z > 0.05 else 0.0)) for z, rad in rows for i in range(n_)]
    faces = [(k * n_ + i, k * n_ + (i + 1) % n_, (k + 1) * n_ + (i + 1) % n_, (k + 1) * n_ + i)
             for k in range(len(rows) - 1) for i in range(n_)]
    me = bpy.data.meshes.new("Hood")
    me.from_pydata(verts, [], faces)
    me.materials.append(tee_m)
    for poly in me.polygons:
        poly.use_smooth = True
    hood = bpy.data.objects.new("Hood", me)              # the tee pulled up: collar at the eyebrows, hair on top
    bpy.context.scene.collection.objects.link(hood)
    for f in range(h0, s[9][0] - 6):
        key(hood, "location", f, dad.bone("head", f) + Vector((0, 0, 0.05)))
    post_m = principled("Post", (0.3, 0.32, 0.35), metal=0.8, rough=0.35)
    pole = [cyl("LampPost", 0.06, 2.9, BONK + Vector((0, -0.34, 1.45)), (0, 0, 1), post_m),
            ball("LampHead", 0.16, BONK + Vector((0, -0.34, 2.98)), principled("LampGlow", (1.0, 0.85, 0.5), emit=1.5))]
    show(pole, h0, s[9][0] - 2)
    show([hood], h0, s[9][0] - 6)
    ym = principled("ArrowY", st.YELLOW, emit=2.0)
    f_face = w.word("face", shot=7)
    arrows = []
    sc.frame_set(f_face)
    hp = dad.bone("head", f_face) + Vector((0, 0, 0.06))
    arrows += arrow("ArrL", hp + Vector((-0.2, -0.06, 0.02)), (1, 0.2, -0.1), ym)
    arrows += arrow("ArrR", hp + Vector((0.2, -0.06, 0.02)), (-1, 0.2, -0.1), ym)
    anchor_arrows = empty("Arrows", hp)
    bpy.context.view_layer.update()
    for o in arrows:
        st.keep(o, anchor_arrows)
    for f in range(f_face - 4, s[7][1] + 1, 2):
        key(anchor_arrows, "location", f, dad.bone("head", f) + Vector((0, 0, 0.06)))
    show(arrows, f_face - 4, s[8][0])
    stars = []
    hub = empty("StarHub", BONK + Vector((0, 0.6, 1.25)))
    for i in range(5):
        t = ew.facing_text(f"Star.{i}", "★", (0, 0, 0), (-0.45, -1, 0), 0.2, color=st.YELLOW, strength=2.5)
        t.parent = hub
        t.matrix_parent_inverse.identity()
        t.location = (0.33 * math.cos(i * 1.256), 0.33 * math.sin(i * 1.256), 0.03 * i)
        stars.append(t)
    for f in range(f_hit, s[9][0], 3):
        key(hub, "rotation_euler", f, Euler((0, 0, (f - f_hit) * 0.16)))
    show(stars, f_hit + 6, s[9][0] - 2)
    character.face_keys(dbody, [(f_hit, face_of(st.SHOCK)), (f_hit + 8, face_of(st.SCARED))])

    # at the window, shut out
    o0 = s[10][0] - 8
    at_win = Vector((1.02, 1.62, 0))
    dad.move(s[9][0] - 6, BONK + Vector((0, 0.55, -0.55)), (-52, 0, 0))
    run(dad, s[9][0] - 5, o0 - 1, Vector((-4.0, 0.0, 0)), Vector((0.5, 0.1, 0)), step=4)
    for f in range(s[9][0] - 5, o0, 4):
        dad.move(f, None, (0, 0, 90))
    dad.move(o0, at_win, (0, 0, 90))
    dad.relaxed(o0)
    for i, f in enumerate(range(o0 + 2, s[10][1] + 1, 5)):
        dad.pose(f, upperarm01_L=(-78 if i % 2 else -60, -18, 0), upperarm01_R=(-78, 18, 0),
                 lowerarm01_L=(-70 if i % 2 else -105, 0, 0), lowerarm01_R=(-105 if i % 2 else -70, 0, 0), head=(6, 0, 0))
    character.face_keys(dbody, [(o0, face_of(st.SHOCK)), (f_event - 8, face_of(st.STARE)), (f_event + 6, face_of(st.SIGH))])

    # indoors after all
    c0_ = s[12][0] - 8
    ill = Vector((2.55, 0.55, 0))
    dad.move(c0_ - 1, at_win, (0, 0, 90))
    dad.move(c0_, ill, (0, 0, 0))
    dad.relaxed(c0_)
    dad.pose(f_call - 8, upperarm01_L=(-28, 14, 0), upperarm01_R=(-28, -14, 0), lowerarm01_L=(-132, 0, 0),
             lowerarm01_R=(-132, 0, 0), head=(-8, 0, 0))
    character.face_keys(dbody, [(c0_, face_of(st.SCARED)), (f_one, face_of(st.STARE))])

    # ------------------------------------------------ the woman: holds the door, slams it, phones
    woman.move(1, Vector((3.0, 0.2, 0)), (0, 0, -90))
    woman.relaxed(1)
    d0 = s[9][0] - 4
    for f, a in ((1, 0), (d0, -105), (f_door - 3, -105), (f_door + 3, 4), (f_door + 6, -3), (f_door + 9, 0)):
        key(hinge, "rotation_euler", f, Euler((0, 0, math.radians(a))))
    woman.walk(d0, f_door - 6, Vector((3.0, 0.2, 0)), Vector((2.05, 0.1, 0)), step=6)
    woman.pose(f_door - 6, upperarm01_R=(-30, 0, 0), lowerarm01_R=(-60, 0, 0))
    woman.pose(f_door + 2, upperarm01_R=(-72, 0, 0), lowerarm01_R=(-10, 0, 0))
    woman.pose(f_door + 14, upperarm01_R=(0, 0, 0), lowerarm01_R=(-10, 0, 0))
    woman.move(f_door + 8, Vector((2.05, 0.1, 0)), (0, 0, -90))
    woman.move(s[10][0] - 2, Vector((2.35, 0.95, 0)), (0, 0, -40))
    woman.pose(f_event, upperarm01_L=(-25, -20, 0), lowerarm01_L=(-115, 0, 0), head=(0, 10, 0))     # tiny wave
    for i in range(4):
        woman.pose(f_event + 5 + i * 4, lowerarm01_L=(-135 if i % 2 else -100, 0, 0))
    woman.move(c0_ - 1, Vector((2.35, 0.95, 0)), (0, 0, -40))
    woman.move(c0_, Vector((3.35, 0.6, 0)), (0, 0, -14))
    woman.relaxed(c0_)
    woman.pose(f_call - 6, upperarm01_R=(-42, 22, 0), lowerarm01_R=(-138, 0, 0), head=(0, -8, 0))
    f_ph = f_call - 6
    sc.frame_set(f_ph)
    hand = woman.bone("wrist.R", f_ph, True)
    phone = box("Phone", hand + Vector((-0.04, -0.012, -0.075)), hand + Vector((0.04, 0.012, 0.075)),
                principled("PhoneB", (0.015, 0.015, 0.02), rough=0.25), bevel=0.006)
    show([phone], f_ph, s[13][0])
    num = ew.facing_text("Em", "911", (2.95, 0.35, 2.12), (0, -1, 0), 0.34, color=(1.0, 0.08, 0.05), strength=2.5)
    show([num], f_call, s[13][0])
    # the throat: glowing rings squeezing a red airway
    sc.frame_set(c0_ + 10)
    neck = dad.bone("neck01", c0_ + 10) + Vector((0, -0.16, 0.0))
    rings = [torus("ThroatOuter", 0.12, 0.011, neck + Vector((0, -0.02, 0)),
                   principled("ThroatW", (0.9, 0.92, 1.0), emit=1.0), rot=(math.radians(90), 0, 0))]
    inner = torus("ThroatInner", 0.085, 0.026, neck + Vector((0, -0.03, 0)),
                  principled("ThroatR", (1.0, 0.03, 0.02), emit=2.0), rot=(math.radians(90), 0, 0))
    for f, k_ in ((s[12][0], 1.0), (w.word("throat", shot=12), 1.0), (w.word("breathing", shot=12) + 8, 0.34),
                  (w.word("call", shot=12), 0.34)):
        key(inner, "scale", f, Vector((k_, k_, k_)))
    rings.append(inner)
    show(rings, s[12][0], s[12][1] + 1)

    for body_, at, to in ((dad, ill, Vector((5.35, 0.1, 0))), (woman, Vector((3.35, 0.6, 0)), Vector((5.75, 0.7, 0)))):
        body_.move(s[13][0] - 2, at)
        body_.move(s[13][0] - 1, to)

    # ------------------------------------------------ the kid and the banana
    kid.relaxed(1)
    kid.move(1, SOFA_KID, (0, 0, 0))
    kid.pose(1, upperleg01_L=(-84, -4, 0), upperleg01_R=(-84, 4, 0), lowerleg01_L=(78, 0, 0), lowerleg01_R=(78, 0, 0),
             upperarm01_L=(-12, 0, 0), lowerarm01_L=(-55, 0, 0), upperarm01_R=(-36, 6, 0), lowerarm01_R=(-92, 0, 0))
    bite = s[13][0]
    for i in range(6):
        kid.pose(bite + i * 11, upperarm01_R=(-48 if i % 2 else -36, 6, 0), lowerarm01_R=(-122 if i % 2 else -92, 0, 0),
                 head=(8 if i % 2 else 0, 0, 0))
    character.face_keys(kbody, [(1, face()), (f_one - 6, face()), (f_one + 6, face_of(st.HAPPY))])
    sc.frame_set(bite)
    khand = kid.bone("wrist.R", bite, True)
    yellow_b = principled("Banana", (1.0, 0.68, 0.02), rough=0.45)
    ban = tube("Banana", [Vector((-0.085, 0, 0.035)), Vector((-0.03, 0, -0.008)), Vector((0.035, 0, -0.006)),
                          Vector((0.095, 0, 0.04))], 0.024, yellow_b, taper=[0.45, 1.0, 1.0, 0.4])
    tip = ball("BananaTip", 0.012, (0.097, 0, 0.042), principled("Stem", (0.12, 0.07, 0.01)))
    under(ban, [tip])
    show([ban, tip], s[12][0])
    ban.rotation_euler = (0, math.radians(-38), 0)
    for f in range(s[12][0], total + 1, 2):
        key(ban, "location", f, kid.bone("wrist.R", f, True) + Vector((0, -0.04, 0.035)))
    scent_m = principled("Scent", (1.0, 0.85, 0.1), emit=2.6)
    pa, pb, pc = khand + Vector((0, -0.05, 0.1)), Vector((2.45, 1.95, 1.9)), Vector((0.75, 1.7, 1.55))
    f_bn = w.word("bananas", shot=13)
    for i in range(46):
        u = i / 45
        p = pa.lerp(pb, u).lerp(pb.lerp(pc, u), u) + Vector((0, 0, 0.07 * math.sin(u * 17)))
        o = ball(f"Scent.{i}", 0.014 + 0.012 * u, p, scent_m)
        show([o], s[13][0] + int((f_bn - s[13][0]) * u), s[14][0] + 10)

    # ------------------------------------------------ the cat
    cat = gb.load_cat(0.55)
    cat.rotation_mode = "XYZ"
    cat.rotation_euler = (0, 0, math.radians(-112))
    cat_at = Vector((4.05, 1.65, 0.03))
    for f, p in ((1, cat_at), (f_one - 2, cat_at), (f_one + 22, cat_at + Vector((0.4, -0.25, 0)))):
        key(cat, "location", f, p)
    show([cat], s[13][0] - 2)

    # ------------------------------------------------ the stinger, macro
    skin = tn.noisy("SkinTop", (0.62, 0.3, 0.2), (0.72, 0.38, 0.26), 9.0, rough=0.6, bump=0.25)
    derm = tn.noisy("Derm", (0.7, 0.16, 0.14), (0.82, 0.26, 0.22), 14.0, rough=0.7)
    fat = tn.noisy("Fat", (0.85, 0.55, 0.18), (0.95, 0.68, 0.3), 7.0, rough=0.7, bump=0.5)
    M = MACRO
    box("SkinA", M + Vector((-3, -0.45, -0.12)), M + Vector((3, 2.2, 0.0)), skin, bevel=0.03)
    box("SkinB", M + Vector((-3, -0.44, -0.7)), M + Vector((3, 2.2, -0.12)), derm)
    box("SkinC", M + Vector((-3, -0.43, -1.7)), M + Vector((3, 2.2, -0.7)), fat)
    sky = principled("MacroSky", (0.18, 0.5, 0.85), rough=1.0, emit=0.55)
    box("MacroBack", M + Vector((-8, 4.0, -4)), M + Vector((8, 4.1, 6)), sky)
    chit = principled("Chitin", (0.06, 0.03, 0.01), rough=0.3, coat=0.5)
    sac_m = principled("Venom", (0.85, 0.75, 0.35), rough=0.15, emit=0.35)
    sting = empty("Sting", M + Vector((0, -0.5, 0)))
    shaft = tube("Shaft", [Vector((0.0, 0, -0.42)), Vector((-0.01, 0, -0.1)), Vector((0.02, 0, 0.22))], 0.035, chit,
                 taper=[0.12, 0.75, 1.0])
    barbs = [tube(f"Barb.{i}", [Vector((sx * 0.02, 0, z)), Vector((sx * 0.085, 0, z + 0.07))], 0.012, chit, taper=[1.0, 0.1])
             for i, (sx, z) in enumerate(((1, -0.3), (-1, -0.23), (1, -0.15), (-1, -0.07)))]
    sac = ball("Sac", 0.17, (0.03, 0, 0.38), sac_m)
    under(sting, [shaft, sac] + barbs)
    for f in range(s[11][0] - 10, s[11][1] + 1, 4):
        k_ = 1.18 if ((f - s[11][0]) // 4) % 2 else 0.88
        key(sac, "scale", f, Vector((k_, k_, 1.0 / k_)))
    drop_m = principled("Drop", (0.75, 0.95, 0.1), rough=0.1, emit=1.0)
    for i in range(14):
        o = ball(f"Venom.{i}", 0.022, M + Vector((0, -0.5, -0.42)), drop_m)
        f = s[11][0] + i * 6
        for df, p in ((0, (0, -0.5, -0.43)), (14, (r.uniform(-0.3, 0.3), -0.5, r.uniform(-0.75, -0.55)))):
            key(o, "location", f + df, M + Vector(p))
        show([o], f, min(f + 16, f_scrape + 6))
    card = box("Card", (-0.02, -0.42, 0.0), (0.02, 0.42, 0.66), principled("CardM", (0.05, 0.25, 0.8), rough=0.3), bevel=0.01)
    card.rotation_euler = (0, math.radians(32), 0)
    for f, x in ((f_scrape - 4, -1.5), (f_scrape + 8, -0.14), (f_scrape + 13, 0.75), (f_scrape + 22, 1.6)):
        key(card, "location", f, M + Vector((x, -0.5, 0.02)))
    f_fly = f_scrape + 9
    for f, p, a in ((f_fly, (0, -0.5, 0), 0), (f_fly + 8, (0.6, -0.55, 0.9), 140), (f_fly + 16, (1.5, -0.6, 0.5), 320)):
        key(sting, "location", f, M + Vector(p))
        key(sting, "rotation_euler", f, Euler((0, math.radians(a), 0)))
    petty = ew.facing_text("Petty", "PETTY.", M + Vector((0, -0.6, 1.22)), (0, -1, 0), 0.32, color=(1.0, 0.1, 0.05), strength=2.0)
    show([petty], f_petty, s[11][1] + 1)
    common.add_area_light(M + Vector((-1.5, -2.2, 1.6)), M + Vector((0, 0, 0)), power=90, size=1.6, color=(1.0, 0.95, 0.9),
                          name="MacroKey")

    # ------------------------------------------------ the swarm, shot by shot
    swarm = Swarm(load_bee())

    def around_dad(dx=0.0, dy=0.0, dz=0.0):
        def c(f):
            return dad_pos(f) + Vector((dx, dy, dz))
        return c

    def head_of(f):
        return dad_pos(f) + Vector((0, 0, 0.7))

    stages = [
        (1, Vector((-4.6, 1.8, 2.6)), "cloud", 0.55, DAD0),
        (w.word("swarm", shot=1), Vector((-2.35, 0.3, 1.65)), "cloud", 0.5, head_of),
        (jump + 2, POOL + Vector((0.6, 0, 2.3)), "cloud", 0.6, POOL),
        (f_wait - 6, POOL + Vector((0, -0.2, 1.35)), "queue", 0.95, POOL),
        (f_up + 6, POOL + Vector((0, 0.0, 1.75)), "cloud", 0.55, head_of),
        (f_rent, POOL + Vector((0, -0.35, 1.45)), "cloud", 0.27, head_of),
        (f_down + 4, POOL + Vector((0, 0, 1.6)), "cloud", 0.65, POOL),
        (w0, SWAT + Vector((0, 0.3, 1.9)), "cloud", 0.7, head_of),
        (w.word("slap", shot=5) - 6, SWAT + Vector((0.95, 0.15, 1.7)), "hand", 1.2, SWAT),
        (r0, around_dad(1.9, 0.0, 0.7), "cloud", 0.6, head_of),
        (h0, around_dad(0.0, -1.3, 1.0), "cloud", 0.55, head_of),
        (f_hit + 6, BONK + Vector((0.3, 0.4, 2.1)), "cloud", 0.55, head_of),
        (s[9][0] - 5, around_dad(-1.3, 0.0, 0.75), "cloud", 0.55, head_of),
        (o0, Vector((-0.05, 1.55, 1.95)), "cloud", 0.75, WIN),
        (s[12][0] - 9, Vector((0.3, 1.7, 1.6)), "cloud", 0.5, WIN),
        (f_bn - 4, Vector((0.65, 1.7, 1.6)), "cloud", 0.45, SOFA_KID),
        (f_one + 4, Vector((3.15, 2.1, 1.7)), "cloud", 0.45, SOFA_KID + Vector((0, 0, 1))),
    ]
    swarm.bake(total, stages)

    # ------------------------------------------------ camera targets
    def dad_at(dz=0.12, dx=0.0):
        def fn(f):
            return dad_pos(f) + Vector((dx, 0, dz))
        return fn

    w.anchor("dad_swarm", (-1.55, 0.0, 1.45), 1.15)
    w.anchor("bubble", bub_at, 0.52)
    w.anchor("pool", POOL + Vector((0.35, 0, 1.15)), 1.45)
    w.anchor("pool_head", POOL + Vector((0, 0, 1.3)), 0.65)
    w.anchor("swat", SWAT + Vector((0.45, 0, 1.45)), 1.2)
    w.anchor("runner", dad_at(0.3, 0.7), 1.45)
    w.anchor("hooded", dad_at(0.35), 0.75)
    w.anchor("fence_hit", BONK + Vector((0.0, 0.15, 1.0)), 1.05)
    w.anchor("door", (1.5, 0.05, 1.1), 1.25)
    w.anchor("window", (1.5, 1.6, 1.45), 0.75)
    w.anchor("sting", MACRO + Vector((0, -0.45, 0.12)), 0.78)
    w.anchor("patient", (2.9, 0.55, 1.35), 0.8)
    w.anchor("sofa", (2.6, 2.1, 1.2), 1.25)
    w.anchor("kid_face", kid.bone("head", s[14][0] + 4) + Vector((0.14, 0, -0.3)), 0.6)

    sc.view_settings.exposure = -0.05
    try:
        sc.view_settings.look = "Medium High Contrast"
    except TypeError:
        pass


SHOTS = {}
