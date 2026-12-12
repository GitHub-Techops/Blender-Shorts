# Thumbnail hero for bee_attack: the dad up to his chest in the pool, the swarm waiting right over his head.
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

tl = json.load(open(bpy.path.abspath("//../timeline.json"), encoding="utf-8"))
F = next(int(w["start"] * 24) + 1 for w in tl["words"] if w["word"].strip(".,").lower() == "rent") + 3
s.frame_set(F)
man = s.objects["Man"]
head = man.matrix_world @ man.pose.bones["head"].head
for o in s.objects:                                      # lift the swarm so the face stays clear
    if o.name.startswith("Bee."):
        o.animation_data_clear()
        o.location.z += 0.52
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 55
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
cam.location = head + Vector((-0.25, -4.3, 0.85))
aim = head + Vector((0, 0, 0.3))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
pts = {}
for nm, pt in (("swarm", head + Vector((0, -0.3, 0.92))), ("dad", head)):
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


light("ThumbKey", head + Vector((1.2, -2.0, 1.4)), 160, (1, 0.93, 0.85), 1.2, head)
s.render.filepath = bpy.path.abspath(f"//../../../renders/thumbs/bee_attack/hero_{'quick' if QUICK else 'full'}.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/bee_attack/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
