"""Tests of the fights while somebody plays (fought.py): nobody throws dice, and all that hangs at a fight happens. The hall of test_playthrough.py, with a wolf in it"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff

import test_playthrough as hall  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import playsteps  # noqa: E402
import playthrough  # noqa: E402
from test_enacting import CALLS, GAME, comp, gff_of  # noqa: E402
from test_playsteps import text  # noqa: E402
from test_talking import line, to  # noqa: E402

MORE = """object GetLastKiller();
object GetLastPlayerDied();
object GetLastAttacker(object oAttackee=OBJECT_SELF);
int GetIsDead(object oCreature, int bIgnoreDying=FALSE);
int GetCurrentHitPoints(object oObject=OBJECT_SELF);
void ChangeToStandardFaction(object oCreatureToChange, int nStandardFaction);
effect EffectDeath(int nSpectacularDeath=FALSE, int nDisplayFeedback=TRUE);
effect EffectDamage(int nDamageAmount, int nDamageType=8, int nDamagePower=0);
effect EffectResurrection();
event EventUserDefined(int nUserDefinedEventNumber);
void SignalEvent(object oObject, event evToRun);
int GetUserDefinedEventNumber();
void SetDroppableFlag(object oItem, int bDroppable);
void DestroyObject(object oDestroy, float fDelay=0.0);
object GetLastOpenedBy();
object GetArea(object oTarget);
object GetModule();
void AddHenchman(object oMaster, object oHenchman=OBJECT_SELF);
void RemoveHenchman(object oMaster, object oHenchman=OBJECT_SELF);
object GetMaster(object oAssociate=OBJECT_SELF);
object GetNearestObjectByTag(string sTag, object oTarget=OBJECT_SELF, int nNth=1);
int GetHitDice(object oCreature);
string IntToString(int nInteger);
void SetPlotFlag(object oTarget, int nPlotFlag);
int GetCurrentlyRunningEvent(int bInheritParent=TRUE);
location GetStartingLocation();
void JumpToLocation(location lLocation);
string GetObjectUUID(object oObject);
void SetLocalString(object oObject, string sVarName, string sValue);
void SetIsDestroyable(int bDestroyable, int bRaiseable=TRUE, int bSelectableWhenDead=FALSE);
"""

EVENTS = "int EVENT_SCRIPT_CREATURE_ON_DEATH = 5010;\nint EVENT_SCRIPT_TRIGGER_ON_OBJECT_ENTER = 7001;\n"  # the compiler wants them before the functions
SCRIPTS = {
    "slain": 'void main() { AddJournalQuestEntry("mill", 2, GetLastKiller()); SpeakString("Aooo"); }',
    "yields": 'void main() { if (GetCurrentHitPoints() < 5) { ChangeToStandardFaction(OBJECT_SELF, 1); SpeakString("Mercy!"); } }',
    "kills": 'void main() { ApplyEffectToObject(0, EffectDeath(), GetObjectByTag("WOLF")); }',
    "hurts": 'void main() { ApplyEffectToObject(0, EffectDamage(3), GetObjectByTag("WOLF")); }',
    "asks": 'void main() { SetLocalInt(GetEnteringObject(), "there", GetIsObjectValid(GetObjectByTag("WOLF"))); }',
    "remains": 'void main() { SetIsDestroyable(FALSE); }',
    "all": """void main() { int n = GetCurrentlyRunningEvent();
        SpeakString(n == EVENT_SCRIPT_CREATURE_ON_DEATH ? "a death" : n == EVENT_SCRIPT_TRIGGER_ON_OBJECT_ENTER ? "a step" : "something else"); if (GetIsObjectValid(GetPCSpeaker()) || GetScriptParam("words") != "") SpeakString("somebody talks");
        ExecuteScript("nw_c2_default7", OBJECT_SELF); SpeakString("NW_I_AM_DEAD", 4); }""",
    "waits": 'void Looks(object oPC) { if (GetIsDead(oPC)) DelayCommand(6.0, Looks(oPC)); } void main() { object oPC = GetLastPlayerDied(); SetLocalString(oPC, "who", GetObjectUUID(oPC)); Looks(oPC); }',
    "begins_anew": 'void main() { location lStart = GetStartingLocation(); object oPC = GetLastPlayerDied(); ApplyEffectToObject(0, EffectResurrection(), oPC); AssignCommand(oPC, JumpToLocation(lStart)); }',
    "died": 'void main() { SetLocalInt(GetLastPlayerDied(), "deaths", 1); }',
    "strikes_dead": 'void main() { ApplyEffectToObject(0, EffectDeath(), GetEnteringObject()); }',
    "wounds": 'void main() { ApplyEffectToObject(0, EffectDamage(6), GetEnteringObject()); }',
    "falls_dead": 'void main() { ApplyEffectToObject(0, EffectDeath(), OBJECT_SELF); }',
    "vanishes": 'void main() { DestroyObject(OBJECT_SELF); }',
    "heals": 'void main() { ApplyEffectToObject(0, EffectHeal(20), GetObjectByTag("")); ApplyEffectToObject(0, EffectHeal(20), GetLastPlayerDied()); }',
    "wakes": 'void main() { ApplyEffectToObject(0, EffectResurrection(), GetObjectByTag("WOLF")); }',
    "clings": 'void main() { SetDroppableFlag(CreateItemOnObject("zz_potion"), FALSE); }',
    "tells": 'void main() { SignalEvent(OBJECT_SELF, EventUserDefined(1007)); }',
    "counts": 'void main() { SpeakString("event " + IntToString(GetUserDefinedEventNumber())); }',
    "flagged": 'void main() { SetLocalInt(OBJECT_SELF, "NW_GENERIC_MASTER", 0x20000); }',
    "creaks": 'void main() { SetLocalInt(GetLastOpenedBy(), "opened", 1); }',
    "much_later": 'void main() { DelayCommand(9.0, SpeakString(GetCurrentlyRunningEvent() == EVENT_SCRIPT_TRIGGER_ON_OBJECT_ENTER ? "a step" : "no step")); }',
    "knows": 'void main() { SpeakString(IntToString(GetLocalInt(GetModule(), "deep")) + " " + IntToString(GetLocalInt(GetArea(OBJECT_SELF), "deep"))); }',
    "comes": 'void main() { AddHenchman(GetPCSpeaker()); }',
    "joins": 'void main() { AddHenchman(GetEnteringObject(), GetObjectByTag("ANNA")); }',
    "together": 'void main() { object oAnna = GetNearestObjectByTag("ANNA", GetEnteringObject()); if (GetMaster(oAnna) == GetEnteringObject() && GetArea(oAnna) == OBJECT_SELF) { SpeakString("both are here"); RemoveHenchman(GetEnteringObject(), oAnna); } }',
    "old_enough": 'void main() { SpeakString(GetHitDice(GetEnteringObject()) >= 5 ? "old enough" : "too young"); }',
    "bites_back": 'void main() { SetLocalInt(OBJECT_SELF, "left", GetCurrentHitPoints(OBJECT_SELF)); }',
    "wounds_all": 'void main() { ApplyEffectToObject(0, EffectDamage(5), GetObjectByTag("WOLF")); ApplyEffectToObject(0, EffectDamage(15), GetEnteringObject()); }',
    "kills_and_waits": 'void main() { ApplyEffectToObject(0, EffectDeath(), GetEnteringObject()); DelayCommand(10.0, SpeakString("much later")); }',
    "kills_who_talks": 'void main() { ApplyEffectToObject(0, EffectDeath(), GetPCSpeaker()); }',
    "signals": 'void main() { SignalEvent(OBJECT_SELF, EventUserDefined(7)); SetLocalInt(OBJECT_SELF, "ready", 1); }',
    "is_ready": 'void main() { SpeakString(GetLocalInt(OBJECT_SELF, "ready") ? "it is ready" : "not yet"); }',
    "again_and_again": 'void main() { SignalEvent(OBJECT_SELF, EventUserDefined(7)); }',
    "takes_along": 'void main() { AddHenchman(GetEnteringObject(), GetObjectByTag("WOLF")); }',
    "sends_away": 'void main() { RemoveHenchman(GetEnteringObject(), GetObjectByTag("WOLF")); }',
    "raises": 'void main() { AssignCommand(GetLastPlayerDied(), JumpToObject(GetWaypointByTag("BELOW"))); }',
}


@unittest.skipUnless(comp, "needs the compiler")
class Fought(unittest.TestCase):
    play, words, sounds = hall.Plays.play, hall.Plays.words, hall.Plays.sounds
    setUp = hall.Plays.setUp

    @classmethod
    def setUpClass(cls):
        hall.Plays.setUpClass.__func__(cls)
        small = cls.files["nwscript.nss"].decode().replace("STRUCTURES 1\n", "STRUCTURES 3\n").replace("STRUCTURE_0 effect\n", f"STRUCTURE_0 effect\n#define ENGINE_STRUCTURE_1 location\n#define ENGINE_STRUCTURE_2 event\n{EVENTS}")
        cls.files["nwscript.nss"] = (small + "".join(line for line in MORE.splitlines(True) if f" {line.partition('(')[0].split()[-1]}(" not in small)).encode()
        for name, code in SCRIPTS.items():
            cls.files[f"{name}.nss"] = code.encode()
        for name in SCRIPTS:
            cls.files[f"{name}.ncs"] = comp.Compiler(cls.files.get, debug_info=False).compile(name)[0]

    def wolf(self, foe=1, module=(), **more):
        """A hall with a wolf in it, and what the module does"""
        self.done = 0
        wolves = [hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(foe), ChallengeRating=gff.Float(2), MaxHitPoints=gff.Short(20), **more)]
        self.now.update(hall.rooms(**{"Creature List": wolves}))
        self.now["module.ifo"] = gff_of(b"IFO ", **{name: gff.ResRef(script) for name, script in dict(module).items()})

    def fights(self, *more, **given):
        return self.play(["fights", "hall/creature/0", 5, 4, 0, *more], **given)

    def test_an_enemy_who_begins_it_fights_where_it_stands_by_then(self):
        """Where enemies come by themselves they have run to the player. Else all of it is as if the player had attacked them"""
        self.wolf(ScriptDeath=gff.ResRef("slain"))
        self.play()
        mine, self.done = self.words(self.fights(True, 5, 3)), 0
        self.play()
        theirs = self.words(self.fights(True, 5, 3, True))
        self.assertEqual((mine[0], theirs[0], theirs[1:]), ("You attack Wolf", "Wolf attacks you", mine[1:]))

    def test_whoever_is_killed_is_dead_and_what_hangs_at_it_happens(self):
        self.wolf(ScriptDeath=gff.ResRef("slain"))
        self.assertEqual(self.play()["foes"], ["hall/creature/0"])
        said = self.fights()
        self.assertEqual(self.words(said), ["You attack Wolf", "Wolf is dead", "In the game it is a challenge of 2, and you get experience for it", "New in your journal: The old mill", "Wolf says: Aooo"])
        self.assertEqual((said["fight"], said["foes"], said["things"]["hall/creature/0"]), ({"key": "hall/creature/0", "won": True, "at": 2.4, "over": 2.4}, [], {"dead": True}))
        self.assertEqual(([at for at, *_ in said["lines"]][0], [at for at, *_ in said["changes"]], [[at, key.partition("~")[2]] for at, key, *_ in said["sounds"] if "~" in key]), (0, [2.4], [[0, "11"], [2.4, "18"]]))
        self.assertIsNone(self.play()["fight"])  # and it is told once
        self.assertEqual(said["quests"][0][0], "The old mill")
        again = self.fights()
        self.assertEqual((again["fight"], [kind for _, _, kind in again["lines"]]), (None, []))  # nobody dies twice

    def test_the_game_s_own_scripts_are_for_a_real_fight(self):
        self.wolf(ScriptDeath=gff.ResRef("nw_c2_default7"), ScriptAttacked=gff.ResRef("nw_c2_default5"))
        said = self.fights()
        self.assertEqual([one[1:] for one in said["lines"] if one[2] == "wrong"], [])

    def test_what_they_carry_and_may_drop_is_left(self):
        row = lambda code, drops: gff.Struct(0, InventoryRes=gff.ResRef(code), Dropable=gff.Byte(drops))
        self.wolf(ItemList=gff.List([row("zz_potion", 1), row("zz_potion", 0)]), Equip_ItemList=gff.List([gff.Struct(16, EquippedRes=gff.ResRef("zz_potion"), Dropable=gff.Byte(1)), gff.Struct(2, EquippedRes=gff.ResRef("zz_potion"))]))
        said = self.fights()
        self.assertIn("Wolf is dead. Something is left to take", self.words(said))
        self.assertEqual(said["left"], ["hall/creature/0"])
        held = self.play(["uses", "hall/creature/0", 5, 4])
        self.assertEqual(held["holds"]["items"], [["Healing draught", 1], ["Healing draught", 1]])
        done = self.play(["takes", None], ["closes"])
        self.assertEqual((done["left"], [name for name, *_ in done["items"]]), ([], ["Healing draught", "Healing draught"]))

    def test_the_body_is_gone_for_scripts_afterwards_unless_it_stays(self):
        for death, there in (("slain", 0), ("remains", 1)):
            self.wolf(ScriptDeath=gff.ResRef(death))
            self.now["hall.git"] = hall.rooms(**{"Creature List": [hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), ScriptDeath=gff.ResRef(death))], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("asks"))]})["hall.git"]
            self.fights()
            self.assertIn(f"You remember there = {there}", " / ".join(self.words(self.play(["steps", "hall/trigger/0", 5, 5]))), death)

    def test_who_gives_up_is_not_killed(self):
        self.wolf(ScriptDamaged=gff.ResRef("yields"), ScriptDeath=gff.ResRef("slain"))
        said = self.fights()
        self.assertEqual((said["fight"]["won"], self.words(said)[-1], said["foes"], said["quests"]), (None, "Wolf gives up", [], []))
        self.assertNotIn("dead", said["things"].get("hall/creature/0", {}))

    def test_who_cannot_be_killed_says_why(self):
        for name, why in (("Plot", "Wolf can't be hurt: Plot is on"), ("IsImmortal", "Wolf can't die: Immortal is on")):
            self.wolf(**{name: gff.Byte(1)})
            said = self.fights()
            self.assertEqual(([one[1:] for one in said["lines"]], said["fight"]), ([[why, "no"]], None))

    def test_whoever_loses_dies_and_the_module_says_what_then(self):
        self.wolf(module={"Mod_OnPlrDeath": "died", "Mod_OnSpawnBtnDn": "raises"})
        said = self.fights(False)
        self.assertEqual((said["fight"]["won"], said["area"], said["foes"], said["went"]), (False, "cellar", [], 5.4))
        self.assertEqual(self.words(said), ["You attack Wolf", "Wolf defeats you, and you die", "You remember deaths = 1", "You press Respawn", "You are alive again", "You come to The cellar"])

    def test_whoever_loses_from_now_on_has_still_won_before(self):
        """It was one answer for all fights, and with "no" the potion of the wolf from before was gone from the bag"""
        self.wolf(ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), Dropable=gff.Byte(1))]))
        self.now["hall.git"] = hall.rooms(**{"Creature List": [hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), Dropable=gff.Byte(1))])),
                                                               hall.thing("RAT", 8, FirstName=text("Rat"), FactionID=gff.Word(1))]})["hall.git"]
        self.fights(True)
        self.play(["uses", "hall/creature/0", 5, 4], ["takes", None])
        said = self.play(["fights", "hall/creature/1", 8, 4, 0, False])
        self.assertEqual((said["fight"]["won"], [name for name, *_ in said["items"]], said["things"]["hall/creature/0"]["dead"]), (False, ["Healing draught"], True))
        self.assertNotIn("win your fights", str(said["asked"]))

    # ---- what a script does to them ----------------------------------------------------------------------------------
    def step(self, script, *more, creatures=(), **fields):
        """The hall with a trigger that does this, and whoever stands there"""
        self.done = 0
        self.now.update(hall.rooms(**{"Creature List": [hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), MaxHitPoints=gff.Short(20), **fields), *creatures], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef(script)), *more]}))
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnPlrDeath=gff.ResRef("died"))

    def test_a_script_kills_the_player_and_the_module_says_what_then(self):
        self.step("strikes_dead")
        said = self.play(["steps", "hall/trigger/0", 5, 5])
        self.assertEqual(self.words(said), ["Kills you", "You die", "You remember deaths = 1", "You press Respawn", "You are alive again"])
        self.assertEqual((said["fight"]["key"], said["fight"]["won"]), ("", False))
        self.assertEqual(self.fights()["fight"]["won"], True)  # and they can go on

    def test_wounds_add_up(self):
        self.step("wounds")
        self.assertNotIn("You die", self.words(self.play(["steps", "hall/trigger/0", 5, 5], ["leaves", "hall/trigger/0", 1, 1])))
        self.assertIn("You die", self.words(self.play(["steps", "hall/trigger/0", 5, 5])))
        self.step("hurts", ScriptDeath=gff.ResRef("slain"))
        many = [self.words(self.play(["steps", "hall/trigger/0", 5, 5], ["leaves", "hall/trigger/0", 1, 1])) for _ in range(7)]  # 3 of 20 each time
        self.assertEqual(["Wolf dies" in one for one in many], [False] * 6 + [True])

    def test_nobody_dies_twice_of_one_blow(self):
        for name in ("ScriptAttacked", "ScriptDamaged"):
            self.wolf(**{name: gff.ResRef("falls_dead"), "ScriptDeath": gff.ResRef("slain")})
            said = self.fights()
            self.assertEqual((self.words(said).count("Wolf says: Aooo"), said["things"]["hall/creature/0"]["dead"]), (1, True), name)
        self.wolf(ScriptAttacked=gff.ResRef("vanishes"))
        self.assertNotIn("defeats", " ".join(self.words(self.fights(False))))  # whoever is gone wins nothing

    def test_who_is_healed_while_dying_is_not_dead(self):
        self.wolf(module={"Mod_OnPlrDying": "heals", "Mod_OnPlrDeath": "died"})
        said = self.words(self.fights(False))
        self.assertEqual((said[-1], "You remember deaths = 1" in said), ("You were only dying, and are on your feet again", False))
        self.wolf(module={"Mod_OnPlrDeath": "heals"})
        self.assertIn("You press Respawn", self.words(self.fights(False)))  # and nobody heals the dead

    def test_a_script_raises_the_dead(self):
        self.step("wakes", ScriptDeath=gff.ResRef("remains"))
        self.fights()
        said = self.play(["steps", "hall/trigger/0", 5, 5])
        self.assertEqual((said["things"]["hall/creature/0"]["dead"], said["foes"]), (False, ["hall/creature/0"]))

    def test_what_a_script_says_stays_with_the_dead_stays_there(self):
        self.wolf(ScriptSpawn=gff.ResRef("clings"))
        self.assertEqual(self.fights()["left"], [])

    def test_user_defined_events_are_heard(self):
        """Old modules count their dead there, by an event of their own or by the one that the game's own script sends if it is told to"""
        for more in ({"ScriptDeath": "tells"}, {"ScriptDeath": "nw_c2_default7", "ScriptSpawn": "flagged"}, {"ScriptDeath": "x2_def_ondeath", "ScriptSpawn": "flagged"}):
            self.wolf(ScriptUserDefine=gff.ResRef("counts"), **{name: gff.ResRef(script) for name, script in more.items()})
            self.assertIn("Wolf says: event 1007", self.words(self.fights()), more)
        self.wolf(ScriptUserDefine=gff.ResRef("counts"), ScriptDeath=gff.ResRef("nw_c2_default7"))
        self.assertNotIn("event", " ".join(self.words(self.fights())))

    def test_through_a_broken_door_one_goes_on(self):
        self.done = 0
        self.now.update(hall.rooms(**{"Door List": [hall.thing("GATE", LocName=text("Gate"), Locked=gff.Byte(1), LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2))]}))
        self.now["cellar.git"] = gff_of(b"GIT ", WaypointList=gff.List([hall.thing("BELOW", 9, 8)]))
        said = self.play(["fights", "hall/door/0", 5, 4])
        self.assertEqual((said["things"]["hall/door/0"], "Gate is broken" in " ".join(self.words(said))), ({"dead": True, "open": True, "locked": False}, True))
        self.assertEqual(self.play(["uses", "hall/door/0", 5, 4])["area"], "cellar")

    def test_what_is_put_off_knows_why_it_was(self):
        self.step("much_later", hall.thing("NEXT", 9, 9, ScriptOnEnter=gff.ResRef("asks")))
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnPlrDeath=gff.ResRef("much_later"))
        self.fights(False)
        self.assertIn("The module says: no step", " / ".join(self.words(self.play(["steps", "hall/trigger/1", 9, 9]))))

    def test_who_walks_about_dies_where_they_are_and_opens_doors_as_a_player_does(self):
        self.wolf()
        self.play(["fights", "hall/creature/0", 5, 4, 0, True, 9.5, 7.25])
        one = playthrough.GAMES["me"].game.world.places["hall/creature/0"]
        self.assertEqual(one.at[:2], (9.5, 7.25))
        self.now.update(hall.rooms(**{"Door List": [hall.thing("GATE", LocName=text("Gate"), OnOpen=gff.ResRef("creaks"))]}))
        self.done = 0
        self.assertIn("Hulda remembers opened = 1", self.words(self.play(["opens", "hall/door/0", "hall/creature/0"])))

    def test_who_dies_in_the_middle_of_a_talk_says_nothing_more(self):
        self.step("kills")
        self.now["hall.git"] = hall.rooms(**{"Creature List": [hall.thing("WOLF", FirstName=text("Wolf"), Conversation=gff.ResRef("bed"))], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("kills"))]})["hall.git"]
        self.play(["uses", "hall/creature/0", 5, 4])
        game = playthrough.GAMES["me"].game
        game._opens = lambda *_: game.world.play("kills", game.world.module)  # as a line of the talk would
        self.assertEqual(self.play(["opens", "", ""])["talk"]["open"], [])

    def test_the_first_line_of_a_talk_can_kill(self):
        """They were dead with the talk open, and the module heard of it only with the next deed"""
        self.now["deadly.dlg"] = dialogs.written([{"text": "Look at me!", "do": "kills_who_talks", "replies": [{"text": "No.", "replies": []}]}])
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnPlrDeath=gff.ResRef("died"))
        self.now.update(hall.rooms("deadly"))
        said = self.play(["uses", "hall/creature/0", 5, 4])
        self.assertEqual(("You remember deaths = 1" in self.words(said), self.words(said)[-1], (said["talk"] or {}).get("open", [])), (True, "You are alive again", []))

    def test_what_a_script_does_to_somebody_is_heard_when_it_is_through(self):
        self.step("signals", hall.thing("NEXT", 9, 9, ScriptOnEnter=gff.ResRef("wounds_all")), ScriptDamaged=gff.ResRef("bites_back"))
        self.now["module.ifo"] = gff_of(b"IFO ")
        said = self.words(self.play(["steps", "hall/trigger/1", 9, 9], **{"what if": {playthrough.key_of(playthrough.LEVEL_ASKED): 5}}))
        self.assertIn("Wolf remembers left = 15", said)
        self.assertNotIn("You die", said, "who is of level 5 has more than 15 hit points")
        self.done = 0
        self.assertIn("You die", self.words(self.play(["steps", "hall/trigger/1", 9, 9], id="other")))

    def test_an_event_comes_after_the_script_that_signals_it(self):
        self.step("signals")
        self.now["hall.git"] = hall.rooms(**{"TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("signals"), ScriptUserDefine=gff.ResRef("is_ready"))]})["hall.git"]
        self.assertIn("it is ready", " ".join(self.words(self.play(["steps", "hall/trigger/0", 5, 5]))))
        self.done = 0
        self.now["hall.git"] = hall.rooms(**{"TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("signals"), ScriptUserDefine=gff.ResRef("again_and_again"))]})["hall.git"]
        self.assertIn("without an end", self.play(["steps", "hall/trigger/0", 5, 5])["wrong"])

    def test_who_is_killed_dies_then_and_not_when_all_is_over(self):
        self.step("kills_and_waits")
        said = self.play(["steps", "hall/trigger/0", 5, 5])
        self.assertEqual((said["fight"]["at"], said["fight"]["won"]), (0.0, False))

    def test_who_comes_along_is_no_enemy_and_can_be_spoken_to_where_they_stay(self):
        self.step("takes_along", hall.thing("LEFT", 9, 9, ScriptOnEnter=gff.ResRef("sends_away")), Conversation=gff.ResRef("bed"))
        self.assertEqual(self.play()["foes"], ["hall/creature/0"])
        self.assertEqual(self.play(["steps", "hall/trigger/0", 5, 5])["foes"], [])
        there = self.play(["uses", "hall/door/0", 5, 4])
        self.assertEqual((there["area"], there["along"]), ("cellar", ["hall/creature/0"]))
        world = playthrough.GAMES["me"].game.world
        world._RemoveHenchman(None, world.player.number, world.places["hall/creature/0"].number)
        self.assertEqual(self.play()["foes"], ["hall/creature/0"], "sent away, they are what they were")
        self.assertTrue(self.play(["fights", "hall/creature/0", 5, 4])["fight"]["won"], "and nothing was done with them any more")

    def test_one_takes_one_or_so_many_or_all(self):
        """ "get the potion" emptied the chest, and "get 2 potions" looked for a thing called "2 potions" """
        potion = lambda: gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"))
        for words, many in (("get the healing draught", 1), ("get 2 healing draughts", 2), ("get all healing draughts", 3), ("get 5 healing draughts", 3)):
            self.wolf(module={"Mod_Entry_Area": "hall"})
            self.now.update(hall.rooms(**{"Placeable List": [hall.thing("BOX", LocName=text("Box"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), ItemList=gff.List([potion() for _ in range(3)]))], "Creature List": []}))
            said = self.told(f"play: {words}")
            self.assertEqual(sum("You take Healing draught" in line for line in said), many, words)
            self.assertEqual(any("only 3 of them" in line for line in said), words.startswith("get 5"), words)

    def test_a_broken_door_stays_open(self):
        self.wolf()
        self.now.update(hall.rooms(**{"Door List": [hall.thing("GATE", LocName=text("Gate"))]}))
        self.play(["fights", "hall/door/0", 5, 4])
        said = self.play(["uses", "hall/door/0", 5, 4])
        self.assertEqual((said["things"]["hall/door/0"]["open"], self.words(said)[-1]), (True, "Gate is broken and stays open"))

    def test_who_dies_twice_leaves_their_sword_once(self):
        self.step("wakes", Equip_ItemList=gff.List([gff.Struct(16, EquippedRes=gff.ResRef("zz_potion"), Dropable=gff.Byte(1))]), ScriptDeath=gff.ResRef("remains"))
        self.fights()
        self.play(["steps", "hall/trigger/0", 5, 5])
        self.fights()
        wolf = playthrough.GAMES["me"].game.world.places["hall/creature/0"]
        self.assertEqual(len([item for item in wolf.items if not item.gone]), 1)

    def test_areas_things_and_the_module_have_variables_too(self):
        """A quest to go somewhere counted for nobody, for what the area knew of it wasn't there while it was played"""
        self.step("knows")
        kept = lambda name, value: gff.List([gff.Struct(0, Name=gff.CExoString(name), Type=gff.Dword(1), Value=gff.Int(value))])
        root = module_check.load_gff(self.now["hall.git"])[0]
        self.now["hall.git"] = gff_of(b"GIT ", **{**root, "VarTable": kept("deep", 4), "Creature List": gff.List([hall.thing("WOLF", ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), Dropable=gff.Byte(1), VarTable=kept("deep", 3))]))])})
        self.now["module.ifo"] = gff_of(b"IFO ", VarTable=kept("deep", 5))
        self.fights()
        self.assertIn("STEP says: 5 4", " / ".join(self.words(self.play(["steps", "hall/trigger/0", 5, 5]))))
        self.play(["uses", "hall/creature/0", 5, 4], ["takes", None])
        self.assertEqual([item.has for item in playthrough.GAMES["me"].game.world.player.items], [{"deep": 3}])

    # ---- who comes along ---------------------------------------------------------------------------------------------
    def test_somebody_comes_along_into_the_next_area_and_stays_there(self):
        self.done = 0
        self.now.update(hall.rooms(**{"Creature List": [hall.thing("ANNA", FirstName=text("Anna"), Conversation=gff.ResRef("bed"))], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("joins"))],
                                      "Door List": [hall.thing("GATE", LocName=text("Gate"), LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2))]}))
        self.now["cellar.git"] = gff_of(b"GIT ", WaypointList=gff.List([hall.thing("BELOW", 9, 8)]))
        self.now["cellar.are"] = gff_of(b"ARE ", Name=text("The cellar"), OnEnter=gff.ResRef("together"))
        said = self.play(["steps", "hall/trigger/0", 5, 5])
        self.assertEqual((said["along"], "Anna comes along with you" in self.words(said), said["came"]), (["hall/creature/0"], True, []))
        said = self.play(["uses", "hall/door/0", 5, 4])
        self.assertIn("says: both are here", " / ".join(self.words(said)))
        self.assertEqual((said["area"], said["along"], said["things"]["hall/creature/0"]["area"], [one["key"] for one in said["came"]]), ("cellar", [], "cellar", ["hall/creature/0"]))
        self.assertLess(math.dist(said["things"]["hall/creature/0"]["at"][:2], (9, 8)), 2)

    def test_whoever_comes_along_can_be_spoken_to_in_the_next_area(self):
        self.test_somebody_comes_along_into_the_next_area_and_stays_there()
        self.now["cellar.are"] = gff_of(b"ARE ", Name=text("The cellar"))
        self.done = 0
        said = self.play(["steps", "hall/trigger/0", 5, 5], ["uses", "hall/door/0", 5, 4])
        self.assertEqual([(one["key"], one["code"], one["name"]) for one in said["came"]], [("hall/creature/0", "", "Anna")])
        self.assertEqual(self.play(["uses", "hall/creature/0", 9, 8])["talk"]["who"], "Anna")

    def test_no_more_come_along_than_may(self):
        self.done = 0
        self.now.update(hall.rooms(**{"Creature List": [hall.thing(name.upper(), x, FirstName=text(name), Conversation=gff.ResRef("bed")) for x, name in ((5, "Anna"), (7, "Bert"))], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("joins"))]}))
        self.play(["steps", "hall/trigger/0", 5, 5])
        world = playthrough.GAMES["me"].game.world
        world._AddHenchman(None, world.player.number, world.places["hall/creature/1"].number)
        self.assertEqual(([one.name for one in world.along], world.lines[-1][1:]), (["Anna"], ("Bert can't come along: no more than 1 at a time, and SetMaxHenchmen allows more", "wrong")))

    def test_an_agent_says_of_which_level_they_are(self):
        self.step("old_enough")
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_Entry_Area=gff.ResRef("hall"), Mod_Entry_X=gff.Float(1), Mod_Entry_Y=gff.Float(1))
        for begins, says in (("", "too young"), ("at level 7, ", "old enough"), ("in the hall, with 20 gold, with level 5, ", "old enough")):
            self.assertIn(f"STEP says: {says}", " / ".join(self.told(f"play: {begins}step on STEP")), begins)

    def test_the_game_s_own_way_back_leads_to_the_temple(self):
        self.wolf(module={"Mod_OnPlrDeath": "nw_o0_death", "Mod_OnSpawnBtnDn": "nw_o0_respawn"})
        self.now["cellar.git"] = gff_of(b"GIT ", WaypointList=gff.List([hall.thing("NW_DEATH_TEMPLE", 9, 8)]))
        said = self.fights(False)
        self.assertEqual((said["area"], said["at"][:2]), ("cellar", [9, 8]))

    def test_a_script_knows_what_has_happened_and_that_nobody_talks_any_more(self):
        """Most of our own scripts are one for all that happens to somebody. Played without that they did nothing, and a quest that counts the dead came to no end"""
        self.wolf(ScriptDeath=gff.ResRef("all"))
        self.now["hall.git"] = hall.rooms(**{"Creature List": [hall.thing("KEEPER", FirstName=text("Hulda"), Conversation=gff.ResRef("bed")), hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), ScriptDeath=gff.ResRef("all"))],
                                             "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("all"))]})["hall.git"]
        self.play(["uses", "hall/creature/0", 5, 4], ["ends"])
        self.assertIn("STEP says: a step", self.words(self.play(["steps", "hall/trigger/0", 5, 5])))
        said = self.play(["fights", "hall/creature/1", 5, 4, 0])
        self.assertEqual([words for words in self.words(said) if "says" in words], ["Wolf says: a death", "Wolf says: NW_I_AM_DEAD (silently: other scripts hear it, and no player)"])
        self.assertNotIn("default7", " ".join(self.words(said)))  # the game's own scripts are for a real fight, also those that ours go on to

    def test_a_script_that_looks_every_few_seconds_lets_nobody_lie_there_for_a_minute(self):
        self.wolf(module={"Mod_OnPlrDeath": "waits", "Mod_OnSpawnBtnDn": "begins_anew", "Mod_Entry_Area": "cellar"})
        said = self.fights(False)
        self.assertEqual((said["fight"]["over"], said["area"]), (5.4, "cellar"))
        self.assertEqual([one["words"] for one in said["asked"] if "uuid" in one["words"].lower()], [])  # each has one of their own
        self.assertNotIn("You are alive again", self.words(said))  # the script has said so itself

    def test_a_script_kills_too(self):
        for does, dead in (("kills", True), ("hurts", False)):
            self.wolf(ScriptDeath=gff.ResRef("slain"))
            root = hall.rooms(**{"Creature List": [hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), MaxHitPoints=gff.Short(20), ScriptDeath=gff.ResRef("slain"))], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef(does))]})
            self.now["hall.git"] = root["hall.git"]
            said = self.play(["steps", "hall/trigger/0", 5, 5])
            self.assertEqual((said["things"].get("hall/creature/0", {}).get("dead", False), "Wolf dies" in self.words(said), said["foes"] == []), (dead, dead, dead), does)

    def test_a_barrel_is_smashed_and_what_was_in_it_lies_there(self):
        self.done = 0
        self.now.update(hall.rooms(**{"Placeable List": [hall.thing("BARREL", LocName=text("Barrel"), OnDeath=gff.ResRef("slain"), ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"))]))]}))
        said = self.play(["fights", "hall/placeable/0", 5, 4])
        self.assertEqual((said["left"], said["quests"][0][0]), (["hall/placeable/0"], "The old mill"))

    # ---- in words ----------------------------------------------------------------------------------------------------
    def told(self, words):
        return playsteps.told(self.now, self.now.get, words).split("\n")

    def test_an_agent_fights_loots_and_loses_in_words(self):
        row = gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), Dropable=gff.Byte(1))
        self.wolf(ScriptDeath=gff.ResRef("slain"), ItemList=gff.List([row]), module={"Mod_Entry_Area": "hall"})
        said = self.told("play: attack the wolf, loot the wolf, attack the wolf")
        self.assertIn('nobody and nothing here is called "the wolf"', said[0])
        self.assertIn("  You take Healing draught", said)
        self.assertIn("  Wolf is dead. Something is left to take", said)
        self.assertIn("Wolf has left nothing behind", self.told("play on: loot the wolf")[0])
        self.assertEqual(self.told("play: talk to the wolf")[0], "PLAYED, but it came to nothing.")
        lost = self.told("play: lose to the wolf")
        self.assertEqual((lost[0], "  Wolf defeats you, and you die" in lost, "  after 3 s: You are alive again" in lost), ("PLAYED.", True, True))

    def test_a_thing_is_got_from_wherever_it_is(self):
        row = lambda code: gff.Struct(0, InventoryRes=gff.ResRef(code), Dropable=gff.Byte(1))
        self.wolf(ItemList=gff.List([row("zz_potion")]), module={"Mod_Entry_Area": "hall"})
        said = self.told("play: get the healing draught")
        self.assertEqual((said[0], "  You attack Wolf" in said, "  You take Healing draught" in said), ("PLAYED.", True, True), said)
        self.wolf(foe=2, ItemList=gff.List([row("zz_potion")]), module={"Mod_Entry_Area": "hall"})
        self.assertIn("Wolf has it, and is no enemy", self.told("play: get the healing draught")[0])
        self.assertIn('nothing here is called "silver spoon"', self.told("play: get the silver spoon")[0])
        self.now.update(hall.rooms(**{"Placeable List": [hall.thing("BOX", x, LocName=text("Box"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), ItemList=gff.List([row("zz_potion")])) for x in (6, 8)]}))
        said = self.told("play: get all healing draughts, talk to Hulda")
        self.assertEqual((said[0], said.count("  You take Healing draught")), ("PLAYED, all 2 steps.", 2), said)
        self.assertIn("Bag: Healing draught, Healing draught", said[-1 if said[-1].startswith("Now") else -2])
        self.assertIn("  You take Rusty key", self.told("play: get the rusty key"))

    def test_all_of_one_name_are_fought(self):
        self.wolf(module={"Mod_Entry_Area": "hall"})
        self.now.update(hall.rooms(**{"Creature List": [hall.thing(name.upper(), x, FirstName=text(name), FactionID=gff.Word(1)) for x, name in ((9, "Wolf"), (6, "Wolf"), (7, "Rat"))]}))
        said = self.told("play: kill all wolves")
        self.assertEqual([one.strip() for one in said if "is dead" in one], ["Wolf is dead", "Wolf is dead"])
        self.assertIn('nobody here is called "bears"', self.told("play: kill all bears")[0])

    def test_all_enemies_are_fought_one_after_the_other(self):
        self.wolf(module={"Mod_Entry_Area": "hall"})
        self.now.update(hall.rooms(**{"Creature List": [hall.thing("WOLF", x, FirstName=text(name), FactionID=gff.Word(side)) for x, name, side in ((9, "Gray wolf", 1), (6, "Old wolf", 1), (7, "Tom", 2))]}))
        said = self.told("play: kill all enemies")
        self.assertEqual([one.strip() for one in said if "is dead" in one], ["Old wolf is dead", "Gray wolf is dead"])
        self.assertIn("nobody here is an enemy", self.told("play on: kill all enemies")[0])


HOOKS = """object GetLastDamager(object oObject=OBJECT_SELF);
object GetLastHostileActor(object oVictim=OBJECT_SELF);
object GetLastPlayerDying();
void SetImmortal(object oCreature, int bImmortal);
"""
HAPPENS = "int EVENT_SCRIPT_CREATURE_ON_MELEE_ATTACKED = 5003;\nint EVENT_SCRIPT_CREATURE_ON_DAMAGED = 5004;\nint EVENT_SCRIPT_DOOR_ON_MELEE_ATTACKED = 10005;\nint EVENT_SCRIPT_DOOR_ON_DAMAGE = 10006;\nint EVENT_SCRIPT_DOOR_ON_DEATH = 10009;\n"
WHO = 'string Who(object o) { return o == GetObjectByTag("WOLF") ? "the wolf" : o == GetObjectByTag("STEP") ? "the step" : o == OBJECT_INVALID ? "nobody" : "the player"; } '
WOLF = 'GetObjectByTag("WOLF")'
TOLD = {  # what each of them says when it runs
    "attacked": 'void main() { SpeakString("ATTACKED " + (GetCurrentlyRunningEvent() == EVENT_SCRIPT_CREATURE_ON_MELEE_ATTACKED ? "yes" : "no") + " by " + Who(GetLastAttacker())); }',
    "damaged": 'void main() { SpeakString("DAMAGED " + (GetCurrentlyRunningEvent() == EVENT_SCRIPT_CREATURE_ON_DAMAGED ? "yes" : "no") + " by " + Who(GetLastDamager())); }',
    "dead": 'void main() { SpeakString("DEAD " + (GetCurrentlyRunningEvent() == EVENT_SCRIPT_CREATURE_ON_DEATH ? "yes" : "no") + " by " + Who(GetLastKiller())); }',
    "at_door": """void main() { int n = GetCurrentlyRunningEvent();
        SpeakString((n == EVENT_SCRIPT_DOOR_ON_MELEE_ATTACKED ? "HIT" : n == EVENT_SCRIPT_DOOR_ON_DAMAGE ? "CRACKED" : n == EVENT_SCRIPT_DOOR_ON_DEATH ? "BROKEN by " + Who(GetLastKiller()) : "something else")); }""",
    "dying": 'void main() { object oPC = GetLastPlayerDying(); SpeakString("DYING " + Who(oPC) + (GetIsDead(oPC) ? ", down" : ", up") + " by " + Who(GetLastHostileActor(oPC))); }',
    "death": 'void main() { object oPC = GetLastPlayerDied(); SpeakString("DEATH " + Who(oPC) + (GetIsDead(oPC) ? ", down" : ", up") + " by " + Who(GetLastHostileActor(oPC))); }',
    "looks": 'void main() { SpeakString(GetIsDead(GetEnteringObject()) ? "down" : "up"); }',
    "strikes": f"void main() {{ ApplyEffectToObject(0, EffectDamage(20), {WOLF}); }}",
    "slays": f"void main() {{ ApplyEffectToObject(0, EffectDeath(), {WOLF}); }}",
    "plots": "void main() { SetPlotFlag(OBJECT_SELF, TRUE); }",
    "endures": "void main() { SetImmortal(OBJECT_SELF, TRUE); }",
    "yields_plot": f"void main() {{ SetPlotFlag({WOLF}, FALSE); }}",
    "yields_immortal": f"void main() {{ SetImmortal({WOLF}, FALSE); }}",
}


@unittest.skipUnless(comp, "needs the compiler")
class HooksOfAFight(unittest.TestCase):
    """What hangs at a fight runs with the event that has brought it about, and learns who it was. The wolf stands in the hall, and STEP is a spot on its floor"""
    play, words, setUp = hall.Plays.play, hall.Plays.words, hall.Plays.setUp

    @classmethod
    def setUpClass(cls):
        Fought.setUpClass.__func__(cls)
        cls.files["nwscript.nss"] = (cls.files["nwscript.nss"].decode().replace(EVENTS, EVENTS + HAPPENS) + HOOKS).encode()
        for name, code in TOLD.items():
            cls.files[f"{name}.nss"] = (WHO + code).encode()
        for name in TOLD:
            cls.files[f"{name}.ncs"] = comp.Compiler(cls.files.get, debug_info=False).compile(name)[0]

    def there(self, step="", module=(), doors=(), **wolf):
        """The hall with the wolf, whose fields these are. step: the script of STEP"""
        self.done = 0
        self.now.update(hall.rooms(**{"Creature List": [hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), MaxHitPoints=gff.Short(20), **{name: gff.ResRef(value) if isinstance(value, str) else value for name, value in wolf.items()})],
                                      "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef(step))], "Door List": [*doors]}))
        self.now["module.ifo"] = gff_of(b"IFO ", **{name: gff.ResRef(script) for name, script in dict(module).items()})

    def fights(self, *more, whom="hall/creature/0"):
        return self.play(["fights", whom, 5, 4, 0, *more])

    def steps(self):
        return self.play(["steps", "hall/trigger/0", 5, 5])

    def said(self, played):
        """What scripts have said, without who it was"""
        return [words.partition(" says: ")[2] for words in self.words(played) if " says: " in words]

    def alive(self, played):
        return "hall/creature/0" in played["foes"] and "dead" not in played["things"].get("hall/creature/0", {})

    def test_attacked_hurt_and_killed_one_after_the_other_by_the_player(self):
        self.there(ScriptAttacked="attacked", ScriptDamaged="damaged", ScriptDeath="dead")
        said = self.fights()
        self.assertEqual(self.said(said), ["ATTACKED yes by the player", "DAMAGED yes by the player", "DEAD yes by the player"])
        self.assertEqual([at for at, words, _ in said["lines"] if " says: " in words], [0, 2.4, 2.4])  # it is attacked at once, and the rest comes when the fight is over

    def test_whoever_wins_was_attacked_and_never_hurt(self):
        self.there(ScriptAttacked="attacked", ScriptDamaged="damaged", ScriptDeath="dead")
        self.assertEqual(self.said(self.fights(False)), ["ATTACKED yes by the player"])

    def test_the_killer_is_whoever_did_it_and_not_always_the_player(self):
        for step in ("slays", "strikes"):
            with self.subTest(step):
                self.there(step, ScriptDeath="dead")
                played = self.steps()
                self.assertEqual((self.said(played), self.alive(played)), (["DEAD yes by the step"], False))

    def test_a_script_kills_nobody_who_cannot_die(self):
        for name, why in (("Plot", "Wolf can't be hurt: Plot is on"), ("IsImmortal", "Wolf can't die: Immortal is on")):
            for step in ("slays", "strikes"):
                with self.subTest(f"{name}, {step}"):
                    self.there(step, ScriptDeath="dead", **{name: gff.Byte(1)})
                    played = self.steps()
                    self.assertEqual((self.said(played), self.alive(played)), ([], True))
                    self.assertIn(why, self.words(played))

    def test_a_script_that_says_so_when_they_are_attacked_or_hurt_saves_them(self):
        for field in ("ScriptAttacked", "ScriptDamaged"):
            for script, why in (("plots", "Wolf can't be hurt: Plot is on"), ("endures", "Wolf can't die: Immortal is on")):
                with self.subTest(f"{field}, {script}"):
                    self.there(ScriptDeath="dead", **{field: script})
                    played = self.fights()
                    self.assertEqual((self.said(played), self.alive(played)), ([], True))
                    self.assertIn(why, self.words(played))
                    self.assertNotEqual(played["fight"]["won"], True)

    def test_a_script_takes_it_back_and_then_they_die(self):
        for name, step in (("Plot", "yields_plot"), ("IsImmortal", "yields_immortal")):
            with self.subTest(name):
                self.there(step, ScriptDeath="dead", **{name: gff.Byte(1)})
                self.assertTrue(self.alive(self.fights()))
                self.steps()
                played = self.fights()
                self.assertEqual((self.said(played), self.alive(played)), (["DEAD yes by the player"], False))

    def test_the_module_hears_of_the_dying_first_and_of_the_dead_then(self):
        self.there(module={"Mod_OnPlrDying": "dying", "Mod_OnPlrDeath": "death"})
        self.assertEqual(self.said(self.fights(False)), ["DYING the player, down by the wolf", "DEATH the player, down by the wolf"])

    def test_who_has_got_up_again_is_not_dead(self):
        self.there("looks")
        self.fights(False)
        self.assertEqual(self.said(self.steps()), ["up"])

    def test_a_door_is_attacked_cracks_and_breaks(self):
        self.there(doors=[hall.thing("GATE", LocName=text("Gate"), **{name: gff.ResRef("at_door") for name in ("OnMeleeAttacked", "OnDamaged", "OnDeath")})])
        self.assertEqual(self.said(self.fights(whom="hall/door/0")), ["HIT", "CRACKED", "BROKEN by the player"])


AROUND = """int GetDroppableFlag(object oItem);
int GetItemStackSize(object oItem);
int GetFactionEqual(object oFirstObject, object oSecondObject=OBJECT_SELF);
object GetFirstItemInInventory(object oTarget=OBJECT_SELF);
effect EffectHeal(int nDamageToHeal);
"""
SAYS_HP = 'SpeakString("hit points " + IntToString(GetCurrentHitPoints(GetObjectByTag("WOLF"))));'
HURTS, HEALS = (f'ApplyEffectToObject(0, {name}({{}}), GetObjectByTag("WOLF"));' for name in ("EffectDamage", "EffectHeal"))
BESIDE = {
    "calls_module": "SignalEvent(GetModule(), EventUserDefined(7));",
    "wants_1005": 'SetLocalInt(OBJECT_SELF, "NW_GENERIC_MASTER", 0x400);',  # NW_FLAG_ATTACK_EVENT, NW_FLAG_DAMAGED_EVENT and NW_FLAG_DEATH_EVENT of x0_i0_spawncond
    "wants_1006": 'SetLocalInt(OBJECT_SELF, "NW_GENERIC_MASTER", 0x800);',
    "wants_1007": 'SetLocalInt(OBJECT_SELF, "NW_GENERIC_MASTER", 0x20000);',
    "drops": """object oItem = CreateItemOnObject("zz_potion"); SetDroppableFlag(oItem, FALSE); int nFirst = GetDroppableFlag(oItem); SetDroppableFlag(oItem, TRUE);
        SpeakString("dropped " + IntToString(nFirst) + ", then " + IntToString(GetDroppableFlag(oItem)));""",
    "hurts_and_heals": f"{HURTS.format(12)} {HEALS.format(10)} {SAYS_HP} {HURTS.format(12)} {SAYS_HP} {HEALS.format(50)} {SAYS_HP}",
    "spares": f'{HURTS.format(12)} SetPlotFlag(GetObjectByTag("WOLF"), FALSE); {SAYS_HP} {HURTS.format(12)} {SAYS_HP}',
    "how_many": 'SpeakString("so many: " + IntToString(GetItemStackSize(GetFirstItemInInventory(GetObjectByTag("WOLF")))) + ", of nothing: " + IntToString(GetItemStackSize(OBJECT_INVALID)));',
    "whose_side": """object oPC = GetEnteringObject(); object oAnna = GetObjectByTag("ANNA"); int nBefore = GetFactionEqual(oAnna, oPC); AddHenchman(oPC, oAnna); int nWith = GetFactionEqual(oAnna, oPC);
        RemoveHenchman(oPC, oAnna); SpeakString("with you: " + IntToString(nBefore) + IntToString(nWith) + IntToString(GetFactionEqual(oAnna, oPC)));""",
}


@unittest.skipUnless(comp, "needs the compiler")
class BesideAFight(unittest.TestCase):
    """What else scripts ask about around a fight, and what they are told"""
    play, words, setUp, step, wolf, fights = hall.Plays.play, hall.Plays.words, hall.Plays.setUp, Fought.step, Fought.wolf, Fought.fights

    @classmethod
    def setUpClass(cls):
        Fought.setUpClass.__func__(cls)
        known = cls.files["nwscript.nss"].decode()
        cls.files["nwscript.nss"] = (known + "".join(line for line in AROUND.splitlines(True) if f" {line.partition('(')[0].split()[-1]}(" not in known)).encode()
        for name, code in BESIDE.items():
            cls.files[f"{name}.nss"] = f"void main() {{ {code} }}".encode()
        for name in BESIDE:
            cls.files[f"{name}.ncs"] = comp.Compiler(cls.files.get, debug_info=False).compile(name)[0]

    def steps(self, **given):
        return self.play(["steps", "hall/trigger/0", 5, 5], **given)

    def told(self, script, **wolf):
        """What this script says when somebody steps on the trigger"""
        self.step(script, **wolf)
        return [words.partition("STEP says: ")[2] for words in self.words(self.steps()) if "STEP says: " in words]

    def test_the_module_hears_an_event_that_a_script_signals(self):
        self.step("calls_module")
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnUsrDefined=gff.ResRef("counts"))
        self.assertIn("The module says: event 7", self.words(self.steps()))

    def test_the_game_s_own_scripts_tell_of_what_they_were_asked_to(self):
        """SetSpawnInCondition in OnSpawn asks for one of them, and each has a flag of its own"""
        fields = {"ScriptAttacked": "nw_c2_default5", "ScriptDamaged": "nw_c2_default6", "ScriptDeath": "nw_c2_default7", "ScriptUserDefine": "counts"}
        for number in (1005, 1006, 1007):
            with self.subTest(number):
                self.wolf(ScriptSpawn=gff.ResRef(f"wants_{number}"), **{name: gff.ResRef(script) for name, script in fields.items()})
                self.play()  # they come into being
                self.assertEqual([words for words in self.words(self.fights()) if "event" in words], [f"Wolf says: event {number}"])

    def test_a_script_reads_whether_something_is_dropped(self):
        self.assertEqual(self.told("drops"), ["dropped 0, then 1"])

    def test_who_is_healed_has_so_much_more_to_lose_and_never_more_than_all(self):
        self.assertEqual(self.told("hurts_and_heals"), ["hit points 18", "hit points 6", "hit points 20"])

    def test_what_hits_somebody_who_cannot_be_hurt_is_not_kept_for_later(self):
        self.assertEqual(self.told("spares", Plot=gff.Byte(1)), ["hit points 20", "hit points 8"])

    def test_a_heap_is_as_many_as_lie_in_it(self):
        self.assertEqual(self.told("how_many", ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), StackSize=gff.Word(5))])), ["so many: 5, of nothing: 0"])

    def test_whoever_dies_behind_a_door_dies_at_once(self):
        """OnEnter of the next area kills them: that belongs to the step through the door, and not to whatever they do then"""
        self.done = 0
        self.now.update(hall.rooms())
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnPlrDeath=gff.ResRef("died"))
        self.now["cellar.are"] = gff_of(b"ARE ", Name=text("The cellar"), OnEnter=gff.ResRef("strikes_dead"))
        said = self.play(["uses", "hall/door/0", 5, 4])
        self.assertEqual((said["area"], [words for words in self.words(said) if words in ("You die", "You remember deaths = 1", "You are alive again")]), ("cellar", ["You die", "You remember deaths = 1", "You are alive again"]))
        self.assertIs(said["fight"]["won"], False)

    def test_whoever_comes_along_is_on_the_player_s_side_and_nobody_is_asked(self):
        self.step("whose_side", creatures=[hall.thing("ANNA", FirstName=text("Anna"))])
        said = self.steps()
        self.assertIn("STEP says: with you: 010", self.words(said))
        self.assertEqual([one["words"] for one in said["asked"] if "faction" in one["words"].lower()], [])

    def test_the_dead_come_along_no_more(self):
        """Also if a script says that the body stays, for then they are there for scripts, and lie where they fell"""
        self.done = 0
        self.now.update(hall.rooms(**{"Creature List": [hall.thing("ANNA", FirstName=text("Anna"), ScriptDeath=gff.ResRef("remains"))], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef("joins"))]}))
        self.assertEqual(self.steps()["along"], ["hall/creature/0"])
        self.play(["fights", "hall/creature/0", 5, 4, 0])
        said = self.play(["uses", "hall/door/0", 5, 4])
        self.assertEqual((said["area"], said["along"], said["came"]), ("cellar", [], []))


