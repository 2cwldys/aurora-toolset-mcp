"""Tests of both hands on the shaft for those with other arms than a man: what is added to a file of the game, that all that it had stays, and that it can be taken out again without a trace.
The game, the bodies and the compiled files are made up here"""
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import hakbox  # noqa: E402
import kindred  # noqa: E402
import modelbox  # noqa: E402
import modelpack  # noqa: E402
import modeltext  # noqa: E402
import ownmoves  # noqa: E402
import paper  # noqa: E402
import test_animations  # noqa: E402
import test_gestures  # noqa: E402
import test_panels  # noqa: E402
import test_puppet  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

BLOW = ("newanim 2hslash {0}\n  length 1.5\n  transtime 0.25\n  animroot torso_g\n  event 0.7 hit\n  event 1.1 snd_footstep\n  node dummy {0}\n    parent NULL\n  endnode\n  node dummy rootdummy\n    parent {0}\n"
        "    positionkey\n      0 0 0 1.0\n      1.5 0 0.1 0.9\n    endlist\n    orientationkey\n      0 0 0 1 0.1\n      0.8 0 0 1 0.4\n    endlist\n  endnode\ndoneanim 2hslash {0}\n")
TAKE = "take both hands on the shaft out"
BROAD, NARROW = test_gestures.shaped(1.45, 1.33, 1.0).bones, test_gestures.shaped(0.7, 0.97, 0.85).bones


def shaped(name, bones, over="NULL", scale=1.0, *moves):
    """A model with these bones, as text"""
    nodes = [modelbox.dummy(one.name, name if one.above.above is None else one.above.name, one.here) for one in bones if one.above]
    return modelbox.model(name, nodes, over=over, scale=scale, moves=[move.format(name) for move in moves])


def compiled(data):
    return modelpack.ready(data, {ownmoves.FILE: shaped("a_ba_custom", test_puppet.bones())}.get)


COMMON = shaped("a_ba_custom", test_puppet.bones())
WOMEN = compiled(shaped("a_fa", test_puppet.bones(), "a_ba_custom", 1.0, BLOW))
BROADER = compiled(shaped("a_dfa", test_puppet.bones(), "a_ba_custom", 1.01, BLOW, BLOW.replace("2hslash", "2hstab")))
FILES = {"pmh0.mdl": shaped("pmh0", test_puppet.bones(), "a_ba_custom"), "pfh0.mdl": shaped("pfh0", NARROW, "a_fa"), "pfo0.mdl": shaped("pfo0", BROAD, "a_dfa"),
         ownmoves.FILE: COMMON, "a_fa.mdl": WOMEN, "a_dfa.mdl": BROADER}


def new(place=41, name="a_fa"):
    """A movement that is ready to go into such a file"""
    nodes = [modeltext.Node("dummy", name, None), modeltext.Node("dummy", "rootdummy", name)]
    nodes[1].tables["orientationkey"] = [[0.0, 0, 0, 1, 0.2], [1.0, 0, 0, 1, 0.3]]
    return modeltext.Move(f"custom{place}lp", 1.0, 0.25, "rootdummy", [], nodes)


def read(data):
    """All that a file says of its movements and of its body, with a reader that is not that of the engine: -> ([a movement], the body)"""
    get = lambda form, at: struct.unpack_from("<" + form, data, 12 + at)
    text = lambda at, size: data[12 + at:12 + at + size].split(b"\0")[0]

    def node(at):
        keys, many, values, count, kids, below = *get("2I", at + 84), *get("2I", at + 96), *get("2I", at + 72)
        return text(at + 32, 32), get("I", at + 28), get("I", at + 108), data[12 + keys:12 + keys + 12 * many], data[12 + values:12 + values + 4 * count], [node(*get("I", kids + 4 * n)) for n in range(below)]
    first, many = get("2I", 120)
    moves = []
    for at in get(f"{many}I", first):
        events, count = get("2I", at + 184)
        moves.append((text(at + 8, 64), get("2f", at + 112), text(at + 120, 64), data[12 + events:12 + events + 36 * count], node(*get("I", at + 72))))
    return moves, (text(8, 64), text(168, 64), get("f", 164), get("I", 76), node(*get("I", 72)), data[12 + get("I", -8)[0]:])


