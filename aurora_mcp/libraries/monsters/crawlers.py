"""A scorpion of our own, about 1.5 m long, for farmyard.py: eight legs that reach out to the sides, two claws, and a tail that comes over its back. The legs find the ground by themselves, as those of the
grazers do, but each in the plane in which it stretches out"""
import math

import moves
from gamemodels import rotated
from moves import Bone

STRAIGHT = (0.0, 0.0, 0.0, 1.0)
SIDES = (("l", -1), ("r", 1))
HIPS = ((0.15, 0.25, 0.2), (0.165, 0.13, 0.2), (0.165, 0.0, 0.2), (0.15, -0.13, 0.2))  # those on its right
FEET = ((0.5, 0.5, 0.0), (0.6, 0.2, 0.0), (0.62, -0.13, 0.0), (0.54, -0.5, 0.0))
KNEE = 0.4  # how high its knees stand
ARM = ((0.13, 0.33, 0.22), (0.3, 0.45, 0.31), (0.34, 0.66, 0.25))  # shoulder, elbow and wrist
TAIL = ((0, -0.42, 0.25), (0, -0.56, 0.32), (0, -0.66, 0.45), (0, -0.69, 0.61), (0, -0.62, 0.77), (0, -0.48, 0.88), (0, -0.33, 0.9))  # where its joints are; at the last one the sting begins


def leg_names():
    return [(f"{side}{n + 1}", s, n) for side, s in SIDES for n in range(4)]


def tied(part):
    """Each of its pieces is stiff and has one bone"""
    return None


def spots(s, n):
    """Hip, knee and foot of a leg while it stands"""
    (x, y, z), (fx, fy, fz) = HIPS[n], FEET[n]
    return (s * x, y, z), (s * (x + 0.5 * (fx - x)), y + 0.5 * (fy - y), KNEE), (s * fx, fy, fz)


less = lambda a, b: tuple(x - y for x, y in zip(a, b))
plus = lambda a, b: tuple(x + y for x, y in zip(a, b))
times = lambda a, much: tuple(x * much for x in a)
dot = lambda a, b: sum(x * y for x, y in zip(a, b))


def unit(a):
    far = math.sqrt(dot(a, a)) or 1.0
    return times(a, 1 / far)


def arc(a, b):
    """The shortest turn that brings one direction to another"""
    a, b = unit(a), unit(b)
    turn = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0], 1 + dot(a, b))
    far = math.sqrt(sum(v * v for v in turn))
    return times(turn, 1 / far) if far > 1e-6 else (1.0, 0.0, 0.0, 0.0)


def skeleton(kind):
    out, where = [Bone("root", None, (0.0, 0.0, 0.0), STRAIGHT)], {"root": (0.0, 0.0, 0.0)}

    def bone(name, above, at):
        above = next(one for one in out if one.name == above)
        out.append(Bone(name, above, less(at, where[above.name]), STRAIGHT))
        where[name] = at
    bone("rootdummy", "root", kind.body)
    bone("body", "rootdummy", kind.body)
    bone("head", "body", kind.head)
    bone("jaw", "head", plus(kind.head, (0, 0.03, -0.03)))
    for side, s in SIDES:
        for name, above, (x, y, z) in zip(("arm", "elbow", "hand"), ("body", f"arm_{side}", f"elbow_{side}"), ARM):
            bone(f"{name}_{side}", above, (s * x, y, z))
        bone(f"finger_{side}", f"hand_{side}", (s * (ARM[2][0] + 0.055), ARM[2][1] + 0.16, ARM[2][2]))
    for n, at in enumerate(TAIL):
        bone(f"tail{n + 1}", f"tail{n}" if n else "body", at)
    for name, s, n in leg_names():
        hip, knee, foot = spots(s, n)
        bone(f"{name}_upper", "body", hip)
        bone(f"{name}_lower", f"{name}_upper", knee)
        bone(f"{name}_foot", f"{name}_lower", foot)
    bone("impact", "body", kind.body)  # where the game lets arrows and spells hit
    bone("handconjure", "body", (0, 0.5, 0.35))
    bone("headconjure", "head", kind.head)
    return out


