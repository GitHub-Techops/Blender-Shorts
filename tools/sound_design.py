"""Sound design for every new Short (user, 2026-12-23): effects you can hear, a tension bed, silence on the joke.

Switched on by script.json "sound" (videos without it keep the old raw levels):
  "sound": {"bed": "tension", "stops": [{"word": "Rude", "seconds": 1.0}], "bed_end": "freed"}

- Every effect is measured (loudest 0.12 s) and brought to the narrator's level first, so gain_db means "relative to the voice":
  0 = as loud as the voice (the one big moment), -6 = clear, -12 = background. Before this, raw effects sat 15-30 dB under.
- The bed climbs slowly from bed_start_db to bed_end_db (config audio.design), goes dead silent on each stop word, and resolves into
  one warm chord at bed_end. Everything here is synthesised: no downloads, no licences.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000


def _t(d): return np.arange(int(d * SR)) / SR
def _db(x): return 10 ** (x / 20)


def _band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def _noise(d, lo, hi, seed): return _band(np.random.default_rng(seed).standard_normal(int(d * SR)), lo, hi)
def _env(t, a, r): return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / r)
def _norm(x): return x / (np.abs(x).max() + 1e-9) * .8


def _blips(d, n, f0, f1, seed, up=1.6):
    """Many tiny rising bubbles: the wet part of mud and water sounds."""
    r, out = np.random.default_rng(seed), np.zeros(int(d * SR))
    for _ in range(n):
        L = r.uniform(.018, .07); t = _t(L); f = r.uniform(f0, f1); k = int(r.uniform(0, max(.001, d - L)) * SR)
        out[k:k + len(t)] += r.uniform(.3, 1) * np.sin(2 * np.pi * f * (t + up * t * t / (2 * L))) * np.sin(np.pi * t / L) ** 2
    return out


def squelch():      # a foot punching into mud: slap, body, wet bubbles
    d = .62; t = _t(d); body = np.sin(2 * np.pi * (95 * t - 60 * t * t)) * _env(t, .004, .07)
    return _norm(1.1 * body + .5 * _norm(_noise(d, 300, 3800, 1)) * _env(t, .003, .05) + .55 * _norm(_blips(d, 26, 240, 900, 2)) * _env(t, .05, .22))


def suction():      # pulling: a rising, gurgling strain
    d = .95; t = _t(d); w = np.sin(np.pi * t / d) ** .7; gate = .55 + .45 * np.sin(2 * np.pi * (9 * t + 7 * t * t))
    return _norm((_norm(_noise(d, 180, 1300, 3)) * gate + .7 * _norm(_blips(d, 40, 160, 620, 4)) + .3 * np.sin(2 * np.pi * (70 * t + 45 * t * t))) * w)


def suction_pop():  # the release: strain, then a cork
    a = suction()[: int(.42 * SR)]; t = _t(.4); p = np.sin(2 * np.pi * (170 * t + 900 * t * t) + 0) * _env(t, .002, .045) + .5 * _norm(_noise(.4, 500, 6000, 5)) * _env(t, .001, .02)
    x = np.zeros(len(a) + len(t)); x[: len(a)] += .55 * a; x[len(a):] += 1.2 * p + .4 * _norm(_blips(.4, 14, 300, 1100, 6)) * _env(t, .03, .1); return _norm(x)


def water_rush():   # a tide sheet sliding in
    d = 3.0; t = _t(d); s = .7 + .3 * np.sin(2 * np.pi * .8 * t + 1); w = np.sin(np.pi * np.minimum(1, t / d)) ** .8
    return _norm((_norm(_noise(d, 350, 5200, 7)) * s + .35 * _norm(_blips(d, 90, 400, 1500, 8))) * w)


def bubbles():
    d = 1.6; t = _t(d); return _norm((_norm(_blips(d, 70, 150, 700, 9)) + .3 * _norm(_noise(d, 200, 1500, 10))) * np.sin(np.pi * t / d) ** .5)


def impact():       # deep hit for the hook and reveals
    d = 1.3; t = _t(d); return _norm(np.sin(2 * np.pi * (46 * t + 5 * (1 - np.exp(-t * 22)))) * _env(t, .003, .33) + .3 * _norm(_noise(d, 80, 1600, 11)) * _env(t, .002, .05))


def riser():        # a second of build-up into a cut
    d = 1.1; t = _t(d); k = t / d; return _norm((_norm(_noise(d, 900, 7000, 12)) * k ** 2.5 + .4 * np.sin(2 * np.pi * (180 * t + 260 * t * t)) * k ** 2) * np.minimum(1, (d - t) / .02))


def mud_step():
    d = .34; t = _t(d); return _norm(np.sin(2 * np.pi * 82 * t) * _env(t, .004, .045) + .6 * _norm(_noise(d, 250, 2600, 13)) * _env(t, .012, .06))


def grind():        # stone on stone
    d = 1.5; t = _t(d); g = np.abs(_band(np.random.default_rng(14).standard_normal(len(t)), 3, 24)); return _norm(_norm(_noise(d, 140, 2400, 15)) * g / g.max() * np.sin(np.pi * t / d) ** .6)


def lock():         # stones locking tight
    d = .5; x = np.zeros(int(d * SR)); r = np.random.default_rng(16)
    for i, at in enumerate((0, .035, .06, .095, .12)):
        t = _t(.12); k = int(at * SR); x[k:k + len(t)] += (.5 + .12 * i) * (np.sin(2 * np.pi * r.uniform(700, 1700) * t) * np.exp(-t * 70) + .6 * np.sin(2 * np.pi * 130 * t) * np.exp(-t * 28))
    return _norm(x)


def glass_smash():  # a window breaking: the crack, then shards ringing as they land
    d = 1.3; t = _t(d); r = np.random.default_rng(31); x = 1.0 * _norm(_noise(d, 1800, 12000, 31)) * _env(t, .002, .05)
    for _ in range(70):
        at = min(d - .16, r.exponential(.26)); L = r.uniform(.04, .15); q = _t(L); f = r.uniform(2300, 8200); k = int(at * SR)
        x[k:k + len(q)] += r.uniform(.08, .42) * (np.sin(2 * np.pi * f * q) + .5 * np.sin(2 * np.pi * f * 1.51 * q)) * np.exp(-q * r.uniform(25, 70))
    return _norm(x)


def debris():       # bricks and stone tumbling to a stop
    d = 1.8; x = np.zeros(int(d * SR)); r = np.random.default_rng(32)
    for _ in range(46):
        at = min(d - .2, r.exponential(.42)); q = _t(.18); k = int(at * SR); a = r.uniform(.2, 1) * np.exp(-at * 1.1); lo = r.uniform(150, 600)
        x[k:k + len(q)] += a * (_norm(_noise(.18, lo, lo * 6, int(r.integers(1e6)))) * _env(q, .001, r.uniform(.012, .04)) + .5 * np.sin(2 * np.pi * r.uniform(90, 260) * q) * np.exp(-q * 40))
    return _norm(x + .10 * _norm(_noise(d, 900, 5000, 33)) * _env(_t(d), .05, .5))


def boom():         # tonnes hitting the street: a sinking low hit and its rolling tail
    d = 2.0; t = _t(d); return _norm(np.sin(2 * np.pi * (62 * t - 9 * t * t)) * _env(t, .004, .35) + .8 * _norm(_noise(d, 40, 320, 34)) * _env(t, .006, .5) + .35 * _norm(_noise(d, 300, 2600, 35)) * _env(t, .003, .09))


EXTRA = {f.__name__: f for f in (squelch, suction, suction_pop, water_rush, bubbles, impact, riser, mud_step, grind, lock, glass_smash, debris, boom)}


def make_extra(sfx_dir: Path) -> None:
    """Write the numpy effects; a changed recipe is written again (the folder is only a cache)."""
    for name, f in EXTRA.items():
        p = sfx_dir / f"{name}.wav"
        if not p.exists() or p.stat().st_mtime < Path(__file__).stat().st_mtime:
            sf.write(str(p), np.repeat(f()[:, None], 2, axis=1).astype("float32"), SR, subtype="FLOAT")


def loud(x: np.ndarray, win=.12) -> float:
    """Loudest short stretch, dB RMS."""
    x = x.mean(axis=1) if x.ndim > 1 else x
    n = max(1, min(len(x), int(win * SR))); c = np.concatenate([[0], np.cumsum(x.astype("float64") ** 2)])
    return 10 * np.log10(((c[n:] - c[:-n]) / n).max() + 1e-12)


def voice_level(voice: Path) -> float:
    """The narrator's level while speaking: median of the 0.12 s windows that hold speech, dB RMS."""
    x, _ = sf.read(str(voice)); x = x.mean(axis=1) if x.ndim > 1 else x; n = int(.12 * SR); r = 10 * np.log10((x[: len(x) // n * n].reshape(-1, n) ** 2).mean(axis=1) + 1e-12)
    return float(np.median(r[r > r.max() - 25]))


def relative_gains(cues: list[dict], sfx_dir: Path, ref: float) -> list[dict]:
    cache = {}
    for c in cues:
        if c["sfx"] not in cache:
            cache[c["sfx"]] = loud(sf.read(str(sfx_dir / f"{c['sfx']}.wav"))[0])
    return [dict(c, gain_db=round(c.get("gain_db", -6) + ref - cache[c["sfx"]], 2)) for c in cues]


def _norm_word(w): return re.sub(r"[^\w']", "", w).lower()


def when(words: list[dict], spec: str) -> float:
    """Start of a spoken word; "crew#2" = its second use."""
    w, _, k = spec.partition("#"); hits = [x["start"] for x in words if _norm_word(x["word"]) == _norm_word(w)]
    if len(hits) < int(k or 1):
        raise SystemExit(f"sound: word '{spec}' is not in the narration")
    return hits[int(k or 1) - 1]


def bed(out: Path, total: float, words: list[dict], sound: dict, ref: float, cfg: dict) -> None:
    t = _t(total); end = when(words, sound["bed_end"]) if sound.get("bed_end") else total
    k = np.clip(t / max(end, 1), 0, 1); x = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((55, .5, 0), (55.4, .4, 1), (82.4, .3, 2), (110, .18, .5), (130.8, .12, 1.4)))
    x += (.05 + .22 * k ** 2) * (np.sin(2 * np.pi * 329.6 * t) + np.sin(2 * np.pi * 349.2 * t)) * (.6 + .4 * np.sin(2 * np.pi * (5 + 2 * k) * t))      # a close, uneasy pair
    beat = np.cumsum((1.1 + 1.1 * k) / SR); ph = beat % 1; x += (.7 + .5 * k) * np.sin(2 * np.pi * 52 * ph / (1.1 + 1.1 * k)) * np.exp(-ph * 9)         # a pulse that speeds up
    g = _db(cfg["bed_start_db"] + (cfg["bed_end_db"] - cfg["bed_start_db"]) * k) * np.minimum(1, t / .25)
    for s in sound.get("stops", []):
        a = when(words, s["word"]) - .10; b = a + s.get("seconds", 1.0); g *= 1 - np.clip((t - a) / .03, 0, 1) * (1 - np.clip((t - b) / .5, 0, 1))
    g *= 1 - np.clip((t - end) / .06, 0, 1); x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * _db(ref) * g
    r = t - end - .05; warm = sum(np.sin(2 * np.pi * f * np.maximum(r, 0)) for f in (130.8, 196, 261.6, 329.6)) * (r > 0) * np.minimum(1, np.maximum(r, 0) / .05) * np.exp(-np.maximum(r, 0) / 1.6)
    x += .5 * warm * _db(ref + cfg["bed_end_db"] + 3)
    sf.write(str(out), np.repeat(x[:, None], 2, axis=1).astype("float32"), SR, subtype="FLOAT")


def audit(work: Path, cues: list[dict], voice_ref: float) -> tuple[int, int, list[str]]:
    """How many cues can be heard in the effects stem: (heard, all, names of the quiet or too loud ones)."""
    x, _ = sf.read(str(work / "sfx_mix.wav")); bad = []
    for c in cues:
        a = int(c["t"] * SR); seg = x[a: a + int(.9 * SR)]
        d = loud(seg) - voice_ref if len(seg) > SR // 8 else -99
        if not -15 <= d <= 5:
            bad.append(f"{c['sfx']}@{c['t']:.1f}s {d:+.0f} dB")
    return len(cues) - len(bad), len(cues), bad
