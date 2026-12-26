"""Clothes from a sentence: what this library brings along. It has no tool of its own: make_thing, make_person, edit_blueprint and preview ask it. tailor.py makes armor, robes and helmets of the
game in colors of their own, cloaks.py understands and makes cloaks without magic, plainwear.py shirts, vests, coats and aprons with trousers for plain people"""
import cloaks
import plainwear
import tailor
from shelf import MAKERS, Library
from wardrobe import CUTS, FINE

here = Library(__file__, "1.0", "the game's armor, robes and helmets in colors of their own, plain clothes such as a vest over a shirt, and cloaks without magic, from a sentence",
               tries=[("a shop with a merchant in a dark green robe with a red cloak", {
                       "the merchant": lambda old, new: bool(new.who(".*merchant")),
                       "in a robe": lambda old, new: any(2 in one["worn"] for one in new.who(".*merchant")),
                       "with a cloak": lambda old, new: any(64 in one["worn"] for one in new.who(".*merchant"))})])
FINE += tailor.FINE
CUTS += [cloaks.CUT, plainwear.CUT]
MAKERS.append(tailor.MAKER)
