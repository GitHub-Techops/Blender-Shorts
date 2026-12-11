# Thumbnail hero frame for sneeze (2026-12-11): open videos/sneeze/blend/world.blend, own camera + spray + lights.
# Run: blender.exe -b videos/sneeze/blend/world.blend --python scripts/thumbs/sneeze_hero.py [-- --quick]
import bpy, math, random, sys
from mathutils import Vector, Matrix
p = bpy.context.preferences.addons["cycles"].preferences
p.compute_device_type = "OPTIX"; p.get_devices()
for d in p.devices: d.use = d.type == "OPTIX"
s = bpy.context.scene
s.cycles.device = "GPU"
QUICK = "--quick" in sys.argv
s.render.resolution_x, s.render.resolution_y = (540, 960) if QUICK else (1080, 1920)
s.render.resolution_percentage = 100
s.cycles.samples = 24 if QUICK else 160; s.cycles.adaptive_threshold = 0.01 if QUICK else 0.004
s.cycles.use_denoising = True; s.render.use_motion_blur = False
F = 15
s.frame_set(F)
for o in s.objects:
    if any(o.name.startswith(k) for k in ("BigDrop", "CloudDrop", "ElbowDrop", "HeroDrop", "LandRing", "Virus")):
        o.animation_data_clear(); o.hide_render = True
nose = s.objects["NoseGlow"].matrix_world.translation.copy()
mouth = nose + Vector((0.005, 0, -0.035))
# camera: 3/4 front, a little below eye line (more dramatic), face in the upper-middle of the 9:16 frame
cd = bpy.data.cameras.new("ThumbCam"); cd.lens = 55; cd.clip_start = 0.005
cam = bpy.data.objects.new("ThumbCam", cd); s.collection.objects.link(cam); s.camera = cam
cam.location = nose + Vector((0.95, -0.62, -0.10))
aim = nose + Vector((0.11, -0.03, -0.10))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.use_dof = True; cd.dof.focus_distance = (nose - cam.location).length; cd.dof.aperture_fstop = 7.0
# materials
def water():
    m = bpy.data.materials.new("ThumbWater"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1)
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.33
    b.inputs["Roughness"].default_value = 0.0
    b.inputs["Emission Color"].default_value = (0.75, 0.9, 1.0, 1); b.inputs["Emission Strength"].default_value = 0.25
    return m
def germ():
    m = bpy.data.materials.new("ThumbGerm"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1.0, 0.12, 0.25, 1); e.inputs[1].default_value = 3.5
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); return m
mw, mg = water(), germ()
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=24, ring_count=12); base = bpy.context.active_object
bpy.ops.object.shade_smooth(); mesh = base.data; mesh.materials.append(mw); bpy.data.objects.remove(base)
bpy.ops.mesh.primitive_ico_sphere_add(radius=1, subdivisions=2); gb = bpy.context.active_object
gmesh = gb.data; gmesh.materials.append(mg); bpy.data.objects.remove(gb)
col = bpy.data.collections.new("ThumbSpray"); s.collection.children.link(col)
rnd = random.Random(7)
fwd = (cam.location - mouth).normalized().lerp(Vector((1, 0, -0.15)).normalized(), 0.55).normalized()
up = Vector((0, 0, 1)); side = fwd.cross(up).normalized(); up2 = side.cross(fwd).normalized()
N = 900
for i in range(N):
    t = rnd.random() ** 1.6                       # dense near the mouth, thinning out
    dist = 0.012 + t * 0.55
    spread = 0.10 + 0.55 * t                      # cone widens
    a = rnd.uniform(0, 2 * math.pi); r = spread * math.sqrt(rnd.random()) * dist
    pos = mouth + fwd * dist + side * (math.cos(a) * r) + up2 * (math.sin(a) * r * 0.8)
    size = (0.0007 + rnd.random() ** 4 * 0.0045) * (0.6 + 0.9 * t)
    o = bpy.data.objects.new(f"TD.{i}", mesh); col.objects.link(o)
    o.location = pos
    stretch = 1.0 + 1.4 * (1 - t) * rnd.random()  # faster near the mouth: slight streak
    d = (pos - mouth).normalized()
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.scale = (size, size, size * stretch)
    if size > 0.0024 and t < 0.45 and rnd.random() < 0.7:
        g = bpy.data.objects.new(f"TG.{i}", gmesh); col.objects.link(g)
        g.location = pos; gs = size * 0.42; g.scale = (gs, gs, gs)
# soft key on the face + cool rim from behind
def light(name, loc, energy, color, size):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color; ld.size = size
    lo = bpy.data.objects.new(name, ld); s.collection.objects.link(lo); lo.location = loc
    lo.rotation_euler = (nose - lo.location).to_track_quat("-Z", "Y").to_euler()
light("ThumbKey", nose + Vector((0.6, -0.6, 0.35)), 6, (1, 0.96, 0.92), 0.6)
light("ThumbRim", nose + Vector((-0.4, 0.5, 0.3)), 14, (0.75, 0.88, 1), 0.4)
light("ThumbSpray", mouth + fwd * 0.25 + up2 * 0.3, 5, (0.85, 0.95, 1), 0.3)
s.render.filepath = bpy.path.abspath(f"//../../../renders/thumbs/sneeze/hero_{'quick' if QUICK else 'full'}.png")
bpy.ops.render.render(write_still=True)
print("WROTE", s.render.filepath, flush=True)
