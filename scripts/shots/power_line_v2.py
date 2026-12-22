"""power_line, better effects (2026-12-22): applied on top of the finished videos/power_line/blend/world.blend, which is
opened and never saved over. Rings = light on the asphalt instead of pink paint, sparks = ballistic hot streaks that
bounce and cool, arcs = branching lightning, shot 6 = glassy see-through trousers with the current inside the legs.

blender.exe -b videos/power_line/blend/world.blend --python scripts/shots/power_line_v2.py -- <out dir> <frames>
  (The effects themselves live in scripts/lib/effects.py since 2026-12-22.)
  <frames>: global frame numbers and ranges, e.g. 8,30,381-463   (add --samples N / --size WxH / --save FILE)
"""
import json
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import speed  # noqa: E402
from lib.effects import (arc_material, ballistic, curl_hand, face_fill, fcurves, finale_tilt, glass_cloth,  # noqa: E402
                         glass_figure, ground_arcs, leg_current, lens_moves, no_inner_parts, off, point_light, ring_material,
                         spark_material)

TL = json.load(open(os.path.join(ROOT, "videos", "power_line", "timeline.json"), encoding="utf-8"))
SH = {s["shot"]: (s["frame_start"] + 1, s["frame_start"] + s["frames"]) for s in TL["shots"]}
W_END = Vector((0.0, 0.8, 0.0))
TIP = W_END + Vector((0.03, -0.05, 0.04))
FPS = 24.0


def upgrade(sc):
    total = TL["total_frames"]
    D = bpy.data.objects
    ring_material(D["VoltageField"].active_material, total)
    # wire end: hook (until just after "danger")
    glow_end = D["WireTipGlow"]
    f_end = 45
    for fc in fcurves(glow_end):
        if fc.data_path == "hide_render":
            f_end = int(next(k.co.x for k in fc.keyframe_points if k.co.y > 0.5 and k.co.x > 1))
    print("[v2] hook sparks end at", f_end, flush=True)
    for o in list(D):
        if o.name.startswith("Arc") and o.type == "CURVE" or o.name in ("SparksA", "CurrentPath", "CurrentBase"):
            off(o)
            for md in o.modifiers:
                md.show_render = False
    tips = {}
    for f in range(1, f_end + 1):
        sc.frame_set(f)
        tips[f] = glow_end.matrix_world.translation.copy()
    tip = lambda f: tips[max(1, min(f_end, f))]                                       # noqa: E731
    glow_end.data.transform(Matrix.Scale(0.55, 4))          # a hot point, not a light bulb
    ballistic("HookSpark", tip, 1, f_end, spark_material(), per_frame=11.0, speed_=1.8, size=1.5, seed=4)
    ground_arcs("HookArc", tip, 1, f_end, arc_material("HookArcM", (0.16, 0.45, 1.0), 26.0), 9)
    rnd = random.Random(5)
    point_light("SparkWarm", TIP + Vector((0.0, -0.03, 0.05)), (1.0, 0.5, 0.18), 0.02,
                [(f, rnd.uniform(0.6, 4.5)) for f in range(1, f_end, 2)] + [(f_end, 0.0)])
    lt = D["ArcLight"].data                                 # it burned a white patch into the road
    for fc in fcurves(lt):
        if fc.data_path == "energy":
            for k in fc.keyframe_points:
                k.co.y *= 0.4
                k.handle_left.y *= 0.4
                k.handle_right.y *= 0.4
    lt.color = (0.35, 0.6, 1.0)
    D["ArcLight"].visible_glossy = False
    f0, f1 = SH[6]
    glass_cloth(D["Object_13.001"], f0, f1)
    leg_current(D["Object_4.001"], total, f0, f1)


CAR = Vector((-8.0, 3.2, 0.0))
FINALE_ZOOM = 1.06


def car_floor(p):
    return 1.44 if abs(p.x - CAR.x - 0.4) < 1.0 and abs(p.y - CAR.y) < 0.62 else 0.004


def spark_window(o):
    ps = o.modifiers["sparks"].particle_system.settings
    return int(ps.frame_start), int(ps.frame_end)


def key_hidden(objs, f):
    for o in objs:
        for v, g in ((False, f - 1), (True, f)):
            o.hide_render = o.hide_viewport = v
            o.keyframe_insert("hide_render", frame=g)
            o.keyframe_insert("hide_viewport", frame=g)


