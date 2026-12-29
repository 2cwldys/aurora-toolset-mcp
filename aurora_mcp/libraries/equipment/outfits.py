"""A whole outfit from one sentence: "a knight in silver plate with a winged helmet, clawed gauntlets, boots with spurs, a belt with pouches, a gold ring with a ruby and an amulet like a sun". Takes such things out of
a sentence, says what each looks like, and gives the armor the same look where others see it in their place: boots as its shins and feet, gauntlets as its hands, a belt as its belt. armory.py makes what is
understood here. One thing more is an entry in THINGS, one ornament more an entry in ornaments.EXTRAS"""
import re
from typing import NamedTuple

from nwn import gff
from nwn.types import Gender, GenderedLanguage, Language

import armorforms as forms
import armory
import doll
import dyelayers
import forge
import modelbox
import ornaments
import palette
import wardrobe
from module_check import load_gff
from shelf import Thing, bench


class Sort(NamedTuple):
    words: str         # what people call such a thing
    place: str         # where it goes, of slots.SLOTS
    base: str          # its label in baseitems.2da
    parts: tuple = ()  # of SEEN: what of the armor others see in its place


SASH = r"sash(?:es)?"  # a belt of cloth
THINGS = {
    "helmet": Sort(r"(?:great ?|war ?)?helm(?:et)?s?|sallets?|armets?|bascinets?", "head", "helmet"),
    "boots": Sort(r"boots?|shoes?|sabatons?|sandals?|slippers?|footwear", "boots", "boots", ("shin", "foot")),
    "gloves": Sort(r"gloves?|gauntlets?|mittens?", "arms", "gloves", ("hand",)),
    "bracers": Sort(r"bracers?|vambraces?|wrist ?guards?|arm ?guards?|bracelets?", "arms", "bracer", ("fore",)),
    "belt": Sort(rf"belts?|girdles?|{SASH}", "belt", "belt", ("belt",)),
    "ring": Sort(r"(?:signet |seal |finger )?rings?|signets?", "left ring", "ring"),
    "amulet": Sort(r"amulets?|necklaces?|pendants?|medallions?|talismans?|lockets?|torcs?|periapts?|scarabs?|(?:un)?holy symbols?|brooch(?:es)?", "neck", "amulet"),
}
SEEN = {"shin": "shins", "foot": "feet", "hand": "hands", "fore": "forearms", "belt": "belt"}  # pieces of armorforms.PIECES in words
OUTFIT = "outfit: "  # so begins the sentence of an item that belongs to one: OUTFIT, its armor or nothing; one thing; another thing
JOINT = r"(?:and|with|in|wearing|wears?|has|have|having|holding|holds?|carrying|carries|plus|also|both)"
CUT = re.compile(rf"\s*[,;]\s*(?:{JOINT}\s+)*|\s+{JOINT}(?:\s+{JOINT})*\s+", re.I)
LEAD = rf"^(?:(?:{JOINT}|an?|the|some|his|her|its|their|my|own|matching|(?:an? )?(?:pair|set)s? of)\s+)+"
DEALS = r"(?:sell|mak|mend|repair|polish|clean|buy|steal|stole|forg|carv|collect|trad|los|seek|want|need)\w*"  # "a merchant who sells rings and amulets" wears none of them
NONE = rf"\b(?:who|that|which|whose|{DEALS}|no|not|without|nothing|many|several|dozen\w*|hundred\w*)\b"
NOT_WORN = NONE[:-3] + r"|of|on|at|under|over|from|to|for|into|by|about|is|are|was|an?|the|his|her|their|its|key|nose|ear|lip|napkin|two|three|four|five|six)\b"  # "the lord of the rings", "a dagger at his belt"
BEHIND = r"^(?:of|like|made|shaped|formed|looking like|(?:that|which) looks? like|on an?|set|decorated|adorned|from)\b"  # all else behind the word makes another thing of it: "a belt buckle", "ring mail"
ELSEWHERE = rf"\b(?:around|beside|near|nose|ears?|lips?|pockets?|fires?|stones|mushrooms|candles|{armory.SLOTS['chest']}|back|tabard|shoulders?)\b"  # "a ring of stones", "a holy symbol on the chest"
FILL = (r"\b(?:an?|the|with|and|of|in|on|its|his|her|their|has|having|made|from|like|shaped?|form(?:ed)?|look(?:s|ing)?|that|which|is|are|set|decorated|adorned|very|some|two|pair|heavy|light|sturdy|simple|plain|old|new|worn|fine|nice|good|large|small|tiny|big|huge|long|high|"
        r"tall|short|wide|narrow|broad|thick|thin|sharp|round|own|custom|special|unique|matching|shiny|shining|polished|gleaming|head|emblem|crest|sign|symbol|seal|stamp|engraved|carved|cut|out|single|each|fingers?|knuckles?|toes?|heels?|ankles?|cuffs?|hanging)\b")
