"""What everybody would see is wrong with a movement: a joint that snaps out and back, one that trembles, one that turns the long way round, a knee that bends forward, a body that stands still in the
middle of a blow, and a loop that doesn't close. The measures and their first limits come from the motion judge of SMAK (check/motion.mjs, MIT, see LICENSE.md for its maker), and each limit was measured
again on the movements of this game, which repeat other things and take other steps. moves.judged() asks this for all that somebody brings along"""
import math
from typing import NamedTuple

from gamemodels import rotated
from moves import LOOPS, Bone, Move, at, back, between, line, places_at, product

RATE = 30  # pictures a second. The game shows as many as it can
POP, POP_LEAST = 10, 25.0  # a joint turns so many times its usual step and so many degrees, and the next picture turns it back
ONE_KEY = 0.12  # seconds from a key to the next: where they lie closer than that, one that is wrong is over at once, though it takes several pictures
TREMBLES, TREMBLE_LEAST = 7, 1.5  # so many steps in a row, each against the one before
FLIP = 150.0  # degrees from one picture to the next
WRONG_WAY = 12.0  # degrees past straight
STANDS, STILL_TURN, STILL_WAY = 0.2, 0.05, 0.0005  # seconds without anything; what is no movement: degrees and meters a picture
CLOSES_TURN, CLOSES_WAY = 4.0, 0.03  # how far the end of a loop may be from its beginning
HINGES = {"left knee": ("lthigh_g", "lshin_g", "lfoot_g"), "right knee": ("rthigh_g", "rshin_g", "rfoot_g"), "left elbow": ("lbicep_g", "lforearm_g", "lhand_g"), "right elbow": ("rbicep_g", "rforearm_g", "rhand_g")}


class Fault(NamedTuple):
    kind: str
    bone: str
    time: float
    much: float
    said: str


def turn(a, b):
    """(degrees, (x, y, z)) from one turn to the next, the short way"""
    x, y, z, w = product(back(a), b)
    if w < 0:
        x, y, z, w = -x, -y, -z, -w
    long = math.sqrt(x * x + y * y + z * z)
    return math.degrees(2 * math.atan2(long, w)), (x / long, y / long, z / long) if long > 1e-9 else (0.0, 0.0, 0.0)


