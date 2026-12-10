"""Channel banner for Village Entity (2560x1440), built only from our own procedural parts (no credit needed).

Usage: blender.exe -b --python scripts/stills/banner.py -- <out.png> [--draft]
Look: the channel's neon-sunset style (purple sky, striped sun, pink neon grid) to match the profile picture,
with the explainers' wrinkled / smooth fingertips and water drops at the sides.
YouTube safe area (shown on every device): the centre 1546x423 px. Camera maths: lens 50, sensor 36,
distance 20 -> 14.4 units across 2560 px (177.8 px/unit); safe area = 8.7 x 2.38 units around (0, z=CZ).
Text stays inside it; the fingertips sit outside it (desktop / TV only).
"""
import math
import os
import random
import sys

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import common, skin, xray  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
OUT, DRAFT = args[0], "--draft" in args
CZ = 2.0                                   # z of the image centre (= centre of the safe area)
FONT = os.path.join(ROOT, "assets", "fonts", "Montserrat-Black.ttf")
FONT_B = os.path.join(ROOT, "assets", "fonts", "Montserrat-ExtraBold.ttf")


def emit_mat(name, color, strength=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def ramp_mat(name, stops, z0, z1, strength=1.0, stripes=None):
    """Emission coloured by the object's local Z (stops: [(pos 0..1, rgb)]). stripes=(z_below, freq, duty)
    cuts transparent horizontal bars below z_below (the retro sun)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = z0, z1
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], (*stops[0][1], 1)
    els[1].position, els[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        e = els.new(pos)
        e.color = (*col, 1)
    nt.links.new(mr.outputs["Result"], cr.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(cr.outputs["Color"], em.inputs["Color"])
    if not stripes:
        nt.links.new(em.outputs[0], out.inputs[0])
        return m
    below, freq, duty = stripes
    # bar = (z < below) * (fract((below - z) * freq * (1 + (below - z))) < duty): bars thicken towards the bottom
    d = nt.nodes.new("ShaderNodeMath"); d.operation = "SUBTRACT"; d.inputs[0].default_value = below
    nt.links.new(sep.outputs["Z"], d.inputs[1])
    g = nt.nodes.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = freq
    nt.links.new(d.outputs[0], g.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"
    nt.links.new(g.outputs[0], fr.inputs[0])
    lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"
    nt.links.new(fr.outputs[0], lt.inputs[0])
    thick = nt.nodes.new("ShaderNodeMath"); thick.operation = "MULTIPLY_ADD"     # duty grows with depth
    thick.inputs[1].default_value, thick.inputs[2].default_value = duty, duty * 0.4
    nt.links.new(d.outputs[0], thick.inputs[0])
    nt.links.new(thick.outputs[0], lt.inputs[1])
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.0
    nt.links.new(d.outputs[0], gt.inputs[0])
    cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "MULTIPLY"
    nt.links.new(lt.outputs[0], cut.inputs[0])
    nt.links.new(gt.outputs[0], cut.inputs[1])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cut.outputs[0], mix.inputs["Fac"])
    nt.links.new(em.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m


def text_mesh(body, font, size, z, extrude, face_mat, side_mat, spacing=1.0):
    bpy.ops.object.text_add(location=(0, 0, z), rotation=(math.radians(90), 0, 0))
    t = bpy.context.active_object
    t.data.body = body
    t.data.font = bpy.data.fonts.load(font, check_existing=True)
    t.data.size = size
    t.data.align_x, t.data.align_y = "CENTER", "CENTER"
    t.data.space_character = spacing
    t.data.extrude = extrude
    t.data.bevel_depth = extrude * 0.25
    t.data.bevel_resolution = 3
    bpy.ops.object.convert(target="MESH")
    t.data.materials.append(face_mat)
    t.data.materials.append(side_mat)
    for p in t.data.polygons:                       # front faces (towards the camera on -Y) keep the face colour
        p.material_index = 0 if p.normal.y < -0.9 else 1
    return t


# ------------------------------------------------------------------ scene
common.reset_scene()
scene = common.setup_render("CYCLES", width=2560, height=1440, samples=24 if DRAFT else 160)
scene.render.resolution_percentage = 30 if DRAFT else 100
scene.view_settings.view_transform = "Standard"
scene.render.film_transparent = False
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.0, 0.05, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4

cam, tgt = common.add_camera((0, -20, CZ), (0, 0, CZ), lens=50)
HORIZON = 0.55                                     # world z of the horizon line behind the text

# Sky: tall emission plane far behind, indigo top -> magenta -> orange at the horizon.
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 80, 10), rotation=(math.radians(90), 0, 0))
sky = bpy.context.active_object
sky.scale = (140, 60, 1)
sky.data.materials.append(ramp_mat("Sky", [(0.0, (1.0, 0.42, 0.12)), (0.18, (0.95, 0.12, 0.45)),
                                           (0.45, (0.35, 0.03, 0.42)), (1.0, (0.03, 0.01, 0.12))],
                                   -0.02, 0.5, strength=1.0))
# (sky's local z runs -0.5..0.5 over its height; the ramp spans the lower part so the horizon glows)

# Retro sun: striped disc sitting on the horizon, centred behind the title.
bpy.ops.mesh.primitive_circle_add(vertices=128, radius=1, fill_type="NGON", location=(0, 70, 0),
                                  rotation=(math.radians(90), 0, 0))
sun = bpy.context.active_object
sun.scale = (11, 11, 11)
sun.location.z = HORIZON * 4.5 + 6.5
sun.data.materials.append(ramp_mat("Sun", [(0.0, (1.0, 0.15, 0.55)), (0.55, (1.0, 0.45, 0.25)),
                                           (1.0, (1.0, 0.88, 0.25))], -1.0, 1.0, strength=2.2,
                                   stripes=(0.05, 9.0, 0.18)))

# Neon grid floor (pink lines on near-black), receding to the horizon.
bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=60, size=1, location=(0, 34, -1.6))
grid = bpy.context.active_object
grid.scale = (160, 72, 1)
wf = grid.modifiers.new("Lines", "WIREFRAME")
wf.thickness = 0.06
wf.use_replace = True
grid.data.materials.append(emit_mat("Grid", (1.0, 0.12, 0.65), 6.0))
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 34, -1.62))
floor = bpy.context.active_object
floor.scale = (160, 72, 1)
floor.data.materials.append(emit_mat("Floor", (0.03, 0.0, 0.06), 1.0))

# Title + tagline (inside the safe area: 8.7 x 2.38 units around z=CZ).
gold = skin._principled("TitleFace", (1.0, 0.78, 0.18), rough=0.3, emit=1.6)
gold.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1.0, 0.7, 0.15, 1)
pink = emit_mat("TitleSide", (1.0, 0.1, 0.55), 5.0)
title = text_mesh("VILLAGE ENTITY", FONT, 1.05, CZ + 0.32, 0.16, gold, pink, spacing=1.05)
white = skin._principled("TagFace", (1, 1, 1), rough=0.4, emit=2.0)
white.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 1, 1, 1)
cyan = emit_mat("TagSide", (0.1, 0.85, 1.0), 4.0)
tag = text_mesh("ANIMATED EXPLAINERS  •  GTA 6 MOMENTS", FONT_B, 0.34, CZ - 0.62, 0.04, white, cyan,
                spacing=1.12)

# Explainer props outside the safe area (desktop/TV): wrinkled fingertip left, smooth one right, water drops.
for side, wr in ((-1, 0.1), (1, 0.0)):
    f, disp = skin.fingertip(f"Tip{side}", nail=True, length=2.6)
    disp.strength = wr
    f.scale = (0.42, 0.42, 0.42)
    f.location = (side * 5.8, -0.5, CZ - 0.55)
    f.rotation_euler = (math.radians(-12), math.radians(side * -28), math.radians(side * 18))
random.seed(7)
dm = skin.drop_mat("Drops")
for i in range(16):
    side = -1 if i % 2 else 1
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=random.uniform(0.05, 0.13))
    d = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    d.location = (side * random.uniform(4.7, 7.0), random.uniform(-1.5, 0.5), CZ + random.uniform(-1.0, 1.1))
    xray.assign(d, dm)

# Lights: warm key from the front-left, pink and cyan rims.
common.add_area_light((-4, -9, 6), (0, 0, CZ), power=900, size=6, color=(1.0, 0.92, 0.85), name="Key")
common.add_area_light((8, 3, 4), (5, 0, CZ), power=600, size=3, color=(1.0, 0.25, 0.7), name="RimR")
common.add_area_light((-8, 3, 4), (-5, 0, CZ), power=600, size=3, color=(0.2, 0.8, 1.0), name="RimL")

scene.render.filepath = OUT
scene.render.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)
print("BANNER", OUT)