SOFT = r"leather\w*|hide|suede|snakeskin|cloth|silk\w*|wool\w*|felt|velvet|linen"
HARD = r"metal|iron|plated?|armou?red|mail"
IRON, CLOTH = r"gauntlets?|sabatons?", r"gloves?|mittens?|shoes?|sandals?|slippers?"  # what they are made of if nobody says it. Boots are like the armor: greaves under plate
EDGES = r"trims?|trimmings?|edges?|edging|borders?|buckles?|studs|rivets|clasps?|fittings|laces|settings?|soles?"
COLORS = rf"(?:{armory.SHADES})(?:[ -](?:{armory.SHADES}))*"


class Want(NamedTuple):
    """One thing of an outfit, and what was said of it"""
    what: str                      # of THINGS
    said: str                      # the user's own words: "boots with spurs". They are read again whenever something about it changes
    noun: str = ""                 # as the user called it: gauntlets
    more: frozenset = frozenset()  # of ornaments.EXTRAS, "runes" and "scrolls", "cord" and "beads" of an amulet, "seal" of a ring
    color: str = ""                # of most of it
    trim: str = ""                 # of its edges and buckles, and of what sits on it
    stuff: str = ""                # "soft" or "hard"
    sign: str = ""
    stone: str = ""                # of ornaments.STONES, or the color of a gem that has no name
    odd: tuple = ()                # words that only its name has
    magic: str = ""                # the thing of the game that it begins as, with its properties
    helm: object = None            # of a helmet its armory.Order
    model: str = ""                # the one from Blender that it has the form of, as forge.py keeps it

    @property
    def own(self):
        """Whether the game has nothing that looks like that"""
        return bool(self.more or self.sign or self.stone or self.trim or self.model or self.helm and self.helm.helm_more)

    @property
    def title(self):
        small = ("of", "the", "and", "with", "in", "a", "an", "like", "on", "from")
        said = forge.named(self.said, self.noun)
        said = said if self.what in ("boots", "gloves", "bracers") or not self.noun.endswith("s") else said.replace(self.noun, self.noun[:-1], 1)  # "two guards with horned helmets": each has one
        return " ".join(w if n and w in small else re.sub(r"(^|-)([a-z])", lambda m: m[1] + m[2].upper(), w) for n, w in enumerate(said.split()))


def both(part):
    """Such a piece as modelbox.BODY has it: a belt is one, feet are two"""
    return (part,) if part in modelbox.BODY else (f"{part}l", f"{part}r")


def shows(want):
    """The pieces of the armor in which others see a thing. A model says itself which it has: low shoes leave the shins as they are"""
    return forge.parts_in(want.model, want.what) if want.model and want.what != "helmet" else THINGS[want.what].parts


def seen(want, hidden=()):
    """What others see of a thing on somebody, in words: "shins and feet". want: or only its name of THINGS; hidden: pieces of modelbox.BODY that are under a robe"""
    return " and ".join(SEEN[part] for part in (THINGS[want].parts if isinstance(want, str) else shows(want)) if not {*both(part)} <= {*hidden})


# ---- what words say of one thing --------------------------------------------------------------------------------------------------------
def says(want, words, behind=False):
    """-> (the Want with what these words say about it, those of them that say nothing about its look). behind: they stand behind the thing, so a color alone is that of its edges"""
    if want.what == "helmet":
        text = want.said if not behind else f"{want.said} with {words}"
        order = armory.understood(text, "", "", "helmet")
        return want._replace(helm=order, more=frozenset(order.helm_more)), " ".join(w for w in order.unused if not re.fullmatch(THINGS["helmet"].words, w))
    left, more, new = f" {words} ", set(want.more), {}

    def eat(pattern, colored=False):
        """Takes the first place with such words out of the text -> (they, the color right before them), or None"""
        nonlocal left
        color = rf"(?:(?P<color>{COLORS})[ -])?" if colored else ""
        if not (hit := re.search(rf"(?<![\w-]){color}(?P<what>{pattern})(?:'s)?(?![\w-])", left)):
            return None
        left = f"{left[:hit.start()]} {left[hit.end():]}"
        return hit["what"], armory.color_in(hit["color"]) if colored and hit["color"] else ""
    if want.what == "amulet":
        if hit := eat(r"(?:on )?an? (?:[\w-]+ ){0,2}(?:cord|string|thong|strap|ribbon)|(?:leather |silk )?(?:cord|string|thong)"):
            more.add("cord")
        elif hit := eat(r"(?:on )?an? (?:[\w-]+ ){0,2}chain|chains?"):
            new |= {"color": armory.color_in(hit[0])} if armory.color_in(hit[0]) else {}
        if eat(r"beads?|beaded"):
            more.add("beads")
    if want.what in ("ring", "amulet"):
        for name, (stones, _) in ornaments.STONES.items():
            if hit := eat(stones):
                new["stone"] = name
                more |= {"beads"} if want.what == "amulet" and (name == "pearl" or hit[0].endswith("s") and name not in ("onyx",)) else set()
                break
        else:
            if hit := eat(ornaments.STONE, True):
                new["stone"] = hit[1] or "ruby"
    if want.what in ("ring", "amulet", "belt") and (found := armory.sign_in(left)):
        new["sign"] = found[0]
        eat(re.escape(found[1]))
    for name, extra in ornaments.EXTRAS.get(want.what, {}).items():
        if hit := eat(extra.words, True):
            more.add(name)
            new |= ({"trim": hit[1]} if hit[1] else {}) | ({"stuff": "soft"} if name == "fur" and not behind else {})
    for name in ("runes", "scrolls"):
        if hit := eat(armory.ORNAMENTS[name], True):
            more.add(name)
            new |= {"trim": hit[1]} if hit[1] and hit[1].endswith(armory.METALS) else {}
    if hit := eat(EDGES, True):
        new["trim"] = hit[1] or new.get("trim") or want.trim or ("gold" if hit[0].startswith(("trim", "stud", "rivet")) else "")
    if eat(SOFT):
        new["stuff"] = "soft"
    if hit := eat(HARD):
        new |= {"stuff": "hard"} | ({"color": "iron"} if hit[0] == "iron" else {})
    if color := armory.color_in(left):
        left = re.sub(rf"(?<![\w-])(?:{armory.SHADES})(?![\w-])", " ", left)
        new["trim" if behind and want.what in ("boots", "gloves", "bracers", "belt") else "color"] = color
    if "beads" in more and new.get("color") and not (new.get("stone") or want.stone):  # "a necklace of blue beads"
        new["stone"] = new.pop("color")
    if want.what == "belt":
        eat(r"studded|riveted")  # they all are
    return want._replace(more=frozenset(more), **{name: value for name, value in new.items() if value}), " ".join(re.sub(FILL, " ", re.sub(r"[^\w' -]|(?<!\w)'s\b", " ", left)).split())


