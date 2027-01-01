"""Who comes: "bandits", "two archers", "undead", "a boss" -> creatures that there are in the game, the haks or the module, as many as were said, and as strong as the level asks. Nothing here knows
a creature by heart: the names and folders of the palette decide. Library "encounters"."""
import collections
import difflib
import functools
import math
import re
from typing import NamedTuple

import ambushes
import fights
import naming
import yardstick
from yardstick import CHIEFS, steps


class Foe(NamedTuple):
    code: str
    name: str
    cr: float
    looks: int      # a row of appearance.2da: an encounter keeps it
    fights: bool    # it attacks players by itself


class Band(NamedTuple):
    group: ambushes.Group
    some: tuple     # ((Foe, how many), ...)
    boss: bool = False

    @property
    def many(self):
        return sum(many for _, many in self.some)


# Words that are nobody's name -> what to look for: a folder of the palette (>), words of a name, or several names (|), of which the level decides
FAMILIES = {"undead": ">Undead", "animal": ">Animals", "beast": ">Animals", "insect": ">Insects", "bug": ">Insects", "vermin": ">Insects", "demon": ">Fiendish", "devil": ">Fiendish", "fiend": ">Fiendish", "imp": ">Imps",
            "celestial": ">Celestial", "angel": ">Celestial", "elemental": ">Elementals", "giant": ">Giant", "dragon": ">Dragons", "construct": ">Constructs", "fey": ">Fey", "fairy": ">Fey", "bird": ">Birds", "cat": ">Feline",
            "lycanthrope": ">Shapechangers", "werebeast": ">Shapechangers", "shapeshifter": ">Shapechangers", "dog": ">Canine", "bear": ">Bear", "ogre": ">Ogres", "troll": ">Trolls", "beetle": ">Beetles", "spider": ">Spiders",
            "lizardman": "lizardfolk", "ratman": "wererat", "ghost": ">Wraith", "spirit": ">Wraith", "phantom": ">Wraith", "slime": "ooze", "snake": "cobra", "serpent": "cobra", "merfolk": "sahuagin", "merman": "sahuagin",
            "robber": "bandit", "thief": "bandit", "highwayman": "bandit", "brigand": "bandit", "outlaw": "bandit", "raider": "bandit", "marauder": "bandit", "mugger": "bandit", "thug": "bandit", "pirate": "bandit",
            "criminal": "bandit", "rogue": "bandit", "cultist": "cult member", "fanatic": "cult member", "soldier": "guard", "watchman": "guard", "guardsman": "guard", "golem": "golem",
            **dict.fromkeys(("statue", "idol", "sculpture", "effigy"), "|gargoyle|stone golem"), **dict.fromkeys(("armor", "armour"), "|helmed horror|battle horror")}  # what has come to life
PEOPLES = {"dark elf": "drow", "gray dwarf": "duergar", "grey dwarf": "duergar", "deep gnome": "svirfneblin", "fish man": "sahuagin", "wild animal": "animal"}
ROLES = {"archer": r"archer|ranger|hunter", "bowman": "archer|ranger", "arrow": "archer|ranger", "crossbowman": "archer", "mage": "mage|wizard|sorcerer|shaman", "wizard": "wizard|mage|sorcerer", "sorcerer": "sorcerer|mage|wizard",
         "witch": "hag|mage|shaman", "cleric": "cleric|priest(?:ess)?|shaman|healer", "priest": "priest(?:ess)?|cleric|shaman", "shaman": "shaman|cleric|priest(?:ess)?", "healer": "healer|cleric|priest(?:ess)?|shaman",
         "warrior": "warrior|elite|champion|fighter|militia|berserker", "fighter": "fighter|warrior|elite|champion|militia", "berserker": "berserker|warrior", "assassin": "assassin|rogue", "scout": "rogue|footpad|scout",
         "champion": "champion|hero|elite", "elite": "elite|champion|hero", "necromancer": "necromancer|mage|wizard|sorcerer|cleric", "warlock": "warlock|sorcerer|mage|wizard", "spellcaster": "mage|wizard|sorcerer|cleric|shaman|priest(?:ess)?",
         "caster": "mage|wizard|sorcerer|cleric|shaman|priest(?:ess)?", "summoner": "summoner|mage|wizard|sorcerer", "witch doctor": "shaman|cleric", "illusionist": "mage|wizard|sorcerer", "knight": "knight|champion|elite|warrior"}
