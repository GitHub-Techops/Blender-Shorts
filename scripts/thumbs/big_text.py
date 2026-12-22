"""Big text for any thumbnail hero picture (high-CTR layout), plus a phone-size check.

  python scripts/thumbs/big_text.py <picture.png> <out.jpg> "WHITE LINE" "YELLOW LINE" [--end 460]

--end: the y (of 1920) where the text must stop, just above the hair: the face stays clear.

Rules: one person, one strange or dangerous thing, 2-3 words in the top quarter, thick outline, nothing important in the bottom fifth
(the Shorts buttons and title cover it). Also writes <out>_phone.png: the thumbnail as small as a phone shows it.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

args = sys.argv[1:]
END = int(args.pop(args.index("--end") + 1)) if "--end" in args else 460     # text must end above the hair
args = [a for a in args if a != "--end"]
src, out, *lines = args
W, H = 1080, 1920
im = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS)
im = ImageEnhance.Contrast(im).enhance(1.06)
v = Image.new("L", (W, H), 0)
ImageDraw.Draw(v).ellipse((-W * 0.3, -H * 0.15, W * 1.3, H * 1.15), fill=255)
im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.6), v.filter(ImageFilter.GaussianBlur(220)))


def line(y, s, fill, max_h):
    size = 400
    while True:                                             # as large as fits the width and the height
        f = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", size)
        b = ImageDraw.Draw(im).textbbox((0, 0), s, font=f)
        if b[2] - b[0] <= W - 110 and b[3] - b[1] <= max_h:
            break
        size -= 4
    x, y0 = (W - (b[2] - b[0])) / 2 - b[0], y - b[1]
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).text((x + 8, y0 + 12), s, font=f, fill=220, stroke_width=16, stroke_fill=220)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).text((x, y0), s, font=f, fill=fill, stroke_width=16, stroke_fill=(0, 0, 0))
    return y + b[3] - b[1] + 45


y = 60
room = (END - y - 45 * (len(lines) - 1)) / len(lines)
for s, c in zip(lines, ((255, 255, 255), (255, 214, 0))):
    y = line(y, s, c, room)
im.save(out, quality=95)
im.resize((180, 320), Image.LANCZOS).save(Path(out).with_name(Path(out).stem + "_phone.png"))
print(out, "text ends at y =", round(y - 45))
