"""Tests of enacting.py: what a script does is said without the game. The small game here has the functions that its scripts call and nothing else"""
import inspect
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402,F401  it opens the shelf
import enacting  # noqa: E402
import scriptwizard  # noqa: E402
import test_smallgame  # noqa: E402
from creatures import text as in_words  # noqa: E402
from module_check import packed  # noqa: E402
from nwn import gff  # noqa: E402

try:
    from nwn.nwscript import comp
except (ImportError, OSError):
    comp = None
GAME = """#define ENGINE_NUM_STRUCTURES 1
#define ENGINE_STRUCTURE_0 effect
int TRUE = 1; int FALSE = 0;
int DURATION_TYPE_INSTANT = 0;
int VFX_IMP_HEALING_M = 82;
int ANIMATION_FIREFORGET_DRINK = 105;
int ABILITY_CHARISMA = 5;
int OBJECT_TYPE_CREATURE = 1;
"""
CALLS = """int Random(int nMaxInteger);
void DelayCommand(float fSeconds, action aActionToDelay);
void AssignCommand(object oActionSubject, action aActionToAssign);
void SpeakString(string sStringToSpeak, int nTalkVolume=0);
void ActionSpeakString(string sStringToSpeak, int nTalkVolume=0);
void ActionWait(float fSeconds);
void ActionPlayAnimation(int nAnimation, float fSpeed=1.0, float fDurationSeconds=0.0);
void ActionOpenDoor(object oDoor);
object GetPCSpeaker();
object GetObjectByTag(string sTag, int nNth=0);
int GetIsObjectValid(object oObject);
int GetGold(object oTarget=OBJECT_SELF);
void TakeGoldFromCreature(int nAmount, object oCreatureToTakeFrom, int bDestroy=FALSE);
object CreateItemOnObject(string sItemTemplate, object oTarget=OBJECT_SELF, int nStackSize=1, string sNewTag="");
int GetIsNight();
int GetAbilityScore(object oCreature, int nAbilityType, int nBaseAbilityScore=FALSE);
int GetLocalInt(object oObject, string sVarName);
void SetLocalInt(object oObject, string sVarName, int nValue);
effect EffectHeal(int nDamageToHeal);
effect EffectVisualEffect(int nVisualEffectId, int nMissEffect=FALSE);
effect EffectLinkEffects(effect eChildEffect, effect eParentEffect);
void ApplyEffectToObject(int nDurationType, effect eEffect, object oTarget, float fDuration=0.0f);
void ExecuteScript(string sScript, object oTarget);
void SetFootstepType(int nFootstepType, object oCreature=OBJECT_SELF);
void SetLocked(object oTarget, int bLocked);
int GetLocked(object oTarget);
int GetIsOpen(object oObject);
int GetPlotFlag(object oTarget=OBJECT_SELF);
"""


def gff_of(kind, **fields):
    return packed(gff.Struct(0xFFFFFFFF, **fields), kind)


def hall():
    """A module with one room and somebody in it"""
    keeper = gff.Struct(4, Tag=gff.CExoString("KEEPER"), FirstName=in_words("Hulda"), XPosition=gff.Float(5), YPosition=gff.Float(5), ZPosition=gff.Float(0))
    return {"hall.git": gff_of(b"GIT ", **{"Creature List": gff.List([keeper])}), "hall.are": gff_of(b"ARE ", Name=in_words("The hall"), Tag=gff.CExoString("HALL"))}


