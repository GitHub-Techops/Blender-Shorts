"""Hero for nuclear_flash: the couple of shot 1 with the building taken away and the mushroom cloud standing right behind them."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from scene_hero import hero  # noqa: E402


def still(idb):
    if idb.animation_data:
        idb.animation_data_clear()


def before(s, cam):
    objs = s.objects
    for o in objs:                                                              # the block and its bushes; nothing else is that deep
        p = o.matrix_world.translation
        if 3.5 < p.y < 30 and abs(p.x) < 14 and o.type == "MESH" and not o.name.startswith(("Fire", "Stem", "Foot")) and max(o.dimensions) < 26 and p.z + o.dimensions.z > 0.25:
            o.hide_render = True
    still(s.world.node_tree)
    next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0.75
    sun = objs["FlashSun"]
    still(sun.data)
    sun.data.energy = 3.0
    d = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    d.z = 0
    base = cam.matrix_world.translation + d.normalized() * 95
    base.z = 0
    for n, z, sc, heat in (("Fireball", 20.5, (13.5, 13.5, 7.6), 0.5), ("Stem", 9, (4.0, 4.0, 11), 0.42), ("Foot", 1, (16, 16, 3), 0.25)):
        o = objs[n]
        still(o)
        o.hide_render, o.location, o.scale = False, base + Vector((0, 0, z)), sc
        nt = o.active_material.node_tree
        still(nt)
        next(x for x in nt.nodes if x.type == "VALUE").outputs[0].default_value = heat
    for o in objs:
        if o.name.startswith("ShockDome"):
            o.hide_render = True


hero("nuclear_flash", frame=30, zoom=1.2, shift=(0.0, 0.2), fill=60, before=before)