def palette_thing(words, rows):
    """-> (the row of a thing that the palette has under this name, the words before it): "ruby ring of protection +1" has one behind "ruby" """
    split = words.split()
    for start in range(len(split)):
        rest = " ".join(split[start:])
        if len(split) - start > 1 and (row := wardrobe.found(rest, rows)):
            return row, " ".join(split[:start])
    return None, words


def thing(words, rows=()):
    """-> a Want for "clawed black gauntlets" or "an amulet like a sun", None if the words are about something else. rows: the items of the palette"""
    text = re.sub(LEAD, "", " ".join(words.lower().replace("’", "'").split()).strip(" .!?"))
    text = re.sub(rf"(?<=\w)( (?:{THINGS['belt'].words})) (?:(?:tied|wrapped|wound|slung) )?(?:a?round|about|at|on|over) (?:the|his|her|its|their) (?:waist|hips?|belly)$", r"\1", text)  # where else
    low, model = forge.without(text)
    if hit := re.fullmatch(rf"(.+?) (?:on|at|around|of) (?:the|his|her|its|their|both|all)(?: the| his| her| its| their)? ({'|'.join(THINGS[what].words for what in ornaments.EXTRAS if what != 'belt')})", low):  # "claws on the gloves"
        what = next(what for what in ornaments.EXTRAS if re.fullmatch(THINGS[what].words, hit[2]))
        want, odd = says(Want(what, f"{hit[2]} with {hit[1]}", hit[2]), hit[1], True)
        return want if want.more and not odd else None
    for what, sort in THINGS.items():
        for hit in re.finditer(rf"(?<![\w'-])(?:{sort.words})(?![\w'-])", low):
            before, after = low[:hit.start()].strip(), low[hit.end():].strip()
            if re.search(NOT_WORN, before) or after and not re.match(BEHIND, after) or re.search(ELSEWHERE, after):
                continue
            row, rest = palette_thing(low, rows) if what != "helmet" else (None, low)
            want = Want(what, text, hit[0], frozenset({"seal"} if re.search(r"signet|seal", hit[0]) else ()), magic=row["resref"] if row else "", model=model)
            if row:
                want, odd = says(want, rest)
            else:
                want, odd = says(want, before)
                if after:
                    want, other = says(want, re.sub(r"^of\b", "", after), re.match(r"of|like|made|shaped|from", after) is None)
                    odd = f"{odd} {other}"
            if len(before.split()) - len(says(want, before)[0].said.split()) < 9 and len(odd.split()) < 5:
                return want._replace(odd=tuple(odd.split()))
    return None


def with_more(want, words, joint, opened):
    """The Want with what the next piece of the sentence says about it, None if that is about something else. joint: the word before it, opened: whether a "with" stood behind the thing already"""
    low = " ".join(words.lower().replace("’", "'").split()).strip(" .!?")
    bare = re.sub(rf"^(?:the )?(?:shape|form|likeness) of\b|{LEAD}", "", low).strip()
    if not bare or not opened and joint != "with" and not re.match(r"the (?:shape|form|likeness) of\b", low) or re.search(NONE, bare):
        return None
    if joint != "with" and armory.is_theirs("", bare) or re.search(rf"\b(?:beard|hair|eyes?|skin|scars?|tail|{'|'.join(sort.words for sort in THINGS.values())})\b", bare):
        return None  # "a ring with a ruby and a sword": the sword is held
    bare, model = forge.without(bare)
    new, odd = says(want._replace(model=model or want.model), bare, True)
    if len(odd.split()) > 1 or odd and bare.endswith(odd) or new._replace(said="") == want._replace(said=""):
        return None  # a word before it that nobody knows is no reason to lose "a dwarven rune"
    return new._replace(said=f"{want.said} {joint if joint == 'in' else 'and' if opened else 'with'} {low}", odd=(*want.odd, *odd.split()))


