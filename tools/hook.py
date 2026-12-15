"""Hooks from the story (2026-12-15, after the channel's Studio analytics).

Why: every explainer stalled at ~1K views (YouTube's first test batch). The gate is the swipe decision: only
48-63 % stayed to watch (breakouts: 61-78 %), and Fever's retention fell from 106 % at 0:04 to 44 % at 0:17,
where a joke / slow setup sat before the first fact. Bees held 78 % viewed but only 54 % stayed and still stopped.

So a script carries a "story" block and this module
  - generates hook lines from it (templates; the writer picks or rewrites one), and
  - checks the hook rules (config/narration_style.json "hook"), run by tools/validate_manifest.py:
      * the hook beat is short: the first fact starts within ~6 s (hook_max_words at 3.6 words/s);
      * the hook names the story's object (what frame 1 shows is what the voice talks about);
      * frame 1 is the hook frame: shot 1 aims at story.hook_anchor, comes in on a cut, is already close
        (no slow push-in from a wide shot), and its visual_prompt says what moves from frame 1.

story = {
  "situation": "you open a soda",            # after If/When, second person
  "object": "that tab",                      # the thing frame 1 shows and the hook names
  "secret": "does two jobs",                 # the gap the video pays off (optional)
  "instinct": "jump right before it hits",   # what viewers think they would do (optional)
  "payoff_beat": 3,                          # beat index that answers the gap
  "hook_anchor": "thumb"                     # world anchor framed in shot 1 (single-set videos)
}
Usage: python tools/hook.py videos/<topic>    (candidates + check results)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TEMPLATES = [   # {opener} = If / When; only templates whose fields the story has are used
    ("hidden", "{opener} {situation}, {object} {secret}, and you've only ever noticed one."),
    ("hidden", "{opener} {situation}, {object} {secret}. You've never once noticed."),
    ("instinct", "{opener} {situation}, your plan is to {instinct}. Bold plan. Here's the math."),
    ("instinct", "{opener} {situation}, you'd {instinct}. Here's what that actually does."),
    ("unseen", "{opener} {situation}, the real work happens where you can't see it: {object}."),
    ("stakes", "{opener} {situation}, {object} decides how this ends. Watch it."),
]


def rules() -> dict:
    style = json.loads((ROOT / "config" / "narration_style.json").read_text(encoding="utf-8"))
    return style["hook"]


def words(text: str) -> list[str]:
    return text.split()


def generate(story: dict) -> list[tuple[str, str]]:
    """Hook lines from the story fields, best-first, each under the hook word budget."""
    r = rules()
    out = []
    for opener in ("When", "If"):
        for kind, t in TEMPLATES:
            need = set(re.findall(r"{(\w+)}", t)) - {"opener"}
            if not all(story.get(k) for k in need):
                continue
            vals = {k: story[k] for k in need}
            if "object" in need and "situation" in need and _stem(story["object"].split()[-1]) in \
                    {_stem(w) for w in story["situation"].split()}:
                if t.rstrip(".").endswith("{object}"):
                    continue                                       # a line ending on a pronoun reads wrong
                vals["object"] = "they" if _plural(story["object"]) else "it"     # no "mosquitoes ... mosquitoes"
            line = t.format(opener=opener, **vals)
            if _plural(story.get("object", "")) or vals.get("object") == "they":
                line = line.replace(" decides ", " decide ")
            line = line[0].upper() + line[1:]
            if len(words(line)) <= r["max_words"] and line not in [x for _, x in out]:
                out.append((kind, line))
    # "If" reads better for a hypothetical danger, "When" for an everyday action
    hypo = bool(story.get("instinct"))
    out.sort(key=lambda kl: (kl[1].startswith("When") == hypo, kl[0] != ("instinct" if hypo else "hidden")))
    return out


def _plural(obj: str) -> bool:
    last = obj.split()[-1].lower() if obj.split() else ""
    return last.endswith("s") and not last.endswith("ss")


def _stem(w: str) -> str:
    return re.sub(r"[^a-z]", "", w.lower())


def check(script: dict) -> list[str]:
    """Hook rule violations (empty list = ok). Scripts without a 'story' get one error asking for it."""
    r, out = rules(), []
    story = script.get("story")
    if not story:
        return ["hook: add a 'story' block (situation, object, payoff_beat, hook_anchor): tools/hook.py"]
    beats = script["beats"]
    hook = beats[0]["narration"]
    n = len(words(hook))
    if n > r["max_words"]:
        out.append(f"hook: beat 0 is {n} words (~{n / 3.6:.1f} s); the first fact must start by "
                   f"~{r['max_words'] / 3.6:.0f} s, so at most {r['max_words']} words")
    obj = [_stem(w) for w in words(story.get("object", "")) if len(_stem(w)) > 3]
    if obj and not any(o in {_stem(w) for w in words(hook)} for o in obj):
        out.append(f"hook: the hook line never names the story object '{story['object']}' (frame 1 shows it)")
    pb = story.get("payoff_beat")
    if pb is None or not 0 < pb < len(beats):
        out.append("hook: story.payoff_beat must be the index of a later beat that answers the hook")
    s1 = beats[0]["shots"][0]
    if "frame 1" not in s1.get("visual_prompt", "").lower():
        out.append("hook: shot 1 visual_prompt must say what is on screen and moving from frame 1")
    wc = s1.get("world_cam")
    if wc and script.get("world"):
        if story.get("hook_anchor") and wc.get("target") != story["hook_anchor"]:
            out.append(f"hook: shot 1 world_cam.target is '{wc.get('target')}', story.hook_anchor is "
                       f"'{story['hook_anchor']}'")
        if wc.get("in", "cut") != "cut":
            out.append("hook: shot 1 must open on a cut (no transition into the first frame)")
        if wc.get("size", 0) < r["min_frame_size"]:
            out.append(f"hook: shot 1 starts too wide (size {wc.get('size')} < {r['min_frame_size']}): "
                       "start close on the hook object")
    return out


def main(vdir: str) -> None:
    script = json.loads((ROOT / vdir / "script.json").read_text(encoding="utf-8"))
    story = script.get("story") or {}
    print("story:", json.dumps(story, ensure_ascii=False))
    print("\ncurrent hook:", script["beats"][0]["narration"])
    print("\ncandidates:")
    for kind, line in generate(story):
        print(f"  [{kind}] ({len(words(line))} w) {line}")
    errs = check(script)
    print("\ncheck:", "ok" if not errs else "")
    for e in errs:
        print("  " + e)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1])
