# Thumbnail hero for stuck_ring: the big hand with the ring, finger swollen and red.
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
s.render.resolution_x, s.render.resolution_y = 720, 1280
s.render.resolution_percentage = 100
s.cycles.samples = 160
s.cycles.adaptive_threshold = 0.004
s.cycles.use_denoising = True
s.render.use_motion_blur = False

tl = json.load(open(bpy.path.abspath("//../timeline.json"), encoding="utf-8"))
F = tl["shots"][2]["frame_start"] + 30                # swollen, before the doormat drops
s.frame_set(F)
ring = s.objects["BigRing"]
c = ring.matrix_world.translation.copy()
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 70
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
aim = c + Vector((0.035, 0, 0.13))
cam.location = aim + Vector((0.12, -1.0, 0.1)).normalized() * 2.25
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
u = world_to_camera_view(s, cam, c)
pts = {"ring": [u.x, 1 - u.y]}
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/stuck_ring/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/stuck_ring/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
