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
cx, cy = info['shoulder'][0] * W, info['shoulder'][1] * H
r = 84
for w in range(9):
    d.ellipse((cx - r - w, cy - r - w, cx + r + w, cy + r + w), outline=(255, 214, 0))


def text(x, y, s, size, fill, stroke=9):
    f = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', size)
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).text((x + 6, y + 8), s, font=f, fill=200, stroke_width=stroke, stroke_fill=200)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


def right(y, s, size, fill):
    f = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', size)
    text(W - 40 - d.textlength(s, font=f), y, s, size, fill)


right(40, 'SECOND', 150, (255, 255, 255))
right(205, 'ZERO', 215, (255, 214, 0))
im.save(T + 'thumbnail.png', optimize=True)
im.save(T + 'thumbnail.jpg', quality=93)
im.save('longs/lightning/thumbnail.jpg', quality=93)
