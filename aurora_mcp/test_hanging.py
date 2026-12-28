"""Scripts at the events of what stands in an area, and its variables, set in one step. Played on paper in the made-up game, so it runs everywhere."""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: F401  first: it keeps the tests away from the user's own files
import test_smallgame
from mcp.server.mcpserver.exceptions import ToolError
from nwn import gff
from test_guests import hall

import aurora_mcp
import hanging
import module_check
import paper
import plans
from module_check import load_gff, variables_of

GUIDE = Path(__file__).with_name("guides") / "events.md"


def words_of(said):
    return said if isinstance(said, str) else "\n".join(map(str, said))


def chest(module, *spots):
    module.call("place", area="Hall", things=[{"kind": "placeable", "what": "Keep Chest", "x": x, "y": 15, "tag": "LID"} for x in spots])


class Words(unittest.TestCase):
    def test_a_label_leads_to_the_field_of_the_file_that_the_guide_names(self):
        text, seen = GUIDE.read_text("utf-8"), 0
        creatures = {event: field for event, field in re.findall(r"^\| (On\w+) \| (Script\w+) \| nw_c2", text, re.M)}
        self.assertEqual(hanging.EVENTS["creature"], creatures)
        for names, kinds, fields in re.findall(r"^\| (On[\w() /]+?) ((?:[DP] ?)+)\| ([\w /]+?) \|", text, re.M):  # OnLock / OnUnlock D P | OnLock / OnUnlock
            for name, field in zip(names.replace("(d)", "").split(" / "), fields.split(" / ")):
                for kind in kinds.split():
                    self.assertEqual(hanging.EVENTS[{"D": "door", "P": "placeable"}[kind]][name], field)
                    seen += 1
        for kind, names, fields in re.findall(r"^\| (?:Transition )?(Trigger|trigger|Trap|Encounter|Store) (On[\w /]+?) \| ([\w /]+?)(?: \([^|]*)? \|", text, re.M):
            for name, field in zip(names.split(" / "), fields.split(" / ")):
                self.assertEqual(hanging.EVENTS[{"Trap": "trigger"}.get(kind, kind.lower())][name], field)
                seen += 1
        self.assertEqual(seen, sum(len(events) for kind, events in hanging.EVENTS.items() if kind != "creature"))

    def test_variables_keep_their_kind(self):
        said = {"Variable Count": "3", "variable: Speed": 1.5, "VARIABLE Where To": " WP_CELLAR ", "Variable Room": "'12'", "Variable Open": True, "Variables": 'Says = "Hello, you", Lit = true; Deep = -2\nOld ='}
        fields, variables, left = hanging.taken("placeable", {**said, "Variable Gone": "", "Name": "Lid"})
        self.assertEqual((fields, left), ({}, {"Name": "Lid"}))
        self.assertEqual({name: (type(value), value) for name, value in variables.items()}, {
            "Count": (int, 3), "Speed": (float, 1.5), "Where To": (str, "WP_CELLAR"), "Room": (str, "12"), "Open": (int, 1), "Says": (str, "Hello, you"), "Lit": (int, 1), "Deep": (int, -2), "Old": (type(None), None), "Gone": (type(None), None)})
        self.assertEqual(hanging.taken("area", {"Variables": '{"A": 1, "B": "x"}'})[1], {"A": 1, "B": "x"})
        self.assertEqual(hanging.taken("door", {"Variable A": "none", "Variables": "nDoor = none, sSays = 'none', Old = Nothing, sWho = None"})[1], {"A": None, "nDoor": None, "sSays": "none", "Old": None, "sWho": None})
        self.assertEqual(hanging.taken("door", {"Variable fHigh": 2, "Variables": "fDeep = 3, sCode = 12, sRoom = '12'"})[1], {"fHigh": 2.0, "fDeep": 3.0, "sCode": 12, "sRoom": "12"})
        self.assertEqual(hanging.meant("99999999999"), "99999999999")  # no number of the game is so large
        for wrong in ("WP_CELLAR", "A = 1, what", ""):
            with self.assertRaisesRegex(ValueError, "say nothing to me.*Nothing was changed"):
                hanging.taken("placeable", {"Variables": wrong})

    def test_both_names_of_an_event_are_known_and_what_can_be_used_is_not_static(self):
        fields, _, left = hanging.taken("placeable", {"OnClosed": "A_Lid.nss", "on used": "sit", "Usable": "yes", "OnEnter": "x"})
        self.assertEqual((fields, left), ({"OnClosed": "a_lid", "OnUsed": "sit", "Useable": 1, "Static": 0}, {"OnEnter": "x"}))
        self.assertEqual(hanging.taken("creature", {"OnSpawn": "x", "Useable": True})[::2], ({"ScriptSpawn": "x"}, {"Useable": True}))
        self.assertEqual(hanging.taken("placeable", {"Useable": False})[0], {"Useable": 0})
        self.assertEqual(hanging.taken("waypoint", {"OnUsed": "x"})[2], {"OnUsed": "x"})