# ---- what a sentence about somebody says of their things ---------------------------------------------------------------------------------------
class Piece(NamedTuple):
    joint: str  # what stands before it, as it was written
    words: str
    of: int = -1  # which of the wants it speaks of, -1 none


def apart(line, rows=()):
    """-> ([Piece] of all the line, [Want])"""
    named = re.match(r"\s*[^:,;]{2,60}:\s+", line)
    begin = named.end() if named else 0
    spots = [(begin, begin), *((hit.start(), hit.end()) for hit in CUT.finditer(line, begin) if hit.start() > begin)]
    pieces, wants, last, opened, sold = [Piece("", line[:begin])] if begin else [], [], -1, False, False
    for (a, b), end in zip(spots, [*(a for a, _ in spots[1:]), len(line)]):
        joint, words = line[a:b], line[b:end]
        how = next(iter(re.findall(r"[a-z]+", joint.lower())[-1:]), "")
        first = a == begin and not re.match(r"[\W\d]*(?:an?|the|some|his|her|in|with|wearing)\s", words, re.I) and re.search(r"[A-Z]", words[1:])  # "Captain Boots, an old cat"
        sold = sold and how in ("", "and", "also", "plus") or re.search(rf"\b{DEALS}\b", words, re.I) is not None
        want = None if first or sold or re.match(rf"(?:his|her|their|its) (?:{THINGS['belt'].words}|{THINGS['ring'].words})$", words, re.I) and how == "in" else thing(words, rows)
        if want and re.match(r"\s*(?:in|on|through) (?:his|her|their|its) (?:nose|ears?|lips?|hands?|pockets?)\b", line[end:], re.I):
            want = None
        if want:
            wants.append(want)
            last, opened = len(wants) - 1, False
            pieces.append(Piece(joint, words, last))
        elif last >= 0 and (more := with_more(wants[last], words, how, opened)):
            wants[last], opened = more, True
            pieces.append(Piece(joint, words, last))
        else:
            last, opened = -1, False
            pieces.append(Piece(joint, words))
    return pieces, wants


def without(pieces, gone):
    """The sentence again, without what is about the wants with these numbers. "With" stays before what comes next: "with a helmet and a sword" becomes "with a sword" """
    out, waits, weak = "", None, r"\W*(?:and|also|plus)?\W*"
    for joint, words, of in pieces:
        if of in gone:
            waits = joint if waits is None else waits
            continue
        if waits and re.fullmatch(weak, joint, re.I) and not re.fullmatch(weak, waits, re.I):
            joint = f" {waits.strip(' ,;')} "
        waits, out = None, f"{out}{joint if out.strip() else ''}{words}"
    return out.strip(" ,;") if gone else out


def wanted(said, rows=()):
    """The Want again that these words of its own gave"""
    _, wants = apart(said, rows)
    return wants[0] if wants else next((Want(what, said, hit[0]) for what, sort in THINGS.items() if (hit := re.search(rf"(?<![\w'-])(?:{sort.words})(?![\w'-])", said))), None)


def title_in(sentence):
    """What a thing alone is called: "Winged Helmet" of "a winged helmet", "" without one"""
    return want.title if (want := wanted(" ".join(sentence.lower().split()))) else ""


def whole(sentence, rows=()):
    """What the items of an outfit keep of a sentence: "outfit: silver plate; winged helmet; boots with spurs", "outfit: ; ring with a ruby". "" if it speaks of nothing that only this file knows"""
    pieces, wants = apart(sentence, rows)
    if not any(want.own for want in wants) or any(len(want.odd) > 1 for want in wants) or len(pieces) == 1 and wants[0].what == "helmet" and not wants[0].model:
        return ""
    armor = without(pieces, {*range(len(wants))})
    if armor and (not armory.kind_in(armor.lower()) or armory.understood(armor).unused or not armory.understood(sentence).unused):
        return ""  # it is about something else as well, or a suit of armor has all of that by itself
    return OUTFIT + "; ".join([armor, *(want.said for want in wants)])


# ---- how all of it looks ------------------------------------------------------------------------------------------------------------------
def suit_in(text):
    """What was said of the armor of an outfit, "" if it has none"""
    return text.removeprefix(OUTFIT).split("; ")[0].strip()


def order_of(text, rows=()):
    """The armory.Order of an outfit, from what its items keep of it"""
    armor, *said = text.removeprefix(OUTFIT).split("; ")
    return armory.understood(armor or "leather")._replace(things=tuple(filter(None, (wanted(one, rows) for one in said))), bare=not armor.strip())


def stuffs(order, want):
    """(whether boots, gloves or bracers are of metal for what was said of them, whether they are soft for it, whether the armor is of metal in their place: so they are if nothing was said)"""
    hard = want.stuff == "hard" or want.stuff != "soft" and bool(want.color.endswith(armory.METALS) or re.fullmatch(IRON, want.noun))
    look = order.look
    return hard, not hard and bool(want.stuff or want.color or re.fullmatch(CLOTH, want.noun)), forms.KINDS[look.kind].glove == "metal1" if want.what == "gloves" else look.form(THINGS[want.what].parts[0]) == "plate"


