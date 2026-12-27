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
ABILITIES = ("strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma")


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
SLOTS = 13  # one more spell a day, which only its own class can use: a gift for whoever was named, and for nobody else
SKILLS = ("animal empathy", "concentration", "disabl(?:e|ing) traps?", "discipline", "heal", "hid(?:e|ing)", "listen(?:ing)?", "lore", "move silently|moving silently", "open(?:ing)? locks?|lock ?picking", "parry", "perform(?:ance)?", "persua(?:de|sion)", "pick ?pockets?", "search",
          "set(?:ting)? traps?", "spellcraft", "spot", "taunt", "use magic device", "apprais(?:e|al)", "tumbl(?:e|ing)", "craft traps?", "bluff", "intimidat(?:e|ion)", "craft armou?r", "craft weapons?", "rid(?:e|ing)")  # by their rows in skills.2da
NUMBERED = {**{said: (0, n) for n, said in enumerate(("str(?:ength)?", "dex(?:terity)?", "con(?:stitution)?", "int(?:elligence)?", "wis(?:dom)?", "cha(?:risma)?"))}, **{said: (52, n) for n, said in enumerate(SKILLS)},
            "(?:all )?sav(?:es?|ing throws?)": (40, 0), "regen(?:eration)?": (51, 0), "ac|armou?r class": (1, 0), "attack(?: bonus)?": (56, 0), "enhancement(?: bonus)?": (6, 0)}  # "+4 int" is no better blade
_THESE = "|".join(f"(?:{said})" for said in NUMBERED)
EXACT = re.compile(rf"\+\s?(?P<n>\d{{1,2}})\s+(?:to\s+|in\s+|on\s+|of\s+)?(?:all\s+)?(?P<what>{_THESE})(?![\w-])(?:\s+(?:skill|bonus|score))?|(?<![\w-])(?P<what2>{_THESE})\s*\+\s?(?P<n2>\d{{1,2}})\b", re.I)
MIGHTY, SHIELDED, SOAKS = Gift(45, where=BOWS), Gift(39, 0, tuple(range(12)), where=WORN), Gift(22, 0, tuple(range(1, 5)), where=WORN)


class Theme(NamedTuple):
    key: str
    said: str      # a pattern for what people say when they want it
    gifts: tuple   # what belongs to it, the most telling first
    glow: int | None = None  # row of iprp_visualfx.2da: what plays around the blade
    first: int = 1  # so many of its gifts it has in any case, if the price allows it
    who: int = 0    # the row of a class in classes.2da, if somebody named one: only then it may have one of its spells more
    ward: bool = False  # "against fire" keeps the fire away, and doesn't burn
    lead: int | None = None  # the row of an ability, if somebody named it: "of wisdom"
    aside: bool = False  # only the story that somebody told is about it, so nobody misses it

    @property
    def mark(self):
        """How a blueprint remembers it"""
        return f"{'!' * self.ward}{self.key}{f':{self.who}' if self.who else ''}{f'={self.lead}' if self.lead is not None else ''}"


def shots(kind):
    """Arrows that never end, and burn or freeze: a bow itself does no such harm"""
    return Gift(61, 0, (kind,), where=BOWS)


