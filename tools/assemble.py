"""Assemble a video: rendered shot frames + voice + synthesised sound effects + captions + camera finish.

Usage: python tools/assemble.py videos/<topic> [--preview]
Inputs:  script.json, timeline.json, audio/beat<N>.wav, frames/shotNN/f_####.png, sfx.json (sound cues)
Outputs: work/ (intermediates), "<YouTube title>.mp4" (the full-quality video that gets uploaded; lossless
24-bit PCM audio: user, 2026-12-11), upload.txt
All FFmpeg calls run inside the video folder so relative paths work in the subtitles filter on Windows.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _s in (sys.stdout, sys.stderr):                   # titles carry an emoji; keep prints from crashing
    _s.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(ROOT / "scripts"))
from lib import config  # noqa: E402  (config/style_profile.json)
STYLE = config.style()
W, H, FPS = (config.output()[k] for k in ("width", "height", "fps"))
AUD, CAP, FIN, ENC = STYLE["audio"], STYLE["captions"], STYLE["finish"], STYLE["encode"]
FINAL_LUFS = AUD["lufs"]
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# Final and upload encodes use x264 (quality first, user 2026-12-09); NVENC only for the quick preview.
BAD_CHARS = '<>:"/\\|?*'


def video_title(script: dict) -> str:
    """YouTube title + the script's "hashtags" (user, 2026-12-22: also in the file name, for direct upload)."""
    title = script.get("upload_title") or script["youtube_title"]
    tags = ["#" + t.strip().lstrip("#").replace(" ", "") for t in script.get("hashtags", [])]
    full = " ".join([title, *tags])
    if len(full) > 100:
        raise SystemExit(f"title + hashtags is {len(full)} characters (YouTube allows 100): {full}")
    return full


def check_hashtags(name: str, script: dict) -> None:
    """Stop early, before hours of voice or rendering, when a Short has no usable hashtags (user, 2026-12-22)."""
    tags = [t for t in script.get("hashtags", []) if t.strip().lstrip("#")]
    if len(tags) < 2:
        raise SystemExit(f'{name}: no hashtags. Add "hashtags": ["shorts", "<topic word>", "<topic word>"] to its script')
    video_title(script)                                    # stops when title + hashtags is over 100 characters


def video_file(vdir: Path, script: dict | None = None) -> Path:
    """The finished video is named exactly like its YouTube title (user, 2026-12-09), minus characters Windows
    forbids in file names. It is the full-quality file that gets uploaded (no separate upload copy)."""
    if script is None:
        script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    name = "".join(c for c in video_title(script) if c not in BAD_CHARS and ord(c) >= 32).strip().rstrip(".")
    return vdir / f"{name}.mp4"


NVENC = ["-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-profile:v", "high"]


def ff(args, cwd):
    p = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return p