ARMED = dict.fromkeys(("archer", "bowman", "arrow"), " with a short bow and arrows") | {"crossbowman": " with a light crossbow and bolts"}  # make_person gives what the words name, not what a calling needs. A goblin is too small for a longbow
WILD = {"Aberrations", "Animals", "Constructs", "Dragons", "Elementals", "Insects", "Magical Beasts", "Miscellaneous", "Planar", "Shapechangers"}  # folders of those who have no calling: a mage beside wolves is somebody else
ANYBODY = {"enemy", "monster", "creature", "foe", "mob", "somebody", "someone", "something", "attacker", "opponent", "baddie", "hostile", "minion"}
SINGLE = {"mice": "mouse", "geese": "goose", "oxen": "ox", "children": "child"}
USUAL, WITHOUT = 4, 3  # how many come if nobody says so, and for which level if nobody says that either and nobody fights there yet
KINDS = 3   # different ones in a group
TOO_MUCH = 4  # above a fair fight: more is no fight any more


def together(crs):
    """How strong all of them are at once, in steps"""
    return yardstick.at_once(map(steps, crs)) if crs else 0


def single(word):
    return SINGLE.get(word) or naming.singular(word)


class Folk:
    """All who can be called: the palette of the game, of the haks and of the module"""
    def __init__(self, files, haks, yard, rows=None):
        self.kind, self.fights, self.rate = fights.Kind(files, haks, yard, rows), yardstick.hostile(files), yardstick.rated(files, yard)
        self.names = [(row, set(re.findall(r"[\w'-]+", row["path"][-1].lower()))) for row in self.kind.rows]

    @functools.cache
    def foe(self, code):
        row, fields = self.kind.of[code], self.kind.fields(code) or {}
        return Foe(row["resref"], row["path"][-1], yardstick.challenge(float(row["cr"]), fields, self.rate), int(fields.get("Appearance_Type", 0)), bool(fields) and self.fights(int(fields.get("FactionID", 1))))

    def known(self, word):
        """The word as it stands in names, or as the tables above have it"""
        return next((one for one in (word, single(word)) if one in FAMILIES or one in ROLES or one in ANYBODY or any(one in names for _, names in self.names)), "")

    def folder(self, name):
        return [row for row, _ in self.names if name in row["path"][:-1] and "," not in row["path"][-1]]  # "Masterius, the Lich King" is somebody, and no kind

    def called(self, words):
        """Those with all these words in the name, from the folder that has most of them: three werecats are called Bandit, too. Whoever is called just so in the module goes before all"""
        hits = [row for row, names in self.names if set(words) <= names]
        if own := [row for row in hits if row["tab"] != "Standard" and " ".join(words) == row["path"][-1].lower()]:
            return own
        if not hits:
            return []
        most = collections.Counter(tuple(row["path"][:-1]) for row in hits).most_common(1)[0][0]
        return [row for row in hits if tuple(row["path"][:-1]) == most]

    def meant(self, said, before=()):
        """What somebody calls them -> (all who can be meant, [the words nobody knows]). before: who was spoken of before, for "two archers" are of the same people"""
        given, words, left = re.findall(r"[\w'-]+", said.lower()), [], []
        for n, pair in enumerate(zip(given, given[1:])):  # "dark elves"
            if name := PEOPLES.get(f"{pair[0]} {single(pair[1])}"):
                given[n:n + 2] = [name]
                break
        for word in given:
            (words if (its := self.known(word)) else left).append(its or word)
        if not words or given[-1] in left:  # nobody knows the word that says what they are: "a giant kraken" is no giant
            return [], given
        role = next((word for word in words if word in ROLES), "")
        if exact := self.called(words):
            if not (role and before and len(words) == 1):  # "two archers" after bandits are no satyrs
                return exact, left
        others = [word for word in words if word != role]
        if role:
            does = lambda rows: [row for row in rows if re.search(rf"\b(?:{ROLES[role]})\b", row["path"][-1], re.I) and "," not in row["path"][-1]]
            some = does(self.people(others) if others else before or self.called(["bandit"]))
            if not some and before and not others:
                if all("Undead" in row["path"] for row in before):  # "zombies and a necromancer": a mage of the undead, for no zombie is one
                    some = does(row for row in self.kind.rows if "Undead" in row["path"])
                elif all(WILD & {*row["path"]} for row in before):
                    some = does(self.called(["bandit"]))
            if some:
                first = next(one for one in ROLES[role].split("|") if any(re.search(rf"\b(?:{one})\b", row["path"][-1], re.I) for row in some))
                return [row for row in some if re.search(rf"\b(?:{first})\b", row["path"][-1], re.I)], left
            if others or before:
                return (self.people(others) if others else [*before]), [*left, role]
        if len(others) > 1 and CHIEFS.fullmatch(others[-1]) and (some := self.people(others[:-1])):  # "a skeleton king"
            return [row for row in some if CHIEFS.search(row["path"][-1])] or some, left
        if "undead" in others[:-1]:  # "undead pirates"
            return self.people(["undead"]), [*left, *(word for word in others if word != "undead")]
        while others:  # "frost zombies": zombies, for the last word is what they are
            if some := self.people(others):
                return some, left
            left, others = [*left, others[0]], others[1:]
        return [], left

    def people(self, words):
        """All of a people or sort: those called so, or those of a family"""
        if some := self.called(words):
            return some
        its = FAMILIES.get(words[-1], "")
        if not its:
            return []
        if its.startswith("|"):
            return [row for name in its[1:].split("|") for row in self.called(name.split()) if row["path"][-1].lower() == name]
        rows = self.folder(its[1:]) if its.startswith(">") else self.called(its.split())
        return [row for row in rows if set(words[:-1]) <= set(re.findall(r"[\w'-]+", row["path"][-1].lower()))]

    def near(self, said, most=5):
        """Names that look like it, for somebody who is not known"""
        names = {row["path"][-1].lower(): row["path"][-1] for row, _ in self.names}
        return [names[one] for one in difflib.get_close_matches(said.lower(), names, most, 0.7)]