class Files(unittest.TestCase):
    """What is put into a file, and out of it"""
    def test_all_that_a_file_had_is_read_the_same(self):
        for data, name in ((WOMEN, "a_fa"), (BROADER, "a_dfa")):
            with self.subTest(name):
                out = kindred.joined(data, [new(41, name), new(44, name)], "the base game", False)
                (before, body), (after, same) = read(data), read(out)
                self.assertGreater(len(before), 0)
                self.assertEqual((after[:len(before)], same), (before, body))
                self.assertEqual([move[0] for move in after[len(before):]], [b"custom41lp", b"custom44lp"])
                numbers = {part[0]: part[1] for part in self.parts(body[4])}
                self.assertEqual([part[1] for part in self.parts(after[-1][4])], [numbers[name.encode()], numbers[b"rootdummy"]])  # the game finds the joint by it

    def parts(self, node):
        return [node, *(part for below in node[5] for part in self.parts(below))]

    def test_out_again_and_it_is_as_it_was_byte_for_byte(self):
        text = shaped("a_fa", test_puppet.bones(), "a_ba_custom", 1.0, BLOW)
        for data in (WOMEN, BROADER, text, text.replace(b"\n", b"\r\n"), text.rstrip()):
            with self.subTest(len(data)):
                had = kindred.added(kindred.joined(data, [new()], "the hak their_pack", True))
                self.assertEqual((had.original, had.names, had.where, had.kept), (data, ("custom41lp",), "the hak their_pack", True))
        self.assertIsNone(kindred.added(WOMEN))
        self.assertIsNone(kindred.added(text))

    def test_what_was_added_goes_into_it_once_more_as_it_is(self):
        out = kindred.joined(WOMEN, [new(41), new(44)], "the base game", False)
        self.assertEqual(kindred.joined(WOMEN, kindred.added(out).moves, "the base game", False), out)

    def test_a_text_can_be_read_afterwards(self):
        text = shaped("a_fa", test_puppet.bones(), "a_ba_custom", 1.0, BLOW)
        model = modeltext.from_text(kindred.joined(text, [new()], "the hak x", False).decode())
        self.assertEqual([(move.name, move.length) for move in model.moves], [("2hslash", 1.5), ("custom41lp", 1.0)])
        self.assertEqual(model.moves[1].nodes[1].tables["orientationkey"], [[0, 0, 0, 1, 0.2], [1, 0, 0, 1, 0.3]])

    def test_a_movement_of_somebody_else_keeps_its_place(self):
        theirs = compiled(shaped("a_fa", test_puppet.bones(), "a_ba_custom", 1.0, BLOW.replace("2hslash", "custom41lp")))
        self.assertRaisesRegex(ValueError, "the hak x has a movement custom41lp of its own", kindred.joined, theirs, [new()], "the hak x", False)

    def test_a_body_without_these_joints_is_no_place_for_them(self):
        model = modeltext.from_binary(compiled(shaped("a_fa", test_puppet.bones()[:3], "a_ba_custom")))
        move = kindred.moves.Move("custom41lp", 1.0, 0.25, {"rhand_g": [(0.0, (0, 0, 0, 1))]}, {}, [])
        self.assertRaisesRegex(ValueError, "a_fa.mdl has no rhand_g", kindred.written, move, model, {"rhand_g", "rootdummy"})


class Words(unittest.TestCase):
    def test_for_whom(self):
        women, dwarves = {f"pf{code}0" for code in "headog"}, {"pmd0", "pfd0"}
        for words, rest, who in (("chops, both hands on the shaft for women and dwarves, too", "chops", women | dwarves), ("sweeps slowly with both hands on the broom", "sweeps slowly", {*kindred.BODIES}),
                                 ("digs; fishes, both hands on the shaft for half-orcs", "digs; fishes", {"pmo0", "pfo0"}), ("both hands on the shaft for everybody: chops", "chops", {*kindred.BODIES})):
            with self.subTest(words):
                left, bodies = kindred.asked(words)
                self.assertEqual((left, {*bodies}), (rest, who))

    def test_without_the_words_nothing_is_meant(self):
        for words in ("chops", "sweeps slowly", "hammers with the left hand", "guards 0: both hands on the shaft 1: bends 20"):
            self.assertEqual(kindred.asked(words), (words, None))

    def test_out_again(self):
        for words in (TAKE, "Please take both hands on the shaft out again.", "without both hands on the shaft", "remove both hands on the shaft"):
            self.assertTrue(kindred.AWAY.fullmatch(words), words)
        for words in ("chops, both hands on the shaft", "sweeps"):
            self.assertIsNone(kindred.AWAY.fullmatch(words), words)