def alone(order, want):
    """The armory.Order of one thing of an outfit. What nobody said of it is as on the armor, for they belong together"""
    if want.model:
        return modeled(order, want)
    look, colors, sort = order.look, dict(order.colors), armory.sort_of(order.look.kind)
    trim = want.trim or colors["Metal 2"]
    if want.what == "helmet":
        helm = want.helm
        kind = helm.kind or (look.kind if sort == "metal" else "plate")
        said = helm.dyes | ({armory.hard_of(kind).title().replace("1", " 1"): helm.main} if helm.main else {})
        colors = (colors if kind == look.kind else armory.palette(kind, helm.main or "steel", {}) | {"Metal 2": trim}) | said
        return order._replace(look=helm.look._replace(kind=kind, signs={k: v for k, v in (look.signs | helm.look.signs).items() if k == "chest"}, extras=look.extras & {"runes", "studs"} | helm.look.extras, glow=helm.look.glow or look.glow),
                              colors=colors, helm=helm.helm if helm.kind or helm.helm != "mask" or re.search(forms.HELMS["mask"].words, want.said) else "knight", helm_more=tuple(sorted(want.more)), things=())
    if want.what in ("boots", "gloves", "bracers"):
        hard, soft, is_hard = stuffs(order, want)
        if hard and is_hard and want.color:
            colors |= {"Metal 1": want.color, "Metal 2": want.trim or armory.palette("plate", want.color, {})["Metal 2"]}
        elif hard and not is_hard:
            look, colors = forms.Look("plate", extras=look.extras, glow=look.glow), armory.palette("plate", want.color or "steel", {"Metal 2": trim})
        elif soft or sort == "cloth" or want.what == "gloves" and look.covers.get("glove") == "bare":
            most, other = ("Leather 1", "Leather 2") if want.what == "gloves" else ("Leather 2", "Leather 1")  # as hand() and limb() of armorforms.py paint them
            tone = want.color or colors["Leather 2" if sort == "metal" else "Leather 1"]
            colors = armory.palette("leather", "", {most: tone, other: "tan" if "fur" in want.more else "very dark brown" if "brown" in tone else "dark brown", "Metal 2": trim})
            look = forms.Look("leather", extras=look.extras, glow=look.glow)
    elif re.fullmatch(SASH, want.noun):
        look = look._replace(forms=look.forms | {"belt": "sash"}, covers=look.covers | {"belt": "cloth"})
        colors |= {"Cloth 1": want.color, "Cloth 2": want.color} if want.color else {}
    elif want.what == "belt":
        if look.form("belt") == "sash" or look.cover("belt")[0] == "cloth" and not re.search(r"\b(?:cloth|silk|wool|linen|velvet)", want.said):
            look = look._replace(forms=look.forms | {"belt": "belt"}, covers=look.covers | {"belt": "leather"})
        colors |= {look.cover("belt")[1].dye.title().replace("1", " 1").replace("2", " 2"): want.color} if want.color else {}
    else:
        colors["Metal 2"] = want.color or want.trim or ("gold" if order.bare else colors["Metal 2"])
    colors |= {"Metal 2": want.trim} if want.trim else {}
    signs = {k: v for k, v in look.signs.items() if k != "belt" or want.what != "belt"} | ({want.what: (want.sign, "metal1")} if want.sign else {})
    stone = {want.what: ornaments.STONES[want.stone][1] if want.stone in ornaments.STONES else tuple(round(v) for v in armory.rgb_of(want.stone))} if want.stone else {}
    extras = look.extras | want.more & {"runes", "scrolls", "pouches"}
    return order._replace(look=look._replace(signs=signs, stones=stone, extras=extras, more={want.what: want.more | ({"colored"} if want.trim else set())}), colors=colors, things=())


def modeled(order, want):
    """The same of a thing that has a model from Blender: its colors are those from there, and what is said of it changes them"""
    helm, (main, trim) = want.helm, map(dyelayers.spoken, forge.main_layers(want.model))
    color, edge = (helm.main, helm.dyes.get("Metal 2", "")) if helm else (want.color, want.trim)
    colors = order.colors | forge.colors_in(want.model) | (helm.dyes if helm else {}) | ({main: color} if color else {}) | ({trim: edge} if edge else {})
    odd = tuple(sorted(want.more)) if helm else ()  # horns of a helmet are made with it
    look = forms.Look(order.look.kind, models=dict.fromkeys((want.what, *shows(want)), want.model), more={want.what: want.more} if want.more and not helm else {})
    return order._replace(look=look, colors=colors, helm_more=(), things=(), only=(), unused=(*order.unused, *odd))


def on_body(order):
    """The Look of the armor of an outfit: where others see one of its things, it is made as that thing is"""
    return order.look._replace(own={part: alone(order, want).look for want in order.things for part in shows(want)})


def own_numbers(order, all_of_it=False):
    """{part of modelbox.BODY: {layer: number}} for those pieces of the armor that show a thing with colors of its own.
    all_of_it: also those that the armor has, too, for a piece that somebody shall wear with clothes of the game"""
    usual, out = armory.numbers_of(order), {}
    for want in order.things:
        has = forge.note_of(want.model).get("layers") if want.model else None  # what else one sees there is the cloth of the clothes
        if theirs := {layer: number for layer, number in armory.numbers_of(alone(order, want)).items() if (all_of_it or number != usual[layer]) and (not has or layer in has)}:
            out |= {name: theirs for part in shows(want) for name in both(part)}
    return out


