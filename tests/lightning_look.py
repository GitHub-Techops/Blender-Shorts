"""Look test for the 'lightning' set (full-quality stills, never shown as a video).
Run: blender.exe -b --python tests/lightning_look.py -- [park figure]   -> renders/lightning_look/*.png
"""
import math
import os
import sys
import time

import bpy
from mathutils import Vector as V

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import common  # noqa: E402
from shots import lightning_set as L  # noqa: E402

which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["park", "figure"]
out = os.path.join(ROOT, "renders", "lightning_look")
os.makedirs(out, exist_ok=True)


def shot(name, f, loc, aim, lens=40):
    sc = bpy.context.scene
    sc.frame_set(f)
    for o in [o for o in bpy.data.objects if o.name.startswith("LookCam")]:
        bpy.data.objects.remove(o)
    common.add_camera(loc, aim, lens=lens, name="LookCam")
    sc.render.filepath = os.path.join(out, f"{name}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"LOOK {name} {time.time() - t:.1f}s", flush=True)


common.reset_scene()
common.setup_render("CYCLES", 1280, 720, samples=24)
if "park" in which:
    L.park([(1, 0.0), (10, 0.0), (20, 1.0)])
    leo, maya = L.Person("nathan", (0, 0, 0), 1.82, tee="@WhyInsideFilms"), L.Person("sophia", (1.5, 0, 0), 1.68)
    bowl = L.salad_bowl()
    L.blanket()
    L.rain(60, spans=[(15, 60)])
    # 1: picnic in the sun; 20: Leo at the trunk with the bowl, bolt; 40: CPR
    leo.sit(1, L.BLANKET + V((-0.45, 0, 0.08)), math.radians(20))
    maya.sit(1, L.BLANKET + V((0.5, 0.1, 0.08)), math.radians(-25))
    bowl.location = L.BLANKET + V((0, -0.35, 0.09))
    bowl.keyframe_insert("location", frame=1)
    bowl.keyframe_insert("location", frame=10)
    yaw = math.radians(25)
    leo.stand(20, L.LEO, yaw)
    L.hold_bowl(leo, bowl, 20)
    maya.stand(20, L.MAYA, math.radians(-100))
    B = L.bolt("Side", L.trunk_point(L.LEO + V((-0.5, 0, 1.9)), 1.7, 2.2, left_of=L.LEO.x - 0.3), L.LEO + V((-0.2, -0.04, 1.47)), seed=3, radius=0.007, branches=6, energy=60)
    T = L.bolt("Main", L.TREE + V((1.0, 0, 22)), L.TREE + V((0.1, -0.1, 9.5)), seed=5, radius=0.05, branches=9, energy=4000)
    L.fire(B, [(18, 30)])
    tp = L.trunk_path()
    print("LOOK path", len(tp), tp[0], tp[-1])
    D = L.bolt("Down", tp[-1], tp[0], seed=8, radius=0.012, branches=6, energy=200, path=tp[::-1])
    L.fire(D, [(18, 30)])
    L.fire(T, [(18, 30)])
    L.field(L.TREE, 11.0, [(1, 0), (25, 0), (30, 1.0), (60, 1.0)], 25, 60)
    at = V((0.6, -0.6, 0))
    leo.lie(40, at, math.radians(90))
    ch = leo.bone_w("spine_03", 40)
    maya.kneel(40, ch + V((0.0, 0.40, -ch.z)), math.radians(0), lean=58)
    for s_, dx in (("l", 0.02), ("r", -0.02)):
        maya.reach(40, s_, ch + V((dx, 0.02, 0.2)), pole=(0.4 if s_ == "l" else -0.4, 0, 1))
    shot("a_picnic", 1, (1.2, -6.2, 1.5), (0.9, 0, 0.9))
    shot("b_wide_sun", 1, (3.0, -13, 2.2), (-0.5, 2, 3.4), 30)
    shot("c_strike", 20, (0.1, -3.6, 1.5), (-1.7, 1.0, 1.25), 45)
    shot("d_wide_storm", 20, (3.5, -13, 1.8), (-1.0, 2, 4.6), 26)
    shot("e_cpr", 40, (1.0, -4.0, 1.2), (0.4, -0.3, 0.5), 45)
    shot("i_hands", 20, L.LEO + V((1.1, -1.5, 1.75)), L.LEO + V((0.1, -0.2, 1.2)), 45)
    shot("f_bowl", 1, L.BLANKET + V((0.1, -1.3, 0.8)), L.BLANKET + V((0, -0.35, 0.17)), 60)
if "figure" in which:
    c = L.stage(0)
    g = L.Figure("nathan", c, 1.82)
    g.stand(1, c, 0.0)
    g.organs(1)
    g.nerves(1)
    shot("g_figure", 1, c + V((0.6, -4.6, 1.3)), c + V((0, 0, 0.95)), 45)
    shot("h_chest", 1, c + V((0.25, -1.3, 1.45)), c + V((0, 0, 1.35)), 50)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "look.blend"))
