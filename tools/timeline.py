"""Shot timeline from the voiced sentences: where each shot starts/ends and how many frames it needs.

Usage: python tools/timeline.py videos/<topic> [--estimate] [--recut]  -> writes videos/<topic>/timeline.json
Word timing: tools/align.py (faster-whisper on the real voice, cached in audio/align.json per voiced line).
Fallback (--estimate, or when alignment fails): words spread over the speech by length, with extra time after
commas and full stops. Safety: if the video already has rendered frames, the existing shot cuts are kept and
only the word times (captions, effects) are updated, unless --recut is given.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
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


def aligned(vdir: Path, index: int, key: str, words: list[str]):
    """Aligned word times for one beat, cached in audio/align.json by the voiced line's key."""
    cache_path = vdir / "audio" / "align.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    c = cache.get(str(index))
    if c and c["key"] == key and len(c["times"]) == len(words):
        return [tuple(x) for x in c["times"]]
    import align
    times = align.align_words(vdir / "audio" / f"beat{index}.wav", words)
    if times:
        cache[str(index)] = {"key": key, "times": times}
        cache_path.write_text(json.dumps(cache, indent=1))
    return times


def has_renders(vdir: Path) -> bool:
    fr = vdir / json.loads((vdir / "script.json").read_text(encoding="utf-8")).get("frames_dir", "frames")
    return fr.exists() and any(fr.glob("shot*/f_*.png"))


def main(video_dir: str) -> None:
    vdir = ROOT / video_dir
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    voice = json.loads((vdir / "audio" / "voice.json").read_text())
    t0, shots, words_out, n, sources = 0.0, [], [], 0, {}
    for b in script["beats"]:
        dur = voice[str(b["index"])]["seconds"]
        texts = [s["text"] for s in b["shots"]]
        words = [w for t in texts for w in t.split()]
        times, src = None, "estimate"
        if "--estimate" not in sys.argv:
            v = voice[str(b["index"])]
            key = v["key"] + (f"@{v['tempo']}" if "tempo" in v else "")     # re-timed takes align again
            times = aligned(vdir, b["index"], key, words)
            src = "aligned" if times else "estimate (alignment failed)"
        if times is None:
            times = word_times(words, HEAD_PAD, dur - TAIL_PAD)
        sources[b["index"]] = src
        i = 0
        for k, s in enumerate(b["shots"]):
            cnt = len(s["text"].split())
            start = 0.0 if k == 0 else times[i][0]
            end = dur + b.get("pause_after", 0) if k == len(texts) - 1 else times[i + cnt][0]
            n += 1
            shots.append({"shot": n, "beat": b["index"], "text": s["text"], "start": round(t0 + start, 3),
                          "end": round(t0 + end, 3)})
            i += cnt
        for w, (a, e) in zip(words, times):
            words_out.append({"word": w, "start": round(t0 + a, 3), "end": round(t0 + e, 3), "beat": b["index"]})
        t0 += dur + b.get("pause_after", 0)               # silence after the line: the shot runs on, the action lands
    # Frames: cut on whole frames, from the cumulative timeline so nothing drifts.
    for s in shots:
        s["frame_start"] = round(s["start"] * FPS)
        s["frame_end"] = round(s["end"] * FPS)
        s["frames"] = s["frame_end"] - s["frame_start"]
    old_path = vdir / "timeline.json"
    if old_path.exists() and has_renders(vdir) and "--recut" not in sys.argv:
        old = json.loads(old_path.read_text(encoding="utf-8"))
        if [(s["shot"], s["frames"]) for s in old["shots"]] != [(s["shot"], s["frames"]) for s in shots]:
            print("NOTE: rendered frames exist, so the old shot cuts are kept (only word times updated). "
                  "Use --recut to re-cut (those shots must then be re-rendered).")
        shots = old["shots"]
    out = {"fps": FPS, "total_seconds": round(t0, 3), "total_frames": round(t0 * FPS), "shots": shots,
           "words": words_out, "word_timing": {str(k): v for k, v in sources.items()}}
    (vdir / "timeline.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    for s in shots:
        print(f"shot {s['shot']:2}  {s['start']:6.2f}-{s['end']:6.2f}s  {s['frames']:3} fr  {s['text']}")
    print(f"total {t0:.2f}s, {out['total_frames']} frames")


if __name__ == "__main__":
    main(sys.argv[1])
