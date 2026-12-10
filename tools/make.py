"""Run production stages for one or more videos, one GPU job at a time.

  python tools/make.py voice   kneecap sneeze ...   voice all lines in ONE model load, then build timelines
  python tools/make.py final   kneecap sneeze ...   final render + "<YouTube title>.mp4" / upload.txt + checks

Batch workflow (4 videos a day): write and approve several scripts together -> voice them together ->
check each shot at full quality (render_shots.py -- <topic> <shot>) -> final-render them back to back.
There is no low-quality preview stage (removed at the user's request, 2026-12-09).
Every stage is resumable: rerunning skips finished frames and lines.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _s in (sys.stdout, sys.stderr):                   # titles carry an emoji; keep prints from crashing
    _s.reconfigure(encoding="utf-8", errors="replace")
BLENDER = r"D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(cmd, log: Path):
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"\n$ {' '.join(map(str, cmd))}\n")
        fh.flush()
        p = subprocess.run([str(c) for c in cmd], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, creationflags=NOWIN)
    if p.returncode:
        raise SystemExit(f"failed: {' '.join(map(str, cmd))} (see {log})")


def render(topic: str, log: Path):
    run([BLENDER, "-b", "--python", "scripts/render_shots.py", "--", topic], log)


def checks(topic: str) -> list[str]:
    """Final QC: duration matches the voice, loudness about -14 LUFS, no black shots."""
    vdir = ROOT / "videos" / topic
    sys.path.insert(0, str(ROOT / "tools"))
    from assemble import video_file
    video = video_file(vdir)
    tl = json.loads((vdir / "timeline.json").read_text(encoding="utf-8"))
    out = []
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                "default=nw=1:nk=1", str(video)], capture_output=True, text=True,
                               creationflags=NOWIN).stdout)
    out.append(f"duration {dur:.2f} s (voice {tl['total_seconds']:.2f} s)"
               + ("" if abs(dur - tl["total_seconds"]) < 0.15 else "  <-- MISMATCH"))
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128",
                        "-vf", "blackdetect=d=0.3:pic_th=0.95", "-f", "null", "-"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=NOWIN)
    i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr)[-1])
    out.append(f"loudness {i:.1f} LUFS" + ("" if abs(i + 14) <= 1 else "  <-- OFF TARGET"))
    blacks = re.findall(r"black_start:([\d.]+)", p.stderr)
    out.append("black frames: none" if not blacks else f"black frames at {blacks}  <-- CHECK")
    out.append(f"{video.name} {video.stat().st_size / 1e6:.0f} MB")
    return out


def main():
    stage, topics = sys.argv[1], sys.argv[2:]
    (ROOT / "tmp").mkdir(exist_ok=True)
    if stage == "voice":
        log = ROOT / "tmp" / "make_voice.log"
        run([sys.executable, "tools/voice.py", *[f"videos/{t}" for t in topics]], log)
        print("voice + timelines done:", ", ".join(topics))
        return
    for t in topics:
        log = ROOT / "tmp" / f"make_{t}.log"
        t0 = time.time()
        if stage == "final":
            render(t, log)
            run([sys.executable, "tools/assemble.py", f"videos/{t}"], log)
            print(f"{t}: final ready in {(time.time() - t0) / 60:.1f} min")
            for line in checks(t):
                print("   ", line)
        else:
            raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main()
