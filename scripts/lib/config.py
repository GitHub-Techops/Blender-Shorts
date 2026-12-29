"""Central style and render profiles (config/*.json). Pure Python: usable inside Blender and from tools/.

    from lib import config            # inside Blender scripts
    config.color("light_blue")        # -> (0.48, 0.70, 0.93)
    config.render_profile("final")    # aliases resolve: final -> standard
    config.style()["captions"]["y"]

Tools outside Blender: sys.path.insert(0, ROOT / "scripts"); from lib import config.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CONFIG = os.path.join(ROOT, "config")
_cache = {}


def is_long():
    """Long-form video (1920x1080, config/format_long.json): BS_FORMAT=long, or a longs/... folder on the command line."""
    fmt = os.environ.get("BS_FORMAT")
    if fmt:
        return fmt == "long"
    return any("longs/" in a.replace("\\", "/") for a in sys.argv[1:])


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def _load(name):
    if name not in _cache:
        with open(os.path.join(CONFIG, name), encoding="utf-8") as fh:
            data = json.load(fh)
        part = {"style_profile.json": "style", "render_profiles.json": "render"}.get(name)
        if part and is_long():
            with open(os.path.join(CONFIG, "format_long.json"), encoding="utf-8") as fh:
                data = _merge(data, json.load(fh)[part])
        _cache[name] = data
    return _cache[name]


def style():
    return _load("style_profile.json")


def renderer(script, topic):
    """'three' for every new Short (user, 2026-12-23); older videos and an explicit "renderer": "blender" stay on Blender."""
    return script.get("renderer") or ("blender" if topic in _load("narration_style.json")["written_before_watch"] or is_long() else "three")


def frames_dir(vdir):
    """Folder of a video's finished frames: frames_three (Three.js), frames_unreal (Unreal) or frames (Blender)."""
    with open(os.path.join(str(vdir), "script.json"), encoding="utf-8") as fh:
        s = json.load(fh)
    return s.get("frames_dir") or {"three": "frames_three", "unreal": "frames_unreal"}.get(renderer(s, os.path.basename(str(vdir))), "frames")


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
