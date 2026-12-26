"""Music of its own in a wish, and whether an area has it: for demands.WHOLE and demands.CHECKS"""
import re

import demands
import playing
from demands import MISSING, THERE, Demand
from musical import BY, DANCES, PLAYERS, SOUNDS, TIME, WORDS, is_own, timed

WISH = re.compile(rf"(?:\b{TIME}\s*,?\s*)?\b(?:(?:an?|some|the|its|their)\s+)?{WORDS}{{0,4}}{SOUNDS}\b(?! (?:stand|box|room|book)){BY}(?:\s+(?:and\s+)?{TIME})*", re.I)
# "by day a merry fiddle tune plays, and a quiet harp by night": what goes on like that is about the same music
MORE = re.compile(rf"(?:\s+(?:plays?|sounds?|is played|(?:is|can be) heard))?(?:\s*[,;:]\s*(?:(?:and|but)\s+)?|\s+(?:and|but)\s+){timed(f'{SOUNDS}|{DANCES}|{PLAYERS}')}", re.I)
PLAYED = re.compile(r"\b(?:plays?|playing|sings?|singing|hums?|performs?|whistl\w+|bards?|minstrels?|musicians?|knows?|wrote|about|says?|asks?)\b(?:(?!\band\b)[^,.;!?\n])*$", re.I)  # then somebody does it, and no area


def hears(wish, so_far=()):
    out, taken, at = [], [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk")], 0
    while hit := WISH.search(wish, at):
        start, at = hit.span()
        while more := MORE.match(wish, at):
            at = more.end()
        words = wish[start:at]
        if is_own(words) and not PLAYED.search(wish[:start]) and all(at <= a or start >= b for a, b in taken):
            out.append(Demand(words, "mood", start=start, how=f'make_music(what="{words}", area="AREA")'))
    return out


def checks(demand, files, areas):
    if demand.kind != "mood" or not demand.how.startswith("make_music"):
        return None
    gits = [demands.opened(files[f"{area}.git"]) for area in areas if files.get(f"{area}.git")]
    return (THERE, "") if any(playing.plays_own(git) for git in gits) else (MISSING, "no music of its own plays there")
