"""In-scene graphic devices learned from the genre (genre study 2 in PLAN.md), all our own designs:
glowing chevrons that show a direction of motion, a jagged 3D pain burst, a red skin flush on a character,
big 3D numbers/text, frost mist. Everything here is procedural."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import anim, config, xray

GREEN = config.color("chevron_green")
PAIN_RED = config.color("pain_red")
YELLOW = config.color("text_yellow")


def _glow_mat(name, color, strength):
    return xray.glow(name, color, strength=strength, alpha=1.0)


def _mix_fac(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "MIX_SHADER").inputs["Fac"]


def chevron(name="Chevron", size=1.0, thick=None, depth=None, color=GREEN, strength=6.0):
    """One flat '>' shape pointing +X (extruded along Z), origin at its centre."""
    s = size / 2
    t = thick if thick is not None else 0.22 * size
    depth = depth if depth is not None else 0.1 * size
    pts = [(-s, s), (-s + t, s), (s * 0.2 + t, 0), (-s + t, -s), (-s, -s), (s * 0.2, 0)]
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in ext["geom"]:
        if isinstance(v, bmesh.types.BMVert):
            v.co.z += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    xray.assign(obj, _glow_mat(name + ".mat", color, strength))
    return obj


def chevron_row(name, location, direction, n=3, size=0.4, gap=0.32, color=GREEN, f0=1, frames=48, period=18,
                parent=None, facing=(0, -1, 0)):
    """n chevrons in a row pointing along `direction`, lighting up one after another in a loop (the classic
    'flow this way' cue). Returns the empty holding them."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = location
    d = Vector(direction).normalized()
    z = Vector(facing).normalized()
    z = (z - d * z.dot(d)).normalized()             # the flat side faces the viewer
    y = z.cross(d)
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = Matrix((d, y, z)).transposed().to_quaternion()
    if parent is not None:
        root.parent = parent
    for i in range(n):
        c = chevron(f"{name}.{i}", size=size, color=color)
        c.parent = root
        c.location = (i * gap, 0, 0)
        fac = _mix_fac(c.data.materials[0])
        keys = []
        for start in range(f0 - period, frames + period, period):
            on = start + int(i * period / n)
            keys += [(on - 1, 0.25), (on, 1.0), (on + period // 2, 0.25)]
        anim.socket_keys(fac, [(f, v) for f, v in keys if f >= 0] or [(1, 1.0)])
    anim.keys(root, "scale", [(f0, (0.001, 0.001, 0.001)), (f0 + 5, (1, 1, 1))])
    return root


def pain_burst(name="PainBurst", location=(0, 0, 0), radius=0.1, spikes=11, color=PAIN_RED, f0=1, beats=(),
               facing=(0, -1, 0)):
    """Jagged star (our own pain symbol): flat, glowing, faces `facing`. Pops in at f0, then pulses on `beats`."""
    random.seed(len(name) + spikes)
    bm = bmesh.new()
    centre = bm.verts.new((0, 0, 0))
    ring = []
    for i in range(spikes * 2):
        a = 2 * math.pi * i / (spikes * 2)
        r = radius * (1.0 if i % 2 == 0 else random.uniform(0.45, 0.6)) * random.uniform(0.85, 1.15)
        ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0)))
    for i in range(len(ring)):
        bm.faces.new((centre, ring[i], ring[(i + 1) % len(ring)]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    sol = obj.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = radius * 0.08
    xray.assign(obj, _glow_mat(name + ".mat", color, 5.0))
    obj.location = location
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector(facing).normalized().to_track_quat("Z", "Y")
    keys = [(f0 - 1, (0.001, 0.001, 0.001)), (f0 + 3, (1.25, 1.25, 1.25)), (f0 + 6, (1, 1, 1))]
    for b in beats:
        keys += [(b - 1, (1, 1, 1)), (b + 2, (1.3, 1.3, 1.3)), (b + 6, (1, 1, 1))]
    anim.keys(obj, "scale", sorted(keys, key=lambda k: k[0]))
    return obj


def skin_flush(mesh, centre, radius, f_on, f_peak, f_off=None, color=(0.9, 0.05, 0.04), strength=0.85, f_hold=None):
    """Red flush on a character's skin around a world point (forehead, cheek...): mixes red into every skin
    Base Colour with a soft spherical mask, keyed over time. Works through MPFB node groups."""
    def bsdfs(nt, seen):
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                yield nt, n
            elif n.type == "GROUP" and n.node_tree and n.node_tree.name not in seen:
                seen.add(n.node_tree.name)
                yield from bsdfs(n.node_tree, seen)
    inv = mesh.matrix_world.inverted()
    c = inv @ Vector(centre)
    done = set()
    for slot in mesh.material_slots:
        mat = slot.material
        if not mat or mat.name in done or "skin" not in mat.name.lower() and "body" not in mat.name.lower():
            continue
        done.add(mat.name)
        for nt, b in bsdfs(mat.node_tree, set()):
            base = b.inputs["Base Color"]
            src = base.links[0].from_socket if base.links else None
            coord = nt.nodes.new("ShaderNodeTexCoord")
            dist = nt.nodes.new("ShaderNodeVectorMath")
            dist.operation = "DISTANCE"
            dist.inputs[1].default_value = tuple(c)
            nt.links.new(coord.outputs["Object"], dist.inputs[0])
            ramp = nt.nodes.new("ShaderNodeMapRange")
            ramp.inputs["From Min"].default_value = radius * 0.3
            ramp.inputs["From Max"].default_value = radius
            ramp.inputs["To Min"].default_value = 1.0
            ramp.inputs["To Max"].default_value = 0.0
            nt.links.new(dist.outputs["Value"], ramp.inputs["Value"])
            amt = nt.nodes.new("ShaderNodeMath")
            amt.operation = "MULTIPLY"
            nt.links.new(ramp.outputs["Result"], amt.inputs[0])
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            nt.links.new(amt.outputs[0], mix.inputs["Factor"])
            if src is not None:
                nt.links.new(src, mix.inputs[6])
            else:
                mix.inputs[6].default_value = base.default_value
            mix.inputs[7].default_value = (*color, 1)
            nt.links.new(mix.outputs[2], base)
            keys = [(1, 0.0), (f_on, 0.0), (f_peak, strength)]
            if f_hold and f_hold > f_peak:                 # stay at full strength until f_hold, then fade by f_off
                keys.append((f_hold, strength))
            if f_off:
                keys.append((f_off, 0.0))
            anim.socket_keys(amt.inputs[1], keys)


def text3d(name, body, location, size=0.3, color=YELLOW, strength=3.0, extrude=0.04, font=None, facing=(0, -1, 0)):
    """Big glowing 3D text/number in the scene (e.g. '-20 °C', '1/10')."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    obj = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = (-Vector(facing)).normalized().to_track_quat("Z", "Y")
    obj.data.materials.append(_glow_mat(name + ".mat", color, strength))
    return obj


def mist(name, location, n=24, spread=0.05, rise=0.12, size=0.012, frames=48, color=(0.85, 0.95, 1.0), seed=2,
         direction=(0, 0, -1)):
    """Cold mist: soft translucent puffs that pour off an object and fade (looping)."""
    random.seed(seed)
    mat = xray.glow(name + ".mat", color, strength=1.6, alpha=0.16)
    fac = _mix_fac(mat)
    d = Vector(direction).normalized()
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = location
    for i in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=size * random.uniform(0.7, 1.6))
        p = bpy.context.active_object
        p.name = f"{name}.{i}"
        bpy.ops.object.shade_smooth()
        xray.assign(p, mat)
        p.parent = root
        start = random.randint(-frames, frames)
        o = Vector((random.uniform(-spread, spread), random.uniform(-spread, spread), 0))
        e = o + d * rise + Vector((random.uniform(-spread, spread), random.uniform(-spread, spread), 0)) * 0.8
        anim.keys(p, "location", [(start, tuple(o)), (start + 40, tuple(e))])
        anim.keys(p, "scale", [(start, (0.5, 0.5, 0.5)), (start + 40, (2.2, 2.2, 2.2))])
    anim.socket_keys(fac, [(1, 0.18)])
    return root


# ---------------------------------------------------------------- gauges and numbers (fever, 2026-12-10)
def upright_text(name, body, location, size=0.3, color=YELLOW, strength=3.0, extrude=None):
    """Glowing 3D text standing up, read from -Y (text3d's default facing is degenerate for -Y)."""
    import os
    from . import common
    o = text3d(name, body, location, size=size, color=color, strength=strength,
               extrude=size * 0.04 if extrude is None else extrude,
               font=os.path.join(common.ROOT, "assets", "fonts", "Montserrat-Black.ttf"))
    o.rotation_mode = "XYZ"
    o.rotation_euler = (math.pi / 2, 0, 0)
    return o


DIAL_MIN, DIAL_MAX, DIAL_SWEEP = 36.0, 40.0, math.radians(135)


def dial_angle(value):
    """Needle angle (clockwise from top, seen from -Y) for a temperature on the 36-40 dial."""
    u = (min(max(value, DIAL_MIN), DIAL_MAX) - DIAL_MIN) / (DIAL_MAX - DIAL_MIN)
    return -DIAL_SWEEP + 2 * DIAL_SWEEP * u


def thermostat_dial(name="Dial", size=0.6, value=37.0, location=(0, 0, 0)):
    """Round thermostat gauge facing -Y: cream face, blue-to-red arc, ticks and numbers 36-40, red needle.
    Returns (root, needle); animate with dial_to(needle, [(frame, value), ...]). Root origin = dial centre."""
    from . import skin
    R = size / 2
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = location

    def add(o):
        o.parent = root
        return o
    face = skin._principled(name + ".face", (0.96, 0.95, 0.92), rough=0.35, emit=0.15)
    rim = skin._principled(name + ".rim", (0.85, 0.86, 0.9), rough=0.2, coat=0.8)
    bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=R * 0.12, vertices=96, rotation=(math.pi / 2, 0, 0))
    disc = add(bpy.context.active_object)
    disc.name = name + ".face"
    disc.data.materials.append(face)
    bpy.ops.mesh.primitive_torus_add(major_radius=R * 1.0, minor_radius=R * 0.07, major_segments=96,
                                     minor_segments=16, rotation=(math.pi / 2, 0, 0))
    ring = add(bpy.context.active_object)
    ring.name = name + ".rim"
    ring.data.materials.append(rim)
    for p in ring.data.polygons:
        p.use_smooth = True
    # coloured arc: short glowing segments from blue (36) to red (40)
    n = 28
    for i in range(n):
        u = (i + 0.5) / n
        a = -DIAL_SWEEP + 2 * DIAL_SWEEP * u
        col = (0.25 + 0.75 * u, 0.55 * (1 - abs(u - 0.4)), 1.0 - 0.9 * u)
        bpy.ops.mesh.primitive_cube_add(size=1)
        seg = add(bpy.context.active_object)
        seg.name = f"{name}.arc{i}"
        seg.scale = (R * 2 * DIAL_SWEEP / n * 0.82 * 0.78, R * 0.02, R * 0.09)
        seg.location = (math.sin(a) * R * 0.78, -R * 0.065, math.cos(a) * R * 0.78)
        seg.rotation_euler = (0, a, 0)
        seg.data.materials.append(_glow_mat(f"{name}.arc{i}.mat", col, 1.1))
    for v in range(int(DIAL_MIN), int(DIAL_MAX) + 1):
        a = dial_angle(v)
        bpy.ops.mesh.primitive_cube_add(size=1)
        tick = add(bpy.context.active_object)
        tick.name = f"{name}.tick{v}"
        tick.scale = (R * 0.025, R * 0.02, R * 0.12)
        tick.location = (math.sin(a) * R * 0.62, -R * 0.07, math.cos(a) * R * 0.62)
        tick.rotation_euler = (0, a, 0)
        tick.data.materials.append(_glow_mat(f"{name}.tick.mat", (0.1, 0.12, 0.2), 0.0))
        t = upright_text(f"{name}.num{v}", str(v), (math.sin(a) * R * 0.42, -R * 0.07, math.cos(a) * R * 0.42 - R * 0.05),
                         size=R * 0.17, color=(0.1, 0.12, 0.2), strength=0.0, extrude=R * 0.01)
        add(t)
    unit = upright_text(name + ".unit", "°C", (0, -R * 0.07, -R * 0.45), size=R * 0.16, color=(0.1, 0.12, 0.2),
                        strength=0.0, extrude=R * 0.01)
    add(unit)
    needle_mat = skin._principled(name + ".needle", (0.9, 0.08, 0.05), rough=0.3, emit=0.6)
    pivot = bpy.data.objects.new(name + ".needle", None)
    bpy.context.scene.collection.objects.link(pivot)
    add(pivot)
    pivot.location = (0, -R * 0.1, 0)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=R * 0.06, radius2=R * 0.008, depth=R * 0.72,
                                    location=(0, 0, R * 0.3))
    blade = bpy.context.active_object
    blade.name = name + ".needle.blade"
    blade.scale = (1, 0.35, 1)
    blade.data.materials.append(needle_mat)
    blade.parent = pivot
    bpy.ops.mesh.primitive_cylinder_add(radius=R * 0.09, depth=R * 0.08, vertices=32, rotation=(math.pi / 2, 0, 0))
    hub = bpy.context.active_object
    hub.name = name + ".hub"
    hub.data.materials.append(rim)
    hub.parent = pivot
    pivot.rotation_euler = (0, dial_angle(value), 0)
    return root, pivot


def dial_to(needle, frames_values, overshoot=True):
    """Key the needle to temperatures: [(frame, value), ...]; a small overshoot-and-settle on each move."""
    from . import anim
    keys = []
    prev = None
    for f, v in frames_values:
        a = dial_angle(v)
        if overshoot and prev is not None and f - prev[0] > 6:
            over = a + (a - prev[1]) * 0.06
            keys.append((f - 3, over))
        keys.append((f, a))
        prev = (f, a)
    for f, a in keys:
        needle.rotation_euler = (0, a, 0)
        needle.keyframe_insert("rotation_euler", index=1, frame=f)
    anim.set_interpolation(needle, "BEZIER")


def count_up(name, values, frames, location, size=0.3, colors=None, strength=3.0, fmt="{:.1f} °C"):
    """A glowing number that changes value at given frames: values[i] shows from frames[i] to frames[i+1]-1.
    colors: optional per-value colours (e.g. yellow turning red). Returns the text objects."""
    objs = []
    for i, (v, f) in enumerate(zip(values, frames)):
        col = colors[i] if colors else YELLOW
        o = upright_text(f"{name}.{i}", fmt.format(v), location, size=size, color=col, strength=strength)
        end = frames[i + 1] if i + 1 < len(frames) else None
        for fr, hidden in ((1, f > 1), (f, False)) + (((end, True),) if end else ()):
            o.hide_render = hidden
            o.keyframe_insert("hide_render", frame=max(fr, 1))
        objs.append(o)
    return objs
