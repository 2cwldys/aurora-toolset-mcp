"""Ambushes, nests and waves of enemies: what this library brings along. ambushes.py reads the sentence, foes.py finds who comes, lairs.py where they hide, waves.py makes it: encounters of the game, or a trigger with the
script in scripts/, arrivals.py tells the preview who would come. How hard a fight is, it learns from the library "levels" """
import re

import ambushes
import arrivals
import demands
import expected
import foes
import lairs
import roomsense
import scenes
import waves
import ways
import yardstick
from module_check import CHAINS, load_gff, packed
from shelf import Library, bench


def lying(built):
    """Our ambushes in the areas of a saved module"""
    return [old for name, data in built.files.items() if name.endswith(".git") for old in waves.ours(load_gff(data)[0]).values()]


def says(old, words):
    return re.search(words, old.said, re.I)


here = Library(__file__, "1.0", "ambushes, nests and waves of enemies from a sentence",
               words=r"\b(?:ambush(?:es|ed|ing)?|waylay\w*|encounters?|reinforcements?|spawn(?:s|ers?|ing)?|waves? of|nests? of|(?:spider|goblin|kobold|rat|snake)s?'? nests?|lie in wait|lies in wait)\b",
               parts=[["an ambush", r"\b(?:ambush\w*|waylay\w*|lies? in wait|spawn\w*)\b", "make_encounter(area, the user's words about it)"],
                      ["waves of enemies", r"\bwaves? of\b|\breinforcements?\b", "make_encounter(area, the user's words about them)"]],
               needs=("levels",),
               tries=[("an old mine with three chambers, where four goblins ambush the party in the second one", {
                   "an ambush": lambda old, new: len(lying(new)) == 1,
                   "goblins": lambda old, new: bool(lying(new)) and all(says(one, r"\bgoblin") for one in lying(new)),
                   "nobody stands there in the open": lambda old, new: bool(lying(new)) and not new.who("goblin")}),
                      ("make the ambush harder, and when all are dead a goblin chief comes", {
                          "still one": lambda old, new: len(lying(new)) == 1,
                          "a chief comes behind them": lambda old, new: any(says(one, r"\bchief") for one in lying(new)),
                          "it is harder": lambda old, new: any(says(one, r"\bharder|\bstronger") for one in lying(new))}),
                      ("three waves of undead in the last chamber when somebody opens the chest there, 20 seconds between them, only at night", {
                          "two ambushes now": lambda old, new: len(lying(new)) == 2,
                          "the undead": lambda old, new: any(says(one, r"\bundead|\bzombie|\bskeleton") and says(one, r"\bnight") for one in lying(new)),
                          "the goblins stay": lambda old, new: any(says(one, r"\bgoblin") for one in lying(new))})])


SEVERAL_ROOMS = re.compile(r"\brooms? (\d+(?:[+&]\d+)+)\b")  # as roomsense.numbered writes them
A_TITLE = re.compile(r"^([^:\"“”;.]*):(?=\s)")  # "an ambush in the last chamber: four bandits": what stands before a colon is a name for whoever looks for rooms


def lies_in_wait(pieces, where):
    """Words about an ambush among those for a new place or for what stands there: "four goblins ambush the party in the last chamber" """
    if where.tool == "make_person" and where.alone and ambushes.read(pieces[0]).lost:  # "three bandits in black leather who ambush travellers": how they look is for that tool
        return None
    if where["area"] and any(expected.hears(piece) for piece in pieces) and not any(waves.ASKS.search(piece) for piece in pieces):
        what = expected.in_full(", ".join(pieces), where.before)
        if not any(group.who for group in ambushes.read(what).groups):  # "ambushes travellers", all that make_person could not use of a bandit: about another ambush it says nothing
            return None
        spot = f"at {where['x']:g}, {where['y']:g}, " if where.get("x") is not None else f"at {where['next_to']}, " if where.get("next_to") else ""
        return {"area": where["area"], "what": spot + (what if spot else expected.within(what, f"in {where.room}" if where.room else ""))}


@here.tool(whole=True, takes=lies_in_wait, adds=True, doing="Makes an ambush in {area}", looks=lambda given: bool(waves.ASKS.search(given.get("what") or "")))
def make_encounter(area: str, what: str) -> str:
    """Ambushes, nests and waves in the user's words: who, where, when. "four bandits at the bridge, two archers behind the rocks, only at night, comes back after 10 minutes". Then "make it harder", "add two wolves to the
    ambush", "which are there?", "remove it"."""
    lost, rooms, work = [], [], bench.jobs()
    code = work.area(area)
    halls = work.indoors(code)
    what, there = bench.rooms_named(A_TITLE.sub(r"\1,", expected.in_full(what, "rooms, " if halls else "")), area, lost=lost, told=rooms, anywhere=True)
    if not there:
        return f"NOT DONE, nothing was changed. {' '.join(lost)}"
    title = work.shown_name(code) or code
    if waves.ASKS.search(what):
        return "\n".join(waves.listed(load_gff(work.drv.check.files()[f"{code}.git"])[0], title))
    plan = work.plan()  # which saves what the user has open
    files, haks, git = plan.drv.check.files(), bench.module_haks(), f"{code}.git"
    root, kind = load_gff(files[git])
    boxes = work.all_in(code)
    if (ground := work.ground(code)).bare():
        raise ValueError(f"{work.no_room(code, ground)} Then the same call once more. Nothing was changed.")

    def things(name):
        said = ambushes.IN_ROOM.search(name)
        name = name[:said.start()] if said else name
        hits = [box for _, box in work.called_so(code, name, boxes)]
        if said and hits:
            number = int(said[1].split()[1])
            rooms = {box: next((n for n, (tiles, _) in halls.items() if lairs.tile_of(lairs.middle_of(box)) in tiles), 0) for box in hits}
            if number not in rooms.values():
                raise ValueError(f"No {lairs.ARTICLE.sub('', name)} stands in room {number}, only in room {' and '.join(map(str, sorted({*rooms.values()} - {0}))) or '...'}. Nothing was changed.")
            return [box for box in hits if rooms[box] == number]
        if hits:
            return hits
        there = sorted({one for one, _ in boxes if one and not re.match(rf"{waves.TAG}|ambush \d", one, re.I)})
        raise ValueError(f"Nothing in {title} is called {name}. Place it first and say this again, or name something that is there: {', '.join(there[:16])}. Nothing was changed.")
    site = waves.Site(root, title, files, ways.Ways(work.ground(code), ways.entrances(root, code, files, plan.entry)), things, {n: tiles for n, (tiles, _) in halls.items()},
                      lambda who: work.room_of("creature", who), foes.Folk(files, haks, yardstick.Yard(haks)), {})
    said, refused = [], []
    for number in dict.fromkeys(re.findall(r"\d+", hit[1])) if (hit := SEVERAL_ROOMS.search(what)) else (0,):  # "in each chamber": an ambush in each
        try:
            said += waves.made(site, SEVERAL_ROOMS.sub(f"room {number}", what) if number else what)
        except ValueError as err:
            refused.append(err)
    if not said:
        raise refused[0]
    said += [f"NOT DONE for one of these rooms: {err}" for err in refused]
    plan.drv.check.kept |= site.own | {git: packed(root, kind)} | (waves.script_files() if waves.ours(root) else {})
    return "\n".join(said + work.brought(plan, code) + rooms)


demands.WHOLE.append(expected.hears)
demands.CHECKS.append(expected.checks)
scenes.COMES.append(arrivals.would_come)
CHAINS.append({waves.SCRIPT: "AU_RINGS_NEXT"})
