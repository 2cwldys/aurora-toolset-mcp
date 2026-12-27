"""What of a wish is about the game's own numbers, and whether they are as it was said: for demands.WHOLE and demands.CHECKS. In "wizards have a d6 and potions weigh nothing" nobody asks for a wizard or a potion in an
area, and a client that tells the user's words along would be sent to make them"""
import functools
import json
import re

import gamechanges
import recipecards
import tilebook
import tweaks
from amounts import Amount
from demands import MISSING, THERE, Demand
from shelf import bench

SENTENCE = re.compile(r"(?:[^.;!?\n]|\.(?=\d))+")
JOINT = re.compile(r"\s*,\s*(?:(?:and|but)\s+)?|\s+(?:and|but)\s+", re.I)
MOST = 9  # parts of a sentence that are one wish together, such as "arrows, bolts and bullets stack to 500"
RULES = r"(?:experience|xp|level cap|(?:max(?:imum)?|highest) level|penalt(?:y|ies)|multi-?class\w*|classes|skill points?|hit points?|hit di(?:e|ce)|resting)"
EVERYBODY = r"(?:players?|characters|monks|creatures|monsters|everybody|nobody)"
VERB = re.compile(rf"\b(?:{gamechanges.VERB}|be|crits?|make|let|set|put|raise|lower|reduce|increase|double|halve|give|ban|forbid|disable|allow|remove|only|{RULES})\b")
PIECE = re.compile(rf"^(?!(?:give|stack) )(?:{gamechanges.VERB}\b|[^a-z])")  # "needs Toughness and constitution 13" goes on about something else
SOMEBODY = re.compile(r"^(?:(?:let|make|give|set) )?(?:an?|the|one|two|three|four|five|six|some|several|many|his|her|their|its|this|that|these|those|another|\d+)\b(?! (?:game|module|world|server)\b)")
ELSE = re.compile(r"\b(?:it|its|he|she|they|them|him|her|his|their|this|that|there|here|around(?! \d)|through|along|past|behind|towards?|into|across|beside|inside|outside|near|under|up and down|back and forth|than (?:the|an?|his|her|their))\b")
AGAIN = "plus", "times", "step"  # "half as heavy" is something else each time that it is worked out
NEVER, TWICE = "never changed", "done, and it would be done a second time"
changed, carried_out = {}, set()  # {(table, row, column): what stands there since make_rule changed it}, and the words for which it did


def hears(wish, so_far=()):
    return [Demand(words, "rule", start=start, how=f"make_rule({json.dumps(words, ensure_ascii=False)})") for start, words in asked_for(wish, tuple(bench.module_haks()))]


@functools.lru_cache(16)
def asked_for(wish, haks):
    """[(where, the words)] of all that is surely about the numbers of the game: whole sentences, or what stands between "and" in one that asks for something else, too"""
    out = []
    for sentence in SENTENCE.finditer(wish):
        if gamechanges.NEW.search(tweaks.simple(sentence[0])):
            continue  # of a new race that is "20% smaller" no number of the game is another one
        cuts = [(sentence.start(), sentence.start()), *((sentence.start() + hit.start(), sentence.start() + hit.end()) for hit in JOINT.finditer(sentence[0])), (sentence.end(), sentence.end())]
        parts = [(begins, ends) for (_, begins), (ends, _) in zip(cuts, cuts[1:]) if ends > begins]
        some, n = [could_be(wish[begins:ends]) for begins, ends in parts], 0
        while n < len(parts):
            last = next((m for m in range(min(len(parts), n + MOST), n, -1) if any(some[n:m]) and is_one(wish[parts[n][0]:parts[m - 1][1]], haks)), 0)
            if last:
                words = wish[parts[n][0]:parts[last - 1][1]]
                out.append((parts[n][0] + len(words) - len(words.lstrip()), words.strip()))
            n = last or n + 1
    return out


tilebook.forget.append(asked_for)  # another hak has other names


def could_be(words):
    """Whether any recipe has a word or a unit of these. It needs no table, so most wishes for an area cost next to nothing here"""
    text = tweaks.simple(words)
    return bool(gamechanges.BACK.search(text)) or any(not card.bare and (any(said.search(text) for said in card.say) or tweaks.Reader.by_unit(card, text)) for card in recipecards.all_cards())