LATER = {  # what a script puts off, begins in somebody else, or does twice
    "leads_down": 'AssignCommand(GetPCSpeaker(), JumpToObject(GetWaypointByTag("BELOW")));',
    "greets_below": 'AssignCommand(GetObjectByTag("REAPER"), ActionStartConversation(GetEnteringObject(), "soul"));',
    "sells_below": 'OpenStore(GetObjectByTag("GOODS"), GetEnteringObject());',
    "reaps": 'AssignCommand(GetObjectByTag("REAPER"), ActionStartConversation(GetLastPlayerDied(), "soul"));',
    "kills_and_leads": """object oPC = GetEnteringObject(); ApplyEffectToObject(0, EffectDeath(), oPC); AssignCommand(oPC, DelayCommand(10.0, JumpToObject(GetWaypointByTag("BELOW"))));""",
    "kills_and_resets": 'ApplyEffectToObject(0, EffectDeath(), GetEnteringObject()); DelayCommand(1.0, SpeakString("ready again"));',
    "eats": 'DestroyObject(GetModuleItemAcquired());',
    "kills_and_clears": 'object oWolf = GetObjectByTag("WOLF"); ApplyEffectToObject(0, EffectDeath(), oWolf); DestroyObject(oWolf);',
    "calls_and_clears": 'object oWolf = GetObjectByTag("WOLF"); SignalEvent(oWolf, EventUserDefined(5)); DestroyObject(oWolf);',
    "clears_and_calls": 'object oWolf = GetObjectByTag("WOLF"); DestroyObject(oWolf); SignalEvent(oWolf, EventUserDefined(5));',
    "last_words": 'SpeakString("last words, there: " + IntToString(GetIsObjectValid(OBJECT_SELF)));',
}
BURNS = "void Burns(object oPC) { ApplyEffectToObject(0, EffectDamage(500), oPC); DelayCommand(2.0, Burns(oPC)); } void main() { Burns(GetEnteringObject()); }"
FURTHER = """void ActionStartConversation(object oObjectToConverseWith, string sDialogResRef="", int bPrivateConversation=FALSE, int bPlayHello=TRUE);
void OpenStore(object oStore, object oPC, int nBonusMarkUp=0, int nBonusMarkDown=0);
object GetWaypointByTag(string sWaypointTag);
void JumpToObject(object oToJumpTo, int nWalkStraightLineToPoint=1);
object GetModuleItemAcquired();
"""


