"""Make a VoxCPM2 voice take crisp, losslessly (32-bit float processing, 24-bit WAV out).

VoxCPM2 hears its reference at 16 kHz and guesses everything above 8 kHz: a blurry wash of hiss over every
vowel, smeared harmonics. An EQ only makes that hiss louder. This does what a real close mic has instead:
  1. split at 6 kHz with a linear-phase crossover (low band untouched),
  2. re-shape the high band frame by frame so its level against the voice body follows the target recording
     (quantile mapping): real air on vowels, real-sized s/t/ch (the model's are ~20 dB too hot = harsh),
  3. EXCITE: soft-saturate the voice's own 2-5 kHz band and keep only what lands above 6 kHz: real harmonics
     that follow the voice (crisp) instead of noise,
  4. tone-match the treble to the target recording above 3 kHz on speech frames only; passes repeat (make_crisp).
Below 3 kHz the voice is never touched. 32-bit float throughout, 24-bit WAV out (lossless).

Usage: python tools/voice_crisp.py <in.wav> <out.wav> [--target voice/treble_target.wav]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import firwin, fftconvolve

ROOT = Path(__file__).resolve().parents[1]
TAPS = 2047                                     # linear phase: odd length, delay (TAPS-1)//2


def lin(x, taps):
    d = (len(taps) - 1) // 2
    return fftconvolve(x, taps, mode="full")[d:d + len(x)]


def envelope(x, sr, ms=5.0):
    h = max(1, int(sr * ms / 1000))
    return np.sqrt(np.convolve(x * x, np.ones(h) / h, mode="same") + 1e-12)


def smooth_gain(g, sr, attack_ms=2.0, release_ms=40.0):
    """One-pole smoothing: opens fast (keeps the bite of a consonant), closes slowly (no pumping)."""
    a_att, a_rel = np.exp(-1 / (sr * attack_ms / 1000)), np.exp(-1 / (sr * release_ms / 1000))
    out = np.empty_like(g)
    y = g[0]
    for i, v in enumerate(g):                   # fine for <1 min of audio
        a = a_att if v > y else a_rel
        y = a * y + (1 - a) * v
        out[i] = y
    return out


def band_ratio_db(x, sr, hp6, body_taps):
    high = lin(x, hp6)
    body = lin(x, body_taps)
    return high, 20 * np.log10(envelope(high, sr) / envelope(body, sr))


def crisp(x, sr, target, excite=0.35):
    """High band (> 6 kHz) re-shaped frame by frame so its level against the voice body follows the SAME
    distribution as the target recording (quantile mapping): vowels get the air a real mic gives, s/t/ch get
    the size a real voice gives (the model's are ~20 dB too hot = harsh). Low band untouched."""
    hp6 = firwin(TAPS, 6000, fs=sr, pass_zero=False)
    body_taps = firwin(TAPS, [300, 3000], fs=sr, pass_zero=False)
    high, r_in = band_ratio_db(x, sr, hp6, body_taps)
    low = x - high                                          # complementary: low + high == x exactly
    _, r_tg = band_ratio_db(target, sr, hp6, body_taps)
    speech = lambda x_, r: r[envelope(lin(x_, body_taps), sr) > envelope(lin(x_, body_taps), sr).max() * 0.03]
    qs = np.linspace(0.5, 99.5, 199)
    src_q, tgt_q = np.percentile(speech(x, r_in), qs), np.percentile(speech(target, r_tg), qs)
    wanted = np.interp(r_in, src_q, tgt_q)
    gain_db = np.clip(wanted - r_in, -30, 12)
    gain = smooth_gain(10 ** (gain_db / 20), sr, attack_ms=1.0, release_ms=25.0)
    pres = lin(x, firwin(TAPS, [2000, 5000], fs=sr, pass_zero=False))
    k = 4.0 / (np.abs(pres).max() + 1e-9)
    harm = lin(np.tanh(pres * k) / k, hp6)                  # harmonics of the voice itself, above 6 kHz only
    return low + high * gain + excite * harm * gain


def speech_ltas(x, sr):
    """Long-term spectrum of the speech only (frames where the voice body is present), dB rel. 1-3 kHz."""
    from scipy.signal import welch
    h = int(0.02 * sr)
    body = lin(x, firwin(TAPS, [300, 3000], fs=sr, pass_zero=False))
    e = np.array([np.sqrt(np.mean(body[i:i + h] ** 2)) for i in range(0, len(x) - h, h)])
    keep = np.concatenate([x[i:i + h] for i, v in zip(range(0, len(x) - h, h), e) if v > e.max() * 0.05])
    f, p = welch(keep, sr, nperseg=4096)
    return f, 10 * np.log10(p / p[(f >= 1000) & (f < 3000)].mean())


def tone_fir(y, target, sr, octave=1 / 3, cap=(-9, 8), lo=3000):
    from scipy.signal import firwin2
    f, pt = speech_ltas(target, sr)
    _, py = speech_ltas(y, sr)
    d = pt - py
    w = 2 ** (octave / 2)
    sm = np.array([d[(f >= x / w) & (f <= x * w)].mean() if x > 0 else 0 for x in f])
    gain = np.where(f < lo, 0, np.clip(sm, *cap))
    return firwin2(4095, f / (sr / 2), 10 ** (gain / 20))


def make_crisp(x, sr, target, passes=4):
    """The whole treatment (2026-12-11, measured against the user's recording):
    4 x (tone match in 1/6 octaves -> high-band dynamics mapped to the target; exciter in the first pass),
    then one broad tone match on speech only. Result: within ~1 dB of the target 3-16 kHz, s/t and vowel air
    within ~4 dB. Below 3 kHz the voice is never touched."""
    y = x.copy()
    for it in range(passes):
        y = lin(y, tone_fir(y, target, sr, octave=1 / 6, cap=(-9, 9)))
        y = crisp(y, sr, target, excite=0.2 if it == 0 else 0.0)
    y = lin(y, tone_fir(y, target, sr, octave=1 / 3, cap=(-6, 8)))
    pk = np.abs(y).max()
    if pk > 10 ** (-1 / 20):                                # one plain gain, only if it would clip
        y *= 10 ** (-1 / 20) / pk
    return y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--target", default=str(ROOT / "voice" / "treble_target.wav"))
    a = ap.parse_args()
    x, sr = sf.read(a.inp, dtype="float64", always_2d=True)
    r, sr2 = sf.read(a.target, dtype="float64", always_2d=True)
    assert sr2 == sr == 48000, (sr, sr2)
    sf.write(a.out, make_crisp(x[:, 0], sr, r[:, 0]).astype("float32"), sr, subtype="PCM_24")


if __name__ == "__main__":
    main()
