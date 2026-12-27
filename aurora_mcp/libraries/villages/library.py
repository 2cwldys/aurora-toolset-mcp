"""Buildings from everyday words: "three cottages around a well" in the words for a new area, and a house for a house that the tileset has no such name for"""
import demands
import hamlet
import homes
import jobs
from shelf import Library

here = Library(__file__, "1.0", "buildings from everyday words, in new areas outside and with place", needs=("people",),
               tries=[("a village by a river with an inn, a smithy and a mill", {
                       "an inn": lambda old, new: bool(new.what(".*(?:inn|tavern)\\b")),
                       "a smithy": lambda old, new: bool(new.what(".*(?:smith|forge)")),
                       "a mill": lambda old, new: bool(new.what(".*mill")),
                       "water": lambda old, new: any("water" in ground.lower() or "river" in ground.lower() for area in new.areas for ground in new.ground(area))})])
jobs.ALIKE.append(hamlet.alike)
jobs.LACKS.append(hamlet.lacking)
jobs.MORE.append(hamlet.built)
demands.HEARS.append(homes.hears)
demands.PLACED.append(homes.settles)
demands.MEANT.append(homes.meant_by)
demands.CHECKS.append(homes.checks)
