"""Generate LTX clips of a topic with automatic checks and seed retries (user, 2026-12-21: "after generating each scene
check and validate ... adjust the settings/seeds").

For each clip: seed 7 (house style) first, then the next seeds in SEEDS, until a take passes:
  - whisper match of the lines >= MATCH
  - speech ends before the clip ends
  - median pitch of each line fits its speaker's sex (voices.json-free: male < 185 Hz, female > 165 Hz;
    sex from dialogue.json characters[*].sex)
Every take is kept (clipNN_seedS.mp4 + .txt, a 16-frame strip clipNN_seedS.png); clipNN_takes.json scores them and
names the pick (the passing take, else the best score). Visual checks are done by eye on the strips afterwards.

    python tools/ltx_auto.py <topic> [<clip> ...] [--tries 3]
"""
from __future__ import annotations

import argparse
import difflib
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ltx_i2v as L  # noqa: E402
import ltx_scene as S  # noqa: E402

SEEDS = [7, 21, 11, 3, 42, 99]
MATCH = 0.85
RANGE = {"male": (60, 185), "female": (165, 400)}


def pitch(wav, t0, t1):
    import librosa
    import numpy as np
    y, sr = librosa.load(str(wav), sr=16000, offset=max(0, t0 - 0.05), duration=max(0.2, t1 - t0 + 0.1))
    f0, vf, _ = librosa.pyin(y, fmin=60, fmax=500, sr=sr)
    f = f0[vf] if vf is not None else f0
    f = f[~np.isnan(f)]
    return float(np.median(f)) if len(f) > 5 else None


def score(mp4, clip, chars):
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(mp4), language="en", word_timestamps=True)
    words = [w for s in segs for w in s.words]
    # heard tokens with their word times
    ht = [(t, w.start, w.end) for w in words for t in S.norm(w.word)]
    want_lines = [S.norm(ln["line"]) for ln in clip["lines"]]
    want = [t for wl in want_lines for t in wl]
    owner = [i for i, wl in enumerate(want_lines) for _ in wl]
    sm = difflib.SequenceMatcher(None, want, [h[0] for h in ht])
    match = round(sm.ratio(), 3)
    spans = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            i = owner[a + k]
            st, en = ht[b + k][1], ht[b + k][2]
            s0, s1 = spans.get(i, (st, en))
            spans[i] = (min(s0, st), max(s1, en))
    wav = mp4.with_suffix(".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    lines, ok_pitch = [], True
    for i, ln in enumerate(clip["lines"]):
        sex = chars[ln["speaker"]].get("sex")
        hz = pitch(wav, *spans[i]) if i in spans else None
        good = bool(hz is not None and (sex is None or RANGE[sex][0] <= hz <= RANGE[sex][1]))
        ok_pitch &= good
        lines.append({"speaker": ln["speaker"], "span": [round(x, 2) for x in spans.get(i, (0, 0))],
                      "hz": round(hz) if hz else None, "pitch_ok": good})
    wav.unlink()
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(mp4)], capture_output=True, text=True).stdout)
    end_ok = bool(words) and words[-1].end < dur - 0.1
    passed = match >= MATCH and ok_pitch and end_ok
    return {"heard": " ".join(w.word.strip() for w in words), "match": match, "lines": lines,
            "end_ok": bool(end_ok), "pass": bool(passed),
            "score": round(match + 0.15 * sum(x["pitch_ok"] for x in lines) / max(1, len(lines)) + 0.05 * end_ok, 3)}


def strip(mp4, png):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf",
                    "select='not(mod(n\\,12))',scale=176:320,tile=16x1", "-frames:v", "1", str(png)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("clips", type=int, nargs="*")
    ap.add_argument("--tries", type=int, default=3)
    ap.add_argument("--seeds", type=int, nargs="*", help="override the seed order")
    a = ap.parse_args()
    L.W, L.H = S.STYLE["width"], S.STYLE["height"]
    vdir = L.ROOT / "videos" / a.topic
    d = json.loads((vdir / "dialogue.json").read_text(encoding="utf-8"))
    out = vdir / "ltx"
    out.mkdir(exist_ok=True)
    L.ensure_comfy()
    for clip in d["clips"]:
        n = clip["n"]
        if a.clips and n not in a.clips:
            continue
        tj = out / f"clip{n:02}_takes.json"
        takes = json.loads(tj.read_text()) if tj.exists() else {}
        prompt = S.prompt_for(d, clip)
        tried = 0
        for seed in (a.seeds or SEEDS):
            if any(t["pass"] and not t.get("rejected") for t in takes.values()) or tried >= a.tries:
                break
            if str(seed) in takes:
                continue
            tried += 1
            mp4 = out / f"clip{n:02}_seed{seed}.mp4"
            dt = None
            if not mp4.exists():                   # a take made before a crash is scored, not made again
                start = None
                if clip.get("chain"):                  # start on the previous clip's picked take's last frame
                    pp = out / f"clip{n - 1:02}_pick.txt"
                    prev = out / f"clip{n - 1:02}_seed{pp.read_text().strip() if pp.exists() else 7}.mp4"
                    start = f"bshorts_{a.topic}_clip{n:02}_start.png"
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.1", "-i", str(prev), "-frames:v", "1",
                                    "-update", "1", str(L.COMFY_ROOT / "input" / start)], check=True)
                L.free()
                t0 = time.time()
                mp4.write_bytes(L.run(S.workflow(prompt, S.STYLE["clip_frames"], seed, start_image=start)))
                dt = round(time.time() - t0)
                L.free()
            (out / f"clip{n:02}_seed{seed}.txt").write_text(f"seed {seed}\n{prompt}\n", encoding="utf-8")
            strip(mp4, out / f"clip{n:02}_seed{seed}.png")
            r = score(mp4, clip, d["characters"])
            r["seconds"] = dt
            takes[str(seed)] = r
            best = max(takes, key=lambda s: (takes[s]["pass"], takes[s]["score"]))
            tj.write_text(json.dumps(takes, indent=1), encoding="utf-8")
            print(f"clip {n} seed {seed}: {dt} s match {r['match']} pass {r['pass']} "
                  f"{[(x['speaker'], x['hz']) for x in r['lines']]}\n  heard: {r['heard']}", flush=True)
        if takes:
            best = max(takes, key=lambda s: (not takes[s].get("rejected"), takes[s]["pass"], takes[s]["score"]))
            print(f"clip {n}: pick seed {best}", flush=True)
            (out / f"clip{n:02}_pick.txt").write_text(best)
    return 0


if __name__ == "__main__":
    sys.exit(main())
