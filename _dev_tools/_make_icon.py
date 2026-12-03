import os
from PIL import Image, ImageDraw, ImageFont

W = 100
FONT = r"C:\Windows\Fonts\msyhbd.ttc"
OUT = r"F:\Rope\rope\media\rope.png"
ICO = r"F:\Rope\rope\media\rope.ico"


def make(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = int(size * 0.22)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=(28, 28, 30, 255))
    d.rounded_rectangle([1, 1, size - 2, size - 2], radius=r - 1,
                        outline=(196, 152, 74, 255), width=max(1, size // 34))
    f = ImageFont.truetype(FONT, int(size * 0.62))
    ch = "龍"
    box = d.textbbox((0, 0), ch, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    x = (size - tw) // 2 - box[0]
    y = (size - th) // 2 - box[1] - int(size * 0.03)
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        d.text((x + dx, y + dy), ch, font=f, fill=(120, 78, 24, 255))
    d.text((x, y), ch, font=f, fill=(240, 206, 130, 255))
    return img


base = make(256)
base.save(OUT, "PNG")
base.resize((100, 100), Image.LANCZOS).save(OUT.replace(".png", "_100.png"), "PNG")
base.save(ICO, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("saved", OUT, os.path.getsize(OUT), ICO, os.path.getsize(ICO))
