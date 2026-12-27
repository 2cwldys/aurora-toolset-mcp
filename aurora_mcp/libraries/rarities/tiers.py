"""The rarities of a module: what they are called, their colors, how often one is found, from which level on, and how much magic is in it. They stand in the variables of the module, one line for each, so whoever has a server
changes them in the toolset, or says it in a sentence: "the rarity Legendary is gold, one in 200, from level 12". Library "rarities"."""
import re
from typing import NamedTuple

import colortext
from module_check import variables_of, with_variables

NAME = "AU_RARITY_"  # AU_RARITY_1 is the plainest. The script au_rare reads only the number at the beginning of the line: StringToInt stops where the digits end
ALL = 1000
MOST = 9


class Tier(NamedTuple):
    name: str
    color: str  # as colortext has it: "purple" or "#ff8800"
    often: int  # so many of 1000 finds
    level: int  # by chance only from this level on
    share: int  # how many of 100 parts of what the dearest single find for a level may be worth

    @property
    def many(self):
        """How many effects it has, if the price allows them"""
        return 1 + round(self.share / 25)

    def written(self):
        return f"{self.often} in {ALL}, {self.name}, {self.color}, from level {self.level}, {self.share} % of the magic"

    def of(self, words):
        """Words in its color"""
        return f"<{self.color}>{words}</{self.color}>"


USUAL = (Tier("Common", "white", 600, 1, 10), Tier("Uncommon", "green", 250, 1, 25), Tier("Rare", "blue", 100, 3, 45), Tier("Epic", "purple", 40, 7, 70), Tier("Legendary", "orange", 10, 12, 100))
LINE = re.compile(rf"\s*(?P<often>\d+)\s+in\s+{ALL}\s*,\s*(?P<name>[^,]+?)\s*,\s*(?P<color>[^,]+?)\s*,\s*from level\s+(?P<level>\d+)\s*,\s*(?P<share>\d+)\s*%.*", re.I)


def of_module(info):
    """[Tier] of a module by the fields of its module.ifo, or the usual ones if it has none of its own"""
    had = variables_of(info)
    lines = [(name, str(had[name])) for n in range(1, MOST + 1) if (name := f"{NAME}{n}") in had]
    if broken := [f'{name} is "{line}"' for name, line in lines if not LINE.fullmatch(line) or not colortext.rgb(LINE.fullmatch(line)["color"])]:
        raise ValueError(f"A rarity in the variables of the module can't be read: {'; '.join(broken)}. Such a line is \"{USUAL[3].written()}\". Nothing was changed.")
    return [Tier(hit["name"], hit["color"].lower(), int(hit["often"]), int(hit["level"]), int(hit["share"])) for _, line in lines for hit in [LINE.fullmatch(line)]] or [*USUAL]


def into_module(info, tiers):
    """Writes them into the fields of a module.ifo -> whether anything is another now"""
    had = {name: str(value) for name, value in variables_of(info).items() if re.fullmatch(rf"{NAME}\d", name)}
    new = {f"{NAME}{n}": tier.written() for n, tier in enumerate(tiers, 1)}
    if had != new:
        with_variables(info, new, gone=lambda name: name in had)
    return had != new


def spread(names):
    """Rarities that somebody only named, from the plainest to the best: how often, how strong and in which color as with the usual ones"""
    if len(names) == 1:
        return [USUAL[-1]._replace(name=names[0])]
    colors, last = ("white", "green", "blue", "purple", "orange", "red", "gold", "pink", "cyan"), len(names) - 1
    out = []
    for n, name in enumerate(names):
        at = n * (len(USUAL) - 1) / last
        low, part = USUAL[int(at)], at - int(at)
        high = USUAL[min(int(at) + 1, len(USUAL) - 1)]
        between = lambda what: round(getattr(low, what) + (getattr(high, what) - getattr(low, what)) * part)
        out.append(Tier(name, colors[n] if part or len(names) > len(USUAL) else low.color, between("often"), between("level"), between("share")))
    every = sum(tier.often for tier in out)
    return whole([tier._replace(often=max(1, round(tier.often * ALL / every))) for tier in out])


def whole(tiers):
    """The plainest is found as often as the others leave it: together they are all finds"""
    rest = ALL - sum(tier.often for tier in tiers[1:])
    if rest < 0:
        raise ValueError(f"All but the plainest rarity are {ALL - rest} in {ALL} together, which is more than all finds: make one of them rarer first. Nothing was changed.")
    return [tiers[0]._replace(often=rest), *tiers[1:]]


