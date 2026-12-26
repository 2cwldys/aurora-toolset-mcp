"""How large a place should be and what belongs in it, for which level, and how one that is there compares. Library "scaling". measures.json has what 532 areas of the game's own campaigns
have, only as numbers: the quarters of each, so half of them lie between the first number and the last one. They say what is usual, and nobody has to do it like that"""
import functools
import json
import math
import re
from pathlib import Path

import grading
import yardstick
from module_check import load_gff, variables_of

HERE = Path(__file__).resolve().parent
KINDS = {  # {its name in measures.json: (what several are called, the words for one, the game's own tilesets of that kind)}
    "crypt": ("crypts", r"crypts?|tombs?|catacombs?|barrows?|mausoleums?|graves?|burial (?:mounds?|chambers?|places?)", "tdc01 tbw01"),
    "cave": ("caves and mines", r"caves?|caverns?|mines?|lairs?|dens?|burrows?|tunnels?|grotto(?:e?s)?|nests?", "tdm01 tib01"),
    "castle": ("castles from inside", r"castles?|keeps?|forts?|fortress(?:es)?|palaces?|manors?|mansions?|strongholds?|citadels?|towers?", "tic01 tni02"),
    "ruins": ("ruins", r"ruins?|ruined \w+", "tdr01"),
    "dungeon": ("dungeons", r"dungeons?|prisons?|vaults?|labyrinths?|mazes?|temples?", "tde01"),
    "town": ("towns and villages", r"towns?|villages?|city|cities|streets?|harbou?rs?|hamlets?|settlements?|market(?:place|s)?|districts?|ports?", "tcn01"),
    "streets": ("towns with fights in their streets", r"streets? (?:fights?|battles?)|besieged \w+", ""),
    "house": ("houses from inside", r"houses?|inns?|taverns?|shops?|homes?|cottages?|huts?|smith(?:y|ies)|farmhouses?|chapels?|libraries|library", "tin01 tni01"),
    "wild": ("forests, roads and fields", r"forests?|woods?|roads?|fields?|farms?|countryside|valleys?|hills?|swamps?|deserts?|glaciers?|mountains?|wilderness|islands?|beach(?:es)?|outdoors|outside", "ttf01 ttr01 tts01 ttd01 tti01"),
    "below": ("places below ground and inside walls that one fights through", r"sewers?|underdark|below ground|underground|levels? of a dungeon|areas?|places?", "tds01 ttu01 tid01 tii01")}
SIZE = re.compile(r"\bhow (?:large|big|wide|small|full)\b|\bhow many (?:more )?(?:rooms?|chambers?|tiles?|fights?|encounters?|enemies|monsters?|chests?|containers?|traps?|people|npcs?|villagers?|houses?|things?|placeables?)\b|\bwhat (?:belongs|goes|should (?:be|stand|go))\b|\bwhat(?:'s| is) (?:missing|lacking)\b|"
                  r"\b(?:large|big|small|full|empty|crowded|long)\s+enough\b|\benough (?:rooms?|fights?|encounters?|enemies|monsters?|chests?|containers?|traps?|people|npcs?|villagers?)\b|\btoo\s+(?:large|big|small|empty|full|crowded|long|short)\b|\b(?:usual|normal|typical|right|good) (?:size|number)\b|\bcompared? (?:to|with)\b", re.I)
ROOM = re.compile(r"\bhow (?:large|big|wide|small|full)\b|\b(?:large|big|small|full|empty|crowded|long)\s+enough\b|\btoo\s+(?:large|big|small|empty|full|crowded|long|short)\b", re.I)
ONE_OF = {"side": ("tiles a side", ""), "rooms": ("rooms", "room"), "fights": ("fights", "fight"), "foes": ("enemies", "enemy"), "chests": ("chests and other containers", "container"), "traps": ("traps", "trap"),
          "people": ("people with something to say", "person with something to say"), "ways": ("doors and ways that lead elsewhere", "way that leads elsewhere")}
FIGHTS, LIVES = ("rooms", "fights", "foes", "chests", "traps"), ("people", "ways", "fights", "chests")
OUTSIDE = "town", "streets", "wild"
WHERE = re.compile(r"\b(?:in|below|under|beneath|near|at|by|on|of|for|with|behind|beside|inside|within|compared|to)\b", re.I)
EARLY = 4  # up to that level the campaigns keep places smaller, and there are fewer in them


@functools.cache
def measured():
    return json.loads((HERE / "measures.json").read_text("utf-8"))


def spoken_of(words):
    """Which kind of place somebody speaks of -> (its name in KINDS, what stands before it), or ("", ""). In "a cave below a castle" the first one counts, and in "castle ruins" or "a forest crypt" the last word"""
    for part in WHERE.split(words):
        if hits := [(hit.end(), -hit.start(), name) for name, (_, pattern, _) in KINDS.items() if name != "below" for hit in re.finditer(rf"\b(?:{pattern})\b", part, re.I)]:
            end, start, name = max(hits)
            return name, part[:-start]
    return ("below", "") if re.search(rf"\b(?:{KINDS['below'][1]})\b", words, re.I) else ("", "")


