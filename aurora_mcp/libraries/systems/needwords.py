"""What a sentence says about hunger and thirst: how long food and water last, and whether somebody dies of it"""
import re
from typing import NamedTuple

import deathwords


class Rule(NamedTuple):
    food: int = 240   # minutes until somebody who is full has nothing left. 0: nobody gets hungry
    water: int = 180
    dies: bool = False


HUNGER, THIRST = r"(?:hung(?:er|ry)|starv\w+|food|eat(?:s|ing)?|meals?|bread)", r"(?:thirst\w*|water|drink(?:s|ing)?|dehydrat\w+)"
WHO = r"(?:players?|characters?|heroes?|pcs?|everybody|everyone|they|one|somebody|people\s+who\s+play)"
ABOUT = re.compile(rf"\b(?:hunger|starvation)\s+(?:and|&|or)\s+thirst\b|\b(?:hunger|thirst|survival|food)\s+(?:system|rules?|meter)\b|\b(?:players?|characters?|heroes?|pcs?)\s+(?:(?:can|shall|should|will|also)\s+)*(?:(?:get|become|are|grow)\s+(?:hungry|thirsty)"
                   rf"|(?:must|have\s+to|need\s+to|needs?)\s+(?:to\s+)?(?:eat|drink|food|water)|starve|die\s+(?:of|from)\s+(?:hunger|thirst))\b", re.I)
MORE = re.compile(rf"\b(?:{HUNGER}|{THIRST})\b", re.I)  # enough where there is hunger already
AWAY = re.compile(r"\b(?:take|turn|switch|remove|delete|get\s+rid\s+of|undo|stop)\b[^.]*\b(?:hunger|thirst|needs)\b(?![^.]*\bonly\b)|\bno\s+more\s+hunger\b|\bnobody\s+(?:is|gets)\s+hungry\s+any\s*more\b", re.I)
NO_HUNGER = r"\b(?:no|without|not)\s+(?:any\s+)?(?:hunger|hungry|food)\b|\b(?:only|just)\s+thirst\w*\b"
NO_THIRST = r"\b(?:no|without|not)\s+(?:any\s+)?(?:thirst\w*|water)\b|\b(?:only|just)\s+hunge?r\w*\b"
NOT_DIES = r"\b(?:nobody|no\s*one)\s+(?:ever\s+)?(?:dies|starves)\b[^,.;]*|\b(?:not|never|can't|cannot|don't|doesn't)\s+(?:die|starve)\b[^,.;]*"
DIES = r"\b(?:dies?|starves?|death|kills?|deadly)\b"
TIME = r"(?:(?P<many>\d+(?:\.5)?|an?|half\s+an?|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty|thirty)\s+)?(?P<unit>minutes?|hours?)\b"
SHORT = re.compile(rf"(?P<unit>minutes?|hours?)(?P<rest>\s*(?:,|and|,\s*and)\s+(?:{HUNGER}|{THIRST})\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve))\b(?!\s+(?:minute|hour))", re.I)  # "food four hours and water three"
PART = re.compile(r"\s*[;:]\s*|[.!]\s+|[.!]$|\s*,(?!\d)\s*(?:(?:and|but|then)\s+)*|\s+but\s+|(?<!hunger)(?<!hungry)(?<!starvation)\s+and\s+(?=(?:drink|water|thirst|eat|food|hunger|who|whoever|nobody|no|a|the|they|it)\b)", re.I)
FILLER = re.compile(rf"\b(?:{HUNGER}|{THIRST}|{WHO}|systems?|rules?|meters?|survival|please|make|build|add|create|set\s+up|i\s+want|we\s+need|there\s+(?:is|are)|an?|the|with|and|or|for|of|from|is|are|it|its|that|this|now|also|too|can|must|has|have|had|to|be|become|get|gets|grow|need|needs|in|at|on"
                    r"|shall|should|will|last|lasts|lasting|every|each|after|once|least|something|anything|nothing|again|enough|who|whoever|if|when|only|just|weaker|weak|at|long|time|real|about|full|empty|until|run|runs|out|does|do|without|own)\b|[^\w]", re.I)


def minutes(part):
    if not (hit := re.search(TIME, part, re.I)):
        return None
    hours = hit["unit"].lower().startswith("h")
    many = float(hit["many"]) if hit["many"] and hit["many"][0].isdigit() else deathwords.how_many(" ".join((hit["many"] or "one").split()))
    return max(1, round(many * (60 if hours else 1))) if many else None


def read(words, old=None):
    """-> (Rule, what of it was not understood)"""
    rule, lost = (old or Rule())._asdict(), []
    for part in filter(None, PART.split(SHORT.sub(r"\g<unit>\g<rest> \g<unit>", " ".join(words.split())))):
        left = part
        if re.search(NO_HUNGER, part, re.I):
            rule["food"], left = 0, re.sub(NO_HUNGER, "", left, flags=re.I)
            rule["water"] = rule["water"] or Rule().water
        elif re.search(NO_THIRST, part, re.I):
            rule["water"], left = 0, re.sub(NO_THIRST, "", left, flags=re.I)
            rule["food"] = rule["food"] or Rule().food
        elif time := minutes(part):
            hunger, thirst = (bool(re.search(rf"\b{one}\b", part, re.I)) for one in (HUNGER, THIRST))
            if hunger and thirst and len(those := [*re.finditer(TIME, part, re.I)]) == 2:  # "eat every four hours and drink every three hours"
                first = re.search(rf"\b{HUNGER}\b", part, re.I).start() < re.search(rf"\b{THIRST}\b", part, re.I).start()
                a, b = minutes(those[0][0]), minutes(those[1][0])
                rule |= {"food": a, "water": b} if first else {"food": b, "water": a}
            elif hunger != thirst:
                rule["food" if hunger else "water"] = time
            else:
                rule |= {name: time for name in ("food", "water") if rule[name]}
            left = re.sub(TIME, "", left, flags=re.I)
        if re.search(NOT_DIES, part, re.I):
            rule["dies"], left = False, re.sub(NOT_DIES, "", left, flags=re.I)
        elif re.search(DIES, part, re.I):
            rule["dies"], left = True, re.sub(DIES, "", left, flags=re.I)
        if len(FILLER.sub("", left)) > 2:
            lost.append(part.strip())
    return Rule(**rule), tuple(lost)
