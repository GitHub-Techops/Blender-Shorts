"""Three.js scene file for a new Short from its script: python tools/new_scene.py <topic> [set]   (also: make.py scene <topic>)
One function per shot (plus the thumbnail) with the script's words and picture note above it. Never overwrites."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def make(topic: str, kind: str | None = None) -> Path:
    out = ROOT / f"three/topics/{topic}.js"
    if out.exists():
        print(f"{out.name} exists already, left alone"); return out
    s = json.loads((ROOT / f"videos/{topic}/script.json").read_text(encoding="utf-8")); shots = [x for b in s["beats"] for x in b["shots"]]
    kind = kind or (s.get("world") or {}).get("set") or "park"
    if kind not in ("park", "backyard", "street", "city", "forest", "beach"):
        print(f"no ready-made set '{kind}': starting on the park, build your own in the topic file"); kind = "park"
    one = lambda t: " ".join(str(t).split())
    fn, stage = [], []
    for n, x in enumerate(shots, 1):
        cut = x.get("view") == "cutaway"; stage += [n] if cut else []
        fn.append(f"  // {n}: \"{one(x['text'])}\"\n  // {one(x.get('visual_prompt', ''))}\n  {n}(s, t) {{ const T = t.T({n}), k = s / T; t.show('{'stage' if cut else 'main'}', t.male);\n"
                  f"    pose(t.male, {{ at: V(), lean: 6, face: {{ brow: .3 }} }}); const h = headW(t.male);\n"
                  f"    return wob(cam(s, [[0, .5, 1.4, 3.4, h.x, 1.1, h.z, 38], [T, .3, 1.45, 2.4, h.x, 1.25, h.z, 38]], {{ aperture: .006 }}), s); }},")
    n = len(shots) + 1
    fn.append(f"  /** thumbnail (frame({n}, 1)): one person, one strange or dangerous thing, filling the frame; text from script.json \"thumbnail\" */\n"
              f"  {n}(s, t) {{ t.show('main', t.male); pose(t.male, {{ at: V(), jaw: 12, face: {{ sad: 1, brow: .7 }} }}); return cam(0, [[0, .1, 1.6, 2.3, 0, 1.0, 0, 41]], {{ aperture: .004 }}); }},")
    t = (ROOT / "three/topics/_starter.js").read_text(encoding="utf-8")
    for a, b in (("__TITLE__", s["youtube_title"]), ("__TOPIC__", topic), ("__SET__", kind), ("__SCENES__", ", ".join(f"{i}: 'stage'" for i in stage)), ("__SHOTS__", "\n".join(fn))):
        t = t.replace(a, b)
    out.write_text(t, encoding="utf-8", newline="\n"); print(f"{out} written: {len(shots)} shots + thumbnail, set '{kind}'"); return out


if __name__ == "__main__":
    make(*sys.argv[1:3])
