"""What is broken or lies on its side, in a sentence: "an overturned table", "two smashed thrones", "the throne lies broken", "the tables are overturned". What stands there already is changed by rooms/wrecks.py, and
what is new is built by maker.py. How it breaks and falls stands in ruined.py"""
import re

import demands
import furniture
import maker
import wished
from demands import MISSING, THERE, Demand
from ruined import ADJECTIVE, BEFORE, BEHIND, IS_THERE, broken_one, in_words, parsed, several

SAID = (re.compile(rf"(?:^|(?<=[.,;:!?\n])|(?<=\band)|(?<=\bwith)|(?<=\bwhere)|(?<=\bwhile)|(?<=\bis)|(?<=\bare))\s*(?P<many>(?:an?|the|some|one|all(?: the)?|his|her|their|its|{demands.NUMBER.pattern})\s+)?(?P<noun>(?:{ADJECTIVE}\s+)*(?:(?!(?:and|with|of|that|who|is|are|lies?)\b)[a-z'-]+\s?){{1,2}}"
                   rf"(?:\s?of\s+(?:an?|the)\s+[a-z]+)?)(?P<how>{BEHIND.pattern})", re.I),
        re.compile(rf"(?<![\w'’-])(?P<many>(?:an?|the|some|one|{demands.NUMBER.pattern})\s+)?(?P<first>(?:{ADJECTIVE}\s+)*)(?P<state>{BEFORE.pattern})(?P<noun>(?:{ADJECTIVE}\s+)*(?:(?!(?:and|with|of|that|who|is|are|lies?|stands?|in|on|at|by|beside|near|along|around|before|behind|under|block|blocks)\b)[a-z'-]+\s?){{1,2}}"
                   r"(?:\s?of\s+(?:an?|the)\s+[a-z]+)?)", re.I))


# what one carries is no furniture: "the broken blade lies in a chest" is for a quest, and two bears were laid into that chest
CARRIED = re.compile(r"(?:^|\s)(?:blades?|swords?|daggers?|knives|knife|axes?|spears?|bows?|arrows?|wands?|sta(?:ff|ves)|rings?|amulets?|necklaces?|lockets?|keys?|seals?|scepters?|sceptres?|crowns?|masks?|flutes?|lutes?|compass(?:es)?)$", re.I)


def said_of(wish):
    """[(the words, where they start, "throne", how many, whether it is one that stands there already, "broken" or "overturned")]"""
    out = []
    for n, pattern in enumerate(SAID):
        for hit in pattern.finditer(wish):
            words, start = hit[0].strip(), hit.start() + len(hit[0]) - len(hit[0].lstrip())
            how, _ = parsed(f"thing {hit['how'].strip()}" if n == 0 else f"{hit['state'].strip()} thing")
            said, many = hit["noun"].strip().lower(), (hit["many"] or "").strip().lower()
            for noun in () if CARRIED.search(said) else (said, " ".join(said.split()[:-1])):  # "overturned table stands": the last word may be another one
                one = furniture_one(noun)
                one = "statue of a knight" if one == "statue" else one  # somebody has to be shown
                try:
                    known = noun and maker.first_of(f"a {one}")
                except ValueError:
                    continue
                if not known or not known.shape:
                    continue
                if noun != said:
                    words = words[:words.lower().rindex(noun) + len(noun)]
                lots = noun != one
                count = 1 if not lots else demands.number(f"{many} {noun}", noun) if many and many not in ("the", "some", "all", "all the") else 2
                if not any(start < s + len(w) and s < start + len(words) for w, s, *_ in out):
                    out.append((words, start, one, count, n == 0 and (many.split(" ")[0] in ("the", "all", "his", "her", "their", "its") or not many and lots), how))
                break
    return sorted(out, key=lambda one: one[1])


TAIL = re.compile(r"\s+(?:(?:stands?|lies?|lying|is|are|sits?)\s+)?(?:(?P<where>in the (?:middle|cent(?:er|re))(?: of the (?:room|hall))?|in (?:the|a) corner)|on the (?:floor|ground|flagstones|carpet))\b", re.I)


def furniture_one(noun):
    """One of them: "tables" -> "table". "a statue of a knight" stays what it is"""
    first, *rest = noun.split(" of ", 1)
    return " of ".join([furniture.one_of(first), *rest]) if first else ""


def hears(wish, so_far=()):
    """demands.WHOLE. A call of ours, "one throne broken", is no wish for another one"""
    if IS_THERE.fullmatch(wish.strip()):
        return []
    out = []
    for words, start, noun, many, known, how in said_of(wish):
        new = f'make_thing(what="{in_words(noun, many, how)}", area="AREA")'
        one = re.sub(r"^(?:old|large|small|heavy|wooden)\s+", "", noun)
        if tail := TAIL.match(wish, start + len(words)):
            words, new = wish[start:tail.end()], new.replace('", area=', f' {tail["where"]}", area=') if tail["where"] else new
        if known:  # "the tables are overturned": those of the room
            call = f'furnish(area="AREA", what="{"one" if many == 1 else "the"} {one if many == 1 else several(one)} {how}")\n{new}'
        elif how == "broken" and broken_one(one):  # the game has such a one
            continue
        else:
            call = new
        out.append(Demand(words, "thing", many, start=start, how=call))
    return out


def checks(demand, files, areas):
    """demands.CHECKS: whether one of ours was made like that. What stands there already is counted by rooms/wrecks.py"""
    if demand.kind != "thing" or not (said := re.search(r'make_thing\(what="([^"]*)"', demand.how)) or not parsed(re.sub(r"^\d+ ", "", said[1]))[0]:
        return None
    asked = lambda words: (parsed(words)[0], getattr(maker.first_of(words), "shape", ""))
    wanted, have = asked(re.sub(r"^\d+ ", "", said[1])), 0
    for made_of in wished.sentences(files, areas):
        try:
            have += asked(re.sub(r"^\d+ ", "", made_of)) == wanted
        except ValueError:
            continue
    return (THERE, "") if have >= demand.many else None if "furnish(" in demand.how else (MISSING, f"{have} of {demand.many} {wanted[0]} there")