# ---- its body -----------------------------------------------------------------------------------------------------
def scorpion(b, kind, shell, pale, horns, chance):
    """shell: its back; pale: its legs, the joints and what is between the plates"""
    from farmyard import along, tube
    jet, _ = b.look("jet"), chance
    _, _, z = kind.body
    with b.put(name="body"):
        along(b, (0, 0, z - 0.02), [(0.0, -0.44), (0.09, -0.42), (0.165, -0.3), (0.196, -0.1), (0.192, 0.1), (0.17, 0.27), (0.11, 0.37), (0.0, 0.39)], pale, 0.56, 16)  # its belly
        rows = [(0.0, -0.462), (0.06, -0.458)]
        for n in range(6, -1, -1):  # the plates on its back, each a little over the next one
            y = 0.1 - 0.078 * n
            wide = (0.202, 0.211, 0.213, 0.208, 0.192, 0.163, 0.12)[n]
            rows += [(wide, y - 0.05), (0.985 * wide, y - 0.02), (0.925 * wide, y + 0.024)]
        along(b, (0, 0, z + 0.004), [*rows, (0.9 * 0.2, 0.128)], shell, 0.56, 20)
        along(b, (0, 0, z + 0.004), [(0.195, 0.1), (0.205, 0.14), (0.198, 0.22), (0.175, 0.3), (0.135, 0.36), (0.07, 0.395), (0.0, 0.4)], shell, 0.56, 20)  # the shield in front
        for s in (-1, 1):
            b.rod([(s * 0.03, 0.14, z + 0.112), (s * 0.045, 0.25, z + 0.103), (s * 0.03, 0.34, z + 0.078)], 0.018, shell, sides=5)
            b.ball(0.016, jet, (s * 0.021, 0.265, z + 0.112), sides=8)
            for n in range(3):
                b.ball(0.0095, jet, (s * (0.105 - 0.014 * n), 0.345 + 0.017 * n, z + 0.045), sides=6)
    x, y, z = kind.head
    with b.put(name="head"):
        b.ball(0.055, shell, (0, y - 0.01, z), tall=0.8, sides=10)
        for s in (-1, 1):  # what it eats with
            tube(b, [((s * 0.036, y, z), 0.032), ((s * 0.044, y + 0.05, z - 0.002), 0.03), ((s * 0.036, y + 0.088, z - 0.008), 0.018)], shell, 9, fine=2)
            b.cone((s * 0.047, y + 0.08, z - 0.004), (s * 0.016, y + 0.135, z - 0.02), 0.014, jet, sides=6)
    with b.put(name="jaw"):
        for s in (-1, 1):
            b.cone((s * 0.02, y + 0.075, z - 0.022), (s * 0.006, y + 0.12, z - 0.03), 0.011, jet, sides=6)
    for side, s in SIDES:
        (ax, ay, az), (ex, ey, ez), (hx, hy, hz) = ((s * x, y, z) for x, y, z in ARM)
        with b.put(name=f"arm_{side}"):
            tube(b, [((ax - s * 0.03, ay - 0.02, az), 0.044), (((ax + ex) / 2, (ay + ey) / 2, (az + ez) / 2 + 0.012), 0.05), ((ex, ey, ez), 0.043)], shell, 10, fine=2)
        with b.put(name=f"elbow_{side}"):
            b.ball(0.044, pale, (ex, ey, ez), sides=10)
            tube(b, [((ex, ey, ez), 0.036), (((ex + hx) / 2 + s * 0.012, (ey + hy) / 2, (ez + hz) / 2 + 0.01), 0.055), ((hx, hy, hz), 0.04)], shell, 10, fine=2)
        with b.put(name=f"hand_{side}"):
            b.ball(0.04, pale, (hx, hy, hz), sides=10)
            tube(b, [((hx, hy + 0.005, hz), 0.046), ((hx + s * 0.012, hy + 0.09, hz), 0.082), ((hx - s * 0.004, hy + 0.165, hz), 0.07), ((hx - s * 0.03, hy + 0.225, hz), 0.036)], shell, 12, 0.95, 2)
            tube(b, [((hx - s * 0.03, hy + 0.2, hz), 0.036), ((hx - s * 0.05, hy + 0.28, hz - 0.002), 0.026), ((hx - s * 0.035, hy + 0.36, hz - 0.006), 0.016), ((hx + s * 0.002, hy + 0.405, hz - 0.01), 0.006)], shell, 9, fine=2)
            for n in range(4):
                b.ball(0.0085, jet, (hx - s * (0.028 - 0.002 * n), hy + 0.255 + 0.032 * n, hz), sides=5)
        with b.put(name=f"finger_{side}"):  # the one that moves
            fx, fy = hx + s * 0.055, hy + 0.16
            tube(b, [((fx - s * 0.006, fy - 0.01, hz), 0.034), ((fx + s * 0.012, fy + 0.08, hz - 0.002), 0.029), ((fx - s * 0.002, fy + 0.17, hz - 0.006), 0.018), ((fx - s * 0.036, fy + 0.235, hz - 0.01), 0.006)], shell, 9, fine=2)
            for n in range(4):
                b.ball(0.0085, jet, (fx - s * (0.012 + 0.001 * n), fy + 0.08 + 0.032 * n, hz), sides=5)
    for n, at in enumerate(TAIL[:-1]):
        ahead, r = TAIL[n + 1], 0.074 - 0.0052 * n
        with b.put(name=f"tail{n + 1}"):
            b.ball(0.82 * r, pale, at, sides=10)
            tube(b, [(plus(at, times(less(ahead, at), 0.08)), 0.86 * r), (plus(at, times(less(ahead, at), 0.5)), 1.05 * r), (plus(at, times(less(ahead, at), 0.92)), 0.9 * r)], shell, 10, 1.05, 1)
            for s in (-1, 1):  # its edges
                b.rod([plus(plus(at, times(less(ahead, at), t)), times(unit((s * 0.62, *out_of(at, ahead))), 0.98 * r)) for t in (0.12, 0.5, 0.88)], 0.02, shell, sides=5)
    x, y, z = TAIL[-1]
    with b.put(name="tail7"):
        b.ball(0.04, pale, (x, y, z), sides=10)
        tube(b, [((x, y + 0.01, z), 0.034), ((x, y + 0.075, z - 0.012), 0.066), ((x, y + 0.14, z - 0.04), 0.044)], shell, 12, fine=2)
        tube(b, [((x, y + 0.13, z - 0.034), 0.035), ((x, y + 0.2, z - 0.075), 0.023), ((x, y + 0.232, z - 0.135), 0.013), ((x, y + 0.222, z - 0.2), 0.003)], jet, 9, fine=2)
    for name, s, n in leg_names():
        hip, knee, foot = spots(s, n)
        with b.put(name=f"{name}_upper"):
            tube(b, [(plus(hip, (-s * 0.03, 0, 0)), 0.028), (plus(hip, times(less(knee, hip), 0.45)), 0.034), (knee, 0.021)], pale, 7, fine=2)
        with b.put(name=f"{name}_lower"):
            b.ball(0.024, shell, knee, sides=8)
            half = plus(plus(knee, times(less(foot, knee), 0.5)), (s * 0.018, 0, 0.022))
            tube(b, [(knee, 0.02), (plus(knee, times(less(half, knee), 0.6)), 0.024), (half, 0.017)], pale, 6, fine=2)
            tube(b, [(half, 0.0165), (plus(half, times(less(foot, half), 0.6)), 0.013), (plus(foot, (0, 0, 0.012)), 0.0075)], pale, 7, fine=2)
        with b.put(name=f"{name}_foot"):
            for a in (-0.012, 0.012):
                b.cone(plus(foot, (0, 0, 0.014)), plus(foot, (s * 0.024, a, 0.0)), 0.006, jet, sides=5)


