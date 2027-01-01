"""Draws her room, the sticky notes and the paw prints for the app window.

Run:  python3 art/make_room.py   (needs Pillow)
Writes room.png, the notes and the paws to desktop/src/assets.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

INK = "#0a0a0a"
LIGHT, WOOD, MID, DARK = "#fbe8d0", "#f0d3b0", "#dfb78d", "#bd8d62"
W, H = 330, 214
FLOOR = 168
WINDOW = (72, 26)  # where the window hangs on the wall

NOTES = {  # paper, shadow, light
    "white": ("#ffffff", "#e6dfe3", "#ffffff"),
    "yellow": ("#ffe68a", "#f2c45a", "#fff6cf"),
    "blue": ("#c9e4fa", "#9cc7ea", "#eef7ff"),
    "pink": ("#ffc9d3", "#f59db0", "#fff1f3"),
}
PAW = ("..#..#..", "#.#..#.#", "#......#", "..####..", ".######.", ".######.", "..####..")


def rgba(colour):
    return tuple(bytes.fromhex(colour[1:])) + (255,)


def window():
    """An open window with wooden shutters and a deep ledge for her name."""
    im = Image.new("RGBA", (110, 134))
    d = ImageDraw.Draw(im)
    left, top, right, sill = 24, 8, 85, 110
    d.rectangle((left, top, right, sill), "#bfe3f5")
    d.rectangle((left, top + 52, right, sill), "#e3f3fa")
    for x, y, n in ((31, 26, 13), (34, 23, 7), (60, 36, 15), (64, 33, 8)):  # clouds
        d.rectangle((x, y, x + n, y + 3), "#ffffff")
    for x in range(left, right + 1):  # hills
        d.line((x, round(86 + 5 * math.sin(x / 13) + 2 * math.sin(x / 5)), x, sill), "#b9d8a8")
        d.line((x, round(95 + 4 * math.sin(x / 9 + 2)), x, sill), "#9cc78d")
    for a in (left - 4, right):  # posts
        d.rectangle((a, top, a + 4, sill), WOOD, INK)
        d.line((a + 3, top + 1, a + 3, sill), MID)
    d.rectangle((left - 7, top - 6, right + 7, top), WOOD, INK)
    d.line((left - 6, top - 2, right + 6, top - 2), MID)
    d.line((left - 6, top - 5, right + 6, top - 5), LIGHT)
    for side in (-1, 1):  # shutters, a little taller at the outer edge
        edge = left - 5 if side < 0 else right + 5
        for k in range(18):
            first, last = top + 1 - k // 4, sill - 3 + k // 4
            size = last - first
            for y in range(first, last + 1):
                v = y - first
                if k in (0, 17) or v in (0, size):
                    c = INK
                elif k < 4 or k > 13:
                    c = MID if k in (3, 16) else WOOD
                elif v < 6 or v > size - 6 or abs(v - size // 2) < 3:
                    c = DARK if v in (5, size // 2 + 2) else WOOD
                else:
                    c = (LIGHT, WOOD, WOOD, MID, DARK)[(y + 3) % 5]
                d.point((edge + side * k, y), c)
        for y in (top + 12, (top + sill) // 2, sill - 14):  # hinges
            a, b = sorted((edge - side, edge + side * 2))
            d.rectangle((a, y, b, y + 2), "#8d8a94", INK)
    d.rectangle((left - 15, sill, right + 15, sill + 6), WOOD, INK)
    d.line((left - 14, sill + 1, right + 14, sill + 1), LIGHT)
    d.line((left - 14, sill + 5, right + 14, sill + 5), MID)
    d.rectangle((left - 11, sill + 6, right + 11, sill + 22), MID, INK)
    d.line((left - 10, sill + 21, right + 10, sill + 21), DARK)
    return im


def room():
    im = Image.new("RGBA", (W, H), "#fdebee")
    d = ImageDraw.Draw(im)
    for x in range(0, W, 18):
        d.rectangle((x, 0, x + 8, FLOOR), "#fff4f5")
    d.rectangle((0, FLOOR - 1, W, FLOOR + 5), "#ffffff")
    d.line((0, FLOOR - 1, W, FLOOR - 1), INK)
    d.line((0, FLOOR + 5, W, FLOOR + 5), INK)
    for i, y in enumerate(range(FLOOR + 6, H, 12)):  # floorboards
        d.rectangle((0, y, W, y + 11), WOOD if i % 2 else "#ecca9f")
        d.line((0, y + 11, W, y + 11), MID)
        for x in range(20 + i * 23 % 50, W, 74):
            d.line((x, y, x, y + 11), MID)

    rug = {(x, y) for x in range(W) for y in range(H) if ((x - 127) / 59.6) ** 2 + ((y - 194) / 12.6) ** 2 <= 1}
    for x, y in rug:
        edge = any(p not in rug for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        inner = ((x - 127) / 52) ** 2 + ((y - 194) / 9.4) ** 2 <= 1
        d.point((x, y), INK if edge else "#e3f2fd" if inner else "#a9d3f2")

    im.alpha_composite(window(), WINDOW)

    d.rectangle((10, 62, 60, 104), "#d9a66f", INK)  # cork board
    d.rectangle((12, 64, 58, 102), "#e8bd88", DARK)

    d.rectangle((208, 36, 314, 190), WOOD, INK)  # wardrobe
    d.line((313, 37, 313, 189), MID)
    d.rectangle((203, 29, 319, 36), MID, INK)
    d.line((204, 30, 318, 30), WOOD)
    d.rectangle((213, 41, 309, 163), "#fff6e6", INK)
    d.line((214, 42, 308, 42), "#ecdcc2")
    d.rectangle((213, 168, 309, 185), LIGHT, INK)
    for x in (211, 304):
        d.rectangle((x, 190, x + 7, 196), DARK, INK)
    return im


def note(w, h, fold, colours):
    """A sticky note whose bottom right corner curls up."""
    paper, shadow, light = map(rgba, colours)
    im = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            a, b = w - 1 - x, h - 1 - y  # distance from the right and bottom edges
            if (x in (0, w - 1) and y in (0, h - 1)) or a + b < fold:
                continue
            flap = a <= fold and b <= fold
            if 0 in (x, y, a, b) or a + b == fold or (flap and fold in (a, b)):
                c = rgba(INK)
            elif flap:
                c = shadow if a + b < fold * 1.5 else light
            elif (b == fold + 1 and a <= fold + 1) or (a == fold + 1 and b <= fold + 1) or b == 1:
                c = shadow
            else:
                c = paper
            im.putpixel((x, y), c)
    for x, y in ((3, 3), (4, 3), (5, 3), (3, 4)):
        im.putpixel((x, y), light)
    return im


def paw(colour):
    im = Image.new("RGBA", (len(PAW[0]), len(PAW)))
    for y, row in enumerate(PAW):
        for x, c in enumerate(row):
            if c == "#":
                im.putpixel((x, y), rgba(colour))
    return im


if __name__ == "__main__":
    out = Path(__file__).parent.parent / "desktop/src/assets"
    room().convert("RGB").save(out / "room.png")
    for name, colours in NOTES.items():
        note(48, 46, 11, colours).save(out / f"note-{name}.png")
        note(18, 18, 5, colours).save(out / f"small-{name}.png")
    paw(INK).save(out / "paw-dark.png")
    paw("#ffffff").save(out / "paw-light.png")
    print("wrote room.png, the notes and the paws")
