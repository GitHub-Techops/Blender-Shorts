"""python unreal/render.py <topic> [set ...]: final pictures of an Unreal Short, one Unreal run per place. unreal/scripts/<topic>.py reads SET and writes videos/<topic>/frames_unreal/shotNN.
Afterwards every shot must have exactly the frames of timeline.json, otherwise it stops."""
import json, os, subprocess, sys, time, shutil
from pathlib import Path
R = Path(__file__).resolve().parents[1]; topic = sys.argv[1]; V = R / "videos" / topic; s = json.loads((V / "script.json").read_text(encoding="utf-8")); u = s["unreal"]; tl = {x["shot"]: x["frames"] for x in json.loads((V / "timeline.json").read_text(encoding="utf-8"))["shots"]}
bash = next(b for b in (r"C:/Program Files/Git/bin/bash.exe", shutil.which("bash")) if b and Path(b).exists())
for st in sys.argv[2:] or u["sets"]:
    t = time.time(); r = subprocess.run([bash, "ue.sh", "-r", f"{topic}.py", "2400"], cwd=R / "unreal", env={**os.environ, "SET": st, "T": "60", "STEP": "1"}, capture_output=True, text=True, encoding="utf-8", errors="replace"); print(f"{st}: {time.time() - t:.0f} s"); print("\n".join(l for l in r.stdout.splitlines() if "speed" in l or "rror" in l or "exit" in l), flush=True)
bad = [(n, len(list((V / f"frames_unreal/shot{n:02}").glob("f_*.png"))), k) for n, k in tl.items() if len(list((V / f"frames_unreal/shot{n:02}").glob("f_*.png"))) != k]
(V / "assets_used.json").write_text(json.dumps({str(n): u["assets"] for n in tl}, indent=1), encoding="utf-8")
if bad: raise SystemExit(f"missing pictures (shot, have, need): {bad}")
