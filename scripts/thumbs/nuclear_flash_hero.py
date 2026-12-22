"""Hero for nuclear_flash: the mushroom cloud over the street, a man filming it."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from scene_hero import hero  # noqa: E402

hero("nuclear_flash", frame=30, fill=20)
