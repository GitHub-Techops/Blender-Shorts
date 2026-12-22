"""Final render with several Blenders at once (2026-12-22): one Blender leaves the graphics card waiting between frames.

  python tools/render_parallel.py videos/<topic> [--workers N] [--shots 3,5]      (make.py final / make_long.py call render())

Worker 1 builds or reuses the scene, saves blend/world.blend and renders. Once its first frames show how much graphics
memory and RAM one Blender needs, as many more are started as fit (config/render_profiles.json "parallel": at most
max_workers, keeping the reserves free). The workers share a list of short frame runs, so nobody waits for the slowest.
Frames appear under their final name only when complete; a rerun continues with the missing ones. If an extra worker
dies (e.g. out of memory), one Blender finishes what is left. Only single-set videos ("world") are split; others, and scenes with
unbaked physics (frames must run in order), render with one Blender as before.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
BLENDER = r"D:\Apps\Blender\blender-5.2.0-windows-x64\blender.exe"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def gpu_mb() -> tuple[int, int] | None:
    """(used, total) graphics memory in MB, None if nvidia-smi does not answer."""
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10, creationflags=NOWIN)
        used, total = r.stdout.splitlines()[0].split(",")
        return int(used), int(total)
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def how_many(per_gpu, gpu_total, gpu_base, per_ram, ram_free, frames_left, cfg) -> int:
    """Workers in total (the first included). per_* = what worker 1 takes; ram_free = free RAM while it runs (all MB)."""
    more_gpu = (gpu_total - gpu_base - per_gpu - cfg["reserve_gpu_mb"]) // max(per_gpu, 1)
    more_ram = (ram_free - cfg["reserve_ram_mb"]) // max(per_ram, 1)
    more_work = frames_left // cfg["min_frames_per_extra_worker"]
    return int(1 + max(0, min(cfg["max_workers"] - 1, more_gpu, more_ram, more_work)))


def render(rel: str, log: Path, workers: int | None = None, shots: list[int] | None = None) -> None:
    """Render every missing frame of videos/<topic> or longs/<episode>/<chapter>. Raises SystemExit on failure."""
    cfg = json.loads((ROOT / "config" / "render_profiles.json").read_text(encoding="utf-8"))["parallel"]
    if workers:
        cfg = {**cfg, "max_workers": workers}
    vdir = ROOT / rel
    world = bool(json.loads((vdir / "script.json").read_text(encoding="utf-8")).get("world"))
    base = [BLENDER, "-b", "--python-exit-code", "1", "--python", "scripts/render_shots.py", "--", rel, *map(str, shots or [])]
    work = vdir / "frames" / ".work"
    procs: list[subprocess.Popen] = []

    def start(k: int | None) -> subprocess.Popen:
        cmd = base + (["--worker", str(k)] if k else [])
        lp = log if k in (None, 1) else log.with_name(f"{log.stem}_worker{k}.log")
        with open(lp, "a" if lp == log else "w", encoding="utf-8") as fh:
            fh.write(f"\n$ {' '.join(cmd)}\n")
            fh.flush()
            p = subprocess.Popen(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, creationflags=NOWIN)
        procs.append(p)
        return p

    def alone() -> None:
        if start(None).wait():
            raise SystemExit(f"{rel}: render failed (see {log})")

    def done_since(t: float) -> int:
        return sum(1 for f in (vdir / "frames").glob("shot*/f_*.png") if f.stat().st_mtime >= t)

    try:
        if not world or cfg["max_workers"] < 2:
            alone()
            return
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        base_gpu = gpu_mb()
        first, plan = start(1), work / "plan.json"
        while not plan.exists() and first.poll() is None:              # building or loading the scene
            time.sleep(0.5)
        if not plan.exists():
            raise SystemExit(f"{rel}: building the scene failed (see {log})")
        t0, p = time.time(), json.loads(plan.read_text())
        total, peak = sum(u["last"] - u["first"] + 1 for u in p["units"]), 0
        note, n = "", 1
        if p["serial"]:
            note = f" (unbaked physics: {p['serial']})"
        elif base_gpu:
            while first.poll() is None and done_since(t0) < 4:
                peak = max(peak, (gpu_mb() or (0, 0))[0])
                time.sleep(0.4)
            if first.poll() is None:
                per_gpu = max(peak - base_gpu[0], 500)
                per_ram = psutil.Process(first.pid).memory_info().private / 2**20
                free = psutil.virtual_memory().available / 2**20
                n = how_many(per_gpu, base_gpu[1], base_gpu[0], per_ram, free, total - 4, cfg)
                note = f" (one takes {per_gpu / 1024:.1f} GB graphics memory, {per_ram / 1024:.1f} GB RAM)"
                for k in range(2, n + 1):
                    start(k)
        print(f"{vdir.name}: {total} frames with {n} Blender{'s' if n > 1 else ''}{note}", flush=True)
        codes = [q.wait() for q in procs]

        def missing() -> int:
            return sum(1 for u in p["units"] for g in range(u["first"], u["last"] + 1)
                       if not (vdir / f"frames/shot{u['shot']:02}/f_{g - u['start']:04}.png").exists())
        if missing():
            print(f"{vdir.name}: {missing()} frames missing (exit codes {codes}); one Blender finishes them", flush=True)
            for c in work.glob("claim_*"):
                c.unlink()
            code = start(2).wait()                                      # from the saved scene and the same plan
            if missing():
                raise SystemExit(f"{rel}: {missing()} frames could not be rendered (exit code {code}, see {log.parent})")
        if total:
            with open(vdir / "render_log.jsonl", "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"mode": "parallel", "workers": n, "frames": total, "wall_s": round(time.time() - t0, 1)}) + "\n")
            print(f"{vdir.name}: rendered in {(time.time() - t0) / 60:.1f} min after the scene was ready", flush=True)
    finally:                                                            # Ctrl+C or an error: leave no Blender behind
        for q in procs:
            if q.poll() is None:
                q.terminate()
                q.wait()
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--workers", type=int)
    ap.add_argument("--shots", type=lambda s: [int(x) for x in s.split(",")])
    a = ap.parse_args()
    (ROOT / "tmp").mkdir(exist_ok=True)
    render(a.folder.replace("\\", "/").rstrip("/"), ROOT / "tmp" / f"make_{Path(a.folder).name}.log", a.workers, a.shots)
