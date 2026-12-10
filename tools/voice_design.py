"""Design new narrator voices with VoxCPM2 (no reference audio): every description reads the same sample text.
The picked take becomes a reference (voice/<name>.wav + .txt) for continuation cloning with tools/voice.py.

Usage: python tools/voice_design.py            -> voice/design/<n>_<name>.wav + list.txt
"""
import json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
import voice  # noqa: E402

SAMPLE = ("When you step outside on a cold morning, your body quietly starts working. Tiny muscles in your skin "
          "pull every hair upright, your blood vessels squeeze tight to keep the heat inside, and your heart beats "
          "just a little faster. And the strangest part? You don't feel any of it happening, until you suddenly "
          "start to shiver.")
BASE = ("American English, close to the microphone, crisp and clear studio recording, no background noise, "
        "calm and unhurried storytelling pace")
VOICES = {
    "warm_calm": "A man in his late twenties, warm soft mid-low voice, calm and friendly, gently curious",
    "deep_smooth": "A man around thirty, smooth slightly deep voice, relaxed and confident, soft delivery",
    "soft_intimate": "A young man, soft breathy relaxed voice, quiet and intimate, like telling a friend a secret",
    "clear_narrator": "A man in his thirties, clear neutral mid-pitched voice, calm documentary narrator",
    "bright_curious": "A young man in his twenties, light clear voice, calm but intrigued, slight smile in the voice",
    "low_mellow": "A man in his thirties, low mellow velvety voice, slow and soothing",
}


def main():
    out = ROOT / "voice" / "design"
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, HF_HUB_CACHE=str(voice.HF_CACHE), HF_HUB_OFFLINE="1", PYTHONIOENCODING="utf-8",
               PYTHONUNBUFFERED="1")
    log = open(ROOT / "tmp" / "voice_design.log", "w", encoding="utf-8")
    s = voice.SETTINGS
    proc = subprocess.Popen([str(voice.VOXCPM_PYTHON), str(voice.WORKER), "--model", s["model"], "--reference", "none",
                             "--cfg-value", str(s["cfg"]), "--inference-timesteps", str(s["steps"]),
                             "--gpu-memory-utilization", "0.72"], env=env, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=log, text=True, encoding="utf-8", bufsize=1)

    def wait():
        for line in proc.stdout:
            if line.startswith(voice.SENTINEL):
                r = json.loads(line[len(voice.SENTINEL):])
                if not r.get("ok"):
                    raise RuntimeError(r)
                return r
        raise RuntimeError("worker exited, see tmp/voice_design.log")

    wait()
    lines = []
    for i, (name, desc) in enumerate(VOICES.items(), 1):
        raw = out / f"{i}_{name}_raw.wav"
        proc.stdin.write(json.dumps({"text": f"({desc}. {BASE}){SAMPLE}", "out": str(raw)}) + "\n")
        proc.stdin.flush()
        wait()
        voice.plain_voice(raw, out / f"{i}_{name}.wav")
        raw.unlink()
        d = voice.duration(out / f"{i}_{name}.wav")
        lines.append(f"{i}_{name}.wav  {d:.1f} s  {len(SAMPLE.split()) / d:.2f} words/s  ({desc})")
        print(lines[-1], flush=True)
    proc.stdin.close(); proc.wait(timeout=120)
    (out / "list.txt").write_text("\n".join(lines) + "\n\nSample text:\n" + SAMPLE + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
