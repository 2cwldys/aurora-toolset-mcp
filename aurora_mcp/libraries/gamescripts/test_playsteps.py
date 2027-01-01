"""Tests of playsteps.py: an agent plays a small module from words, and is told what came of it or why a step can't be done"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402,F401  it opens the shelf
import playsteps  # noqa: E402
import playthrough  # noqa: E402
import test_playthrough  # noqa: E402  its tests run in their own file only
import test_smallgame  # noqa: E402
from creatures import text  # noqa: E402
from module_check import packed  # noqa: E402
from nwn import gff  # noqa: E402
from test_enacting import comp, gff_of  # noqa: E402


def world():
    """The small game with a module to play in, for kept.py: Hulda and her talk, a locked chest and its key, a wolf, a trigger, and a door to the cellar"""
    test_playthrough.Plays.setUpClass()
    thing = test_playthrough.thing
    people = [thing("KEEPER", FirstName=text("Hulda"), Conversation=gff.ResRef("bed")), thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1), ChallengeRating=gff.Float(2), MaxHitPoints=gff.Short(20), ScriptDeath=gff.ResRef("howls"),
                                                                                             ItemList=gff.List([gff.Struct(0, TemplateResRef=gff.ResRef("zz_potion"), BaseItem=gff.Int(49), LocalizedName=text("Healing draught"), Dropable=gff.Byte(1))]))]
    files = {**test_playthrough.Plays.files, **test_playthrough.rooms(**{"Creature List": people}), "howls.nss": b'void main() { SpeakString("Aooo"); }'}
    files["howls.ncs"] = comp.Compiler(files.get, debug_info=False).compile("howls")[0]
    game = test_smallgame.world().with_files({"nwscript.nss": files.pop("nwscript.nss")})  # a compiled script knows the functions of the game by their numbers
    return game._replace(module={**files, "module.ifo": gff_of(b"IFO ", Mod_Entry_Area=gff.ResRef("hall"), Mod_Entry_X=gff.Float(1), Mod_Entry_Y=gff.Float(1))})


@unittest.skipUnless(comp, "needs the compiler")
class Told(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_playthrough.Plays.setUpClass()

    def setUp(self):
        self.enterContext(mock.patch.dict(playthrough.GAMES, clear=True))
        self.now = {**test_playthrough.Plays.files, "module.ifo": gff_of(b"IFO ", Mod_Entry_Area=gff.ResRef("hall"), Mod_Entry_X=gff.Float(1), Mod_Entry_Y=gff.Float(1))}

    def play(self, words, way=None):
        return playsteps.told(self.now, self.now.get, words, way).split("\n")

    def test_a_talk_is_played_and_every_answer_is_seen_with_the_reason_why_one_is_hidden(self):
        said = self.play("play: talk to Hulda, 1")
        self.assertEqual(said[:10], ["PLAYED, all 2 steps.", "Begins in The hall", "1. talk to Hulda", "  Hulda: A bed? It is 60 gold.", "    1 Yes.", "    2 Who are you?", '    (hidden: "Bye, Hulda.", for met says no)', "2. 1",
                                    "  New in your journal: The old mill", "  You lose 60 gold, and Hulda has it now"])
        self.assertIn("  after 2 s: Hulda says: Upstairs!", said)
        self.assertIn("Now: in The hall with 40 gold. Bag: empty.", said)
        self.assertIn("Journal: The old mill (done): The mill is safe.", said)

    def test_the_same_in_the_words_of_the_answer_and_with_more_gold(self):
        self.assertIn("Now: in The hall with 440 gold. Bag: empty.", self.play("play: with 500 gold > speak with the keeper > say yes"))
        self.assertIn("Taken for granted: With how much gold do you begin? 500.", self.play("play: with 500 gold"))

    def test_an_answer_is_known_by_its_words_alone(self):
        said = self.play("play: talk to Hulda, who are you, go to the hall")
        self.assertEqual((said[0], said[7]), ("PLAYED, all 3 steps.", "2. who are you"))
        self.assertEqual(said[said.index("3. go to the hall") + 1], "  (they are there already)")
        self.assertIn("(hidden:", self.play("play: talk to Hulda")[6])

    def test_a_game_goes_on_and_a_change_in_between_is_in_it(self):
        self.play("play: take rusty key; open the chest; take all")
        self.now.update(test_playthrough.rooms(**{"Creature List": [test_playthrough.thing("KEEPER", FirstName=text("Berta"), Conversation=gff.ResRef("bed"))]}))
        said = self.play("play on: talk to Berta")
        self.assertEqual((said[1:3], said[-2]), (["1. talk to Berta", "  Berta: A bed? It is 60 gold."], "Now: in The hall with 100 gold. Bag: Rusty key, Healing draught."))
        playthrough.GAMES.clear()
        self.assertEqual(self.play("play on: 1"), ['NOT DONE: no game is going on. Begin with "play: ..."'])

    def test_what_is_in_the_bag_is_looked_at_and_used(self):
        thing, casts = test_playthrough.thing, lambda what: gff.List([gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(what), CostValue=gff.Word(13))])
        self.now.update(test_playthrough.rooms(List=[thing("BELL", LocalizedName=text("Little bell"), DescIdentified=text("It calls the cat."), PropertiesList=casts(335)), thing("DUST", LocalizedName=text("Fairy dust"), PropertiesList=casts(329))]))
        said = self.play("play: take little bell; take fairy dust; look at the little bell; use the little bell; use the fairy dust on Tom; look at Fairy dust")
        self.assertEqual(said[0], "PLAYED, all 6 steps.")
        self.assertIn("  It says: It calls the cat.", said)
        self.assertIn("  (unseen) You use Little bell", said)
        self.assertIn("  (unseen) You use Fairy dust on Tom", said)
        self.assertEqual(said[said.index("6. look at Fairy dust") + 1], "  Nothing stands on it.")
        self.assertIn("is in the bag, and that can only be done with what is here", self.play("play: take little bell; talk to little bell")[0])
        said = self.play("play: take fairy dust; use fairy dust; use fairy dust on the ground; use fairy dust on myself")
        self.assertEqual([line for line in said if "You use" in line], ["  (unseen) You use Fairy dust on the ground"] * 2 + ["  (unseen) You use Fairy dust on yourself"])

    def test_a_shop_asks_what_a_thing_is_worth_and_not_more(self):
        """Cost has the additional cost in it already, and Play asked for both"""
        potion = lambda **costs: test_playthrough.gff_of(b"UTI ", LocalizedName=text("Healing draught"), Tag=gff.CExoString("DRAUGHT"), **{name: gff.Dword(many) for name, many in costs.items()})
        for costs, asks in (({"Cost": 30, "AddCost": 20}, 60), ({"Cost": 0, "AddCost": 20}, 40), ({"Cost": 30}, 60), ({"Cost": 33}, 66)):
            self.now["zz_potion.uti"] = potion(**costs)
            world = test_playthrough.playthrough
            fields = world.fields_in(self.now["zz_potion.uti"])
            self.assertEqual(world.asked_for(fields, 200), asks)
        self.assertEqual([world.asked_for({"Cost": worth}, 150) for worth in (33, 1, 3, 0)], [50, 2, 5, 1])  # as make_shop says it: Play asked for 49, 1 and 4

    def test_something_is_put_into_a_chest(self):
        self.now |= test_smallgame.functions()
        self.now["puts.nss"] = b"""void main() { if (GetInventoryDisturbType() != INVENTORY_DISTURB_TYPE_ADDED) return;
            SpeakString(GetName(GetLastDisturbed()) + " leaves " + GetName(GetInventoryDisturbItem()) + " here"); if (GetTag(GetInventoryDisturbItem()) == "BELL") ActionGiveItem(GetInventoryDisturbItem(), GetLastDisturbed()); }"""
        self.now["puts.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile("puts")[0]
        self.now.update(test_playthrough.rooms(List=[test_playthrough.thing("BELL", LocalizedName=text("Little bell")), test_playthrough.thing("DUST", LocalizedName=text("Fairy dust"))]))
        root, form = playthrough.load_gff(self.now["hall.git"])
        chest = next(one for one in root["Placeable List"] if int(one.get("HasInventory", 0)))
        chest["OnInvDisturbed"], chest["Locked"] = gff.ResRef("puts"), gff.Byte(0)
        self.now["hall.git"] = packed(root, form)
        said = self.play("play: take little bell; take fairy dust; open the chest; put the fairy dust into the chest; put little bell in it")
        self.assertEqual(said[0], "PLAYED, all 5 steps.")
        self.assertIn("  You put Fairy dust into Chest", said)
        self.assertIn("Fairy dust", said[said.index("  You put Little bell into Chest"):][-1] + " ".join(line for line in said if line.startswith("  In it:")))
        self.assertTrue(any(line.endswith("leaves Little bell here") for line in said))
        self.assertIn("Bag: Little bell.", next(line for line in said if line.startswith("Now:")))
        self.assertIn('there is no "moon" in the bag', self.play("play: open the chest; put the moon into it")[0])
        self.assertIn("no chest is open", self.play("play: take little bell; put little bell into it")[0])

    def test_from_one_area_into_another(self):
        said = self.play("play: go to the cellar")
        self.assertEqual(said[2:5], ["1. go to the cellar", "  You open Cellar door", "  You come to The cellar"])
        self.assertEqual(self.play("play: in the cellar, go to the hall")[0], "NOT DONE, step 1 of 1: no door and no way out leads to The hall from here. From here one comes to: nowhere.")

    def test_what_cannot_be_done_says_why_and_what_there_is(self):
        for words, why in {"open the vault": 'nobody and nothing here is called "the vault". There is: ', "talk to Hulda, 7": "there is no answer 7, only 2", "1": "nobody is asking anything, so there is no answer 1", "buy bread": "no shop is open",
                           "take all": "nothing is open from which", "talk to Hulda, say never": '"never" is none of the answers', "go to the moon": 'nobody and nothing here is called "the moon"'}.items():
            with self.subTest(words):
                said = self.play(f"play: {words}")
                self.assertRegex(said[0], rf"^NOT DONE, step \d of {words.count(',') + 1}: ")
                self.assertIn(why, said[0])
                self.assertIn("Now: in The hall with 100 gold. Bag: empty.", said)  # and where they stand by then

    def test_a_wall_in_between_counts(self):
        asked = []
        said = self.play("play: talk to Hulda", way=lambda *what: asked.append(what))  # nobody can tell
        self.assertEqual((said[0], asked), ("PLAYED.", [("hall", (1.0, 1.0), (5.0, 5.0))]))
        said = self.play("play: talk to Hulda", way=lambda *_: [])
        self.assertIn("no way leads from 1, 1 to Hulda at 5, 5", said[0])

    def test_a_trigger_is_looked_after_while_time_goes_by(self):
        """Only the module had a heartbeat in Play, so no wave of an ambush ever came: those are sent by the trigger's own"""
        self.now |= test_smallgame.functions()
        self.now["beats.nss"] = b"""void main() { if (GetCurrentlyRunningEvent() == EVENT_SCRIPT_TRIGGER_ON_HEARTBEAT) SpeakString("Another wave"); }"""
        self.now["beats.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile("beats")[0]
        self.stands(TriggerList=[test_playthrough.thing("AMBUSH", ScriptHeartbeat=gff.ResRef("beats"))])
        self.assertEqual(sum(line.endswith("Another wave") for line in self.play("play: wait 13 seconds")), 2)

    def test_a_locked_door_on_the_way_is_not_walked_through(self):
        """Only the door that one goes to was asked whether it is locked. What lies behind another one was reached all the same"""
        door = test_playthrough.thing("INNER", LocName=text("Inner door"), Locked=gff.Byte(1), KeyRequired=gff.Byte(1), KeyName=gff.CExoString("KEY"))
        door["X"], door["Y"] = gff.Float(3), gff.Float(3)
        self.stands(**{"Door List": [door], "Creature List": [test_playthrough.thing("KEEPER", FirstName=text("Hulda"), Conversation=gff.ResRef("bed"))]})
        way = lambda area, start, goal, shut=(): [] if shut else [start, goal]
        said = self.play("play: talk to Hulda", way=way)
        self.assertIn("Inner door is locked, and the way to Hulda leads through it", said[0])
        around = lambda area, start, goal, shut=(): [start, (9.0, 1.0), goal] if shut else [start, goal]
        self.assertEqual(self.play("play: talk to Hulda", way=around)[0], "PLAYED.")

    def test_what_is_wrong_in_the_module_is_counted_and_an_empty_purse_is_not(self):
        self.assertEqual(self.play("play: open old door")[0], "PLAYED, but look at the line with WRONG.")
        self.assertEqual(self.play("play: open the chest")[:4], ["PLAYED, but it came to nothing.", "Begins in The hall", "1. open the chest", '  Chest is locked. The key has the tag "KEY"'])
        self.now.update(test_playthrough.rooms(List=[]))
        self.assertIn('  WRONG: Chest is locked. The key has the tag "KEY", and no item of the module has it', self.play("play: open the chest"))

    def test_without_a_step_one_reads_who_and_what_is_there(self):
        said = self.play("play")
        self.assertEqual(said[1], "Begins in The hall")
        for name in ("Hulda (creature)", "Cellar door (door)", "Chest (placeable)", "Rusty key (item)"):
            self.assertIn(name, said[2])


    # ---- what a second pair of eyes has found --------------------------------------------------------------------
    def hangs(self, **scripts):
        for name, code in scripts.items():
            self.now[f"{name}.nss"] = f"void main() {{ {code} }}".encode()
            self.now[f"{name}.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile(name)[0]

    def stands(self, **rows):
        self.now.update(test_playthrough.rooms(**rows))

    def test_what_lies_on_the_ground_is_taken_once(self):
        said = self.play("play: take rusty key, take rusty key")
        self.assertEqual(said[0], 'NOT DONE, step 2 of 2: "rusty key" is in the bag, and that can only be done with what is here.')
        self.assertIn("Now: in The hall with 100 gold. Bag: Rusty key.", said)

    def test_an_answer_is_meant_by_whole_words_and_named(self):
        line = lambda words, n: gff.Struct(0, Text=text(words), EntriesList=gff.List([]))
        self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=gff.List([gff.Struct(0, Text=text("Will you help?"), RepliesList=gff.List([gff.Struct(n, Index=gff.Dword(n), Active=gff.ResRef("")) for n in range(2)]))]),
                                     ReplyList=gff.List([line("I know, I will help.", 0), line("No, never.", 1)]), StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))
        self.assertIn("  (the answer: No, never.)", self.play("play: talk to Hulda, say no"))
        self.assertIn("  (the answer: I know, I will help.)", self.play("play: talk to Hulda, say help"))
        for words in ("say No, never.", "no, never", 'say "No, never."'):  # with its comma
            said = self.play(f"play: talk to Hulda, {words}")
            self.assertEqual((said[0], any("(the answer" in one for one in said)), ("PLAYED, all 2 steps.", False), words)
        self.assertIn("none of the answers", self.play("play: talk to Hulda, say ever")[0])

    def test_a_door_is_closed_and_a_place_is_not_left_by_the_way(self):
        self.stands(**{"Door List": [test_playthrough.thing("PLAIN", LocName=text("Pantry door"))]})
        said = self.play("play: open the pantry door, close the pantry door, close the pantry door")
        self.assertEqual([one for one in said if "Pantry" in one or "already" in one], ["  You open Pantry door", "  You close Pantry door", "  (it is closed already)"])
        self.assertIn('say where to: "go to AREA"', self.play("play: leave the hall")[0])
        self.assertIn("  (nothing was open, and nobody was talking any more)", self.play("play: leave"))
        self.assertIn("  (that wasn't open)", self.play("play: close the shop door"))

    def test_what_is_not_played_says_so(self):
        for words, why in {"sell the key": '"sell" isn\'t played here', "cast light": '"cast" isn\'t played here', "talk to Hulda, with 5 gold": "is said first", "use the shelf": "Shelf can't be used: its Useable is off"}.items():
            self.stands(**{"Placeable List": [test_playthrough.thing("SHELF", LocName=text("Shelf"))]})
            self.assertIn(why, self.play(f"play: {words}")[0], words)
        self.play("play: talk to Hulda, 1")
        self.assertIn("is said first", self.play("play on: with 5 gold")[0])
        self.assertIn("Now: in The hall with 40 gold. Bag: empty.", self.play("play on"))  # and nothing of it is forgotten

    def test_a_sign_can_be_talked_to(self):
        self.hangs(reads='SpeakString("Beware of the dog");')
        self.stands(**{"Placeable List": [test_playthrough.thing("SIGN", LocName=text("Old sign"), Useable=gff.Byte(1), OnUsed=gff.ResRef("reads"))]})
        self.assertTrue(any("Beware of the dog" in one for one in self.play("play: talk to the old sign")))

    def test_whoever_begins_nowhere_is_told(self):
        for entry, why in ((None, "nothing says where players begin"), ("attic", "players begin in the area attic, and that is not there")):
            self.now["module.ifo"] = gff_of(b"IFO ", **({"Mod_Entry_Area": gff.ResRef(entry)} if entry else {}))
            said = self.play("play")
            self.assertEqual((said[0], said[1]), ("PLAYED, but look at the line with WRONG.", "Begins in The cellar"))
            self.assertIn(why, said[2])
        self.assertEqual(self.play("play: in the hall")[0], "PLAYED.")  # whoever says where they begin means it

    def two_doors(self, first="", **more):
        """Two doors to the cellar, the first of them locked"""
        door = lambda tag, name, **its: test_playthrough.thing(tag, LocName=text(name), LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2), **its)
        return {"Door List": [door("FRONT", "Front door", Locked=gff.Byte(1), KeyRequired=gff.Byte(1), KeyName=gff.CExoString("KEY")), door("BACK", "Back door")]}

    def test_another_door_is_tried(self):
        self.stands(**self.two_doors())
        said = self.play("play: go to the cellar")
        self.assertEqual((said[0], [one for one in said if "door" in one or "come" in one]), ("PLAYED.", ['  Front door is locked. The key has the tag "KEY"', "  You open Back door", "  You come to The cellar"]))

    def test_the_first_line_says_which_step_came_to_nothing(self):
        self.stands(**{"Creature List": [test_playthrough.thing("WOLF", FirstName=text("Wolf"), FactionID=gff.Word(1)), test_playthrough.thing("DEAD", FirstName=text("Old Tom"), IsDead=gff.Byte(1))]})
        self.assertEqual(self.play("play: talk to the wolf")[0], "PLAYED, but it came to nothing.")
        self.assertEqual(self.play("play: take rusty key, talk to old Tom")[0], "PLAYED, all 2 steps, but step 2 came to nothing.")
        self.assertEqual(self.play("play: talk to the wolf, open old door, take rusty key, talk to Tom")[0], "PLAYED, all 4 steps, but the steps 1 and 4 came to nothing, and look at the line with WRONG.")

    def test_a_shop_beside_a_talk_is_closed_by_its_name_and_no_number_buys(self):
        line = lambda words: gff.Struct(0, Text=text(words), Script=gff.ResRef("sells"), EntriesList=gff.List([]))
        self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=gff.List([gff.Struct(0, Text=text("Look around."), Script=gff.ResRef("sells"), RepliesList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))]),
                                     ReplyList=gff.List([gff.Struct(0, Text=text("Thanks."), EntriesList=gff.List([]))]), StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))
        said = self.play("play: talk to Hulda, close the shop, thanks")
        self.assertEqual((said[0], "For sale" in " ".join(said[said.index("2. close the shop"):])), ("PLAYED, all 3 steps.", False), said)
        said = self.play("play: talk to Hulda, 1, 1")
        self.assertIn('"buy 1" buys', said[0])
        self.assertIn("Now: in The hall with 100 gold. Bag: empty.", said)
        self.assertIn("  You buy Healing draught for 60 gold", self.play("play on: buy 1"))

    def test_loot_opens_and_takes_and_a_name_counts_before_a_verb(self):
        self.stands(**{"Door List": [test_playthrough.thing("BEDS", LocName=text("Rest room"))]})
        said = self.play("play: take rusty key, loot the chest, rest room")
        self.assertEqual((said[0], said[-2]), ("PLAYED, all 3 steps.", "Now: in The hall with 100 gold. Bag: Rusty key, Healing draught."))
        self.assertIn("  You open Rest room", said)
        self.assertIn('"rest" isn\'t played here', self.play("play: rest")[0])

    def test_a_goal_that_a_script_has_given_a_door_counts(self):
        self.now["nwscript.nss"] += b"void SetTransitionTarget(object oTransition, object oTarget);\n"
        self.hangs(warns='SetTransitionTarget(GetObjectByTag("BLIND"), GetWaypointByTag("BELOW"));')
        self.stands(**{"Door List": [test_playthrough.thing("BLIND", LocName=text("Old door"))]})
        self.assertIn("no way out leads to The cellar", self.play("play: go to the cellar")[0])
        self.assertIn("  You come to The cellar", self.play("play: step on STEP, go to the cellar"))

    def called(self, **areas):
        for code, name in areas.items():
            self.now[f"{code}.are"] = gff_of(b"ARE ", Name=text(name), Tag=gff.CExoString(code.upper()))
            self.now.setdefault(f"{code}.git", gff_of(b"GIT "))

    def test_a_whole_name_counts_before_a_part_of_an_area(self):
        self.called(cellar="Cellar of Hulda")
        self.assertIn("Now: in The hall with 100 gold. Bag: empty.", self.play("play: go to Hulda"))
        self.assertIn("  You come to Cellar of Hulda", self.play("play: go to the cellar"))

    def test_of_several_areas_the_one_that_can_be_reached(self):
        self.called(attic="The inn, attic", cellar="The inn, first floor")
        said = self.play("play: go to inn")
        self.assertEqual((said[0], said[3]), ("PLAYED.", "  (to The inn, first floor, the nearest of 2 areas with these words)"))
        self.assertEqual(self.play("play: go to the inn, first floor, 1")[2:5], ["1. go to the inn, first floor", "  You open Cellar door", "  You come to The inn, first floor"])
        self.assertIn("leads to The inn, attic from here", self.play('play: go to "The inn, attic"')[0])

    def test_names_with_a_comma_or_then_are_one_name(self):
        self.stands(**{"Creature List": [test_playthrough.thing("BAKER", FirstName=text("Hulda, the Baker")), test_playthrough.thing("LO", FirstName=text("Then Lo"))]})
        for words in ("talk to Hulda, the Baker", "talk to Then Lo", "Hulda, the Baker"):
            said = self.play(f"play: {words}, use the shelf")
            self.assertEqual((said[2], said[4]), (f"1. {words}", "2. use the shelf"), words)

    def test_of_two_with_one_name_the_one_whom_a_way_reaches(self):
        self.stands(**{"Creature List": [test_playthrough.thing("ONE", 2, 1, FirstName=text("Guard"), Conversation=gff.ResRef("bed")), test_playthrough.thing("TWO", 9, 9, FirstName=text("Guard"), Conversation=gff.ResRef("bed"))]})
        said = self.play("play: talk to the guard", way=lambda _, start, goal: [] if goal == (2, 1) else [start, goal])
        self.assertEqual((said[0], said[3]), ("PLAYED.", "  (one of 2, the nearest to which a way leads. The tags of the others: ONE)"))
        self.assertEqual(self.play("play: talk to ONE", way=lambda _, start, goal: [])[0].partition(", 1 to")[0], "NOT DONE, step 1 of 1: no way leads from 1")

    def outline(self, tag, x, script, **more):
        corners = [gff.Struct(3, PointX=gff.Float(a), PointY=gff.Float(b), PointZ=gff.Float(0)) for a, b in ((0, 0), (1, 0), (1, 9), (0, 9))]
        return test_playthrough.thing(tag, x, 0, LocalizedName=text(tag.title()), ScriptOnEnter=gff.ResRef(script), Geometry=gff.List(corners), **more)

    def test_what_lies_on_the_way_happens(self):
        straight = lambda _, start, goal: [start, goal]
        self.stands(TriggerList=[self.outline("CARPET", 2, "warns"), self.outline("PIT", 30, "falls")])
        said = self.play("play: talk to Hulda, go to Hulda", way=straight)
        self.assertEqual(sum("(on the way onto Carpet, at 2, 2)" in one for one in said), 1, said)
        self.assertTrue(any("Mind the step!" in one for one in said))
        self.stands(TriggerList=[self.outline("PIT", 2, "falls")])
        said = self.play("play: talk to Hulda", way=straight)
        self.assertEqual(said[0], "NOT DONE, step 1 of 1: on the way to Hulda one steps on Pit, and that leads to The cellar, 3, 4.")
        self.assertFalse(any("on the way" in one for one in self.play("play: talk to Hulda")))  # where nobody knows the ground


if __name__ == "__main__":
    unittest.main()
