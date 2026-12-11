# Thumbnail design for ear_water: grade + text + ring on renders/thumbs/ear_water/hero_full.png (720x1280,
# upscaled to 1080x1920) -> thumbnail.png/.jpg. Run from the project root: python -I scripts/thumbs/ear_water_design.py
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

im = Image.open('renders/thumbs/ear_water/hero_full.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
W, H = im.size
im = ImageEnhance.Contrast(im).enhance(1.2)
im = ImageEnhance.Color(im).enhance(1.2)
im = ImageEnhance.Sharpness(im).enhance(1.4)
v = Image.new('L', (W, H), 0)
ImageDraw.Draw(v).ellipse((-W * 0.25, -H * 0.12, W * 1.25, H * 1.12), fill=255)
v = v.filter(ImageFilter.GaussianBlur(220))
im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.55), v)
d = ImageDraw.Draw(im)
cx, cy, r = 722, 1150, 105                      # the water drop hanging at the ear
for w in range(13):
    d.ellipse((cx - r - w, cy - r - w, cx + r + w, cy + r + w), outline=(255, 214, 0))


def text(y, s, size, fill, stroke=12):
    f = ImageFont.truetype('C:/Windows/Fonts/impact.ttf', size)
    x = (W - d.textlength(s, font=f)) / 2
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).text((x + 8, y + 10), s, font=f, fill=200, stroke_width=stroke, stroke_fill=200)
    im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).text((x, y), s, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))


text(60, 'WATER', 230, (255, 255, 255))
text(300, 'STUCK?', 230, (255, 214, 0))
text(1560, "DON'T SHAKE IT", 140, (255, 255, 255), stroke=11)
im.save('renders/thumbs/ear_water/thumbnail.png', optimize=True)
im.save('renders/thumbs/ear_water/thumbnail.jpg', quality=95)
im.save('videos/ear_water/thumbnail.jpg', quality=95)          # next to the .mov, for upload
small = im.resize((180, 320), Image.LANCZOS)
canvas = Image.new('RGB', (220, 360), (15, 15, 15))
canvas.paste(small, (20, 20))
canvas.save('tmp/thumb_small.png')
