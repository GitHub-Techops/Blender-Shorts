"""Hero for rip_current: the man pulled out to sea, one arm up."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from scene_hero import hero  # noqa: E402

hero("rip_current", frame=20, zoom=1.15, fill=20)
