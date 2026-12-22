"""Run production stages for one or more videos, one GPU job at a time.

  python tools/make.py voice   kneecap sneeze ...   voice all lines in ONE model load, then build timelines
  python tools/make.py final   kneecap sneeze ...   final render -> thumbnail -> "<YouTube title>.mp4" (thumbnail.jpg is a
                                                    separate file, user 2026-12-22) / upload.txt + QC
  python tools/make.py thumb   kneecap ...          thumbnail only (hero render + design -> videos/<topic>/thumbnail.jpg)
  python tools/make.py leadin  kneecap ...          only the Veyra copy with the 2 s silent lead-in (tools/lead_in.py)
  python tools/make.py qc      kneecap ...          QC only: checks, contact_sheet.png, metrics.json (tools/qc.py)

Batch workflow (4 videos a day): write and approve several scripts together -> voice them together ->
check each shot at full quality (render_shots.py -- <topic> <shot>) -> final-render them back to back.
There is no low-quality preview stage (removed at the user's request, 2026-12-09).
Every stage is resumable: rerunning skips finished frames and lines.
"""
from __future__ import annotations

import json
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


def log_stage(topic: str, stage: str, seconds: float) -> None:
    """Stage durations for metrics.json (Phase 5: measure before optimising)."""
    p = ROOT / "videos" / topic / "metrics.json"
    m = json.loads(p.read_text()) if p.exists() else {}
    m.setdefault("stages", []).append({"stage": stage, "minutes": round(seconds / 60, 2),
                                       "at": time.strftime("%Y-%m-%d %H:%M")})
    p.write_text(json.dumps(m, indent=1), encoding="utf-8")


def thumb(topic: str, log: Path):
    """Thumbnail before assembly: scripts/thumbs/<topic>_hero.py renders the hero frame from blend/world.blend,
    <topic>_design.py grades it and adds text; the result is copied to videos/<topic>/thumbnail.jpg."""
    import shutil
    hero, design = ROOT / f"scripts/thumbs/{topic}_hero.py", ROOT / f"scripts/thumbs/{topic}_design.py"
    blend = ROOT / f"videos/{topic}/blend/world.blend"
    if not (hero.exists() and design.exists()):
        raise SystemExit(f"{topic}: write {hero.name} and {design.name} (template: ear_water_*) before assembly")
    full = ROOT / f"renders/thumbs/{topic}/hero_full.png"
    full.parent.mkdir(parents=True, exist_ok=True)
    if not full.exists() or full.stat().st_mtime < max(hero.stat().st_mtime, blend.stat().st_mtime):
        run([BLENDER, "-b", blend, "--python", hero], log)
    run([sys.executable, "-I", design], log)
    src, dst = ROOT / f"renders/thumbs/{topic}/thumbnail.jpg", ROOT / f"videos/{topic}/thumbnail.jpg"
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        shutil.copy2(src, dst)
    print(f"{topic}: thumbnail {dst}")


def lead_in(topic: str, log: Path):
    """Every finished video also gets "<title> (2s lead-in for Veyra).mp4" (tools/lead_in.py)."""
    run([sys.executable, "tools/lead_in.py", f"videos/{topic}"], log)


def qc(topic: str) -> bool:
    sys.path.insert(0, str(ROOT / "tools"))
    import qc as qc_mod
    return qc_mod.run(ROOT / "videos" / topic)


def main():
    stage, topics = sys.argv[1], sys.argv[2:]
    (ROOT / "tmp").mkdir(exist_ok=True)
    if stage == "voice":
        for t in topics:                                # schema + the narration style, before the GPU
            if subprocess.run([sys.executable, "tools/validate_manifest.py", f"videos/{t}"], cwd=ROOT).returncode:
                raise SystemExit(f"{t}: fix the script errors above before voicing")
        log = ROOT / "tmp" / "make_voice.log"
        t0 = time.time()
        run([sys.executable, "tools/voice.py", *[f"videos/{t}" for t in topics]], log)
        for t in topics:
            log_stage(t, "voice (batch of %d)" % len(topics), (time.time() - t0) / len(topics))
        print("voice + timelines done:", ", ".join(topics))
        return
    for t in topics:
        log = ROOT / "tmp" / f"make_{t}.log"
        t0 = time.time()
        if stage == "final":
            render(t, log)
            log_stage(t, "render", time.time() - t0)
            thumb(t, log)                       # before assembly: it becomes the video's last second
            t1 = time.time()
            run([sys.executable, "tools/assemble.py", f"videos/{t}"], log)
            log_stage(t, "assemble", time.time() - t1)
            lead_in(t, log)                     # Veyra copy with a silent lead-in (user, 2026-12-15)
            print(f"{t}: final ready in {(time.time() - t0) / 60:.1f} min")
            qc(t)
        elif stage == "thumb":
            thumb(t, log)
        elif stage == "assemble":
            run([sys.executable, "tools/assemble.py", f"videos/{t}"], log)
            lead_in(t, log)
            qc(t)
        elif stage == "leadin":
            lead_in(t, log)
        elif stage == "qc":
            print(t)
            qc(t)
        else:
            raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main()