def talk_of(words, does=""):
    """A talk whose first line runs a script, and that can be answered"""
    return gff_of(b"DLG ", EntryList=gff.List([line(words, does, RepliesList=[to(0)]), line("Well.", RepliesList=[])]), ReplyList=gff.List([line("Go on.", EntriesList=[to(1)])]), StartingList=gff.List([to(0)]))


class Further(unittest.TestCase):
    """The hall with Hulda, a wolf and a reaper, and a cellar with a reaper of its own"""
    play, words, setUp, wolf, fights = hall.Plays.play, hall.Plays.words, hall.Plays.setUp, Fought.wolf, Fought.fights
    HULDA, WOLF = "hall/creature/0", "hall/creature/1"

    @classmethod
    def setUpClass(cls):
        BesideAFight.setUpClass.__func__(cls)
        known = cls.files["nwscript.nss"].decode()
        cls.files["nwscript.nss"] = (known + "".join(line for line in FURTHER.splitlines(True) if f" {line.partition('(')[0].split()[-1]}(" not in known)).encode()
        codes = {**{name: f"void main() {{ {code} }}" for name, code in LATER.items()}, "burns": BURNS}
        cls.files |= {f"{name}.nss": code.encode() for name, code in codes.items()}
        for name in codes:
            cls.files[f"{name}.ncs"] = comp.Compiler(cls.files.get, debug_info=False).compile(name)[0]
        cls.files["soul.dlg"] = talk_of("Your soul is mine.")

    def at(self, script="", first="", module=(), below="", temple=False, wolf=(), **more):
        """script: what hangs at the trigger. first: at Hulda's first line. below: at the OnEnter of the cellar. temple: whether the dead come to the cellar"""
        self.done = 0
        reaper = lambda: hall.thing("REAPER", FirstName=text("Reaper"), Conversation=gff.ResRef("soul"))
        people = [hall.thing("KEEPER", FirstName=text("Hulda"), Conversation=gff.ResRef("first")), hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), MaxHitPoints=gff.Short(20), **{name: gff.ResRef(code) for name, code in dict(wolf).items()})]
        self.now.update(hall.rooms(**{"Creature List": [*people, *([] if below else [reaper()])], "TriggerList": [hall.thing("STEP", ScriptOnEnter=gff.ResRef(script))], **more}))
        self.now["first.dlg"] = talk_of("Listen.", first)
        self.now["module.ifo"] = gff_of(b"IFO ", **{name: gff.ResRef(code) for name, code in dict(module).items()})
        self.now["cellar.are"] = gff_of(b"ARE ", Name=text("The cellar"), Tag=gff.CExoString("CELLAR"), OnEnter=gff.ResRef(below))
        spots = [hall.thing("BELOW", 3, 4, XOrientation=gff.Float(0), YOrientation=gff.Float(1)), *([hall.thing("NW_DEATH_TEMPLE", 6, 6, XOrientation=gff.Float(0), YOrientation=gff.Float(1))] if temple else [])]
        self.now["cellar.git"] = gff_of(b"GIT ", **{"WaypointList": gff.List(spots), "Creature List": gff.List([reaper()] if below else [])})

    def steps(self, **given):
        return self.play(["steps", "hall/trigger/0", 5, 5], **given)

    def talks(self):
        return self.play(["uses", self.HULDA, 5, 4])

    def when(self, said, words):
        """After how many seconds something is told"""
        return next((at for at, its, _ in said["lines"] if its == words), None)


