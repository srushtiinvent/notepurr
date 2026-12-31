"""Makes preview.gif, showing every pose moving.

Run:  python3 art/make_preview.py   (needs Pillow)
"""
from pathlib import Path

from PIL import Image

from make_cat import H, ROWS, W

SIT = [0] * 16 + [1] * 4 + [0] * 4 + [2] * 4 + [0] * 18 + [3] * 2
SLEEP = [0] * 8 + [1] * 4 + [2] * 8 + [1] * 4

poses = {name: [frame.image() for frame in frames] for name, frames in ROWS.items()}
out = []
for t in range(48):
    im = Image.new("RGBA", (W * 3 + 16, H + 8), "#8fb3a5")
    shown = (poses["sit"][SIT[t]], poses["walk"][t % 8], poses["sleep"][SLEEP[t % 24]])
    for i, pose in enumerate(shown):
        im.alpha_composite(pose, (4 + i * (W + 4), 4))
    im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    out.append(im.convert("P", palette=Image.ADAPTIVE, colors=16))
out[0].save(Path(__file__).parent / "preview.gif", save_all=True, append_images=out[1:], duration=110, loop=0)
print("wrote preview.gif")
