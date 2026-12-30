"""Tests of how people react, from the sentence for make_person to the variables and scripts in the files, for new people and for those who are there. Rooms, people and things are made up"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import aurora_mcp
import jobs
import living
import module_check
import scenes
import test_life
import whole
import wiring
from module_check import load_gff, packed, variables_of


class People(test_life.Calls):
    """make_person in a hall"""
    def call(self, who, **more):
        super().call(who, **more)
        return {str(one["TemplateResRef"]): one for one in self.root["Creature List"]}

    def does(self, who, **more):
        """{who: variables}"""
        return {name: {key: str(value) for key, value in variables_of(one).items()} for name, one in self.call(who, **more).items()}

    def both(self, new, there, line, name):
        """The variables of somebody who is made so, and of somebody who is there and is told so then"""
        first = self.does(new)[name]
        for file in [file for file in self.plan.drv.check.kept if file == f"{name}.utc"]:
            self.plan.drv.check.kept.pop(file)
        self.change(lambda root: root.update({"Creature List": gff.List()}))
        self.call(there)
        at = {str(one["TemplateResRef"]): living.spot_of(one) for one in self.root["Creature List"]}
        second = self.does(line)[name]
        self.assertEqual({str(one["TemplateResRef"]): living.spot_of(one) for one in self.root["Creature List"]}, at, "somebody was moved")
        return first, second

    def change(self, do):
        file = f"{self.area}.git"
        root, kind = load_gff(self.plan.drv.check.kept[file])
        do(root)
        self.plan.drv.check.kept[file] = packed(root, kind)

    def outside(self, name="The Village", door=(5.0, 5.0)):
        """Another area behind a door of the hall"""
        kept, there = self.plan.drv.check.kept, self.plan.new_area(name, "tcave", 6, 6)
        self.plan.shape(there, [{"do": "rooms", "what": "one large room"}])
        self.change(lambda root: root.update({"Door List": gff.List([*root.get("Door List", ()), gff.Struct(8, Tag=gff.CExoString("OUT"), LinkedTo=gff.CExoString("IN"), LinkedToFlags=gff.Byte(1), X=gff.Float(door[0]), Y=gff.Float(door[1]), Z=gff.Float(0),
                                                                                                             Bearing=gff.Float(0), LocName=whole.words("Door"))])}))
        root, kind = load_gff(kept[f"{there}.git"])
        root["WaypointList"] = gff.List([*root.get("WaypointList", ()), living.waypoint("IN", 15.0, 15.0, 0.0, 0.0, {})])
        kept[f"{there}.git"] = packed(root, kind)
        self.plan.shown = lambda area: name if area == there else "The Hall"
        return there

    def chest(self, name, x, y, **more):
        self.change(lambda root: root.update({"Placeable List": gff.List([*root.get("Placeable List", ()), gff.Struct(9, Tag=gff.CExoString("CHEST"), LocName=whole.words(name), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0), Bearing=gff.Float(0),
                                                                                                                      TemplateResRef=gff.ResRef("chest"), OnOpen=gff.ResRef("my_open"), **more)])}))

    def test_who_follows_somebody_comes_down_from_the_stage(self):
        self.call("a guard at the door\na squire who stands at the table")
        squire = next(n for n, one in enumerate(self.root["Creature List"]) if str(one["TemplateResRef"]) == "squire")
        self.change(lambda root: living.lifted(root["Creature List"][squire], 0.8))
        self.assertEqual(self.does("the squire greets dwarves with 'Hail!'")["squire"]["AU_HIGH"][:3], "0.8")
        self.assertNotIn("AU_HIGH", self.does("the squire follows the guard")["squire"])
        self.assertNotIn("VisTransformList", self.root["Creature List"][squire])
        self.assertIn("no longer on it, because they follow somebody", self.text)

    def test_an_opened_chest_is_a_theft(self):
        """"When somebody opens her chest" was told as not used. Now the chest itself tells her"""
        baker = self.does("a baker who calls the guards when somebody opens her chest")["baker"]
        self.assertEqual(baker["AU_REACT_1"], "opened | -> calls guard")
        self.assertIn("no chest stands there that can be opened", self.text)
        self.chest("Iron Chest", 12.0, 12.0, HasInventory=gff.Byte(1))
        self.chest("Painted Chest", 11.0, 12.0, HasInventory=gff.Byte(0))
        self.does("If somebody opens the chest, the baker yells 'Thief!' and calls the guards")
        chest, painted = [(str(one["OnOpen"]), variables_of(one)) for one in self.root["Placeable List"] if str(one["Tag"]) == "CHEST"]
        self.assertEqual((chest, painted), (("au_react", {"AU_NEXT_OPENED": "my_open", "AU_WATCH_1": str(self.root["Creature List"][0]["Tag"])}), ("my_open", {})))
        self.assertIn("watches the Iron Chest at (12, 12)", self.text)
        self.assertIn("When their chest is opened: Thief! / calls guard", self.text)
        self.assertNotIn("m away", self.text)
        self.does("the baker no longer reacts")
        chest = next(one for one in self.root["Placeable List"] if str(one["Tag"]) == "CHEST")
        self.assertEqual((str(chest["OnOpen"]), variables_of(chest)), ("my_open", {}))
        self.change(lambda root: [one.update({"X": gff.Float(38.0), "Y": gff.Float(38.0)}) for one in root["Placeable List"] if str(one["Tag"]) == "CHEST"])
        self.does("If somebody opens the baker's chest, the baker calls the guards")
        self.assertRegex(self.text, r"NOT as said: the baker's chest is \d+ m away from Baker, and nobody sees farther than 20 m")

    def test_a_chest_within_sight(self):
        """"Berta's chest" was the one across the hall, though something else that can be opened stood right beside her"""
        self.call("a baker at the bar", name="Berta")
        x, y = living.spot_of(self.root["Creature List"][0])
        self.chest("Chest", *(2.0 if at > 20 else 38.0 for at in (x, y)), HasInventory=gff.Byte(1))
        self.does("If somebody opens Berta's chest, Berta yells 'Thief!'")
        self.assertRegex(self.text, r"NOT as said: Berta's chest is \d+ m away from Berta, and nobody sees farther than 20 m")
        self.chest("Old Wardrobe", x + 1, y, HasInventory=gff.Byte(1))
        self.change(lambda root: root["Placeable List"][-1].update(Tag=gff.CExoString("WARDROBE")))
        self.does("If somebody opens Berta's chest, Berta yells 'Thief!'")
        self.assertRegex(self.text, r"NOT as said: the Chest at \(\d+, \d+\) is \d+ m away from Berta, too far to see it, so Berta's chest is the Old Wardrobe at")
        self.assertNotIn("berta", self.text.split("NOT as said")[1])
        self.chest("Chest of Drawers", x + 2, y, HasInventory=gff.Byte(1))  # a chest of its own kind comes first
        self.does("If somebody opens Berta's chest, Berta yells 'Thief!'")
        self.assertIn("Berta watches the Chest Of Drawers at", self.text)
        self.assertNotIn("NOT as said", self.text)

    def test_two_change_places(self):
        """"At ten the guards change places": each goes to where the other one stands by day"""
        self.call("two guards at the door")
        before = {str(one["Tag"]): living.spot_of(one) for one in self.root["Creature List"]}
        self.does("At ten the guards change places")
        spots = {str(one["Tag"]): living.spot_of(one) for one in self.root["WaypointList"]}
        self.assertEqual(before, {str(one["Tag"]): living.spot_of(one) for one in self.root["Creature List"]})
        those = {str(one["Tag"]): variables_of(one) for one in self.root["Creature List"]}
        self.assertEqual({one["AU_HOURS_1"] for one in those.values()}, {"10-22"})
        goes = {tag: spots[one["AU_AT_H1"]] for tag, one in those.items()}
        first, second = before
        self.assertEqual((goes[first], goes[second]), (before[second], before[first]))
        self.assertIn("From 10:00 to 22:00: stand in each other's place", self.text)
        self.does("a king who changes places at noon")
        self.assertIn("is alone there, so there is nobody to change places with", self.text)

    # ---- the seven sentences -------------------------------------------------------------------------------------
    def test_whom_the_guard_greets(self):
        line = "greets dwarves with 'Well met, cousin!', and women with 'My lady.'"
        for guard in self.both(f"a guard at the door who {line}", "a guard at the door", f"The guard {line}", "guard"):
            self.assertEqual([guard[f"AU_REACT_{n}"] for n in range(1, int(guard["AU_REACTS"]) + 1)], ["sees dwarf | Well met, cousin!", "sees woman | My lady."])
        self.assertIn("Guard reacts: Greets dwarves: Well met, cousin!; Greets women: My lady.", self.text)

    def test_she_remembers_the_player(self):
        line = "She remembers the player: the second time she says 'You again!', also after a fight or a theft: 'Thief! Out!'"
        for baker in self.both(f"a baker at the table\n{line}", "a baker at the table", f"The baker remembers the player: the second time she says 'You again!', also after a fight or a theft: 'Thief! Out!'", "baker"):
            self.assertEqual({baker[f"AU_REACT_{n}"] for n in range(1, 4)}, {"sees again | You again!", "sees attacker | Thief! Out!", "sees thief | Thief! Out!"})
        one = self.call("remembers the player for ever: the second time she says 'You again!'", name="Baker")["baker"]
        self.assertEqual((int(variables_of(one)["AU_KEEP"]), {str(one[wiring.FIELDS[name]]) for name in ("SEES", "ATTACKED", "HURT", "SPELL", "ROBBED")}), (1, {"au_react"}))

    def test_a_weapon_in_the_hall(self):
        line = "If somebody draws a weapon in the hall, the guards say 'Put that away!', and after ten seconds they attack."
        for guard in self.both(f"two guards at the door\n{line}", "two guards at the door", line, "guard"):
            self.assertEqual((guard["AU_REACT_1"], guard["AU_REACTS"]), ("weapon | Put that away! | -> attacks after 10", "1"))
        self.assertEqual([str(variables_of(one)["AU_REACT_1"]) for one in self.root["Creature List"]], ["weapon | Put that away! | -> attacks after 10"] * 2)

    def test_the_baker_runs_away(self):
        line = "runs away and calls the guards when she is attacked or somebody steals"
        for baker in self.both(f"a baker at the table who {line}", "a baker at the table", f"The baker {line}.", "baker"):
            self.assertEqual(baker["AU_REACT_1"], "attacked or robbed | -> calls guard | -> runs away")
        self.assertIn("Stealing is what a player takes out of their own pockets", self.text)
        self.assertIn("nobody there is called 'guard', so nobody comes when Baker calls: then it runs to the door", self.text)
        self.assertEqual({str(self.root["Creature List"][0][wiring.FIELDS[name]]) for name in ("ATTACKED", "HURT", "SPELL", "ROBBED", "ROUND", "SEES")}, {"au_react"})

    def test_who_follows_and_who_leads(self):
        for dog in self.both("a dog that follows whoever feeds it", "a dog that stands at the door", "The dog follows whoever feeds it", "dog"):
            self.assertEqual(dog["AU_REACT_1"], "fed | -> follows")
        for squire in self.both("a knight at the door\na squire who follows the knight", "a knight at the door\na squire who stands at the table", "the squire follows the knight", "squire"):
            self.assertEqual((squire["AU_DO"], squire["AU_AT"]), ("follow", next(str(one["Tag"]) for one in self.root["Creature List"] if str(one["TemplateResRef"]) == "knight")))
        self.assertIn("Squire reacts: Follows: the knight", self.text)

    def test_the_old_man_leads_to_the_crypt(self):
        self.outside("The Crypt")
        line = "leads the player to the crypt and waits when they fall behind."
        for man in self.both(f"an old man who {line}", "an old man who stands at the table", f"the old man {line}", "old man"):
            self.assertEqual((man["AU_DO"], man["AU_GO"][:9], bool(man["AU_WAIT"] and man["AU_THERE"])), ("lead", "Follow me", True))
            spot, = [one for one in self.root["WaypointList"] if str(one["Tag"]) == man["AU_AT"]]
            self.assertLess(sum(abs(a - b) for a, b in zip(living.spot_of(spot), (5, 5))), 8)  # before the door that leads there
        self.call("the old man leads the player to the moon")
        self.assertIn("NOT as said: nothing here is called 'moon'", self.text)

    def test_noon_and_rain(self):
        self.call("a king who sits on the throne\ntwo guards at the door\nat noon they all come to the table.")
        those = [variables_of(one) for one in self.root["Creature List"]]
        self.assertEqual(({str(one["AU_HOURS_1"]) for one in those}, len({str(one["AU_AT_H1"]) for one in those}), str(those[0]["AU_DO"])), ({"12-14"}, 3, "sit"))
        self.assertIn("All 3 react: From 12:00 to 14:00: s", self.text)
        self.call("When it rains they go inside")
        self.assertIn("they are inside already", self.text)
        self.call("at noon they all come to the door")  # the same hour again, so it takes the place of the first
        self.assertEqual({key for one in self.root["Creature List"] for key in variables_of(one) if key.startswith("AU_HOURS")}, {"AU_HOURS_1"})

    def test_from_the_rain_they_go_through_the_nearest_door(self):
        there = self.outside("The Inn")
        self.call("two guards at the door")
        with mock.patch.object(type(self.plan), "land", lambda plan, area, land=type(self.plan).land: test_life.SimpleNamespace(**{**vars(land(plan, area)), "set": mock.Mock(wraps=land(plan, area).set, interior=area == there)}) if area == self.area else land(plan, area)):
            self.call("When it rains they go inside")
        spots = {str(one["Tag"]) for one in load_gff(self.plan.drv.check.kept[f"{there}.git"])[0]["WaypointList"]}
        for one in self.root["Creature List"]:
            self.assertEqual(str(variables_of(one)["AU_DO_R"]), "stand")
            self.assertIn(str(variables_of(one)["AU_AT_R"]), spots)
        self.assertIn("While it rains: stand inside (The Inn)", self.text)

    def test_the_shop_is_open_from_eight_to_six(self):
        for trader in self.both("a trader at the table, open from eight to six", "a trader at the table", "The shop is open from eight to six.", "trader"):
            self.assertEqual((trader["AU_OPEN"], trader["AU_CLOSED"], "AU_SHOP" in trader), ("8-18", "We are closed. Come back at eight.", False))
        self.assertIn("no store stands there", self.text)
        self.change(lambda root: root.update(StoreList=gff.List([gff.Struct(11, Tag=gff.CExoString("BREAD"), LocName=whole.words("Bread"), XPosition=gff.Float(5), YPosition=gff.Float(5), ZPosition=gff.Float(0))])))
        there = self.outside("The Trader's House")
        trader = self.does("The shop is open from eight to six.")["trader"]
        self.assertEqual((trader["AU_SHOP"], trader["AU_HOURS_1"], trader["AU_DO_H1"]), ("BREAD", "18-8", "stand"))
        self.assertIn(trader["AU_AT_H1"], {str(one["Tag"]) for one in load_gff(self.plan.drv.check.kept[f"{there}.git"])[0]["WaypointList"]})

    def test_the_trader_is_who_has_the_trade(self):
        """By the name, else by the sentence somebody was made from, and not whoever only guards one"""
        self.call("a guard at the door\na baker at the table")
        kept = self.plan.drv.check.kept
        for name, said in (("guard", "a guard who watches the merchant"), ("baker", "Old Marta: a fat innkeeper in a brown dress")):
            root, kind = load_gff(kept[f"{name}.utc"]) if f"{name}.utc" in kept else (gff.Struct(0xFFFFFFFF), "UTC ")
            root["Comment"] = gff.CExoString(f"make_person: {said} | with long red hair")  # what was said later takes nothing away
            kept[f"{name}.utc"] = packed(root, kind)
        self.assertEqual([name for name, one in self.does("the shop is open from eight to six").items() if "AU_OPEN" in one], ["baker"])

    def test_the_baker_is_whoever_was_made_as_one(self):
        """Her name is Berta. "Whoever steals from the baker .." made a second baker, who called the guards while Berta was robbed"""
        self.call("a baker at the table\na guard at the door\na trader at the door")
        kept, those = self.plan.drv.check.kept, {"baker": ("Berta", "make_person: Berta: a baker | with long red hair"), "guard": ("Rolf", "make_person: Rolf: a guard in red"), "trader": ("Odo", "The guard's friend, who loves the baker")}
        for code, (name, said) in those.items():
            root, kind = load_gff(kept[f"{code}.utc"])
            root["Comment"] = gff.CExoString(said)
            kept[f"{name.lower()}.utc"] = packed(root, kind)

        def named(root):
            for one in root["Creature List"]:
                name = those[str(one["TemplateResRef"])][0]
                one["TemplateResRef"], one["Tag"], one["FirstName"] = gff.ResRef(name.lower()), gff.CExoString(name.upper()), whole.words(name)
        self.change(named)
        self.assertEqual([jobs.made_as(kept, one) for one in load_gff(kept[f"{self.area}.git"])[0]["Creature List"]], [["berta", "baker"], ["rolf", "guard"], []])  # what a builder wrote about Odo is none of our words
        does = self.does("Whoever steals from the baker is attacked by the guards")
        self.assertEqual({name: one.get("AU_REACT_1") for name, one in does.items()}, {"berta": "robbed | -> calls rolf", "rolf": None, "odo": None})
        self.assertIn("Berta reacts: When robbed: calls Rolf", self.text)
        self.assertEqual(self.does("Odo bows to the baker")["odo"]["AU_REACT_1"], "sees @berta | *bows*")
        self.assertIn("Sees Berta: *bows*", self.text)

    # ---- nothing is lost -------------------------------------------------------------------------------------------
    def test_scripts_of_the_user_run_first(self):
        self.call("a guard at the door")
        own = {field: f"my_{name.lower()}" for name, field in wiring.FIELDS.items()} | {"ScriptHeartbeat": "my_beat"}
        self.change(lambda root: root["Creature List"][0].update({field: gff.ResRef(name) for field, name in own.items()}))
        self.call("the guard greets dwarves with 'Hail!', and runs away when he is attacked")
        guard = self.root["Creature List"][0]
        values = {name: str(value) for name, value in variables_of(guard).items()}
        for name in ("SEES", "ATTACKED", "HURT", "SPELL", "ROUND"):
            self.assertEqual((str(guard[wiring.FIELDS[name]]), values[f"AU_NEXT_{name}"]), ("au_react", f"my_{name.lower()}"))
        self.assertEqual((str(guard["ScriptHeartbeat"]), values["AU_NEXT"], str(guard["ScriptDisturbed"])), ("au_life", "my_beat", "my_robbed"))  # nobody needs that one
        self.call("the guard no longer reacts to anything")
        guard = self.root["Creature List"][0]
        self.assertEqual({field: str(guard[field]) for field in own}, own)
        self.assertEqual([name for name in variables_of(guard) if name.startswith("AU_")], [])

    def test_another_reaction_goes_past_a_script_that_came_later(self):
        """A text for when somebody dies stands in front of ours. Taken for one of the user's, it would run ours, and ours would run it"""
        self.enterContext(mock.patch.object(module_check, "CHAINS", [*module_check.CHAINS, {"au_later": "LATER"}]))
        ogre = gff.Struct(4, ScriptDeath=gff.ResRef("nw_c2_default7"))
        for words in ("dies | Argh!", "dies | Mama!"):
            wiring.off(ogre)
            wiring.on(ogre, wiring.numbered([words]))
            module_check.in_front(ogre, "ScriptDeath", "au_later")
        self.assertEqual(module_check.scripts_of(ogre, "ScriptDeath"), ["au_react", "au_later", "nw_c2_default7"])
        wiring.off(ogre)
        self.assertEqual(module_check.scripts_of(ogre, "ScriptDeath"), ["au_later", "nw_c2_default7"])

    def test_who_does_something_else_still_reacts(self):
        self.call("a king who sits on the throne and greets dwarves with 'Hail!'")
        king = self.does("the king dances")["king"]
        self.assertEqual((king["AU_DO"], king["AU_REACT_1"], str(self.root["Creature List"][0]["ScriptOnNotice"])), ("dance", "sees dwarf | Hail!", "au_react"))
        self.assertLessEqual({"au_react.ncs", "au_life.ncs"}, set(self.plan.drv.check.kept))

    def test_one_more_reaction_leaves_the_others(self):
        self.call("a guard at the door who greets dwarves with 'Hail!'")
        self.call("greets elves with 'Hm.'", name="Guard")
        guard = self.does("the guard greets dwarves with 'You!'")["guard"]
        self.assertEqual({guard["AU_REACT_1"], guard["AU_REACT_2"], guard["AU_REACTS"]}, {"sees elf | Hm.", "sees dwarf | You!", "2"})

    def test_what_is_taken_away_is_told(self):
        self.call("a guard at the door who greets dwarves with 'Hail!' and elves with 'Hm.'")
        self.call("the guard no longer greets dwarves")
        self.assertIn("Guard no longer: Greets dwarves: Hail!", self.text)
        self.assertNotIn("no reactions are left", self.text)
        self.call("the guard no longer reacts to anything")
        self.assertIn("Guard no longer: Greets elves: Hm.; no reactions are left", self.text)

    def test_at_night_they_go_home(self):
        self.call("a baker at the table")
        self.outside("The Baker's House")
        self.call("at night Baker goes home")
        one, = self.root["Creature List"]
        self.assertEqual((str(variables_of(one)["AU_HOURS_1"]), str(variables_of(one)["AU_DO_H1"])), ("20-6", "stand"))

    def test_a_seat_is_left_through_the_reactions_first(self):
        """A dog that sits and is fed: the click asks for food, then lets it stay seated, then runs the script of the user"""
        self.call("a king who sits on the throne")
        self.change(lambda root: root["Creature List"][0].update(ScriptDialogue=gff.ResRef("my_talk")))
        self.call("the king sits on the throne")
        self.call("the king follows whoever feeds him")
        king = self.root["Creature List"][0]
        self.assertEqual((str(king["ScriptDialogue"]), str(variables_of(king)["AU_NEXT_TALK"]), str(variables_of(king)["AU_TALK_NEXT"])), ("au_react", "au_talk", "my_talk"))

    def test_what_is_not_understood_is_named(self):
        self.call("a guard at the door who greets tall plumbers with 'Leaky?'")
        self.assertIn("Not used: \"greets tall plumbers with 'Leaky?'\".", self.text)
        self.call("She greets dwarves with 'Hail!'")
        self.assertIn("NOT as said: it isn't said who that is", self.text)
        self.call("the guard bows to the queen")
        self.assertIn("nobody there is called 'queen' yet", self.text)

    def test_the_card_tells_it(self):
        guard = self.call("a guard at the door who greets dwarves with 'Hail!'")["guard"]
        self.assertEqual(scenes.told_of(guard), [["Greets dwarves", "Hail!"]])
        shown = gff.Struct(4)
        life = aurora_mcp.shelf.life()
        life.seen(shown, life.first("a trader, open from eight to six, greets elves with 'Hm.', and at noon she sits at the table"))
        self.assertEqual(scenes.told_of(shown), [["Greets elves", "Hm."], ["From 12:00 to 14:00", "sit at the table"], ["Shop open", "from 8:00 to 18:00"]])
        self.assertIsNone(life.without(life.first("When it rains they go inside")))

    def test_who_makes_music_has_free_hands(self):
        """A bard had the rapier in the hand that plays the lute"""
        for line, who in (("a bard who plays the lute at the fire", "a bard without a weapon"), ("a bard who sits at the table", "a bard"), ("a bard with a dagger who sings", "a bard with a dagger"), ("a guard who plays the flute", "a guard")):
            self.assertEqual(living.without(line), who)


