"""Measure a reference Short's editing rhythm: cuts, camera motion per frame, narration timing.

Usage: python tools/reference_analysis.py <video.mp4> [out_dir]
Writes <out_dir>/analysis.json (+ frames/ every 0.5 s and sheet_*.png contact sheets) and prints a summary.
For learning pacing and camera grammar only: never copy a reference's shots, characters or wording.

Per frame (at 270x480): mean abs difference to the previous frame (cut detector) and global motion from dense
optical flow: pan (median flow x/y, % of frame width per frame) and zoom (median radial flow: + = push in).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np


def analyse(path: Path, out: Path):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    W, H = 270, 480
    ys, xs = np.mgrid[0:H, 0:W]
    rx, ry = xs - W / 2, ys - H / 2
    rn = np.sqrt(rx ** 2 + ry ** 2) + 1e-6
    prev, rows, i = None, [], 0
    (out / "frames").mkdir(parents=True, exist_ok=True)
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(fr, (W, H)), cv2.COLOR_BGR2GRAY)
        t = i / fps
        if i % round(fps / 2) == 0:
            cv2.imwrite(str(out / "frames" / f"t{t:05.1f}.jpg"), cv2.resize(fr, (270, 480)))
        if prev is not None:
            diff = float(np.mean(cv2.absdiff(g, prev)))
            fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 3, 21, 3, 5, 1.1, 0)
            fx, fy = fl[..., 0], fl[..., 1]
            pan_x, pan_y = float(np.median(fx)), float(np.median(fy))
            radial = (fx - pan_x) * rx / rn + (fy - pan_y) * ry / rn
            zoom = float(np.median(radial))
            mag = float(np.median(np.sqrt(fx ** 2 + fy ** 2)))
            rows.append({"f": i, "t": round(t, 3), "diff": round(diff, 2), "pan_x": round(pan_x / W * 100, 3),
                         "pan_y": round(pan_y / W * 100, 3), "zoom": round(zoom / W * 100, 3),
                         "flow": round(mag / W * 100, 3)})
        prev, i = g, i + 1
    return fps, rows


def cuts(rows, k=4.0):
    d = np.array([r["diff"] for r in rows])
    med = np.median(d) + 1e-6
    out = []
    for j, r in enumerate(rows):
        lo, hi = max(0, j - 6), min(len(rows), j + 7)
        local = np.median(d[lo:hi])
        if r["diff"] > max(12, k * local, 3 * med) and (not out or r["t"] - out[-1] > 0.25):
            out.append(r["t"])
    return out


def words(path: Path):
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(path), word_timestamps=True, language="en")
    return [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]


def sheets(out: Path, per=24, cols=8):
    from PIL import Image, ImageDraw
    fs = sorted((out / "frames").glob("t*.jpg"))
    for k in range(0, len(fs), per):
        part = fs[k:k + per]
        rows_n = (len(part) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 190, rows_n * 350), "black")
        for j, f in enumerate(part):
            im = Image.open(f).resize((180, 320))
            x, y = (j % cols) * 190, (j // cols) * 350
            sheet.paste(im, (x, y + 22))
            ImageDraw.Draw(sheet).text((x + 4, y + 4), f.stem[1:] + " s", fill="yellow")
        sheet.save(out / f"sheet_{k // per + 1}.png")


def main():
    path = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else path.with_suffix("")
    out.mkdir(parents=True, exist_ok=True)
    fps, rows = analyse(path, out)
    cs = cuts(rows)
    ws = words(path)
    dur = rows[-1]["t"]
    bounds = [0.0] + cs + [dur]
    shots = []
    for a, b in zip(bounds, bounds[1:]):
        rs = [r for r in rows if a < r["t"] < b and r["t"] - a > 0.07]
        if not rs:
            continue
        flow = np.array([r["flow"] for r in rs])
        zoom = np.array([r["zoom"] for r in rs])
        panx = np.array([r["pan_x"] for r in rs])
        pany = np.array([r["pan_y"] for r in rs])
        still = float(np.mean(flow < 0.05))
        text = " ".join(w["w"] for w in ws if a <= (w["s"] + w["e"]) / 2 < b)
        shots.append({"start": round(a, 2), "end": round(b, 2), "len": round(b - a, 2),
                      "mean_flow_pct": round(float(flow.mean()), 3), "max_flow_pct": round(float(flow.max()), 3),
                      "zoom_pct": round(float(zoom.mean()), 3), "pan_x_pct": round(float(panx.mean()), 3),
                      "pan_y_pct": round(float(pany.mean()), 3), "still_share": round(still, 2), "words": text})
    json.dump({"fps": fps, "duration": dur, "cuts": cs, "shots": shots, "words": ws, "frames": rows},
              open(out / "analysis.json", "w"), indent=1)
    sheets(out)
    nw = len(ws)
    print(f"duration {dur:.1f} s, {len(cs)} cuts -> {len(shots)} shots, mean shot {dur / max(1, len(shots)):.2f} s, "
          f"{nw} words ({nw / dur:.2f} w/s), first word at {ws[0]['s'] if ws else '?'} s")
    for s in shots:
        kind = ("hold" if s["mean_flow_pct"] < 0.05 else
                "push-in" if s["zoom_pct"] > 0.02 else "pull-out" if s["zoom_pct"] < -0.02 else
                "pan" if abs(s["pan_x_pct"]) > abs(s["pan_y_pct"]) else "tilt")
        print(f"{s['start']:5.2f}-{s['end']:5.2f} ({s['len']:4.2f}s) {kind:8} flow {s['mean_flow_pct']:.2f}%/f "
              f"zoom {s['zoom_pct']:+.3f} pan {s['pan_x_pct']:+.2f},{s['pan_y_pct']:+.2f} still {s['still_share']:.0%} | "
              f"{s['words'][:70]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
