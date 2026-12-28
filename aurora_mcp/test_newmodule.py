"""Tests of new modules, made without the toolset."""
import itertools
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from mcp.server.mcpserver.exceptions import ToolError
from nwn import gff

import aurora_mcp
import background
import editors
import module_check
import newmodule
import toolset
import paper
import test_smallgame
from module_check import load_gff


class NewModule(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_it_holds_what_the_toolset_itself_writes(self):
        files = module_check.read_module(newmodule.make(self.dir / "castle_dining_hall.mod"))
        self.assertEqual(sorted(files), ["module.ifo", "repute.fac"])
        info, kind = module_check.load_gff(files["module.ifo"])
        self.assertEqual((kind, len(info)), (b"IFO ", 56))  # 55 of the toolset, and the variable that says which version made it
        self.assertEqual(str(info["Mod_Name"]), "Castle Dining Hall")
        self.assertEqual([str(info[f"Mod_{one}"]) for one in ("OnModLoad", "OnClientEntr", "OnPlrRest", "OnSpawnBtnDn", "OnHeartbeat", "Entry_Area")],
                         ["x2_mod_def_load", "x3_mod_def_enter", "x2_mod_def_rest", "nw_o0_respawn", "", ""])
        for field, sort in (("Mod_ID", gff.VOID), ("Mod_StartYear", gff.Dword), ("Mod_DawnHour", gff.Byte), ("Mod_Entry_X", gff.Float), ("Mod_Creator_ID", gff.Int), ("Expansion_Pack", gff.Word)):
            self.assertIs(type(info[field]), sort)
        factions = module_check.load_gff(files["repute.fac"])[0]
        self.assertEqual([str(one["FactionName"]) for one in factions["FactionList"]], ["PC", "Hostile", "Commoner", "Merchant", "Defender"])
        views = {(one["FactionID1"], one["FactionID2"]): one["FactionRep"] for one in factions["RepList"]}
        self.assertEqual((len(views), views[0, 1], views[4, 1], views[4, 4], views[4, 2]), (20, 0, 0, 100, 50))  # the hostile ones attack, defenders help each other
        other = module_check.load_gff(module_check.read_module(newmodule.make(self.dir / "b.mod"))["module.ifo"])[0]
        self.assertNotEqual(info["Mod_ID"], other["Mod_ID"])

    def test_nothing_is_overwritten(self):
        for there, new in (("mine.mod", "mine.mod"), ("other_agent.mod", "other.mod")):
            (self.dir / there).write_bytes(b"the user's")
            with self.assertRaises(FileExistsError):
                newmodule.make(self.dir / new)
            self.assertEqual((self.dir / there).read_bytes(), b"the user's")
        for name in ("a?b", "x<y", " ", "a*b"):
            with self.assertRaisesRegex(ValueError, "can't be called"):
                newmodule.make(self.dir / f"{name}.mod")

    def test_names(self):
        self.assertEqual([newmodule.named(said) for said in ("The King's Hall!", "Castle Dining Hall", "??", "Über den Bergen")], ["the_kings_hall", "castle_dining_hall", "new_module", "ber_den_bergen"])
        self.assertEqual([newmodule.title(name) for name in ("the_kings_hall", "Millbrook_II", "a mill")], ["The Kings Hall", "Millbrook II", "A Mill"])


class Bare(unittest.TestCase):
    """A module that has no area yet, on paper: the toolset can't save it, so nothing may be imported into it"""
    def test_own_things_come_before_the_first_area(self):
        with paper.opened(test_smallgame.world()) as module:
            chest = {"own_chest.utp": aurora_mcp.own_files() and aurora_mcp.terrain.found_file("plc_chest1.utp")[0]}
            said = aurora_mcp.brought_in("own_things", {"own_chest.mdl": b"newmodel own_chest"}, chest)
            self.assertIn("is now one of the haks of the module", said)
            self.assertIn("own_chest.utp", aurora_mcp.own_files())
            work = aurora_mcp.jobs()
            work.imported({"own_keg.utp": chest["own_chest.utp"]}, aurora_mcp.DATA / "import")  # a blueprint alone goes the same way
            aurora_mcp.hakbox.hak_path("more").write_bytes(aurora_mcp.hakbox.hak_path("own_things").read_bytes())
            self.assertEqual((aurora_mcp.Jobs.add_haks(work, ["more"]), [*work.haks()]), (["more"], ["own_things", "more"]))  # and the list of haks
            with self.assertRaisesRegex(RuntimeError, "must have at least one area"):
                work.by_import({"own_keg.utp": b""}, None, True, None, True)  # and never through the window
            module.call("new_area", name="Hall", tileset="tkeep", rooms="a storeroom")
            self.assertTrue({"hall.are", "own_chest.utp", "own_keg.utp"} <= {*aurora_mcp.own_files()})


class AllWall(unittest.TestCase):
    def test_nothing_is_put_into_a_wall(self):
        """A new area inside is all wall until it gets rooms. Whoever made things for it found all of them in its middle, one in the other, and the answer said that nothing more was to do"""
        with paper.opened(test_smallgame.world()) as module:
            self.assertRegex(str(module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4)[0]), r"\nThere is no floor in hall yet, all of it is wall\. shape_terrain\(.* make other rooms\.\n")
            make = lambda: str(module.call("make_thing", what="two wooden stools\na stone altar", area="Hall")[0])
            stand = lambda: [(float(one["X"]), float(one["Y"])) for one in load_gff(module.files()["hall.git"])[0]["Placeable List"]]
            said = make()
            self.assertEqual((said.count("Not placed: There is no floor in hall yet, all of it is wall."), said.count("Then the same call once more"), "Placed in" in said, stand()), (1, 1, False, []))
            with self.assertRaisesRegex(ToolError, r"Nobody can stand at \(5, 5\) m or near it\. There is no floor in hall yet, .* make other rooms\.$"):
                module.call("place", area="Hall", things=[{"kind": "creature", "what": "Wolf", "x": 5, "y": 5}])
            module.call("shape_terrain", area="Hall", steps=json.loads(re.search(r'shape_terrain\("hall", (\[.*?\])\)', said)[1]))  # the call that it names is one that helps
            self.assertIn("Placed in hall and saved, nothing more to do: OK: 2 x placeable Wooden Stool", make())
            self.assertEqual(len(stand()), 3)
            self.assertGreater(min(math.dist(a, b) for a, b in itertools.combinations(stand(), 2)), 1)
            self.assertNotIn("There is no", str(module.call("new_area", name="Cellar", tileset="tkeep", width=4, height=4, rooms="an empty hall")[0]))

    def test_enemies_and_quests_say_that_there_is_only_wall(self):
        """An agent got "max() iterable argument is empty" and "list index out of range" for them, and could do nothing with either"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Village", tileset="tkeep", rooms="a hall")
            module.call("make_person", who="Marta: a woman in a dress", area="Village")
            module.call("new_area", name="Old Crypt", tileset="tkeep", width=4, height=4)
            before = dict(module.files())
            for tool, given in (("make_encounter", {"what": "three wolves", "area": "Old Crypt"}), ("make_quest", {"what": "Marta has lost her ring in the Old Crypt, for 200 gold"})):
                with self.assertRaisesRegex(ToolError, r"There is no floor in oldcrypt yet, .* make other rooms\. Then the same (?:call|quest) once more\. Nothing was changed\.", msg=tool):
                    module.call(tool, **given)
            self.assertEqual({name for name, data in module.files().items() if before.get(name) != data}, set())

    def test_players_begin_on_the_floor_that_comes_later(self):
        """The first area of a module has its start as soon as it is made: a hall without rooms has it in the wall, and there it stayed when the rooms came"""
        new, rooms = {"name": "Hall", "tileset": "tkeep", "width": 8, "height": 8}, {"area": "Hall", "steps": [{"do": "rooms", "what": "an empty hall"}]}
        ways = {"one by one": lambda module: (module.call("new_area", **new), module.call("shape_terrain", **rooms)),
                "each after a yes": lambda module: (module.call("new_area", **new), module.yes(), module.call("shape_terrain", **rooms), module.yes()),
                "both after one yes": lambda module: (module.call("new_area", **new), module.call("shape_terrain", **rooms), module.yes()),
                "in one do_steps": lambda module: (module.call("do_steps", steps=[{"tool": "new_area", **new}, {"tool": "shape_terrain", **rooms}]),)}
        spots = {}
        for way, does in ways.items():
            with paper.opened(test_smallgame.world(), looks_first="yes" in way) as module:
                said = "\n".join(map(str, does(module)))
                spots[way] = tuple(round(v, 1) for v in aurora_mcp.jobs().start_in("hall"))
                self.assertTrue(aurora_mcp.jobs().ground("hall").free(*spots[way][:2]), (way, spots[way]))
                self.assertEqual(len(re.findall(r"Players begin in Hall at [\d., ]+ now, looking \w+, for nobody could stand where they began", said)), way != "both after one yes", (way, said))  # there they never began anywhere else
        self.assertEqual(len({*spots.values()}), 1, spots)


class OneCall(unittest.TestCase):
    """open_module(create=true) and what is said when none is open, with a pretend toolset"""
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.started = started = []

        class Pretend:
            takes_mouse, shielded, panic, fast = False, True, mock.Mock(**{"pressed.is_set.return_value": False}), False
            def __init__(self, exe, module, attach=False): started.append(module)
            @staticmethod
            def _find_pid(): return 7 if started else None
            def shows_module(self, name): return bool(started) and started[-1].stem == name
            def question(self): return None
            def form(self): return {"title": "all of it is saved"}
            def close(self, keep_changes): started.clear()
        (self.dir / "nwtoolset.exe").touch()
        for where, name, value in ((background, "BackgroundWindow", Pretend), (aurora_mcp, "DATA", self.dir / "data"), (aurora_mcp, "session", None), (toolset.jobs, "ready", lambda *_: True),
                                   (aurora_mcp, "shown", lambda text, *_: text), (toolset, "Leftovers", mock.Mock()), (toolset, "Driver", self.driver),
                                   (aurora_mcp.environ, "resolve_alias", lambda _: str(self.dir)), (aurora_mcp.allowed, "opened", lambda *_, **__: None)):
            self.enterContext(mock.patch.object(where, name, value))
        self.enterContext(mock.patch.dict("os.environ", {"AURORA_TOOLSET": str(self.dir / "nwtoolset.exe"), "AURORA_TRIAL": ""}))  # as for a user, also where trials run

    def driver(self, window, target, data):
        return mock.Mock(desktop=window, module=target, areas=lambda: [], check=module_check.ModuleCheck(target), halted=False, editor=editors.EDITORS[0], log_file=data / "actions.jsonl")

    def test_a_new_module_is_made_and_opened(self):
        said = aurora_mcp.open_module("dining_hall", create=True)
        self.assertIn("Made dining_hall.mod, a new and empty module", said)
        self.assertIn("new_area", said)
        self.assertIn("It has no areas yet", said)
        self.assertEqual(self.started, [self.dir / "dining_hall.mod"])  # itself, no copy of it
        self.assertIn("made and open already", aurora_mcp.open_module("dining_hall", create=True))  # small models say things twice
        self.assertEqual(len(self.started), 1)
        self.assertTrue(newmodule.ours(self.dir / "dining_hall.mod", self.dir / "data"))
        self.assertFalse(newmodule.ours(self.dir / "mine.mod", self.dir / "data"))

    def test_a_hak_lets_go_of_its_guests_while_no_toolset_runs(self):
        """Before it starts and after it ended: a hak of the open module can't be written, see guests.py"""
        ran = []
        with mock.patch.object(aurora_mcp.guests, "let_go", lambda backups: ran.append((len(self.started), backups))):
            aurora_mcp.open_module("dining_hall", create=True)
            self.assertIn("Closed", aurora_mcp.close_toolset(True))
        self.assertEqual(ran, [(0, self.dir / "data" / "backups")] * 2)

    def test_it_is_opened_again_also_after_a_fault(self):
        """The toolset was closed so that something could be written, and that failed: the user has their module open again, and hears why"""
        drv, opened = mock.Mock(rooms={}), []
        drv.nothing_to_save.return_value, drv.desktop.ended.return_value = True, 0
        with mock.patch.object(aurora_mcp, "now", lambda: mock.Mock(opening="") if opened else drv), mock.patch.object(aurora_mcp, "open_again", opened.append), mock.patch.object(aurora_mcp, "session", mock.Mock()):
            with self.assertRaisesRegex(ValueError, "in use"):
                aurora_mcp.reopened(mock.Mock(side_effect=ValueError("my_things.hak is in use")))
        self.assertEqual(opened, [drv.module])

    def test_a_taken_name_is_told_with_a_free_one(self):
        for name in ("hall.mod", "hall_2.mod", "inn_agent.mod"):
            newmodule.make(self.dir / name) if name != "inn_agent.mod" else (self.dir / name).write_bytes(b"x")
        for name, free in (("hall", "hall_3"), ("inn", "inn_2")):
            with self.assertRaisesRegex(aurora_mcp.ToolError, f"There is a module {name} already.*'{free}'"):
                aurora_mcp.open_module(name, create=True)
        self.assertEqual(self.started, [])

    def test_no_module_open_names_the_very_calls(self):
        for name in ("mine", "old_agent"):
            (self.dir / f"{name}.mod").touch()
        with self.assertRaises(aurora_mcp.ToolError) as raised:
            aurora_mcp.new_area("Castle Dining Hall")
        said = str(raised.exception)
        self.assertIn('open_module("castle_dining_hall", create=true)', said)
        self.assertIn("there are: mine)", said)  # not the agent's own copies
        with self.assertRaisesRegex(aurora_mcp.ToolError, 'open_module\\("my_module", create=true\\)'):
            aurora_mcp.save_module()


if __name__ == "__main__":
    unittest.main()
