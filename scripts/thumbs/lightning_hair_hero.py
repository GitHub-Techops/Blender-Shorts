"""Hero for lightning_hair: her hair standing straight up, the hat in the air, a bolt behind her."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from scene_hero import hero  # noqa: E402


def bolt(s, cam):
    from lib import story
    from mathutils import Vector
    m = cam.matrix_world
    p = lambda x, y, d: m @ Vector((x * d, y * d, -d))        # noqa: E731
    story.sky_bolt("ThumbBolt", p(0.2, 0.75, 30), p(0.17, 0.0, 34), s.frame_current, width=0.09, seed=12, light=0, branches=9, strength=40)


hero("lightning_hair", frame=34, shift=(0, 0.1), fill=22, before=bolt)
