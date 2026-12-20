"""Shared set, cast and effects of the long video 'lightning' (scripts/shots/lightning_chNN.py build on it).

park(): lawn, one big tree (TREE), lamp post, ring of trees; sunny and storm sky in one world (weather keys).
Stage: a closed light-blue sphere far from the park for x-ray and cutaway parts (cut to it, never whip).
Person: power_line's Actor + lie / sit / kneel, world-space reach, finger curl. Figure: x-ray body, organs, nerves.
bolt(), rain(), field(): branching lightning, rain whose speed is a function of the frame (freeze, rewind), rings.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from lib import anim, common, config, outdoor, xray
from shots import gas_pump as gp
from shots import mosquito_magnet as mm
from shots import power_line as pl
from shots import saw_stop as st
from shots import stuck_ring as sr
from shots import yawn as yw

V = Vector
principled, box, ball, cyl, empty, keep = st.principled, st.box, st.ball, st.cyl, st.empty, st.keep
TREE = V((-2.4, 1.6, 0.0))
LAMP = V((6.8, 6.5, 0.0))
LEO = V((-1.72, 1.02, 0.0))             # pressed against the trunk
MAYA = V((2.9, -0.5, 0.0))
BLANKET = V((1.5, -0.6, 0.0))
BLUE = config.color("light_blue")
VIOLET = (0.62, 0.55, 1.0)
ELECTRIC = (0.55, 0.72, 1.0)
YELLOW = (1.0, 0.82, 0.05)
MAGENTA = (1.0, 0.035, 0.5)
hide_keys = pl.hide_keys
pop_in = sr.pop_in


def sc():
    return bpy.context.scene


def windows(objs, spans):
    """Visible only inside the frame spans [(f0, f1), ...]."""
    ks = {1: True}
    for a, b in sorted(spans):
        ks[max(1, a)] = False
        ks[b] = True
    hide_keys(objs, sorted(ks.items()))


def everything(o):
    return [o] + list(o.children_recursive)


# ================================================================ sky and park
def world_sky(weather):
    """weather: [(frame, storm 0..1), ...]. Sunny and storm HDRIs mixed by one keyed factor."""
    s = sc()
    wd = bpy.data.worlds.new("Sky")
    s.world = wd
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mix = nt.nodes.new("ShaderNodeMixShader")
    for i, (name, strength, rot) in enumerate((("kloofendal_48d_partly_cloudy_puresky", 1.7, 2.2),
                                               ("approaching_storm", 1.0, 1.0))):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(common.asset("hdri", name, f"{name}_2k.hdr"), check_existing=True)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.name = f"rot{i}"
        mp.inputs["Rotation"].default_value[2] = rot
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.name = f"sky{i}"
        bg.inputs["Strength"].default_value = strength
        if i:                                                # storm: lights the scene, but looks dark itself
            lp = nt.nodes.new("ShaderNodeLightPath")
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = strength, strength * 0.42
            nt.links.new(lp.outputs["Is Camera Ray"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bg.inputs["Strength"])
        nt.links.new(coord.outputs["Generated"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = (1.0, 0.3)[i]
        gm = nt.nodes.new("ShaderNodeGamma")                 # > 1 deepens the storm clouds
        gm.inputs["Gamma"].default_value = (1.0, 1.25)[i]
        nt.links.new(env.outputs["Color"], hs.inputs["Color"])
        nt.links.new(hs.outputs["Color"], gm.inputs["Color"])
        nt.links.new(gm.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs[0], mix.inputs[1 + i])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    anim.socket_keys(mix.inputs["Fac"], weather)
    return nt


def park(weather, seed=4, lawn=True, tree=True):
    """The whole park around the origin; camera side is -Y."""
    rng = random.Random(seed)
    world_sky(weather)
    outdoor.plane("Ground", 130, outdoor.pbr_material("leafy_grass", 3.0, tint=(0.55, 1.2, 0.5), fade=(40, 62)))
    if lawn:
        outdoor.lawn("Lawn", sx=34.0, sy=34.0, center=(0.0, 6.0), density=75.0, seed=seed)
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.angle = math.radians(2.0)
    so = bpy.data.objects.new("Sun", sun)
    sc().collection.objects.link(so)
    so.rotation_euler = (math.radians(48), 0, math.radians(-35))
    for f, k in weather:
        sun.energy = 4.2 * (1 - k) + 0.3 * k
        sun.color = (1.0, 0.96, 0.9 + 0.1 * k)
        sun.keyframe_insert("energy", frame=f)
        sun.keyframe_insert("color", frame=f)
    for i in range(44):                                     # a ring of trees on every side, past the action
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(17, 34) if math.sin(a) > -0.15 else rng.uniform(38, 50)
        outdoor.scatter_one(("jacaranda_tree", "island_tree_01", "tree_small_02")[i % 3], f"ring{i}",
                            (math.cos(a) * r, 4 + math.sin(a) * r), rng.uniform(0, 360), rng.uniform(*((0.3, 0.46), (0.3, 0.46), (0.8, 1.2))[i % 3]), rng)
    for i in range(16):
        a = rng.uniform(math.radians(5), math.radians(175))
        r = rng.uniform(10, 18)
        outdoor.scatter_one(f"shrub_0{i % 4 + 1}", f"bush{i}", (math.cos(a) * r, 2 + math.sin(a) * r),
                            rng.uniform(0, 360), rng.uniform(0.8, 1.3), rng)
    out = {}
    if tree:
        out["tree"] = big_tree()
    st.place_prop("street_lamp_01", "Lamp", tuple(LAMP), 0)
    return out


def big_tree():
    """The hero tree: the kit's largest trunk, set on TREE. Returns its object."""
    rng = random.Random(1)
    o = outdoor.scatter_one("jacaranda_tree", "BigTree", (0, 0), 70, 1.0, rng)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    h = max(p.z for p in pts)
    low = [p for p in pts if 0.3 < p.z < 1.6 and (p.x ** 2 + p.y ** 2) < 4]
    cx, cy = (sum(p[i] for p in low) / max(1, len(low)) for i in (0, 1))
    k = 11.0 / h
    o.matrix_world = Matrix.Translation(TREE) @ Matrix.Scale(k, 4) @ Matrix.Translation((-cx, -cy, 0)) @ o.matrix_world
    bpy.context.view_layer.update()
    _drop_low_leaves(o)
    _BARK.clear()
    for m in bpy.data.materials:                             # leaves: let the sun through, they went black
        if "leaves" in m.name and m.use_nodes:
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b and b.inputs["Base Color"].is_linked:
                src = b.inputs["Base Color"].links[0].from_socket
                hs = m.node_tree.nodes.new("ShaderNodeHueSaturation")
                hs.inputs["Value"].default_value, hs.inputs["Saturation"].default_value = 2.1, 1.05
                m.node_tree.links.new(src, hs.inputs["Color"])
                m.node_tree.links.new(hs.outputs["Color"], b.inputs["Base Color"])
    return o


