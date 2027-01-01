"""Rooms: what this library brings along. It has no tool of its own: new_area, shape_terrain and furnish ask it. rooms.py draws the plan of caves, castles and houses from words, insides.py knows what
lies behind which door, interiors.py holds a recipe for each kind of room, one more is one more function there"""
import ablaze
import chimneys
import demands
import emptied
import fittings
import flooding
import housing
import insides
import interiors
import jobs
import measures
import rooms
import ships
import signs
import sites
import wherein
import wrecks
from shelf import PLANNERS, Library, Planner

here = Library(__file__, "1.0", "rooms planned from words, what lies behind doors and stairs, and furniture where it makes sense",
               tries=[("a small house with a kitchen, a bedroom and a storeroom", {
                       "inside": lambda old, new: any(map(new.inside, new.areas)),
                       "a bed": lambda old, new: bool(new.what(".*bed")),
                       "something to cook with": lambda old, new: bool(new.what(".*(?:oven|stove|hearth|fireplace|cauldron|cook|kettle|pot)")),
                       "stores": lambda old, new: bool(new.what(".*(?:crate|barrel|sack|box|chest|shel)"))})])
PLANNERS.append(Planner(rooms.plan, lambda words, tileset: rooms.Wish(words, tileset, 144).side(), housing.begun, housing.behind, insides.door, insides.front, housing.furnished, housing.fitted_out,
                        interiors.kind_of, interiors.recipe_of, housing.stands, insides.whole))
jobs.MORE.append(ships.launched)
demands.WHOLE += [signs.hears, chimneys.hears, ablaze.hears, wrecks.hears, fittings.gazing]
demands.HEARS += [fittings.hears, sites.hears, sites.aside, measures.hears, emptied.hears]
demands.PLACED[:0] = [sites.settles, flooding.settles, wherein.settles, fittings.settles, wrecks.settles]  # before all who want to know in which place somebody is
demands.MEANT += [fittings.meant_by, ships.meant_by]
demands.CHECKS += [ablaze.checks, wrecks.checks, fittings.gaze, sites.at_the_oasis, flooding.checks, wherein.checks, measures.checks, emptied.checks, fittings.checks, ships.checks, sites.checks, signs.checks, chimneys.checks]
