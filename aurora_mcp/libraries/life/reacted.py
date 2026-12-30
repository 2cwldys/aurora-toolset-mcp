"""How people react in a wish, and whether they do: for demands.WHOLE and demands.CHECKS. What the words mean, reacting.py reads, here as in make_person, so both agree. What they do by the files stands in their
variables. Nobody else hears these words: the dwarves whom a guard greets are none to be made. Part of the library "life"."""
import re

import creatures
import demands
import dialogs
import doing
import reacting
import wiring
from demands import MISSING, THERE, WRONG, Demand
from module_check import variables_of

# "She greets everybody with 'Welcome to the fair!'": of one person that is how their talk begins, and of several a line that they say, see reacting.py
HELLO = re.compile(rf"\b(?:greet|welcom|invit)(?:e?s|ing)\s+(?:{reacting.ANYBODY})(?:\s+(?:(?:who|that)\s+)?(?:comes?|enters?|walks?|steps?|pass(?:es)?)(?:\s+(?:in|by|near|along|past))?)?[\s,:]*(?:\b(?:with(?: the words)?|by saying|saying|and (?:says?|shouts?|calls?))\b[\s,:]*)?(?P<said>{dialogs.QUOTED})", re.I)
SHOP = "the shop"  # whose hours are meant: everybody's who keeps one
ALL = re.compile(r"\b(?:they all|all of them|every ?(?:body|one)|they|them)\b", re.I)


def sentences(wish):
    """[(where it begins, a sentence)]. A point inside of what somebody says ends none"""
    masked = reacting.Masked(wish)
    out, at, start = [], 0, 0
    for one in re.split(r"(?<=[.;!?\n])", masked.text):
        length = len(masked.back(one))
        out.append((at, wish[at:at + length]))
        at += length
    return [one for one in out if one[1].strip()]


def heard_in(sentence):
    """-> ([(the words of a reaction, what they mean)], what is left of the sentence)"""
    read = reacting.Reader(sentence)
    return [(words, reacts) for words, reacts in read.taken if any(reacts._replace(lost=()))], reacting.opened(read.text)[0]


def hears(wish, so_far=()):
    out, folk = [], [one for one in so_far if one.kind == "person" and one.many]
    for at, sentence in sentences(wish):
        found, rest = heard_in(sentence)
        places = [(sentence.find(words), words, reacts) for words, reacts in found]
        places = sorted((start, start + len(words), reacts) for start, words, reacts in places if start >= 0)
        if len(places) < len(found):  # one was said inside of another
            places = [(0, len(sentence.rstrip(" .;!?\n")), sum((reacts for _, reacts in found), reacting.Reacts()))]
        for n in reversed(range(1, len(places))):  # "she remembers the player: the second time she says .."
            if re.match(r"\s*:", sentence[places[n - 1][1]:places[n][1]]):
                places[n - 1:n + 1] = [(places[n - 1][0], places[n][1], places[n - 1][2] + places[n][2])]
        if not places and (hello := HELLO.search(sentence)) and (those := [one for one in folk if one.start < at + hello.start()]) and those[-1].many == 1 and not re.search(r"\bthey\s+$", sentence[:hello.start()], re.I):
            she = re.search(r"\b(?:he|she)\s+$", sentence[:hello.start()], re.I)
            start = she.start() if she else hello.start()
            who = demands.the_one(those[-1].words)
            out.append(Demand(sentence[start:hello.end()], "talk", 1, those[-1].words, at + start, how=f'Write that talk yourself, with write_conversation and speaker="{who}", and let it begin with {hello["said"]}'))
        if not places:
            continue
        noun = re.fullmatch(r"\W*(?:(?:the|all|both|his|her|their|our)\s+(?:the\s+)?)?([\w' -]*?)\W*", rest, re.I)
        known = noun and (not noun[1] or reacting.earlier(noun[1], [wish[:at]]) is not None or re.search(rf"\b{re.escape(noun[1].split()[-1].rstrip('s'))}", wish[:at], re.I))
        shop = any(reacts.shop for *_, reacts in places) and not (noun and noun[1] and not re.fullmatch(reacting.SHOPS, noun[1], re.I))
        if known or shop:  # nothing else is said there
            places[0] = 0, *places[0][1:]
            places[-1] = places[-1][0], len(sentence.rstrip(" .;!?\n")), places[-1][2]
        near = doer.words if (doer := demands.the_doer(wish, folk, at + places[0][0] + len(re.match(r"[\s,:]*", sentence[places[0][0]:])[0]))) else ""
        about = SHOP if shop else noun[0].strip(" ,.:") if known and noun[1] else "everybody" if known and ALL.search(sentence) and not re.search(r"\b(?:she|he)\b", sentence, re.I) else near
        for start, end, _ in places:
            words = sentence[start:end]
            start, words = start + len(words) - len(words.lstrip(" ,:")), words.strip(" ,:")
            out.append(Demand(words, "doing", 1, about, at + start, how=f'make_person(area="AREA", who="{call(words, about, bool(known or shop))}")'))
    return out


