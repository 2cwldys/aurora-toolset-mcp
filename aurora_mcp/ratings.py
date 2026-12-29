"""What the toolset works out about somebody when it saves them: how hard they are, and their hit points. The rules are BioWare's own, from their description of the file ("Bioware Aurora Creature Format", 3.1, 3.4 and
3.7.9), and what the toolset does otherwise than it says was found out by the makers of Moonglow, https://github.com/jadzziaa/moonglow-toolset (GPLv3), docs/research/notes_creature_cr.md. The code is our own. Of the
1582 creatures of the game the challenge comes out as it is saved for 1543, and within one for 1578. Most of the others were saved with an older toolset.

A file that is written without those windows doesn't have these numbers, and what is only shown so far doesn't either: a commoner who was given eight levels is still as hard as one of the first in it. The game gives
experience by that number, and picks by it who comes in an encounter."""
import functools
import math
import struct

from nwn import gff

import hakbox
from levels import TOUGH
from module_check import load_gff

SCORES = "Str", "Dex", "Con", "Int", "Wis", "Cha"
SAVES = {"fortbonus": "FortSave", "refbonus": "RefSave", "willbonus": "WillSave"}
CLAWS = 0x4000       # from this slot on it is claws, a bite and a hide, which are worth nothing
COUNTED = ("HitPoints", "CurrentHitPoints", "MaxHitPoints", "ChallengeRating")  # what comes with the levels of somebody, see risen


def classes_of(fields):
    """[(class, how many levels)]"""
    return [(int(one["Class"]), int(one["ClassLevel"])) for one in fields.get("ClassList") or ()]


def single(value):
    """As a number with a point is held in the toolset, with about seven digits: some sums come out one lower that way"""
    return struct.unpack("f", struct.pack("f", value))[0]


def of(haks=(), files=None):
    """The Ratings by the tables of these haks. files: those of the module, for what somebody wears of its own"""
    def table(name):
        try:
            return hakbox.read_table(name, tuple(haks))[0]
        except ValueError:
            return None

    def price(code):
        try:
            its = load_gff((files or {}).get(f"{code}.uti") or hakbox.found_file(f"{code}.uti", tuple(haks))[0])[0]
        except ValueError:
            return 0
        return int(its.get("Cost", 0)) + int(its.get("AddCost", 0))
    return Ratings(table, price)


def risen(fields, levels, rate, feats=()):
    """Somebody with these levels, [(class, how many)], and with what comes with them as far as it can be counted: a preview shows that, and the toolset's own count comes after the yes. feats: the numbers of
    those that the levels bring, if they aren't in the file yet"""
    its = {**fields, **({"FeatList": [{"Feat": one} for one in feats]} if feats else {})}
    bare, most = rate.hit_points(its, levels)
    fields |= {"HitPoints": gff.Short(bare), "CurrentHitPoints": gff.Short(bare), "MaxHitPoints": gff.Short(most), "ChallengeRating": gff.Float(rate.challenge(its, levels, bare)),
               "ClassList": gff.List([gff.Struct(2, Class=gff.Int(one), ClassLevel=gff.Short(many)) for one, many in levels])}
    return fields


