"""python tools/footage_cut.py: filmed effects on black (assets/footage) -> raw grey frame stacks for three/lib/footage.js, made again when missing.
Only the brightness is kept: it becomes the thickness of the dust, so the clip's own colour (purple, orange) does not matter."""
import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / "assets/footage/cut"
CLIPS = {  # name: (file, first frame, step, count, width, height)
    "plume": ("mixkit/51806-1080.mp4", 0, 2, 110, 960, 540)}   # 51821 (orange crumbs) was tried close to the lens: looks like blotches
def ensure():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (f, a, st, n, w, h) in CLIPS.items():
        b = OUT / f"{name}.bin"; size = w * h * n
        if b.exists() and b.stat().st_size == size: continue
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ROOT / "assets/footage" / f), "-vf", f"select='gte(n,{a})*not(mod(n-{a},{st}))',scale={w}:{h}:flags=area,format=gray", "-fps_mode", "passthrough", "-frames:v", str(n), "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        if len(r) != size: raise SystemExit(f"{name}: {len(r)} bytes, expected {size}")
        b.write_bytes(r); (OUT / f"{name}.json").write_text(json.dumps({"w": w, "h": h, "n": n, "fps": 24 / st})); print(name, "cut", size // 1000000, "MB")
if __name__ == "__main__": ensure()
