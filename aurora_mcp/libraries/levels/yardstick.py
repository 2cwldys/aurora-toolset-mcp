"""What fits a level: how dear a find may be, how strong a fight, how bad a trap, how hard a lock. All of it is read from the tables and scripts of the game or of the module's haks, never guessed here
where a table knows it. The rest of the library measures with it. Library "levels"."""
import functools
import math
import re
from typing import NamedTuple

from nwn import gff

import filenames
import hakbox
import roomsense
import store
import takeover
from module_check import load_gff
from terrain import TILE, found_file

HIGHEST = 40
# "level 5 and 3 traps" is no level 3
A_LEVEL = re.compile(r"\b(?:level|lvl|lv)s?\.?\s*(\d+)(?:\s*(?:to|-|or|and)\s*(?:(?:level|lvl|lv)s?\.?\s*)?(\d+)(?!\d|\s+(?!(?:for|and|but|or|with|in|on|at|party|parties|characters?|players?|people|adventurers?|heroes)\b)[a-z]))?|"
                     r"\b(\d+)(?:st|nd|rd|th)[ -]?level", re.I)


def levels_in(text):
    """The levels that somebody names: "level 3 to 8" -> (3, 8)"""
    return tuple(int(n) for hit in A_LEVEL.finditer(text) for n in hit.groups() if n)


PARTY = 4
TREASURE = re.compile(r"(?:nw|x0|x2)_o2_(?!sec|cor|dtw|zom)\w+", re.I)  # the game's own scripts that fill a container
OURS = "AU_LEVEL"  # a variable on all that this library made, with its level: so it knows later what somebody made by hand
STRENGTHS = {"minor": 1, "average": 6, "strong": 11, "deadly": 16, "epic": 21}  # for a trap whose script rolls no dice for harm: gas, tangles


class Trap(NamedTuple):
    row: int
    name: str      # "fire"
    strength: str  # "minor"
    harm: float    # on average, or 0 if it does something else
    find: int      # the DC to notice it
    undo: int


class Foe(NamedTuple):
    name: str
    cr: float
    where: tuple
    many: int = 1


class Yard:
    def __init__(self, haks=(), get=None):
        """get(name) -> the bytes of a file of the haks or the game, or None"""
        self.haks = tuple(haks)
        self.get = get or self.found

    def found(self, name):
        try:
            return found_file(name, self.haks)[0]
        except ValueError:
            return None

    @functools.cached_property
    def tables(self):
        return functools.cache(lambda name: hakbox.Table(data) if (data := self.get(f"{name}.2da")) else None)

    def cells(self, table, *columns):
        """Those columns of each row that has all of them, with its number in front"""
        if not (found := self.tables(table)):
            raise ValueError(f"The table {table}.2da is neither in the module's haks nor in the game. Nothing was changed.")
        at = [found.column(one) for one in columns]
        return [(n, *(row[k] for k in at)) for n, row in enumerate(found.rows) if all(row[k] is not None for k in at)]

    # ---- finds ---------------------------------------------------------------------------------
    @functools.cached_property
    def prices(self):
        return [int(most) for _, most in self.cells("itemvalue", "MAXSINGLEITEMVALUE")] or [0]

    def dearest(self, level):
        """The dearest single thing for somebody of that level, in gold. Below level 1 nothing"""
        return self.prices[min(level, len(self.prices)) - 1] if level > 0 else 0

    def level_of(self, price):
        return next((n for n, most in enumerate(self.prices, 1) if price <= most), HIGHEST)

    # ---- people ----------------------------------------------------------------------------------
    @functools.cached_property
    def dice(self):
        """The hit dice of the classes that a player can begin with"""
        rows = self.cells("classes", "HitDie", "PlayerClass")
        table = self.tables("classes")
        later = {n for n, row in enumerate(table.rows) if "PreReqTable" in table.columns and row[table.column("PreReqTable")]}
        return [int(die) for n, die, player in rows if player == "1" and n not in later] or [8]

    def hit_points(self, level):
        """Of an average adventurer: the whole die at first, half of it for each level after, and one more each time"""
        return sum(die + (level - 1) * (die + 1) / 2 for die in self.dice) / len(self.dice) + level

    @staticmethod
    def skill(level, throw=20):
        """What a rogue reaches: as many ranks as the level allows, and 3 for a talent. With locks and traps that were found the game lets them take their time, which counts as a 20. To notice
        a trap in passing takes a good throw: 15"""
        return level + 3 + 3 + throw

    @staticmethod
    def fair(level, party=PARTY):
        """The challenge rating of one creature that is a fair fight. Four people of a level manage one of that number, twice as many a little more"""
        return max(0.25, level + 1.25 * math.log2(party / PARTY))

    @staticmethod
    def meant_for(cr, party=PARTY):
        return max(1, min(HIGHEST, round(cr - 1.25 * math.log2(party / PARTY))))

    # ---- traps -------------------------------------------------------------------------------------
    @functools.cached_property
    def traps(self):
        """{row: Trap} of all kinds"""
        out = {}
        for n, label, script, find, undo in self.cells("traps", "Label", "TrapScript", "DetectDCMod", "DisarmDCMod"):
            words = re.findall(r"[A-Z][a-z]+", label)
            code = filenames.bare(filenames.code_of(self.get(f"{script.lower()}.nss") or b""))
            harm = max((int(many or 1) * (int(sides) + 1) / 2 for sides, many in re.findall(r"\bd(\d+)\s*\(\s*(\d*)\s*\)", code)), default=0)
            out[n] = Trap(n, " ".join(words[1:]).lower() or label.lower(), words[0].lower() if words else "", harm, int(find), int(undo))
        return out

    def level_of_trap(self, trap):
        """From which level on somebody survives two of them, and a rogue can undo it"""
        by_word = STRENGTHS.get(trap.strength, 1)
        return next((level for level in range(1, HIGHEST + 1) if (trap.harm <= self.hit_points(level) / 2 if trap.harm else level >= by_word) and trap.undo <= self.skill(level) and trap.find <= self.skill(level, 15)), HIGHEST)


