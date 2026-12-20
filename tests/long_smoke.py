"""Plumbing test for long videos: a 2-chapter episode with stand-in audio and 'smoke' frames (never shown as a video).

Run: python tests/long_smoke.py [--keep]
Creates longs/zz_smoke and scripts/shots/zz_smoke_ch0N.py, runs init -> timeline -> render -> assemble -> QC -> join,
checks the result (1920x1080, chapter times, subtitles, sync) and removes what it created. --keep leaves it for a look.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_long as ml  # noqa: E402  (sets BS_FORMAT=long)

EP = "zz_smoke"
EDIR = ROOT / "longs" / EP
MODS = [ROOT / "scripts" / "shots" / f"{EP}_ch{i:02}.py" for i in (1, 2)]
WORLD = '''from lib import outdoor, people


def build_world(w, quality):
    outdoor.build("park", seed=7)
    people.load("nathan", location=(0, 0, 0))
    people.load("sophia", location=(1.0, 0.6, 0), rot_z=-0.3)
    w.anchor("man", (0, 0, 0.95), 0.95)
    w.anchor("woman", (1.0, 0.6, 0.9), 0.9)
'''
BEAT = ("{} of this test chapter goes on for a little while.\n> humour: test\n> see: a man in a park\n\n"
        "Here is the second beat.\n> humour: serious\n> see: a woman in a park")


def main():
    if EDIR.exists():
        raise SystemExit(f"{EDIR} already exists (an earlier --keep run?): delete it first")
    EDIR.mkdir(parents=True)
    (EDIR / "episode.json").write_text(json.dumps({
        "youtube_title": "Long Smoke Test ⚡", "target_seconds": [5, 60], "world_set": "park",
        "roster": {"male": "nathan", "female": "sophia"}}), encoding="utf-8")
    (EDIR / "research.md").write_text("test\n")
    (EDIR / "script.md").write_text("# notes\n\nignored\n\n" + "\n\n".join(
        f"## Part {x}\n\n{BEAT.format(x)}" for x in ("One", "Two")) + "\n", encoding="utf-8")
    for m in MODS:
        m.write_text(WORLD)
    ml.RULES.update(chapters=[1, 14], min_chapter_seconds=1)
    ml.init(EP)
    ds = ml.chapters(EP)
    for d in ds:
        p = d / "script.json"
        s = json.loads(p.read_text(encoding="utf-8"))
        for b, t in zip(s["beats"], ("man", "woman")):
            b["shots"][0]["world_cam"] = {"target": t, "size": 0.8, "end_size": 0.9, "dir": [0.2, -1, 0.1], "in": "glide"}
        p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
        (d / "audio").mkdir()
        voice = {}
        for b in s["beats"]:
            sec = len(b["narration"].split()) / 3.6
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"sine=f=220:d={sec}:r=48000", "-ac", "1",
                            str(d / "audio" / f"beat{b['index']}.wav")], check=True)
            voice[str(b["index"])] = {"key": "test", "seconds": sec}
        (d / "audio" / "voice.json").write_text(json.dumps(voice))
        subprocess.run([sys.executable, "tools/timeline.py", ml.rel(d), "--estimate"], cwd=ROOT, check=True)
    ml.validate(ds)
    (ROOT / "tmp").mkdir(exist_ok=True)
    log = ROOT / "tmp" / "long_smoke.log"
    import qc
    for d in ds:
        ml.run([ml.BLENDER, "-b", "--python", "scripts/render_shots.py", "--", ml.rel(d), "--profile", "smoke"], log)
        ml.run([sys.executable, "tools/assemble.py", ml.rel(d), "--no-thumb"], log)
        assert qc.run(d), f"QC failed for {d.name}"
    ml.join(EP)
    ml.status(EP)
    info = qc.probe(EDIR / "Long Smoke Test ⚡.mp4")
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (1920, 1080)
    total = sum(json.loads((d / "timeline.json").read_text())["total_seconds"] for d in ds)
    assert abs(float(info["format"]["duration"]) - total) < 0.2, (info["format"]["duration"], total)
    up, srt = (EDIR / "upload.txt").read_text(encoding="utf-8"), (EDIR / "subtitles.srt").read_text(encoding="utf-8")
    assert "0:00 Part One" in up and "Part Two" in up and srt.count("-->") >= 4
    print(up, srt, sep="\n---\n")
    print("long_smoke: all checks passed")


ok = False
try:
    main()
    ok = True
finally:
    if "--keep" not in sys.argv:
        for m in MODS:
            m.unlink(missing_ok=True)
        if ok:                                             # a failed run stays for a look
            shutil.rmtree(EDIR)
