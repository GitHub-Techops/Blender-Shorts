"""Full-quality test stills of lib/limb.py: the relaxed rest pose and every hand shape (never shown as a video).

Usage: blender.exe -b --python tests/hand_shapes.py -- [shape ...]
Writes renders/tests/hands/<shape>.png (close-up of the boy's left hand raised in front of his chest) and
rest.png (full body, relaxed hang). Use it after changing SHAPES or the finger axes in lib/limb.py.
"""
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import character, common, limb  # noqa: E402

OUT = os.path.join(ROOT, "renders", "tests", "hands")
os.makedirs(OUT, exist_ok=True)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
shapes = args or list(limb.SHAPES)

common.reset_scene()
common.setup_render(width=720, height=1280, samples=32)
common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.0)
body, rig = character.build_character("child")
character.arms_down(rig)
bpy.context.view_layer.update()
armL = limb.Arm(rig, "L")
armR = limb.Arm(rig, "R")
armL.rest(1)
armR.rest(1)
limb.hand_shape(rig, "L", "relaxed", 1)
limb.hand_shape(rig, "R", "relaxed", 1)
# frame 2+: the left hand raised in front of the chest, palm towards the camera side
chest = limb._vw(rig, "spine01")
for i, sh in enumerate(shapes, start=2):
    armL._key_target(i, chest + Vector((0.12, -0.25, 0.05)))
    armL._key_pole(i)
    limb.hand_shape(rig, "L", sh, i)
sc = bpy.context.scene
cam, aim = common.add_camera((0.9, -2.6, 0.75), (0, 0, 0.7), lens=35)
common.add_area_light((1.5, -2.0, 2.0), (0, 0, 0.9), power=600, size=2.0)
sc.frame_set(1)
sc.render.filepath = os.path.join(OUT, "rest.png")
bpy.ops.render.render(write_still=True)
for i, sh in enumerate(shapes, start=2):
    sc.frame_set(i)
    palm = limb._vw(rig, "finger3-1.L")
    a = limb._vw(rig, "finger2-1.L") - limb._vw(rig, "wrist.L")
    b = limb._vw(rig, "finger5-1.L") - limb._vw(rig, "wrist.L")
    side_view = ((limb._vw(rig, "finger1-2.L") - palm).normalized() * 0.7 - a.cross(b).normalized() * 0.3).normalized()
    cam.location = palm + side_view * 0.26
    aim.location = palm
    sc.render.filepath = os.path.join(OUT, f"{sh}.png")
    bpy.ops.render.render(write_still=True)
print("[hands] done:", ", ".join(shapes))