THEMES = tuple(Theme(*row) for row in (
    ("ember", r"fires?|flam(?:e|es|ing)|burn(?:s|ing)?|embers?|heat|red dragons?", (hits(10), shots(2), resists(10), saves(9), spell(58), skill(24), immune(10), light(5)), 3),
    ("frost", r"frost|cold|ice|icy|winter|snow|freez(?:e|es|ing)", (hits(7), shots(3), resists(7), saves(3), strikes(9), ability(CON), immune(7), light(0)), 1),
    ("storm", r"storms?|lightning|thunder|electric(?:al|ity)?|sparks?", (hits(9), shots(4), resists(9), saves(7), ability(DEX), hits(13), spell(101), immune(9), light(6)), 2),
    ("venom", r"venom|poison(?:s|ous|ed)?|acid|snakes?|serpents?|spiders?|assassins?", (strikes(19), hits(6), saves(13), resists(6), Gift(37, 3, (0,), where=WORN), skill(8), strikes(6), ability(CON)), 0),
    ("dawn", r"dawn|holy|divine|light|sun|undead|evil|vampires?|clerics?|priests?|paladins?|heal(?:s|ing)?", (hits(8), against(24), saves(12), HEALS, ability(WIS), light(6), resists(11), spell(32)), 5),
    ("grave", r"graves?|death|dead|necroman(?:cy|cers?)|shadows?|darkness|souls?", (hits(11), saves(4), resists(11), DARK, saves(8), Gift(37, 1, (0,), where=WORN), skill(24), Gift(37, 9, (0,), where=WORN)), 6),
    ("blood", r"blood|life|vampiric|berserkers?|barbarians?|wounds?", (DRINKS, HEALS, ability(CON), CRUSHES, saves(5), skill(4), ability(STR)), 6),
    ("stone", r"stone|earth|mountains?|dwar(?:f|ves|ven)|constitution|health|defen[cs]e|protection|guardians?|tough(?:ness)?", (GUARDS, ability(CON), Gift(41, 1), SOAKS, skill(3), CRUSHES, resists(0), HEALS), None),
    ("wind", r"winds?|air|speed|monks?|swift(?:ness)?|quick(?:ness)?|fast|haste|archers?|agil(?:e|ity)|dexterity", (ability(DEX), Gift(41, 3), skill(21), HASTE, FREE, hits(13), EVADES, skill(17)), None),
    ("silence", r"silen(?:ce|t)|stealth|hid(?:e|es|den|ing)|sneak(?:ing|y)?|thie(?:f|ves)|rogues?|night", (skill(8), skill(5), ability(DEX), DARK, skill(9), skill(2), EVADES, Gift(37, 0, (0,), where=WORN)), None),
    ("tongue", r"charm(?:ing)?|charisma|songs?|bards?|music|nobles?|persua(?:de|sion|sive)|sorcer(?:er|ess)(?:e?s)?|kings?|queens?", (ability(CHA), skill(12), skill(11), skill(23), saves(11), skill(20), hits(13)), None),
    ("mind", r"minds?|wizards?|mages?|magic users?|spells?|lore|knowledge|clever|intelligence|scholars?|arcane", (ability(INT), skill(16), skill(7), saves(11), SHIELDED, skill(1), hits(5)), None),
    ("wild", r"wild|nature|animals?|beasts?|druids?|rangers?|hunt(?:s|er|ers|ing)?|forests?|wolves|wolf", (ability(WIS), skill(0), skill(6), skill(17), against(8), HEALS, spell(3)), None),
    ("might", r"might|strength|strong|giants?|ogres?|orcs?|warriors?|fighters?|soldiers?", (ability(STR), CRUSHES, skill(3), against(18), against(14), Gift(41, 1), skill(24), hits(0)), None),
    ("luck", r"luck(?:y)?|fortune|gambl(?:ers?|ing)|chance|fate", (saves(), skill(20), CRUSHES, EVADES, skill(13), Gift(41, 3), KEEN, hits(12)), None),
    ("tide", r"sea|water|tides?|ocean|rivers?|sailors?|pirates?|drown(?:ed|ing)", (resists(7), hits(7), FREE, ability(CON), skill(21), saves(3), skill(3), hits(0)), 1),
    ("eye", r"eyes?|sight|wis(?:dom|e)|see(?:s|ing)?|watch(?:ful|es|ing)?|truth|vigilan(?:ce|t)|scouts?", (skill(17), skill(14), ability(WIS), DARK, SEES, saves(11), skill(6), KEEN), None),
    ("oath", r"oaths?|honou?r|courage|bravery|knights?|fear|justice|loyal(?:ty)?", (GUARDS, saves(8), Gift(41, 2), hits(8), skill(3), ability(CHA), Gift(37, 5, (0,), where=WORN), resists(12)), 5),
))
KNOWN = {theme.key: theme for theme in THEMES}
CALLED = {"ember": "fire", "frost": "frost", "storm": "lightning", "venom": "poison", "dawn": "light", "grave": "death", "blood": "blood", "stone": "stone", "wind": "speed", "silence": "silence", "tongue": "charm", "mind": "the mind", "wild": "nature",
          "might": "strength", "luck": "luck", "tide": "the sea", "eye": "sight", "oath": "courage"}  # as an answer says it
