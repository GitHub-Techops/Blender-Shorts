"""Give a generated voice the treble of the speaker's own recording (VoxCPM2 hears the reference at 16 kHz only,
so its output is dull above ~5 kHz). Measures both long-term spectra (speech parts only), smooths the
difference in 1/3 octaves, applies it as ONE linear-phase EQ above `--from` Hz (below is left as it is).

Usage: python tools/voice_match.py <generated.wav> <reference.wav> <out.wav> [--from 3000] [--max 12]
"""
import argparse
import numpy as np
import soundfile as sf
from scipy.signal import welch, firwin2, fftconvolve


def ltas(a, sr):
    hop = int(0.02 * sr)
    frames = [a[i:i + hop] for i in range(0, len(a) - hop, hop)]
    rms = np.array([np.sqrt(np.mean(f ** 2)) for f in frames])
    keep = np.concatenate([f for f, r in zip(frames, rms) if r > rms.max() * 10 ** (-35 / 20)])
    return welch(keep, sr, nperseg=4096)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gen"); ap.add_argument("ref"); ap.add_argument("out")
    ap.add_argument("--from", dest="lo", type=float, default=3000)
    ap.add_argument("--max", type=float, default=12.0)
    a = ap.parse_args()
    g, sr = sf.read(a.gen, dtype="float64"); r, sr2 = sf.read(a.ref, dtype="float64", always_2d=True)
    assert sr == sr2
    r = r[:, 0]
    f, pg = ltas(g, sr); _, pr = ltas(r, sr)
    norm = lambda p: 10 * np.log10(p / p[(f >= 1000) & (f < 3000)].mean())
    diff = norm(pr) - norm(pg)
    sm = np.array([diff[(f >= x / 2 ** (1 / 6)) & (f <= x * 2 ** (1 / 6))].mean() if x > 0 else 0 for x in f])
    gain = np.where(f < a.lo, 0.0, np.clip(sm, -a.max, a.max))
    ramp = (f >= a.lo / 1.5) & (f < a.lo)                       # soft start of the curve
    gain[ramp] = np.clip(sm[ramp], -a.max, a.max) * (f[ramp] - a.lo / 1.5) / (a.lo - a.lo / 1.5)
    fir = firwin2(4095, f / (sr / 2), 10 ** (gain / 20))
    y = fftconvolve(g, fir, mode="full")[2047:2047 + len(g)]
    pk = np.abs(y).max()
    if pk > 10 ** (-1 / 20):
        y *= 10 ** (-1 / 20) / pk
    sf.write(a.out, y.astype("float32"), sr, subtype="PCM_24")
    for lo, hi in ((3000, 5000), (5000, 7000), (7000, 10000), (10000, 12000), (12000, 16000), (16000, 20000)):
        m = (f >= lo) & (f < hi)
        print(f"{lo:>5}-{hi:<6} EQ {gain[m].mean():+5.1f} dB")


if __name__ == "__main__":
    main()
