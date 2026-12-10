"""Central style and render profiles (config/*.json). Pure Python: usable inside Blender and from tools/.

    from lib import config            # inside Blender scripts
    config.color("light_blue")        # -> (0.48, 0.70, 0.93)
    config.render_profile("final")    # aliases resolve: final -> standard
    config.style()["captions"]["y"]

Tools outside Blender: sys.path.insert(0, ROOT / "scripts"); from lib import config.
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CONFIG = os.path.join(ROOT, "config")
_cache = {}


def _load(name):
    if name not in _cache:
        with open(os.path.join(CONFIG, name), encoding="utf-8") as fh:
            _cache[name] = json.load(fh)
    return _cache[name]


def style():
    return _load("style_profile.json")


def color(name):
    """A palette colour as a tuple. Accepts a palette key or a concept name (concept_colors)."""
    s = style()
    key = s["concept_colors"].get(name, name)
    if key not in s["palette"]:
        raise KeyError(f"style_profile: no colour '{name}'. Known: {sorted(s['palette'])}")
    return tuple(s["palette"][key])


def output():
    return style()["output"]


def render_profile(name="standard"):
    rp = _load("render_profiles.json")
    real = rp["aliases"].get(name, name)
    if real not in rp["profiles"]:
        raise KeyError(f"render_profiles: no profile '{name}'. Known: {sorted(rp['profiles'])}")
    return dict(rp["profiles"][real], name=real)