def chosen(some, many, aim, plain=""):
    """-> ((Foe, how many), ...): so many of them whose strength together comes nearest to aim, up to three different ones. aim None: the plain ones, as somebody would say it"""
    some = sorted([foe for foe in some if foe.fights] or some, key=lambda foe: (foe.cr, foe.name, foe.code))
    some = [foe for foe in some if not CHIEFS.search(foe.name)] or some
    if aim is None:
        named = [foe for foe in some if foe.name.lower() == single(plain.lower())] or some
        same = [foe for foe in named if (foe.name, foe.cr) == (named[0].name, named[0].cr)][:min(KINDS, many)]
        return tuple((foe, many // len(same) + (n < many % len(same))) for n, foe in enumerate(same))
    each = aim - 2 * math.log2(many)
    some.sort(key=lambda foe: (round(abs(steps(foe.cr) - each), 2), foe.name, foe.code))
    far = lambda crowd: abs(together([foe.cr for foe, many in crowd.items() for _ in range(many)]) - aim)
    crowd = {some[0]: many}
    for foe in some[1:]:
        if len(crowd) < min(KINDS, many) and foe.name not in [one.name for one in crowd]:  # somebody else for a third of them, as long as the fight stays as hard
            for few in range(max(1, many // 3), 0, -1):
                other = crowd | {foe: few, some[0]: crowd[some[0]] - few}
                if other[some[0]] > 0 and far(other) <= max(1.0, far(crowd)):
                    crowd = other
                    break
    return tuple(crowd.items())


def chief(some, aim, most):
    """The one who leads them: nearest to aim, never above most. -> (Foe or None, the leader who would be too strong or None)"""
    some = [foe for foe in some if foe.fights] or some
    led = [foe for foe in some if CHIEFS.search(foe.name)]
    nearest = lambda foes: min(foes, key=lambda foe: (abs(steps(foe.cr) - aim), foe.name, foe.code), default=None)
    one = nearest([foe for foe in led if steps(foe.cr) <= most])
    return one or nearest([foe for foe in some if steps(foe.cr) <= most]), None if one else min(led, key=lambda foe: foe.cr, default=None)


def at_once(groups):
    """The groups in heaps: those of one heap come at the same time"""
    out = []
    for n, group in enumerate(groups):
        if n and not group.when:
            out[-1].append(n)
        else:
            out.append([n])
    return out


def aims(said, fair, many):
    """How strong each group shall be, together with those who come at the same time. Whoever has to stand several waves without a rest gets weaker ones"""
    heaps = at_once(said.groups)
    plain = [heap for heap in heaps if not all(said.groups[n].boss for n in heap)]
    out = {}
    for at, heap in enumerate(plain):
        share = at / (len(plain) - 1) if len(plain) > 1 else 0
        goal = fair + said.shift - 2 * any(said.groups[n].boss for n in heap) + (-2 + 3 * share if said.stronger and len(plain) > 1 else 2 if said.stronger else -1 if len(plain) > 1 else 0)
        each = goal - 2 * math.log2(sum(many[n] for n in heap if not said.groups[n].boss) if not said.every else said.most or sum(many[n] for n in heap) * 4)
        out |= {n: each + 2 * math.log2(many[n]) for n in heap}
    return out


def gather(said, folk, level=0, around=()):
    """-> ([Band], [what has to be told]). level: of the players, 0 if nobody knows. around: the rows of those who fight in that area already"""
    told, before, rows, fair, people = [], [], [], yardstick.Yard.fair(level or WITHOUT, said.party), ""
    for group in said.groups:
        its, left = folk.meant(group.who, before) if group.who else ([], [])
        if group.who and not its and set(left) and {single(word) for word in left} <= ANYBODY:
            group, left = group._replace(who=""), []
        if group.who and not its:
            if group.maybe:
                told.append(f"Not understood: \"with {group.who}\".")
                rows.append(None)
                continue
            near = folk.near(group.who)
            raise ValueError(f"Nobody in this module, its haks or the game is called \"{group.who}\"{f'. Names like it: {', '.join(near)}' if near else ''}. find_blueprints shows who there is; make_monster and make_person make somebody "
                             "new, then say it again with that name. Nothing was changed.")
        if left and left[-1] in ROLES:
            who = f"{people} {group.who}" if people and len(group.who.split()) == 1 else group.who  # "four goblins, two archers"
            one = " ".join((*who.lower().split()[:-1], single(who.lower().split()[-1])))
            told.append(f"Nobody among them is called {left[-1]}: ordinary ones come instead. For real ones: make_person(who=\"{yardstick.an(one)}{ARMED.get(left[-1], '')}\"), then here \"make them {who}\".")
        elif left:
            told.append(f"Not understood: {', '.join(left)}, in \"{group.who}\".")
        its = its or before or [*around]
        if not its:
            raise ValueError("Say who comes: goblins, bandits, undead, two ogres. Nobody fights in this area yet, so there is nobody to take more of. Nothing was changed.")
        if group.who and single(group.who.lower().split()[-1]) not in ROLES:
            people = single(group.who.lower().split()[-1])
        before = its
        rows.append(its)
    groups = [group for group, its in zip(said.groups, rows) if its]
    rows, said = [its for its in rows if its], said._replace(groups=tuple(groups))
    alone = lambda group: group.boss or group.who and not said.most and single(group.who.split()[-1].lower()) == group.who.split()[-1].lower() and single(group.who.split()[-1].lower() + "s") == group.who.split()[-1].lower() \
        and group.who.split()[-1].lower() not in ("undead", "drow", "duergar", "merfolk", "lizardfolk", "cavalry")
    many = [group.many or (1 if alone(group) or said.every else USUAL) for group in groups]
    free = [n for n, group in enumerate(groups) if not group.many and many[n] == USUAL and not group.boss] if level or said.shift else []
    some, more = crowds(said, folk, rows, many, level, fair)
    off = lambda bands: abs(hard(bands, said.party) - max(1, (level or WITHOUT) + said.shift))
    for few in (3, 5, 2, 6, 7, 8) if free else ():  # nobody said how many: as many as the level can stand
        if off(some) <= 1:
            break
        other = crowds(said, folk, rows, [few if n in free else one for n, one in enumerate(many)], level, fair)
        some, more = other if off(other[0]) < off(some) else (some, more)
    bands, told = some, told + more
    if not level and any(len(its) > 12 for its in rows):
        told.append(f"Nobody said for which level, and nobody fights there yet: they are chosen for level {WITHOUT}. Say \"for level 5\" for others.")
    return bands, told


def crowds(said, folk, rows, many, level, fair):
    """Who comes in each group, if so many come -> ([Band], [what has to be told])"""
    told, bands, groups, goals = [], [], said.groups, aims(said, fair, many)
    for n, (group, its) in enumerate(zip(groups, rows)):
        some = [folk.foe(row["resref"].lower()) for row in its]
        family = len({foe.name for foe in some}) > 12
        if group.boss:
            crowd = [[foe.cr for at in heap if at < len(bands) and not bands[at].boss for foe, k in bands[at].some for _ in range(k)] for heap in at_once(groups)]  # two from the front and two from behind are four
            base = fair + said.shift if level else max([together(crs) for crs in crowd if crs] or [fair])
            alone_then = all(groups[at].boss for at in next(heap for heap in at_once(groups) if n in heap))
            one, wild = chief(some, base + 2 * alone_then, base + TOO_MUCH - (not alone_then))
            if not one:
                one = min(some, key=lambda foe: foe.cr)
            if wild and wild != one:
                told.append(f"{wild.name} would lead them, but has a challenge of {wild.cr:g}: too strong{f' for level {level}' if level else ' beside the others'}. {one.name} ({one.cr:g}) comes instead. make_person makes a leader that fits.")
            bands.append(Band(group, ((one, many[n]),), True))
            continue
        others = {code for at, those in enumerate(rows) if at != n and groups[at].who and len(those) < len(its) for code in (row["resref"].lower() for row in those)}  # "four bandits, two archers": no archers among the four
        some = [foe for foe in some if foe.code.lower() not in others] or some
        bands.append(Band(group, chosen(some, many[n], goals[n] if level or family or said.shift or said.stronger and len(groups) > 1 else None, group.who)))
    return bands, told


def strength(bands, full=0):
    """The hardest that comes at once, in steps. full: so many are there after a while, if they come again and again"""
    most = max(together([foe.cr for n in heap for foe, many in bands[n].some for _ in range(many)]) for heap in at_once([band.group for band in bands]))
    return most + 2 * math.log2(max(1.0, full / sum(band.many for band in bands)))


def hard(bands, party=yardstick.PARTY, full=0):
    """The level for which that is a fair fight"""
    return yardstick.Yard.meant_for(strength(bands, full), party)
