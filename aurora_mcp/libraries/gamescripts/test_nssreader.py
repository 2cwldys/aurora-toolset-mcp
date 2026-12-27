"""Tests of how a script is read (nssreader.py) and said in plain words (gamerules.py). All scripts here are made up: no line of the game's own stands in this repository"""
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import gamerules  # noqa: E402
import nssreader  # noqa: E402

INCLUDES = {"zz_inc": 'void Wake(object oWho) { ForceRest(oWho); }\nint Has(object oWho, string sTag, int nMany = 1) { return GetIsObjectValid(GetItemPossessedBy(oWho, sTag)); }',
            "zz_round": '#include "zz_round"\nvoid Round(int n) { Round(n + 1); }'}
ENTERS = "object oPC = GetEnteringObject();"
# code | where the makers hung it | what it does | where | event | what it needs
DOES = (
    ("void main() { object oDoor = GetNearestObject(OBJECT_TYPE_DOOR); AssignCommand(oDoor, ActionOpenDoor(oDoor)); }", ("thing", "OnUsed"), "opens the nearest door", "thing", "OnUsed", ""),
    ('void main() { AssignCommand(GetLastUsedBy(), ActionJumpToObject(GetWaypointByTag("WP_" + GetLocalString(OBJECT_SELF, "Destination")))); }', None,
     "whoever uses it jumps to the waypoint WP_ + its variable Destination", "thing", "OnUsed", "the variable Destination (text) on it; a waypoint with the tag WP_ + its variable Destination"),
    ('void main() { object oGate = GetObjectByTag(GetLocalString(OBJECT_SELF, "Gate")); AssignCommand(oGate, ActionOpenDoor(oGate)); }', ("thing", "OnUsed"),
     "opens the thing whose tag stands in its variable Gate", "thing", "OnUsed", "the variable Gate (text) on it; something whose tag stands in its variable Gate"),
    ('void main() { object oPC = GetPCSpeaker(); if (GetGold(oPC) >= 50) { TakeGoldFromCreature(50, oPC, TRUE); CreateItemOnObject("zz_ticket", oPC); } }', None,
     "takes 50 gold from the player; gives the player the item zz_ticket, when the player has at least 50 gold", "talk", "do", ""),
    ('void main() { OpenStore(GetObjectByTag("SMITH_STORE"), GetPCSpeaker()); }', None, "opens the store with the tag SMITH_STORE for the player", "talk", "do", "something with the tag SMITH_STORE"),
    ("void main() { object o = GetFirstObjectInShape(SHAPE_SPHERE, 2.0, GetLocation(OBJECT_SELF)); while (GetIsObjectValid(o)) { ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage(d6(), DAMAGE_TYPE_FIRE), o); "
     "o = GetNextObjectInShape(SHAPE_SPHERE, 2.0, GetLocation(OBJECT_SELF)); } }", ("thing", "OnHeartbeat"), "hurts everyone near it with fire", "thing", "OnHeartbeat", ""),
    (f'void main() {{ {ENTERS} if (GetIsPC(oPC) && !GetLocalInt(OBJECT_SELF, "Done")) {{ SetLocalInt(OBJECT_SELF, "Done", 1); GiveXPToCreature(oPC, 100); }} }}', None,
     "gives whoever comes in 100 experience, when whoever comes in is a player, only once", "trigger", "OnEnter", ""),
    (f'void main() {{ {ENTERS} if (GetLocalInt(oPC, "Seen") == 0) {{ SetLocalInt(oPC, "Seen", TRUE); FloatingTextStringOnCreature("It is cold.", oPC); }} }}', None,
     "a text floats over whoever comes in, only once for whoever comes in", "trigger", "OnEnter", ""),
    ("void main() { DelayCommand(60.0, SetLocked(OBJECT_SELF, TRUE)); }", ("thing", "OnClose"), "locks it after 1 minute", "thing", "OnClose", ""),
    ("void main() { DelayCommand(1800.0, DelayCommand(5400.0, ActionLockObject(OBJECT_SELF))); }", ("thing", "OnClose"), "locks it after 2 hours", "thing", "OnClose", ""),
    ("void main() { DelayCommand(0.5, SetLocked(OBJECT_SELF, FALSE)); }", ("thing", "OnUsed"), "unlocks it", "thing", "OnUsed", ""),
    ('void main() { if (GetTimeHour() > 20 || GetTimeHour() < 6) ActionMoveToObject(GetWaypointByTag("HOME")); }', ("creature", "OnHeartbeat"),
     "it walks to the waypoint HOME, when the hour is at least 21 or less than 6", "creature", "OnHeartbeat", "a waypoint with the tag HOME"),
    ('void main() { DestroyObject(GetItemPossessedBy(GetPCSpeaker(), "OLD_LETTER")); }', None, "takes the item OLD_LETTER from the player", "talk", "do", "the item with the tag OLD_LETTER"),
)
ASKS = (
    ("GetIsObjectValid(GetItemPossessedBy(GetPCSpeaker(), \"SILVER_KEY\"))", "true when the player has the item SILVER_KEY"),
    ("GetItemPossessedBy(GetPCSpeaker(), \"SILVER_KEY\") == OBJECT_INVALID", "true unless the player has the item SILVER_KEY"),
    ("GetAbilityScore(GetPCSpeaker(), ABILITY_CHARISMA) > 14", "true when the player has charisma at least 15"),
    ("GetLevelByClass(CLASS_TYPE_CLERIC, GetPCSpeaker()) > 0 || GetLevelByClass(CLASS_TYPE_PALADIN, GetPCSpeaker()) > 0", "true when the player is a cleric or paladin"),
    ("GetRacialType(GetPCSpeaker()) == RACIAL_TYPE_DWARF", "true when the player is a dwarf"),
    ("GetIsNight()", "true when it is night"),
    ("GetGold(GetPCSpeaker()) >= 100", "true when the player has at least 100 gold"),
)


