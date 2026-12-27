"""Writs in a whole wish: for demands.WHOLE, and shelf.Tool.takes. "A village with a captain who hands out writs: 10 goblins, 5 wolf pelts" is a place, somebody in it, and writs, and none of the goblins stands in the village. What the
words mean writwords.py reads, here as in make_writs. Library "writs"."""
import re

import questwords
import ready
import writwords
from demands import MISSING, THERE, WRONG, Demand
from module_check import load_gff, variables_of

JOB = r"(?:writs?|bount(?:y|ies)|contracts?|(?:repeatable|recurring|daily)\s+(?:quests?|jobs?|tasks?))"
WHO = re.compile(rf"(?P<who>(?:(?:an?|the|one|another)\s+)?(?:[\w'’-]+\s+){{0,3}}?[\w'’-]+)\s*,?\s+(?:(?:who|that|and|which)\s+)?(?P<how>(?:also\s+)?(?:hands?\s+out|gives?\s+out|offers?|has|posts?|gives?|keeps?))\s+(?:(?:some|new|a few|the|\d+|two|three|four|five|six)\s+)*"
                 rf"(?:(?!(?:and|with|for|the|a)\b)[\w'-]+\s+)?(?P<noun>{JOB})\b", re.I)
BARE = re.compile(rf"\b(?:(?:some|a few|\d+|two|three|four|five|six)\s+)?(?:(?!(?:without|no|any)\b)[\w'-]+\s+)?{JOB}\b", re.I)
END = re.compile(r"[.!?]?\s*$|[.!?]\s+(?!(?:the\s+)?ranks?\b|(?:at most|only|for levels?)\b)|\n", re.I)
LEAD = re.compile(r"^(?:(?:and|with|also|then|there|is|are|make|have|let|please|has|in|it|which|where)\s+)+", re.I)
LIKE = "Captain Rolf hands out writs: 10 goblins for 100 gold, 5 wolf pelts, for levels 1 to 5"
UNSAID = f'make_writs(what=...), in the user\'s words: who hands them out, what has to be done and for which levels, as in "{LIKE}"'


def hears(wish, so_far=()):
    """demands.WHOLE. Writs go from whoever hands them out to the end of the sentence"""
    text, out, done = re.sub(questwords.Q, lambda said: "_" * len(said[0]), wish), [], 0
    for hit in BARE.finditer(text):
        if hit.start() < done:
            continue
        if no := re.search(r"\b(?:without|no)\s+(?:any\s+)?$", text[:hit.start()], re.I):
            done = hit.end()
            out.append(Demand(wish[no.start():done], "quest", 0, "", no.start()))
            continue
        since = max((one.end() for one in re.finditer(r"[.!?;\n]\s*", text[:hit.start()])), default=0)
        who = next((one for one in WHO.finditer(text, max(since, done)) if one.end() >= hit.end()), None)
        end = hit.end() + END.search(text[hit.end():]).start() if re.match(r"\s*(?:[:,-]|for\b|to\b|about\b)", text[hit.end():]) else hit.end()
        if not who or who.start() > hit.start():
            out.append(Demand(wish[hit.start():end].rstrip(" ,.;"), "quest", 1, "", hit.start(), how=UNSAID))
            done = end
            continue
        head = who["who"]
        lead = LEAD.match(head)
        begin = who.start() + (len(lead[0]) if lead else 0)
        name = wish[begin:who.start() + len(head)]
        words = wish[begin:end].rstrip(" ,.;")
        said = f"{name} {wish[who.start('how'):end].rstrip(' ,.;')}"
        order = writwords.read(said)
        call = said.replace('"', "'").replace("...", "\u2026")
        done = end
        out.append(Demand(words, "quest", 1, "", begin, how=f'make_writs(what="{call}")' if order.who and order.writs else UNSAID))
    return out


def checks(demand, files, areas):
    """demands.CHECKS: whether as many writs are there as these words ask for"""
    if demand.kind != "quest" or not re.search(rf"\b{JOB}\b", demand.words, re.I):
        return None
    many = str(variables_of(load_gff(files["module.ifo"])[0]).get("AU_WRITS", "")).split() if "module.ifo" in files else []
    if not demand.many:
        return (WRONG, "there are some", None) if many else (THERE, "", None)
    asked = max(1, len(writwords.read(calls[0][1]["what"]).writs)) if (calls := ready.calls(demand.how)) else 1
    return (THERE, "", None) if len(many) >= asked else (MISSING, f"{len(many)} of {asked} writs", None)


def takes(pieces, where):
    """shelf.Tool.takes: the words about writs that make_person or another tool of the engine got"""
    said = ", ".join(pieces)
    those = [one for one in hears(said) if one.how and one.how != UNSAID]
    return {"what": those[0].words} if those and those[0].start == 0 else None
