"""The answer to somebody who wants something to happen: which script of the game does it, where it hangs, what it needs there, and the exact call. The best one to three, never more."""
import difflib
import json
import re

import gamerules
import gamesearch
import gamewords
import nssreader
import tilebook
from gameindex import index, notes
from lookup import Find
from lookup import told as told_of

MOST, ROOM, SHORT = 3, 300, 190  # scripts in an answer, characters of the first of them, and of each other
CLOSE = 0.12  # what fits so much worse than the best isn't worth a line
TIE, SAFE = 0.03, 0.95  # a script that fits as well as a gap, and well enough, comes first
GAP = 0.7       # so well a wish has to be known as one the game has nothing for, to say so
OWN = {"story": "Made for one place of the original story: read it before you use it.", "henchman": "Made for the henchmen of the game.", "wizard": "Made for the toolset's plot wizard.",
       "test": "The makers of the game only tested with it."}
NOBODY = "Nobody has described it by hand, this was read from its code."
HAPPENS = {"ask", "loot", "fitlevel", "fitclass", "persuade", "bluff", "intimidate", "trap", "wound", *(name for name, idea in gamewords.IDEAS.items() if idea.weight == 2.0 and gamesearch.kind(name) is None)}
# what is asked by who builds, by who wants to know something, and what is said of a moment
BUILDING = re.compile(r"(?!(?:please )?(?:make|let|have) (?:him|her|it|them|me|us|you|somebody|someone|everybody|everyone|people) )\s*(?:(?:how|where) (?:do|can|could|should|would|to)\b(?: (?:i|we|you|one)\b)?\s*)?(?:please )?(?:i(?: want|'d like| would like| need) to )?(?:make|build|create|place|put|add|set|change|edit|write|save|copy|find|connect|link|"
                      r"light|name|rename|draw|design|import|install|upload|load|move)\b", re.I)
MADE = {"bank", "jail", "tree", "sail", "lift", "music", "rain", "cook", "fish", "size", "paint", "craft", "build", "guild", "duel", "map"}  # "make a ship in the harbor": it is built, and nothing happens
HAS = re.compile(r"\s*(?:a|an|the|some|my|one)\b[^,.;:]*\bwith (?:a|an|some|the)\b[^,.;:]*$", re.I)  # "an innkeeper with a talk" has one, and nothing happens
KNOWLEDGE = re.compile(r"\s*(?:what|why|where|which|who|how (?:large|big|many|much|long|high|tall|far|old))\b(?! scripts?\b)", re.I)
MOMENT = re.compile(r"\b(?:when|whenever|if|once|only|after|until|while|as soon as|every time|each time|by (?:it|him|her)self|again|whoever|who(?! (?:is|are))|that|somebody|someone|everybody|nobody)\b", re.I)
LESS = 0.1  # so much less an answer counts beside those of the guides, see lookup.MEETS, for each doubt: nothing happens in the question, nobody described the script, it is another one for the same wish, there is none
NAMED = 2.0  # and so much if the script was called by its name
GOOD, BEST = 0.7, 0.85  # so well a script has to fit where it is less sure that one is wanted: a described one where nothing else is known, and any other; from BEST on it stands behind the first of the guides
NAME = re.compile(r"\b(?:nw|x[0-3]|xp[12]|pus|inc|act|con|q2|m[123])_\w+")
PLACED = ("thing", "door", "trigger", "creature", "encounter", "store")


def wants(question):
    """How much a question sounds like one that a script answers: 3 surely, for something happens in it, or hurts, or is asked; 2 it may ("make a chest that heals"); 1 if nobody else knows more ("only potions in this
    box"); 0 not at all: "light a dungeon with torches" is about building, and "what is a waypoint" about knowing"""
    moment = MOMENT.search(question)
    built = None if moment else BUILDING.match(question)
    if built is None and not moment and KNOWLEDGE.match(question):
        return 0
    happens = any((gamewords.IDEAS[name].weight == 3.0 or name in HAPPENS) and not (built and name in MADE) for names, _ in gamewords.understood(question[built.end():] if built else question).groups for name in names)
    return (2 if built or not moment and HAS.match(question) else 3) if happens else 0 if built else 1


def hung(record, name):
    """The call that puts a script where it works"""
    values = json.dumps({**{event: name for event in record.event.split(" + ")}, **record.fills})
    if record.where in PLACED:
        return f'set_properties("AREA > TAG", {values})'
    if record.where in ("module", "area"):
        return f'set_properties("{"module" if record.where == "module" else "AREA"}", {values})'
    if record.where == "talk" and record.event in ("if", "do"):
        return f'write_conversation(NAME, [{{"text": "..", "{record.event}": "{name}"}}])'
    return f'read_script("{name}")'