def out_of(at, ahead):
    """(y, z) to the outside of the bend of its tail"""
    _, y, z = unit(less(ahead, at))
    return -z, y


# ---- how it moves -------------------------------------------------------------------------------------------------
class Pose:
    """at, body: as in farmyard; tail: degrees for each of its seven joints, which bend it forward; aside: how far it leans to its left, over all; arms: for each side (out, up, how far the elbow bends in, how far
    the claw is open); feet: how far each is from its place; over: 1 lies on its back"""
    def __init__(self, **more):
        self.at, self.body, self.head, self.jaw, self.tail, self.aside, self.arms, self.feet, self.over, self.curl = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0, (0.0,) * 7, 0.0, ((0.0,) * 4, (0.0,) * 4), {}, 0.0, 0.0
        for name, value in more.items():
            setattr(self, name, value)


def turns_of(kind, pose):
    from farmyard import turned
    over = pose.over
    at = (pose.at[0], pose.at[1], pose.at[2] + (0.13 - kind.body[2]) * over)
    whole = turned(pose.body[0], pose.body[1] + 178 * over, pose.body[2])
    out = {"rootdummy": whole, "head": turned(*pose.head), "jaw": turned(-pose.jaw)}
    flat = (27, 25, 27, 33, 26, 24, 34)  # on its back it lies straight behind it
    for n, bend in enumerate(pose.tail):
        out[f"tail{n + 1}"] = turned(-(bend * (1 - over) - flat[n] * over), 0, pose.aside / 7 if n else pose.aside / 7)
    for (side, s), (wide, up, bend, opens) in zip(SIDES, pose.arms):
        out[f"arm_{side}"] = turned(up, 0, -s * wide)
        out[f"elbow_{side}"] = turned(-0.5 * up, 0, s * bend)
        out[f"hand_{side}"] = turned(-0.3 * up, 0, 0.6 * s * bend)
        out[f"finger_{side}"] = turned(0, 0, -s * opens)
    where = plus(kind.body, at)
    for name, s, n in leg_names():
        hip, knee, foot = spots(s, n)
        goal = plus(rotated(less(plus(foot, pose.feet.get(name, (0.0, 0.0, 0.0))), where), moves.back(whole)), kind.body)  # as the body sees it
        if over:  # they fold over its belly
            air = (s * (0.3 - 0.17 * pose.curl), 0.75 * FEET[n][1] * (1 - 0.35 * pose.curl), 0.2 - 0.3 + 0.06 * pose.curl)
            goal = plus(times(goal, 1 - over), times(plus(air, pose.feet.get(name, (0.0, 0.0, 0.0))), over))
        long, rest = math.dist(hip, knee), math.dist(knee, foot)
        far = min(max(math.dist(hip, goal), 1.05 * abs(rest - long) + 0.02), 0.998 * (long + rest))
        way = unit(less(goal, hip))
        up = unit(less((0.0, 0.0, 1.0), times(way, way[2]))) if abs(way[2]) < 0.995 else (s * 1.0, 0.0, 0.0)
        if way[2] < -0.9:  # right under it: then its knee goes out to the side
            out_ = (s * 1.0, 0.0, 0.0)
            up = unit(less(out_, times(way, dot(way, out_))))
        a = math.acos(max(-1.0, min(1.0, (long * long + far * far - rest * rest) / (2 * long * far))))
        bent = plus(times(way, math.cos(a)), times(up, math.sin(a)))
        first = arc(less(knee, hip), bent)
        shin = less(plus(hip, times(way, far)), plus(hip, times(bent, long)))
        out[f"{name}_upper"] = first
        out[f"{name}_lower"] = arc(less(foot, knee), rotated(shin, moves.back(first)))
        out[f"{name}_foot"] = STRAIGHT
    return out, where


