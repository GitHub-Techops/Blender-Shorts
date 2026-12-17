# Thumbnail design for stitches: natural colour (user, 2026-12-15), vignette, big text, a ring on the stitches.
# renders/thumbs/stitches/hero_full.png (720x1280) -> 1080x1920 thumbnail.png/.jpg
import json

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

T = 'renders/thumbs/stitches/'
im = Image.open(T + 'hero_full.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
info = json.load(open(T + 'hero.json'))
W, H = im.size
im = ImageEnhance.Sharpness(im).enhance(1.3)
v = Image.new('L', (W, H), 0)
ImageDraw.Draw(v).ellipse((-W * 0.25, -H * 0.12, W * 1.25, H * 1.12), fill=255)
v = v.filter(ImageFilter.GaussianBlur(220))
im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.6), v)
d = ImageDraw.Draw(im)
cx, cy = info['nozzle'][0] * W, info['nozzle'][1] * H
r = 150
for w in range(13):
    d.ellipse((cx - r - w, cy - r - w, cx + r + w, cy + r + w), outline=(255, 214, 0))


def text(y, s, size, fill, stroke=12, x=None):
    f = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', size)
    x = (W - d.textlength(s, font=f)) / 2 if x is None else x
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).text((x + 8, y + 10), s, font=f, fill=200, stroke_width=stroke, stroke_fill=200)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


text(70, 'NOT THE', 200, (255, 255, 255), x=W - d.textlength('NOT THE', font=ImageFont.truetype('C:/Windows/Fonts/impact.ttf', 200)) - 40)
f2 = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', 230)
text(400, 'THREAD', 230, (255, 214, 0), x=W - d.textlength('THREAD', font=f2) - 40)
im.save(T + 'thumbnail.png', optimize=True)
im.save(T + 'thumbnail.jpg', quality=95)
