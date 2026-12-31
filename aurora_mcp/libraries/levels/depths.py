"""What a wish says of the way through a place: its entrance, who waits at the end of it, that it gets harder the deeper one goes, and where one may rest. For demands.HEARS and demands.CHECKS. How deep
something lies, the engine's ways.py tells: first by the areas on the way there, then by the meters on foot. It reads the files of the module or of a preview"""
import re

import demands
import plans
import snares
import ways
import yardstick
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

ENTRANCE = re.compile(r"\b(?:the|an?|its|one)\s+(?:(?:main|old|only|hidden|narrow|wide)\s+)?(?:entrance|way in)\b(?!\s+(?:hall|room|door)|['’])", re.I)
AT_PLACE = re.compile(r"\b(?:at|near|by|before|to|from|around|behind|beside|in front of|on|guards?|watch(?:es)?|through)\s+$", re.I)  # "guards at the entrance" are asked for, and not the entrance
END = re.compile(r"\b(?:at|near) the (?:very |far )?(?:end|bottom|back)\b(?: of (?:it|the (?:mine|caves?|caverns?|dungeon|crypt|tunnels?|tomb|sewers?|place)))?(?!\s+of\b)|\bdeepest (?:down|inside|of all)\b", re.I)
LAST = re.compile(r"\bthe (?:last|deepest)(?: (?:one|group|of them))?(?=\s+(?:with|has|is led by)\b)", re.I)
HARDER = re.compile(rf"\b(?:the\s+)?(?:deeper|farther|further)\b(?:(?! dark)[^.;,])*,?(?:[^.;,])*\b(?:the\s+)?{snares.WORSE}\b|\b(?:the\s+)?{snares.WORSE}(?:\s+(?:the|as|when|one|you|they|we|goes?|go|get))*\s+(?:deeper|farther|further)\b(?:\s+(?:one|you|they|we)\s+(?:goes?|gets?))?(?:\s+(?:in|down))?", re.I)
REST = re.compile(r"\b(?:where\s+)?(?:one|you|we|they|(?:the )?(?:players?|party|heroes))\s+(?:can|may|could)\s+(?P<no>not\s+|never\s+)?rest\b", re.I)
SAFE = 7.0  # meters from an entrance, as snares.py keeps them free
DEEP = 0.6  # of the way to the farthest corner


def hears(wish, so_far=()):
    out, (folk, things) = [], (sorted((one for one in so_far if one.kind == kind and one.many), key=lambda one: one.start) for kind in ("person", "thing"))
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk") and not (END.fullmatch(one.words) or LAST.match(f"{one.words} with"))]  # what was heard here the first time doesn't count
    free = lambda start, end: all(end <= a or start >= b for a, b in taken)

    def sentence(at):
        begin = max((hit.end() for hit in re.finditer(r"[.;!?\n]", wish[:at])), default=0)
        stop = re.search(r"[.;!?\n]", wish[at:])
        return begin, at + stop.start() if stop else len(wish)

    def about(start, end):
        """Whom it says that of: "at the end an ogre", or "an ogre at the end" """
        begin, till = sentence(start)
        after = next((one for one in folk if end <= one.start < till and re.fullmatch(r"[\s,]*(?:(?:with|has|is led by|there is|is|are|waits?|sits?|stands?|lives?)\s+)*", wish[end:one.start], re.I)), None)
        return after or next((one for one in reversed(folk) if begin <= one.start and one.end <= start), None)

    def lies(start, end):
        """The same of a thing, only right beside these words: "an altar at the end", "a treasure chamber at the end with a chest" """
        till = lambda one: max((other.end for other in things if other.about == one.words and re.match(r"of\b", other.words) and one.end < other.start < one.end + 3), default=one.end)  # "a statue of a lion"
        return next((one for one in things if not one.about and (re.fullmatch(r"\s+(?:(?:with|has|there is|is|are|stands?|lies?|hangs?)\s+)*", wish[end:one.start], re.I)
                     or re.fullmatch(r"\s+(?:(?:that|which|is|are|stands?|lies?|hangs?)\s+)*", wish[till(one):start], re.I))), None)

    for said in (END, LAST):
        for hit in said.finditer(wish):
            if free(*hit.span()) and (one := about(*hit.span())):
                who = demands.the_one(one.words)
                out.append(Demand(hit[0], "doing", 1, one.words, hit.start(), how=f'make_person(area="AREA", who="{who} stands in the last chamber")'))
            elif said is END and free(*hit.span()) and (one := lies(*hit.span())):
                out.append(Demand(hit[0], "way", 1, one.words, hit.start()))
    for hit in ENTRANCE.finditer(wish):
        if free(*hit.span()) and not AT_PLACE.search(wish[:hit.start()]):
            out.append(Demand(hit[0], "way", start=hit.start()))
    for said in (HARDER, snares.WAY_IN):
        for hit in said.finditer(wish):
            begin, till = sentence(hit.start())
            whole = wish[begin:till].strip()
            if free(*hit.span()) and re.search(r"\btraps?\b", whole, re.I):
                call = 'grade(area="AREA", what="{}")'.format(whole.replace('"', "'"))
                more = "\n" + 'grade(area="AREA", what="fit the traps") for each area, with a higher level the deeper it lies' if said is HARDER else ""
                out.append(Demand(hit[0], "trap", start=hit.start(), how=call + more))
    out += [Demand(hit[0], "area", 0 if hit["no"] else 1, start=hit.start()) for hit in REST.finditer(wish) if free(*hit.span())]
    return out


