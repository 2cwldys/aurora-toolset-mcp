"""Animals of our own that the game doesn't have: sheep, goats, pigs, cats, camels, pigeons, scorpions, frogs and octopuses. Each has bones, a body and movements of its own, all of them made here from numbers: nothing of a model of the game is in it.
Only the names of the movements are the game's, for it calls them by these. A leg is two bones that reach for a spot on the ground, so the hooves stay where they stand while the body moves above them."""
import math
import random
import re
from typing import NamedTuple

from nwn.gff import CExoLocString

import crawlers
import gamesounds
import modelbox
import monsters
import moves
import paintbox
import pond
import shapebox
import skeletons
from gamemodels import rotated
from modelbox import FACING
from moves import Bone, Move
from shelf import bench

ANIMAL = 8  # its row in racialtypes.2da: such a one has no talk, no trade and no clothes
SILENT = 0xFFFF  # no set of sounds. That of a deer or a hen would be wrong
FRAMES = 12  # a second. Between them the game moves on evenly


class Leg(NamedTuple):
    """hip: where it begins; upper, lower: how long its two bones are; the rest down to the ground is the foot. way: 1 if its joint bends to the front, -1 to the back; begins: when it steps, as a part of a round; swift: the same in a run"""
    hip: tuple
    upper: float
    lower: float
    way: int
    begins: float
    swift: float


class Kind(NamedTuple):
    """words: what it is called; body, neck, head, tail: where these bones begin; low: how far it bends down to eat, as (sinks, body, neck, head) in m and degrees; step, stride: how far it comes with each round of a walk and a run"""
    name: str
    words: str
    like: str       # the creature of the game whose blueprint it begins with: its abilities, and that it is an animal
    body: tuple
    neck: tuple
    head: tuple
    tail: tuple
    legs: dict
    low: tuple
    step: float
    stride: float
    wide: float     # half of it: so high it lies on its side
    young: str      # what a small one is called
    cells: dict
    coat: str
    wings: tuple = ()
    small: float = 0.6  # how large a young one is
    eats: str = "grazes"
    ear: tuple = (0.055, -0.005, 0.045)  # where its right one begins, from the head
    tip: tuple = ()  # where the end of a long tail begins, which moves by itself
    sits: tuple = ()  # how it sits while nothing happens, as (sinks, body, neck, head, how far the feet behind come forward): a cat does
    rests: tuple = ()  # how far it sinks when it lies down to rest, on its folded legs
    by: object = None  # the module that makes its bones and its movements, if not this one: crawlers.py or pond.py
    race: int = ANIMAL  # its row in racialtypes.2da
    does: str = ""  # what it does besides, for whoever made it
    large: tuple = ()  # the words for a larger one, and how many times as large it is then: ((words, how many), ...)
    walks: str = "walks"


LOW = -44, 58  # how a camel turns its neck and its head to lay them down
VERMIN = 25  # in racialtypes.2da


def four_legs(x, front, behind, high, foot):
    """The legs of a grazer: they step one after the other, and in a run those behind push off together"""
    a, c = 0.52 * (high - foot), 0.48 * (high - foot)
    return {"fl": Leg((-x, front, high), a, c, 1, 0.25, 0.5), "fr": Leg((x, front, high), a, c, 1, 0.75, 0.62), "bl": Leg((-x, behind, high), a, c, -1, 0.0, 0.0), "br": Leg((x, behind, high), a, c, -1, 0.5, 0.12)}


GRAZER = {"BLOODCOLR": "R", "MODELTYPE": "S", "WING_TAIL_SCALE": 1, "HELMET_SCALE_M": 1, "HELMET_SCALE_F": 1, "ABORTONPARRY": 0, "RACIALTYPE": 2, "HASLEGS": 1, "HASARMS": 1, "PERCEPTIONDIST": 9, "FOOTSTEPTYPE": 4, "SOUNDAPPTYPE": 2, "TARGETABLE": 1,
          "MOVERATE": "SLOW", "PERSPACE": 0.35, "CREPERSPACE": 0.5, "HEIGHT": 1, "HITDIST": 0.5, "PREFATCKDIST": 1.6, "TARGETHEIGHT": "L", "SIZECATEGORY": 2, "HEADTRACK": 1, "HEAD_ARC_H": 60, "HEAD_ARC_V": 30, "HEAD_NAME": "head", "BODY_BAG": 0}
SOW = r"(?<!to )(?<!they )(?<!and )(?<!s )sow(?!\s+(?:the|his|her|their|seeds?|wheat|corn|barley|grain|rye|oats|fields?|crops?)\b)|(?:(?<=two )|(?<=three )|(?<=four )|(?<=some )|(?<=fat )|(?<=old ))sows"  # "a farmer sows wheat" has no pig in it
WILD = r"(?<!crag )(?<!wild )(?<!wild)(?<!big )(?<!great )(?<!giant )(?<!dire )(?<!hunting )(?<!were)(?<!pole)(?<!pole )"  # the game has those
KINDS = {one.name: one for one in (
    Kind("Sheep", r"sheep|ewes?|rams?|lambs?", "Deer", (0, 0, 0.56), (0, 0.33, 0.62), (0, 0.55, 0.83), (0, -0.43, 0.66), four_legs(0.125, 0.27, -0.27, 0.5, 0.06), (0.03, -9, -98, 58), 0.8, 1.5, 0.275, r"lambs?", GRAZER, "white wool"),
    Kind("Goat", r"(?:billy |nanny )?goats?|kids? of a goat", "Deer", (0, 0, 0.62), (0, 0.33, 0.7), (0, 0.55, 0.97), (0, -0.4, 0.74), four_legs(0.11, 0.27, -0.27, 0.58, 0.06), (0.04, -10, -108, 66), 0.86, 1.7, 0.18, r"kids?", GRAZER, "brown wax"),
    Kind("Pig", rf"(?<!guinea )pigs?|piglets?|hogs?|swine|{SOW}", "Boar", (0, 0, 0.43), (0, 0.3, 0.47), (0, 0.5, 0.52), (0, -0.5, 0.53), four_legs(0.13, 0.27, -0.3, 0.36, 0.05), (0.03, -8, -58, 40), 0.62, 1.3, 0.21, r"piglets?", GRAZER, "light pink wax", (), 0.42, "roots in the earth"),
    Kind("Cat", rf"{WILD}(?:(?:house|tom|barn|alley|farm|ship's|kitchen)[ -]?)?cats?|kittens?", "Chicken", (0, 0, 0.205), (0, 0.13, 0.235), (0, 0.2, 0.298), (0, -0.165, 0.242), four_legs(0.04, 0.115, -0.125, 0.182, 0.024), (0.03, -12, -74, 38), 0.34, 0.8, 0.062, r"kittens?",
         {**GRAZER, "MOVERATE": "NORM", "PERSPACE": 0.15, "CREPERSPACE": 0.2, "HEIGHT": 0.4, "HITDIST": 0.2, "PREFATCKDIST": 1.2, "SIZECATEGORY": 1, "FOOTSTEPTYPE": -1}, "tabby wax", (), 0.55, "sits and washes", (0.03, -0.008, 0.034), (0, -0.29, 0.29), (0.067, 34, -8, -24, 0.08)),
    Kind("Camel", r"(?:(?:pack|riding|caravan|baggage)[ -])?(?:camels?|dromedar(?:y|ies))|camel (?:calf|calves|foals?)", "Cow", (0, 0, 1.4), (0, 0.6, 1.42), (0, 1.36, 2.06), (0, -0.78, 1.5),
         {"fl": Leg((-0.17, 0.42, 1.2), 0.58, 0.53, 1, 0.12, 0.5), "fr": Leg((0.17, 0.42, 1.2), 0.58, 0.53, 1, 0.62, 0.62), "bl": Leg((-0.16, -0.5, 1.2), 0.58, 0.53, -1, 0.0, 0.0), "br": Leg((0.16, -0.5, 1.2), 0.58, 0.53, -1, 0.5, 0.12)},  # both feet of one side go together
         (0.05, -6, -74, 44), 1.5, 3.2, 0.36, r"camel (?:calf|calves|foals?)", {**GRAZER, "MOVERATE": "NORM", "PERSPACE": 0.6, "CREPERSPACE": 0.9, "HEIGHT": 2.1, "HITDIST": 0.9, "PREFATCKDIST": 2.1, "SIZECATEGORY": 4}, "tan wax", (), 0.55,
         "chews, lies down on its folded legs and gets up again", (0.075, -0.05, 0.085), rests=(1.05,)),
    Kind("Scorpion", r"(?:(?:giant|huge|monstrous) )?scorpions?", "Spider_Giant", (0, 0, 0.23), (0, 0.3, 0.23), (0, 0.4, 0.205), crawlers.TAIL[0],
         {name: Leg((s * crawlers.HIPS[n][0], *crawlers.HIPS[n][1:]), 0.25, 0.42, 1, 0.0, 0.0) for name, s, n in crawlers.leg_names()}, (), 0.62, 0.95, 0.13, r"scorpion young",
         {**GRAZER, "BLOODCOLR": "G", "MOVERATE": "NORM", "PERSPACE": 0.55, "CREPERSPACE": 0.75, "HEIGHT": 1.0, "HITDIST": 0.75, "PREFATCKDIST": 2.0, "SIZECATEGORY": 3, "FOOTSTEPTYPE": -1, "SOUNDAPPTYPE": 3}, "brown wax", (), 0.4,
         "feels around with its claws", by=crawlers, race=VERMIN, does="grabs with its claws, stings with its tail", large=(("huge|monstrous|enormous", 1.8),)),
    Kind("Pigeon", r"pigeons?|doves?", "Chicken", (0, -0.01, 0.15), (0, 0.06, 0.18), (0, 0.085, 0.245), (0, -0.1, 0.14),
         {"l": Leg((-0.028, 0.0, 0.095), 0.043, 0.04, -1, 0.0, 0.0), "r": Leg((0.028, 0.0, 0.095), 0.043, 0.04, -1, 0.5, 0.5)}, (0.012, -38, -62, 12), 0.16, 0.9, 0.075, r"squabs?",
         {**GRAZER, "MOVERATE": "VSLOW", "WALKDIST": 0.3, "PERSPACE": 0.13, "CREPERSPACE": 0.13, "HEIGHT": 0.3, "HITDIST": 0.13, "PREFATCKDIST": 1.2, "SIZECATEGORY": 1, "FOOTSTEPTYPE": -1, "SOUNDAPPTYPE": 5}, "gray wax", ((-0.045, 0.05, 0.185), (0.045, 0.05, 0.185))),
    Kind("Frog", r"(?:(?:giant|huge|monstrous|tree|water|poison) )?(?:(?:bull)?frogs?|toads?)", "Chicken", (0, -0.02, 0.066), (0, 0.03, 0.09), (0, 0.045, 0.107), (0, -0.09, 0.05), {}, (), 0.34, 0.8, 0.06, r"froglets?",
         {**GRAZER, "MOVERATE": "SLOW", "PERSPACE": 0.13, "CREPERSPACE": 0.13, "HEIGHT": 0.2, "HITDIST": 0.13, "PREFATCKDIST": 1.2, "SIZECATEGORY": 1, "FOOTSTEPTYPE": -1, "SOUNDAPPTYPE": 5}, "green wax", (), 0.6,
         "breathes with its throat, snaps at flies", by=pond, does="snaps with its wide mouth", large=(("giant|huge|monstrous|enormous|as large as a (?:dog|man|horse)", 6.0), ("bullfrogs?", 1.4)), walks="hops"),
    Kind("Octopus", r"(?:(?:giant|huge|great|monstrous) )?(?:octopus(?:es)?|octopi|squids?|krakens?|cuttlefish)|(?:many-)?tentacled (?:beasts?|monsters?|creatures?|horrors?)|(?:something|beasts?|monsters?|creatures?|horrors?) (?:with|of) (?:(?:many|long|eight|its) )*tentacles", "Spider_Giant",
         (0, 0, 0.32), (0, 0.02, 0.42), (0, 0.02, 0.46), (0, -0.2, 0.3), {}, (), 0.8, 1.5, 0.3, r"octopus young",
         {**GRAZER, "BLOODCOLR": "G", "MOVERATE": "SLOW", "PERSPACE": 0.6, "CREPERSPACE": 0.9, "HEIGHT": 1.1, "HITDIST": 0.8, "PREFATCKDIST": 2.2, "SIZECATEGORY": 4, "FOOTSTEPTYPE": -1, "SOUNDAPPTYPE": 3}, "dark red wax", (), 0.4,
         "feels around with its arms", by=pond, does="lashes with the two arms in front", large=(("krakens?", 3.0), ("giant|huge|great|monstrous|enormous", 1.8)), walks="glides on its arms"))}


