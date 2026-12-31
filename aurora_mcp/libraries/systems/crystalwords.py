"""What a sentence says about crystals that remember a spot and lead back to it: how often one does, what it costs, how long they stand still for it, whether friends come along, and where it does nothing"""
import re
from typing import NamedTuple

import deathwords
import pitwords
import stonewords
from pitwords import GOLD, number, seconds
from warwords import in_full, titles_in


class Rule(NamedTuple):
    wait: int = 6     # seconds that they stand still before it leads them back
    uses: int = 0     # so often one crystal leads back, then it breaks. 0: again and again
    cost: int = 0     # gold for each way back
    rest: int = 0     # real minutes until the same character can go back again
    friends: int = 0  # 1: who of the party stands near comes along


class Order(NamedTuple):
    without: tuple = ()  # areas in which it does nothing, by their titles
    again: tuple = ()    # and in which it does again
    lost: tuple = ()


THING = r"(?:crystals?|stones?|gems?|gemstones?|runes?|shards?)"
BACK = r"(?:back|return(?:s|ing|ed)?|recall(?:s|ing|ed)?)"
SPOT = r"(?:spots?|places?|points?|where|positions?|locations?)"
NAMED = rf"(?:(?:recall|return(?:ing)?|homeward|way[- ]back|mark(?:ing)?)[- ]{THING}|{THING}\s+of\s+(?:return(?:ing)?|recall|the\s+way\s+back)|(?:hearth|home|recall)stones?)"
MARKS = rf"(?:remembers?|marks?|marking|keeps?|stores?|saves?|sets?)\s+(?:(?:an?|the|this|that|one|any|their|own|exact)\s+)*{SPOT}"
LEADS = r"(?:leads?|brings?|takes?|carr(?:y|ies)|teleports?|sends?|gets?|goes|go|comes?|jumps?|travels?|find(?:s)?(?:\s+the\s+way)?)"
ABOUT = re.compile(rf"\b(?:an?\s+|the\s+)?(?:(?!(?:and|or|the|an?|with|of|in|at|on|to|by|is|are|has|have|there|who|that|which|travel|way|teleport|portal|warp|sells?|buys?)\b)\w+\s+){{0,2}}?(?:{NAMED}\b"
                   rf"|{THING}\b[^.;]{{0,50}}?\b{MARKS}\b(?=[^.;]*\b(?:{BACK}|players?|characters?|they|one\s+can|you)\b)|{THING}\b[^.;]{{0,40}}?\b{LEADS}\b[^.;]{{0,30}}?\bback\s+to\s+(?:an?|the|this|that)\s+(?:\w+\s+)?(?:{SPOT}|marks?)\b)"
                   rf"|\bmark\s+(?:and|&)\s+(?:recall|return)\b|\b(?:players?|characters?)\s+(?:can\s+|may\s+)?mark\s+(?:an?|their|any)\s+(?:\w+\s+)?{SPOT}\s+(?:and|to)\s+(?:\w+\s+){{0,3}}?(?:{BACK})\b", re.I)
