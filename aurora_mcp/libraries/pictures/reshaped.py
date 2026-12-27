"""Bigger, longer, thicker: a painter keeps the outline of a picture that it changes. So what the user says about sizes is done to the picture itself, exactly and at once. carved.py knows the parts of a weapon:
its head, its blade, its guard, its grip. All other words are left to the painter"""
import re
from typing import NamedTuple

import backdrop
import carved
from PIL import Image, ImageFilter

USUAL, LEAST, MOST = 1.35, 0.4, 2.5  # "bigger" without a word that says how much, and the limits of one change


class Size(NamedTuple):
    part: str    # head, blade, guard, grip, pommel, shaft, or "" for the whole thing
    way: str     # both, long, wide or thick
    much: float  # so many times as large
    said: str    # these words of the user
    exact: bool  # they said how much: "twice as long"


# ---- what the words say ----------------------------------------------------------------------------------------------------
PARTS = {"pommel": r"pommels?|knobs?", "guard": r"(?:(?:cross|hand|sword)[- ]?)?guards?|cross[- ]?bars?|quillons?", "grip": r"(?:hand[- ]?)?grips?|hilts?", "shaft": r"(?:hammer|axe|mace|spear)?[- ]?(?:handles?|shafts?|hafts?|poles?|sticks?|stems?)",
         "blade": r"(?:sword|axe|halberd)?[- ]?blades?|cutting edges?|axe[- ]?heads?", "head": r"(?:hammer|mace|spear|club|flail)?[- ]?heads?|spiked balls?|balls?|tips?|spear ?points?",
         "": r"it|all of it|the whole (?:thing|weapon|shield)|(?:the |this |that )?(?:weapon|(?:\w+ ?)?sword|dagger|knife|hammer|warhammer|axe|battleaxe|greataxe|mace|club|staff|spear|halberd|flail|shield|katana|scimitar|rapier|(?:long|short|war)?bow)"}
WAYS = {"both": (r"big(?:ger)?|large(?:r)?|huge|giant|gigantic|massive|enormous|greater", r"small(?:er)?|tiny|tinier|littler"), "long": (r"long(?:er)?|tall(?:er)?", r"short(?:er)?"),
        "wide": (r"wide(?:r)?|broad(?:er)?", r"narrow(?:er)?|slim(?:mer)?|slender(?:er)?"), "thick": (r"thick(?:er)?|fat(?:ter)?|stout(?:er)?|heav(?:y|ier)|chunk(?:y|ier)", r"thin(?:ner)?|finer")}
PLAIN = {"both": ("big", "small"), "long": ("long", "short"), "wide": ("wide", "narrow"), "thick": ("thick", "thin")}
MUCH = ((r"(?:three|3) times(?: as)?|triple|3x|thrice(?: as)?", 3.0), (r"twice(?: as)?|double|(?:two|2) times(?: as)?|2x", 2.0), (r"(?:one and a half|1[.,]5) times(?: as)?|1[.,]5x|half again as", 1.5), (r"half as", 0.5),
        (r"(?:very |so |ever so )?much|far|(?:a )?(?:whole )?lot|lots|way|really|considerably|significantly|very|a good deal", 1.7), (r"(?:just )?(?:a )?(?:little|tiny)(?: bit)?|(?:a )?(?:bit|tad|touch)|slightly|somewhat", 1.15))
