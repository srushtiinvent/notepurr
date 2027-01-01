"""Draws her outfits: plush suits with a hood, worn over the same cat in every pose.

Run:  python3 art/outfits.py   (needs Pillow)
Writes one picture for each outfit to desktop/src/assets/outfits, laid out like cat.png. The
colours of the cloth are in core/looks.ts. Here each one is a letter:

  a b c  cloth, its shadow and its deep shadow      l  light cloth
  d e    second cloth and its shadow                i  inside of the ears
  g h    spots and their shadow                     x  heart, horns and buttons
"""
import math
import random
from functools import partial
from multiprocessing import Pool
from pathlib import Path

from face import face
from make_cat import H, LEFT, NEAR, TOP, W, Frame, curve, disc, rows, sheet, tube, tuft

OUTFITS = ("Bunny", "Fox", "Shark", "Frog", "Raincoat", "Snow day", "Cow", "Leopard")

HEART = (".xx.xx.", "xxxxxxx", "xxxxxxx", "xxxxxxx", ".xxxxx.", "..xxx..", "...x...")
TEETH = ("KdddddK", ".KdddK.", "..KdK..", "...K...")
BOW = (".KKK.KKK.", "KdddKdddK", "KddeKeddK", "KdddKdddK", ".KKK.KKK.")


def scatter(seed, tries, make, apart):
    """Random places that keep away from each other. The same ones every time."""
    dice, out = random.Random(seed), []
    for _ in range(tries):
        new = make(dice)
        if all(apart(new, old) for old in out):
            out.append(new)
    return out


LEOPARD = scatter(4, 6000, lambda r: (r.uniform(-6, 90), r.uniform(-20, 74), r.uniform(1.2, 2.3), r.uniform(1.1, 1.9)),
                  lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1]) > p[2] + q[2] + 1.5)
PLUSH = scatter(5, 4000, lambda r: (r.randint(-4, 84), r.randint(-18, 70)),
                lambda p, q: math.hypot(p[0] - q[0], (p[1] - q[1]) * 1.3) > 4.6)
COW = ((47, 9, 9, 8), (17, 20, 6, 8), (20, 50, 7, 8), (47, 59, 8, 6), (36, 36, 8, 7), (31, 50, 9, 8), (56, 54, 7, 6),
       (62, 44, 8, 8))


def spotted(kind, x, y):
    """True where the cloth has a spot."""
    if kind == "Leopard":
        return any(((x - a) / u) ** 2 + ((y - b) / v) ** 2 <= 1 for a, b, u, v in LEOPARD)
    if kind == "Cow":
        edge = 1 + 0.15 * math.sin(x * 1.3 + y)
        return any(math.hypot((x - a) / u, (y - b) / v) <= edge for a, b, u, v in COW)
    if kind not in ("Fox", "Frog"):
        return False
    size = 8 if kind == "Fox" else 11
    row = math.floor(y / size)
    shift = row % 2 * size / 2
    col = math.floor((x + shift) / size)
    r = (col * 7349 + row * 9151) % 97 / 97
    away = math.hypot(x + shift - (col + 0.35 + 0.3 * r) * size, y - (row + 0.4 + 0.25 * (r * 7 % 1)) * size)
    return away <= (1.3 if kind == "Fox" else 2.4 + r)


def plush(mask, low=99, long=1.3, gap=5.2, width=3):
    """Adds small round bumps all around a shape, down to the line `low`."""
    out, used = set(mask), []
    near = [(i, j) for i in range(-4, 5) for j in range(-4, 5) if i * i + j * j <= 16]
    for x, y in sorted(mask, key=lambda p: (p[1], p[0])):
        if y > low or all((x + i, y + j) in mask for i, j in NEAR):
            continue
        if any(math.hypot(x - a, y - b) < gap for a, b in used):
            continue
        used.append((x, y))
        nx = -sum(i for i, j in near if (x + i, y + j) in mask)
        ny = -sum(j for i, j in near if (x + i, y + j) in mask)
        k = math.hypot(nx, ny) or 1
        out |= disc(x - nx / k * (width - long), y - ny / k * (width - long), width, width)
    return out


