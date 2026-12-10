"""One full-quality preview still per available catalog item, built through lib/director.py (tests every loader).

Usage: blender.exe -b --python tests/asset_previews.py -- [ids...]     (sheet only: python tests/asset_previews.py --sheet)
Writes assets/previews/<id>.png (standard render profile, frame 1), assets/previews/checks.json, and
renders/tests/asset_sheet.png (all previews with their check results). Environments are shown around a
typical subject; people stand at wide (full outfit) and again at close_up (face, `<id>__face`).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

OUT = os.path.join(ROOT, "assets", "previews")
ENV_SUBJECT = {"env_studio_neutral": "bio_cell", "env_bloodstream": "bio_virus", "env_cellular": "bio_cell",
               "env_space": "bio_dna", "env_home_living": None}
PEOPLE_EXPR = {"human_female_adult": "happy", "human_male_adult": "surprised", "human_child": "happy",
               "human_male_older": "confused", "human_silhouette": "neutral"}
SIDE = (0.55, -1, 0.15)                    # three-quarter view for props


def shots():
    cat = json.load(open(os.path.join(ROOT, "assets", "catalog.json"), encoding="utf-8"))
    for cid, e in cat["characters"].items():
        if e.get("status") == "available":
            a = {"id": cid, "name": "who", "action": "stand", "expression": PEOPLE_EXPR.get(cid, "neutral")}
            yield cid, {"environment": "env_studio_neutral", "assets": [a],
                        "camera": {"move": "static", "start": "wide", "direction": [0.3, -1, 0.08]}}
            if cid != "human_silhouette":
                yield cid + "__face", {"environment": "env_studio_neutral", "assets": [a],
                                       "camera": {"move": "static", "start": "close_up", "direction": [0.3, -1, 0.02]}}
    for cid, e in cat["props"].items():
        if e.get("status") == "available":
            spec = {"id": cid, "name": "it"}
            if cid == "fx_text":
                spec["params"] = {"text": "37 °C"}
            view = [0.1, -1, 0.05] if cid.startswith("fx_") else list(SIDE)     # graphics are read head-on
            yield cid, {"environment": "env_studio_neutral", "assets": [spec],
                        "camera": {"move": "static", "start": "medium", "direction": view}}
    for cid, e in cat["environments"].items():
        if e.get("status") == "available" and cid in ENV_SUBJECT:
            sub = ENV_SUBJECT[cid]
            if sub is None:
                yield cid, {"environment": cid, "assets": [{"id": "human_female_adult", "name": "who", "action": "sit"}],
                            "camera": {"move": "static", "start": "wide"}}
            else:
                yield cid, {"environment": cid, "assets": [{"id": sub, "name": "it"}],
                            "camera": {"move": "static", "start": "medium"}}


def main():
    import bpy
    from lib import director
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    cpath = os.path.join(OUT, "checks.json")
    checks = json.load(open(cpath)) if os.path.exists(cpath) else {}
    for pid, shot in shots():
        if args and pid.split("__")[0] not in args and pid not in args:
            continue
        shot = {"text": pid, **shot}
        try:
            checks[pid] = director.build_shot(shot, 2, quality="final")
        except Exception as ex:                       # keep going; report the failure on the sheet
            checks[pid] = [f"BUILD FAILED: {type(ex).__name__}: {ex}"]
            print(f"[previews] {pid}: FAILED {ex}", flush=True)
            continue
        sc = bpy.context.scene
        sc.frame_set(1)
        sc.render.filepath = os.path.join(OUT, pid + ".png")
        bpy.ops.render.render(write_still=True)
        print(f"[previews] {pid}: saved", flush=True)
        with open(cpath, "w") as fh:
            json.dump(checks, fh, indent=1, sort_keys=True)
    subprocess.run(["python", os.path.abspath(__file__), "--sheet"], check=True)   # Pillow: system Python


def sheet(checks):
    from PIL import Image, ImageDraw, ImageFont
    font = os.path.join(ROOT, "assets", "fonts", "Montserrat-ExtraBold.ttf")
    f1, f2 = ImageFont.truetype(font, 18), ImageFont.truetype(font, 12)
    ids = sorted(checks)
    tw, th, cols = 216, 384, 8
    rows = (len(ids) + cols - 1) // cols
    s = Image.new("RGB", (cols * (tw + 8), rows * (th + 52)), (18, 18, 18))
    d = ImageDraw.Draw(s)
    for i, pid in enumerate(ids):
        x, y = (i % cols) * (tw + 8), (i // cols) * (th + 52)
        d.text((x + 2, y + 2), pid[:24], fill=(255, 230, 90), font=f1)
        w = checks[pid]
        d.text((x + 2, y + 26), ("ok" if not w else "; ".join(w))[:40], fill=(200, 200, 200), font=f2)
        p = os.path.join(OUT, pid + ".png")
        if os.path.exists(p) and Image.open(p).size[0] > 540:       # keep previews small: 8-bit 540x960
            Image.open(p).convert("RGB").resize((540, 960), Image.LANCZOS).save(p, optimize=True)
        if os.path.exists(p):
            s.paste(Image.open(p).convert("RGB").resize((tw, th)), (x, y + 48))
    path = os.path.join(ROOT, "renders", "tests", "asset_sheet.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s.save(path)
    print(f"[previews] sheet {path}", flush=True)


if __name__ == "__main__" and "--sheet" in sys.argv:
    sheet(json.load(open(os.path.join(OUT, "checks.json"))))
else:
    main()
