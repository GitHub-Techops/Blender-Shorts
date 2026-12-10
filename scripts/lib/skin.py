"""Skin close-ups for body explainers (procedural, our own): a macro fingertip that can wrinkle, a layered
skin cross-section block (epidermis, dermis, fat, blood vessels, nerve, sweat pores), nerves for the x-ray
hand, a tyre and a bowl of water. Everything is built at 'cutaway scale' (a fingertip is about 4 units tall)."""
import math

import bpy
from mathutils import Vector

from . import config, hand, xray

SKIN, DERMIS, FAT, VESSEL, NERVE, WATER = (config.color(k) for k in
                                           ("skin", "dermis", "fat", "vessel", "nerve", "water"))


# ------------------------------------------------------------------ materials
def _principled(name, color, rough=0.45, sss=0.0, sss_radius=(1.0, 0.35, 0.2), emit=0.0, coat=0.0,
                transmission=0.0, ior=1.45, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = sss_radius
    b.inputs["Subsurface Scale"].default_value = 0.15
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = ior
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return mat


def skin_mat(name="SkinMat", color=SKIN):
    return _principled(name, color, rough=0.42, sss=0.35, coat=0.15)


def water_mat(name="WaterMat"):
    return _principled(name, (0.8, 0.92, 1.0), rough=0.02, transmission=1.0, ior=1.33)


def drop_mat(name="DropMat"):
    return _principled(name, (0.55, 0.8, 1.0), rough=0.03, transmission=0.85, ior=1.33, emit=0.4)


def emission_socket(mat):
    return mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


# ------------------------------------------------------------------ wrinkles
def _wrinkle_texture(name, scale=0.35, turbulence=1.4):
    """Parallel wavy grooves (like pruney fingertips), not blotches."""
    tex = bpy.data.textures.new(name, "WOOD")
    tex.wood_type = "BANDNOISE"
    tex.noise_basis_2 = "SIN"
    tex.noise_type = "SOFT_NOISE"
    tex.turbulence = turbulence
    tex.noise_scale = scale
    return tex


def add_wrinkles(obj, group=None, scale=0.3, across=(1, 0, 0), tilt_deg=12.0, turbulence=2.6):
    """Displace modifier whose strength (returned modifier .strength) animates smooth -> wrinkled.
    The grooves vary along `across` (object space) and so run at right angles to it; an empty steers them."""
    axis = bpy.data.objects.new(obj.name + ".wrinkleAxis", None)
    bpy.context.scene.collection.objects.link(axis)
    axis.parent = obj
    # Band textures vary along x+y+z of their coordinates: rotate so that direction lines up with `across`.
    q = Vector((1, 1, 1)).normalized().rotation_difference(Vector(across).normalized())
    tilt = Vector(across).orthogonal().normalized()
    from mathutils import Quaternion
    axis.rotation_mode = "QUATERNION"
    axis.rotation_quaternion = Quaternion(tilt, math.radians(tilt_deg)) @ q
    disp = obj.modifiers.new("Wrinkles", "DISPLACE")
    disp.texture = _wrinkle_texture(obj.name + ".wrinkleTex", scale, turbulence)
    disp.texture_coords = "OBJECT"
    disp.texture_coords_object = axis
    disp.mid_level = 1.0                      # only push inwards: skin sinks into folds
    disp.strength = 0.0
    if group:
        disp.vertex_group = group
    return disp


# ------------------------------------------------------------------ macro fingertip
def fingertip(name="Fingertip", nail=True, length=3.2):
    """Fingertip pointing +Z, pad facing -Y (towards a camera on -Y), tip at about z=+1.9.
    Returns (obj, wrinkle_modifier)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=120, radius=0.85)
    f = bpy.context.active_object
    f.name = name
    R, L = 0.85, length
    for v in f.data.vertices:                 # hemisphere tip on a long round body (a capsule)
        if v.co.z < 0:                        # lower half -> cylinder, rings spread evenly along it
            ang = math.asin(min(-v.co.z / R, 1.0))
            rxy = math.hypot(v.co.x, v.co.y)
            if rxy > 1e-6:
                v.co.x, v.co.y = v.co.x / rxy * R, v.co.y / rxy * R
            v.co.z = -ang / (math.pi / 2) * L
        v.co.y *= 0.9
        v.co.z += 1.0                         # tip at z = +1.85
    f.data.update()
    bpy.ops.object.shade_smooth()
    vg = f.vertex_groups.new(name="pad")
    for v in f.data.vertices:
        w = min(max((v.co.z + 1.4) / 0.8, 0), 1) * min(max((0.45 - v.co.y) / 0.6, 0), 1)
        if w > 0:
            vg.add([v.index], w, "REPLACE")
    xray.assign(f, skin_mat(name + ".mat"))
    disp = add_wrinkles(f, "pad", scale=0.09, across=(1, 0, 0), turbulence=1.3)
    if nail:                                  # a curved plate hugging the back of the tip
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=32, size=1)
        n = bpy.context.active_object
        n.name = name + ".nail"
        for v in n.data.vertices:             # rounded free edge at the tip end
            x, y = v.co.x, v.co.y
            if y > 0.2:
                lim = math.sqrt(max(0.25 - (y - 0.2) ** 2 * 3.0, 0.0))
                v.co.x = max(min(x, lim), -lim)
        n.scale = (1.1, 1.45, 1)
        n.rotation_euler = (math.radians(90), 0, 0)
        n.location = (0, 1.2, 0.95)
        n.parent = f
        sw = n.modifiers.new("Hug", "SHRINKWRAP")
        sw.target = f
        sw.wrap_method = "NEAREST_SURFACEPOINT"
        sw.offset = 0.012
        sol = n.modifiers.new("Thick", "SOLIDIFY")
        sol.thickness = 0.03
        n.modifiers.new("Smooth", "SUBSURF").levels = 1
        bpy.ops.object.shade_smooth()
        xray.assign(n, _principled(name + ".nailMat", (0.95, 0.8, 0.76), rough=0.18, coat=0.7, sss=0.2))
    return f, disp


# ------------------------------------------------------------------ skin cross-section
def _tube(name, points, radius, mat, resolution=12):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 6
    cu.resolution_u = resolution
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(obj)
    cu.materials.append(mat)
    return obj


def _box(name, size, location, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    b = bpy.context.active_object
    b.name = name
    b.scale = size
    bpy.ops.object.transform_apply(scale=True)
    xray.assign(b, mat)
    return b


def skin_block(w=6.0, d=3.6):
    """Cut-open block of fingertip skin, top surface at z=0, cut face towards -Y.
    Returns dict: top (epidermis, with .wrinkles modifier), vessels [curves], nerve (curve), pores [objs],
    ducts [water columns, scale z 0..1], drops [surface drops]."""
    out = {}
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=300, y_subdivisions=180, size=1)
    top = bpy.context.active_object
    top.name = "Epidermis"
    top.scale = (w, d, 1)
    bpy.ops.object.transform_apply(scale=True)
    out["wrinkles"] = add_wrinkles(top, scale=0.4, across=(1, 0, 0), tilt_deg=20, turbulence=1.2)
    sol = top.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.4
    sol.offset = -1
    bpy.ops.object.shade_smooth()
    xray.assign(top, skin_mat("EpidermisMat", (0.86, 0.62, 0.52)))
    out["top"] = top
    _box("Dermis", (w, d, 1.5), (0, 0, -0.4 - 0.75), _principled("DermisMat", DERMIS, rough=0.6, sss=0.2))
    _box("Fat", (w, d, 1.0), (0, 0, -1.9 - 0.5), _principled("FatMat", FAT, rough=0.5, sss=0.2))
    vmat = _principled("VesselMat", VESSEL, rough=0.25, coat=0.5, emit=0.35)
    y0 = -d / 2
    out["vessels"] = [
        _tube("Vessel.1", [(-w / 2 - 0.1, y0, -0.8), (-1.5, y0, -0.95), (0.5, y0, -0.75), (w / 2 + 0.1, y0, -0.9)], 0.2, vmat),
        _tube("Vessel.2", [(-w / 2 - 0.1, y0 + 0.9, -1.25), (-0.5, y0 + 0.9, -1.1), (1.5, y0 + 0.9, -1.3), (w / 2 + 0.1, y0 + 0.9, -1.15)], 0.17, vmat),
    ]
    nmat = _principled("NerveMat", NERVE, rough=0.35, emit=0.6)
    out["nerve"] = _tube("Nerve", [(-w / 2 - 0.1, y0, -1.55), (-1.8, y0, -1.45), (-0.3, y0, -1.6), (1.2, y0, -1.35),
                                   (w / 2 + 0.1, y0, -1.5)], 0.09, nmat)
    out["nerve_mat"] = nmat
    pmat = _principled("PoreMat", (0.25, 0.1, 0.08), rough=0.8)
    dmat = drop_mat()
    out["pores"], out["ducts"], out["drops"] = [], [], []
    for i, (x, y) in enumerate([(-2.2, -d / 2 + 0.03), (-0.8, -d / 2 + 0.03), (0.6, -d / 2 + 0.03), (2.0, -d / 2 + 0.03), (-1.5, 0.2), (1.3, 0.5)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.08, depth=0.02, location=(x, y, 0.005))
        p = bpy.context.active_object
        p.name = f"Pore.{i}"
        xray.assign(p, pmat)
        out["pores"].append(p)
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.07, depth=1.0, location=(x, y, 0.0))
        c = bpy.context.active_object
        c.name = f"Duct.{i}"
        bpy.ops.object.transform_apply(location=False)
        for v in c.data.vertices:            # origin at the top so scale z grows the column downwards
            v.co.z -= 0.5
        c.location = (x, y, 0.0)
        xray.assign(c, xray.glow(f"DuctGlow.{i}", WATER, strength=4.0, alpha=0.9))
        c.scale = (1, 1, 0.001)
        out["ducts"].append(c)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.18, location=(x + 0.05, y, 0.12))
        dr = bpy.context.active_object
        dr.name = f"Drop.{i}"
        dr.scale = (1, 1, 0.6)
        bpy.ops.object.shade_smooth()
        xray.assign(dr, dmat)
        out["drops"].append(dr)
    return out


def shrink_tube(obj, frames_radii):
    for f, r in frames_radii:
        obj.data.bevel_depth = r
        obj.data.keyframe_insert("bevel_depth", frame=f)


# ------------------------------------------------------------------ x-ray hand nerves
def hand_nerves(bones, offset_y=-0.007, radius=0.0016, angle_deg=11.0):
    """Yellow nerve curves along every finger of the x-ray hand, from the wrist to each fingertip
    (local coordinates of `bones`: fingers point -Z). Returns (curves, wrist_point, tip_points)."""
    comps, co = hand._components(bones)
    cents = [sum((co[i] for i in c), Vector()) / len(c) for c in comps if len(c) > 30]
    wrist = sum(sorted(cents, key=lambda p: -p.z)[:6], Vector()) / 6          # carpal bones (highest z)
    rel = [(c - wrist) for c in cents]
    cos_lim = math.cos(math.radians(angle_deg))
    tips = []
    for i, r in enumerate(rel):
        if r.length < 0.06:
            continue
        if not any(o.length > r.length + 0.004 and r.normalized().dot(o.normalized()) > cos_lim for o in rel):
            tips.append(i)
    mat = _principled("HandNerveMat", NERVE, rough=0.3, emit=4.0)
    curves = []
    for k, t in enumerate(tips):
        d = rel[t].normalized()
        def on_line(r):
            return r.length > 0.02 and r.dot(d) > 0 and (r - d * r.dot(d)).length < 0.006
        chain = sorted([cents[i] for i, r in enumerate(rel) if on_line(r)], key=lambda p: (p - wrist).length)
        pts = [wrist + Vector((0, offset_y, 0))] + [p + Vector((0, offset_y, 0)) for p in chain]
        pts.append(cents[t] + d * 0.008 + Vector((0, offset_y, 0)))
        c = _tube(f"Nerve.{k}", [tuple(p) for p in pts], radius, mat)
        c.parent = bones
        curves.append(c)
    return curves, wrist, [cents[t] for t in tips], mat


def grow(curve, f0, f1, reverse=False):
    """Draw the tube along its length between frames (bevel factor)."""
    cu = curve.data
    attr = "bevel_factor_start" if reverse else "bevel_factor_end"
    setattr(cu, attr, 1.0 if reverse else 0.0)
    cu.keyframe_insert(attr, frame=f0)
    setattr(cu, attr, 0.0 if reverse else 1.0)
    cu.keyframe_insert(attr, frame=f1)


# ------------------------------------------------------------------ props
def tyre(radius=1.6, width=0.9, blocks=40):
    """Car tyre rolling about X: dark rubber torus with a ring of tread blocks (grooves between them)."""
    rubber = _principled("RubberMat", (0.035, 0.035, 0.04), rough=0.75)
    bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.35, minor_radius=0.42, major_segments=96,
                                     minor_segments=32)
    t = bpy.context.active_object
    t.name = "Tyre"
    t.scale = (1, 1, width / 0.84)
    bpy.ops.object.shade_smooth()
    xray.assign(t, rubber)
    t.rotation_euler = (0, math.radians(90), 0)
    hub = bpy.data.objects.new("TyreHub", None)
    bpy.context.scene.collection.objects.link(hub)
    t.parent = hub
    for i in range(blocks):
        a = 2 * math.pi * i / blocks
        for side in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=1)
            b = bpy.context.active_object
            b.name = f"Tread.{i}.{side}"
            b.scale = (width * 0.42, 0.11, 0.2)
            b.location = (side * width * 0.24, -math.sin(a) * (radius + 0.02), math.cos(a) * (radius + 0.02))
            b.rotation_euler = (a + side * 0.25, 0, 0)
            bev = b.modifiers.new("Bevel", "BEVEL")
            bev.width = 0.03
            bev.segments = 3
            xray.assign(b, rubber)
            b.parent = hub
    return hub


def bowl_of_water(location, radius=0.16, height=0.1):
    """Glass bowl with water and an animatable ripple (returns bowl, water, ripple displace modifier)."""
    glass = _principled("BowlGlass", (0.95, 0.97, 1.0), rough=0.02, transmission=1.0, ior=1.5)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=height,
                                        location=(location[0], location[1], location[2] + height / 2))
    bowl = bpy.context.active_object
    bowl.name = "Bowl"
    sol = bowl.modifiers.new("Wall", "SOLIDIFY")
    sol.thickness = 0.006
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for p in bowl.data.polygons:                      # open top
        p.select = p.normal.z > 0.9
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    bowl.modifiers.new("Bevel", "BEVEL").width = 0.003
    bpy.ops.object.shade_smooth()
    xray.assign(bowl, glass)
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=radius - 0.007, fill_type="NGON",
                                      location=(location[0], location[1], location[2] + height * 0.72))
    water = bpy.context.active_object
    water.name = "WaterSurface"
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=40)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()
    tex = bpy.data.textures.new("Ripple", "WOOD")
    tex.wood_type = "RINGS"
    tex.noise_basis_2 = "SIN"
    tex.noise_scale = 0.012
    rip = water.modifiers.new("Ripple", "DISPLACE")
    rip.texture = tex
    rip.texture_coords = "LOCAL"
    rip.strength = 0.0
    sol2 = water.modifiers.new("Body", "SOLIDIFY")
    sol2.thickness = height * 0.68
    xray.assign(water, _principled("BowlWater", (0.75, 0.9, 1.0), rough=0.03, transmission=1.0, ior=1.33))
    return bowl, water, rip
