"""Long videos (16:9, 8+ min): an episode is a row of chapters, each one built like a Short.

longs/<episode>/script.md      the story, approved by the user; the ONLY place narration is written
              /episode.json    title, target_seconds, roster, world set
              /research.md     every claim and its source
              /<episode>_chNN/ one chapter = a normal video folder (script.json, timeline, frames, blend, ...)
              /"<YouTube title>.mp4", subtitles.srt, upload.txt (with YouTube chapter times), thumbnail.jpg
scripts/shots/<episode>_chNN.py  build_world() of a chapter (share the set: scripts/shots/<episode>_set.py)

  python tools/make_long.py check  <episode>            story checks + length estimate, no files written
  python tools/make_long.py init   <episode>            script.md -> chapter script.json files (shots you already
                                                        planned are kept for every beat whose narration is unchanged)
  python tools/make_long.py voice  <episode>            all chapters in one model load, then timelines
  python tools/make_long.py plan   <episode>            longs/<episode>/plan.py (cameras + sounds) -> script.json shots
  python tools/make_long.py final  <episode> [NN ...]   render + assemble + QC the chapters (all, or only these)
  python tools/make_long.py join   <episode>            chapters -> one video, subtitles.srt, upload.txt, Veyra copy
  python tools/make_long.py status <episode>            what is done per chapter

script.md: "## Chapter title", then one paragraph per beat, each followed by "> humour: ..." and "> see: ...".
Check single shots with render_shots.py -- longs/<episode>/<episode>_chNN <shot> --check, as for a Short.
Every stage is resumable. One GPU job at a time.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

os.environ["BS_FORMAT"] = "long"                       # this process and every stage it starts
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
from make import BLENDER, run  # noqa: E402

RULES = json.loads((ROOT / "config" / "narration_style_long.json").read_text(encoding="utf-8"))["check"]


def load(ep: str) -> tuple[Path, dict]:
    edir = ROOT / "longs" / ep
    return edir, json.loads((edir / "episode.json").read_text(encoding="utf-8"))


def parse(edir: Path) -> list[dict]:
    """script.md -> [{"title", "beats": [{"narration", "humour", "see"}]}]"""
    chapters = []
    for block in re.split(r"\n\s*\n", (edir / "script.md").read_text(encoding="utf-8")):
        for line in block.strip().splitlines():
            line = line.strip()
            if line.startswith("## "):
                chapters.append({"title": line[3:].strip(), "beats": []})
            elif line.startswith("# ") or not chapters or not line:
                continue                                  # everything above the first chapter is notes
            elif line.startswith(">"):
                key, _, val = line[1:].strip().partition(":")
                if key.strip() not in ("humour", "see") or not chapters[-1]["beats"]:
                    raise SystemExit(f"script.md: cannot read line '{line}'")
                chapters[-1]["beats"][-1][key.strip()] = val.strip()
            else:
                beats = chapters[-1]["beats"]
                if beats and not {"humour", "see"} & beats[-1].keys():
                    beats[-1]["narration"] += " " + line   # a wrapped paragraph
                else:
                    beats.append({"narration": line})
    return chapters


def cid(ep: str, i: int) -> str:
    return f"{ep}_ch{i:02}"


def words(beats) -> int:
    return sum(len(b["narration"].split()) for b in beats)


def clock(s: float) -> str:
    return f"{int(s) // 60}:{int(s) % 60:02}"


def check(ep: str) -> list[dict]:
    edir, e = load(ep)
    chs, errs = parse(edir), []
    wps, t = RULES["words_per_second"], 0.0
    lo, hi = RULES["chapters"]
    if not lo <= len(chs) <= hi:
        errs.append(f"{len(chs)} chapters (want {lo}-{hi})")
    for i, c in enumerate(chs, 1):
        n = words(c["beats"])
        print(f"  {clock(t):>5}  ch{i:02} {c['title']:<34} {n:4} words  ~{n / wps:3.0f} s")
        t += n / wps
        if n / wps < RULES["min_chapter_seconds"]:
            errs.append(f"ch{i:02}: under {RULES['min_chapter_seconds']} s")
        for k, b in enumerate(c["beats"]):
            for key in ("humour", "see"):
                if not b.get(key):
                    errs.append(f"ch{i:02} beat {k}: no '> {key}:' line")
            if len(b["narration"].split()) > RULES["max_beat_words"]:
                errs.append(f"ch{i:02} beat {k}: over {RULES['max_beat_words']} words, split it")
            for s in re.split(r"(?<=[.?!])\s+", b["narration"]):
                if len(s.split()) > RULES["max_sentence_words"]:
                    errs.append(f"ch{i:02} beat {k}: long sentence ({len(s.split())} words): {s[:60]}...")
    if chs and words(chs[0]["beats"]) > RULES["opening_words_max"]:
        errs.append(f"opening is {words(chs[0]['beats'])} words (max {RULES['opening_words_max']})")
    beats = [b for c in chs for b in c["beats"]]
    share = sum(b.get("humour") == "serious" for b in beats) / max(1, len(beats))
    if share > RULES["max_serious_share"]:
        errs.append(f"{share:.0%} of the beats are serious (max {RULES['max_serious_share']:.0%})")
    lo, hi = e["target_seconds"]
    if not lo <= t <= hi:
        errs.append(f"about {t:.0f} s at {wps} words/s (target {lo}-{hi} s)")
    if not (edir / "research.md").exists():
        errs.append("research.md missing")
    print(f"  {clock(t):>5}  total: {words(beats)} words, {len(beats)} beats, {share:.0%} serious")
    for x in errs:
        print("  ERROR", x)
    if errs:
        raise SystemExit(1)
    return chs


def init(ep: str) -> None:
    edir, e = load(ep)
    for i, c in enumerate(check(ep), 1):
        d = edir / cid(ep, i)
        p = d / "script.json"
        old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        kept = {b["narration"]: b["shots"] for b in old.get("beats", [])}
        sec = words(c["beats"]) / RULES["words_per_second"]
        new = {**old, "youtube_title": f"ch{i:02} {c['title']}", "target_seconds": [round(sec * 0.85), round(sec * 1.15)],
               "roster": e["roster"], "world": old.get("world", {"set": e["world_set"]}),
               "beats": [{"index": k, "humour": b["humour"], "narration": b["narration"],
                          "shots": kept.get(b["narration"], [{"text": b["narration"], "visual_prompt": b["see"]}])}
                         for k, b in enumerate(c["beats"])]}
        d.mkdir(exist_ok=True)
        p.write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")
        if not (d / "research.md").exists():
            (d / "research.md").write_text("See ../research.md (one file for the whole episode).\n", encoding="utf-8")
    print("chapters written; next: plan each chapter's shots (world_cam, sfx) in its script.json")


def plan(ep: str) -> None:
    """plan.py: PLAN = {chapter: [shot per beat, ...]}, each shot a dict of world_cam / sfx / ... fields."""
    import runpy
    edir, _ = load(ep)
    pl = runpy.run_path(str(edir / "plan.py"))["PLAN"]
    for d in chapters(ep, set(pl)):
        p = d / "script.json"
        s = json.loads(p.read_text(encoding="utf-8"))
        shots = pl[int(d.name[-2:])]
        if len(shots) != len(s["beats"]):
            raise SystemExit(f"{d.name}: {len(s['beats'])} beats but {len(shots)} planned shots")
        for b, q in zip(s["beats"], shots):
            b["shots"] = [{"text": b["narration"], "visual_prompt": b["shots"][0].get("visual_prompt", ""), **q}]
        new = json.dumps(s, indent=1, ensure_ascii=False)
        if new != p.read_text(encoding="utf-8"):        # an unchanged file keeps its time stamp
            p.write_text(new, encoding="utf-8")
    print(f"planned chapters: {sorted(pl)}")


def chapters(ep: str, only=()) -> list[Path]:
    edir, _ = load(ep)
    ds = sorted(p.parent for p in edir.glob(f"{ep}_ch*/script.json"))
    if not ds:
        raise SystemExit(f"{ep}: no chapters yet, run init first")
    return [d for d in ds if not only or int(d.name[-2:]) in only]


def rel(d: Path) -> str:
    return d.relative_to(ROOT).as_posix()


def video(d: Path) -> Path:
    from assemble import video_file
    return video_file(d)


def fresh(d: Path) -> bool:
    """The chapter's video is newer than everything it is made from."""
    v = video(d)
    src = [d / "script.json", d / "timeline.json", d / "sfx.json", ROOT / "config" / "format_long.json",
           *d.glob("audio/beat*.wav"), *d.glob("frames/shot*/f_*.png")]
    return v.exists() and all(v.stat().st_mtime >= p.stat().st_mtime for p in src if p.exists())