NO_ANIMAL = r"(?![\w'’-])(?!\s+(?:ponds?|idols?|masks?|legs?|ink|soup|catchers?|charmers?|princes?|drivers?|traders?|dealers?|trainers?|handlers?|keepers?|breeders?|hunters?|slayers?|owners?|lad(?:y|ies)|caravans?|riders?|venom|poison|stings?|kings?|queens?|trains?|races?|racers?|saddles?|humps?|hair|loads?|dogs?|herds?|herders?|pens?|sheds?|folds?|stables?|barns?|skins?|hides?|horns?|bells?|cheese|milk|meat|stew|pies?|roast|wool|hounds?|boys?|girls?|lofts?|cotes?|farms?|farmers?|st(?:y|ies)|troughs?|heads?|tails?|feed|iron|burglars?|nip|inn|tavern|people|folk|eyes?|statues?|figurines?|masks?)\b|\s+o['’]|\s+on\s+(?:a|the|its)\s+(?:spit|platter)\b)"
COOKED = r"(?<!roast )(?<!roasted )(?<!suckling )(?<!stuffed )(?<!smoked )(?<!fried )(?<!grilled )(?<!boiled )(?<!dried )"  # "a roast pig" lies on the table


def named(words):
    """[(Kind, where its word begins, the word)], in the order in which they are said. "a sheep dog", "goat cheese" and "a sheep's skin" name none"""
    return sorted(((one, hit.start(), hit[0]) for one in KINDS.values() for hit in re.finditer(rf"(?<![\w'’-]){COOKED}(?:{one.words}){NO_ANIMAL}", str(words or ""), re.I)), key=lambda one: one[1])


def kind_of(words):
    """The Kind that somebody names, by the last word that is one: "a black sheep" -> Sheep. None if it is none of ours"""
    return hits[-1][0] if (hits := named(words)) else None


ONE_OF = {"ewes": "ewe", "rams": "ram", "lambs": "lamb", "goats": "goat", "kids": "kid", "pigeons": "pigeon", "doves": "dove", "pigs": "pig", "piglets": "piglet", "hogs": "hog", "sows": "sow", "swine": "pig", "cats": "cat", "kittens": "kitten", "scorpions": "scorpion", "camels": "camel", "dromedaries": "dromedary", "calves": "calf", "foals": "foal", "frogs": "frog", "bullfrogs": "bullfrog", "toads": "toad", "octopuses": "octopus", "octopi": "octopus", "squids": "squid", "krakens": "kraken"}


def wanted(words, there=()):
    """[(code, name)] of those that somebody names and that nobody has made yet, as make_monster takes them: "two black goats" -> ("black_goat", "Black Goat"). there: the names of all creatures there are"""
    out, there, known = {}, {name.lower() for name in there}, "|".join(sorted(map(re.escape, paintbox.known().colors), key=len, reverse=True))
    for kind, at, word in named(words):
        if re.search(r"\b(?<!\ba )(?<!\bthe )(?:(?:sell|trade|deal|buy|cook|roast|eat|serve|take|steal|kill|devour|slaughter|lose)(?:s|ing)?|sold|bought|ate|took|stole|stolen|taken|killed|lost)\s+(?:in\s+)?(?:(?!and\b|with\b|beside\b|near\b|next\b|to\b)[\w-]+,?\s+){0,3}$", words[:at], re.I):
            continue  # "a farmer who sells goats", "the wolf that takes a lamb every night": what lies on the counter or was eaten stands nowhere
        if word[0].isupper() and re.search(r"\b[A-Z][\w'’]*\s+$", words[:at]) or re.search(r"\b(?:heads?|face|form|shape|likeness|image|picture|painting|statues?|idols?|sign|taste|legs?|eyes?|arms?) of (?:an? |the |many )?(?:[\w-]+ )?$", words[:at], re.I):
            continue  # "the inn The Green Frog", and "an idol with the head of an octopus"
        size = rf"(?:(?:giant|{'|'.join(some for some, _ in kind.large)}),? )?" if kind.large else ""
        before = re.search(rf"(?<![\w-])({size}(?:(?:dark|light|pale) )?(?:{known}))\s+$", words[:at], re.I)
        noun = " ".join(ONE_OF.get(one, one) for one in word.lower().split())
        name = " ".join(filter(None, (before and before[1].lower().replace(",", ""), noun)))
        if name not in there:
            out[re.sub(r"\W+", "_", name)[:11].strip("_")] = name.title()
    return [*out.items()]


# ---- how it is built ----------------------------------------------------------------------------------------------
def skeleton(kind):
    """[Bone], the root first. They all stand straight, so a turn of one is a turn around the axes of the animal"""
    if kind.by:
        return kind.by.skeleton(kind)
    out, straight = [Bone("root", None, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))], (0.0, 0.0, 0.0, 1.0)
    where = {"root": (0.0, 0.0, 0.0)}

    def bone(name, above, at):
        above = next(b for b in out if b.name == above)
        out.append(Bone(name, above, tuple(a - b for a, b in zip(at, where[above.name])), straight))
        where[name] = at
    bone("rootdummy", "root", kind.body)
    bone("body", "rootdummy", kind.body)
    bone("neck", "body", kind.neck)
    bone("head", "neck", kind.head)
    bone("jaw", "head", tuple(a + b for a, b in zip(kind.head, (0, 0.03, -0.02))))
    for side, x in (("l", -1), ("r", 1)):
        bone(f"ear_{side}", "head", (kind.head[0] + x * kind.ear[0], kind.head[1] + kind.ear[1], kind.head[2] + kind.ear[2]))
        if kind.wings:
            bone(f"wing_{side}", "body", kind.wings[x > 0])
    bone("tail", "body", kind.tail)
    if kind.tip:
        bone("tail_end", "tail", kind.tip)
    for name, leg in kind.legs.items():
        x, y, z = leg.hip
        bone(f"{name}_upper", "body", leg.hip)
        bone(f"{name}_lower", f"{name}_upper", (x, y, z - leg.upper))
        bone(f"{name}_foot", f"{name}_lower", (x, y, z - leg.upper - leg.lower))
    bone("impact", "body", kind.body)  # where the game lets arrows and spells hit
    bone("handconjure", "body", kind.neck)
    bone("headconjure", "head", kind.head)
    return out


def along(b, at, profile, look, squash=1.0, sides=12, lean=0.0):
    """A body turned around the line to the front: [(radius, how far to the front)]. squash: its height for its width; lean: degrees its front end points up"""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    with b.put(at, axes=((-1, 0, 0), (0, -s, c), (0, c, s))):
        b.turned(profile, look, sides=sides, squash=squash)


def tube(b, path, look, sides=12, squash=1.0, fine=4):
    """A body along a line that bends softly: [(spot, radius)]. squash: its width for its height; fine: in how many steps it goes from one spot to the next"""
    spots, long = [p for p, _ in path], [0.0]
    for p, q in zip(spots, spots[1:]):
        long.append(long[-1] + math.dist(p, q))

    def at(far):
        n = max(0, min(len(spots) - 2, next((k for k in range(len(spots) - 1) if far <= long[k + 1]), len(spots) - 2)))
        t, a, c = (far - long[n]) / (long[n + 1] - long[n]), spots[n], spots[n + 1]
        before, after = spots[n - 1] if n else tuple(2 * x - y for x, y in zip(a, c)), spots[n + 2] if n + 2 < len(spots) else tuple(2 * y - x for x, y in zip(a, c))
        return tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(before, a, c, after))

    def to(x, y, z):
        here, ahead = at(z), at(z + 0.01)
        way = tuple((q - p) / 0.01 for p, q in zip(here, ahead))
        size = math.sqrt(sum(v * v for v in way)) or 1.0
        way = tuple(v / size for v in way)
        side = shapebox.cross(way, (0.0, 0.0, 1.0)) if abs(way[2]) < 0.98 else (1.0, 0.0, 0.0)
        size = math.sqrt(sum(v * v for v in side))
        side = tuple(v / size for v in side)
        up = shapebox.cross(side, way)
        return tuple(h - s * x * squash + u * y for h, s, u in zip(here, side, up))
    rows, many = [], fine * (len(spots) - 1)
    for n in range(many + 1):
        far = long[-1] * n / many
        k = max(0, min(len(spots) - 2, next((k for k in range(len(spots) - 1) if far <= long[k + 1]), len(spots) - 2)))
        rows.append((path[k][1] + (path[k + 1][1] - path[k][1]) * soft((far - long[k]) / (long[k + 1] - long[k])), far))
    rows = [(0.0, -0.6 * rows[0][0]), (0.72 * rows[0][0], -0.42 * rows[0][0]), *rows, (0.72 * rows[-1][0], long[-1] + 0.42 * rows[-1][0]), (0.0, long[-1] + 0.6 * rows[-1][0])]
    with b.bent(to):
        b.turned(rows, look, sides=sides)


def round_ends(radius, start, end, many=6):
    """The profile of an egg between two spots"""
    return [(radius * math.sin(math.pi * n / many) ** 0.75 if 0 < n < many else 0.0, start + (end - start) * (1 - math.cos(math.pi * n / many)) / 2) for n in range(many + 1)]


def bodies(kind, coat, face, horns, seed=3):
    """The Builder with all that one sees, each piece named after its bone"""
    wool, skin = shapebox.Look(paintbox.stuff(coat), unit=0.12), shapebox.Look(paintbox.stuff(face), unit=0.1)
    b, chance = shapebox.Builder(wool, skin, seed), random.Random(seed)
    {"Sheep": sheep, "Goat": goat, "Pig": pig, "Cat": cat, "Camel": camel, "Pigeon": pigeon, "Scorpion": crawlers.scorpion, "Frog": pond.frog, "Octopus": pond.octopus}[kind.name](b, kind, wool, skin, horns, chance)
    return b


def legs_of(b, kind, look, hoof, thick):
    for name, leg in kind.legs.items():
        x, y, z = leg.hip
        knee, foot = z - leg.upper, z - leg.upper - leg.lower
        with b.put(name=f"{name}_upper"):
            b.turned([(0.7 * thick, knee - 0.01), (0.85 * thick, knee + 0.25 * leg.upper), (1.5 * thick, z - 0.02), (0.9 * thick, z + 0.05)], look, (x, y, 0), sides=8)
        with b.put(name=f"{name}_lower"):
            b.ball(0.78 * thick, look, (x, y, knee), sides=8)
            b.turned([(0.62 * thick, foot), (0.55 * thick, foot + 0.4 * leg.lower), (0.72 * thick, knee)], look, (x, y, 0), sides=8)
        with b.put(name=f"{name}_foot"):
            b.ball(0.66 * thick, look, (x, y, foot), sides=8)
            for s in (-1, 1):  # a cloven hoof
                b.turned([(0.62 * thick, 0.0), (0.42 * thick, 0.8 * foot), (0.0, foot)], hoof, (x + s * 0.32 * thick, y + 0.012, 0), sides=7, low=hoof)


