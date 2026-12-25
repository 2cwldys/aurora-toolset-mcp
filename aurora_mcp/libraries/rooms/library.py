"""Rooms: what this library brings along. It has no tool of its own: new_area, shape_terrain and furnish ask it. rooms.py draws the plan of caves, castles and houses from words, insides.py knows what
lies behind which door, interiors.py holds a recipe for each kind of room, one more is one more function there"""
import housing
import insides
import interiors
import rooms
from shelf import PLANNERS, Library, Planner

here = Library(__file__, "1.0", "rooms planned from words, what lies behind doors and stairs, and furniture where it makes sense")
PLANNERS.append(Planner(rooms.plan, lambda words, tileset: rooms.Wish(words, tileset, 144).side(), housing.begun, housing.behind, insides.door, insides.front, housing.furnished, housing.fitted_out,
                        interiors.kind_of, interiors.recipe_of))