# ------------------------------------------------------------------ sound effects (synthesised, original)
SFX = {
    # name: (lavfi source, filter chain, seconds)
    "pop": ("anoisesrc=d=0.09:c=white:a=0.9", "highpass=f=900,lowpass=f=6000,afade=t=out:st=0.005:d=0.08", 0.09),
    "crack": ("anoisesrc=d=0.05:c=white:a=1", "bandpass=f=2500:w=1800,afade=t=out:st=0.003:d=0.045", 0.05),
    "thump": ("sine=f=70:d=0.25", "volume=1.6,afade=t=out:st=0.02:d=0.22", 0.25),
    "whoosh": ("anoisesrc=d=0.45:c=pink:a=0.8",
               "bandpass=f=1400:w=1600,afade=t=in:d=0.2,afade=t=out:st=0.22:d=0.23,volume=0.7", 0.45),
    "suck": ("sine=f=180:d=0.4", "vibrato=f=9:d=0.4,afade=t=in:d=0.05,afade=t=out:st=0.15:d=0.25,"
             "asetrate=48000*0.7,aresample=48000", 0.4),
    "shimmer": ("sine=f=1320:d=0.9", "tremolo=f=8:d=0.5,afade=t=in:d=0.15,afade=t=out:st=0.3:d=0.6,volume=0.25", 0.9),
    "tick": ("anoisesrc=d=0.02:c=white:a=0.8", "highpass=f=3000,afade=t=out:st=0.002:d=0.018", 0.02),
    "bloop": ("sine=f=420:d=0.18", "afade=t=out:st=0.03:d=0.15,volume=0.6", 0.18),
    "splash": ("anoisesrc=d=0.7:c=pink:a=1", "highpass=f=250,lowpass=f=6000,afade=t=in:d=0.01,"
               "afade=t=out:st=0.05:d=0.65,volume=1.2", 0.7),
    "drip": ("sine=f=1150:d=0.09", "vibrato=f=30:d=0.6,afade=t=out:st=0.01:d=0.08,volume=0.5", 0.09),
    "zap": ("sine=f=1600:d=0.35", "tremolo=f=40:d=0.8,afade=t=in:d=0.02,afade=t=out:st=0.1:d=0.25,volume=0.3", 0.35),
    # video 4 (papercut)
    "swipe": ("anoisesrc=d=0.6:c=white:a=0.7", "highpass=f=2500,lowpass=f=9000,afade=t=in:d=0.12,"
              "afade=t=out:st=0.3:d=0.3,volume=0.6", 0.6),
    "sting": ("sine=f=2400:d=0.5", "vibrato=f=12:d=0.3,afade=t=in:d=0.005,afade=t=out:st=0.05:d=0.45,volume=0.35", 0.5),
    "rip": ("anoisesrc=d=0.5:c=white:a=1", "bandpass=f=1800:w=2600,tremolo=f=55:d=0.9,afade=t=in:d=0.02,"
            "afade=t=out:st=0.3:d=0.2,volume=0.9", 0.5),
    "hiss": ("anoisesrc=d=1.0:c=pink:a=0.6", "highpass=f=1800,afade=t=in:d=0.3,afade=t=out:st=0.5:d=0.5,volume=0.7", 1.0),
    "rustle": ("anoisesrc=d=0.4:c=white:a=0.6", "bandpass=f=4000:w=5000,tremolo=f=22:d=0.7,afade=t=in:d=0.04,"
               "afade=t=out:st=0.2:d=0.2,volume=0.7", 0.4),
    # video 11 (yawn, the funny style): comic cues
    "scratch": ("anoisesrc=d=0.45:c=white:a=0.9", "bandpass=f=1100:w=1400,vibrato=f=7:d=1.0,tremolo=f=26:d=0.85,"
                "afade=t=in:d=0.01,afade=t=out:st=0.25:d=0.2,volume=1.1", 0.45),
    "ding": ("sine=f=1975:d=0.9", "afade=t=in:d=0.003,afade=t=out:st=0.01:d=0.89,volume=0.35", 0.9),
    "boing": ("sine=f=200:d=0.55", "vibrato=f=11:d=1.0,afade=t=in:d=0.005,afade=t=out:st=0.05:d=0.5,"
              "asetrate=48000*1.6,aresample=48000,volume=0.6", 0.55),
    "stamp": ("anoisesrc=d=0.16:c=brown:a=1", "lowpass=f=700,afade=t=in:d=0.002,afade=t=out:st=0.01:d=0.15,volume=2.2", 0.16),
    # saw_stop (2026-12-11): a table-saw motor spinning up, and the brake firing (metal clank + low thud)
    "whir": ("anoisesrc=d=1.6:c=pink:a=0.7", "bandpass=f=1400:w=900,tremolo=f=120:d=0.35,"
             "afade=t=in:d=0.35,afade=t=out:st=1.1:d=0.5,volume=1.4", 1.6),
    "clunk": ("sine=f=95:d=0.3", "volume=1.8,afade=t=in:d=0.001,afade=t=out:st=0.01:d=0.28,"
              "aecho=0.8:0.5:12:0.5,aeval=val(0)+0.25*sin(2*PI*2150*t)*exp(-t*28)", 0.3),
    # gas_pump (2026-12-17): fuel gushing into a tank (a gurgling low noise)
    "pour": ("anoisesrc=d=2.4:c=brown:a=1", "bandpass=f=520:w=700,tremolo=f=13:d=0.45,"
             "afade=t=in:d=0.15,afade=t=out:st=1.7:d=0.7,volume=2.2", 2.4),
    # tornado (2026-12-12): a long gusting wind
    "buzz": ("aevalsrc=0.5*(2*mod(t*228+3*sin(2*PI*5*t)\\,1)-1)+0.35*(2*mod(t*241\\,1)-1):d=2.6:s=48000",
             "highpass=f=180,lowpass=f=3200,tremolo=f=11:d=0.35,afade=t=in:d=0.35,afade=t=out:st=1.8:d=0.8,volume=1.5", 2.6),
    # power_line (2026-12-17): electric arc crackle, a rubber-duck squeak
    "sizzle": ("anoisesrc=d=1.2:c=white:a=1", "highpass=f=1400,lowpass=f=9000,tremolo=f=37:d=0.95,"
               "afade=t=in:d=0.01,afade=t=out:st=0.55:d=0.65,volume=0.9", 1.2),
    "quack": ("sine=f=520:d=0.28", "vibrato=f=28:d=0.9,afade=t=in:d=0.01,afade=t=out:st=0.08:d=0.2,"
              "asetrate=48000*1.3,aresample=48000,volume=0.7", 0.28),
    "wind": ("anoisesrc=d=3.2:c=brown:a=1", "highpass=f=90,lowpass=f=1100,tremolo=f=1.7:d=0.6,"
             "afade=t=in:d=0.6,afade=t=out:st=2.2:d=1.0,volume=2.6", 3.2),
    # lightning (2026-12-20, first long video): thunder, rain, heart, monitor tone, birds, and two quiet musical beds
    "thunder": ("anoisesrc=d=4.5:c=brown:a=1", "lowpass=f=420,tremolo=f=5.3:d=0.6,afade=t=in:d=0.01,"
                "afade=t=out:st=0.5:d=4.0,volume=4", 4.5),
    "rumble": ("anoisesrc=d=3.4:c=brown:a=1", "lowpass=f=130,tremolo=f=3.1:d=0.7,afade=t=in:d=0.9,"
               "afade=t=out:st=1.6:d=1.8,volume=4", 3.4),
    "heartbeat": ("aevalsrc=sin(2*PI*58*t)*exp(-t*16)+0.8*gt(t\\,0.24)*sin(2*PI*50*(t-0.24))*exp(-(t-0.24)*18):d=0.6:s=48000",
                  "volume=1.8", 0.6),
    "flatline": ("sine=f=960:d=2.2", "afade=t=in:d=0.02,afade=t=out:st=1.4:d=0.8,volume=0.16", 2.2),
    "rain": ("anoisesrc=d=75:c=pink:a=0.7", "highpass=f=500,lowpass=f=7500,afade=t=in:d=0.6", 75),
    "birds": ("aevalsrc=0.16*sin(2*PI*(3300+700*sin(2*PI*9*t))*t)*gt(sin(2*PI*0.9*t)\\,0.72)*gt(sin(2*PI*0.21*t)\\,0.1)"
              ":d=75:s=48000", "highpass=f=1500,aecho=0.8:0.5:60:0.3,volume=0.5", 75),
    "pad_dark": ("aevalsrc=(0.3*sin(2*PI*73.4*t)+0.2*sin(2*PI*110*t)+0.14*sin(2*PI*174.6*t)+0.1*sin(2*PI*220.6*t))"
                 "*(0.75+0.25*sin(2*PI*0.09*t)):d=75:s=48000", "lowpass=f=700,afade=t=in:d=2.5,volume=0.8", 75),
    "pad_warm": ("aevalsrc=(0.26*sin(2*PI*98*t)+0.2*sin(2*PI*146.8*t)+0.15*sin(2*PI*246.9*t)+0.1*sin(2*PI*293.7*t))"
                 "*(0.75+0.25*sin(2*PI*0.11*t)):d=75:s=48000", "lowpass=f=900,afade=t=in:d=2.5,volume=0.8", 75),
}


