"""Procedural, illustrative biology props (no downloads). Run inside Blender.

All build at the world origin, resting on z=0 where that makes sense, and return the root object; parts are
parented to it. Sizes are scene metres (pick a readable size; scale is not anatomical). Colours come from
config.style_profile palette where one fits. Mark shots using them "simplified": true in the manifest.

    bacterium(name, length=0.6)       rod (bacillus) with flagella
    virus(name, diameter=0.5)         capsid sphere with spike proteins (corona-like)
    dna(name, length=1.2, turns=3)    double helix with base-pair rungs
    neuron(name, size=0.8)            soma, dendrites, axon with myelin beads
    white_blood_cell(name, diameter)  ruffled leukocyte with a lobed nucleus
"""
import math
import random

import bpy
from mathutils import Vector

from . import config, skin


def _mat(name, color, **kw):
    return skin._principled(name, color, **kw)


def _link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def _curve_tube(name, points, radius, mat, taper_end=False, resolution=10):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.resolution_u = resolution
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1.0)
        p.radius = 1.0
    if taper_end:
        sp.points[-1].radius = 0.2
    sp.use_endpoint_u = True
    sp.order_u = min(4, len(points))
    o = _link(bpy.data.objects.new(name, cu))
    o.data.materials.append(mat)
    return o


def _parent(child, parent):
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


def bacterium(name="Bacterium", length=0.6, flagella=4, seed=3, color=(0.45, 0.78, 0.32)):
    """Rod-shaped bacterium (capsule) lying along X, with wavy flagella from one end."""
    rnd = random.Random(seed)
    r = length * 0.18
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24, location=(0, 0, r))
    body = bpy.context.active_object
    body.name = name
    for v in body.data.vertices:                      # stretch the sphere's middle into a capsule
        v.co.x += math.copysign(length / 2 - r, v.co.x) if abs(v.co.x) > 1e-6 else 0.0
    _smooth(body)
    body.data.materials.append(_mat(name + ".mat", color, rough=0.35, sss=0.35, coat=0.6))
    fmat = _mat(name + ".flagellum", tuple(c * 0.7 for c in color), rough=0.5)
    for i in range(flagella):
        a = 2 * math.pi * i / flagella + rnd.uniform(-0.3, 0.3)
        start = Vector((length / 2 - r * 0.3, math.cos(a) * r * 0.6, r + math.sin(a) * r * 0.6))
        pts = []
        for k in range(9):
            u = k / 8
            pts.append(start + Vector((u * length * 0.9, math.cos(a) * u * r + math.sin(u * 9) * r * 0.35,
                                       math.sin(a) * u * r + math.cos(u * 9) * r * 0.35)))
        _parent(_curve_tube(f"{name}.flagellum{i}", pts, r * 0.05, fmat, taper_end=True), body)
    return body


def virus(name="Virus", diameter=0.5, spikes=60, color=(0.55, 0.62, 0.70), spike_color=(0.85, 0.25, 0.25)):
    """Spherical virus particle with club-shaped spikes evenly spread (Fibonacci sphere)."""
    R = diameter / 2 * 0.78
    bpy.ops.mesh.primitive_ico_sphere_add(radius=R, subdivisions=5, location=(0, 0, diameter / 2))
    core = bpy.context.active_object
    core.name = name
    _smooth(core)
    core.data.materials.append(_mat(name + ".mat", color, rough=0.55, sss=0.2))
    smat = _mat(name + ".spike", spike_color, rough=0.4, coat=0.3)
    golden = math.pi * (3 - math.sqrt(5))
    stalk_len = diameter / 2 - R
    proto = None
    for i in range(spikes):
        z = 1 - 2 * (i + 0.5) / spikes
        rr = math.sqrt(1 - z * z)
        n = Vector((math.cos(golden * i) * rr, math.sin(golden * i) * rr, z))
        if proto is None:
            bpy.ops.mesh.primitive_cylinder_add(radius=stalk_len * 0.12, depth=stalk_len, vertices=10,
                                                location=(0, 0, stalk_len / 2))
            stalk = bpy.context.active_object
            bpy.ops.mesh.primitive_uv_sphere_add(radius=stalk_len * 0.3, segments=16, ring_count=8,
                                                 location=(0, 0, stalk_len))
            head = bpy.context.active_object
            bpy.ops.object.select_all(action="DESELECT")
            stalk.select_set(True)
            head.select_set(True)
            bpy.context.view_layer.objects.active = stalk
            bpy.ops.object.join()
            proto = bpy.context.active_object
            proto.data.materials.append(smat)
            _smooth(proto)
            sp = proto
        else:
            sp = _link(bpy.data.objects.new(f"{name}.spike{i}", proto.data))
        sp.name = f"{name}.spike{i}"
        sp.location = Vector((0, 0, diameter / 2)) + n * R * 0.97
        sp.rotation_mode = "QUATERNION"
        sp.rotation_quaternion = n.to_track_quat("Z", "Y")
        _parent(sp, core)
    return core


