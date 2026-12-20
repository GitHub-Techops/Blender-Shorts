"""Camera and sound plan of 'lightning': one shot per beat (tools/make_long.py plan lightning).

C(target, size, dir, *reframes, snd=[...]) frames an anchor of the chapter's build_world(); size = the anchor's radius
as a share of the half frame height; dir = from the subject toward the camera. R(word, ...) = a new framing when that
word is spoken. cut=True jumps (always between the park and a stage), otherwise the camera glides.
"""


def R(word, target, size, d, cut=False, end=None, occ=1, lens=None, frames=None):
    r = {"word": word, "target": target, "size": size, "end_size": round(end or size * 1.14, 3), "dir": list(d),
         "in": "cut" if cut else "glide", "in_frames": 0 if cut else (frames or 16)}
    if occ > 1:
        r["occurrence"] = occ
    if lens:
        r["lens"] = lens
    return r


def C(target, size, d, *re_, cut=False, end=None, snd=(), lens=42, move=None, frames=18, **kw):
    wc = {"target": target, "size": size, "end_size": round(end or size * 1.18, 3), "dir": list(d), "lens": lens,
          "in": "cut" if cut else "glide", "in_frames": 0 if cut else frames, "rhythm": False, **kw}
    if move:
        wc["move"] = move
    if re_:
        wc["reframe"] = list(re_)
    s = {"world_cam": wc}
    if snd:
        s["sfx"] = [{"sfx": n, "gain_db": g, **({"word": a} if isinstance(a, str) else {"at": a})} for n, a, g in snd]
    return s


PLAN = {}

PLAN[1] = [
    C("shoulder", 0.75, (0.45, -1, 0.12), R("That's", "leo_face", 0.5, (0.42, -1, -0.02)),
      R("bright", "arc", 0.6, (0.1, -1, 0.1)), R("hotter", "leo_mid", 0.75, (-0.15, -1, 0.05)), cut=True,
      snd=[("rain", 0.0, -34), ("pad_dark", 0.0, -26), ("shimmer", 0.0, -14), ("zap", "bright", -14)]),
    C("bowl", 0.55, (0.55, -1, 0.6), R("went", "flying", 0.4, (0.5, -1, 0.25)), snd=[("boing", "back", -18)]),
    C("leo_mid", 0.8, (0.5, -1, 0.05), R("heart", "heart", 0.42, (0.35, -1, 0.02), cut=True),
      R("minute", "maya_face", 0.42, (-0.8, -0.8, 0.05), frames=8), R("years", "pair", 0.8, (0.35, -1, 0.1)),
      snd=[("thump", "heart", -6), ("thump", "stop", -4)]),
    C("leo_mid", 0.7, (0.35, -1, 0.04), R("real", "maya_mid", 0.7, (-0.5, -1, 0.06), occ=2),
      R("back", "wide", 0.8, (0.32, -1, 0.04), frames=26), snd=[("suck", "back", -8), ("whoosh", "hour", -14)]),
]

