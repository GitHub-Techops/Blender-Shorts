"""Phase 2 test: one short full-quality clip per camera move (+ a motion-preset clip) on the light-blue stage.

blender.exe -b --python tests/camera_moves.py -- [move names...] [--frames 36] [--no-render]
Frames -> renders/tests/camera/<move>/f_####.png (standard render profile), framing/clipping warnings ->
renders/tests/camera/checks.json. tools/test_sheet.py turns the frames into a labelled reel + contact sheet.
"""
import json
import math
import os
import sys

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import anim, camera, common, config, motion, skin, stage  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FRAMES = 36
if "--frames" in args:
    i = args.index("--frames")
    FRAMES = int(args[i + 1])
    del args[i:i + 2]
RENDER = "--no-render" not in args
args = [a for a in args if not a.startswith("--")]
OUT = os.path.join(ROOT, "renders", "tests", "camera")
C = (0.0, 0.0, 1.2)          # subject centre


# ---------------------------------------------------------------- set
def mat(name, color, **kw):
    return skin._principled(name, color, **kw)


def sphere(name, r, loc, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def build_set():
    common.reset_scene()
    common.setup_render("CYCLES", samples=48)
    stage.cyclorama()
    stage.studio_lights(target=C)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.3)
    cell = sphere("Cell", 0.6, C, mat("Membrane", (0.95, 0.55, 0.6), rough=0.3, sss=0.4, coat=0.5))
    nuc = sphere("Nucleus", 0.25, (0.12, -0.42, 1.32), mat("NucleusMat", (0.45, 0.2, 0.7), rough=0.4))
    nuc.parent = cell
    nuc.matrix_parent_inverse = cell.matrix_world.inverted()
    sats = []
    for k, (x, y, z) in enumerate([(-1.3, -0.6, 0.6), (1.2, -0.9, 1.9), (-0.9, 0.8, 2.1), (1.4, 0.5, 0.5)]):
        sats.append(sphere(f"Molecule{k}", 0.12, (x, y, z),
                           mat(f"Mol{k}", config.color("chevron_green" if k % 2 else "text_yellow"), emit=0.6)))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=3.0, location=(-0.2, -2.4, 1.5))
    pillar = bpy.context.active_object
    pillar.name = "Pillar"
    pillar.data.materials.append(mat("PillarMat", (0.92, 0.92, 0.95), rough=0.5))
    bpy.ops.object.shade_smooth()
    return cell, sats, pillar


def tunnel():
    rings = []
    for k in range(7):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.55, minor_radius=0.06, location=(0, -7 + k * 0.9, 1.2),
                                         rotation=(math.radians(90), 0, 0))
        r = bpy.context.active_object
        r.name = f"Ring{k}"
        r.data.materials.append(mat(f"RingMat{k}", (1.0, 0.45, 0.4), rough=0.35, sss=0.3))
        rings.append(r)
    return rings


def hide(*objs):
    for o in objs:
        o.hide_render = o.hide_viewport = True


# ---------------------------------------------------------------- moves (each starts from a framed rig)
def rig_at(cell, size="medium", direction=(0, -1, 0.12)):
    rig = camera.Rig.create(location=(0, -6, 1.2), target=C)
    camera.frame(rig, cell, size, direction)
    return rig


def t_static(cell, sats, pillar, F):
    rig = rig_at(cell)
    camera.hold(rig, 1, F)
    return rig, [cell], ()


def t_push_in(cell, sats, pillar, F):
    rig = rig_at(cell, "wide")
    camera.push_in(rig, 1, F, subject=cell, end_size="close_up")
    return rig, [cell], ()


def t_pull_back(cell, sats, pillar, F):
    rig = rig_at(cell, "close_up")
    camera.pull_back(rig, 1, F, subject=cell, end_size="wide")
    return rig, [cell], ()


def t_zoom(cell, sats, pillar, F):
    rig = rig_at(cell, "wide")
    camera.zoom(rig, 1, F, factor=2.2)
    return rig, [cell], ()


def t_orbit(cell, sats, pillar, F):
    rig = rig_at(cell, "medium")
    camera.orbit(rig, 1, F, degrees=45, elevation=12, ramp="fast_then_slow")   # 70 deg showed the set edge
    return rig, [cell], ()


