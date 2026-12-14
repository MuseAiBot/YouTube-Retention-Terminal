#!/usr/bin/env python3
"""Generate README images locally. Dark terminal theme, real PNG files."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 640
BG = (10, 10, 18)
PANEL = (18, 18, 32)
RED = (255, 45, 70)
CYAN = (0, 229, 255)
GREEN = (57, 255, 140)
WHITE = (240, 240, 250)
DIM = (150, 150, 175)


def font(size, bold=False):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default()


def base(title, sub):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 64):
        d.line([(x, 0), (x, H)], fill=(22, 22, 40))
    for y in range(0, H, 64):
        d.line([(0, y), (W, y)], fill=(22, 22, 40))
    d.rectangle([0, 0, W, 10], fill=RED)
    d.text((60, 48), title, font=font(64, True), fill=WHITE)
    d.text((60, 128), sub, font=font(30), fill=CYAN)
    return img, d


def terminal():
    img, d = base("RETENTION TERMINAL", "YouTube retention. No Studio. No clicking.")
    d.rounded_rectangle([60, 200, 1220, 580], 18, fill=PANEL, outline=CYAN, width=3)
    lines = [
        ("$ python3 retention.py report --days 28", GREEN),
        ("Ranked (real audience, 10+ views):", WHITE),
        ("  1.  99.0%       96 views  Muse AI Social workflow", WHITE),
        ("  2.  90.5%      412 views  JiDion reaction", WHITE),
        ("  3.  71.2%      128 views  GTA 6 sucks", WHITE),
        ("Thin samples, not meaningful (under 10 views):", DIM),
        ("      100.0%        1 views  one viewer stayed", DIM),
    ]
    y = 232
    for text, color in lines:
        d.text((100, y), text, font=font(30), fill=color)
        y += 48
    img.save("images/retention-terminal.png")


def curve():
    img, d = base("RETENTION CURVE", "Where viewers stay. Where they leave.")
    d.rounded_rectangle([60, 200, 1220, 580], 18, fill=PANEL, outline=RED, width=3)
    pts = []
    import math
    for i in range(101):
        x = 120 + i * 10.4
        y = 250 + 260 * (1 - math.exp(-i / 28)) + (18 if i > 55 else 0)
        pts.append((x, min(y, 545)))
    d.line(pts, fill=RED, width=7)
    d.line([(120, 545), (1160, 545)], fill=DIM, width=2)
    d.text((120, 215), "100% watching", font=font(26), fill=GREEN)
    d.text((980, 500), "end of video", font=font(26), fill=DIM)
    img.save("images/retention-curve.png")


def signin():
    img, d = base("SIGN IN ONCE", "You sign in yourself. Then it pulls numbers itself.")
    steps = [
        ("1", "You approve in your own browser", CYAN),
        ("2", "Token stored local, mode 600", GREEN),
        ("3", "Terminal pulls retention + views", RED),
    ]
    x = 60
    for num, text, color in steps:
        d.rounded_rectangle([x, 240, x + 370, 520], 18, fill=PANEL, outline=color, width=3)
        d.ellipse([x + 130, 275, x + 240, 385], fill=color)
        d.text((x + 168, 300), num, font=font(64, True), fill=BG)
        words, line, yy = text.split(), "", 420
        for w in words:
            if len(line + " " + w) > 22:
                d.text((x + 28, yy), line, font=font(28), fill=WHITE)
                yy += 40
                line = w
            else:
                line = (line + " " + w).strip()
        d.text((x + 28, yy), line, font=font(28), fill=WHITE)
        x += 395
    img.save("images/sign-in-once.png")


if __name__ == "__main__":
    terminal()
    curve()
    signin()
    print("3 images written")
