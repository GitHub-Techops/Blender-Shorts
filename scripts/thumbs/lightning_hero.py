# Thumbnail hero for the long video 'lightning' (16:9): the frozen strike, Leo's face and the arc on his shoulder.
# blender.exe -b longs/lightning/lightning_ch01/blend/world.blend --python scripts/thumbs/lightning_hero.py
import json
import math
import os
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
s.render.resolution_x, s.render.resolution_y = 1280, 720
s.render.resolution_percentage = 100
s.cycles.samples = 256
s.cycles.adaptive_threshold = 0.003
s.cycles.use_denoising = True
s.render.use_motion_blur = False
s.frame_set(20)


def bone(rig, pat):
    return rig.matrix_world @ next(b for b in rig.pose.bones if re.search(pat, b.name)).head


rigs = [o for o in s.objects if o.type == "ARMATURE" and any("nathan" in b.name.lower() for b in o.pose.bones) and not o.hide_render]
rig = min(rigs, key=lambda o: bone(o, r"_head(_\d+)?$|_Head(_\d+)?$").x)
face = bone(rig, r"(?i)_head(_\d+)?$") + Vector((0, 0, 0.08))
sh = bone(rig, r"(?i)_upperarm_r(_\d+)?$")
for o in s.objects:                                        # the potato that hangs in front of the shirt
    if o.name.startswith(("Rain",)):
        o.hide_render = True
cd = bpy.data.cameras.new("ThumbCam")
cd.lens, cd.sensor_width = 50, 36
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
aim = face + Vector((-0.10, 0, -0.16))
cam.location = aim + Vector((0.42, -1.0, -0.06)).normalized() * 1.95
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.use_dof = True
cd.dof.aperture_fstop = 5.6
cd.dof.focus_distance = (face - cam.location).length


def area(name, at, e, size, col):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = e, size, col
    o = bpy.data.objects.new(name, ld)
    s.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (face - Vector(at)).to_track_quat("-Z", "Y").to_euler()


area("TKey", face + Vector((0.7, -1.6, 0.5)), 26, 0.7, (1, 0.95, 0.9))
area("TRim", face + Vector((-1.1, 0.3, 0.5)), 60, 0.4, (0.6, 0.75, 1.0))
# wide, frightened eyes
for side in "lr":
    b = next((b for b in rig.pose.bones if re.search(rf"(?i)_eyelid_{side}(_\d+)?$", b.name)), None)
    if b:
        from mathutils import Quaternion
        m = (rig.matrix_world @ b.matrix).to_quaternion()
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (m.inverted() @ Quaternion((1, 0, 0), math.radians(-12)) @ m) @ b.rotation_quaternion
bpy.context.view_layer.update()
pts = {}
for k, v in (("shoulder", sh + Vector((-0.03, -0.05, 0.02))), ("face", face)):
    u = world_to_camera_view(s, cam, v)
    pts[k] = [u.x, 1 - u.y]
out = os.path.abspath("renders/thumbs/lightning")
os.makedirs(out, exist_ok=True)
s.render.filepath = os.path.join(out, "hero_full.png")
bpy.ops.render.render(write_still=True)
json.dump(pts, open(os.path.join(out, "hero.json"), "w"))
print("WROTE", s.render.filepath, pts, flush=True)
