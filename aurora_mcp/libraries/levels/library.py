"""Areas for a level: what this library brings along. yardstick.py measures, grading.py reads what is wanted, hoard.py fills chests, snares.py sets traps, fights.py looks after encounters, newcomers.py after those who stand there, the engine's ways.py knows how people walk, spoils.py and depths.py hear these things in a wish"""
import re

import demands
import depths
import grading
import newcomers
import rising
import roomsense
import spoils
import stash
import yardstick
from module_check import load_gff
from shelf import Library, bench


def those(built, *kinds):
    """All that stands in the areas of a saved module: "Placeable List", "TriggerList" """
    return [one for name, data in built.files.items() if name.endswith(".git") for kind in kinds for one in load_gff(data)[0].get(kind, [])]


def trapped(built, *kinds):
    return [one for one in those(built, *kinds) if int(one.get("TrapFlag", 0))]


def told(built, name, kind="Placeable List"):
    """What the things in the areas have in this variable of ours"""
    return [str(var["Value"]) for one in those(built, kind) for var in one.get("VarTable", []) if str(var["Name"]) == name]


here = Library(__file__, "1.0", "areas that fit a level: how hard the fights are, what lies in the chests, which traps wait",
               words=r"\b(?:levels?|lvl|loot|treasures?|traps?|trapped|too (?:hard|easy|strong|weak)|how (?:hard|difficult|dangerous))\b",
               parts=[["loot", r"\bloot\b", "grade(area, the user's words about it)"], ["traps", r"\btraps\b", "grade(area, the user's words about them)"]],
               tries=[("an old mine with three chambers, two ogres in the last one and three chests", {
                   "three chests": lambda old, new: len(new.what(".*chest")) >= 3,
                   "two ogres": lambda old, new: len(new.who("ogre")) >= 2}),
                      ("make the loot fit for a level 5 party, and the chest at the back is the best one", {
                          "all chests are filled for level 5": lambda old, new: len(told(new, "AU_LEVEL")) >= 3 and {*told(new, "AU_LEVEL")} == {"5"},
                          "one is the best": lambda old, new: told(new, "AU_LOOT").count("best") == 1,
                          "nobody was changed": lambda old, new: len(new.who("ogre")) == len(old.who("ogre")) >= 2}),
                      ("three traps in the passages and one on a chest, for level 5, but no gas", {
                          "three on the ground": lambda old, new: len(trapped(new, "TriggerList")) == 3,
                          "one on a chest": lambda old, new: len(trapped(new, "Placeable List")) == 1,
                          "no gas": lambda old, new: bool(trapped(new, "TriggerList")) and not any(24 <= int(one["TrapType"]) <= 27 for one in trapped(new, "TriggerList", "Placeable List"))}),
                      ("two more traps on the way to the last chamber, those for level 8", {
                          "two for level 8": lambda old, new: told(new, "AU_TRAP", "TriggerList").count("8") == 2,
                          "the others stay": lambda old, new: told(new, "AU_TRAP", "TriggerList").count("5") == 3 and len(trapped(new, "Placeable List")) == 1})])


def for_the_level(pieces, where):
    """Loot, traps and levels that somebody spoke of while the area was made: "a trap in each chamber", "harder from chamber to chamber", "for level 5" """
    lies = lambda piece: re.search(r"\b(?:loot|treasures?(?![ -](?:rooms?|chambers?|vaults?|halls?|houses?|caves?|maps?|hunters?|seekers?)\b)|trap(?:s|ped)?(?![ -]doors?\b))\b", piece, re.I)  # "at the door of the treasure room" is a place
    rises = lambda piece: where.tool in ("new_area", "shape_terrain") and (yardstick.levels_in(piece) or rising.BIT in rising.stepwise(piece))  # in the words for a person it is their level
    if where.tool == "make_person" and any(re.fullmatch(r"\W*(?:loot|treasures?)\W*", piece, re.I) for piece in pieces):  # what is left of "a treasure hunter" is about the person: no chest of the area is filled for it
        return None
    if all((lies(piece) or rises(piece)) and not grading.ASKS.search(piece) for piece in pieces):
        what = ", ".join(pieces)
        room = f" in {where.room}" if where.room and not roomsense.place_in(what) else ""
        whole = where.tool in ("new_area", "shape_terrain") and any(yardstick.levels_in(piece) and not roomsense.place_in(piece) for piece in pieces) and any(map(lies, pieces)) and not (
            grading.WHOLE.search(what) or rising.BIT in rising.stepwise(what))  # "loot for a level 5 party" also says who plays there, and so for whom its monsters are
        return {"area": where["area"], "what": f"{'make this fit, ' if whole or grading.only_looks(what) else ''}{what}{room}"}


@here.tool(whole=True, takes=for_the_level, adds=True, doing="Measures {area} and what lies in it", looks=lambda given: bool(grading.asked(given.get("area") or "", given.get("what") or "")) or grading.only_looks(given.get("what") or ""))
def grade(area: str, what: str = "how hard is it?") -> str:
    """Make an area or some of its rooms fit a level, or tell how hard it is: "make this fit for a level 5 party of four, but the last chamber for level 8", "harder from chamber to chamber, level
    3 to 8", "better loot, the chest at the back is the best one", "fill the chests again after 20 minutes", "three traps in the first chamber and one on the chest, no gas", "how hard is it?".
    "leave the altar as it is", "also the goblins" who stood there before."""
    now, lost, those = bench.now(), [], []
    if answer := grading.asked(area, what):
        return "\n".join(answer(area, what, now.check.files(), bench.module_haks()))
    what, there = bench.rooms_named(rising.stepwise(what), area, lost=lost, told=those, anywhere=True)
    if not there:
        return f"NOT DONE, nothing was changed. {' '.join(lost)}"
    every, order, files = {}, (), now.check.files()
    if roomsense.NUMBERS.search(what) or rising.BIT in what or rising.KEPT.encode() in files.get(f"{grading.area_called(area, files)[0]}.git", b""):
        work = bench.jobs()
        rooms = work.indoors(work.area(area))
        every, order = {n: tiles for n, (tiles, _) in rooms.items()}, work.in_order(work.area(area), rooms) if rooms else ()
    if grading.only_looks(what):
        return "\n".join(grading.measured(area, what, files, bench.module_haks(), every=every, order=order) + those)
    work = bench.jobs()
    plan, haks = work.plan(), bench.module_haks()  # which saves what the user has open
    guests = newcomers.Guests(*bench.this_wish(), newcomers.grown(work, yardstick.Yard(haks)))
    fit = lambda plan: grading.graded(area, what, plan.drv.check.files(), haks, bench.seen_first(), ground=work.ground, entry=plan.entry, every=every, order=order, guests=guests)
    changed, scripts, said = fit(plan)
    if scripts and (failed := bench.scripts_made(scripts)):
        return f"NOT DONE, nothing in the area was changed: {'; '.join(failed)}"
    if guests.changes:  # first they get their levels, and then all goes by them as they are now
        plan, stays = newcomers.carried_out(guests, grading.area_called(area, files)[0], work, yardstick.Yard(haks))
        changed, _, said = fit(plan)
        said += stays
    said += those
    if changed:
        plan.drv.check.kept |= changed
        said += work.brought(plan, next(iter(changed))[:-4])
    return "\n".join(said)


demands.HEARS.append(spoils.hears)
demands.HEARS.append(depths.hears)
demands.PLACED.append(stash.settles)
demands.CHECKS.insert(0, stash.checks)  # before those who only look whether a chest is empty
demands.CHECKS.append(spoils.checks)
demands.CHECKS.append(depths.checks)