WHOM = r"(?:friends?|companions?|(?:the\s+)?(?:whole\s+)?(?:party|group)|(?:party|group)\s+members?|comrades?|fellows?)"
MORE = re.compile(rf"\b(?:crystals?|ways?\s+back|{WHOM}\s+(?:\w+\s+){{0,4}}?(?:along|behind))\b", re.I)  # enough where the rule is there already
AWAY = re.compile(rf"\b(?:remove|delete|take|turn|switch|get\s+rid\s+of|undo)\s+(?:all\s+)?(?:the\s+|these\s+)?(?:{NAMED}|crystals?)(?:\s+(?:away|off|out|again))*\s*[.!]?\s*$|\bno\s+more\s+{NAMED}\s*[.!]?\s*$|\bcrystals?\s+(?:do(?:es)?|lead)\s+(?:nothing|nowhere)(?:\s+(?:any\s*more|again|now))?\s*[.!]?\s*$", re.I)
COUNT = r"(?:\d+|once|twice|one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty)"
TIMES = re.compile(rf"\b(?:(?:only|exactly|just|at\s+most|up\s+to)\s+)*(?:(?P<adverb>once|twice)|(?P<many>{COUNT})\s+(?:times|uses|charges|journeys|returns|ways\s+back)|after\s+(?:(?:the|one|a|each|every)\s+)(?:first\s+)?(?:use|journey|return|way\s+back))\b(?!\s+(?:every|each|per|an?|in)\b)", re.I)
BREAKS = r"\b(?:breaks?|shatters?|is\s+used\s+up|are\s+used\s+up|crumbles?|is\s+gone|vanish(?:es)?)\b"
LASTS = r"\b(?:never\s+(?:breaks?|shatters?|wears?\s+out)|(?:doesn't|does\s+not|don't|do\s+not)\s+(?:break|shatter|wear\s+out)|again\s+and\s+again|as\s+often\s+as\s+(?:they|one|you)\s+(?:want|like)s?|for\s*ever|lasts?)\b"
AT_ONCE = r"\b(?:at\s+once|immediately|instantly|in\s+a\s+moment|without\s+(?:a\s+)?(?:delay|waiting))\b"
NO_REST = r"\b(?:at\s+any\s+time|without\s+(?:a\s+)?(?:rest|pause|cooldown)|no\s+(?:rest|pause|cooldown))\b"
EVERY = r"\b(?:every|each|per|between|until|cooldown|again\s+(?:only\s+)?after|rests?|pause|once\s+(?:in\s+)?an?)\b"
FRIENDS = rf"\b(?:takes?|brings?|leads?|carr(?:y|ies))?\s*(?:(?:their|the|all|your)\s+)*{WHOM}(?:\s+(?:who|that)\s+(?:stands?|are|is)\s+(?:near(?:by)?|close|beside|next\s+to|around)(?:\s+(?:them|by|it|to\s+them))?)?(?:\s+(?:nearby|beside\s+them))?(?:\s+(?:can\s+)?(?:comes?|goes|go|travels?|gets?|is|are)\b)?(?:\s+(?:along|too|as\s+well|with\s+(?:them|it)|back))*"
ALONE = rf"\b(?:nobody\s+(?:else\s+)?(?:comes|goes)\s+(?:along|with\s+them)|(?:only\s+)?(?:the\s+)?(?:owner|one\s+who\s+uses\s+it)\s+(?:alone|only)|{WHOM}\s+(?:stay|stays)\s+(?:behind|there)|without\s+(?:their\s+)?{WHOM}|alone)\b"
FREE = stonewords.FREE
NOT = r"\b(?:not|nobody|no\s*one|never|except|without|but\s+not|doesn't|don't|does\s+nothing|do\s+nothing|silent|dark|dead|no\s+way|no\s+use|forbidden|out\s+of)\b"
AGAIN = r"\b(?:works?\s+again|again\s+(?:in|also)|also\s+works?|works?\s+(?:also|too))\b"
PART = re.compile(r"\s*[;:]\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then)\s+)*|\s+but\s+|\s+and\s+(?=(?:it|they|that|which|breaks?|costs?|friends?|companions?|the\s+(?:party|group|way|crystals?)|each|every|only|once|nobody|whoever)\b)", re.I)
FILLER = re.compile(rf"\b(?:{NAMED}|{THING}|{MARKS}|{LEADS}|{BACK}|{SPOT}|mark(?:s|ed)?|remember(?:s|ed)?|recall|please|make|build|add|create|set\s+up|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|with|where|which|that|who|whoever|whom|between|from|to|and|or|for|of|in|into|at|on|by|is|are|be|been|it|its|this|these|those|them|they|their"
                    r"|now|new|also|more|too|as|well|can|may|must|shall|should|will|has|have|had|players?|characters?|each|every|everybody|everyone|one|once|somebody|you|your|own|use[sd]?|using|costs?|pays?|gold|only|first|before|again|after|then|minutes?|seconds?|hours?|until|long|stands?|still|stay|wait(?:s|ing)?|need|needs|way|ways|journeys?|magic(?:al)?"
                    r"|small|blue|green|red|white|clear|glowing|time|times|same|later|works?|take|there|here|if|when|not|move|moving|anywhere|everywhere|any|do(?:es)?)\b|[^\w]", re.I)


