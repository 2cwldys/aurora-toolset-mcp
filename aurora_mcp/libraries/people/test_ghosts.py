"""Tests of ghosts: who is one, that one sees through them in the game and in the preview, and what their portrait shows. The game is a small made-up one"""
import hashlib
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from nwn import gff
from nwn.nwscript.comp import Compiler

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import faces  # noqa: E402
import ghosts  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import terrain  # noqa: E402
import test_smallgame  # noqa: E402


class Ghosts(base.WithToolset):
    def test_who_is_one(self):
        who = self.society()
        for sentence, title, sub in (("a ghost of a drowned sailor", "Ghost Sailor", "Ghost"), ("Old Tom: the ghost of a miller", "Old Tom", "Ghost"), ("a ghostly guard", "Ghost Guard", "Ghost"), ("a guard who fears ghosts", "Guard", None)):
            one = who(sentence)
            self.assertEqual((one.title, one.values.get("Subrace")), (title, sub), sentence)
            self.assertEqual(any("sees through" in line for line in one.told), sub == "Ghost", sentence)
        self.assertEqual(who("a ghost of a drowned sailor").unused, ["drowned"])  # what nobody will see is said
        self.assertEqual(who("the ghost of a dead queen").unused, [])

    def test_the_portrait_is_of_a_ghost_or_that_is_said(self):
        who, there = self.society(), {name: n for n, name in enumerate(("hu_m_01_", "hu_f_20_", "drowghost_"))}
        with mock.patch.object(faces, "portraits", lambda haks=(): there):
            for sentence, picture, alive in (("a ghost of a miller", "drowghost_", False), ("the ghost of a queen", "hu_f_20_", True), ("a ghost of a miller with a red beard", "hu_m_01_", True), ("a miller", "hu_m_01_", False)):
                one = who(sentence)
                self.assertEqual((one.values["Portrait"], any("somebody alive" in line for line in one.told)), (picture, alive), sentence)

    def test_the_script_stands_in_front_of_the_one_before(self):
        one = gff.Struct(0, Subrace=gff.CExoString("Ghost"), ScriptSpawn=gff.ResRef("my_spawn"))
        self.assertEqual((ghosts.clear(one), ghosts.needed(one)), (False, {}))
        for _ in range(2):  # and only once
            ghosts.give(one)
            self.assertEqual((module_check.scripts_of(one, "ScriptSpawn"), sorted(ghosts.needed(one))), (["au_ghost", "my_spawn"], ["au_ghost.ncs", "au_ghost.nss"]))
        one["Subrace"] = gff.CExoString("")  # somebody brought them back to life in the toolset
        ghosts.give(one)
        self.assertEqual((str(one["ScriptSpawn"]), module_check.variables_of(one)), ("my_spawn", {}))

    def test_one_sees_through_them_in_the_game_and_in_the_preview(self):
        """A ghost was a blue man, as solid as everybody else, for no field of a creature lets one see through it"""
        with mock.patch.dict(os.environ), paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            shown = [piece.thing.get("clear", False) for who in ("a ghost of a cook", "a cook") for piece in aurora_mcp.seen_people(who, "", "my_things")[0]]
            self.assertNotIn("au_ghost.ncs", aurora_mcp.own_files())
            module.call("make_person", who="a ghost of a cook\na guard", area="Hall")
            files = aurora_mcp.own_files()
            stand = {str(one["TemplateResRef"]): str(one.get("ScriptSpawn") or "") for one in module_check.load_gff(files["hall.git"])[0]["Creature List"]}
        self.assertEqual((shown, stand["ghost_cook"], stand["guard"] == "au_ghost"), ([True, False], "au_ghost", False))
        self.assertTrue(files["au_ghost.ncs"].startswith(b"NCS V1.0") and b"VFX_DUR_GHOST_TRANSPARENT" in files["au_ghost.nss"])

    def test_the_script_was_compiled_as_it_is(self):
        source = ghosts.needed({"ScriptSpawn": "au_ghost"})
        self.assertEqual((ghosts.SCRIPTS / "compiled.txt").read_text("utf-8").split()[-1], hashlib.sha256(source["au_ghost.nss"]).hexdigest(), "The source was changed: compile it, and put its fingerprint into compiled.txt")
        self.assertIn(f'"{ghosts.KEEPS}"', source["au_ghost.nss"].decode())
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        find = {"nwscript.nss": nwscript, "au_ghost.nss": source["au_ghost.nss"]}.get
        self.assertEqual(Compiler(find, debug_info=False).compile("au_ghost.nss")[0], source["au_ghost.ncs"])


if __name__ == "__main__":
    unittest.main()
