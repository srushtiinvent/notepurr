"""Draws the Notepurr logo and app icon.

Run:  python3 art/make_logo.py   (needs Pillow)
"""
from pathlib import Path

from PIL import Image, ImageDraw

from face import COLOURS, HEIGHT, WIDTH, face


def logo(cell, eyes="logo"):
    im = Image.new("RGBA", (WIDTH * cell, HEIGHT * cell))
    d = ImageDraw.Draw(im)
    for y, row in enumerate(face(eyes)):
        for x, c in enumerate(row):
            if c != ".":
                d.rectangle((x * cell, y * cell, (x + 1) * cell - 1, (y + 1) * cell - 1), COLOURS[c])
    return im


def icon():
    im = Image.new("RGBA", (1024, 1024))
    art = logo(23)  # transparent background
    im.alpha_composite(art, ((1024 - art.width) // 2, (1024 - art.height) // 2))
    return im


def tray():
    """Only the black lines. macOS recolours them to suit a light or dark menu bar."""
    im = Image.new("RGBA", (WIDTH, HEIGHT))
    for y, row in enumerate(face("logo")):
        for x, c in enumerate(row):
            if c == "K":
                im.putpixel((x, y), (0, 0, 0, 255))
    return im


if __name__ == "__main__":
    here = Path(__file__).parent
    logo(24).save(here / "logo.png")
    icon().save(here / "icon.png")
    tray().save(here.parent / "desktop/src-tauri/icons/tray.png")
    print("wrote logo.png, icon.png and tray.png")
