"""Thumbnail hero from any finished single-set world: takes the film camera at one frame, moves it a little, adds a fill light and
renders without motion blur (high-CTR rules in CLAUDE.md step 4). Nothing is saved into the .blend.

    from scene_hero import hero          # scripts/thumbs/<topic>_hero.py
    hero("<topic>", frame=44, zoom=1.0, shift=(0, 0), fill=20, before=function(scene, camera))
zoom > 1 = closer; shift = picture shift in frame widths/heights (camera shift, no perspective change).
Command line after `--`: k=v overrides (frame, zoom, sx, sy, fill, samples, out) for scouting.
"""
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def hero(topic, frame, zoom=1.0, shift=(0.0, 0.0), fill=20.0, face=None, before=None, samples=160):
    P = dict(frame=frame, zoom=zoom, sx=shift[0], sy=shift[1], fill=fill, samples=samples, out="hero_full")
    for a in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []:
        k, v = a.split("=")
        P[k] = v if k == "out" else float(v)
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "OPTIX"
    s = bpy.context.scene
    s.cycles.device = "GPU"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 720, 1280, 100
    s.cycles.samples, s.cycles.adaptive_threshold, s.cycles.use_denoising = int(P["samples"]), 0.004, True
    s.render.use_motion_blur = False
    s.frame_set(int(P["frame"]))
    src = s.camera
    cd = src.data.copy()
    cd.animation_data_clear()
    cam = bpy.data.objects.new("ThumbCam", cd)
    s.collection.objects.link(cam)
    cam.matrix_world = src.matrix_world.copy()
    cd.lens = src.data.lens * P["zoom"]
    cd.shift_x, cd.shift_y = P["sx"], P["sy"]
    s.camera = cam
    if P["fill"]:
        ld = bpy.data.lights.new("ThumbFill", "AREA")
        ld.energy, ld.size, ld.color = P["fill"], 1.2, (1, 0.96, 0.9)
        lo = bpy.data.objects.new("ThumbFill", ld)
        s.collection.objects.link(lo)
        lo.matrix_world = cam.matrix_world.copy()
        lo.location += Vector((0, 0, 0.5))
        lo.visible_glossy = False
    if before:
        before(s, cam)
    bpy.context.view_layer.update()
    out = bpy.path.abspath(f"//../../../renders/thumbs/{topic}/") + P["out"]
    s.render.filepath = out + ".png"
    bpy.ops.render.render(write_still=True)
    pts = {}
    if face:
        u = world_to_camera_view(s, cam, Vector(face(s) if callable(face) else face))
        pts["face"] = [u.x, 1 - u.y]
    json.dump(pts, open(out + ".json", "w"))
    print("WROTE", s.render.filepath, pts, flush=True)
