"""A frog and an octopus of our own, for farmyard.py. The frog sits on folded legs and hops, in a walk as well as in a run. The octopus has eight arms of six joints each, whose skin bends with them, so none of
their joints is seen; it stands on the ground of a pond or of the sea and looks out of the water"""
import math

import moves
from crawlers import SIDES, STRAIGHT, arc, less, plus, times, unit
from gamemodels import rotated
from moves import Bone

ARMS, JOINTS = 8, 6
ARM = (0.17, 0.26, 0.25, 0.23, 0.21, 0.19, 0.17)  # how far its first joint is from the middle, and then how long each part is
RISES = (0.3, 0.15, 0.085, 0.066, 0.052, 0.042, 0.036)  # how high each joint is while it lies there
THICK = (0.13, 0.108, 0.079, 0.062, 0.046, 0.03, 0.012)
FRONT = {"arm": ((0.05, 0.03, 0.074), (0.08, 0.012, 0.043), (0.068, 0.044, 0.01)), "hind": ((0.036, -0.082, 0.048), (0.098, -0.004, 0.066), (0.07, -0.098, 0.02), (0.106, -0.004, 0.006))}  # the joints of its right legs while it sits
STRETCHED = {"arm": ((0.4, -0.6, -0.5), (0.1, -0.8, -0.5)), "hind": ((0.45, -1.0, -0.25), (-0.1, -1.0, -0.3), (0.15, -1.0, -0.35))}  # where the same parts point to in the middle of a leap
LIMP = {"arm": ((1.0, 0.2, 0.25), (0.8, 0.5, 0.2)), "hind": ((1.0, -0.5, -0.12), (0.7, -0.8, -0.3), (0.8, -0.3, -0.05))}  # and while it lies on its back


def way_of(n):
    """The direction of an arm: the first two on either side of what is in front"""
    a = math.radians(90 - 22.5 - 45 * n)
    return math.cos(a), math.sin(a)


def joints_of(n):
    (x, y), far, out = way_of(n), 0.0, []
    for long, z in zip(ARM, RISES):
        far += long
        out.append((x * far, y * far, z))
    return out


def skeleton(kind):
    out, where = [Bone("root", None, (0.0, 0.0, 0.0), STRAIGHT)], {"root": (0.0, 0.0, 0.0)}

    def bone(name, above, at):
        above = next(one for one in out if one.name == above)
        out.append(Bone(name, above, less(at, where[above.name]), STRAIGHT))
        where[name] = at
    bone("rootdummy", "root", kind.body)
    bone("body", "rootdummy", kind.body)
    bone("head", "body", kind.head)
    bone("jaw", "head", plus(kind.head, (0, 0.01, -0.02)))
    if kind.name == "Frog":
        for side, s in SIDES:
            for limb, spots in FRONT.items():
                for n, (x, y, z) in enumerate(spots[:-1]):
                    bone(f"{limb}{n + 1}_{side}", f"{limb}{n}_{side}" if n else "body", (s * x, y, z))
    else:
        for n in range(ARMS):
            for k, at in enumerate(joints_of(n)[:-1]):
                bone(f"a{n + 1}_{k + 1}", f"a{n + 1}_{k}" if k else "body", at)
    bone("impact", "body", kind.body)  # where the game lets arrows and spells hit
    bone("handconjure", "body", plus(kind.body, (0, 0.5 * kind.wide + 0.05, 0.0)))
    bone("headconjure", "head", kind.head)
    return out


def tied(part):
    """The bones that each corner of an arm follows, by how far out it is. None for a part that has one bone"""
    if not (part.name[0] == "a" and part.name.endswith("_1")):
        return None
    begins, far = [], 0.0
    for long in ARM[:-1]:
        far += long
        begins.append(far)
    name = part.name[:-1]
    out = []
    for x, y, _ in part.spots:
        r, links = math.hypot(x, y), {}
        k = max((n for n, at in enumerate(begins) if r >= at), default=0)
        near = min(range(1, len(begins)), key=lambda n: abs(begins[n] - r))
        t = (r - begins[near]) / 0.16 + 0.5  # so far around a joint both have a part in it
        links = {f"{name}{near + 1}": t, f"{name}{near}": 1 - t} if 0.03 < t < 0.97 else {f"{name}{k + 1}": 1.0}
        out.append(links)
    return out


