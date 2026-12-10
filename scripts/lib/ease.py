"""Easing curves and time maps shared by camera.py and motion.py. Pure Python (no bpy).

ease(name)(t) maps 0..1 -> 0..1 (overshoot curves go past 1 and settle back).
Names: linear, in, out, in_out, smooth, smoother, expo_in, expo_out, back_out (overshoot); settle() for impacts.
overshoot(amount) -> curve that peaks at 1 + amount and settles to 1 (amount 0.05 = 5 % past the end).
speed_ramp(points) -> monotone time map through (t, u) points, e.g. [(0, 0), (0.6, 0.85), (1, 1)] = fast
travel for 60 % of the time covering 85 % of the distance, then a slow landing. Visual retiming only:
the shot keeps its length, so narration timing stays authoritative.
"""
import math

RAMPS = {
    # name: (t, u) points. Each is a time map for a move or an animation.
    "fast_then_slow": [(0, 0), (0.45, 0.8), (1, 1)],      # accelerate into a reveal, slow at the detail
    "slow_then_fast": [(0, 0), (0.55, 0.2), (1, 1)],      # build-up, then dive
    "slow_fast_slow": [(0, 0), (0.3, 0.1), (0.7, 0.9), (1, 1)],   # compress the boring middle
}


def _clamp(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


CURVES = {
    "linear": lambda t: t,
    "in": lambda t: t ** 3,
    "out": lambda t: 1 - (1 - t) ** 3,
    "in_out": lambda t: 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2,
    "smooth": lambda t: t * t * (3 - 2 * t),
    "smoother": lambda t: t ** 3 * (t * (6 * t - 15) + 10),
    "expo_in": lambda t: 0.0 if t <= 0 else 2 ** (10 * t - 10),
    "expo_out": lambda t: 1.0 if t >= 1 else 1 - 2 ** (-10 * t),
}
ALIASES = {"ease_in": "in", "ease_out": "out", "ease_in_out": "in_out", "bezier": "in_out"}


def _back_out(c1):
    return lambda t: 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def _back_peak(c1):
    return max(_back_out(c1)(i / 400) for i in range(401)) - 1


def overshoot(amount=0.06):
    """Ease out past the end by `amount` (fraction of the move) and settle. amount 0 = plain ease out."""
    if amount <= 0:
        return CURVES["out"]
    lo, hi = 0.0, 10.0
    for _ in range(40):                       # find the back-out constant that gives this peak
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _back_peak(mid) < amount else (lo, mid)
    return _back_out((lo + hi) / 2)


def settle(amount=0.08, wobbles=3, arrive=0.4):
    """Arrive by `arrive` (fraction of the time) with an ease out, then a damped wobble whose first swing is about
    `amount` past the end, back to exactly 1 (impact, spring)."""
    k = amount / math.exp(-4 / (2 * wobbles))

    def f(t):
        if t < arrive:
            return 1 - (1 - t / arrive) ** 3
        x = (t - arrive) / (1 - arrive)
        return 1 + k * math.sin(wobbles * math.pi * x) * math.exp(-4 * x)
    return f


def ease(name="in_out", amount=None):
    """Curve by name. 'back_out'/'overshoot' use `amount` (default 0.06)."""
    if callable(name):
        return name
    name = ALIASES.get(name, name)
    if name in ("back_out", "overshoot"):
        return overshoot(0.06 if amount is None else amount)
    if name not in CURVES:
        raise KeyError(f"ease: unknown curve '{name}'. Known: {sorted(CURVES) + ['back_out']}")
    return CURVES[name]


def speed_ramp(points):
    """Monotone cubic (Fritsch-Carlson) time map through (t, u) points; accepts a RAMPS name."""
    if isinstance(points, str):
        points = RAMPS[points]
    pts = sorted(points)
    if pts[0] != (0, 0):
        pts = [(0, 0)] + pts
    if pts[-1] != (1, 1):
        pts = pts + [(1, 1)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    n = len(pts)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    for i in range(n - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            k = 3 / math.sqrt(s)
            m[i], m[i + 1] = k * a * d[i], k * b * d[i]

    def f(t):
        t = _clamp(t)
        i = min(max(j for j in range(n - 1) if xs[j] <= t), n - 2)
        h = xs[i + 1] - xs[i]
        s = (t - xs[i]) / h
        h00, h10 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s
        h01, h11 = -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        return h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]
    return f


def timing(easing="in_out", ramp=None, amount=None):
    """Combined map: optional speed ramp (time remap) followed by the easing curve."""
    e = ease(easing, amount)
    if ramp is None:
        return e
    r = speed_ramp(ramp)
    return lambda t: e(r(t))