def face_of(b, kind, skin, long, wide, eyes, lean=-38):
    """The head of a grazer: from its poll down to its muzzle, with a jaw that moves"""
    x, y, z = kind.head
    with b.put(name="head"):
        along(b, (x, y, z), [(0.0, -0.06), (0.72 * wide, -0.045), (wide, 0.0), (0.92 * wide, 0.32 * long), (0.66 * wide, 0.72 * long), (0.6 * wide, 0.92 * long), (0.36 * wide, long), (0, long)], skin, 1.12, 10, lean)
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        spot = lambda front, up: (y + front * c - up * s, z + front * s + up * c)
        for side in (-1, 1):
            fy, fz = spot(0.2 * long, 0.42 * wide)
            b.ball(0.016, b.look(eyes), (x + side * 0.88 * wide, fy, fz), sides=8)
            b.ball(0.009, b.look("jet"), (x + side * (0.88 * wide + 0.0115), fy + 0.002, fz), tall=0.6, sides=6)
            ny, nz = spot(0.97 * long, 0.18 * wide)
            b.ball(0.007, b.look("jet"), (x + side * 0.26 * wide, ny, nz), sides=6)
    with b.put(name="jaw"):
        jy, jz = spot(0.42 * long, -0.62 * wide)
        along(b, (x, jy, jz), [(0.0, -0.09), (0.52 * wide, -0.05), (0.46 * wide, 0.3 * long), (0.3 * wide, 0.47 * long), (0.0, 0.49 * long)], skin, 0.75, 8, lean + 4)
    return spot


def ears(b, kind, skin, long):
    for side, s in (("l", -1), ("r", 1)):
        x, y, z = kind.head[0] + s * 0.055, kind.head[1] - 0.005, kind.head[2] + 0.045
        with b.put(name=f"ear_{side}"), b.put((x, y, z), axes=b.towards((s, -0.12, -0.12))):
            b.turned([(0.012, -0.01), (0.028, 0.35 * long), (0.024, 0.65 * long), (0.0, long)], skin, sides=8, squash=0.4)


def curl(b, look, start, side, turns, wide, thick, out):
    """The horn of a ram: it goes back, down and round, and gets thinner"""
    many, spots = round(10 * turns), []
    for n in range(many + 1):
        a, t = 2 * math.pi * turns * n / many, n / many
        r = wide * (1 - 0.45 * t)
        spots.append((start[0] + side * (out * math.sqrt(t) + 0.01), start[1] - r * math.sin(a), start[2] + r * math.cos(a) - wide))

    def thinner(*p):
        n = min(range(many + 1), key=lambda n: math.dist(p, spots[n]))
        return tuple(a + (c - a) * (1 - 0.8 * (n / many) ** 1.5) for a, c in zip(spots[n], p))
    with b.bent(thinner):
        b.rod(spots, thick, look, sides=7)


def sheep(b, kind, wool, skin, horns, chance):
    _, _, z = kind.body
    with b.put(name="body"), b.rough(0.012, 0.09, 4):  # a thick fleece, in tufts
        along(b, (0, 0, z + 0.07), round_ends(0.25, -0.45, 0.44, 10), wool, 1.0, 18)
        for n in range(90):
            y, a = -0.4 + 0.8 * ((n + 0.5) / 90), 2.39996 * n
            r = 0.212 * math.sqrt(max(0.05, 1 - (y / 0.46) ** 2))
            wide = chance.uniform(0.06, 0.085)
            with b.put((r * math.sin(a), y, z + 0.07 + r * math.cos(a)), axes=b.towards((math.sin(a), 1.6 * y, math.cos(a)))):
                b.turned([(wide, -0.01), (0.8 * wide, 0.55 * wide), (0.0, 0.8 * wide)], wool, sides=6)
    y, z = kind.neck[1:]
    with b.put(name="neck"), b.rough(0.012, 0.08, 6):
        up = math.degrees(math.atan2(kind.head[2] - z, kind.head[1] - y))
        long = math.dist(kind.head, kind.neck)
        along(b, (0, y, z), [(0.0, -0.14), (0.17, -0.07), (0.178, -0.02), (0.17, 0.05), (0.15, 0.3 * long), (0.128, 0.6 * long), (0.095, 1.02 * long), (0.0, 1.12 * long)], wool, 1.12, 12, up)
    spot = face_of(b, kind, skin, 0.25, 0.072, "amber")
    with b.put(name="head"), b.rough(0.008, 0.05, 2):  # wool between the ears
        py, pz = spot(-0.01, 0.06)
        for n in range(6):
            b.ball(0.036, wool, (0.03 * math.cos(n * 1.05), py + 0.03 * math.sin(n * 1.05), pz), sides=5)
    ears(b, kind, skin, 0.13)
    if horns:
        with b.put(name="head"):
            for s in (-1, 1):
                curl(b, b.look("dark beige bone"), (s * 0.05, kind.head[1] - 0.01, kind.head[2] + 0.085), s, 1.1, 0.088, 0.066, 0.085)
    with b.put(name="tail"), b.rough(0.006, 0.05, 1):
        _, y, z = kind.tail
        b.turned([(0.0, z - 0.2), (0.036, z - 0.17), (0.045, z - 0.06), (0.03, z + 0.03), (0.0, z + 0.05)], wool, (0, y - 0.02, 0), sides=8)
    legs_of(b, kind, skin, b.look("black leather"), 0.034)


def goat(b, kind, wool, skin, horns, chance):
    _, _, z = kind.body
    dark = b.look("dark brown wax") if "brown" in wool.stuff.name else skin
    with b.put(name="body"), b.rough(0.008, 0.12, 5):
        along(b, (0, 0, z + 0.05), [(0.0, -0.44), (0.1, -0.42), (0.165, -0.33), (0.185, -0.15), (0.2, 0.0), (0.185, 0.17), (0.165, 0.3), (0.1, 0.4), (0.0, 0.42)], wool, 1.16, 16)
        b.rod([(0, -0.38, z + 0.2), (0, -0.15, z + 0.265), (0, 0.15, z + 0.27), (0, 0.34, z + 0.22)], 0.05, dark, sides=6)  # the dark line on its back
    y, z = kind.neck[1:]
    up, long = math.degrees(math.atan2(kind.head[2] - z, kind.head[1] - y)), math.dist(kind.head, kind.neck)
    with b.put(name="neck"), b.rough(0.006, 0.1, 6):
        along(b, (0, y, z), [(0.0, -0.13), (0.13, -0.07), (0.135, -0.02), (0.122, 0.05), (0.1, 0.3 * long), (0.08, 0.6 * long), (0.066, long), (0.0, 1.1 * long)], wool, 1.25, 12, up)
    spot = face_of(b, kind, skin, 0.24, 0.062, "yellow amber")
    ears(b, kind, skin, 0.14)
    with b.put(name="head"):
        horn, (hy, hz) = b.look("dark bone"), spot(-0.02, 0.055)
        for s in (-1, 1):  # they go up and bend back
            path = [(s * (0.026 + 0.05 * t ** 1.3), hy - 0.19 * t ** 1.7, hz + (0.26 if horns else 0.17) * math.sin(1.75 * t)) for t in (n / 7 for n in range(8))]
            for n in range(7):
                b.rod(path[n:n + 2], 0.032 * (1 - 0.115 * n), horn, sides=7)
    with b.put(name="jaw"):  # its beard
        by, bz = spot(0.72 * 0.24, -0.075)
        for n in range(9):
            a = 2 * math.pi * n / 9
            b.cone((0.012 * math.cos(a), by + 0.02 * math.sin(a), bz + 0.02), (0.02 * math.cos(a), by - 0.02 + 0.015 * math.sin(a), bz - chance.uniform(0.09, 0.13)), 0.011, wool, sides=5)
    with b.put(name="tail"):
        _, y, z = kind.tail
        b.rod([(0, y, z), (0, y - 0.05, z + 0.05), (0, y - 0.07, z + 0.12)], 0.05, dark, sides=6)
        b.cone((0, y - 0.066, z + 0.1), (0, y - 0.06, z + 0.17), 0.026, dark, sides=6)
    legs_of(b, kind, skin, b.look("black leather"), 0.032)


def pig(b, kind, wool, skin, horns, chance):
    _, _, z = kind.body
    with b.put(name="body"), b.rough(0.006, 0.16, 4):  # long and round, with a belly that hangs
        along(b, (0, 0, z + 0.03), [(0.0, -0.55), (0.1, -0.535), (0.175, -0.47), (0.215, -0.34), (0.225, -0.15), (0.228, 0.03), (0.222, 0.2), (0.2, 0.33), (0.13, 0.42), (0.0, 0.45)], wool, 1.02, 18)
        along(b, (0, -0.03, z - 0.035), round_ends(0.19, -0.33, 0.32, 8), wool, 0.98, 14)
        for s in (-1, 1):  # its hams
            b.ball(0.15, wool, (s * 0.088, -0.33, z - 0.045), tall=1.1, sides=14)
            b.ball(0.13, wool, (s * 0.095, 0.25, z - 0.06), tall=1.1, sides=14)
    y, z = kind.neck[1:]
    up, long = math.degrees(math.atan2(kind.head[2] - z, kind.head[1] - y)), math.dist(kind.head, kind.neck)
    with b.put(name="neck"), b.rough(0.005, 0.12, 6):
        along(b, (0, y, z), [(0.0, -0.13), (0.17, -0.07), (0.195, -0.01), (0.187, 0.05), (0.165, 0.45 * long), (0.135, 0.85 * long), (0.1, 1.1 * long), (0.0, 1.22 * long)], wool, 1.06, 14, up)
    x, y, z = kind.head
    lean, long, wide = -24, 0.27, 0.112
    c, s_ = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    spot = lambda front, up: (y + front * c - up * s_, z + front * s_ + up * c)
    with b.put(name="head"):
        along(b, (x, y, z), [(0.0, -0.08), (0.8 * wide, -0.06), (wide, 0.0), (0.96 * wide, 0.06), (0.7 * wide, 0.13), (0.53 * wide, 0.19), (0.48 * wide, 0.245), (0.0, 0.25)], skin, 1.08, 12, lean)
        along(b, (x, *spot(0.24, 0.004)), [(0.0, -0.012), (0.056, -0.008), (0.062, 0.004), (0.058, 0.018), (0.0, 0.021)], b.look("pink wax") if "pink" in skin.stuff.name else skin, 0.86, 12, lean)  # its snout
        for s in (-1, 1):
            ny, nz = spot(0.2615, 0.006)
            b.ball(0.0105, b.look("jet"), (s * 0.022, ny, nz), tall=1.3, sides=6)
            fy, fz = spot(0.085, 0.066)
            b.ball(0.0135, b.look("dark brown wax"), (s * 0.077, fy, fz), sides=8)
            b.ball(0.0075, b.look("jet"), (s * 0.0865, fy + 0.004, fz + 0.001), sides=6)
    with b.put(name="jaw"):
        jy, jz = spot(0.09, -0.05)
        along(b, (x, jy, jz), [(0.0, -0.1), (0.075, -0.06), (0.066, 0.03), (0.043, 0.11), (0.034, 0.135), (0.0, 0.142)], skin, 0.72, 10, lean + 3)
    for side, s in (("l", -1), ("r", 1)):  # they stand up and lean to the front
        ey, ez = spot(0.0, 0.1)
        with b.put(name=f"ear_{side}"), b.put((s * 0.066, ey, ez), axes=b.towards((0.42 * s, 0.42, 0.72))):
            b.turned([(0.03, -0.03), (0.048, 0.02), (0.05, 0.06), (0.03, 0.105), (0.0, 0.14)], skin, sides=10, squash=0.26)
    with b.put(name="tail"):  # it curls
        _, y, z = kind.tail
        ring = [(0.03 * math.sin(a), y - 0.03 - 0.014 * a, z + 0.03 * math.cos(a) - 0.02) for a in (n * math.pi / 4 for n in range(12))]
        b.rod([(0, y + 0.03, z), *ring], 0.02, skin, sides=6)
    legs_of(b, kind, skin, b.look("dark gray leather"), 0.043)


