"""Things from a sentence: what this library brings along. It has no tool of its own: make_thing and preview ask it. recipes.py holds the shapes, one more is one more entry there; shapebox.py builds
them, maker.py understands the words, workshop.py makes the files. wished.py hears tools and nature in a wish"""
import demands
import ceiling
import hovering
import mined
import statues
import toppled
import wished
import workshop
from shelf import MAKERS, Library

here = Library(__file__, "1.0", "new placeables from a plain sentence, without Blender: shapes, materials, patterns, writing on them, larger ones from parts", needs=("people", "rooms", "villages"),
               tries=[("a storeroom with a box of dark wood with iron corners and the word SALT on its lid", {
                       "a box of its own": lambda old, new: any(one["own"] for one in new.things),
                       "inside": lambda old, new: any(map(new.inside, new.areas))})])
MAKERS.append(workshop.MAKER)
demands.HEARS.append(wished.hears)
demands.WHOLE += [ceiling.hears, toppled.hears, hovering.hears, mined.hears, mined.on_rails, wished.grows, wished.closes, wished.measured, wished.burning, wished.carved, wished.raised, wished.lined_up, wished.in_vessels, wished.by_name, wished.stands]
demands.CHECKS += [wished.as_large, wished.burns_so, wished.checks]
demands.STATUES.append(statues.named)
demands.CHECKS[:0] = [ceiling.checks, toppled.checks, hovering.checks, mined.checks, wished.roasts, wished.closed_in, wished.opened, wished.floats, wished.in_line]  # before those that take the inn for the fence around it, or count two pillars in "two rows of pillars"