def dyes_of(order, all_of_it=False):
    """The same as {field: number} of its blueprint. The game keeps six colors for the whole armor and, since the Enhanced Edition, six for each piece"""
    return {f"APart_{doll.PLACES.index(modelbox.BODY[name][2])}_Col_{doll.CLOTH.index(layer)}": gff.Byte(number) for name, theirs in own_numbers(order, all_of_it).items() for layer, number in theirs.items()}


def pieces_of(order):
    """[(what stands in the comment of its item, the Want)] of all things: the second ring is "ring2" """
    out = []
    for want in order.things:
        nth = sum(other.what == want.what for _, other in out) + 1
        out.append((want.what + (str(nth) if nth > 1 else ""), want))
    return out


def want_of(order, piece):
    return dict(pieces_of(order)).get(piece)


# ---- later changes ------------------------------------------------------------------------------------------------------------------------
OF_ONE = re.compile(rf"((?:{'|'.join(THINGS)})\d?): (.*)$")  # so an item keeps what was said later of one thing alone: "boots: black instead". The armor that shows it keeps it, too


def speaks(sentence):
    """Whether a later sentence about a suit or a set tells of a thing what only this file knows"""
    return bool(OF_ONE.match(sentence)) or any(want.own and want.what != "helmet" for want in apart(sentence)[1])


def merged(old, new):
    """What is said of a thing now, over what was said of it before. "Boots with claws" are others than those with spurs, "gold trim" comes to them"""
    if old.what == "helmet":
        return new
    anew = bool(new.noun and (new.more or old.said == old.what))
    return old._replace(more=new.more if anew else old.more | new.more, said=new.said if anew else old.said, noun=new.noun or old.noun,
                        model=new.model if new.model or anew else old.model, **{name: value for name in ("color", "trim", "stuff", "sign", "stone") if (value := getattr(new, name))})


def less(want, words):
    """The Want without what these words name: "no spurs" """
    gone = says(want._replace(more=frozenset(), sign="", stone="", trim=""), words, True)[0]
    return want._replace(more=want.more - gone.more, sign="" if gone.sign == want.sign else want.sign, stone="" if gone.stone == want.stone else want.stone)


def in_words(want):
    """How a thing looks now, for the answer: "white, with spurs, edges gold". "" if nothing was said of it"""
    more = [*sorted(want.more), *([want.sign] if want.sign else []), *([f"a gem ({want.stone})"] if want.stone else [])]
    return ", ".join(filter(None, (want.color, more and f"with {' and '.join(more)}", want.trim and f"edges and fittings {want.trim}")))


def later(want, words):
    """The Want after a sentence about it alone: "black instead", "no spurs but claws", "boots with claws" """
    return heard(want, words)[0]


def heard(want, words):
    """-> (the Want as later gives it, [the words that say nothing about how it looks])"""
    low = re.sub(r"\s+(?:instead of|rather than) .*$", "", words.lower())
    again = next((new for new in apart(low)[1] if new.what == want.what), None)
    if want.what == "helmet":
        helm = want.helm or armory.understood("a helmet", "", "", "helmet")
        helm = armory.changed(helm._replace(helm_more=()) if again and again.more else helm, low, "helmet")
        return want._replace(helm=helm, more=frozenset(helm.helm_more), said=again.said if again and again.more else want.said, noun=again.noun if again and again.more else want.noun), []
    if again:
        return merged(want, again), []
    lost = []
    for gone in re.findall(armory.GONE, low):
        want = less(want, gone)
    rest = " ".join(re.sub(r"\b(?:instead|now|make (?:it|them)|please|also|too|all of (?:it|them))\b", " ", re.sub(armory.GONE, " ", low)).split()).strip(" ,.;")
    for part in filter(None, re.split(r"\s*[,;]\s*|(?:^|\s+)(?:and|but|with)\s+", rest)):
        new, left = says(want._replace(more=frozenset(), noun=""), part, bool(re.search(EDGES, part)))
        want, lost = merged(want, new), [*lost, *([left] if left else [])]
    return want, lost


def changed(order, sentence):
    """The Order of an outfit, or of a set that gets a thing with a look of its own, after a later sentence: "boots: black instead", "boots with claws", "no spurs", "all of it red" """
    things, named = list(order.things), OF_ONE.match(sentence)
    if named:
        keys = [key for key, _ in pieces_of(order)]
        if named[1] not in keys and (what := named[1].rstrip("0123456789")) in THINGS:  # of a set, whose things are as its suit until somebody says more of them
            keys, things = [*keys, named[1]], [*things, Want(what, what, what)]
        if named[1] in keys:
            old = things[keys.index(named[1])]
            new = things[keys.index(named[1])] = later(old, named[2])
            if old.what in ("boots", "gloves", "bracers") and new.color != old.color and new.noun == old.noun and not new.stuff and not new.color.endswith(armory.METALS):  # "black instead" of steel boots are black steel, though
                hard, soft, is_hard = stuffs(order, old)  # "black boots" are of leather
                things[keys.index(named[1])] = new._replace(stuff="hard" if hard or is_hard and not soft else "soft")
        return order._replace(things=tuple(things))
    pieces, wants = apart(sentence)
    for want in wants:
        at = next((n for n, one in enumerate(things) if one.what == want.what), None)
        if at is None:
            things.append(want)
        else:
            things[at] = merged(things[at], want)
    rest = without(pieces, {*range(len(wants))}) if wants else sentence
    for gone in re.finditer(armory.GONE, rest.lower()):
        left = [one for one in things if not re.fullmatch(THINGS[one.what].words, gone[1].strip())]  # "no belt"
        if left == things:
            left = [less(one, gone[1]) if one.what != "helmet" else later(one, gone[0]) for one in things]
        if left != things:
            things, rest = left, rest.lower().replace(gone[0], " ")
    rest = " ".join(rest.split()).strip(" ,.;")
    order = order._replace(things=())
    return (armory.changed(order, rest) if rest else order)._replace(things=tuple(things))