def t_truck(cell, sats, pillar, F):
    rig = rig_at(cell, "medium")
    rig.cam.location.x -= 1.0
    rig.target.location.x -= 1.0
    rig.key(1, rig.pose())
    camera.truck(rig, 1, F, distance=2.0)
    return rig, [cell], ()


def t_pedestal(cell, sats, pillar, F):
    rig = rig_at(cell, "medium")
    rig.cam.location.z -= 1.0
    rig.target.location.z -= 1.0
    rig.key(1, rig.pose())
    camera.pedestal(rig, 1, F, height=1.0)
    return rig, [cell], ()


def t_tilt(cell, sats, pillar, F):
    rig = rig_at(cell, "medium")
    camera.tilt(rig, 1, 2, -25.0, static="end")       # start aimed low
    camera.tilt(rig, 2, F, 25.0)
    return rig, [cell], ()


def t_pan(cell, sats, pillar, F):
    rig = rig_at(cell, "medium")
    camera.pan(rig, 1, 2, -22.0, static="end")
    camera.pan(rig, 2, F, 22.0)
    return rig, [cell], ()


def t_follow(cell, sats, pillar, F):
    hide(pillar)
    ball = sphere("Ball", 0.18, (0, 0, 0), mat("BallMat", config.color("pain_red"), rough=0.25, coat=0.6))
    path = motion.path_curve("BallPath", [(-2.5, -0.5, 0.3), (0, -1.2, 0.9), (2.5, -0.5, 0.4)])
    motion.follow_path(ball, path, 1, F, easing="in_out")
    rig = camera.Rig.create(location=(-2.0, -4.2, 1.2), target=(-2.5, -0.5, 0.3))
    camera.follow(rig, 1, F, ball)
    return rig, [ball], ()


def t_top_down(cell, sats, pillar, F):
    hide(pillar)
    rig = camera.Rig.create(location=(0, -1, 6), target=(0, 0, 0))
    camera.top_down(rig, 1, F, subject=cell, size="medium", rotate=35, push=0.8)
    return rig, [cell], ()


def t_pov(cell, sats, pillar, F):
    hide(pillar)
    tunnel()
    rig = camera.Rig.create(location=(0, -8.5, 1.2), target=(0, -7, 1.2), lens=24)
    camera.pov(rig, 1, F, [(0, -8.5, 1.3), (0.1, -6.0, 1.15), (-0.05, -3.5, 1.25), (0, -1.7, 1.2)])
    return rig, [cell], ("Ring0", "Ring1", "Ring2", "Ring3", "Ring4", "Ring5", "Ring6")


def t_macro_dive(cell, sats, pillar, F):
    rig = rig_at(cell, "medium", direction=(0.15, -1, 0.1))
    rig.target.location = (0.12, -0.42, 1.32)            # aim at the nucleus
    rig.key(1, rig.pose())
    camera.macro_dive(rig, 1, F, depth=0.8, lens_factor=1.6)
    rig.dof(fstop=2.0)
    return rig, [cell], ()


def t_reveal(cell, sats, pillar, F):
    rig = camera.Rig.create(location=(-0.35, -4.6, 1.5), target=C)
    camera.reveal(rig, 1, F, occluder=pillar, side=1)
    return rig, [cell], ()


def t_push_in_ramp(cell, sats, pillar, F):
    rig = rig_at(cell, "wide")
    camera.push_in(rig, 1, F, subject=cell, end_size="close_up", ramp="fast_then_slow", overshoot=0.04)
    return rig, [cell], ()


TESTS = {k[2:]: v for k, v in globals().items() if k.startswith("t_")}