class Wishes(test_animations.Yard):
    """The whole way, in a made-up game that has files for women and for the broad ones"""
    def setUp(self):
        self.world = test_animations.world().with_files(FILES)
        opened = paper.opened(self.world, module=self.module(self.files))
        self.paper = opened.__enter__()
        self.addCleanup(opened.__exit__, None, None, None)

    def hak(self, name="my_things"):
        return hakbox.hak_path(name).read_bytes()

    def mine(self):
        return self.paper.haks()["my_things"]

    def test_nobody_gets_such_a_file_unasked(self):
        said = self.call("chops; sweeps", "Ada")
        self.assertEqual([*self.mine()], [ownmoves.FILE])
        self.assertNotIn("shaft", said.lower())

    def test_each_file_is_named_and_whose_it_is(self):
        said = self.call("chops, both hands on the shaft for women and dwarves, too")
        self.assertEqual({*self.mine()}, {ownmoves.FILE, "a_fa.mdl", "a_dfa.mdl"})
        self.assertIn("a_fa.mdl is a copy of the one in the base game, with chop for the arms of human women", said)
        self.assertIn("a_dfa.mdl is a copy of the one in the base game, with chop for the arms of half-orc women", said)
        self.assertIn("All half-orc women of the module use this file from now on", said)
        self.assertIn(TAKE, said)
        self.assertEqual(kindred.added(self.mine()["a_dfa.mdl"]).original, BROADER)

    def test_only_those_who_were_named(self):
        self.call("chops, both hands on the shaft for half-orcs")
        self.assertEqual({*self.mine()}, {ownmoves.FILE, "a_dfa.mdl"})

    def test_the_hand_is_on_the_shaft_then(self):
        self.call("chops; digs; sweeps, both hands on the shaft")
        find = kindred.finder(["my_things"])
        for kin in kindred.kins(find):
            for body, scale in kin.people.items():
                added = kindred.moves.found_in(kin.file[:-4], None, {kin.file: self.mine()[kin.file]})
                for name in kindred.added(self.mine()[kin.file]).names:
                    self.assertLess(kindred.beside(body, added[name], scale), 0.055, (body, name))

    def test_a_second_wish_goes_into_the_same_file(self):
        self.call("chops, both hands on the shaft")
        self.call("digs, both hands on the shaft")
        had, both = kindred.added(self.mine()["a_dfa.mdl"]), self.hak()
        self.assertEqual((had.names, had.original), (("custom41lp", "custom42lp"), BROADER))
        said = self.call("chops slower; chops")  # what is there is made anew, or they would go on with the old one
        self.assertIn("a_dfa.mdl", said)
        self.assertEqual(kindred.added(self.mine()["a_dfa.mdl"]).names, ("custom41lp", "custom42lp"))
        self.call(TAKE)
        self.assertEqual([*self.mine()], [ownmoves.FILE])
        self.assertNotEqual(both, self.hak())

    def test_out_again_and_the_hak_is_as_it_was(self):
        self.call("chops")
        before = self.hak()
        self.call("chops, both hands on the shaft")
        self.assertNotEqual(self.hak(), before)
        said = self.call(TAKE)
        self.assertEqual(self.hak(), before)
        self.assertIn("a_dfa.mdl", said)
        self.assertIn("nothing to take out", self.call(TAKE))
        self.assertEqual(self.hak(), before)

    def test_out_again_while_no_module_is_open(self):
        self.call("chops")
        before = self.hak()
        self.call("chops, both hands on the shaft")
        with mock.patch.object(aurora_mcp, "its_module", lambda: None):
            self.assertIn("a_dfa.mdl", self.call(TAKE))
        self.assertEqual(self.hak(), before)

    def test_who_holds_it_already_needs_no_file(self):
        with mock.patch.object(kindred, "beside", lambda *_: 0.03):
            said = self.call("chops, both hands on the shaft")
        self.assertIn("No file is needed for chop by human women; chop by half-orc women", said)
        self.assertEqual([*self.mine()], [ownmoves.FILE])

    def test_the_other_hand_holds_it_then_too(self):
        said = self.call("sweeps with the left hand, both hands on the shaft for half-orcs")
        self.assertIn("a_dfa.mdl is a copy", said)
        self.assertLess(int(re.search(r"at most (\d+) cm", said)[1]), 5)

    def test_the_file_of_another_hak_is_the_base(self):
        theirs = compiled(shaped("a_dfa", test_puppet.bones(), "a_ba_custom", 1.01, BLOW, BLOW.replace("2hslash", "custom55lp")))
        hakbox.write("their_pack", {"a_dfa.mdl": theirs})
        hakbox.write("my_things", {"a_fa.mdl": WOMEN})
        self.paper.call("add_haks", haks=["their_pack"])
        self.paper.call("add_haks", haks=["my_things"], on_top=True)
        self.call("chops")
        before = self.hak(), self.hak("their_pack")
        said = self.call("chops, both hands on the shaft")
        self.assertIn("a_dfa.mdl is a copy of the one in the hak their_pack", said)
        self.assertIn("a_fa.mdl is a copy of the one in the hak my_things", said)
        self.assertEqual(kindred.added(self.mine()["a_dfa.mdl"]).original, theirs)
        self.assertIn("As before in my_things: a_fa.mdl", self.call(TAKE))
        self.assertEqual((self.hak(), self.hak("their_pack")), before)

    def test_nothing_to_hold_with_both_hands(self):
        self.assertIn("wave: not both hands hold one thing", self.call("waves, both hands on the shaft"))
        self.assertEqual([*self.mine()], [ownmoves.FILE])

    def test_a_page_shows_it_first_and_a_yes_makes_it(self):
        with paper.opened(self.world, module=self.module(self.files), looks_first=True) as shown:
            shown.call("make_movement", what="chops, both hands on the shaft")
            self.assertEqual([piece["name"] for piece in shown.on_page()[-1]["things"]], ["chop, human women", "chop, half-orc women"])
            self.assertEqual(shown.haks(), {})
            shown.yes()
            self.assertIn("a_dfa.mdl", shown.haks()["my_things"])
            before = self.hak()
            shown.call("make_movement", what=TAKE)
            self.assertEqual(self.hak(), before)
            shown.yes()
            self.assertEqual([*shown.haks()["my_things"]], [ownmoves.FILE])


if __name__ == "__main__":
    unittest.main()
