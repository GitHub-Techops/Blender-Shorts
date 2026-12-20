# Thumbnail hero for quicksand: he is waist-deep, arms out, mouth open; camera close and a little above him.
import json
import re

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
s.render.resolution_x, s.render.resolution_y = 720, 1280
s.render.resolution_percentage = 100
s.cycles.samples = 160
s.cycles.adaptive_threshold = 0.004
s.cycles.use_denoising = True
s.render.use_motion_blur = False

tl = json.load(open(bpy.path.abspath("//../timeline.json"), encoding="utf-8"))
s.frame_set(tl["shots"][9]["frame_start"] + 3)               # start of shot 10: upright, arms out, yelping
s.objects["Rope"].hide_render = True
s.objects["Rope"].animation_data_clear()
root = s.objects["ManuelRoot"]
rig = next(o for o in root.children_recursive if o.type == "ARMATURE")
hb = next(b for b in rig.pose.bones if re.search(r"(^|_)head(_\d+)?$", b.name))
face = rig.matrix_world @ hb.head + Vector((0, 0, 0.08))
waist = Vector((face.x, face.y - 0.1, 0.06))
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 30
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
cam.location = face + Vector((0.22, -1.3, 0.42))
aim = face.lerp(waist, 0.3) + Vector((0, 0, 0.05))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
pts = {}
for k, v in (("waist", waist), ("face", face)):
    u = world_to_camera_view(s, cam, v)
    pts[k] = [u.x, 1 - u.y]
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/quicksand/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/quicksand/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
