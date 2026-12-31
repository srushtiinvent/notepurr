"""Draws every Notepurr cat frame, pixel by pixel.

Run:  python3 art/make_cat.py   (needs Pillow)
Writes desktop/src/assets/cat.png, one row per animation.
"""
import math
from pathlib import Path

from PIL import Image

from face import COLOURS, EYES, face

W, H = 88, 72
LEFT = 4  # spare columns left of x = 0, so cheek fur is never cut off
STRIDE = 5.5  # how far each paw swings, matched to WALK_SPEED in core/cat.ts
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

    def face(self, ox, oy, eyes="open", chin=True):
        """The logo face, with fluffy cheeks and chin added around the outside."""
        fur = disc(ox + 20, oy + 23, 16.5, 10.5)
        for x, y, dx, dy in ((14.5, 18, 5, 1), (14.5, 22, 5.5, 2.5), (13, 26, 5, 3.5),
                             (10, 29, 3, 5), (5, 31, 1.5, 5.5), (0, 32, 0, 6.5)):
            if y > 28 and not chin:
                continue  # a flat chin, for resting on her paws
            for s in (1, -1):
                fur |= tuft(ox + 20 + s * x, oy + y, s * dx, dy, 3 if y < 28 else 4)
        body = {p for p, c in self.px.items() if c != "K"}
        self.part(fur, sx=1, sy=2)
        for x, y in body - fur:  # a soft grey edge where her face rests on her fur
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

    def side_head(self, ox, oy):
        """Her head from the side, looking right. (ox, oy) is the middle of the head."""
        def at(*points):
            return [(ox + x, oy + y) for x, y in points]

        def ear(base0, base1, tip, r):
            mid = ((base0[0] + base1[0]) / 2, (base0[1] + base1[1]) / 2)
            out = set()
            for i in range(9):  # a fan of lines from the base to the tip
                t = i / 8
                b = (base0[0] + (base1[0] - base0[0]) * t, base0[1] + (base1[1] - base0[1]) * t)
                out |= tube(at(mid, b, tip), r, 0.6)
            return out

        def inside(mask):  # the pink part, with a darker right edge
            for x, y in mask:
                self.put(x, y, "P" if (x + 1, y) in mask else "D")

        self.part(ear((3, -9), (10, -8), (10, -18), 1.4), sx=1, sy=0)       # far ear
        inside(ear((7.5, -10), (9.5, -10), (9.7, -14.5), 0.7))
        body = {p for p, c in self.px.items() if c != "K"}
        head = disc(ox, oy, 13.5, 12) | disc(ox + 9.5, oy + 4.5, 6, 5.2)
        for x, y, dx, dy in ((-9, 0, -6, 1.5), (-9, 4, -5.5, 3.5), (-6, 8, -4.5, 4.5),
                             (-1, 9, -2.5, 5), (4, 9, -0.5, 4)):            # fluffy cheek
            head |= tuft(ox + x, oy + y, dx, dy, 3.6)
        self.part(head, sx=0, sy=2)
        for x, y in body - head:  # a soft edge where her cheek rests on her neck
            if y > oy - 6 and self.px[(x, y)] == "K":
                self.put(x, y, "T")
        self.part(ear((-10, -5), (0, -9), (-6.5, -19.5), 1.6), sx=0, sy=0)  # near ear
        for x, y in tube(at((-9, -4), (0, -8)), 2.2):                        # joins her head softly
            self.put(x, y, "W")
        inside(ear((-7.5, -8), (-2.5, -9.5), (-6, -15.5), 0.8))
        eye = EYES[0]
        for y, row in enumerate((".KKK.", "KKWWK", "KKWKK", "KEKKK", "KEEEK", ".KKK.")):
            for x, c in enumerate(row):
                if c != ".":
                    self.put(ox + 4 + x, oy - 4 + y, eye if c == "E" else c)
        for y, row in enumerate(("PPP", "PPD", ".D.")):                      # nose
            for x, c in enumerate(row):
                if c != ".":
                    self.put(ox + 13 + x, oy + 2 + y, c)
        for x, y in ((13, 5), (13, 6), (12, 7), (11, 7), (10, 7), (9, 6)):   # smile
            self.put(ox + x, oy + y, "K")
        for x, y in ((2, 4), (3, 4), (4, 4), (1, 5), (2, 5), (3, 5), (4, 5)):
            self.put(ox + x, oy + y, "B")
        for x, y in ((-6, 3), (-5, 3), (-4, 3), (-3, 3), (-2, 3), (-6, 6), (-5, 6), (-4, 6), (-3, 5), (-2, 5),
                     (-4, 9), (-3, 8), (-2, 8), (-1, 7)):                    # whiskers on her cheek
            self.put(ox + x, oy + y, "K")
        for x, y in ((18, 2), (19, 2), (20, 1), (18, 5), (19, 5), (20, 6)):  # and past her nose
            self.put(ox + x, oy + y, "T")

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
    """step runs from 0 to 1 over one full stride. She faces right, seen from the side."""
    f = Frame()
    bob = 1 if step % 0.5 >= 0.25 else 0
    wave = math.sin(2 * math.pi * step)

    def leg(hip, phase, far, back):
        a = 2 * math.pi * (step + phase)
        foot = hip + STRIDE * math.cos(a)
        lift = max(0.0, -math.sin(a)) * 4
        if back:   # thigh, then the heel sticking out behind
            joints = [(hip + 1, 50 + bob), (hip + 1.5, 55 + bob), (foot - 2, 60.5 - lift), (foot - 1, 65 - lift)]
            shape = tube(joints, 6.5, 3)
        else:      # a straight front leg that bends when lifted
            joints = [(hip, 48 + bob), (hip + lift * 0.6, 56 + bob), (foot, 65 - lift)]
            shape = tube(joints, 5.5, 3)
        shape |= disc(foot + 1, 66 - lift, 4.4, 2.8)
        shape = {p for p in shape if p[1] <= 68}
        f.part(shape, "S" if far else "W", "T" if far else "S", sx=1, sy=1)
        return shape

    leg(26, 0.5, True, True)
    leg(53, 0.75, True, False)
    tail = curve((20, 38 + bob), (9, 42 + bob), (4, 34), (9, 26), 14)          # out and up,
    tail += curve((9, 26), (13, 19), (14 + wave, 11), (8 + wave, 11), 14)[1:]  # then the tip curls back
    f.part(fluffy_tail(tail, 4, 5))
    near = leg(21, 0.0, False, True) | leg(49, 0.25, False, False)
    body = disc(25, 44 + bob, 12.5, 12.5) | disc(37, 42.5 + bob, 15, 10.8) | disc(50, 43 + bob, 12.5, 13)
    body |= tube([(55, 33 + bob), (45, 41 + bob)], 8, 9)                     # neck
    for x, y, dx, dy in ((47, 30, -5, -1), (42, 34, -6, -1)):  # mane
        body |= tuft(x, y + bob, dx, dy, 3.2)
    for x, y, dx, dy in ((60, 43, 4.5, 3), (59, 47, 4, 4), (56, 51, 3.5, 4.5)):  # fluffy chest
        body |= tuft(x, y + bob, dx, dy, 3.6)
    for x, y in ((34, 49), (39, 50), (44, 52)):                               # belly fur
        body |= tuft(x, y + bob, -3, 4, 2.8)
    f.part(body)
    for x, y in near:                                                         # blend the near legs in
        low = 57 + bob if f.px[(x, y)] != "K" else 60 + bob
        if 46 <= y <= low and all((x + dx, y + dy) in near for dx, dy in NEAR):
            f.put(x, y, "W")
    f.hem(*((x, y + bob) for x, y in ((31, 55), (32, 51), (31, 47))))         # thigh
    f.hem(*((x, y + bob) for x, y in ((51, 46), (53, 50), (55, 46), (57, 51), (59, 47))))
    f.fur((26, 37 + bob), (35, 39 + bob), (20, 45 + bob), (39, 47 + bob), (44, 37 + bob))
    f.side_head(61, 29 + bob)
    return f


