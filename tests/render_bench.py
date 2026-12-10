"""Speed benchmark: build one shot, render its middle frame with several engine settings, time each.
Run: blender.exe -b --python tests/render_bench.py -- <topic> <shot> [variant ...]
Writes renders/bench/<topic>_<shot>_<variant>.png and prints one 'BENCH' line per variant.
Full-resolution frames: what the variants look like is judged on these, side by side.
"""
import json
import os
import sys
import time

import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lib import director  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
topic, n = args[0], int(args[1])
variants = args[2:] or ["cycles48", "cycles_adapt", "eevee"]
vdir = os.path.join(ROOT, "videos", topic)
script = json.load(open(os.path.join(vdir, "script.json"), encoding="utf-8"))
tl = json.load(open(os.path.join(vdir, "timeline.json"), encoding="utf-8"))
frames = next(s["frames"] for s in tl["shots"] if s["shot"] == n)
shot = director.flat_shots(script)[n - 1]
out = os.path.join(ROOT, "renders", "bench")
os.makedirs(out, exist_ok=True)


def build():
    if director.is_director_shot(shot):
        director.build_shot(shot, frames, script=script)
    else:
        import importlib
        importlib.import_module(f"shots.{topic}").build(n, frames)


def cycles(scene, samples=48, threshold=None, blur=True):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    if threshold:
        c.adaptive_threshold = threshold
        c.adaptive_min_samples = 8
    scene.render.use_motion_blur = blur


def eevee(scene, samples=32):
    scene.render.engine = "BLENDER_EEVEE"
    e = scene.eevee
    e.taa_render_samples = samples
    e.use_raytracing = True
    e.use_shadows = True
    for m in bpy.data.materials:                     # glass / x-ray shells need blended or dithered transparency
        if m.use_nodes and any(nd.type in ("BSDF_TRANSPARENT",) for nd in m.node_tree.nodes):
            m.surface_render_method = "BLENDED"
    scene.render.use_motion_blur = True


VARIANTS = {
    "cycles48": lambda s: cycles(s, 48),                         # current standard profile
    "cycles_adapt": lambda s: cycles(s, 48, threshold=0.03),     # stop early where the pixel is already clean
    "cycles24": lambda s: cycles(s, 24),
    "cycles16": lambda s: cycles(s, 16),
    "asis": lambda s: None,                                      # the profile as built (auto speed included)
    "cycles_noblur": lambda s: cycles(s, 48, blur=False),
    "eevee": lambda s: eevee(s, 32),
    "eevee64": lambda s: eevee(s, 64),
}

build()
scene = bpy.context.scene
scene.render.use_persistent_data = True
mid = (frames + 1) // 2
scene.frame_set(mid)
for v in variants:
    VARIANTS[v](scene)
    scene.render.filepath = os.path.join(out, f"{topic}_{n:02}_{v}.png")
    for i in range(2):                               # 1st = warm-up (kernels, BVH); 2nd = steady per-frame cost
        t0 = time.time()
        bpy.ops.render.render(write_still=(i == 1))
        dt = time.time() - t0
    print(f"BENCH {topic} shot {n} {v}: {dt:.2f} s/frame (steady)", flush=True)