@unittest.skipUnless(comp, "needs the compiler")
class WhereAFirstLineLeads(Further):
    """The first line of a talk runs a script, and that one kills whoever listens, or leads them away"""
    def test_whoever_speaks_to_the_dead_is_heard(self):
        self.at(first="kills_who_talks", module={"Mod_OnPlrDeath": "reaps"})
        said = self.talks()
        self.assertEqual((said["talk"]["who"], [one["words"] for one in said["talk"]["open"]]), ("Reaper", ["Go on."]))

    def test_whoever_waits_in_the_next_area_speaks_to_them(self):
        self.at(first="leads_down", below="greets_below")
        said = self.talks()
        self.assertEqual((said["area"], (said["talk"] or {}).get("who")), ("cellar", "Reaper"))

    def test_a_shop_that_opens_in_the_next_area_is_open(self):
        self.at(first="leads_down", below="sells_below")
        said = self.talks()
        self.assertEqual((said["area"], bool(said["shop"])), ("cellar", True))

    def test_the_line_that_kills_is_said_before_they_die(self):
        for name, more in (("somewhere else", {"temple": True}), ("another talk", {"module": {"Mod_OnPlrDeath": "reaps"}})):
            with self.subTest(name):
                self.at(first="kills_who_talks", **more)
                told = [words for words in self.words(self.talks()) if words in ("Hulda says: Listen.", "You die", "You are alive again")]
                self.assertEqual(told, ["Hulda says: Listen.", "You die", "You are alive again"])