def _drop_low_leaves(o, z=3.5, y=2.4):
    """Leaf cards hanging in front of the trunk end up right at the lens as black rectangles: remove them."""
    import bmesh
    leaf = {i for i, m in enumerate(o.data.materials) if m and "leaves" in m.name}
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bad = []
    for f in bm.faces:
        if f.material_index in leaf:
            c = o.matrix_world @ f.calc_center_median()
            if c.z < z and c.y < y:
                bad.append(f)
    bmesh.ops.delete(bm, geom=bad, context="FACES")
    o.data = o.data.copy()
    bm.to_mesh(o.data)
    bm.free()


_BARK = []


def bark_points():
    """World points of the hero tree's bark (cached per build)."""
    o = bpy.data.objects["BigTree"]
    if not _BARK:
        bark = {i for i, m in enumerate(o.data.materials) if "trunk" in m.name}
        idx = {v for p in o.data.polygons if p.material_index in bark for v in p.vertices}
        _BARK.extend(o.matrix_world @ o.data.vertices[i].co for i in idx)
    return _BARK


def trunk_point(near, z0, z1, left_of=None):
    """Bark point closest to `near` between two heights (left_of: only bark left of that x)."""
    near = V(near)
    return min((p for p in bark_points() if z0 < p.z < z1 and (left_of is None or p.x < left_of)),
               key=lambda p: (p - near).length).copy()


def trunk_path(z0=0.05, z1=9.5, step=0.16, out=0.03):
    """Points running up the front of the left stem, on the bark: the way the current takes."""
    p = trunk_point(TREE + V((-0.3, -1.0, 0.3)), z0, z0 + 0.3)
    pts = [p + V((0, -out, 0))]
    z = z0
    while z < z1:
        z += step
        near = [q for q in bark_points() if abs(q.z - z) < step * 0.6 and (q - p).length < 0.75]
        if not near:
            break
        mean = sum((q.y for q in near)) / len(near)
        p = min(near, key=lambda q: (q - p).xy.length + 0.6 * (q.y - mean))
        pts.append(p + V((0, -out, 0)))
    return pts


def rain(total, speed=lambda f: 0.36, spans=None, n=6500, area=(26, 22, 9.0), center=(0, 1), seed=3):
    """Falling streaks; speed(frame) in metres per frame (0 = frozen in the air, negative = falling up)."""
    rnd = random.Random(seed)
    H = area[2]
    vs, fs = [], []
    for _ in range(n):
        x, y, z = (rnd.uniform(-area[0] / 2, area[0] / 2), rnd.uniform(-area[1] / 2, area[1] / 2), rnd.uniform(0, H))
        if y < 0.2 + 0.1 * abs(x):                     # where the cameras stand: a drop there is a bar on screen
            continue
        L, r = rnd.uniform(0.07, 0.17), rnd.uniform(0.0008, 0.0015)
        for dz in (0, H):                                   # two stacked copies: the loop has no seam
            b = len(vs)
            for k in range(3):
                a = 2 * math.pi * k / 3
                vs += [(x + r * math.cos(a), y + r * math.sin(a), z + dz),
                       (x + r * math.cos(a), y + r * math.sin(a), z + dz + L)]
            for k in range(3):
                q = (k + 1) % 3
                fs.append((b + 2 * k, b + 2 * q, b + 2 * q + 1, b + 2 * k + 1))
    me = bpy.data.meshes.new("Rain")
    me.from_pydata(vs, [], fs)
    me.materials.append(xray.glow("RainMat", (0.75, 0.85, 1.0), strength=1.6, alpha=0.5))
    o = bpy.data.objects.new("Rain", me)
    sc().collection.objects.link(o)
    o.visible_shadow = False
    o.cycles.use_motion_blur = False
    z = 0.0
    frames, vals = [], []
    for f in range(1, total + 1):
        z += speed(f)
        frames.append(f)
        vals.append((center[0], center[1], -(z % H)))
    mm.write_keys(o, "location", frames, vals)
    if spans is not None:
        windows([o], spans)
    return o


