"""The Notepurr face, copied from the logo. Every pose uses these same pixels."""

COLOURS = {
    "K": "#0a0a0a",  # outline, eyes, whiskers
    "W": "#ffffff",  # fur
    "S": "#dadde7",  # soft shadow
    "T": "#b7bccd",  # deep shadow
    "P": "#fba4af",  # inner ear, nose
    "D": "#f27b8f",  # inner ear shadow
    "B": "#ffdfe5",  # blush
    "Y": "#b97f12",  # dark yellow eye
    "U": "#2f86cc",  # blue eye
    "Z": "#8ea2e0",  # sleepy letter
}

# Eye colours as you see them on screen: (left, right). "K" is black, like the logo.
# For odd eyes use ("U", "Y"): her own left eye is then yellow and her right eye blue.
EYES = ("K", "K")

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
    "....KWWWWWSKKWKKSWWWW",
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
    """eyes: "logo" (black), "open" (coloured) or "closed"."""
    rows = [list(half + half[-2::-1]) for half in HALF]
    if eyes != "closed":
        rows[17][27], rows[17][26] = "K", "W"  # both eyes catch light on the same side
    if eyes == "open":
        for x, y in ((12, 17), (12, 18), (15, 18), (13, 19), (14, 19), (15, 19)):
            rows[y][x], rows[y][40 - x] = EYES
    if eyes != "closed":
        return rows
    for side in (1, -1):
        for y in range(16, 21):
            for x in range(10, 17):
                rows[y][20 + side * (x - 20)] = "W"
        for x, y in ((11, 18), (12, 19), (13, 20), (14, 20), (15, 19), (16, 18)):
            rows[y][20 + side * (x - 20)] = "K"
    return rows
