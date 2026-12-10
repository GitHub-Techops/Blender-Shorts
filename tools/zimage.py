"""Generate images locally with Z-Image Turbo in ComfyUI (127.0.0.1:8188, must be running).

Usage: python tools/zimage.py "<prompt>" <out_dir> [--w 1920 --h 1088 --seeds 1,2,3,4 --steps 9]
Node names and model files were checked against /object_info (2026-12-09).
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

URL = "http://127.0.0.1:8188"
NEG = "text, letters, words, watermark, logo, signature, blurry, lowres, jpeg artifacts, deformed"


def graph(prompt, w, h, seed, steps):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "z_image_turbo_bf16.safetensors",
                                                      "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b_fp8_mixed.safetensors",
                                                      "type": "lumina2"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
        "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["2", 0]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["2", 0]}},
        "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["4", 0], "seed": seed, "steps": steps, "cfg": 1.0,
                                                    "sampler_name": "euler", "scheduler": "simple",
                                                    "positive": ["5", 0], "negative": ["6", 0],
                                                    "latent_image": ["7", 0], "denoise": 1.0}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": "zimage"}},
    }


def post(path, data):
    req = urllib.request.Request(URL + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    body = urllib.request.urlopen(req).read()
    return json.loads(body) if body.strip() else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("out_dir")
    ap.add_argument("--w", type=int, default=1920)
    ap.add_argument("--h", type=int, default=1088)
    ap.add_argument("--seeds", default="1,2,3,4")
    ap.add_argument("--steps", type=int, default=9)
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cid = str(uuid.uuid4())
    for seed in [int(s) for s in a.seeds.split(",")]:
        t0 = time.time()
        pid = post("/prompt", {"prompt": graph(a.prompt, a.w, a.h, seed, a.steps), "client_id": cid})["prompt_id"]
        while True:
            hist = json.loads(urllib.request.urlopen(f"{URL}/history/{pid}").read())
            if pid in hist and hist[pid].get("status", {}).get("completed"):
                break
            if pid in hist and hist[pid].get("status", {}).get("status_str") == "error":
                raise SystemExit(f"ComfyUI error: {hist[pid]['status']}")
            time.sleep(1)
        img = hist[pid]["outputs"]["10"]["images"][0]
        q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"], "type": img["type"]})
        (out / f"seed{seed}.png").write_bytes(urllib.request.urlopen(f"{URL}/view?{q}").read())
        print(f"seed {seed}: {time.time() - t0:.0f} s -> {out / f'seed{seed}.png'}", flush=True)
    post("/free", {"unload_models": True, "free_memory": True})


if __name__ == "__main__":
    main()