def make_sfx(work: Path):
    sfx_dir = work / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    for name, (src, chain, dur) in SFX.items():
        out = sfx_dir / f"{name}.wav"
        if not out.exists():
            ff(["-f", "lavfi", "-i", src, "-af", f"{chain},aformat=sample_rates=48000:channel_layouts=stereo",
                "-t", f"{dur}", out], cwd=work)
    import sound_design
    sound_design.make_extra(sfx_dir)
    room = sfx_dir / "roomtone.wav"
    if not room.exists():
        ff(["-f", "lavfi", "-i", "anoisesrc=d=60:c=brown:a=0.5", "-af",
            f"lowpass=f=400,volume={AUD['room_tone_db']}dB,aformat=sample_rates=48000:channel_layouts=stereo", room], cwd=work)


def sfx_mix(vdir: Path, work: Path, cues: list[dict], total: float) -> Path:
    """Room tone under everything plus each cue {"sfx": name, "t": seconds, "gain_db": x}."""
    inputs, chains = ["-i", "sfx/roomtone.wav"], [f"[0:a]atrim=0:{total:.3f}[r0]"]
    labels = ["[r0]"]
    for i, c in enumerate(cues, 1):
        inputs += ["-i", f"sfx/{c['sfx']}.wav"]
        ms = int(round(c["t"] * 1000))
        chains.append(f"[{i}:a]volume={c.get('gain_db', 0)}dB,adelay={ms}|{ms}[c{i}]")
        labels.append(f"[c{i}]")
    fc = ";".join(chains) + ";" + "".join(labels) + \
        f"amix=inputs={len(labels)}:duration=first:normalize=0,atrim=0:{total:.3f}[a]"
    ff([*inputs, "-filter_complex", fc, "-map", "[a]", "-c:a", "pcm_f32le", "sfx_mix.wav"], cwd=work)
    return work / "sfx_mix.wav"