def camel(b, kind, wool, skin, horns, chance):
    """horns: it carries bags"""
    _, _, z = kind.body
    shag, dark = b.look("tan wool") if "tan" in wool.stuff.name else wool, b.look("dark brown leather")
    with b.put(name="body"):
        with b.rough(0.012, 0.2, 5):
            along(b, (0, 0, z + 0.015), [(0.0, -0.83), (0.1, -0.815), (0.18, -0.74), (0.225, -0.6), (0.235, -0.42), (0.265, -0.15), (0.29, 0.12), (0.29, 0.32), (0.255, 0.5), (0.19, 0.64), (0.1, 0.72), (0.0, 0.74)], wool, 1.24, 24, 5)
            for s in (-1, 1):  # shoulders and haunches
                b.ball(0.19, wool, (s * 0.105, 0.4, z - 0.08), tall=1.75, sides=18)
                b.ball(0.2, wool, (s * 0.095, -0.5, z - 0.08), tall=1.75, sides=18)
            b.turned([(0.3, 0.0), (0.285, 0.12), (0.25, 0.22), (0.205, 0.32), (0.15, 0.42), (0.085, 0.49), (0.0, 0.52)], wool, (0, -0.1, z + 0.15), sides=20, squash=1.75)  # its hump
        with b.rough(0.02, 0.06, 7):  # longer hair on top of it
            b.turned([(0.15, 0.0), (0.142, 0.045), (0.115, 0.1), (0.07, 0.145), (0.0, 0.16)], shag, (0, -0.1, z + 0.525), sides=16, squash=1.75)
    y, z = kind.neck[1:]
    _, hy, hz = kind.head
    with b.put(name="neck"), b.rough(0.008, 0.12, 6):  # it hangs down from the breast and rises again
        tube(b, [((0, y - 0.18, z - 0.02), 0.2), ((0, y + 0.1, z - 0.09), 0.175), ((0, y + 0.36, z - 0.03), 0.135), ((0, y + 0.58, z + 0.2), 0.108), ((0, y + 0.71, z + 0.45), 0.095), ((0, hy - 0.02, hz - 0.03), 0.09)], wool, 14, 0.8)
        for n in range(16):  # long hair under it
            t = n / 15
            py, pz = y + 0.02 + 0.6 * t, z - 0.2 - 0.09 * math.sin(math.pi * min(1.0, 1.6 * t)) + 0.33 * t ** 2.4
            b.cone((chance.uniform(-0.03, 0.03), py, pz + 0.05), (chance.uniform(-0.05, 0.05), py - 0.01, pz - chance.uniform(0.05, 0.11)), 0.034, shag, sides=6)
    x, y, z = kind.head
    lean, long, wide = -16, 0.44, 0.098
    c, s_ = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    spot = lambda front, up: (y + front * c - up * s_, z + front * s_ + up * c)
    with b.put(name="head"):
        along(b, (x, y, z), [(0.0, -0.1), (0.07, -0.085), (wide, -0.02), (0.1, 0.05), (0.084, 0.15), (0.064, 0.25), (0.062, 0.33), (0.066, 0.385), (0.05, 0.43), (0.0, 0.445)], skin, 1.05, 14, lean)
        with b.rough(0.012, 0.05, 2):
            b.ball(0.07, shag, (0, *spot(-0.03, 0.07)), tall=0.8, sides=10)  # a tuft between the ears
        for s in (-1, 1):
            b.ball(0.034, skin, (s * 0.068, *spot(0.055, 0.052)), tall=0.8, sides=10)  # its brows
            b.ball(0.021, b.look("dark brown wax"), (s * 0.084, *spot(0.066, 0.036)), sides=8)
            b.ball(0.011, b.look("jet"), (s * 0.1, *spot(0.068, 0.036)), sides=6)
            b.ball(0.023, skin, (s * 0.083, *spot(0.063, 0.05)), tall=0.62, sides=8)  # a heavy lid
            b.ball(0.036, skin, (s * 0.027, *spot(0.405, -0.022)), tall=1.1, sides=10)  # the upper lip is split
            b.ball(0.012, b.look("jet"), (s * 0.034, *spot(0.405, 0.036)), tall=0.5, sides=6)
    with b.put(name="jaw"):
        jy, jz = spot(0.15, -0.066)
        along(b, (x, jy, jz), [(0.0, -0.15), (0.06, -0.1), (0.062, 0.0), (0.046, 0.13), (0.046, 0.21), (0.03, 0.255), (0.0, 0.265)], skin, 0.72, 10, lean + 3)
    for side, s in (("l", -1), ("r", 1)):
        with b.put(name=f"ear_{side}"), b.put((s * kind.ear[0], y + kind.ear[1], z + kind.ear[2]), axes=b.towards((0.75 * s, -0.2, 0.6))):
            b.turned([(0.018, -0.02), (0.032, 0.025), (0.028, 0.06), (0.0, 0.1)], skin, sides=8, squash=0.45)
    _, y, z = kind.tail
    with b.put(name="tail"):
        b.rod([(0, y + 0.03, z + 0.01), (0, y - 0.05, z - 0.06), (0, y - 0.075, z - 0.24), (0, y - 0.07, z - 0.42)], 0.046, wool, sides=7)
        for n in range(7):
            b.cone((0.012 * math.cos(n), y - 0.07 + 0.012 * math.sin(n), z - 0.38), (0.03 * math.cos(n), y - 0.07 + 0.03 * math.sin(n), z - 0.58), 0.02, shag, sides=5)
    for name, leg in kind.legs.items():
        x, y, z = leg.hip
        front, knee, foot = name[0] == "f", z - leg.upper, z - leg.upper - leg.lower
        with b.put(name=f"{name}_upper"):
            b.turned([(0.062, knee - 0.01), (0.062, knee + 0.1), (0.085 if front else 0.105, knee + 0.34), (0.12 if front else 0.155, z - 0.04), (0.09, z + 0.1), (0.0, z + 0.16)], wool, (x, y, 0), sides=12)
        with b.put(name=f"{name}_lower"):
            b.ball(0.072, skin, (x, y + (0.01 if front else -0.01), knee), tall=1.15, sides=10)
            b.turned([(0.046, foot - 0.01), (0.042, foot + 0.16), (0.048, foot + 0.36), (0.06, knee)], wool, (x, y, 0), sides=10)
            b.ball(0.054, wool, (x, y, foot), sides=9)
        with b.put(name=f"{name}_foot"):  # two broad toes on a soft sole
            for s in (-1, 1):
                b.turned([(0.05, 0.0), (0.062, 0.018), (0.054, 0.055), (0.03, foot + 0.02), (0.0, foot + 0.04)], skin, (x + s * 0.038, y + 0.03, 0), sides=10, low=dark, squash=1.45)
                b.ball(0.02, dark, (x + s * 0.042, y + 0.115, 0.022), tall=0.8, sides=7)
    if horns:
        packed(b, kind)


def draped(b, rows, look):
    """A cloth through rows of spots, which one sees from outside: it lies on something"""
    wide, high = sum(math.dist(p, q) for p, q in zip(rows[0], rows[0][1:])), sum(math.dist(p[0], q[0]) for p, q in zip(rows, rows[1:]))
    field, (many, long) = b.field(wide, high, look), (len(rows) - 1, len(rows[0]) - 1)

    def corner(i, k):
        way = shapebox.cross(shapebox.less(rows[min(i + 1, many)][k], rows[max(i - 1, 0)][k]), shapebox.less(rows[i][min(k + 1, long)], rows[i][max(k - 1, 0)]))
        size = math.sqrt(sum(v * v for v in way))
        return rows[i][k], tuple(v / size for v in way), (wide * k / long, high * i / many)
    for i in range(many):
        for k in range(long):
            b.quad(field, [corner(i, k), corner(i + 1, k), corner(i + 1, k + 1), corner(i, k + 1)])


def packed(b, kind):
    """What a camel of a caravan carries: a red blanket with a saddle frame around its hump, bags, a rolled carpet, a jug, and a halter"""
    _, _, z = kind.body
    red, gold, sack, rope, wood = b.look("red wool"), b.look("yellow wool"), b.look("beige linen"), b.look("brown wool"), b.look("oak")
    with b.put(name="body"):
        for a, c, look, more in ((-0.52, 0.36, red, 0.018), (-0.55, -0.5, gold, 0.024), (0.33, 0.38, gold, 0.024)):  # the blanket lies over its back, down both sides
            rows = [[((0.325 + more) * math.sin(math.radians(turn)), y, z + 0.01 + 0.052 * y + (0.375 + more) * math.cos(math.radians(turn))) for y in (a + (c - a) * n / 6 for n in range(7))] for turn in range(-104, 105, 13)]
            draped(b, rows, look)
        for s in (-1, 1):
            b.rod([(s * 0.4, -0.5, z + 0.18), (s * 0.4, 0.34, z + 0.2)], 0.05, wood, sides=7)  # the frame that the bags hang on
            for y in (-0.42, 0.27):
                b.rod([(s * 0.4, y, z + 0.2), (s * 0.29, y, z + 0.37), (0, y, z + 0.47)], 0.045, wood, sides=7)
            with b.rough(0.02, 0.16, 3):
                for y, large in ((-0.3, 1.0), (0.13, 0.92)):
                    b.ball(0.235 * large, sack, (s * 0.5, y, z - 0.06), tall=1.3, sides=14)
            for y in (-0.3, 0.13):
                b.rod([(s * 0.41, y, z + 0.21), (s * 0.5, y, z + 0.27), (s * 0.53, y, z + 0.2)], 0.022, rope, sides=5)
                b.rod([(s * (0.5 + 0.232 * math.cos(math.radians(v))), y, z - 0.06 + 0.3 * math.sin(math.radians(v))) for v in range(-80, 91, 17)], 0.02, rope, sides=5)
        b.turned([(0.0, -0.44), (0.085, -0.435), (0.088, 0.0), (0.085, 0.435), (0.0, 0.44)], b.look("dark red wool"), (0, -0.52, z + 0.44), turn=(0, 90, 0), sides=12)  # a carpet across its back
        for x in (-0.3, 0.3):
            b.turned([(0.093, x - 0.014), (0.093, x + 0.014)], rope, (0, -0.52, z + 0.44), turn=(0, 90, 0), sides=12)
        b.turned([(0.0, 0.0), (0.05, 0.005), (0.085, 0.09), (0.08, 0.16), (0.035, 0.22), (0.03, 0.26), (0.042, 0.275)], b.look("terracotta"), (0.46, 0.36, z - 0.02), sides=12)  # water
        b.rod([(0.4, 0.33, z + 0.2), (0.46, 0.36, z + 0.21)], 0.02, rope, sides=5)
        b.rod([(0.29 * math.sin(math.radians(v)), 0.36, z + 0.02 + 0.385 * math.cos(math.radians(v))) for v in range(-180, 181, 20)], 0.03, b.look("brown leather"), sides=5)
    _, y, z = kind.head
    c, s_ = math.cos(math.radians(-16)), math.sin(math.radians(-16))
    with b.put(name="head"):
        for front, r in ((0.27, 0.074), (0.0, 0.111)):
            b.rod([(r * math.sin(a), y + front * c - 1.12 * r * math.cos(a) * s_, z + front * s_ + 1.12 * r * math.cos(a) * c) for a in (2 * math.pi * n / 14 for n in range(15))], 0.017, b.look("red leather"), sides=5)
        for s in (-1, 1):
            b.rod([(s * 0.11, y, z), (s * 0.078, y + 0.27 * c, z + 0.27 * s_)], 0.015, b.look("red leather"), sides=5)
            b.ball(0.022, gold, (s * 0.112, y + 0.005, z - 0.03), tall=1.6, sides=7)


