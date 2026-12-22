"""Pick the cast for a new Short: one man and one woman at random from the downloaded roster (lib/people.py),
never the previous Short's pair (user, 2026-12-15: every video gets different characters).

Usage: python tools/cast.py videos/<topic> [--force]
Writes script.json "roster": {"male": "<key>", "female": "<key>"} and logs it in config/cast_history.json.
Topic modules load them with people.load(script["roster"]["male"]).
"""
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
HIST = ROOT / "config" / "cast_history.json"

# Same keys as scripts/lib/people.py PEOPLE (kept here so this runs without Blender).
ROSTER = {"male": ["nathan", "manuel", "mike"],
          "female": ["carla", "claudia", "sophia"]}          # rosalynx has no skeleton: cannot act


def pick(topic, hist):
    """Random per role, least-recently-used first: people not seen yet (or longest ago) win, so the roster
    rotates through everyone and never repeats the previous Short's person."""
    cast = {}
    for role, keys in ROSTER.items():
        age = {k: len(hist) + 1 for k in keys}              # never used = oldest
        for i, h in enumerate(hist):
            if h["cast"].get(role) in age:
                age[h["cast"][role]] = len(hist) - 1 - i    # 0 = the previous Short
        oldest = max(age.values())
        cast[role] = random.choice([k for k in keys if age[k] == oldest])
    return cast


def main():
    vdir = (ROOT / sys.argv[1]).resolve()
    sp = vdir / "script.json"
    script = json.loads(sp.read_text(encoding="utf-8"))
    if "roster" in script and "--force" not in sys.argv:
        print(f"{vdir.name}: roster already {script['roster']} (--force to re-pick)")
        return
    hist = json.loads(HIST.read_text(encoding="utf-8")) if HIST.exists() else []
    hist = [h for h in hist if h["topic"] != vdir.name]
    script["roster"] = pick(vdir.name, hist)
    raw = sp.read_text(encoding="utf-8")
    m = re.search(r"\n( +)\"", raw)
    indent = len(m.group(1)) if m else 2                 # keep the file's own indent (small diffs)
    sp.write_text(json.dumps(script, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")
    hist.append({"topic": vdir.name, "cast": script["roster"]})
    HIST.write_text(json.dumps(hist, indent=1) + "\n", encoding="utf-8")
    print(f"{vdir.name}: roster {script['roster']}")


if __name__ == "__main__":
    main()
