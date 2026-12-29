"""What lies between the moments of a movement. Each value goes its own way from one moment to the next, slows down where it turns around, and hits hard where something is hit"""
import math

from puppet import Body, Pose
from moves import Move

PICTURES = 15  # a second: so many moments are worked out. What lies straight between two others is left out again
FINE = math.cos(math.radians(0.25) / 2)  # a turn that is off by less than this isn't kept
BREATH = 3.2  # seconds, about


def numbers(pose):
    """All values of a pose in a row, so that each can go its own way"""
    out = {}
    for name in Pose._fields:
        value = getattr(pose, name)
        if name == "feet":
            out |= {(name, foot, n): v for foot, one in enumerate(value) for n, v in enumerate(one)}
        elif isinstance(value, tuple):
            out |= {(name, n): v for n, v in enumerate(value)}
        else:
            out[(name,)] = value
    return out


def pose_of(values):
    kept = {name: {} for name in Pose._fields}
    for (name, *rest), value in values.items():
        kept[name][tuple(rest)] = value
    build = lambda name, some: (some[()] if () in some else tuple(tuple(some[foot, n] for n in range(4)) for foot in (0, 1)) if name == "feet" else tuple(some[n,] for n in range(len(some))))
    return Pose(**{name: build(name, some) for name, some in kept.items() if some})


class Track:
    """One value along the time: through each of its moments, never beyond them, and round where it can be. hits: the moments at which it stops all at once"""
    def __init__(self, keys, long, loops, hits=()):
        self.keys, self.long = keys, long
        many = len(keys)
        steps = [(keys[n + 1][1] - keys[n][1]) / max(1e-6, keys[n + 1][0] - keys[n][0]) for n in range(many - 1)]
        self.comes, self.goes = [0.0] * many, [0.0] * many
        for n in range(many):
            before = steps[n - 1] if n else steps[-1] if loops and steps else 0.0
            after = steps[n] if n < many - 1 else steps[0] if loops and steps else 0.0
            if before * after > 0:
                self.comes[n] = self.goes[n] = 2 * before * after / (before + after)
            if keys[n][0] in hits and n:
                self.comes[n], self.goes[n] = 2.2 * before, 0.0

    def __call__(self, time):
        keys = self.keys
        n = next((n for n in range(len(keys) - 1) if time <= keys[n + 1][0]), None)
        if n is None:
            return keys[-1][1]
        (t0, a), (t1, b) = keys[n], keys[n + 1]
        wide = t1 - t0
        s = max(0.0, (time - t0) / wide) if wide > 1e-6 else 1.0
        return (1 + 2 * s) * (1 - s) ** 2 * a + s * (1 - s) ** 2 * wide * self.goes[n] + s * s * (3 - 2 * s) * b + s * s * (s - 1) * wide * self.comes[n + 1]


def poses(moments, long, loops=True, hits=()):
    """moments: [(time, Pose)] -> what gives the pose at any time"""
    rows = [(time, numbers(pose)) for time, pose in moments]
    if loops and rows[-1][0] < long - 1e-6:
        rows.append((long, rows[0][1]))
    names = [*dict.fromkeys(name for _, row in rows for name in row)]
    whole = {name: Track([(time, row[name]) for time, row in rows if name in row], long, loops, hits) for name in names}
    beats = max(1, round(long / BREATH)) if long > 1.5 else 0

    def at(time):
        pose = pose_of({name: track(time) for name, track in whole.items()})
        if not beats:
            return pose
        breath = math.sin(2 * math.pi * beats * time / long)  # nobody alive stands quite still
        return pose._replace(hips=(pose.hips[0], pose.hips[1], pose.hips[2] + 0.004 * breath), bend=pose.bend - 0.7 * breath, look=(pose.look[0], pose.look[1] + 0.5 * breath))
    return at


def movement(name, bones, moments, long, loops=True, hits=(), blend=0.4, events=()):
    """-> (the Move, {limb: how many meters its goal is out of reach at the worst moment}). bones: those of somebody, or a Body that knows more than its bones"""
    body, at, many = bones if isinstance(bones, Body) else Body(bones), poses(moments, long, loops, hits), max(2, math.ceil(long * PICTURES))
    turns, places, short = {}, [], {}
    even = [long * n / many for n in range(many + 1)]
    told = [time for time, _ in moments if min(abs(time - one) for one in even) > 0.004]  # a blow between two pictures would never arrive
    for time in sorted([*even, *told]):
        now, place = body.posed(at(time))
        for bone, turn in now.items():
            row = turns.setdefault(bone, [])
            if row and sum(a * b for a, b in zip(row[-1][1], turn)) < 0:
                turn = tuple(-v for v in turn)
            row.append((time, turn))
        places.append((time, place))
        for limb, far in body.short:
            short[limb] = max(short.get(limb, 0.0), far)
    return Move(name, long, blend, {bone: thinned(row, near) for bone, row in turns.items()}, {"rootdummy": thinned(places, close)}, list(events)), short


def near(a, b, c, part):
    """Whether a turn lies so straight between two others that nobody misses it"""
    mixed = tuple(x + (y - x) * part for x, y in zip(a, c))
    long = math.sqrt(sum(v * v for v in mixed)) or 1.0
    return abs(sum(x * y / long for x, y in zip(mixed, b))) >= FINE


def close(a, b, c, part):
    return all(abs(x + (y - x) * part - z) < 0.0015 for x, y, z in zip(a, c, b))


def thinned(rows, same):
    out = [rows[0]]
    first = 0
    for n in range(1, len(rows) - 1):
        (t0, a), (t1, c) = rows[first], rows[n + 1]
        if not all(same(a, rows[k][1], c, (rows[k][0] - t0) / (t1 - t0)) for k in range(first + 1, n + 1)):
            out.append(rows[n])
            first = n
    return [*out, rows[-1]]
