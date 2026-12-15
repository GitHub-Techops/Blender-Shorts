# Thumbnail hero for soda_tab: the cut-open can, the tab as a seesaw with its two riders.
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
F = tl["shots"][4]["frame_start"] + 60                # the seesaw tipped, the flap pushed in
s.frame_set(F)
# the scene's own 3D labels (JOB 2: PUSH ...) sat under the thumbnail's big text: not in the thumbnail
# (their visibility is keyframed, so they are removed rather than hidden)
for o in [o for o in s.objects if o.name.split(".")[0] in ("Pressure", "Job1", "Job2", "Stays")]:
    bpy.data.objects.remove(o, do_unlink=True)
tab = s.objects["TabBig"]
c = tab.matrix_world.translation.copy()
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 50
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
aim = c + Vector((0.0, 0, -0.25))
cam.location = aim + Vector((0.1, -1.0, 0.45)).normalized() * 2.9
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
u = world_to_camera_view(s, cam, c)
pts = {"tab": [u.x, 1 - u.y]}
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/soda_tab/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/soda_tab/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
