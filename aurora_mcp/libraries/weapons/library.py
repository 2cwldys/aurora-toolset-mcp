"""Weapons and shields: what this library brings along. It has no tool of its own: make_thing, preview, edit_blueprint and make_person ask it"""
import smithy
from shelf import MAKERS, Library

here = Library(__file__, "1.0", "weapons and shields from a sentence, in other materials, with runes, gems and glows, in shapes of the game")
MAKERS.append(smithy.MAKER)