# ================================================================ lightning
def jag(a, b, rnd, rough=0.16, levels=6):
    pts = [V(a), V(b)]
    amp = (pts[1] - pts[0]).length * rough
    for _ in range(levels):
        new = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            m = p.lerp(q, rnd.uniform(0.4, 0.6)) + V([rnd.gauss(0, 1) for _ in range(3)]) * amp * 0.42
            new += [m, q]
        pts = new
        amp *= 0.52
    return pts


def poly(name, pts, radius, mat, taper=True):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", radius, 2, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, (p, c) in enumerate(zip(sp.points, pts)):
        p.co = (*c, 1)
        p.radius = 1.0 - 0.75 * i / len(pts) if taper else 1.0
    cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    sc().collection.objects.link(o)
    o.visible_shadow = False
    return o


def bolt(name, a, b, seed=1, radius=0.02, branches=7, halo=True, rough=0.14, strength=60.0, color=ELECTRIC, lights=3,
         energy=900.0, path=None):
    """Branching bolt a -> b: white-hot core, soft halo, point lights on the channel. Returns a dict."""
    rnd = random.Random(seed)
    core = bpy.data.materials.get("BoltCore") or xray.glow("BoltCore", (0.9, 0.94, 1.0), strength=strength, alpha=1.0)
    hm = bpy.data.materials.get("BoltHalo") or xray.glow("BoltHalo", color, strength=1.6, alpha=0.07)
    L = (V(b) - V(a)).length
    main = [V(p) for p in path] if path else jag(a, b, rnd, rough)
    curves = [poly(name, main, radius, core, taper=False)]
    if halo:
        curves.append(poly(f"{name}Halo", main, radius * 3.2, hm, taper=False))
    for i in range(branches):
        k = rnd.randrange(len(main) // 8, int(len(main) * 0.85))
        d = (main[min(k + 6, len(main) - 1)] - main[k]).normalized()
        d = (d + V([rnd.uniform(-0.9, 0.9) for _ in range(3)])).normalized()
        q = main[k] + d * L * rnd.uniform(0.1, 0.28)
        c = poly(f"{name}B{i}", jag(main[k], q, rnd, 0.16, 5), radius * 0.45, core)
        c["start"] = k / len(main)
        curves.append(c)
    ls = []
    for i in range(lights):
        ld = bpy.data.lights.new(f"{name}L{i}", "POINT")
        ld.color, ld.shadow_soft_size, ld.energy = (0.72, 0.82, 1.0), 0.15, 0.0
        lo = bpy.data.objects.new(ld.name, ld)
        sc().collection.objects.link(lo)
        lo.location = main[int((i + 0.5) / lights * (len(main) - 1))]
        ls.append(ld)
    return {"curves": curves, "lights": ls, "energy": energy, "path": main}


def grow(B, f0, f1):
    """The bolt draws itself from its start to its end between f0 and f1."""
    for c in B["curves"]:
        t0 = c.get("start", 0.0)
        a = f0 + (f1 - f0) * t0
        b = f1 if "start" not in c else min(f1, a + (f1 - f0) * 0.35)
        for f, v in ((a, 0.0), (b, 1.0)):
            c.data.bevel_factor_end = v
            c.data.keyframe_insert("bevel_factor_end", frame=f)
        anim.set_interpolation(c.data, "LINEAR")


def fire(B, spans, flicker=True, seed=0):
    """Visible and lit during the spans, dark outside."""
    rnd = random.Random(seed)
    windows(B["curves"], spans)
    for ld in B["lights"]:
        ks = {1: 0.0}
        for a, b in spans:
            if a > 1:
                ks[a - 1] = 0.0
            for f in range(max(1, a), b, 3 if flicker else max(1, b - a - 1)):
                ks[f] = B["energy"] * (rnd.uniform(0.55, 1.0) if flicker else 1.0)
            ks[b] = 0.0
        for f in sorted(ks):
            ld.energy = ks[f]
            ld.keyframe_insert("energy", frame=f)


def field(center, radius, keys_alpha, f0, f1, color=MAGENTA, rate=14.0):
    """Voltage rings on the grass, running outward from f0 to f1."""
    d, phase, alpha = pl.ripple_disc("Field%d" % f0, V(center), radius, color)
    d.location.z += 0.05
    pl.key_socket(phase, [(f0, 0.0), (f1, (f1 - f0) / rate)])
    anim.set_interpolation(d.data.materials[0].node_tree, "LINEAR")
    pl.key_socket(alpha, keys_alpha)
    return d


def light(name, at, energy, size=0.5, color=(1, 1, 1), kind="AREA", aim=None, keys=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = energy, color
    if kind == "AREA":
        ld.size = size
    else:
        ld.shadow_soft_size = size
    o = bpy.data.objects.new(name, ld)
    sc().collection.objects.link(o)
    o.location = at
    if aim is not None:
        o.rotation_euler = (V(aim) - V(at)).to_track_quat("-Z", "Y").to_euler()
    for f, e in keys or ():
        ld.energy = e
        ld.keyframe_insert("energy", frame=f)
    return o


# ================================================================ people
FINGERS = ("index", "middle", "ring", "pinky")


class Person(pl.Actor):
    """Leo / Maya on flat ground. Poses are keyed on global frames."""

    LEGS0 = dict(upperleg_l=(0, 0, 0), upperleg_r=(0, 0, 0), lowerleg_l=(0, 0, 0), lowerleg_r=(0, 0, 0))

    def __init__(self, key_, at, height, tee=None):
        super().__init__(key_, V(at), height)
        if tee:
            gp.chest_print(self.p, tee, size=0.03)
        self.h = height
        self.hip = (self.rig.matrix_world @ self.p.bone("upperleg_l").head).z
        self.knee = (self.rig.matrix_world @ self.p.bone("lowerleg_l").head).z

    def put(self, f, at, yaw=None, roll=0.0, dz=0.0, pitch=0.0):
        r = self.p.root
        r.location = (at[0], at[1], self.z0 + dz + 0.012 + (at[2] if len(at) > 2 else 0.0))
        r.keyframe_insert("location", frame=f)
        if yaw is not None:
            r.rotation_euler = (pitch, roll, yaw)
            r.keyframe_insert("rotation_euler", frame=f)

    def freeze(self, f):
        """Hold place and pose until frame f (call it before keying the next pose after a pause)."""
        sc().frame_set(f)
        self.p.root.keyframe_insert("location", frame=f)
        self.p.root.keyframe_insert("rotation_euler", frame=f)
        self.P.hold(f)

    def curl(self, f, side, deg=45):
        sg = 1 if side == "l" else -1
        for fi in FINGERS:
            for k in (1, 2, 3):
                try:
                    self.P.pose(f, **{f"{fi}_0{k}_{side}": (0, sg * deg, 0)})
                except KeyError:
                    return

    def stand(self, f, at, yaw, head=(0, 0, 0), spine=(0, 0, 0), **kw):
        self.put(f, at, yaw)
        self.relaxed(f, head=head, spine=spine, **{"spine_01": (0, 0, 0), **kw})

    def lie(self, f, at, yaw, head=(0, 0, 0), dz=0.13, **kw):
        """On the back, feet at `at`; the head points away from where yaw faces."""
        self.put(f, at, yaw, dz=dz - self.z0, pitch=math.radians(-90))
        b = dict(self.LEGS0, upperleg_l=(-4, 0, 7), upperleg_r=(-2, 0, -9), lowerleg_l=(7, 0, 0), lowerleg_r=(4, 0, 0),
                 **self.off("l", 0.5, 0.02, -0.82), **self.off("r", 0.62, 0.02, -0.72), head=head, spine_02=(0, 0, 0),
                 spine_01=(0, 0, 0))
        b.update(kw)
        self.P.pose(f, **b)

    def sit(self, f, at, yaw, seat=0.0, head=(0, 0, 0), spine=(8, 0, 0), chair=False, **kw):
        """On the ground (knees up) or on a seat of height `seat` (chair=True: shins straight down)."""
        self.put(f, at, yaw, dz=-(self.hip - 0.11 - seat))
        legs = (-88, 84) if chair else (-118, 74)
        b = dict(upperleg_l=(legs[0], 0, 5), upperleg_r=(legs[0] + (0 if chair else 7), 0, -5), lowerleg_l=(legs[1], 0, 0),
                 lowerleg_r=(legs[1] - (0 if chair else 6), 0, 0), head=head, spine_02=spine, spine_01=(0, 0, 0),
                 **self.arms_down())
        b.update(kw)
        self.P.pose(f, **b)

    def kneel(self, f, at, yaw, lean=22, head=(12, 0, 0), **kw):
        """Both knees on the ground, thighs upright, upper body leaning forward by `lean`."""
        self.put(f, at, yaw, dz=-(self.knee - 0.07))
        b = dict(upperleg_l=(-8, 0, 6), upperleg_r=(-8, 0, -6), lowerleg_l=(96, 0, 0), lowerleg_r=(96, 0, 0),
                 spine_01=(lean * 0.55, 0, 0), spine_02=(lean * 0.45, 0, 0), head=head, **self.arms_down())
        b.update(kw)
        self.P.pose(f, **b)

    def reach(self, f, side, target, pole=(0, 1, -0.2), tries=14):
        """Wrist to a world point at frame f, whatever the body pose there (solved by iteration). Key it last."""
        sc().frame_set(f)
        S, _E, _H = self.j[side]
        R = self.p.root.matrix_world.to_3x3().normalized().inverted()
        target = V(target)
        wrist = S + R @ (target - self.bone_w(f"upperarm_{side}"))
        best = None
        for _ in range(tries):
            b = self.arm(side, wrist, pole)
            for k, d in b.items():
                self.P._set(k, d)
            bpy.context.view_layer.update()
            err = target - self.bone_w(f"hand_{side}")
            if best is None or err.length < best[0]:
                best = (err.length, b)
            if err.length < 0.006:
                break
            wrist = wrist + (R @ err) * 0.75
        self.P.pose(f, **best[1])
        if best[0] > 0.10:
            print(f"[lightning] {self.p.key} {side} hand {best[0] * 100:.0f} cm short at frame {f}", flush=True)
        return best[0]

    def face(self, off=(0, 0, 0.07)):
        return lambda f: (sc().frame_set(f), self.head_w() + V(off))[1]

    def at_bone(self, bone, off=(0, 0, 0)):
        return lambda f: (sc().frame_set(f), self.bone_w(bone) + V(off))[1]

    def objs(self):
        return everything(self.p.root)


def cast(w, tee=True):
    r = w.script["roster"]
    leo = Person(r["male"], (0, 0, 0), 1.82, tee="@WhyInsideFilms" if tee else None)
    maya = Person(r["female"], (1.5, 0, 0), 1.68)
    return leo, maya


# ================================================================ picnic props
def polyprop(folder, name, at, size=None, rot=0.0, axis=0):
    root, _ = st.place_prop(folder, name, (0, 0, 0), rot)
    bpy.context.view_layer.update()
    ms = [o for o in everything(root) if o.type == "MESH"]
    if size:
        mn, mx = yw.bounds(ms)
        k = size / (mx - mn)[axis]
        root.scale = tuple(v * k for v in root.scale)
        bpy.context.view_layer.update()
    mn, mx = yw.bounds(ms)
    root.location += V(at) - V(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bpy.context.view_layer.update()
    return root


def salad_bowl(at=(0, 0, 0), size=0.34):
    """The potato salad: a wooden bowl (Poly Haven) heaped with creamy potato chunks and herbs. Origin = bowl base."""
    e = empty("Salad", V((0, 0, 0)))
    b = polyprop("wooden_bowl_01", "SaladBowl", (0, 0, 0), size=size)
    keep(b, e)
    mn, mx = yw.bounds([o for o in everything(b) if o.type == "MESH"])
    top, R = mx.z, size * 0.40
    rnd = random.Random(5)
    pot = principled("Potato", (0.93, 0.74, 0.36), rough=0.35)
    pot.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.25
    may = principled("Mayo", (0.86, 0.75, 0.5), rough=0.3)
    herb = principled("Herb", (0.09, 0.3, 0.05), rough=0.6)
    tex = bpy.data.textures.new("PotLumps", "CLOUDS")
    tex.noise_scale = 0.03

    def z_at(r):
        return top - size * 0.1 + R * 0.42 * math.sqrt(max(0.0, 1 - (r / R) ** 2))

    bits = [ball("MayoBed", R, (0, 0, top - size * 0.1), may, seg=40)]
    bits[0].scale = (1, 1, 0.42)
    for i in range(74):
        a, r = rnd.uniform(0, 6.28), R * math.sqrt(rnd.random()) * 0.92
        q = size * rnd.uniform(0.045, 0.075)
        c = box(f"Chunk{i}", (-q, -q * 0.8, -q * 0.7), (q, q * 0.8, q * 0.7), pot, bevel=q * 0.45)
        for q_ in c.data.polygons:
            q_.use_smooth = True
        sb = c.modifiers.new("S", "SUBSURF")
        sb.levels = sb.render_levels = 2
        d = c.modifiers.new("L", "DISPLACE")
        d.texture, d.strength, d.texture_coords = tex, q * 0.5, "GLOBAL"
        c.location = (r * math.cos(a), r * math.sin(a), z_at(r) + q * 0.15)
        c.rotation_euler = [rnd.uniform(0, 3) for _ in range(3)]
        bits.append(c)
    for i in range(60):
        a, r = rnd.uniform(0, 6.28), R * math.sqrt(rnd.random()) * 0.9
        h = box(f"Herb{i}", (-0.005, -0.002, -0.001), (0.005, 0.002, 0.001), herb)
        h.location = (r * math.cos(a), r * math.sin(a), z_at(r) + size * rnd.uniform(0.02, 0.06))
        h.rotation_euler = [rnd.uniform(0, 3) for _ in range(3)]
        bits.append(h)
    bpy.context.view_layer.update()
    for o in bits:
        keep(o, e)
    e.location = at
    bpy.context.view_layer.update()
    e["r"], e["top"] = size / 2, top
    return e


def hold_bowl(p, bowl, f, at_local=(0, -0.40, 1.12)):
    """The bowl in front of the belly, both hands on its sides at frame f. Returns the bowl's world point."""
    sc().frame_set(f)
    m = p.p.root.matrix_world
    R = Matrix.Rotation(p.p.root.rotation_euler.z, 3, "Z")
    at = V((m.translation.x, m.translation.y, m.translation.z - p.z0)) + R @ V(at_local)
    bowl.location = at
    bowl.keyframe_insert("location", frame=f)
    r = bowl["r"] + 0.035
    for side, sx in (("l", 1), ("r", -1)):
        p.reach(f, side, at + R @ V((sx * (r - 0.02), 0.17, 0.0)), pole=(sx * 0.35, 1, -0.5))
        p.curl(f, side, 22)
    return at


def blanket(at=BLANKET, size=(2.3, 1.7)):
    """Red-checked cotton blanket with soft folds."""
    import bmesh
    me = bpy.data.meshes.new("Blanket")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=90, y_segments=70, size=0.5)
    rnd = random.Random(2)
    waves = [(rnd.uniform(-19, 19), rnd.uniform(-19, 19), rnd.uniform(0, 6)) for _ in range(7)]
    for v in bm.verts:
        z = sum(math.sin(a * v.co.x + b * v.co.y + c) for a, b, c in waves) / 7
        v.co = V((v.co.x * size[0], v.co.y * size[1], 0.10 + 0.05 * z))
    bm.to_mesh(me)
    bm.free()
    for q in me.polygons:
        q.use_smooth = True
    o = bpy.data.objects.new("Blanket", me)
    sc().collection.objects.link(o)
    o.location = at
    o.rotation_euler.z = 0.15
    m = principled("Check", (0.8, 0.05, 0.05), rough=0.9)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    me.materials.append(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])

    def node(op, a, val=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        nt.links.new(a, n.inputs[0])
        if val is not None:
            n.inputs[1].default_value = val
        return n

    stripes = [node("GREATER_THAN", node("FRACT", node("MULTIPLY", sep.outputs[ax], 7.0).outputs[0]).outputs[0], 0.5)
               for ax in ("X", "Y")]
    add = node("ADD", stripes[0].outputs[0])
    nt.links.new(stripes[1].outputs[0], add.inputs[1])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (0.9, 0.87, 0.8, 1), (0.5, 0.012, 0.02, 1)
    nt.links.new(node("DIVIDE", add.outputs[0], 2.0).outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    wv = nt.nodes.new("ShaderNodeTexNoise")
    wv.inputs["Scale"].default_value = 220
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.25
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return o


def car(at, rot_deg=0.0):
    root, ms = pl.import_scaled(("models", "ace_11_car", "scene.gltf"), "Car", 1.45, V(at), rot_deg=rot_deg)
    for m in {sl.material for o in ms for sl in o.material_slots if sl.material}:
        if "Transperent" in m.name:
            b = m.node_tree.nodes["Principled BSDF"]
            for ln in list(b.inputs["Alpha"].links):
                m.node_tree.links.remove(ln)
            b.inputs["Alpha"].default_value = 0.14
    return root, ms


# ================================================================ the light-blue stage and the x-ray figure
def stage(i, r=7.0, color=BLUE, strength=0.95, key=420):
    """Closed coloured sphere number i, far from the park. Returns its centre (z = 0 is the floor height)."""
    c = V((220.0 + 60.0 * i, 0.0, 0.0))
    m = bpy.data.materials.new(f"StageWall{i}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    ball(f"Stage{i}", r, c + V((0, 0, 1.0)), m, seg=48)
    if key:
        aim = c + V((0, 0, 1))
        light(f"StKey{i}", c + V((-2.6, -3.4, 3.6)), key, 2.2, (1, 0.97, 0.92), aim=aim)
        light(f"StFill{i}", c + V((3.4, -2.8, 1.6)), key * 0.4, 3.0, (0.92, 0.96, 1), aim=aim)
        light(f"StRim{i}", c + V((1.2, 3.4, 3.2)), key * 0.8, 1.6, aim=aim)
    return c


def organ(kind, centre, size, name=None, axis=2, rot=None):
    """An anatomy model centred on its own pivot empty. Returns (pivot, meshes)."""
    name = name or kind.title()
    root, ms = yw.load_model(kind, "anatomy", name)
    if rot:
        root.rotation_euler = [math.radians(v) for v in rot]
        bpy.context.view_layer.update()
    e = empty(name + "Pivot", V((0, 0, 0)))
    yw.fit(root, ms, V((0, 0, 0)), size, axis=axis)
    keep(root, e)
    e.location = centre
    bpy.context.view_layer.update()
    return e, ms


def tint_emit(ms, color, keys):
    """Adds a keyed glow of one colour to an organ's own materials."""
    for m in {sl.material for o in ms for sl in o.material_slots if sl.material}:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b is None:
            continue
        for ln in list(b.inputs["Emission Color"].links) + list(b.inputs["Emission Strength"].links):
            m.node_tree.links.remove(ln)
        b.inputs["Emission Color"].default_value = (*color, 1)
        anim.socket_keys(b.inputs["Emission Strength"], keys)


def beat(e, frames, amp=0.09):
    """Heartbeats (one squeeze each) at the given frames on an organ pivot."""
    base = tuple(e.scale)
    e.keyframe_insert("scale", frame=1)
    for f in frames:
        for df, k in ((0, 1.0), (2, 1 - amp), (5, 1 + amp * 0.5), (8, 1.0)):
            e.scale = tuple(v * k for v in base)
            e.keyframe_insert("scale", frame=f + df)


class Figure(Person):
    """Glass body on a stage with heart, lungs, brain and a nerve net. Pose it first, then organs() / nerves()."""

    def __init__(self, key_, at, height=1.82, tint=None, edge=1.1, opacity=0.55, name="Glass"):
        super().__init__(key_, at, height)
        self.mat = xray.xray_skin(name, tint=tint or (0.13, 0.42, 0.95), edge_glow=edge, opacity=opacity, blend=0.3)
        for m in self.p.meshes:
            for s_ in m.material_slots:
                s_.material = self.mat
            m.visible_shadow = False

    def organs(self, f=1, kinds=("lungs", "heart", "brain")):
        sc().frame_set(f)
        nk, s2, hd = self.bone_w("neck"), self.bone_w("spine_02"), self.bone_w("head")
        k = self.h / 1.82
        rot = self.p.root.rotation_euler.copy()
        R = self.p.root.matrix_world.to_3x3().normalized()
        c = s2.lerp(nk, 0.55)
        spec = {"lungs": (c + R @ V((0, -0.03, 0.02)) * k, 0.44 * k, 2),
                "heart": (c + R @ V((0.02, -0.11, -0.05)) * k, 0.155 * k, 2),
                "brain": (hd + R @ V((0, 0.0, 0.135)) * k, 0.155 * k, 0)}
        self.o = {}
        for nm in kinds:
            e, ms = organ(nm, *spec[nm][:2], axis=spec[nm][2])
            e.rotation_euler = rot
            bpy.context.view_layer.update()
            mm.pin(e, self.rig, self.p.bone("head" if nm == "brain" else "spine_03"), f)
            self.o[nm] = (e, ms)
        return self.o

    def chain(self, names, f=1):
        sc().frame_set(f)
        return [self.bone_w(n) for n in names]

    def nerves(self, f=1, color=YELLOW, strength=3.0, radius=0.0035, twigs=70, seed=3):
        """Nerve net over the posed skeleton: trunks plus side twigs. Returns (objects, strength socket, colour)."""
        rnd = random.Random(seed)
        mat = xray.glow(f"Nerve{self.p.root.name}", color, strength=strength, alpha=0.95)
        em = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
        paths = [self.chain(("head", "neck", "spine_03", "spine_02", "spine_01"), f)]
        for sd in "lr":
            paths.append(self.chain(("neck", f"upperarm_{sd}", f"lowerarm_{sd}", f"hand_{sd}"), f))
            leg = self.chain(("spine_01", f"upperleg_{sd}", f"lowerleg_{sd}", f"foot_{sd}"), f)
            paths.append([leg[0], leg[0].lerp(leg[1], 0.45), leg[1].lerp(leg[2], 0.2), leg[2], leg[3]])
        out = []
        for i, p in enumerate(paths):
            q = []
            for a, b in zip(p, p[1:]):
                q += [a.lerp(b, t / 8) + V([rnd.gauss(0, 0.004) for _ in range(3)]) for t in range(8)]
            q.append(p[-1])
            out.append(poly(f"NerveT{i}", q, radius, mat, taper=False))
            for j in range(twigs // len(paths)):
                k = rnd.randrange(2, len(q) - 2)
                d = (q[k + 1] - q[k]).normalized()
                side = d.cross(V([rnd.gauss(0, 1) for _ in range(3)])).normalized()
                end = q[k] + (d * rnd.uniform(0.3, 1.0) + side * rnd.uniform(0.3, 0.8)) * rnd.uniform(0.05, 0.11)
                out.append(poly(f"NerveS{i}_{j}", jag(q[k], end, rnd, 0.12, 3), radius * 0.45, mat))
        return out, em.inputs["Strength"], em.inputs["Color"]


def label(name, text, at, size, plate=YELLOW, ink=(0.05, 0.08, 0.25), yaw=0.0, tilt=0.0):
    objs = pl.tbox(name, text, V(at), size, ink, principled(name + "Plate", plate, rough=0.5, emit=0.5))
    if yaw or tilt:
        pl.turn_to(objs, V(at), yaw=yaw, tilt=tilt)
    return objs


def cam_yaw(d):
    """Yaw for a label (it faces -Y) so that it faces a camera standing in direction d."""
    return math.atan2(d[0], -d[1])


def times(w):
    """W(word, shot, occurrence) and s[n] = (first, last) frame of shot n."""
    return (lambda word, shot, occ=1, end=False: w.word(word, occ, shot=shot, end=end),
            {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)})


# ================================================================ more pieces
def faces(p, total, closed=(), wide=(), squint=(), seed=1):
    """Eyelids for the whole chapter: natural blinks, plus spans closed / wide open / squinting. Call it last."""
    r = random.Random(seed)
    W_, Q_, C_ = -9, 15, 35
    ev = {1: 0.0}

    def base(f):
        for spans, v in ((closed, C_), (wide, W_), (squint, Q_)):
            if any(a <= f < b for a, b in spans):
                return v
        return 0.0
    for spans in (closed, wide, squint):
        for a, b in spans:
            if a > 4:
                ev[a - 3] = base(a - 4)
            ev[max(1, a)] = base(a)
            ev[b - 1] = base(b - 1)
            ev[b + 3] = base(b + 3)
    f = r.randint(20, 60)
    while f < total - 6:
        if base(f) < C_ and not any(abs(f - k) < 8 for k in ev if k > 1):
            v = base(f)
            ev.update({f: v, f + 2: 34, f + 3: 34, f + 6: v})
        f += r.randint(46, 110)
    try:
        p.p.bone("eyelid_l")
    except KeyError:                                         # this rig has no eyelids
        return
    for f in sorted(ev):
        p.P.pose(f, eyelid_l=(ev[f], 0, 0), eyelid_r=(ev[f], 0, 0))


def storm_deck(seed=40):
    """The dark cloud base over the park (four slabs). Returns them."""
    return [cloud(f"Over{k}", V((x, y, 15.0 + 0.4 * k)), q, color=(0.06, 0.068, 0.09), seed=seed + k, flat=0.3, emit=0.5)
            for k, (x, y, q) in enumerate(((-3, 4, 17), (8, 9, 15), (-13, 10, 15), (3, 20, 20)))]


def alive(p, f0, f1, head=(0, 0, 0), spine=(0, 0, 0), step=26, amount=1.0, seed=0):
    """Small breathing and head moves on top of a held pose, so nobody is a statue."""
    r = random.Random(seed + f0)
    for f in range(f0, f1 + 1, step):
        a = amount
        p.P.pose(f, head=(head[0] + r.uniform(-2.5, 2.5) * a, head[1], head[2] + r.uniform(-4, 4) * a),
                 spine_02=(spine[0] + r.uniform(-1.2, 1.2) * a, spine[1], spine[2] + r.uniform(-1, 1) * a))


def carry(p, bowl, f0, f1, step=3, at_local=None):
    """The bowl stays in both hands while the person moves."""
    for f in range(f0, f1 + 1, step):
        hold_bowl(p, bowl, f, **({"at_local": at_local} if at_local else {}))


def cloud(name, centre, size, color=(0.3, 0.32, 0.37), n=26, seed=1, flat=0.5, emit=0.35):
    """Cumulus of merged, displaced puffs (one mesh). size = overall width."""
    rnd = random.Random(seed)
    parts = []
    for i in range(n):
        a, r = rnd.uniform(0, 6.28), size * 0.36 * math.sqrt(rnd.random())
        q = size * rnd.uniform(0.1, 0.2) * (1.15 - r / size)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=q, location=(
            r * math.cos(a), r * math.sin(a) * 0.75, q * rnd.uniform(0.2, 0.9) * flat * 2))
        parts.append(bpy.context.active_object)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    rm = o.modifiers.new("R", "REMESH")
    rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", size / 70, True
    for k, (sc_, st_) in enumerate(((0.11, 0.07), (0.035, 0.022))):
        t = bpy.data.textures.new(f"{name}T{k}", "CLOUDS")
        t.noise_scale, t.noise_depth = size * sc_, 3
        d = o.modifiers.new(f"D{k}", "DISPLACE")
        d.texture, d.strength, d.mid_level = t, size * st_, 0.45
    m = principled(name + "M", color, rough=1.0, emit=emit)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.6
    b.inputs["Subsurface Radius"].default_value = (size * 0.05,) * 3
    b.inputs["Specular IOR Level"].default_value = 0.0
    o.data.materials.clear()
    o.data.materials.append(m)
    o.location = centre
    return o


def sign(name, text, at, size, color, strength=2.0):
    strength = min(strength, 1.1)                            # stronger washes out to pink / pale blue
    """Glowing + or - (faces -Y)."""
    t = sr.label(name, text, tuple(at), size=size, color=color, strength=strength)
    t.visible_shadow = False
    return t


RED, SKYBLUE = (1.0, 0.07, 0.05), (0.12, 0.45, 1.0)


def drift(o, f0, f1, d):
    """Straight slow move by d between f0 and f1."""
    a = V(o.location)
    anim.keys(o, "location", [(f0, tuple(a)), (f1, tuple(a + V(d)))])


def phone_at(p, side, f, f0, f1):
    return pl.ear_phone("Phone" + p.p.key + str(f), p, side, f, f0, f1)


def glow_mat(name, color, strength=3.0, alpha=1.0):
    return xray.glow(name, color, strength=strength, alpha=alpha)


def emit_sock(m):
    return next(n for n in m.node_tree.nodes if n.type == "EMISSION").inputs["Strength"]


def alpha_sock(m):
    return next(n for n in m.node_tree.nodes if n.type == "MIX_SHADER").inputs["Fac"]


def flash(frames, at=(-1, -4, 9), energy=9000):
    """Whole-park lightning flashes at the given frames."""
    ks = {1: 0.0}
    for f in frames:
        for df, k in ((-1, 0), (0, 1), (2, 0.25), (3, 0.9), (7, 0.1), (10, 0)):
            ks[max(1, f + df)] = energy * k
    return light("Flash%d" % frames[0], at, 0.0, 3.0, (0.8, 0.88, 1.0), kind="POINT", keys=sorted(ks.items()))


def travel_balls(name, pts, f0, f1, n, size, mat, every=10, dur=40):
    """Beads walking along a polyline one after another."""
    L_ = [0.0]
    for a, b in zip(pts, pts[1:]):
        L_.append(L_[-1] + (b - a).length)

    def at(u):
        d = u * L_[-1]
        for i in range(len(pts) - 1):
            if d <= L_[i + 1]:
                return pts[i].lerp(pts[i + 1], (d - L_[i]) / max(1e-6, L_[i + 1] - L_[i]))
        return pts[-1]
    out = []
    for i in range(n):
        a = f0 + i * every
        if a + 4 > f1:
            break
        o = ball(f"{name}{i}", size, (0, 0, 0), mat, seg=12)
        fr = list(range(a, min(f1, a + dur) + 1))
        mm.write_keys(o, "location", fr, [tuple(at((f - a) / dur)) for f in fr])
        windows([o], [(a, fr[-1])])
        o.visible_shadow = False
        out.append(o)
    return out


def smooth(o):
    for q in o.data.polygons:
        q.use_smooth = True
    return o