def sentence(text):
    text = text.strip().rstrip(".")
    return f"{text[:1].upper()}{text[1:]}." if text else ""


def kin(record, whole):
    """The others of its family that differ in one thing, where there are fewest of them: "nw_t1_fireavgc (medium)" for a weak trap of fire"""
    ways = {}
    for other in whole.records if whole and record.kind else ():
        differ = [n for n, (one, its) in enumerate(zip(record.kind, other.kind)) if one != its] if other.family == record.family else ()
        if len(differ) == 1 and other.names[0] in whole.fits:
            ways.setdefault(differ[0], []).append(f"{other.names[0]} ({other.kind[differ[0]]})")
    return min(ways.values(), key=len, default=[])


def told(record, names, whole, room=ROOM):
    """What is said about it, the most important first, as much as there is room for. Never half a sentence"""
    ready = [*dict.fromkeys(map(tuple, whole.on.get(names[0], ()))), *record.on] if whole else record.on
    parts = [sentence(record.does), OWN.get(record.own, ""), NOBODY * (not record.hand), record.needs and f"Needs: {record.needs.rstrip('.')}.",
             ready and f"Ready in the palette: {', '.join(f'{title} ({code})' for title, code in ready[:2])}.", record.but and f"But: {record.but.rstrip('. ')}.", len(names) > 1 and f"The same or nearly: {', '.join(names[1:4])}.",
             (others := kin(record, whole)) and f"Of its kind: {', '.join(others[:3])}."]
    out = ""
    for part in filter(None, parts):
        if len(out) + len(part) < room:
            out += f" {part}" if out else part
    return out


def origin(name):
    """For which part of the game a script was made, and what it includes"""
    code = tilebook.shipped().get(f"{name}.nss", b"").decode("cp1252", "replace")
    includes = nssreader.Source(code).includes
    return f"Made for {gamerules.era(name)}{'; it includes ' + ', '.join(includes[:4]) if includes else ''}."


def chosen(question, whole):
    """[(how well it fits, Record, its names here)] of the best few, each family once; what the game has nothing for ends the list and comes alone, as the first"""
    records, known = (whole.records, whole.known) if whole else notes()
    out, families = [], set()
    found = gamesearch.best(question, known, 60)
    for fit, key in found:
        record = records[key]
        if fit < gamesearch.SURE or out and fit < max(out[0][0] - CLOSE, 0 if record.hand else GOOD):
            break
        if not record.names:
            close = [one for one in found if one[0] >= max(fit - TIE, SAFE) and records[one[1]].names]
            if not out and close:  # as good as that a script fits: then it is the answer
                continue
            return out or [(fit, record, ())]
        if record.family in families and record.family:
            continue
        if names := [name for name in record.names if not record.hand or not whole or name in whole.fits]:
            out.append((fit, record, names))
            families.add(record.family)
        if len(out) == MOST:
            break
    return out


def fixed(question, whole):
    """Somebody wants 25 gold, and the script gives 100: it is the right one, and has to be copied. [] if that isn't the matter"""
    asked = set(gamewords.understood(question).numbers)
    for fit, key in gamesearch.best(re.sub(r"\d+", " ", question), whole.known, 1) if asked else ():
        record, its = whole.records[key], {number for one in whole.known.entries if one.key == key for number in one.numbers}
        names = [name for name in record.names if not record.hand or name in whole.fits]
        if fit >= BEST and names and its and not its & asked:
            return [(fit, record._replace(but=f"its number is fixed: for {min(asked)} read_script it, and write it anew under a name of your own{'. Else: ' * bool(record.but)}{record.but}"), names)]
    return []


def closest(question, whole):
    found = chosen(question, whole)
    return found if found and found[0][0] >= BEST else fixed(question, whole) or found


def in_talk(question, least, whole):
    """The best that a line of a talk can do, or None if it fits less than that"""
    for fit, key in gamesearch.best(question, whole.known, 20):
        if whole.records[key].where == "talk" and fit >= least and (names := [name for name in whole.records[key].names if name in whole.named]):
            return fit, whole.records[key], names
    return None


