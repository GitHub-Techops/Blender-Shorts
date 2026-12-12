"""Video 13: 'The Wind Isn't A Tornado's Worst Part' (tornado): single set, one camera path (lib/world.py).

Layout (metres, people face -Y = the camera side): lawn around the origin, a tornado far behind (+Y), and a
cut-open house at x 1.5..8.5 (front open): window wall at x 1.5, living room, then a small bathroom (x 5..8.5).
The dad is swept up and lands; junk flies; the woman films from the window, then leads everyone to the bathroom;
the cat ends up with the kid's helmet. Characters are posed with plain FK turns about world axes (no IK).
"""
import math
import random

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from lib import anim, character, common, limb
from shots import ear_water as ew
from shots import goosebumps as gb
from shots import saw_stop as st
from shots import yawn as yw

TORNADO = Vector((-4.5, 24.0, 0.0))
DAD_AT = Vector((-3.0, 0.0, 0.0))
LAND = Vector((-1.4, 0.3, 0.0))
WOMAN_WIN = Vector((2.15, 0.95, 0.0))
KID_LIV = Vector((3.7, 1.9, 0.0))
WOMAN_BATH = Vector((5.6, 1.35, 0.0))
DAD_BATH = Vector((7.65, 1.35, 0.0))
KID_BATH = Vector((6.55, 2.35, 0.08))
CAT_AT = Vector((6.65, 0.75, 0.0))

principled, box, ball, cyl, empty, keep = st.principled, st.box, st.ball, st.cyl, st.empty, st.keep


def rng(seed):
    return random.Random(seed)


def key(o, path, frame, value):
    setattr(o, path, value)
    o.keyframe_insert(path, frame=frame)


def show(objs, f0=None, f1=None):
    """Visible only from frame f0 (and before f1)."""
    for o in objs:
        for f, hidden in ((1, f0 is not None and f0 > 1), (f0, False), (f1, True)):
            if f is None:
                continue
            o.hide_render = o.hide_viewport = hidden
            o.keyframe_insert("hide_render", frame=f)
            o.keyframe_insert("hide_viewport", frame=f)


def tree_of(root):
    return [root] + list(root.children_recursive)


def load_model(parts, name, loc, size=None, axis=2, rot=0.0, pick=None):
    """Import a glTF, keep the meshes `pick` accepts, scale so dimension `axis` is `size` m, stand it on loc."""
    root, meshes = st.import_any(parts, name)
    if pick:
        for o in [m for m in meshes if not pick(m)]:
            o.hide_render = o.hide_viewport = True
        meshes = [m for m in meshes if pick(m)]
    root.rotation_euler = (0, 0, math.radians(rot))
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(meshes)
    if size:
        root.scale = (size / (mx - mn)[axis],) * 3
    bpy.context.view_layer.update()
    mn, mx = yw.bounds(meshes)
    root.location += Vector(loc) - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    bpy.context.view_layer.update()
    return root, meshes


