"""Licence credits from what a video actually shows.

render_shots.py records the asset folders each shot loads in videos/<topic>/assets_used.json.
Each folder's licence comes from its Sketchfab license.txt, or from assets/licenses.json for folders without
one (CC0 packs, HDRIs). Credit lines are produced only for licences that require attribution (CC BY);
an asset folder with no known licence stops the build, so nothing unlicensed slips into a video.

Usage: python tools/credits.py videos/<topic>   (prints the credit lines)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def licence(key: str) -> dict:
    lic_file = ASSETS / key / "license.txt"
    if lic_file.exists():
        t = lic_file.read_text(encoding="utf-8", errors="replace")
        title = re.search(r"title:\s*(.+)", t).group(1).strip()
        author = re.search(r"author:\s*([^(\n]+)\(https?://([^)]+)\)", t)
        kind = re.search(r"license type:\s*(\S+)", t).group(1)
        return {"license": kind, "title": title, "author": author.group(1).strip(),
                "url": author.group(2).strip().rstrip("/")}
    table = json.loads((ASSETS / "licenses.json").read_text(encoding="utf-8"))
    if key not in table:
        raise SystemExit(f"credits: no licence known for asset folder '{key}'. Add assets/{key}/license.txt "
                         f"or an entry in assets/licenses.json before using it in a video.")
    return table[key]


def needs_credit(lic: dict) -> bool:
    return lic["license"].upper().startswith("CC-BY") or lic["license"].upper().startswith("CC BY")


def credit_lines(vdir: Path, shots: list[int] | None = None) -> list[str]:
    used_path = vdir / "assets_used.json"
    if not used_path.exists():
        raise SystemExit(f"credits: {used_path.name} missing. Run render_shots.py (or --scan) for this video first.")
    used = json.loads(used_path.read_text())
    if shots is not None:
        missing = [n for n in shots if str(n) not in used]
        if missing:
            raise SystemExit(f"credits: no asset record for shots {missing}; run render_shots.py --scan")
        used = {k: v for k, v in used.items() if int(k) in shots}
    lines = []
    for key in sorted({k for v in used.values() for k in v}):
        lic = licence(key)
        if needs_credit(lic):
            kind = lic["license"].replace("CC-BY-", "CC BY ").replace("-", " ")
            lines.append(f"{lic['title']} by {lic['author']} ({lic['url']}), {kind}")
    return lines


if __name__ == "__main__":
    for line in credit_lines(ROOT / sys.argv[1]) or ["(no credits needed: description stays empty)"]:
        print(line)