def dna(name="DNA", length=1.2, turns=3.0, radius=None, color_a=(0.25, 0.55, 1.0), color_b=(0.95, 0.35, 0.55)):
    """Upright double helix (z from 0 to length) with base-pair rungs in four colours."""
    radius = radius or length * 0.12
    steps = int(turns * 10)
    root = _link(bpy.data.objects.new(name, None))
    for k, (phase, col) in enumerate(((0.0, color_a), (math.pi * 0.8, color_b))):
        pts = [(radius * math.cos(2 * math.pi * turns * u + phase), radius * math.sin(2 * math.pi * turns * u + phase),
                length * u) for u in (i / (steps * 4) for i in range(steps * 4 + 1))]
        o = _curve_tube(f"{name}.strand{k}", pts, radius * 0.14, _mat(f"{name}.strand{k}.mat", col, rough=0.3, coat=0.5),
                        resolution=4)
        _parent(o, root)
    base_cols = [(0.98, 0.78, 0.2), (0.35, 0.85, 0.45), (0.95, 0.45, 0.2), (0.55, 0.45, 0.95)]
    mats = [_mat(f"{name}.base{i}.mat", c, rough=0.4) for i, c in enumerate(base_cols)]
    for i in range(1, steps):
        u = i / steps
        a = 2 * math.pi * turns * u
        p0 = Vector((radius * math.cos(a), radius * math.sin(a), length * u))
        p1 = Vector((radius * math.cos(a + math.pi * 0.8), radius * math.sin(a + math.pi * 0.8), length * u))
        for half, (s, e) in enumerate(((p0, (p0 + p1) / 2), ((p0 + p1) / 2, p1))):
            d = e - s
            bpy.ops.mesh.primitive_cylinder_add(radius=radius * 0.07, depth=d.length, vertices=10,
                                                location=(s + e) / 2)
            rung = bpy.context.active_object
            rung.name = f"{name}.rung{i}.{half}"
            rung.rotation_mode = "QUATERNION"
            rung.rotation_quaternion = d.normalized().to_track_quat("Z", "Y")
            rung.data.materials.append(mats[(i * 2 + half * (1 + i % 2)) % 4])
            _parent(rung, root)
    return root


