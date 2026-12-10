"""Still 3: the x-ray hand on the light-blue stage (cutaway look review)."""
import importlib
import math
import os
import time

import bpy
from mathutils import Vector

from lib import common, stage, xray
for m in (common, stage, xray):
    importlib.reload(m)

HAND_LENGTH_M = 0.19     # real adult hand, wrist to fingertip


def _bounds(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def load_xray_hand(skin_thickness=0.042, voxel=0.010):
    """Import the Sketchfab hand, keep only the skeleton, and grow a fitted skin shell around it.

    The model's own skin hand has a different finger pose, so instead the shell is made from the bones:
    inflate them, fuse everything with a voxel remesh, then smooth. Sizes are fractions of the hand length.
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("anatomy", "hand_skeleton_skin", "scene.gltf"))
    meshes = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in [o for o in bpy.data.objects if o not in before and o.type != "MESH"]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    keep = []
    for o in parts:
        cx = sum(v.co.x for v in o.data.vertices) / len(o.data.vertices)
        if cx < -3.0 or len(o.data.vertices) < 10:      # skin-hand pieces sit at x < -3; tiny debris
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in keep:
        o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    bpy.ops.object.join()
    bones = bpy.context.view_layer.objects.active
    bones.name = "Hand.bones"

    # Centre and scale the skeleton to a real hand (fingers point down -Z in the model).
    lo, hi = _bounds(bones)
    length = (hi - lo).z
    bones.location -= (lo + hi) / 2
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # centre first ...
    bones.scale = [HAND_LENGTH_M / length] * 3
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # ... then scale

    # Skin shell built with Geometry Nodes: scatter points over the bones, turn the points into a soft
    # volume (each point a ball of skin_thickness radius), mesh that volume, then smooth it.
    skin = bones.copy()
    skin.data = bones.data.copy()
    skin.name = "Hand.skin"
    bpy.context.scene.collection.objects.link(skin)
    tree = bpy.data.node_groups.new("SkinShell", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = tree.nodes
    gin, gout = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    scatter = n.new("GeometryNodeDistributePointsOnFaces")
    scatter.inputs["Density"].default_value = 4.0e6          # points per square metre
    to_vol = n.new("GeometryNodePointsToVolume")
    to_vol.inputs["Radius"].default_value = HAND_LENGTH_M * skin_thickness
    to_vol.inputs["Voxel Size"].default_value = HAND_LENGTH_M * voxel * 0.3
    to_mesh = n.new("GeometryNodeVolumeToMesh")
    tree.links.new(gin.outputs[0], scatter.inputs["Mesh"])
    tree.links.new(scatter.outputs["Points"], to_vol.inputs["Points"])
    tree.links.new(to_vol.outputs["Volume"], to_mesh.inputs["Volume"])
    tree.links.new(to_mesh.outputs["Mesh"], gout.inputs[0])
    gn = skin.modifiers.new("Shell", "NODES")
    gn.node_group = tree
    smooth = skin.modifiers.new("Smooth", "CORRECTIVE_SMOOTH")
    smooth.iterations = 30
    smooth.use_only_smooth = True
    bpy.context.view_layer.objects.active = skin
    for m in list(skin.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.shade_smooth()
    print("skin faces", len(skin.data.polygons), "bones faces", len(bones.data.polygons))

    pivot = bpy.data.objects.new("Hand", None)
    bpy.context.scene.collection.objects.link(pivot)
    skin.parent = pivot
    bones.parent = pivot
    return pivot, skin, bones


def main(out_name="03_xray_hand_cycles.png", samples=128):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    hand, skin, bones = load_xray_hand()
    xray.assign(skin, xray.xray_skin(edge_glow=3.5))
    xray.assign(bones, xray.bone())
    hand.location = (0, 0, 1.0)
    hand.rotation_euler = (0, math.radians(180), math.radians(10))   # fingers up, slight turn

    stage.cyclorama(color=(0.22, 0.45, 0.85))      # deeper blue for cutaways so white bones pop
    stage.studio_lights(target=(0, 0, 1.0), scale=0.6)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.2)
    common.add_camera(location=(0.0, -0.5, 1.04), target=(0, 0, 1.0), lens=50)
    common.setup_render("CYCLES", samples=samples)
    bpy.context.scene.cycles.transparent_max_bounces = 16

    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces[0].region_3d.view_perspective = "CAMERA"
            area.spaces[0].shading.type = "MATERIAL"

    t = time.time()
    common.render_still(os.path.join(common.ROOT, "renders", "stills", out_name))
    print("seconds:", round(time.time() - t, 1))