CASTERS = ((r"sorcer(?:er|ess)", 9), (r"wizards?|mages?|magic users?", 10), (r"clerics?|priest(?:ess)?", 2), (r"druid(?:ess)?", 3), (r"bards?", 1), (r"paladins?", 6), (r"rangers?", 7))
_kept = lambda damage, throw: (Gift(23, damage, POOR), Gift(40, throw), Gift(20, damage, (1, 2, 3)), ability(CON), HEALS)
WARDS = {"ember": _kept(10, 9), "frost": _kept(7, 3), "storm": _kept(9, 7), "venom": (Gift(40, 13), Gift(37, 3, (0,)), Gift(23, 6, POOR), Gift(40, 1), ability(CON), HEALS), "tide": _kept(7, 3),
         "grave": (Gift(40, 4), Gift(23, 11, POOR), Gift(37, 1, (0,)), Gift(37, 9, (0,)), ability(CON), HEALS), "oath": (Gift(40, 8), Gift(37, 5, (0,)), Gift(41, 2), ability(WIS), HEALS), "tongue": (Gift(40, 11), Gift(37, 0, (0,)), Gift(41, 2), ability(WIS))}
AGAINST = re.compile(r"\b(?:against|resist(?:s|ant|ance)?(?:\s+(?:to|against))?|protect(?:s|ed|ing|ion)?(?:\s+[\w']+){0,2}?\s+(?:from|against)|immun(?:e|ity)\s+(?:to|against)|wards?\s+(?:off|against)|safe\s+from)\s+(?:(?:the|all|any)\s+)?(?:[\w']+(?:\s*,\s*|\s+(?:and|or)\s+))*$", re.I)


def warded(theme):
    return theme._replace(gifts=WARDS[theme.key], glow=None, first=1, ward=True) if theme.key in WARDS and not theme.ward else theme


def for_class(theme, who):
    """Its magic for a class that casts spells: one of them more a day, and the lesser ones of who has only those"""
    return theme._replace(who=who, gifts=tuple(dict.fromkeys((*theme.gifts[:2], Gift(SLOTS, who, tuple(range(1, 5 if who in (6, 7) else 7 if who == 1 else 10))), *theme.gifts[2:]))))


def leading(theme, which):
    """An ability that somebody named comes first, whatever else belongs to its theme"""
    return theme._replace(lead=which, gifts=(ability(which), *(gift for gift in theme.gifts if gift != ability(which))))


def of_marks(words):
    """The themes that a blueprint remembers"""
    out = []
    for hit in re.finditer(r"(!?)([a-z]+)(?::(\d+))?(?:=(\d))?", words):
        if theme := KNOWN.get(hit[2]):
            theme = warded(theme) if hit[1] else leading(theme, int(hit[4])) if hit[4] else theme
            out.append(for_class(theme, int(hit[3])) if hit[3] else theme)
    return tuple(out)


def both(themes):
    """One theme of several: "against fire and poison" has something of each"""
    gifts = [theme.gifts[n] for n in range(max(len(theme.gifts) for theme in themes)) for theme in themes if n < len(theme.gifts)]
    return themes[0] if len(themes) == 1 else themes[0]._replace(gifts=tuple(dict.fromkeys(gifts)), first=len(themes))