# ------------------------------------------------------------------ captions (genre look: small, clean)
def _t(t):
    cs = int(round(max(t, 0) * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _norm_word(w: str) -> str:
    return re.sub(r"[^\w']", "", w).lower()


def manifest_shots(script: dict) -> list[dict]:
    return [s for b in script["beats"] for s in b["shots"]]


def highlights(script: dict, tl: dict) -> list[tuple[float, float, set]]:
    """(start, end, words) windows from the manifest's caption_highlight (per shot)."""
    out = []
    for s, t in zip(manifest_shots(script), tl["shots"]):
        if s.get("caption_highlight"):
            out.append((t["start"], t["end"], {_norm_word(w) for w in s["caption_highlight"]}))
    return out


def captions(words: list[dict], path: Path, credits: list[str] = (), total: float = 0.0, highlight=()):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Clean,{CAP['font']},{CAP['size']},&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,1,{CAP['outline']},{CAP['shadow']},5,60,60,0,1
Style: Credit,{CAP['font']},30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,1.5,1,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    groups, cur = [], []
    for i, w in enumerate(words if CAP.get("enabled", True) else []):       # long videos: subtitles.srt instead
        if cur and (len(cur) >= CAP["max_words"] or len(" ".join(x["word"] for x in cur + [w])) > CAP["max_chars"] or w["beat"] != cur[-1]["beat"]):
            groups.append(cur)
            cur = []
        cur.append(w)
        # a sentence end always closes the caption ("Rude." never joins the next line, user 2026-12-23)
        if re.search(r"[.!?]$", w["word"]) or (w["word"].endswith(",") and len(cur) >= 2):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    for p, g in zip(groups, groups[1:]):                # no lone last word: "the tide comes | in." -> "the tide | comes in."
        if len(g) == 1 and len(p) >= 3 and p[-1]["beat"] == g[0]["beat"] and not re.search(r"[.!?,]$", p[-1]["word"]):
            g.insert(0, p.pop())
    ev = []
    for gi, g in enumerate(groups):
        end = g[-1]["end"] if gi == len(groups) - 1 else min(groups[gi + 1][0]["start"], g[-1]["end"] + 0.25)
        hl_colour = "\\c&H" + CAP["highlight_color"][4:] + "&"

        def word_text(x):
            w = re.sub(r"[{}\\]", "", x["word"])
            if any(a <= x["start"] < b and _norm_word(w) in ws for a, b, ws in highlight):
                return "{" + hl_colour + "}" + w + "{\\c&HFFFFFF&}"
            return w
        text = " ".join(word_text(x) for x in g).rstrip(",;:")
        ev.append(f"Dialogue: 0,{_t(g[0]['start'])},{_t(end)},Clean,,0,0,0,,{{\\an5\\pos({W // 2},{CAP['y']})}}{text}")
    if credits:   # CC BY attribution inside the video (the description stays empty, like Zack D. Films)
        text = "\\N".join(["3D models (CC BY 4.0):"] + list(credits))
        ev.append(f"Dialogue: 1,{_t(total - 1.5)},{_t(total)},Credit,,0,0,0,,{{\\an8\\pos({W // 2},260)\\fad(150,0)}}{text}")
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ look
# Camera finish: soft bloom on highlights (blended in RGB), the studio colour grade, vignette, fine grain.
# yuv444p first: FFmpeg 8.1 leaves the last 8 columns black in a direct yuv420p -> gbrp conversion at width 1080.
# GRADE: natural, as rendered (user, 2026-12-15); was "vibrant" (2026-12-09).
GRADE = FIN["grade"]
BLOOM = ("format=yuv444p,format=gbrp,split[base][glow];[glow]curves=all='0/0 " + str(FIN["bloom"]["threshold"]) + "/0 1/1',gblur=sigma={sigma}[bl];"
         "[base][bl]blend=all_mode=screen:all_opacity=" + str(FIN["bloom"]["opacity"]))


def look(fonts: str, sigma: float = FIN["bloom"]["sigma"], finish: dict | None = None) -> str:
    """finish = optional per-video override from script.json: {"gamma": 1.22, "vignette": "angle=PI/7"}."""
    f = finish or {}
    lift = f",eq=gamma={f['gamma']}" if f.get("gamma") else ""
    return (BLOOM.format(sigma=sigma) + "," + GRADE + lift + f",vignette={f.get('vignette', FIN['vignette'])},noise=alls={FIN['grain']}:allf=t,"
            f"subtitles=captions.ass:fontsdir={fonts}")


# ------------------------------------------------------------------ sound (shared by preview and final)
WHOOSH_TRANSITIONS = {"whip_pan", "push_through", "scale_match"}


def manifest_cues(script: dict, tl: dict) -> list[dict]:
    """Sound cues from the manifest: on a word of the shot (aligned word times) or at a fraction of the shot."""
    cues = []
    for n, (s, t) in enumerate(zip(manifest_shots(script), tl["shots"]), 1):
        shot_words = [w for w in tl["words"] if t["start"] - 1e-3 <= w["start"] < t["end"] - 1e-3]
        for c in s.get("sfx", []):
            if c.get("word"):
                hit = next((w for w in shot_words if _norm_word(w["word"]) == _norm_word(c["word"])), None)
                if hit is None:
                    raise SystemExit(f"sfx: word '{c['word']}' not found in shot {n}")
                at = hit["start"]
            else:
                at = t["start"] + c.get("at", 0.0) * (t["end"] - t["start"])
            cues.append({"sfx": c["sfx"], "t": max(0.0, at + c.get("offset", 0.0)), "gain_db": c.get("gain_db", -8)})
    return cues


def sound(vdir: Path, work: Path, script: dict, tl: dict) -> str:
    """Voice + effects mixed to work/mix.wav (32-bit float); returns the final level filter: ONE plain gain to
    -14 LUFS (no loudnorm: it resamples to 192 kHz and back), plus a limiter only if a true peak would pass the
    limit. The audio stays lossless (user, 2026-12-11)."""
    total = tl["total_seconds"]
    import sound_design
    beats = [f"../audio/beat{b['index']}.wav" for b in script["beats"]]
    pads = [b.get("pause_after", 0) for b in script["beats"]]
    ins = sum((["-i", b] for b in beats), [])
    fc = "".join(f"[{i}:a]apad=pad_dur={p}[p{i}];" for i, p in enumerate(pads) if p) + "".join(f"[p{i}]" if p else f"[{i}:a]" for i, p in enumerate(pads)) + f"concat=n={len(beats)}:v=0:a=1,aformat=channel_layouts=stereo[a]"
    ff([*ins, "-filter_complex", fc, "-map", "[a]", "-c:a", "pcm_f32le", "voice.wav"], cwd=work)
    make_sfx(work)
    cues = json.loads((vdir / "sfx.json").read_text()) if (vdir / "sfx.json").exists() else []
    cues = cues + manifest_cues(script, tl)
    shots = manifest_shots(script)
    if any("transition_out" in s for s in shots):        # manifest decides: whoosh only on motivated moves
        cues = cues + [{"sfx": "whoosh", "t": max(t["end"] - 0.2, 0), "gain_db": AUD["whoosh_gain_db"]}
                       for s, t in zip(shots, tl["shots"][:-1]) if s.get("transition_out") in WHOOSH_TRANSITIONS]
    elif AUD["whoosh_on_every_cut"]:                   # legacy videos: a whoosh on every cut
        cues = cues + [{"sfx": "whoosh", "t": max(s["start"] - 0.2, 0), "gain_db": AUD["whoosh_gain_db"]}
                       for s in tl["shots"][1:]]
    design = script.get("sound")                         # new Shorts: levels relative to the voice + a bed (tools/sound_design.py)
    if design:
        ref = sound_design.voice_level(work / "voice.wav")
        fixed = sound_design.relative_gains(cues, work / "sfx", ref)
        sfx_mix(vdir, work, fixed, total)
        ok, n, bad = sound_design.audit(work, cues, ref)
        (work / "sound_audit.json").write_text(json.dumps({"heard": ok, "cues": n, "bad": bad}))
        if design.get("bed"):
            sound_design.bed(work / "bed.wav", total, tl["words"], design, ref, AUD["design"])
            ff(["-i", "sfx_mix.wav", "-i", "bed.wav", "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]", "-map", "[a]", "-c:a", "pcm_f32le",
                "fx_bed.wav"], cwd=work)
            os.replace(work / "fx_bed.wav", work / "sfx_mix.wav")
    else:
        sfx_mix(vdir, work, cues, total)
    duck = AUD["design"]["duck"] if design else "threshold=0.05:ratio=3:attack=20:release=300"
    fc = (f"[0:a]asplit=2[vo][sc];[1:a][sc]sidechaincompress={duck}[fx];"
          "[vo][fx]amix=inputs=2:duration=first:normalize=0[a]")
    ff(["-i", "voice.wav", "-i", "sfx_mix.wav", "-filter_complex", fc, "-map", "[a]", "-c:a", "pcm_f32le",
        "mix.wav"], cwd=work)
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", "mix.wav", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], cwd=work, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=NOWIN)
    summary = p.stderr.split("Summary:")[-1]
    integrated = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary).group(1))
    gain = FINAL_LUFS - integrated
    level = f"volume={gain:.2f}dB"
    if peak + gain > AUD["true_peak"]:
        level += f",alimiter=limit={10 ** (AUD['true_peak'] / 20):.4f}:attack=1:release=50:level=disabled"
    print(f"[assemble] mix {integrated:.1f} LUFS, true peak {peak:.1f} dBTP -> gain {gain:+.2f} dB"
          f"{' + limiter' if 'alimiter' in level else ''}")
    return level