class Played(unittest.TestCase):
    def test_a_script_is_hung_up_with_what_it_needs_and_a_preview_knows_it(self):
        lid = {"OnUsed": "my_lid", "Useable": True, "Variable Destination": "WP_CELLAR", "Variables": "Count = 3"}
        for shown_only in (True, False):
            with self.subTest(shown_only=shown_only), paper.opened(test_smallgame.world().with_files({"my_lid.ncs": b"NCS V1.0"}), looks_first=True) as module:
                module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
                if not shown_only:
                    module.yes()
                chest(module, 5)
                said = words_of(module.call("set_properties", what="Hall > LID", values=lid))
                self.assertNotIn("nothing to see, it is done after the yes", said)
                self.assertNotIn("LOOK", said)
                self.assertRegex(said, "Variable Destination WP_CELLAR" if shown_only else r"variable Destination = WP_CELLAR \(text\)")
                if shown_only:
                    self.assertNotIn("hall.git", module.files())  # nothing is made yet
                    module.yes()
                made = next(one for one in load_gff(module.files()["hall.git"])[0]["Placeable List"] if one["Tag"] == "LID")
                self.assertEqual((made["OnUsed"], made["Useable"], made["Static"], variables_of(made)), ("my_lid", 1, 0, {"Destination": "WP_CELLAR", "Count": 3}))

    def test_a_wrong_name_of_a_setting_is_refused_before_the_yes(self):
        """It was taken as something that no picture shows, and after the yes it stopped all that was to come behind it"""
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            chest(module, 5)
            steps = len(aurora_mcp.wish.steps)
            with self.assertRaisesRegex(Exception, "No setting called 'Lokced'. Nothing was changed"):
                module.call("set_properties", what="Hall > LID", values={"Lokced": True})
            self.assertEqual(len(aurora_mcp.wish.steps), steps)
            self.assertIn("it is done after the yes", words_of(module.call("set_properties", what="Hall > LID", values={"Locked": True})))
            with self.assertRaisesRegex(Exception, "No setting called 'Lokced'. Nothing was changed"):  # nor does a blueprint of which nothing is to be seen
                module.call("edit_blueprint", name="nw_door_normal", copy_of="nw_door_normal", kind="door", values={"Lokced": True})
            self.assertEqual(len(aurora_mcp.wish.steps), steps + 1)
            for n, wishes in enumerate(({"Locked": True}, {"Variables": "Realm = North"}, {"OnOpen": "my_door"}, {"Tag": "GATE"})):
                self.assertNotIn("No setting", words_of(module.call("edit_blueprint", name=f"my_gate_{n}", copy_of="nw_door_normal", kind="door", values=wishes)))
        for names in (["Fortitude Bonus", "Natural AC", "Name", "Template", "Strength", "Category", "Spells", "Special Abilities"], []):
            plans.has_them("creature", names)
        with self.assertRaisesRegex(ValueError, "No setting called 'Strenght'"):
            plans.has_them("creature", ["Strength", "Strenght"])

    def test_a_script_that_nobody_has_is_told(self):
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            hall(module)
            chest(module, 5)
            self.assertIn("there is no compiled script called my_lidd in the module, its haks or the game", words_of(module.call("set_properties", what="Hall > LID", values={"OnOpen": "my_lidd"})))

    def test_the_module_has_variables_too(self):
        for looks_first in (True, False):
            with self.subTest(looks_first=looks_first), paper.opened(test_smallgame.world(), looks_first=looks_first) as module:
                hall(module)
                said = words_of(module.call("set_properties", what="module", values={"Variable Realm": "North", "Variables": "Year = 1372"}))
                self.assertIn("variable Realm = North (text)", said)
                if looks_first:
                    module.yes()
                there = variables_of(load_gff(module.files()["module.ifo"])[0])
                self.assertEqual((there.pop("Realm"), there.pop("Year"), [*there]), ("North", 1372, ["aurora_mcp"]))  # who made it stays in there