def neuron(name="Neuron", size=0.8, dendrites=7, seed=5, color=None):
    """Nerve cell: soma, branching dendrites, an axon along +X with myelin beads and terminal branches."""
    rnd = random.Random(seed)
    color = color or tuple(config.color("nerve"))
    mat = _mat(name + ".mat", color, rough=0.4, sss=0.3, emit=0.4)
    myelin = _mat(name + ".myelin", (0.95, 0.92, 0.85), rough=0.5, sss=0.4)
    s = size * 0.09
    bpy.ops.mesh.primitive_uv_sphere_add(radius=s, segments=32, ring_count=16, location=(0, 0, size * 0.3))
    soma = bpy.context.active_object
    soma.name = name
    _smooth(soma)
    soma.data.materials.append(mat)
    c = Vector(soma.location)
    for i in range(dendrites):
        a = math.pi * 0.55 + (i / max(dendrites - 1, 1)) * math.pi * 0.9 + rnd.uniform(-0.15, 0.15)
        el = rnd.uniform(-0.5, 0.5)
        d = Vector((math.cos(a) * math.cos(el), math.sin(el) * 0.6, math.sin(a) * math.cos(el))).normalized()
        L = size * rnd.uniform(0.22, 0.32)
        pts = [c + d * s * 0.8, c + d * L * 0.5 + Vector((0, 0, rnd.uniform(-1, 1) * s * 0.5)), c + d * L]
        _parent(_curve_tube(f"{name}.dend{i}", pts, s * 0.18, mat, taper_end=True), soma)
        for j in range(2):
            b = (d + Vector((rnd.uniform(-0.7, 0.7), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.7, 0.7)))).normalized()
            _parent(_curve_tube(f"{name}.dend{i}.{j}", [pts[-1], pts[-1] + b * L * 0.3, pts[-1] + b * L * 0.55],
                                s * 0.08, mat, taper_end=True), soma)
    ax_len = size * 0.85
    _parent(_curve_tube(f"{name}.axon", [c + Vector((s * 0.8, 0, 0)), c + Vector((ax_len * 0.5, 0, -s * 0.3)),
                                          c + Vector((ax_len, 0, 0))], s * 0.12, mat), soma)
    for k in range(5):
        x = s * 2.2 + k * (ax_len - s * 3) / 5
        bpy.ops.mesh.primitive_cylinder_add(radius=s * 0.3, depth=(ax_len - s * 3) / 5 * 0.8, vertices=20,
                                            location=c + Vector((x + (ax_len - s * 3) / 10, 0,
                                                                 -s * 0.3 * math.sin(math.pi * x / ax_len))),
                                            rotation=(0, math.pi / 2, 0))
        bead = bpy.context.active_object
        bead.name = f"{name}.myelin{k}"
        bpy.ops.object.modifier_add(type="BEVEL")
        bead.modifiers[-1].width = s * 0.12
        bead.modifiers[-1].segments = 4
        _smooth(bead)
        bead.data.materials.append(myelin)
        _parent(bead, soma)
    end = c + Vector((ax_len, 0, 0))
    for j in range(4):
        b = Vector((1, rnd.uniform(-0.6, 0.6), rnd.uniform(-0.8, 0.8))).normalized()
        _parent(_curve_tube(f"{name}.term{j}", [end, end + b * size * 0.08, end + b * size * 0.14], s * 0.06, mat,
                            taper_end=True), soma)
    return soma


def white_blood_cell(name="WhiteBloodCell", diameter=0.6, seed=4, color=(0.93, 0.90, 1.0)):
    """Leukocyte: a ruffled, slightly translucent pale sphere with a darker lobed nucleus showing through."""
    R = diameter / 2
    bpy.ops.mesh.primitive_ico_sphere_add(radius=R, subdivisions=6, location=(0, 0, R))
    cell = bpy.context.active_object
    cell.name = name
    tex = bpy.data.textures.new(name + ".ruffles", "CLOUDS")
    tex.noise_scale = R * 0.25
    d = cell.modifiers.new("Ruffles", "DISPLACE")
    d.texture = tex
    d.strength = R * 0.12
    d.mid_level = 0.5
    _smooth(cell)
    m = _mat(name + ".mat", color, rough=0.45, sss=0.6, coat=0.3)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Transmission Weight"].default_value = 0.35
    cell.data.materials.append(m)
    nmat = _mat(name + ".nucleus", (0.45, 0.30, 0.75), rough=0.5, sss=0.3)
    rnd = random.Random(seed)
    for i in range(3):                                   # three-lobed nucleus (neutrophil-like)
        a = 2 * math.pi * i / 3 + rnd.uniform(-0.3, 0.3)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R * 0.28, segments=24, ring_count=12,
                                             location=(math.cos(a) * R * 0.25, math.sin(a) * R * 0.25,
                                                       R + rnd.uniform(-0.08, 0.08) * R))
        lobe = bpy.context.active_object
        lobe.name = f"{name}.lobe{i}"
        _smooth(lobe)
        lobe.data.materials.append(nmat)
        _parent(lobe, cell)
    return cell
