"""Sculpting: what this library brings along. steps.py understands a sentence, chisel.py does it inside Blender, studio.py paints and checks what comes out. What is finished goes into the module
through make_thing, so it is shown first and placed as any other thing"""
import re

import studio
from shelf import MAKERS, Library, bench


here = Library(__file__, "1.0", "models made in Blender by plain steps: add, cut, bend, twist, round, repeat pieces, or change a thing of the game; for what make_thing has no shape for",
               words=r"\b(?:sculpt\w*|blender|3d models?|own (?:shape|model|mesh)|model (?:a|an|me|the)|bent|twisted|curved|carve\w*|hollow\w*|reshape|change the (?:shape|model))\b",
               parts=[["a shape of its own", r"\b(?:sculpt\w*|in blender|bent|twisted)\b", "sculpt, then make_thing(\"sculpted NAME\")", "make_thing"]],
               traps={"sculpt": "What the game has (chest, statue, lamp, pillar, wagon, wolf ...) it begins with by itself: add no body, say only what is special. What it has nothing like: first the largest piece, then others by its name: 'on top of the body'. Meters; a person is 1.9 high. A lattice is added, not cut"},
               needs=("things",),
               tries=[(wish, {"it stands there": lambda old, new: bool(studio.ours(new)), "it looks like one": studio.looks_like_one, "no fault is left": studio.faultless, **{what: (words if callable(words) else lambda old, new, words=words: any(re.search(words, one) for one in studio.ours(new))) for what, words in checks.items()}}) for wish, checks in (
                   ("a storeroom with a black iron chest that has an X lattice of rusty iron on its lid. Sculpt the chest in Blender", {"a lattice": r"\blattice|\bcross", "of rusty iron": r"\brust", "the chest is black iron": studio.is_of(r"\bblack"), "bands and lock are apart": studio.of_several(4)}),
                   ("a marble hall with a twisted pillar of white marble that carries a glowing blue ball. Sculpt the pillar in Blender", {"it is twisted": studio.shaped_by("twist"), "the ball": r"\b(?:ball|sphere|orb)", "it glows": r"\bglow"}),
                   ("a bakery with a round oven of bricks that has an arched opening and a chimney. Sculpt the oven in Blender", {"an opening in front": studio.opens_in_front, "it is round": studio.shaped_by("circle"), "a chimney": r"\b(?:chimney|tube|pipe)"}),
                   ("a crypt with a lamp post of black iron, bent at the top, from which a yellow crystal glows. Sculpt the lamp post in Blender", {"it is bent": r"\bbend|\brod from|\bpath", "foot and lantern are apart": studio.of_several(3), "a crystal up there": studio.high_up(r"crystal|gem|lamp|light"), "it glows": r"\bglow"}),
                   ("a ruined temple with a broken statue: take a statue of the game and cut off its head in Blender", {"begun from a statue": r"begun from .*statue|begun from plc_", "something is cut off": r"\b(?:cut|remove|split)", "nothing is put on it": studio.nothing_added}))])
MAKERS.append(studio.MAKER)


@here.tool(looks=True, doing="Sculpts {name} in Blender")
def sculpt(name: str = "", steps: list[str] | str = "", begin: str = "", look_at: str = ""):
    """Model a thing of your own in Blender. QUICKEST: name it with its material and say only what is special: name="Black Iron Chest", steps=["add an x lattice on top of the lid, rusty iron"]. It begins by itself with
    the nearest thing of the game, so size and pieces are right, and what the wish wants otherwise is a step. The answer shows it with its pieces, sizes and faults. The same name again goes on with it. When it is right:
    make_thing("sculpted NAME", next_to=...).
    What the game has nothing like is built, from the largest piece on: steps=["add a cylinder called body, 0.5 m across, 1.2 m high, green glass", "add a ring around the top of the body, bronze", ...], one sentence each.

    More steps, NAME is the name of a piece: "add an x lattice on top of the lid, rusty iron, 4 cm high", "add four legs under the corners of the body, 0.1 x 0.1 x 0.2 m, oak",
    "add 8 spikes in a circle around the body, steel", "add three swords on the front of the NAME", "add a spear in the right hand", "round the edges of the lid by 2 cm", "bend the NAME 40 degrees to the left", "bend the top of the NAME forward", "add a crystal hanging from the tip of the NAME, glowing yellow light", "twist the NAME 90 degrees", "taper the top of the NAME to 60%",
    "hollow out the NAME, walls 4 cm, open on top", "cut off the top 0.1 m of the NAME", "make the NAME 0.8 m wide", "make the NAME round", "add two cracks to the NAME", "move the NAME 0.1 m up", "tilt the NAME 20 degrees to the back",
    "repeat the NAME 3 times to the right, 0.5 m apart", "mirror the NAME from left to right", "paint the NAME dark red leather", "paint the bands brass", "the lid opens at the back", "the wheel turns", "undo".
    begin: only to choose it yourself: a blueprint or name of the game ("plc_chest2"), a .glb file, or a sentence for make_thing; "?" shows the three nearest things of the game; "from scratch" only if the user wants no original.
    look_at: "back", "top", or a piece by its name, for another picture."""
    text, picture = studio.sculpted(name, steps, begin, look_at)
    return [text, bench.picture(picture)] if picture else text
