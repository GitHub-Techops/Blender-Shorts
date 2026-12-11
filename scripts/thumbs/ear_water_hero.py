# Thumbnail hero frame for ear_water (2026-12-11): open videos/ear_water/blend/world.blend, own camera, a big water
# drop at the ear, own lights. Run: blender.exe -b videos/ear_water/blend/world.blend --python
# scripts/thumbs/ear_water_hero.py [-- --quick]
import math
import sys

import bpy
from mathutils import Vector

p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"
p.get_devices()
for d in p.devices:
    d.use = d.type == "OPTIX"
s = bpy.context.scene
s.cycles.device = "GPU"
QUICK = "--quick" in sys.argv
# 1080x1920 renders came out posterized here (2026-12-11); like the video, render 720x1280 and upscale in design
s.render.resolution_x, s.render.resolution_y = (540, 960) if QUICK else (720, 1280)
s.render.resolution_percentage = 100
s.cycles.samples = 24 if QUICK else 160
s.cycles.adaptive_threshold = 0.01 if QUICK else 0.004
s.cycles.use_denoising = True
s.cycles.denoiser = "OPENIMAGEDENOISE"
s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
s.render.use_motion_blur = False
F = 640                                   # shot 9: head tilted, wet ear down, arms relaxed
s.frame_set(F)
s.view_settings.exposure = -1.5
canal = s.objects["EarCanal"]
pts = [canal.matrix_world @ v.co for v in canal.data.vertices]
opening = max(pts, key=lambda v: v.y)     # outermost canal point (the left ear faces +Y)
boy = s.objects["Child"] if "Child" in s.objects else None
eyes = None
if boy is not None:
    pb = boy.pose.bones
    eyes = ((boy.matrix_world @ pb["eye.L"].head) + (boy.matrix_world @ pb["eye.R"].head)) / 2
face_mid = opening.lerp(eyes, 0.45) if eyes is not None else opening
# camera: from the boy's left-front, a little low, ear and face both in the upper half
cd = bpy.data.cameras.new("ThumbCam")
cd.lens = 50
cd.clip_start = 0.005
cam = bpy.data.objects.new("ThumbCam", cd)
s.collection.objects.link(cam)
s.camera = cam
cam.location = face_mid + Vector((0.62, 0.38, -0.04))
aim = face_mid + Vector((0, 0, 0.02))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.use_dof = True
cd.dof.focus_distance = (opening - cam.location).length
cd.dof.aperture_fstop = 5.6


def water():
    m = bpy.data.materials.new("ThumbWater")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1)
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Roughness"].default_value = 0.0
    b.inputs["Emission Color"].default_value = (0.7, 0.9, 1.0, 1)
    b.inputs["Emission Strength"].default_value = 0.35
    return m


mw = water()
# a fat drop hanging from the ear opening and two smaller ones falling
for i, (off, r, sz) in enumerate(((Vector((0.004, 0.014, -0.014)), 0.011, 1.35),
                                  (Vector((0.002, 0.02, -0.075)), 0.0055, 1.6),
                                  (Vector((0.0, 0.024, -0.14)), 0.004, 1.7))):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=tuple(opening + off), segments=48, ring_count=24)
    o = bpy.context.active_object
    o.name = f"ThumbDrop.{i}"
    o.scale = (1, 1, sz)
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mw)


def light(name, loc, energy, color, size, target):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    lo = bpy.data.objects.new(name, ld)
    s.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()


light("ThumbKey", face_mid + Vector((0.5, 0.25, 0.35)), 5, (1, 0.95, 0.9), 0.6, face_mid)
light("ThumbRim", opening + Vector((-0.35, 0.35, 0.25)), 16, (0.75, 0.9, 1), 0.4, opening)
light("ThumbDropLight", opening + Vector((0.15, 0.25, -0.05)), 4, (0.85, 0.95, 1), 0.25, opening)
s.render.filepath = bpy.path.abspath(f"//../../../renders/thumbs/ear_water/hero_{'quick' if QUICK else 'full'}.png")
bpy.ops.render.render(write_still=True)
print("WROTE", s.render.filepath, flush=True)