def walk_left(step):
    """Mirrors the walk, then swaps her eyes back in case they have different colours."""
    f = Frame()
    swap = {"Y": "U", "U": "Y"}
    f.px = {(W - 2 * LEFT - 1 - x, y): swap.get(c, c) for (x, y), c in walk(step).px.items()}
    return f


LETTER_Z = ("ZZZZZ", "...ZZ", "..ZZ.", ".ZZ..", "ZZZZZ")


def sleep(breath, z):
    """Curled up with her chin on her paws. z moves the little sleepy letter."""
    f = Frame()
    top = breath / 2
    body = disc(52, 55 - top, 24, 13.5 + top) | disc(50, 63, 27, 6)
    for x, y, dx, dy in ((58, 43, 5, -2), (65, 46, 5, -1), (71, 51, 5, 1), (74, 57, 4, 2)):
        body |= tuft(x, y - top, dx, dy, 3.4)
    f.part({p for p in body if p[1] <= 68}, sx=2, sy=3)
    f.fur((52, 48 - int(top)), (61, 50 - int(top)), (56, 54), (67, 55))
    tail = tube(curve((73, 60), (74, 65), (58, 64.5), (42, 64.5)), 4.2, 3.6)
    for x in (66, 58, 50):                    # fur along the top of the tail
        tail |= tuft(x, 63, -4.5, -4, 2.6)
    f.part({p for p in tail if p[1] <= 68}, sx=1, sy=2)
    f.face(2, 30, "closed", chin=False)
    for x in (15, 30):                        # paws under her chin
        f.part({p for p in disc(x, 66.5, 5.8, 3) if p[1] <= 68}, sx=1, sy=1)
        f.put(x - 2, 68, "K")
        f.put(x + 2, 68, "K")
    if z is not None:
        for y, row in enumerate(LETTER_Z):
            for x, c in enumerate(row):
                if c == "Z":
                    f.put(48 + z * 5 + x, 31 - z * 7 + y, c)
    return f


ROWS = {
    "sit": [sit(), sit(sway=-2), sit(sway=2), sit("closed")],
    "walk": [walk(i / 8) for i in range(8)],
    "sleep": [sleep(0, None), sleep(1, 0), sleep(2, 1), sleep(1, 2)],
    "walkLeft": [walk_left(i / 8) for i in range(8)],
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