# ---- their bodies -------------------------------------------------------------------------------------------------
def frog(b, kind, skin, pale, warts, chance):
    """skin: its back; pale: its belly and throat; warts: it is a toad"""
    from farmyard import along, tube
    jet, gold = b.look("jet"), b.look("dark yellow wax")
    _, y, z = kind.body
    with b.put(name="body"):
        along(b, (0, y, z), [(0.0, -0.085), (0.026, -0.08), (0.046, -0.06), (0.058, -0.03), (0.062, 0.005), (0.058, 0.04), (0.05, 0.068), (0.0, 0.085)], skin, 0.78, 18, 24)
        along(b, (0, y + 0.004, z - 0.011), [(0.0, -0.074), (0.03, -0.066), (0.05, -0.03), (0.056, 0.005), (0.052, 0.04), (0.04, 0.066), (0.0, 0.08)], pale, 0.74, 16, 24)
        for _ in range(16 if warts else 7):
            u, v = chance.uniform(-0.8, 0.8), chance.uniform(-0.055, 0.045)
            lift = 0.045 * math.sqrt(max(0.0, 1 - u * u)) * (1 - (v / 0.095) ** 2)
            b.ball(chance.uniform(0.004, 0.0065) * (1.25 if warts else 1), b.look("dark olive wax") if not warts else skin, (0.056 * u, y + v, z + lift + 0.43 * v), tall=0.6, sides=6)
    x, y, z = kind.head
    with b.put(name="head"):
        along(b, (0, y, z), [(0.0, -0.04), (0.04, -0.032), (0.056, -0.008), (0.055, 0.018), (0.045, 0.042), (0.028, 0.06), (0.0, 0.069)], skin, 0.56, 18, 4)
        for s in (-1, 1):
            b.ball(0.0175, skin, (s * 0.034, y + 0.012, z + 0.024), sides=12)
            b.ball(0.0145, gold, (s * 0.0395, y + 0.017, z + 0.0275), sides=12)
            b.ball(0.0085, jet, (s * 0.0475, y + 0.0215, z + 0.0295), tall=0.62, sides=8)
            b.ball(0.0024, jet, (s * 0.01, y + 0.0625, z + 0.011), sides=5)
            b.ball(0.0105, b.look("dark brown wax"), (s * 0.049, y - 0.012, z + 0.004), tall=1.0, sides=8)  # its ear
        b.rod([(-0.0525, y + 0.006, z - 0.006), (-0.043, y + 0.043, z - 0.0055), (-0.022, y + 0.0635, z - 0.004), (0.0, y + 0.069, z - 0.004), (0.022, y + 0.0635, z - 0.004), (0.043, y + 0.043, z - 0.0055), (0.0525, y + 0.006, z - 0.006)], 0.0035, jet, sides=5)  # its mouth
    with b.put(name="jaw"):
        along(b, (0, y, z - 0.012), [(0.0, -0.036), (0.038, -0.028), (0.052, -0.004), (0.051, 0.02), (0.042, 0.041), (0.024, 0.057), (0.0, 0.064)], pale, 0.56, 16, 3)
    for side, s in SIDES:
        at = {limb: [(s * x, y, z) for x, y, z in spots] for limb, spots in FRONT.items()}
        shoulder, elbow, wrist = at["arm"]
        with b.put(name=f"arm1_{side}"):
            tube(b, [(plus(shoulder, (-s * 0.008, 0, 0)), 0.017), (elbow, 0.0125)], skin, 9, fine=2)
        with b.put(name=f"arm2_{side}"):
            b.ball(0.0125, skin, elbow, sides=8)
            tube(b, [(elbow, 0.0122), (plus(elbow, times(less(wrist, elbow), 0.5)), 0.0128), (wrist, 0.008)], skin, 9, fine=2)
            for turn in (-50, -14, 22, 58):
                a = math.radians(turn)
                tip = plus(wrist, (s * 0.024 * math.sin(a), 0.025 * math.cos(a), -0.0065))
                b.rod([plus(wrist, (0, 0, -0.002)), tip], 0.0052, skin, sides=5)
                b.ball(0.0042, skin, tip, tall=0.6, sides=6)
        hip, knee, ankle, toes = at["hind"]
        with b.put(name=f"hind1_{side}"):
            tube(b, [(plus(hip, (-s * 0.008, -0.004, 0)), 0.022), (plus(hip, times(less(knee, hip), 0.5)), 0.0255), (knee, 0.0145)], skin, 10, fine=2)
        with b.put(name=f"hind2_{side}"):
            b.ball(0.0145, skin, knee, sides=9)
            tube(b, [(knee, 0.0142), (plus(knee, times(less(ankle, knee), 0.42)), 0.0172), (ankle, 0.0082)], skin, 9, fine=2)
        with b.put(name=f"hind3_{side}"):
            b.ball(0.0088, skin, ankle, sides=8)
            middle = plus(ankle, times(less(toes, ankle), 0.5))
            tube(b, [(ankle, 0.0082), (middle, 0.0086)], skin, 8, 1.2, 1)
            tips = []
            for turn, long in ((-34, 0.034), (-16, 0.046), (2, 0.056), (20, 0.047), (38, 0.034)):
                fx, fy, _ = unit(less(toes, ankle))
                a = math.radians(turn)
                tip = (middle[0] + long * (fx * math.cos(a) - fy * math.sin(a)), middle[1] + long * (fx * math.sin(a) + fy * math.cos(a)), 0.004)
                b.rod([middle, tip], 0.0054, skin, sides=5)
                b.ball(0.0043, skin, tip, tall=0.6, sides=6)
                tips.append(tip)
            for one, two in zip(tips, tips[1:]):  # the skin between them, from above and from below
                corners = [middle, one, plus(times(plus(one, two), 0.46), times(middle, 0.08)), two]
                web = b.field(0.06, 0.06, skin)
                for up in (1.0, -1.0):
                    b.quad(web, [(spot, (0.0, 0.0, up), laid) for spot, laid in zip(corners, ((0, 0), (0.06, 0), (0.06, 0.06), (0, 0.06)))])


