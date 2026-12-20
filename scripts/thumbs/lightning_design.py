# Thumbnail design for the long video 'lightning': natural colour, vignette, two words, a ring on the arc.
# renders/thumbs/lightning/hero_full.png (1280x720) -> longs/lightning/thumbnail.jpg (1280x720, under 2 MB)
import json

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

T = 'renders/thumbs/lightning/'
im = Image.open(T + 'hero_full.png').convert('RGB')
info = json.load(open(T + 'hero.json'))
W, H = im.size
im = ImageEnhance.Sharpness(im).enhance(1.25)
v = Image.new('L', (W, H), 0)
ImageDraw.Draw(v).ellipse((-W * 0.15, -H * 0.3, W * 1.15, H * 1.3), fill=255)
v = v.filter(ImageFilter.GaussianBlur(150))
im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.55), v)
d = ImageDraw.Draw(im)
cx, cy = info['shoulder'][0] * W + 2, info['shoulder'][1] * H + 70      # where the arc meets the sleeve
r, k = 78, 4
m = Image.new('L', (W * k, H * k), 0)                                   # drawn 4x larger, so the ring is smooth
ImageDraw.Draw(m).ellipse([v * k for v in (cx - r, cy - r, cx + r, cy + r)], outline=255, width=10 * k)
im.paste((255, 214, 0), (0, 0), m.resize((W, H), Image.LANCZOS))


def text(x, y, s, size, fill, stroke=9):
    f = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', size)
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).text((x + 6, y + 8), s, font=f, fill=200, stroke_width=stroke, stroke_fill=200)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def right(y, s, size, fill):
    f = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', size)
    text(W - 40 - d.textlength(s, font=f), y, s, size, fill)


right(44, 'SECOND', 122, (255, 255, 255))
right(176, 'ZERO', 188, (255, 214, 0))
im.save(T + 'thumbnail.png', optimize=True)
im.save(T + 'thumbnail.jpg', quality=93)
im.save('longs/lightning/thumbnail.jpg', quality=93)
