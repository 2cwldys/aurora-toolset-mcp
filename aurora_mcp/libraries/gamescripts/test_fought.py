"""Tests of the fights while somebody plays (fought.py): nobody throws dice, and all that hangs at a fight happens. The hall of test_playthrough.py, with a wolf in it"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff

import test_playthrough as hall  # noqa: E402
import playsteps  # noqa: E402
from test_enacting import CALLS, GAME, comp, gff_of  # noqa: E402
from test_playsteps import text  # noqa: E402

MORE = """object GetLastKiller();
object GetLastPlayerDied();
object GetLastAttacker(object oAttackee=OBJECT_SELF);
int GetIsDead(object oCreature, int bIgnoreDying=FALSE);
int GetCurrentHitPoints(object oObject=OBJECT_SELF);
void ChangeToStandardFaction(object oCreatureToChange, int nStandardFaction);
effect EffectDeath(int nSpectacularDeath=FALSE, int nDisplayFeedback=TRUE);
effect EffectDamage(int nDamageAmount, int nDamageType=8, int nDamagePower=0);
effect EffectResurrection();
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
    "raises": 'void main() { AssignCommand(GetLastPlayerDied(), JumpToObject(GetWaypointByTag("BELOW"))); }',
}


@unittest.skipUnless(comp, "needs the compiler")
class Fought(unittest.TestCase):
    play, words, sounds = hall.Plays.play, hall.Plays.words, hall.Plays.sounds
    setUp = hall.Plays.setUp

    @classmethod
    def setUpClass(cls):
        hall.Plays.setUpClass.__func__(cls)
        small = cls.files["nwscript.nss"].decode().replace("STRUCTURES 1\n", "STRUCTURES 2\n").replace("STRUCTURE_0 effect\n", f"STRUCTURE_0 effect\n#define ENGINE_STRUCTURE_1 location\n{EVENTS}")
        cls.files["nwscript.nss"] = (small + MORE).encode()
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

    def test_what_if_one_loses_all_fights(self):
        self.wolf()
        asked = next(one for one in self.fights()["asked"] if one["words"] == "Do you win your fights?")
        self.assertEqual((asked["kind"], asked["now"]), ("yes", 1))
        said = self.play(**{"what if": {asked["key"]: 0}})
        self.assertEqual((said["fight"] or {}).get("won", False), False)
        self.assertNotIn("dead", said["things"].get("hall/creature/0", {}))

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


if __name__ == "__main__":
    unittest.main()