@unittest.skipUnless(comp, "needs the compiler")
class WhatIsStillToCome(Further):
    """What a script has put off, or begun in somebody else, when the player or somebody else dies"""
    def test_what_is_left_over_does_not_hold_up_what_they_do_next(self):
        for name, deed in (("a door", ["uses", "hall/door/0", 5, 4]), ("a fight", ["fights", self.WOLF, 5, 4, 0])):
            with self.subTest(name):
                self.at("kills_and_waits")
                self.assertIsNone(self.when(self.steps(), "STEP says: much later"))
                said = self.play(deed)
                self.assertEqual(self.when(said, "STEP says: much later"), 0)
                if name == "a door":
                    self.assertEqual((said["area"], said["went"], self.when(said, "You open Cellar door")), ("cellar", 0, 0))
                else:
                    self.assertEqual((self.when(said, "You attack Wolf"), said["fight"]["at"], said["fight"]["over"]), (0, 2.4, 2.4))

    def test_whoever_is_led_away_meanwhile_does_nothing_where_they_were(self):
        self.at("kills_and_leads")
        self.assertEqual(self.steps()["area"], "hall")
        said = self.play(["uses", "hall/placeable/0", 5, 4])
        self.assertEqual((said["area"], said["wrong"], said["holds"]), ("cellar", "", None))
        self.assertIn("You come to The cellar", self.words(said))
        self.assertEqual([words for words in self.words(said) if "Chest" in words], [])

    def test_nobody_dies_twice_with_one_deed(self):
        """A fire that burns for ever kills them once more with the next deed, and holds nobody for a minute"""
        self.at("burns")
        said = self.steps()
        self.assertEqual((self.words(said).count("You die"), said["fight"]["over"], said["wrong"]), (1, 3, ""))
        said = self.play(["uses", "hall/door/0", 5, 4])
        self.assertEqual((self.words(said).count("You die"), self.words(said).count("You are alive again"), said["wrong"]), (1, 1, ""))
        self.assertLessEqual(max(at for at, *_ in said["lines"]), 10)

    def test_nobody_arrives_before_they_are_up_again(self):
        """What the trap does while they lie there doesn't turn the clock back"""
        self.at("kills_and_resets", temple=True)
        said = self.steps()
        self.assertEqual([self.when(said, words) for words in ("You die", "You press Respawn", "You come to The cellar")], [0, 3, 3])

    def test_what_ends_a_talk_before_the_answer_is_told_once(self):
        self.at("burns")
        self.steps()
        way = self.talks()["talk"]["open"][0]["way"]
        self.assertEqual(self.words(self.play(["says", way])).count("You die"), 1)

    def test_the_game_s_own_scripts_tell_of_what_a_script_did_too(self):
        fields = {"ScriptDamaged": "nw_c2_default6", "ScriptDeath": "nw_c2_default7", "ScriptUserDefine": "counts"}
        for script, number in (("hurts", 1006), ("kills", 1007)):
            with self.subTest(number):
                self.at(script, wolf={"ScriptSpawn": f"wants_{number}", **fields})
                self.assertEqual([words for words in self.words(self.steps()) if "event" in words], [f"Wolf says: event {number}"])

    def test_whoever_is_cleared_away_still_hears_what_came_before(self):
        """What stands in the line before DestroyObject runs, and they are there for it. What stands behind it doesn't"""
        said = "Wolf says: last words, there: 1"
        for script, name, heard in (("kills_and_clears", "ScriptDeath", 1), ("calls_and_clears", "ScriptUserDefine", 1), ("clears_and_calls", "ScriptUserDefine", 0)):
            with self.subTest(script):
                self.at(script, wolf={name: "last_words"})
                told = self.words(self.steps())
                self.assertEqual((told.count(said), told.count("Wolf is gone")), (heard, 1))


