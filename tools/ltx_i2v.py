"""LTX-2.5 image-to-video for single shots of a Blender Short (hybrid test, 2026-12-09).

The clip STARTS on our own rendered Blender frame (frames/shotNN/f_0001.png), so look, colours and
composition stay ours; LTX adds the organic motion (melting, mist, fluid). Output is kept apart from the
Blender frames until we decide to swap:

    python tools/ltx_i2v.py <topic> <shot> --prompt "..." [--seed 7] [--strength 0.7]
        -> videos/<topic>/ltx/shotNN_seed<S>.mp4           (LTX output, 704x1280)
           videos/<topic>/ltx/shotNN_seed<S>/f_####.png    (exactly the shot's frame count, 1080x1920)
    python tools/ltx_i2v.py <topic> <shot> --use <seed>      swap those frames into frames/shotNN
                                                            (the Blender frames move to frames_blender/shotNN)

Setup copied from D:\\AI\\What-If\\tools\\ltx_t2v.py (distilled LTX-2.5 22B GGUF Q4_K_M, two-stage: 8 steps at
half resolution -> 2x latent upscale -> 3 refine steps, CFG 1) plus the image-to-video nodes of ComfyUI's
'Image to Video (LTX-2.5)' template (LTXVImgToVideoInplace, strength 0.7 then 1.0).
License: LTX-2.x Community License (check before monetized use). GPU: run only while Blender and VoxCPM are idle.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMFY_ROOT = Path(r"D:\ComfyUI\ComfyUI")
COMFY_PY = Path(r"D:\ComfyUI\venv\Scripts\python.exe")
HOST = "http://127.0.0.1:8188"
MODELS = COMFY_ROOT / "models"
UNET = "ltx-2.5-22b-distilled-Q4_K_M.gguf"
TEXT_ENCODER = next((n for n in ("gemma4-12b-with-proj-ltx-2.5-fp8.safetensors",
                                 "gemma4-12b-with-proj-ltx-2.5-bf16.safetensors")
                     if (MODELS / "text_encoders" / n).exists()), "gemma4-12b-with-proj-ltx-2.5-fp8.safetensors")
VIDEO_VAE = next((n for n in ("ltx-2.5-video-vae-bf16.safetensors", "ltx-2.5-video-vae-conv-bf16.safetensors")
                  if (MODELS / "vae" / n).exists()), "ltx-2.5-video-vae-conv-bf16.safetensors")
AUDIO_VAE = "ltx-2.5-audio-vae-bf16.safetensors"
UPSCALER = "ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"
NEGATIVE = ("pc game, console game, video game, cartoon, childish, ugly, text, watermark, subtitles, "
            "distorted faces, morphing, extra fingers, scene cut, camera shake")
FPS = 24
W, H = 704, 1280


# ------------------------------------------------------------------ ComfyUI
def _get(path, timeout=30):
    with urllib.request.urlopen(HOST + path, timeout=timeout) as r:
        return r.read()


def _post(path, payload):
    req = urllib.request.Request(HOST + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"comfyui {path} -> HTTP {e.code}: {e.read().decode(errors='replace')[:2000]}")
    return json.loads(body) if body else {}


def alive():
    try:
        _get("/system_stats", timeout=3)
        return True
    except (urllib.error.URLError, OSError):
        return False


def ensure_comfy():
    if alive():
        return
    log = COMFY_ROOT.parent / "comfyui_server.log"
    print("starting ComfyUI ...", flush=True)
    subprocess.Popen([str(COMFY_PY), "main.py", "--port", "8188", "--disable-auto-launch"], cwd=COMFY_ROOT,
                     stdout=open(log, "w", encoding="utf-8"), stderr=subprocess.STDOUT,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for _ in range(240):
        if alive():
            return
        time.sleep(1)
    raise TimeoutError(f"ComfyUI did not start; see {log}")


def free():
    try:
        _post("/free", {"unload_models": True, "free_memory": True})
    except (urllib.error.URLError, OSError, RuntimeError):
        pass


def run(wf, timeout=3600):
    pid = _post("/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})["prompt_id"]
    end = time.time() + timeout
    while True:
        hist = json.loads(_get(f"/history/{pid}"))
        if pid in hist:
            entry = hist[pid]
            st = entry.get("status", {})
            if st.get("status_str") == "error":
                raise RuntimeError(f"comfyui error: {json.dumps(st)[:2000]}")
            if st.get("completed", True):
                break
        if time.time() > end:
            raise TimeoutError(pid)
        time.sleep(1)
    for out in entry["outputs"].values():
        for item in out.get("images", []) + out.get("gifs", []) + out.get("videos", []):
            q = urllib.parse.urlencode({"filename": item["filename"], "subfolder": item.get("subfolder", ""),
                                        "type": item.get("type", "output")})
            return _get(f"/view?{q}", timeout=300)
    raise RuntimeError("no output")


# ------------------------------------------------------------------ workflow
def clip_frames(n):
    return max(9, -(-(n - 1) // 8) * 8 + 1)          # LTX needs 8k+1 frames; round up


def workflow(prompt, image_name, frames, seed, strength):
    sig1 = "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"
    sig2 = "0.85, 0.7250, 0.4219, 0.0"
    return {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": UNET}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": TEXT_ENCODER, "type": "ltxv", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": VIDEO_VAE}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": AUDIO_VAE}},
        "5": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": UPSCALER}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": NEGATIVE}},
        "8": {"class_type": "LTXVConditioning", "inputs": {"positive": ["6", 0], "negative": ["7", 0], "frame_rate": FPS}},
        "30": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "32": {"class_type": "LTXVPreprocess", "inputs": {"image": ["30", 0], "img_compression": 18}},
        "9": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": W // 2, "height": H // 2, "length": frames,
                                                               "batch_size": 1}},
        "33": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["3", 0], "image": ["32", 0], "latent": ["9", 0],
                                                                 "strength": strength, "bypass": False}},
        "10": {"class_type": "LTXVEmptyLatentAudio", "inputs": {"audio_vae": ["4", 0], "frames_number": frames,
                                                                "frame_rate": FPS, "batch_size": 1}},
        "11": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["33", 0], "audio_latent": ["10", 0]}},
        "12": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "13": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "14": {"class_type": "ManualSigmas", "inputs": {"sigmas": sig1}},
        "15": {"class_type": "LTXVDualCFGGuider", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["8", 1],
                                                             "video_cfg": 1.0, "audio_cfg": 1.0}},
        "16": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["12", 0], "guider": ["15", 0],
               "sampler": ["13", 0], "sigmas": ["14", 0], "latent_image": ["11", 0]}},
        "17": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["16", 0]}},
        "18": {"class_type": "LTXVLatentUpsampler", "inputs": {"samples": ["17", 0], "upscale_model": ["5", 0], "vae": ["3", 0]}},
        "34": {"class_type": "LTXVImgToVideoInplace", "inputs": {"vae": ["3", 0], "image": ["32", 0], "latent": ["18", 0],
                                                                 "strength": 1.0, "bypass": False}},
        "19": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["34", 0], "audio_latent": ["17", 1]}},
        "20": {"class_type": "RandomNoise", "inputs": {"noise_seed": 42}},
        "21": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral"}},
        "22": {"class_type": "ManualSigmas", "inputs": {"sigmas": sig2}},
        "23": {"class_type": "LTXVDualCFGGuider", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["8", 1],
                                                             "video_cfg": 1.0, "audio_cfg": 1.0}},
        "24": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["20", 0], "guider": ["23", 0],
               "sampler": ["21", 0], "sigmas": ["22", 0], "latent_image": ["19", 0]}},
        "25": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["24", 0]}},
        "26": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["25", 0], "vae": ["3", 0], "tile_size": 512,
               "overlap": 64, "temporal_size": 64, "temporal_overlap": 16}},
        "27": {"class_type": "LTXVAudioVAEDecode", "inputs": {"samples": ["25", 1], "audio_vae": ["4", 0]}},
        "28": {"class_type": "CreateVideo", "inputs": {"images": ["26", 0], "audio": ["27", 0], "fps": FPS}},
        "29": {"class_type": "SaveVideo", "inputs": {"video": ["28", 0], "filename_prefix": "blender-shorts/ltx",
                                                     "format": "auto", "codec": "auto"}},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("topic")
    ap.add_argument("shot", type=int)
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file", type=Path, help="read the prompt from a UTF-8 file (dialogue in quotes)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--strength", type=float, default=0.7)
    ap.add_argument("--start", type=Path, help="start image (default frames/shotNN/f_0001.png)")
    ap.add_argument("--use", type=int, metavar="SEED", help="swap that seed's frames into frames/shotNN")
    ap.add_argument("--frames", type=int, help="clip length in frames (default: the shot's length; dialogue tests)")
    ap.add_argument("--tag", help="output name instead of shotNN (tests)")
    a = ap.parse_args()
    if a.prompt_file:
        a.prompt = a.prompt_file.read_text(encoding="utf-8").strip()
    vdir = ROOT / "videos" / a.topic
    tl = json.loads((vdir / "timeline.json").read_text())
    n = a.frames or next(s["frames"] for s in tl["shots"] if s["shot"] == a.shot)
    out = vdir / "ltx"
    out.mkdir(exist_ok=True)
    tag = a.tag or f"shot{a.shot:02}"

    if a.use is not None:
        src = out / f"{tag}_seed{a.use}"
        keep = vdir / "frames_blender" / tag
        if not keep.exists() and (vdir / "frames" / tag).exists():
            keep.parent.mkdir(exist_ok=True)
            shutil.move(str(vdir / "frames" / tag), str(keep))
        else:
            shutil.rmtree(vdir / "frames" / tag, ignore_errors=True)
        shutil.copytree(src, vdir / "frames" / tag)
        print(f"frames/{tag} <- ltx seed {a.use} (Blender frames kept in frames_blender/{tag})")
        return 0

    shot_dir = f"shot{a.shot:02}"
    start = a.start or vdir / "frames" / shot_dir / "f_0001.png"
    if not start.exists():
        start = vdir / "frames_blender" / shot_dir / "f_0001.png"
    name = f"bshorts_{a.topic}_{tag}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(start), "-vf", f"scale={W}:{H}:flags=lanczos",
                    str(COMFY_ROOT / "input" / name)], check=True)          # start frame at LTX size
    ensure_comfy()
    free()
    t0 = time.time()
    try:
        data = run(workflow(a.prompt, name, clip_frames(n), a.seed, a.strength))
    finally:
        free()
    mp4 = out / f"{tag}_seed{a.seed}.mp4"
    mp4.write_bytes(data)
    (out / f"{tag}_seed{a.seed}.txt").write_text(f"seed {a.seed} strength {a.strength}\n{a.prompt}\n", encoding="utf-8")
    fdir = out / f"{tag}_seed{a.seed}"
    shutil.rmtree(fdir, ignore_errors=True)
    fdir.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-frames:v", str(n),
                    "-vf", "scale=1080:1920:flags=lanczos", str(fdir / "f_%04d.png")], check=True)
    print(f"{mp4.name}: {n} frames, {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
