#!/usr/bin/env python3
"""Thumbnail/cover 9:16 (1080x1920) + 16:9 (1280x720) dari foto CC.  python3 make_thumb.py"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from pathlib import Path
R = Path(__file__).parent; F = R / "assets/fonts/Anton-Regular.ttf"; OUT = R / "out/2026-12-10-mbappe"
Y = (255, 214, 0)

def font(n): return ImageFont.truetype(str(F), n)

def cover(img, w, h, fx=.5, fy=.3):
    s = max(w / img.width, h / img.height); img = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    x = int((img.width - w) * fx); y = int((img.height - h) * fy); return img.crop((x, y, x + w, y + h))

def grade(im):
    im = ImageEnhance.Contrast(im).enhance(1.18); return ImageEnhance.Color(im).enhance(1.12)

def grad(w, h, top, bot):
    g = Image.new("L", (w, h))
    d = ImageDraw.Draw(g)
    for y in range(h):
        a = top * max(0, 1 - y / (h * .45)) + bot * max(0, (y - h * .5) / (h * .5)); d.line([(0, y), (w, y)], fill=int(min(255, a * 255)))
    return g

def text(d, xy, t, size, fill, anchor="mm", stroke=0, sf=(0, 0, 0)):
    d.text(xy, t, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sf)

def tilted(base, t, size, fill, bg, center, rot):
    f = font(size); w = int(f.getlength(t)) + 70; h = int(size * 1.35)
    tag = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(tag)
    d.rectangle((0, 0, w, h), fill=bg); d.text((w / 2, h / 2 + 2), t, font=f, fill=fill, anchor="mm")
    tag = tag.rotate(rot, expand=True, resample=Image.BICUBIC)
    base.alpha_composite(tag, (int(center[0] - tag.width / 2), int(center[1] - tag.height / 2)))

# ---- 9:16: foto di bawah-tengah (wajah terlihat), headline di atas, angka di bawah
W, H = 1080, 1920
src = Image.open(R / "assets/photos/mbappe/04.jpg").convert("RGB")
back = grade(cover(src, W, H, .5, .5)).filter(ImageFilter.GaussianBlur(40)); back = ImageEnhance.Brightness(back).enhance(.45)
sc = W / src.width; fg = grade(src.resize((W, int(src.height * sc)), Image.LANCZOS))
bg = back.convert("RGBA"); m = Image.new("L", fg.size, 255); md = ImageDraw.Draw(m)
for y in range(160): md.line([(0, y), (W, y)], fill=int(255 * y / 160))
bg.paste(fg, (0, 330), m)
sh = Image.new("RGBA", (W, H), (0, 0, 0, 255)); sh.putalpha(grad(W, H, .75, .9)); bg.alpha_composite(sh)
d = ImageDraw.Draw(bg)
text(d, (W / 2, 190), "MBAPPE PECAHIN REKOR", 104, (255, 255, 255), stroke=8)
text(d, (W / 2, 325), "MESSI & RONALDO", 138, Y, stroke=8)
text(d, (W / 2, 1560), "88", 470, Y, stroke=10)
text(d, (W / 2, 1805), "DETIK BOBOL ARSENAL", 100, (255, 255, 255), stroke=7)
tilted(bg, "REKOR PECAH!", 66, (255, 255, 255), (255, 59, 48), (850, 1000), 7)
text(d, (50, 60), "@taktik.tipsi", 42, (255, 255, 255), anchor="lm", stroke=4)
text(d, (W / 2, 1893), "Foto: Jester77aa08 / Wikimedia Commons (CC BY-SA 4.0)", 20, (200, 200, 200), stroke=2)
bg.convert("RGB").save(OUT / "thumb_9x16.jpg", quality=92)

# ---- 16:9: teks kiri, pemain kanan
W2, H2 = 1280, 720
crop = src.crop((0, 0, src.width, int(src.width * 0.9))); crop = grade(cover(crop, 800, H2, .5, 0))
b2 = ImageEnhance.Brightness(grade(cover(src, W2, H2, .5, .3)).filter(ImageFilter.GaussianBlur(30))).enhance(.4).convert("RGBA")
m2 = Image.new("L", crop.size, 255); md = ImageDraw.Draw(m2)
for x in range(260): md.line([(x, 0), (x, H2)], fill=int(255 * x / 260))
b2.paste(crop, (W2 - 800, 0), m2)
sh = Image.new("RGBA", (W2, H2), (0, 0, 0, 255)); g = Image.linear_gradient("L").rotate(90).resize((W2, H2)); sh.putalpha(g.point(lambda v: int(v * .85))); b2.alpha_composite(sh)
d = ImageDraw.Draw(b2)
text(d, (50, 150), "88", 290, Y, anchor="lm", stroke=8)
text(d, (350, 215), "DETIK", 160, (255, 255, 255), anchor="lm", stroke=7)
text(d, (50, 395), "MBAPPE PECAHIN", 86, (255, 255, 255), anchor="lm", stroke=6)
text(d, (50, 490), "REKOR MESSI", 100, Y, anchor="lm", stroke=6)
text(d, (50, 590), "& RONALDO", 100, Y, anchor="lm", stroke=6)
tilted(b2, "VS ARSENAL", 50, (0, 0, 0), Y, (210, 675), -3)
b2.convert("RGB").save(OUT / "thumb_16x9.jpg", quality=92)
print("ok")