def heard(words):
    """[Theme] that these words name, in their order: "against fire", "for a wizard", "of frost" """
    out = []
    for theme in THEMES:
        if hit := re.search(rf"(?<![\w-])(?:{theme.said})(?![\w-])", words, re.I):
            who = next((n for said, n in CASTERS if re.fullmatch(said, hit[0], re.I)), 0)
            theme = leading(theme, ABILITIES.index(hit[0].lower())) if hit[0].lower() in ABILITIES else theme
            out.append((hit.start(), warded(theme) if AGAINST.search(words[:hit.start()]) else for_class(theme, who) if who else theme))
    return [theme for _, theme in sorted(out, key=lambda pair: pair[0])]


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

    def main(self, item, best, share):
        """How well a weapon strikes or an armor protects, before it does anything else. That goes by the rarity alone, for this is what a player looks at first: the best that the level allows is reckoned out once, and each rarity
        has its part of it. By price alone a common blade put all of its gold into that and was better than a legendary one -> [its entry], or [] for what has no such thing"""
        base = int(item["BaseItem"])
        gift = {ARMS: BETTER, BOWS: AIMED, WORN: GUARDS if self.column(base) in (6, 7) else None}[self.kind(base)]
        steps = self.made(gift, base) if gift else []
        top = sum(self.book.price(item | {"PropertiesList": [entry]}) <= best for entry in steps)
        at = max(1, int(top * (0.25 + share / 200) + 0.5))
        return next(([entry] for entry in reversed(steps[:at]) if self.book.price(item | {"PropertiesList": [entry]}) <= best * share // 100), [])

    def give(self, item, theme, best, its, draw, plus=0, exact=(), named=False):
        """Writes as much magic of a theme into the fields of an item as it may be worth. best: the dearest single item for its level, its: the tiers.Tier. plus: "+3" is what somebody said, and holds whatever it costs, as does each
        (effect, about, how much) of exact. named: somebody said what it is about -> those of exact that this kind of thing can't have"""
        base, most, item["PropertiesList"] = int(item["BaseItem"]), best * its.share // 100, gff.List()
        some, cannot = [], []
        if plus and (steps := next((made for gift in ({BOWS: AIMED}.get(self.kind(base), BETTER), GUARDS) if (made := self.made(gift._replace(steps=tuple(range(1, 21))), base))), None)):
            some.append([next((entry for entry in steps if int(entry["CostValue"]) == plus), steps[-1])])
        for effect, about, much in exact:
            made = self.made(Gift(effect, about, (much,)), base)
            some += [made] if made else []
            cannot += [] if made else [(effect, about, much)]
        has = lambda entry: (entry["PropertyName"], entry["Subtype"])
        worth = lambda ways, at: self.book.price(item | {"PropertiesList": [steps[n] for steps, n in zip(ways, at)]})
        own = [gift for gift in theme.gifts if self.made(gift, base)]
        if not plus and not (named and its.many == 1) and (main := self.main(item, best, its.share)) and has(main[0]) not in [has(one[0]) for one in some]:
            telling = next((steps for gift in own[:TELLING] if worth([steps := self.made(gift, base)], [0]) <= most), None) if named else None
            some[:0] = [main] if not telling or worth([main, telling], [0, 0]) <= most else []  # who asked for a blade of fire wants it to burn, and only then to be a better blade
        own, rest = own[:theme.first], own[theme.first:]
        draw.shuffle(rest)
        for gift in (*own, *rest, *([MIGHTY] if self.kind(base) == BOWS else [])):  # each begins as weak as it can be, and what is too dear even then is left out
            if len(some) < its.many and (steps := self.made(gift, base)) and has(steps[0]) not in [has(one[0]) for one in some] and worth([*some, steps], [0] * (len(some) + 1)) <= most:
                some.append(steps)
        if not some and own:  # so poor is no magic of it: the cheapest then
            some = [min((self.made(gift, base) for gift in (*own, *rest)), key=lambda steps: worth([steps], [0]))]
        at, still = [0] * len(some), {*range(len(some))}
        while still:  # whichever is weakest now comes next, and what the find is known for goes ahead
            n = min(still, key=lambda n: ((at[n] + 1) * (1 if n < TELLING else 3) / len(some[n]), n))
            if at[n] + 1 < len(some[n]) and worth(some, [*at[:n], at[n] + 1, *at[n + 1:]]) <= most:
                at[n] += 1
            else:
                still.discard(n)
        item["PropertiesList"] = gff.List([steps[n] for steps, n in zip(some, at)])
        return cannot

    def without(self, item, themes):
        """What of these themes isn't on it -> [(theme, the entry that it would be known for, or None if such a thing has no use for any of it)]: a sword can't be of darkness, and a bow of fire was too dear to shoot any"""
        has = {(int(one["PropertyName"]), int(one["Subtype"])) for one in item["PropertiesList"]}
        first = lambda theme: next((steps[0] for gift in theme.gifts if (steps := self.made(gift, int(item["BaseItem"])))), None)
        return [(theme, entry) for theme in themes if not theme.aside and (not (entry := first(theme)) or (int(entry["PropertyName"]), int(entry["Subtype"])) not in has)]

    def glows(self, item, theme):
        """What plays around a blade, which costs nothing"""
        if theme.glow is not None and self.allowed(83, int(item["BaseItem"])) and theme.glow < len(self.book.rows("iprp_visualfx")):
            item["PropertiesList"] = gff.List([*item["PropertiesList"], gff.Struct(0, PropertyName=Word(83), Subtype=Word(theme.glow), CostTable=Byte(0), CostValue=Word(0), Param1=Byte(NONE), Param1Value=Byte(0), ChanceAppear=Byte(100))])
