"""Hands from Blender that are open, or have claws that reach far beyond the fist: they are closed around what a hand holds, for the game moves no finger. Each finger is laid on a bow around the grip, from the
outside of the hand below it to its inside, as a fist does it: around the shaft if the hand is open, around the fist if that is closed already and only its claws hang down"""
import functools
import math
import re

import modelbox
import modeltext

FAR = -0.085  # m: the lowest that a closed hand reaches below its grip. The fist of the game ends at -0.061
RINGS = 0.016  # a finger is cut so finely before it is bent: a claw of three rings would have corners
MOST = math.radians(235)  # so far around a finger goes: then it touches the palm
SUNK = 0.006  # so deep it lies in the fist, or one would see light between them
OPENED = "The hand was open and is closed around its grip now"  # so it is a whole hand of its own, and no glove over a fist
STRAIGHT = re.compile(r"blade|knife|spike|thorn|horn|chain|cuff|strap|tassel|ribbon", re.I)  # what is called so hangs or stands as it was modeled


@functools.cache
def grip(side="r", body="pmh0"):
    """Where a hand holds something, on the figure as Blender shows it"""
    spot = modeltext.read(modelbox.game()[f"{body}.mdl"]).node(f"{side}hand").place[0]
    return modelbox.FACING(tuple(a + b for a, b in zip(spot, modelbox.joints(body)[modelbox.BODY[f"hand{side}"][0]])))


def section(parts, y):
    """[((u, z), (u, z))]: the lines in which a hand is cut across its grip. parts: with the grip at 0, 0, 0"""
    out = []
    for part in parts:
        for face in part.faces:
            three = [part.spots[corner] for corner in face]
            ends = [tuple(p + (q - p) * (y - a[1]) / (b[1] - a[1]) for p, q in ((a[0], b[0]), (a[2], b[2]))) for a, b in zip(three, three[1:] + three[:1]) if (a[1] - y) * (b[1] - y) < 0]
            if len(ends) == 2:
                out.append(ends)
    return out


def reach(lines, turn):
    """How far a hand reaches from its grip in this direction: 0 is the outside, a quarter of a turn below it, half a turn the inside. 0.0 if there is nothing"""
    u, z, far = -math.cos(turn), -math.sin(turn), 0.0
    for (a, b), (c, d) in lines:
        across = u * (b - d) - z * (a - c)
        if abs(across) > 1e-12:
            t, along = (a * (b - d) - b * (a - c)) / across, (u * b - z * a) / across
            if 0 <= along <= 1 and t < 0.12:
                far = max(far, t)
    return far


def is_closed(parts):
    """Whether it goes around the grip, so that something can be in it: three quarters of the way, at most spots of its width. A palm through which the grip would go is no fist"""
    turns = [math.radians(10 * n) for n in range(36)]
    return sum(sum(reach(lines, turn) > 0.02 for turn in turns) >= 27 for y in (-0.025, -0.01, 0.005, 0.02) if (lines := section(parts, y))) >= 3


