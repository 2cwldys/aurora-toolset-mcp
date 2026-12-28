"""Several things of one area in one call, "Hall > CHAIR; TABLE at 3, 4; placeable/7", and how they can stand to each other: in one row, evenly apart, facing one way, as in a mirror, in a circle. The window of the
toolset asks here, too, so a hand and an agent get the same row. The last one that is named stays where it is, and the others go by it. Engine."""
import math
import re

CALLED = ("arrange", "arranged", "lineup")
WAYS = {"face": r"\bfac(?:e|ing)\b(?! the middle)|\b(?:look|looking) (?:one|the same) way", "line": r"\blined?\b|\brow\b|\balign", "even": r"\beven|\bspaced?\b|\bsame gaps?\b", "mirror": r"\bmirror|\bflip",
        "circle": r"\bcircle\b|\bring\b|\baround\b"}
SAID = '"in one row", "evenly apart", "facing one way", "mirrored" or "in a circle", also two of them with a comma'
MOST = 300
ROOM = 1.2  # meters from one to the next in a circle, at least


def several(what):
    """("Hall", ["CHAIR", "TABLE at 3, 4"]) for "Hall > CHAIR; TABLE at 3, 4", or None for one thing"""
    area, arrow, names = what.partition(">")
    names = [one.strip() for one in names.split(";") if one.strip()]
    return (area.strip(), names) if arrow and len(names) > 1 else None


def facing(kind, entry):
    """Where it looks in the saved file, in degrees counterclockwise from north"""
    at = math.degrees(float(entry["Bearing"])) if "Bearing" in entry else math.degrees(math.atan2(-float(entry.get("XOrientation", 0)), float(entry.get("YOrientation", 1))))
    return round((at - (180 if kind == "placeable" else 0)) % 360, 1) % 360


def meant(said):
    """The ways that the words ask for, in the order in which they are done"""
    ways = [way for way, words in WAYS.items() if re.search(words, str(said).lower())]
    if not ways:
        raise ValueError(f"{said!r} says no way to arrange things. There are {SAID}. Nothing was changed.")
    if "circle" in ways and len(ways) > 1:
        raise ValueError("In a circle they stand evenly apart and look at the middle already, so that stands alone. Nothing was changed.")
    return ways


def arranged(said, spots, facings):
    """spots: [(x, y)], facings: [degrees, counterclockwise from north, or None for what has no front], both in the order of the names -> [{"X": .., "Y": .., "Facing": ..}] with what changes for each"""
    ways = meant(said)
    if len(spots) < 2:
        raise ValueError("It takes two things or more to arrange them. Nothing was changed.")
    at, looks = [list(spot) for spot in spots], [*facings]
    low, high = ([side(spot[n] for spot in spots) for n in (0, 1)] for side in (min, max))
    along = 0 if high[0] - low[0] >= high[1] - low[1] else 1  # the longer side says which way the row runs
    for way in ways:
        if way == "face":
            wanted = next((one for one in reversed(looks) if one is not None), None)
            looks = [None if one is None else wanted for one in looks]
        elif way == "line":
            for one in at:
                one[1 - along] = at[-1][1 - along]
        elif way == "even":
            for n, one in enumerate(sorted(at, key=lambda one: one[along])):
                one[along] = low[along] + (high[along] - low[along]) * n / (len(at) - 1)
        elif way == "mirror":
            for one in at:
                one[along] = low[along] + high[along] - one[along]
            looks = [None if one is None else (0 if along == 0 else 180) - one for one in looks]
        else:
            middle = [(low[n] + high[n]) / 2 for n in (0, 1)]
            far = max(sum(math.dist(one, middle) for one in at) / len(at), ROOM * len(at) / math.tau)
            turns = [math.atan2(one[1] - middle[1], one[0] - middle[0]) for one in at]
            begins = turns[-1]
            for n, k in enumerate(sorted(range(len(at)), key=lambda k: (turns[k] - begins) % math.tau)):
                turn = begins + math.tau * n / len(at)
                at[k] = [middle[0] + far * math.cos(turn), middle[1] + far * math.sin(turn)]
                looks[k] = None if looks[k] is None else math.degrees(turn) + 90  # at the middle
    out = []
    for spot, facing, was, looked in zip(at, looks, spots, facings):
        own = {name: round(value, 2) for name, value, old in zip("XY", spot, was) if abs(value - old) > 0.004}
        if own:
            own = dict(zip("XY", (round(value, 2) for value in spot)))
        if facing is not None and abs((facing - looked + 180) % 360 - 180) > 0.05:
            own["Facing"] = round(facing % 360, 1) % 360
        out.append(own)
    return out