BE = r"is|are|be|should|shall|must|could|can|needs?|has|have|to|looks?|gets?|a|an|the|of|with|made|make"
SIZE = "|".join(words for pair in WAYS.values() for words in pair)
SAID = rf"(?:(?P<much{{0}}>{'|'.join(words for words, _ in MUCH)}|too|less|not (?:so|as|that|too)|by \d+ ?%|\d+ ?%)\s+)*(?P<size{{0}}>{SIZE}|the size|its size)"
SAYS = SAID.format(1) + rf"(?:\s*(?:,|and|but|&|\+)\s*{SAID.format(2)})?"
THING = "|".join(f"(?P<{name or 'whole'}>{words})" for name, words in PARTS.items())
BEFORE = re.compile(rf"(?<!\bthe )(?<!\bits )(?<!\bthat )(?<!\bthis )\b{SAYS}\s*,?\s+(?:(?:an?|the)\s+)?(?:(?!(?:and|or|with|in|on|for|than|an?|the)\b)(?P<also>[a-z-]+)\s+)?(?:{THING})\b", re.I)  # "a much bigger iron head". "Make the big blade red" only says which one
BEHIND = re.compile(rf"\b(?:{THING})\s+(?:(?:{BE})\s+)*{SAYS}\b(?!\s+(?:{'|'.join(filter(None, PARTS.values()))})\b)", re.I)  # "the head is too small", "make the handle a bit longer"
NOT_ENOUGH = re.compile(rf"\b(?:(?:is|are)(?:n['’]?t| not)|not)\s+({SIZE})\s+enough\b", re.I)
EMPTY = re.compile(rf"\b(?:{BE}|and|but|or|also|then|please|it|its|i|we|you|want|would|like|give|let|this|that|more|same|as|than|now|before|me|just|only|so)\b|[^\w]+", re.I)


OWNER = r"(?:weapon|(?:\w+ ?)?sword|dagger|knife|(?:war ?)?hammer|(?:battle|great)?axe|mace|club|staff|spear|halberd|flail|katana|scimitar|rapier|shield|(?:long|short|war)?bow)"
ITS = re.compile(rf"\b(?:the |this |that |its )?{OWNER}['’]s\s+(?={'|'.join(filter(None, PARTS.values()))})|(?<=\w)\s+(?:of|on|at) (?:the |this |that )?{OWNER}\b(?=\s+(?:{BE}|{'|'.join(words for words, _ in MUCH)}|{SIZE})\b)", re.I)


def wished(words):
    """What the user says about sizes, and what else they say -> ([Size], the rest)"""
    words = NOT_ENOUGH.sub(lambda hit: f"is too {PLAIN[which(hit[1])[0]][which(hit[1])[1]]}", words)  # "the shaft isn't long enough" is too short
    found, rest = [], " ".join(ITS.sub(lambda hit: " " if hit[0].startswith(" ") else "the ", " ".join(words.split())).split())  # "the hammer's head" and "the head of the hammer" are the head
    for pattern in (BEHIND, BEFORE):
        at = 0
        while hit := pattern.search(rest, at):
            if re.search(r"\b(?:on|in|around|along|across|at|over|near)\s+(?:the|its|a|an)?\s*$", rest[:hit.start()], re.I) and pattern is BEHIND:  # "the runes on the head bigger"
                at = hit.end()
                continue
            part = next(("" if name == "whole" else name) for name in (*filter(None, PARTS), "whole") if hit[name])
            for n in ("1", "2"):
                if hit[f"size{n}"]:
                    found.append(Size(part, *how(hit[0], hit[f"much{n}"] or "", hit[f"size{n}"].lower()), hit[0].strip(" ,"), bool(re.search(r"\d|twice|double|triple|thrice|half|times", hit[f"much{n}"] or "", re.I))))
            also = hit.groupdict().get("also")  # "a smaller, rounder head"
            rest = f"{rest[:hit.start()]} ; {f'a {also} {hit[part or 'whole']}' if also else ''} ; {rest[hit.end():]}"
            at = 0
    return found, tidy(rest)


def which(size):
    """"longer" -> ("long", True), "shorter" -> ("long", False)"""
    return next(((way, n == 0) for way, pair in WAYS.items() for n, some in enumerate(pair) if re.fullmatch(some, size, re.I)), ("both", True))


def how(all_of_it, much, size):
    """-> (its way, how much)"""
    way, more = which(size)
    much = much.lower()
    if hit := re.search(r"(\d+) ?%", much):
        by = int(hit[1]) / 100
        times = 1 + by if "by" in much or by < 1 else by
    else:
        times = next((times for words, times in MUCH if re.fullmatch(words, much)), USUAL)
    if times == 0.5:  # "half as long", "half the size"
        return way, times
    if re.search(rf"\b(?:too|less|not (?:so|as|that|too))\b[^,.;]*\b{re.escape(size)}\b", all_of_it, re.I):
        more = not more
    return way, max(LEAST, min(MOST, times if more else 1 / times))


