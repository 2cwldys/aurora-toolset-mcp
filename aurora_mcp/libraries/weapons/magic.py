"""The magic in a sentence about a weapon or a shield: "a longsword called Winterbite, +2, 1d6 cold damage, Bone Splitter". How it looks is for smithy.py. This takes out what the game itself or a property of the user's own or of
their haks can do, and puts it on the thing, as edit_blueprint would."""
import re
from typing import NamedTuple

from nwn import gff

import itemeffects
import reckoning
from ownskills import listed
from properties import NotSoMuch, Reader

BETWEEN = r"(?:(?:and|with|that|which|plus|it|also)\s+)*(?:(?:has|have|gives?|grants?|deals?|does|is)\s+)?"
CUTS = re.compile(rf"\s*[,;]\s*{BETWEEN}|\s+(?=(?:and|with|that|which|plus)\s){BETWEEN}", re.I)
LIGHT, ENHANCED, HITS, GUARDS = 44, 6, 56, 1  # rows of itempropdef.2da: a light is something that one sees, so it stays with the look. "+2" is the first of the others that a kind of thing can have
MOST = 4  # so many pieces can be one: "immune to fear, poison and disease"
SEEN = r"\b(?:fire|flame|cold|frost|acid|electrical|electricity|electric|lightning|shock|sonic|holy|divine)\b"  # such damage has a look


class Magic(NamedTuple):
    words: str      # as the user said it
    parts: tuple = ()  # properties.Part of the game
    own: tuple = ()    # (the name of a property that somebody made, its choice or "", its strength or "")
    plus: int = 0
    lost: str = ""     # why the game can't do it


def read(said, reader, own, alone=True):
    """-> Magic, or None if it is about something else, or not all of it is understood. alone: it is one piece, and not several together"""
    low = " ".join(said.lower().strip(" .!").split())
    if hit := re.fullmatch(r"(?:an? |of )?\+(\d+)(?: (?:enhancement|enchantment|bonus))*", low):
        return Magic(said, plus=int(hit[1]))
    for name, n in own.items():
        if hit := re.fullmatch(rf"(?:the )?(?:propert(?:y|ies) )?{re.escape(name)}(?: property)?(?:\s*(?:of|in|:|>|\()?\s*(.+?)\)?)?", low):
            choices, strengths = reader.effects.kinds(n), reader.effects.values(n)
            words = [one for one in re.split(r"[\s,()>:]+", hit[1] or "") if one and one not in ("damage", "of")]
            pick = lambda names: next((one for one in names.values() if one.lower() in words), "")
            choice, strength = pick(choices), pick(strengths)
            if {*words} <= {choice.lower(), strength.lower()}:
                return Magic(said, own=(reader.name(n), choice, strength))
    try:
        parts, left = reader.plain(said)
    except NotSoMuch as err:
        return Magic(said, lost=str(err).removesuffix(" Nothing was made.") + ". A property of one's own can do so much with each hit: guide(\"properties\")") if alone else None
    return Magic(said, tuple(parts)) if parts and not left and all(part.gives != LIGHT for part in parts) else None


def taken(sentence, haks=()):
    """-> (the sentence with its look and its name alone, [Magic]). An element stays where it was said, for cold makes mist around a blade"""
    text, out = " ".join(str(sentence).split()), []
    book = reckoning.Book(haks)
    own = {name.lower(): n for n, name in itemeffects.names_in(book.rows("itempropdef")).items() if n >= 88}
    if not re.search(r"\d|\b(?:keen|hast|vision|sight|true see|immun|regenerat|resist|evasion|freedom|vampir|only for|mind ?blank|avenger" + "".join(rf"|{re.escape(name)}" for name in own) + ")", text.lower()):
        return text, out
    reader, cuts = Reader(book, haks), [*CUTS.finditer(text)]
    begins, ends = [0, *(cut.end() for cut in cuts)], [*(cut.start() for cut in cuts), len(text)]
    first = text[:ends[0]]  # "a keen +2 longsword": what stands before its kind
    for pattern, magic in ((r"(?i)^((?:[^:]{2,40}: )?(?:(?:an?|the|two|three|four|\d+) )?(?:[a-z]+ )*?)\+(\d+) (?=[a-z])", lambda hit: Magic(f"+{hit[2]}", plus=int(hit[2]))), (r"(?i)^((?:[^:]{2,40}: )?(?:(?:an?|the|two|three|four|\d+) )?(?:[a-z]+ )*?)(keen) (?=[a-z])", lambda hit: read(hit[2], reader, own))):
        if (hit := re.match(pattern, first)) and not re.search(r"(?i)\b(?:called|named)\b", hit[1]):
            out.append(magic(hit))
            first = first[:hit.end(1)] + first[hit.end():]

    def piece(n, end):
        return read(text[begins[n]:ends[end - 1]], reader, own, end == n + 1)
    rest, n, after = "", 0, False
    while n < len(begins):
        ways = {end: one for end in range(n + 1, min(len(begins), n + MOST) + 1) if (one := piece(n, end))} if n or not out else {}
        last = next(iter(ways), n + 1)
        while last + 1 in ways and not piece(last, last + 1):  # "immune to fear, poison": the poison says nothing without the fear. "1d6 cold damage, +4 lore" are two
            last += 1
        magic = ways.get(last)
        if magic:
            out.append(magic)
            if rest and (magic.lost or any(part.gives == 16 for part in magic.parts)) and (seen := re.search(SEEN, magic.words.lower())):
                rest += f", {seen[0]}"
        else:
            rest += ("" if not n else ", " if after else text[ends[n - 1]:begins[n]]) + (text[begins[n]:ends[n]] if n else first)
        n, after = last, bool(magic)
    return rest.strip(" ,;"), out


