"""Full-quality check stills of a single-set video, all shots on one sheet (for Claude's own check, never shown as a video).

    python tools/stills.py <topic> [--shots 1,5,6] [--at 0.35,0.8] [--frames 12,240] [--no-build] [--jobs 2]
Builds the world (unless --no-build), saves videos/<topic>/blend/world.blend, renders the wanted frames with the final
settings in --jobs Blenders and writes renders/stills/<topic>/{g_####.png, sheet.png}.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER = r"D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe"
INNER = r'''
import sys, os, bpy
sys.path.insert(0, os.path.join(%r, "scripts"))
from lib import common
common.use_gpu()
sc = bpy.context.scene
sc.render.use_persistent_data = True
out = sys.argv[-2]
for f in map(int, sys.argv[-1].split(",")):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(out, "g_%%04d.png" %% f)
    bpy.ops.render.render(write_still=True)
''' % str(ROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--shots")
    ap.add_argument("--at", default="0.3,0.8")
    ap.add_argument("--frames")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    v = ROOT / "videos" / a.topic
    out = ROOT / "renders" / "stills" / a.topic
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if not a.no_build:
        log = out / "build.log"
        with open(log, "w", encoding="utf-8", errors="replace") as fh:       # --check on shot 0: builds and saves, renders nothing
            subprocess.run([BLENDER, "-b", "--python", str(ROOT / "scripts/render_shots.py"), "--", a.topic, "99", "--check", "--rebuild"],
                           cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
        txt = log.read_text(encoding="utf-8", errors="replace")
        if "Traceback" in txt or "Error:" in txt:
            print(txt[txt.rfind("Traceback"):][-3000:])
            raise SystemExit(1)
        print("\n".join(l for l in txt.splitlines() if "WARNING" in l))
        print(f"built in {time.time() - t0:.0f} s")
    tl = json.loads((v / "timeline.json").read_text(encoding="utf-8"))
    want = {}
    if a.frames:
        want = {int(f): f"f{f}" for f in a.frames.split(",")}
    else:
        pick = {int(x) for x in a.shots.split(",")} if a.shots else None
        for s in tl["shots"]:
            if pick is None or s["shot"] in pick:
                for k in a.at.split(","):
                    f = s["frame_start"] + 1 + round((s["frames"] - 1) * float(k))
                    want[f] = f"shot {s['shot']}  f{f}"
    fs = sorted(want)
    script = out / "_inner.py"
    script.write_text(INNER, encoding="utf-8")
    t1 = time.time()
    n = min(a.jobs, len(fs))
    ps = [subprocess.Popen([BLENDER, "-b", str(v / "blend/world.blend"), "--python", str(script), "--", str(out), ",".join(map(str, fs[len(fs) * i // n:len(fs) * (i + 1) // n]))],
                           cwd=ROOT, stdout=open(out / f"render{i}.log", "w"), stderr=subprocess.STDOUT) for i in range(n)]
    for p in ps:
        p.wait()
    from PIL import Image, ImageDraw
    W, H, cols = 288, 512, 7
    rows = -(-len(fs) // cols)
    sh = Image.new("RGB", (W * min(cols, len(fs)), (H + 18) * rows), "black")
    d = ImageDraw.Draw(sh)
    for i, f in enumerate(fs):
        x, y = i % cols * W, i // cols * (H + 18)
        d.text((x + 4, y + 3), want[f], fill="yellow")
        p = out / f"g_{f:04}.png"
        if p.exists() and p.stat().st_mtime > t1 - 1:
            sh.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (x, y + 18))
        else:
            print("MISSING", f)
    sh.save(out / "sheet.png")
    print(f"{len(fs)} stills in {time.time() - t1:.0f} s -> {out / 'sheet.png'}")


if __name__ == "__main__":
    main()
