"""Make a logo-free, recoloured outfit texture from a MakeHuman CC0 suit (for the cast in scripts/lib/character.py).

Usage: python tools/make_outfit.py <preset>        presets below; writes assets/characters/<cast>/<file>.png
Logos are painted out with plain fabric copied from lower on the same panel (vertical offset), then the shirt
area is dyed: white/light fabric -> target colour times the fabric's own shading (folds stay), coloured fabric ->
hue rotated. Jeans (below `shirt_rows`) are untouched. A *_preview.png is written next to it.
(tools/make_woman_tee.py made the woman's coral tee the same way and is kept as is.)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
MPFB = Path.home() / "AppData/Roaming/Blender Foundation/Blender/5.2/extensions/.user/user_default/mpfb/data/clothes"

PRESETS = {
    # cast "man": white tee (male_casualsuit06), front + back logo and a sleeve mark -> forest green
    "man": {"suit": "male_casualsuit06", "out": "characters/man/man_outfit_diffuse.png",
            "logos": [(250, 420, 900, 1280, 230), (240, 330, 400, 600, 230), (300, 360, 1495, 1545, 120)],
            "shirt_rows": 860, "dye": (46, 112, 74), "mode": "white"},
    # cast "child": blue tee with orange trims (male_casualsuit04), front logo -> plain purple tee
    "child": {"suit": "male_casualsuit04", "out": "characters/child/child_outfit_diffuse.png",
              "logos": [(205, 480, 1000, 1290, 0, -820)], "shirt_rows": 790, "dye": (124, 74, 176), "mode": "any"},
}


def build(p):
    src = MPFB / p["suit"] / f"{p['suit']}_diffuse.png"
    im = np.array(Image.open(src).convert("RGB")).astype(np.float32)
    F = 24                                                  # feather (px) so the patch has no visible edge
    for y0, y1, x0, x1, dy, *dx in p["logos"]:          # (rows, cols, source offset down [, sideways])
        dx = dx[0] if dx else 0
        mask = Image.new("L", (im.shape[1], im.shape[0]), 0)
        mask.paste(255, (x0, y0, x1, y1))
        m = np.array(mask.filter(ImageFilter.GaussianBlur(F / 2)), np.float32)[..., None] / 255.0
        m[y0:y1, x0:x1] = 1.0                               # the logo itself is fully replaced
        a, b, c, d = y0 - F, y1 + F, x0 - F, x1 + F
        src = im[a + dy:b + dy, c + dx:d + dx]
        im[a:b, c:d] = im[a:b, c:d] * (1 - m[a:b, c:d]) + src * m[a:b, c:d]
    rows = np.arange(im.shape[0])[:, None]
    shirt = np.broadcast_to(rows < p["shirt_rows"], im.shape[:2])
    lum = im.mean(axis=2)
    sat = im.max(axis=2) - im.min(axis=2)
    if p["mode"] == "white":
        fabric = shirt & (sat < 40) & (lum > 90)             # light fabric (not the black UV background)
    else:
        fabric = shirt & (lum > 25)                          # every shirt colour, trims included
    ref = np.percentile(lum[fabric], 90)                     # 'white' level of this texture
    shade = np.clip(lum / ref, 0, 1.15)[..., None]
    dyed = shade * np.array(p["dye"], np.float32)[None, None]
    im = np.where(fabric[..., None], dyed, im)
    out = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    dst = ROOT / "assets" / p["out"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst)
    out.resize((512, 512)).save(str(dst).replace(".png", "_preview.png"))
    leftover = (np.array(out)[: p["shirt_rows"]].astype(int))
    orange = ((leftover[..., 0] > 180) & (leftover[..., 1] > 80) & (leftover[..., 1] < 170) & (leftover[..., 2] < 90)).sum()
    print(f"saved {dst} (orange logo pixels left in shirt area: {orange})")


if __name__ == "__main__":
    build(PRESETS[sys.argv[1]])
