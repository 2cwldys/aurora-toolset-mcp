"""What the toolset reckons out by itself while a window is open: how many hit points somebody has, how dangerous they are, what each level brings and what an item costs. Whoever changes people and items
without it (sheets.py) gets the same numbers here.

    book = Book(haks)                 the game's tables, or those of the module's haks
    book.climb(fields, plan)          gives somebody the levels of a levels.Climb, one by one: hit points, abilities, skills, feats and spells
    book.finish(fields, find)         their hit points with what their constitution adds, and their challenge rating, from all that is set
    book.price(item)                  what an item costs

How dangerous somebody is says ratings.py. The other rules were found out by the makers of Moonglow, https://github.com/jadzziaa/moonglow-toolset (GPLv3), docs/findings.md, "Items and costs" and "Creatures": they
compared them with the toolset and with the game. The code is our own, and it was tried on people to whom the toolset gave their levels for us, see test_reckoning.py. Engine."""
import math

import find_game  # noqa: F401  (must come before nwn.environ is used)
from nwn import gff
from nwn.gff import Byte, Dword, Float, Short, Word

import hakbox
import levels
import ratings
from levels import number_in
from ratings import single
from terrain import found_file

CAST = 15              # row of itempropdef.2da: the spells in an item, which have a price of their own
SCALED = range(2, 7)   # rows of iprp_chargecost.2da: 5 charges a use down to 1


def amount(row, name, usual=0.0):
    """A number with a fraction, as exact as the toolset keeps those of a table"""
    try:
        return single(float((row or {}).get(name)))
    except (TypeError, ValueError):
        return usual


