"""python sheet.py out.png cols width name[:label] ... : labelled sheet of renders/metahuman/<name>.png"""
import sys; from PIL import Image, ImageDraw, ImageFont
out, c, w, L = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]; h = w * 5 // 4; W = Image.new("RGB", (c * w, -(-len(L) // c) * h)); f = ImageFont.truetype("arialbd.ttf", w // 13)
for i, n in enumerate(L):
    n, _, t = n.partition(":"); W.paste(Image.open(f"D:/AI/Blender-Shorts/renders/metahuman/{n}.png").convert("RGB").resize((w, h), Image.LANCZOS), (i % c * w, i // c * h))
    ImageDraw.Draw(W).text((i % c * w + 14, i // c * h + 10), t or n, font=f, fill=(20, 20, 20))
W.save(out)
