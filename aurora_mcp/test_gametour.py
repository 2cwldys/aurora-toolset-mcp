"""Tests of gametour.py: a stand-in of the game (tools/pretend_game.py) loads the module, plays the script au_tour in our own world, and writes what it finds into a file as the game does"""
import contextlib
import copy
import functools
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_harness  # noqa: F401  first: it keeps the tests away from the user's own files

import aurora_mcp
import gametour
import held
import modfile
import paper
import realgame
import terrain
import test_panels
import test_smallgame
from creatures import text  # noqa: E402
from module_check import load_gff, packed, variables_of
from nwn.nwscript.comp import Compiler
from PIL import Image

HERE = Path(__file__).resolve().parent
PRETENDS = HERE.parent / "tools" / "pretend_game.py"


@functools.cache
def module():
    """The yard with Ada, her smithy and two chests, and the same place once more as a cellar where nobody lives"""
    files = dict(modfile.read(test_panels.yard()).files)
    root, kind = load_gff(files["hall.git"])
    root["Creature List"].clear()
    below, its = load_gff(files["hall.are"])
    below["Name"] = text("Wine Cellar")
    return {**files, "cellar.are": packed(below, its), "cellar.git": packed(root, kind), "cellar.gic": files["hall.gic"]}


class Planned(unittest.TestCase):
    def test_areas_are_told_by_the_name_that_people_know(self):
        """"hall: all is there" is the name of a file. And of two halls each one has to be told from the other"""
        self.assertEqual(gametour.titles(module()), {"hall": "Hall", "cellar": "Wine Cellar"})
        self.assertEqual(gametour.titles({**module(), "cellar.are": module()["hall.are"]}), {"hall": "Hall (hall)", "cellar": "Hall (cellar)"})

    def setUp(self):
        self.enterContext(paper.opened(test_panels.game()))

    def test_it_begins_where_the_module_does_and_ends_with_the_shop_and_the_talk(self):
        stops = gametour.planned(module())
        self.assertEqual([(one.area, one.act, one.called) for one in stops], [("hall", "look", "All of it"), ("hall", "look", "Ada"), ("cellar", "look", "All of it"), ("cellar", "look", "Chest"), ("hall", "shop", "The smithy"), ("hall", "talk", "Ada")])
        self.assertEqual({one.area for one in gametour.planned(module(), areas=["Cellar"])}, {"cellar"})

    def test_whoever_is_looked_at_stands_before_the_player_and_shows_their_face(self):
        import math
        stop, ada = gametour.planned(module())[1], next(iter(load_gff(module()["hall.git"])[0]["Creature List"]))
        x, y = (float(ada[f"{axis}Position"]) for axis in "XY")
        self.assertAlmostEqual(math.degrees(math.atan2(y - stop.y, x - stop.x)) % 360, stop.way, delta=1)
        self.assertGreater(math.cos(math.radians(stop.way + 180) - math.atan2(float(ada["YOrientation"]), float(ada["XOrientation"]))), 0.5)

    def test_nobody_else_stands_between_the_camera_and_whom_it_looks_at(self):
        import math
        free = gametour.planned(module())[1]
        behind = [free.x - 1.6 * math.cos(math.radians(free.way)), free.y - 1.6 * math.sin(math.radians(free.way))]  # where the camera would be
        files = module()
        root, kind = load_gff(files["hall.git"])
        people = root["Creature List"]
        ada = people[0]
        other = copy.deepcopy(ada)
        other["XPosition"], other["YPosition"], other["Tag"] = type(ada["XPosition"])(behind[0]), type(ada["YPosition"])(behind[1]), type(ada["Tag"])("BRAN")
        people.append(other)
        files["hall.git"] = packed(root, kind)
        x, y = (float(ada[f"{axis}Position"]) for axis in "XY")
        self.assertEqual(gametour.in_the_way([behind], x, y, free.x, free.y), 1)
        stop = next(one for one in gametour.planned(files) if one.tag == "ADA" and one.act == "look")
        self.assertEqual(gametour.in_the_way([behind], x, y, stop.x, stop.y), 0)
        self.assertEqual(gametour.in_the_way([(x, y), (x + 0.3, y)], x, y, free.x, free.y), 0)  # whoever stands right beside them belongs to the picture

    def test_the_copy_runs_what_the_module_did_before_and_the_module_itself_stays(self):
        files = module()
        root, kind = load_gff(files["module.ifo"])
        root["Mod_OnClientEntr"] = type(root["Mod_OnClientEntr"])("greet")
        files = {**files, "module.ifo": packed(root, kind)}
        before = dict(files)
        now = load_gff(gametour.with_stops(files, gametour.planned(files))["module.ifo"])[0]
        self.assertEqual(files, before)
        self.assertEqual((str(now["Mod_OnClientEntr"]), variables_of(now)["AU_TOUR_NEXT"]), ("au_tour", "greet"))
        self.assertTrue(variables_of(now)["AU_TOUR_1"].startswith("hall|"))


