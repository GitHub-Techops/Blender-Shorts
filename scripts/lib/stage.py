"""The signature light-blue cutaway stage: a seamless curved backdrop (cyclorama) plus soft studio lights."""
import math

import bmesh
import bpy

from . import common

LIGHT_BLUE = (0.48, 0.70, 0.93)   # linear-ish base colour; reads as a soft sky blue on screen


def flat_material(name, color, emission=0.12):
    """Matte material that also glows a little, so the backdrop stays bright blue instead of greying in shadow."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = 0.9
    bsdf.inputs["Emission Color"].default_value = (*color, 1)
    bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def cyclorama(width=60.0, depth=30.0, height=30.0, radius=4.0, color=LIGHT_BLUE, name="Backdrop"):
    """Floor that bends up into a back wall with a rounded corner, so there is no visible horizon line."""
    # Side profile as (y, z) points: floor from y=-depth to y=0, a quarter circle of the given radius,
    # then the back wall straight up to the given height. The profile is swept along X.
    steps = 16
    profile = [(-depth, 0.0)]
    for i in range(steps + 1):
        a = math.radians(270 + 90 * i / steps)      # from straight down to straight back
        profile.append((radius * math.cos(a), radius + radius * math.sin(a)))
    profile.append((radius, height))

    bm = bmesh.new()
    left = [bm.verts.new((-width / 2, y, z)) for y, z in profile]
    right = [bm.verts.new((width / 2, y, z)) for y, z in profile]
    for i in range(len(profile) - 1):
        bm.faces.new((left[i], left[i + 1], right[i + 1], right[i]))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(flat_material(name + ".mat", color))
    return obj


def studio_lights(target=(0, 0, 1.2), scale=1.0):
    """Key (front-left, warm-neutral), fill (front-right, cooler, weaker) and rim (behind, edges the hair)."""
    tx, ty, tz = target
    key = common.add_area_light((tx - 2.5 * scale, ty - 3.0 * scale, tz + 1.8 * scale), target,
                                power=450 * scale ** 2, size=2.5 * scale, color=(1.0, 0.97, 0.92), name="Key")
    fill = common.add_area_light((tx + 3.0 * scale, ty - 2.5 * scale, tz + 0.6 * scale), target,
                                 power=150 * scale ** 2, size=3.0 * scale, color=(0.92, 0.96, 1.0), name="Fill")
    rim = common.add_area_light((tx + 1.0 * scale, ty + 2.5 * scale, tz + 2.0 * scale), target,
                                power=350 * scale ** 2, size=1.5 * scale, name="Rim")
    return key, fill, rim
