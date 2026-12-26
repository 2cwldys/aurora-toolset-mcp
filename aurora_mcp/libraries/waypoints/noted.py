"""Notes on the map in the middle of a longer sentence, and whether an area has them: for shelf.Maker, demands.WHOLE, demands.CHECKS and demands.MEANT. Nobody else hears these words: in "a note on the map that
says 'The old door'" are neither a map for the wall nor a door. What one of them says mapnotes.py reads. Library "waypoints"."""
import re
from typing import NamedTuple

import demands
import mapnotes
import patrols
from demands import MISSING, THERE, WRONG, Demand

MARK = "\ue111"  # stands for each letter of a text in quotation marks, so all other words keep their places
NOTE = re.compile(rf"(?<![\w-])(?:(?:{demands.FIRST}|hidden|secret|invisible|unseen|small|new|other)\s+)*(?:{mapnotes.SAYS.pattern})", re.I)
NO = re.compile(r"\b(?:no|without(?:\s+any)?)\s+$", re.I)
STILL = rf"(?:{MARK}|(?:that|which|it|is|are|says?|reads?|saying|reading|still|first|hidden|secret|invisible|unseen|not|called|named|with\s+the\s+(?:words?|text|name))\b)"  # goes on about the same note
ENDS = re.compile(rf"[.;!?\n]|,(?!\s*(?:(?:and|but)\s+)?{STILL})|\b(?:and|but)\b(?!\s+{STILL})|\b(?:then|where|who)\b", re.I)
MORE = re.compile(rf"\s*,?\s*(?:(?:and|then|plus)\s+)?(?P<one>(?:another|one|a\s+second|a\s+third|the\s+other)(?:\s+(?:one|more))?)\b(?=[^.;!?\n]*?(?:{MARK}|\b(?:says|reads)\b))", re.I)  # "..., and one in the hall that says ..."
SPEAKS = re.compile(r"\b(?:(?:that|which)\s+)?(?:says?|reads?|saying|reading|called|named|labell?ed)\b|\bwith\s+the\s+(?:words?|text|name)\b|:", re.I)
JOINTS = r"(?:[\s,]|\b(?:and|but|that|which|it|is|are)\b)+"
FOR_ALL = re.compile(r"\b(?:ways?\s+(?:out|in|on)|exits?|entrances?|doors?|passages|transitions?)\b", re.I)
POST = re.compile(r"(?:(?:his|her|its|their|the|a|an|own|guards?['’]?s?|sentr(?:y|ies))\s+)*posts?", re.I)


class Piece(NamedTuple):
    """The words for one note, or for several that are said together"""
    start: int
    words: str
    rows: tuple    # (what it says, whether it is hidden at first, where it lies: "in the first chamber" or "") of each
    lines: tuple   # the same, each as make_thing understands it best
    said: bool     # whether these are the user's own words. Without them any note will do


def cleaned(words):
    """Only the place of a note: "in the hall" of "in the hall that says" """
    words = mapnotes.HIDDEN.sub(" ", SPEAKS.sub(" ", words))
    return re.sub(rf"^{JOINTS}|{JOINTS}$", "", " ".join(words.split()), flags=re.I)


def piece(start, words, bare, lead):
    """bare: the words with MARK for what is quoted. lead: how many letters "a hidden note on the map" has"""
    quotes, hides = [hit.span() for hit in re.finditer(f"{MARK}+", bare)], lambda *some: any(mapnotes.HIDDEN.search(one) for one in some)
    if quotes:
        head, tails = bare[lead:quotes[0][0]], [bare[end:after] for (_, end), after in zip(quotes, [*(begin for begin, _ in quotes[1:]), len(bare)])]
        rows = [(words[a + 1:b - 1], hides(bare[:lead], head, tail), cleaned(tail) or cleaned(head) or cleaned(tails[-1])) for (a, b), tail in zip(quotes, tails)]
        return Piece(start, words, tuple(rows), tuple(f"a {'hidden ' * hidden}map note \"{said}\" {where}".strip() for said, hidden, where in rows), True)
    rest, hidden = mapnotes.HIDDEN.sub("", words[lead:]), hides(words)
    if hit := mapnotes.SPOKEN.search(rest):
        said, where = (hit[1] or hit[2]).strip(" .,"), cleaned(rest[:hit.start()])
        line = f"map note \"{said}\" {where}" if where else f"map note that says {said}"  # then a place may be in these words, and make_thing finds it
        return Piece(start, words, ((said, hidden, where),), (f"a {'hidden ' * hidden}{line}",), bool(where))
    lines = (f"a {'hidden ' * hidden}map note {rest.strip()}",) if re.match(r"\s*(?:for|of|about)\s", rest, re.I) else ()
    return Piece(start, words, (("", hidden, cleaned(rest)),), lines, False)


def pieces(text):
    """[Piece] of all notes on the map that these words ask for"""
    bare, out, at = mapnotes.QUOTED.sub(lambda hit: MARK * len(hit[0]), text), [], 0
    while hit := NOTE.search(bare, at):
        start, lead = hit.start(), hit.end()
        while True:
            end = stop.start() if (stop := ENDS.search(bare, lead)) else len(bare)
            words = text[start:end].rstrip(" ,\t")
            out.append(piece(start, words, bare[start:start + len(words)], lead - start))
            at = max(end, lead)
            if not (more := MORE.match(bare, start + len(words))):
                break
            start, lead = more.span("one")
    return out


def lines(text):
    """shelf.Maker.lines"""
    return [line for one in pieces(text) for line in one.lines]


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out = []
    for one in pieces(wish):
        none = NO.search(wish[:one.start]) or re.match(r"no\s", one.words, re.I)
        how = f"make_thing(what={chr(10).join(one.lines)!r}, area=\"AREA\")" if one.lines and not none else ""
        out.append(Demand(one.words, "way", 0 if none else len(one.rows), start=one.start, how=how))
    return out


def checks(demand, files, areas):
    """demands.CHECKS"""
    if demand.kind != "way" or not (those := pieces(demand.words)) or those[0].start:
        return None
    there = [area for area in areas if files.get(f"{area}.git")]
    notes = [note[:2] for area in there for note in mapnotes.notes_in(files[f"{area}.git"])]
    if not demand.many:
        return (WRONG, f"one says \"{notes[0][0]}\"") if notes else (THERE, "")
    if those[0].said:
        for said, hidden, _ in those[0].rows:
            if not (its := [shown for words, shown in notes if words == said]):
                return MISSING, f"no note on the map says \"{said}\""
            if hidden is True in its:
                return WRONG, f"players see \"{said}\" from the start"
            if not hidden and True not in its:
                return WRONG, f"\"{said}\" is hidden at first"
        return THERE, ""
    if FOR_ALL.search(demand.words) and (bare := [title for area in there for title, *_, told in mapnotes.ways_out(patrols.Walkers(files, grounds=False), area) if not told]):
        return MISSING, f"none tells that one gets to {', '.join(bare[:4])}"
    return (THERE, "") if notes else (MISSING, "there is no note on the map")


def meant_by(words, files, areas):
    """demands.MEANT: "his post" is a waypoint"""
    if not POST.fullmatch(words.strip()):
        return []
    return [(area, one) for area in areas if files.get(f"{area}.git") for one in demands.opened(files[f"{area}.git"]).get("WaypointList") or () if re.match(r"(?:POST|NIGHT)_", str(one.get("Tag", "")))]
