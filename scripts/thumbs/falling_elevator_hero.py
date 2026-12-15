# Thumbnail hero for falling_elevator: the cut-away car in the shaft, the man mid-hop inside (shot 4).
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
F = tl["shots"][3]["frame_start"] + 9                 # mid-hop
s.frame_set(F)
# scene labels would sit under the thumbnail's big text (visibility is keyframed: remove, don't hide)
for o in [o for o in s.objects if o.name.split(".")[0] in ("FifteenFloors", "Speed65", "Speed65.plate", "Bubble",
                                                          "Bubble.plate", "HeightBar")]:
    bpy.data.objects.remove(o, do_unlink=True)
car = s.objects["Car"].matrix_world.translation.copy()

cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 35
cd.dof.use_dof = False
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
aim = car + Vector((0.15, 0, 1.35))
cam.location = aim + Vector((0.3, -1.0, -0.12)).normalized() * 5.6
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
head = car + Vector((0.05, 0.6, 1.25))
u = world_to_camera_view(s, cam, head)
pts = {"man": [u.x, 1 - u.y]}
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/falling_elevator/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/falling_elevator/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