def finger(part, rest, cut, room):
    """One finger, or an open hand as a whole, laid on its bow. rest: the closed fist that it lies around, or nothing. The grip is at 0, 0, 0 and the inside of the hand at +x"""
    low = min(spot[2] for spot in part.spots)
    y = [spot[1] for spot in part.spots if spot[2] < -0.02]
    lines, turns = section(rest, (min(y) + max(y)) / 2) if rest else [], [math.radians(5 * n) for n in range(73)]
    way = [max(room / 2, reach(lines, turn) - SUNK) if lines else room / 2 for turn in turns]
    way = [max(way[max(0, n - 4):n + 5]) for n in range(len(way))]  # over a corner of the fist, and not through it
    way = [sum(near) / len(near) for n in range(len(way)) if (near := way[max(0, n - 3):n + 4])]
    slabs = [some for n in range(math.ceil(-low / RINGS)) if (some := cut(part, -(n + 1) * RINGS, -n * RINGS)).faces]
    inside = {}  # {ring: its side to the palm}, where the cuts are. A finger that was bent already is stretched by that
    for q in (q for some in slabs for q in some.spots):
        if abs(q[2] / RINGS - (n := round(q[2] / RINGS))) < 0.01:
            inside[-n] = max(inside.get(-n, -9.0), q[0])
    begins = inside.get(0, max(q[0] for q in slabs[0].spots))
    thick = max(0.004, (begins - min(q[0] for q in slabs[0].spots)) / 2)
    if lines:  # a claw begins in the fist, where it was
        way = [r + (min(r, max(0.0, -begins)) - r) * (1 - smooth(n / 9)) for n, r in enumerate(way)]
    thick = max(0.004, (begins - min(spot[0] for spot in part.spots if spot[2] > -2 * RINGS)) / 2)
    bow, at = [0.0], 0
    while at + 1 < len(turns) and turns[at + 1] <= MOST:
        bow.append(bow[-1] + (way[at] + thick) * (turns[at + 1] - turns[at]))
        at += 1
    short = min(1.0, bow[-1] / -low)  # one that is longer than its way gets shorter, for it would come out of the back of the hand

    def bent(far):
        """The angle at which a finger is so far from its beginning, and how far the bow is from the grip there"""
        n = next((n for n in range(1, len(bow)) if bow[n] >= far), len(bow) - 1)
        t = min(1.0, (far - bow[n - 1]) / (bow[n] - bow[n - 1]))
        return turns[n - 1] + t * (turns[n] - turns[n - 1]), way[n - 1] + t * (way[n] - way[n - 1])

    def spot(q):
        height = -q[2] / RINGS
        a, b = (inside.get(n, inside[max(inside)]) for n in (math.floor(height), math.floor(height) + 1))
        turn, r = bent(-q[2] * short)
        r += max(0.0, a + (b - a) * (height - math.floor(height)) - q[0])
        return -r * math.cos(turn), q[1], -r * math.sin(turn)
    out = []
    for some in slabs:
        spots = [spot(q) for q in some.spots]
        normals = []
        for q, (u, y_, z) in zip(some.spots, some.normals):
            turn = bent(-q[2] * short)[0]
            normals.append((u * math.cos(turn) - z * math.sin(turn), y_, u * math.sin(turn) + z * math.cos(turn)))
        out.append(some.like(spots, normals, some.laid, some.faces))
    aside, over = -way[0] - begins, 1.0 if rest else 0.08  # the palm goes to the outside of the grip, and at the wrist it is where it was
    above = cut(part, 0.0, 9.0)
    if above.faces:
        out.append(above.moved(lambda q: (q[0] + aside * smooth(1 - q[2] / over), q[1], q[2])))
    return out, aside


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def of_both(parts, groups, cut, stays):
    """closed() for all that belongs to hands, right and left, and what to say of it once"""
    out, said, some = [], [], {"r": [], "l": []}
    for one in (one for part in parts for one in groups(part)):
        across = [spot[0] for spot in one.spots]
        some["r" if min(across) + max(across) < 0 else "l"].append(one)
    for side, those in some.items():
        if those:
            made, told = closed(those, side, groups, cut, stays)
            out, said = out + made, said + [line for line in told if line not in said]
    return (out, said) if said else (parts, [])


def closed(parts, side, groups, cut, stays):
    """-> ([Part], [what to say]) for one hand on the figure. groups, cut: see forge.groups and forge.clipped, with a Part
    for each group. stays(part): it was so before somebody modeled at it"""
    (x, y, z), way, room = grip(side), 1 if side == "r" else -1, modelbox.fist() or 0.03
    here = lambda q: ((q[0] - x) * way, q[1] - y, q[2] - z)
    turn = lambda n: (n[0] * way, *n[1:])
    pieces = [one for part in parts for one in groups(part.moved(here, turn))]
    long = [one for one in pieces if min(spot[2] for spot in one.spots) < FAR and max(spot[2] for spot in one.spots) > -0.05 and not STRAIGHT.search(one.name) and not stays(one)]
    if not long:
        return parts, []
    rest = [one for one in pieces if not any(one is other for other in long)]
    fist = [one for one in rest if one.spots] if is_closed(rest) else []
    if not fist and is_closed(pieces) and len(long) == 1:  # one solid piece that is closed already, and longer than others: nobody knows what of it is a finger
        return parts, ["LOOK: the hand reaches far below its grip and is of one piece, so its claws stay beside what it holds. As objects of their own they are closed around it"]
    out, asides = [], []
    for one in long:
        some, aside = finger(one, fist, cut, room)
        out += some
        asides.append(aside)
    aside = 0.0 if fist else sorted(asides)[len(asides) // 2]
    out += [one.moved(lambda q: (q[0] + aside * smooth(1 - q[2] / 0.08), q[1], q[2])) for one in rest]
    back = lambda q: (q[0] * way + x, q[1] + y, q[2] + z)
    return [one.moved(back, turn) for one in out], [("The claws hung beside the fist and are bent around it now" if fist else OPENED) + ", so that it can hold something. The game moves no finger. An object called blade or spike stays as it is"]
