"""End-to-end test of manifest-driven shots (Phase 3): validator -> lib/director.py -> full-quality frames.

Usage: python tests/manifest_smoke.py [--frames 40] [--no-render] [shot numbers...]
Copies tests/manifest_smoke/script.json to renders/tests/manifest_smoke/, writes a fixed timeline (no voice
needed: every shot gets --frames frames, words spread evenly), validates it, renders every shot with
scripts/render_shots.py at the standard profile (one Blender job), then builds the review reel and sheet
(tools/test_sheet.py manifest_smoke). Also checks the manifest sound cues and caption highlights assemble.py
would use.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
BLENDER = r"D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe"
SRC = ROOT / "tests" / "manifest_smoke"
OUT = ROOT / "renders" / "tests" / "manifest_smoke"
FPS = 24


def timeline(script, frames):
    shots, words, t = [], [], 0.0
    n = 0
    for b in script["beats"]:
        for s in b["shots"]:
            n += 1
            dur = frames / FPS
            ws = s["text"].split()
            for i, w in enumerate(ws):
                words.append({"word": w, "start": round(t + dur * i / len(ws), 3),
                              "end": round(t + dur * (i + 1) / len(ws), 3)})
            shots.append({"shot": n, "start": round(t, 3), "end": round(t + dur, 3), "frames": frames})
            t += dur
    return {"fps": FPS, "shots": shots, "words": words, "word_timing": "test (even spread)"}


def main():
    args = sys.argv[1:]
    frames = 40
    if "--frames" in args:
        i = args.index("--frames")
        frames = int(args[i + 1])
        del args[i:i + 2]
    render = "--no-render" not in args
    args = [a for a in args if a != "--no-render"]

    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(SRC / "script.json", OUT / "script.json")
    script = json.loads((OUT / "script.json").read_text(encoding="utf-8"))
    tl = timeline(script, frames)
    (OUT / "timeline.json").write_text(json.dumps(tl, indent=1))
    (OUT / "research.md").write_text("Test topic, no claims.\n")

    import validate_manifest
    errors, warns = validate_manifest.validate(OUT)
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    if errors:
        sys.exit("manifest invalid")

    import assemble
    print("sound cues:", assemble.manifest_cues(script, tl))
    print("highlights:", assemble.highlights(script, tl))
    if not render:
        return
    cmd = [BLENDER, "-b", "--python", str(ROOT / "scripts" / "render_shots.py"), "--",
           "renders/tests/manifest_smoke", *args, "--no-blend"]
    p = subprocess.run(cmd, cwd=ROOT)
    if p.returncode:
        sys.exit(f"blender exited {p.returncode}")
    print(json.dumps(json.loads((OUT / "checks.json").read_text()), indent=1))
    subprocess.run([sys.executable, str(ROOT / "tools" / "test_sheet.py"), "manifest_smoke"], check=True)


if __name__ == "__main__":
    main()
