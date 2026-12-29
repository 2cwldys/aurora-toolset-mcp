"""Tests of the movements as a tool: the file of the game that they go into, who does them, and what is said about it. With a made-up game and a made-up skeleton"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import chores  # noqa: E402
import doing  # noqa: E402
import gestures  # noqa: E402
import living  # noqa: E402
import modelbox  # noqa: E402
import moves  # noqa: E402
import ownmoves  # noqa: E402
import paper  # noqa: E402
import shelving  # noqa: E402
import skeletons  # noqa: E402
import stage  # noqa: E402
import teaching  # noqa: E402
import test_panels  # noqa: E402
import test_puppet  # noqa: E402
import test_smallgame  # noqa: E402
import wiring  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from module_check import load_gff, packed, variables_of, with_variables  # noqa: E402
from nwn import gff  # noqa: E402

THEIRS = "newanim custom6lp a_ba_custom\n  length 1.0\n  transtime 0.25\n  animroot rootdummy\n  node dummy a_ba_custom\n    parent NULL\n  endnode\ndoneanim custom6lp a_ba_custom\n"


def body(name, *moves_):
    """The made-up skeleton of test_puppet.py as a model with this name"""
    bones = test_puppet.bones()
    nodes = [modelbox.dummy(one.name, name if one.above.above is None else one.above.name, one.here) for one in bones if one.above]
    return modelbox.model(name, nodes, moves=moves_)


BONES = skeletons.skeleton("pmh0", {"pmh0.mdl": body("pmh0")})[0]


def world():
    return test_smallgame.world().with_files({"pmh0.mdl": body("pmh0"), ownmoves.FILE: body("a_ba_custom", THEIRS).replace(b"\n", b"\r\n")})


class Yard(unittest.TestCase):
    """A yard with Ada, and the game has the file for movements"""
    @classmethod
    def setUpClass(cls):
        cls.files = test_panels.yard()

    def setUp(self):
        opened = paper.opened(world(), module=self.module(self.files))
        self.paper = opened.__enter__()
        self.addCleanup(opened.__exit__, None, None, None)

    def module(self, data):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "yard.mod"
        path.write_bytes(data)
        return path

    def call(self, *what):
        return "\n".join(one for one in self.paper.call("make_movement", **dict(zip(("what", "who"), what))) if isinstance(one, str))

    def ada(self):
        return load_gff(self.paper.check.files()["hall.git"])[0]["Creature List"][0]

    def edited(self, edit):
        """Ada as somebody left her"""
        root, kind = load_gff(self.paper.check.kept["hall.git"])
        edit(root["Creature List"][0], root)
        self.paper.check.kept["hall.git"] = packed(root, kind)

    def file(self):
        return self.paper.haks()["my_things"][ownmoves.FILE].decode()


class Files(unittest.TestCase):
    """What stands in the file"""
    @classmethod
    def setUpClass(cls):
        cls.text = body("a_ba_custom", THEIRS).decode()
        cls.learned = {name: teaching.worked_out(name, gestures.every()[name], 1.0, False, place, BONES) for name, place in (("hammer", 41), ("yawn", 42))}

    def with_both(self):
        text = self.text
        for one in self.learned.values():
            text = ownmoves.joined(text, one.own, one.move)
        return text

    def test_the_number_of_a_script_is_that_of_its_place(self):
        for place, number in ((1, 21), (20, 40), (21, 43), (41, 63), (70, 92)):  # nwscript.nss: ANIMATION_LOOPING_CUSTOM1 is 21, CUSTOM21 is 43
            own = ownmoves.Own(place, "x", 1.0, True)
            self.assertEqual((own.number, doing.own_movement(own.does)), (number, (f"custom{place}lp", "x")))

    def test_what_was_there_stays_and_each_can_be_found_again(self):
        text = self.with_both()
        self.assertIn(THEIRS.strip(), text)
        self.assertEqual({name: (one.place, one.long, one.loops) for name, one in ownmoves.own_ones(text).items()}, {"hammer": (41, 1.3, True), "yawn": (42, 3.4, False)})
        self.assertEqual(ownmoves.own_ones(text)["hammer"], self.learned["hammer"].own)

    def test_the_same_once_more_takes_the_place_of_the_old_one(self):
        text = self.with_both()
        self.assertEqual(ownmoves.free(text, "hammer"), 41)
        again = ownmoves.joined(text, self.learned["hammer"].own, self.learned["hammer"].move)
        self.assertEqual((len(again), again.count("newanim custom41lp")), (len(text), 1))

    def test_a_new_one_takes_no_place_that_somebody_has(self):
        text = self.with_both().replace("doneanim custom6lp a_ba_custom\n", "doneanim custom6lp a_ba_custom\nnewanim custom43start a_ba_custom\ndoneanim custom43start a_ba_custom\n")
        self.assertEqual(ownmoves.free(text, "bow"), 44)
        full = text + "".join(f"newanim custom{n}lp a\ndoneanim custom{n}lp a\n" for n in range(1, 71))
        self.assertRaisesRegex(ValueError, "All 70 places", ownmoves.free, full, "bow")

    def test_the_engine_reads_what_was_written(self):
        model = stage.lender(self.with_both().encode())
        found = {name: (seconds, changes) for name, seconds, _, changes in stage.moves_of(model, {}, {"custom41lp"})}
        move = self.learned["hammer"].move
        self.assertAlmostEqual(found["custom41lp"][0], move.long, 3)
        self.assertEqual({*move.turns} - {*found["custom41lp"][1]}, set())

    def test_a_file_that_is_no_body_is_left_alone(self):
        self.assertRaisesRegex(ValueError, "isn't the one for people", ownmoves.joined, body("a_ba_custom").decode().replace("rbicep_g", "wheel"), *self.learned["hammer"][:2])


class Wishes(unittest.TestCase):
    """What is meant by the words"""
    def test_several_in_one_sentence(self):
        found = teaching.sheets("hammers slowly with the left hand; yawns")
        self.assertEqual([(name, pace < 1, other) for name, _, pace, other in found], [("hammer slowly left", True, True), ("yawn", False, False)])
        self.assertEqual(len(teaching.sheets("all of them")), len(gestures.every()))

    def test_one_moment_by_moment(self):
        (name, sheet, *_), = teaching.sheets("The guard's salute! 0: right hand at the brow, right elbow out 80; 1.5 s: right hand 0.2 right and 0.5 ahead and 1.1 up.")
        self.assertEqual((name, sheet.moments), ("the guard's salute", ((0, "right hand at the brow, right elbow out 80"), (1.5, "right hand 0.2 right and 0.5 ahead and 1.1 up"))))
        self.assertEqual(teaching.sheets("walks\n0: stands\n1: crouches")[0][1].moments, ((0, "stands"), (1, "crouches")))
        self.assertRaisesRegex(ValueError, "What is it called", teaching.sheets, "0: right hand down")

    def test_nobody_knows_it(self):
        self.assertRaisesRegex(ValueError, "Nothing here is called 'flies'.*hammer.*moment by moment", teaching.sheets, "flies")

    def test_one_of_ones_own_goes_back_to_its_beginning(self):
        """It took as long as its last moment, and at two seconds or later it jumped from there to the first one"""
        for told, long in (("prays 0: bends 5 2: bends 30", 4), ("nods 0: looks down 5 0.5: looks down 20 1: looks down 5", 1), ("nods 0: looks down 5 0.5: looks down 20 1: looks down 10", 1.5), ("waits 0: right hand on the hip", 2)):
            (_, sheet, *_), = teaching.sheets(told)
            self.assertEqual(sheet.long, long, told)
            self.assertEqual(teaching.worked_out("own", sheet, 1.0, False, 41, BONES).checks, [], told)

    def test_what_everybody_would_see_of_ones_own_is_told(self):
        checks = lambda told: "\n".join(line for name, *how in teaching.sheets(told) for line in teaching.worked_out(name, *how, 41, BONES).checks)
        self.assertRegex(checks("slides 0: feet apart 1: left foot ahead"), r"CHECK slides: the left foot slides, \d+ cm at the worst moment")
        self.assertNotIn("shaft", checks("slides 0: feet apart 1: left foot ahead"))  # nobody said that there is one
        self.assertEqual(checks("salutes 0: right hand at the brow, right elbow out 80 1.5: right hand at the brow"), "")

    def test_whoever_is_made_so_hears_of_the_real_movement(self):
        self.assertEqual(teaching.better("work", "a smith who hammers at the anvil", "Borin"), 'So far Borin only bends over it, for the game has no more. make_movement("hammer", who="Borin") is the real movement.')
        self.assertIn("only bends down to the floor", teaching.better("sweep", "a maid who sweeps between the tables", "Maid"))
        for do, words in (("work", "a baker who works at the oven"), ("sit", "a smith who hammers at the anvil"), ("drink", "a guest who drinks"), ("", "waves")):  # nothing fits, it isn't what they do now, or the game has it
            self.assertEqual(teaching.better(do, words, "X"), "")

    def test_the_other_hand_holds_it_then(self):
        self.assertEqual(teaching.other_hand("a hammer in the right hand, and tongs in the left one"), "a hammer in the left hand, and tongs in the right one")

    def test_a_hand_that_can_not_reach_is_told_of(self):
        far = gestures.read("reach", "called: reach\nby: us\n0: right hand 0.2 right and 1.9 ahead and 1.2 up\n1: right hand down")
        self.assertIn("can't reach", " ".join(teaching.worked_out("reach", far, 1.0, False, 41, BONES).checks))


class Makes(Yard):
    def test_what_there_is(self):
        said = self.call()
        for name in gestures.every():
            self.assertIn(f"\n{name}: ", said)
        self.assertEqual(self.paper.haks(), {})

    def test_somebody_does_it_from_now_on(self):
        said = self.call("sweeps slowly", "Ada")
        self.assertIn("Ada does it from now on", said)
        self.assertIn("ActionPlayAnimation(63, 1.0, 10.0)", said)
        self.assertEqual(variables_of(self.ada())["AU_DO"], "move63 sweep slowly")
        self.assertEqual(str(self.ada()["ScriptHeartbeat"]), "au_life")
        self.assertIn("au_life.ncs", self.paper.check.files())
        self.assertIn("newanim custom41lp", self.file())
        self.assertIn(THEIRS.strip(), self.file())
        self.assertEqual((living.pose_of(self.ada()), wiring.tells(self.ada())[0]), (("custom41lp", None), ("A movement of its own", "sweep slowly")))

    def test_the_night_and_what_they_say_stay(self):
        self.edited(lambda ada, _: with_variables(ada, {"AU_DO": "work", "AU_AT": "ANVIL", "AU_DO_N": "sleep", "AU_AT_N": "BED", "AU_SAYS": 1, "AU_SAY_1": "Hot!"}))
        before = variables_of(self.ada())
        self.call("hammers", "Ada")
        self.assertEqual(variables_of(self.ada()), before | {"AU_DO": "move63 hammer"})

    def test_who_sat_gets_up(self):
        self.edited(lambda ada, _: with_variables(ada, {"AU_DO": "sit", "AU_AT": "CHAIR", "AU_UP": 0.2}))
        self.call("waves", "Ada")
        self.assertEqual({name: value for name, value in variables_of(self.ada()).items() if name in ("AU_DO", "AU_AT", "AU_UP")}, {"AU_DO": "move63 wave"})

    def test_a_script_of_their_own_still_runs(self):
        self.edited(lambda ada, _: ada.update(ScriptHeartbeat=gff.ResRef("my_beat")))
        self.call("waves", "Ada")
        self.assertEqual((variables_of(self.ada())["AU_NEXT"], str(self.ada()["ScriptHeartbeat"])), ("my_beat", "au_life"))

    def test_an_empty_hand_and_a_round_are_told_of(self):
        self.edited(lambda ada, root: (ada.pop("Equip_ItemList", None), root["WaypointList"].extend(gff.Struct(5, Tag=gff.CExoString(f"WP_{ada['Tag']}_0{n}")) for n in (1, 2))))
        said = self.call("hammers", "Ada")
        self.assertRegex(said, r'CHECK Ada has nothing in the right hand.*set_properties\("hall > \w+", wears=\["right hand: Light Hammer"\]\)')
        self.assertIn("CHECK Ada walks a round here", said)
        self.assertIn("left hand: Light Hammer", self.call("hammers with the left hand", "Ada"))
        self.assertNotIn("CHECK Ada has", self.call("waves", "Ada"))

    def test_one_of_their_own_and_others_beside_it(self):
        self.call("salute 0: right hand at the brow, right elbow out 80 1.5: right hand at the brow")
        said = self.call("bows; yawns")
        self.assertIn("ActionPlayAnimation(64, 1.0, 2.6)", said)
        self.assertIn("Nobody does them yet", said)
        self.assertEqual({name: one.place for name, one in ownmoves.of_hak("my_things").items()}, {"salute": 41, "bow": 42, "yawn": 43})

    def test_what_can_not_be_changes_nothing(self):
        for given, why in ((("hammers", "Nobody"), "Nobody in this module is called 'Nobody'"), (("flies", "Ada"), "Nothing here is called")):
            self.assertRaisesRegex(ToolError, why, self.call, *given)
        self.assertRaisesRegex(ToolError, "says nothing of a pose", self.call, "odd 0: right hand purple")
        self.assertEqual(self.paper.haks(), {})

    def test_a_file_for_the_game_alone_is_left_as_it_is(self):
        with mock.patch.object(ownmoves.terrain, "found_file", lambda *_: (b"\0\0\0\0compiled", "the hak cep3")):
            self.assertRaisesRegex(ToolError, "the hak cep3 already", self.call, "hammers")

    def test_a_page_shows_it_first_and_a_yes_makes_it(self):
        with paper.opened(world(), module=self.module(self.files), looks_first=True) as shown:
            said = " ".join(shown.call("make_movement", what="hammers", who="Ada"))
            self.assertIn("NOTHING WAS MADE YET", said)
            self.assertIn("nothing in the right hand", said)
            self.assertEqual([(page["title"], page["things"][0]["name"]) for page in shown.on_page()], [("Ada: hammer", "Ada")])
            self.assertEqual(shown.haks(), {})
            shown.yes()
            self.assertEqual(variables_of(load_gff(shown.check.files()["hall.git"])[0]["Creature List"][0])["AU_DO"], "move63 hammer")
            self.assertIn(b"newanim custom41lp", shown.haks()["my_things"][ownmoves.FILE])


class Chosen(Yard):
    """The same from the list "What they do" of our own toolset, see chores.py"""
    def asked(self, words):
        return test_panels.reads(aurora_mcp.its_choices, words)

    def test_the_list_has_all_that_goes_on_again_and_again(self):
        self.assertEqual({*teaching.TITLES}, {name for name, sheet in gestures.every().items() if sheet.loops})
        self.assertEqual({row[0] for box in self.asked("button doing of thing:hall/creature/0")["boxes"] if box["name"] == "day" for row in box["rows"] if ":" in row[0]}, {f"own:{name}" for name in teaching.TITLES})
        self.assertEqual({teaching.base(f"own:{name}") for name in teaching.TITLES} - {*chores.DEEDS}, set())
        self.assertEqual((teaching.base("sweep"), teaching.base("own:flying")), (None, None))

    def test_somebody_who_is_no_person_has_none_of_them(self):
        self.edited(lambda ada, _: ada.update(Appearance_Type=gff.Word(181)))
        self.assertEqual([row for box in self.asked("button doing of thing:hall/creature/0")["boxes"] for row in box["rows"] if ":" in row[0]], [])

    def test_they_get_their_place_first_then_the_tool_and_then_the_movement(self):
        self.edited(lambda ada, _: ada.pop("Equip_ItemList", None))
        made = self.asked('answers of doing of thing:hall/creature/0 {"day": "own:hammer", "place": "chest", "gives": true}')
        self.assertEqual([step["tool"] for step in made["steps"]], ["make_person", "set_properties", "make_movement"])
        self.assertEqual((made["steps"][1]["wears"], made["says"]), (["right hand: Light Hammer"], "Ada: hammer by day"))
        made = self.asked('answers of doing of thing:hall/creature/0 {"day": "own:hammer"}')  # without the tick nothing is given
        self.paper.call("do_steps", steps=made["steps"])
        self.assertEqual(variables_of(self.ada())["AU_DO"], "move63 hammer")
        self.assertEqual({box["name"]: box["now"] for box in self.asked("button doing of thing:hall/creature/0")["boxes"]}["day"], "own:hammer")

    def test_a_blow_of_our_own_smith_is_no_fault(self):
        self.assertNotIn("jerks", self.call("hammers slowly", "Ada"))
        self.assertIn("jerks", self.call("strikes 0: right hand above the head 0.1: right hand on the ground"))


class Library(unittest.TestCase):
    def test_it_is_sound(self):
        self.assertEqual(shelving.check("animations"), [])


if __name__ == "__main__":
    unittest.main()
