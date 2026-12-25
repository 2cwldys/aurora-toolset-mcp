"""Weapons and shields: what this library brings along. It has no tool of its own: make_thing, preview, edit_blueprint and make_person ask it"""
import smithy
from shelf import MAKERS, Library

here = Library(__file__, "1.0", "weapons and shields from a sentence, in other materials, with runes, gems and glows, in shapes of the game",
               tries=[("a small cave with a knight who holds a silver axe with a red glow and a round shield", {
                       "the knight": lambda old, new: bool(new.who(".*knight")),
                       "the axe": lambda old, new: any("axe" in " ".join(one["worn"].values()) for one in new.who(".*knight")),
                       "the shield": lambda old, new: any("shield" in " ".join(one["worn"].values()) for one in new.who(".*knight"))})])
MAKERS.append(smithy.MAKER)