def octopus(b, kind, skin, pale, _, chance):
    """skin: all that one sees from above; pale: the lower side of its arms, with the suckers"""
    from farmyard import tube
    jet, gold = b.look("jet"), b.look("dark yellow wax")
    _, y, z = kind.body
    with b.put(name="body"):
        b.turned([(0.0, -0.17), (0.12, -0.15), (0.225, -0.075), (0.245, 0.0), (0.215, 0.08), (0.17, 0.15), (0.12, 0.2), (0.0, 0.23)], skin, (0, y, z), sides=20)
        b.turned([(0.0, -0.182), (0.1, -0.17), (0.17, -0.12)], pale, (0, y, z), sides=16)
    x, y, z = kind.head
    with b.put(name="head"):
        with b.rough(0.012, 0.16, 4):  # its body is a sack that hangs behind its eyes
            tube(b, [((0, y + 0.07, z - 0.02), 0.13), ((0, y + 0.03, z + 0.09), 0.16), ((0, y - 0.1, z + 0.2), 0.2), ((0, y - 0.29, z + 0.265), 0.235), ((0, y - 0.48, z + 0.235), 0.205), ((0, y - 0.63, z + 0.16), 0.12), ((0, y - 0.71, z + 0.11), 0.045)], skin, 18, 1.2, 2)
        for s in (-1, 1):
            b.ball(0.066, skin, (s * 0.115, y + 0.088, z + 0.09), sides=10)
            b.ball(0.05, gold, (s * 0.137, y + 0.112, z + 0.098), sides=10)
            b.rod([(s * 0.146, y + 0.158, z + 0.1), (s * 0.172, y + 0.14, z + 0.1), (s * 0.186, y + 0.108, z + 0.1)], 0.019, jet, sides=6)  # it looks through a slit
            b.rod([(s * 0.075, y + 0.142, z + 0.128), (s * 0.13, y + 0.146, z + 0.153), (s * 0.182, y + 0.09, z + 0.148)], 0.036, skin, sides=8)  # a heavy brow
            tube(b, [((s * 0.14, y - 0.03, z + 0.05), 0.045), ((s * 0.2, y - 0.02, z + 0.02), 0.034), ((s * 0.235, y + 0.02, z + 0.015), 0.026)], skin, 10, fine=2)  # it breathes out here
            b.ball(0.02, jet, (s * 0.238, y + 0.034, z + 0.0155), sides=8)
        for n in range(16):  # warts on its back
            t, a = chance.uniform(0.0, 1.0), chance.uniform(-1.2, 1.2)
            r = 0.2 + 0.035 * math.sin(math.pi * t)
            b.ball(chance.uniform(0.014, 0.026), skin, (1.2 * r * math.sin(a), y - 0.1 - 0.4 * t, z + 0.2 + 0.06 * math.sin(math.pi * 0.7 * t) + 0.97 * r * math.cos(a)), tall=0.6, sides=6)
    with b.put(name="jaw"):
        b.cone((0, y + 0.1, z - 0.07), (0, y + 0.19, z - 0.12), 0.045, jet, sides=8)
    for n in range(ARMS):
        spots = joints_of(n)
        (x, y), first = way_of(n), spots[0]
        spots = [(0.55 * first[0], 0.55 * first[1], first[2] + 0.015), *spots]
        with b.put(name=f"a{n + 1}_1"):
            tube(b, [*zip(spots, (0.135, *THICK))], skin, 9, 1.05, 2)
            tube(b, [(plus(spot, (0, 0, -0.32 * thick)), 0.74 * thick) for spot, thick in zip(spots[1:], THICK)], pale, 6, 1.1, 1)
            for k in range(8):  # two rows of suckers, seen when it lifts an arm
                t = 0.16 + 0.74 * k / 8
                far = t * (len(ARM) - 1)
                m = min(int(far), len(ARM) - 2)
                u = far - m
                p, r = plus(times(spots[m + 1], 1 - u), times(spots[m + 2], u)), THICK[m] * (1 - u) + THICK[m + 1] * u
                for s in (-1, 1):
                    b.ball(0.36 * r, pale, (p[0] - s * y * 0.42 * r, p[1] + s * x * 0.42 * r, p[2] - 0.92 * r), tall=0.6, sides=4)


