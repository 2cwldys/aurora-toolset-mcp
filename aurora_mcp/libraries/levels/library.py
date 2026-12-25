"""Areas for a level: what this library brings along. yardstick.py measures, grading.py reads what is wanted"""
import grading
from shelf import Library, bench

here = Library(__file__, "1.0", "areas that fit a level: how hard the fights are, what lies in the chests, which traps wait",
               words=r"\b(?:levels?|lvl|loot|treasures?|traps?|trapped|too (?:hard|easy|strong|weak)|how (?:hard|difficult|dangerous))\b")


@here.tool(whole=True, doing="Measures {area}")
def grade(area: str, what: str = "how hard is it?") -> str:
    """How hard an area is for a level, as saved: "how hard is it?", "does it fit level 5?", "for one player of level 3". Fights, chests, traps and locks, and what doesn't fit."""
    now = bench.now()
    return "\n".join(grading.measured(area, what, now.check.files(), bench.module_haks()))