# ------------------------------------------------------------------ preview (quick check before the final render)
def preview(vdir: Path):
    """frames_preview (25 % size, every 2nd frame) + voice + effects + captions + grade -> preview.mp4 and a
    contact sheet (start, middle, end of every shot) -> preview_sheet.png. Takes seconds."""
    from PIL import Image, ImageDraw, ImageFont
    work = vdir / "work_preview"
    work.mkdir(exist_ok=True)
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    tl = json.loads((vdir / "timeline.json").read_text(encoding="utf-8"))
    lines = []
    for s in tl["shots"]:
        n, frames = s["shot"], s["frames"]
        want = list(range(1, frames + 1, 2))
        for i, f in enumerate(want):
            src = vdir / "frames_preview" / f"shot{n:02}" / f"f_{f:04}.png"
            if not src.exists():
                raise SystemExit(f"preview: shot {n} frame {f} not rendered (run render_shots.py --preview)")
            dur = (2 if i < len(want) - 1 else frames - 2 * (len(want) - 1)) / FPS   # shot lengths stay exact
            lines += [f"file '{src.as_posix()}'", f"duration {dur:.6f}"]
    lines.append(lines[-2])                                    # concat demuxer needs the last file twice
    (work / "frames.txt").write_text("\n".join(lines) + "\n")
    ln = sound(vdir, work, script, tl)
    captions(tl["words"], work / "captions.ass")
    fonts = os.path.relpath(ROOT / "assets" / "fonts", work).replace("\\", "/")
    vf = f"scale=540:960:flags=bicubic,fps={FPS}," + look(fonts, sigma=11)
    ff(["-f", "concat", "-safe", "0", "-i", "frames.txt", "-i", "mix.wav", "-filter_complex", f"[0:v]{vf}[v]",
        "-map", "[v]", "-map", "1:a", "-af", ln, *NVENC, "-cq", "26", "-b:v", "0", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-t", f"{tl['total_seconds']:.3f}", "../preview.mp4"], cwd=work)
    # Contact sheet from the graded preview: one row per shot (start / middle / end), labelled.
    tiles, tw, th = [], 180, 320
    for s in tl["shots"]:
        row = []
        for t in (s["start"] + 0.05, (s["start"] + s["end"]) / 2, s["end"] - 0.06):
            out = work / "tile.png"
            ff(["-ss", f"{t:.3f}", "-i", "../preview.mp4", "-frames:v", "1", "-vf", f"scale={tw}:{th}", out.name],
               cwd=work)
            row.append(Image.open(out).convert("RGB"))
        tiles.append((s, row))
    cols = 4                                                    # 4 shots (12 tiles) per sheet row
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (3 * tw + 12), rows * (th + 30)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Montserrat-ExtraBold.ttf"), 18)
    for i, (s, row) in enumerate(tiles):
        x0, y0 = (i % cols) * (3 * tw + 12), (i // cols) * (th + 30)
        for k, im in enumerate(row):
            sheet.paste(im, (x0 + k * tw, y0 + 26))
        d.text((x0 + 4, y0 + 3), f"{s['shot']}: {s['text'][:48]}", fill=(255, 230, 90), font=font)
    sheet.save(vdir / "preview_sheet.png")
    print(f"preview.mp4 and preview_sheet.png written ({tl['total_seconds']:.1f} s)")


# ------------------------------------------------------------------ final
def main(video_dir: str):
    vdir = (ROOT / video_dir).resolve()
    if "--preview" in sys.argv:
        return preview(vdir)
    # --frames-dir NAME --out FILE: assemble test frames (render_shots.py --frames-dir) into a side file,
    # in their own work folder; the real video, work files and upload.txt are not touched.
    fdir = sys.argv[sys.argv.index("--frames-dir") + 1] if "--frames-dir" in sys.argv else "frames"
    side = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    if (fdir == "frames") != (side is None):
        raise SystemExit("--frames-dir and --out go together")
    if side is None:                                   # Three.js Shorts keep their frames in frames_three
        fdir = config.frames_dir(vdir)
    work = vdir / ("work" if side is None else f"work_{fdir}")
    work.mkdir(exist_ok=True)
    if side:
        import shutil
        for wav in (vdir / "work").glob("*.wav"):          # reuse the voice/sfx mix pieces if present
            shutil.copy2(wav, work / wav.name)
        if (vdir / "work" / "sfx").is_dir() and not (work / "sfx").exists():
            shutil.copytree(vdir / "work" / "sfx", work / "sfx")
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    tl = json.loads((vdir / "timeline.json").read_text(encoding="utf-8"))
    total = tl["total_seconds"]
    sys.path.insert(0, str(ROOT / "tools"))
    from credits import credit_lines
    credits = credit_lines(vdir, [s["shot"] for s in tl["shots"]])     # from what the shots actually load

    # 1. Picture: each shot's frames -> one clip (scaled to the output size; shots render at 100 %), then join.
    parts = []
    for s in tl["shots"]:
        n = s["shot"]
        src = vdir / fdir / f"shot{n:02}"
        have = len(list(src.glob("f_*.png")))
        if have < s["frames"]:
            raise SystemExit(f"shot {n}: only {have}/{s['frames']} frames rendered")
        out = work / f"shot{n:02}.mp4"
        if not out.exists() or out.stat().st_mtime < max(p.stat().st_mtime for p in src.glob("f_*.png")):
            ff(["-framerate", FPS, "-i", f"../{fdir}/shot{n:02}/f_%04d.png", "-frames:v", s["frames"],
                "-vf", f"scale={W}:{H}:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", ENC["shot_crf"], "-pix_fmt", "yuv420p",
                out.name], cwd=work)
        parts.append(out.name)
    (work / "shots.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    ff(["-f", "concat", "-safe", "0", "-i", "shots.txt", "-c", "copy", "picture.mp4"], cwd=work)

    # 2-4. Voice, effects, mix, loudness.
    ln = sound(vdir, work, script, tl)

    # 5. Look + captions, final encode (x264, quality first).
    captions(tl["words"], work / "captions.ass", highlight=highlights(script, tl))
    fonts = os.path.relpath(ROOT / "assets" / "fonts", work).replace("\\", "/")
    # 5b. Thumbnail tail (user, 2026-12-11): the cover image as the last frames, so the YouTube mobile app's
    #     frame picker can select it. Made before assembly by `make.py thumb`.
    thumb = vdir / "thumbnail.jpg"
    tail = STYLE.get("thumbnail_tail", {}).get("seconds", 0)
    if tail and not thumb.exists() and "--no-thumb" not in sys.argv:
        raise SystemExit(f"{thumb} missing: run `python tools/make.py thumb {vdir.name}` first (or --no-thumb)")
    if tail and thumb.exists() and "--no-thumb" not in sys.argv:
        vin = ["-loop", "1", "-framerate", FPS, "-t", f"{tail:.3f}", "-i", os.path.relpath(thumb, work)]
        vfc = (f"[0:v]{look(fonts, finish=script.get('finish'))},setsar=1,format=yuv420p[m];"
               f"[2:v]scale={W}:{H}:flags=lanczos:in_range=pc:out_range=tv,setsar=1,format=yuv420p,setparams=range=tv,"
               f"fps={FPS}[t];[m][t]concat=n=2:v=1:a=0,setparams=range=tv[v]")   # the JPEG is full range
        ln = f"{ln},apad=pad_dur={tail:.3f}"
    else:
        vin, vfc = [], f"[0:v]{look(fonts, finish=script.get('finish'))}[v]"
    ff(["-i", "picture.mp4", "-i", "mix.wav", *vin, "-filter_complex", vfc, "-map", "[v]",
        "-map", "1:a", "-af", ln, "-c:v", "libx264", "-preset", ENC["preset"], "-crf", ENC["crf"], "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-r", FPS, "-c:a", "alac", "-sample_fmt", "s32p", "-ar", "48000", "-movflags", "+faststart", "-shortest",
        "final.mp4"], cwd=work)
    if side:
        os.replace(work / "final.mp4", vdir / side)
        print(f"{side} written (test copy; final video and upload.txt untouched)")
        return
    out_file = video_file(vdir, script)
    os.replace(work / "final.mp4", out_file)           # encode to an ASCII name, then give it the title

    # 6. Upload notes (Zack D. Films pattern + the user's rule, 2026-12-09): Title Case title + one emoji, no tags.
    #    Description = credit lines ONLY for assets whose licence requires credit (CC BY); otherwise empty.
    title = video_title(script)
    desc = "\n".join(credits) or "(empty)"
    (vdir / "upload.txt").write_text(f"FILE\n{out_file.name}\n\nTITLE\n{title}\n\nDESCRIPTION\n{desc}\n\nTAGS\n(none)\n"
                                     + (f"\nTHUMBNAIL (separate file: attach it while uploading)\n{thumb}\n"
                                        if thumb.exists() else ""),
                                     encoding="utf-8")
    print(f"{out_file.name} and upload.txt written")



if __name__ == "__main__":
    main(sys.argv[1])