def tidy(rest):
    """The other wishes, without what is left of a sentence whose wish was taken out, or "" """
    pieces = [piece.strip(" .") for piece in re.split(r"[,;.!\n]+|\s+(?:and|but)\s+(?=(?:with|make|give|the|a|an|its)?\s)|^\s*(?:and|but)\s+|\s+(?:and|but)\s*$", rest)]
    return ", ".join(piece for piece in pieces if piece and EMPTY.sub("", piece))


SHAPE = re.compile(r"\b(?:straight|curv\w+|round\w*|square\w*|pointed|spik\w+|wavy|serrated|jagged|hook\w*|forked|double|twin|two|three|second|another|different|other|new|shaped?|form(?:ed)?|like an?|instead|(?:each|both|either) sides?|"
                   r"crescent|star|skull|dragon\w*|wol(?:f|ves)\w*|lion\w*|eagle\w*|raven\w*|serpent\w*|snake\w*|demon\w*|wings?|winged|horn\w*|antler\w*|claws?|cross\w*|flat|hexagonal|octagonal|blunt|crooked|twisted|broken|ornate)\b", re.I)


def other_shape(words):
    """Whether these words want a part in another shape, and not only in another color"""
    return bool(SHAPE.search(words))


# ---- where it is, and which way it grows -------------------------------------------------------------------------------------
GROWS = {"head": {"both": (1, 1), "long": (0, 1), "wide": (1, 0), "thick": (1, 0)}, "guard": {"both": (1, 1), "long": (1, 0), "wide": (1, 0), "thick": (0, 1)}, "pommel": dict.fromkeys(WAYS, (1, 1)),
         "": {"both": (1, 1), "long": (0, 1), "wide": (1, 0), "thick": (1, 0)}}  # (across, along)
HEADS = {"hammer": {"both": (1, 1), "long": (1, 0), "wide": (1, 0), "thick": (0, 1)}, "mace": dict.fromkeys(WAYS, (1, 1)), "axe": {"both": (1, 1), "long": (1, 0), "wide": (1, 1), "thick": (1, 1)}}  # a hammer's head lies across its handle
ELSE = {"blade": {"shaft": "grip", "head": "blade"}, "shield": {}}  # what the same word means on another thing. On all the others the blade is the head, and the grip is the shaft


