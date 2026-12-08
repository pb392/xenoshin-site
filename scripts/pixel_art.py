"""Generate the portfolio's pixel-art scenes (16-bit style, original artwork).

Run: python scripts/pixel_art.py  -> writes portfolio/art/*.png
Scenes are drawn at a low resolution (128 x 80, banner 240 x 80) with shading,
ordered dithering and glow, then shown with `image-rendering: pixelated`.
Palette follows the site: dusk purple, hot pink, cyan, sunset orange.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

P = {
    "ink": (20, 12, 46), "night": (27, 18, 64), "deep": (42, 26, 92), "violet": (88, 52, 160),
    "purple": (126, 70, 196), "pink": (255, 95, 162), "hot": (255, 64, 129), "rose": (255, 150, 190),
    "orange": (255, 158, 61), "sun": (255, 211, 77), "cream": (255, 244, 220), "white": (255, 255, 255),
    "cyan": (73, 217, 255), "teal": (34, 160, 170), "mint": (120, 240, 190), "green": (96, 200, 110),
    "leaf": (52, 140, 80), "brown": (140, 86, 54), "dkbrown": (90, 52, 34), "gold": (255, 196, 70),
    "dkgold": (196, 132, 40), "grey": (150, 140, 190), "slate": (70, 56, 120),
}


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(img, top, bottom, y0, y1, steps=6):
    """Vertical banded gradient with Bayer dithering between bands (16-bit look)."""
    px = img.load()
    w = img.size[0]
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1) * (steps - 1)
        band, frac = int(t), t - int(t)
        c1 = lerp(top, bottom, band / (steps - 1))
        c2 = lerp(top, bottom, min(band + 1, steps - 1) / (steps - 1))
        for x in range(w):
            px[x, y] = c2 if frac * 16 > BAYER[y % 4][x % 4] else c1


def stars(img, n, y_max, seed):
    rnd = random.Random(seed)
    px = img.load()
    w = img.size[0]
    for _ in range(n):
        x, y = rnd.randrange(w), rnd.randrange(y_max)
        c = rnd.choice([P["white"], P["cream"], P["cyan"], P["rose"]])
        px[x, y] = c
        if rnd.random() < 0.15 and 0 < x < w - 1 and 0 < y < y_max - 1:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                px[x + dx, y + dy] = lerp(c, P["deep"], 0.5)


def sun(img, cx, cy, r, gaps=True):
    d = ImageDraw.Draw(img)
    for i in range(r, 0, -1):  # soft glow
        pass
    for y in range(cy - r, cy + r + 1):
        t = (y - (cy - r)) / (2 * r)
        c = lerp(P["sun"], P["hot"], t)
        half = int(math.sqrt(max(0, r * r - (y - cy) ** 2)))
        if gaps and y > cy and (y - cy) % 4 == 0:
            continue
        d.line([(cx - half, y), (cx + half, y)], fill=c)


def glow(img, cx, cy, r, color, strength=0.35):
    px = img.load()
    w, h = img.size
    for y in range(max(0, cy - r), min(h, cy + r)):
        for x in range(max(0, cx - r), min(w, cx + r)):
            d = math.hypot(x - cx, y - cy) / r
            if d < 1:
                a = (1 - d) ** 2 * strength
                if a * 16 > BAYER[y % 4][x % 4] * 0.6:
                    px[x, y] = lerp(px[x, y], color, min(1, a * 1.4))


def mountains(img, base_y, color, seed, amp=10, step=6):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    w = img.size[0]
    pts, x, y = [(0, base_y)], 0, base_y - rnd.randint(2, amp)
    while x <= w:
        pts.append((x, y))
        x += rnd.randint(step, step * 2)
        y = base_y - rnd.randint(2, amp)
    pts += [(w, base_y), (w, img.size[1]), (0, img.size[1])]
    d.polygon(pts, fill=color)


def grid_floor(img, y0, color, line, vanish_x=None):
    w, h = img.size
    gradient(img, lerp(color, P["ink"], 0.2), P["ink"], y0, h, steps=4)
    d = ImageDraw.Draw(img)
    vx = vanish_x if vanish_x is not None else w // 2
    for i in range(-14, 15):
        d.line([(vx + i * 3, y0), (vx + i * 22, h)], fill=line)
    y, gap = y0 + 2, 2.0
    while y < h:
        d.line([(0, int(y)), (w, int(y))], fill=line)
        gap *= 1.5
        y += gap
    d.line([(0, y0), (w, y0)], fill=P["rose"])


def box(d, x, y, w, h, fill, outline=P["ink"], light=None, dark=None):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=outline)
    d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=fill)
    if light:
        d.line([(x + 1, y + 1), (x + w - 2, y + 1)], fill=light)
        d.line([(x + 1, y + 1), (x + 1, y + h - 2)], fill=light)
    if dark:
        d.line([(x + 1, y + h - 2), (x + w - 2, y + h - 2)], fill=dark)
        d.line([(x + w - 2, y + 1), (x + w - 2, y + h - 2)], fill=dark)


FONT = {  # 3x5 pixel letters for tiny signs
    "C": ["111", "100", "100", "100", "111"], "+": ["000", "010", "111", "010", "000"],
    "H": ["101", "101", "111", "101", "101"], "O": ["111", "101", "101", "101", "111"],
    "T": ["111", "010", "010", "010", "010"], "E": ["111", "100", "110", "100", "111"],
    "L": ["100", "100", "100", "100", "111"], "S": ["111", "100", "111", "001", "111"],
}


def text(img, x, y, s, color, scale=1):
    px = img.load()
    for ch in s:
        for r, row in enumerate(FONT[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            px[x + c * scale + dx, y + r * scale + dy] = color
        x += 4 * scale


def scene_banner():
    img = Image.new("RGB", (240, 80))
    gradient(img, P["ink"], P["hot"], 0, 52, steps=8)
    stars(img, 70, 34, 1)
    glow(img, 120, 40, 46, P["orange"], 0.5)
    sun(img, 120, 38, 22)
    mountains(img, 52, P["violet"], 2, amp=12, step=7)
    mountains(img, 52, P["deep"], 3, amp=6, step=5)
    grid_floor(img, 52, P["night"], P["pink"])
    return img


def scene_elestrals():
    img = Image.new("RGB", (128, 80))
    gradient(img, P["ink"], P["purple"], 0, 56, steps=6)
    stars(img, 40, 40, 11)
    glow(img, 98, 30, 24, P["pink"], 0.45)
    sun(img, 98, 30, 12)
    mountains(img, 56, P["deep"], 12, amp=7)
    grid_floor(img, 56, P["night"], P["cyan"])
    d = ImageDraw.Draw(img)
    glow(img, 40, 40, 34, P["cyan"], 0.3)
    # trading card with gold frame, shaded art window and text lines
    box(d, 24, 12, 32, 46, P["gold"], light=P["sun"], dark=P["dkgold"])
    box(d, 27, 15, 26, 40, P["deep"], outline=P["dkgold"])
    for y in range(17, 33):
        d.line([(29, y), (50, y)], fill=lerp(P["pink"], P["purple"], (y - 17) / 16))
    for (x, y, c) in [(39, 20, "white"), (38, 21, "white"), (39, 21, "white"), (40, 21, "white"), (39, 22, "white"),
                      (37, 24, "cream"), (41, 24, "cream"), (39, 26, "sun"), (39, 27, "sun"), (38, 27, "sun"), (40, 27, "sun")]:
        img.putpixel((x, y), P[c])
    d.line([(29, 36), (50, 36)], fill=P["grey"])
    d.line([(29, 39), (46, 39)], fill=P["slate"])
    d.line([(29, 42), (48, 42)], fill=P["slate"])
    d.rectangle([29, 48, 33, 50], fill=P["gold"])
    d.rectangle([46, 48, 50, 50], fill=P["gold"])
    # magnifying glass with cyan lens, highlight and wooden handle
    d.ellipse([54, 26, 78, 50], fill=P["ink"])
    d.ellipse([55, 27, 77, 49], fill=P["gold"])
    d.ellipse([58, 30, 74, 46], fill=P["cyan"])
    d.ellipse([60, 32, 72, 44], fill=lerp(P["cyan"], P["white"], 0.35))
    d.rectangle([61, 33, 63, 35], fill=P["white"])
    for i in range(10):
        d.rectangle([74 + i, 45 + i, 76 + i, 47 + i], fill=P["dkbrown"] if i % 3 == 0 else P["brown"])
    return img


def scene_stellar():
    img = Image.new("RGB", (128, 80))
    gradient(img, P["ink"], P["violet"], 0, 60, steps=6)
    stars(img, 55, 34, 21)
    d = ImageDraw.Draw(img)
    glow(img, 104, 14, 16, P["cream"], 0.4)
    d.ellipse([97, 7, 111, 21], fill=P["cream"])
    d.ellipse([101, 6, 114, 19], fill=lerp(P["ink"], P["violet"], 0.2))
    mountains(img, 60, P["deep"], 22, amp=6)
    gradient(img, P["slate"], P["night"], 60, 80, steps=3)
    # hotel building: shaded walls, lit windows, neon sign
    box(d, 30, 18, 68, 44, P["violet"], light=P["purple"], dark=P["deep"])
    d.rectangle([30, 16, 97, 18], fill=P["ink"])
    rnd = random.Random(5)
    for row in range(3):
        for col in range(6):
            x, y = 35 + col * 10, 22 + row * 9
            lit = rnd.random() < 0.6
            box(d, x, y, 7, 6, P["sun"] if lit else P["deep"], light=P["cream"] if lit else None)
    box(d, 48, 5, 32, 11, P["ink"], outline=P["hot"])
    text(img, 52, 8, "HOTEL", P["pink"])
    glow(img, 64, 10, 20, P["hot"], 0.25)
    # door with padlock
    box(d, 56, 48, 16, 14, P["brown"], light=lerp(P["brown"], P["orange"], 0.3), dark=P["dkbrown"])
    d.line([(64, 49), (64, 60)], fill=P["dkbrown"])
    d.rectangle([66, 52, 70, 55], fill=P["ink"])
    d.rectangle([67, 50, 69, 51], fill=P["grey"])
    d.rectangle([66, 53, 70, 57], fill=P["gold"])
    img.putpixel((68, 55), P["ink"])
    # key in the foreground
    glow(img, 20, 68, 10, P["sun"], 0.4)
    d.ellipse([12, 64, 19, 71], fill=P["gold"])
    d.ellipse([14, 66, 17, 69], fill=P["night"])
    d.rectangle([19, 67, 30, 68], fill=P["gold"])
    d.rectangle([26, 69, 27, 71], fill=P["gold"])
    d.rectangle([29, 69, 30, 70], fill=P["gold"])
    return img


def scene_pipeline():
    img = Image.new("RGB", (128, 80))
    gradient(img, P["ink"], P["violet"], 0, 50, steps=6)
    stars(img, 40, 36, 31)
    grid_floor(img, 50, P["night"], P["hot"])
    d = ImageDraw.Draw(img)
    # conveyor belt with rollers
    box(d, 6, 56, 116, 7, P["slate"], light=P["grey"], dark=P["ink"])
    for x in range(10, 120, 8):
        d.rectangle([x, 58, x + 2, 60], fill=P["grey"])
    # three shaded crates
    for x, c in ((12, "cyan"), (38, "sun"), (64, "pink")):
        base = P[c]
        box(d, x, 40, 18, 16, base, light=lerp(base, P["white"], 0.45), dark=lerp(base, P["ink"], 0.45))
        d.line([(x + 1, 47), (x + 16, 47)], fill=lerp(base, P["ink"], 0.3))
        d.rectangle([x + 7, 45, x + 10, 49], fill=lerp(base, P["ink"], 0.55))
    for x in (32, 58, 84):
        d.rectangle([x, 47, x + 3, 48], fill=P["cream"])
    # green check badge with glow
    glow(img, 103, 40, 22, P["mint"], 0.5)
    d.ellipse([90, 27, 116, 53], fill=P["ink"])
    d.ellipse([91, 28, 115, 52], fill=P["green"])
    d.ellipse([93, 29, 112, 46], fill=lerp(P["green"], P["mint"], 0.5))
    for i, (x, y) in enumerate([(97, 40), (99, 42), (101, 44), (103, 42), (105, 40), (107, 38), (109, 36)]):
        d.rectangle([x, y, x + 2, y + 2], fill=P["white"])
    return img


def scene_marketforge():
    img = Image.new("RGB", (128, 80))
    gradient(img, P["teal"], P["orange"], 0, 56, steps=6)
    glow(img, 96, 34, 26, P["sun"], 0.5)
    sun(img, 96, 34, 13, gaps=False)
    mountains(img, 52, lerp(P["teal"], P["ink"], 0.4), 41, amp=12, step=8)
    gradient(img, P["leaf"], lerp(P["leaf"], P["ink"], 0.5), 56, 80, steps=3)
    d = ImageDraw.Draw(img)
    # market stall with striped awning
    box(d, 18, 34, 6, 32, P["dkbrown"], outline=P["ink"])
    box(d, 86, 34, 6, 32, P["dkbrown"], outline=P["ink"])
    for i in range(9):
        c = P["pink"] if i % 2 == 0 else P["cream"]
        d.polygon([(14 + i * 9, 22), (23 + i * 9, 22), (23 + i * 9, 32), (14 + i * 9, 34)], fill=c)
    d.line([(14, 22), (96, 22)], fill=P["ink"])
    for i in range(9):
        d.ellipse([14 + i * 9, 30, 23 + i * 9, 36], fill=P["pink"] if i % 2 == 0 else P["cream"])
    box(d, 14, 62, 82, 8, P["brown"], light=lerp(P["brown"], P["orange"], 0.4), dark=P["dkbrown"])
    # shirt on a hanger
    d.line([(54, 37), (54, 39)], fill=P["grey"])
    d.line([(46, 40), (62, 40)], fill=P["grey"])
    shirt = [(44, 42), (50, 40), (58, 40), (64, 42), (68, 48), (63, 50), (62, 46), (62, 61), (46, 61), (46, 46), (45, 50), (40, 48)]
    d.polygon(shirt, fill=P["cyan"], outline=P["ink"])
    d.polygon([(47, 44), (61, 44), (61, 47), (47, 47)], fill=lerp(P["cyan"], P["white"], 0.3))
    for (x, y) in [(54, 50), (53, 51), (55, 51), (52, 52), (54, 52), (56, 52), (54, 53), (54, 54)]:
        img.putpixel((x, y), P["leaf"])
    # price tag and mug on the counter
    d.line([(64, 46), (70, 50)], fill=P["cream"])
    box(d, 69, 49, 10, 7, P["sun"], light=P["cream"], dark=P["dkgold"])
    img.putpixel((71, 51), P["ink"])
    box(d, 24, 54, 9, 8, P["white"], light=P["white"], dark=P["grey"])
    d.rectangle([33, 56, 34, 59], fill=P["white"])
    d.rectangle([26, 56, 30, 57], fill=P["pink"])
    return img


def scene_cpp():
    img = Image.new("RGB", (128, 80))
    gradient(img, P["ink"], P["deep"], 0, 80, steps=5)
    d = ImageDraw.Draw(img)
    d.rectangle([40, 2, 88, 4], fill=P["cyan"])  # ceiling neon
    glow(img, 64, 4, 30, P["cyan"], 0.35)
    # floor tiles
    for y in range(62, 80, 4):
        for x in range(0, 128, 8):
            if (x // 8 + y // 4) % 2 == 0:
                d.rectangle([x, y, x + 7, y + 3], fill=lerp(P["deep"], P["hot"], 0.25))
    # arcade cabinet with a glowing screen
    box(d, 42, 12, 44, 58, P["hot"], light=P["rose"], dark=lerp(P["hot"], P["ink"], 0.5))
    box(d, 47, 18, 34, 22, P["ink"], outline=P["ink"])
    glow(img, 64, 29, 22, P["pink"], 0.4)
    gradient_box = Image.new("RGB", (32, 20))
    gradient(gradient_box, P["violet"], P["pink"], 0, 20, steps=4)
    img.paste(gradient_box, (48, 19))
    text(img, 53, 24, "C++", P["cream"], scale=2)
    box(d, 46, 43, 36, 10, P["slate"], light=P["grey"], dark=P["ink"])
    d.ellipse([52, 45, 57, 50], fill=P["cyan"])
    d.ellipse([64, 46, 68, 50], fill=P["sun"])
    d.ellipse([71, 46, 75, 50], fill=P["mint"])
    d.rectangle([54, 42, 55, 45], fill=P["grey"])
    # side plants and a stool, for the arcade-room feel
    d.polygon([(10, 66), (16, 50), (22, 66)], fill=P["leaf"])
    d.polygon([(14, 66), (18, 46), (24, 66)], fill=P["green"])
    box(d, 100, 52, 12, 4, P["pink"], light=P["rose"])
    d.rectangle([104, 56, 107, 68], fill=P["slate"])
    return img


SCENES = {"banner": scene_banner, "elestrals": scene_elestrals, "stellar": scene_stellar,
          "pipeline": scene_pipeline, "marketforge": scene_marketforge, "cpp": scene_cpp}

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "portfolio" / "art"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.svg"):
        old.unlink()
    for name, fn in SCENES.items():
        fn().save(out / f"{name}.png", optimize=True)
        print("wrote", name)