PLAN[2] = [
    C("wide", 0.8, (0.15, -1, 0.06), R("leo", "both", 0.62, (0.2, -1, 0.14), frames=30), R("far", "bowl", 0.6, (0.3, -1, 0.75)),
      cut=True, snd=[("birds", 0.0, -22), ("pad_warm", 0.0, -28)]),
    C("leo", 0.7, (0.5, -1, 0.05), R("blames", "belly", 0.55, (0.35, -1, 0.1)), snd=[("rumble", "rumble", -8), ("bloop", "stomach", -14)]),
    C("map_storm", 0.6, (0.1, -1, 0.5), R("ten", "map", 1.2, (0.1, -1, 0.75), frames=22), R("lightning", "map_picnic", 0.6, (0.35, -1, 0.45)),
      cut=True, snd=[("rumble", "hear", -10), ("pop", "ten", -12), ("zap", "lightning", -8), ("thunder", "storm", -14)]),
    C("maya", 0.75, (-0.35, -1, -0.02), R("hear", "leo", 0.7, (0.35, -1, 0.08)), R("reach", "both", 0.72, (0.1, -1, 0.12)), cut=True),
    C("both", 0.75, (0.05, -1, 0.1), R("negotiating", "leo", 0.68, (0.3, -1, 0.03)), R("clouds", "horizon", 0.85, (0.1, -1, 0.02)),
      R("potato", "bowl", 0.65, (0.2, -1, 0.65)), snd=[("rustle", "packing", -14), ("boing", "potato", -20)]),
    C("horizon", 0.8, (0.2, -1, 0.0), R("count", "count", 0.8, (0.3, -1, 0.05)), R("plenty", "count", 0.95, (0.35, -1, 0.0)),
      snd=[("crack", "flash", -8), ("tick", "five", -8), ("tick", "mile", -8), ("ding", "fifteen", -12), ("thunder", "three", -12)]),
    C("count", 0.75, (0.3, -1, 0.03), R("wrong", "leo_face", 0.66, (-0.25, -1, -0.1)), R("next", "wide", 0.75, (0.15, -1, -0.02), frames=24),
      snd=[("wind", "wrong", -16), ("rumble", "next", -10)]),
]
PLAN[3] = [
    C("cloud_in", 0.8, (0.1, -1, 0.0), R("ice", "hit", 0.7, (-0.2, -1, 0.05), end=0.95), R("every", "cloud_in", 0.95, (0.25, -1, -0.1)), cut=True,
      snd=[("rain", 0.0, -30), ("pad_dark", 0.0, -26), ("tick", "ice", -8), ("tick", "soft", -8), ("zap", "colliding", -14), ("zap", "charge", -14)]),
    C("base", 0.8, (0.15, -1, -0.35), R("ground", "all", 0.95, (0.1, -1, 0.02), frames=26), R("tree", "tree_mid", 0.8, (0.2, -1, 0.0)),
      R("leo", "leo_mid", 0.85, (0.2, -1, 0.05)), cut=True, snd=[("shimmer", "negative", -10), ("shimmer", "positive", -10), ("pop", "leo", -12)]),
    C("maya_tree", 0.8, (-0.3, -1, 0.05), R("hair", "maya_head", 0.62, (-0.25, -1, 0.0)), R("funny", "leo_laugh", 0.75, (0.5, -1, 0.02)),
      R("warnings", "maya_head", 0.55, (-0.1, -1, 0.05), end=0.75), cut=True, snd=[("shimmer", "hair", -8), ("sting", "warnings", -14)]),
    C("lead_top", 0.8, (0.1, -1, -0.3), R("thin", "lead_mid", 0.85, (0.05, -1, -0.22), frames=24), cut=True,
      snd=[("zap", "started", -8), ("crack", "stepped", -10), ("crack", "leader", -10), ("crack", "charge", -10), ("crack", "jumps", -8), ("wind", "thousand", -18)]),
    C("lead_low", 0.8, (-0.15, -1, -0.12), R("feels", "pair", 0.9, (0.1, -1, -0.03), frames=24),
      snd=[("crack", "aiming", -12), ("crack", "idea", -12), ("crack", "close", -10)]),
    C("treetop", 0.7, (0.2, -1, -0.12), R("lamp", "lamptop", 0.65, (0.0, -1, -0.05)), R("tiny", "leo_top", 0.6, (0.35, -1, 0.0)),
      R("hands", "pair", 0.95, (0.12, -1, -0.02), frames=24), snd=[("zap", "spark", -8), ("zap", "lamp", -10), ("bloop", "tiny", -10)]),
]
PLAN[4] = [
    C("treetop", 0.7, (0.3, -1, -0.2), R("sounds", "trunk_mid", 0.5, (0.45, -1, -0.05), frames=24),
      R("standing", "leo_mid", 0.7, (0.4, -1, 0.03), frames=20), cut=True, snd=[("zap", "tree", -8)]),
    C("run", 0.72, (0.2, -1, 0.12), R("Sheltering", "leo_proud", 0.62, (0.4, -1, 0.02)), cut=True, move="follow",
      snd=[("rustle", 0.12, -14)]),
    C("leo_mid", 0.62, (0.75, -1, 0.0), R("safest", "leo_face", 0.6, (0.5, -1, 0.0)),
      R("tallest", "tree_all", 0.85, (0.3, -1, 0.02), frames=24), snd=[("thump", "roof", -16), ("ding", "review", -14)]),
    C("trunk_mid", 0.75, (0.5, -1, 0.05), R("current", "trunk_low", 0.7, (0.55, -1, 0.1)),
      R("bark", "trunk_low", 0.5, (0.75, -1, 0.15)), snd=[("zap", "current", -6), ("hiss", "boiling", -8), ("crack", "bark", -2),
                                                          ("rip", "explodes", -6)]),
    C("gap", 0.7, (0.25, -1, 0.08), R("better", "leo_water", 0.75, (0.35, -1, 0.04)), R("bowl", "bowl", 0.5, (0.5, -1, 0.5)),
      snd=[("bloop", "better", -10), ("splash", "salt", -14)]),
    C("gap", 0.8, (0.2, -1, 0.1), R("side", "arc", 0.65, (0.1, -1, 0.1)), R("started", "shoulder", 0.75, (0.45, -1, 0.12)),
      snd=[("zap", "jumps", -4), ("shimmer", "moment", -12)]),
]
PLAN[5] = [
    C("leo_tag", 0.72, (0.35, -1, 0.04), R("blink", "leo_tag", 0.95, (0.45, -1, 0.0)), cut=True,
      snd=[("pad_dark", 0.0, -26), ("crack", "run", 0), ("thunder", "run", -6), ("zap", "over", -8), ("tick", "blink", -8)]),
    C("fig", 0.8, (0.25, -1, 0.05), R("skims", "fig_top", 0.75, (-0.35, -1, 0.05)), R("straight", "fig_legs", 0.75, (0.3, -1, 0.0)), cut=True,
      snd=[("sizzle", "skims", -4), ("zap", "ground", -6)]),
    C("fig_top", 0.75, (0.2, -1, 0.03), R("electricity", "arm", 0.75, (-0.3, -1, 0.05)), R("neither", "fig_top", 0.6, (0.1, -1, 0.05)),
      snd=[("bloop", "small", -14), ("bloop", "polite", -14), ("zap", "neither", -4), ("sizzle", "neither", -6)]),
    C("fig", 0.85, (0.15, -1, 0.02), R("jolt", "throw", 0.75, (0.5, -1, 0.08), cut=True),
      snd=[("zap", "fires", -4), ("crack", "pulls", -2), ("whoosh", "throw", -6), ("stamp", "them", -2)]),
    C("heart", 0.75, (0.2, -1, 0.05), R("same", "heart", 0.92, (-0.15, -1, 0.05)), R("flat", "heart_line", 0.8, (0.0, -1, 0.05)), cut=True,
      snd=[("heartbeat", 0.4, -2), ("heartbeat", "chest", -2), ("heartbeat", "same", -2), ("zap", "moment", -4), ("flatline", "nothing", -2)]),
    C("shell", 0.7, (0.3, -1, 0.02), R("thunder", "tree_far", 0.85, (0.2, -1, 0.02)), R("foot", "canal", 0.78, (-0.3, -1, 0.1), cut=True),
      R("tear", "drum", 0.8, (-0.6, -1, 0.08)), cut=True, snd=[("crack", "explodes", 0), ("thunder", "explodes", -2), ("rumble", "miles", -8), ("rip", "tear", -6)]),
    C("rings", 0.8, (0.15, -1, 0.3), R("every", "maya_mid", 0.75, (-0.5, -1, 0.08), frames=26), R("maya", "maya_shoes", 0.7, (-0.5, -1, 0.15)), cut=True,
      snd=[("rain", 0.0, -30), ("buzz", "ground", -14), ("shimmer", "spreads", -10)]),
]
PLAN[6] = [
    C("strike", 0.85, (0.15, -1, 0.04), R("hurts", "circle", 0.8, (0.2, -1, 0.42), frames=30), cut=True,
      snd=[("rain", 0.0, -28), ("pad_dark", 0.0, -25), ("thunder", 0.1, -6), ("buzz", "hurts", -14)]),
    C("maya_legs", 0.75, (-0.15, -1, 0.1), R("far", "maya_mid", 0.7, (-0.3, -1, 0.05)), R("knees", "maya_low", 0.75, (-0.45, -1, 0.0)), cut=True,
      snd=[("zap", "leg", -6), ("stamp", "buckle", -4), ("flatline", "ringing", -8)]),
    C("leo_body", 0.75, (0.35, -1, 0.25), R("breathing", "leo_face", 0.6, (0.3, -1, 0.35)), R("thought", "pair", 0.75, (0.1, -1, 0.1)),
      R("touch", "hand", 0.7, (0.3, -1, 0.12)), cut=True),
    C("pair", 0.75, (0.1, -1, 0.12), R("body", "leo_lying", 0.72, (0.1, -1, 0.5)), R("safe", "hand", 0.62, (0.2, -1, 0.15)),
      R("wondering", "maya_face", 0.6, (0.15, -1, -0.02)), snd=[("suck", "store", -12), ("ding", "safe", -18)]),
    C("maya_face", 0.65, (0.25, -1, -0.15), R("storm", "sky", 0.8, (0.0, -1, -0.25), frames=20), R("next", "maya_face", 0.6, (0.1, -1, -0.1), frames=20),
      snd=[("crack", "storm", -10), ("thunder", "storm", -8)]),
    C("phone", 0.55, (0.15, -1, 0.7), R("pushing", "cpr", 0.75, (0.25, -1, 0.1)), R("hard", "cpr_hands", 0.7, (0.5, -1, 0.15)), cut=True,
      snd=[("bloop", "calls", -12), ("thump", "pushing", -10), ("thump", "middle", -10), ("thump", "chest", -10), ("thump", "hard", -8), ("thump", "fast", -8)]),
]
PLAN[7] = [
    C("chest_x", 0.75, (0.25, -1, 0.04), R("spark", "heart", 0.6, (0.15, -1, 0.05)), R("starts", "heart", 0.7, (-0.15, -1, 0.05)), cut=True,
      snd=[("pad_dark", 0.0, -24), ("tick", "spark", -4), ("heartbeat", "starts", -2)]),
    C("heart", 0.62, (0.1, -1, 0.05), R("movie", "dream", 0.85, (0.1, -1, 0.1), cut=True), R("ask", "dream_bowl", 0.7, (0.3, -1, 0.25)),
      snd=[("heartbeat", "beat", -2), ("heartbeat", "another", -2), ("pop", 0.94, -4)]),
    C("fig_top", 0.75, (-0.2, -1, 0.02), R("base", "stem", 0.75, (0.1, -1, 0.02), frames=26), R("longer", "lungs_x", 0.8, (0.25, -1, 0.03), frames=24), cut=True,
      snd=[("heartbeat", 0.06, -6), ("thump", "knocked", -6), ("heartbeat", "heart", -6)]),
    C("vessel", 0.75, (0.12, -1, 0.1), R("breathes", "vessel", 0.85, (-0.2, -1, -0.05)), R("time", "vessel", 1.0, (0.0, -1, 0.15), occ=2), cut=True,
      snd=[("heartbeat", 0.05, -4), ("heartbeat", 0.25, -6), ("heartbeat", 0.5, -8), ("heartbeat", 0.8, -12)]),
    C("leo_face", 0.6, (0.3, -1, 0.35), R("quiet", "cpr", 0.72, (0.15, -1, 0.1), frames=22), cut=True, snd=[("rain", 0.0, -26)]),
    C("cpr", 0.75, (-0.25, -1, 0.12), R("only", "phone", 0.6, (0.15, -1, 0.7)), R("breathing", "maya_face", 0.62, (0.15, -1, 0.0)),
      snd=[("thump", 0.15, -14), ("thump", 0.3, -14), ("rumble", 0.5, -14)]),
    C("breath", 0.75, (0.2, -1, 0.1), R("breathes", "big_lungs", 0.8, (0.1, -1, 0.02), cut=True), R("pushing", "cpr", 0.72, (-0.2, -1, 0.15), cut=True), cut=True,
      snd=[("rain", 0.0, -28), ("wind", "breathes", -8), ("wind", "two", -8), ("thump", "pushing", -10)]),
    C("cpr", 0.72, (0.2, -1, 0.1), R("moves", "ribs", 0.7, (0.25, -1, 0.15)), snd=[("rain", 0.0, -28), ("shimmer", "moves", -10), ("pad_warm", "moves", -18)]),
]
PLAN[8] = [
    C("garden", 0.8, (0.15, -1, 0.06), R("afternoon", "leo_face", 0.7, (-0.1, -1, 0.0)), R("question", "pair_tag", 0.8, (0.05, -1, 0.02)), cut=True,
      snd=[("birds", 0.0, -20), ("pad_warm", 0.0, -26), ("tick", "nine", -10), ("ding", "answers", -14)]),
    C("legs", 0.8, (0.2, -1, 0.05), R("blue", "thigh", 0.8, (-0.2, -1, 0.05)), R("blood", "thigh", 0.65, (0.15, -1, 0.0)), R("nerves", "legs", 0.85, (0.1, -1, 0.02)), cut=True,
      snd=[("suck", "blue", -12), ("zap", "lightning", -10), ("crack", "clamp", -14)]),
    C("legs", 0.78, (-0.2, -1, 0.05), R("most", "feet", 0.75, (0.3, -1, 0.15)), R("name", "word", 0.8, (0.0, -1, 0.02)),
      snd=[("whoosh", "back", -14), ("bloop", "most", -12), ("pop", "keraunoparalysis", -8)]),
    C("shoulder", 0.75, (0.15, -1, 0.05), R("branching", "fern", 0.75, (-0.12, -1, 0.05)), cut=True, snd=[("shimmer", "fern", -8)]),
    C("shoulder", 0.65, (-0.15, -1, 0.05), R("guess", "fern", 0.7, (0.1, -1, 0.08)), R("leaking", "fern_macro", 0.7, (0.15, -1, 0.1)), R("hours", "shoulder", 0.7, (0.0, -1, 0.03)),
      R("only", "pair", 0.75, (-0.1, -1, 0.06), cut=True), snd=[("bloop", "leaking", -12), ("tick", "hours", -8), ("tick", "days", -8), ("birds", "only", -20)]),
]
PLAN[9] = [
    C("ten", 0.8, (0.05, -1, 0.35), R("ended", "ten_leo", 0.7, (0.15, -1, 0.03), frames=28), cut=True, snd=[("pad_warm", 0.0, -26), ("pop", "nine", -12)]),
    C("walk", 0.75, (0.1, -1, 0.06), R("remember", "leo_mid", 0.75, (0.2, -1, 0.03)), R("sleep", "leo_face", 0.6, (-0.15, -1, 0.0)), R("loud", "leo_mid", 0.8, (0.1, -1, 0.02)),
      R("burn", "hands", 0.7, (0.15, -1, 0.55)), cut=True, snd=[("birds", 0.0, -22), ("crack", "sounds", -4), ("stamp", "sounds", -4), ("sizzle", "burn", -8)]),
    C("brain", 0.7, (0.15, -1, 0.05), R("trouble", "arm", 0.8, (-0.15, -1, 0.05), frames=24), cut=True,
      snd=[("ding", "normal", -12), ("buzz", "signals", -14), ("bloop", "travel", -12), ("bloop", "hard", -12)]),
    C("party", 0.75, (0.05, -1, 0.03), R("powers", "pointing", 0.75, (0.1, -1, 0.04)), cut=True, snd=[("birds", 0.0, -22), ("boing", 0.93, -16)]),
    C("pair", 0.72, (0.12, -1, 0.06), R("fine", "pair", 0.85, (0.0, -1, 0.03)), R("hardest", "sit_face", 0.6, (0.12, -1, 0.0)), cut=True,
      snd=[("birds", 0.0, -24), ("pad_warm", 0.0, -24)]),
    C("table", 0.75, (0.25, -1, 0.15), R("item", "page", 0.8, (0.0, 0.35, 1), cut=True), R("remember", "page_top", 0.7, (0.0, 0.35, 1)), cut=True,
      snd=[("birds", 0.0, -24), ("rustle", "writes", -12), ("ding", "remember", -14)]),
]
PLAN[10] = [
    C("leo_lying", 0.75, (0.2, -1, 0.2), R("back", "leo_mid", 0.72, (0.1, -1, 0.03), frames=20), cut=True,
      snd=[("rain", 0.0, -28), ("pad_dark", 0.0, -26), ("suck", "back", -6)]),
    C("leo_all", 0.78, (0.15, -1, 0.05), R("people", "crouch", 0.72, (0.25, -1, 0.05)), R("says", "wide", 0.85, (0.1, -1, 0.05), frames=22),
      R("only", "leo_all", 0.8, (0.05, -1, 0.02), frames=20), snd=[("thunder", "doesn't", -4), ("crack", "doesn't", -2), ("boing", "shorter", -14), ("suck", 0.93, -8)]),
    C("rug", 0.75, (0.1, -1, 0.35), R("ground", "wide", 0.8, (0.1, -1, 0.2), frames=22), R("exactly", "rug_face", 0.62, (0.2, -1, 0.35)),
      snd=[("stamp", "flat", -8), ("crack", "worse", -2), ("thunder", "worse", -6), ("buzz", "ground", -14), ("suck", 0.93, -8)]),
    C("cover", 0.78, (0.12, -1, 0.02), R("tent", "tent", 0.78, (0.1, -1, 0.06)), R("never", "tent", 0.6, (0.05, -1, 0.04)), cut=True,
      snd=[("crack", "tree", -3), ("pop", "shelter", -10), ("crack", "shelter", -3), ("pop", "tent", -10), ("crack", "tent", -3), ("suck", 0.94, -8)]),
    C("leo_all", 0.75, (-0.12, -1, 0.04), R("lightning", "wide", 0.85, (0.1, -1, 0.04), frames=20), R("belt", "leo_mid", 0.72, (0.12, -1, 0.02)),
      R("tall", "wide", 0.9, (0.2, -1, 0.0), frames=24), snd=[("whoosh", "throw", -10), ("whoosh", "metal", -10), ("stamp", "metal", -10), ("crack", "care", -3), ("boing", "belt", -14)]),
    C("car", 0.75, (0.15, -1, 0.1), R("current", "car_high", 0.82, (-0.12, -1, 0.1)), R("sits", "cabin", 0.75, (0.05, -1, 0.06)), cut=True,
      snd=[("rain", 0.0, -28), ("crack", "current", 0), ("thunder", "current", -5), ("sizzle", "outside", -8)]),
    C("car_high", 0.8, (0.1, -1, 0.06), R("thunder", "cabin", 0.75, (-0.1, -1, 0.06)), R("whole", "car_high", 0.85, (0.1, -1, 0.06)), R("real", "picnic", 0.8, (0.1, -1, 0.1), cut=True),
      R("half", "horizon", 0.85, (0.1, -1, 0.02)),
      snd=[("tick", "thirty", -8), ("clunk", "rain", -6), ("ding", "whole", -12), ("birds", "real", -22), ("rumble", "half", -10)]),
]
PLAN[11] = [
    C("crowd", 0.85, (0.0, -1, 0.75), R("comforting", "tiny_roy", 0.75, (0.1, -1, 0.4), frames=34), cut=True, snd=[("pad_warm", 0.0, -26), ("rumble", "unless", -12), ("zap", "sullivan", -6)]),
    C("roy", 0.78, (0.1, -1, 0.02), R("survived", "roy_face", 0.6, (-0.1, -1, 0.0)), R("people", "walkers", 0.8, (0.05, -1, 0.04)), cut=True,
      snd=[("birds", 0.0, -24), ("zap", "seven", -4), ("zap", "between", -4), ("zap", "nineteen", -4), ("zap", "survived", -4), ("boing", "nervous", -18)]),
    C("wide", 0.8, (0.12, -1, 0.05), R("soft", "leo", 0.65, (0.25, -1, 0.04), frames=24), cut=True, snd=[("birds", 0.0, -20), ("rumble", "rumble", -8)]),
    C("maya", 0.75, (0.05, -1, 0.08), R("already", "cabin", 0.75, (0.08, -1, 0.04), cut=True), cut=True, snd=[("rumble", "rumble", -8), ("clunk", "seatbelt", -6)]),
    C("pack", 0.75, (0.1, -1, 0.05), R("leaves", "salad", 0.6, (0.15, -1, 0.3), cut=True, end=0.45), cut=True,
      snd=[("birds", 0.0, -24), ("crack", 0.79, 0), ("thunder", 0.8, -2)]),
]
