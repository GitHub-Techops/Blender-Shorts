"""Full-quality test frames of lib/effects.py on a fresh street (not shown as a video).
Run: blender.exe -b --python tests/effects_kit.py
Writes renders/effects_kit/{sparks,legs,glass}.png: everything a new topic would call, on a Mixamo and a Renderpeople rig.
"""
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import common, effects as fx, outdoor, people  # noqa: E402

out = os.path.join(ROOT, "renders", "effects_kit")
os.makedirs(out, exist_ok=True)
TOTAL = 60
common.reset_scene()
outdoor.build("street", seed=7)
mike = people.load("mike", location=(0, 0, 0))
nathan = people.load("nathan", location=(1.1, 0.5, 0), rot_z=-0.3)
cam = common.add_camera((0.5, -3.6, 0.9), (0.45, 0, 0.8), lens=30) or bpy.context.scene.camera
sc = common.setup_render("CYCLES", 720, 1280, samples=24)
common.use_gpu()

fx.new_camera_path()                                             # what lib/world.py does before a topic's effects(w)
fx.lens_moves(sc, TOTAL, [(5, 20, 40, 50, 1.1)])
src = Vector((-0.55, -0.9, 0.05))
fx.ground_rings("Rings", (src.x, src.y, 0), TOTAL, [(1, 0.0), (8, 1.0), (TOTAL, 1.0)])
fx.ballistic("Spark", src, 1, 40, fx.spark_material(), per_frame=11, speed_=1.8, size=1.5, seed=4)
fx.ground_arcs("Arc", src, 1, 40, fx.arc_material("ArcM", (0.16, 0.45, 1.0), 26.0), 9)
top = lambda m: max((m.matrix_world @ Vector(c)).z for c in m.bound_box)                      # noqa: E731
legs = max((m for m in mike.meshes if top(m) < 0.68 * mike.height), key=lambda m: m.dimensions.length)      # trousers
fx.glass_cloth(legs, 12, 58)
fx.leg_current(mike.rig, TOTAL, 12, 58)
for m in nathan.meshes:
    fx.glass_figure(m)
    fx.no_inner_parts(m)
fx.curl_hand(nathan.rig, "r", [(1, 30)])
sc.render.use_motion_blur = False
for name, f in (("sparks", 10), ("legs", 34), ("glass", 52)):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(out, f"{name}.png")
    bpy.ops.render.render(write_still=True)
print("EFFECTS KIT OK", flush=True)
