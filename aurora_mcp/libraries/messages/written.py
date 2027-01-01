"""Letters, notes and books that somebody finds and reads: "a letter under the bed tells of a sunken treasure", "a note on the desk says 'Meet me at midnight'". For demands.WHOLE and demands.CHECKS. The thing
itself is made, whoever uses it reads it in a window, and what it tells of is not here. Library "messages"."""
import json
import re

import demands
import notices
import posting
from demands import MISSING, THERE, WRONG, Demand

PAPER = r"(?:(?!(?:and|with|who|that|which|of|in|on)\b)[\w'’-]+\s+){0,2}?(?:letters?|notes?|diary|journal|scroll|book|message)"
PLACE = r"(?:under|below|beneath|beside|next\s+to|near|behind|on|upon|in|inside|before|at)\s+(?:the|an?|his|her|their|its)\s+(?:(?!(?:and|that|which|who|tells?|says?)\b)[\w'’-]+\s+){0,2}?[\w'’-]+?"
TELLS = r"(?:tells?|telling|speaks?|speaking|warns?|warning|says?|saying|reads?)"
QUOTED = r"[,:]?\s*(?:\"[^\"]+\"|“[^”]+”|'[^']{4,}'(?!\w)|‘[^’]+’)"
ABOUT = r"\s+(?:of|about|that|how|why|where|who|what)\s+[^.;!?\n]+?"
LETTER = re.compile(rf"(?<![\w'’-])(?P<paper>(?:an?|the|one|another)\s+{PAPER})(?:\s+(?:(?:that|which)\s+)?(?:(?:lies|is|hides|waits|lying|hidden)\s+)?(?P<place>{PLACE}))?\s*,?\s+(?:(?:that|which|and)\s+)?(?P<tells>{TELLS}(?:{QUOTED}|{ABOUT}))"
                    r"(?=\s*(?:[.;!?\n]|$|,\s+(?:and|while|but)\b|\s(?:while|but)\b))", re.I)
IT_TELLS = re.compile(rf"(?<=[.!]\s)(?P<it>it|the\s+(?:letter|note|diary|journal|scroll|book|message))\s+(?P<tells>{TELLS}(?:{QUOTED}|{ABOUT}))(?=\s*(?:[.;!?\n]|$))", re.I)
ONE_OF_THEM = re.compile(rf"(?<![\w'’-])(?:an?|the)\s+{PAPER}(?![\w'’-])", re.I)


def text_of(tells):
    """What one reads: the words in quotes, or "It tells of a sunken treasure." """
    if quoted := notices.held(tells):
        return quoted[0].strip()
    verb = re.match(r"\w+", tells)
    plain = {"telling": "tells", "tell": "tells", "speaking": "speaks", "speak": "speaks", "warning": "warns", "warn": "warns", "saying": "says", "say": "says", "read": "says", "reads": "says"}.get(verb[0].lower(), verb[0].lower())
    return f"It {plain}{' '.join(f' {tells[verb.end():].strip()}'.split(' '))}."


def noun_of(paper):
    return paper.split()[-1].lower()


def reading(paper, tells):
    what = f'When somebody uses the {noun_of(paper)}, a window shows "{text_of(tells)}"'
    return f'screen_text(area="AREA", what={json.dumps(what, ensure_ascii=False)})'


def hears(wish, so_far=()):
    out = []
    for hit in LETTER.finditer(wish):
        paper, place = f"{'an' if (bare := re.sub(r'^(?:an?|the|one|another) +', '', hit['paper'], flags=re.I))[:1].lower() in 'aeiou' else 'a'} {bare}", hit["place"]
        bring = f'furnish(area="AREA", what="{re.sub("^(?:his|her|their|its|the) ", "a ", re.sub(r"^(?:next +to|[a-z]+) +", "", place, flags=re.I), flags=re.I)}") if it isn\'t there yet, then ' if place else ""
        beside = re.sub(r"^(?:next\s+to|[\w]+)\s+(?:an?|his|her|their|its|the)\s+", "the ", place, flags=re.I) if place else ""
        made = f'make_thing(what="{paper}", area="AREA"' + (f', next_to="{beside}"' if beside else "") + ', use="usable")'
        out.append(Demand(hit["paper"], "thing", start=hit.start("paper"), how="\n".join(dict.fromkeys((bring + made, f'make_thing(what="{paper}", area="AREA", use="usable")')))))
        if place:
            out.append(Demand(place, "thing", about=hit["paper"], start=hit.start("place"), how=bring + made))
        out.append(Demand(hit["tells"], "text", about=hit["paper"], start=hit.start("tells"), how=reading(hit["paper"], hit["tells"])))
    for hit in IT_TELLS.finditer(wish):
        before = [one for one in ONE_OF_THEM.finditer(wish, 0, hit.start())]
        if before and (hit["it"].lower() != "it" or not re.search(r"[.;!?\n]\s*\S", wish[before[-1].end():hit.start()])) and not any(one.start <= hit.start("tells") < one.end for one in out):
            out.append(Demand(hit["tells"], "text", about=before[-1][0], start=hit.start("tells"), how=reading(before[-1][0], hit["tells"])))
    return out


def checks(demand, files, areas):
    if demand.kind != "text" or not demand.about or not re.match(TELLS, demand.words, re.I):  # the others are for noticed.py
        return None
    wanted, there = text_of(demand.words), []
    for area in areas:
        if {f"{area}.are", f"{area}.git"} <= {*files}:
            there += posting.everything(demands.opened(files[f"{area}.are"]), demands.opened(files[f"{area}.git"]))
    if not (had := next((one for one in there if posting.same_words(one[1].text, wanted)), None)):
        return MISSING, f"nobody can read \"{notices.short(wanted, 40)}\" there"
    return (THERE, "") if had[0].kind == "thing" else (WRONG, "no thing shows it")
