"""What whoever keeps a shop of ours carries in their variables: what it sells in the user's own words, for which level, and which store opens. So the next sentence can change a shop, a card can tell of it, and what
somebody put into it by hand stays. Library "shops"."""
import re
from typing import NamedTuple

import goods
from module_check import variables_of

SELLS = "AU_SELLS"  # "level 3 | weapons | armor | no scrolls"
CLICK = "AU_SHOP"   # the tag of the store that a click opens: scripts/au_react of the library "life"
STORE = "AU_STORE"  # the tag of the store that a line of their conversation opens: scripts/au_shop
LAID = "AU_LAID"    # what make_shop put into it: "nw_wswls001 nw_it_mpotion001:5". What differs from that somebody has changed by hand


class Kept(NamedTuple):
    level: int
    each: int | None  # so many of each thing, 0: none of it runs out, None: as goods.py has it
    goods: list       # [Good]
    less: list        # [Good] that somebody took out again


def store_of(entry):
    """The tag of the store that belongs to somebody, "" if none does"""
    had = variables_of(entry)
    return str(had.get(CLICK) or had.get(STORE) or "")


def written(level, each, some, less=()):
    return " | ".join([f"level {level}", *([f"{each} of each"] if each is not None else []), *dict.fromkeys(one.said for one in some), *dict.fromkeys(f"no {one.said}" for one in less)])


def known(entry, wares=(), own=()):
    """Kept, or None if this one keeps no shop of ours"""
    level, *rest = str(variables_of(entry).get(SELLS) or "").split(" | ")
    if not level:
        return None
    each = int(rest.pop(0).split()[0]) if rest and re.fullmatch(r"\d+ of each", rest[0]) else None
    read = lambda said: goods.good(said, wares, own) or goods.Good(said, "", lost=said)
    return Kept(int(level.split()[-1]), each, [read(one) for one in rest if not one.startswith("no ")], [read(one[3:]) for one in rest if one.startswith("no ")])


def of_laid(some):
    """{code: how many, 0: it never runs out} as one text"""
    return " ".join(f"{code}{f':{many}' * bool(many)}" for code, many in sorted(some.items()))


def laid_in(entry):
    """The same read again"""
    return {code: int(many or 0) for code, _, many in (one.partition(":") for one in str(variables_of(entry).get(LAID) or "").split())}


def tells(entry):
    """scenes.TELLS: what stands beside the picture of whoever keeps a shop"""
    had = known(entry)
    return [("Sells", f"{', '.join(one.said for one in had.goods) or 'what lies in it'}, for level {had.level}")] if had else []