@unittest.skipUnless(comp, "needs the compiler")
class SoManyAreGot(Further):
    """"get" counts what they took, also if the module takes it away from them at once, as many a journal or a token does"""
    def told(self, words, module=()):
        row = lambda: gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), Dropable=gff.Byte(1))
        rooms = hall.rooms(**{"Creature List": [hall.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), MaxHitPoints=gff.Short(20), ItemList=gff.List([row()]))],
                              "Placeable List": [hall.thing("BOX", LocName=text("Box"), HasInventory=gff.Byte(1), Useable=gff.Byte(1), ItemList=gff.List([row(), row(), row()]))]})
        self.now.update(rooms)
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_Entry_Area=gff.ResRef("hall"), **{name: gff.ResRef(code) for name, code in dict(module).items()})
        said = playsteps.told(self.now, self.now.get, f"play: get {words}")
        self.assertTrue(said.startswith("PLAYED"), said)
        return said.count("You take Healing draught"), [one.strip() for one in said.split("\n") if "there are only" in one], said.count("You attack Wolf")

    def test_what_the_module_takes_away_was_got_all_the_same(self):
        for words, many in (("the healing draught", 1), ("2 healing draughts", 2)):
            with self.subTest(words):
                self.assertEqual(self.told(words, {"Mod_OnAcquirItem": "eats"})[:2], (many, []))

    def test_all_of_them_are_got_wherever_they_are(self):
        for module in ({}, {"Mod_OnAcquirItem": "eats"}):
            with self.subTest(module):
                self.assertEqual(self.told("all healing draughts", module), (4, [], 1))

    def test_too_few_are_counted_right(self):
        for module in ({}, {"Mod_OnAcquirItem": "eats"}):
            with self.subTest(module):
                self.assertEqual(self.told("5 healing draughts", module), (4, ["(there are only 4 of them here)"], 1))


if __name__ == "__main__":
    unittest.main()
