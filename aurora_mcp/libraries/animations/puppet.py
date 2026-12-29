"""A body that is told where its hands and feet are, how its back bends and where it looks, and finds the turns of all its joints by itself: shoulders, elbows, wrists, hips, knees. Meters and degrees,
for a man of the game who stands on the ground at 0, 0 and looks ahead: right, ahead, up."""
import math
from typing import NamedTuple

from moves import back, degrees, product
from gamemodels import rotated

STILL = (0.0, 0.0, 0.0, 1.0)
DOWN, AHEAD, SIDE = (0.0, 0.0, -1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)
LIMP = 65.0  # degrees: so far a wrist bends when an empty hand points somewhere
EASE = (0.0, 0.0, -0.03)  # nobody stands at ease with straight knees
FULL = 0.995  # so much of its length an arm or a leg is stretched at most, for a joint at its very end jumps
SIDES = {"right": ("r", 1.0), "left": ("l", -1.0)}


class Pose(NamedTuple):
    """One moment. What isn't said is as somebody stands at ease"""
    hips: tuple = (0.0, 0.0, 0.0)  # away from where they are when standing
    turn: float = 0.0  # of the hips to the left
    tilt: float = 0.0  # of the hips ahead, with the legs below them staying where they are
    bend: float = 0.0  # of the back ahead
    lean: float = 0.0  # of the back to the right
    twist: float = 0.0  # of the back to the left, against the hips
    look: tuple = (0.0, 0.0)  # to the left, and down
    right: tuple = (0.34, 0.12, 0.89)  # the middle of the fist, where a hammer goes through it
    left: tuple = (-0.34, 0.12, 0.89)
    elbows: tuple = (25.0, 25.0)  # the right one and the left one: 0 hangs down, 90 stands out to the side
    fore: tuple = (0.0, 0.0)  # how far the elbows come ahead, right and left, in degrees: 0 beside the back, 60 before the chest
    holds: tuple = ()  # where what lies in the right hand points, () as the hand has it
    guides: tuple = ()  # the same of the left hand
    fist: tuple = ()  # where the empty right hand points, () as the forearm goes on
    other: tuple = ()  # the same of the left hand
    feet: tuple = ((0.12, 0.02, 0.0, -12.0), (-0.12, -0.04, 0.0, 12.0))  # right and left: where the ankle stands, how high above the ground, and its turn to the left
    toes: tuple = (0.0, 0.0)  # how far the heel is up, in degrees


def plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def minus(a, b):
    return tuple(x - y for x, y in zip(a, b))


def times(a, much):
    return tuple(x * much for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a, other=AHEAD):
    long = math.sqrt(dot(a, a))
    return times(a, 1 / long) if long > 1e-6 else other


def square(a, to):
    """a, made square to another direction"""
    return unit(minus(a, times(to, dot(a, to))), unit(cross(to, SIDE) if abs(dot(to, SIDE)) < 0.9 else cross(to, AHEAD)))


