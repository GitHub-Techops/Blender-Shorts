"""Voice every sentence of a video's script.json in the user's own voice (VoxCPM2), cleaned and levelled.

Usage: python tools/voice.py videos/<topic> [videos/<topic2> ...] [--only 0,3] [--reference voice/<file>.wav] [--processed] [--steps N]
Writes videos/<topic>/audio/beat<N>.wav and audio/voice.json (durations). Skips lines already voiced
with the same text. The worker runs in the nano-vllm venv and exits when done (frees the GPU).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOXCPM_PYTHON = Path(r"D:\nanovllm-env\Scripts\python.exe")
HF_CACHE = Path(r"D:\hf-cache\hub")
REFERENCE = ROOT / "voice" / "reference.wav"
# Narrator voice (user, 2026-12-11): voice/reference.wav = the designed "soft intimate" voice, used untouched,
# with its transcript voice/reference.txt (continuation cloning). Takes are kept as the model speaks them
# (no tempo, no effects: PLAIN) and get the crisp treble of voice/treble_target.wav (VoxCPM2 hears its
# reference at 16 kHz only, so its output is dull above ~5 kHz). --processed brings back the old chain.
TREBLE_TARGET = ROOT / "voice" / "treble_target.wav"
PLAIN = True
_FIR = None


def treble_fir():
    """One EQ for every line: reference sample vs the treble target, cached in voice/treble_eq.npy."""
    global _FIR
    if _FIR is None and TREBLE_TARGET.exists():
        import numpy as np
        import soundfile as sf
        sys.path.insert(0, str(Path(__file__).parent))
        from voice_match import make_fir
        key = hashlib.sha1(REFERENCE.read_bytes() + TREBLE_TARGET.read_bytes()).hexdigest()[:12]
        cache = ROOT / "voice" / f"treble_eq_{key}.npy"
        if cache.exists():
            _FIR = np.load(cache)
        else:
            g, sr = sf.read(str(REFERENCE), dtype="float64", always_2d=True)
            r, sr2 = sf.read(str(TREBLE_TARGET), dtype="float64", always_2d=True)
            assert sr == sr2 == 48000, (sr, sr2)
            _FIR = make_fir(g[:, 0], r[:, 0], sr)[0]
            np.save(cache, _FIR)
    return _FIR


def prompt_text() -> str:
    """The words spoken in the reference, from <reference>.txt next to it (optional)."""
    t = REFERENCE.with_suffix(".txt")
    return t.read_text(encoding="utf-8").strip() if t.exists() else ""
WORKER = Path(__file__).with_name("voxcpm_worker.py")
SENTINEL = "@@VOXCPM@@"
SETTINGS = {"model": "openbmb/VoxCPM2", "cfg": 2.5, "steps": 10, "seed": 20240,
            "voice_lufs": -16.0, "tempo": 0.85, "head_pad": 0.05, "tail_pad": 0.1}
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(args, **kw):
    p = subprocess.run([str(a) for a in args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=NOWIN, **kw)
    if p.returncode:
        raise RuntimeError(f"{args[0]} failed: {p.stderr[-1200:]}")
    return p


def duration(path: Path) -> float:
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                      "default=nw=1:nk=1", path]).stdout.strip())


def lufs(path: Path) -> float:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", p.stderr.split("Summary:")[-1]).group(1))


def clean_voice(raw: Path, out: Path, tempo: float | None = None) -> None:
    """Trim silence, slow to the genre's pace (pitch kept), high-pass, de-ess, compress, level, pad.
    tempo: per-video override (script.json "voice_tempo"), else SETTINGS["tempo"]."""
    s = dict(SETTINGS, tempo=tempo or SETTINGS["tempo"])
    tmp = out.with_name(out.stem + "_tmp.wav")
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,"
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse")
    chain = (f"{trim},atempo={s['tempo']:.3f},highpass=f=70,deesser=i=0.4:m=0.5:f=0.5:s=o,"
             "acompressor=threshold=-21dB:ratio=2.5:attack=5:release=80:makeup=1")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-af", chain,
         "-ar", "48000", "-ac", "1", "-c:a", "pcm_f32le", tmp])
    gain = s["voice_lufs"] - lufs(tmp)
    final = (f"volume={gain:.2f}dB,alimiter=limit=0.7943:attack=3:release=50:level=disabled:latency=1,"
             f"adelay={int(s['head_pad'] * 1000)}:all=1,apad=pad_dur={s['tail_pad']}")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", tmp, "-af", final,
         "-ar", "48000", "-ac", "1", "-c:a", "pcm_s24le", out])
    tmp.unlink(missing_ok=True)


def plain_voice(raw: Path, out: Path) -> None:
    """The model's own take: no tempo, compression or levelling. The silence before and after the line is cut
    (sample-exact), the treble EQ applied (treble_fir) and short pads added. 48 kHz float32 WAV."""
    import numpy as np
    import soundfile as sf
    a, sr = sf.read(str(raw), dtype="float32", always_2d=False)
    loud = np.flatnonzero(np.abs(a) > 10 ** (-45 / 20))
    if len(loud):
        lo = max(0, loud[0] - int(0.02 * sr))
        hi = min(len(a), loud[-1] + int(0.06 * sr))
        a = a[lo:hi]
    fir = treble_fir()
    if fir is not None:
        from voice_match import apply_fir
        a = apply_fir(a.astype("float64"), fir).astype("float32")
    pad = lambda s: np.zeros(int(s * sr), dtype="float32")
    sf.write(str(out), np.concatenate([pad(SETTINGS["head_pad"]), a, pad(SETTINGS["tail_pad"])]), sr, subtype="FLOAT")


def video_tempo(vdir: Path) -> float:
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    return float(script.get("voice_tempo", SETTINGS["tempo"]))


def retempo(vdir: Path) -> None:
    """script.json "voice_tempo" changed: re-clean the kept raw takes at the new tempo (no new TTS)."""
    tempo = video_tempo(vdir)
    state_path = vdir / "audio" / "voice.json"
    if not state_path.exists():
        return
    state = json.loads(state_path.read_text())
    changed = False
    for idx, st in state.items():
        if st.get("tempo", SETTINGS["tempo"]) == tempo:
            continue
        raw, out = vdir / "audio" / f"beat{idx}_raw.wav", vdir / "audio" / f"beat{idx}.wav"
        if not raw.exists():
            print(f"voice: {vdir.name} beat {idx}: raw take missing, cannot re-time")
            continue
        clean_voice(raw, out, tempo)
        st["seconds"] = round(duration(out), 3)
        if tempo == SETTINGS["tempo"]:
            st.pop("tempo", None)
        else:
            st["tempo"] = tempo
        changed = True
        print(f"voice: {vdir.name} beat {idx} re-timed at tempo {tempo}: {st['seconds']:.2f} s")
    if changed:
        state_path.write_text(json.dumps(state, indent=2))


def line_key(text: str) -> str:
    extra = [hashlib.sha1(REFERENCE.read_bytes()).hexdigest()[:10]]          # another voice = another take
    extra += ["plain+treble"] if PLAIN else []
    return hashlib.sha1(json.dumps([text, SETTINGS, *extra], sort_keys=True).encode()).hexdigest()[:12]


def pending(vdir: Path, only: set[int]) -> list[dict]:
    script = json.loads((vdir / "script.json").read_text(encoding="utf-8"))
    state_path = vdir / "audio" / "voice.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    return [b for b in script["beats"]
            if (not only or b["index"] in only)
            and (state.get(str(b["index"]), {}).get("key") != line_key(b["narration"].strip())
                 or not (vdir / "audio" / f"beat{b['index']}.wav").exists())]


def main() -> None:
    """Voice one or more videos in ONE model load (batch: approve several scripts, voice them together),
    then rebuild each video's timeline."""
    ap = argparse.ArgumentParser()
    ap.add_argument("video_dirs", nargs="+")
    ap.add_argument("--only", default="", help="beat numbers, only with a single video")
    ap.add_argument("--gpu-share", type=float, default=0.72)
    ap.add_argument("--reference", default="", help="voice sample to clone instead of voice/reference.wav")
    ap.add_argument("--processed", action="store_true", help="old chain: tempo, de-ess, compression (not default)")
    ap.add_argument("--steps", type=int, default=0, help="model inference steps (default SETTINGS steps)")
    a = ap.parse_args()
    global REFERENCE, PLAIN
    PLAIN = not a.processed
    if a.steps:
        SETTINGS["steps"] = a.steps
    if a.reference:
        REFERENCE = (ROOT / a.reference).resolve()
        print(f"voice: reference {REFERENCE.name}")
    if prompt_text():
        print("voice: continuation cloning with the reference transcript")
    vdirs = [(ROOT / d).resolve() for d in a.video_dirs]
    only = {int(x) for x in a.only.split(",") if x}
    if only and len(vdirs) > 1:
        raise SystemExit("--only works with one video at a time")
    jobs = [(v, b) for v in vdirs for b in pending(v, only)]
    for v in vdirs:
        (v / "audio").mkdir(exist_ok=True)
    if not jobs:
        print("voice: all lines up to date")
    else:
        speak(jobs, a.gpu_share)
    for v in vdirs if not PLAIN else []:                  # plain takes keep the speaker's own pace
        retempo(v)
    for v in vdirs:                                         # timing of shots and captions follows the voice
        subprocess.run([sys.executable, str(Path(__file__).with_name("timeline.py")), str(v.relative_to(ROOT))],
                       check=True, creationflags=NOWIN)