def cat(b, kind, wool, skin, horns, chance):
    """horns: the dark stripes of a tabby, or None. The skin is what is white on it: breast, paws and muzzle"""
    _, _, z = kind.body
    fur, white, pink = wool._replace(unit=0.3), skin._replace(unit=0.3), b.look("light pink wax")
    dark = horns and b.look(horns)
    slim = [(0.0, -0.186), (0.022, -0.184), (0.04, -0.172), (0.054, -0.142), (0.06, -0.09), (0.059, -0.02), (0.057, 0.05), (0.056, 0.105), (0.046, 0.142), (0.027, 0.165), (0.0, 0.172)]
    wide = lambda y: next(a[0] + (c[0] - a[0]) * (y - a[1]) / (c[1] - a[1]) for a, c in zip(slim, slim[1:]) if a[1] <= y <= c[1])
    with b.put(name="body"):
        along(b, (0, 0, z + 0.012), slim, fur, 1.16, 16)
        along(b, (0, 0.05, z - 0.018), round_ends(0.047, -0.12, 0.112, 8), white, 1.1, 14)  # its breast and belly
        for s in (-1, 1):
            b.ball(0.05, fur, (s * 0.027, -0.112, z - 0.016), tall=1.25, sides=16)
            b.ball(0.036, fur, (s * 0.031, 0.1, z - 0.012), tall=1.4, sides=14)
        for n in range(7) if dark else ():
            y, less = -0.14 + 0.04 * n, 0.97 if n % 2 else 1.0  # (every other one is short: it lies only on its back)
            along(b, (0, y, z + (0.0165 if n % 2 else 0.0135)), [(0.8 * wide(y), -0.0075), (wide(y) * 1.008 * less, -0.004), (wide(y) * 1.008 * less, 0.004), (0.8 * wide(y), 0.0075)], dark, 1.16, 16)
    y, z = kind.neck[1:]
    up, long = math.degrees(math.atan2(kind.head[2] - z, kind.head[1] - y)), math.dist(kind.head, kind.neck)
    with b.put(name="neck"):
        along(b, (0, y, z), [(0.0, -0.05), (0.044, -0.03), (0.047, 0.0), (0.042, 0.35 * long), (0.035, 0.8 * long), (0.03, 1.05 * long), (0.0, 1.2 * long)], fur, 1.05, 12, up)
        b.ball(0.036, white, (0, y + 0.034, z - 0.006), tall=1.35, sides=12)
    x, y, z = kind.head
    lean = -14
    c, s_ = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    spot = lambda front, up: (y + front * c - up * s_, z + front * s_ + up * c)
    with b.put(name="head"):
        along(b, (x, y, z), [(0.0, -0.047), (0.022, -0.043), (0.036, -0.03), (0.045, -0.01), (0.0465, 0.008), (0.042, 0.024), (0.032, 0.038), (0.018, 0.048), (0.0, 0.052)], fur, 0.92, 16, lean)
        along(b, (x, *spot(0.024, -0.012)), [(0.0, 0.0), (0.0225, 0.004), (0.0225, 0.019), (0.015, 0.031), (0.0, 0.035)], white, 0.74, 12, lean)
        ny, nz = spot(0.0595, -0.005)
        b.ball(0.0047, pink, (0, ny, nz), tall=0.8, sides=8)
        for s in (-1, 1):
            cy, cz = spot(0.046, -0.014)
            b.ball(0.0118, white, (s * 0.01, cy, cz), tall=0.85, sides=8)
            ey, ez = spot(0.032, 0.0095)
            b.ball(0.0115, b.look("yellow wax" if not dark else "light green wax"), (s * 0.0212, ey + 0.0025, ez), sides=14)
            b.ball(0.0052, b.look("jet"), (s * 0.0252, ey + 0.0108, ez + 0.0005), tall=1.7, sides=8)
            for k in (-1, 0, 1):  # whiskers
                wy, wz = spot(0.043, -0.011 + 0.0035 * k)
                b.rod([(s * 0.014, wy, wz), (s * 0.052, wy - 0.006, wz + 0.006 * k)], 0.0011, b.look("white wax"), sides=4)
        for k in (-1, 0, 1) if dark else ():  # three lines on its forehead
            (ay, az), (oy, oz) = spot(-0.012, 0.0425), spot(0.018, 0.035)
            b.rod([(k * 0.011, ay, az), (k * 0.008, oy, oz)], 0.0055, dark, sides=6)
    with b.put(name="jaw"):
        jy, jz = spot(0.02, -0.029)
        along(b, (x, jy, jz), [(0.0, -0.022), (0.02, -0.012), (0.0175, 0.01), (0.009, 0.026), (0.0, 0.03)], white, 0.5, 10, lean + 2)
    for side, s in (("l", -1), ("r", 1)):  # they stand up, and are pink inside
        ex, ey, ez = s * kind.ear[0], kind.head[1] + kind.ear[1], kind.head[2] + kind.ear[2]
        with b.put(name=f"ear_{side}"), b.put((ex - s * 0.002, ey, ez - 0.012), axes=b.towards((0.3 * s, 0.1, 1.0))):
            b.turned([(0.022, 0.0), (0.02, 0.015), (0.012, 0.037), (0.0, 0.055)], fur, sides=10, squash=0.45)
            b.turned([(0.0145, 0.002), (0.013, 0.015), (0.007, 0.033), (0.0, 0.044)], pink, (0, 0.0062, 0), sides=8, squash=0.4)
    _, y, z = kind.tail
    _, ty, tz = kind.tip
    with b.put(name="tail"):
        b.rod([(0, y + 0.02, z - 0.012), (0, y - 0.03, z + 0.006), (0, y - 0.08, z + 0.026), (0, ty, tz)], 0.027, fur, sides=8)
        b.ball(0.0135, fur, (0, ty, tz), sides=8)
        for a in (0.35, 0.75) if dark else ():
            b.ball(0.0148, dark, (0, y + (ty - y) * a, z + (tz - z) * a), tall=0.9, sides=8)
    with b.put(name="tail_end"):
        ends = [(0, ty, tz), (0, ty - 0.035, tz + 0.028), (0, ty - 0.058, tz + 0.066), (0, ty - 0.058, tz + 0.11)]
        b.rod(ends, 0.025, fur, sides=8)
        b.ball(0.0125, dark or fur, ends[-1], tall=1.3, sides=8)
        for at in ends[1:3] if dark else ():
            b.ball(0.014, dark, at, tall=0.8, sides=8)
    for name, leg in kind.legs.items():
        x, y, z = leg.hip
        knee, foot = z - leg.upper, z - leg.upper - leg.lower
        thick = 1.0 if name[0] == "f" else 1.3
        with b.put(name=f"{name}_upper"):
            b.turned([(0.0125, knee - 0.006), (0.0145 * thick, knee + 0.03), (0.021 * thick, z - 0.012), (0.012, z + 0.02)], fur, (x, y, 0), sides=9)
        with b.put(name=f"{name}_lower"):
            b.ball(0.0128, fur, (x, y, knee), sides=8)
            b.turned([(0.0098, foot), (0.0102, foot + 0.4 * leg.lower), (0.0122, knee)], fur, (x, y, 0), sides=9)
        with b.put(name=f"{name}_foot"):
            b.ball(0.0112, white, (x, y, foot), sides=8)
            for ahead in (0.004, 0.012) if name[0] == "f" else (-0.004, 0.006, 0.016):
                b.ball(0.0135, white, (x, y + ahead, 0.0095), tall=0.7, sides=10)


def pigeon(b, kind, wool, skin, horns, chance):
    _, y, z = kind.body
    wool = wool._replace(unit=0.45)  # feathers lie smooth
    dark, pink = wool if horns is False else b.look("dark gray wax"), b.look("dark red leather")
    with b.put(name="body"):
        along(b, (0, y, z), [(0.0, -0.105), (0.024, -0.095), (0.045, -0.06), (0.06, -0.01), (0.062, 0.035), (0.05, 0.072), (0.026, 0.094), (0.0, 0.1)], wool, 1.02, 14, 16)
    with b.put(name="tail"):
        for n in range(5):  # a fan of feathers
            with b.put(kind.tail, turn=(15, 0, (n - 2) * 7)):
                b.block(0.024, 0.12, 0.006, dark if n % 4 else wool, (0, -0.045, -0.002 * abs(n - 2)), edge=0.001)
    y, z = kind.neck[1:]
    up, long = math.degrees(math.atan2(kind.head[2] - z, kind.head[1] - y)), math.dist(kind.head, kind.neck)
    with b.put(name="neck"):  # it shines green and purple there
        along(b, (0, y, z), [(0.0, -0.045), (0.036, -0.022), (0.036, 0.0), (0.033, 0.2 * long), (0.029, 0.5 * long), (0.023, 0.9 * long), (0.0, 1.1 * long)], b.look("dark green silk") if horns is None else wool, 1.05, 12, up)
    x, y, z = kind.head
    with b.put(name="head"):
        along(b, (x, y, z), round_ends(0.0245, -0.025, 0.03, 8), wool, 1.0, 12, -6)
        b.cone((0, y + 0.024, z - 0.004), (0, y + 0.052, z - 0.012), 0.0075, b.look("black leather"), sides=6)
        b.ball(0.0065, b.look("white wax"), (0, y + 0.029, z + 0.003), sides=6)
        for s in (-1, 1):
            b.ball(0.0055, b.look("orange wax"), (s * 0.021, y + 0.009, z + 0.005), sides=7)
            b.ball(0.003, b.look("jet"), (s * 0.0252, y + 0.0095, z + 0.005), sides=6)
    for side, s in (("l", -1), ("r", 1)):  # folded, it lies along the body
        wx, wy, wz = kind.wings[s > 0]
        with b.put(name=f"wing_{side}"), b.put((wx, wy, wz), turn=(13, 0, s * 4)):
            outline = [(0.012, -0.03), (0.02, 0.0), (0.0, 0.02), (-0.06, 0.02), (-0.13, 0.006), (-0.205, -0.016), (-0.2, -0.026), (-0.12, -0.05), (-0.05, -0.062), (-0.005, -0.052)]
            b.plate(outline, 0.009, wool, turn=(0, 0, 90))
            for at in (-0.075, -0.105):  # two dark bands
                b.plate([(at - 0.008, -0.048), (at + 0.008, -0.052), (at + 0.006, 0.01), (at - 0.01, 0.008)], 0.0115, dark, turn=(0, 0, 90))
            b.plate([(-0.135, -0.04), (-0.13, -0.004), (-0.207, -0.0155), (-0.2025, -0.0265)], 0.0112, dark, turn=(0, 0, 90))
    for name, leg in kind.legs.items():
        x, y, z = leg.hip
        knee, foot = z - leg.upper, z - leg.upper - leg.lower
        with b.put(name=f"{name}_upper"):
            b.turned([(0.006, knee), (0.015, z - 0.01), (0.012, z + 0.02)], wool, (x, y, 0), sides=7)
        with b.put(name=f"{name}_lower"):
            b.rod([(x, y, knee), (x, y, foot)], 0.0085, pink, sides=6)
        with b.put(name=f"{name}_foot"):
            for a in (-28, 0, 28, 180):
                a, far = math.radians(a), 0.032 if a != 180 else 0.016
                b.rod([(x, y, foot), (x + 0.45 * far * math.sin(a), y + 0.45 * far * math.cos(a), 0.006), (x + far * math.sin(a), y + far * math.cos(a), 0.002)], 0.006, pink, sides=5)


# ---- how it moves -------------------------------------------------------------------------------------------------
def turned(x=0.0, y=0.0, z=0.0):
    """A quaternion from degrees around the axes of the animal: x > 0 lifts what is in front, y > 0 tilts it to its right, z > 0 turns it to its left"""
    out = (0.0, 0.0, 0.0, 1.0)
    for axis, angle in ((1, y), (0, x), (2, z)):
        half = math.radians(angle) / 2
        out = moves.product(tuple(math.sin(half) if n == axis else 0.0 for n in range(3)) + (math.cos(half),), out)
    return out


soft = lambda part: part * part * (3 - 2 * part)


