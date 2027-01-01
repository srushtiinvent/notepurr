"""Which parts of her take the second colour, for each fur pattern."""
import math

# The order matters: the app reads these as bits. Plain needs no marks.
PATTERNS = ("Socks", "Patches", "Tabby", "Points")


def blob(x, y, cx, cy, rx, ry):
    """An oval with a furry, uneven edge."""
    wobble = 0.13 * math.sin(x * 1.9 + y * 0.8) + 0.1 * math.sin(y * 2.2 - x * 0.5)
    return math.hypot((x - cx) / rx, (y - cy) / ry) <= 1 + wobble


def zigzag(x, size=1.6, width=4):
    return size * abs((x % width) / width - 0.5) * 2


def curve(a, b, c, d, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        out.append(tuple(sum(q * p[j] for q, p in zip(k, (a, b, c, d))) for j in (0, 1)))
    return out


def stripes(*strokes):
    """Tabby stripes. Each is a start, a bend, an end and a width, and fades to a point."""
    out = set()
    for (x0, y0), (x1, y1), (x2, y2), width in strokes:
        for i in range(41):
            t = i / 40
            x = (1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2
            y = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2
            r = max(0.55, width * (1 - t) ** 0.6)
            out |= {(a, b) for a in range(int(x) - 3, int(x) + 5) for b in range(int(y) - 3, int(y) + 5)
                    if math.hypot(a - x, b - y) <= r}
    return out


def both_sides(middle, *strokes):
    """The same stripes on her left and right, but not perfectly the same."""
    return [stroke for (x0, y0), (x1, y1), (x2, y2), width in strokes for stroke in (
        ((middle + x0, y0), (middle + x1, y1), (middle + x2, y2), width),
        ((middle - x0, y0 + 0.8), (middle - x1, y1 + 0.6), (middle - x2 + 0.8, y2 + 1), width))]


def rings(points, x, y, first, gap=6.5, tip=2):
    """Rings that bend around her tail, wider on one side, and a dark tip."""
    along, best = 0, (99, 0, 0)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        size = math.hypot(x1 - x0, y1 - y0) or 1
        t = max(0, min(1, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / size ** 2))
        away = math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0))
        side = ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / size
        if away < best[0]:
            best = (away, along + t * size, side)
        along += size
    _, place, side = best
    if place > along - tip:
        return True
    place += side * side * 0.07  # curves over the round tail
    return place > first and (place - first) % gap < 2.3 + side * 0.2


SIT_TAIL = curve((44, 64), (66, 67), (70, 54), (64, 42))
WALK_TAIL = curve((20, 38), (9, 42), (4, 34), (9, 26), 14) + curve((9, 26), (13, 19), (14, 11), (8, 11), 14)[1:]
SLEEP_TAIL = curve((70, 57), (72, 67), (56, 64), (22, 64.5))

FOREHEAD = [((32, 8), (32, 12), (32, 16), 1), *both_sides(32, ((4, 8), (5.5, 12), (3.5, 16), 1.1),
            ((18, 17), (15, 18.5), (12.5, 17.5), 0.9))]
SIT_TABBY = stripes(*FOREHEAD, *both_sides(
    33, ((20, 42), (14, 41), (10, 45), 1.6), ((22, 47.5), (16, 46.5), (11, 51), 1.7),
    ((22, 53.5), (17, 52), (13, 56), 1.6), ((21, 59.5), (17, 58), (14, 61.5), 1.4)))
WALK_TABBY = stripes(
    ((61, 17), (61, 20), (64, 22.5), 1), ((66, 17), (66, 20), (68, 22), 1),            # forehead
    ((62, 28.5), (58, 27.5), (54, 30), 0.9),                                            # behind her eye
    ((17, 32), (11, 39), (14, 46), 1.7), ((24, 29), (18, 38), (22, 48), 1.9),            # back
    ((31, 29), (26, 37), (29, 45), 1.7), ((38, 30), (33, 39), (36, 51), 1.9),
    ((45, 31), (41, 38), (43, 46), 1.7), ((28, 49), (26, 51), (28, 54), 0.9),
    ((11, 50), (15, 54), (21, 52.5), 1.4), ((13, 55.5), (17, 59), (23, 57), 1.3),        # back leg
    ((49, 44), (46.5, 49), (48.5, 54), 1.2))                                            # shoulder