def speak(jobs, gpu_share: float) -> None:
    env = dict(os.environ, HF_HUB_CACHE=str(HF_CACHE), HF_HUB_OFFLINE="1", PYTHONIOENCODING="utf-8",
               PYTHONUNBUFFERED="1")
    s = SETTINGS
    log = open(ROOT / "tmp" / "voice_worker.log", "w", encoding="utf-8")
    proc = subprocess.Popen([str(VOXCPM_PYTHON), str(WORKER), "--model", s["model"], "--reference", str(REFERENCE),
                             "--cfg-value", str(s["cfg"]), "--inference-timesteps", str(s["steps"]),
                             "--seed", str(s["seed"]), "--gpu-memory-utilization", str(gpu_share),
                             *(["--prompt-text", prompt_text()] if prompt_text() else [])],
                            env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, text=True,
                            encoding="utf-8", errors="replace", bufsize=1, creationflags=NOWIN)
    replies: queue.Queue = queue.Queue()

    def reader():
        for line in proc.stdout:
            if line.startswith(SENTINEL):
                replies.put(json.loads(line[len(SENTINEL):]))
        replies.put({"ok": False, "error": "worker exited (see tmp/voice_worker.log)"})

    threading.Thread(target=reader, daemon=True).start()

    def wait(timeout):
        r = replies.get(timeout=timeout)
        if not r.get("ok"):
            raise RuntimeError(f"VoxCPM: {r.get('error')} {r.get('traceback', '')}")
        return r

    t0 = time.time()
    try:
        wait(300)
        print(f"voice: model ready in {time.time() - t0:.0f} s, {len(jobs)} lines to voice", flush=True)
        for vdir, b in jobs:
            audio = vdir / "audio"
            state_path = audio / "voice.json"
            state = json.loads(state_path.read_text()) if state_path.exists() else {}
            text = b["narration"].strip()
            raw = audio / f"beat{b['index']}_raw.wav"
            out = audio / f"beat{b['index']}.wav"
            proc.stdin.write(json.dumps({"text": text, "out": str(raw)}) + "\n")
            proc.stdin.flush()
            wait(240)
            tempo = video_tempo(vdir)
            (plain_voice(raw, out) if PLAIN else clean_voice(raw, out, tempo))
            d = duration(out)
            state[str(b["index"])] = {"key": line_key(text), "seconds": round(d, 3), "text": text}
            if tempo != SETTINGS["tempo"]:
                state[str(b["index"])]["tempo"] = tempo
            state_path.write_text(json.dumps(state, indent=2))
            print(f"voice: {vdir.name} beat {b['index']} {d:.2f} s  {len(text.split()) / d:.2f} words/s", flush=True)
    finally:
        proc.stdin.close()
        proc.wait(timeout=120)
        log.close()
    print(f"voice: done in {time.time() - t0:.0f} s (one model load for {len(jobs)} lines)")


if __name__ == "__main__":
    sys.exit(main())
