"""A ship as a place of its own: its deck lies under the open sky with water all around, and its cabins and its hold are an area below it.

The tileset Sea Ships has whole ships and nothing else, so a ship is no plan of rooms there but one piece on the water, and people and things stand on its deck."""
import re

import demands

FILE = "tss13"
SIZE = 6, 8  # with water on all sides
HULL = "Boat 5"  # the one with a wide deck without steps, and a hatch that leads below
SHIPS = r"(?:ships?|galleons?|frigates?|caravels?|carracks?|corvettes?|schooners?|sloops?|brigantines?|longships?|flagships?)"
DECK = re.compile(r"\b(?:(?:on|below|under|upper|lower|main|the|a|its|quarter) ?decks?(?! of (?:playing )?cards)|decks? of (?:an?|the|this|his|her)|at anchor|(?:at|on the open|on the high|across the) seas?|under (?:full )?sail|the helm|main ?mast|crow['’]s nest|at the (?:ship['’]s )?wheel)\b", re.I)
WITHIN = (r"(?:(?:(?:captain|crew|sailor|officer|passenger|cook)(?:['’]s|s['’]?)?|cargo|ship['’]s|small|dark|two|three|four)\s+)*(?:cabins?|(?:cargo )?holds?|galley|bilge|quarters|mess(?: room)?|storerooms?|powder room|brig)")
BELOW = re.compile(rf"\b(?:(?:below|under|beneath)\s+(?:the\s+)?decks?|(?:(?:the|an?|its|his|her)\s+)?(?P<room>(?:(?:two|three|four)\s+)?{WITHIN})(?=\s*(?:[,.;:!?\n]|$)|\s+(?:and|with|below|where|is|are|lies?|full|for|there|sits?|stands?|sleeps?|waits?|two|three|four|five|six|ten|an?|the)\b))", re.I)
# where the wish turns to one of the two: at the beginning of a part of a sentence. What follows lies there, until it turns again
TURN = re.compile(r"(?:^|(?<=[.;:,!?\n]))\s*(?:and\s+)?(?:(?P<up>(?:up\s+)?(?:on|across)\s+(?:the\s+|its\s+)?(?:(?:upper|main)\s+)?deck|(?:the\s+|its\s+)deck\b|at\s+the\s+(?:helm|wheel|bow|stern|rail(?:ing)?|mast)|above|outside)|"
                  rf"(?P<down>(?:down\s+)?(?:below|under|beneath|underneath|downstairs)\b(?:\s+(?:the\s+|its\s+)?decks?|\s+it)?|(?:down\s+)?in(?:side)?\s+(?:the|its|his|her)\s+{WITHIN}|(?:the|its)\s+{WITHIN}\s+(?:holds?|has|is)\b))(?![\w'’-])", re.I)
UP_THERE = re.compile(r"\b(?:on\s+(?:the\s+)?deck|(?:at|behind)\s+the\s+(?:helm|(?:ship['’]s\s+)?wheel|bow|stern|rail(?:ing)?|mast))\b", re.I)  # "three sailors on deck", wherever the sentence says it


def on_deck(name, rooms=""):
    """Whether such a place is the deck of a ship: "Pirate Ship" with "a captain's cabin, a hold" is its inside"""
    return bool(re.search(rf"\b{SHIPS}\b", f"{name}, {rooms}", re.I) and DECK.search(f"{name}, {rooms}") or re.search(r"\bdeck(?:$|\s+of\s+(?:the|an?|his|her)\b)", name.strip(), re.I) and not re.search(r"\b(?:below|under|lower)\b", name, re.I))


def spoken_of(wish):
    """(start, end) of the ship that a wish begins with and on whose deck something is, or None. One in a harbor is a thing there, and one without a deck only its cabins"""
    first = re.split(r"[.!?\n]", wish, maxsplit=1)[0]
    ship = re.search(rf"(?<![\w'’-]){SHIPS}(?![\w'’-])", first, re.I)
    if not ship or not DECK.search(wish) or re.search(r"\b(?:with|and|has|sees?|to|from|before|behind|beside|near|in|for|of the crew of)\s+(?:(?:the|an?|two|three|some)\s+)?(?:[\w-]+\s+){0,2}$", first[:ship.start()], re.I):
        return None
    return demands.whole(wish, ship.start()), ship.end()


def rooms_below(wish):
    """[(start, end, words)] of what lies below the deck"""
    return [(hit.start(), hit.end(), hit["room"] or "") for hit in BELOW.finditer(wish)]


def said(inner):
    """What was said of these rooms, as the words for a plan: "a captain's cabin, two cabins, a hold" """
    names = dict.fromkeys(re.sub(r"^holds?$", "cargo hold", words.lower().replace("’", "'")) for *_, words in inner if words)
    names = [one for one in names if not any(one != other and other.endswith(f" {one}") for other in names)]  # "the cabin" of a captain's cabin
    return [one if re.match(r"(?:two|three|four)\s|.*quarters$", one) else f"a {one}" for one in names]


def belongs(wish, deck, below):
    """-> of(where something is said): deck or below, the names of the two places. What a sentence begins with holds for the next ones, too: "In the hold: a chest. A rat sleeps". What it only comes to
    does not: "a ship with a deck, and below it a cabin. A captain waits" """
    spans, here = [], deck
    for part in re.finditer(r"[^.!?\n]+[.!?\n]*", wish):
        turns = [(hit.start("up") if hit["up"] else hit.start("down"), deck if hit["up"] else below) for hit in TURN.finditer(wish, *part.span())]
        first = turns and not re.search(r"\w", wish[part.start():turns[0][0]].lower().replace("and", ""))
        here = turns[0][1] if first else here
        spans += [(part.start(), deck if UP_THERE.search(part[0]) and not first else here), *turns]
    return lambda at: next((name for start, name in reversed(spans) if start <= at), deck)


def begun(name, width, height, rooms):
    """-> (width, height, [what is told]) for a ship on the water. rooms: what was said of it, of which only the deck is up here"""
    inner = said(rooms_below(rooms))
    told = [f"The ship is one piece with an open deck, so {' and '.join(inner)} lie{'s' * (len(inner) == 1)} below it, in an area of {'its' if len(inner) == 1 else 'their'} own: "
            f"new_area(name=\"Below Deck\", inside_of=\"{name} > {HULL}\", rooms=\"{', '.join(inner)}\")"] if inner else []
    return width or SIZE[0], height or SIZE[1], told


def launched(plan, area, words):
    """jobs.MORE: puts the ship onto the water of an area that was begun for one"""
    if not getattr(plan, "aboard", False) or plan.tileset(area).file.lower() != FILE or plan.standing(area):
        return []
    plan.aboard = False
    land = plan.land(area)
    path = next(entry["path"] for entry in land.set.entries if entry["path"][-1] == HULL and len(entry["path"]) == 4 and entry["path"][2] == "None")  # with water on both sides, and no quay
    said = plan.furnish(area, [{"kind": "building", "what": " > ".join(path), "x": max(0, (land.width - 1) // 2), "y": max(0, (land.height - 3) // 2)}])
    return [said[0], f"It lies on open water, and everybody stands on its deck. What is below it, cabins or a hold, lies behind {HULL}: new_area(inside_of=\"{plan.shown(area)} > {HULL}\")"]
