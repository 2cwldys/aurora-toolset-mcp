"""Tests of sets of scripts: kept once, given to others with one step. None of them needs the game"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import asking  # noqa: E402
import fieldbook  # noqa: E402
import paper  # noqa: E402
import scriptsets  # noqa: E402
import test_smallgame  # noqa: E402


class Sets(unittest.TestCase):
    def setUp(self):
        self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.on = fieldbook.On({f"{name}.ncs": b"NCS V1.0" for name in ("wakes", "falls", "hears", "opens")})

    def sets(self, kind, fields, **values):
        return fieldbook.set_in(kind, fields, {name.replace("_", " "): value for name, value in values.items()}, self.on)

    def kept(self, name="Town guards"):
        guard = {}
        self.sets("creature", guard, OnSpawn="wakes", OnDeath="falls", OnSpellCastAt="hears")
        self.sets("creature", guard, Keep_Script_Set=name)
        return guard

    def test_another_one_gets_all_of_them_with_one_step(self):
        guard = self.kept()
        self.assertEqual(self.on.notes, ["Kept as the set of scripts Town guards. It can be given to others, in every module."])
        cook = {"ScriptHeartbeat": "opens", "Tag": "COOK"}
        self.sets("creature", cook, Script_Set="town guards")
        self.assertEqual({name: str(value) for name, value in cook.items() if str(value)}, {"Tag": "COOK"} | {name: str(value) for name, value in guard.items()})  # and what had hung there is gone

    def test_what_is_named_beside_a_set_counts(self):
        self.kept()
        for values in ({"OnDeath": "opens", "Script_Set": "Town guards"}, {"Script_Set": "Town guards", "OnDeath": "opens"}):
            self.assertEqual(str((self.sets("creature", one := {}, **values), one)[1]["ScriptDeath"]), "opens")
        self.sets("creature", {}, Keep_Script_Set="late", OnSpawn="wakes")  # it is kept with what is set in the same step
        self.assertEqual(scriptsets.read(scriptsets.found("late"))["OnSpawn"], "wakes")

    def test_a_door_takes_only_what_it_has_and_that_is_said(self):
        self.kept()
        self.on.notes.clear()
        door = {}
        self.sets("door", door, Script_Set="Town guards")
        self.assertEqual({name: str(value) for name, value in door.items() if str(value)}, {"OnDeath": "falls", "OnSpellCastAt": "hears"})
        self.assertEqual(self.on.notes, ["Not taken over from Town guards, for there is no such event here: OnSpawn."])

    def test_a_file_with_the_names_of_the_original_toolset_is_read_too(self):
        scriptsets.folder().mkdir(parents=True)
        (scriptsets.folder() / "from aurora.ini").write_bytes(b"[ResRefs]\r\nOnClick=opens\r\nOnSpellCast=hears\r\nOnUnlock=\r\nOnUse = wakes \r\n")
        chest, door = {}, {}
        self.sets("placeable", chest, Script_Set="from aurora")
        self.sets("door", door, Script_Set="from aurora")
        self.assertEqual((str(chest["OnUsed"]), str(chest["OnSpellCastAt"]), str(chest["OnUnlock"])), ("wakes", "hears", ""))
        self.assertEqual(str(door["OnClick"]), "opens")

    def test_wrong_ones_change_nothing_and_say_why(self):
        def refused(kind, fields, why, **values):
            before = dict(fields)
            with self.assertRaisesRegex(ValueError, why):
                self.sets(kind, fields, **values)
            self.assertEqual(fields, before)
        refused("creature", {}, "none so far", Script_Set="guards")
        refused("creature", {}, "no script hangs here", Keep_Script_Set="guards")
        guard = self.kept()
        refused("creature", {}, "There are: Town guards", Script_Set="guards")
        refused("creature", guard, "letters, digits and spaces", Keep_Script_Set="../guards")
        refused("creature", {"ScriptSpawn": "opens"}, r"Town guards already, workspace/script_sets/Town guards\.ini, and it was not written over", Keep_Script_Set="town guards")
        self.assertEqual(scriptsets.read(scriptsets.found("town guards"))["OnSpawn"], "wakes")
        self.sets("creature", guard, Keep_Script_Set=" ")
        self.assertEqual([one.stem for one in scriptsets.files()], ["Town guards"])
        self.sets("creature", guard, Keep_Script_Set="Town guards")  # the same once more is no fault: what is shown first and made afterwards comes twice

    def test_a_script_that_another_module_lacks_is_named(self):
        self.kept()
        self.on.notes.clear()
        self.on.files.pop("falls.ncs")
        self.sets("creature", {}, Script_Set="Town guards")
        self.assertEqual(self.on.notes, ["There is no script falls yet: write_script makes it"])

    def test_a_window_offers_them_as_soon_as_there_is_one(self):
        shown = lambda kind: {label: (asks.kind, now) for _, label, asks, now in fieldbook.now(kind, {}, self.on) if "Script Set" in label}
        self.assertEqual(shown("creature"), {"Script Set": ("list", None), "Keep Script Set": ("text", "")})
        self.kept()
        for kind in ("creature", "door", "placeable", "trigger", "encounter", "area", "module"):
            self.assertEqual(shown(kind), {"Script Set": ("list", ""), "Keep Script Set": ("text", "")}, kind)
        self.assertEqual(scriptsets.listed(), [("Town guards", ["Town guards", "3 scripts"])])

    def test_several_get_a_set_with_one_click_but_none_is_kept_from_several(self):
        self.kept()
        both = [asking.filled("door", {"Tag": name}, self.on) for name in ("ONE", "TWO")]
        self.assertIn("Keep Script Set", [field["label"] for field in both[0]["Scripts"]])
        labels = {field["label"]: field for field in asking.in_common(both)["Scripts"]}
        self.assertEqual(labels["Script Set"]["rows"], [["", "Choose one"], ["Town guards", "Town guards"]])
        self.assertNotIn("Keep Script Set", labels)


if __name__ == "__main__":
    unittest.main()