def looks_of(order, piece):
    """What decides how one piece of an outfit looks: something that can be compared"""
    if want := want_of(order, piece):
        return alone(order, want)._replace(unused=())
    return (None if piece == OVER else order._replace(things=(), unused=()), on_body(order).own, dyes_of(order))


def same_forms(one, other):
    """Whether two orders differ in nothing but colors, as far as the armor is concerned"""
    looks = lambda order: (order.look, order.only, on_body(order).own)
    return looks(one) == looks(other)


# ---- clothes of the game with own hands and feet ------------------------------------------------------------------------------------------------
OVER = "over"  # what stands in the comment of such clothes: somebody in a shirt of the game has boots with spurs, so its shins and feet are ours
MAGIC = ("PropertiesList", "Cost", "AddCost", "Charges", "Identified", "Description", "DescIdentified", "Plot", "Cursed")  # what a thing keeps of the one of the game that it begins as


def parts_of(order):
    """Those pieces of the armor in which others see its things"""
    return tuple(dict.fromkeys(part for want in order.things for part in shows(want)))


def redyed(fields, order, before=None):
    """The fields of an armor with the colors of its single pieces, in place of those that it had for the same reason"""
    for name in dyes_of(before, before.bare) if before else ():
        fields.pop(name, None)
    fields.update(dyes_of(order, order.bare))
    return fields


def fields_of(order):
    """A pattern for the ends of the fields of those pieces: RFoot, LFoot"""
    return "|".join(modelbox.BODY[name][2] for part in parts_of(order) for name in both(part))


def is_over(fields, worn, order):
    """Whether some clothes of ours are these others with such things laid over them"""
    ours = {*(f"ArmorPart_{name}" for name in fields_of(order).split("|")), *dyes_of(order, True)}
    rest = lambda some: {name: int(value) for name, value in some.items() if name not in ours and re.match(r"A(?:rmor)?Part_|\w+Color$", name)}
    return rest(fields) == rest(worn)


def laid_over(fields, ours, order, before, code, title):
    """The fields of some clothes, with those pieces of ours on them in which others see what somebody wears"""
    names = fields_of(order)
    fields.update({name: value for name, value in ours.items() if re.fullmatch(rf"x?ArmorPart_(?:{names})", name)})
    for name in [name for name in fields if name.startswith("xArmorPart_") and name not in ours and name[1:] in ours and re.fullmatch(rf"xArmorPart_(?:{names})", name)]:
        fields[name] = type(fields[name])(int(ours[name[1:]]))  # once the toolset has saved it, a look stands there twice
    fields = redyed(fields, order._replace(bare=True), before and before._replace(bare=True))
    fields.update(TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), LocalizedName=named_so(title))
    return fields


def worn_with(code, own):
    """What everybody who wears this thing has on the body, where others see it"""
    out, chest = set(), wardrobe.SLOTS["chest"][1]
    for file, data in own.items():
        if file.endswith(".utc") and code.encode() in data:
            has = {one.struct_id: str(one.get("EquippedRes", "")).lower() for one in load_gff(data)[0].get("Equip_ItemList", ())}
            out |= {has[chest]} if code in has.values() and chest in has else set()
    return out


def named_so(title):
    return gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): title})


# ---- from sentences to items --------------------------------------------------------------------------------------------------------------------
def is_small(one):
    """Whether an armory.Known is boots, gloves, a belt, a ring or an amulet. A helmet everybody sees as it is"""
    return one.piece.rstrip("0123456789") in THINGS and one.piece != "helmet"


def rows_of(own, haks):
    """The items of the palette for the words of a sentence, among which "ring of protection +1" is one. "White Gloves" that were made here are none of them, but words again: others see them only on what is worn on
    the body, and that is made for each one"""
    mine = {one.code for one in armory.those_of(own, lambda data: load_gff(data)[0]) if is_small(one)}
    return [row for row in palette.rows("item", own, haks) if row["resref"].lower() not in mine]


def rows_here():
    """The same for the open module"""
    return rows_of(bench.own_files() if hasattr(bench, "own_files") else {}, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())


def words_of(one):
    """(the words that a thing was made from, *what was changed about it later: "boots: black instead")"""
    begin, *more = one.said
    return want_of(order_of(begin), one.piece).said, *(line for words in more if OF_ONE.match(line := words if OF_ONE.match(words) else f"{one.piece}: {words}")[1] == one.piece)