def movements(kind):
    """[Move]: every one that the game calls for in a creature"""
    from farmyard import acted, bump, soft, through
    out, sway = [], lambda t, long, times_=1, late=0.0: math.sin(2 * math.pi * (times_ * t / long - late))

    def add(names, long, pose, blend=0.25, events=(), frames=16):
        out.extend(acted(kind, name, long, pose, blend, events, frames, turns_of) for name in names.split())

    def waits(t, long=1.0, rounds=1, **more):
        breath = sway(t, long, rounds)
        return Pose(**{"at": (0, 0, 0.004 * breath), "tail": tuple(1.6 * sway(t, long, rounds, 0.06 * n) for n in range(7)), "arms": ((2 * breath, 2 * breath, 0, 6), (2 * breath, -2 * breath, 0, 6)), **more})

    def idles(t):  # it feels around with its claws, taps with a leg, and its sting goes from side to side
        snap = [through(t, *((at + dt, value) for at in when for dt, value in ((0.0, 6), (0.25, 26), (0.5, 26), (0.62, 0), (0.8, 6)))) for when in ((1.0, 4.6), (2.2, 5.6))]
        left, right = through(t, (0.6, 0), (1.3, 1), (2.0, 1), (2.8, 0)), through(t, (2.0, 0), (2.6, 1), (3.3, 1), (4.2, 0))
        taps = sum(bump(t, at, at + 0.22, 0.05) for at in (3.4, 3.65, 3.9))
        return waits(t, 7.0, 3, arms=((4 + 12 * left, 9 * left, 8 * left, snap[0]), (4 + 12 * right, 9 * right, 8 * right, snap[1])), aside=22 * sway(t, 7.0) * abs(sway(t, 14.0)), head=(0, 0, 6 * (left - right)), feet={"l1": (0, 0.6 * taps, taps)}, jaw=5 * bump(t, 5.0, 5.6))
    add("cpause1", 7.0, idles, 0.5)

    def looks_to(side):
        return lambda t: waits(t, 2.8, 1, body=(0, 0, side * through(t, (0, 0), (0.6, 13), (2.0, 13), (2.8, 0))), head=(0, 0, side * through(t, (0, 0), (0.5, 12), (2.1, 12), (2.8, 0))))
    add("chturnl", 2.8, looks_to(1))
    add("chturnr", 2.8, looks_to(-1))

    def ready(t):  # claws wide open, tail drawn up
        now = sway(t, 1.2)
        return Pose(at=(0, 0, 0.03 + 0.006 * now), body=(3, 0, 0), tail=(6 + 2 * now, 5, 4, 3 + 2 * now, 2, 0, -6 + 4 * now), arms=((26 + 3 * now, 26 + 3 * now, 20, 27), (26 - 3 * now, 26 - 3 * now, 20, 27)))
    add("creadyr creadyl cconjure1 ccastoutlp cdisappearlp", 2.4, lambda t: ready(t % 1.2), 0.4)

    def reaches(much):
        return Pose(at=(0, 0.03 * much, -0.05 * much), body=(-7 * much, 0, 0), arms=((-9 * much, -12 * much, 6 * much, 20 * (1 - much)),) * 2, tail=(-4 * much,) * 7)
    add("cgetmidlp", 0.1, lambda t: reaches(1.0), 0.4)

    def steps(t, long, far, way, stays, lift):
        """Four of its legs stand while the other four step"""
        feet, down = {}, []
        for name, s, n in leg_names():
            begins = (0.0 if (n + (s > 0)) % 2 else 0.5) + 0.04 * n
            part = (t / long - begins) % 1.0
            if part < stays:
                along_, up = far * stays / 2 * (1 - 2 * part / stays), 0.0
            else:
                u = (part - stays) / (1 - stays)
                along_, up = far * stays / 2 * (2 * soft(u) - 1), lift * math.sin(math.pi * u)
            feet[name] = (way[0] * along_, way[1] * along_, up)
            down.append(round(begins * long, 3))
        return feet, sorted(set(down))

    def walks(long, far, way=(0, 1), stays=0.6, lift=0.07, high=0.0):
        def pose(t):
            beat = sway(t, long)
            return Pose(at=(0, 0, high + 0.004 * sway(t, long, 2)), body=(0, 1.2 * beat, 1.6 * beat), tail=tuple(2.4 * sway(t, long, 1, 0.07 * n) for n in range(7)), aside=5 * beat, arms=((6 + 4 * beat, 5, 4, 10), (6 - 4 * beat, 5, 4, 10)),
                        feet=steps(t, long, far, way, stays, lift)[0])
        return pose
    walked = [(t, "snd_footstep") for t in (0.0, 0.3)]
    add("cwalk", 0.6, walks(0.6, kind.step), 0.3, walked)
    add("ccwalkf", 0.6, walks(0.6, 0.6 * kind.step), 0.25, walked)
    add("ccwalkb", 0.6, walks(0.6, -0.6 * kind.step), 0.25, walked)
    add("ccwalkl", 0.6, walks(0.6, 0.6 * kind.step, (-1, 0)), 0.25, walked)
    add("ccwalkr", 0.6, walks(0.6, 0.6 * kind.step, (1, 0)), 0.25, walked)
    add("ccturnr", 0.6, walks(0.6, 0.3 * kind.step, (1, 0)), 0.25, walked)
    add("crun", 0.36, walks(0.36, kind.stride, (0, 1), 0.5, 0.09, 0.02), 0.2, [(0.0, "snd_footstep"), (0.18, "snd_footstep")], 36)

    def grabs(left, right):
        def pose(t):
            back, hit = through(t, (0, 0), (0.3, 1), (0.48, 0), (1.0, 0)), through(t, (0.3, 0), (0.48, 1), (0.66, 1), (1.0, 0))
            arm = lambda much: (30 * back * much - 16 * hit * much + 8, 24 * back * much + 4 * hit * much, 30 * back * much - 6 * hit * much, through(t, (0, 8), (0.3, 34), (0.46, 34), (0.52, -4), (0.7, -4), (1.0, 8)) if much else 10)
            return Pose(at=(0, 0.13 * hit - 0.07 * back, 0.02 * back), body=(5 * back - 4 * hit, 0, (left - right) * -9 * hit), tail=(4 * back,) * 7, arms=(arm(left), arm(right)))
        return pose
    add("ca1slashl", 1.0, grabs(1, 0), 0.25, [(0.5, "hit")])
    add("ca1slashr", 1.0, grabs(0, 1), 0.25, [(0.5, "hit")])

    def stings(t):  # its tail draws back and comes down over its head
        back, hit = through(t, (0, 0), (0.34, 1), (0.48, 0), (1.0, 0)), through(t, (0.34, 0), (0.5, 1), (0.62, 1), (1.0, 0))
        tail = tuple(-7 * back + bend * hit for bend in (58, 10, 3, -15, -13, -20, -18))
        return Pose(at=(0, 0.2 * hit - 0.05 * back, 0.05 * hit), body=(6 * back - 6 * hit, 0, 0), tail=tail, arms=((22 * back + 12 * hit, 12 * back, 0, 24),) * 2)
    add("ca1stab ccloseh cclosel", 1.0, stings, 0.25, [(0.5, "hit")])
    add("creach", 1.0, lambda t: reaches(through(t, (0, 0), (0.45, 0.9), (0.6, 0.9), (1.0, 0))), 0.25, [(0.5, "hit")])
    add("cgetmid", 0.5, lambda t: reaches(through(t, (0, 0), (0.45, 1), (0.5, 1))), 0.25, [(0.45, "hit")])
    add("ccastout", 0.5, lambda t: Pose(tail=(through(t, (0, 0), (0.3, 9), (0.5, 0)),) * 7, arms=((through(t, (0, 0), (0.3, 24), (0.5, 0)), through(t, (0, 0), (0.3, 24), (0.5, 0)), 0, 20),) * 2), 0.25, [(0.45, "cast")])

    def threatens(t):  # it rises in front, snaps with both claws and shakes its tail
        up = through(t, (0, 0), (0.45, 1), (2.0, 1), (2.5, 0))
        snap = up * 30 * max(0.0, math.sin(2 * math.pi * 2.4 * t))
        return Pose(at=(0, -0.03 * up, 0.05 * up), body=(12 * up, 0, 0), tail=tuple((5 + 2.5 * math.sin(2 * math.pi * 6 * t + n)) * up for n in range(7)), arms=((24 * up, 34 * up, 14 * up, snap), (24 * up, 34 * up, 14 * up, 30 * up - snap)), jaw=10 * up)
    add("ctaunt cappear cdisappear", 2.5, threatens)

    def shies(side):
        return lambda t: Pose(at=(side * 0.05 * bump(t, 0, 0.33), -0.06 * bump(t, 0, 0.33), -0.03 * bump(t, 0, 0.33)), body=(5 * bump(t, 0, 0.33), side * 7 * bump(t, 0, 0.33), 0), arms=((-14 * bump(t, 0, 0.33), 0, 22 * bump(t, 0, 0.33), 0),) * 2, tail=(-4 * bump(t, 0, 0.33),) * 7)
    for name, side in (("cdamagel", 1), ("cdamager", -1), ("cdamages", 0)):
        add(name, 0.33, shies(side), 0.15)

    def darts(side):
        def pose(t):
            off = through(t, (0.05, 0), (0.4, 1), (0.6, 1), (1.0, 0))
            hop = bump(t, 0.05, 0.4) + bump(t, 0.6, 1.0)
            return Pose(at=(0.2 * side * off, -0.16 * (1 - abs(side)) * off, 0.03 * hop), body=(3 * hop, -5 * side * hop, 0), feet={name: (0.2 * side * off, -0.16 * (1 - abs(side)) * off, 0.05 * hop) for name, _, _ in leg_names()}, arms=((16 * hop, 12 * hop, 0, 12),) * 2)
        return pose
    add("cdodgelr", 1.0, darts(1), 0.25, [(0.6, "snd_footstep")])
    add("cdodges", 1.0, darts(0), 0.25, [(0.6, "snd_footstep")])
    add("cparryl cparryr", 1.0, lambda t: Pose(body=(5 * bump(t, 0.05, 0.95), 0, 0), arms=((-20 * bump(t, 0.05, 0.95), 26 * bump(t, 0.05, 0.95), 34 * bump(t, 0.05, 0.95), 4),) * 2, tail=(3 * bump(t, 0.05, 0.95),) * 7))

    def back(over, curl=0.0, kick=0.0, t=0.0):  # on its back, with its legs in the air
        feet = {name: tuple(kick * over * math.sin(2 * math.pi * 2 * t + 1.7 * n + s + k) for k in (0, 2, 4)) for name, s, n in leg_names()}
        return Pose(over=over, curl=curl, feet=feet, arms=((20 * over, -10 * over, 30 * over * curl, 12 * (1 - curl)),) * 2)

    def falls(t):
        pose = back(through(t, (0.1, 0.0), (0.7, 1.0)), 0.0, 0.03 * through(t, (0.6, 0), (1.0, 1)), t)
        pose.at = (0.0, 0.0, 0.3 * bump(t, 0.05, 0.7))
        return pose
    add("ckdbck", 1.0, falls, 0.15, [(0.68, "snd_hitground")])
    add("ckdbckps", 1.0, lambda t: back(1.0, 0.0, 0.03, t), 0.4)
    add("ckdbckdmg", 1.0, lambda t: back(1.0, 0.7 * bump(t, 0, 0.6), 0.03, t), 0.12)
    add("ckdbckdie", 1.0, lambda t: back(1.0, through(t, (0.1, 0.0), (0.9, 1.0)), 0.03 * (1 - t), t), 0.25)  # its legs draw in
    add("cdead", 1.0, lambda t: back(1.0, 1.0), 0.25)
    add("cguptokdb", 1.0, lambda t: back(through(t, (0, 0.85), (0.8, 1.0)), 0.0, 0.03 * through(t, (0, 0), (1, 1)), t), 0.25)

    def rises(t):
        pose = back(through(t, (0.1, 1.0), (0.7, 0.0)), 0.0, 0.03 * (1 - through(t, (0, 0), (0.6, 1))), t)
        pose.at = (0.0, 0.0, 0.3 * bump(t, 0.05, 0.75))
        return pose
    add("cgustandb", 1.0, rises, 0.2, [(0.7, "snd_footstep")])
    add("cspasm", 0.8, lambda t: Pose(at=(0.006 * math.sin(2 * math.pi * 5 * t), 0, -0.02), body=(0, 3 * math.sin(2 * math.pi * 5 * t), 0), tail=tuple(5 * math.sin(2 * math.pi * 5 * t + n) for n in range(7)), arms=((8 * math.sin(2 * math.pi * 5 * t), 10, 0, 20),) * 2))
    return out
