# Thumbnail hero frame for yawn (2026-12-11): the dad mid-yawn, the boy turned to stare at him (shot 12).
# Opens videos/yawn/blend/world.blend; own camera + lights; 720x1280 (1080x1920 Cycles renders posterize on this
# machine; the design script upscales). Also writes the mouth's pixel position for the design's yellow ring.
# Run: blender.exe -b videos/yawn/blend/world.blend --python scripts/thumbs/yawn_hero.py [-- --quick]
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
words = [w for w in tl["words"] if w["word"].strip(".,!?:;").lower() == "weird"]
F = round(words[0]["start"] * 24) + 1 + 20                           # the dad's yawn peak in shot 12
s.frame_set(F)
e_m = s.objects["DadEyes"].matrix_world.translation.copy()
e_b = s.objects["BoyEyes"].matrix_world.translation.copy()
mouth = s.objects["DadMouth"].matrix_world.translation.copy()
import os
CAM_DIR = Vector(json.loads(os.environ.get("YAWN_CAM_DIR", "[0.8, 1, 0.1]"))).normalized()
CAM_DIST = float(os.environ.get("YAWN_CAM_DIST", "1.45"))
mid = e_m.lerp(e_b, 0.35)
aim = mid + Vector((0, 0, float(os.environ.get("YAWN_AIM_DZ", "0.0"))))
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 50
cd.clip_start = 0.01
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
cam.location = aim + CAM_DIR * CAM_DIST
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
for nm, pt in (("dad eyes", e_m), ("dad mouth", mouth), ("boy eyes", e_b)):
    q = world_to_camera_view(s, cam, pt)
    print("UV", nm, round(q.x, 3), round(1 - q.y, 3), flush=True)
if "--frame-only" in sys.argv:
    raise SystemExit(0)
cd.dof.use_dof = True
cd.dof.focus_distance = (e_m - cam.location).length
cd.dof.aperture_fstop = 4.0
for o in s.objects:                                                  # world-check helpers never belong here
    if o.type == "CAMERA" and o is not cam:
        o.hide_render = True


def light(name, loc, energy, color, size, target):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    lo = bpy.data.objects.new(name, ld)
    s.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()


light("ThumbKey", mid + Vector((0.7, 0.3, 0.45)), 14, (1, 0.94, 0.88), 0.7, mid)
light("ThumbRim", mid + Vector((-0.5, 0.5, 0.4)), 18, (0.75, 0.88, 1), 0.5, mid)
s.render.filepath = bpy.path.abspath(f"//../../../renders/thumbs/yawn/hero_{'quick' if QUICK else 'full'}.png")
bpy.ops.render.render(write_still=True)
uv = world_to_camera_view(s, cam, mouth)
info = {"frame": F, "mouth_px": [uv.x, 1 - uv.y]}
open(bpy.path.abspath("//../../../renders/thumbs/yawn/hero.json"), "w").write(json.dumps(info))
print("WROTE", s.render.filepath, info, flush=True)
