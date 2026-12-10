"""The living-room set (Sketchfab 'White Modern Living Room' by dylanheyes, CC BY 4.0) and seating a character."""
import math

import bpy
from mathutils import Vector

from . import common

FLOOR_Z = -0.21          # the room model's floor height after import
SEAT = (-1.66, 0.2, 0.15)  # sofa front edge (x, y) and cushion top z, measured in live step 065


def import_room():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("models", "white_living_room", "scene.gltf"))
    return [o for o in bpy.data.objects if o not in before]


def daylight():
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.0)
    common.add_area_light((0.0, -2.3, 1.4), (-1.6, 0.3, 0.6), power=1500, size=3.5,
                          color=(1.0, 0.97, 0.93), name="WindowLight")
    common.add_area_light((1.2, 1.8, 2.3), (-1.8, 0.2, 0.7), power=400, size=2.5, name="RoomFill")


def seat(rig, pose="callharvey3d_sittingnatural"):
    """Pose the character sitting and place her hips on the sofa edge, facing into the room (+X)."""
    from . import character
    character.apply_pose(rig, pose)
    rig.rotation_euler = (0, 0, math.radians(90))
    rig.location = (0, 0, 0)
    bpy.context.view_layer.update()
    hips = sum(((rig.matrix_world @ rig.pose.bones[f"upperleg01.{s}"].head) for s in "LR"), Vector()) / 2
    x, y, z = SEAT
    rig.location = Vector((x, y, z + 0.12)) - hips
    bpy.context.view_layer.update()


def bone_world(rig, bone, tail=False):
    b = rig.pose.bones[bone]
    return rig.matrix_world @ (b.tail if tail else b.head)
