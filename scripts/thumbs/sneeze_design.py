# Thumbnail design for sneeze: grade + text + ring on renders/thumbs/sneeze/hero_full.png -> thumbnail.png/.jpg
# Run from the project root: python -I scripts/thumbs/sneeze_design.py
import sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageChops
src = 'renders/thumbs/sneeze/hero_full.png'
im = Image.open(src).convert('RGB')
W, H = im.size
im = ImageEnhance.Contrast(im).enhance(1.18)
im = ImageEnhance.Color(im).enhance(1.25)
im = ImageEnhance.Sharpness(im).enhance(1.3)
# vignette
v = Image.new('L', (W, H), 0); d = ImageDraw.Draw(v)
d.ellipse((-W * 0.25, -H * 0.12, W * 1.25, H * 1.12), fill=255)
v = v.filter(ImageFilter.GaussianBlur(220))
im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.55), v)
d = ImageDraw.Draw(im)
# yellow ring around the germ-filled spray at the mouth
cx, cy, r = 625, 795, 170
for w in range(14):
    d.ellipse((cx - r - w, cy - r - w, cx + r + w, cy + r + w), outline=(255, 214, 0))
def text(y, s, size, fill, font='C:/Windows/Fonts/impact.ttf', stroke=12):
    f = ImageFont.truetype(font, size)
    w = d.textlength(s, font=f)
    x = (W - w) / 2
    # soft shadow
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).text((x + 8, y + 10), s, font=f, fill=200, stroke_width=stroke, stroke_fill=200)
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    im.paste((0, 0, 0), (0, 0), sh)
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
text(40, '40,000', 245, (255, 214, 0))
text(285, 'DROPS', 165, (255, 255, 255))
text(1480, 'IN ONE SNEEZE', 120, (255, 255, 255), stroke=10)
im.save('renders/thumbs/sneeze/thumbnail.png', optimize=True)
im.convert('RGB').save('renders/thumbs/sneeze/thumbnail.jpg', quality=95)
# phone-feed preview: how it looks small
small = im.resize((180, 320), Image.LANCZOS)
canvas = Image.new('RGB', (420, 360), (15, 15, 15)); canvas.paste(small, (20, 20)); canvas.paste(im.resize((180, 320)), (220, 20))
canvas.save('tmp/thumb_small.png')
