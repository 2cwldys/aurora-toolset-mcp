"""A small module made by the engine of the toolset from the first word to the file that others get: built, checked, played and handed over. On the made-up game of the tests, so neither the game nor
a toolset is needed. The workflow toolset.yml says by this that the toolset can do it, and checks.yml runs it with all other tests."""
import json
import sys
import unittest
import zipfile
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "aurora_mcp"
sys.path[:0] = [str(ENGINE), str(ENGINE / "libraries" / "campaigns")]
import aurora_mcp  # noqa: E402
import paper  # noqa: E402
import test_quests  # noqa: E402  its small game has wares to sell and the functions that the compiler asks for
import test_smallgame  # noqa: E402

GAME_OWN = ("nw_o0_death", "nw_o0_dying", "nw_o0_respawn", "nw_walk_wp", "x2_mod_def_act", "x2_mod_def_aqu", "x2_mod_def_equ", "x2_mod_def_load", "x2_mod_def_rest", "x2_mod_def_unaqu", "x2_mod_def_unequ",
            "x3_mod_def_enter", "x3_mod_def_hb")


def world():
    """With the scripts that a new module asks of the game, and the picture and the sound that somebody brings. Without them every check would rightly say that they are nowhere"""
    nothing = b"void main() {}\n"
    scripts = {f"{name}.{kind}": nothing if kind == "nss" else paper.NOT_COMPILED for name in GAME_OWN for kind in ("nss", "ncs")}
    game = test_quests.world()
    heard = next(data for name, data in game.files.items() if name.endswith(".wav"))  # any sound of the small game does, for what the life of the place plays
    return game.with_files(scripts | {f"po_hu_f_20_{size}.tga": test_smallgame.picture((120, 90, 70)) for size in "hlmst"} | {"as_pl_snoring.wav": heard})


class Made(unittest.TestCase):
    def ok(self, module, tool, /, **values):
        """What a tool answered, in words. A refusal is an error of the test by itself"""
        return "\n".join(str(one) for one in module.call(tool, **values) if isinstance(one, str))

    def test_a_small_module_is_built_checked_played_and_handed_over(self):
        with paper.opened(world()) as module:
            self.assertIn("ade and saved", self.ok(module, "new_area", name="Great Hall", tileset="tkeep", width=6, height=6, rooms="a great hall"))
            self.assertIn("ade and saved", self.ok(module, "new_area", name="Cellar", tileset="tkeep", width=4, height=4, rooms="a storeroom with barrels", inside_of="Great Hall > nw_door_normal"))
            self.ok(module, "make_person", who="Marta, a human innkeeper who says 'The cellar is full of rats.'", area="Great Hall")
            self.assertIn("The cellar is full of rats.", self.ok(module, "inspect_module", name="play: talk to Marta"))  # before she sells: the made-up game lacks what a shop's script calls
            self.ok(module, "make_shop", area="Great Hall", what="Marta sells torches and fish")
            self.ok(module, "make_quest", what="Marta has lost her ring in the cellar, for 50 gold and 100 experience", area="Great Hall")
            self.ok(module, "write_script", name="zz_hello", code='void main()\n{\n    SendMessageToPC(GetFirstPC(), "Welcome to the keep.");\n}\n')
            self.ok(module, "compile_script", name="zz_hello")
            for tool, values in (("verify_transitions", {}), ("verify_script", {"name": "zz_hello"}), ("verify_loot", {"area": "cellar"})):
                self.assertRegex(self.ok(module, tool, **values), r"\APASSED", tool)
            found = self.ok(module, "triage")
            self.assertIn("CAN IT BE OPENED? Yes", found)
            self.assertIn("WHAT STOPS IT FROM OPENING: nothing", found)
            self.assertIn("WHAT PLAYERS WOULD RUN INTO: nothing", found)
            self.assertIn("SAVED", self.ok(module, "save_module"))
            said = self.ok(module, "make_release", version="1.0", about="A keep and its cellar")
            self.assertNotIn("NOT COMPLETE", said)
            self.assertEqual(json.loads(aurora_mcp.its_ways_out())["name"], "on_paper")  # what the button "Hand over" of the window asks
            with zipfile.ZipFile(module.home / "workspace" / "releases" / "on_paper 1.0.zip") as handed:
                self.assertIn("modules/on_paper.mod", handed.namelist())
                self.assertEqual(handed.read("modules/on_paper.mod"), module.module.read_bytes())


if __name__ == "__main__":
    unittest.main()