class Dressed(Frame):
    """A cat in an outfit. Her poses draw her as always, and this turns her body into cloth."""

    def __init__(self, kind, pose, bob=0):
        super().__init__(pose, bob)
        self.kind = kind
        self.sewn = False  # the body is finished, so new shapes are no longer changed
        self.face_hole = set()

    # Her body, in the order the poses draw it

    def tuft(self, x, y, *shape):
        return tuft(x, y, *shape) if y > 60.5 else set()  # the suit is smooth

    def fur(self, *marks, c="S"):
        pass

    def hem(self, *points, c="T"):
        if points[0] in {(41, 63), (25, 63), (33, 57 + self.bob), (52, 55)}:  # only her back legs show
            super().hem(*points, c=c)

    def part(self, mask, fill="W", shade="S", sx=2, sy=3, name=""):
        if self.sewn:
            return super().part(mask, fill, shade, sx, sy)
        if name == "tail" and self.kind != "Fox":  # the fox suit has a tail of its own
            fill, shade = "w", "s"
        if name == "body":
            mask = mask | self.suit()
        if name not in ("tail", "paw"):
            mask = plush(mask, {"sit": 60, "walk": 53, "sleep": 51}[self.pose])
        super().part(mask, fill, shade, sx, sy)

    def suit(self):
        """Goes over all her fluff, so she looks as round as without it."""
        b = self.bob
        if self.pose == "sit":
            return (disc(33, 54, 22.5, 14.4) | disc(33, 47, 20, 13) | disc(20.5, 58.5, 11.5, 10.2)
                    | disc(45.5, 58.5, 11.5, 10.2))
        if self.pose == "walk":
            return (disc(38, 46 + b, 27, 15.3) | disc(25, 45 + b, 16.5, 16) | disc(22.5, 52 + b, 13, 11.5)
                    | disc(54, 49 + b, 12.5, 12.5))
        return {p for p in disc(46, 51 - self.rise, 26.5, 19.5 + self.rise) if p[1] <= 68}

    def sew(self):
        """Turns the fur drawn so far into cloth, except her tail and paws, and decorates it."""
        kind, px, b = self.kind, self.px, self.bob
        paws = disc(26, 66.5, 5.6, 3) | disc(40, 66.5, 5.6, 3) if self.pose == "sit" else set()
        for (x, y), c in list(px.items()):
            paw = (x, y) in paws or (self.pose == "walk" and y >= 64)
            if c in "ws":
                px[(x, y)] = c.upper()
            elif c in "WST" and not paw:
                px[(x, y)] = "abc"["WST".index(c)]
            elif c in "WST" and kind == "Snow day":  # boots
                px[(x, y)] = "d" if c == "W" else "e"
        self.sewn = True
        if self.pose == "sit":
            self.sew_sitting()
        elif self.pose == "walk":
            self.sew_walking(b)

    def sew_sitting(self):
        kind, px = self.kind, self.px
        if kind == "Shark":  # fins
            for s in (1, -1):
                self.part(tube([(33 + s * 15, 46), (33 + s * 20, 52), (33 + s * 21, 55)], 4, 1.2), "a", "b", sx=1, sy=1)
        if kind in ("Fox", "Frog", "Shark"):  # tummy
            for p in plush(disc(33, 50, 9, 9), long=1, gap=4.4, width=2.4):
                if px.get(p, "K") != "K":
                    px[p] = "d"
        if kind == "Cow":  # udder
            self.part(disc(33, 52, 7, 4.5), "d", "e", sx=1, sy=1)
            for x in (30, 36):
                for y in (51, 52):
                    self.put(x, y, "e")
        if kind in ("Bunny", "Leopard"):
            self.heart(33, 50)
        if kind == "Raincoat":
            self.stripe(59, 62)
            for y in (50, 55):  # buttons
                self.stamp(35, y, ("xx", "xx"))
        if kind in ("Raincoat", "Snow day"):  # the line where it closes
            for y in range(42, 59 if kind == "Raincoat" else 63):
                self.put(33, y, "c")

    def sew_walking(self, b):
        kind, px = self.kind, self.px
        if kind in ("Fox", "Frog", "Shark"):
            for p in plush(disc(58, 50 + b, 6.5, 7.5), long=1, gap=4.4, width=2.4) | disc(42, 60 + b, 14, 3.5):
                if px.get(p, "K") != "K" and p[1] < 61:
                    px[p] = "d" if px[p] == "a" else "e"
        if kind in ("Bunny", "Leopard"):
            self.heart(57, 50 + b)
        if kind == "Cow":
            self.part(disc(38, 58 + b, 5, 2.5), "d", "e", sx=1, sy=1)
        if kind == "Raincoat":
            self.stripe(57 + b, 60 + b)
        if kind == "Shark":  # the fin on her back
            self.part(tube([(27, 32 + b), (22, 23 + b)], 5, 1.3), "a", "b", sx=1, sy=0)
            for p in disc(26, 36 + b, 7.5, 5):
                if p[1] > 30 + b and px.get(p) in ("K", "b"):
                    px[p] = "a"

    # Small pieces

    def stamp(self, x, y, picture):
        for r, row in enumerate(picture):
            for k, c in enumerate(row):
                if c != ".":
                    self.put(x + k, y + r, c)

    def heart(self, x, y):
        self.stamp(x - 3, y - 3, HEART)

    def stripe(self, top, bottom):
        for (x, y), c in list(self.px.items()):
            if c in "abc" and top <= y <= bottom:
                self.px[(x, y)] = "d" if y < bottom else "e"

    def scarf(self, wrap, end):
        """A band around her neck with one fringed end. Returns its pixels."""
        loose, band = tube(end, 2.7, 3.1), tube(wrap, 3.3)
        self.part(loose, "d", "e", sx=1, sy=0)
        (x0, y0), (x1, y1) = end[-2:]
        for x, y in loose:
            along = ((x - x1) * (x1 - x0) + (y - y1) * (y1 - y0)) / math.hypot(x1 - x0, y1 - y0)
            if along > -0.6 and (x if abs(y1 - y0) > abs(x1 - x0) else y) % 2:
                self.put(x, y, "e")
        self.part(band, "d", "e", sx=1, sy=2)
        return loose | band | {(x + i, y + j) for x, y in loose | band for i, j in NEAR}

    def ear(self, x, y, s):
        """(x, y) is where the ear joins the hood, and s is the side it leans to."""
        def both(outer, inner, fill="a", shade="b"):
            self.part(outer, fill, shade, sx=1, sy=0)
            for p in inner:
                self.put(*p, "i")

        kind, soft = self.kind, {"long": 0.7, "gap": 5, "width": 2.4}
        if kind == "Bunny":
            both(plush(tube([(x, y + 4), (x + s, y - 8), (x + s * 3, y - 15)], 4.6, 4.2), **soft),
                 tube([(x, y + 1), (x + s, y - 8), (x + s * 2.7, y - 14)], 2.2, 1.9))
        elif kind in ("Fox", "Snow day"):
            tall = -12 if kind == "Fox" else -10
            both(tuft(x, y + 4, s * 4, tall, 6.5), tuft(x, y + 3, s * 2.6, tall + 4, 3.2))
        elif kind == "Raincoat":  # her own ears, through the hood
            both(tuft(x, y + 3, s * 4, -12, 6.5), tuft(x, y + 2, s * 2.6, -7, 3.2), "W", "S")
        elif kind == "Leopard":
            both(plush(disc(x, y, 6, 6), **soft), disc(x, y, 3.3, 3.3))
        elif kind == "Frog":  # eyes instead of ears
            both(disc(x, y - 1, 6.6, 6.4), disc(x, y - 1, 4.3, 4.3))
            for p in disc(x, y - 1, 2.9, 2.9):
                self.put(*p, "K")
            self.put(round(x) + 1, round(y) - 2, "H")
        elif kind == "Cow":
            self.part(tuft(x - s * 2, y + 2, s * 2, -9, 3), "x", "x")  # horn
            both(tube([(x + s * 4, y + 6), (x + s * 9, y + 5), (x + s * 12, y + 7)], 3.8, 2),
                 tube([(x + s * 7, y + 6), (x + s * 11, y + 7)], 1.7, 1), *("gh" if s < 0 else "ab"))

    def open_hood(self, hole, hood):
        """Cuts the hole for her face, with a soft rim."""
        if self.kind != "Shark":
            wide = {(x + i, y + j) for x, y in hole for i in range(-2, 3) for j in range(-2, 3) if abs(i) + abs(j) < 3}
            rim = plush(wide, long=0.9, gap=3.6, width=2) & hood
            for p in rim:
                self.put(*p, "d" if self.kind in ("Raincoat", "Fox") else "l")
            for x, y in rim:
                if (x, y + 1) not in rim and (x, y + 1) in hood:
                    self.put(x, y + 1, "b")
        self.part(hole, sx=1, sy=2)
        self.face_hole = hole
        if self.kind != "Shark":
            for x, y in hole:
                for i, j in NEAR:
                    if (x + i, y + j) not in hole:
                        self.put(x + i, y + j, "c")

    def put_on_hood(self, hood, scarf, neck, sx):
        """Draws the hood. Where it rests on her body, below `neck`, the line is soft."""
        body = {p for p, c in self.px.items() if c in "abcdegh"} - scarf
        self.part(hood, "a", "b", sx=sx, sy=2)
        for p in body - hood:
            if self.px[p] == "K" and p[1] > neck:
                self.put(*p, "c")

    # Her head

    def face(self, ox, oy, eyes="open", chin=True):
        self.sew()
        kind = self.kind
        for s in (-1, 1):
            self.ear(ox + 20 + s * 13, oy + 5, s)
        if kind == "Shark":
            self.part(tube([(ox + 17, oy + 6), (ox + 20, oy - 3), (ox + 25, oy - 9)], 7, 1.6), "a", "b", sx=1, sy=0)
        scarf = set()
        if kind == "Snow day" and not chin:
            scarf = self.scarf(curve((ox + 37, oy + 6), (ox + 45, oy + 14), (ox + 45, oy + 26), (ox + 36, oy + 32)),
                               [(ox + 40, oy + 29), (ox + 46, oy + 32), (ox + 53, oy + 33)])
        hood = {p for p in plush(disc(ox + 20, oy + 20, 21.5, 18.5)) if chin or p[1] <= oy + 34}
        self.put_on_hood(hood, scarf, oy + 24, sx=1)
        hole = {p for p in disc(ox + 20, oy + 22.3, 17, 12.3) if chin or p[1] <= oy + 33}
        self.open_hood(hole, hood)
        for y, row in enumerate(face(eyes)):
            for x, c in enumerate(row):
                side, p = min(x, 40 - x), (ox + x, oy + y)
                whisker = c == "K" and y in (22, 23, 25) and 2 < side < 12
                drawn = c not in ".WS" and 14 <= y < 30 and side > 7
                fur = c in "WS" and 15 < y < 29 and side > 9
                if whisker or (p in hole and (drawn or fur)):
                    self.put(*p, c)
        if kind == "Shark":
            for x in (10, 17, 24):
                self.stamp(ox + x, oy + 10, TEETH)
        elif kind == "Frog":
            self.stamp(ox + 17, oy + 5, ("K.....K", ".KKKKK."))
        elif kind == "Raincoat" and chin:
            self.stamp(ox + 16, oy + 36, BOW)
            for x in (16, 23):
                self.part(disc(ox + x + 0.5, oy + 44, 1.6, 1.6), "d", "e", sx=1, sy=1)
        elif kind == "Snow day" and chin:
            self.scarf(curve((ox + 4, oy + 35), (ox + 12, oy + 40), (ox + 28, oy + 40), (ox + 36, oy + 35)),
                       [(ox + 29, oy + 38), (ox + 31, oy + 48)])
        if kind in ("Bunny", "Fox", "Shark", "Cow", "Leopard"):  # the animal's own little face
            for x in (13, 26):
                self.stamp(ox + x, oy + 4, ("KK", "KK"))
            self.stamp(ox + 18, oy + 6, ("K...K", ".KKK."))

    def side_head(self, ox, oy):
        self.sew()
        kind = self.kind
        if kind != "Cow":
            self.ear(ox + 5, oy - 11, 1)
        if kind == "Shark":
            self.part(tube([(ox - 1, oy - 10), (ox - 3, oy - 18), (ox - 7, oy - 24)], 6.5, 1.5), "a", "b", sx=1, sy=0)
        scarf = set()
        if kind == "Snow day":
            scarf = self.scarf(curve((ox - 18, oy + 3), (ox - 15, oy + 17), (ox, oy + 20.5), (ox + 7.5, oy + 13.5)),
                               [(ox - 3, oy + 17), (ox - 4, oy + 26)])
        hood = plush(disc(ox - 2, oy, 17, 15))
        self.put_on_hood(hood, scarf, oy - 4, sx=0)
        self.ear(ox - 7, oy - 10, -1)
        self.open_hood(disc(ox + 6, oy + 1.5, 9, 9.3) | disc(ox + 9.5, oy + 4.5, 6, 5.2), hood)
        bare = Frame("walk")
        bare.side_head(ox, oy)
        for (x, y), c in bare.px.items():
            dx, dy = x - ox, y - oy
            eye = 4 <= dx <= 8 and -4 <= dy <= 1
            nose = (dx >= 12 and 1 <= dy <= 6) or (9 <= dx <= 13 and 5 <= dy <= 7)
            whisker = c == "K" and -6 <= dx <= -1 and 3 <= dy <= 7
            if c != "S" and (eye or nose or whisker or c == "B"):
                self.put(x, y, c)
        if kind == "Shark":
            for x in (0, 7):
                self.stamp(ox + x, oy - 9, TEETH)
        if kind in ("Bunny", "Fox", "Shark", "Leopard"):
            self.stamp(ox + 3, oy - 12, ("KK", "KK"))
        if kind == "Raincoat":
            self.stamp(ox - 1, oy + 13, BOW)

    def done(self):
        """Adds the plush texture and the spots."""
        kind, px, b = self.kind, self.px, self.bob
        for n, (x, y) in enumerate(PLUSH):
            y += b
            around = [(x + i, y + j) for i in range(-1, 4) for j in range(-1, 3)]
            if all(px.get(p) == "a" and not spotted(kind, p[0], p[1] - b) for p in around):
                for i, j in ((0, 0), (1, 1), (2, 0)) if n % 3 else ((0, 0), (0, 1)):
                    px[(x + i, y + j)] = "b" if n % 2 else "l"
        teeth = {"sit": 18, "walk": 24, "sleep": 44}[self.pose]
        for (x, y), c in list(px.items()):
            if c in "ab" and spotted(kind, x, y - b):
                px[(x, y)] = c = "g" if c == "a" else "h"
            tip = {"sit": x > 54 and y < 48, "walk": x < 22 and y < 18, "sleep": x < 30 and y > 59}[self.pose]
            if kind == "Fox" and tip and c in "abgh":
                px[(x, y)] = "d" if c in "ag" else "e"
            if kind == "Shark" and c == "W" and (x, y) in self.face_hole and y - b < teeth:
                px[(x, y)] = "d"  # the white between its teeth
        return self


def draw(kind):
    out = Path(__file__).parent.parent / "desktop/src/assets/outfits" / f"{kind.lower().replace(' ', '-')}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet(Frame.key, rows(partial(Dressed, kind))).save(out)
    return out.name


if __name__ == "__main__":
    with Pool(4) as pool:
        print("wrote", ", ".join(pool.map(draw, OUTFITS)))