class Walked(unittest.TestCase):
    def setUp(self):
        self.enterContext(paper.opened(test_panels.game()))
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())) / "walk"
        source = self.home.parent / "nwscript.nss"
        source.write_bytes(test_smallgame.functions()["nwscript.nss"])
        self.game = [sys.executable, "-X", "utf8", str(PRETENDS), str(source)]

    def walk(self, how="well", files=None, stops=None, picture=Image.linear_gradient("L").convert("RGB"), **more):
        files = files or module()
        stops = stops or gametour.planned(files)
        with mock.patch.dict(os.environ, {"AURORA_GAME": json.dumps([*self.game, how])}), mock.patch.object(gametour, "SETTLES", 0.0), \
                mock.patch.object(gametour.Window, "found", lambda self: None), mock.patch.object(gametour.Window, "picture", lambda self: picture):
            done = gametour.walks(files, (), stops, self.home, **more)
        return done, *gametour.told(done, stops, files)

    def test_the_game_is_led_from_stop_to_stop_and_what_is_there_is_told(self):
        done, said, well = self.walk()
        self.assertEqual([(row["what"], row["stop"]) for row in done.rows], [("began", 0), ("area", 1), ("seen", 1), ("seen", 2), ("area", 3), ("seen", 3), ("seen", 4), ("seen", 5), ("seen", 6), ("over", 7)], said)
        self.assertEqual((well, done.why, sorted(done.pictures)), (True, "", [1, 2, 3, 4, 5, 6]), said)
        self.assertIn("Hall: all is there: 1 creature, 2 doors, 1 store, 2 things that only stand there.", said)
        self.assertEqual(said[-2:], ["Stop 5, Hall: The smithy opens the shop.", "Stop 6, Hall: Ada talks to the player."])
        self.assertFalse(self.home.exists())  # nothing of it is left behind

    def test_what_is_missing_in_the_game_is_wrong(self):
        files = module()
        stops = gametour.planned(files)
        stops[1] = stops[1]._replace(tag="NOBODY", called="The king")
        stops[2] = stops[2]._replace(area="attic")
        done, said, well = self.walk(stops=stops, picture=Image.new("RGB", (64, 36)))
        self.assertFalse(well)
        self.assertIn("WRONG: Stop 2, Hall: The king isn't there.", said)
        self.assertIn("WRONG: attic: the player never came there.", said)
        self.assertIn("WRONG: Stop 4: nothing can be seen on its picture.", said)

    def test_a_game_that_ends_or_stands_still_is_told_and_closed(self):
        for how, more, why in (("breaks", {}, "The game ended by itself"), ("stands", {"each": 1.5}, "After stop 1 nothing happened any more"), ("nobody", {"begins": 6}, "Nobody came into the module within 6 seconds")):
            with self.subTest(how):
                done, said, well = self.walk(how, **more)
                self.assertEqual((done.why, well), (why, False))
                self.assertIn(f"WRONG: {why}.", said)
                self.assertFalse(self.home.exists())

    def test_somebody_stops_it(self):
        done, said, well = self.walk("stands", stopped=lambda: True)
        self.assertEqual(done.why, "It was stopped")