def is_one(words, haks):
    """Stricter than make_rule, which is only called when somebody took it for one: nobody else hears these words any more. "Wizards walk slower" is a number, and "the wizard walks slowly" is for those who make him"""
    text = tweaks.simple(words)
    if gamechanges.BACK.search(text):
        return goes_back(gamechanges.BACK.sub(" ", text), haks)
    if len(text.split()) < 3 or PIECE.search(text) or not VERB.search(text) or ELSE.search(text) or gamechanges.looks(words) or not gamechanges.means(words, haks):
        return False
    everywhere = re.search(r"\bin (?:my|our|the) (?:module|game|world|server)\b", words, re.I)
    for one in gamechanges.at_hand("my_things", haks)[2].read(text):
        named = {kind for kind, thing in one.things.items() if thing.words and thing.words in one.words}
        if not named and not one.carried and not re.search(rf"\b{RULES}\b", one.words) and not (isinstance(one.amount, Amount) and re.search(rf"\b{EVERYBODY}\b", one.words)):
            return False
        if SOMEBODY.search(one.words) and not everywhere and not re.match(rf"(?:the|an?) {RULES}\b", one.words) and (not named or named & {"class", "race", "creature"}):
            return False
        if "creature" in named and not isinstance(one.amount, Amount) and not one.card.answers:
            return False  # "slowly" is how somebody walks, and "slower" another number
        if "feat" in named and not one.levels and re.search(r"\bha(?:ve|s)\b", one.words):
            return False  # "fighters have shields" are people with shields, and "fighters get Shield Proficiency" is a rule
    return True


def goes_back(rest, haks):
    """ "Wizards back to how they were": names from the tables, and nothing else is said. "The king looks as before" is about somebody"""
    names = gamechanges.at_hand("my_things", haks)[1]
    found = [thing for kind in names.kinds.values() for thing in names.find(kind.name, rest)]
    said = [hit for hit in re.finditer(r"[a-z]+", rest) if hit[0] not in tweaks.FILL and not any(thing.start <= hit.start() < thing.end for thing in found)]
    return any(names.kinds[thing.kind].table for thing in found) and not said and not ELSE.search(rest)  # "strength back to normal" alone is about somebody


def note(plan):
    """What make_rule has changed, or shows"""
    changed.update({(cell.table, cell.row, cell.column): cell.after for done in plan.dones for cell in done.cells})
    carried_out.update(done.wish.words for done in plan.dones if done.cells and done.wish)  # "arrows back to how they were" has no recipe


def state(done):
    """How far one wish of a sentence is: it was worked out once more just now, so nothing is left to change if it is done -> THERE, MISSING, TWICE, or "" if nobody can tell"""
    if not done.wish:
        return MISSING  # it shall go back to how it was, and there is still something that is another number
    counts_from_there = getattr(done.wish.amount, "how", "") in AGAIN
    was = [changed.get((cell.table, cell.row, cell.column), NEVER) for cell in done.cells]
    if not was:
        return THERE if done.lines and (not counts_from_there or done.wish.words in carried_out) else ""  # a stack of 1 can't be halved: it stays as it is, and is not as they said
    if set(was) == {NEVER}:
        return MISSING
    return TWICE if counts_from_there and was == [cell.before for cell in done.cells] else ""  # else it was changed with other words: they thought better of it


def checks(demand, files, areas):
    """files: of the module, and the tables that are only shown so far"""
    if demand.kind != "rule" or not demand.how.startswith("make_rule("):
        return None
    try:
        plan = gamechanges.planned(demand.words, haks=bench.module_haks(), texts=bench.module_tlk(), shown={name: data for name, data in files.items() if name.endswith(".2da")})
    except ValueError:  # out of bounds, or nothing is left to take back
        return (THERE, "") if gamechanges.BACK.search(tweaks.simple(demand.words)) else None
    found = {state(done) for done in plan.dones}
    if not found or "" in found or {TWICE, MISSING} <= found:  # no table can do it, nobody can tell, or a part of it would be done twice
        return None
    return (MISSING, "it is not changed yet") if MISSING in found else (THERE, "")
