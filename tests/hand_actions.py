"""Full-quality stills of the ear video's hand actions on the boy alone (fast pose iteration, never shown).

Usage: blender.exe -b --python tests/hand_actions.py -- [action ...]
Writes renders/tests/hand_actions/<action>_<view>.png. Actions: rest, point, pinch, cup, swab.
Each action is solved with lib/limb.place_hand (elbow pole per action, limited wrist) exactly as
scripts/shots/ear_water.py does, so a pose that looks right here looks right in the video.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import common, limb  # noqa: E402
from shots import ear_water as ew  # noqa: E402

OUT = os.path.join(ROOT, "renders", "tests", "hand_actions")
os.makedirs(OUT, exist_ok=True)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
actions = args or ["rest", "point", "pinch", "cup", "swab"]

common.reset_scene()
common.setup_render(width=540, height=960, samples=24)
common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=1.0)
body, boy, head, ear = ew.build_boy()
for o in (head["skull"], head["brain"]):
    o.hide_render = True
hf = head["frame"]
arm = limb.Arm(boy, "L")
armR = limb.Arm(boy, "R")
arm.rest(1)
armR.rest(1)
limb.hand_shape(boy, "L", "relaxed", 1)
limb.hand_shape(boy, "R", "relaxed", 1)
sc = bpy.context.scene


def ear_world(local):
    bpy.context.view_layer.update()
    return hf.matrix_world @ local


def tilt(deg):
    for bone, k in (("spine03", 0.08), ("spine02", 0.12), ("neck01", 0.35), ("head", 0.45)):
        limb.bend(boy, bone, (1, 0, 0), [(1, 0), (2, deg * k)])


frame = {a: i for i, a in enumerate(actions, start=10)}
out_dir = Vector((0, 1, 0))                          # his left ear faces +Y
fwd = Vector((1, 0, 0))
up = Vector((0, 0, 1))
POSES = {}
for a in actions:
    f = frame[a]
    sc.frame_set(f)
    sh = limb._vw(boy, "upperarm01.L")
    ear_pole = sh + out_dir * 0.35 + fwd * 0.35 + up * -0.5        # elbow out-forward and low (relaxed)
    if a == "rest":
        p = arm.rest_point(f)
        arm._key_target(f, p)
        arm._key_pole(f)
        limb.hand_shape(boy, "L", "relaxed", f)
        continue
    if a == "point":
        limb.hand_shape(boy, "L", "point", f)
        pt = ear_world(ear["open"] + Vector((0.03, 0.0, -0.01)))
        tgt, wr = limb.place_hand(arm, f, pt, hand_point="index_tip", pole=ear_pole, normal=out_dir)
    elif a == "pinch":
        limb.hand_shape(boy, "L", "pinch", f)
        pt = ear_world(ear["lobe"] + Vector((0.006, 0, 0)))
        tgt, wr = limb.place_hand(arm, f, pt, hand_point="pinch", pole=ear_pole, normal=out_dir)
    elif a == "cup":
        limb.hand_shape(boy, "L", "cup", f)
        pt = ear_world(ear["open"] + Vector((0.016, 0, -0.004)))
        tgt, wr = limb.place_hand(arm, f, pt, hand_point="palm", pole=ear_pole, normal=out_dir)
    elif a == "swab":
        limb.hand_shape(boy, "L", "pinch", f)
        pt = ear_world(ear["open"] + Vector((0.045, -0.035, -0.035)))
        tgt, wr = limb.place_hand(arm, f, pt, hand_point="pinch", pole=ear_pole + up * -0.1, normal=out_dir + up)
    arm._key_target(f, tgt)
    arm.pole.location = ear_pole
    arm.pole.keyframe_insert("location", frame=f)
    arm.wrist_keys([(f, wr)])
    print(f"[actions] {a}: wrist {tuple(round(v) for v in wr)}", flush=True)

cam, aim = common.add_camera((0, 0, 1), (0, 0, 1), lens=50)
common.add_area_light((1.5, 1.5, 2.5), (-1.3, -0.3, 1.0), power=500, size=2.0)
VIEWS = {"side": Vector((0.6, 1, 0.12)), "front": Vector((1, 0.4, 0.1))}
for a in actions:
    sc.frame_set(frame[a])
    e = ear_world(ear["open"])
    for vn, d in VIEWS.items():
        aim.location = e + Vector((0, 0, -0.08))
        cam.location = aim.location + d.normalized() * 0.95
        sc.render.filepath = os.path.join(OUT, f"{a}_{vn}.png")
        bpy.ops.render.render(write_still=True)
print("[actions] done", flush=True)