def walked(code):
    return gamerules.walked(nssreader.Source(code), lambda name: nssreader.Source(INCLUDES[name]) if name in INCLUDES else None)


def told(code, hung=None):
    return gamerules.told(*walked(code), [hung] if hung else [])


class Reads(unittest.TestCase):
    def test_what_a_script_does_is_said_in_plain_words(self):
        for code, hung, does, where, event, needs in DOES:
            with self.subTest(does):
                said = told(code, hung)
                self.assertEqual((said.does, said.where, said.event, said.needs, said.asks), (does, where, event, needs, False))

    def test_a_question_of_a_talk_is_said_whichever_way_it_is_written(self):
        for question, does in ASKS:
            for code in (f"return {question};", f"if ({question}) return TRUE; return FALSE;", f"int bYes = FALSE; if ({question}) {{ bYes = TRUE; }} return bYes;", f"if (!({question})) return FALSE; return TRUE;"):
                with self.subTest(f"{does}: {code[:24]}"):
                    said = told(f"int StartingConditional() {{ {code} }}")
                    self.assertEqual((said.does, said.where, said.event, said.asks), (does, "talk", "if", True))

    def test_small_functions_and_includes_are_looked_into(self):
        said = told('#include "zz_inc"\nvoid Later(object oWho) { Wake(oWho); }\nvoid main() { Later(GetPCSpeaker()); }')
        self.assertEqual((said.does, said.where, said.event), ("the player is rested at once", "talk", "do"))
        self.assertEqual(told('#include "zz_inc"\nint StartingConditional() { return Has(GetPCSpeaker(), "RING"); }').does, "true when the player has the item RING")

    def test_what_makes_no_sense_takes_nobody_with_it(self):
        self.assertIsNone(walked(INCLUDES["zz_inc"]))  # an include has nothing to run
        for code in ("void main() { }", "void main() { this is no script {{{ ", 'void main() { SpeakString("open', '#include "zz_round"\nvoid main() { Round(1); }', '#include "not_there"\nvoid main() { Foreign(); }',
                     "void main() { while (TRUE) { } }", "/* void main() { ActionRest(); } */ void main() { // ActionRest();\n }"):
            with self.subTest(code):
                self.assertNotIn("sleeps", told(code).does)

    def test_the_name_of_a_script_tells_where_it_hangs_and_for_whom_it_was_made(self):
        self.assertEqual([gamerules.by_name(name) for name in ("nw_c2_bat9", "nw_c2_vampire7", "x0_c2_dth_loot", "zz_door")], [("creature", "OnSpawn"), ("creature", "OnDeath"), ("creature", "OnDeath"), ("", "")])
        self.assertEqual([gamerules.owner(name) for name in ("nw_ch_join", "nw_d1_j_innkeep1", "x2_hen_talk", "zz_door")], ["henchman", "wizard", "story", ""])


if __name__ == "__main__":
    unittest.main()