KNOWN = {}  # the ways through an area as its files were: to walk through it takes a moment, and one wish asks several times


def ways_in(area, files, plan):
    key = area, *(files.get(name) for name in (f"{area}.are", f"{area}.git", "module.ifo"))
    if key not in KNOWN:
        if len(KNOWN) > 16:
            KNOWN.clear()
        root = demands.opened(files[f"{area}.git"])
        try:
            ground = plan.ground(area)
        except Exception:  # a tileset or walk map that isn't there: then a way is straight
            ground = None
        KNOWN[key] = ways.Ways(ground, ways.entrances(root, area, files, plan.entry))
    return KNOWN[key]


class Depth:
    """How deep things lie in these areas"""
    def __init__(self, files, areas):
        self.files, self.areas = files, [area for area in areas if f"{area}.git" in files and f"{area}.are" in files]
        self.plan, self.before = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()), ways.before(files)

    def of(self, area, entry):
        """(the areas before it, the meters in its own)"""
        return self.before.get(area, len(self.before)), ways_in(area, self.files, self.plan).meters(*yardstick.spot(entry))

    def all(self, *kinds):
        return [(self.of(area, one), area, one) for area in self.areas for kind in kinds for one in demands.opened(self.files[f"{area}.git"]).get(kind) or ()]

    def last(self):
        """(the areas before the deepest one, the meters to its farthest corner)"""
        area = max(self.areas, key=lambda area: self.before.get(area, len(self.before)))
        far = ways_in(area, self.files, self.plan).far
        return self.before.get(area, len(self.before)), max(far.values()) if far else max((at[1] for at, where, _ in self.all("Creature List", "Placeable List", "Door List") if where == area), default=0)


def traps_checked(demand, depth):
    traps = [(at, one) for at, _, one in depth.all("TriggerList", "Door List", "Placeable List") if snares.is_trap(one)]
    if not traps:
        return MISSING, "there is no trap yet"
    if snares.WAY_IN.fullmatch(demand.words):
        close = sum(at[1] < SAFE for at, _ in traps)
        return (WRONG, f"{close} lie less than {SAFE:g} m from an entrance") if close else (THERE, "")
    if len(traps) < 2:
        return MISSING, "there is only one trap"
    yard = yardstick.Yard(depth.plan.haks())
    hard = [(at, (yard.level_of_trap(trap), trap.harm)) for at, one in traps for trap in [yard.traps[int(one.get("TrapType", 0))]]]
    pairs = [(a, b) if a[0] < b[0] else (b, a) for n, a in enumerate(hard) for b in hard[:n] if a[0] != b[0]]
    right, wrong = sum(near[1] < far[1] for near, far in pairs), sum(near[1] > far[1] for near, far in pairs)
    return (THERE, "") if right > 4 * wrong else (WRONG, "all of them are equally hard" if not right and not wrong else f"of two traps the deeper one is the harder one in {right} of {right + wrong} cases")


def person_checked(demand, depth):
    those = [(area, one) for area, one in demands.meant(demand.about, depth.files, depth.areas) if "FirstName" in one or demand.kind == "way"]
    if not those:
        return MISSING, "nobody is there who could wait there" if demand.kind == "doing" else f"there is not {demand.about} yet"
    deepest = max(depth.of(area, one) for area, one in those)
    if LAST.fullmatch(demand.words):  # of all who fight there
        others = [at for at, _, one in depth.all("Creature List") if not any(one is mine for _, mine in those)]
        if not others:
            return MISSING, "nobody else is there"
        return (THERE, "") if sum(at > (deepest[0], deepest[1] + 8) for at in others) * 4 <= len(others) else (WRONG, "most of the others stand deeper inside")
    level, far = depth.last()
    if deepest[0] < level:
        return WRONG, "it goes deeper than that"
    return (THERE, "") if far and deepest[1] >= DEEP * far else (WRONG, f"only {deepest[1]:.0f} of {far:.0f} m from the entrance")


def checks(demand, files, areas):
    mine = {"trap": lambda: HARDER.fullmatch(demand.words) or snares.WAY_IN.fullmatch(demand.words), "doing": lambda: demand.about and (END.fullmatch(demand.words) or LAST.match(f"{demand.words} with")),
            "way": lambda: ENTRANCE.fullmatch(demand.words) or demand.about and END.fullmatch(demand.words), "area": lambda: REST.fullmatch(demand.words)}.get(demand.kind)
    if not mine or not mine():
        return None
    depth = Depth(files, areas)
    if not depth.areas:
        return MISSING, "there is no area yet"
    if demand.kind == "trap":
        return traps_checked(demand, depth)
    if demand.about:
        return person_checked(demand, depth)
    if demand.kind == "area":
        may = any(not int(demands.opened(files[f"{area}.are"]).get("NoRest") or 0) for area in depth.areas)
        return (THERE, "") if may == bool(demand.many) else (WRONG, "nobody may rest in these areas" if demand.many else "one may rest there")
    first = min(depth.areas, key=lambda area: depth.before.get(area, len(depth.before)))
    return (THERE, "") if ways.entrances(demands.opened(files[f"{first}.git"]), first, files, depth.plan.entry) else (MISSING, "no way leads into it")
