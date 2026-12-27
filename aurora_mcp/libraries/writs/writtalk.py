"""What is said about writs: the talk of whoever hands them out, one for all of their writs, and what stands in the journal. Which line is said decides scripts/au_writ_if.nss. Library "writs"."""
import re

import dialogs
import questlines
import questtalk
from module_check import load_gff

IF, DO = "au_writ_if", "au_writ"
GOLD, XP, FAR, HOURS, MISSING = (f"<CUSTOM{n}>" for n in range(47110, 47115))  # au_writ_inc.nss, TOKEN
NUMBERS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
LATER, BYE = "Not now.", "Goodbye."


def one_of(noun):
    """writs -> writ, bounties -> bounty"""
    return re.sub(r"ies$", "y", noun) if noun.endswith("ies") else noun.removesuffix("s")


def an(words):
    return f"a{'n' * (words[:1].lower() in 'aeiou')} {words}"


def a_thing(words):
    """A rare ring, but the Ninth Lantern: what has a name of its own gets no "a" """
    return words if re.match(r"(?:an?|the|some)\s", words, re.I) or words.lower().endswith("s") and not words.lower().endswith("ss") else an(words)


def listing(some):
    some = [*some]
    return " and ".join(filter(None, (", ".join(some[:-1]), some[-1]))) if some else ""


def job(part, done=False):
    """"kill ten goblins in the Old Crypt", and if it is done "killed ten goblins in the Old Crypt" """
    places = [questlines.goal_place(one) for one in part.places]
    if part.goal == "see":
        return f"{'been to' if done else 'go to'} {listing(places)}"
    many = "" if part.many == 1 else f"{NUMBERS[part.many] if part.many < len(NUMBERS) else part.many} "
    what = f"the {part.what}" if part.many == 1 else f"{many}{part.what}"
    where = f" in {places[0]}" if places else ""
    return f"{'killed' if done else 'kill'} {what}{where}" if part.goal == "kill" else f"{'brought you' if done else 'bring me'} {what}{f' from {places[0]}' if places else ''}"


def all_of(writ, done=False):
    return listing(job(part, done) for part in writ.parts)


def pay(writ):
    """What it pays in words, with the numbers that the script puts in for whoever asks"""
    sums = [*filter(None, (f"{GOLD} gold" * bool(writ.gold), f"{XP} XP" * bool(writ.xp)))]
    gives = a_thing(writ.gives) if writ.gives else ""
    if gives and writ.luck < 100:
        return f"It pays {listing(sums)}, and with some luck {gives}." if sums else f"With some luck you get {gives} for it."
    return f"It pays {listing(filter(None, (*sums, gives)))}." if sums or gives else "It pays nothing but my thanks."


def lines_for(writer, writs):
    """-> what players can say to whoever hands them out, with all that follows. writs: [(tag, Writ)]"""
    noun, one = writer.noun, one_of(writer.noun)
    when = lambda what, tag="", **more: {"if": IF, "if_values": {"by": writer.key, "is": what} | ({"writ": tag} if tag else {}) | more}
    does = lambda what, tag: {"do": DO, "do_values": {"writ": tag, "does": what}}
    says = lambda text, *replies, **more: {"text": text, "replies": [*replies], **more}
    asks = []
    for tag, writ in writs:
        asks.append(says(f"I have {all_of(writ, done=True)}.", says("Well done. Here is what I promised.", says(BYE), **does("pays", tag)), **when("ready", tag)))
    for tag, writ in writs:
        said = all_of(writ)
        asks.append(says(f"What is the {one} \"{writ.title}\" about?", says(f"{said[:1].upper()}{said[1:]}. {pay(writ)}", says("I will do it.", says("Good. Come back to me when it is done."), **does("takes", tag)), says(LATER), **when("told", tag)),
                         **when("free", tag)))
    for tag, writ in writs:
        asks.append(says(f"How far am I with \"{writ.title}\"?", says(f"{FAR}.", says("I go on with it."), says("I give it up.", says("As you wish. Somebody else will do it."), **does("drops", tag)), **when("taken", tag)), **when("taken", tag)))
    asks.append(says("Is there nothing else?", says(f"No more {noun} for you today. Come back in {HOURS} hours.", **when("full")), **when("full")))
    if writer.ranks:
        last = len(writer.ranks) - 1
        asks.append(says("What do you think of me?", *(says(f"To me you are {an(name)}.{f' {MISSING} more {noun} done, and you are {an(writer.ranks[n + 1][0])}.' if n < last else ' There is nobody I trust more.'}",
                                                            **when("rank", rank=n)) for n, (name, _) in enumerate(writer.ranks))))
    asks.append(says(BYE))
    root = says(f"Do you have any {noun} for me?", says(writer.greets or f"I have {noun} for whoever wants to earn something. Which one is it?", *asks, **when("some")),
                says(f"I have nothing for you now. Come back when you have seen more of the world."), "", **when("rank"))
    root["replies"] = [line for line in root["replies"] if line]
    root["if_values"] = {"by": writer.key}  # "rank" without a number is true for everybody, and names whose line it is
    return [root]


def is_ours(key):
    """Which links belong to the talk of this one, for questtalk.without"""
    return lambda link, lines: str(link.get("Active", "")).lower() == IF and questtalk.asked(link).get("by") == key


def has(data, key):
    root = load_gff(data)[0]
    return any(is_ours(key)(link, ()) for one in root.get("EntryList") or () for link in one.get("RepliesList") or ())


def everywhere(data, key):
    """Whether each beginning of this conversation leads to the writs: a quest that came later has beginnings of its own"""
    root = load_gff(data)[0]
    return all(any(is_ours(key)(link, ()) for link in root["EntryList"][int(one["Index"])].get("RepliesList") or ()) for one in root.get("StartingList") or ())


def with_writs(data, writer, writs):
    """The conversation with these writs in it, and none that were there before. data: None if they had nothing to say"""
    if data is not None and has(data, writer.key):
        data = questtalk.without(data, is_ours(writer.key)) or data
    data = data or dialogs.written([{"text": questtalk.USUAL, "replies": []}])
    return questtalk.answered(data, [dialogs.line_of(line, 1) for line in lines_for(writer, writs)]) if writs else data


def in_journal(writer, writ, where):
    """The two entries: what is to be done, and that it is done"""
    who = questlines.named(writer.name)
    who = f"{who[:1].upper()}{who[1:]}"
    said = all_of(writ).replace("bring me", f"bring {questlines.named(writer.name)}")
    return {"10": f"{who} in {questlines.goal_place(where)} pays for this: {said}.", "20": f"It is done: {said}. {who} pays for it now."}