def call(words, about, whole):
    """The sentence that make_person gets: "she" has nobody before her there"""
    words = re.sub(r"[\"“”]", "'", words)
    if about in (SHOP, "everybody", "") or whole and re.search(rf"\b{re.escape(about.split()[-1])}\b", words, re.I):
        return words
    who = re.sub(rf"^{demands.FIRST}\s+", "the ", about, flags=re.I)
    return f"{who} {re.sub(rf'^(?:(?:and|but|who|that|which|also|{reacting.HE})' + chr(92) + 's+)+', '', words, flags=re.I)}"


def outside(files, area):
    return not int(demands.opened(files[f"{area}.are"]).get("Flags", 0)) & 1 if f"{area}.are" in files else True


def lacks(reacts, entry, sheltered):
    """What of a reaction somebody doesn't do -> ["never: Greets dwarves"], [] if all is there"""
    had = variables_of(entry)
    rows, out = wiring.rows_of(had), []
    for row in reacts.rows:
        if row not in rows:
            when, what = reacting.in_words(row)
            other = next((reacting.in_words(one)[1] for one in rows if one.split(" | ")[0] == row.split(" | ")[0]), "")
            out.append(f"{when}: {other}, not {what}" if other else f"never: {when}")
    hours = {str(had[name]): str(had.get(f"AU_DO_H{name[9:]}", "")) for name in had if re.fullmatch(r"AU_HOURS_\d+", name)}
    for when, do, _, what in reacts.times:
        if when == "rain":
            if not had.get("AU_DO_R") and not (what == "inside" and sheltered):
                out.append("does nothing else when it rains")
        elif when not in hours:
            out.append(f"does nothing of its own from {wiring.span(when)}")
    if reacts.does and str(had.get("AU_DO")) != reacts.does[0]:
        out.append(f"does not {reacts.does[0]}")
    if reacts.shop and str(had.get("AU_OPEN")) != reacts.shop:
        out.append(f"open from {wiring.span(had['AU_OPEN'])}" if had.get("AU_OPEN") else "has no hours")
    if reacts.keeps == "ever" and not had.get("AU_KEEP"):
        out.append("forgets the player with the next start")
    if reacts.keeps and not rows:
        out.append("remembers nobody")
    return out


def checks(demand, files, areas):
    if demand.kind != "doing" or not demand.about:
        return None
    found, _ = heard_in(demand.words)
    if not found:
        return None
    reacts = sum((one for _, one in found), reacting.Reacts())
    everybody = [(area, one) for area in areas if f"{area}.git" in files for one in demands.opened(files[f"{area}.git"]).get("Creature List", ())]
    those = everybody if demand.about in ("everybody", SHOP) else demands.meant(demand.about, files, areas)
    if not those:
        return MISSING, "nobody is there who could do it"
    ways = [reacts, *(sum((one for _, one in meant), reacting.Reacts()) for said in re.findall(r'who="([^"]*)"', demand.how or "")[:1] if (meant := heard_in(said)[0]))]  # "the smaller ones help him": the call says who that is
    left = [(entry, min((lacks(way, entry, not outside(files, area)) for way in ways), key=len)) for area, entry in those]
    good, several = sum(not one for _, one in left), demand.about != SHOP and demands.number(demand.about, demand.about.split()[-1]) > 1 or demand.about == "everybody"
    if good == len(left) or good and not several:
        return THERE, ""
    state = WRONG if any(not re.match("never|has no|does no|remembers", one) for _, some in left for one in some) else MISSING
    return state, "; ".join(dict.fromkeys(f"{creatures.called(entry) or entry.get('Tag', '')}: {', '.join(some)}" for entry, some in left[:3] if some))
