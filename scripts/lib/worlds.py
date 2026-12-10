"""Procedural environments for the director (no downloads). Run inside Blender.

Each takes (params, centre, radius, lighting, frames): centre/radius = the subject's bounding sphere, so the
set scales to whatever it surrounds. Lights keep the preset's colours and the irradiance it gives at scale 1
(power scaled by distance squared), but are placed inside the set where walls would block them.

    bloodstream(...)  inside a blood vessel: tube along X, glossy red wall, red blood cells drifting along +X
                      params: cells (40), flow (tube radii per second, 0.6), tube (radius factor, 5),
                      wall_color, glow (wall emission, 0.12; warmer/hotter scenes)
    cellular(...)     soft gradient void with out-of-focus cells around (params: color, cells (14))
    space(...)        black sky with procedural stars, one hard key light (params: stars (density 1.0))
"""
import math
import random

import bpy
from mathutils import Vector

from . import common, config, skin


def _world_color(color, strength=1.0):
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w, nt, bg


def _lights_at(lighting, centre, places):
    """places: {key|fill|rim: world position}. Power keeps the preset's irradiance at the subject."""
    preset = config.style()["lighting"][lighting]
    out = []
    for name, pos in places.items():
        L = preset[name]
        d0 = Vector(L["offset"]).length
        d1 = (Vector(pos) - centre).length
        o = common.add_area_light(tuple(pos), tuple(centre), power=L["power"] * (d1 / d0) ** 2,
                                  size=L["size"] * d1 / d0, color=tuple(L["color"]), name=name.capitalize())
        o.visible_camera = False                   # lights sit inside the set: never show the panel itself
        out.append(o)
    return out


def _rbc_mesh(d):
    from . import director
    p = director.proc_rbc("RBC.proto", {"size_m": d}, {})
    return p.root


