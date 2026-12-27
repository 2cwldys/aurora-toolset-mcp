"""What a find can do. Each has one thing that it is about, such as frost or silence, and all of its magic belongs to that. How strong it becomes nobody guesses: the effects are raised one by one until the find is worth as much
as its rarity and its level allow, by the price that the game itself reckons out for magic. All numbers here are rows of the game's tables; what a hak or a kind of item doesn't have is left out. Library "rarities"."""
import re
from typing import NamedTuple

from nwn import gff
from nwn.gff import Byte, Word

from levels import number_in

TELLING = 2  # so many of its effects are what a find is known for
ARMS, BOWS, WORN = "arms", "bows", "worn"
NONE = 255


class Gift(NamedTuple):
    effect: int  # its row in itempropdef.2da
    about: int = 0  # and in the table that this one names, such as cold
    steps: tuple = tuple(range(1, 11))  # how strong it can be, from weak to strong: rows of its table of costs
    more: int | None = None  # the second choice that some have, such as how long
    where: str = ""  # only for these: ARMS, BOWS or WORN


DICE = (6, 7, 8, 9, 10, 11, 13, 15)  # 1d4 1d6 1d8 1d10 2d6 2d8 2d10 2d12
POOR, BONUS = (1, 2, 3, 4, 5, 6), tuple(range(1, 11))
STR, DEX, CON, INT, WIS, CHA = range(6)


def hits(damage):
    return Gift(16, damage, DICE, where=ARMS)


def resists(damage):
    return Gift(23, damage, POOR, where=WORN)


def immune(damage):
    return Gift(20, damage, (1, 2, 3), where=WORN)


def ability(which):
    return Gift(0, which)


def skill(which):
    return Gift(52, which, tuple(range(1, 16)))


def saves(against=0):
    return Gift(40, against)


def strikes(what, more=2):
    return Gift(48, what, tuple(range(7)), more, where=ARMS)


def against(race):
    return Gift(18, race, DICE, where=ARMS)


def spell(number):
    """Once a day and more often: which rows of iprp_spells.2da belong to a spell stands in that table"""
    return Gift(15, -number, (8, 9, 10, 11, 12))


def light(color):
    return Gift(44, 0, (1, 2, 3, 4), color)


BETTER, AIMED, GUARDS, KEEN, DRINKS, HEALS, CRUSHES, HASTE, FREE, DARK, SEES, EVADES = (
    Gift(6, where=ARMS), Gift(56, where=BOWS), Gift(1, where=WORN), Gift(43, 0, (0,), where=ARMS), Gift(67, where=ARMS), Gift(51), Gift(74, 0, DICE), Gift(35, 0, (0,)), Gift(75, 0, (0,)), Gift(26, 0, (0,)), Gift(71, 0, (0,)), Gift(38, 0, (0,)))
MIGHTY, SHIELDED, SOAKS = Gift(45, where=BOWS), Gift(39, 0, tuple(range(12)), where=WORN), Gift(22, 0, tuple(range(1, 5)), where=WORN)


class Theme(NamedTuple):
    key: str
    said: str      # a pattern for what people say when they want it
    gifts: tuple   # what belongs to it, the most telling first
    glow: int | None = None  # row of iprp_visualfx.2da: what plays around the blade
    first: int = 1  # so many of its gifts it has in any case, if the price allows it


