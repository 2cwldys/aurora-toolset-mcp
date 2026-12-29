"""Tests of the hint about OBJECT_SELF inside AssignCommand (oneself.py): it is told where it makes no sense for anybody, and nowhere else"""
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402,F401  it opens the shelf
import oneself  # noqa: E402
import paper  # noqa: E402
import test_smallgame  # noqa: E402
import tilebook  # noqa: E402

WRONG = {  # what is given to AssignCommand -> what the hint calls it
    "oPC, ActionMoveToObject(OBJECT_SELF)": "walk to themselves", "oPC, ActionMoveToObject(OBJECT_SELF, TRUE, 2.0)": "walk to themselves", "GetLastUsedBy(), ActionSit(OBJECT_SELF)": "sit on themselves",
    "oGuard, ActionAttack(OBJECT_SELF)": "attack themselves", "oTarget, ActionMoveAwayFromObject(OBJECT_SELF, TRUE)": "run away from themselves", "oPC, ActionGiveItem(oRing, OBJECT_SELF)": "give it to themselves",
    "oPC, JumpToLocation(GetLocation(OBJECT_SELF))": "jump to where they are", "oPC, ActionDoCommand(SetFacingPoint(GetPositionFromLocation(GetLocation(OBJECT_SELF))))": "turn to where they are",
    "oPC, SetFacingPoint(GetPosition(OBJECT_SELF))": "turn to where they are", "oPC, ActionStartConversation(OBJECT_SELF)": "talk to themselves", 'oPC, ActionStartConversation(OBJECT_SELF, "", TRUE)': "talk to themselves",
    "oPC, TakeGoldFromCreature(50, OBJECT_SELF)": "take the gold from themselves", "oPC, DelayCommand(2.0, JumpToObject(OBJECT_SELF))": "jump to where they are",
    "GetModule(), Respawn(GetResRef(OBJECT_SELF))": "the module is asked", "GetModule(), DelayCommand(5.0, DestroyObject(OBJECT_SELF))": "the module is asked", 'GetModule(), Opens(GetNearestObjectByTag("GATE"))': "the module is asked",
    "oWorld, Respawn(GetResRef(OBJECT_SELF))": "the module is asked"}
RIGHT = (
    "o, ClearAllActions()", "o, ActionDoCommand(SetFacing(GetFacing(oMe)))", "o, ActionDoCommand(SetFacing(DIRECTION_NORTH))", "o, SpeakString(GetName(OBJECT_SELF))", "o, ActionCastSpellAtObject(SPELL_BLESS, OBJECT_SELF)",
    "o, ApplyEffectToObject(DURATION_TYPE_INSTANT, eHeal, OBJECT_SELF)", "o, ActionOpenDoor(OBJECT_SELF)", "o, DestroyObject(OBJECT_SELF)", "o, TakeGoldFromCreature(50, OBJECT_SELF, TRUE)", 'o, ActionStartConversation(OBJECT_SELF, "wand", TRUE)',
    "OBJECT_SELF, ActionMoveToObject(OBJECT_SELF)", "o, ActionMoveToLocation(Location(GetArea(OBJECT_SELF), vThere, 0.0))", 'o, ActionMoveToObject(GetNearestObjectByTag("WELL"))', "o, ActionMoveToObject(oMe)",
    'GetModule(), SetLocalInt(OBJECT_SELF, "open", 1)', "GetModule(), Respawn(sRef, lHome)", "GetModule(), DelayCommand(5.0, DestroyObject(oMe))", 'GetModule(), Opens(GetNearestObjectByTag("GATE", oMe))',
    "GetModule(), AssignCommand(oGuard, SetFacing(GetFacing(oMe)))", 'o, SpeakString("ActionMoveToObject(OBJECT_SELF)")')