def one_key(keys):
    """The number of the key that leaps out of its row and the degrees, or None: from the one before to the one behind it is hardly any way"""
    rows = [(*turn(a, b), then - now) for (now, a), (then, b) in zip(keys, keys[1:])]
    usual = sorted(v for v, *_ in rows if v >= STILL_TURN)
    least = max(POP_LEAST, POP * usual[len(usual) // 2]) if usual else POP_LEAST
    return next(((n + 1, v) for n, ((v, way, long), (after, other, longer)) in enumerate(zip(rows, rows[1:]))
                 if v >= least and after >= v / 2 and max(long, longer) <= ONE_KEY and against(way, other) and turn(keys[n][1], keys[n + 2][1])[0] <= v / 2), None)


def against(a, b):
    return sum(x * y for x, y in zip(a, b)) < -0.5


def straight(bones, move, times, hinge):
    """How far a knee or an elbow is bent at each of these times, in degrees: less than 0 is the wrong way. The way it bends at rest is the right one, or else the way it bends most"""
    names, rows = {bone.name for bone in bones}, []
    if not names.issuperset(hinge):
        return []
    by_name = {bone.name: bone for bone in bones}
    for now in ({hinge_: (bone.place((0.0, 0.0, 0.0)), rest(bone)) for hinge_ in hinge for bone in [by_name[hinge_]]}, *(places_at(bones, move, time) for time in times)):
        (a, q), (b, _), (c, _) = (now[name] for name in hinge)
        inside = [rotated(tuple(y - x for x, y in zip(*pair)), back(q)) for pair in ((a, b), (b, c))]
        rows.append([tuple(v / (math.hypot(*way) or 1) for v in way) for way in inside])
    cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    dot = lambda a, b: sum(x * y for x, y in zip(a, b))
    bent = [math.degrees(math.acos(max(-1.0, min(1.0, dot(*row))))) for row in rows]
    right = 0 if bent[0] > 10 else bent.index(max(bent))
    axis = cross(*rows[right])
    long = math.hypot(*axis)
    if long < 0.17:  # never bent more than ten degrees: nobody can say which way
        return []
    return [math.degrees(math.atan2(dot(cross(*row), axis) / long, dot(*row))) for row in rows[1:]]


def of_model(model, some):
    """{name of a movement: [[time, what is wrong with it]]} for those that this model brings itself. some: as stage.moves_of gives them"""
    own, bones, by_name = {move.name.lower() for move in model.moves}, [], {}
    for node in model.nodes:
        spot, way = node.place
        by_name[node.name.lower()] = bone = Bone(node.name.lower(), by_name.get((node.parent or "").lower()), tuple(spot), tuple(way))
        bones.append(bone)
    out = {}
    for name, long, _, changes in some:
        if name in own and long < 60:
            keys = lambda kind: {node: [(row[0], tuple(row[1:])) for row in rows[kind]] for node, rows in changes.items() if rows.get(kind) and node in by_name}
            if found := faults(bones, Move(name, long, turns=keys("turn"), places=keys("place"))):
                out[name] = [[round(one.time, 2), one.said] for one in found]
    return out


def rest(bone):
    return product(rest(bone.above), bone.turn) if bone.above else bone.turn


def faults(bones, move, loops=None):
    """-> [Fault] of a movement, each kind once for each bone"""
    loops, out = move.name in LOOPS if loops is None else loops, []
    if move.long < 0.1:
        return out
    many = max(2, math.ceil(move.long * RATE))
    times = [move.long * n / many for n in range(many + 1)]
    turns = {bone: [at(keys, time, between) for time in times] for bone, keys in move.turns.items() if len(keys) > 1}
    steps = {bone: [turn(a, b) for a, b in zip(rows, rows[1:])] for bone, rows in turns.items()}
    for bone, rows in steps.items():
        usual = sorted(v for v, _ in rows if v >= STILL_TURN)
        usual, row, trembles = usual[len(usual) // 2] if usual else 0.0, 0, 0
        flip = next((n for n, (v, _) in enumerate(rows) if v > FLIP), None)
        pop = next((n for n, ((v, way), (after, other)) in enumerate(zip(rows, rows[1:])) if v >= max(POP_LEAST, POP * usual) and after >= v / 2 and against(way, other)), None)
        for n, ((v, way), (after, other)) in enumerate(zip(rows, rows[1:])):
            row = row + 1 if min(v, after) >= TREMBLE_LEAST and against(way, other) else 0
            if row == TREMBLES - 1 and not trembles:
                trembles = n - TREMBLES + 3
        if flip is not None:
            out.append(Fault("flips", bone, times[flip], rows[flip][0], f"{bone} turns {rows[flip][0]:.0f} degrees from one picture to the next at {times[flip]:.2f} s. It goes the long way round: put a key in between, or let its angles run on past 180"))
        elif pop is not None:
            out.append(Fault("snaps", bone, times[pop], rows[pop][0], f"{bone} snaps {rows[pop][0]:.0f} degrees and back at {times[pop]:.2f} s. One key there is wrong: take it out"))
        elif wrong := one_key(move.turns[bone]):
            time = move.turns[bone][wrong[0]][0]
            out.append(Fault("snaps", bone, time, wrong[1], f"{bone} snaps {wrong[1]:.0f} degrees and back at {time:.2f} s. One key there is wrong: take it out"))
        elif trembles:
            out.append(Fault("trembles", bone, times[trembles], rows[trembles][0], f"{bone} trembles from {times[trembles]:.2f} s on, one way and back in each picture. Take away the keys in between"))
    for name, hinge in HINGES.items():
        bent = straight(bones, move, times, hinge)
        if bent and min(bent) < -WRONG_WAY:
            out.append(Fault("wrong way", hinge[1], times[bent.index(min(bent))], -min(bent), f"the {name} bends {-min(bent):.0f} degrees the wrong way at {times[bent.index(min(bent))]:.2f} s"))
    places = {bone: [at(keys, time, line) for time in times] for bone, keys in move.places.items() if len(keys) > 1}
    if loops:
        ends = [(turn(rows[0], rows[-1])[0], bone) for bone, rows in turns.items()] or [(0.0, "")]
        ways = [(math.dist(rows[0], rows[-1]), bone) for bone, rows in places.items()] or [(0.0, "")]
        if max(ends)[0] > CLOSES_TURN or max(ways)[0] > CLOSES_WAY:
            bone = max(ends)[1] if max(ends)[0] > CLOSES_TURN else max(ways)[1]
            out.append(Fault("doesn't close", bone, move.long, max(ends)[0], f"it jumps where it begins again: at the end {bone} is {max(ends)[0]:.0f} degrees and {max(ways)[0] * 100:.0f} cm from where it began. Let the last key be the first one again"))
    else:
        still = [all(rows[n][0] < STILL_TURN for rows in steps.values()) and all(math.dist(rows[n], rows[n + 1]) < STILL_WAY for rows in places.values()) for n in range(many)]
        first, last = (still.index(False), many - still[::-1].index(False)) if False in still else (0, 0)
        row = 0
        for n in range(first, last):
            row = row + 1 if still[n] else 0
            if row * move.long / many >= STANDS:
                out.append(Fault("stands still", "", times[n + 1 - row], row * move.long / many, f"nothing moves from {times[n + 1 - row]:.2f} s on, and then it goes on. Let something keep moving: the hips, the head, a hand"))
                break
    return out