# ---- how they move ------------------------------------------------------------------------------------------------
class Pose:
    """at, body, head, jaw: as in farmyard. limbs: for a frog, how far (stretched, limp) its legs are, for (arms, hind legs). arms: for an octopus, {arm: (up for each joint, aside for each joint)} in degrees"""
    def __init__(self, **more):
        self.at, self.body, self.head, self.jaw, self.limbs, self.arms, self.over = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0, ((0.0, 0.0), (0.0, 0.0)), {}, 0.0
        for name, value in more.items():
            setattr(self, name, value)


def around(axis, degrees):
    half = math.radians(degrees) / 2
    return (*times(axis, math.sin(half)), math.cos(half))


def turns_of(kind, pose):
    from farmyard import turned
    whole = turned(pose.body[0], pose.body[1] + 180 * pose.over, pose.body[2])
    out = {"rootdummy": whole, "head": turned(*pose.head), "jaw": turned(-pose.jaw)}
    if kind.name == "Frog":
        for side, s in SIDES:
            for (limb, spots), (far, limp) in zip(FRONT.items(), pose.limbs):
                above = STRAIGHT
                for n, (a, c) in enumerate(zip(spots, spots[1:])):
                    rest, leap, lies = unit(less(c, a)), unit(STRETCHED[limb][n]), unit(LIMP[limb][n])
                    goal = unit(plus(plus(times(rest, max(0.0, 1 - far - limp)), times(leap, far)), times(lies, limp)))
                    mirrored = lambda v: (s * v[0], v[1], v[2])
                    now = arc(mirrored(rest), mirrored(goal))
                    out[f"{limb}{n + 1}_{side}"] = moves.product(moves.back(above), now)
                    above = now
    else:
        for n in range(ARMS):
            x, y = way_of(n)
            up, aside = pose.arms.get(n, ((0,) * JOINTS, (0,) * JOINTS))
            for k in range(JOINTS):
                out[f"a{n + 1}_{k + 1}"] = moves.product(around((0.0, 0.0, 1.0), aside[k]), around((y, -x, 0.0), up[k]))
    where = plus(kind.body, pose.at)
    return out, plus(where, (0.0, 0.0, max(0.0, -lowest(kind, out, where))))  # what would go into the ground lifts it: so a frog pushes itself off


BULK = {"Frog": (("body", (0, 0.0, 0.0), 0.046), ("body", (0, -0.05, -0.012), 0.03), ("head", (0, 0.03, 0.0), 0.03), ("head", (0.034, 0.014, 0.024), 0.018), ("head", (-0.034, 0.014, 0.024), 0.018)),
        "Octopus": (("body", (0, 0, 0), 0.17), ("head", (0, -0.1, 0.2), 0.2), ("head", (0, -0.29, 0.265), 0.24), ("head", (0, -0.48, 0.235), 0.21), ("head", (0.2, 0.05, 0.03), 0.04), ("head", (-0.2, 0.05, 0.03), 0.04))}  # balls that fill a body and a head: (bone, from there, radius)


def lowest(kind, turns, where):
    """How high the lowest spot of it is, by its joints and by what is thick on it"""
    whole = turns["rootdummy"]
    place = lambda spot: plus(where, rotated(less(spot, kind.body), whole))
    heads = moves.product(whole, turns["head"])
    out = [(plus(where, rotated(at, whole)) if name == "body" else plus(place(kind.head), rotated(at, heads)))[2] - r for name, at, r in BULK[kind.name]]
    if kind.name == "Frog":
        rows = [([(s * x, y, z) for x, y, z in spots], [f"{limb}{n + 1}_{side}" for n in range(len(spots) - 1)], (0.02, 0.013, 0.008, 0.004) if limb == "hind" else (0.015, 0.011, 0.007)) for side, s in SIDES for limb, spots in FRONT.items()]
    else:
        rows = [(joints_of(n), [f"a{n + 1}_{k + 1}" for k in range(JOINTS)], THICK) for n in range(ARMS)]
    for spots, names, thick in rows:
        at, turn = place(spots[0]), whole
        for a, c, name, r in zip(spots, spots[1:], names, thick[1:]):
            turn = moves.product(turn, turns[name])
            at = plus(at, rotated(less(c, a), turn))
            out.append(at[2] - r)
    return min(out)