BELL = """// AssignCommand(oPC, ActionSit(OBJECT_SELF));
void main()
{
    /* the servants
       come */
    object oCook = GetObjectByTag("COOK");
    AssignCommand(oCook, ClearAllActions());
    AssignCommand(oCook, ActionMoveToObject(OBJECT_SELF));
    DelayCommand(3.0, ActionMoveToObject(OBJECT_SELF));
}
"""


def inside(command):
    return f"void main()\n{{\n    object oPC = GetPCSpeaker(); object oWorld = GetModule();\n    AssignCommand({command});\n}}"


class Hints(unittest.TestCase):
    def test_what_makes_no_sense_for_anybody_is_told(self):
        for command, words in WRONG.items():
            with self.subTest(command):
                [said] = oneself.told(inside(command))
                self.assertTrue(said.startswith(f"Line 4: AssignCommand({command})"), said)
                self.assertIn(f"OBJECT_SELF is {command.partition(',')[0]} by the time it runs, so {words if words.startswith("the module") else f"they would {words}"}", said)
                self.assertIn("object oMe = OBJECT_SELF;", said)

    def test_what_may_be_meant_is_left_alone(self):
        for command in RIGHT:
            with self.subTest(command):
                self.assertEqual(oneself.told(inside(command)), [])
        self.assertEqual(oneself.told("void main() { DelayCommand(1.0, ActionMoveToObject(OBJECT_SELF)); ActionSit(OBJECT_SELF); }"), [])  # with DelayCommand it stays the same one

    def test_remarks_are_no_code_and_the_line_is_the_right_one(self):
        [said] = oneself.told(BELL)
        self.assertTrue(said.startswith("Line 8: AssignCommand(oCook, ActionMoveToObject(OBJECT_SELF)):"), said)

    def test_the_same_again_is_one_line(self):
        [said] = oneself.told(BELL.replace("DelayCommand(3.0, ActionMoveToObject(OBJECT_SELF));", "AssignCommand(oCook, ActionSit(OBJECT_SELF));\n    AssignCommand(oCook, ActionAttack(OBJECT_SELF));"))
        self.assertIn("The same in lines 9, 10.", said)

    def test_what_stood_there_before_is_no_fault_of_who_changes_it(self):
        self.assertEqual(oneself.told("// mine now\n" + BELL, BELL), [])
        [said] = oneself.told(BELL.replace("ClearAllActions()", "ActionSit(OBJECT_SELF)"), BELL)
        self.assertTrue(said.startswith("Line 7:"), said)

    def test_what_is_no_whole_script_is_passed_over(self):
        for code in ("", "void main() { AssignCommand(oPC, ActionSit(OBJECT_SELF)", "AssignCommand", "void main() { AssignCommand(); AssignCommand(oPC); AssignCommand(oPC, ) }", '"'):
            self.assertEqual(oneself.told(code), [])

    def test_the_answers_say_it_once(self):
        with paper.opened(test_smallgame.world()) as module:
            made = "\n".join(map(str, module.call("make_script", name="bell", code=BELL)))
            self.assertEqual((made.count("OBJECT_SELF is oCook"), "COMPILED" in made), (1, True), made)
            seen = "\n".join(map(str, module.call("verify_script", name="bell")))
            self.assertTrue(seen.startswith("PASSED"), seen)
            self.assertEqual(seen.count("OBJECT_SELF is oCook"), 1)

    @unittest.skipUnless(tilebook.shipped(), "needs the installed game")
    def test_the_game_s_own_scripts_hardly_ever_hear_of_it(self):
        """Among more than 4,000 there are five, and each is a mistake: the turned undead run away from themselves"""
        game = tilebook.shipped()
        said = {name for name in game if name.endswith(".nss") and oneself.found(bytes(game[name]).decode("latin1"))}
        self.assertEqual(said, {"nw_s2_turndead.nss", "x2_am_inc.nss", "x2_plc_used_pray.nss", "x2_s2_turnplane.nss", "x3_inc_horse.nss"})


if __name__ == "__main__":
    unittest.main()