SLEEP_TABBY = stripes(
    *(((x0 - 7, y0 + 26), (x1 - 7, y1 + 26), (x2 - 7, y2 + 26), w) for (x0, y0), (x1, y1), (x2, y2), w in FOREHEAD),
    ((47, 32), (51, 39), (48, 46), 1.8), ((55, 33), (59, 41), (54, 49), 1.9),
    ((63, 36), (65.5, 43), (60, 49), 1.8), ((70, 42), (70, 48), (64.5, 52), 1.7), ((73, 50), (72, 54), (67, 55), 1.3))


def sitting(pattern, x, y):
    tail = x > 54 or (x > 50 and y > 64)
    if pattern == "Socks":
        stripe = 8 <= y <= 30 and abs(x - 32) <= max(1, (y - 8) * 0.28)
        paws = y >= 61 + zigzag(x) and abs(x - 33) < 14
        return (stripe or paws or (tail and y < 47 + zigzag(x, 3, 5)) or blob(x, y, 32, 29, 8.5, 5.5)
                or blob(x, y, 32, 36, 11, 4) or blob(x, y, 33, 49, 9.5, 11))
    if pattern == "Patches":
        return (blob(x, y, 43, 13, 11, 12) or blob(x, y, 19, 50, 8, 9) or blob(x, y, 45, 59, 9, 7)
                or (tail and y < 52 + zigzag(x, 3, 5)))
    if pattern == "Tabby":
        return (not tail and (x, y) in SIT_TABBY) or (tail and rings(SIT_TAIL, x, y, 9))
    ears = y < 14 and abs(x - 32) > 7
    return ears or tail or blob(x, y, 32, 27, 11, 8.5) or (y >= 60 + zigzag(x) and abs(x - 33) < 14)


def walking(pattern, x, y):
    tail = x < 22 and y < 43 and math.hypot((x - 26) / 15, (y - 44) / 15) > 1.02
    if pattern == "Socks":
        belly = 54 + zigzag(x, 2) <= y < 60 and 30 < x < 62
        return (belly or y >= 61 + zigzag(x) or (tail and y < 18 + zigzag(x, 3, 5)) or blob(x, y, 72, 35, 8, 6.5)
                or blob(x, y, 65, 41, 7, 4) or blob(x, y, 61, 49, 9, 9))
    if pattern == "Patches":
        return (blob(x, y, 56, 20, 10, 11) or blob(x, y, 38, 36, 11, 9) or blob(x, y, 17, 51, 10, 9)
                or (tail and y < 24 + zigzag(x, 3, 5)))
    if pattern == "Tabby":
        legs = 61.5 <= y + math.sin(x * 1.1) * 0.8 <= 63.2
        return (not tail and (x, y) in WALK_TABBY) or legs or (tail and rings(WALK_TAIL, x, y, 9))
    return (y < 20 and x > 48) or tail or blob(x, y, 71, 34, 9, 8) or y >= 59 + zigzag(x)


def sleeping(pattern, x, y):
    tail = (y >= (60 if x > 44 else 63) and x < 74) or (x > 67 and y > 55)
    if pattern == "Socks":
        stripe = 34 <= y <= 56 and abs(x - 25) <= max(1, (y - 34) * 0.28)
        return (stripe or blob(x, y, 25, 55, 8.5, 5.5) or blob(x, y, 25, 62, 12, 3.5)
                or (tail and x < 34 + zigzag(y, 3, 5)))
    if pattern == "Patches":
        return blob(x, y, 36, 39, 11, 12) or blob(x, y, 59, 42, 11, 9) or (tail and x < 38 + zigzag(y, 3, 5))
    if pattern == "Tabby":
        return (not tail and (x, y) in SLEEP_TABBY) or (tail and x > 30 and rings(SLEEP_TAIL, x, y, 5, tip=10))
    return (y < 40 and abs(x - 25) > 7 and x < 44) or tail or blob(x, y, 25, 53, 11, 8)


def marks(pose, x, y):
    """One bit for each pattern that gives this pixel her second colour."""
    shape = {"sit": sitting, "walk": walking, "sleep": sleeping}[pose]
    return sum(1 << i for i, pattern in enumerate(PATTERNS) if shape(pattern, x, y))
