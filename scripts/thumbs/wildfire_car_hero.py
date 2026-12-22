"""Hero for wildfire_car: the yellow car in front of a wall of fire."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from scene_hero import hero  # noqa: E402

hero("wildfire_car", frame=46, zoom=1.1, fill=25)
