"""What the toolset works out about somebody when it saves them: how hard they are, and their hit points. The rules are BioWare's own, from their description of the file ("Bioware Aurora Creature Format", 3.1, 3.4 and
3.7.9). Of the 647 creatures of the game the challenge comes out as it is saved for 77 in 100, and within one for 97 in 100: the others were saved with older tables, or changed by hand.

A file that is written without those windows doesn't have these numbers, and what is only shown so far doesn't either: a commoner who was given eight levels is still as hard as one of the first in it. The game gives
experience by that number, and picks by it who comes in an encounter."""
import functools
import math

from nwn import gff

import hakbox
from levels import TOUGH
from module_check import load_gff

SCORES = "Str", "Dex", "Con", "Int", "Wis", "Cha"
SAVES = {"fortbonus": "FortSave", "refbonus": "RefSave", "willbonus": "WillSave"}
AS_ITS_BODY = 7      # a row of creaturespeed.2da: how fast it walks stands in appearance.2da then
CLAWS = 0x4000       # from this slot on it is claws, a bite and a hide, which are worth nothing
TOUGHER = 754        # the feat Epic Toughness 1 of ten, each for 20 hit points
COUNTED = ("HitPoints", "CurrentHitPoints", "MaxHitPoints", "ChallengeRating")  # what comes with the levels of somebody, see risen


def classes_of(fields):
    """[(class, how many levels)]"""
    return [(int(one["Class"]), int(one["ClassLevel"])) for one in fields.get("ClassList") or ()]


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
        thrown, levels, feats = math.floor(self.thrown(classes)), sum(many for _, many in classes), {int(one["Feat"]) for one in fields.get("FeatList") or ()}
        healthy = (int(fields.get("Con", 10)) + int(self.cell("racialtypes", int(fields.get("Race", 6)), "ConAdjust")) - 10) // 2
        more = (levels if TOUGH in feats else 0) + 20 * max((n + 1 for n in range(10) if TOUGHER + n in feats), default=0)
        return thrown, max(levels, thrown + healthy * levels) + more  # nobody has less than one for each level

    def too_few(self, fields):
        """What to say if somebody has a level and not its hit points, or "": a number that is typed into the box for the level brings none"""
        classes = classes_of(fields)
        usual, many = self.average(classes), sum(many for _, many in classes)
        has = int(fields.get("HitPoints", usual))
        return (f"{has} hit points without Constitution are those of level {max(1, round(has / usual * many))}, and level {many} brings about {usual:.0f}. {{\"Classes\": \"{many}\"}} brings them"
                if many > 2 and has < 0.75 * usual else "")

    # ---- how hard ---------------------------------------------------------------------------------
    def walks(self, fields):
        """How fast somebody walks, as a part of how fast players do"""
        return self.pace_once(int(fields.get("WalkRate", AS_ITS_BODY)), int(fields.get("Appearance_Type", 0)))

    def pace(self, row, look):
        speeds = self.table("creaturespeed")
        if row == AS_ITS_BODY and speeds:
            body = self.word("appearance", look, "MOVERATE").upper()
            row = next((n for n, one in enumerate(speeds.rows) if str(one[speeds.column("2DAName")]).upper() == body), 0)
        return self.cell("creaturespeed", row, "WALKRATE", 1.0) / self.cell("creaturespeed", 0, "WALKRATE", 1.0)

    def worth(self, fields):
        """What somebody wears and carries, in gold"""
        those = [one for one in fields.get("Equip_ItemList") or () if one.struct_id < CLAWS] + [*(fields.get("ItemList") or ())]
        return sum(int(one["Cost"]) + int(one.get("AddCost", 0)) if "Cost" in one else self.price(str(one.get("EquippedRes") or one.get("InventoryRes") or "").lower()) for one in those)

    def challenge(self, fields, classes=None, hit=None):
        """The challenge rating of somebody with these levels, or with their own. hit: their hit points without what health and feats give, or as the file says"""
        classes = classes or classes_of(fields)
        if not (levels := sum(many for _, many in classes)):
            return 0.0
        magic = [int(one["Spell"]) for its in fields.get("ClassList") or () for key in its if key.startswith(("KnownList", "MemorizedList")) for one in its[key]]
        saves = {table: self.word("classes", one, "SavingThrowTable").lower() for table, (one, _) in enumerate(classes)}
        steady = sum(self.cell(saves[n], many - 1, column) for n, (_, many) in enumerate(classes) for column in SAVES.values())
        parts = (
            0.15,
            0.2 * self.worth(fields) / (levels * 20000 + 100000),
            0.2 * (int(fields.get("HitPoints", 0)) if hit is None else hit) / self.average(classes) * self.walks(fields),
            0.1 * sum(int(fields.get(name, 10)) for name in SCORES) / (levels + 50),
            0.15 * sum(self.cell("spells", int(one["Spell"]), "Innate") for one in fields.get("SpecAbilityList") or ()) / (levels * (levels + 6)),
            0.15 * sum(self.cell("spells", one, "Innate") or 0.5 for one in magic) / (levels * (levels + 1)),
            0.15 * (1 + sum(int(fields.get(name, 0)) for name in SAVES) / steady if steady else 1),
            0.1 * sum(self.cell("feat", int(one["Feat"]), "CRValue") for one in fields.get("FeatList") or ()) / (levels / 2 + 7))
        return self.rounded((sum(parts) * levels + 0.1 * int(fields.get("NaturalAC", 0))) * self.cell("racialtypes", int(fields.get("Race", 6)), "CRModifier", 1.0), int(fields.get("CRAdjust", 0)))

    def rounded(self, number, adjusted=0):
        """A whole number, or 1/2, 1/3, 1/4, 1/6 or 1/8. adjusted: what somebody has added by hand"""
        number -= 0 if number >= 1.5 else 0.25 if number > 0.75 else 0.35
        whole, number, small = math.floor(number + 0.5) + adjusted, number + adjusted, self.table("fractionalcr")
        if number > 0.75:
            return float(whole)
        rows = [(self.cell("fractionalcr", n, "Min", -math.inf), self.cell("fractionalcr", n, "Denominator", 8)) for n in range(len(small.rows))] if small else [(0.4, 2), (0.3, 3), (0.2, 4), (0.15, 6)]
        return 1 / next((parts for least, parts in rows if number >= least), 8)