def through(t, *keys):
    """A number that goes softly from one value to the next: (time, value), (time, value)"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, one), (c, two) in zip(keys, keys[1:]):
        if t <= c:
            return one + (two - one) * soft((t - a) / (c - a)) if c > a else two
    return keys[-1][1]


def bump(t, start, end, much=1.0):
    """Up and down again between two moments"""
    return much * math.sin(math.pi * (t - start) / (end - start)) if start < t < end else 0.0


class Pose:
    """How it stands at a moment. body: m to its right, to the front and up, and degrees; feet: how far each is from its place; lies: 0 stands, 1 lies on its side; knees: 1 has those behind up before it, as a cat that sits"""
    def __init__(self, **more):
        self.at, self.body, self.neck, self.head, self.jaw, self.tail, self.ears, self.wings, self.feet, self.lies, self.knees, self.tip = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0, (0.0, 0.0, 0.0), (0.0, 0.0), (0.0, 0.0), {}, 0.0, 0.0, (0.0, 0.0, 0.0)
        self.folds = (0.0, 0.0)
        for name, value in more.items():
            setattr(self, name, value)


def bent(kind, pose, much):
    """It bends down to eat: much 0 to 1"""
    sinks, body, neck, head = kind.low
    add = lambda values, x: (values[0] + x * much, *values[1:])
    pose.at = (pose.at[0], pose.at[1], pose.at[2] - sinks * much)
    pose.body, pose.neck, pose.head = add(pose.body, body), add(pose.neck, neck), add(pose.head, head)
    return pose


def seated(kind, pose, much=1.0):
    """It sits as a cat does: the feet before stay, those behind come under it, and the tail lies on the ground around it"""
    sinks, body, neck, head, under = kind.sits
    pose.at = (pose.at[0], pose.at[1] - 0.2 * under * much, pose.at[2] - sinks * much)
    pose.body, pose.neck, pose.head = (pose.body[0] + body * much, *pose.body[1:]), (pose.neck[0] + neck * much, *pose.neck[1:]), (pose.head[0] + head * much, *pose.head[1:])
    pose.tail = (pose.tail[0] - (body - 30) * much, pose.tail[1], pose.tail[2] + 30 * much)
    pose.knees = much
    pose.tip = (pose.tip[0] + 62 * much, pose.tip[1], pose.tip[2] + 60 * much)
    for name in kind.legs:
        x, y, z = pose.feet.get(name, (0.0, 0.0, 0.0))
        pose.feet[name] = (x, y + (under if name[0] == "b" else -0.35 * under) * much, z)
    return pose


def rested(kind, pose, front, behind):
    """It lies on its folded legs, as a camel does: front and behind go from 0 to 1. Its knees go down first"""
    sinks, = kind.rests
    pose.at = (pose.at[0], pose.at[1], pose.at[2] - sinks * (front + behind) / 2)
    pose.body = (pose.body[0] + math.degrees(math.atan2(sinks * (behind - front), 0.92)), *pose.body[1:])
    pose.neck = (pose.neck[0] - 1.25 * math.degrees(math.atan2(sinks * (behind - front), 0.92)), *pose.neck[1:])
    pose.folds = (front, behind)
    return pose


def turns_of(kind, pose):
    """({bone: quaternion}, where the body is) for a Pose"""
    lies, high = pose.lies, kind.body[2]
    at = (pose.at[0], pose.at[1], pose.at[2] + (kind.wide - high) * lies)
    whole = turned(pose.body[0], pose.body[1] + 88 * lies, pose.body[2])
    out = {"rootdummy": whole, "neck": turned(*pose.neck), "head": turned(*pose.head), "jaw": turned(*pose.jaw) if isinstance(pose.jaw, tuple) else turned(pose.jaw), "tail": turned(*pose.tail),
           "ear_l": turned(0, pose.ears[0], 0), "ear_r": turned(0, -pose.ears[1], 0), **({"tail_end": turned(*pose.tip)} if kind.tip else {})}
    if kind.wings:  # spread: turned flat, then out to the side. beat: up and down
        spread, beat = pose.wings
        for side, s in (("l", -1), ("r", 1)):
            out[f"wing_{side}"] = moves.product(turned(0, -s * beat, 0), moves.product(turned(0, 0, s * 82 * spread), turned(0, s * 90 * spread, 0)))
    where = tuple(a + c for a, c in zip(kind.body, at))
    for name, leg in kind.legs.items():
        foot = leg.hip[2] - leg.upper - leg.lower
        goal = tuple(a + c for a, c in zip((leg.hip[0], leg.hip[1], foot), pose.feet.get(name, (0.0, 0.0, 0.0))))
        goal = rotated(tuple(a - c for a, c in zip(goal, where)), moves.back(whole))  # as the body sees it
        x, y, z = (a - (h - c) for a, h, c in zip(goal, leg.hip, kind.body))
        down = math.hypot(x, z)
        far = min(max(math.hypot(y, down), 0.35 * (leg.upper + leg.lower)), 0.9995 * (leg.upper + leg.lower))
        corner = lambda a, c, d: math.acos(max(-1.0, min(1.0, (a * a + c * c - d * d) / (2 * a * c))))
        way = leg.way * (1 - 2 * pose.knees) if name[0] == "b" else leg.way
        first = math.degrees(math.atan2(y, down) + way * corner(leg.upper, far, leg.lower))
        second = -way * (180 - math.degrees(corner(leg.upper, leg.lower, far)))
        aside = math.degrees(math.asin(max(-1.0, min(1.0, -x / (down or 1)))))
        if lies:  # it lies with its legs stretched away from it, not all alike
            still = (leg.way * -14 + 9 * math.sin(7 * leg.begins + 1), leg.way * -22 * (0.6 + leg.begins))
            fold = 4 * lies * (1 - lies)  # half over, it has them under it
            first, second, aside = first + (still[0] - first) * lies + leg.way * 62 * fold, second + (still[1] - second) * lies - leg.way * 105 * fold, aside * (1 - lies)
        if fold := pose.folds[name[0] == "b"]:  # its knee lies before it, or behind it, and the rest goes back under it
            first, second = first + (leg.way * 84 - pose.body[0] - first) * fold, second + (leg.way * -170 - second) * fold
        out[f"{name}_upper"], out[f"{name}_lower"] = moves.product(turned(0, aside, 0), turned(first)), turned(second)
        out[f"{name}_foot"] = turned(-(first + second + pose.body[0]) * (1 - lies) + 18 * lies - 150 * fold * (leg.way > 0))
    return out, where


def thin(keys, near=0.0007):
    """The same movement with fewer keys: what lies between two others anyway is left out"""
    mix = moves.between if len(keys[0][1]) == 4 else moves.line
    kept, start = [keys[0]], 0
    while start < len(keys) - 1:
        end = start + 1
        while end + 1 < len(keys) and all(max(abs(a - c) for a, c in zip(mix(keys[start][1], keys[end + 1][1], (t - keys[start][0]) / (keys[end + 1][0] - keys[start][0])), value)) < near for t, value in keys[start + 1:end + 1]):
            end += 1
        kept.append(keys[end])
        start = end
    return kept if len(kept) > 2 or max(abs(a - c) for a, c in zip(kept[0][1], kept[-1][1])) > 1e-5 else kept[:1]


def acted(kind, name, long, pose, blend=0.25, events=(), frames=FRAMES, turns_of=turns_of):
    """The Move that a function of the time tells: pose(t) -> Pose"""
    many = max(2, math.ceil(long * frames) + 1)
    times, turns, places = [long * n / (many - 1) for n in range(many)], {}, []
    for t in times:
        these, where = turns_of(kind, pose(t))
        places.append((t, where))
        for bone, turn in these.items():
            keys = turns.setdefault(bone, [])
            keys.append((t, tuple(-v for v in turn) if keys and sum(a * c for a, c in zip(keys[-1][1], turn)) < 0 else turn))
    return Move(name, long, blend, {bone: thin(keys) for bone, keys in turns.items()}, {"rootdummy": thin(places)}, list(events))


def steps(kind, t, long, far, way=(0, 1), stays=0.64, lift=0.06, swift=False):
    """({leg: where its foot is}, [(when each comes down)]). far: how far it goes in one round; stays: how long a foot is on the ground"""
    feet, down = {}, []
    for name, leg in kind.legs.items():
        begins = leg.swift if swift else leg.begins
        part, half = (t / long - begins) % 1.0, far * stays / 2
        if part < stays:
            along_, up = half * (1 - 2 * part / stays), 0.0
        else:
            u = (part - stays) / (1 - stays)
            along_, up = half * (2 * soft(u) - 1), lift * math.sin(math.pi * u)
        feet[name] = (way[0] * along_, way[1] * along_, up)
        down.append(round(begins * long, 3))
    return feet, sorted(down)


def movements(kind):
    """[Move]: every one that the game calls for in a creature, about forty of them, from a dozen ways to move"""
    if kind.by:
        return kind.by.movements(kind)
    bird, tall, out = bool(kind.wings), kind.head[2], []
    give = 0.004 * kind.legs[next(iter(kind.legs))].hip[2] / 0.5  # its legs are never quite straight
    ear = lambda t, *when: tuple(sum(bump(t, a, a + 0.25, 28) for a in some) for some in (when[::2], when[1::2]))

    def stands(t, long=1.0, **more):
        breath = math.sin(2 * math.pi * t / long * max(1, round(long / 2.2)))
        return Pose(at=(0.0, 0.0, -give + 0.0022 * tall * breath), neck=(0.8 * breath, 0, 0), tail=(0, 0, 0), **more)

    def add(names, long, pose, blend=0.25, events=(), frames=FRAMES):
        out.extend(acted(kind, name, long, pose, blend, events, frames) for name in names.split())

    def eats(t):  # it grazes, looks up with a full mouth, and goes on
        pose = stands(t, 9.0, ears=ear(t, 1.2, 3.9, 6.6, 7.1), jaw=-7 * max(0.0, math.sin(2 * math.pi * 2.0 * t)) * (t < 8.3))
        down = through(t, (0.3, 0.0), (1.5, 1.0), (5.2, 1.0), (6.2, 0.0))
        bent(kind, pose, down)
        pluck = down * (bump(t % 0.9, 0.25, 0.7, 7) if t < 5.2 else 0)
        aside = down * through(t, (1.5, 0), (2.4, 11), (3.4, -9), (4.6, 6), (5.2, 0))
        look = through(t, (6.2, 0), (6.9, 24), (7.9, 24), (8.7, 0))
        pose.neck = (pose.neck[0] + 0.4 * pluck, 0, aside + 0.4 * look)
        pose.head = (pose.head[0] + pluck, 0, 0.6 * look)
        pose.tail = (0, 0, bump(t, 2.6, 2.9, 24) - bump(t, 2.9, 3.2, 24) + bump(t, 3.2, 3.5, 20))
        return pose

    def pecks(t):  # three crumbs, then it looks around
        pose = stands(t, 6.0)
        down = sum(bump(t, a, a + 0.42) ** 0.7 if a < t < a + 0.42 else 0 for a in (0.5, 0.95, 1.4, 3.6, 4.05))
        bent(kind, pose, down)
        look = through(t, (1.9, 0), (2.0, 42), (2.6, 42), (2.7, -38), (3.2, -38), (3.35, 0), (4.6, 0), (4.7, 30), (5.4, 30), (5.5, 0))
        pose.head = (pose.head[0], 0, look)
        return pose

    def washes(t):  # it sits, licks a paw, wipes its ear with it, and looks around
        pose = stands(t, 9.0, ears=ear(t, 5.4, 6.1, 7.0, 7.7))
        up = through(t, (0.4, 0), (0.9, 1), (3.9, 1), (4.4, 0))
        lick = up * max(0.0, math.sin(2 * math.pi * 1.6 * t)) * (t < 2.6)
        wipe = up * through(t, (2.6, 0), (2.9, 1), (3.2, 0.2), (3.5, 1), (3.8, 0))
        look = through(t, (4.8, 0), (5.3, 34), (6.2, 34), (6.7, -30), (7.6, -30), (8.3, 0))
        pose.feet = {"fr": (-0.03 * up, 0.05 * up, (0.115 + 0.02 * lick + 0.045 * wipe) * up)}
        pose.neck = (pose.neck[0] - 26 * up, 0, 0.4 * look)
        pose.head = (pose.head[0] - (12 + 7 * lick - 6 * wipe) * up, 14 * wipe, 0.6 * look - 6 * up)
        pose.jaw = -9 * lick
        pose.tip = (0, 0, 14 * math.sin(2 * math.pi * t / 3) * abs(math.sin(math.pi * t / 9)))
        return seated(kind, pose)

    def rests(t):  # it stands and chews, goes down on its knees, chews on, looks around and gets up
        turn = through(t, (2.0, 0), (3.0, 20), (4.4, 20), (5.2, 0), (12.5, 0), (13.6, -26), (15.8, -26), (16.8, 18), (18.6, 18), (19.6, 0))
        pose = stands(t, 26.0, ears=ear(t, 1.6, 3.3, 11.2, 14.4, 17.5, 20.1))
        chew = 2 * math.pi * 1.15 * t
        still = through(t, (0.0, 0.0), (0.6, 1.0), (6.2, 1.0), (6.8, 0.0), (10.2, 0.0), (10.9, 1.0), (13.2, 1.0), (13.6, 0.2), (14.4, 1.0), (21.4, 1.0), (22.0, 0.0))
        pose.jaw = (-3.5 * still * (1 + math.sin(chew)), 0, 5.5 * still * math.cos(chew))
        pose.neck, pose.head = (pose.neck[0], 0, 0.45 * turn), (pose.head[0], 0, 0.55 * turn)
        pose.tail = (0, 0, bump(t, 5.3, 5.7, 20) - bump(t, 5.7, 6.1, 20) + bump(t, 18.0, 18.4, 14))
        return rested(kind, pose, through(t, (6.6, 0), (8.6, 1), (22.3, 1), (24.4, 0)), through(t, (7.1, 0), (9.1, 1), (21.8, 1), (23.8, 0)))
    add("cpause1", 6.0 if bird else 26.0 if kind.rests else 9.0, pecks if bird else washes if kind.sits else rests if kind.rests else eats, 0.5)

    calm = lambda pose: seated(kind, pose) if kind.sits else pose

    def looks_to(side):
        return lambda t: calm(Pose(at=(0, 0, -give + 0.0022 * tall * math.sin(2 * math.pi * t / 1.4)), neck=(3, 0, side * through(t, (0, 0), (0.6, 22), (2.0, 22), (2.8, 0))), head=(0, 0, side * through(t, (0, 0), (0.5, 26), (2.1, 26), (2.8, 0))), ears=ear(t, 0.9, 1.5)))
    add("chturnl", 2.8, looks_to(1))
    add("chturnr", 2.8, looks_to(-1))
    alert = lambda t: Pose(at=(0, 0, -give + 0.003 * tall * math.sin(2 * math.pi * t / 1.2)), neck=(7, 0, 0), head=(-5, 0, 0), ears=ear(t, 0.5), wings=(0.0, 0.0))
    add("creadyr creadyl cconjure1 ccastoutlp cdisappearlp", 2.4, lambda t: alert(t % 1.2), 0.4)
    add("cgetmidlp", 0.1, lambda t: bent(kind, Pose(at=(0, 0, -give)), 0.9), 0.4)

    def walks(long, far, way=(0, 1), stays=0.64, lift=0.055):
        def pose(t):
            feet, _ = steps(kind, t, long, far, way, stays, lift * tall / 0.9)
            beat = 2 * math.pi * t / long
            if bird:  # its head waits, then darts forward, twice in a round
                nod = math.sin(2 * beat)
                return Pose(at=(0.004 * math.sin(beat), 0, -give), body=(1.5 * nod, 2.5 * math.sin(beat), 0), neck=(-13 * nod - 4, 0, 0), head=(12 * nod + 4, 0, 0), tail=(3 * nod, 0, 0), feet=feet)
            return Pose(at=(0.008 * math.sin(beat), 0, -give - 0.006 + 0.006 * math.cos(2 * beat)), body=(0.7 * math.sin(2 * beat), 1.3 * math.sin(beat), 1.2 * math.cos(beat)), neck=(-9 + 3.5 * math.cos(2 * beat), 0, -1.2 * math.cos(beat)),
                        head=(4 - 2 * math.cos(2 * beat), 0, 0), tail=(0, 0, 7 * math.sin(beat)), feet=feet)
        return pose
    long = 0.5 if bird else 0.62 if kind.sits else 1.3 if kind.rests else 1.0
    walked = [(t, "snd_footstep") for t in steps(kind, 0, long, 1)[1]]
    add("cwalk", long, walks(long, kind.step), 0.3, walked)
    add("ccwalkf", long, walks(long, 0.6 * kind.step), 0.25, walked)
    add("ccwalkb", long, walks(long, -0.6 * kind.step), 0.25, walked)
    add("ccwalkl", long, walks(long, 0.35 * kind.step, (-1, 0)), 0.25, walked)
    add("ccwalkr", long, walks(long, 0.35 * kind.step, (1, 0)), 0.25, walked)
    add("ccturnr", long, walks(long, 0.15 * kind.step, (1, 0)), 0.25, walked)

    def runs(t):
        long, much = 0.46, min(1.0, 1.9 * tall)  # (a cat springs less high than a sheep)
        feet, _ = steps(kind, t, long, kind.stride, (0, 1), 0.34, 0.13 * much, True)
        beat = 2 * math.pi * t / long
        return Pose(at=(0, 0, -give - (0.012 - 0.03 * math.sin(beat + 2.6)) * much), body=(6.5 * math.sin(beat + 0.7), 0, 0), neck=(-14 - 7 * math.sin(beat + 0.4), 0, 0), head=(10 - 3 * math.sin(beat), 0, 0), tail=(25 + 8 * math.sin(beat), 0, 0), ears=(-25, -25), feet=feet)

    def flutters(t):  # it flies up a little: who chases a pigeon knows that
        beat = 2 * math.pi * t / 0.23
        tucked = {name: (0, -0.03, 0.45 + 0.055) for name in kind.legs}
        return Pose(at=(0, 0, 0.45 + 0.022 * math.sin(beat + 1.6)), body=(14, 0, 0), neck=(-10, 0, 0), head=(-4, 0, 0), tail=(-8, 0, 0), wings=(1.0, 8 + 48 * math.sin(beat)), feet=tucked)
    add("crun", 0.46, flutters if bird else runs, 0.2, [] if bird else [(0.02, "snd_footstep"), (0.24, "snd_footstep")], FRAMES if bird else (4 if kind.sits else 2) * FRAMES)  # a swift leg between two far moments would dip into the ground

    def butts(t):  # back, head down, and forward. A bird pecks and beats its wings
        back = through(t, (0, 0), (0.32, -1), (0.5, 1), (0.62, 0.8), (1.0, 0))
        low = through(t, (0, 0), (0.3, 1), (0.62, 1), (1.0, 0))
        return Pose(at=(0, 0.13 * tall * back, -give - 0.035 * tall * low), body=(-5 * low, 0, 0), neck=((-52 if not bird else -30) * low - 8 * back, 0, 0), head=((-2 if not bird else 8) * low, 0, 0), ears=(-20 * low, -20 * low), wings=(low, 35 * math.sin(28 * t) * low))
    add("ca1slashl ca1slashr ca1stab ccloseh cclosel", 1.0, butts, 0.25, [(0.5, "hit")])
    add("creach", 1.0, lambda t: bent(kind, Pose(at=(0, 0, -give)), through(t, (0, 0), (0.45, 0.8), (0.6, 0.8), (1.0, 0))), 0.25, [(0.5, "hit")])
    add("cgetmid", 0.5, lambda t: bent(kind, Pose(at=(0, 0, -give)), 0.9 * through(t, (0, 0), (0.45, 1), (0.5, 1))), 0.25, [(0.45, "hit")])
    add("ccastout", 0.5, lambda t: Pose(at=(0, 0, -give), neck=(through(t, (0, 0), (0.3, 16), (0.5, 0)), 0, 0), jaw=through(t, (0, 0), (0.25, -18), (0.5, 0))), 0.25, [(0.45, "cast")])

    def calls(t):  # it lifts its head and bleats, twice
        cry = bump(t, 0.45, 1.05) + bump(t, 1.3, 2.0)
        return Pose(at=(0, 0, -give), body=(1.5 * cry, 0, 0), neck=(13 * through(t, (0, 0), (0.4, 1), (2.0, 1), (2.5, 0)), 0, 0), head=(6 * cry, 0, 0), jaw=-20 * cry * (0.8 + 0.2 * math.sin(50 * t)), ears=ear(t, 0.4, 0.4), wings=(0, 0))
    add("ctaunt cappear cdisappear", 2.5, calls)

    def shies(side):
        return lambda t: Pose(at=(side * 0.05 * tall * bump(t, 0, 0.33), -0.05 * tall * bump(t, 0, 0.33), -give - 0.02 * tall * bump(t, 0, 0.33)), body=(4 * bump(t, 0, 0.33), side * 5 * bump(t, 0, 0.33), 0), neck=(15 * bump(t, 0, 0.33), 0, side * 16 * bump(t, 0, 0.33)), ears=(-15, -15), wings=(0.7 * bump(t, 0, 0.33), 20))
    for name, side in (("cdamagel", 1), ("cdamager", -1), ("cdamages", 0)):
        add(name, 0.33, shies(side), 0.15)

    def hops(side):
        def pose(t):
            up, off = bump(t, 0.15, 0.6, 0.13 * tall), side * 0.16 * tall * through(t, (0.1, 0), (0.5, 1), (0.65, 1), (1.0, 0))
            return Pose(at=(off, -0.08 * tall * bump(t, 0.1, 0.9), -give + up - 0.03 * tall * (bump(t, 0, 0.17) + bump(t, 0.58, 0.85))), body=(3 * bump(t, 0.15, 0.6), side * 6 * bump(t, 0.1, 0.8), 0), neck=(6 * bump(t, 0, 0.9), 0, 0), wings=(bump(t, 0.1, 0.8), 40 * math.sin(26 * t)),
                        feet={name: (off if up or t > 0.6 else 0.0, 0.0, 0.75 * up) for name in kind.legs})
        return pose
    add("cdodgelr", 1.0, hops(1), 0.25, [(0.6, "snd_footstep")])
    add("cdodges", 1.0, hops(0), 0.25, [(0.6, "snd_footstep")])
    add("cparryl cparryr", 1.0, lambda t: Pose(at=(0, -0.03 * tall * bump(t, 0.1, 0.9), -give), neck=(-26 * bump(t, 0.05, 0.95), 0, 0), head=(-6 * bump(t, 0.05, 0.95), 0, 0), ears=(-20, -20)))

    down = lambda lies, t=0.0, slack=0.0: Pose(lies=lies, at=(0, 0, -give * (1 - lies)), neck=(-22 * lies, 0, slack), head=(12 * lies, 0, 0), jaw=-6 * lies, wings=(0.0, 4 * lies))

    def folded(front, behind=None, flat=0.0, t=0.0):
        """It lies on its folded legs with its head up; flat: with its neck along the ground. The game has one movement for "dead" and "asleep" (cdead), and so a camel looks right as either"""
        behind = front if behind is None else behind
        both, breath = (front + behind) / 2, 2 * math.pi * t
        pose = rested(kind, Pose(neck=((46 + 1.5 * math.sin(breath)) * both * (1 - flat) + LOW[0] * flat, 0, 0), head=(-30 * both * (1 - flat) + LOW[1] * flat, 0, 0)), front, behind)
        pose.at = (0, 0, pose.at[2] + 0.004 * tall * math.sin(breath) - give * (1 - both))
        return pose

    def falls(t):  # its legs give way, and it goes over
        if kind.rests:
            return folded(through(t, (0.05, 0), (0.6, 1)), through(t, (0.25, 0), (0.75, 1)))
        pose = down(through(t, (0.18, 0.0), (0.72, 1.0)))
        pose.at = (0.0, 0.0, pose.at[2] - 0.1 * tall * bump(t, 0.0, 0.7))
        pose.neck = (pose.neck[0] + 14 * bump(t, 0.0, 0.7), 0, 0)
        return pose
    add("ckdbck", 1.0, falls, 0.15, [(0.66, "snd_hitground")])

    def breathes(t):
        if kind.rests:
            return folded(1.0, t=t)
        pose = down(1.0)
        pose.neck = (pose.neck[0] + 5 * math.sin(2 * math.pi * t), 0, 0)
        pose.at = (0, 0, 0.004 * tall * math.sin(2 * math.pi * t))
        return pose
    add("ckdbckps", 1.0, breathes, 0.4)

    def flinches(t):
        if kind.rests:
            pose = folded(1.0)
            pose.neck = (pose.neck[0] - 14 * bump(t, 0, 0.6), 0, 0)
            return pose
        pose = down(1.0)
        pose.neck = (pose.neck[0] + 12 * bump(t, 0, 0.6), 0, 0)
        return pose
    add("ckdbckdmg", 1.0, flinches, 0.12)

    def dies(t):  # a last breath, then the head sinks
        if kind.rests:
            return folded(1.0, flat=through(t, (0.15, 0), (0.85, 1)))
        pose = down(1.0)
        pose.neck = (pose.neck[0] + 10 * bump(t, 0, 0.7) - 6 * through(t, (0.4, 0), (0.95, 1)), 0, 0)
        return pose
    add("ckdbckdie", 1.0, dies, 0.25)

    def dead(t):
        if kind.rests:
            return folded(1.0, flat=1.0)
        pose = down(1.0)
        pose.neck = (pose.neck[0] - 6, 0, 0)
        return pose
    add("cdead", 1.0, dead, 0.25)
    add("cguptokdb", 1.0, (lambda t: folded(1.0, flat=through(t, (0, 0.6), (0.8, 0)))) if kind.rests else lambda t: down(through(t, (0, 0.85), (0.8, 1.0))), 0.25)

    def rises(t):
        if kind.rests:
            return folded(through(t, (0.3, 1), (0.95, 0)), through(t, (0.05, 1), (0.7, 0)))
        pose = down(through(t, (0.05, 1.0), (0.75, 0.0)))
        pose.at = (0, 0, pose.at[2] - 0.12 * tall * bump(t, 0.35, 1.0))
        return pose
    add("cgustandb", 1.0, rises, 0.2, [(0.4, "snd_footstep"), (0.7, "snd_footstep")])
    add("cspasm", 0.8, lambda t: Pose(at=(0.008 * tall * math.sin(2 * math.pi * 5 * t), 0, -give - 0.02 * tall), body=(0, 3 * math.sin(2 * math.pi * 5 * t), 0), neck=(6 * math.sin(2 * math.pi * 2.5 * t), 0, 12 * math.sin(2 * math.pi * 5 * t)), wings=(0.4, 25 * math.sin(2 * math.pi * 5 * t))), 0.2)
    return out


# ---- the animal ---------------------------------------------------------------------------------------------------
class Animal(NamedTuple):
    kind: Kind
    bones: list
    parts: list     # as it looks to +y, each corner tied to one bone
    moves: list
    size: float


def colored(kind, words):
    """(its coat, its face, whether it has large horns or shines), from words such as "a black sheep" """
    colors = sorted(paintbox.known().colors, key=len, reverse=True)
    words = re.sub(r"\b(?:ginger|marmalade|red)(?=[\w\s,-]*\b(?:cats?|kittens?)\b)", "orange", words, flags=re.I)  # no cat is red
    said = next((hit[1].lower() for hit in [re.search(rf"\b((?:(?:dark|light|pale) )?(?:{'|'.join(map(re.escape, colors))}))\b(?=[\w\s,-]*\b(?:{kind.words})\b)", words, re.I)] if hit), "")
    dove = kind.name == "Pigeon" and re.search(r"\bdoves?\b", words, re.I)
    stuff = kind.coat.split()[-1]  # what is called wax has a fine even grain, as short hair and feathers have from some way off
    coat = f"{said} {stuff}" if said else "white wax" if dove else kind.coat
    face = {"Sheep": "beige wax" if "white" in coat else "dark brown wax", "Goat": f"dark {said or 'brown'} wax" if said in ("", "brown", "gray", "red") else coat}.get(kind.name, coat)
    if kind.name == "Sheep" and re.search(r"\bblack[- ]?(?:faced|heads?|faces?)\b", words, re.I):
        coat, face = "white wool", "black wax"
    if kind.name == "Cat":  # (its fur, what is white on it, its stripes)
        striped = not said or said == "orange" or re.search(r"\b(?:tabby|striped|stripy|tiger)\b", words, re.I)
        fur = {"": "dark tan wax", "orange": "orange wax"}.get(said, coat)
        return fur, "white wax" if striped or re.search(r"\bwhite (?:paws|feet|breast|chest|socks)\b", words, re.I) else fur, ("dark orange wax" if said == "orange" else f"dark {said or 'brown'} wax" if said not in ("black", "white") else "gray wax") if striped else None
    if kind.name == "Camel":
        return coat, coat, bool(re.search(r"\b(?:pack|baggage|caravan)[ -]camels?\b|\b(?:bags?|loaded|laden|packed|burdens?|goods|luggage|packs|wares|bales)\b", words, re.I))
    if kind.name == "Scorpion":  # (its shell, its legs)
        return f"{said or 'brown'} wax", {"": "dark tan wax", "brown": "dark tan wax", "black": "dark gray wax"}.get(said, f"{'dark ' if ' ' not in said else ''}{said} wax"), None
    if kind.name == "Frog":  # (its back, its belly, whether it is a toad with its warts)
        toad = bool(re.search(r"\btoads?\b", words, re.I))
        return f"{said or ('dark tan' if toad else 'olive green' if 'olive green' in paintbox.known().colors else 'green')} wax", "beige wax", toad
    if kind.name == "Octopus":
        return f"{said or 'dark red'} wax", "pink wax" if said in ("", "red", "dark red", "pink") else "beige wax", None
    if kind.name == "Pigeon":
        return coat, face, None if "gray" in coat else False
    return coat, face, bool(re.search(r"\brams?\b|\bbilly\b|\b(?:big|large|long|curled|mighty) horns?\b", words, re.I))


def animal(kind, words="", size=1.0, code="animal"):
    """The Animal that these words ask for"""
    if re.search(rf"\b(?:{kind.young})\b|\b(?:young|baby|small|little)\s+(?:{kind.words})\b", words, re.I):
        size *= kind.small
    if kind.large and (hit := re.search("|".join(rf"\b(?P<n{n}>{said})\b" for n, (said, _) in enumerate(kind.large)), words, re.I)):
        size *= kind.large[int(hit.lastgroup[1:])][1]
    look = colored(kind, words)
    if kind.name == "Camel" and look[2]:
        kind = kind._replace(wide=0.62)  # it falls onto its bags
    parts = shapebox.finished(bodies(kind, *look), code, most=512, alive=True)
    way = tuple(a - b for a, b in zip(kind.head, kind.neck))
    long = sum(v * v for v in way)
    for part in parts:
        part.links = kind.by and kind.by.tied(part) or [{part.name: 1.0}] * len(part.spots)
        if part.name == "neck":  # it bends as skin does: what is in the breast stays with the body
            far = [soft(min(max(sum((a - b) * v for a, b, v in zip(spot, kind.neck, way)) / long / 0.75 + 0.15, 0.0), 1.0)) for spot in part.spots]
            part.links = [{"body": 1 - much, "neck": much} if 0.02 < much < 0.98 else {"neck" if much > 0.5 else "body": 1.0} for much in far]
    return Animal(kind, skeleton(kind), parts, movements(kind), size)


LONG = ("PERSPACE", "CREPERSPACE", "HEIGHT", "HITDIST", "PREFATCKDIST", "WALKDIST", "RUNDIST")  # what is less for a lamb


def made(code, title, kind, words, size=1.0, about=None, cells=None, tables=None, sounds=None, was=None, face=b""):
    """An animal of ours for a hak -> ({file: bytes}, [what to say], [parts], its portrait, a picture of how it moves), as monsters.monster gives a creature on the bones of one of the game"""
    code = modelbox.short(code, 11)
    if not 0.2 <= size <= 5:
        raise ValueError("size is 0.2 to 5: how many times as large as it is by itself")
    one = animal(kind, words, size, code)
    root, size = one.bones[0].name, one.size
    for part in one.parts:
        part.links = [{code if name == root else name: much for name, much in links.items()} for links in part.links]
    grown = [part.moved(lambda spot: tuple(v * size for v in spot)) for part in modelbox.together(one.parts)]
    pictures, files = modelbox.pictures(grown, code)
    nodes = [f"node dummy {bone.name}\n  parent {code if bone.above.name == root else bone.above.name}\n  position " + " ".join(f"{v * size:.5f}" for v in bone.here) + "\n  orientation 0 0 0 0\nendnode" for bone in one.bones[1:]]
    for n, (part, picture) in enumerate(zip(grown, pictures)):
        nodes += monsters.flesh(part, n, picture, code, one.bones, size)
    files[f"{code}.mdl"] = modelbox.model(code, nodes, over="NULL", scale=size, moves=[moves.as_text(move, one.bones, code, size) for move in one.moves])
    table, portrait = tables("appearance"), tables("portraits")
    own = {"WALKDIST": kind.step, "RUNDIST": kind.stride, **kind.cells}
    own |= {column: f"{own[column] * size:.3f}" for column in LONG}
    number = modelbox.put_row(table, "RACE", code, {**own, "LABEL": title.replace('"', "'").replace(" ", "_"), "STRING_REF": None, "NAME": code, "RACE": code, "ENVMAP": None, "PORTRAIT": f"po_{code}_", **(cells or {})})
    files["appearance.2da"] = table.data()
    was = was if was and int(was.get("Appearance_Type", -1)) == number else None
    head = [spot for part in grown for spot, links in zip(part.spots, part.links) if any(name in ("head", "jaw") for name in links)]
    shown, painting = monsters.portraits(code, [part.moved(FACING, FACING) for part in grown], [FACING(spot) for spot in head])
    said = []
    if was and (theirs := monsters.painted(face)):
        shown, painting = {}, theirs
        said.append("Its portrait stays: somebody gave it one of its own.")
    files |= shown
    face_row = modelbox.put_row(portrait, "BaseResRef", f"{code}_", {"BaseResRef": f"{code}_", "Sex": 4, "Race": 2, "Plot": 0})
    files["portraits.2da"] = portrait.data()
    label, looks = table.column("LABEL"), skeletons.blueprints()
    beasts = lambda race: (one for one in looks.values() if modelbox.field(modelbox.original_blueprint(f"{one}.utc"), "Race")[0] == race)
    plain = next((one for look, one in looks.items() if look < number and (table.rows[look][label] or "").lower() == kind.like.lower()), None) or next(beasts(kind.race), None) or next(beasts(ANIMAL), None) or [*looks.values()][0]
    values = {"Appearance_Type": number, "Race": kind.race, **({} if was else {"PortraitId": face_row})}
    if sounds:
        voice, values["SoundSetFile"], told = gamesounds.of_creature(code, title, plain, dict(sounds), size, tables("soundset"))
        files |= voice
        said.append(told)
    elif not was:
        values["SoundSetFile"] = SILENT
    files[f"{code}.utc"] = modelbox.blueprint("utc", code, title, values, plain, "FirstName", about, was, {"LastName": CExoLocString(0xFFFFFFFF, {})})
    tall = max(spot[2] for part in grown for spot in part.spots)
    said = [f"The game has no {kind.name.lower()}, so this is one of our own, {tall:.2f} m tall: its body, its {len(one.bones)} bones and all its {len(one.moves)} movements were made for it. It {kind.eats}, looks around, {kind.walks}, "
            f"{'flutters up when it flees' if kind.wings else kind.does or 'runs, butts'}, falls and dies.",
            f"appearance.2da row {number}. Blueprint {code}: " + ("all but its look and its name stays as it was" if was else f"{'an animal' if kind.race == ANIMAL else 'a vermin'} with the abilities and hit points of {plain}") + ". Change them with edit_blueprint.",
            *said, *([] if sounds or was else ["It makes no sound so far: sounds={\"hello\": \"baa.wav\"} gives it some."])]
    film = moves.film(one.parts, one.bones, {move.name: move for move in one.moves if move.name in ("cpause1", "cwalk", "crun", "ckdbck")}, {code: root}, FACING) if not bench.hurried() else None
    return files, said, [part.moved(FACING, FACING) for part in grown], painting, film
