"""Draws every Notepurr cat frame, pixel by pixel.

Run:  python3 art/make_cat.py   (needs Pillow)
Writes desktop/src/assets/cat.png, one row per animation. Its colours are not hers: red says which
part of her a pixel is, green says which patterns give it her second colour, and blue is for the
cloth of an outfit (see outfits.py). The app paints her in the colours you choose (core/looks.ts).
"""
import math
from pathlib import Path

from PIL import Image

from face import COLOURS, face
from patterns import curve, marks

W, H = 88, 72
TOP = 18  # empty rows above her, for the tall ears of some outfits
LEFT = 4  # spare columns left of x = 0, so cheek fur is never cut off
STRIDE = 5.5  # how far each paw swings, matched to WALK_SPEED in core/cat.ts
PARTS = ".WSTKPDBZLRH"  # the same order as in core/looks.ts
CLOTH = ".abcdeghilx"  # the same order as OUTFITS in core/looks.ts
NEAR = ((1, 0), (-1, 0), (0, 1), (0, -1))


def disc(cx, cy, rx, ry):
    return {
        (x, y) for x in range(max(-LEFT, int(cx - rx) - 1), min(W - LEFT, int(cx + rx) + 2))
        for y in range(max(-TOP, int(cy - ry) - 1), min(H, int(cy + ry) + 2))
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1
    }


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
    def __init__(self, pose, bob=0, mirrored=False):
        self.px = {}
        self.pose, self.bob, self.mirrored = pose, bob, mirrored

    def put(self, x, y, c):
        if -LEFT <= x < W - LEFT and -TOP <= y < H:
            self.px[(x, y)] = c

    def tuft(self, *shape):
        return tuft(*shape)

    def done(self):
        return self

    def part(self, mask, fill="W", shade="S", sx=2, sy=3, name=""):
        """Fill a shape, shade its lower right edge, and outline it. Outfits use the name."""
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
        for y, row in enumerate((".KKK.", "KKHHK", "KKHKK", "KLKKK", "KLLLK", ".KKK.")):
            for x, c in enumerate(row):
                if c != ".":
                    self.put(ox + 4 + x, oy - 4 + y, c)
        nose = {(ox + 13 + x, oy + 2 + y): c for y, row in enumerate(("PPP", "PPD", ".D."))
                for x, c in enumerate(row) if c != "."}
        for x, y in nose:                                                    # outlined, like the logo
            for dx, dy in NEAR:
                self.put(x + dx, y + dy, "K")
        for (x, y), c in nose.items():
            self.put(x, y, c)
        for x, y in ((13, 5), (13, 6), (12, 7), (11, 7), (10, 7), (9, 6)):   # smile
            self.put(ox + x, oy + y, "K")
        for x, y in ((2, 4), (3, 4), (4, 4), (1, 5), (2, 5), (3, 5), (4, 5)):
            self.put(ox + x, oy + y, "B")
        for x, y in ((-6, 3), (-5, 3), (-4, 3), (-3, 3), (-2, 3), (-6, 6), (-5, 6), (-4, 6), (-3, 5), (-2, 5),
                     (-4, 9), (-3, 8), (-2, 8), (-1, 7)):                    # whiskers on her cheek
            self.put(ox + x, oy + y, "K")
        for x, y in ((18, 2), (19, 2), (20, 1), (18, 5), (19, 5), (20, 6)):  # and past her nose
            self.put(ox + x, oy + y, "K")

    def image(self):
        im = Image.new("RGBA", (W, H))
        for (x, y), c in self.px.items():
            v = COLOURS[c]
            im.putpixel((x + LEFT, y), tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
        return im

    def key(self):
        """The same picture, with parts and patterns in place of colours."""
        im = Image.new("RGBA", (W, TOP + H))
        for (x, y), c in self.px.items():
            px = W - 2 * LEFT - 1 - x if self.mirrored else x
            green = marks(self.pose, px, y - self.bob) if c in "WST" else 0
            # Far apart, so that a small colour change by the browser does no harm.
            red, blue = (0, CLOTH.index(c)) if c in CLOTH else (PARTS.index(c), 0)
            im.putpixel((x + LEFT, TOP + y), (red * 20, green * 16, blue * 20, 255))
        return im


def sit(eyes="open", sway=0.0, new=Frame):
    f = new("sit")
    f.part(fluffy_tail(curve((44, 64), (66, 67), (70, 54), (64 + sway, 42)), 5, 5.8), name="tail")
    body = disc(33, 47, 17, 11.5) | disc(23.5, 59, 10, 9) | disc(42.5, 59, 10, 9) | disc(33, 53, 18, 8)
    for s in (1, -1):                         # thick double coat, chest then hips
        for x, y, dx, dy in ((12, 40, 5, 0.5), (14, 44, 5.5, 2), (15, 48, 5, 3), (16, 52, 4.5, 3),
                             (16, 56, 4.5, 3), (16.5, 60, 4, 2.5)):
            body |= f.tuft(33 + s * x, y, s * dx, dy, 3)
    f.part(body, name="body")
    for s in (1, -1):                         # round back legs
        f.hem(*((33 + s * x, y) for x, y in ((8, 63), (8, 60), (10, 58), (13, 57))))
    for x in (26, 40):                        # front paws
        f.part(disc(x, 66.5, 5.6, 3), sy=1, name="paw")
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
    return f.done()


def walk(step, new=Frame):
    """step runs from 0 to 1 over one full stride. She faces right, seen from the side."""
    bob = 1 if step % 0.5 >= 0.25 else 0
    f = new("walk", bob)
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
    f.part(fluffy_tail(tail, 4.6, 5.4), name="tail")
    near = leg(21, 0.0, False, True) | leg(49, 0.25, False, False)
    body = disc(26, 44 + bob, 15, 15) | disc(39, 44.5 + bob, 16, 14.5) | disc(50, 45 + bob, 14, 14)
    body |= tube([(55, 33 + bob), (45, 41 + bob)], 9.5, 11)                     # neck
    for x, y, dx, dy in ((42, 32, -6, 0),):  # mane
        body |= f.tuft(x, y + bob, dx, dy, 3.2)
    for x, y, dx, dy in ((61, 44, 5, 3), (60, 49, 4.5, 4), (57, 53, 3.5, 4.5)):  # fluffy chest
        body |= f.tuft(x, y + bob, dx, dy, 3.6)
    for x, y in ((31, 55), (37, 56), (43, 56)):                               # belly fur
        body |= f.tuft(x, y + bob, -3, 4, 2.8)
    f.part(body, name="body")
    for x, y in near:                                                         # blend the near legs in
        low = 60 + bob if f.px[(x, y)] != "K" else 63 + bob
        if 46 <= y <= low and all((x + dx, y + dy) in near for dx, dy in NEAR):
            f.put(x, y, "W")
    f.hem(*((x, y + bob) for x, y in ((33, 57), (35, 52), (33, 47), (29, 45))))         # thigh
    f.hem(*((x, y + bob) for x, y in ((51, 46), (53, 50), (55, 46), (57, 51), (59, 47))))
    f.fur((26, 37 + bob), (35, 39 + bob), (20, 45 + bob), (39, 47 + bob), (44, 37 + bob))
    f.side_head(61, 29 + bob)
    return f.done()


def walk_left(step, new=Frame):
    """Mirrors the walk. You now see her other side, so her other eye."""
    right = walk(step, new)
    f = Frame("walk", right.bob, mirrored=True)
    f.px = {(W - 2 * LEFT - 1 - x, y): "R" if c == "L" else c for (x, y), c in right.px.items()}
    return f


LETTER_Z = ("ZZZZZ", "...ZZ", "..ZZ.", ".ZZ..", "ZZZZZ")


def sleep(breath, z, new=Frame):
    """Curled into a ball with her tail under her chin. z moves the little sleepy letter."""
    f = new("sleep")
    f.rise = top = breath / 2
    t = int(top)
    body = disc(47, 51 - top, 25.5, 18 + top) | disc(47, 60, 27, 9)
    for x, y, dx, dy in ((50, 34, 5, -1.5), (58, 37, 5, -0.5), (65, 42, 4.5, 1), (70, 49, 4, 2.5)):
        body |= f.tuft(x, y - top, dx, dy, 3.4)
    body = {p for p in body if p[1] <= 68}
    f.part(body, sx=2, sy=2, name="body")
    f.fur((50, 40 - t), (59, 43 - t), (66, 49 - t), (60, 56))
    f.hem((52, 55), (53, 52), (56, 50), (60, 50))  # curled back leg
    tail = tube(curve((70, 57), (72, 67), (56, 64), (22, 64.5)), 5, 4.2) | f.tuft(22, 64.5, -7, 0.5, 3.6)
    for x in (62, 54):                             # fur along the top of the tail
        tail |= f.tuft(x, 62, -4.5, -3.5, 2.8)
    tail = {p for p in tail if p[1] <= 68}
    f.part(tail, sx=1, sy=2, name="tail")
    for x, y in body - tail:                       # a soft edge between her tail and body
        if f.px[(x, y)] == "K" and all((x + dx, y + dy) in body | tail for dx, dy in NEAR):
            f.put(x, y, "T")
    f.face(5, 29, "closed", chin=False)
    if z is not None:
        for y, row in enumerate(LETTER_Z):
            for x, c in enumerate(row):
                if c == "Z":
                    f.put(54 + z * 5 + x, 22 - z * 7 + y, c)
    return f.done()


def rows(new=Frame):
    """Every frame she has. `new` starts a frame, so that outfits.py can dress her."""
    return {
        "sit": [sit(new=new), sit(sway=-2, new=new), sit(sway=2, new=new), sit("closed", new=new),
                *(sit("happy", sway, new) for sway in (0, -3, 3))],  # while you pet her
        "walk": [walk(i / 8, new) for i in range(8)],
        "sleep": [sleep(0, None, new), sleep(1, 0, new), sleep(2, 1, new), sleep(1, 2, new)],
        "walkLeft": [walk_left(i / 8, new) for i in range(8)],
    }


ROWS = rows()


def sheet(draw=Frame.image, frames=ROWS):
    pictures = [[draw(frame) for frame in row] for row in frames.values()]
    height = pictures[0][0].height
    im = Image.new("RGBA", (W * max(map(len, pictures)), height * len(pictures)))
    for r, row in enumerate(pictures):
        for c, picture in enumerate(row):
            im.paste(picture, (c * W, r * height))
    return im


if __name__ == "__main__":
    out = Path(__file__).parent.parent / "desktop/src/assets/cat.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet(Frame.key).save(out)
    print("wrote", out.name)