class Asked(unittest.TestCase):
    """The tool: a question before each walk, and then what the game showed"""
    def setUp(self):
        self.enterContext(paper.opened(test_panels.game()))
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "nwscript.nss").write_bytes(test_smallgame.functions()["nwscript.nss"])
        modfile.write(folder / "millbrook_agent.mod", module())
        modfile.write(folder / "millbrook.mod", {name: data for name, data in module().items() if not name.startswith("cellar")})
        self.folder = folder
        self.enterContext(mock.patch.object(aurora_mcp, "saved_one", lambda _: folder / "millbrook_agent.mod"))
        self.enterContext(mock.patch.object(aurora_mcp, "DATA", folder / "data"))
        self.enterContext(mock.patch.object(gametour.Window, "found", lambda self: None))
        self.enterContext(mock.patch.object(gametour.Window, "picture", lambda self: Image.linear_gradient("L").convert("RGB")))
        self.enterContext(mock.patch.object(gametour, "SETTLES", 0.0))
        self.enterContext(mock.patch.dict(os.environ, {"AURORA_GAME": json.dumps([sys.executable, "-X", "utf8", str(PRETENDS), str(folder / "nwscript.nss"), "well"])}))

    def test_it_asks_first_and_then_goes_to_what_is_new(self):
        with mock.patch.dict(held.SOON, {"yes": 0.0}), mock.patch.object(gametour, "walks", wraps=gametour.walks) as walks:
            said = aurora_mcp.show_in_game("check")
            self.assertIn('NOTHING WAS STARTED YET. Ask the user this and end your turn: "Shall Neverwinter Nights start on your screen and go through a copy of millbrook_agent by itself?', said)
            walks.assert_not_called()
            said, shot = aurora_mcp.show_in_game("check")
            self.assertEqual({one.area for one in walks.call_args.args[2]}, {"cellar"})  # the hall is in their own module already
            self.assertTrue(said.startswith("ALL OF IT IS THERE: Neverwinter Nights went through a copy of millbrook_agent in "), said)
            self.assertIn("Stop 2, Wine Cellar: Chest.", said)
            self.assertGreater(len(shot.data), 1000)
            self.assertIn("NOTHING WAS STARTED YET", aurora_mcp.show_in_game("check"))  # one yes is for one walk
        self.assertFalse((self.folder / "data" / "walk").exists())

    def test_a_no_starts_nothing(self):
        with mock.patch.object(aurora_mcp, "their_word", "No"), mock.patch.object(gametour, "walks") as walks, self.assertRaisesRegex(Exception, "NOTHING WAS STARTED. The user said no"):
            aurora_mcp.show_in_game("check")
        walks.assert_not_called()


class Seen(unittest.TestCase):
    def test_all_pictures_lie_side_by_side_with_their_names(self):
        stops = [gametour.Stop("hall", 0, 0, 0, 0, called=f"Thing {n}") for n in range(9)]
        for many, size in ((1, (560, 339)), (2, (1128, 339)), (3, (1128, 686)), (9, (1696, 1033))):
            done = gametour.Walk([], {n: Image.new("RGB", (1280, 720), "#406080") for n in range(1, many + 1)}, "", 1.0)
            with self.subTest(many):
                self.assertEqual(gametour.sheet(done, stops, module()).size, size)


class Written(unittest.TestCase):
    def test_a_file_that_the_game_keeps_for_itself_is_read_as_a_copy(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.closing(sqlite3.connect(Path(folder) / "game", isolation_level=None)) as _:
            (home := Path(folder) / "home" / "database").mkdir(parents=True)
            for mode in ("wal", "delete"):
                with self.subTest(mode), contextlib.closing(sqlite3.connect(home / f"au_tour_{mode}.sqlite3", isolation_level=None)) as base:
                    base.execute(f"pragma journal_mode={mode}")
                    base.execute("pragma locking_mode=exclusive")
                    base.execute("create table seen (id integer primary key, what text)")
                    base.execute("insert into seen (what) values ('began')")
                    self.assertEqual([row["what"] for row in gametour.rows_of(home.parent)], ["began"])
                for one in home.iterdir():
                    one.unlink()

    def test_the_script_is_the_one_that_was_compiled(self):
        rows = dict(line.split() for line in (HERE / "scripts" / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        source = (HERE / "scripts" / "au_tour.nss").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(rows["au_tour"], hashlib.sha256(source).hexdigest(), "The source was changed: compile it and put its fingerprint into compiled.txt")
        try:
            real = terrain.found_file("nwscript.nss")[0]
        except ValueError:
            self.skipTest("needs the game")
        find = lambda name: real if name == "nwscript.nss" else source if name == "au_tour.nss" else None
        self.assertEqual(Compiler(find, debug_info=False).compile("au_tour.nss")[0], (HERE / "scripts" / "au_tour.ncs").read_bytes())


class Begun(unittest.TestCase):
    def test_the_folder_of_a_walk_is_another_one_than_the_users(self):
        with mock.patch.object(realgame, "program", lambda: Path("nwmain.exe")), mock.patch.object(realgame.outside, "here", lambda: False), mock.patch.dict(os.environ, {"AURORA_TRIAL": "", "AURORA_PREVIEW": "", "AURORA_GAME": ""}):
            self.assertEqual(realgame.command("au_tour", "play", Path("walk")), ["nwmain.exe", "+TestNewModule", "au_tour", "-userdirectory", "walk"])

    def test_a_trial_never_starts_the_real_game(self):
        with mock.patch.dict(os.environ, {"AURORA_TRIAL": "yes", "AURORA_GAME": ""}), self.assertRaisesRegex(ValueError, "no game is started"):
            realgame.command("au_tour", "play", Path("walk"))


if __name__ == "__main__":
    unittest.main()
