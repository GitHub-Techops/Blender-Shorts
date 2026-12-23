"""Validate videos/<topic>/script.json (script + shot manifest) before voicing or rendering.

Usage: python tools/validate_manifest.py videos/<topic> [--strict]
Errors (exit 1): schema, shot texts that do not add up to the beat narration, unknown or unavailable catalog ids,
unknown camera moves / motion presets / lighting / sound effects, subject or motion targets that name no asset,
highlight words not in the text, shots nobody can build (no director fields, no custom builder).
Warnings: length outside the target at ~3.4 words/s, missing research.md, placeholders. --strict turns
warnings into errors.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
from lib import config  # noqa: E402

WPS = 3.4          # measured pace of the narrator voice (words per second)
BUILD_FIELDS = ("environment", "assets", "camera", "motion")


def _dict_keys(path: Path, name: str) -> set[str]:
    """Keys of a module-level dict literal (read from source: no bpy needed)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return {k.value for k in node.value.keys if isinstance(k, ast.Constant)}
    return set()


def _custom_shots(topic: str) -> set[int]:
    p = ROOT / "scripts" / "shots" / f"{topic}.py"
    if not p.exists():
        return set()
    tree = ast.parse(p.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "SHOTS" for t in node.targets):
            return {k.value for k in node.value.keys if isinstance(k, ast.Constant)}
    return set()


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def flat_shots(script: dict):
    n = 0
    for b in script["beats"]:
        for s in b["shots"]:
            n += 1
            yield n, b, s


def check_style(topic: str, script: dict) -> list[str]:
    """The channel's narration/humour shape (config/narration_style.json). Videos made before it are skipped."""
    style = json.loads((ROOT / "config" / "narration_style.json").read_text(encoding="utf-8"))
    if topic in style["written_before_the_style"]:
        return []
    c, beats, out = style["check"], script["beats"], []
    text = " ".join(b["narration"] for b in beats)
    lo, hi = c["words"]
    t = script.get("target_seconds")
    if t and t[1] >= 45:                    # scripts written for the old 45-50 s target keep its word range
        lo, hi = c["words_45s_plus"]
    if not lo <= len(text.split()) <= hi:
        out.append(f"style: {len(text.split())} words (want {lo}-{hi})")
    if beats[0]["narration"].split()[0] not in c["hook_openers"]:
        out.append(f"style: the hook must start with {' / '.join(c['hook_openers'])} (second person)")
    for b in beats:
        if not b.get("humour", "").strip():
            out.append(f"style: beat {b['index']} has no 'humour' (its joke, or 'serious')")
    if sum(b.get("humour") == "serious" for b in beats) > c["max_serious_beats"]:
        out.append("style: only one straight beat allowed")
    if beats[-1].get("humour") == "serious":
        out.append("style: end on a callback gag, not on the serious beat")
    for sentence in re.split(r"(?<=[.?!])\s+", text):
        if len(sentence.split()) > c["max_sentence_words"]:
            out.append(f"style: sentence over {c['max_sentence_words']} words: {sentence[:60]}...")
    if topic not in style.get("written_before_hooks", []):
        import hook
        out += hook.check(script)
    if topic not in style["written_before_watch"]:
        import watch_rules
        out += watch_rules.check(script, style)
    return out


def check_style_long(script: dict) -> list[str]:
    """A chapter of a long video (config/narration_style_long.json); episode-wide checks: tools/make_long.py check."""
    c = json.loads((ROOT / "config" / "narration_style_long.json").read_text(encoding="utf-8"))["check"]
    out = []
    for b in script["beats"]:
        if not b.get("humour", "").strip():
            out.append(f"style: beat {b['index']} has no 'humour' (its joke, or 'serious')")
        if len(b["narration"].split()) > c["max_beat_words"]:
            out.append(f"style: beat {b['index']} over {c['max_beat_words']} words (one voice take): split it")
        for sentence in re.split(r"(?<=[.?!])\s+", b["narration"]):
            if len(sentence.split()) > c["max_sentence_words"]:
                out.append(f"style: sentence over {c['max_sentence_words']} words: {sentence[:60]}...")
    return out