def upgrade_rest(sc):
    """Everything outside shots 1 and 6."""
    total, D = TL["total_frames"], bpy.data.objects
    word = lambda w, sh: next(round(x["start"] * FPS) + 1 for x in TL["words"]                    # noqa: E731
                              if x["word"].strip(".,!?:;").lower() == w and TL["shots"][sh - 1]["start"] - 1e-3 <= x["start"] < TL["shots"][sh - 1]["end"])
    hot = bpy.data.materials["HotSpark"]
    # the wire wakes up again (shot 8)
    b0, b1 = spark_window(D["SparksB"])
    tips = {}
    for f in range(b0, b1 + 1):
        sc.frame_set(f)
        tips[f] = D["WireTipGlow"].matrix_world.translation.copy()
    tip = lambda f: tips[max(b0, min(b1, f))]                                                     # noqa: E731
    off(D["SparksB"])
    ballistic("BackSpark", tip, b0, b1, hot, per_frame=12.0, speed_=1.8, size=1.5, seed=14)
    ground_arcs("BackArc", tip, b0, b1, bpy.data.materials["HookArcM"], 19)
    for nm, n_, sp, sz, fl in (("SparksDuck", 30.0, 1.9, 2.4, 0.004), ("SparksRoof", 16.0, 2.6, 3.2, car_floor),
                               ("SparksBeyond", 5.0, 2.2, 2.6, 0.004)):
        o = D[nm]
        a, b = spark_window(o)
        at = o.matrix_world.translation.copy()
        off(o)
        ballistic(nm + "V2", at + Vector((0, 0, 0.02)), a, b, hot, per_frame=n_, speed_=sp, size=sz, seed=len(nm), ground=fl)
    a, b = spark_window(D["SparksRoof"])
    rnd = random.Random(8)
    point_light("RoofFlash", D["RoofSpark"].matrix_world.translation + Vector((0, -0.25, 0.2)), (1.0, 0.6, 0.3), 0.04,
                [(a - 1, 0.0)] + [(f, rnd.uniform(5, 45)) for f in range(a, b, 2)] + [(b, 0.0)])
    # ghost, signs one at a time, SHORTCUT below the current
    glass_figure(D["Object_6.002"])
    f_never = word("never", 12)
    key_hidden([D["LabFeet"], D["LabFeet.plate"]], f_never - 2)
    D["LabShortcutTurn"].location.z -= 0.34
    # hands
    s = {k: v[0] for k, v in SH.items()}
    mike, cla = "Object_4.001", "Object_4.002"
    curl_hand(mike, "r", [(1, 48), (s[5] - 6, 48), (s[5] + 2, 16), (s[13] - 14, 16), (s[13] - 9, 40), (s[14] - 2, 40), (s[14] + 6, 16)])
    curl_hand(mike, "l", [(1, 18)])
    curl_hand(cla, "r", [(1, 16), (s[10] - 8, 16), (s[10] - 5, 48), (s[11] - 5, 48), (s[11] - 4, 62)])
    curl_hand(cla, "l", [(1, 16), (word("ground", 2) - 2, 16), (word("ground", 2) + 4, 4), (s[3], 4), (s[3] + 8, 16), (s[11] - 5, 16), (s[11] - 4, 40)])
    # soft daylight on Claudia's face over the glowing ground (shot 7)
    sc.frame_set(s[7] + 50)
    head = next(b for b in D[cla].pose.bones if b.name.startswith("head_0"))
    hp = D[cla].matrix_world @ head.head
    cp = sc.camera.matrix_world.translation
    face_fill(hp, cp, ((s[7], 0.0), (s[7] + 24, 16.0), (s[8] - 4, 16.0), (s[8] + 4, 0.0)))
    no_inner_parts(D["Object_6.002"])
    # (outdoor.lawn() on the verge was tried: dark patchy clumps with a visible end; the photo-textured verge is better)
    # camera: push in on the holds of shots 6 and 8, tighter finale
    f_from = word("from", 14)
    finale_tilt(sc, f_from, total)
    lens_moves(sc, total, [(SH[6][0] + 14, SH[6][0] + 40, SH[6][0] + 46, SH[6][0] + 60, 1.16),
                           (SH[8][0] + 14, SH[8][0] + 40, SH[8][0] + 52, word("dead", 8), 1.2),
                           (f_from + 4, f_from + 22, total + 5, total + 6, FINALE_ZOOM)])


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    opt = {}
    final = "--final" in a                      # frames go to <out>/shotNN/f_####.png
    if final:
        a.remove("--final")
    for k in ("--samples", "--size", "--save"):
        if k in a:
            i = a.index(k)
            opt[k] = a[i + 1]
            del a[i:i + 2]
    out, want = os.path.abspath(a[0]), []
    for part in a[1].split(","):
        lo, _, hi = part.partition("-")
        want += range(int(lo), int(hi or lo) + 1)
    sc = bpy.context.scene
    from lib import common
    common.use_gpu()
    if "--as-is" in a:                        # the opened blend already holds the upgrade
        a.remove("--as-is")
    else:
        upgrade(sc)
        upgrade_rest(sc)
    if "--save" in opt:
        os.makedirs(os.path.dirname(os.path.abspath(opt["--save"])), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt["--save"]), copy=True, compress=True, relative_remap=False)
    if "--samples" in opt:
        sc.cycles.samples = int(opt["--samples"])
    if "--size" in opt:
        sc.render.resolution_x, sc.render.resolution_y = (int(v) for v in opt["--size"].split("x"))
    sc.render.use_persistent_data = True
    os.makedirs(out, exist_ok=True)
    segs = speed.segments(sc, TL["total_frames"])
    for f in want:
        sc.render.use_motion_blur = next(b for x, y, b in segs if x <= f <= y)
        sc.frame_set(f)
        path = os.path.join(out, f"g_{f:04}.png")
        if final:
            n = next(k for k, (x, y) in SH.items() if x <= f <= y)
            path = os.path.join(out, f"shot{n:02}", f"f_{f - SH[n][0] + 1:04}.png")
            if os.path.exists(path):
                continue
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
    print("[v2] rendered", len(want), "frames to", out, flush=True)


if __name__ == "__main__":
    main()
