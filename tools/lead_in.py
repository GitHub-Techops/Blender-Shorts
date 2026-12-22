"""Veyra copy: the finished video with a silent lead-in (user, 2026-12-15).

Veyra (DLSS frame generation + upscale) cuts the first moments of the voice, and our narration starts at ~0.06 s.
Every finished video therefore also gets "<YouTube title> (2s lead-in for Veyra).mp4": the first frame held still and
silent for config lead_in.seconds, then the untouched video. The user upscales that copy in Veyra and trims the
lead-in in Premiere Pro. The upload file "<YouTube title>.mp4" itself is not changed.

Usage: python tools/lead_in.py videos/<topic> [...]   (make.py final/assemble run it automatically)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def lead_in_file(vdir: Path) -> Path:
    from assemble import video_file
    v = video_file(vdir)
    return v.with_name(f"{v.stem} ({seconds():g}s lead-in for Veyra){v.suffix}")


def seconds() -> float:
    cfg = json.loads((ROOT / "config" / "style_profile.json").read_text(encoding="utf-8"))
    return float(cfg.get("lead_in", {}).get("seconds", 2.0))


def make(vdir: Path, src: Path | None = None) -> Path:
    """src: the finished video when the folder has no script.json (a long video: tools/make_long.py)."""
    from assemble import video_file
    src = src or video_file(vdir)
    if seconds() <= 0:                                  # off since 2026-12-22 (user)
        return src
    dst = src.with_name(f"{src.stem} ({seconds():g}s lead-in for Veyra){src.suffix}")
    if not src.exists():
        raise SystemExit(f"lead_in: {src.name} missing; assemble the video first")
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        print(f"lead_in: {dst.name} up to date")
        return dst
    s = seconds()
    tmp = vdir / "work" / "lead_in.mp4"                 # ASCII name for ffmpeg, then the title name
    tmp.parent.mkdir(exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src),
           "-vf", f"tpad=start_duration={s}:start_mode=clone", "-af", f"adelay={int(s * 1000)}:all=1",
           "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p", "-profile:v", "high", "-r", "24",
           "-c:a", "alac", "-sample_fmt", "s32p", "-ar", "48000", "-movflags", "+faststart", str(tmp)]
    subprocess.run(cmd, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    tmp.replace(dst)
    print(f"lead_in: {dst.name} ({s:g} s silent lead-in)")
    return dst


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for a in sys.argv[1:]:
        make(ROOT / a)
