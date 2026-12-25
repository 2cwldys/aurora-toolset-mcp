"""Tests of new modules, made without the toolset."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import aurora_mcp
import background
import module_check
import newmodule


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


class OneCall(unittest.TestCase):
    """open_module(create=true) and what is said when none is open, with a pretend toolset"""
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.started = started = []

        class Pretend:
            takes_mouse, shielded, panic, fast = False, True, mock.Mock(), False
            def __init__(self, exe, module, attach=False): started.append(module)
            @staticmethod
            def _find_pid(): return 7 if started else None
            def shows_module(self, name): return bool(started) and started[-1].stem == name
            def question(self): return None
        (self.dir / "nwtoolset.exe").touch()
        for where, name, value in ((background, "BackgroundWindow", Pretend), (aurora_mcp, "DATA", self.dir / "data"), (aurora_mcp, "session", None), (aurora_mcp, "ready", lambda *_: True),
                                   (aurora_mcp, "shown", lambda text, *_: text), (aurora_mcp, "leftovers", mock.Mock()), (aurora_mcp, "Driver", self.driver),
                                   (aurora_mcp.environ, "resolve_alias", lambda _: str(self.dir)), (aurora_mcp.allowed, "opened", lambda *_, **__: None)):
            self.enterContext(mock.patch.object(where, name, value))
        self.enterContext(mock.patch.dict("os.environ", {"AURORA_TOOLSET": str(self.dir / "nwtoolset.exe")}))

    def driver(self, window, target, data):
        return mock.Mock(desktop=window, module=target, areas=lambda: [], check=module_check.ModuleCheck(target))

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