def places(mask, kind):
    """{part: (first row, last row)} of a thing that stands upright, in rows of its mask"""
    each = carved.across(mask)
    rows = [y for y, n in enumerate(each) if n]
    top, end = rows[0], rows[-1]
    if kind in ("shield", "bow"):
        return {"": (top, end)}
    middle, thin = carved.shaft_of(mask)
    near = max(3, (end - top) // 70)
    last = lambda a: next(iter(carved.bands({y: each[y] for y in range(a, end + 1)}, near)[-1:]), (a, end)) if end - a > 5 * near else (a, end)
    if kind == "blade":
        first, beyond = carved.guard_of(each, top, end)
        out = {"blade": (top, min(first, beyond) - (beyond >= first)), "grip": (max(first, beyond) + (beyond >= first), end)}
        if beyond >= first:
            out["guard"] = first, beyond
        low = out["grip"][0]
    else:
        heads = [alone.getbbox() for what, alone in carved.parted(mask, kind, middle, thin) if what in ("block", "ball", "wedge")]
        if not heads:  # an ornament that is hardly thicker than the staff: it ends where the staff goes on evenly
            usual, wide = 2 * thin, max(6, (end - top) // 9)
            even = next((y for y in range(top, end - wide) if all(abs(each[n] - usual) <= max(2, 0.16 * usual) for n in range(y, y + wide))), top)
            heads = [(0, top, 0, even)] if 0.04 * (end - top) < even - top < 0.45 * (end - top) else []
        if not heads:
            return {"shaft": (top, end)}
        low = max(box[3] for box in heads)
        out = {"head": (top, low - 1), "shaft": (low, end)}
    knob = last(low)
    if low < knob[0] and knob[1] - knob[0] < 0.45 * (end - low):
        out["pommel"] = knob
    return out


def is_all(size):
    """"Make it bigger": how large all of it is, is no matter of its picture"""
    return not size.part and size.way == "both"


def meant(size, kind, there):
    """[(part, how much across, how much along)] for one wish, or [] if this thing has no such part"""
    part = size.part
    if part:
        part = ELSE.get(kind, {"blade": "head", "grip": "shaft"}).get(part, part)
        if part not in there:
            return []
        across, along = (HEADS.get(kind) or GROWS["head"] if part == "head" else GROWS.get(part, GROWS[""]))[size.way]
        return [(part, size.much if across else 1.0, size.much if along else 1.0)]
    if is_all(size):
        return []
    if size.way == "long" and kind not in ("shield", "bow"):  # a longer sword has a longer blade, and a longer hammer a longer handle
        long = next((name for name in ("blade", "shaft") if name in there), None)
        return [(long, 1.0, size.much)] if long else []
    return [(name, 1.0 if size.way == "long" else size.much, size.much if size.way == "long" else 1.0) for name in there if name != "pommel"]


def named(words):
    """The part of a weapon that these words are about, or "". What lies on a part or in it isn't the part: "a blue gem in the pommel" """
    for hit in re.finditer("|".join(f"(?P<{name}>\\b(?:{some})\\b)" for name, some in PARTS.items() if name), words, re.I):
        if not re.search(r"\b(?:on|in|inside|around|along|across|at|over|near|into|onto)\s+(?:(?:the|its|a|an|each|both)\s+)?(?:\w+\s+)?$", words[:hit.start()].rstrip() + " ", re.I):
            return hit.lastgroup
    return ""


# ---- the picture ---------------------------------------------------------------------------------------------------------------
def cut(picture, kind):
    """The thing alone, see-through where nothing is -> (RGBA, its mask, which is smaller)"""
    mask = carved.cut_out(picture, kind == "shield")
    whole = picture.convert("RGBA")
    if not carved.see_through(picture):
        whole.putalpha(mask.resize(picture.size, Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: max(0, min(255, round((v - 110) * 255 / 60)))))
    return whole, mask


def reshaped(picture, kind, sizes, more=1.0):
    """-> (the picture with the sizes that the user wants, on a see-through ground; the wishes that could be done; how many times as long the thing is now, for each picture shows it as large as it fits).
    more: the same wishes, so many times as strong"""
    whole, mask = cut(picture, kind)
    turns = carved.turned_by(mask, kind)
    whole, mask = carved.turned_round(whole, turns), carved.turned_round(mask, turns)
    there, done, by = places(mask, kind), [], {}
    for size in sizes:
        if some := meant(size, kind, there):
            done.append(size)
            for part, across, along in some:
                was = by.get(part, (1.0, 1.0))
                by[part] = tuple(max(LEAST, min(MOST, old * new ** more)) for old, new in zip(was, (across, along)))
    if not done:
        return picture, [], 1.0
    times = whole.height / mask.height
    middle, thin = (mask.width / 2, 0) if kind == "shield" else carved.shaft_of(mask)
    low, high = (rows := [y for y, n in enumerate(carved.across(mask)) if n])[0], rows[-1] + 1
    cuts = sorted({low, high, *(v for name, (a, z) in there.items() for v in (a, z + 1))})
    inner, bands = carved.core(mask, middle), []
    for a, z in zip(cuts, cuts[1:]):
        across, along = 1.0, 1.0
        for name, (first, last) in there.items():
            if first <= a and z <= last + 1 and name in by:
                across, along = across * by[name][0], along * by[name][1]
        bands.append([a, z, across, along, 0.0])
    if "guard" in by and by["guard"][0] != 1:  # the horns of a bent one stand beside the blade and the grip
        first, last = there["guard"]
        reach = round(0.14 * (high - low))
        split = []
        for a, z, across, along, _ in bands:
            for b, c in zip(some := sorted({a, z, *(v for v in (first - reach, last + 1 + reach) if a < v < z)}), some[1:]):
                beside = first - reach <= b and c <= last + 1 + reach
                keep = 1.06 * max((max(middle - inner[y][0], inner[y][1] - middle) for y in range(b, c) if y in inner and not first <= y <= last), default=1.3 * thin) if beside else 0.0
                split.append([b, c, by["guard"][0] if beside else across, along, max(keep, 1.1 * thin) if beside else 0.0])
        bands = split
    if "head" in by and kind in ("axe", "pole", "staff"):  # the shaft goes through it, and stays as thick as it is
        for band in bands:
            if band[1] <= there["head"][1] + 1:
                band[4] = 1.12 * thin
    return laid_out(whole, bands, middle, times, turns), done, sum((z - a) * along for a, z, _, along, _ in bands) / (high - low)


def without(picture, kind, part):
    """The picture with one part taken out, for a painter that puts another one there: as long as it sees the old one, it keeps its outline. None if the thing has no such part"""
    whole, mask = cut(picture, kind)
    turns = carved.turned_by(mask, kind)
    whole, mask = carved.turned_round(whole, turns), carved.turned_round(mask, turns)
    there, part = places(mask, kind), ELSE.get(kind, {"blade": "head", "grip": "shaft"}).get(part, part)
    if part not in there or not part:
        return None
    (first, last), times = there[part], whole.height / mask.height
    middle, thin = carved.shaft_of(mask)
    gone, inner = Image.new("L", mask.size), carved.core(mask, middle)
    gone.paste(255, (0, max(0, first - 1), mask.width, last + 2))
    if part == "head" and kind == "axe":  # its shaft goes on through it
        gone.paste(0, (round(middle - 1.12 * thin), 0, round(middle + 1.12 * thin) + 1, mask.height))
    if part == "guard":  # and its horns
        reach = round(0.14 * mask.height)
        for y in [*range(max(0, first - reach), first), *range(last + 1, min(mask.height, last + reach))]:
            for left, right in carved.spans(mask, y):
                if (left, right) != inner.get(y):
                    gone.paste(255, (left - 2, y, right + 2, y + 1))
    clear = Image.composite(Image.new("L", whole.size), whole.getchannel("A"), gone.resize(whole.size, Image.Resampling.NEAREST))
    whole.putalpha(clear)
    return carved.turned_round(whole, -turns)


def laid_out(whole, bands, middle, times, turns):
    """The picture anew: every band of rows as long and as wide as it shall be. A band: [first row, the row behind it, how much across, how much along, how far from the middle nothing grows]"""
    half = max(max(middle, whole.width / times - middle) * max(1.0, band[2]) for band in bands) * times
    high = [max(1, round((z - a) * along * times)) for a, z, _, along, _ in bands]
    page, y = Image.new("RGBA", (round(2 * half), sum(high)), (0, 0, 0, 0)), 0
    clear = Image.new("RGBA", whole.size, (0, 0, 0, 0))
    clear.paste(whole, mask=whole.getchannel("A"))
    for (a, z, across, _, keep), tall in zip(bands, high):
        for left, right, first, last in ((-half, -keep * times, None, -keep), (-keep * times, keep * times, -keep, keep), (keep * times, half, keep, None)) if keep else ((-half, half, None, None),):
            x0, x1 = round(half + left), round(half + right)
            if x1 <= x0:
                continue
            there = lambda x: middle * times + (x if abs(x) <= keep * times else (abs(x) - keep * times) / across * (1 if x > 0 else -1) + keep * times * (1 if x > 0 else -1))
            box = there(x0 - half), a * times, there(x1 - half), z * times
            page.paste(whole.transform((x1 - x0, tall), Image.Transform.EXTENT, box, Image.Resampling.BICUBIC), (x0, y))
        y += tall
    page = page.crop(page.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox())
    page = carved.turned_round(page, -turns)
    return framed(page, whole.size if turns % 2 == 0 else whole.size[::-1])


def framed(alone, size, room=0.045):
    """The thing as large as it fits into a picture of this size"""
    share = min((size[0] * (1 - 2 * room)) / alone.width, (size[1] * (1 - 2 * room)) / alone.height)
    small = alone.resize((max(1, round(alone.width * share)), max(1, round(alone.height * share))), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", size, (*backdrop.LIGHT, 0))
    out.paste(small, ((size[0] - small.width) // 2, (size[1] - small.height) // 2))
    return backdrop.seen_on_light(out, out.getchannel("A"))
