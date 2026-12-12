# Thumbnail hero for tornado: the dad swept off the ground, funnel behind, a two-by-four flying at the lens.
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
s = bpy.context.scene
s.cycles.device = "GPU"
QUICK = "--quick" in sys.argv
s.render.resolution_x, s.render.resolution_y = (540, 960) if QUICK else (720, 1280)
s.render.resolution_percentage = 100
s.cycles.samples = 24 if QUICK else 160
s.cycles.adaptive_threshold = 0.01 if QUICK else 0.004
s.cycles.use_denoising = True
s.render.use_motion_blur = False

F = 72                                                   # the dad just off the ground, funnel behind
s.frame_set(F)
man = s.objects["Man"]
chest = man.matrix_world @ man.pose.bones["spine01"].head
head = man.matrix_world @ man.pose.bones["head"].head
funnel = Vector((-4.5, 24.0, 7.0))
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 38
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
away = (chest - funnel).normalized()
cam.location = chest + Vector((away.x + 0.12, away.y, -0.12)).normalized() * 4.4
cam.location.z = max(cam.location.z, 0.5)
aim = chest + Vector((0, 0, 0.3))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
# one two-by-four flying at the camera, lower right
q = cam.matrix_world
board_at = q @ Vector((0.42, -0.42, -2.6))
me = next(m for m in bpy.data.meshes if m.name.startswith("Junk1"))
board = bpy.data.objects.new("ThumbBoard", me)
s.collection.objects.link(board)
board.location = board_at
board.scale = (0.9, 1.4, 1.4)
board.rotation_euler = (0.5, 0.35, 0.6)
bpy.context.view_layer.update()
pts = {}
for nm, pt in (("board", board_at), ("dad", head)):
    u = world_to_camera_view(s, cam, pt)
    pts[nm] = [u.x, 1 - u.y]
    print("UV", nm, round(u.x, 3), round(1 - u.y, 3), flush=True)
if "--frame-only" in sys.argv:
    raise SystemExit(0)
for o in s.objects:
    if o.type == "CAMERA" and o is not cam:
        o.hide_render = True


def light(name, loc, energy, color, size, target):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    lo = bpy.data.objects.new(name, ld)
    s.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()


light("ThumbKey", chest + Vector((1.2, -2.0, 1.4)), 160, (1, 0.93, 0.85), 1.2, chest)
s.render.filepath = bpy.path.abspath(f"//../../../renders/thumbs/tornado/hero_{'quick' if QUICK else 'full'}.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/tornado/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
