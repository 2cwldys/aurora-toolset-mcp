"""Places with a name that stands alone: "The Stone Lion is a tavern", "an inn, the Golden Knight", "the inn The Prancing Pony", "The Stone Lion Tavern". The lion, the knight and the sailor of a sign are nobody.
"A tavern called The Stone Lion" is heard in sites.py"""
import re

import demands
from demands import Demand

WORD = r"[A-ZÀ-Þ](?:[\w-]|['’](?!s\b)|['’]s(?=\s+[A-ZÀ-Þ]))*"
NAME = rf"(?P<name>(?:[Tt]he\s+)?{WORD}(?:\s+(?:(?:of|and|the)\s+)*{WORD})*)"
HOUSE = r"(?i:inns?|taverns?|pubs?|ale ?houses?|tap ?houses?|guest ?houses?|hotels?|hostels?|theat(?:er|re)|brewery|gambling (?:house|den)|bath ?house|tea ?house|coffee ?house)"  # what has a sign over its door
BEGIN = r"(?:^|(?<=[.;:!?\n]))\s*(?:(?:Please|Now|Then|And)\s+)?"
IS_A = re.compile(rf"{BEGIN}{NAME}\s*(?:,|\s(?:is|was)(?:\s+(?:called|only|also|just))?)\s+(?=(?:an?|the)\s+(?P<what>[^.,;:!?\n]+))")  # "The Stone Lion is an old inn", "The Stone Lion, a tavern"
BEHIND = re.compile(rf"\s*(?:,|:)\s+{NAME}(?=\s*(?:[.,;!?\n]|$)|\s+(?:with|where|in|on|at|by|near)\b)")  # "an inn, the Golden Knight"
ITS_OWN = re.compile(rf"\s+{NAME}(?![\w'’-])")  # "the inn The Prancing Pony"
IN_IT = re.compile(rf"(?<![\w'’-]){NAME}\s+(?P<noun>(?-i:Inn|Tavern|Pub|Alehouse|Taphouse|Guesthouse|Hotel|Hostel|Theater|Theatre|Brewery|Bathhouse|Teahouse|Coffeehouse))(?![\w'’-])(?!\s+[A-ZÀ-Þ])")  # "The Stone Lion Tavern"
NO_NAME = re.compile(r"(?:the|there|it|this|that|here|he|she|they|we|you|i|please|make|build|create|design|next|first|then|now|inside|outside|below|above|upstairs|downstairs|every|each|one|once|somebody|nobody|everybody)", re.I)


def is_name(words):
    return bool(re.search(r"[A-ZÀ-Þ]", re.sub(r"^The\s+", "", words))) and not NO_NAME.fullmatch(words)


def named(wish):
    """[(where the name stands, where the word for the place stands)], each as (start, end)"""
    import sites  # it asks this file for the names
    out = []
    for noun in sites.NOUN.finditer(wish):
        start, end = sites.phrase(wish, noun)
        if any(start <= at[0] < end for _, at in out):
            continue
        if whole := next((hit for hit in IN_IT.finditer(wish) if hit.start("noun") == noun.start() and is_name(hit["name"])), None):
            out.append((whole.span(), (min(start, whole.start()), end)))
            continue
        hit = next((hit for hit in IS_A.finditer(wish, 0, end) if hit.end() == start and not re.search(rf"\b(?:{demands.JOINTS}|who|that|which|by|near)\b", wish[start:noun.start()], re.I)), None)
        if hit and re.match(r"\s*(?:[.,;:!?\n]|$)|\s+(?:with|where|that|which|and|in|on|at|by|near|beside|behind|outside|full|for|of|from|under|over|above|below)\b", wish[end:]):  # but "Bruno is a tavern keeper"
            pass
        elif re.fullmatch(HOUSE, noun[0]) and noun.end() == end and not re.match(r"[A-Z]", noun[0]):
            hit = BEHIND.match(wish, end) or ITS_OWN.match(wish, end)
        else:
            hit = None
        if hit and is_name(hit["name"]):
            out.append((hit.span("name"), (start, end)))
    return out


def called(wish):
    """The same of "a tavern called the Golden Lion", which wishes/titles.py hears"""
    import sites
    those = [(hit.span("name"), sites.phrase(wish, noun)) for noun in sites.NOUN.finditer(wish) if (hit := sites.CALLED.match(wish, sites.phrase(wish, noun)[1]))]
    return [(name, what) for name, what in those if is_name(wish[slice(*name)])]


INSIDE = r"(?:in|inside|within|at)\s+(?:the\s+)?"


def spoken_again(wish, those):
    """[(where "in the Golden Lion" stands, where the word for that tavern stands)]: later in the wish its name alone is enough, and no lion comes of it"""
    out = []
    for name, what in those:
        bare_name = re.sub(r"^The\s+", "", wish[slice(*name)], flags=re.I)
        out += [(hit.span(), what) for hit in re.finditer(rf"\b(?i:{INSIDE}){re.escape(bare_name)}(?![\w'’-]|\s+[A-ZÀ-Þ])", wish) if hit.start() >= max(name[1], what[1])]
    return out


def hears(wish, so_far=()):
    """demands.WHOLE: the names, so that nobody hears somebody in them"""
    out = []
    for name, what in named(wish):
        words, start = wish[slice(*name)], name[0]
        if name[1] == what[1]:  # "sings in the Stone Lion Inn" is left as "sings in the Inn"
            words = re.sub(r"^The\s+|\s+\S+$", "", words, flags=re.I)
            start = wish.index(words, start)
        out.append(Demand(words, "looks", about=wish[slice(*what)], start=start, place=str(what[0])))
    return out + [Demand(wish[slice(*said)], "looks", about=wish[slice(*what)], start=said[0], place=str(what[0])) for said, what in dict(spoken_again(wish, [*named(wish), *called(wish)])).items()]


def of(wish, start):
    """The name of the place whose words begin there, or "" """
    return next((wish[slice(*name)] for name, what in named(wish) if what[0] == start), "")


def bare(words, wish):
    """What a place is, without its name: "an inn" for "The Stone Lion Inn". Whoever plans rooms would look for a lion"""
    for hit in IN_IT.finditer(wish):
        if is_name(hit["name"]):
            noun = hit["noun"].lower()
            words = re.sub(rf"(?:\b(?:an?|the)\s+)?{re.escape(re.sub(r'^The ', '', hit[0], flags=re.I))}", f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}", words, flags=re.I)
    return words


def name_of(words):
    return re.sub(rf"^(?i:{INSIDE})", "", words)


def is_one(demand):
    return demand.kind == "looks" and bool(demand.about) and bool(re.fullmatch(NAME, name_of(demand.words))) and is_name(name_of(demand.words))


def checks(demand, files, areas):
    """demands.CHECKS"""
    import sites
    if not is_one(demand) or not sites.NOUN.search(demand.about):
        return None
    [its] = demands.checked([demand._replace(words=f"called {name_of(demand.words)}", place="", state=demands.OPEN)], files, areas)  # whoever knows whether anything there is called so
    return (its.state, its.why) if its.state in (demands.THERE, demands.WRONG, demands.MISSING) else None