def kind_of(are, title):
    """The kind of an area that is there: by its tileset, else by its name, else only whether it is inside"""
    tiles = str(are.get("Tileset", "")).lower()
    return next((name for name, (*_, own) in KINDS.items() if tiles in own.split()), "") or spoken_of(title)[0] or ("below" if int(are.get("Flags", 0)) & 1 else "wild")


def means(area, what):
    """Whether somebody asks how large a place is or should be, or what belongs in it"""
    return bool(SIZE.search(what))


def is_size(what):
    """Whether it is about the size and nothing else, whatever level is named with it"""
    return bool(ROOM.search(what) or planned(what) and SIZE.search(what))


def early(kind, level):
    """Whether such a place is smaller for that level"""
    return 0 < level <= EARLY and kind not in ("house", *OUTSIDE)


def usual(kind, level):
    """{what: (the first quarter, the middle, the last quarter)} for a kind of place and a level (0: any), and "n": how many were counted"""
    return {**measured()["kinds"][kind], **(measured()["levels"][f"1-{EARLY}"] if early(kind, level) else {})}


def counted(kind, level):
    return f"{usual(kind, level)['n']} {f'places for level 1 to {EARLY}' if early(kind, level) else KINDS[kind][0]} of the game's own campaigns"


def told_of(kind):
    """What matters in such a place, besides its size"""
    return {"town": LIVES, "house": ("rooms", "people", "chests")}.get(kind) or FIGHTS[kind in OUTSIDE:]


def between(three):
    low, middle, high = three
    return f"{low} to {high}, {middle} in the middle" if low != high else str(low)


def fair(level, party=yardstick.PARTY):
    """What a fair fight for that level is made of, in words"""
    steps = yardstick.Yard.fair(level, party)
    number = lambda hard: f"{round(yardstick.rating(hard), 2):g}"
    return f"one enemy of challenge {number(steps)}, two of {number(steps - 2)} or four of {number(steps - 4)}; a boss up to {number(steps + yardstick.STRONG)}"


def should_be(kind, level, party, haks):
    """How large such a place is in the game's campaigns, and what is in it -> lines"""
    its = usual(kind, level)
    low, middle, high = its["side"]
    lines = [f"Counted in {counted(kind, level)}. Half of them lie between the two numbers, so it is what is usual, and no rule:",
             f"- Size: {low} x {low} to {high} x {high} tiles of 10 m, {middle} x {middle} in the middle", *(f"- {ONE_OF[key][0].capitalize()}: {between(its[key])}" for key in told_of(kind) if its[key][2])]
    if kind not in ("town", "house"):
        lines += ["- About one fight for each room, 2 or 3 enemies in it"] if its["rooms"][2] else []
        if level:
            lines.append(f"For {party if party > 1 else 'one'} player{'s' * (party > 1)} of level {level} a fair fight is {fair(level, party)}. Nothing that they find is dearer than {yardstick.Yard(haks).dearest(level):,} gold.")
            lines.append(f"Then: grade(area, \"make this fit for {'a party of ' + str(party) if party > 1 else 'one player'} of level {level}\") sees to fights, chests and traps.")
    elif kind == "house":
        lines.append("Only one house in three has a fight in it.")
    if early(kind, level) and kind != "below":
        lines.append(f"For higher levels the {KINDS[kind][0]} there are larger: {between(usual(kind, 0)['side'])} tiles a side.")
    return lines


def brought(caller, files, yard):
    """[(their challenge, how many)] of those whom a trigger calls with a script, as an ambush of the library encounters writes them down: "nw_goblin*3 nw_wolf*1". [] if somebody of them is unknown"""
    out = []
    for name, text in variables_of(caller).items():
        for code, many in re.findall(r"(\w+)\*(\d+)", str(text)) if name.startswith("AU_WHO_") else ():
            if not (data := files.get(f"{code.lower()}.utc") or yard.get(f"{code.lower()}.utc")):
                return []
            out.append((float(load_gff(data)[0].get("ChallengeRating", 0)), int(many)))
    return out


def of_area(are, git, files, haks, rooms):
    """{what: how many} of an area, counted as those in measures.json were"""
    list_of = lambda key: git.get(key) or ()
    foe, number = yardstick.hostile(files), lambda one, key: int(one.get(key, 0) or 0)
    calls = [one for one in list_of("Encounter List") if int(one.get("Active", 1)) and one.get("CreatureList")]
    here, yard = [foe(int(one.get("FactionID", 1))) for one in list_of("Creature List")], yardstick.Yard(haks)
    ambushes = [some for one in list_of("TriggerList") if (some := brought(one, files, yard))]
    return {"side": math.sqrt(number(are, "Width") * number(are, "Height")), "rooms": rooms, "fights": sum(one.hard > -math.inf for one in yardstick.fights(git, files, yard)),
            "foes": round(sum(here) + sum(map(yardstick.at_a_time, calls)) + sum(many for some in ambushes for _, many in some)), "chests": sum(map(yardstick.opened, list_of("Placeable List"))),
            "traps": sum(number(one, "TrapFlag") for kind in ("Placeable List", "Door List") for one in list_of(kind)) + sum(number(one, "Type") == 2 for one in list_of("TriggerList")),
            "people": sum(not enemy and bool(str(one.get("Conversation") or "")) for enemy, one in zip(here, list_of("Creature List"))),
            "ways": sum(number(one, "LinkedToFlags") > 0 for one in list_of("Door List")) + sum(number(one, "Type") == 1 for one in list_of("TriggerList"))}


