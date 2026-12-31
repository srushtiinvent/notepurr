"""Draws every Notepurr cat frame, pixel by pixel.

Run:  python3 art/make_cat.py   (needs Pillow)
Writes desktop/src/assets/cat.png, one row per animation.
"""
import math
from pathlib import Path

from PIL import Image

from face import COLOURS, face

W, H = 88, 72
LEFT = 4  # spare columns left of x = 0, so cheek fur is never cut off
NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))


def disc(cx, cy, rx, ry):
    return {
        (x, y) for x in range(-LEFT, W - LEFT) for y in range(H)
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
    }


def curve(a, b, c, d, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        out.append(tuple(sum(q * p[j] for q, p in zip(k, (a, b, c, d))) for j in (0, 1)))
    return out


def tube(points, r0, r1=None):
    """A thick line whose radius changes from r0 to r1."""
    r1 = r0 if r1 is None else r1
    out, n = set(), len(points) - 1
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(points, points[1:])):
        steps = max(1, int(2 * math.hypot(x1 - x0, y1 - y0)))
        for j in range(steps + 1):
            t = j / steps
            r = r0 + (r1 - r0) * (i + t) / n
            out |= disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r)
    return out


def tuft(x, y, dx, dy, width):
    """A pointed lock of fur from (x, y) to (x + dx, y + dy)."""
    out = set()
    for i in range(13):
        t = i / 12
        r = max(0.55, width * (1 - t))
        out |= disc(x + dx * t, y + dy * t, r, r)
    return out


def fluffy_tail(points, base, tip, wave=0):
    """A bushy tail with fur sticking out on both sides."""
    out = tube(points, base, tip)
    n = len(points) - 1
    for i in range(5, n, 5):
        (x0, y0), (x1, y1) = points[i - 1], points[i + 1]
        k = math.hypot(x1 - x0, y1 - y0) or 1
        tx, ty = (x1 - x0) / k, (y1 - y0) / k
        r = base + (tip - base) * i / n
        for s in (1, -1):
            out |= tuft(points[i][0] + s * -ty * (r - 1.5), points[i][1] + s * tx * (r - 1.5),
                        s * -ty * 3 + tx * 3.5, s * tx * 3 + ty * 3.5, 2)
    (x0, y0), (x1, y1) = points[-3], points[-1]
    k = math.hypot(x1 - x0, y1 - y0) or 1
    return out | tuft(x1, y1, (x1 - x0) / k * (tip + 3.5), (y1 - y0) / k * (tip + 3.5), tip * 0.8)