THEMES = tuple(Theme(*row) for row in (
    ("ember", r"fires?|flam(?:e|es|ing)|burn(?:s|ing)?|embers?|heat|red dragons?", (hits(10), resists(10), saves(9), spell(58), skill(24), immune(10), light(5)), 3),
    ("frost", r"frost|cold|ice|icy|winter|snow|freez(?:e|es|ing)", (hits(7), resists(7), saves(3), strikes(9), ability(CON), immune(7), light(0)), 1),
    ("storm", r"storms?|lightning|thunder|electric(?:al|ity)?|sparks?", (hits(9), resists(9), saves(7), ability(DEX), hits(13), spell(101), immune(9), light(6)), 2),
    ("venom", r"venom|poison(?:s|ous|ed)?|acid|snakes?|serpents?|spiders?|assassins?", (hits(6), saves(13), resists(6), Gift(37, 3, (0,), where=WORN), skill(8), strikes(6), ability(CON)), 0),
    ("dawn", r"dawn|holy|divine|light|sun|undead|evil|vampires?|clerics?|priests?|paladins?|heal(?:s|ing)?", (hits(8), against(24), saves(12), HEALS, ability(WIS), light(6), Gift(13, 2, tuple(range(1, 10))), resists(11), spell(32)), 5),
    ("grave", r"graves?|death|dead|necroman(?:cy|cers?)|shadows?|darkness|souls?", (hits(11), saves(4), resists(11), DARK, saves(8), Gift(37, 1, (0,), where=WORN), skill(24), Gift(37, 9, (0,), where=WORN)), 6),
    ("blood", r"blood|life|vampiric|berserkers?|barbarians?|wounds?", (DRINKS, HEALS, ability(CON), CRUSHES, saves(5), skill(4), ability(STR)), 6),
    ("stone", r"stone|earth|mountains?|dwar(?:f|ves|ven)|defen[cs]e|protection|guardians?|tough(?:ness)?", (GUARDS, ability(CON), Gift(41, 1), SOAKS, skill(3), CRUSHES, resists(0), HEALS), None),
    ("wind", r"winds?|air|speed|swift(?:ness)?|quick(?:ness)?|fast|haste|archers?|agil(?:e|ity)|dext(?:e|)rity", (ability(DEX), Gift(41, 3), skill(21), HASTE, FREE, hits(13), EVADES, skill(17)), None),
    ("silence", r"silen(?:ce|t)|stealth|hid(?:e|es|den|ing)|sneak(?:ing|y)?|thie(?:f|ves)|rogues?|night", (skill(8), skill(5), ability(DEX), DARK, skill(9), skill(2), EVADES, Gift(37, 0, (0,), where=WORN)), None),
    ("tongue", r"charm(?:ing)?|charisma|songs?|bards?|music|nobles?|persua(?:de|sion|sive)|sorcerers?|kings?|queens?", (ability(CHA), skill(12), skill(11), skill(23), saves(11), skill(20), hits(13), Gift(13, 1, tuple(range(1, 7)))), None),
    ("mind", r"minds?|wizards?|mages?|magic users?|spells?|lore|knowledge|clever|intelligence|scholars?|arcane", (ability(INT), skill(16), skill(7), Gift(13, 10, tuple(range(1, 10))), saves(11), SHIELDED, skill(1), hits(5)), None),
    ("wild", r"wild|nature|animals?|beasts?|druids?|rangers?|hunt(?:s|er|ers|ing)?|forests?|wolves|wolf", (ability(WIS), skill(0), skill(6), skill(17), against(8), Gift(13, 3, tuple(range(1, 10))), HEALS, spell(3)), None),
    ("might", r"might|strength|strong|giants?|ogres?|orcs?|warriors?|fighters?|soldiers?", (ability(STR), CRUSHES, skill(3), against(18), against(14), Gift(41, 1), skill(24), hits(0)), None),
    ("luck", r"luck(?:y)?|fortune|gambl(?:ers?|ing)|chance|fate", (saves(), skill(20), CRUSHES, EVADES, skill(13), Gift(41, 3), KEEN, hits(12)), None),
    ("tide", r"sea|water|tides?|ocean|rivers?|sailors?|pirates?|drown(?:ed|ing)", (resists(7), hits(7), FREE, ability(CON), skill(21), saves(3), skill(3), hits(0)), 1),
    ("eye", r"eyes?|sight|see(?:s|ing)?|watch(?:ful|es|ing)?|truth|vigilan(?:ce|t)|scouts?", (skill(17), skill(14), ability(WIS), DARK, SEES, saves(11), skill(6), KEEN), None),
    ("oath", r"oaths?|honou?r|courage|bravery|knights?|fear|justice|loyal(?:ty)?", (GUARDS, saves(8), Gift(41, 2), hits(8), skill(3), ability(CHA), Gift(37, 5, (0,), where=WORN), resists(12)), 5),
))
KNOWN = {theme.key: theme for theme in THEMES}


def both(themes):
    """One theme of several: "against fire and poison" has something of each"""
    some = themes[:3]
    gifts = [theme.gifts[n] for n in range(max(len(theme.gifts) for theme in some)) for theme in some if n < len(theme.gifts)]
    return some[0]._replace(gifts=tuple(dict.fromkeys(gifts)), first=len(some))


def heard(words):
    """[Theme] that these words name, in their order: "against fire", "for a wizard", "of frost" """
    hits_ = sorted((hit.start(), n) for n, theme in enumerate(THEMES) if (hit := re.search(rf"(?<![\w-])(?:{theme.said})(?![\w-])", words, re.I)))
    return [THEMES[n] for _, n in hits_]