def bloodstream(params, centre, radius, lighting, frames):
    rnd = random.Random(params.get("seed", 7))
    T = max(radius * params.get("tube", 5.0), 0.5)
    L = T * 16
    bpy.ops.mesh.primitive_cylinder_add(radius=T, depth=L, vertices=96, end_fill_type="NOTHING",
                                        location=centre, rotation=(0, math.pi / 2, 0))
    tube = bpy.context.active_object
    tube.name = "Vessel"
    bpy.ops.object.modifier_add(type="SUBSURF")
    tube.modifiers[-1].levels = tube.modifiers[-1].render_levels = 1
    for p in tube.data.polygons:
        p.use_smooth = True
    wall = skin._principled("VesselWall", tuple(params.get("wall_color", (0.62, 0.10, 0.09))), rough=0.25, sss=0.5,
                            emit=params.get("glow", 0.12), coat=0.6)
    tube.data.materials.append(wall)
    tex = wall.node_tree.nodes.new("ShaderNodeTexNoise")            # gentle surface relief
    tex.inputs["Scale"].default_value = 3.0 / T
    bump = wall.node_tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    wall.node_tree.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    bsdf = next(n for n in wall.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    wall.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _world_color((0.08, 0.01, 0.01), 1.0)
    _lights_at(lighting, centre, {"key": centre + Vector((-T * 0.9, -T * 0.45, T * 0.45)),
                                  "fill": centre + Vector((-T * 0.5, T * 0.5, -T * 0.35)),
                                  "rim": centre + Vector((T * 0.9, T * 0.3, T * 0.5))})
    # drifting red blood cells (linked copies of one mesh), kept clear of the subject
    n = params.get("cells", 40)
    d = max(radius * 0.7, T * 0.18)
    proto = _rbc_mesh(d)
    proto.hide_render = proto.hide_viewport = True
    speed = params.get("flow", 0.6) * T / config.output()["fps"]                 # metres per frame
    span = L * 0.8
    placed = 0
    while placed < n:
        x = rnd.uniform(-span / 2, span / 2)
        a = rnd.uniform(0, 2 * math.pi)
        r = T * math.sqrt(rnd.uniform(0.05, 0.62))
        p = centre + Vector((x, math.cos(a) * r, math.sin(a) * r))
        if (p - centre).length < radius * 1.6 + d:
            continue
        rel = p - centre                           # keep the camera's line of sight clear (it looks along X)
        cam_dir = Vector(params.get("camera_direction", (-1.0, -0.12, 0.06))).normalized()
        along = rel.dot(cam_dir)
        if along > 0 and (rel - cam_dir * along).length < radius * 2.2 + d:
            continue
        o = bpy.data.objects.new(f"RBC.{placed:02}", proto.data)
        bpy.context.scene.collection.objects.link(o)
        o.location = p
        o.rotation_euler = (rnd.uniform(0, 6.3), rnd.uniform(0, 6.3), rnd.uniform(0, 6.3))
        if speed:
            o.keyframe_insert("location", index=0, frame=1)
            o.location.x += speed * (frames - 1)
            o.keyframe_insert("location", index=0, frame=frames)
            o.rotation_euler.x += rnd.uniform(-1, 1)
            o.keyframe_insert("rotation_euler", index=0, frame=frames)
            from . import anim
            anim.set_interpolation(o, "LINEAR")
        placed += 1
    return tube


def cellular(params, centre, radius, lighting, frames):
    rnd = random.Random(params.get("seed", 11))
    c = params.get("color", "light_blue")
    col = tuple(c) if isinstance(c, (list, tuple)) else config.color(c)        # palette name or [r, g, b]
    _world_color(tuple(col), 1.0)
    from . import stage
    stage.studio_lights(target=tuple(centre), scale=max(radius / 0.8, 0.12), preset=lighting)
    mat = skin._principled("CellBg", (0.95, 0.62, 0.68), rough=0.3, sss=0.5, coat=0.5)
    nuc = skin._principled("CellBgNucleus", (0.5, 0.25, 0.7), rough=0.4)
    for i in range(params.get("cells", 14)):
        a = rnd.uniform(0, 2 * math.pi)
        dist = radius * rnd.uniform(4, 9)
        p = centre + Vector((math.cos(a) * dist, abs(math.sin(a)) * dist + radius * 3, rnd.uniform(-2, 2) * radius))
        s = radius * rnd.uniform(0.5, 1.1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=s, segments=32, ring_count=16, location=p)
        c = bpy.context.active_object
        c.name = f"BgCell.{i:02}"
        c.data.materials.append(mat)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=s * 0.4, segments=24, ring_count=12,
                                             location=p + Vector((s * 0.2, -s * 0.5, s * 0.1)))
        nn = bpy.context.active_object
        nn.name = f"BgCell.{i:02}.nucleus"
        nn.data.materials.append(nuc)
        for o in (c, nn):
            for poly in o.data.polygons:
                poly.use_smooth = True


def space(params, centre, radius, lighting, frames):
    w, nt, bg = _world_color((0.0, 0.0, 0.0), 1.0)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 150.0 * params.get("stars", 1.0)
    vor.inputs["Randomness"].default_value = 1.0
    nt.links.new(coord.outputs["Generated"], vor.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")                       # tiny bright points where distance ~ 0
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.075
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    noise = nt.nodes.new("ShaderNodeTexNoise")                       # vary star brightness
    noise.inputs["Scale"].default_value = 40.0
    nt.links.new(coord.outputs["Generated"], noise.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs["Fac"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], mul.inputs[1])
    nt.links.new(noise.outputs["Fac"], mul.inputs[2])
    nt.links.new(mul.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 8.0
    preset = config.style()["lighting"][lighting]
    k = max(radius / 0.8, 0.12)
    _lights_at(lighting, centre, {"key": centre + Vector(preset["key"]["offset"]) * k,
                                  "rim": centre + Vector(preset["rim"]["offset"]) * k})
