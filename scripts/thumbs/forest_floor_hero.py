"""Hero for forest_floor: the sleeping man losing his glowing heat to the forest floor."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from scene_hero import hero  # noqa: E402

hero("forest_floor", frame=30, zoom=1.0, fill=14)
