"""LTX-only dialogue clips (user, 2026-12-21: "use ltx 2.5 voices", option 1).

Every clip of videos/<topic>/dialogue.json is made by LTX-2.5 with its own voice and lip sync. Voices stay close by
(a) one fixed voice description per character and (b) several seeds per line: each take is transcribed (faster-whisper)
and pitch-measured, and the take whose words match and whose median pitch is nearest the character's reference wins.
The first accepted take of a character sets its reference pitch (ltx/voices.json).

    python tools/ltx_dialogue.py <topic> <clip> [<clip> ...] [--seeds 11 12] [--start img.png | --start-from N]
        -> videos/<topic>/ltx/clipNN_seedS.mp4 (+ .txt prompt), clipNN_takes.json, clipNN.mp4 (chosen take)

--start          image-to-video from that picture (keeps faces between clips)
--start-from N   image-to-video from the last frame of clip N's chosen take
GPU: ComfyUI only (Blender and VoxCPM idle). Reuses the LTX-2.5 workflow of tools/ltx_i2v.py.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ltx_i2v as L  # noqa: E402

ROOT = L.ROOT
WORDS_PER_S = 2.6          # LTX speech pace measured on the quicksand tests (13 words in 4.7 s, ~2.8/s)
PAD_S = 1.2                # breath before + after the line
NEGATIVE = ("cartoon, animation, pixar style, 3d render, plastic skin, video game, ugly, text, watermark, subtitles, "
            "distorted faces, morphing, extra fingers, scene cut, camera shake, music, background music, singing, "
            "hands in fire, burns")


def frames_for(line):
    sec = len(line.split()) / WORDS_PER_S + PAD_S
    return L.clip_frames(max(73, round(sec * L.FPS)))       # >= 3 s


def prompt_for(d, clip):
    who = d["characters"][clip["speaker"]]
    others = [f"{k.capitalize()} is {v['look']}." for k, v in d["characters"].items()]
    return (f"{d['look']} {' '.join(others)} "
            f"{clip['shot']} Everyone stays at least a step away from the pot and their hands never go near the flames. "
            f"{clip['speaker'].capitalize()} says: \"{clip['line']}\" "
            f"{who['voice']} Only {clip['speaker'].capitalize()} speaks, the line is said once, clearly and completely. "
            f"Audio: only the voice and soft backyard ambience, birds, no music. Smooth slow camera, the same two "
            f"people and clothes throughout.")


def workflow(prompt, image_name, frames, seed, strength=0.85):
    wf = L.workflow(prompt, image_name or "x.png", frames, seed, strength)
    wf["7"]["inputs"]["text"] = NEGATIVE
    if not image_name:                       # text-to-video: drop the first-frame conditioning
        for k in ("30", "32", "33", "34"):
            wf.pop(k)
        wf["11"]["inputs"]["video_latent"] = ["9", 0]
        wf["19"]["inputs"]["video_latent"] = ["18", 0]
    return wf


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("'", "")).split()


def measure(mp4, line, work):
    import numpy as np
    import soundfile as sf
    import librosa
    from faster_whisper import WhisperModel
    wav = work / (mp4.stem + ".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    global _WM
    if "_WM" not in globals():
        _WM = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = _WM.transcribe(str(wav), word_timestamps=True, language="en")
    words = [w for s in segs for w in s.words]
    heard = " ".join(w.word.strip() for w in words)
    want, got = norm(line), norm(heard)
    import difflib
    match = difflib.SequenceMatcher(None, want, got).ratio()
    y, sr = sf.read(str(wav))
    f0, _, _ = librosa.pyin(y, fmin=70, fmax=400, sr=sr)
    f = f0[~np.isnan(f0)]
    return {"heard": heard, "match": round(match, 3), "pitch": round(float(np.median(f)), 1) if len(f) else None,
            "start": round(words[0].start, 2) if words else None, "end": round(words[-1].end, 2) if words else None}


def cuts(mp4, thresh=0.15):
    """Times of hard cuts inside a take (LTX sometimes cuts mid-clip): ffmpeg scene score above thresh."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(mp4), "-vf", f"select='gt(scene,{thresh})',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    return [round(float(x), 2) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic")
    ap.add_argument("clips", type=int, nargs="+")
    ap.add_argument("--seeds", type=int, nargs="+", default=[11, 12])
    ap.add_argument("--start", type=Path)
    ap.add_argument("--start-from", type=int)
    ap.add_argument("--strength", type=float, default=0.85)
    a = ap.parse_args()
    vdir = ROOT / "videos" / a.topic
    d = json.loads((vdir / "dialogue.json").read_text(encoding="utf-8"))
    out = vdir / "ltx"
    out.mkdir(exist_ok=True)
    vpath = out / "voices.json"
    voices = json.loads(vpath.read_text()) if vpath.exists() else {}
    L.ensure_comfy()
    # Unload before EVERY take: keeping the 14 GB text encoder cached next to the 12.6 GB model filled the 32 GB RAM,
    # Windows paged to disk and a step took 28 s instead of 3.8 s (2026-12-21).
    for n in a.clips:
        clip = next(c for c in d["clips"] if c["n"] == n)
        frames = frames_for(clip["line"])
        prompt = prompt_for(d, clip)
        image = None
        start = a.start
        if a.start_from:
            start = out / f"clip{a.start_from:02}_last.png"
        if start:
            image = f"bshorts_{a.topic}_clip{n:02}_start.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(start), "-vf",
                            f"scale={L.W}:{L.H}:force_original_aspect_ratio=increase,crop={L.W}:{L.H}",
                            str(L.COMFY_ROOT / "input" / image)], check=True)
        takes = []
        for seed in a.seeds:
            mp4 = out / f"clip{n:02}_seed{seed}.mp4"
            if not mp4.exists():
                L.free()
                t0 = time.time()
                data = L.run(workflow(prompt, image, frames, seed, a.strength))
                mp4.write_bytes(data)
                (out / f"clip{n:02}_seed{seed}.txt").write_text(
                    f"seed {seed} frames {frames} start {start}\n{prompt}\n", encoding="utf-8")
                print(f"clip {n} seed {seed}: {frames} frames, {time.time() - t0:.0f} s", flush=True)
            m = measure(mp4, clip["line"], out)
            m["seed"] = seed
            m["cuts"] = cuts(mp4)
            takes.append(m)
            print(f"  seed {seed}: match {m['match']} pitch {m['pitch']} cuts {m['cuts']} heard: {m['heard']}", flush=True)
        ref = voices.get(clip["speaker"])
        ok = [t for t in takes if t["match"] >= 0.9 and not t["cuts"]] or [t for t in takes if not t["cuts"]] or takes

        def score(t):
            return (-(t["match"] >= 0.9), abs((t["pitch"] or 0) - ref) if ref else -t["match"])
        best = sorted(ok, key=score)[0]
        if not ref and best["pitch"]:
            voices[clip["speaker"]] = best["pitch"]
            vpath.write_text(json.dumps(voices, indent=1))
        (out / f"clip{n:02}_takes.json").write_text(json.dumps({"line": clip["line"], "speaker": clip["speaker"],
                                                                "ref_pitch": voices.get(clip["speaker"]),
                                                                "chosen": best["seed"], "takes": takes}, indent=1))
        shutil.copyfile(out / f"clip{n:02}_seed{best['seed']}.mp4", out / f"clip{n:02}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.1", "-i", str(out / f"clip{n:02}.mp4"),
                        "-frames:v", "1", "-update", "1", str(out / f"clip{n:02}_last.png")], check=True)
        print(f"clip {n}: chose seed {best['seed']} (match {best['match']}, pitch {best['pitch']}, "
              f"{clip['speaker']} ref {voices.get(clip['speaker'])})", flush=True)
    L.free()
    return 0


if __name__ == "__main__":
    sys.exit(main())
