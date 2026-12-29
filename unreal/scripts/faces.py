"""Facial expressions as animation curves (0..1) for the finished people in /Game/Cast. Both sides are never quite equal: real fear is uneven."""
import unreal
def lr(k, l, r=None): return {k + "L": l, k + "R": l if r is None else r}
def expr(*parts):
    d = {}; [d.update(p) for p in parts]; return d
FEAR = {
    # seen something: brows up and pulled together, eyes wide, breath held, lips just parted
    "alarm": expr(lr("browRaiseIn", .85, .75), lr("browRaiseOuter", .35, .28), lr("browLateral", .55, .6), lr("eyeWiden", .7, .75), lr("eyeUpperLidUp", .35), lr("mouthStretch", .22, .3), lr("mouthLowerLipDepress", .18, .22), dict(jawOpen=.16), lr("noseNostrilDilate", .4), lr("neckStretch", .25)),
    # terror: mouth pulled wide and down, neck cords out
    "terror": expr(lr("browRaiseIn", 1, .9), lr("browRaiseOuter", .45, .35), lr("browLateral", .75, .8), lr("eyeWiden", .95, 1), lr("eyeUpperLidUp", .5), lr("eyeCheekRaise", .12), lr("mouthStretch", .38, .48), lr("mouthLowerLipDepress", .16, .2), lr("mouthUpperLipRaise", .1, .16), lr("mouthCornerDepress", .12, .08), dict(jawOpen=.3), lr("noseNostrilDilate", .7), lr("neckStretch", .6, .7)),
    # shouting while running
    "shout": expr(lr("browRaiseIn", .8, .7), lr("browLateral", .8), lr("browDown", .2), lr("eyeWiden", .75), lr("eyeCheekRaise", .3), lr("mouthStretch", .6, .5), lr("mouthLowerLipDepress", .55), lr("mouthUpperLipRaise", .45, .4), dict(jawOpen=.62), lr("noseNostrilDilate", .8), lr("neckStretch", .8)),
    # coughing in the dust: eyes squeezed, mouth open
    "cough": expr(lr("eyeSquintInner", .9), lr("eyeBlink", .55, .6), lr("browDown", .8), lr("browLateral", .5), lr("noseWrinkle", .5), lr("eyeCheekRaise", .6), lr("mouthStretch", .3), lr("mouthLowerLipDepress", .3), dict(jawOpen=.42), lr("neckStretch", .5)),
    "squint": expr(lr("eyeSquintInner", 1, .9), lr("eyeBlink", .32, .4), lr("browDown", .7, .85), lr("browLateral", .45), lr("noseWrinkle", .25), lr("eyeCheekRaise", .4), lr("mouthPressU", .3), lr("mouthPressD", .3), lr("mouthCornerDepress", .25, .1)),
    "shut": expr(lr("eyeBlink", 1), lr("eyeSquintInner", .8), lr("browDown", .75), lr("browLateral", .5), lr("eyeCheekRaise", .5), lr("noseWrinkle", .35)),
    # out of breath
    "gasp": expr(lr("browRaiseIn", .8, .7), lr("browLateral", .75), lr("eyeSquintInner", .4), lr("eyeWiden", .1), lr("mouthStretch", .3, .24), lr("mouthLowerLipDepress", .35), lr("mouthUpperLipRaise", .2), dict(jawOpen=.5), lr("noseNostrilDilate", 1), lr("neckStretch", .6)),
    "smile": expr(lr("mouthCornerPull", .75, .66), lr("mouthDimple", .2), lr("eyeCheekRaise", .5), lr("eyeSquintInner", .25), lr("browRaiseIn", .3), lr("browRaiseOuter", .2), lr("mouthUpperLipRaise", .22), lr("mouthLowerLipDepress", .2), dict(jawOpen=.13)),
    "stare": expr(lr("eyeWiden", 1), lr("eyeUpperLidUp", .5), lr("browRaiseIn", .6), lr("browRaiseOuter", .6), lr("mouthPressU", .4), lr("mouthPressD", .4)),
    "lookup": expr(lr("browRaiseIn", 1, .9), lr("browRaiseOuter", .5, .4), lr("browLateral", .7), lr("eyeWiden", 1), lr("eyeLookUp", .55), lr("mouthStretch", .35, .45), lr("mouthLowerLipDepress", .2), dict(jawOpen=.3), lr("noseNostrilDilate", .6), lr("neckStretch", .5))}
def sequence(name, skeleton, keys, seconds, fps=30, mesh=None):
    """keys = [(time, expression dict)]: an AnimSequence /Game/Anim/<name>"""
    path = f"/Game/Anim/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path): unreal.EditorAssetLibrary.delete_asset(path)
    f = unreal.AnimSequenceFactory(); f.target_skeleton = skeleton
    if mesh: f.preview_skeletal_mesh = mesh
    a = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, "/Game/Anim", unreal.AnimSequence, f); c = a.controller
    c.open_bracket("face", False); c.set_frame_rate(unreal.FrameRate(fps, 1), False); c.set_number_of_frames(unreal.FrameNumber(round(seconds * fps)), False); c.close_bracket(False)
    L = unreal.AnimationLibrary
    for k in sorted({k for _, e in keys for k in e}):
        n = "CTRL_expressions_" + k; L.add_curve(a, n, unreal.RawCurveTrackTypes.RCT_FLOAT, False); L.add_float_curve_keys(a, n, [t for t, _ in keys], [e.get(k, 0.0) for _, e in keys])
    unreal.EditorAssetLibrary.save_loaded_asset(a); return a

def acted(beats, seconds, step=1 / 15, seed=3):
    """beats = [(time, name or None, strength)] -> keys: eased between beats, plus breath, tremble, small eye darts and blinks, so a held face never freezes"""
    import math, random; R = random.Random(seed); ph = {}; out = []; n = round(seconds / step)
    darts = []; t = 0.0
    while t < seconds: darts.append((t, R.uniform(-.16, .16), R.uniform(-.05, .08))); t += R.uniform(.25, .7)
    blinks = [b for b in (.35, 1.05) if b < seconds]
    for i in range(n + 1):
        t = i * step; a = [b for b in beats if b[0] <= t][-1]; z = next((b for b in beats if b[0] > t), a)
        k = 0 if z is a else (t - a[0]) / (z[0] - a[0]); k = k * k * (3 - 2 * k); e = {}
        for b, w in ((a, 1 - k), (z, k)):
            for q, v in (FEAR[b[1]] if b[1] else {}).items(): e[q] = e.get(q, 0) + v * b[2] * w
        fear = min(1, sum(e.values()) / 6)
        for q in list(e): p = ph.setdefault(q, R.uniform(0, 6.28)); e[q] = max(0, min(1, e[q] * (1 + .07 * fear * math.sin(t * 9 + p) + .04 * math.sin(t * 23 + p))))
        e["jawOpen"] = max(0, e.get("jawOpen", 0) + .05 * fear * math.sin(t * 11))
        d = [x for x in darts if x[0] <= t][-1]; h, v = d[1] * (.4 + fear), d[2]
        for side in "LR": e["eyeLookLeft" + side] = max(0, h); e["eyeLookRight" + side] = max(0, -h); e["eyeLookUp" + side] = max(e.get("eyeLookUp" + side, 0), v); e["eyeLookDown" + side] = max(0, -v); e["eyeBlink" + side] = max([e.get("eyeBlink" + side, 0)] + [max(0, 1 - abs(t - b) / .1) for b in blinks])
        out.append((t, e))
    return out