# ---- what somebody says about them ------------------------------------------------------------------
_WORD = r"(?:rarit(?:y|ies)|tiers?)"
ASKS = re.compile(rf"\b(?:which|what|list|show|tell)\b[^.!]*\b(?:{_WORD}|(?:rare|unique) (?:finds?|items?|things?)|finds?)\b|^\s*(?:please\s+)?(?:list|which|how\s+many|what|(?:show|tell)\s+(?:me\s+|us\s+)?(?:all|the|my|our|every|which|what))\b", re.I)
ABOUT = re.compile(rf"\b{_WORD}\b", re.I)
RESET = re.compile(rf"\b(?:reset|restore|undo)\b.*\b{_WORD}\b|\b{_WORD}\b.*\b(?:normal|usual|default|standard|reset|as\s+(?:before|they\s+were))(?:\s+(?:again|ones?))?\s*[.!]?$|\bback\s+to\s+(?:the\s+)?(?:normal|usual|default|standard|old)\s+{_WORD}\b", re.I)
CHANCE = re.compile(r"\b(?:one|1)\s+(?:in|out of|of)\s+(?:every\s+)?(?P<of>\d[\d,.]*)\b|\b(?P<many>\d+)\s+(?:in|out of|of)\s+(?:every\s+)?(?P<all>\d[\d,.]*)\b|\b(?P<part>\d+(?:\.\d+)?)\s*(?:%|percent)(?!\s*(?:of the )?(?:magic|power|strong))", re.I)
STRONG = re.compile(r"\b(?P<share>\d+)\s*(?:%|percent)\s*(?:of the )?(?:magic|power|strong)", re.I)
LEVEL = re.compile(r"\b(?:from|at|above|only|for)?\s*(?:level|lvl)\s*(?P<level>\d+)", re.I)
LISTED = re.compile(rf"\bthe\s+(?:only\s+)?{_WORD}\s+(?:are|shall be|should be)(?:\s+called)?\s*:?\s+(?P<names>.+)", re.I)
RENAMED = re.compile(rf"\b(?:rename|call)\s+(?:the\s+)?(?:{_WORD}\s+)?(?P<old>[\w' -]+?)\s+(?:to|into|as)\s+(?P<new>[\w' -]+)|\b{_WORD}\s+(?P<old2>[\w'-]+)\s+(?:is|shall be|should be)\s+(?:now\s+)?called\s+(?P<new2>[\w' -]+)", re.I)
NEXT = re.compile(r"\s*,?\s+(?:and|but)\s+(?:(?:it|that)\s+)?(?:is|has|comes?|gets?|becomes?|from)\b", re.I)  # "is called Heroic and is pink"
AWAY = re.compile(rf"\b(?:remove|delete|no|without)\s+(?:the\s+)?{_WORD}\s+(?P<name>[\w'-]+(?:\s+(?-i:[A-Z])[\w'-]*)*)", re.I)
ONE = re.compile(rf"\b(?P<new>(?:add|make|a new|new|another)\s+(?:an?\s+)?(?:new\s+)?)?(?:the\s+)?{_WORD}\s+(?:called\s+|named\s+)?[\"']?(?P<name>[\w'-]+(?:\s+(?-i:[A-Z])[\w'-]*)*)[\"']?", re.I)
COLOR = re.compile(rf"(?<![\w#])(?P<color>#(?:[0-9a-f]{{6}}|[0-9a-f]{{3}})|{'|'.join(sorted(colortext.KNOWN, key=len, reverse=True))})(?![\w-])", re.I)


_BE = r"(?:is|are|be|becomes?|shall\s+be|should\s+be|gets?|to|into|now)"
_THINGS = r"(?:'s)?(?:\s+(?:items?|finds?|things?|ones?|names?|colou?rs?))?"