def as_frog(kind):
    """{what it does: its Pose at a moment}, for movements()"""
    from farmyard import bump, through
    sway = lambda t, long, rounds=1, late=0.0: math.sin(2 * math.pi * (rounds * t / long - late))
    throat = lambda t, long, rounds: 7 * max(0.0, sway(t, long, rounds)) ** 2

    def waits(t, long=1.0, rounds=3, **more):
        return Pose(**{"jaw": throat(t, long, rounds), **more})

    def idles(t):  # it breathes with its throat, looks around, snaps at a fly and turns on the spot with a small hop
        look = through(t, (0.5, 0), (0.7, 1), (2.0, 1), (2.2, -0.8), (3.0, -0.8), (3.2, 0))
        snap = bump(t, 4.0, 4.35)
        up = bump(t, 5.4, 5.75)
        return waits(t, 7.0, 21, head=(16 * snap, 0, 13 * look), jaw=throat(t, 7.0, 21) * (1 - min(1, 3 * snap)) + 26 * snap, at=(0, 0.02 * snap, 0.012 * snap + 0.045 * up), body=(9 * snap + 5 * up, 0, 0), limbs=((0.1 * snap + 0.3 * up, 0), (0.12 * snap + 0.45 * up, 0)))

    def leaps(long, far, high, way=(0, 1)):
        """It crouches, leaps and lands: while its feet are down they stay where they are, although the game moves it on evenly"""
        def pose(t):
            u = t / long % 1.0
            gone = through(u, (0.22, 0), (0.78, 1))
            air = bump(u, 0.22, 0.8)
            push = through(u, (0.14, 0), (0.32, 1), (0.55, 0.75), (0.76, 0), (1, 0))
            crouch = bump(u, 0.0, 0.24) + 0.8 * bump(u, 0.76, 1.0)
            ahead = far * (gone - u)
            return Pose(at=(way[0] * ahead, way[1] * ahead, high * air - 0.012 * crouch), body=(20 * through(u, (0.1, 0), (0.3, 1), (0.6, -0.5), (0.8, 0)) - 4 * crouch, 0, 0), head=(-8 * push, 0, 0), limbs=((0.8 * push * (u < 0.55) + push * 0.35 * (u >= 0.55), 0), (push, 0)))
        return pose

    def lies(much, kick=0.0, t=0.0):  # on its back, all legs out
        return Pose(over=much, at=(0, 0, -0.024 * much), body=(21 * much, 0, 0), limbs=((0.12 * kick * math.sin(2 * math.pi * t) ** 2, 0.88 * much), (kick * 0.35 * math.sin(2 * math.pi * t) ** 2, (1 - 0.35 * kick * math.sin(2 * math.pi * t) ** 2) * much)), jaw=8 * much, head=(-8 * much, 0, 0))

    def bites(t):
        back, hit = through(t, (0, 0), (0.3, 1), (0.45, 0), (1, 0)), through(t, (0.3, 0), (0.48, 1), (0.6, 1), (1, 0))
        return Pose(at=(0, 0.09 * hit - 0.015 * back, 0.03 * hit - 0.01 * back), body=(12 * hit - 5 * back, 0, 0), head=(14 * hit, 0, 0), jaw=34 * hit, limbs=((0.35 * hit, 0), (0.7 * hit, 0)))
    return {"waits": waits, "idles": idles, "idle": 7.0, "looks": lambda t, side: waits(t, 2.8, 8, head=(0, 0, side * through(t, (0, 0), (0.3, 22), (2.3, 22), (2.8, 0)))),
            "ready": lambda t: waits(t, 1.2, 4, at=(0, 0, 0.012 + 0.003 * sway(t, 1.2)), body=(7, 0, 0), limbs=((0.12, 0), (0.12, 0))), "reaches": lambda much: Pose(body=(-6 * much, 0, 0), head=(-12 * much, 0, 0), jaw=20 * much),
            "walks": leaps(0.8, kind.step, 0.07), "walk": 0.8, "goes": lambda far, way: leaps(0.8, far, 0.05, way), "runs": leaps(0.5, kind.stride, 0.13), "run": 0.5, "lands": 0.78,
            "strikes": lambda t, side: bites(t), "lunges": bites, "casts": lambda much: Pose(jaw=25 * much, head=(10 * much, 0, 0)),
            "threatens": lambda t: Pose(at=(0, 0, 0.022 * through(t, (0, 0), (0.4, 1), (2.0, 1), (2.5, 0))), body=(12 * through(t, (0, 0), (0.4, 1), (2.0, 1), (2.5, 0)), 0, 0), jaw=(8 + 8 * math.sin(2 * math.pi * 3 * t)) * through(t, (0, 0), (0.4, 1), (2.0, 1), (2.5, 0)), limbs=((0.2 * through(t, (0, 0), (0.4, 1), (2.0, 1), (2.5, 0)), 0),) * 2),  # it croaks
            "shies": lambda much, side: Pose(at=(side * 0.02 * much, -0.02 * much, -0.01 * much), body=(-5 * much, side * 6 * much, 0)), "darts": lambda off, hop, side: Pose(at=(0.14 * side * off, -0.12 * (1 - abs(side)) * off, 0.07 * hop), body=(6 * hop, 0, 0), limbs=((0.4 * hop, 0), (0.7 * hop, 0))),
            "guards": lambda much: Pose(at=(0, -0.01 * much, -0.012 * much), body=(-6 * much, 0, 0), head=(-8 * much, 0, 0)), "lies": lies, "hop": 0.12, "steps": ()}


