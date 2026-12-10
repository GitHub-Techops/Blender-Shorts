"""Still 2: the woman sitting on the sofa in the bright living room (set review)."""
import importlib
import math
import os
import time

import bpy
from mathutils import Vector

from lib import common, character
for m in (common, character):
    importlib.reload(m)

FLOOR_Z = -0.21          # the room model's floor height after import


def import_room():
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=common.asset("models", "white_living_room", "scene.gltf"))
    return [o for o in bpy.data.objects if o not in before]


def seat_height(x, y):
    """Shoot a ray straight down onto the sofa to find the top of the seat cushion."""
    deps = bpy.context.evaluated_depsgraph_get()
    hit, loc, *_ = bpy.context.scene.ray_cast(deps, Vector((x, y, 0.6)), Vector((0, 0, -1)))
    return loc.z if hit else FLOOR_Z + 0.45


def lowest_point(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    z = 1e9
    for o in objs:
        ev = o.evaluated_get(deps)
        mesh = ev.to_mesh()
        z = min(z, min((ev.matrix_world @ v.co).z for v in mesh.vertices))
        ev.to_mesh_clear()
    return z


def main(out_name="02_room_cycles.png", samples=128):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    import_room()

    # The woman sits on the sofa section along the art wall, facing into the room (+X).
    body, rig = character.build_character("woman")
    character.apply_pose(rig, "callharvey3d_sittingnatural")
    rig.rotation_euler = (0, 0, math.radians(90))       # face +X, into the room, toward the camera
    rig.location = (0, 0, 0)
    bpy.context.view_layer.update()
    # Seat her by the hip joints: midpoint of both upper-leg heads goes just above the seat cushion.
    hips = sum(((rig.matrix_world @ rig.pose.bones[f"upperleg01.{s}"].head) for s in "LR"), Vector()) / 2
    seat_x, seat_y = -1.66, 0.2                         # near the front edge so the shins clear the sofa base
    seat_z = 0.15                                       # measured cushion top near the edge (probe step 065)
    rig.location = Vector((seat_x, seat_y, seat_z + 0.12)) - hips   # +3 cm: shoes rest on the rug
    bpy.context.view_layer.update()
    feet = min((rig.matrix_world @ rig.pose.bones[f"foot.{s}"].tail).z for s in "LR")
    print("feet z", round(feet, 3), "floor", FLOOR_Z)

    # Daylight: the HDRI sky plus a big soft "window" light from the window wall (-Y side).
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.0)
    common.add_area_light((0.0, -2.3, 1.4), (-1.6, 0.3, 0.6), power=1500, size=3.5,
                          color=(1.0, 0.97, 0.93), name="WindowLight")
    common.add_area_light((1.2, 1.8, 2.3), (-1.8, 0.2, 0.7), power=400, size=2.5, name="RoomFill")

    common.add_camera(location=(0.35, 1.05, 1.05), target=(-1.62, 0.2, 0.6), lens=35)
    common.setup_render("CYCLES", samples=samples)

    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces[0].region_3d.view_perspective = "CAMERA"
            area.spaces[0].shading.type = "MATERIAL"

    t = time.time()
    common.render_still(os.path.join(common.ROOT, "renders", "stills", out_name))
    print("seconds:", round(time.time() - t, 1))
    return body, rig
