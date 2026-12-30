"""Life in an area: what this library brings along. It has no tool of its own: make_person asks it what people do, and each area that is made or changed whether its doors lead somewhere.
doing.py knows what people do and the words for it, one more is one more entry there; company.py finds everybody a place that fits; living.py puts them there; speaking.py has what they answer when a player clicks on them; reacting.py reads how they react, responding.py and wiring.py write it; scripts/ is what they run in the game"""
import chores
import deeds
import demands
import evenings
import jobs
import living
import module_check
import reacted
import reacting
import responding
import scenes
import speaking
import tilesense
import ways
import wiring
from shelf import BUTTONS, LIVES, LOOSE, Library, Life

here = Library(__file__, "1.0", "where people sit, stand and walk, what they do by day and at night, and doors that lead nowhere yet",
               tries=[("a tavern where two guests sit at a table and drink, and a maid sweeps the floor", {
                       "two guests": lambda old, new: len(new.who(".*(?:guest|patron)")) >= 2,
                       "a maid": lambda old, new: bool(new.who(".*maid")),
                       "a table": lambda old, new: bool(new.what(".*table")),
                       "nobody stands in somebody else": lambda old, new: bool(new.people) and not new.heaped()})])
LIVES.append(Life(responding.heard, living.without, responding.lived, living.unbarred, speaking.asked, speaking.voiced, reacting.taken, reacting.quiet, wiring.seen))
BUTTONS.append(chores.BUTTON)
jobs.FINISHES.append(living.finish)
scenes.POSERS.append(living.pose_of)
scenes.TELLS.append(wiring.tells)
ways.WALKERS.append(evenings.evenings)
LOOSE.append(living.loose_ends)
tilesense.REMARKS.append(living.in_the_air)
module_check.CHAINS.append({"au_life": "AU_NEXT", "au_react": {"OnOpen": "AU_NEXT_OPENED", **{field: f"AU_NEXT_{name}" for name, field in wiring.FIELDS.items()}}})
demands.WHOLE.append(reacted.hears)
demands.HEARS.append(deeds.hears)
demands.CHECKS += [reacted.checks, deeds.checks]
