"""One of several rooms that stays empty: "three cells. The third is empty". The planner leaves it bare if new_area hears of it, and the check looks whether nothing stands there"""
import re

import demands
import furniture
import phrases
import plans
import roomsense
from demands import THERE, WRONG, Demand
from shelf import bench

NTH = "|".join(roomsense.WHICH[key] for key in roomsense.WHICH if key not in ("each", "side"))
IS_EMPTY = re.compile(rf"(?:^|(?<=[.,;:!?\n])|(?<=\band)|(?<=\bbut)|(?<=\bwhile))\s*(?P<what>(?:the\s+(?P<other>{NTH})(?:\s+(?:one|{roomsense.ANY}|{roomsense.NAMED}))?\s+and\s+)?(?:the\s+)?(?P<which>{NTH})(?:\s+(?P<noun>ones?|{roomsense.ANY}|{roomsense.NAMED}))?)\s+(?:is|are|stands?|lies?|stays?|remains?)\s+(?:(?:quite|completely|all|still|now)\s+)?{phrases.EMPTY.pattern}", re.I)
SEVERAL = re.compile(rf"(?:{roomsense.ANY}|{roomsense.NAMED})$", re.I)
LIGHTS = re.compile(r"torch|lamp|candle|light|brazier|sconce|lantern", re.I)


def those(wish, some):
    """[(the words, of which rooms, ["the third cell"])]: which one of several rooms shall be empty. The third of four coffins is none"""
    out = []
    for hit in IS_EMPTY.finditer(wish):
        before = [one for one in some if one.end <= hit.start("what") and one.many > 1 and one.kind in ("room", "thing", "person")]
        rooms = [one for one in before if one.kind == "room" and SEVERAL.search(one.words) and (hit["noun"] in (None, "one", "ones") or furniture.one_of(hit["noun"].lower()) == furniture.one_of(one.words.lower().split()[-1]))]
        if rooms and (hit["noun"] not in (None, "one", "ones") or rooms[-1] is max(before, key=lambda one: one.start)):
            out.append((hit, rooms[-1], which_of(hit, rooms[-1].words)))
    return out


def which_of(hit, rooms):
    return [f"the {which.lower()} {furniture.one_of(rooms.lower().split()[-1])}" for which in (hit["other"], hit["which"]) if which]


def told(wish, some, room):
    """What the call for a place says of these rooms besides: ["the third cell is empty"]"""
    return [f"{which} is empty" for _, one, every in those(wish, some) if one.start == room.start for which in every]


def hears(wish, so_far=()):
    """demands.HEARS, after all that hears a room"""
    return [Demand(wish[hit.start("what"):hit.end()], "looks", about=room.words, start=hit.start("what")) for hit, room, _ in those(wish, so_far) if all(one.kind not in ("person", "doing", "talk", "text") or hit.end() <= one.start or hit.start("what") >= one.end for one in so_far)]


def checks(demand, files, areas):
    """demands.CHECKS: whether nothing but light is in that room"""
    if demand.kind != "looks" or not (hit := IS_EMPTY.match(demand.words)) or not SEVERAL.search(demand.about or ""):
        return None
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    plan.drv.rooms = (getattr(bench.open_now(), "rooms", None) if hasattr(bench, "open_now") else None) or {}
    for area in areas:
        if f"{area}.git" in files and plan.tileset(area).interior and (every := plan.as_told(area)):
            tiles = {tile for which in which_of(hit, demand.about) if (found := plan.room_meant(area)(which)) for n in found[0] for tile in every[n]}
            things = [one for one in demands.opened(files[f"{area}.git"]).get("Placeable List") or () if (int(float(one["X"]) // 10), int(float(one["Y"]) // 10)) in tiles and not LIGHTS.search(f"{one.get('TemplateResRef', '')} {one.get('Tag', '')}")]
            return (WRONG, f"{len(things)} pieces stand in it", "") if things else (THERE, "") if tiles else None
    return None