def as_octopus(kind):
    from farmyard import bump, through
    sway = lambda t, long, rounds=1, late=0.0: math.sin(2 * math.pi * (rounds * t / long - late))
    LEFT, RIGHT = 7, 0  # its two arms in front

    def arm(up=(0,) * JOINTS, aside=(0,) * JOINTS):
        return tuple(up), tuple(aside)

    def lying(t, long, rounds=1, much=1.0, wild=1.0):
        """All eight: they lie there, wander from side to side, and their ends curl up"""
        out = {}
        for n in range(ARMS):
            wave = lambda k: sway(t, long, rounds, 0.13 * k + 0.37 * n)
            out[n] = arm((3 + 2 * wave(0), 0, 2 * wild * max(0, wave(1)), 5 * wild + 4 * wild * wave(2), 15 * much + 9 * wild * wave(3), 34 * much + 14 * wild * wave(4)), tuple(((-1) ** n * (6 + 4 * k) * much + 7 * wild * wave(k)) for k in range(JOINTS)))
        return out

    def raised(which, much, lash=0.0, side=0.0):
        """An arm in the air, with its end curled to the inside; lash: 1 throws it forward and down"""
        up = (66 - 58 * lash, 22 - 26 * lash, 4 - 6 * lash, -24 + 26 * lash, -44 + 44 * lash, -58 + 60 * lash)
        return lambda rest: arm(tuple(a + (c - a) * much for a, c in zip(rest[0], up)), tuple(a + ((side if k < 2 else 0) - a) * much for k, a in enumerate(rest[1])))

    def with_arms(arms, **changed):
        return {**arms, **{int(name[1:]): one(arms[int(name[1:])]) for name, one in changed.items()}}

    def waits(t, long=1.0, rounds=1, **more):
        breath = sway(t, long, rounds)
        return Pose(**{"at": (0, 0, 0.012 * breath), "head": (2.5 * breath, 0, 0), "arms": lying(t, long, rounds), **more})

    def idles(t):  # it rises a little, feels around with one arm and then with the other
        left, right = through(t, (0.8, 0), (2.4, 1), (3.6, 1), (5.0, 0)), through(t, (4.2, 0), (5.8, 1), (7.2, 1), (8.6, 0))
        arms = with_arms(lying(t, 10.0, 2), a7=raised(LEFT, 0.9 * left, 0.12 + 0.12 * sway(t, 2.0), 14 * sway(t, 3.0)), a0=raised(RIGHT, 0.9 * right, 0.12 + 0.12 * sway(t, 2.0), 14 * sway(t, 3.0)))
        return waits(t, 10.0, 4, arms=arms, head=(2.5 * sway(t, 10.0, 4), 5 * (right - left), 9 * (left - right)), body=(0, 3 * (right - left), 0))

    def crawls(long, far, way=(0, 1), high=0.03):
        """Its arms reach out, pull and let go, one after the other, and its body glides evenly"""
        def pose(t):
            out = {}
            for n in range(ARMS):
                x, y = way_of(n)
                along_ = x * way[0] + y * way[1]  # 1: it points to where it goes
                turn = 1 if x * way[1] - y * way[0] > 0 else -1
                beat, lift = sway(t, long, 1, 0.5 * (n % 2) + 0.06 * n), max(0.0, sway(t, long, 1, 0.5 * (n % 2) + 0.06 * n + 0.25))
                pull = 17 * min(1.6, far) * (1 - 0.6 * abs(along_))
                out[n] = arm((3 + 9 * lift + 5 * along_ * beat, 6 * lift, 3 + 4 * lift, 6, 14 + 10 * lift, 26 + 12 * beat), (turn * pull * beat, turn * 0.6 * pull * beat, turn * 0.3 * pull * beat, 5 * beat, (-1) ** n * 14, (-1) ** n * 20))
            return Pose(at=(0, 0, high + 0.014 * sway(t, long, 2)), body=(-4 * way[1], 4 * way[0], 0), head=(-9 * way[1] + 3 * sway(t, long, 2), 9 * way[0], 0), arms=out)
        return pose

    def lashes(left, right):
        def pose(t):
            back, hit = through(t, (0, 0), (0.32, 1), (0.8, 1), (1.0, 0)), through(t, (0.34, 0), (0.5, 1), (0.66, 1), (0.95, 0.4), (1.0, 0))
            arms = lying(t, 1.0, 1, 1, 0.5)
            if left:
                arms = with_arms(arms, a7=raised(LEFT, back, hit, -22 * hit + 10))
            if right:
                arms = with_arms(arms, a0=raised(RIGHT, back, hit, 22 * hit - 10))
            return Pose(at=(0, 0.1 * hit - 0.05 * back, 0.03 * back), body=(5 * back - 9 * hit, 0, (right - left) * 7 * hit), head=(8 * back - 12 * hit, 0, 0), jaw=20 * hit, arms=arms)
        return pose

    def ready(t):
        lifted = 0.2 + 0.1 * sway(t, 1.2)
        return Pose(at=(0, 0, 0.05 + 0.012 * sway(t, 1.2)), body=(5, 0, 0), head=(3 * sway(t, 1.2), 0, 0), arms=with_arms(lying(t, 1.2), a7=raised(LEFT, 0.85, lifted, 6), a0=raised(RIGHT, 0.85, 0.4 - lifted, -6)))

    def lies(much, kick=0.0, t=0.0):  # it loses all tension: the sack falls to the side and the arms lie flat
        arms = {n: arm(tuple(kick * 7 * max(0, math.sin(2 * math.pi * t + n + k)) for k in range(JOINTS)), tuple((-1) ** n * a * much for a in (3, -9, 14, -12, 16, 22))) for n in range(ARMS)}
        alive = lying(0.0, 1.0)
        arms = {n: arm(tuple(a + (c - a) * much for a, c in zip(alive[n][0], arms[n][0])), tuple(a + (c - a) * much for a, c in zip(alive[n][1], arms[n][1]))) for n in range(ARMS)}
        return Pose(at=(0, 0, -0.19 * much), body=(0, 6 * much, 0), head=(24 * much, 62 * much, 0), jaw=16 * much, arms=arms)

    def threatens(t):
        up = through(t, (0, 0), (0.5, 1), (2.0, 1), (2.5, 0))
        arms = lying(t, 2.5, 2)
        arms = with_arms(arms, **{f"a{n}": raised(n, up * much, 0.22 + 0.14 * sway(t, 2.5, 5, 0.2 * n)) for n, much in ((7, 0.95), (0, 0.95), (6, 0.75), (1, 0.75))})
        return Pose(at=(0, -0.05 * up, 0.11 * up), body=(10 * up, 0, 0), head=(6 * up, 0, 0), jaw=22 * up, arms=arms)

    def shies(much, side):
        return Pose(at=(side * 0.06 * much, -0.1 * much, -0.05 * much), body=(6 * much, side * 6 * much, 0), head=(14 * much, side * 10 * much, 0), arms=lying(0.2 * much, 1.0, 1, 1 + 0.5 * much))
    return {"waits": waits, "idles": idles, "idle": 10.0, "looks": lambda t, side: waits(t, 2.8, 1, head=(0, 0, side * through(t, (0, 0), (0.6, 24), (2.1, 24), (2.8, 0))), body=(0, 0, side * through(t, (0, 0), (0.7, 7), (2.0, 7), (2.8, 0)))),
            "ready": ready, "reaches": lambda much: Pose(body=(-4 * much, 0, 0), head=(-8 * much, 0, 0), arms=with_arms(lying(0, 1.0), a0=raised(RIGHT, much, 0.9))), "walks": crawls(1.2, kind.step), "walk": 1.2, "goes": lambda far, way: crawls(1.2, far, way),
            "runs": crawls(0.7, kind.stride, high=0.07), "run": 0.7, "lands": None, "strikes": lambda t, side: lashes(side > 0, side < 0)(t), "lunges": lashes(1, 1), "casts": lambda much: Pose(arms=with_arms(lying(0, 1.0), a7=raised(LEFT, 0.9 * much, 0.1), a0=raised(RIGHT, 0.9 * much, 0.1)), head=(8 * much, 0, 0)),
            "threatens": threatens, "shies": shies, "darts": lambda off, hop, side: Pose(at=(0.3 * side * off, -0.25 * (1 - abs(side)) * off, 0.05 * hop), body=(3 * hop, 9 * side * hop, 0), head=(10 * hop, 0, 0), arms=lying(0.3 * off, 1.0, 1, 1 + hop)),
            "guards": lambda much: Pose(at=(0, -0.05 * much, 0), head=(10 * much, 0, 0), arms=with_arms(lying(0, 1.0), a7=raised(LEFT, 0.95 * much, 0.05, -34 * much), a0=raised(RIGHT, 0.95 * much, 0.05, 34 * much))), "lies": lies, "hop": 0.06, "steps": (0.0, 0.6)}


