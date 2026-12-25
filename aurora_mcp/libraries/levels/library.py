"""Areas for a level: what this library brings along. yardstick.py measures, grading.py reads what is wanted, hoard.py fills chests, snares.py sets traps, fights.py looks after encounters, the engine's ways.py knows how people walk"""
import re

import grading
import roomsense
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
    """Loot and traps that somebody spoke of while the area was made"""
    if all(re.search(r"\b(?:loot|treasures?|trap(?:s|ped)?)\b", piece, re.I) and not grading.understood(piece).asks for piece in pieces):
        return {"area": where["area"], "what": ", ".join(pieces)}


@here.tool(whole=True, takes=for_the_level, adds=True, doing="Measures {area} and what lies in it", looks=lambda given: grading.understood(given.get("what") or "").asks)
def grade(area: str, what: str = "how hard is it?") -> str:
    """Make an area or some of its rooms fit a level, or tell how hard it is: "make this fit for a level 5 party of four, but the last chamber for level 8", "better loot, the chest at the back is
    the best one", "fill the chests again after 20 minutes", "three traps in the first chamber and one on the chest, no gas", "how hard is it?". "leave the altar as it is"."""
    now, lost, those = bench.now(), [], []
    what, there = bench.rooms_named(what, area, lost=lost, told=those, anywhere=True)
    if not there:
        return f"NOT DONE, nothing was changed. {' '.join(lost)}"
    every = {}
    if roomsense.NUMBERS.search(what):
        every = {n: tiles for n, (tiles, _) in bench.jobs().indoors(bench.jobs().area(area)).items()}
    if grading.understood(what).asks:
        return "\n".join(grading.measured(area, what, now.check.files(), bench.module_haks(), every=every) + those)
    work = bench.jobs()
    plan = work.plan()  # which saves what the user has open
    changed, scripts, said = grading.graded(area, what, plan.drv.check.files(), bench.module_haks(), bench.seen_first(), ground=work.ground, entry=plan.entry, every=every)
    said += those
    if scripts and (failed := bench.scripts_made(scripts)):
        return f"NOT DONE, nothing in the area was changed: {'; '.join(failed)}"
    if changed:
        plan.drv.check.kept |= changed
        said += work.brought(plan, next(iter(changed))[:-4])
    return "\n".join(said)
