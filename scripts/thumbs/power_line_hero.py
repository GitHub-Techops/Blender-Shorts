# Thumbnail hero for power_line: the sparking wire end close in front, Mike frozen mid-stride behind it.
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
sh = tl["shots"][7]
word = next(w for w in tl["words"] if w["word"].startswith("themselves") and sh["start"] <= w["start"] < sh["end"])
s.frame_set(round(word["start"] * tl["fps"]) + 1 + 8)      # the wire is back on, Mike frozen mid-stride
tip = s.objects["WireTip"].matrix_world.translation.copy()
root = s.objects["MikeRoot"]
rig = next(o for o in root.children_recursive if o.type == "ARMATURE")
hb = next(b for b in rig.pose.bones if re.search(r"(^|_)Head(_\d+)?$", b.name))
face = rig.matrix_world @ hb.head + Vector((0, 0, 0.08))
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 24
cd.dof.use_dof = True
cd.dof.aperture_fstop = 8.0
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
away = tip - face                                          # from Mike over the wire: he faces the camera
away.z = 0
away.normalize()
cam.location = tip + away * 1.5 + Vector((0, 0, 0.42))
aim = cam.location - away + Vector((0, 0, 0.155))      # 9 degrees up: wire low, face under the text
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.focus_distance = (face - cam.location).length * 0.7
bpy.context.view_layer.update()
pts = {}
for k, v in (("wire", tip), ("face", face)):
    u = world_to_camera_view(s, cam, v)
    pts[k] = [u.x, 1 - u.y]
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/power_line/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/power_line/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