def together(ones):
    """What clothes keep of things that were made apart"""
    return OUTFIT + "; ".join(["", *(words_of(one)[0] for one in ones)]), *(line for one in ones for line in words_of(one)[1:])


def claims(sentence):
    """Whether a sentence is for this file: an outfit, or a thing with a look that the game has none of"""
    return sentence.startswith(OUTFIT) or bool(apart(sentence)[1]) and bool(whole(sentence, rows_here()))


def titled(order, piece, name=""):
    """What an item of an outfit is called. name: that of all of it"""
    if want := want_of(order, piece):
        return want.title
    if name:
        return armory.named(order._replace(name=name), "armor") if piece == "armor" else f"{name} Clothes"
    seen = next((want.title for want in order.things if want.own and shows(want)), "")  # "Silver Plate" alone would be worn by the next who shall have "silver plate" of the game
    plain = armory.named(order._replace(name=""), "armor")
    return f"{plain} with {seen}" if seen else f"Own {plain}"


def row(work, n, name, clean, older):
    """Makes or changes what one sentence says, if it is for this file -> whether it is. work: an armory.Work, name: what all of it goes by, or one thing of it, older: those of armory.Known that go by that name"""
    rows, begin = rows_of(work.tools.own, work.tools.haks), len(work.things)
    text = clean if clean.startswith(OUTFIT) else whole(clean, rows)

    def once_more(was, more, line, always=False, first=()):
        before, order = (armory.order_of(said, was.piece) for said in (was.said, (*was.said, *first, more)))
        if looks_of(order, was.piece) == looks_of(before, was.piece) and not always:
            return False
        new, had = want_of(order, was.piece), want_of(before, was.piece)
        if had and not new:
            work.things.append(Thing(line, was.code, was.title, False, f"{was.title!r} ({was.code}) no longer belongs to it. Whoever wears it keeps it until they get something else"))
            return True
        work.one(line, order, was.piece, new.title if new and had and was.title == had.title else was.title, (*was.said, *first, more), was.group, was)
        return True
    if name and older and not suit_in(text):
        first, what = older[0], older[0].piece.rstrip("0123456789")
        single = what in THINGS and len({was.group for was in older}) == len(older)  # two of them may be called "Boots with Spurs", each of an outfit of its own
        if not (first.said[0].startswith(OUTFIT) or text or single and what != "helmet" and says(Want(what, what), clean.lower(), True)[0].own):
            return False
        if single:
            for was in older:
                more, suits = f"{was.piece}: {clean}", {other.code: other for other in work.known if other.piece in ("armor", OVER)}
                once_more(was, more, n if was is first else -1, True)
                for code in sorted({other.code for other in suits.values() if was.group and other.group == was.group} | worn_with(was.code, work.tools.own)) if THINGS[what].parts else ():  # what it shows may have become another piece with a new model
                    now, knows = want_of(armory.order_of((*was.said, more), was.piece), was.piece), code in suits and want_of(armory.order_of(suits[code].said, suits[code].piece), was.piece)
                    if knows or code in suits and now.own:  # it may have come to these clothes from elsewhere, and they don't know its words
                        its, *later = words_of(was)
                        once_more(suits[code], more, -1, first=() if knows else (f"{was.piece}: {its}", *later))
                    elif b"APart_" in work.tools.own.get(f"{code}.uti", b""):  # they show it in its color alone, with the hands of the game
                        import dressing  # which needs this file
                        fields = dressing.in_its_color(load_gff(work.tools.own[f"{code}.uti"])[0], now)
                        work.blueprints[f"{code}.uti"] = work.tools.packed(fields, b"UTI ")
                        work.things.append(Thing(-1, code, palette.spoken(fields["LocalizedName"]), False, f"{palette.spoken(fields['LocalizedName'])!r} ({code}) shows it on the body, too"))
            work.on_one_page(begin)
            return True
        done = [was for was in older if once_more(was, clean, n if was is first else -1)]
        if first not in done:  # one of them stands for the sentence
            once_more(first, clean, n, True)
        work.on_one_page(begin)
        return True
    if not text:
        return False
    order = order_of(text, rows)
    pieces = ([] if order.bare else ["armor"]) + [key for key, _ in pieces_of(order)]
    group = older[0].group if name and older else ""
    group = group or name or ("" if order.bare else titled(order, "armor"))
    there = {one.piece: one for one in (older if name else work.known) if name or one.said == (text,)}
    for k, piece in enumerate(pieces):
        was = there.get(piece)
        title = name if name and len(pieces) == 1 else titled(order, piece, name) if not was or want_of(order, piece) else was.title
        work.one(-1 if k else n, order, piece, title, (text,), group if len(pieces) > 1 else "", was)
    work.on_one_page(begin)
    if len(pieces) > 1 and group:
        work.things[-1] = work.things[-1]._replace(told=f"{work.things[-1].told}\nAll of it goes by the name {group}: 'a {order.trade or 'knight'} in the full {group} outfit' wears it. One thing alone is changed with its name, "
                                                        f"and where others see it as a piece of the armor, that changes with it; all of it with name={group!r}.")
    return True