class Frame:
    def __init__(self):
        self.px = {}

    def put(self, x, y, c):
        if -LEFT <= x < W - LEFT and 0 <= y < H:
            self.px[(x, y)] = c

    def part(self, mask, fill="W", shade="S", sx=2, sy=3):
        """Fill a shape, shade its lower right edge, and outline it."""
        for x, y in mask:
            for dx, dy in NEAR:
                if (x + dx, y + dy) not in mask:
                    self.put(x + dx, y + dy, "K")
        for x, y in mask:
            edge = (x + sx, y) not in mask or (x, y + sy) not in mask
            self.put(x, y, shade if edge else fill)

    def fur(self, *marks, c="S"):
        """Small v-shaped strokes that suggest soft fur."""
        for x, y in marks:
            for dx, dy in ((-2, -1), (-1, 0), (0, 1), (1, 0), (2, -1)):
                if self.px.get((x + dx, y + dy)) == "W":
                    self.put(x + dx, y + dy, c)

    def hem(self, *points, c="T"):
        """A zigzag line along the bottom of a layer of fur."""
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0))
            for i in range(n + 1):
                x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
                if self.px.get((x, y)) in ("W", "S"):
                    self.put(x, y, c)

    def face(self, ox, oy, eyes="open"):
        """The logo face, with fluffy cheeks and chin added around the outside."""
        fur = disc(ox + 20, oy + 23, 16.5, 10.5)
        for x, y, dx, dy in ((14.5, 18, 5, 1), (14.5, 22, 5.5, 2.5), (13, 26, 5, 3.5),
                             (10, 29, 3, 5), (5, 31, 1.5, 5.5), (0, 32, 0, 6.5)):
            for s in (1, -1):
                fur |= tuft(ox + 20 + s * x, oy + y, s * dx, dy, 3 if y < 28 else 4)
        body = {p for p, c in self.px.items() if c != "K"}
        self.part(fur, sx=1, sy=2)
        for x, y in body - fur:  # a soft grey edge where the chin rests on her chest
            if y > oy + 28 and self.px[(x, y)] == "K":
                self.put(x, y, "T")
        for y, row in enumerate(face(eyes)):
            for x, c in enumerate(row):
                side = min(x, 40 - x)
                if c == "K" and (ox + x, oy + y) in fur and ((side < 5 and y > 15) or y > 28):
                    c = "W"  # fur covers the logo's round outline and whisker tips
                if c != "." and not (c == "K" and y > 20 and side < 5):
                    self.put(ox + x, oy + y, c)
        for x in (-7, 0, 7):  # soft marks under the mouth
            self.fur((ox + 20 + x, oy + 33 - abs(x) // 4))

    def image(self):
        im = Image.new("RGBA", (W, H))
        for (x, y), c in self.px.items():
            v = COLOURS[c]
            im.putpixel((x + LEFT, y), tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
        return im


def sit(eyes="open", sway=0.0):
    f = Frame()
    f.part(fluffy_tail(curve((44, 64), (66, 67), (70, 54), (64 + sway, 42)), 5, 5.8))
    body = disc(33, 47, 17, 11.5) | disc(23.5, 59, 10, 9) | disc(42.5, 59, 10, 9) | disc(33, 53, 18, 8)
    for s in (1, -1):                         # thick double coat, chest then hips
        for x, y, dx, dy in ((12, 40, 5, 0.5), (14, 44, 5.5, 2), (15, 48, 5, 3), (16, 52, 4.5, 3),
                             (16, 56, 4.5, 3), (16.5, 60, 4, 2.5)):
            body |= tuft(33 + s * x, y, s * dx, dy, 3)
    f.part(body)
    for s in (1, -1):                         # round back legs
        f.hem(*((33 + s * x, y) for x, y in ((8, 63), (8, 60), (10, 58), (13, 57))))
    for x in (26, 40):                        # front paws
        f.part(disc(x, 66.5, 5.6, 3), sy=1)
        for toe in (-2, 2):
            f.put(x + toe, 67, "K")
            f.put(x + toe, 68, "K")
    for y in range(58, 65):                   # line between the front legs
        f.put(33, y, "S" if y < 60 else "K")
    f.hem((23, 42), (25, 45), (27, 42), c="S")         # layers of chest fur
    f.hem((39, 42), (41, 45), (43, 42), c="S")
    f.hem((29, 43), (31, 47), (33, 43), (35, 47), (37, 43), c="S")
    f.hem((18, 47), (21, 52), (23, 48), (26, 55), (28, 51), (30, 57), (32, 53), (33, 59),
          (34, 53), (36, 57), (38, 51), (40, 55), (43, 48), (45, 52), (48, 47))
    for s in (1, -1):                         # fur between the chest and the legs
        f.hem(*((33 + s * x, y) for x, y in ((17, 52), (15, 55), (13, 52), (11, 56), (9, 53))), c="S")
    f.hem((24, 47), (26, 50), (28, 47), c="S")
    f.hem((38, 47), (40, 50), (42, 47), c="S")
    f.face(12, 3, eyes)
    return f


def walk(step):
    """step runs from 0 to 1 over one full stride. She faces right."""
    f = Frame()
    bob = 1 if step % 0.5 >= 0.25 else 0
    wave = math.sin(2 * math.pi * step)

    def leg(hip, phase, far):
        a = 2 * math.pi * (step + phase)
        foot = hip + 5.5 * math.cos(a)
        lift = max(0.0, -math.sin(a)) * 4
        shape = tube([(hip, 52 + bob), ((hip + foot) / 2 + 1, 59), (foot, 65 - lift)], 3.6, 3)
        shape |= disc(foot + 1.2, 66.5 - lift, 4.4, 2.6)
        f.part(shape, "S" if far else "W", "T" if far else "S", sy=1)
        return shape

    leg(25, 0.5, True)
    leg(52, 0.75, True)
    f.part(fluffy_tail(curve((17, 48 + bob), (4, 46), (12, 32), (9 + 2 * wave, 23)), 4.5, 5.4))
    near = leg(20, 0.0, False) | leg(47, 0.25, False)
    body = disc(22, 48 + bob, 12, 10.5) | disc(35, 48 + bob, 18, 9.5) | disc(47, 48 + bob, 11, 10.5)
    for x in (29, 35, 41):                    # belly fur
        body |= tuft(x, 54 + bob, -3.5, 5, 4)
    for x, y in ((14, 43), (12, 49)):         # back fur
        body |= tuft(x, y + bob, -4.5, 4, 3)
    body |= disc(53, 45 + bob, 9.5, 9.5)      # full, fluffy chest
    for x, y, dx, dy in ((59, 43, 5, 1.5), (59, 47, 5, 3.5), (57, 51, 3.5, 5), (52, 53, 1, 5)):
        body |= tuft(x, y + bob, dx, dy, 3)
    for x in (22, 28, 34):
        body |= tuft(x, 41 + bob, -5.5, -2, 3)
    f.part(body)
    for x, y in near:                         # blend the near legs into the body
        if 51 + bob <= y <= 59 + bob and (x - 1, y) in near and (x + 1, y) in near:
            f.put(x, y, "W")
    f.hem(*((x, y + bob) for x, y in (        # layers of chest fur
        (42, 42), (43, 49), (46, 46), (48, 55), (51, 50), (54, 56), (56, 50), (59, 53), (61, 47))))
    f.hem(*((x, y + bob) for x, y in ((48, 44), (50, 48), (52, 44), (54, 48), (56, 44))), c="S")
    f.fur((22, 45 + bob), (30, 48 + bob), (20, 51 + bob), (35, 50 + bob))
    f.face(37, 5 + bob)
    return f


def sleep(breath):
    f = Frame()
    top = breath / 2
    body = disc(52, 53 - top, 23, 13 + top)
    for x, y, dx, dy in ((50, 43, -6, -3.5), (58, 43, -6, -3.5), (62, 44, 6, -2.5), (70, 50, 5.5, 0), (72, 57, 4, 3)):
        body |= tuft(x, y - top, dx, dy, 3)
    f.part(body)
    f.fur((50, 48 - int(top)), (59, 50 - int(top)), (53, 54), (66, 54))
    f.part(fluffy_tail(curve((73, 58), (76, 65), (60, 64.5), (48, 64)), 3.8, 4.2), sy=2)
    f.face(0, 31, "closed")
    return f


ROWS = {
    "sit": [sit(), sit(sway=-2), sit(sway=2), sit("closed")],
    "walk": [walk(i / 8) for i in range(8)],
    "sleep": [sleep(b) for b in (0, 1, 2)],
}


def sheet():
    im = Image.new("RGBA", (W * max(map(len, ROWS.values())), H * len(ROWS)))
    for r, frames in enumerate(ROWS.values()):
        for c, frame in enumerate(frames):
            im.paste(frame.image(), (c * W, r * H))
    return im


if __name__ == "__main__":
    out = Path(__file__).parent.parent / "desktop/src/assets/cat.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet().save(out)
    print("wrote", out.name)