@unittest.skipUnless(comp, "needs the compiler")
class Played(unittest.TestCase):
    def play(self, code, answers=None, **others):
        """others: more scripts"""
        files = {**hall(), "nwscript.nss": (GAME + CALLS).encode(), "zz_potion.uti": gff_of(b"UTI ", LocalizedName=in_words("Healing draught"), Tag=gff.CExoString("DRAUGHT"))}
        for name, text in {"t": code, **others}.items():
            files[f"{name}.nss"] = text.encode()
        for name in ("t", *others):
            files[f"{name}.ncs"] = comp.Compiler(files.get, debug_info=False).compile(name)[0]
        return enacting.played("t", files, files.get, answers)

    def words(self, done):
        return [(at, words) for at, words, _ in done["lines"]]

    def test_a_seller_is_paid_and_another_answer_changes_it(self):
        code = """void main() { object oPC = GetPCSpeaker(); if (GetGold(oPC) < 50) { SpeakString("You can't pay!"); return; }
  TakeGoldFromCreature(50, oPC); CreateItemOnObject("zz_potion", oPC); SetLocalInt(OBJECT_SELF, "sold", GetLocalInt(OBJECT_SELF, "sold") + 1);
  DelayCommand(2.0, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectLinkEffects(EffectVisualEffect(VFX_IMP_HEALING_M), EffectHeal(9)), oPC)); }"""
        done = self.play(code)
        self.assertEqual(self.words(done), [(0, "The player loses 50 gold, and whoever has this script has it now"), (0, 'The player gets the item "Healing draught"'), (0, "Whoever has this script remembers sold = 1"),
                                            (2, "The player is healed by 9 hit points"), (2, "A light is seen at the player: imp healing m")])
        gold = next(one for one in done["asked"] if one["words"] == "The gold of the player")
        self.assertEqual((gold["now"], gold["kind"], done["wrong"], done["says"]), (100, "number", "", None))
        self.assertRegex(done["short"], r"^Played without the game: The player loses 50 gold.+Taken for granted: The gold of the player 100;")
        self.assertEqual(self.words(self.play(code, {gold["key"]: "20"})), [(0, "Whoever has this script says: You can't pay!")])

    def test_a_door_is_as_the_module_has_it(self):
        """The lever of a locked storeroom was said to do nothing, for the door was taken for an open one. The module says how it stands, and whoever looks can still say otherwise"""
        code = """void main() { object oDoor = GetObjectByTag("CELLAR"); if (GetLocked(oDoor) && !GetIsOpen(oDoor) && !GetPlotFlag(oDoor)) AssignCommand(oDoor, ActionOpenDoor(oDoor)); else SpeakString("It is open already."); }"""
        for locked, says in ((1, 'The door "Cellar door" opens'), (0, "Whoever has this script says: It is open already.")):
            files = {**hall(), "hall.git": gff_of(b"GIT ", **{"Door List": gff.List([gff.Struct(8, Tag=gff.CExoString("CELLAR"), LocName=in_words("Cellar door"), Locked=gff.Byte(locked), AnimationState=gff.Byte(0), Plot=gff.Byte(0))])})}
            with mock.patch.object(sys.modules[__name__], "hall", lambda files=files: files):
                done = self.play(code)
                self.assertEqual(self.words(done), [(0, says)])
                asked = next(one for one in done["asked"] if "locked" in one["words"])
                self.assertEqual((asked["words"], asked["now"], asked["usual"]), ('The door "Cellar door" is locked?', locked, locked))
                self.assertNotEqual(self.words(self.play(code, {asked["key"]: 1 - locked})), self.words(done))

    def test_a_condition_says_when_it_is_true(self):
        code = "int StartingConditional() { return GetAbilityScore(GetPCSpeaker(), ABILITY_CHARISMA) >= 14 && !GetIsNight(); }"
        done = self.play(code)
        self.assertEqual((done["says"], [one["words"] for one in done["asked"]]), (0, ["Ability score (the player, charisma)", "Is it night?"][:len(done["asked"])]))
        self.assertIn("It answers FALSE", done["short"])
        self.assertEqual(self.play(code, {done["asked"][0]["key"]: 16})["says"], 1)

    def test_things_of_the_module_are_found_by_their_tags_and_who_is_missing_is_said(self):
        done = self.play("""void main() { AssignCommand(GetObjectByTag("KEEPER"), SpeakString("Me?")); SetLocked(GetObjectByTag("NO_GATE"), FALSE); ActionOpenDoor(GetObjectByTag("NO_GATE")); }""")
        said = [words for _, words in self.words(done)]
        self.assertIn('Nothing with the tag "NO_GATE" is there', said)
        self.assertIn("Nothing happens: SetLocked is given somebody or something that isn't there", said)
        self.assertIn("Nothing happens: ActionOpenDoor is given somebody or something that isn't there", said)
        self.assertIn("Hulda says: Me?", said)

    def test_what_stands_in_line_waits_for_what_is_before_it(self):
        done = self.play('void main() { ActionSpeakString("One"); ActionPlayAnimation(ANIMATION_FIREFORGET_DRINK, 1.0, 2.0); ActionWait(1.5); ActionSpeakString("Two"); }')
        self.assertEqual([at for at, _ in self.words(done)], [0, 0, 3.5])
        self.assertIn("makes the movement: drink", self.words(done)[1][1])

    def test_one_script_runs_another_and_an_unknown_function_is_named_as_it_is(self):
        done = self.play('void main() { ExecuteScript("other", GetPCSpeaker()); ExecuteScript("nowhere", OBJECT_SELF); }', other='void main() { SpeakString("Here"); SetFootstepType(3); }')
        said = [words for _, words in self.words(done)]
        self.assertEqual(said, ["Other runs for the player", "The player says: Here", "SetFootstepType(3)", "Nowhere runs for whoever has this script", "The script \"nowhere\" isn't there, so nothing happens"])

    def test_what_never_ends_is_said_and_what_comes_much_later_is_only_named(self):
        self.assertIn("TOO MANY INSTRUCTIONS", self.play("void main() { while (TRUE) GetIsNight(); }")["wrong"])
        done = self.play('void Tick() { SpeakString("tick"); DelayCommand(6.0, Tick()); } void main() { Tick(); }')
        self.assertEqual((len(done["lines"]), done["lines"][-1][2]), (12, "note"))

    def test_nothing_in_the_module_is_changed(self):
        files = hall()
        before = dict(files)
        self.assertIn("nwscript.nss wasn't found", enacting.played("t", files, files.get)["wrong"])
        self.assertEqual(files, before)

    def test_a_spell_is_cast_at_somebody_of_the_module(self):
        """The player casts it: the save halves it, a friend is spared, and what the game's scripts remember for themselves is left out"""
        code = """void main() { object oAt = GetSpellTargetObject(); SetLocalInt(OBJECT_SELF, "X2_OWN", GetLocalInt(OBJECT_SELF, "X2_MORE")); if (!GetIsEnemy(oAt)) return;
  ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(ReflexSave(oAt, 14) ? 1 : GetCasterLevel(OBJECT_SELF)), oAt); }"""
        more = "object GetSpellTargetObject();\nint GetIsEnemy(object oTarget, object oSource=OBJECT_SELF);\nint ReflexSave(object oCreature, int nDC);\nint GetCasterLevel(object oCreature);\n"
        files = {**hall(), "nwscript.nss": (GAME + CALLS + more).encode(), "zap.nss": code.encode(),
                 "spells.2da": b"2DA V2.0\n\n   Label  Name  ImpactScript  HostileSetting  Innate\n0  Zap    ****  zap           1               2\n1  Gone   ****  ****          ****            1\n2  Lost   ****  nowhere       ****            1\n"}
        files["zap.ncs"] = comp.Compiler(files.get, debug_info=False).compile("zap")[0]
        self.assertEqual([(one.row, one.name, one.hostile, one.level) for one in enacting.spells(files.get)], [(2, "Lost", False, 1), (0, "Zap", True, 2)])
        cast = lambda answers=None, number=0: enacting.cast(number, files, files.get, answers, "hall/creature/0")  # noqa: E731
        done = cast()
        self.assertEqual((done["spell"], self.words(done), [one["words"] for one in done["asked"]]), ("Zap", [(0, "Hulda is healed by 10 hit points")],
                         ["Is Hulda an enemy of whoever casts it?", "Does Hulda make the Reflex save?", "The level of whoever casts it"]))
        key = {one["words"]: one["key"] for one in done["asked"]}
        self.assertEqual(self.words(cast({key["Does Hulda make the Reflex save?"]: 1})), [(0, "Hulda is healed by 1 hit points")])
        self.assertEqual(self.words(cast({key["Is Hulda an enemy of whoever casts it?"]: 0})), [])
        self.assertIn('script "nowhere" isn\'t there', self.words(cast(number=2))[0][1])
        self.assertIn("no spell 1", cast(number=1)["wrong"])

    def test_nearly_every_spell_of_the_game_is_played_to_its_end(self):
        from asking import found_or_none
        if not found_or_none("nwscript.nss"):
            self.skipTest("needs the game")
        first = {one.script: one for one in enacting.spells(found_or_none)}
        wrong = {name for name, one in first.items() if enacting.cast(one.row, {}, found_or_none)["wrong"]}
        self.assertEqual((wrong - {"nw_s0_grshconj"}, len(first) > 500), (set(), True))  # that one loses track of its own values in the game, too

    def test_every_function_with_an_answer_of_its_own_is_one_of_the_game(self):
        """A name with a slip in it would never be called"""
        from asking import found_or_none
        source = found_or_none("nwscript.nss")
        if not source:
            self.skipTest("needs the game")
        known = {one.name for one in enacting.language(bytes(source))[0]}
        own = {name[1:] for name in vars(enacting.World) if re.match(r"_[A-Z]", name)} | {*enacting.PLAIN, *enacting.CAST, *enacting.SPEAKS, *enacting.DICE, *enacting.ON_OFF, *enacting.USUAL}
        self.assertEqual(own - known, set())
        for one in enacting.language(bytes(source))[0]:
            if do := getattr(enacting.World, f"_{one.name}", None):
                inspect.signature(do).bind(None, None, *one.takes)  # the game has given some of them one more value with an update, and a script that is whole seemed to be broken

    def test_the_scripts_that_we_bring_along_are_played_to_their_end(self):
        from asking import found_or_none
        if not found_or_none("nwscript.nss"):
            self.skipTest("needs the game")
        files = {path.name.lower(): path.read_bytes() for path in Path(aurora_mcp.__file__).resolve().parent.rglob("*.ncs") if "agent_data" not in path.parts}
        wrong = {name: done["wrong"] for name in files if (done := enacting.played(name[:-4], files, lambda one: files.get(one) or found_or_none(one)))["wrong"]}
        self.assertEqual((wrong, len(files) > 9), ({}, True))


