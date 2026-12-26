"""Tests of the names in a wish. Everything is made up, neither the game nor the toolset is needed"""
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import shelf

shelf.load()
import titles  # noqa: E402  the shelf knows where it stands


def made(kind, **fields):
    root, out = gff.Struct(0xFFFFFFFF, **fields), io.BytesIO()
    gff.write(out, root, kind)
    return out.getvalue()


class Titles(unittest.TestCase):
    def test_the_words_for_it(self):
        for wish, name in (("an inn called The Drowned Rat, a smithy", "called The Drowned Rat"), ('a hammer named "deep song" and more', 'named "deep song"'), ("a man named John of the Hill who sings", "named John of the Hill"), ("a tavern called home", None)):
            self.assertEqual([one.words for one in demands.heard(wish) if one.words.startswith(("called", "named"))], [name] if name else [], wish)

    def test_something_there_has_the_name(self):
        demand = titles.hears("an inn called The Drowned Rat")[0]
        door = gff.List([gff.Struct(8, LocName=creatures.text("To the Drowned Rat"))])
        for files, state in (({"town.git": made(b"GIT ", **{"Door List": door})}, demands.THERE), ({"rat.are": made(b"ARE ", Name=creatures.text("The Drowned Rat"))}, demands.THERE), ({"other.git": made(b"GIT ", **{"Door List": door})}, demands.MISSING),
                             ({"town.git": made(b"GIT ")}, demands.MISSING)):
            self.assertEqual(titles.checks(demand, files, ("town", "rat"))[0], state)


if __name__ == "__main__":
    unittest.main()
