"""Shot timeline from the voiced sentences: where each shot starts/ends and how many frames it needs.

Usage: python tools/timeline.py videos/knuckles   -> writes videos/<topic>/timeline.json
Word timing has no forced aligner: words are spread over each sentence's speech by length, with extra
time after commas and full stops (good enough for cuts and captions).
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from lib import config  # noqa: E402
FPS = config.output()["fps"]
HEAD_PAD, TAIL_PAD = 0.05, 0.1          # must match tools/voice.py clean_voice


def word_times(words, start, end):
    def weight(w):
        core = len(re.sub(r"[^A-Za-z0-9]", "", w)) + 2.0
        return core + (4.0 if re.search(r"[.!?]$", w) else 2.5 if re.search(r"[,;:]$", w) else 0.0)
    ws = [weight(w) for w in words]
    total = sum(ws) or 1.0
    t, out = start, []
    for w in ws:
        d = (end - start) * w / total
        out.append((t, t + d))
        t += d
    return out


def main(video_dir: str) -> None:
    vdir = ROOT / video_dir
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    voice = json.loads((vdir / "audio" / "voice.json").read_text())
    t0, shots, words_out, n = 0.0, [], [], 0
    for b in script["beats"]:
        dur = voice[str(b["index"])]["seconds"]
        texts = [s["text"] for s in b["shots"]]
        words = [w for t in texts for w in t.split()]
        times = word_times(words, HEAD_PAD, dur - TAIL_PAD)
        i = 0
        for k, s in enumerate(b["shots"]):
            cnt = len(s["text"].split())
            start = 0.0 if k == 0 else times[i][0]
            end = dur if k == len(texts) - 1 else times[i + cnt][0]
            n += 1
            shots.append({"shot": n, "beat": b["index"], "text": s["text"], "start": round(t0 + start, 3),
                          "end": round(t0 + end, 3)})
            i += cnt
        for w, (a, e) in zip(words, times):
            words_out.append({"word": w, "start": round(t0 + a, 3), "end": round(t0 + e, 3), "beat": b["index"]})
        t0 += dur
    # Frames: cut on whole frames, from the cumulative timeline so nothing drifts.
    for s in shots:
        s["frame_start"] = round(s["start"] * FPS)
        s["frame_end"] = round(s["end"] * FPS)
        s["frames"] = s["frame_end"] - s["frame_start"]
    out = {"fps": FPS, "total_seconds": round(t0, 3), "total_frames": round(t0 * FPS), "shots": shots,
           "words": words_out}
    (vdir / "timeline.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    for s in shots:
        print(f"shot {s['shot']:2}  {s['start']:6.2f}-{s['end']:6.2f}s  {s['frames']:3} fr  {s['text']}")
    print(f"total {t0:.2f}s, {out['total_frames']} frames")


if __name__ == "__main__":
    main(sys.argv[1])