@unittest.skipUnless(comp, "needs the compiler")
class Chosen(unittest.TestCase):
    """Scripts that somebody has put together from the list of the script wizard do what the list says"""
    def setUp(self):  # which classes, races and skills there are is a matter of the game's tables, and GitHub has no game
        self.enterContext(mock.patch.object(scriptwizard, "lists", lambda haks: {"class": [["4", "Fighter"]], "race": [["0", "Dwarf"]], "skill": [["5", "Hide"]]}))

    def play(self, answers=None, **given):
        files = {**hall(), **test_smallgame.functions(), "zz_potion.uti": gff_of(b"UTI ", LocalizedName=in_words("Healing draught"), Tag=gff.CExoString("DRAUGHT")), "t.nss": scriptwizard.code("t", given).encode()}
        files["t.ncs"] = comp.Compiler(files.get, debug_info=False).compile("t")[0]
        done = enacting.played("t", files, files.get, answers)
        self.assertEqual(done["wrong"], "")
        return done, [words for _, words, _ in done["lines"]]

    def test_what_was_chosen_happens_from_top_to_bottom(self):
        does = [{"is": "pay", "many": 20}, {"is": "give", "file": "zz_potion", "many": 1}, {"is": "xp", "many": 50}, {"is": "say", "text": 'He said "no"'}]
        self.assertEqual(self.play(kind="does", does=does)[1], ["The player loses 20 gold", 'The player gets the item "Healing draught"', "The player gets 50 experience", 'Whoever has this script says: He said "no"'])

    def test_it_only_happens_if_the_conditions_are_true(self):
        given = {"kind": "does", "only": [{"is": "gold", "many": 50}, {"is": "night", "not": True}], "does": [{"is": "heal"}]}
        done, said = self.play(**given)
        self.assertIn("healed", said[0])
        gold = next(one["key"] for one in done["asked"] if "gold" in one["words"])
        self.assertEqual(self.play({gold: 49}, **given)[1], [])
        self.assertIn("healed", self.play({gold: 49}, **given | {"all": False})[1][0])

    def test_a_line_may_be_said_or_not(self):
        given = {"kind": "asks", "only": [{"is": "gold", "many": 100}]}
        done, _ = self.play(**given)
        self.assertEqual((done["says"], self.play({done["asked"][0]["key"]: 99}, **given)[0]["says"]), (1, 0))

    def test_what_happens_once_is_remembered(self):
        done, said = self.play(kind="does", once="player", does=[{"is": "gold", "many": 5}])
        self.assertIn("The player gets 5 gold", said)
        self.assertEqual(self.play({next(one["key"] for one in done["asked"] if "once_t" in one["words"]): 1}, kind="does", once="player", does=[{"is": "gold", "many": 5}])[1], [])


if __name__ == "__main__":
    unittest.main()