def validate(vdir: Path) -> tuple[list[str], list[str]]:
    errors, warns = [], []
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "templates" / "shot_manifest.schema.json").read_text(encoding="utf-8"))
    for e in sorted(jsonschema.Draft202012Validator(schema).iter_errors(script), key=lambda e: list(e.path)):
        errors.append(f"schema: {'/'.join(map(str, e.path)) or '(root)'}: {e.message}")
    if errors:
        return errors, warns
    if "videos" in vdir.parts:                       # Shorts only: chapters and test folders have no upload title
        import assemble
        try:
            assemble.check_hashtags(vdir.name, script)
        except SystemExit as e:
            errors.append(f"hashtags: {e}")
    errors += check_style_long(script) if config.is_long() else check_style(vdir.name, script)

    cat = json.loads((ROOT / "assets" / "catalog.json").read_text(encoding="utf-8"))
    ids = {**cat["characters"], **cat["props"]}
    envs = cat["environments"]
    moves = _dict_keys(ROOT / "scripts" / "lib" / "camera.py", "MOVES")
    presets = _dict_keys(ROOT / "scripts" / "lib" / "motion.py", "PRESETS")
    from assemble import SFX
    import sound_design
    SFX = {**SFX, **sound_design.EXTRA}
    lights = {k for k in config.style()["lighting"] if not k.startswith("_")}
    custom = _custom_shots(vdir.name)

    words = 0
    for b in script["beats"]:
        joined = norm(" ".join(s["text"] for s in b["shots"]))
        if joined != norm(b["narration"]):
            errors.append(f"beat {b['index']}: shot texts do not add up to the narration\n    narration: {norm(b['narration'])}\n    shots:     {joined}")
        words += len(b["narration"].split())

    for n, b, s in flat_shots(script):
        tag = f"shot {n}"
        has_build = any(k in s for k in BUILD_FIELDS)
        three = config.renderer(script, vdir.name) == "three"       # Three.js: three/topics/<topic>.js builds every shot
        if three:
            if n == 1 and not (ROOT / "three" / "topics" / f"{vdir.name}.js").exists():
                warns.append(f"three/topics/{vdir.name}.js not written yet")
        elif script.get("world"):                      # single-set mode: build_world() + world_cam per shot
            if "world_cam" not in s:
                errors.append(f"{tag}: single-set video ('world' in script.json) but the shot has no world_cam")
            elif s["world_cam"].get("move") == "travel" and not s["world_cam"].get("to"):
                errors.append(f"{tag}: world_cam move 'travel' needs 'to'")
            if has_build or s.get("custom"):
                errors.append(f"{tag}: single-set shots take no director fields / custom flag (the world builds them)")
            mod = ROOT / "scripts" / "shots" / f"{vdir.name}.py"
            if n == 1 and (not mod.exists() or "def build_world" not in mod.read_text(encoding="utf-8")):
                errors.append(f"scripts/shots/{vdir.name}.py has no build_world() (needed for 'world')")
        elif s.get("custom") or not has_build:
            if n not in custom:
                (errors if s.get("custom") else warns).append(
                    f"{tag}: {'custom' if s.get('custom') else 'no director fields'} but scripts/shots/{vdir.name}.py has no builder for it")
            continue
        if three or script.get("world"):
            for fx in s.get("sfx", []):
                if fx["sfx"] not in SFX:
                    errors.append(f"{tag}: unknown sound effect '{fx['sfx']}' (known: {sorted(SFX)})")
                if fx.get("word") and norm(fx["word"]).lower() not in [re.sub(r'[^\w\']', '', w).lower() for w in s["text"].split()]:
                    errors.append(f"{tag}: sfx word '{fx['word']}' is not in the shot text")
            for w in s.get("caption_highlight", []):
                if w.lower() not in [re.sub(r"[^\w']", "", x).lower() for x in s["text"].split()]:
                    errors.append(f"{tag}: highlight word '{w}' is not in the shot text")
            continue
        env = s.get("environment")
        if env is None:
            errors.append(f"{tag}: director shots need an environment")
        elif env not in envs:
            errors.append(f"{tag}: unknown environment '{env}' (known: {sorted(envs)})")
        elif envs[env].get("status") != "available":
            errors.append(f"{tag}: environment '{env}' is {envs[env].get('status')} (see assets/catalog.json)")
        names = set()
        for a in s.get("assets", []):
            names.add(a.get("name", a["id"]))
            if a["id"] not in ids:
                errors.append(f"{tag}: unknown asset '{a['id']}'")
            elif ids[a["id"]].get("status") != "available":
                errors.append(f"{tag}: asset '{a['id']}' is {ids[a['id']].get('status')}: {ids[a['id']].get('note', 'not in the library yet (Phase 4 / ask before downloading)')}")
        if s.get("subject") and s["subject"] != "*" and s["subject"] not in names:
            errors.append(f"{tag}: subject '{s['subject']}' is not one of the shot's assets {sorted(names)}")
        cam = s.get("camera")
        if cam and cam["move"] not in moves:
            errors.append(f"{tag}: unknown camera move '{cam['move']}' (known: {sorted(moves)})")
        if cam and cam["move"] not in ("static", "hold") and not names:
            errors.append(f"{tag}: camera move needs an asset to frame")
        for m in s.get("motion", []):
            if m["preset"] not in presets:
                errors.append(f"{tag}: unknown motion preset '{m['preset']}' (known: {sorted(presets)})")
            if m["target"] not in names:
                errors.append(f"{tag}: motion target '{m['target']}' is not one of the shot's assets")
            if m.get("start", 0) >= m.get("end", 1):
                errors.append(f"{tag}: motion '{m['preset']}' start must be before end")
        if s.get("lighting") and s["lighting"] not in lights:
            errors.append(f"{tag}: unknown lighting '{s['lighting']}' (known: {sorted(lights)})")
        for fx in s.get("sfx", []):
            if fx["sfx"] not in SFX:
                errors.append(f"{tag}: unknown sound effect '{fx['sfx']}' (known: {sorted(SFX)})")
            if fx.get("word") and norm(fx["word"]).lower() not in [re.sub(r'[^\w\']', '', w).lower() for w in s["text"].split()]:
                errors.append(f"{tag}: sfx word '{fx['word']}' is not in the shot text")
        for w in s.get("caption_highlight", []):
            if w.lower() not in [re.sub(r"[^\w']", "", x).lower() for x in s["text"].split()]:
                errors.append(f"{tag}: highlight word '{w}' is not in the shot text")

    lo, hi = script.get("target_seconds", config.output()["target_seconds"])
    est = words / WPS
    if not lo - 3 <= est <= hi + 3:
        warns.append(f"length: {words} words = about {est:.0f} s at {WPS} words/s (target {lo}-{hi} s)")
    if not (vdir / "research.md").exists():
        warns.append("research.md missing (claims, sources, simplifications; template: templates/research.md)")
    return errors, warns


def main():
    vdir = (ROOT / sys.argv[1]).resolve()
    errors, warns = validate(vdir)
    if "--strict" in sys.argv:
        errors, warns = errors + warns, []
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    n = sum(1 for _ in flat_shots(json.loads((vdir / "script.json").read_text(encoding="utf-8"))))
    print(f"{vdir.name}: {n} shots, {len(errors)} errors, {len(warns)} warnings")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
