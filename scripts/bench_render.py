"""Benchmark render settings on one shot (headless). Writes frames to a scratch folder and prints timings.

Usage: blender.exe -b --python scripts/bench_render.py -- <topic> <shot> <first> <count> <out_dir> <variant...>
Variants: base | lean | lean75 | lean66
"""
import importlib
import json
import os
import sys
import time

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
args = sys.argv[sys.argv.index("--") + 1:]
topic, shot, first, count, out_root = args[0], int(args[1]), int(args[2]), int(args[3]), args[4]
variants = args[5:]
mod = importlib.import_module(f"shots.{topic}")
tl = json.load(open(os.path.join(ROOT, "videos", topic, "timeline.json")))
frames = next(s["frames"] for s in tl["shots"] if s["shot"] == shot)

for v in variants:
    mod.build(shot, frames)
    sc = bpy.context.scene
    c = sc.cycles
    if v != "base":
        c.samples = 32
        c.adaptive_threshold = 0.02
        c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 2, 3, 6
        c.volume_bounces, c.transparent_max_bounces = 0, 8
        c.caustics_reflective = False
        c.blur_glossy = 1.0
        sc.render.image_settings.compression = 0
    if v == "lean75":
        sc.render.resolution_percentage = 75
    if v == "lean66":
        sc.render.resolution_percentage = 67
    sc.render.use_persistent_data = True
    sc.frame_start, sc.frame_end = first, first + count - 1
    out = os.path.join(out_root, f"shot{shot:02}_{v}")
    os.makedirs(out, exist_ok=True)
    sc.render.filepath = os.path.join(out, "f_####")
    t = time.time()
    bpy.ops.render.render(animation=True)
    dt = time.time() - t
    print(f"[bench] shot {shot} {v}: {dt / count:.2f} s/frame", flush=True)
