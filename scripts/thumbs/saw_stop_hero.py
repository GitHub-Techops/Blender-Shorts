# Thumbnail hero frame for saw_stop (2026-12-11): the dad's fingertip a hair from the spinning blade, his tee
# print (@WhyInsideFilms) in view, the kid behind the saw covering his eyes. Opens videos/saw_stop/blend/world.blend;
# own camera + lights; 720x1280, no motion blur (the design script upscales). Writes the fingertip's pixel position.
# Run: blender.exe -b videos/saw_stop/blend/world.blend --python scripts/thumbs/saw_stop_hero.py [-- --quick]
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

F = 50                                                   # finger closing in, kid's hands over his eyes (shot 1)
s.frame_set(F)
man, kid = s.objects["Man"], s.objects["Child"]
tip = man.matrix_world @ man.pose.bones["finger2-3.R"].tail
head = man.matrix_world @ man.pose.bones["head"].head
khead = kid.matrix_world @ kid.pose.bones["head"].head
aim = tip.lerp(head, 0.42) + Vector((0.08, 0, 0))
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 40
cd.clip_start = 0.01
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
cam.location = aim + Vector((0.62, -1.0, 0.12)).normalized() * 1.45
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
for nm, pt in (("tip", tip), ("dad head", head), ("kid head", khead)):
    q = world_to_camera_view(s, cam, pt)
    print("UV", nm, round(q.x, 3), round(1 - q.y, 3), flush=True)
if "--frame-only" in sys.argv:
    raise SystemExit(0)
cd.dof.use_dof = True
cd.dof.focus_distance = (tip - cam.location).length
cd.dof.aperture_fstop = 5.6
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


light("ThumbKey", aim + Vector((0.6, -0.7, 0.6)), 60, (1, 0.95, 0.9), 0.8, aim)
light("ThumbRim", aim + Vector((-0.4, 0.8, 0.5)), 50, (0.75, 0.88, 1), 0.6, aim)
s.render.filepath = bpy.path.abspath(f"//../../../renders/thumbs/saw_stop/hero_{'quick' if QUICK else 'full'}.png")
bpy.ops.render.render(write_still=True)
uv = world_to_camera_view(s, cam, tip)
info = {"frame": F, "tip_px": [uv.x, 1 - uv.y]}
open(bpy.path.abspath("//../../../renders/thumbs/saw_stop/hero.json"), "w").write(json.dumps(info))
print("WROTE", s.render.filepath, info, flush=True)
