"""Clothes from a sentence: what this library brings along. It has no tool of its own: make_thing, make_person, edit_blueprint and preview ask it. tailor.py makes armor, robes and helmets of the
game in colors of their own, cloaks.py understands and makes cloaks without magic"""
import cloaks
import tailor
from shelf import MAKERS, Library
from wardrobe import CUTS, FINE

here = Library(__file__, "1.0", "the game's armor, robes and helmets in colors of their own, and cloaks without magic, from a sentence")
FINE += tailor.FINE
CUTS.append(cloaks.CUT)
MAKERS.append(tailor.MAKER)