def name_of(entry):
    said = entry.get("LocName") or entry.get("LocalizedName") or entry.get("FirstName")
    return store.spoken(said) or str(entry.get("Tag") or entry.get("TemplateResRef") or "?")


def spot(entry):
    return round(float(entry.get("XPosition", entry.get("X", 0))), 1), round(float(entry.get("YPosition", entry.get("Y", 0))), 1)


AT_A_DOOR = 1.5  # meters: a door stands between two rooms, and belongs to both


def within(every, rooms=(), but=()):
    """-> whether(x, y, slack=0) this spot lies in one of these rooms, or anywhere if there are none, and not in those of but. every: {number: its tiles}, slack: meters to the next room"""
    yes, no = (set().union(*(every[n] for n in some)) for some in (rooms, but))

    def inside(x, y, slack=0.0):
        those = {(int((x + a) // TILE), int((y + b) // TILE)) for a in (-slack, 0.0, slack) for b in (-slack, 0.0, slack)}
        return (not rooms or bool(those & yes)) and not (int(x // TILE), int(y // TILE)) in no
    return inside


def part_of(root, inside):
    """The same area with only what lies there: its lists hold the same things, so what is changed in them is changed in the area"""
    lists = {key: gff.List([one for one in root[key] if inside(*spot(one), AT_A_DOOR if key == "Door List" else 0.0)]) for key in ("Creature List", "Placeable List", "Door List", "TriggerList", "Encounter List") if key in root}
    return gff.Struct(0xFFFFFFFF, **{**root, **lists})


def made_level(entry):
    """The level that this library made it for, or 0: it is the work of somebody else"""
    return next((int(one.get("Value", 0)) for one in entry.get("VarTable") or () if str(one.get("Name")) == OURS), 0)


class Hands:
    """What somebody made by hand, and whether a wish may change it. may: whether the user sees that before it is made, or spoke of it. spared: what they want left alone, in their words: "altar",
    "chest in room 3" or "room 3" for all of it. every: {number of a room: its tiles}"""
    def __init__(self, may=False, spared=(), every=None):
        self.may, self.left, self.changed = may, [], []
        self.spared = [([word.lower().rstrip("s") for word in re.findall(r"\w+", name)], within(every or {}, rooms)) for name, rooms, _ in map(roomsense.parted, spared)]

    def named(self, entry):
        own = f"{name_of(entry).lower()}{' trap' if int(entry.get('TrapFlag', 0)) else ''}"  # "the traps in room 3"
        return any(all(re.search(rf"\b{re.escape(word)}", own) for word in name) and inside(*spot(entry), AT_A_DOOR) for name, inside in self.spared)

    def off(self, entry, by_hand=True):
        """Why this one stays as it is, "" if it may be changed"""
        if self.named(entry):
            return "as the user wants it"
        if by_hand and not self.may:
            self.left.append(entry)
            return "somebody made it by hand"
        return ""

    def told(self):
        some = lambda entries: ", ".join(dict.fromkeys(f"{name_of(one)} at {spot(one)[0]:g}, {spot(one)[1]:g}" for one in entries))
        return ([f"Tell the user: made by hand, and changed by this: {some(self.changed)}. Shall one stay? Say so in what: \"leave the {name_of(self.changed[0])} as it is\"."] if self.changed else []) + (
            [f"Made by hand, so they stay as they are: {some(self.left)}. Does the user want those changed, too? Say so in what: \"also what was made by hand\"."] if self.left else [])


# ---- what is there ---------------------------------------------------------------------------------
def hostile(files):
    """whether(the number of a group) -> it fights the player"""
    groups = takeover.factions(files)
    return lambda number: number == 1 or number < len(groups) and takeover.standard(number, groups) == 1


def challenge(cr, fields):
    """How hard somebody is. Whom nobody has saved in the toolset yet still has the challenge of the one they were copied from: 0.25 for a chief of level 8. Of the 647 creatures of the game nobody above level 3
    has less than a quarter of their levels, and in the middle it is four fifths of them"""
    levels = sum(int(one.get("ClassLevel", 0)) for one in fields.get("ClassList") or ())
    return round(0.8 * levels, 2) if levels > 3 and cr < levels / 4 else cr


def foes(root, files):
    """[Foe] of those who stand there and fight the player, [(the encounter, [Foe])]"""
    fights = hostile(files)
    there = [Foe(name_of(one), challenge(float(one.get("ChallengeRating", 0)), one), spot(one)) for one in root.get("Creature List") or () if fights(int(one.get("FactionID", 1)))]
    waiting = []
    for one in root.get("Encounter List") or ():
        if int(one.get("Active", 1)):
            waiting.append((one, [Foe(str(who.get("ResRef")), float(who.get("CR", 0)), spot(one)) for who in one.get("CreatureList") or ()]))
    return there, waiting


def an(word):
    return f"{'an' if word[:1] in 'aeiou' else 'a'} {word}"


def together(rows):
    """[(name, spot, what is said)] -> a line for all that are alike"""
    alike = {}
    for name, at, said in rows:
        alike.setdefault((name, said), []).append(at)
    where = lambda spots: "; ".join(f"{x:g}, {y:g}" for x, y in spots[:4]) + (f" and {len(spots) - 4} more" if len(spots) > 4 else "")
    return [f"- {f'{len(spots)} x ' if len(spots) > 1 else ''}{name} at {where(spots)}: {said}" for (name, said), spots in alike.items()]


def level_there(root, files, party=PARTY):
    """The level that the monsters of an area are for, or None if there are none. The weaker half doesn't count: they are there to be many"""
    there, waiting = foes(root, files)
    fights = sorted([one.cr for one in there] + [sum(one.cr for one in some) / len(some) for _, some in waiting if some])
    strong = fights[len(fights) // 2:]
    return Yard.meant_for(sum(strong) / len(strong), party) if strong else None


def opened(entry):
    """Whether it is a container that players can open"""
    return bool(int(entry.get("HasInventory", 0)) and int(entry.get("Useable", 1)) and not int(entry.get("Static", 0)))


def price_of(resref, files, yard, brought=None):
    """What a thing costs as it was saved, or None if nobody knows it. brought: its fields in the container"""
    fields = brought or {}
    if "Cost" not in fields:
        data = files.get(f"{resref.lower()}.uti") or yard.get(f"{resref.lower()}.uti")
        if not data:
            return None
        fields = load_gff(data)[0]
    return int(fields.get("Cost", 0)) + int(fields.get("AddCost", 0))


def report(area, root, files, yard, level=None, party=PARTY):
    """How hard an area is, in lines, and what doesn't fit the level"""
    own = level_there(root, files, party)
    level, out, wrong, rows = level or own, [], [], []
    there, waiting = foes(root, files)
    if not level:
        return [f"{area}: nobody there fights the player, so it has no level of its own. Say for which level it shall be."], []
    whom = "one player" if party == 1 else f"{party} players"
    out.append(f"{area}: its fights suit {whom} of level {own}." if own else f"{area}: nobody there fights the player. Measured for {whom} of level {level}:")
    if own and own != level:
        out[0] += f" Measured for level {level}:"
    most = yard.fair(level, party)
    for who in {one.name: one for one in there}.values():
        many = sum(one.name == who.name for one in there)
        if who.cr > most + 4:
            wrong.append(f"{who.name} at {who.where[0]:g}, {who.where[1]:g} has a challenge of {who.cr:g}: too strong, a hard fight is up to {most + 4:g}")
        out.append(f"- {many} x {who.name}, challenge {who.cr:g}" + (f": weak for level {level}" if who.cr < most - 6 else ""))
    for one, some in waiting:
        crs = [who.cr for who in some]
        rows.append((f"encounter {name_of(one)}", spot(one), f"{f'challenge {min(crs):g} to {max(crs):g}' if crs else 'nobody in its list'}, {int(one.get('RecCreatures', 0))} to {int(one.get('MaxCreatures', 0))} at once"))
        usual = sum(crs) / len(crs) if crs else most
        if usual < most - 6 or usual > most + 3:
            wrong.append(f"The encounter {name_of(one)} is too {'weak' if usual < most else 'strong'} for level {level}")
    for one in [*(root.get("Placeable List") or ()), *(root.get("Door List") or ()), *(root.get("TriggerList") or ())]:
        what = f"{name_of(one)} at {spot(one)[0]:g}, {spot(one)[1]:g}"
        if opened(one):
            told, bad = holds(one, root, files, yard, level)
            rows.append((name_of(one), spot(one), told))
            wrong += [f"{what}: {row}" for row in bad]
        if int(one.get("TrapFlag", 0)) and (trap := yard.traps.get(int(one.get("TrapType", 0)))):
            trap = trap._replace(find=int(one.get("TrapDetectDC", trap.find)), undo=int(one.get("DisarmDC", trap.undo)))
            does = f"{trap.harm:g} harm on average" if trap.harm else "no harm by dice"
            rows.append((name_of(one), spot(one), f"{an(trap.strength)} {trap.name} trap, {does}, to find {trap.find}, to undo {trap.undo}" + (f": weak for level {level}" if yard.level_of_trap(trap) <= level - 5 else "")))
            if trap.harm > yard.hit_points(level) / 2 or not trap.harm and STRENGTHS.get(trap.strength, 1) > level:
                wrong.append(f"{what}: that trap is for level {yard.level_of_trap(trap)}")
            elif trap.undo > yard.skill(level) or trap.find > yard.skill(level, 15):
                wrong.append(f"{what}: nobody of level {level} finds or undoes that trap: a good rogue reaches {yard.skill(level, 15)} and {yard.skill(level)}")
        if int(one.get("Locked", 0)) and not int(one.get("KeyRequired", 0)) and int(one.get("OpenLockDC", 0)) > yard.skill(level):
            wrong.append(f"{what}: its lock needs {int(one['OpenLockDC'])}, a good rogue of level {level} reaches {yard.skill(level)}")
    return out + together(rows), wrong


FILLED = []  # told(entry, root, files, yard, level) -> (what it says, [what doesn't fit]) or None, of a container that this library fills


def holds(entry, root, files, yard, level):
    """What is in a container, and what of it doesn't fit the level"""
    for told in FILLED:
        if found := told(entry, root, files, yard, level):
            return found
    script = str(entry.get("OnOpen") or entry.get("OnDeath") or "")
    items = [(str(one.get("InventoryRes") or one.get("TemplateResRef") or "?"), one) for one in entry.get("ItemList") or ()]
    if not items:
        return ("the game's own treasure, by the class and level of who opens it" if TREASURE.fullmatch(script) else f"filled by the script {script}" if script else "empty"), []
    priced = [(name, price_of(name, files, yard, one)) for name, one in items]
    most = yard.dearest(level)
    bad = [f"{name} is worth {price}, the dearest for level {level} is {most}" for name, price in priced if price is not None and price > most]
    return ", ".join(f"{name} ({price if price is not None else 'price unknown'})" for name, price in priced[:8]) + (f" and {len(priced) - 8} more" if len(priced) > 8 else "") + ", put in by hand", bad
