"""Whether a movement can be shown to people: the body does it as the game would, and faults() says what of it no body could do or what everybody would see, such as a foot that slides or a hand beside the shaft.
It is for the movements of this library and for those that somebody has made up"""
import math
from typing import NamedTuple

import puppet
from gamemodels import rotated
from moves import product
from puppet import AHEAD, DOWN, STILL, Pose, dot, minus, plus, times, unit

NEAR, THICK, WRIST, SWIFT, CORE = 0.03, 0.04, 85.0, 9.0, 0.1  # meters beside a goal, half a hand, degrees, meters a second of an elbow, meters around the spine and the middle of the head


class Seen(NamedTuple):
    """What came out of a pose, worked out from the turns alone, as the game does it"""
    pose: Pose
    spots: dict
    turns: dict
    short: dict


def seen(body, pose):
    turns, root = body.posed(pose)
    short, whole, spots = dict(body.short), {}, {}
    for bone in body.bones:
        if not bone.above:
            whole[bone.name], spots[bone.name] = STILL, body.usual[bone.name]
            continue
        above = bone.above.name
        whole[bone.name] = product(whole[above], turns.get(bone.name, STILL))
        spots[bone.name] = root if bone.name == "rootdummy" else plus(spots[above], rotated(body.far(above, bone.name), whole[above]))
    return Seen(pose, spots, whole, short)


def bent(one, short):
    """How far a wrist is bent, in degrees"""
    arm = unit(minus(one.spots[f"{short}hand_g"], one.spots[f"{short}forearm_g"]))
    return math.degrees(math.acos(max(-1.0, min(1.0, dot(arm, rotated(DOWN, one.turns[f"{short}hand_g"]))))))


def ball(body, one, short):
    """The part of the foot that stays on the ground when the heel goes up"""
    return plus(one.spots[f"{short}foot_g"], rotated((0.0, 0.16, -body.sole), one.turns[f"{short}foot_g"]))


def apart(a, b, c, d, steps=10):
    """How near two straight lines come to each other"""
    def beside(spot):
        way = minus(d, c)
        return math.dist(spot, plus(c, times(way, max(0.0, min(1.0, dot(minus(spot, c), way) / max(1e-9, dot(way, way)))))))
    return min(beside(plus(a, times(minus(b, a), n / steps))) for n in range(steps + 1))


def faults(body, at, long, loops=True, shaft=False, rate=30):
    """What is wrong with a movement -> {what: how much at the worst moment}. at: gives the Pose at a time. shaft: whether both hands hold one thing"""
    many = max(2, math.ceil(long * rate))
    rows, out = [seen(body, at(long * n / many)) for n in range(many + 1)], {}

    def worst(what, much, limit):
        if much > limit:
            out[what] = round(max(much, out.get(what, 0.0)), 3)
    for side, (short, _) in puppet.SIDES.items():
        ground = ball(body, rows[0], short)
        for n, one in enumerate(rows):
            fist, arm = one.spots[f"{short}hand"], (one.spots[f"{short}forearm_g"], one.spots[f"{short}hand"])
            worst(f"the {side} hand is beside its place", math.dist(fist, getattr(one.pose, side)), NEAR)
            worst(f"the {side} wrist bends too far", bent(one, short), WRIST)
            worst(f"the {side} arm goes through the trunk", CORE - apart(*arm, one.spots["pelvis_g"], one.spots["neck_g"]), 0.0)
            worst(f"the {side} arm goes through the head", CORE - apart(*arm, one.spots["head_g"], plus(one.spots["head_g"], rotated((0.0, 0.02, 0.13), one.turns["head_g"]))), 0.0)
            worst(f"the {side} foot slides", math.dist(ball(body, one, short), ground), 0.01)
            worst(f"the {side} foot isn't on the ground", abs(ball(body, one, short)[2]), 0.03)
            worst(f"the {side} leg is too short", one.short.get(f"{short}thigh_g", 0.0), 0.01)
            if n:
                worst(f"the {side} elbow jumps", math.dist(one.spots[f"{short}forearm_g"], rows[n - 1].spots[f"{short}forearm_g"]) * many / long, SWIFT)
    if shaft:
        for one in rows:
            way, along = minus(one.spots["lhand"], one.spots["rhand"]), rotated(AHEAD, one.turns["rhand_g"])
            worst("the left hand leaves the shaft", math.dist(way, times(along, dot(way, along))), THICK)
    if loops:
        worst("it jumps where it begins again", max(math.dist(spot, rows[-1].spots[name]) for name, spot in rows[0].spots.items()), 0.005)
    return out
