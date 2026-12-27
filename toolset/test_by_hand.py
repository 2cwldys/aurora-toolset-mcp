"""Somebody works in the window of the toolset: the real page in a real browser without a window, with the real engine on a module of a made-up game. So what stands on the page as done is done in the file,
on any computer and on GitHub. What goes from the page to the engine and back is tested in test_toolset.py, and what the engine says in aurora_mcp/test_panels.py."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent / "aurora_mcp"
sys.path.insert(0, str(ENGINE))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
import browser  # noqa: E402
import creatures  # noqa: E402
from module_check import load_gff, read_module  # noqa: E402

NODE = shutil.which("node")
SURE = bool(os.environ.get("AURORA_NEEDS_BROWSER"))  # on GitHub a missing browser is a fault, see .github/workflows/previewer.yml
GAME = '''
import sys
from pathlib import Path
from unittest import mock
sys.path.insert(0, sys.argv[1])
import find_game, test_panels, test_smallgame, aurora_mcp, paper, toolset
data = Path(sys.argv[2])
with paper.opened(test_smallgame.world()) as small, mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."), mock.patch.object(find_game, "is_game", lambda folder: True):
    aurora_mcp.session, aurora_mcp.DATA = None, data
    (small.home / "modules" / "yard.mod").write_bytes(test_panels.yard())
    (data / "where.txt").write_text(str(small.home / "modules"), "utf-8")
    aurora_mcp.mcp.run()
'''


@unittest.skipUnless(SURE or NODE and browser.on_windows(), "needs Node.js and a browser")
class ByHand(unittest.TestCase):
    def test_a_chest_gets_a_name_and_the_module_is_handed_over(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="by_hand_", ignore_cleanup_errors=True))).resolve()
        (folder / "engine.py").write_text(GAME, "utf-8")
        (folder / "data").mkdir()
        window = subprocess.Popen([NODE, str(HERE / "main.mjs")], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, creationflags=browser.NO_WINDOW, env=os.environ | {
            "AURORA_TRIAL": "", "TOOLSET_WINDOW": "address", "TOOLSET_DATA": str(folder / "data"), "AURORA_MOONGLOW_HOME": str(folder / "none"),
            "TOOLSET_ENGINE": json.dumps([sys.executable, "-X", "utf8", str(folder / "engine.py"), str(ENGINE), str(folder / "data")])})
        self.addCleanup(window.stdout.close)
        self.addCleanup(window.wait, 60)
        self.addCleanup(window.terminate)
        got = subprocess.run([NODE, str(HERE / "by_hand.mjs"), browser.on_windows(), str(folder), os.environ.get("AURORA_CARD_PICTURES", ""), json.loads(window.stdout.readline())["ready"]],
                             capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=400)
        self.assertEqual(got.returncode, 0, got.stderr[-3000:])
        saw = json.loads(got.stdout)
        with self.subTest("it opens with the place where players begin"):
            self.assertEqual(saw["errors"], [])
            self.assertIn("yard", saw["modules"])
            self.assertNotIn("yard_agent", saw["modules"])
            self.assertEqual(saw["begins"], {"chosen": {"key": "area:hall", "name": saw["begins"]["chosen"]["name"], "seen": True}, "steps": ["", ""], "wide": True})
        with self.subTest("a search finds it, and it stays in sight without the search"):
            self.assertEqual([(name, where) for name, where in saw["hits"] if name == "Chest" and where == "Hall"], [("Chest", "Hall")] * 2)
            self.assertEqual((saw["found"]["key"], saw["found"]["seen"]), ("thing:hall/placeable/0", True))
        with self.subTest("a change is one step, to be undone and done again"):
            self.assertEqual((saw["named"]["chosen"]["name"], saw["named"]["steps"], saw["named"]["held"]), ("The iron chest", ["Undo: Chest, Name: The iron chest (Ctrl+Z)", ""], "Name"))
            self.assertEqual((saw["undone"]["chosen"]["name"], saw["undone"]["steps"]), ("Chest", ["", "Redo: Chest, Name: The iron chest (Ctrl+Y)"]))
        with self.subTest("what is typed while something else is saved stays where it was typed"):
            self.assertEqual((saw["typing"]["chosen"]["name"], saw["typing"]["held"]), ("The oak chest", "Tag: OAK"))
            self.assertEqual(saw["again"]["name"], "The iron chest")
        with self.subTest("a line of the check leads to the thing"):
            ours, others = saw["faults"]
            self.assertRegex(ours[0], r"^This toolset finds \d+ faults?\. \d things to look at, they may be on purpose:$")  # the made-up game has none of the game's scripts
            self.assertIn("The iron chest is empty, and no script fills it | CHEST \u00b7 Hall", ours)
            self.assertRegex(others[0], r"^Moonglow isn't here\. .*tools/install_moonglow fetches it: \d+ MB")
            self.assertEqual((saw["led"]["key"], saw["led"]["seen"]), ("thing:hall/placeable/0", True))
        with self.subTest("it is in their own module after a yes, and the one of before beside it"):
            self.assertRegex(saw["hand"], r"(?s)^Hand over\nAll that you did is saved in yard_agent\.mod already\..*New Game > Other Modules > yard_agent\n.*Your yard\.mod is still as it was before\.\nNot now\nPut it into yard\.mod$")
            self.assertRegex(saw["question"], r"(?s)^Into your own yard\.mod\nShall yard\.mod get all that you made here\?.*\nNo\nYes, put it into yard\.mod$")
            self.assertRegex(saw["done"], r"(?s)^yard\.mod has it\nThe version before is yard_before_[\d_-]+\.BackupMod, beside it\..*New Game > Other Modules > yard\nGood$")
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            names = lambda file: [creatures.called(one) for one in load_gff(read_module(file)["hall.git"])[0]["Placeable List"]]
            self.assertEqual(names(modules / "yard.mod")[0], "The iron chest")
            self.assertEqual([names(file)[0] for file in modules.glob("yard_before_*.BackupMod")], ["Chest"])


if __name__ == "__main__":
    unittest.main()