def turned(was, now):
    """The turn that brings two directions, square to each other, to two others"""
    a, b = (was[0], was[1], cross(*was)), (now[0], now[1], cross(*now))
    m = [[sum(b[k][i] * a[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    whole = m[0][0] + m[1][1] + m[2][2]
    if whole > 0:
        s = 2 * math.sqrt(whole + 1)
        q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
    else:
        i = max(range(3), key=lambda n: m[n][n])
        j, k = (i + 1) % 3, (i + 2) % 3
        s = 2 * math.sqrt(max(1e-12, 1 + m[i][i] - m[j][j] - m[k][k]))
        out = [0.0] * 4
        out[i], out[j], out[k], out[3] = s / 4, (m[j][i] + m[i][j]) / s, (m[k][i] + m[i][k]) / s, (m[k][j] - m[j][k]) / s
        q = tuple(out)
    long = math.sqrt(sum(v * v for v in q))
    return tuple(v / long for v in q)


class Body:
    """bones: of skeletons.skeleton, whose joints all look straight ahead while the body hangs in the air"""
    def __init__(self, bones):
        self.bones, self.by = bones, {bone.name: bone for bone in bones}
        self.root = bones[0].name
        self.usual = {bone.name: bone.place((0.0, 0.0, 0.0)) for bone in bones}
        self.sole = self.usual["rfoot_g"][2]  # how high the ankle is above the ground
        self.short = []  # [(which limb, how many meters are missing)] of the last pose

    def far(self, a, b):
        return minus(self.usual[b], self.usual[a])

    def posed(self, pose):
        """-> ({bone: its turn inside the one above}, where rootdummy is)"""
        world, spots = self.stands(pose)
        turns = {}
        for name, turn in world.items():
            above = self.by[name].above
            while above and above.name not in world:
                above = above.above
            turns[name] = product(back(world[above.name]), turn) if above else turn
        return turns, spots["rootdummy"]

    def stands(self, pose):
        """-> ({bone: how it is turned in the world}, {bone: where it is})"""
        self.short = []
        hips = product(degrees(0, 0, pose.turn), degrees(pose.tilt, 0, 0))
        place = plus(plus(self.usual["rootdummy"], EASE), pose.hips)
        torso = product(hips, product(degrees(0, 0, pose.twist), degrees(pose.bend, pose.lean, 0)))
        world = {"rootdummy": hips, "pelvis_g": hips, "torso_g": torso}
        spots = {"rootdummy": place}
        for bone in ("torso_g", "pelvis_g"):
            spots[bone] = plus(place, rotated(self.far("rootdummy", bone), hips))
        gaze = product(degrees(0, 0, pose.look[0]), degrees(pose.look[1], 0, 0))
        world["neck_g"] = product(torso, half(gaze, 0.4))
        world["head_g"] = product(torso, gaze)
        spots["neck_g"] = plus(spots["torso_g"], rotated(self.far("torso_g", "neck_g"), torso))
        spots["head_g"] = plus(spots["neck_g"], rotated(self.far("neck_g", "head_g"), world["neck_g"]))
        for n, (side, (short, sign)) in enumerate(SIDES.items()):
            self.arm(world, spots, short, sign, getattr(pose, side), (pose.elbows[n], pose.fore[n]), *((pose.holds, pose.fist) if n == 0 else (pose.guides, pose.other)))
            self.leg(world, spots, short, pose.feet[n], pose.toes[n], hips)
        return world, spots

    def bows(self, name, start, goal, one, two, aside):
        """Two bones that have to reach a goal -> (which way the first one points, which way the second one). aside: to where the joint between them goes"""
        way, a, b = minus(goal, start), math.sqrt(dot(one, one)), math.sqrt(dot(two, two))
        far = math.sqrt(dot(way, way))
        if far > (a + b) * FULL:
            self.short.append((name, far - (a + b) * FULL))
        reach = min(max(far, abs(a - b) + 0.02), (a + b) * FULL)
        way = unit(way, DOWN)
        along = (a * a - b * b + reach * reach) / (2 * reach)
        out = square(aside, way)
        joint = plus(times(way, along), times(out, math.sqrt(max(0.0, a * a - along * along))))
        return unit(joint), unit(minus(times(way, reach), joint)), out

    def arm(self, world, spots, short, sign, goal, elbows, points, empty=()):
        """points: where what lies in the hand goes. empty: where the hand itself goes, if nothing lies in it"""
        names = [f"{short}{name}" for name in ("bicep_g", "forearm_g", "hand_g")]
        start = plus(spots["torso_g"], rotated(self.far("torso_g", names[0]), world["torso_g"]))
        one, two = self.far(names[0], names[1]), self.far(names[1], names[2])
        out, fore = math.radians(elbows[0]), math.radians(elbows[1] - 19)
        aside = rotated((sign * math.sin(out), math.sin(fore) * math.cos(out), -math.cos(fore) * math.cos(out)), world["torso_g"])
        fist = self.far(names[2], f"{short}hand")
        if points:
            turn = self.grip(names[0], start, goal, one, two, aside, fist, unit(points))
            wrist = minus(goal, rotated(fist, turn))
            first, second, elbow = self.bows(names[0], start, wrist, one, two, aside)
        else:
            wrist = minus(goal, rotated(fist, world["torso_g"]))
            for _ in range(12):  # the hand hangs on the forearm, and the forearm goes to where the hand has to begin
                self.short = [one for one in self.short if one[0] != names[0]]  # only what the last look finds is true
                first, second, elbow = self.bows(names[0], start, wrist, one, two, aside)
                turn = turned((unit(two), square(SIDE, unit(two))), (second, square(unit(cross(elbow, unit(minus(wrist, start), DOWN))), second)))
                if empty:
                    turn = product(self.wrist(second, unit(empty)), turn)
                wrist = plus(times(wrist, 0.3), times(minus(goal, rotated(fist, turn)), 0.7))
        hinge = unit(cross(elbow, unit(minus(wrist, start), DOWN)))  # the forearm swings around it, and its thumb goes along
        world[names[0]] = turned((unit(one), square(SIDE, unit(one))), (first, square(hinge, first)))
        world[names[1]] = turned((unit(two), square(SIDE, unit(two))), (second, square(hinge, second)))
        world[names[2]] = turn if points else product(self.wrist(second, unit(empty)), world[names[1]]) if empty else world[names[1]]

    def grip(self, name, start, goal, one, two, aside, fist, points):
        """How the hand is turned around what it holds: so that the arm reaches it, and then so that the wrist bends least"""
        side = square(unit(minus(goal, start), DOWN), points)
        other = cross(points, side)

        def much(angle):
            down = plus(times(side, math.cos(angle)), times(other, math.sin(angle)))
            turn = turned((AHEAD, DOWN), (points, down))
            known, self.short = self.short, []
            second = self.bows(name, start, minus(goal, rotated(fist, turn)), one, two, aside)[1]
            missing, self.short = sum(far for _, far in self.short), known
            return dot(second, down) - 20 * missing, turn, angle
        best, step = max((much(math.radians(n)) for n in range(-180, 180, 20)), key=lambda found: found[0]), math.radians(10)
        while step > 0.002:
            best = max((best, much(best[2] - step), much(best[2] + step)), key=lambda found: found[0])
            step /= 2
        return best[1]

    @staticmethod
    def wrist(was, now):
        """The turn from where the forearm goes to where the hand shall point, as far as a wrist lets it"""
        angle = math.degrees(math.acos(max(-1.0, min(1.0, dot(was, now)))))
        side = square(now, was)
        return half(turned((was, side), (now, unit(minus(times(side, dot(was, now)), times(was, dot(side, now)))))), min(1.0, LIMP / max(1.0, angle)))

    def leg(self, world, spots, short, foot, heel, hips):
        names = [f"{short}{name}" for name in ("thigh_g", "shin_g", "foot_g")]
        start = plus(spots["pelvis_g"], rotated(self.far("pelvis_g", names[0]), hips))
        right, ahead, up, yaw = foot
        flat = degrees(0, 0, yaw)
        ball = rotated((0.0, 0.16, -self.sole), flat)  # around it the foot rolls when the heel is up
        world[names[2]] = product(flat, degrees(heel, 0, 0))
        goal = plus(plus((right, ahead, up + self.sole), ball), times(rotated((0.0, 0.16, -self.sole), world[names[2]]), -1.0))
        one, two = self.far(names[0], names[1]), self.far(names[1], names[2])
        aside = rotated((0.0, 1.0, 0.0), half(flat, 0.7))
        first, second, knee = self.bows(names[0], start, goal, one, two, aside)
        hinge = unit(cross(unit(minus(goal, start), DOWN), knee), SIDE)
        world[names[0]] = turned((unit(one), square(SIDE, unit(one))), (first, square(hinge, first)))
        world[names[1]] = turned((unit(two), square(SIDE, unit(two))), (second, square(hinge, second)))
        spots[names[1]] = plus(start, rotated(one, world[names[0]]))


def half(q, much):
    """Only a part of a turn"""
    x, y, z, w = q if q[3] >= 0 else tuple(-v for v in q)
    long = math.sqrt(x * x + y * y + z * z)
    if long < 1e-9:
        return STILL
    angle = math.atan2(long, w) * much
    return (*(v / long * math.sin(angle) for v in (x, y, z)), math.cos(angle))
