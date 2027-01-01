"""Copies the cat to the download page and draws the picture shown when its link is shared.

Run:  python3 art/make_site_art.py   (needs Pillow)
"""
from pathlib import Path

from PIL import Image

from make_cat import ROWS, sheet
from make_logo import logo

site = Path(__file__).parent.parent / "site"
sheet().save(site / "cat.png")
logo(4).save(site / "icon.png")

share = Image.new("RGBA", (200, 105), "#fff6e6")
share.paste("#fbc4cc", (0, 88, 200, 105))
for pose, x in (("walk", 4), ("sit", 104)):
    share.alpha_composite(ROWS[pose][1 if pose == "walk" else 0].image(), (x, 19))
share.resize((1200, 630), Image.NEAREST).convert("RGB").save(site / "share.png")
print("wrote cat.png, icon.png and share.png")