class Forge:
    """Gives a blueprint its magic. book: a reckoning.Book of the module's haks"""
    def __init__(self, book):
        self.book = book

    def column(self, base):
        return number_in(self.book.row("baseitems", base), "PropColumn", -1)

    def kind(self, base):
        """ARMS, BOWS, WORN, or "" for what gets no magic here: a potion, an arrow, a torch"""
        return {0: ARMS, 3: ARMS, 1: BOWS, 6: WORN, 7: WORN, 16: WORN, 21: WORN}.get(self.column(base), "") if base >= 0 else ""

    def allowed(self, effect, base):
        rows = self.book.rows("itemprops")
        mine = next((name for name in (rows[0] if rows else ()) if name.partition("_")[0] == str(self.column(base))), None)
        return bool(mine) and effect < len(rows) and rows[effect].get(mine) == "1"

    def made(self, gift, base):
        """[the entry of the blueprint for each step of it], weak ones first: those that these tables have and that cost more than the one before"""
        about = self.book.row("itempropdef", gift.effect)
        if not about or gift.where and self.kind(base) not in ({ARMS: (ARMS,), BOWS: (BOWS,), WORN: (WORN,)}[gift.where]) or not self.allowed(gift.effect, base):
            return []
        costs, kinds = number_in(about, "CostTableResRef", 0), self.book.rows(about.get("SubTypeResRef")) if about.get("SubTypeResRef") else []
        table = self.book.rows(self.book.row("iprp_costtable", costs).get("Name")) if costs else []
        steps = [(gift.about, step) for step in gift.steps]
        if gift.about < 0:  # a spell: each of its rows is as strong as another caster
            those = sorted((float(row.get("Cost") or 0), n) for n, row in enumerate(kinds) if row.get("SpellIndex") == str(-gift.about) and row.get("GeneralUse") != "0")
            steps = [(n, step) for _, n in those for step in gift.steps]
        elif gift.effect == 22:  # what gets through, and how much it takes away
            steps = [(step + 1, step) for step in gift.steps]
        out = []
        for kind, step in steps:
            if kinds and not 0 <= kind < len(kinds) or table and not 0 <= step < len(table):
                continue
            at = number_in(self.book.row(str(about.get("SubTypeResRef") or ""), kind) if kinds else {}, "Param1ResRef", number_in(about, "Param1ResRef", NONE))
            out.append(gff.Struct(0, PropertyName=Word(gift.effect), Subtype=Word(kind), CostTable=Byte(costs), CostValue=Word(step), Param1=Byte(at), Param1Value=Byte((gift.more or 0) if at != NONE else 0), ChanceAppear=Byte(100)))
        bare = {"BaseItem": base, "PropertiesList": []}
        dear = lambda entry: self.book.price(bare | {"PropertiesList": [entry]})
        return sorted((entry for entry in out if dear(entry) > dear(out[0]) or entry is out[0] or len(out) == 1), key=dear)

    def give(self, item, theme, most, many, draw, plus=0):
        """Writes as much magic of a theme into the fields of an item as it may be worth, in gold: so many effects at most. plus: "+3" is what somebody said, and holds whatever it costs"""
        base = int(item["BaseItem"])
        own = [gift for gift in theme.gifts if self.made(gift, base)]
        own, rest = own[:theme.first], own[theme.first:]
        draw.shuffle(rest)
        better = {ARMS: [BETTER], BOWS: [AIMED], WORN: [GUARDS] if self.column(base) in (6, 7) else []}[self.kind(base)]  # a weapon strikes better and an armor protects before it does anything else
        front = [*own, *better] if own and (own[0].effect in (16, 67) or better == [GUARDS]) and draw.random() < 0.5 else [*better, *own]
        ways, seen = [], set()
        for gift in (*front, *rest, *([MIGHTY] if self.kind(base) == BOWS else [])):
            if (steps := self.made(gift, base)) and (key := (gift.effect, gift.about)) not in seen:
                seen.add(key)
                ways.append(steps)
        worth = lambda ways, at: self.book.price(item | {"PropertiesList": [steps[n] for steps, n in zip(ways, at)]})
        some = []
        if plus and (steps := next((made for gift in (*better, BETTER, AIMED, GUARDS) if (made := self.made(gift, base))), None)):
            some, ways = [[next((entry for entry in steps if int(entry["CostValue"]) == plus), steps[-1])]], [one for one in ways if one[0]["PropertyName"] != steps[0]["PropertyName"]]
        for steps in ways:  # each begins as weak as it can be, and what is too dear even then is left out
            if len(some) < many and worth([*some, steps], [0] * (len(some) + 1)) <= most:
                some.append(steps)
        if not some and ways:  # so poor is no magic of it: the cheapest then
            some = [min(ways, key=lambda steps: worth([steps], [0]))]
        ways, at = some, [0] * len(some)
        still = {*range(len(ways))}
        while still:  # whichever is weakest now comes next, and what the find is known for goes ahead
            n = min(still, key=lambda n: ((at[n] + 1) * (1 if n < TELLING else 3) / len(ways[n]), n))
            if at[n] + 1 < len(ways[n]) and worth(ways, [*at[:n], at[n] + 1, *at[n + 1:]]) <= most:
                at[n] += 1
            else:
                still.discard(n)
        item["PropertiesList"] = gff.List([steps[n] for steps, n in zip(ways, at)])

    def glows(self, item, theme):
        """What plays around a blade, which costs nothing"""
        if theme.glow is not None and self.allowed(83, int(item["BaseItem"])) and theme.glow < len(self.book.rows("iprp_visualfx")):
            item["PropertiesList"] = gff.List([*item["PropertiesList"], gff.Struct(0, PropertyName=Word(83), Subtype=Word(theme.glow), CostTable=Byte(0), CostValue=Word(0), Param1=Byte(NONE), Param1Value=Byte(0), ChanceAppear=Byte(100))])
