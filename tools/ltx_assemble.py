"""Assemble an LTX dialogue Short (user, 2026-12-21): the picked take of every clip (ltx/clipNN_pick.txt from
tools/ltx_auto.py, else seed 7) joined with hard cuts, upscaled 704x1280 -> 1080x1920 (lanczos), captions from
whisper word times (config captions, the same writer as tools/assemble.py), loudness to config audio.lufs / true_peak,
a 1 s thumbnail card at the end (a picked frame + big Impact text), ALAC audio in .mp4, then the Veyra lead-in copy and
upload.txt (altered or synthetic content = Yes, the LTX licence asks for disclosure).

    python tools/ltx_assemble.py <topic> [--thumb CLIP:SECONDS] [--thumb-text "PLAY DEAD?"]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import assemble as A  # noqa: E402

CFG = json.loads((ROOT / "config" / "style_profile.json").read_text(encoding="utf-8"))
AUD = CFG["audio"]


def dark_runs(mp4, rel=0.6, max_len=24):
    """[(first, last)] frame runs much darker than the clip's median (LTX fade-ins and cut dips)."""
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf",
                          "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
                         capture_output=True, text=True).stdout
    y = [float(l.split("=")[1]) for l in out.splitlines() if "YAVG=" in l]
    med = sorted(y)[len(y) // 2]
    lead = 0                                       # a fade-in: frames from 0 still below 85 % of the median
    while lead < 12 and y[lead] < 0.85 * med:
        lead += 1
    runs, a = ([(0, lead - 1)] if lead else []), None
    y = [med] * lead + y[lead:]
    for k, v in enumerate(y + [med]):
        if v < rel * med and a is None:
            a = k
        elif v >= rel * med and a is not None:
            if k - a <= max_len and k < len(y):
                runs.append((a, k - 1))
            a = None
    return runs


def lead_in_s():
    import lead_in
    return f"{lead_in.seconds():g}"


def ff(args, cwd):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True, cwd=cwd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--thumb", default=None, help="clip:seconds of the thumbnail frame")
    ap.add_argument("--thumb-text", default=None)
    a = ap.parse_args()
    vdir = ROOT / "videos" / a.topic
    d = json.loads((vdir / "dialogue.json").read_text(encoding="utf-8"))
    ltx, work = vdir / "ltx", vdir / "work"
    work.mkdir(exist_ok=True)
    clips = []
    for c in d["clips"]:
        pick = ltx / f"clip{c['n']:02}_pick.txt"
        seed = pick.read_text().strip() if pick.exists() else "7"
        clips.append(ltx / f"clip{c['n']:02}_seed{seed}.mp4")
    print("clips:", [p.name for p in clips])

    # 1. join (hard cuts) at the native size
    # LTX renders a "hard cut" as a ~0.4 s dip to black and often fades in from black: every dark run (luma below 60 %
    # of the clip median) is filled by holding the nearest bright frame (first half: the frame before, second half: the
    # frame after; a leading fade: the first bright frame). The audio is untouched, so no word is lost or shifted.
    ins = [x for p in clips for x in ("-i", str(p))]
    pre, report = "", {}
    for i, p in enumerate(clips):
        runs = dark_runs(p)
        report[p.name] = runs
        segs, cur, pad_start = [], 0, 0
        for ra, rb in runs:
            n = rb - ra + 1
            if ra == 0:
                pad_start, cur = n, rb + 1
                continue
            h1 = n // 2
            segs.append([cur, ra - 1, pad_start, h1])
            cur, pad_start = rb + 1, n - h1
        segs.append([cur, None, pad_start, 0])
        pre += f"[{i}:v]split={len(segs)}" + "".join(f"[s{i}_{j}]" for j in range(len(segs))) + ";"
        for j, (sa, sb, ps, pe) in enumerate(segs):
            end = f":end_frame={sb + 1}" if sb is not None else ""
            pre += (f"[s{i}_{j}]trim=start_frame={sa}{end},setpts=PTS-STARTPTS,"
                    f"tpad=start={ps}:stop={pe}:start_mode=clone:stop_mode=clone[t{i}_{j}];")
        pre += "".join(f"[t{i}_{j}]" for j in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,fps=24[v{i}];"
        pre += f"[{i}:a]anull[a{i}];"
    print("dark runs filled:", report)
    fc = pre + "".join(f"[v{i}][a{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=1[v][a]"
    ff([*ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "10", "-preset", "fast",
        "-c:a", "pcm_s24le", "joined.mov"], work)
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                  str(work / "joined.mov")], capture_output=True, text=True).stdout)

    # 2. caption words: whisper on the joined audio, spelled like the script
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    script_words = " ".join(ln["line"] for c in d["clips"] for ln in c["lines"])
    segs, _ = m.transcribe(str(work / "joined.mov"), language="en", word_timestamps=True, initial_prompt=script_words)
    ends, acc = [], 0.0
    for c in d["clips"]:
        acc += 193 / 24
        ends.append(acc)
    words = []
    for s in segs:
        for w in s.words:
            beat = int(sum(float(w.start) >= e for e in ends))  # one caption group never spans a clip cut
            words.append({"word": w.word.strip(), "start": float(w.start), "end": float(w.end), "beat": beat})
    (work / "words.json").write_text(json.dumps(words, indent=1), encoding="utf-8")
    A.captions(words, work / "captions.ass", total=total)

    # 3. thumbnail card (last 1 s)
    tclip, tsec = (a.thumb or "1:4").split(":")
    tsrc = clips[int(tclip) - 1]
    text = (a.thumb_text or d.get("thumb_text") or "").upper()
    ff(["-ss", tsec, "-i", str(tsrc), "-frames:v", "1", "-vf", "scale=1080:1920:flags=lanczos", "thumb_raw.png"], work)
    draw = ""
    if text:
        lines = text.split("|")
        y0 = 300
        draw = ",".join(f"drawtext=fontfile='C\\:/Windows/Fonts/impact.ttf':text='{t}':fontsize=170:fontcolor="
                        f"{'yellow' if i == 0 else 'white'}:borderw=12:bordercolor=black:x=(w-text_w)/2:y={y0 + i * 190}"
                        for i, t in enumerate(lines))
    ff(["-i", "thumb_raw.png", "-vf", draw or "null", "-q:v", "2", "thumbnail.jpg"], work)
    (vdir / "thumbnail.jpg").write_bytes((work / "thumbnail.jpg").read_bytes())

    # 4. final: upscale + captions, thumbnail second, loudness, ALAC
    fonts = os.path.relpath(ROOT / "assets" / "fonts", work).replace("\\", "/")
    fc = (f"[0:v]scale=1080:1920:flags=lanczos,setsar=1,fps=24,subtitles=captions.ass:fontsdir={fonts},format=yuv420p[m];"
          f"[1:v]scale=1080:1920,setsar=1,fps=24,format=yuv420p,trim=duration=1[t];"
          f"[0:a]loudnorm=I={AUD['lufs']}:TP={AUD['true_peak']}:LRA={AUD['lra']},aresample=48000[ma];"
          f"anullsrc=r=48000:cl=stereo,atrim=duration=1[ta];[m][ma][t][ta]concat=n=2:v=1:a=1[v][a]")
    ff(["-i", "joined.mov", "-loop", "1", "-t", "1", "-i", "thumbnail.jpg", "-filter_complex", fc, "-map", "[v]",
        "-map", "[a]", "-c:v", "libx264", "-crf", str(CFG["encode"]["crf"]), "-preset", CFG["encode"]["preset"],
        "-profile:v", "high", "-r", "24", "-c:a", "alac", "-sample_fmt", "s32p", "-ar", "48000",
        "-movflags", "+faststart", "final.mp4"], work)
    title = d["youtube_title"]
    dst = A.video_file(vdir, d)                     # title minus characters Windows forbids
    for old in (dst, dst.with_name(f"{dst.stem} ({lead_in_s()}s lead-in for Veyra).mp4")):
        old.unlink(missing_ok=True)
    (work / "final.mp4").replace(dst)
    import lead_in
    lead_in.make(vdir, dst)
    (vdir / "upload.txt").write_text(
        f"FILE\n{dst.name}\n\nTITLE\n{title}\n\nDESCRIPTION\n(empty)\n\nTAGS\n(none)\n\n"
        f"ALTERED OR SYNTHETIC CONTENT\nYes (made with the LTX-2.5 video model; its licence asks that AI-made output is "
        f"disclosed)\n\nTHUMBNAIL\n{vdir / 'thumbnail.jpg'}\n(also the last 1 s of the video: pick it in the mobile app's "
        f"frame picker)\n", encoding="utf-8")
    print("done:", dst)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
