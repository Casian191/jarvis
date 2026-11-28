"""Erzeugt die JARVIS-Icons (Web-App und iOS-App). Aufruf: python tools/make_icons.py"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent


def draw(size):
    scale = 4
    big = size * scale
    image = Image.new('RGB', (big, big), (5, 15, 36))
    glow = Image.new('RGB', (big, big), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    c = big / 2
    for radius, width, color in ((0.40, 0.035, (59, 155, 255)), (0.30, 0.02, (159, 208, 255)), (0.12, 0.12, (120, 200, 255))):
        r = big * radius
        g.ellipse((c - r, c - r, c + r, c + r), outline=color, width=max(1, int(big * width)))
    glow = glow.filter(ImageFilter.GaussianBlur(big * 0.02))
    image = Image.blend(image, glow, 0.6)
    d = ImageDraw.Draw(image)
    for radius, width, color in ((0.40, 0.018, (90, 175, 255)), (0.30, 0.01, (200, 230, 255))):
        r = big * radius
        d.ellipse((c - r, c - r, c + r, c + r), outline=color, width=max(1, int(big * width)))
    for i in range(10):  # Segmente wie beim Arc Reactor
        angle = i * math.pi / 5
        inner, outer = big * 0.18, big * 0.27
        d.line((c + inner * math.cos(angle), c + inner * math.sin(angle), c + outer * math.cos(angle), c + outer * math.sin(angle)),
               fill=(159, 208, 255), width=max(1, int(big * 0.012)))
    r = big * 0.09
    d.ellipse((c - r, c - r, c + r, c + r), fill=(220, 240, 255))
    return image.resize((size, size), Image.LANCZOS)


def main():
    icons = ROOT / 'icons'
    icons.mkdir(exist_ok=True)
    for size in (180, 192, 512):
        draw(size).save(icons / f'icon-{size}.png', optimize=True)
    ios = ROOT / 'ios' / 'JARVIS' / 'Assets.xcassets' / 'AppIcon.appiconset'
    ios.mkdir(parents=True, exist_ok=True)
    draw(1024).save(ios / 'icon-1024.png', optimize=True)
    print('Icons erstellt.')


if __name__ == '__main__':
    main()