class Ratings:
    def __init__(self, table, price=lambda code: 0):
        """table(name) -> a hakbox.Table or None, price(code) -> what an item costs in gold"""
        self.table, self.price, self.pace_once = functools.cache(table), functools.cache(price), functools.cache(self.pace)  # who climbs is asked for forty levels in a row

    def word(self, table, row, column):
        """What a table says there, or "" if it, the row or the column isn't there: a hak may lack one of them"""
        try:
            return str((found := self.table(table)).rows[row][found.column(column)] or "") if row >= 0 else ""
        except (AttributeError, IndexError, ValueError):
            return ""

    def cell(self, table, row, column, usual=0.0):
        """The same as a number, or usual if there is none"""
        try:
            return float(self.word(table, row, column))
        except ValueError:
            return usual

    # ---- hit points -------------------------------------------------------------------------------
    def average(self, classes):
        """The average throw of all its hit dice"""
        return sum(many * (self.cell("classes", one, "HitDie", 8) + 1) / 2 for one, many in classes) or 1

    def thrown(self, classes):
        """What the toolset's wizard gives for these levels: the average for each, and the whole die for the first one of somebody whom a player could be"""
        first = classes[0][0] if classes else -1
        return self.average(classes) + ((self.cell("classes", first, "HitDie", 8) - 1) / 2 if self.cell("classes", first, "PlayerClass") == 1 else 0)

    def hit_points(self, fields, classes=None):
        """-> (HitPoints, MaxHitPoints) that somebody has with these levels, or with their own"""
        classes = classes or classes_of(fields)
        return (thrown := math.floor(self.thrown(classes))), self.most(fields, thrown, classes)

    def most(self, fields, hit, classes=None):
        """MaxHitPoints: these hit points, and what health and toughness bring for each level. Nobody has less than one for each. What the feats of Epic Toughness bring isn't in it: the game adds that itself"""
        levels = sum(many for _, many in classes or classes_of(fields))
        healthy = (int(fields.get("Con", 10)) + int(self.cell("racialtypes", int(fields.get("Race", 6)), "ConAdjust")) - 10) // 2
        return max(levels, hit + (healthy + any(int(one["Feat"]) == TOUGH for one in fields.get("FeatList") or ())) * levels)

    def too_few(self, fields):
        """What to say if somebody has a level and not its hit points, or "": a number that is typed into the box for the level brings none"""
        classes = classes_of(fields)
        usual, many = self.average(classes), sum(many for _, many in classes)
        has = int(fields.get("HitPoints", usual))
        return (f"{has} hit points without Constitution are those of level {max(1, round(has / usual * many))}, and level {many} brings about {usual:.0f}. {{\"Classes\": \"{many}\"}} brings them"
                if many > 2 and has < 0.75 * usual else "")

    # ---- how hard ---------------------------------------------------------------------------------
    def walks(self, fields):
        """How fast somebody walks, as a part of how fast players do: as their own speed says, and only with "Default" there, or without any, as one who looks like that does"""
        return self.pace_once(int(fields.get("WalkRate", -1)), int(fields.get("Appearance_Type", 0)))

    def meters(self, fields):
        """How many meters a second somebody walks. 0 for one who can't move"""
        return self.walks(fields) * self.cell("creaturespeed", 0, "WALKRATE", 2.0)

    def pace(self, row, look):
        if not (speeds := self.table("creaturespeed")):
            return 1.0
        if row < 0 or self.word("creaturespeed", row, "2DAName").upper() == "DEFAULT":
            body = self.word("appearance", look, "MOVERATE").upper()
            row = next((n for n, one in enumerate(speeds.rows) if str(one[speeds.column("2DAName")]).upper() == body), -1)
        return self.cell("creaturespeed", row, "WALKRATE") / (self.cell("creaturespeed", 0, "WALKRATE") or 2.0)

    def worth(self, fields):
        """What somebody wears and holds, in gold. What lies in their bag doesn't count"""
        return sum(int(one["Cost"]) if "Cost" in one else self.price(str(one.get("EquippedRes") or "").lower()) for one in fields.get("Equip_ItemList") or () if one.struct_id < CLAWS)

    def challenge(self, fields, classes=None, hit=None, least=0):
        """The challenge rating of somebody with these levels, or with their own. hit: their hit points without what health and feats give, or as the file says. least: the sides of the smallest die that counts for
        them, such as the twelve of a lich, whatever the class has"""
        classes = classes or classes_of(fields)
        if not (levels := sum(many for _, many in classes)):
            return 0.0
        height = lambda those: sum(max(0.0, self.cell("spells", int(one["Spell"]), "Innate")) for one in those)
        gifts = height(fields.get("SpecAbilityList") or ())
        magic = sum(height(its.get(f"{'MemorizedList' if self.cell('classes', int(its['Class']), 'MemorizesSpells') else 'KnownList'}{n}") or ()) for its in fields.get("ClassList") or () for n in range(10))
        steady = sum(self.cell(self.word("classes", one, "SavingThrowTable").lower(), many - 1, column) for one, many in classes for column in SAVES.values())
        dice = sum(many * (int(max(self.cell("classes", one, "HitDie", 8), least)) + 1) // 2 for one, many in classes) or 1  # each class for itself, without the half
        out = 0.0
        for part in (0.15 * levels,
                     0.1 * int(fields.get("NaturalAC", 0)),
                     0.2 * levels * self.worth(fields) / (levels * 20000 + 100000),
                     0.2 * levels * (int(fields.get("HitPoints", 0)) if hit is None else hit) / dice * self.walks(fields),
                     0.1 * levels * sum(int(fields.get(name, 10)) for name in SCORES) / (levels + 50),
                     0.15 * levels * gifts / (levels * (levels + 6)),
                     0.15 * levels * (gifts + magic) / (levels * (levels + 1)),  # what somebody can do like a spell counts here once more
                     0.15 * levels * (1 + sum(int(fields.get(name, 0)) for name in SAVES) / steady if steady else 1),
                     0.1 * levels * sum(int(self.cell("feat", int(one["Feat"]), "CRValue", 1)) for one in fields.get("FeatList") or ()) / (levels / 2 + 7)):  # a value with a point counts as the whole number below
            out = single(out + single(part))
        return self.rounded(single(out * self.cell("racialtypes", int(fields.get("Race", 6)), "CRModifier", 1.0)), int(fields.get("CRAdjust", 0)))

    def rounded(self, number, adjusted=0):
        """A whole number, or 1/2, 1/3, 1/4, 1/6 or 1/8. adjusted: what somebody has added by hand"""
        number -= 0 if number >= 1.5 else 0.25 if number > 0.75 else 0.35
        whole, number, small = math.ceil(number - 0.5) + adjusted, number + adjusted, self.table("fractionalcr")
        if number > 0.75:
            return float(whole)
        rows = [(self.cell("fractionalcr", n, "Min", -math.inf), self.cell("fractionalcr", n, "Denominator", 8)) for n in range(len(small.rows))] if small else [(0.4, 2), (0.3, 3), (0.2, 4), (0.15, 6)]
        return 1 / next((parts for least, parts in rows if number >= least), 8)
