"""Generate the portfolio's pixel-art card images (32 x 20 grid SVGs).

Run: python scripts/pixel_art.py  -> writes portfolio/art/*.svg
Each picture is a list of filled rectangles on a 32 x 20 pixel grid, drawn with
crisp edges so it stays sharp at any size. Original artwork; no game assets.
"""
from pathlib import Path

C = {
    "night": "#16122f", "panel": "#211b47", "rim": "#3c3474", "haze": "#ada6cf",
    "vellum": "#efe8d8", "white": "#fff6e4", "gold": "#efb34b", "golddk": "#b9822a",
    "lunar": "#a880e3", "water": "#4fa3ea", "frost": "#aedcf2", "earth": "#7fbf5e",
    "earthdk": "#4e8a3a", "fire": "#eb6a4d", "thunder": "#e9d24f", "wood": "#8a5a3c",
    "wooddk": "#5e3b28", "sky1": "#2a2160", "sky2": "#3a2c7a",
}

def stars(*pts):
    return [(x, y, 1, 1, "white") for x, y in pts]

def svg(name, bg, rects):
    body = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{C[c]}"/>' for x, y, w, h, c in rects)
    top, bottom = bg
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 20" shape-rendering="crispEdges">'
            f'<rect width="32" height="20" fill="{C[bottom]}"/><rect width="32" height="11" fill="{C[top]}"/>'
            f'<rect y="11" width="32" height="1" fill="{C["rim"]}"/>{body}</svg>')

ART = {}

# Elestrals Meta Assistant: a trading card under a magnifying glass
ART["elestrals"] = (("sky2", "sky1"), stars((2, 2), (28, 2), (30, 9), (1, 12)) + [
    (4, 2, 12, 16, "gold"), (5, 3, 10, 14, "panel"), (6, 4, 8, 6, "lunar"),
    (9, 5, 2, 4, "white"), (8, 6, 4, 2, "white"),
    (6, 11, 8, 1, "haze"), (6, 13, 6, 1, "haze"), (6, 15, 2, 1, "gold"), (12, 15, 2, 1, "gold"),
    (19, 6, 6, 6, "frost"), (20, 7, 2, 2, "white"),
    (19, 5, 6, 1, "gold"), (19, 12, 6, 1, "gold"), (18, 6, 1, 6, "gold"), (25, 6, 1, 6, "gold"),
    (25, 12, 2, 2, "golddk"), (27, 14, 2, 2, "golddk"), (29, 16, 2, 2, "golddk"),
])

# Team Stellar game: a hotel door, a padlock and a key under the stars
ART["stellar"] = (("sky2", "sky1"), stars((2, 2), (6, 5), (27, 2), (30, 6), (24, 4)) + [
    (8, 3, 12, 16, "wooddk"), (9, 4, 10, 15, "wood"), (10, 5, 8, 5, "wooddk"), (10, 11, 8, 6, "wooddk"),
    (12, 6, 4, 2, "gold"), (17, 13, 1, 1, "gold"),
    (21, 9, 4, 1, "haze"), (21, 10, 1, 2, "haze"), (24, 10, 1, 2, "haze"),
    (20, 12, 6, 5, "gold"), (22, 13, 2, 1, "night"), (22, 14, 1, 2, "night"),
    (2, 14, 3, 3, "gold"), (3, 15, 1, 1, "sky1"), (5, 15, 4, 1, "gold"), (7, 16, 1, 1, "gold"), (8, 16, 1, 2, "gold"),
])

# Tested release pipeline: boxes on a conveyor, ending in a green check
ART["pipeline"] = (("sky2", "sky1"), stars((3, 3), (14, 2), (29, 2)) + [
    (1, 16, 30, 2, "rim"), (3, 17, 1, 1, "haze"), (9, 17, 1, 1, "haze"), (15, 17, 1, 1, "haze"), (21, 17, 1, 1, "haze"),
    (3, 11, 6, 5, "water"), (3, 11, 6, 1, "frost"), (5, 13, 2, 1, "night"),
    (12, 11, 6, 5, "thunder"), (12, 11, 6, 1, "white"), (14, 13, 2, 1, "night"),
    (10, 13, 1, 1, "white"), (19, 13, 1, 1, "white"), (20, 13, 1, 1, "white"),
    (22, 7, 8, 8, "earth"), (23, 6, 6, 1, "earth"), (23, 15, 6, 1, "earth"), (21, 8, 1, 6, "earth"), (30, 8, 1, 6, "earth"),
    (23, 10, 2, 2, "white"), (24, 11, 2, 2, "white"), (25, 12, 2, 2, "white"),
    (26, 11, 2, 2, "white"), (27, 10, 2, 2, "white"), (28, 9, 2, 2, "white"),
])

# MarketForge AI: a printed shirt on a hanger with a price tag, and a mug
ART["marketforge"] = (("sky2", "sky1"), stars((2, 2), (29, 3), (27, 8)) + [
    (15, 1, 2, 1, "haze"), (16, 2, 1, 2, "haze"), (9, 4, 14, 1, "haze"),
    (10, 5, 4, 2, "earth"), (18, 5, 4, 2, "earth"), (10, 7, 12, 11, "earth"),
    (6, 6, 4, 5, "earth"), (22, 6, 4, 5, "earth"), (6, 10, 4, 1, "earthdk"), (22, 10, 4, 1, "earthdk"),
    (15, 9, 2, 4, "white"), (14, 10, 1, 1, "white"), (17, 11, 1, 1, "white"),
    (23, 12, 1, 1, "white"), (24, 13, 6, 4, "gold"), (25, 14, 1, 1, "night"), (27, 15, 2, 1, "golddk"),
    (2, 13, 5, 5, "frost"), (7, 14, 1, 1, "frost"), (8, 14, 1, 3, "frost"), (7, 16, 1, 1, "frost"), (3, 14, 3, 1, "white"),
])

# Next: a C++ tool, as a face-down card
ART["cpp"] = (("panel", "panel"), [
    (8, 1, 16, 18, "gold"), (9, 2, 14, 16, "sky2"),
    (15, 4, 2, 2, "gold"), (13, 6, 6, 2, "gold"), (11, 8, 10, 4, "gold"), (13, 12, 6, 2, "gold"), (15, 14, 2, 2, "gold"),
    (15, 8, 2, 4, "sky2"), (14, 9, 4, 2, "sky2"),
    (3, 9, 3, 1, "haze"), (4, 8, 1, 3, "haze"), (26, 9, 3, 1, "haze"), (27, 8, 1, 3, "haze"),
])

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "portfolio" / "art"
    out.mkdir(exist_ok=True)
    for name, (bg, rects) in ART.items():
        (out / f"{name}.svg").write_text(svg(name, bg, rects) + "\n")
        print("wrote", name)