def movements(kind):
    """[Move]: every one that the game calls for in a creature"""
    from farmyard import acted, bump, through
    out, does = [], (as_frog if kind.name == "Frog" else as_octopus)(kind)

    def add(names, long, pose, blend=0.25, events=(), frames=14):
        out.extend(acted(kind, name, long, pose, blend, events, frames, turns_of) for name in names.split())
    add("cpause1", does["idle"], does["idles"], 0.5)
    add("chturnl", 2.8, lambda t: does["looks"](t, 1))
    add("chturnr", 2.8, lambda t: does["looks"](t, -1))
    add("creadyr creadyl cconjure1 ccastoutlp cdisappearlp", 2.4, lambda t: does["ready"](t % 1.2), 0.4)
    add("cgetmidlp", 0.1, lambda t: does["reaches"](1.0), 0.4)
    step = lambda long: [(round(long * does["lands"], 3), "snd_footstep")] if does["lands"] else []
    add("cwalk", does["walk"], does["walks"], 0.3, step(does["walk"]), 20)
    for name, far, way in (("ccwalkf", 0.6, (0, 1)), ("ccwalkb", -0.6, (0, 1)), ("ccwalkl", 0.6, (-1, 0)), ("ccwalkr", 0.6, (1, 0)), ("ccturnr", 0.2, (1, 0))):
        add(name, does["walk"], does["goes"](far * kind.step, way), 0.25, step(does["walk"]), 20)
    add("crun", does["run"], does["runs"], 0.2, step(does["run"]), 30)
    add("ca1slashl", 1.0, lambda t: does["strikes"](t, 1), 0.25, [(0.5, "hit")], 20)
    add("ca1slashr", 1.0, lambda t: does["strikes"](t, -1), 0.25, [(0.5, "hit")], 20)
    add("ca1stab ccloseh cclosel", 1.0, does["lunges"], 0.25, [(0.5, "hit")], 20)
    add("creach", 1.0, lambda t: does["reaches"](through(t, (0, 0), (0.45, 0.9), (0.6, 0.9), (1.0, 0))), 0.25, [(0.5, "hit")])
    add("cgetmid", 0.5, lambda t: does["reaches"](through(t, (0, 0), (0.45, 1), (0.5, 1))), 0.25, [(0.45, "hit")])
    add("ccastout", 0.5, lambda t: does["casts"](through(t, (0, 0), (0.3, 1), (0.5, 0))), 0.25, [(0.45, "cast")])
    add("ctaunt cappear cdisappear", 2.5, does["threatens"])
    for name, side in (("cdamagel", 1), ("cdamager", -1), ("cdamages", 0)):
        add(name, 0.33, lambda t, side=side: does["shies"](bump(t, 0, 0.33), side), 0.15)
    for name, side in (("cdodgelr", 1), ("cdodges", 0)):
        add(name, 1.0, lambda t, side=side: does["darts"](through(t, (0.05, 0), (0.4, 1), (0.6, 1), (1.0, 0)), bump(t, 0.05, 0.4) + bump(t, 0.6, 1.0), side), 0.25, [(0.6, "snd_footstep")])
    add("cparryl cparryr", 1.0, lambda t: does["guards"](bump(t, 0.05, 0.95)))

    def falls(t, *keys):
        pose = does["lies"](through(t, *keys), through(t, (0.5, 0), (1.0, 1)), t)
        pose.at = plus(pose.at, (0.0, 0.0, does["hop"] * bump(t, 0.05, 0.7)))
        return pose
    add("ckdbck", 1.0, lambda t: falls(t, (0.1, 0), (0.7, 1)), 0.15, [(0.68, "snd_hitground")])
    add("ckdbckps", 1.0, lambda t: does["lies"](1.0, 1.0, t), 0.4)
    add("ckdbckdmg", 1.0, lambda t: does["lies"](1.0, 1.0 + bump(t, 0, 0.6), t), 0.12)
    add("ckdbckdie", 1.0, lambda t: does["lies"](1.0, 1 - through(t, (0.1, 0), (0.9, 1)), t))
    add("cdead", 1.0, lambda t: does["lies"](1.0))
    add("cguptokdb", 1.0, lambda t: does["lies"](through(t, (0, 0.85), (0.8, 1.0)), through(t, (0, 0), (1, 1)), t))

    def rises(t):
        pose = does["lies"](through(t, (0.1, 1.0), (0.7, 0.0)), 1 - through(t, (0, 0), (0.6, 1)), t)
        pose.at = plus(pose.at, (0.0, 0.0, does["hop"] * bump(t, 0.05, 0.75)))
        return pose
    add("cgustandb", 1.0, rises, 0.2, [(0.7, "snd_footstep")])
    add("cspasm", 0.8, lambda t: does["shies"](0.5 + 0.5 * math.sin(2 * math.pi * 5 * t), math.sin(2 * math.pi * 5 * t)))
    return out
