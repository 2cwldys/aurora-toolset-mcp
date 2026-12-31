"""Names in a wish: "an inn called The Drowned Rat". For demands.HEARS and demands.CHECKS: the name has to stand somewhere in the module, on a sign, a door, a person, a thing or an area"""
import re

import colortext
import creatures
import demands
from demands import MISSING, THERE, Demand

NAMED = re.compile(r"\b(?i:called|named|by the name of|with the name)\s+(?:[\"“](?P<quoted>[^\"”]{2,60})[\"”]|(?P<plain>(?:the\s+)?[A-Z][\w'’-]*(?:\s+(?:(?:of|the|and|in|at|on|von|de)\s+)*[A-Z][\w'’-]*)*))")
WHERE = ("Creature List", "Placeable List", "Door List", "StoreList", "TriggerList", "WaypointList", "SoundList")


def hears(wish, so_far=()):
    out = []
    for hit in NAMED.finditer(wish):
        before = [(one.start, one.words) for one in so_far if one.kind in ("person", "thing", "room", "area", "loot") and one.start < hit.start() and not re.search(r"[.;!?\n]", wish[one.end:hit.start()])]
        out.append(Demand(hit[0], "looks", about=max(before)[1] if before else "", start=hit.start()))
    return out


def names_in(files, areas):
    """All the names that people can see, in small letters: of what stands in these areas, of the areas themselves and of all blueprints"""
    for name, data in files.items():
        if name.endswith((".utc", ".uti", ".utp", ".utd", ".utm")) or name.endswith((".are", ".git")) and name[:-4] in areas:
            fields = demands.opened(data)
            for one in (fields, *(entry for part in WHERE for entry in fields.get(part, ()))) if name.endswith(".git") else (fields,):
                yield " ".join((colortext.title(one["Name"]) if hasattr(one.get("Name"), "entries") else "", creatures.called(one))).lower()


def checks(demand, files, areas):
    if demand.kind != "looks" or not (hit := NAMED.fullmatch(demand.words)):
        return None
    name = re.sub(r"^the\s+", "", (hit["quoted"] or hit["plain"]).lower())
    return (THERE, "") if any(name in one for one in names_in(files, areas)) else (MISSING, "nothing has this name")
