# Thumbnail hero for mosquito_magnet: the mosquito with its napkin on Mike's forearm, his face above it (shot 2).
import json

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
s.frame_set(tl["shots"][1]["frame_end"] - 2)          # napkin on, he stares at it
bug = s.objects["Hero"].matrix_world.translation.copy()
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 40
cd.dof.use_dof = True
cd.dof.focus_distance = 0.85
cd.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
aim = bug + Vector((-0.06, 0, 0.17))
cam.location = aim + Vector((0.35, -1.0, 0.05)).normalized() * 0.85
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
u = world_to_camera_view(s, cam, bug)
pts = {"bug": [u.x, 1 - u.y]}
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/mosquito_magnet/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/mosquito_magnet/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
