"""Quests in a whole wish: for demands.WHOLE, and shelf.Tool.takes. "A village with an inn, and a quest: the innkeeper wants the rats in the cellar dead" is a place, somebody in it, and a quest, and nothing in its words is a rat
to be put beside the bar. What they mean questwords.py reads, here as in make_quest. Whether a quest is there says the library "wishes". Library "campaigns"."""
import re

import demands
import questwords
from demands import Demand

QUEST = re.compile(r"\b(?:(?:an?|the|one|another|two|three|four|five|six|some|several|\d+)\s+)?(?:(?!(?:and|with|without|no|for|give|gives|has|have|make|or|the|this|that|only|after)\b)[\w-]+\s+){0,2}?(?:quests?|missions?|errands?)\b", re.I)
OFTEN = re.compile(r"\b(?:repeatable|recurring|daily|weekly)\b", re.I)  # who does those again and again gets them from the library "writs"
END = re.compile(rf"[.!?;]?\s*$|(?<=_)\s+(?=(?-i:[A-Z]))|[.!?;]\s+(?!(?:he |she |they |and )?(?:{'|'.join(questwords.SAYS)})\b)|\n", re.I)
ASKS_SO = "a quest: Marta has lost her ring in the Old Crypt, for 200 gold"
UNSAID = f'make_quest(what=...), in the user\'s words: who asks for what, where it is and for which reward, as in "{ASKS_SO}"'  # the dots are no text, so no program takes it for a whole call, see ready.py


def hears(wish, so_far=()):
    """demands.WHOLE. A quest goes from its word to the end of the sentence, and what they say in it belongs to it"""
    text, out, done = re.sub(questwords.Q, lambda said: "_" * len(said[0]), wish), [], 0
    for hit in QUEST.finditer(text):
        if hit.start() < done or OFTEN.search(hit[0]):
            continue
        if no := re.search(r"\b(?:without|no)\s+(?:any\s+)?$", text[:hit.start()], re.I):
            done = hit.end()
            out.append(Demand(wish[no.start():done], "quest", 0, "", no.start()))
            continue
        words, tells = wish[hit.start():], re.match(r"\s*(?:[:,-]|\b(?:in which|where|from|that|about|for|to)\b|_)", text[hit.end():], re.I)
        end = hit.start() + END.search(text[hit.start():]).start() if tells else hit.end()
        words = wish[hit.start():end].rstrip(" ,.;")
        one = questwords.read(words)
        if not (one.goal and one.giver):
            words = wish[hit.start():hit.end()]
        done = hit.start() + len(words)
        many = demands.number(words, "quests" if hit[0].lower().endswith("s") else "quest") if words == hit[0] else 1
        call = words.replace('"', "'").replace("...", "\u2026")  # three dots in a call mean that something is still to be said, and here the user has said them
        out.append(Demand(words, "quest", many, "", hit.start(), how=f'make_quest(what="{call}")' if one.goal and one.giver else UNSAID))
    return out


def takes(pieces, where):
    """shelf.Tool.takes: the words about a quest that make_person or another tool of the engine got"""
    said = ", ".join(pieces)
    those = [one for one in hears(said) if one.how != UNSAID]
    return {"what": those[0].words} if those and those[0].start == 0 else None