def motion_scene(F):
    """Grid of 12 objects, one preset each, static camera."""
    common.reset_scene()
    common.setup_render("CYCLES", samples=48)
    stage.cyclorama()
    stage.studio_lights(target=(0, 0, 1.6), scale=1.3)
    common.world_hdri(common.asset("hdri", "noon_grass", "noon_grass_2k.hdr"), strength=0.3)
    names = ["turntable", "spin", "hover", "bounce", "drop", "scale_pop", "pulse", "breathe", "wiggle", "fade",
             "explode", "flow"]
    objs = {}
    for k, n in enumerate(names):
        x, z = (k % 3 - 1) * 1.1, 3.2 - (k // 3) * 0.95
        if n in ("turntable", "spin"):
            bpy.ops.mesh.primitive_cube_add(size=0.4, location=(x, 0, z))
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.22, location=(x, 0, z))
        o = bpy.context.active_object
        o.name = n
        o.data.materials.append(mat(n + "Mat", [config.color("glow_magenta"), config.color("text_yellow"),
                                                config.color("chevron_green"), config.color("xray_tint")][k % 4],
                                    rough=0.35, emit=0.3))
        objs[n] = o
    motion.turntable(objs["turntable"], 1, F, turns=0.5)
    motion.spin(objs["spin"], 1, F, turns=2)
    motion.hover(objs["hover"], 1, F, amplitude=0.08, period=F)
    motion.bounce(objs["bounce"], 1, F, height=0.3)
    motion.drop(objs["drop"], 1, F, height=0.4)
    motion.scale_pop(objs["scale_pop"], 1, F // 2)
    motion.pulse(objs["pulse"], 1, F, bpm=80, amount=0.15)
    motion.breathe(objs["breathe"], 1, F, amount=0.25, period=F)
    motion.wiggle(objs["wiggle"], 1, F, amount=0.03, freq=6)
    motion.fade(objs["fade"], 1, F, 1.0, 0.1)
    e = objs["explode"]
    parts = []
    for j, off in enumerate([(-0.08, 0, 0), (0.08, 0, 0), (0, 0, 0.09), (0, 0, -0.09)]):
        bpy.ops.mesh.primitive_cube_add(size=0.12, location=e.location + __import__("mathutils").Vector(off))
        p = bpy.context.active_object
        p.data.materials.append(e.data.materials[0])
        parts.append(p)
    hide(e)
    motion.explode(parts, 1, F, distance=0.2)
    fl = objs["flow"]
    path = motion.path_curve("FlowPath", [(fl.location.x - 0.45, 0, fl.location.z), (fl.location.x, 0, fl.location.z + 0.2),
                                          (fl.location.x + 0.45, 0, fl.location.z)], bevel=0.01)
    fl.scale = (0.25, 0.25, 0.25)
    motion.flow_along_path(fl, path, 1, F, count=6, laps=0.5)
    rig = camera.Rig.create(location=(0, -7.2, 1.85), target=(0, 0, 1.85))
    camera.hold(rig, 1, F)
    return rig


def render(name, F):
    out = os.path.join(OUT, name)
    os.makedirs(out, exist_ok=True)
    anim.shot_render_settings(F, quality="final")
    sc = bpy.context.scene
    sc.render.filepath = os.path.join(out, "f_####")
    sc.render.use_persistent_data = True
    sc.render.use_overwrite = False
    bpy.ops.render.render(animation=True)


def main():
    checks_path = os.path.join(OUT, "checks.json")
    os.makedirs(OUT, exist_ok=True)
    checks = json.load(open(checks_path)) if os.path.exists(checks_path) else {}
    for name, fn in TESTS.items():
        if args and name not in args:
            continue
        cell, sats, pillar = build_set()
        if name != "reveal":
            hide(pillar)                      # the occluder belongs only in the reveal test
        rig, subjects, ignore = fn(cell, sats, pillar, FRAMES)
        allow = [cell.name] if name in ("macro_dive", "push_in", "push_in_ramp", "pull_back", "zoom") else []
        hidden = (pillar.name,) if pillar.hide_render else ()
        checks[name] = camera.check(rig, subjects, 1, FRAMES, ignore=("Backdrop",) + tuple(ignore) + hidden,
                                    allow_crop=allow)
        json.dump(checks, open(checks_path, "w"), indent=1)
        if RENDER:
            render(name, FRAMES)
    if not args or "motion" in args:
        motion_scene(FRAMES * 2)
        if RENDER:
            render("motion", FRAMES * 2)
    print("[test] done", flush=True)


main()
