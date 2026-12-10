"""Word timing from the real voice: faster-whisper (small, already cached in D:\\hf-cache\\hub) transcribes each
beat with word timestamps, and the script's own words are matched to the recognised ones, so captions and
cuts follow what was actually said. Runs on the CPU (int8) so it never competes with a GPU job, offline.

Usage: python tools/align.py videos/<topic>      (prints script words with aligned times per beat)
Library: align_words(wav_path, script_words) -> [(start, end), ...] in seconds, one per script word,
         or None when too few words match (caller falls back to the length-based estimate).
"""
from __future__ import annotations

import difflib
import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_CACHE", r"D:\hf-cache\hub")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
MODEL = "small"
MIN_MATCH = 0.6          # share of script words that must match a recognised word
_model = None


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(MODEL, device="cpu", compute_type="int8")
    return _model


def recognise(wav: Path, prompt: str = "") -> list[tuple[str, float, float]]:
    segs, _ = _get_model().transcribe(str(wav), language="en", word_timestamps=True, beam_size=5,
                                      initial_prompt=prompt or None, vad_filter=False)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def align_words(wav: Path, script_words: list[str]) -> list[tuple[float, float]] | None:
    rec = recognise(wav, " ".join(script_words))
    if not rec:
        return None
    a, b = [norm(w) for w in script_words], [norm(w) for w, _, _ in rec]
    times: list[tuple[float, float] | None] = [None] * len(a)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            _, s, e = rec[blk.b + k]
            times[blk.a + k] = (s, e)
    matched = sum(t is not None for t in times)
    if matched < MIN_MATCH * len(a):
        return None
    # Unmatched words (numbers spelled differently, mis-hearings): share the gap between matched neighbours.
    i = 0
    while i < len(times):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        lo = times[i - 1][1] if i > 0 else (rec[0][1] if j == len(times) else max(0.0, times[j][0] - 0.3 * (j - i)))
        hi = times[j][0] if j < len(times) else max(lo + 0.3 * (j - i), rec[-1][2])
        step = (hi - lo) / (j - i)
        for k in range(i, j):
            times[k] = (lo + step * (k - i), lo + step * (k - i + 1))
        i = j
    # Keep times monotonic.
    out, t_prev = [], 0.0
    for s, e in times:
        s = max(s, t_prev)
        e = max(e, s + 0.01)
        out.append((round(s, 3), round(e, 3)))
        t_prev = s
    return out


if __name__ == "__main__":
    vdir = Path(__file__).resolve().parents[1] / sys.argv[1]
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    for b in script["beats"]:
        words = [w for s in b["shots"] for w in s["text"].split()]
        t = align_words(vdir / "audio" / f"beat{b['index']}.wav", words)
        print(f"beat {b['index']}: " + ("NO ALIGNMENT" if t is None else
              " ".join(f"{w}@{s:.2f}" for w, (s, _) in zip(words, t))))
