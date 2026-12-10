"""VoxCPM2 synthesis worker for What-If Shorts Studio (runs under the nano-vllm-voxcpm venv, not .venv).

Newline-delimited JSON over stdin/stdout:
    <- {"text": "...", "out": "C:/path/line.wav"}
    -> @@VOXCPM@@ {"ok": true, "path": "...", "sampleRate": 48000, "durationInSeconds": 3.2}

The reference voice is encoded to latents once at startup. Close stdin to stop: the worker
releases the GPU and exits (only one GPU model is loaded at a time).
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback

SENTINEL = "@@VOXCPM@@"


def reply(payload: dict) -> None:
    """Writes one framed reply and flushes, so the caller is never left waiting."""
    sys.stdout.write(f"{SENTINEL} {json.dumps(payload)}\n")
    sys.stdout.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description="nano-vllm-voxcpm synthesis worker.")
    parser.add_argument("--model", default="openbmb/VoxCPM2")
    parser.add_argument("--reference", required=True)
    # The exact words spoken in the reference. With it the model continues the reference recording
    # (its pace, tone and delivery), not only its voice colour.
    parser.add_argument("--prompt-text", default="")
    parser.add_argument("--cfg-value", type=float, default=2.5)
    # The library default is 10. The direct engine was being run at 50, which is
    # most of why it was slower; there is no evidence here that 50 buys anything.
    parser.add_argument("--inference-timesteps", type=int, default=10)
    # Sized for a 12GB card. The library defaults (max_num_seqs=512,
    # max_num_batched_tokens=16384) are built for concurrent serving and request
    # more KV cache than such a card can allocate — the server fails to start.
    parser.add_argument("--max-model-len", type=int, default=3072)
    parser.add_argument("--max-num-batched-tokens", type=int, default=3072)
    parser.add_argument("--max-num-seqs", type=int, default=4)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.75)
    # Fixed by default: narration should not change between two runs of the same
    # pack, or re-rendering one scene silently re-voices it.
    parser.add_argument("--seed", type=int, default=20240)
    args = parser.parse_args()

    try:
        import numpy as np
        import soundfile as sf
        from nanovllm_voxcpm import VoxCPM
    except Exception as exc:  # pragma: no cover - environment problem, not logic
        reply({"ok": False, "fatal": True, "error": f"import failed: {exc}"})
        return 1

    try:
        pool = VoxCPM.from_pretrained(
            args.model,
            inference_timesteps=args.inference_timesteps,
            max_model_len=args.max_model_len,
            max_num_batched_tokens=args.max_num_batched_tokens,
            max_num_seqs=args.max_num_seqs,
            gpu_memory_utilization=args.gpu_memory_utilization,
        )
    except Exception as exc:
        reply(
            {
                "ok": False,
                "fatal": True,
                "error": f"could not start {args.model}: {exc}",
            }
        )
        return 1

    try:
        # Reported rather than assumed — it is a property of the loaded model.
        # The sync pool hands back a plain dict where the async one returns a
        # response object, so both shapes are accepted rather than guessed at.
        info = pool.get_model_info()
        sample_rate = int(
            info["output_sample_rate"]
            if isinstance(info, dict)
            else info.output_sample_rate
        )

        # Encoded once. The reference does not change between segments, and
        # re-encoding it per generation would be pure waste.
        reference_latents = None                 # "--reference none": voice design from a "(description)" in the text
        if args.reference.lower() != "none":
            with open(args.reference, "rb") as handle:
                reference_latents = pool.encode_latents(handle.read(), "wav")
    except Exception as exc:
        reply({"ok": False, "fatal": True, "error": f"reference failed: {exc}"})
        return 1

    reply({"ok": True, "ready": True, "sampleRate": sample_rate})

    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue

            try:
                request = json.loads(line)
            except json.JSONDecodeError as exc:
                reply({"ok": False, "error": f"malformed request: {exc}"})
                continue

            try:
                # generate() streams float32 chunks; the whole utterance is the
                # concatenation of them.
                extra = ({"prompt_latents": reference_latents, "prompt_text": args.prompt_text}
                         if args.prompt_text and reference_latents is not None else {})
                if reference_latents is not None:
                    extra["ref_audio_latents"] = reference_latents
                chunks = list(
                    pool.generate(
                        target_text=request["text"],
                        cfg_value=args.cfg_value,
                        seed=request.get("seed", args.seed),
                        **extra,
                    )
                )
                if not chunks:
                    reply({"ok": False, "error": "engine produced no audio"})
                    continue

                audio = np.concatenate([np.asarray(c, dtype=np.float32).reshape(-1) for c in chunks])

                out = request["out"]
                # FLOAT keeps the engine's own float32 samples bit-for-bit. The
                # narration is mixed, levelled and only then encoded, so there is
                # no reason to quantise at the very first step of that chain.
                sf.write(out, audio, sample_rate, subtype="FLOAT")

                reply(
                    {
                        "ok": True,
                        "path": out,
                        "sampleRate": sample_rate,
                        "durationInSeconds": len(audio) / sample_rate,
                    }
                )
            except Exception as exc:
                reply(
                    {
                        "ok": False,
                        "error": str(exc),
                        "traceback": traceback.format_exc(limit=3),
                    }
                )
    finally:
        # The pool owns GPU memory and background threads; leaving it running
        # would hold VRAM after the pipeline has moved on to rendering.
        try:
            pool.stop()
        except Exception:
            pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
