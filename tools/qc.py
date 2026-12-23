"""Technical QC of a finished video + a contact sheet from the FINAL file (full-quality frames) + metrics.

Usage: python tools/qc.py videos/<topic>
Writes videos/<topic>/qc.json, contact_sheet.png, metrics.json. Prints one line per check; a line ending in
'<--' needs a look. Exit code 1 when a hard check fails (wrong size/fps, no audio, decode errors, missing file).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))
from lib import config  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
STYLE = config.style()
OUT = config.output()
SAFE = (60, 260, 1020, 1500) if OUT["height"] > OUT["width"] else (96, 54, 1824, 1026)          # x0, y0, x1, y1 of the caption/overlay safe area (style_profile captions)
LONG_SILENCE = 1.2                    # seconds of near-silence inside narration worth a look


def _run(args):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", creationflags=NOWIN)


def probe(video: Path) -> dict:
    p = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", video])
    return json.loads(p.stdout)


def edge_bars(video, dur: float) -> list[str]:
    """A dark strip along an edge in most of 5 sampled frames (a colour conversion once blacked out the last 8 columns)."""
    import numpy as np
    hits = {"left": 0, "right": 0, "top": 0, "bottom": 0}
    for i in range(5):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{dur * (i + .5) / 5:.2f}", "-i", str(video), "-frames:v", "1", "-f", "image2pipe",
                            "-c:v", "ppm", "-"], capture_output=True).stdout
        w, h = map(int, r.split(b"\n", 2)[1].split()); a = np.frombuffer(r[-w * h * 3:], np.uint8).reshape(h, w, 3).mean(2)
        for k, b in {"left": a, "right": a[:, ::-1], "top": a.T, "bottom": a[::-1].T}.items():
            hits[k] += bool(b[:, :4].mean() < 14 and b[:, 20:28].mean() > 30)
    return [k for k, n in hits.items() if n >= 3]


def checks(vdir: Path) -> tuple[list[dict], dict]:
    from assemble import video_file
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    tl = json.loads((vdir / "timeline.json").read_text(encoding="utf-8"))
    video = video_file(vdir, script)
    res = []

    def add(name, ok, detail, hard=False):
        res.append({"check": name, "ok": bool(ok), "hard": hard, "detail": detail})

    if not video.exists():
        add("file", False, f"{video.name} missing", hard=True)
        return res, {}
    info = probe(video)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    num, den = map(int, v["r_frame_rate"].split("/"))
    fps = num / den
    add("resolution", (v["width"], v["height"]) == (OUT["width"], OUT["height"]), f"{v['width']}x{v['height']}", True)
    add("frame rate", abs(fps - OUT["fps"]) < 0.01, f"{fps:g} fps", True)
    add("video codec", v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p", f"{v['codec_name']} {v.get('pix_fmt')}", True)
    add("audio stream", a is not None and a["codec_name"] in ("alac",) and int(a["sample_rate"]) == 48000 and a["channels"] == 2,
        "none" if a is None else f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']} ch", True)
    tail = STYLE.get("thumbnail_tail", {}).get("seconds", 0) if (vdir / "thumbnail.jpg").exists() else 0
    add("duration", abs(dur - tl["total_seconds"] - tail) < 0.15,
        f"{dur:.2f} s (voice {tl['total_seconds']:.2f} s" + (f" + {tail:g} s thumbnail tail)" if tail else ")"))
    lo, hi = script.get("target_seconds", OUT["target_seconds"])
    add("target length", lo - 0.5 <= dur <= hi + 0.5, f"{dur:.1f} s (target {lo}-{hi} s; videos before 2026-12-10 were shorter)")

    p = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", video, "-af", "ebur128=peak=true,silencedetect=n=-45dB:d="
              f"{LONG_SILENCE}", "-vf", "blackdetect=d=0.3:pic_th=0.95", "-f", "null", "-"])
    summ = p.stderr.split("Summary:")[-1]
    lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summ).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summ).group(1))
    target = STYLE["audio"]["lufs"]
    add("loudness", abs(lufs - target) <= 1, f"{lufs:.1f} LUFS (target {target})")
    add("true peak / clipping", tp <= STYLE["audio"]["true_peak"] + 0.5, f"{tp:.1f} dBTP (limit {STYLE['audio']['true_peak']})")
    sil = [(float(s), float(d)) for s, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", p.stderr)]
    inner = [f"{e - d:.1f}-{e:.1f}s" for e, d in sil if e - d > 0.3 and e < dur - 0.3]
    add("long silences", not inner, "none" if not inner else ", ".join(inner))
    blacks = re.findall(r"black_start:([\d.]+)", p.stderr)
    add("black frames", not blacks, "none" if not blacks else f"at {blacks}")
    bars = edge_bars(video, dur)
    add("black edges", not bars, "none" if not bars else ", ".join(bars))

    d = _run(["ffmpeg", "-v", "error", "-i", video, "-f", "null", "-"])
    errs = [ln for ln in d.stderr.splitlines() if ln.strip()]
    add("decode", not errs, "clean" if not errs else f"{len(errs)} errors: {errs[0][:120]}", True)

    fr_dir = vdir / config.frames_dir(vdir)
    missing = []
    for s in tl["shots"]:
        have = len(list((fr_dir / f"shot{s['shot']:02}").glob("f_*.png"))) if fr_dir.exists() else 0
        if have < s["frames"]:
            missing.append(f"shot {s['shot']} {have}/{s['frames']}")
    add("rendered frames", not missing, "all present" if not missing else "; ".join(missing))

    ass = vdir / "work" / "captions.ass"
    if ass.exists():
        add("captions safe area", *caption_check(ass))
    audit = vdir / "work" / "sound_audit.json"
    if script.get("sound") and audit.exists():
        q = json.loads(audit.read_text())
        add("effects audible", q["heard"] >= .85 * q["cues"], f"{q['heard']}/{q['cues']} within -15..+5 dB of the voice" + (f"; check {', '.join(q['bad'][:4])}" if q["bad"] else ""))
    add("research notes", (vdir / "research.md").exists(),
        "research.md present" if (vdir / "research.md").exists() else "no research.md (sources for the claims)")
    add("size", video.stat().st_size < 256e6, f"{video.stat().st_size / 1e6:.0f} MB")
    return res, {"video": video, "duration": dur, "timeline": tl}


def caption_check(ass: Path) -> tuple[bool, str]:
    """Every caption must fit inside the safe area at the caption font size."""
    from PIL import ImageFont
    cap = STYLE["captions"]
    font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Montserrat-ExtraBold.ttf"), cap["size"])
    bad = []
    for line in ass.read_text(encoding="utf-8").splitlines():
        m = re.match(r"Dialogue: \d+,[^,]*,[^,]*,Clean,[^,]*,\d+,\d+,\d+,[^,]*,(.*)", line)
        if not m:
            continue
        pos = re.search(r"\\pos\((\d+),(\d+)\)", m.group(1))
        text = re.sub(r"\{[^}]*\}", "", m.group(1))
        w = font.getlength(text) + 2 * cap["outline"]
        x, y = (int(pos.group(1)), int(pos.group(2))) if pos else (OUT["width"] // 2, cap["y"])
        if x - w / 2 < SAFE[0] or x + w / 2 > SAFE[2] or not SAFE[1] <= y <= SAFE[3]:
            bad.append(f"'{text}' ({w:.0f} px)")
    return (not bad), ("all inside" if not bad else f"{len(bad)} outside: " + ", ".join(bad[:4]))


def contact_sheet(vdir: Path, video: Path, tl: dict) -> Path:
    """Start / middle / end of every shot, taken from the finished video (graded, captioned, full quality)."""
    from PIL import Image, ImageDraw, ImageFont
    tmp = vdir / "work" / "sheet"
    tmp.mkdir(parents=True, exist_ok=True)
    tw, th = (270, 480) if OUT["height"] > OUT["width"] else (480, 270)
    tiles = []
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(video)], capture_output=True, text=True).stdout.strip() or 1e9)
    for s in tl["shots"]:
        row = []
        for k, t in enumerate((s["start"] + 0.05, (s["start"] + s["end"]) / 2, s["end"] - 0.06)):
            t = min(t, dur - 0.15)                 # a seek within the last frames returns nothing
            out = tmp / f"s{s['shot']:02}_{k}.png"
            _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", out])
            row.append(Image.open(out).convert("RGB").resize((tw, th), Image.LANCZOS))
        tiles.append((s, row))
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (3 * tw + 16), rows * (th + 34)), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Montserrat-ExtraBold.ttf"), 20)
    for i, (s, row) in enumerate(tiles):
        x0, y0 = (i % cols) * (3 * tw + 16), (i // cols) * (th + 34)
        for k, im in enumerate(row):
            sheet.paste(im, (x0 + k * tw, y0 + 30))
        d.text((x0 + 4, y0 + 4), f"{s['shot']} ({s['start']:.1f}s): {s['text'][:60]}", fill=(255, 230, 90), font=font)
    path = vdir / "contact_sheet.png"
    sheet.save(path)
    return path


def metrics(vdir: Path) -> dict:
    """Production numbers for Phase 5 decisions: render/build time per shot, re-renders, asset reuse."""
    m = json.loads((vdir / "metrics.json").read_text()) if (vdir / "metrics.json").exists() else {}
    log = vdir / "render_log.jsonl"
    recs = [json.loads(x) for x in log.read_text().splitlines() if x.strip()] if log.exists() else []
    final = [r for r in recs if r.get("mode", "final") in ("final", "world")]
    per_shot = {}
    for r in final:
        per_shot.setdefault(r["shot"], []).append(r)
    runs = [r for r in recs if r.get("mode") == "parallel"]        # several Blenders at once: count the real time
    seconds = sum(r["wall_s"] for r in runs) + sum(r["render_s"] for r in final if not r.get("worker"))
    shot_len = {s["shot"]: s["frames"] for s in json.loads((vdir / "timeline.json").read_text(encoding="utf-8"))["shots"]}
    m["render"] = {
        "final_minutes": round(seconds / 60, 1),
        "build_minutes": round(sum(r.get("build_s", 0) for r in final) / 60, 1),
        "frames": sum(r["frames"] for r in final),
        "s_per_frame": round(seconds / max(1, sum(r["frames"] for r in final)), 2),
        "rerendered_shots": sorted(k for k, v in per_shot.items()
                                   if sum(r["frames"] for r in v) > shot_len.get(k, 0)),
    }
    used = json.loads((vdir / "assets_used.json").read_text()) if (vdir / "assets_used.json").exists() else {}
    mine = {a for v in used.values() for a in v}
    earlier = set()
    for other in (ROOT / "videos").iterdir():
        f = other / "assets_used.json"
        if other != vdir and f.exists() and f.stat().st_mtime < (vdir / "assets_used.json").stat().st_mtime:
            earlier |= {a for v in json.loads(f.read_text()).values() for a in v}
    m["assets"] = {"used": sorted(mine), "reused": sorted(mine & earlier), "new": sorted(mine - earlier)}
    (vdir / "metrics.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    return m


def run(vdir: Path) -> bool:
    res, ctx = checks(vdir)
    for r in res:
        flag = "" if r["ok"] else ("  <-- FAIL" if r["hard"] else "  <--")
        print(f"  {r['check']:22} {r['detail']}{flag}")
    if ctx:
        print("  contact sheet:", contact_sheet(vdir, ctx["video"], ctx["timeline"]).name)
    m = metrics(vdir)
    print(f"  render: {m['render']['final_minutes']} min, {m['render']['s_per_frame']} s/frame, "
          f"re-rendered shots {m['render']['rerendered_shots']}; assets new {len(m['assets']['new'])}, "
          f"reused {len(m['assets']['reused'])}")
    (vdir / "qc.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return all(r["ok"] for r in res if r["hard"])


if __name__ == "__main__":
    ok = run((ROOT / sys.argv[1]).resolve())
    sys.exit(0 if ok else 1)
