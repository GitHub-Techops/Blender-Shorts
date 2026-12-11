# Thumbnail design for saw_stop: grade + IT WON'T CUT YOUR FINGER + a yellow ring on the fingertip at the blade.
# renders/thumbs/saw_stop/hero_full.png (720x1280) -> 1080x1920 thumbnail.png/.jpg (make.py thumb copies the .jpg to
# videos/saw_stop/thumbnail.jpg). Run from the project root: python -I scripts/thumbs/saw_stop_design.py
import json

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

im = Image.open('renders/thumbs/saw_stop/hero_full.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
info = json.load(open('renders/thumbs/saw_stop/hero.json'))
W, H = im.size
im = ImageEnhance.Contrast(im).enhance(1.18)
im = ImageEnhance.Color(im).enhance(1.2)
im = ImageEnhance.Sharpness(im).enhance(1.35)
v = Image.new('L', (W, H), 0)
ImageDraw.Draw(v).ellipse((-W * 0.25, -H * 0.12, W * 1.25, H * 1.12), fill=255)
v = v.filter(ImageFilter.GaussianBlur(220))
im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.55), v)
d = ImageDraw.Draw(im)
cx, cy = info['tip_px'][0] * W, info['tip_px'][1] * H
r = 88
for w in range(13):
    d.ellipse((cx - r - w, cy - r - w, cx + r + w, cy + r + w), outline=(255, 214, 0))


def text(y, s, size, fill, stroke=12):
    f = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', size)
    x = (W - d.textlength(s, font=f)) / 2
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).text((x + 8, y + 10), s, font=f, fill=200, stroke_width=stroke, stroke_fill=200)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


text(1420, 'IT WON\'T CUT', 190, (255, 255, 255))
text(1620, 'YOUR FINGER', 200, (255, 214, 0))
im.save('renders/thumbs/saw_stop/thumbnail.png', optimize=True)
im.save('renders/thumbs/saw_stop/thumbnail.jpg', quality=95)
