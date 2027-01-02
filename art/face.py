"""The Notepurr face, copied from the logo. Every pose uses these same pixels."""

COLOURS = {
    "K": "#0a0a0a",  # outline, eyes, whiskers
    "W": "#ffffff",  # fur
    "S": "#dadde7",  # soft shadow
    "T": "#b7bccd",  # deep shadow
    "P": "#fba4af",  # inner ear, nose
    "D": "#f27b8f",  # inner ear shadow
    "B": "#ffdfe5",  # blush
    "L": "#0a0a0a",  # the coloured part of her left eye, as you see it on the screen
    "R": "#0a0a0a",  # the same for her right eye
    "H": "#ffffff",  # light in her eyes
    "Z": "#8ea2e0",  # sleepy letter
}

# Left half plus the middle column. The right half mirrors it.
HALF = [
    ".....KKK.............",
    "....KWWWKK...........",
    "....KSSWWWK..........",
    "....KSDKWWWK.........",
    "...KWPPDKWWWK........",
    "...KWPPPDKWWWK.......",
    "...KWPPPDDKWWWK..KKKK",
    "...KWPPPPDDKWWWKKWWWW",
    "...KWPPPPDDKWWWWWWWWW",
    "...KWPPPDDKSWWWWWWWWW",
    "...KWWPPDKWWWWWWWWWWW",
    "....KWPDKWWWWWWWWWWWW",
    "....KSPKWWWWWWWWWWWWW",
    "....KSSWWWWWWWWWWWWWW",
    "....KSSWWWWWWWWWWWWWW",
    ".....KWWWWWWWWWWWWWWW",
    "....KSWWWWWSKKKSWWWWW",
    "....KWWWWWSKKHKKSWWWW",
    "...KSWWWWWSKKKKKKWWWW",
    "...KWWWWWWWSKKKKKWWWW",
    "...KWWWWWWWWSKKSSWWWW",
    ".KKKSWWWWBBBWWWWWWWWW",
    "...KKKKKWBBBBWWWWWWKK",
    "...KSWWWKKKKWWWWWWKPP",
    "...KSSWWWWWWWWWWWWWKP",
    "..KKKKKKKKKKWWWWWWWWK",
    ".K..KSSWWWWWWWWWKWWSK",
    ".....KSSWKKKWWWWWKKKW",
    ".....KSKKWWWWWWWWSSWW",
    "....K.KSSSWWWWWWWWWWW",
    "...K...KSSSWWWWWWWWWW",
    "........KSSSSSWWWWWWW",
    ".........KKSSSSSSWWWW",
    "...........KKSSSSSSSS",
    ".............KKKSSSSS",
    "................KKKKK",
]

WIDTH, HEIGHT = 41, len(HALF)


def face(eyes="open"):
    """eyes: "logo" (black), "open" (the app colours them), "closed" or "happy"."""
    rows = [list(half + half[-2::-1]) for half in HALF]
    shut = eyes in ("closed", "happy")
    if not shut:
        rows[17][27], rows[17][26] = "K", "H"  # both eyes catch light on the same side
    if eyes == "open":
        for x, y in ((12, 17), (12, 18), (15, 18), (13, 19), (14, 19), (15, 19)):
            rows[y][x], rows[y][40 - x] = "L", "R"
    if not shut:
        return rows
    curve = (18, 19, 20, 20, 19, 18) if eyes == "closed" else (20, 19, 18, 18, 19, 20)
    for side in (1, -1):
        for y in range(16, 21):
            for x in range(10, 17):
                rows[y][20 + side * (x - 20)] = "W"
        for x, y in enumerate(curve, 11):
            rows[y][20 + side * (x - 20)] = "K"
    return rows
