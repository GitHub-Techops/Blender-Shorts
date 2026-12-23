"""python three/render.py <topic> [--jobs 4] [--n 48] [--shots 1,2]: all frames -> videos/<topic>/frames_three/shotNN/f_%04d.png.
Several Chrome pages share one queue of frame blocks (one page alone leaves the GPU half idle). Existing frames are kept unless --force."""
import argparse, json, subprocess, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import serve, shot
def main():
    a = argparse.ArgumentParser(); a.add_argument("topic"); a.add_argument("--jobs", type=int, default=4); a.add_argument("--n", type=int, default=48); a.add_argument("--shots"); a.add_argument("--force", action="store_true"); a.add_argument("--limit", type=int); a = a.parse_args()
    base = f"videos/{a.topic}/frames_three"; tl = json.loads((serve.ROOT / f"videos/{a.topic}/timeline.json").read_text(encoding="utf8"))["shots"]
    want = set(map(int, a.shots.split(","))) if a.shots else None; todo = []
    for i, s in enumerate(tl, 1):
        if want and i not in want: continue
        (serve.ROOT / base / f"shot{i:02}").mkdir(parents=True, exist_ok=True)
        for f in range(1, s["frames"] + 1):
            n = f"{base}/shot{i:02}/f_{f:04}.png"
            if a.force or not (serve.ROOT / n).exists(): todo.append((i, f, n))
    if a.limit: todo = todo[:: max(1, len(todo) // a.limit)]
    blocks = [todo[i:i + 6] for i in range(0, len(todo), 6)]; lock = threading.Lock(); errs = []; done = [0]; gpu = []; stop = threading.Event(); srv, port = serve.start(); t0 = time.time(); first = []
    def watch():
        while not stop.wait(1):
            r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split(",")
            if first: gpu.append((int(r[0]), int(r[1])))
    def work():
        try:
            with sync_playwright() as p:
                b, g = shot.page(p, port, a.topic); first.append(time.time())
                while True:
                    with lock:
                        if not blocks or errs: break
                        bl = blocks.pop(0)
                    for i, f, n in bl: g.evaluate(f"frame({i},{f},'{n}',{a.n})"); done[0] += 1
                b.close()
        except Exception as e: errs.append(str(e)[:600])
    threading.Thread(target=watch, daemon=True).start(); ts = [threading.Thread(target=work) for _ in range(a.jobs)]; [t.start() for t in ts]; [t.join() for t in ts]; stop.set(); dt = time.time() - t0
    print(f"{done[0]}/{len(todo)} frames, {a.jobs} pages, {dt:.1f} s in all, {done[0] / max(.1, time.time() - min(first or [t0])):.2f} frames/s; GPU {sum(x for x, _ in gpu) / max(1, len(gpu)):.0f} % average, VRAM peak {max([m for _, m in gpu] or [0])} MB")
    if errs: sys.exit("FAILED: " + errs[0])
if __name__ == "__main__": main()