def times(hit):
    """How often: "twice" -> 2, "three times" -> 3, "after the first use" -> 1"""
    if hit["adverb"]:
        return {"once": 1, "twice": 2}[hit["adverb"].lower()]
    return (int(hit["many"]) if hit["many"].isdigit() else {"once": 1, "twice": 2, "twenty": 20}.get(hit["many"].lower()) or int(deathwords.how_many(hit["many"]) or 1)) if hit["many"] else 1


def read(words, old=None, areas=()):
    """-> (Rule, Order). old: how it is, and only what is said about it changes. areas: the titles of all"""
    rule, said, areas = (old or Rule())._asdict(), " ".join(words.replace("\u2019", "'").split()), [*areas]
    said = in_full(re.sub(r"^\s*In\s+[^:]{1,60}:\s*", "", said), areas)
    without, again, lost = [], [], []
    for begin, end, title in titles_in(said, areas):
        sentence = re.split(r"[.;]", said[:begin])[-1] + "~" + re.split(r"[.;]", said[end:])[0]
        if re.search(AGAIN, sentence, re.I):
            again.append(title)
        elif re.search(NOT, sentence, re.I):
            without.append(title)
        else:
            lost.append(title)  # where it works is everywhere, so the words mean something else
        said = f"{said[:begin]}{'~' * (end - begin)}{said[end:]}"
    if without or again:
        said = re.sub(r"[^.;,~]*~+[^.;,]*?(?=[.;,]|\s+and\s+(?!~)|$)(?:(?:\s*,|\s+and|\s+or)?\s*(?:the\s+|in\s+(?:the\s+)?)?~+[^.;,]*)*", " ", said)
    for part in filter(None, (one.strip() for one in PART.split(said))):
        left = part
        if gold := re.search(GOLD, left, re.I):
            rule["cost"], left = number(gold["gold"]), re.sub(GOLD, " ", left, flags=re.I)
        elif re.search(FREE, left, re.I):
            rule["cost"], left = 0, re.sub(FREE, " ", left, flags=re.I)
        if re.search(NO_REST, left, re.I):
            rule["rest"], left = 0, re.sub(NO_REST, " ", left, flags=re.I)
        hour = stonewords.HOURS.search(left)
        if (hour or seconds(left)) and (hour or re.search(EVERY, left, re.I)):
            rule["rest"], left = stonewords.minutes(left), re.sub(rf"(?:\bonly\s+)?(?:\bonce\s+)?{EVERY}|{pitwords.TIME}|\bonce\b", " ", stonewords.HOURS.sub(" ", left), flags=re.I)
        elif time := seconds(left):
            rule["wait"], left = min(120, time), re.sub(pitwords.TIME, " ", left, flags=re.I)
        elif re.search(AT_ONCE, left, re.I):
            rule["wait"], left = 0, re.sub(AT_ONCE, " ", left, flags=re.I)
        if re.search(LASTS, left, re.I):
            rule["uses"], left = 0, re.sub(LASTS, " ", left, flags=re.I)
        elif hit := TIMES.search(left):
            rule["uses"], left = times(hit), re.sub(BREAKS, " ", f"{left[:hit.start()]} {left[hit.end():]}", flags=re.I)
        elif re.search(BREAKS, left, re.I):
            rule["uses"], left = 1, re.sub(BREAKS, " ", left, flags=re.I)
        if re.search(ALONE, left, re.I):
            rule["friends"], left = 0, re.sub(ALONE, " ", left, flags=re.I)
        elif re.search(FRIENDS, left, re.I):
            rule["friends"], left = 1, re.sub(FRIENDS, " ", left, flags=re.I)
        if len(FILLER.sub("", left)) > 2:
            lost.append(part)
    return Rule(**rule), Order(tuple(dict.fromkeys(without)), tuple(dict.fromkeys(again)), tuple(lost))