def named(name, haks=(), looks=lambda words: False):
    """"Winterbite with Bone Splitter and +2" -> ("Winterbite", "with Bone Splitter and +2"): a name ends where the magic begins, or a look: "with a red glow". looks: whether words are nothing but a look"""
    for cut in CUTS.finditer(name):
        rest, powers = taken(name[cut.end():], haks)
        bare = " ".join(re.sub(rf"(?i){SEEN}", "", rest).strip(" ,").split())
        if powers and (re.fullmatch(r"(?:and|with|\W)*", bare) or looks(bare)) or re.match(r"(?i)\s+with an? ", cut[0] + name[cut.end():]) and looks(rest):
            return name[:cut.start()], name[cut.start():].strip(" ,;")
    return name, ""


def put_on(fields, magics, haks=()):
    """Puts it onto the fields of an item, instead of what it had of the same kind -> [what to say]"""
    book = reckoning.Book(haks)
    effects, on, lost = itemeffects.Effects(fields, book), [], []
    offered = effects.offered()

    def without(which):
        fields["PropertiesList"] = gff.List([one for one in fields.get("PropertiesList", ()) if (int(one["PropertyName"]), int(one["Subtype"])) not in which])
    for magic in magics:
        if magic.lost:
            lost.append(f"{magic.words!r}: {magic.lost}")
            continue
        parts = list(magic.parts)
        if magic.plus:
            effect = next((n for n in (ENHANCED, HITS, GUARDS) if n in offered), None)
            row = next((n for n, name in effects.values(effect).items() if name == f"+{magic.plus}"), None) if effect is not None else None
            if row is None:
                lost.append(f"{magic.words!r}: the game has no such bonus for this kind of thing")
                continue
            parts = [(effect, 0, row)]
        if magic.own:
            name, choice, strength = magic.own
            number = next((n for n, its in offered.items() if its == name), None)
            if number is None:
                lost.append(f"{magic.words!r}: it isn't for this kind of thing")
                continue
            try:
                if any(int(one["PropertyName"]) == number for one in fields.get("PropertiesList", ())):
                    effects.remove(name)
                before = len(fields.get("PropertiesList", ()))
                effects.add(f"{name} > {choice}" if choice else name, strength)
                on += fields["PropertiesList"][before:]
            except ValueError as err:
                lost.append(f"{magic.words!r}: {str(err).removesuffix(' Nothing was changed.')}")
            continue
        if missing := [n for n in dict.fromkeys(part[0] for part in parts) if n not in offered]:
            lost.append(f"{magic.words!r}: the game has no {listed([itemeffects.names_in(book.rows('itempropdef'))[n] for n in missing])} for this kind of thing")
        new = [effects.entry(*part) for part in parts if part[0] in offered]
        without({(int(one["PropertyName"]), int(one["Subtype"])) for one in new})
        fields["PropertiesList"] = gff.List([*fields["PropertiesList"], *new])
        on += new
    if on:
        fields["Cost"] = gff.Dword(book.price(fields))
    return ["Its magic: " + "; ".join(effects.shown(one) for one in on)] * bool(on) + [f"Not used: {one}" for one in lost]
