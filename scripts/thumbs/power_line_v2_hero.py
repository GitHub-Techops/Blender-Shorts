"""High-CTR hero for power_line_v2, straight from the finished scene (user, 2026-12-22: use our own scene, no AI model).
The moment the current runs up Mike's see-through legs, low camera, his natural stride (raised arms looked like cheering).
Nothing is saved back into the .blend. About 10 s per picture.

  blender.exe -b videos/power_line_v2/blend/world.blend --python scripts/thumbs/power_line_v2_hero.py -- [k=v ...]
  ang/dist/z: camera around Mike (degrees from the wire side, m, m) · aim: height it looks at · yaw: degrees towards the wire
"""
import json
import math
import re
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector

P = {"samples": 160, "ang": 20, "dist": 1.85, "z": 0.3, "lens": 25, "aim": 1.04, "yaw": 0, "part": 0.55, "fill": 40, "out": "hero_close"}
for a in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []:
    k, v = a.split("=")
    P[k] = v if k == "out" else float(v)
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "OPTIX"
pr.get_devices()
for d in pr.devices:
    d.use = d.type == "OPTIX"
s = bpy.context.scene
s.cycles.device = "GPU"
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 720, 1280, 100
s.cycles.samples = int(P["samples"])
s.cycles.adaptive_threshold = 0.004
s.cycles.use_denoising = True
s.render.use_motion_blur = False
UP = Vector((0, 0, 1))
upd = bpy.context.view_layer.update

tl = json.load(open(bpy.path.abspath("//../timeline.json"), encoding="utf-8"))
sh = tl["shots"][5]                                            # current goes up one leg and down the other
s.frame_set(round((sh["start"] + (sh["end"] - sh["start"]) * P["part"]) * tl["fps"]))
for o in s.objects:                                            # sparks glued to the film camera: not ours
    if o.parent and o.parent.type == "CAMERA":
        o.hide_render = True
tip = s.objects["WireTip"].matrix_world.translation.copy()
root = s.objects["MikeRoot"]
rig = next(o for o in root.children_recursive if o.type == "ARMATURE")


def bone(n):
    return next(b for b in rig.pose.bones if re.search(rf"_{n}(_0\d+)?$", b.name))


def wpos(b, tail=False):
    return rig.matrix_world @ (b.tail if tail else b.head)


hip = wpos(bone("Hips"))
to_wire = (tip - hip)
to_wire.z = 0
to_wire.normalize()
fwd = to_wire
right = fwd.cross(UP)                                          # Mike's own right-hand side

cd = bpy.data.cameras.new("ThumbCam")
cd.sensor_fit, cd.sensor_height, cd.lens, cd.clip_start = "VERTICAL", 36, P["lens"], 0.02
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
a = math.radians(P["ang"])
v = fwd * math.cos(a) - right * -math.sin(a)
base_pt = Vector((hip.x, hip.y, 0))
cam.location = base_pt + v * P["dist"] + UP * P["z"]
look = base_pt + UP * P["aim"] - cam.location
look.rotate(Quaternion(UP, math.radians(P["yaw"])))
cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
face = wpos(bone("Head")) + UP * 0.09
cd.dof.use_dof, cd.dof.aperture_fstop = True, 8.0
cd.dof.focus_distance = (hip - cam.location).length * 0.9
ld = bpy.data.lights.new("ThumbFill", "AREA")                  # the sun is behind him: light the face and the hoodie
ld.energy, ld.size, ld.color = P["fill"], 0.9, (1, 0.95, 0.88)
lo = bpy.data.objects.new("ThumbFill", ld)
s.collection.objects.link(lo)
lo.location = cam.location + UP * 1.3
lo.rotation_euler = (face - lo.location).to_track_quat("-Z", "Y").to_euler()
upd()
pts = {k: [u.x, 1 - u.y] for k, u in ((k, world_to_camera_view(s, cam, v)) for k, v in
       (("wire", tip), ("face", face), ("hair", face + UP * 0.16)))}
base = bpy.path.abspath("//../../../renders/thumbs/power_line_v2/") + P["out"]
s.render.filepath = base + ".png"
bpy.ops.render.render(write_still=True)
json.dump(pts, open(base + ".json", "w"))
print("WROTE", s.render.filepath, pts, flush=True)