# ================================================================ materials
def noisy(name, c1, c2, scale=8.0, rough=0.8, bump=0.0, detail=8.0):
    m = principled(name, c1, rough=rough)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.35, (*c1, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.65, (*c2, 1)
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


# ================================================================ ground and street
def build_ground():
    sc = bpy.context.scene
    grass = noisy("Lawn", (0.035, 0.075, 0.012), (0.09, 0.16, 0.03), scale=3.0, rough=0.95, bump=0.6)
    box("Ground", (-60, -40, -0.1), (60, 70, 0.0), grass)
    box("Road", (-60, 10.0, 0.0), (60, 14.5, 0.012), noisy("Asphalt", (0.03, 0.03, 0.033), (0.055, 0.055, 0.06), 30))
    for x in range(-30, 30, 3):
        box("Lane", (x, 12.18, 0.012), (x + 1.4, 12.32, 0.016), principled("LaneW", (0.8, 0.78, 0.7)))
    box("Path", (-60, 8.6, 0.0), (60, 9.9, 0.02), noisy("Paving", (0.22, 0.21, 0.2), (0.3, 0.29, 0.27), 6))
    root, meshes = st.import_any(("models", "polyhaven", "grass_medium_01", "grass_medium_01_2k.gltf"), "GrassSrc")
    clumps = [m for m in meshes if "_small_" in m.name or "_mid_" in m.name or "_large_" in m.name]
    for m in meshes:
        m.hide_render = m.hide_viewport = True
    r = rng(5)
    for i in range(2600):
        x = r.uniform(-11, 1.3)
        y = r.uniform(-7, 8.4) if i % 3 else r.uniform(-3, 2.5)
        src = r.choice(clumps)
        o = bpy.data.objects.new(f"Grass.{i}", src.data)
        sc.collection.objects.link(o)
        o.location = (x, y, -0.015)
        o.rotation_euler = (math.radians(0), 0, r.uniform(0, 6.3))
        o.scale = (r.uniform(0.7, 1.15),) * 3
    bpy.context.view_layer.update()


def build_street():
    load_model(("models", "american_house", "scene.gltf"), "HouseA", (-15.5, 20.5, 0), size=12.0, axis=0)
    load_model(("models", "suburban_house", "scene.gltf"), "HouseB", (8.5, 22.0, 0), size=11.0, axis=0, rot=90)
    load_model(("models", "american_house", "scene.gltf"), "HouseC", (26.0, 21.0, 0), size=12.0, axis=0)
    _r, meshes = st.import_any(("models", "car_pack", "scene.gltf"), "Cars")
    bpy.context.view_layer.update()
    body = next(m for m in meshes if m.name.startswith("Coupe Body_Body"))
    c = sum((body.matrix_world @ Vector(v) for v in body.bound_box), Vector()) / 8
    mine = []
    for m in meshes:
        mc = sum((m.matrix_world @ Vector(v) for v in m.bound_box), Vector()) / 8
        if (mc - c).to_2d().length < 2.2:
            mine.append(m)
        else:
            m.hide_render = m.hide_viewport = True
    car = empty("Car", c)
    bpy.context.view_layer.update()
    for m in mine:
        keep(m, car)
    car.location = (-7.2, 9.2, c.z)
    load_model(("models", "polyhaven", "island_tree_02", "island_tree_02_2k.gltf"), "Tree", (-8.6, 7.4, 0), size=5.0)
    load_model(("models", "polyhaven", "fire_hydrant", "fire_hydrant_2k.gltf"), "Hydrant", (-5.4, 8.3, 0), size=0.75)
    load_model(("models", "polyhaven", "metal_trash_can", "metal_trash_can_2k.gltf"), "Trash", (0.5, 4.6, 0),
               size=0.95, pick=lambda m: "rust" not in m.name and "lid" not in m.name)


def fence():
    wood = noisy("FenceWood", (0.28, 0.16, 0.07), (0.42, 0.27, 0.13), 14, rough=0.75, bump=0.3)
    for i in range(18):
        x = -2.9 + i * 0.22
        box(f"Picket.{i}", (x, 2.55, 0.05), (x + 0.15, 2.59, 1.12 + 0.03 * (i % 2)), wood, bevel=0.008)
    for z in (0.3, 0.85):
        box("Rail", (-3.0, 2.59, z), (1.05, 2.63, z + 0.08), wood, bevel=0.006)
    box("Post", (-1.55, 2.4, 0.0), (-1.39, 2.56, 1.45), wood, bevel=0.012)
    return wood


# ================================================================ the cut-open house
def build_house():
    cream = principled("Cream", (0.78, 0.68, 0.5), rough=0.85)
    siding = principled("Siding", (0.13, 0.27, 0.42), rough=0.65)
    tile = noisy("Tile", (0.16, 0.42, 0.46), (0.2, 0.48, 0.52), 40, rough=0.25)
    wood = noisy("Floor", (0.3, 0.17, 0.08), (0.42, 0.26, 0.13), 2.5, rough=0.45)
    white = principled("Trim", (0.9, 0.9, 0.87), rough=0.45)
    box("HouseFloor", (1.5, -0.5, 0.0), (5.0, 3.0, 0.03), wood)
    box("BathFloor", (5.0, -0.5, 0.0), (8.6, 3.0, 0.032), noisy("BFloor", (0.24, 0.27, 0.32), (0.32, 0.35, 0.4), 25))
    # west wall (outside siding, inside cream) with the window opening y 0.45..1.55, z 0.95..2.1
    for nm, lo, hi in (("W1", (-0.5, 0.0), (0.45, 2.5)), ("W2", (1.55, 0.0), (3.0, 2.5)),
                       ("W3", (0.45, 0.0), (1.55, 0.95)), ("W4", (0.45, 2.1), (1.55, 2.5))):
        box(nm + "o", (1.45, lo[0], lo[1]), (1.51, hi[0], hi[1]), siding)
        box(nm + "i", (1.51, lo[0], lo[1]), (1.57, hi[0], hi[1]), cream)
    for lo, hi in (((0.41, 0.91), (0.45, 2.14)), ((1.55, 0.91), (1.59, 2.14)), ((0.45, 0.91), (1.55, 0.95)),
                   ((0.45, 2.1), (1.55, 2.14)), ((0.98, 0.95), (1.01, 2.1))):
        box("WinFrame", (1.42, lo[0], lo[1]), (1.6, hi[0], hi[1]), white, bevel=0.004)
    box("BackLiving", (1.57, 3.0, 0.0), (5.0, 3.08, 2.5), cream)
    box("BackBath", (5.0, 3.0, 0.0), (8.6, 3.08, 2.5), tile)
    box("InnerWall", (4.95, 1.0, 0.0), (5.07, 3.0, 2.5), cream)
    box("EastWall", (8.55, -0.5, 0.0), (8.65, 3.0, 2.5), tile)
    for x0, x1 in ((1.45, 8.65),):
        box("TopBeam", (x0, 2.96, 2.5), (x1, 3.12, 2.66), white)
    roof = principled("Roof", (0.12, 0.05, 0.035), rough=0.7)
    o = box("RoofSlab", (1.2, 1.9, 2.66), (8.9, 3.3, 2.76), roof)
    o.rotation_euler.x = math.radians(0)
    # living room dressing
    sofa = principled("Sofa", (0.55, 0.12, 0.07), rough=0.9)
    box("SofaSeat", (2.6, 2.4, 0.1), (4.4, 2.98, 0.48), sofa, bevel=0.08)
    box("SofaBack", (2.6, 2.78, 0.48), (4.4, 2.98, 0.95), sofa, bevel=0.08)
    box("Art", (3.0, 2.97, 1.45), (4.0, 3.0, 2.05), principled("Art", (0.9, 0.55, 0.15), rough=0.5))
    box("Towel", (8.48, 1.7, 1.1), (8.55, 2.2, 1.75), principled("Towel", (0.9, 0.35, 0.3), rough=1.0), bevel=0.02)
    enamel = principled("Enamel", (0.82, 0.83, 0.85), rough=0.18, coat=0.4)      # a plain solid bathtub
    for lo, hi in (((5.75, 2.02, 0.0), (7.45, 2.12, 0.55)), ((5.75, 2.82, 0.0), (7.45, 2.92, 0.55)),
                   ((5.75, 2.12, 0.0), (5.87, 2.82, 0.55)), ((7.33, 2.12, 0.0), (7.45, 2.82, 0.55)),
                   ((5.87, 2.12, 0.0), (7.33, 2.82, 0.1))):
        box("Tub", lo, hi, enamel, bevel=0.035)
    chrome = principled("Chrome", (0.7, 0.72, 0.75), metal=1.0, rough=0.12)
    cyl("Tap", 0.02, 0.18, (7.0, 2.91, 0.72), (0, 1, 0), chrome)
    for x, y, z, p in ((3.3, 0.2, 2.3, 28), (6.8, 0.3, 2.35, 22), (6.6, 2.2, 2.4, 6)):
        common.add_area_light((x, y - 0.4, z), (x, y + 0.6, 0.8), power=p, size=1.2, color=(1.0, 0.92, 0.82),
                              name="HouseLight")
    return {"cream": cream, "siding": siding}


# ================================================================ the tornado
def funnel_material(name, tone, density, seed):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.55, 0.55, 0.2)
    mp.inputs["Location"].default_value = (seed, seed * 2.3, seed * 0.7)
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 9.0
    nz.inputs["Roughness"].default_value = 0.65
    nz.inputs["Distortion"].default_value = 1.6
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.42
    ramp.inputs["From Max"].default_value = 0.66
    ramp.inputs["To Max"].default_value = density
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Value"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")                      # soft edges: fade where seen edge-on
    lw.inputs["Blend"].default_value = 0.3
    fade = nt.nodes.new("ShaderNodeMath")
    fade.operation = "SUBTRACT"
    fade.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], fade.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(ramp.outputs["Result"], mul.inputs[0])
    nt.links.new(fade.outputs[0], mul.inputs[1])
    dif = nt.nodes.new("ShaderNodeEmission")                        # flat colour: no light bounces, fast
    dif.inputs["Color"].default_value = (*tone, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(dif.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def funnel_mesh(name, grow, seed, height=26.0, n=72, m=80):
    r_ = rng(seed)
    ph = [r_.uniform(0, 6.3) for _ in range(6)]
    verts, faces = [], []
    for k in range(m + 1):
        t = k / m
        z = t * height
        rad = (0.7 + 1.0 * t + 7.5 * t ** 2.6) * grow
        sway = Vector((math.sin(t * 4.2 + 1.0) * 1.6 * t, math.cos(t * 3.1) * 0.8 * t, 0))
        for i in range(n):
            a = i / n * 2 * math.pi
            w = 1 + 0.13 * math.sin(3 * a + z * 1.1 + ph[0]) + 0.09 * math.sin(7 * a - z * 2.3 + ph[1]) \
                + 0.06 * math.sin(13 * a + z * 3.7 + ph[2])
            verts.append((sway.x + rad * w * math.cos(a), sway.y + rad * w * math.sin(a), z))
    for k in range(m):
        faces += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = TORNADO
    return o


def spin(o, total, deg_per_frame, start=0.0):
    o.rotation_mode = "XYZ"
    for f in (1, total):
        o.rotation_euler = (0, 0, math.radians(start + deg_per_frame * (f - 1)))
        o.keyframe_insert("rotation_euler", frame=f)
    anim.set_interpolation(o, "LINEAR", "rotation_euler")


def build_tornado(total):
    tones = ((0.035, 0.026, 0.022), (0.07, 0.05, 0.04), (0.12, 0.095, 0.075), (0.17, 0.15, 0.135))
    for i, (grow, dens) in enumerate(((0.55, 1.0), (0.8, 1.0), (1.05, 0.85), (1.35, 0.6))):
        o = funnel_mesh(f"Funnel.{i}", grow, 11 + i)
        o.data.materials.append(funnel_material(f"FunnelMat.{i}", tones[i], dens, 3.1 * i + 1))
        spin(o, total, 9.0 - 1.4 * i)
    dust = funnel_material("DustMat", (0.2, 0.14, 0.09), 0.8, 9.0)
    d = funnel_mesh("DustSkirt", 2.6, 31, height=3.0, m=20)
    d.data.materials.append(dust)
    spin(d, total, 6.0)


# ---------------------------------------------------------------- junk
def junk_meshes():
    mats = [principled("Shingle", (0.05, 0.04, 0.045), rough=0.8), principled("PlankW", (0.4, 0.24, 0.1), rough=0.7),
            principled("Leaf", (0.08, 0.14, 0.02), rough=0.8), principled("Board", (0.55, 0.55, 0.52), rough=0.7),
            principled("Brick", (0.35, 0.09, 0.05), rough=0.8)]
    out = []
    for i, size in enumerate(((0.5, 0.32, 0.03), (1.4, 0.12, 0.05), (0.2, 0.13, 0.01), (0.55, 0.4, 0.04),
                              (0.22, 0.11, 0.07))):
        sx, sy, sz = (v / 2 for v in size)
        v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me = bpy.data.meshes.new(f"Junk{i}")
        me.from_pydata(v, [], f)
        me.materials.append(mats[i])
        out.append(me)
    return out


def piece(mesh, name, loc=(0, 0, 0), scale=1.0, parent=None):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.scale = loc, (scale,) * 3
    if parent is not None:
        o.parent = parent
    return o


def tumble(o, f0, f1, r_, rate=14.0):
    o.rotation_mode = "XYZ"
    base = [r_.uniform(0, 6.3) for _ in range(3)]
    spin_ = [math.radians(r_.uniform(-rate, rate)) for _ in range(3)]
    for f in (f0, f1):
        o.rotation_euler = [b + s * (f - f0) for b, s in zip(base, spin_)]
        o.keyframe_insert("rotation_euler", frame=f)
    anim.set_interpolation(o, "LINEAR", "rotation_euler")


def orbit_junk(meshes, total):
    r = rng(8)
    for k in range(10):
        hub = empty(f"Hub.{k}", TORNADO)
        spin(hub, total, r.uniform(5.0, 10.0), start=r.uniform(0, 360))
        for i in range(34):
            z = r.uniform(0.3, 18)
            rad = (1.2 + 1.3 * z / 26 + 7.5 * (z / 26) ** 2.6) * r.uniform(1.0, 1.9) + r.uniform(0, 1.5)
            a = r.uniform(0, 6.3)
            o = piece(r.choice(meshes), f"Orbit.{k}.{i}", (rad * math.cos(a), rad * math.sin(a), z),
                      r.uniform(0.35, 1.0), parent=hub)
            tumble(o, 1, total, r, 9)


def streaks(meshes, f0, f1, centre, count, seed, spread=(2.5, 3.0, 1.8), speed=0.5):
    """Junk screaming past (left to right) between f0 and f1."""
    r = rng(seed)
    for i in range(count):
        o = piece(meshes[r.choice((0, 0, 1, 2, 2, 3, 4))], f"Streak.{seed}.{i}", scale=r.uniform(0.7, 1.8))
        a = r.randint(f0 - 14, max(f0, f1 - 10))
        p = Vector(centre) + Vector((0, r.uniform(-spread[1], spread[1]), r.uniform(-spread[2] * 0.6, spread[2])))
        dur = int(r.uniform(14, 24) / max(0.2, speed * 2))
        x0, x1 = centre[0] - 7.0, centre[0] + 7.0
        for f, x, dz in ((a, x0, 0.0), (a + dur // 2, (x0 + x1) / 2, 0.35), (a + dur, x1, -0.1)):
            o.location = (x, p.y, p.z + dz * r.uniform(-1, 1.5))
            o.keyframe_insert("location", frame=max(1, f))
        anim.set_interpolation(o, "LINEAR", "location")
        tumble(o, max(1, a), a + dur, r, 30)
        show([o], max(2, a), a + dur)


# ================================================================ people (FK turns about world axes)
class Body:
    """A rig posed with turns about world axes while it stands at the origin facing -Y, then carried by a
    pivot empty (hip height) so it can fly, tumble, slide and turn."""

    def __init__(self, rig, name, at, hip=0.92):
        self.rig, self.hip = rig, hip
        bpy.context.view_layer.update()
        self.rest = {}
        for b in rig.pose.bones:
            q = b.rotation_euler.to_quaternion() if b.rotation_mode != "QUATERNION" else b.rotation_quaternion.copy()
            self.rest[b.name] = (q, (rig.matrix_world @ b.matrix).to_quaternion())
        self.pivot = empty(f"{name}.pivot", (0, 0, hip))
        bpy.context.view_layer.update()
        keep(rig, self.pivot)
        self.pivot.location = Vector(at) + Vector((0, 0, hip))
        self.pivot.rotation_mode = "XYZ"

    def pose(self, frame, **bones):
        """bones: name (with _ for .) = (rx, ry, rz) degrees about WORLD axes on top of the rest pose.
        x<0 swings a hanging limb forward; y<0 lifts the left arm sideways, y>0 the right one."""
        for key_, deg in bones.items():
            name = key_.replace("_", ".")
            b = self.rig.pose.bones[name]
            q0, m = self.rest[name]
            qw = Euler([math.radians(v) for v in deg]).to_quaternion()
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = (m.inverted() @ qw @ m) @ q0
            b.keyframe_insert("rotation_quaternion", frame=frame)

    def move(self, frame, at=None, rot=None):
        if at is not None:
            key(self.pivot, "location", frame, Vector(at) + Vector((0, 0, self.hip)))
        if rot is not None:
            key(self.pivot, "rotation_euler", frame, Euler([math.radians(v) for v in rot]))

    def relaxed(self, frame):
        self.pose(frame, upperarm01_L=(0, 0, 0), upperarm01_R=(0, 0, 0), lowerarm01_L=(-10, 0, 0),
                  lowerarm01_R=(-10, 0, 0), upperleg01_L=(0, 0, 0), upperleg01_R=(0, 0, 0),
                  lowerleg01_L=(0, 0, 0), lowerleg01_R=(0, 0, 0), head=(0, 0, 0), spine03=(0, 0, 0))

    def walk(self, f0, f1, a, b, step=9):
        """Slide from a to b with a simple stride and a bob."""
        n = max(2, (f1 - f0) // step)
        for i in range(n + 1):
            f = f0 + round((f1 - f0) * i / n)
            sw = 0 if i in (0, n) else (26 if i % 2 else -26)
            p = Vector(a).lerp(Vector(b), i / n)
            self.move(f, p + Vector((0, 0, 0.035 if sw else 0.0)))
            self.pose(f, upperleg01_L=(-sw, 0, 0), upperleg01_R=(sw, 0, 0), lowerleg01_L=(max(0, sw) * 0.9, 0, 0),
                      lowerleg01_R=(max(0, -sw) * 0.9, 0, 0), upperarm01_L=(sw * 0.6, 0, 0),
                      upperarm01_R=(-sw * 0.6, 0, 0))

    def kneel(self, f0, f1):
        self.pose(f0, lowerleg01_L=(0, 0, 0), lowerleg01_R=(0, 0, 0))
        self.pose(f1, lowerleg01_L=(92, 0, 0), lowerleg01_R=(92, 0, 0), spine03=(10, 0, 0))

    def bone(self, name, frame, tail=False):
        bpy.context.scene.frame_set(frame)
        b = self.rig.pose.bones[name]
        return self.rig.matrix_world @ (b.tail if tail else b.head)


def build_dad():
    body, rig = character.build_character("man")
    character.load_face_units(body)
    character.arms_down(rig, degrees=8.0)
    bpy.context.view_layer.update()
    st.tee_print(rig, "@WhyInsideFilms")
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.004, 0.0
    return body, Body(rig, "Dad", DAD_AT, 0.95)


def build_kid():
    body, rig = character.build_character("child")
    character.load_face_units(body)
    character.arms_down(rig, degrees=8.0)
    for o in rig.children:
        if o.type == "MESH" and "casualsuit" in o.name:
            d = o.modifiers.new("ClothOut", "DISPLACE")
            d.strength, d.mid_level = 0.009, 0.0
    return body, Body(rig, "Kid", KID_LIV, 0.62)


def build_woman():
    path = common.asset("characters", "woman_turquoise", "rigged.blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("WomanRig", "WomanScan", "TorsoFiller")]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    rig = next(o for o in dst.objects if o.type == "ARMATURE")
    return Body(rig, "Woman", WOMAN_WIN, 0.90)


# ================================================================ the world
def build_world(w, quality="final"):
    sc = bpy.context.scene
    total = w.total
    common.world_hdri(common.asset("hdri", "approaching_storm", "approaching_storm_2k.hdr"), strength=0.8)
    nt = sc.world.node_tree
    env = next(n for n in nt.nodes if n.type == "TEX_ENVIRONMENT")
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.35
    hsv.inputs["Value"].default_value = 0.76
    nt.links.new(env.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bg.inputs["Color"])
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.color, sun.angle = 2.0, (1.0, 0.9, 0.78), math.radians(6)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(52), 0, math.radians(-32))

    build_ground()
    build_street()
    wood = fence()
    mats = build_house()
    build_tornado(total)
    junk = junk_meshes()
    orbit_junk(junk, total)

    s = {n: w.shot_frames(n) for n in range(1, len(w.shots) + 1)}
    f_fly = w.word("flying", shot=2)
    f_minor = w.word("minor", shot=4)
    f_slice, f_ram = w.word("Slice", shot=7), w.word("ram", shot=7)
    f_punch = w.word("punch", shot=8)
    f_surv = w.word("survive", shot=9 + 1)
    f_matt = w.word("mattress", shot=13)

    # ------------------------------------------------ dad
    dbody, dad = build_dad()
    a0 = s[1][0]
    dad.relaxed(a0)
    dad.move(a0, DAD_AT, (0, 0, 0))
    dad.pose(w.word("tornado", shot=1), head=(0, 0, 0))
    dad.pose(w.word("street", shot=1), head=(-5, 0, 42), spine03=(0, 0, 14))
    character.face_keys(dbody, [(a0, st.face()), (w.word("tornado", shot=1), st.face()),
                                (f_fly, st.face_of(st.SHOCK)), (s[4][0] + 40, st.face_of(st.SHOCK)),
                                (f_minor, st.face_of(st.SIGH)), (f_minor + 26, st.face_of(st.RELIEF))])
    dad.move(f_fly - 4, DAD_AT, (0, 0, 0))
    path = [(f_fly + 14, (-3.0, 0.5, 1.6), (-18, 25, 20)), (s[2][1], (-3.4, 1.4, 3.3), (-25, 80, 60)),
            (s[3][1], (-4.6, 4.0, 5.6), (20, 200, 120)), (s[4][0] + 40, (-5.4, 5.0, 6.4), (35, 330, 220)),
            (f_minor - 30, (-3.0, 2.0, 4.0), (15, 400, 330)), (f_minor, (LAND.x, LAND.y, -0.12), (0, 360, 360))]
    for f, at, rot in path:
        dad.move(f, at, rot)
    for i, f in enumerate(range(f_fly, f_minor - 6, 9)):
        a, b = (1, -1) if i % 2 else (-1, 1)
        dad.pose(f, upperarm01_L=(40 * a, -105 + 30 * b, 0), upperarm01_R=(40 * b, 105 + 30 * a, 0),
                 lowerarm01_L=(-40, 0, 0), lowerarm01_R=(-60, 0, 0), upperleg01_L=(-45 * a, -12, 0),
                 upperleg01_R=(-45 * b, 12, 0), lowerleg01_L=(50, 0, 0), lowerleg01_R=(25, 0, 0), head=(0, 0, 20 * a))
    dad.relaxed(f_minor + 4)
    dad.move(f_minor + 5, (LAND.x, LAND.y, 0.0), (0, 360, 360))
    dad.pose(f_minor + 12, upperarm01_R=(0, 0, 0), lowerarm01_R=(-10, 0, 0))
    dad.pose(f_minor + 24, upperarm01_R=(-55, 10, 0), lowerarm01_R=(-70, 0, 0))          # shaky thumbs up
    for i in range(5):
        dad.pose(f_minor + 28 + i * 5, spine03=(0, 5 if i % 2 else -5, 0))

    # ------------------------------------------------ distance counter riding above him
    tag = empty("CounterAt", DAD_AT + Vector((0, 0, 2.4)))
    c0, c1 = s[4][0] + 8, f_minor - 4
    for f in range(s[4][0], f_minor + 1, 3):
        bpy.context.scene.frame_set(f)
        p = dad.pivot.location
        key(tag, "location", f, Vector((p.x, p.y - 0.2, p.z + 1.25)))
    values = [120, 310, 540, 760, 930, 1100, 1230, 1307]
    step = (c1 - c0) / len(values)
    for i, v in enumerate(values):
        t = ew.facing_text(f"Count.{v}", f"{v:,} ft", (0, 0, 0), (0, -1, 0), 0.48, color=st.YELLOW, strength=2.5)
        t.parent = tag
        t.matrix_parent_inverse.identity()
        fa = round(c0 + i * step)
        show([t], fa, round(c0 + (i + 1) * step) if v != 1307 else s[4][1])

    # ------------------------------------------------ junk past the camera, fence hits
    streaks(junk, s[5][0] + 20, s[5][1], (-4.5, 9.0, 3.0), 40, 21, spread=(8, 4, 2.5))
    streaks(junk, s[6][0], s[6][1], (-5.0, -1.0, 1.9), 130, 22, spread=(0, 2.0, 1.2))
    streaks(junk, s[7][0], s[11][1], (-4.0, 6.0, 2.2), 70, 23, spread=(0, 2.5, 1.6))
    r = rng(4)
    for i in range(6):                                                  # shingles thunk into the post
        hit = Vector((-1.53 + r.uniform(-0.02, 0.05), 2.37, 0.55 + 0.15 * i))
        o = piece(junk[0], f"Slicer.{i}", scale=0.75)
        fh = f_slice + i * 2 - 2
        for f, p in ((fh - 9, hit + Vector((-4.5, -1.5 + r.uniform(-.4, .4), 0.6))), (fh, hit)):
            key(o, "location", f, p)
        o.rotation_euler = (math.radians(r.uniform(-25, 25)), math.radians(r.uniform(-30, 30)), math.radians(90))
        anim.set_interpolation(o, "LINEAR", "location")
        show([o], fh - 9)
    chair, _m = load_model(("models", "lawn_chair", "scene.gltf"), "Chair", (0, 0, 0), size=0.95)
    chair.rotation_mode = "XYZ"
    base = chair.location.copy()
    for f, p, rot in ((f_ram - 18, (-6.0, 0.8, 0.9), (-80, 40, 0)), (f_ram, (-0.55, 2.2, 0.35), (60, 200, 80)),
                      (f_ram + 8, (-0.5, 1.6, 0.65), (110, 260, 100)), (f_ram + 22, (-0.3, 1.2, -0.02), (90, 270, 110))):
        key(chair, "location", f, base + Vector(p))
        key(chair, "rotation_euler", f, Euler([math.radians(v) for v in rot]))
    show(tree_of(chair), f_ram - 18, s[11][0])
    for i in range(14):                                                 # splinters at the chair hit
        o = piece(junk[1], f"Splinter.{i}", scale=r.uniform(0.12, 0.3))
        p0 = Vector((-0.55, 2.45, 0.6))
        v = Vector((r.uniform(-1, 1), r.uniform(-1.4, -0.3), r.uniform(-0.3, 1.0)))
        key(o, "location", f_ram, p0)
        key(o, "location", f_ram + 16, p0 + v)
        tumble(o, f_ram, f_ram + 16, r, 40)
        show([o], f_ram, f_ram + 30)

    dad.pose(f_slice - 10, upperarm01_L=(0, 0, 0), upperarm01_R=(0, 0, 0), lowerarm01_L=(-10, 0, 0),
             lowerarm01_R=(-10, 0, 0), spine03=(0, 0, 0), head=(0, 0, 0))
    dad.pose(f_slice, upperarm01_L=(-105, -30, 0), upperarm01_R=(-105, 30, 0), lowerarm01_L=(-100, 0, 0),
             lowerarm01_R=(-100, 0, 0), spine03=(18, 0, 0), head=(14, 0, -25))

    # ------------------------------------------------ the two-by-four through the wall
    plank = box("TwoByFour", (-1.2, -0.045, -0.02), (1.2, 0.045, 0.02), st.principled("Pine", (0.7, 0.48, 0.22), rough=0.6))
    plank.rotation_euler = (0, 0, 0)
    for f, x, z, tilt in ((f_punch - 10, -6.0, 1.75, -4), (f_punch, 1.25, 1.35, 7), (f_punch + 3, 1.62, 1.32, 8)):
        key(plank, "location", f, Vector((x, 2.2, z)))
        key(plank, "rotation_euler", f, Euler((math.radians(15), math.radians(tilt), 0)))
    show([plank], f_punch - 10)
    crack_m = principled("Hole", (0.02, 0.012, 0.008), rough=1.0)
    hole = []
    for i in range(9):
        a = i / 9 * 2 * math.pi
        o = box(f"Burst.{i}", (-0.008, -0.012, 0), (0.008, 0.012, 0.22), crack_m)
        o.location = (1.438, 2.2 + 0.07 * math.cos(a), 1.33 + 0.07 * math.sin(a))
        o.rotation_euler = (a - math.pi / 2, 0, 0)
        hole.append(o)
    show(hole, f_punch)
    for i in range(16):
        o = piece(junk[1], f"Chip.{i}", scale=r.uniform(0.08, 0.2))
        p0 = Vector((1.4, 2.2, 1.33))
        key(o, "location", f_punch, p0)
        key(o, "location", f_punch + 14, p0 + Vector((r.uniform(-1.0, -0.2), r.uniform(-.7, .7), r.uniform(-.7, .7))))
        tumble(o, f_punch, f_punch + 14, r, 40)
        show([o], f_punch, f_punch + 26)

    # ------------------------------------------------ the woman at the window, filming
    woman = build_woman()
    woman.move(1, WOMAN_WIN, (0, 0, -90))                               # faces -X, out of the window
    woman.pose(1, upperarm01_L=(-32, 0, 0), upperarm01_R=(-32, 0, 0), lowerarm01_L=(-88, 0, 0),
               lowerarm01_R=(-88, 0, 0), head=(0, 0, 0), spine03=(0, 0, 0))
    bpy.context.view_layer.update()
    bpy.context.scene.frame_set(s[9][0])
    hl, hr = woman.bone("wrist.L", s[9][0], True), woman.bone("wrist.R", s[9][0], True)
    phone_at = (hl + hr) / 2 + Vector((-0.02, 0, -0.03))
    phone = box("Phone", phone_at + Vector((-0.006, -0.085, -0.042)), phone_at + Vector((0.006, 0.085, 0.042)),
                principled("PhoneB", (0.015, 0.015, 0.018), rough=0.25), bevel=0.004)
    lens_ = ball("Lens", 0.009, phone_at + Vector((-0.008, 0.055, 0.018)), principled("LensM", (0.1, 0.2, 0.5), metal=1, rough=0.1))
    show([phone, lens_], None, s[11][0])
    common.add_area_light((0.4, 0.1, 1.9), (2.15, 0.95, 1.45), power=22, size=0.7, color=(1.0, 0.95, 0.9),
                          name="WindowFill")
    f_duck = f_surv + 6
    woman.move(f_surv + 2, WOMAN_WIN, (0, 0, -90))
    woman.move(f_duck + 7, WOMAN_WIN + Vector((0.4, 0, -0.14)), (0, -12, -90))
    for o in (phone, lens_):
        base = o.location.copy()
        key(o, "location", f_surv + 2, base)
        key(o, "location", f_duck + 7, base + Vector((0.42, 0, -0.18)))
    # the glass cracks
    crack = principled("Crack", (0.95, 0.98, 1.0), rough=0.3, emit=0.9)
    lines = []
    for i in range(11):
        a = i / 11 * 2 * math.pi + r.uniform(-0.2, 0.2)
        ln = r.uniform(0.18, 0.45)
        o = box(f"Glass.{i}", (-0.002, -0.0025, 0), (0.002, 0.0025, ln), crack)
        o.location = (1.44, 0.74, 1.62)
        o.rotation_euler = (a, 0, 0)
        lines.append(o)
    show(lines, f_surv)
    o = piece(junk[0], "GlassHit", scale=0.7)
    for f, p in ((f_surv - 9, (-3.5, -0.2, 2.1)), (f_surv, (1.38, 0.74, 1.62)), (f_surv + 10, (0.9, 0.6, 0.3))):
        key(o, "location", f, Vector(p))
    tumble(o, f_surv - 9, f_surv + 10, r, 30)
    show([o], f_surv - 9, f_surv + 14)

    # ------------------------------------------------ everyone to the bathroom
    kbody, kid = build_kid()
    kid.relaxed(1)
    kid.move(1, KID_LIV, (0, 0, -20))
    character.face_keys(kbody, [(1, st.face()), (s[9][0], st.face_of(st.STARE)), (f_surv + 4, st.face_of(st.SHOCK)),
                                (s[14][0], st.face_of(st.HAPPY))])
    w0 = s[11][0] - 4
    woman.pose(w0 - 6, upperarm01_L=(-32, 0, 0), upperarm01_R=(-32, 0, 0), lowerarm01_L=(-88, 0, 0),
               lowerarm01_R=(-88, 0, 0), upperleg01_L=(0, 0, 0), upperleg01_R=(0, 0, 0), lowerleg01_L=(0, 0, 0),
               lowerleg01_R=(0, 0, 0))
    woman.move(w0, WOMAN_WIN + Vector((0.4, 0, -0.14)), (0, -12, -90))
    woman.move(w0 + 7, WOMAN_WIN + Vector((0.4, 0, 0)), (0, 0, 90))
    woman.walk(w0 + 8, w0 + 40, WOMAN_WIN + Vector((0.4, -0.6, 0)), Vector((WOMAN_BATH.x, 0.35, 0)))
    woman.walk(w0 + 41, w0 + 52, Vector((WOMAN_BATH.x, 0.35, 0)), WOMAN_BATH, step=6)
    woman.move(w0 + 56, WOMAN_BATH, (0, 0, 0))
    woman.relaxed(w0 + 56)
    woman.pose(w0 + 64, upperarm01_L=(-20, -32, 0), lowerarm01_L=(-65, 0, 0))             # come on!
    for i in range(5):
        woman.pose(w0 + 70 + i * 6, lowerarm01_L=(-100 if i % 2 else -55, 0, 0))
    woman.relaxed(s[11][1])
    kid.walk(w0 + 6, w0 + 46, KID_LIV, Vector((5.6, 0.45, 0)))
    kid.walk(w0 + 47, w0 + 62, Vector((5.6, 0.45, 0)), Vector((6.55, 1.7, 0)), step=6)
    kid.move(w0 + 68, Vector((6.55, 2.05, 0.55)), (0, 0, 0))                              # hop into the tub
    kid.move(w0 + 76, KID_BATH, (0, 0, 0))
    kid.relaxed(w0 + 78)

    dad.move(s[9][0] - 6, LAND, (0, 360, 360))
    anim.set_interpolation(dad.pivot, "BEZIER")
    dad.move(s[9][0] - 5, DAD_BATH, (0, 0, 0))
    dad.relaxed(s[9][0] - 5)
    character.face_keys(dbody, [(s[11][0], st.face_of(st.SHOCK)), (s[13][0], st.face_of(st.FOCUS)),
                                (s[14][0], st.face_of(st.RELIEF))])
    # duck and cover
    k0 = s[13][0] - 2
    for body_, at in ((dad, DAD_BATH), (woman, WOMAN_BATH)):
        body_.kneel(k0, k0 + 12)
        body_.move(k0, at)
        body_.move(k0 + 12, at - Vector((0, 0, 0.42)))
        body_.pose(k0, upperarm01_L=(0, 0, 0), upperarm01_R=(0, 0, 0), lowerarm01_L=(-10, 0, 0), lowerarm01_R=(-10, 0, 0))
    dad.pose(k0 + 16, upperarm01_L=(-95, -28, 0), upperarm01_R=(-95, 28, 0), lowerarm01_L=(-95, 0, 0), lowerarm01_R=(-95, 0, 0))
    woman.pose(k0 + 16, upperarm01_L=(-55, -15, 0), upperarm01_R=(-55, 15, 0), lowerarm01_L=(-105, 0, 0), lowerarm01_R=(-105, 0, 0))
    mat_m = noisy("Ticking", (0.82, 0.84, 0.9), (0.9, 0.91, 0.95), 30, rough=0.9)
    mattress = box("Mattress", (-1.4, -0.52, -0.1), (1.4, 0.52, 0.1), mat_m, bevel=0.07)
    for x in (-1.0, -0.5, 0.0, 0.5, 1.0):
        stripe = box("Stripe", (x - 0.03, -0.525, -0.103), (x + 0.03, 0.525, 0.103), principled("StripeB", (0.2, 0.35, 0.7), rough=0.9))
        stripe.parent = mattress
        stripe.matrix_parent_inverse.identity()
    for f, z, tilt in ((f_matt - 8, 3.3, 14), (f_matt + 4, 1.52, -3), (f_matt + 9, 1.57, 0)):
        key(mattress, "location", f, Vector((6.6, 1.55, z)))
        key(mattress, "rotation_euler", f, Euler((0, math.radians(tilt), 0)))
    show(tree_of(mattress), f_matt - 8, s[14][0] - 3)
    # they stand up again for the punchline
    for body_, at in ((dad, DAD_BATH), (woman, WOMAN_BATH)):
        body_.move(s[14][0] - 6, at - Vector((0, 0, 0.42)))
        body_.pose(s[14][0] - 6, lowerleg01_L=(92, 0, 0), lowerleg01_R=(92, 0, 0))
        body_.relaxed(s[14][0] - 4)
        body_.move(s[14][0] - 4, at)
    woman.pose(s[14][0], head=(5, 0, 28))
    dad.pose(s[14][0], head=(8, 0, -30))
    f_one = w.word("one", shot=14)
    kid.pose(f_one - 10, upperarm01_R=(0, 0, 0), lowerarm01_R=(-10, 0, 0), head=(0, 0, 0))
    kid.pose(f_one, upperarm01_R=(-50, 12, 0), lowerarm01_R=(-85, 0, 0), head=(6, -8, 0))

    # ------------------------------------------------ the cat in the helmet
    cat = gb.load_cat(0.55)
    cat.rotation_mode = "XYZ"
    cat.rotation_euler = (0, 0, math.radians(-72))
    cat.location = CAT_AT + Vector((0, 0, 0.03))
    bpy.context.view_layer.update()
    pts = [cat.matrix_world @ v.co for v in cat.data.vertices]
    top = max(p.z for p in pts)
    headpts = [p for p in pts if p.z > top - 0.07]
    hc = sum(headpts, Vector()) / len(headpts)
    helmet, hm = load_model(("models", "bike_helmet", "scene.gltf"), "Helmet", (0, 0, 0), size=0.19, axis=1,
                            rot=-72 + 90, pick=lambda m: m.name.startswith("Object_5"))
    mn, mx = yw.bounds(hm)
    helmet.location += Vector((hc.x, hc.y, top - 0.045)) - Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    show([cat] + tree_of(helmet), s[11][0])

    # ------------------------------------------------ "one more wall" arrows
    arrows = []
    for i, (x, f_on) in enumerate(((1.51, w.word("wall", shot=12)), (5.01, w.word("debris", shot=12)))):
        ym = st.principled(f"ArrowY.{i}", st.YELLOW, emit=2.0)
        arrows_i = [box("Shaft", (x - 0.06, 1.6, 2.95), (x + 0.06, 1.66, 3.55), ym)]
        bpy.ops.mesh.primitive_cone_add(radius1=0.2, depth=0.32, location=(x, 1.63, 2.8), rotation=(math.pi, 0, 0))
        tip = bpy.context.active_object
        tip.data.materials.append(ym)
        arrows_i.append(tip)
        num = ew.facing_text(f"WallNo.{i}", str(i + 1), (x, 1.6, 3.85), (0, -1, 0), 0.5, color=st.YELLOW, strength=2.5)
        arrows_i.append(num)
        show(arrows_i, f_on, s[13][0] - 3)
        arrows += arrows_i
    stuck = box("StuckPlank", (0.2, 2.16, 1.3), (1.62, 2.24, 1.36), st.principled("Pine2", (0.7, 0.48, 0.22), rough=0.6))
    show([stuck], s[11][0])
    show([plank], f_punch - 10, s[11][0])

    # ------------------------------------------------ camera targets
    def dad_at(f):
        sc.frame_set(f)
        return dad.pivot.matrix_world.translation.copy() + Vector((0, 0, 0.12))

    w.anchor("dad", dad_at, 1.0)
    w.anchor("funnel", TORNADO + Vector((0.5, 0, 8.0)), 6.5)
    w.anchor("debris", (-5.0, 0.0, 1.9), 1.0)
    w.anchor("fence", (-1.1, 2.3, 0.85), 1.05)
    w.anchor("wall", (1.45, 2.05, 1.35), 0.85)
    w.anchor("window", (1.55, 0.95, 1.45), 0.7)
    w.anchor("bath", (6.55, 1.6, 1.0), 1.35)
    w.anchor("house", (4.45, 1.2, 1.75), 3.45)
    w.anchor("kid_face", kid.bone("head", s[14][0] + 6) + Vector((0, 0, 0.02)), 0.3)
    w.anchor("cat", Vector((hc.x, hc.y, top + 0.1)), 0.4)

    sc.view_settings.exposure = -0.15
    try:
        sc.view_settings.look = "Medium High Contrast"
    except TypeError:
        pass


SHOTS = {}