class Book(levels.Feats):
    def __init__(self, haks=()):
        self.rules, self.rate = levels.Rules(haks), ratings.Ratings(self.table)

    def row(self, table, n):
        """{} if there is none"""
        rows = self.rows(table)
        return rows[n] if 0 <= n < len(rows) else {}

    def template(self, n):
        """What the text of a template says, such as tmlt_vampire.ini: {"STR": "6", "NEWHD": "12"}. What has no value isn't in there. n: its row in crtemplates.2da"""
        try:
            said = found_file(f"tmlt_{self.row('crtemplates', n).get('NAME')}.ini".lower(), self.rules.haks)[0].decode("cp1252", "replace")
        except ValueError:
            return {}
        return {key.strip().upper(): value.strip() for key, sign, value in (line.partition("=") for line in said.splitlines()) if sign and value.strip()}

    # ---- somebody -----------------------------------------------------------------------------
    @staticmethod
    def classes(fields):
        """[(class, level)] in the order of its slots"""
        return [(int(one["Class"]), int(one["ClassLevel"])) for one in fields.get("ClassList", ()) if int(one["ClassLevel"]) > 0][:8]

    def modifier(self, fields, key):
        """What an ability brings, with what the race adds to it. key: "Con" """
        return (int(fields.get(key, 10)) + number_in(self.row("racialtypes", int(fields.get("Race", 6))), f"{key}Adjust") - 10) // 2

    def package(self, n):
        """What the game recommends for a class"""
        return self.row("packages", number_in(self.rules.about(n), "Package", -1))

    def domains(self, package):
        """The rows of domains.2da that a package names. Only those of clerics do"""
        return [self.row("domains", number_in(package, name, -1)) for name in ("Domain1", "Domain2")]

    def climb(self, fields, plan):
        """Changes the fields of somebody, whose first class is there already with at least one level, as the Levelup Wizard does it. What it leaves to chance, the feats, is always the same here"""
        before = gff.Struct(fields.struct_id, **fields)
        ranks, spare = [int(one["Rank"]) for one in fields.get("SkillList", ())], int(fields.get("SkillPoints", 0))
        ranks += [0] * (len(self.rows("skills")) - len(ranks))
        entries, points = {int(one["Class"]): one for one in fields.get("ClassList", ())}, 0.0
        now, gifts = {n: int(one["ClassLevel"]) for n, one in entries.items()}, {number_in(row, "GrantedFeat", -1) for row in self.rows("domains")} - {-1}
        has = {int(one["Feat"]) for one in fields.get("FeatList", ())}
        race = self.row("racialtypes", int(fields.get("Race", 6)))
        for _, n, top in plan.levels:
            about, package = self.rules.about(n), self.package(n)
            if not has & gifts and self.rules.magic(n, top) >= 0:  # what a cleric's gods give
                fields["FeatList"] = gff.List([*fields.get("FeatList", ()), *(gff.Struct(1, Feat=Word(feat)) for feat in (number_in(row, "GrantedFeat", -1) for row in self.domains(package)) if feat >= 0)])
            own = self.rules.trained(n)
            wished = [skill for row in self.rows(package.get("SkillPref2DA")) if (skill := number_in(row, "SkillIndex", -1)) in own and skill < len(ranks)]
            for level in range(now.get(n, 0) + 1, top + 1):
                now[n] = level
                total, die = sum(now.values()), number_in(about, "HitDie")
                points += die if total == 1 and about.get("PlayerClass") == "1" else (die + 1) / 2
                if total % 4 == 0 and (key := str(package.get("Attribute") or "").capitalize()) in levels.SCORES:
                    fields[key] = Byte(int(fields.get(key, 10)) + 1)
                gain = max(1, number_in(about, "SkillPointBase") + self.modifier(fields, "Int") + number_in(race, "ExtraSkillPointsPerLevel"))
                spare += gain * (number_in(race, "FirstLevelSkillPointsMultiplier", 4) if total == 1 else 1)
                while spare and (free := [skill for skill in wished if ranks[skill] < total + 3]):  # one for each, round after round
                    for skill in free[:spare]:
                        ranks[skill] += 1
                    spare -= min(spare, len(free))
        fields["ClassList"] = gff.List([gff.Struct(2, **{**entries.get(n, {}), "Class": gff.Int(n), "ClassLevel": Short(level)}) for _, n, level in plan.levels])
        for entry in fields["ClassList"]:
            entry |= self.spells(entry, fields)
        fields["SkillList"] = gff.List([gff.Struct(0, Rank=Byte(rank)) for rank in ranks])
        fields["FeatList"] = gff.List([gff.Struct(1, Feat=Word(feat)) for feat in self.settled(before, fields, plan)])
        fields["HitPoints"] = fields["CurrentHitPoints"] = Short(int(int(fields.get("HitPoints", 0)) + points))
        if "SkillPoints" in fields:
            fields["SkillPoints"] = Word(spare)

    def room(self, entry, fields):
        """{level of a spell: how many of them} a class has places for. Who prepares their spells has as many as they can cast a day, and more with a clever head. The others know so many"""
        about, level = self.rules.about(int(entry["Class"])), int(entry["ClassLevel"])
        prepares = about.get("MemorizesSpells") == "1"
        table = self.rows(about.get("SpellGainTable" if prepares else "SpellKnownTable"))
        many, extra = table[level - 1] if level <= len(table) else {}, self.modifier(fields, str(about.get("SpellcastingAbil") or "").capitalize()) if prepares else 0
        return {high: slots + ((extra - high) // 4 + 1 if high and extra >= high else 0) for high in range(10) if (slots := number_in(many, f"SpellLevel{high}", -1)) >= 0}

    def spells(self, entry, fields):
        """The spells of a class at its level, as fields of its entry: those that are there stay, and what is free gets what the game recommends. For who prepares them it is the first one again and again
        if the game names too few"""
        n = int(entry["Class"])
        about, package = self.rules.about(n), self.package(n)
        prepares = about.get("MemorizesSpells") == "1"
        room, column, every = self.room(entry, fields), about.get("SpellTableColumn"), self.rows("spells")
        height = lambda spell: number_in(every[spell], column, -1) if 0 <= spell < len(every) else -1
        wished = list(dict.fromkeys(number_in(row, "SpellIndex", -1) for row in self.rows(package.get("SpellPref2DA"))))
        gifts = self.domains(package) if prepares else []
        name, out = "MemorizedList" if prepares else "KnownList", {}
        for high in range(10):
            has = [int(one["Spell"]) for one in entry.get(f"{name}{high}", ())]
            if (slots := room.get(high, -1)) < 0 or not (those := [spell for spell in wished if height(spell) == high]):
                continue
            if prepares:
                if slots and not has and (gift := next((spell for row in gifts if high and (spell := number_in(row, f"Level_{high}", -1)) >= 0), None)) is not None:
                    at = height(gift) if height(gift) >= 0 else high  # the toolset lists it where the class has it by itself, which may be higher
                    out[at], slots = [*out.get(at, ()), gift], slots - 1
            free = max(0, slots - len(has))
            has += [spell for spell in those if spell not in has][:free]
            has += [those[0]] * (slots - len(has)) if prepares else []
            out[high] = [*out.get(high, ()), *has]
        return {f"{name}{high}": gff.List([gff.Struct(3, Spell=Word(spell), SpellMetaMagic=Byte(0), SpellFlags=Byte(1)) for spell in sorted(those)]) for high, those in out.items() if those}

    def finish(self, fields, find):
        """Hit points and challenge rating of somebody, from all that is set. find: gives the fields of an item by its file name, or None, see whole.finder"""
        many = sum(level for _, level in self.classes(fields))
        if int(fields.get("HitPoints", 0)) < many:  # one for each level, whatever stood there
            fields["HitPoints"] = fields["CurrentHitPoints"] = Short(many)
        self.rate.price = lambda code: self.price(item) if (item := find(f"{code}.uti")) is not None else 0
        fields["MaxHitPoints"] = Short(max(1, self.rate.most(fields, int(fields.get("HitPoints", 1)))))
        fields["ChallengeRating"] = Float(self.rate.challenge(fields, least=self.die(fields)))

    def table(self, name):
        """As ratings.py reads one. None: neither the haks nor the game have it"""
        try:
            return hakbox.read_table(name, self.rules.haks)[0]
        except ValueError:
            return None

    def die(self, fields):
        """The sides of the die that the templates of somebody bring: a lich has twelve, whatever the class gives"""
        return max((number_in(self.template(int(one["TemplateID"])), "NEWHD") for one in fields.get("TemplateList", ())), default=0)

    # ---- an item --------------------------------------------------------------------------------
    def price(self, item):
        """What an item costs, all of a stack together. What nobody can carry has no price"""
        base = self.row("baseitems", int(item.get("BaseItem", -1)))
        cost, spells, good, bad = amount(base, "BaseCost"), [], 0.0, 0.0
        if number_in(base, "ModelType", -1) == 3:  # an armor: so much as its breast is worth
            cost = amount(self.row("armor", round(amount(self.row("parts_chest", int(item.get("ArmorPart_Torso", 0))), "ACBONUS"))), "COST")
        for one in item.get("PropertiesList", ()):
            about, subtype, value = self.row("itempropdef", int(one["PropertyName"])), int(one["Subtype"]), int(one["CostValue"])
            if int(one["PropertyName"]) == CAST:
                part = single(amount(self.row("iprp_spells", subtype), "Cost") * amount(self.row("iprp_chargecost", value), "Cost"))
                spells.append(single(part * int(item.get("Charges", 0)) / 50) if value in SCALED and int(item.get("Charges", 0)) else part)
                continue
            part = amount(about, "Cost") or amount(self.row(about.get("SubTypeResRef") or "", subtype), "Cost")
            table = self.row("iprp_costtable", int(one.get("CostTable", 0)) or number_in(about, "CostTableResRef")).get("Name") if number_in(about, "CostTableResRef") else None  # an old item names another one
            part = single(part * (amount(self.row(table, value), "Cost") if table else 1))
            good, bad = (single(good + part), bad) if part > 0 else (good, single(bad - part))
        first = second = 0.0
        for part in spells:  # as the toolset does it: of two the second only counts if it comes after the dearest one
            first, second = (part, second) if part > first else (first, max(second, part))
        worth = int(single(cost + single(sum(spells) / 2 + first / 2 + second / 4))) + int(good * good * 1000) - int(bad * bad * 1000)
        return (int(single(max(worth, 0) * amount(base, "ItemMultiplier", 1))) + int(item.get("AddCost", 0))) * max(1, int(item.get("StackSize", 1)))


def sold_for(worth, percent):
    """What a shop asks for something of that worth. The one place where that is rounded, so that who stocks a shop and who plays in it say the same"""
    return max(1, math.ceil(worth * percent / 100))


def priced(item, book):
    """Writes the price into the fields of an item"""
    item["Cost"] = Dword(min(book.price(item), 0xFFFFFFFF))
