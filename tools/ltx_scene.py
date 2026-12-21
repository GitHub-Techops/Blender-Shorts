"""LTX-only multi-shot clips in the house style (config/ltx_style.json: Zack Snyder inspired 3D animation, the exact
settings of renders/tests/ltx_snyder/snyder_seed7.mp4). User, 2026-12-21.

videos/<topic>/dialogue.json: "setting", "characters" {key: {look, voice}}, "clips" [{n, shots [...], lines
[{speaker, line}], audio}]. Each clip = one text-to-video LTX-2.5 run, 193 frames (~8 s), seed 7. The prompt follows the
seed-7 pattern: style + setting + characters + "Shot one: ... A hard cut transitions to shot two: ..." with every line
quoted inside the first shot (from the current one on) that names its speaker, + "Audio: ..., no music."

    python tools/ltx_scene.py <topic> <clip> [<clip> ...] [--seed 7] [--prompt-only]
        -> videos/<topic>/ltx/clipNN_seedS.mp4 (+ .txt prompt), clipNN_check.json (whisper: lines heard)
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ltx_i2v as L  # noqa: E402

ROOT = L.ROOT
STYLE = json.loads((ROOT / "config" / "ltx_style.json").read_text(encoding="utf-8"))


def prompt_for(d, clip):
    chars = d["characters"]
    shots = list(clip["shots"])
    at = 0
    for ln in clip["lines"]:
        key = ln["speaker"]
        if "shot" in ln:                           # explicit: line spoken in shot N (0-based)
            at = ln["shot"]
        for i in ([] if "shot" in ln else range(at, len(shots))):
            if key in shots[i].lower():
                at = i
                break
        else:
            if "shot" not in ln:
                at = len(shots) - 1
        verb = "says" if not shots[at].rstrip().endswith('"') else "answers"
        shots[at] = (shots[at].rstrip(". ") + f"; the {key} {verb} in {chars[key]['voice']}: \"{ln['line']}\"")
    looks = " ".join(f"{c['look'][0].upper()}{c['look'][1:]}." for c in chars.values())
    return (f"{STYLE['style']} {clip.get('setting', d['setting'])} {looks} " + " ".join(s if s.endswith(('.', '"')) else s + "." for s in shots)
            + f" Audio: {clip.get('audio', 'the voices')}, no music.")


def workflow(prompt, frames, seed, fight=True, start_image=None, strength=0.9):
    """start_image (a file name in ComfyUI/input): image-to-video from it (a chained clip); else text-to-video."""
    wf = L.workflow(prompt, start_image or "x.png", frames, seed, strength)
    neg = STYLE["negative"] + (", " + STYLE["extra_negative_for_fights"] if fight else "")
    wf["7"]["inputs"]["text"] = neg
    if start_image:
        return wf
    for k in ("30", "32", "33", "34"):            # text-to-video, like the seed-7 reference
        wf.pop(k)
    wf["11"]["inputs"]["video_latent"] = ["9", 0]
    wf["19"]["inputs"]["video_latent"] = ["18", 0]
    return wf


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("'", "").replace("-", " ")).split()


def check(mp4, clip):
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(mp4), language="en", word_timestamps=True)
    words = [w for s in segs for w in s.words]
    heard = " ".join(w.word.strip() for w in words)
    want = " ".join(ln["line"] for ln in clip["lines"])
    return {"want": want, "heard": heard,
            "match": round(difflib.SequenceMatcher(None, norm(want), norm(heard)).ratio(), 3),
            "speech": [round(words[0].start, 2), round(words[-1].end, 2)] if words else None}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic")
    ap.add_argument("clips", type=int, nargs="+")
    ap.add_argument("--seed", type=int, default=STYLE["seed"])
    ap.add_argument("--prompt-only", action="store_true")
    a = ap.parse_args()
    L.W, L.H = STYLE["width"], STYLE["height"]
    vdir = ROOT / "videos" / a.topic
    d = json.loads((vdir / "dialogue.json").read_text(encoding="utf-8"))
    out = vdir / "ltx"
    out.mkdir(exist_ok=True)
    if not a.prompt_only:
        L.ensure_comfy()
    for n in a.clips:
        clip = next(c for c in d["clips"] if c["n"] == n)
        prompt = prompt_for(d, clip)
        if a.prompt_only:
            print(f"--- clip {n}\n{prompt}\n")
            continue
        mp4 = out / f"clip{n:02}_seed{a.seed}.mp4"
        L.free()                                   # unload before every clip (32 GB RAM, see ltx_style.json)
        t0 = time.time()
        mp4.write_bytes(L.run(workflow(prompt, STYLE["clip_frames"], a.seed)))
        dt = time.time() - t0
        (out / f"clip{n:02}_seed{a.seed}.txt").write_text(f"seed {a.seed} frames {STYLE['clip_frames']}\n{prompt}\n",
                                                          encoding="utf-8")
        L.free()
        c = check(mp4, clip)
        c["seconds"] = round(dt)
        (out / f"clip{n:02}_check.json").write_text(json.dumps(c, indent=1), encoding="utf-8")
        print(f"clip {n}: {dt:.0f} s, match {c['match']}, speech {c['speech']}\n  heard: {c['heard']}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