def compares(title, kind, has, size, level):
    """An area beside its like -> lines"""
    its, lines, few, much = usual(kind, level), [], [], []
    for key in ("side", *told_of(kind)):
        low, _, high = its[key]
        if key == "rooms" and has[key] is None or not high and not has[key]:
            continue
        away = -1 if has[key] < low - (key == "side") * 0.5 else 1 if has[key] > high + (key == "side") * 0.5 else 0
        said = {-1: "small" if key == "side" else "few", 0: "usual", 1: "large" if key == "side" else "many"}[away]
        lines.append(f"- {f'{size[0]} x {size[1]} tiles' if key == 'side' else f'{has[key]} {ONE_OF[key][has[key] == 1]}'}: {said}, mostly {low} to {high}{' a side' if key == 'side' else ''}")
        (few if away < 0 else much if away > 0 else []).append(key)
    head = f"{title} beside {counted(kind, level)}. Half of them lie between the two numbers: it is what is usual, and no rule."
    return [head, *lines, *verdict(kind, level, has, few, much), *([OPENED.format(has["chests"])] if "chests" in much else [])]


USUAL = "It has what such a place usually has."
OPENED = ("Players open all {} of them and hope for something. In the game's own places what can be opened has something in it, and that is one thing in five: whatever only decorates is Static there, or not Useable.")


def verdict(kind, level, has, few, much):
    """What that means, and what one could do"""
    if kind == "town":
        return ["It is rather quiet: give it people with something to say, and houses that one can enter." if {"people", "ways"} & {*few} else USUAL]
    lacks = [ONE_OF[key][0] for key in ("people", "chests", "traps") if key in few]
    if kind == "house":
        return [f"The others have more {' and '.join(lacks)}." if lacks else USUAL]
    if "side" in few and {"fights", "foes"} & {*much}:
        return ["It is crowded: players find no quiet corner to rest between two fights. A larger area or fewer enemies would help."]
    if "fights" in few:
        lack = max(1, min(has["rooms"] or 99, usual(kind, level)["fights"][1]) - has["fights"])
        return [f"It is rather empty{' for its size' if 'side' in much else ''}: {lack} more {'fight' if lack == 1 else 'fights'} (make_encounter, or place with monsters), about one for each room, with something to find behind them, would make it like the others."]
    if lacks:
        return [f"There is enough to fight, and little beside it. The others have more {' and '.join(lacks)}."]
    return ["It is larger than most: players walk far between two things." if "side" in much and not {"fights", "chests"} & {*much} else USUAL]


def planned(what):
    """The kind of place that is only thought of, "how large should a crypt for level 5 be", and not one that is there, "is the crypt large enough" -> its name or "" """
    name, before = spoken_of(what)
    there = [*re.finditer(r"\b(?:the|my|our|your|this|that|these|those|an?|any|new|another|next|most|usual|typical|other|is|are|does|has)\b", before, re.I)]
    return name if name != "below" and not (there and there[-1][0].lower() in ("the", "my", "our", "your", "this", "that", "these", "those", "is", "are", "does", "has")) else ""


def answer(area, what, files, haks, rooms=lambda code: None):
    """rooms(the file of an area) -> how many it has inside, or None"""
    level, party, kind = max(yardstick.levels_in(what), default=0), grading.party_in(what), planned(what)
    if level > yardstick.HIGHEST:
        raise ValueError(f"Levels go from 1 to {yardstick.HIGHEST}, not {level}.")
    code = ""
    if area.strip() and not kind:
        try:
            code, title = grading.area_called(area, files)
        except ValueError:
            if not (kind := spoken_of(area)[0] or spoken_of(what)[0]):  # grade("crypt", "how large should it be?")
                raise
    if not code:
        if not (kind := kind or spoken_of(what)[0]):
            raise ValueError('Which place? Name an area of the module, or say what it shall be: "how large should a crypt for level 5 be?". Nothing was changed.')
        return should_be(kind, level, party, haks)
    are, git = (load_gff(files[f"{code}.{end}"])[0] for end in ("are", "git"))
    kind = kind_of(are, title)
    has = of_area(are, git, files, haks, rooms(code) if int(are.get("Flags", 0)) & 1 else None)
    if kind in ("wild", "town"):  # a village stands on the tiles of a field, and a town may be full of enemies
        kind = "town" if has["people"] >= max(3, has["fights"]) else "streets" if kind == "town" and has["fights"] else kind
    level = level or grading.made_for(git) or yardstick.level_there(git, files, party, yardstick.Yard(haks)) or 0
    size = [int(are.get(side, 0)) for side in ("Width", "Height")]
    return compares(title, kind, has, size, level)
