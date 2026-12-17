"""Full-quality test render of every outdoor set in lib/outdoor.py (never shown as a video).
Run: blender.exe -b --python tests/outdoor_kit.py -- [park backyard street city forest beach]
Writes renders/outdoor_kit/<set>.png (720x1280, a person for scale at the hero anchor) and the saved .blend.
"""
import os
import sys
import time

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import common, outdoor, people  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
kinds = args or list(outdoor.SETS)
out = os.path.join(ROOT, "renders", "outdoor_kit")
os.makedirs(out, exist_ok=True)

for kind in kinds:
    t0 = time.time()
    common.reset_scene()
    s = outdoor.build(kind, seed=7)
    people.load("nathan", location=(0, 0, 0), rot_z=0.0)
    people.load("sophia", location=(1.0, 0.6, 0), rot_z=-0.3)
    common.add_camera((0.6, -6.5, 1.55), (0.4, 0, 1.1), lens=32)
    sc = common.setup_render("CYCLES", 720, 1280, samples=24)
    sc.render.filepath = os.path.join(out, f"{kind}.png")
    tb = time.time()
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"{kind}.blend"))
    print(f"KIT {kind} build {tb - t0:.0f}s render {time.time() - tb:.1f}s", flush=True)