class InTheOpenModule(unittest.TestCase):
    """What Jobs does with the toolset open: only the plan is a real one here, and the windows are written down"""
    def setUp(self):
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            hall(module)
            chest(module, 5, 8)
            module.yes()
            files = module.files()
        self.work, self.windows, self.brought = plans.Plan(files), [], []
        self.work.drv.windows, self.work.dyes = True, None
        self.work.plan, self.work.brought = lambda: self.work, lambda plan: self.brought.append(1) or []
        self.work.find_object = lambda area, tag: ([area, tag], None)
        self.work.edit = lambda path, values, **_: self.windows.append(values) or [*values]
        self.work.as_wanted = self.work.saved = lambda *_: None
        self.work.drv.show_area = lambda area: None

    def lids(self):
        root = load_gff(self.work.drv.check.files()["hall.git"])[0]
        return [(str(one["OnUsed"]), variables_of(one)) for one in root["Placeable List"] if one["Tag"] == "LID"]

    def test_with_variables_all_that_hangs_on_it_is_written_and_no_window_opens(self):
        said = self.work.properties("Hall > LID at 8, 15", {"OnUsed": "my_lid", "Useable": True, "Variable Count": 3})
        self.assertEqual((self.lids(), self.windows, len(self.brought)), ([("", {}), ("my_lid", {"Count": 3})], [], 1))
        self.assertEqual(said, ["OnUsed = my_lid", "Useable = 1", "Static = 0", "variable Count = 3 (whole number)"])
        self.assertIn("no compiled script called my_lid", self.work.notes[0])
        self.assertIn("variable sCode = 3 (whole number)", self.work.properties("Hall > LID at 8, 15", {"Variables": "sCode = 3, sRoom = '3', sGone = none"}))
        self.assertEqual((self.work.notes[-1], self.lids()[1][1]), ("LOOK: sCode begins with s as texts do, and holds a number now. In quotes it is a text: sCode = '3'", {"Count": 3, "sCode": 3, "sRoom": "3"}))
        self.work.properties("Hall > LID at 8, 15", {"Variables": "sCode = none, sRoom = none"})
        self.assertIn("OnUsed = other (was my_lid)", self.work.properties("Hall > LID at 8, 15", {"OnUsed": "other", "Variables": "Count = "}))
        self.assertEqual(self.lids()[1], ("other", {}))

    def test_what_its_window_knows_goes_there_as_before(self):
        self.work.properties("Hall > LID at 8, 15", {"OnUsed": "my_lid", "Name": "Lid"})
        self.assertEqual((self.lids(), self.windows, self.brought), ([("", {}), ("", {})], [{"OnUsed": "my_lid", "Name": "Lid"}], []))
        self.work.properties("Hall > LID at 8, 15", {"OnUsed": "my_lid", "Name": "Lid", "Variable A": "x"})
        self.assertEqual((self.lids()[1], self.windows[1:], len(self.brought)), (("my_lid", {"A": "x"}), [{"Name": "Lid"}], 1))

    def test_those_of_the_module_go_in_while_it_is_closed(self):
        """The toolset holds the settings of the module in its memory, and would write its own over them"""
        went, self.work.fill = [], lambda values, save=False: self.windows.append(values) or [*values]
        self.work.while_closed, self.work.window_of = went.append, lambda what: None
        self.assertEqual(self.work.properties("module", {"Variable Year": 1372}), ["variable Year = 1372 (whole number)"])
        self.assertEqual([[*files] for files in went], [["module.ifo"]])
        self.assertEqual(variables_of(load_gff(went[0]["module.ifo"])[0])["Year"], 1372)
        self.assertEqual(self.windows, [])
        self.assertEqual((self.work.properties("module", {"Name": "Vale", "Variable Year": 1}), self.windows, len(went)), (["Name"], [{"Name": "Vale"}], 2))

    def test_where_a_script_of_ours_runs_the_one_before_it_no_window_writes_over_it(self):
        plan = self.work
        root, form = load_gff(plan.drv.check.files()["hall.git"])
        lid = [one for one in root["Placeable List"] if one["Tag"] == "LID"][1]
        with mock.patch.object(module_check, "CHAINS", [{"au_first": "AU_FIRST_NEXT"}]):
            module_check.in_front(lid, "OnUsed", "au_first")
            plan.kept("hall.git", root, form)
            said = plan.properties("Hall > LID at 8, 15", {"OnUsed": "my_lid"})
        self.assertEqual((said, self.windows, self.lids()[1]), (["OnUsed = my_lid. au_first stays at OnUsed and runs my_lid first"], [], ("au_first", {"AU_FIRST_NEXT": "my_lid"})))

    def test_an_area_has_variables_too(self):
        self.assertEqual(self.work.properties("Hall", {"Variables": "Table = 2"}), ["variable Table = 2 (whole number)"])
        self.assertEqual(variables_of(load_gff(self.work.drv.check.files()["hall.git"])[0]), {"Table": 2})


if __name__ == "__main__":
    unittest.main()