for name in [name for name in dir(test_life.Calls) if name.startswith("test_")]:  # those run in test_life.py
    setattr(People, name, None)


class Layer(unittest.TestCase):
    def test_off_leaves_what_was_there(self):
        entry = gff.Struct(4, ScriptOnNotice=gff.ResRef("nw_c2_default2"), ScriptHeartbeat=gff.ResRef("nw_c2_default1"), ScriptDialogue=gff.ResRef(""))
        living.with_variables(entry, {"MINE": 3})
        before = {name: str(value) for name, value in entry.items() if name != "VarTable"}
        wiring.on(entry, values := wiring.numbered(["sees dwarf | Hail!", "fed | -> follows"]))
        self.assertEqual((str(entry["ScriptOnNotice"]), str(entry["ScriptHeartbeat"]), str(variables_of(entry)["AU_NEXT_SEES"]), "AU_NEXT_TALK" in variables_of(entry)), ("au_react", "au_life", "nw_c2_default2", False))
        self.assertEqual({name: str(value) for name, value in wiring.off(entry).items()}, {name: str(value) for name, value in values.items()})
        self.assertEqual(({name: str(entry[name]) for name in before}, {name: int(value) for name, value in variables_of(entry).items()}), (before, {"MINE": 3}))


if __name__ == "__main__":
    unittest.main()