def validate(ds: list[Path]) -> None:
    bad = [d.name for d in ds
           if subprocess.run([sys.executable, "tools/validate_manifest.py", rel(d)], cwd=ROOT).returncode]
    if bad:
        raise SystemExit(f"fix the script errors above first: {', '.join(bad)}")


def final(ep: str, only) -> None:
    import qc
    ds, failed = chapters(ep, only), []
    validate(ds)
    for d in ds:
        log, t0 = ROOT / "tmp" / f"make_{d.name}.log", time.time()
        run([BLENDER, "-b", "--python", "scripts/render_shots.py", "--", rel(d)], log)
        if not fresh(d):
            run([sys.executable, "tools/assemble.py", rel(d), "--no-thumb"], log)
        print(f"{d.name}: ready in {(time.time() - t0) / 60:.1f} min", flush=True)
        if not qc.run(d):
            failed.append(d.name)
    if failed:
        raise SystemExit(f"QC failed: {', '.join(failed)}")


def srt_time(s: float) -> str:
    ms = round(s * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def subtitles(tls: list[tuple[float, dict]]) -> str:
    """Two-line-free SRT: up to 42 characters per cue, broken at punctuation when it can be."""
    cues = []
    for off, tl in tls:
        cur = []
        for w in tl["words"]:
            if cur and (w["beat"] != cur[-1]["beat"] or len(" ".join(x["word"] for x in cur + [w])) > 42):
                cues.append((off, cur))
                cur = []
            cur.append(w)
            if re.search(r"[.!?]$", w["word"]):
                cues.append((off, cur))
                cur = []
        if cur:
            cues.append((off, cur))
    out = []
    for k, (off, c) in enumerate(cues):
        a, b = off + c[0]["start"], off + c[-1]["end"] + 0.3
        if k + 1 < len(cues):
            b = min(b, cues[k + 1][0] + cues[k + 1][1][0]["start"])
        out.append(f"{k + 1}\n{srt_time(a)} --> {srt_time(b)}\n{' '.join(x['word'] for x in c)}\n")
    return "\n".join(out)


def join(ep: str) -> None:
    import lead_in
    from assemble import ff, video_file
    from credits import credit_lines
    from qc import probe
    edir, e = load(ep)
    ds = chapters(ep)
    stale = [d.name for d in ds if not fresh(d)]
    if stale:
        raise SystemExit(f"run final first, out of date: {', '.join(stale)}")
    work = edir / "joined"
    work.mkdir(exist_ok=True)
    off, marks, tls, credits = 0.0, [], [], []
    for d in ds:
        title = json.loads((d / "script.json").read_text(encoding="utf-8"))["youtube_title"].split(" ", 1)[1]
        marks.append(f"{clock(off)} {title}")
        tl = json.loads((d / "timeline.json").read_text(encoding="utf-8"))
        tls.append((off, tl))
        credits += [c for c in credit_lines(d, [s["shot"] for s in tl["shots"]]) if c not in credits]
        off += float(probe(video(d))["format"]["duration"])
    # chapters share one encode setting, so the picture is copied; the audio is joined as samples (no gaps)
    (work / "list.txt").write_text("".join(f"file '{video(d).as_posix()}'\n" for d in ds), encoding="utf-8")
    ins = sum((["-i", video(d)] for d in ds), [])
    af = "".join(f"[{i + 1}:a]" for i in range(len(ds))) + f"concat=n={len(ds)}:v=0:a=1[a]"
    ff(["-f", "concat", "-safe", "0", "-i", "list.txt", *ins, "-filter_complex", af, "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "alac", "-sample_fmt", "s32p", "-ar", "48000", "-movflags", "+faststart",
        "final.mp4"], cwd=work)
    out = video_file(edir, e)
    os.replace(work / "final.mp4", out)
    (edir / "subtitles.srt").write_text(subtitles(tls), encoding="utf-8")
    info = probe(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    drift = abs(float(v["duration"]) - float(a["duration"]))
    print(f"{out.name}: {v['width']}x{v['height']}, {clock(float(info['format']['duration']))}, "
          f"picture/sound end {drift * 1000:.0f} ms apart")
    if drift > 0.15:
        raise SystemExit("picture and sound lengths differ by more than 150 ms: check the chapters")
    desc = [e.get("description", "").strip(), "\n".join(marks), "\n".join(credits)]
    thumb = edir / "thumbnail.jpg"
    (edir / "upload.txt").write_text(
        f"FILE\n{out.name}\n\nTITLE\n{e['youtube_title']}\n\nDESCRIPTION\n" + "\n\n".join(x for x in desc if x)
        + "\n\nTAGS\n(none)\n\nSUBTITLES (English)\nsubtitles.srt\n\nTHUMBNAIL\n"
        + (str(thumb) if thumb.exists() else "MISSING: thumbnail.jpg (1280x720)") + "\n", encoding="utf-8")
    lead_in.make(edir, out) if "--no-lead-in" not in sys.argv else None
    print("subtitles.srt and upload.txt written" + ("" if thumb.exists() else "; thumbnail.jpg still missing"))


def status(ep: str) -> None:
    for d in chapters(ep):
        tl = json.loads((d / "timeline.json").read_text(encoding="utf-8")) if (d / "timeline.json").exists() else None
        need = tl["total_frames"] if tl else 0
        have = len(list(d.glob("frames/shot*/f_*.png")))
        mod = (ROOT / "scripts" / "shots" / f"{d.name}.py").exists()
        voice = f"{need / tl['fps']:.1f} s" if tl else "no"
        print(f"  {d.name}: scene code {'yes' if mod else 'no '}  voice {voice}  "
              f"frames {have}/{need or '?'}  video {'ready' if tl and fresh(d) else 'no'}")


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    stage, ep = sys.argv[1], sys.argv[2]
    (ROOT / "tmp").mkdir(exist_ok=True)
    if stage == "voice":
        ds = chapters(ep)                              # shots are planned after the voice: final validates them
        check(ep)
        run([sys.executable, "tools/voice.py", *[rel(d) for d in ds]], ROOT / "tmp" / "make_voice.log")
        status(ep)
    elif stage == "final":
        final(ep, {int(a) for a in sys.argv[3:] if a.isdigit()})
    elif stage in ("check", "init", "plan", "join", "status"):
        {"check": check, "plan": plan, "init": init, "join": join, "status": status}[stage](ep)
    else:
        raise SystemExit(f"unknown stage {stage}")


if __name__ == "__main__":
    main()
