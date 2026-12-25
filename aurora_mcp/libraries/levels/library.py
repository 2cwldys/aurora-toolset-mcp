"""Areas for a level: what this library brings along. yardstick.py measures, grading.py reads what is wanted, hoard.py fills chests, snares.py sets traps, fights.py looks after encounters, ways.py knows how people walk"""
import grading
from shelf import Library, bench

here = Library(__file__, "1.0", "areas that fit a level: how hard the fights are, what lies in the chests, which traps wait",
               words=r"\b(?:levels?|lvl|loot|treasures?|traps?|trapped|too (?:hard|easy|strong|weak)|how (?:hard|difficult|dangerous))\b",
               parts=[["loot", r"\bloot\b", "grade(area, the user's words about it)"], ["traps", r"\btraps\b", "grade(area, the user's words about them)"]])


@here.tool(whole=True, doing="Measures {area} and what lies in it")
def grade(area: str, what: str = "how hard is it?", sure: bool = False) -> str:
    """Make an area fit a level, or tell how hard it is: "make this fit for a level 10 party of four", "better loot, for level 5, the chest at the back is the best one",
    "fill the chests again after 20 minutes", "three traps in the corridor and one on the chest, no gas", "how hard is it?". Reads fights, chests, traps and locks as saved. What was made by hand stays, until the user has seen the
    table and wants it changed, too: sure=true."""
    now = bench.now()
    if grading.understood(what).asks:
        return "\n".join(grading.measured(area, what, now.check.files(), bench.module_haks()))
    work = bench.jobs()
    plan = work.plan()  # which saves what the user has open
    changed, scripts, said = grading.graded(area, what, plan.drv.check.files(), bench.module_haks(), str(now.module), sure, ground=work.ground)
    if scripts and (failed := bench.scripts_made(scripts)):
        return f"NOT DONE, nothing in the area was changed: {'; '.join(failed)}"
    if changed:
        plan.drv.check.kept |= changed
        said += work.brought(plan, next(iter(changed))[:-4])
    return "\n".join(said)
