# Thumbnail hero for gas_pump: the nozzle in the filler close in front, Nathan flinching at the click behind it.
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
word = next(w for w in tl["words"] if w["word"].startswith("That's"))
s.frame_set(round(word["start"] * tl["fps"]) + 1 + 4)       # mid-flinch, the handle kicking
noz = s.objects["Nozzle"].matrix_world @ Vector((0.11, 0, -0.01))
import re
head = next(o for o in s.objects if o.type == "ARMATURE" and any("nathan" in b.name for b in o.pose.bones))
hb = next(b for b in head.pose.bones if re.search(r"_head(_\d+)?$", b.name))
face = head.matrix_world @ hb.head
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 32
cd.dof.use_dof = True
cd.dof.aperture_fstop = 5.6
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
aim = noz.lerp(face, 0.5)
cam.location = aim + Vector((-0.75, -0.65, 0.05)).normalized() * 1.25
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.focus_distance = (noz - cam.location).length
bpy.context.view_layer.update()
pts = {}
for k, v in (("nozzle", noz), ("face", face)):
    u = world_to_camera_view(s, cam, v)
    pts[k] = [u.x, 1 - u.y]
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/gas_pump/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/gas_pump/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