def meant(tiers, words):
    """A sentence that only names a rarity, in the words that changed() knows: "legendary should be gold" -> "the rarity Legendary is gold". And one with several of them as so many -> [sentences]"""
    names = "|".join(re.escape(tier.name) for tier in sorted(tiers, key=lambda tier: -len(tier.name)))
    what = rf"(?:{COLOR.pattern}|(?:one|1)\s+in\s+\d[\d,.]*|\d+(?:\.\d+)?\s*(?:%|percent)(?:\s+of\s+the\s+magic)?|(?:only\s+)?from\s+level\s+\d+(?:\s+on)?)"
    words = words.strip(" .!")
    for said in (rf"(?:please\s+)?(?:(?:make|turn|paint|colou?r|show)\s+)?(?:all\s+)?(?:the\s+)?(?:colou?r\s+of\s+)?(?P<name>{names}){_THINGS}\s+(?:{_BE}\s+)*(?P<what>{what})", rf"(?:please\s+)?(?:change|set|make)\s+(?:the\s+)?colou?r\s+of\s+(?:all\s+)?(?:the\s+)?(?P<name>{names}){_THINGS}\s+(?:{_BE}\s+)*(?P<what>{what})"):
        if hit := re.fullmatch(said, words, re.I):
            return [f"the rarity {hit['name']} is {hit['what']}"]
    if hit := re.fullmatch(rf"(?:please\s+)?(?:(?P<away>remove|delete)|rename)\s+(?:the\s+)?(?P<name>{names})(?:\s+(?:to|as|into)\s+(?P<to>[\w' -]+))?", words, re.I):
        if hit["away"] or hit["to"]:
            return [f"remove the rarity {hit['name']}" if hit["away"] else f"rename the rarity {hit['name']} to {hit['to']}"]
    if hit := re.fullmatch(rf"(?:the\s+)?(?:{_WORD}\s+)?(?P<name>{names})\s+(?:is|shall\s+be|gets?)\s+(?:removed|deleted|gone|dropped|not\s+needed|away)(?:\s+(?:any\s*more|now))?", words, re.I):
        return [f"remove the rarity {hit['name']}"]
    if hit := re.fullmatch(rf"(?:please\s+)?add\s+(?P<name>[\w' -]+?)\s+as\s+(?:an?\s+)?(?:new\s+)?{_WORD}\s*(?:[:,]\s*(?P<more>.+))?", words, re.I):
        return [f"add a rarity {hit['name'][:1].upper()}{hit['name'][1:]}{': ' + hit['more'] if hit['more'] else ''}"]
    if (hit := re.fullmatch(rf"(?P<name>[A-Za-z][\w' -]{{1,30}}?)\s*:\s+(?P<more>{what}(?:\s*,\s*{what.replace('?P<color>', '?:')})*)", words, re.I)) and not ABOUT.search(hit["name"]):  # "Mythic: red, 1 in 500"
        known = re.fullmatch(names, hit["name"], re.I)
        return [f"the rarity {hit['name']} is {hit['more']}" if known else f"add a rarity {hit['name']}: {hit['more']}"]
    if hit := re.search(rf"\b(?:add|make)\s+(?:the\s+|two\s+|new\s+|more\s+)*(?:rarities|tiers)\s+(?P<all>.+)", words, re.I):
        return [f"add a rarity {name.strip()}" for name in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", hit["all"]) if name.strip()]
    if not ABOUT.search(words) or LISTED.search(words):
        return [words]
    first, *more = re.split(rf"\s*(?:[,;]\s*(?:and\s+)?|\s+and\s+)(?=(?:the\s+)?(?:{_WORD}\s+)?(?:{names})\s+(?:{_BE}|from|has)\b)", words, flags=re.I)
    return [first, *(one if ABOUT.search(one) else f"the rarity {re.sub(r'(?i)^the ', '', one)}" for one in more)]


def alike(tiers):
    """Those that nobody can tell apart in the game: [(name, name, color)]"""
    return [(one.name, other.name, one.color) for n, one in enumerate(tiers) for other in tiers[n + 1:] if colortext.rgb(one.color) == colortext.rgb(other.color)]


def named(tiers, name):
    """The number of a rarity by its name, from 0, or None"""
    return next((n for n, tier in enumerate(tiers) if tier.name.lower() == name.strip().strip("\"'").lower()), None)


def there_are(tiers):
    return f"There are: {', '.join(tier.name for tier in tiers)}"


def changed(tiers, words):
    """What a sentence makes of the rarities -> ([Tier], {old name: new name}), or None if it says nothing about them"""
    if RESET.search(words):
        return [*USUAL], {}
    if hit := LISTED.search(words):
        names = [name.strip(" .\"'") for name in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", hit["names"].strip(" ."))]
        if not all(names) or len({name.lower() for name in names}) < len(names) or len(names) > MOST:
            raise ValueError(f"The rarities need 1 to {MOST} names, each another one, from the plainest to the best: \"the rarities are Worn, Fine, Storied and Mythic\". Nothing was changed.")
        colors = {}
        for n, name in enumerate(names):  # "Poor (gray)"
            if behind := re.fullmatch(rf"(?P<name>.+?)\s*(?:\((?P<in>[^()]*)\)|[:=]\s*(?P<is>.+)|\s+in\s+(?P<of>{COLOR.pattern.replace('?P<color>', '?:')}))", name, re.I):
                if not (color := COLOR.fullmatch((behind["in"] or behind["is"] or behind["of"] or "").strip())):
                    raise ValueError(f"{name!r} can't be read. Say the names first, with a color behind each if you like: \"the rarities are Worn (gray), Fine (green) and Mythic (red)\", and all else about one of them after that. Nothing was changed.")
                names[n], colors[n] = behind["name"], color["color"].lower()
        return [tier._replace(color=colors.get(n, tier.color)) for n, tier in enumerate(spread(names))], {}
    if (hit := RENAMED.search(words)) and (n := named(tiers, hit["old"] or hit["old2"])) is not None:
        new, *more = NEXT.split(hit["new"] or hit["new2"], maxsplit=1)
        new, more = new.strip(" .\"'"), f"{' '.join(more)} {words[hit.end():]}"
        if named(tiers, new) not in (None, n):
            raise ValueError(f"There is a rarity {new} already. Nothing was changed.")
        there = [*tiers[:n], tiers[n]._replace(name=new), *tiers[n + 1:]]
        return (changed(there, f"rarity {new} {more}") or [there])[0], {tiers[n].name: new}
    if hit := AWAY.search(words):
        n = named(tiers, hit["name"])
        if n is None or len(tiers) < 2:
            raise ValueError(f"{'There is no rarity ' + hit['name'] if n is None else 'It is the only one left'}. {there_are(tiers)}. Nothing was changed.")
        return whole([*tiers[:n], *tiers[n + 1:]]), {tiers[n].name: tiers[max(0, n - 1)].name if n else tiers[1].name}
    if not (hit := ONE.search(words)):
        return None
    n, rest = named(tiers, hit["name"]), words[:hit.start()] + " " + words[hit.end():]
    if n is None:
        words_ = hit["name"].split()  # "the rarity Epic Blue" is no name, "the rarity legendary is" neither
        n = named(tiers, words_[0])
        rest = " ".join(words_[1:]) + rest if n is not None else rest
    if n is None and not hit["new"]:
        raise ValueError(f"There is no rarity {hit['name']!r}. {there_are(tiers)}. \"add a rarity {hit['name']}: red, one in 1000, from level 20\" makes it. Nothing was changed.")
    if n is None and len(tiers) == MOST:
        raise ValueError(f"There are {MOST} rarities already, and no more than that. Nothing was changed.")
    level, strong = LEVEL.search(rest), STRONG.search(rest)
    color, chance = COLOR.search(STRONG.sub(" ", rest)), CHANCE.search(STRONG.sub(" ", rest))  # "60 % of the magic": magic is a color, too
    new = {}
    if color:
        new["color"] = color["color"].lower()
    if chance:
        number = lambda text: float(re.sub(r"[,.](?=\d{3}\b)", "", text))
        of = 1 / number(chance["of"]) if chance["of"] else int(chance["many"]) / number(chance["all"]) if chance["many"] else float(chance["part"]) / 100
        if not 1 / ALL <= of <= 1:
            raise ValueError(f"One in {ALL} is the rarest there can be. Nothing was changed.")
        new["often"] = round(of * ALL)
    if level:
        new["level"] = int(level["level"])
    if strong:
        if int(strong["share"]) > 100:
            raise ValueError("100 % is all the magic that a single thing may have for its level, so no rarity can have more. Nothing was changed.")
        new["share"] = int(strong["share"])
    if n is not None:
        if not new:
            return None
        some = [*tiers[:n], tiers[n]._replace(**new), *tiers[n + 1:]]
        if not n and "often" in new and len(tiers) > 1:  # the plainest one: the others give or take, each by its part
            left, others = ALL - new["often"], sum(tier.often for tier in tiers[1:]) or 1
            some = [some[0], *(tier._replace(often=max(1, round(tier.often * left / others))) for tier in some[1:])]
        return whole(some), {}
    best = tiers[-1]
    often = new.get("often", max(1, best.often // 5))
    at = next((k for k, tier in enumerate(tiers) if k and tier.often < often), len(tiers))  # it stands where its chance puts it, and what nobody said about it lies between its neighbors
    level, share = ((tiers[at - 1].level + tiers[at].level + 1) // 2, (tiers[at - 1].share + tiers[at].share) // 2) if at < len(tiers) else (min(40, best.level + 5), 100)
    color = next(one for one in ("red", "gold", "pink", "cyan", "crimson", "lime", "silver", "teal", "copper", "lavender") if one not in {tier.color for tier in tiers})
    return whole([*tiers[:at], Tier(hit["name"].strip(), **{"color": color, "often": often, "level": level, "share": share} | new), *tiers[at:]]), {}


def listed(tiers):
    """What the rarities are, a line for each"""
    return [f"- {n}. {tier.name}: {tier.color}, {tier.often} in {ALL} finds, by chance from level {tier.level} on, worth up to {tier.share} % of the dearest single find for a level" for n, tier in enumerate(tiers, 1)]
