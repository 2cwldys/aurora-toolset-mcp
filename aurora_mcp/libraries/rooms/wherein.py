"""Things that a wish puts into one of several rooms: "An altar stands in the second room, and two barrels in the third". They were made, each where there was most room, and nobody asked where they stood"""
import re

import demands
import onground
import plans
import roomsense
from demands import MISSING, THERE, WRONG, Demand
from shelf import bench

INSIDE = re.compile(r"\b(?:in|inside|into)\s+(?=the\s)", re.I)
COUNTED = re.compile(rf"the\s+(?P<which>{'|'.join((*roomsense.COUNTED, roomsense.WHICH['-1']))})(?=\s*(?:$|[,.;:!?\n])|\s+(?:and|but|there|is|are|burns?|{demands.STANDS})\b)", re.I)  # "two barrels in the third"
BY = r"(?:guarded|watched|protected|surrounded|covered|filled|lit)\s+(?:by|with|in)|with|full of|of|made of|from"
STANDS = rf"(?:\s+(?:{BY})\s+[^,.;:!?\n]{{1,40}}?)?(?:,?\s+(?:which\s+|that\s+|there\s+)?(?:is|are|burns?|{demands.STANDS}))?\s+"  # what may stand between a thing and its room
AND = re.compile(r"\s*(?:,\s*(?:and\s+)?|\band\s+|&\s*)", re.I)
BEGINS = re.compile(r"(?:^|[.;!?\n:]|,\s*(?:and|but)?|\b(?:and|but))\s*$", re.I)


def spots(wish, some):
    """[(start, end, "the second room")] of all places that are one of several rooms, and nobody's who was heard: where a troll waits is said in the troll's own call"""
    known = {roomsense.single(one.words.lower().split()[-1]) for one in some if one.kind == "room" and one.words.split()} - {roomsense.single(one.words.lower().split()[-1]) for one in some if one.kind == "area" and one.words.split()}
    out, noun = [], ""
    for lead in INSIDE.finditer(wish):
        hit = roomsense.SAID.match(wish, lead.end())
        if hit and (hit["which"] or roomsense.single(hit["noun"].lower()) in known):
            noun, room = roomsense.single(hit["noun"].lower()), hit[0].lower()
        elif (hit := COUNTED.match(wish, lead.end())) and (noun or roomsense.MORE_THAN_ONE.search(wish[:lead.start()])):
            room = f"{hit[0].lower()} {noun}" if noun else roomsense.in_which(f"in {hit[0].lower()}", wish[:lead.start()])[len("in "):]
        else:
            continue
        if not any(one.start < hit.end() and lead.start() < one.end and (one.kind not in ("room", "area", "thing") or one.about) for one in some):
            out.append((lead.start(), hit.end(), " ".join(room.split())))
    return out


def settles(wish, some):
    """demands.PLACED: each thing gets the room that its sentence names, behind it or before it. And "in the second" of three cells becomes "in the second cell" in every call"""
    some = [one._replace(how=roomsense.in_which(one.how, wish[:one.start])) if one.start > 0 and one.how and roomsense.OF_SEVERAL.search(one.how) else one for one in some]
    if not (those := spots(wish, some)):
        return some
    ends = [0, *(hit.end() for hit in re.finditer(r"[.;!?\n]", wish)), len(wish)]
    things = sorted((one for one in some if one.kind == "thing" and one.many and not one.about and one.start >= 0 and "where=" not in one.how and re.match(r"(?:furnish|make_thing)\(", one.how)), key=lambda one: one.start)
    where = {}
    for n in reversed(range(len(things))):
        one = things[n]
        begin, end = max(at for at in ends if at <= one.start), min(at for at in ends if at > one.start)
        behind = next((spot for spot in those if one.end <= spot[0] < end), None)
        if behind and re.fullmatch(STANDS, wish[one.end:behind[0]], re.I):
            where[one] = behind
        elif n + 1 < len(things) and things[n + 1].start < end and things[n + 1] in where and where[things[n + 1]][0] > one.start and AND.fullmatch(wish[one.end:things[n + 1].start]):
            where[one] = where[things[n + 1]]  # "a table and two chairs stand in the kitchen"
        elif before := [spot for spot in those if begin <= spot[0] and spot[1] <= one.start and BEGINS.search(wish[begin:spot[0]] or "\n")]:
            where[one] = before[-1]
    out = []
    for one in some:
        if one in where:
            start, end, room = where[one]
            into = [re.sub(r'(what="[^"]+")', rf'\1, where="{room}"' if way.startswith("furnish(") else lambda hit: f'{hit[1][:-1]} in {room}"', way, count=1) for way in one.how.split("\n") if re.match(r'(?:furnish\(area="AREA", |make_thing\()what="', way)]
            one = one._replace(how="\n".join(into) or one.how)
            if into:
                out.append(Demand(wish[start:end], "thing", one.many, about=one.words, start=start, place=one.place, how=one.how))
        out.append(one)
    return sorted(out, key=lambda one: one.start)


def checks(demand, files, areas):
    """demands.CHECKS: whether they stand in that room"""
    room = re.search(r'where="(the [^"]+)"|make_thing\(what="[^"]* in (the [^"]+)"', demand.how) if demand.kind == "thing" and demand.about and INSIDE.match(demand.words) and not onground.AT_HOUSE.fullmatch(demand.words) else None  # "in the garden of the inn" is a side of a house
    if not room:
        return None
    room, there, seen = room[1] or room[2], demands.meant(demand.about, files, areas), 0
    plan = plans.Plan(files, tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ())
    plan.drv.rooms = (getattr(bench.open_now(), "rooms", None) if hasattr(bench, "open_now") else None) or {}  # what they are called stands in no file
    for area in dict.fromkeys(area for area, _ in there):
        try:
            tiles = {*plan.room_called(area, room)[1]}
        except ValueError:  # it has no such room
            continue
        seen += sum(where == area and tuple(int(at // 10) for at in demands.spot(entry)[:2]) in tiles for where, entry in there)
    return (THERE, "", demand.how) if seen >= demand.many else (WRONG, f"{seen} of {demand.many} are in {room}", demand.how) if there else (MISSING, f"no {demand.about} there", demand.how)
