"""Movements that the game doesn't have: a smith who hammers, a maid who sweeps, a drunkard who waves, or one that is told moment by moment. What this library brings along. gestures.py reads the sheets,
puppet.py and rhythm.py make the joints follow, ownmoves.py writes them where all races find them, kindred.py fits them to other arms for whoever asks for it, teaching.py lets people do them"""
import re

import chores
import living
import ownmoves
import teaching
from shelf import Library

MOVES = r"(?:own |new |custom )?(?:movements?|animations?|gestures?)"
here = Library(__file__, "1.0", "movements that the game doesn't have: hammering, sweeping, digging, waving, and your own", needs=("life",), words=rf"\b{MOVES}\b",
               parts=[["a movement of one's own", rf"\b{MOVES}\b", "make_movement(what they do, who)"]],
               tries=[("teach somebody to sweep, and let them do it slowly", {
                   "the movement is there": lambda old, new: any("sweep" in name for hak in new.haks for name in ownmoves.of_hak(hak)),
                   "somebody does it": lambda old, new: any(re.search(rb"move\d\d[^\0]{0,12}sweep", data) for name, data in new.files.items() if name.endswith(".git"))})])

living.BETTER.append(teaching.better)
chores.MORE.append((teaching.rows, teaching.base, teaching.calls))


def only_lists(given):
    return not str(given.get("who") or "").strip() and bool(teaching.LIST.fullmatch(str(given.get("what") or "")))


@here.tool(whole=True, looks=only_lists, sees=lambda **given: teaching.seen(**given), doing="Teaches a movement: {what}")
def make_movement(what: str = "list", who: str = "", hak: str = "my_things"):
    """A movement that the game lacks: "hammers", "sweeps". See guide.

    who: "the smith" does it from then on. "list" names them all, "all" brings all of them along for scripts. "slowly", "faster" and "with the left hand" change one, a ";" stands between several.
    One of your own is told moment by moment, each with its second: "salutes 0: right hand at the brow, right elbow out 80 1.5: right hand at the brow"."""
    return teaching.given(what, who, hak)
