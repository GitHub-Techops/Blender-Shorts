"""Labelled review reel + contact sheet from test renders (renders/tests/<suite>/<clip>/f_####.png).

Usage: python tools/test_sheet.py camera     -> renders/tests/camera_reel.mp4, renders/tests/camera_sheet.png
       python tools/test_sheet.py manifest_smoke   (a manifest test topic: frames/shotNN + checks.json)
Clips play in ORDER (then any others), each with its name burned in at the top; the sheet shows the first,
middle and last frame of every clip. Frames are the full-quality renders (no extra grade).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ORDER = ["static", "push_in", "pull_back", "zoom", "orbit", "truck", "pedestal", "tilt", "pan", "follow",
         "top_down", "pov", "macro_dive", "reveal", "push_in_ramp", "motion"]
FONT = ROOT / "assets" / "fonts" / "Montserrat-ExtraBold.ttf"


def ff(args, cwd):
    p = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    if p.returncode:
        raise RuntimeError(p.stderr[-800:])


def main(suite: str):
    base = ROOT / "renders" / "tests" / suite
    checks = json.loads((base / "checks.json").read_text()) if (base / "checks.json").exists() else {}
    if (base / "frames").is_dir():               # a manifest test topic: frames/shotNN, checks keyed by shot number
        checks = {f"shot{int(k):02}": v for k, v in checks.items()}
        base = base / "frames"
    clips = [c for c in ORDER if (base / c).is_dir()] + sorted(
        d.name for d in base.iterdir() if d.is_dir() and d.name not in ORDER and not d.name.startswith("_"))
    work = base / "_work"
    work.mkdir(exist_ok=True)
    parts = []
    for c in clips:
        frames = sorted((base / c).glob("f_*.png"))
        if not frames:
            continue
        label = c.replace("_", " ")
        out = work / f"{c}.mp4"
        font = FONT.relative_to(ROOT).as_posix()
        ff(["-framerate", 24, "-start_number", int(frames[0].stem[2:]), "-i", (base / c / "f_%04d.png").as_posix(),
            "-vf", f"scale=540:960:flags=lanczos,drawtext=fontfile={font}:text='{label}':fontsize=34:fontcolor=white:"
                   "borderw=3:bordercolor=black:x=(w-text_w)/2:y=40,tpad=stop_mode=clone:stop_duration=0.4",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out.relative_to(ROOT).as_posix()], cwd=ROOT)
        parts.append(out.name)
    (work / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    reel = ROOT / "renders" / "tests" / f"{suite}_reel.mp4"
    ff(["-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", reel.as_posix()], cwd=work)

    tw, th = 216, 384
    rows = []
    for c in clips:
        frames = sorted((base / c).glob("f_*.png"))
        if frames:
            rows.append((c, [Image.open(f).convert("RGB").resize((tw, th), Image.LANCZOS)
                             for f in (frames[0], frames[len(frames) // 2], frames[-1])]))
    cols = 4
    nrow = (len(rows) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (3 * tw + 14), nrow * (th + 52)), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    f1, f2 = ImageFont.truetype(str(FONT), 20), ImageFont.truetype(str(FONT), 14)
    for i, (c, ims) in enumerate(rows):
        x0, y0 = (i % cols) * (3 * tw + 14), (i // cols) * (th + 52)
        d.text((x0 + 4, y0 + 2), c, fill=(255, 230, 90), font=f1)
        w = checks.get(c)
        d.text((x0 + 4, y0 + 27), ("checks: " + ("ok" if not w else "; ".join(w))[:90]), fill=(200, 200, 200), font=f2)
        for k, im in enumerate(ims):
            sheet.paste(im, (x0 + k * tw, y0 + 48))
    sheet_path = ROOT / "renders" / "tests" / f"{suite}_sheet.png"
    sheet.save(sheet_path)
    print(f"{reel}\n{sheet_path}\n{len(parts)} clips")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "camera")