def wishes(question, whole):
    """(the same for a question that may hold several wishes, whether it does): "he says it only once and gives me 100 gold". Of "he takes the letter and heals me" the game has only one: that is said, too"""
    all_of_it = closest(question, whole)
    texts = gamesearch.parts(question)
    every = [closest(part, whole) for part in texts]
    talk = any(found and found[0][1].where == "talk" for found in every)  # "the guard attacks me if I am evil" is about a talk: then he attacks after it
    parts = [talk and in_talk(text, min(BEST, found[0][0] - CLOSE), whole) or found[0] for text, found in zip(texts, every) if found and found[0][0] >= BEST]
    out = [one for n, one in enumerate(parts) if all(one[1].does != other[1].does for other in parts[:n])][:MOST]
    if len(out) == 1 and not all_of_it and every[0] and every[0][0][0] >= BEST:  # of the rest nobody here knows anything
        return [(fit * len(texts[0].split()) / len(question.split()), *rest) for fit, *rest in out], False
    if len(out) < 2 or all_of_it and all_of_it[0][0] > min(BEST, *(fit for fit, _, _ in out)):
        return all_of_it, False
    return out, True


def one_line(found):
    """The call for what belongs to one line of a talk: who hears it, and what it does. "" if that isn't the matter"""
    talk = [(record.event, names[0]) for _, record, names in found if names and record.where == "talk" and record.event in ("if", "do") for event in places(record)]
    return f'write_conversation(NAME, [{json.dumps({"text": "..", **dict(sorted(talk, reverse=True))})}])' if sorted(event for event, _ in talk) == ["do", "if"] else ""


def places(record):
    """What it takes of one line of a talk: a condition that remembers something needs the "do", too"""
    return {record.event, "do"} if record.event == "if" and '"do"' in record.needs else {record.event}


def rows(question, much):
    """[(how well it answers, Find)], see lookup.MEETS. much: how surely the question is about a script, see wants"""
    whole, out = index.open(True), []
    for name in dict.fromkeys(NAME.findall(question.lower())):  # "what does x2_plc_used_sit do?"
        if name in whole.named:
            record = whole.records[whole.named[name]]
            out.append((NAMED, Find(f"the game's script {name}", hung(record, name), f"{told(record, [name], whole)} {origin(name)}")))
    if out:
        return out[:MOST]
    found, several = wishes(question, whole)
    call, before = one_line(found) if several else "", set()
    for n, (fit, record, names) in enumerate(found):
        if not names:
            if fit >= (GAP if much > 1 else BEST):
                out.append((fit - LESS * (1 + (much < 3)), Find("the game's own scripts" + ", the other wish" * any(find.where == "the game's own scripts" for _, find in out), record.next, nothing(record))))
        elif much == 3 or fit >= (GOOD if record.hand and much == 1 else BEST):
            here = "the same call" if call and before and record.where == "talk" else call if call and record.where == "talk" else hung(record, names[0])
            more = f' A line of a talk has room for one "{record.event}": put this at the next one.' if several and record.where == "talk" and before & places(record) else ""
            before |= places(record) if record.where == "talk" else set()
            out.append((fit - LESS * ((much < 3) + (not record.hand) + n * (not several)), Find(f"the game's script {names[0]}", here, told(record, names, whole, SHORT if n else ROOM) + more)))
    if several:  # what belongs together stays together, and that two of them fit is no chance
        out = [(max(fit for fit, _ in out) + LESS, find) for _, find in out]
    return out[:None if much == 3 else 1]


def nothing(record):
    return f"None of them can {record.does}. {sentence(record.but) or 'This leads to what a script of your own needs for it.'}"


def meets(question, haks, data):
    """For lookup.MEETS"""
    much = 3 if NAME.search(question.lower()) else wants(question)
    return rows(question, much) if much and tilebook.shipped() else []


def also(text, where, haks, said, data):
    """For reference.ALSO: a sentence that stands in no script of the game is a wish"""
    if said or where != "game" or " " not in text.strip() or not tilebook.shipped():
        return said
    return "\n".join(told_of(rows(text, 3), text))


def meant(name, haks, data):
    """For reference.MEANT: read_script("a lever that opens the nearest door"), and names that are nearly right"""
    if not tilebook.shipped():
        return None
    if " " in name.strip():
        found = rows(name, 3)
        if not found:
            return None
        first = found[0][1]
        script = first.where.rpartition(" ")[2]
        return (script, told_of(found[:1], name)[0]) if script in index.open(True).named else ("", first.text + f" {first.call}")
    near = difflib.get_close_matches(name.lower().removesuffix(".nss"), index.open(True).named, 3, 0.8)
    return ("", f"Is it {' or '.join(near)}?") if near else None
