# Thumbnail hero for stitches: the fresh blue stitches close in front, Manuel wincing behind them.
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
word = next(w for w in tl["words"] if w["word"].startswith("shut"))
s.frame_set(round(word["start"] * tl["fps"]) + 1 + 4)      # all four stitches tied, Manuel flinching at the knot
noz = sum((v.co for v in s.objects["Stitch1"].data.splines[0].points), Vector((0, 0, 0, 0))).to_3d() / len(s.objects["Stitch1"].data.splines[0].points)
noz = s.objects["Stitch1"].matrix_world @ noz
import re
head = next(o for o in s.objects if o.type == "ARMATURE" and any("manuel" in b.name for b in o.pose.bones))
hb = next(b for b in head.pose.bones if re.search(r"_head(_\d+)?$", b.name))
face = head.matrix_world @ hb.head
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 45
cd.dof.use_dof = True
cd.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
aim = noz.lerp(face, 0.5) + Vector((0, 0, 0.09))
cam.location = aim + Vector((-0.55, -1.0, 0.1)).normalized() * 1.12
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.focus_distance = (noz - cam.location).length
bpy.context.view_layer.update()
pts = {}
for k, v in (("nozzle", noz), ("face", face)):
    u = world_to_camera_view(s, cam, v)
    pts[k] = [u.x, 1 - u.y]
s.render.filepath = bpy.path.abspath("//../../../renders/thumbs/stitches/hero_full.png")
bpy.ops.render.render(write_still=True)
open(bpy.path.abspath("//../../../renders/thumbs/stitches/hero.json"), "w").write(json.dumps(pts))
print("WROTE", s.render.filepath, pts, flush=True)
