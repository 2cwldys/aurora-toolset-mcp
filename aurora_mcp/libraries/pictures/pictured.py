"""What of a wish asks for painted pictures, and for nothing that stands in an area. In "paint me some pictures of a statue first" nobody wants paintings on a wall: a small model hung them up"""
import re

import painting
import settings
from demands import MISSING, THERE, Demand

SOME = r"(?:(?:some|a few|a couple of|several|two|three|four|[2-4]|an?|other|more)\s+)?"
KINDS = r"(?:(?:painted\s+)?(?:pictures?|images?)|sketch(?:es)?|drawings?|concept art|variants?|versions?|ideas?)"
LOOK = r"how\s+(?:it|this|that|they|he|she)\s+(?:could|might|would|may|should)\s+look(?:\s+like)?"
ASKS = re.compile(rf"\b(?:(?:please|first|now)\s+)*(?:paint|draw|sketch|show|give|make)\s+(?:(?:me|us)\s+)?(?:(?:first|please)\s+)?(?:{SOME}{KINDS}\b(?!\s+(?:on|for|in|at|above|behind|over|frames?)\b)|{LOOK})(?:\s+first)?(?:\s+of\b)?"
                  r"|(?:(?<=[.;:!?\n]\s)|(?<=^))imagine\b(?!\s+(?:that|if|how|you))", re.I)
THING = re.compile(r"[\s:,]*([^.;!?\n]+?)(?:\s+first)?(?:,?\s+(?:and|but|then)\b[^.;!?\n]*)?(?=[.;!?\n]|$)", re.I)


def hears(wish, so_far=()):
    if settings.of(painting.SETTING) != "on":  # then the words mean something else, or nothing that anybody could do
        return []
    out = []
    for hit in ASKS.finditer(wish):
        what = THING.match(wish, hit.end())
        out.append(Demand(hit[0], "looks", start=hit.start(), how=f'imagine("{" ".join(what[1].split())}")' if what else 'imagine("the user\'s words for it")'))
    return out


def checks(demand, files, areas):
    if demand.kind != "looks" or not demand.how.startswith("imagine("):
        return None
    return (THERE, "") if painting.ROUNDS else (MISSING, "nothing was painted yet")
