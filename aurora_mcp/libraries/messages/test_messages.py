"""Tests of texts for the screen: what a sentence means, what is hung into an area, that what stood there before comes back, and what a wish has to have. All on paper, with the small game.
What the script does with it is tested in test_showing.py, how it looks on the page in the engine's test_page.py"""
import sys
import types
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]
import test_harness  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import find_game  # noqa: E402, F401
import paper  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402

shelf.load()
import demands  # noqa: E402
import noticed  # noqa: E402
import notices  # noqa: E402
import posting  # noqa: E402
from module_check import load_gff, scripts_of, variables_of  # noqa: E402
from nwn import gff  # noqa: E402


class Words(unittest.TestCase):
    def one(self, said):
        some = notices.read(said)
        self.assertEqual(len(some), 1, said)
        self.assertEqual(some[0].lost, (), said)
        return some[0]

    def test_when_and_at_what(self):
        for said, when, of in (("when somebody enters: \"Hm.\"", "enter", ""), ("when they open the chest, \"Hm.\" floats over their head", "opened", "the chest"), ("when the lever is pulled \"Hm.\"", "used", "the lever"),
                               ("\"Hm.\" when the ogre dies", "dies", "the ogre"), ("when the crate is destroyed 'Hm.'", "broken", "the crate"), ("on entering the crypt \"Hm.\"", "enter", "the crypt"), ("when they leave \"Hm.\"", "leave", ""),
                               ("a text at the bridge: \"Hm.\"", "", "the bridge"), ("when the player steps onto the old bridge show \"Hm.\"", "enter", "the old bridge"), ("the players see \"Hm.\" when they reach room 3", "enter", "room 3"),
                               ("popup text \"Hm.\" at the start", "", ""), ("when somebody walks into the tavern: The fire is warm.", "enter", "the tavern")):
            one = self.one(said)
            self.assertEqual((one.when, one.of), (when, of), said)

    def test_how_and_where_on_the_screen(self):
        for said, how, at, chat in (("in the middle of the screen", "", "middle", ""), ("at the top", "", "top", ""), ("in the upper right corner", "", "top right", ""), ("at the bottom, also in the chat", "", "bottom", "1"), ("over their head", "above", "", ""),
                                    ("as a thought, not in the chat", "above", "", "0"), ("in a window", "window", "", ""), ("on a black screen", "black", "", ""), ("in the chat only", "chat", "", "1"), ("as a server message", "chat", "", "")):
            one = self.one(f"when somebody enters \"The end\" {said}")
            self.assertEqual((one.how, one.at, one.chat), (how, at, chat), said)
        self.assertEqual(self.one("when they come to the top of the stairs \"High up\"").at, "")  # a place in the area, not on the screen

    def test_over_whose_head(self):
        """ "over Marta's head" was heard as over the head of the player, and Marta was named as not understood"""
        for said, over in (("over Marta's head", "Marta"), ("above the head of the old smith", "the old smith"), ("floats over the ghost in pale blue", "?the ghost"), ("over the guards' heads", "the guards"), ("floats over the bridge", "?the bridge"),
                           ("over her head", "?"), ("over their head", ""), ("over the player's head", ""), ("over everybody's head", ""), ("as a thought", "")):
            one = self.one(f"when somebody enters \"Hm.\" {said}")
            self.assertEqual((one.how, one.over), ("above", over), said)
        self.assertEqual(self.one("a popup over the chest: \"Locked tight\"").over, "?the chest")
        self.assertEqual(self.one("when somebody enters \"Hm.\" floats over the ghost in pale blue").color, "97ddff")

    def test_everybody_reads_it(self):
        """It was left out without a word, and only the one who did it read the text"""
        for said in ("show \"Run!\" to everybody when the ogre is killed", "tell everyone \"Run!\" when they enter", "when the ogre dies, \"Run!\" for everybody"):
            self.assertEqual((self.one(said).who, self.one(said).lost), ("area", ()), said)
        self.assertEqual(self.one("when everybody enters: \"Run!\"").who, "")
        for said in ("\"Run!\" for everybody on the server when they enter", "when somebody enters: \"Run!\" for all players"):
            self.assertEqual(self.one(said).who, "all")

    def test_in_the_middle_is_the_middle_of_the_screen(self):
        one = self.one("\"Now!\" to everybody when they enter, in the middle")
        self.assertEqual((one.at, one.of, one.when), ("middle", "", "enter"))
        self.assertEqual((self.one("when they step into the middle: \"Now!\"").of, self.one("\"Now!\" in the middle of the hall").at), ("the middle", ""))

    def test_what_only_says_which_one_is_understood(self):
        self.assertEqual(self.one("the first one is too long, let it stay for four seconds").lost, ())

    def test_how_long_in_which_color_and_how_often(self):
        one = self.one("when somebody enters, 3 seconds later, \"Hm.\" in gold fading to dark red for half a minute, for the whole party, only once, at night")
        self.assertEqual((one.after, one.color, one.fades, one.seconds, one.who, one.often, one.only), (3, "f0c458", "982b2b", 30, "party", "once", "night"))
        self.assertEqual([self.one(f"when somebody enters \"Hm.\" {said}").often for said in ("every time", "once for ever", "the first time")], ["always", "ever", "once"])
        self.assertEqual(self.one("whenever somebody touches the statue, \"It is ice cold\"").often, "always")
        self.assertEqual([self.one(f"when somebody enters \"Hm.\" {said}").color for said in ("in #12ab9f", "in white", "in red letters")], ["12ab9f", "ffffff", "fe4848"])
        self.assertEqual(self.one("when somebody enters \"<gold>Chapter two</gold>\"").color, "f0c458")  # on the screen a text has one color

    def test_what_it_says_is_no_order(self):
        """ "Leave at night, once" is what a player reads, not when it comes"""
        one = self.one("when they open the chest: \"Leave at night, in red, for 9 seconds\"")
        self.assertEqual((one.when, one.only, one.color, one.seconds, one.text), ("opened", "", "", 0, "Leave at night, in red, for 9 seconds"))

    def test_several_in_one_sentence(self):
        two = notices.read("When they enter \"Welcome\" in gold. When they leave \"Farewell\" at the bottom of the screen")
        self.assertEqual([(one.when, one.text, one.color, one.at) for one in two], [("enter", "Welcome", "f0c458", ""), ("leave", "Farewell", "", "bottom")])
        two = notices.read("\"You are safe here\" when players enter the village, \"No longer safe\" when they leave")
        self.assertEqual([(one.when, one.of, one.text) for one in two], [("enter", "the village", "You are safe here"), ("leave", "", "No longer safe")])
        letter = self.one("a window titled \"A letter\" with the text \"Meet me at midnight.\" when somebody uses the desk")
        self.assertEqual((letter.title, letter.text, letter.how, letter.of), ("A letter", "Meet me at midnight.", "window", "the desk"))

    def test_a_row_and_back(self):
        """The script reads what is written, and we read it again to change it. A | in a text parts nothing"""
        for said in ("when somebody enters \"One | two\\nthree\" in gold fading to red at the top left for 7 seconds, once for ever, for the whole party, at night, after 2 seconds", "when they open the chest, \"Hm. | id=5\" in red over their head"):
            one = notices.whole(self.one(said))._replace(mark="00712ab34cd", of="")
            self.assertEqual(notices.of_row(notices.row(one)), one, said)
        self.assertIn("<c", notices.row(notices.whole(self.one("when they open the chest, \"Hm.\" in red over their head"))))  # there the game's own signs give the color
        self.assertNotIn("<c", notices.row(notices.whole(self.one("when somebody enters \"<red>Hm.</red>\""))))  # and on the screen a number does

    def test_long_ones_get_lines_and_time(self):
        self.assertEqual([len(line) <= notices.WIDE for line in notices.lines_of("word " * 40)], [True] * 4)
        self.assertEqual([notices.long_enough(text) for text in ("Hm.", "word " * 15, "word " * 90)], [4, 8, 20])


class Area(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="a hall with a chest and a table")

    def says(self, what):
        return str(self.module.call("screen_text", area="Hall", what=what)[0])

    def refused(self, what):
        before = self.module.files()
        with self.assertRaises(Exception) as said:
            self.says(what)
        self.assertIn("Nothing was changed", str(said.exception))
        self.assertEqual(self.module.files(), before)
        return str(said.exception)

    @property
    def root(self):
        return tuple(load_gff(self.module.files()[f"hall.{kind}"])[0] for kind in ("are", "git"))

    def there(self):
        return [(holder.kind, one.when, one.text) for holder, one in posting.everything(*self.root)]

    def test_on_the_area_a_place_and_a_thing(self):
        self.assertIn("after 2 seconds, on the screen, at the top, for 5 seconds, once for each player, not in the chat", self.says("when somebody enters: \"Cold.\" for 5 seconds"))
        self.says("when they come to the table: \"Warm wine.\"")
        self.says("when they use the chest, \"Dust.\" over their head")
        self.assertEqual(self.there(), [("area", "enter", "Cold."), ("place", "enter", "Warm wine."), ("thing", "used", "Dust.")])
        are, git = self.root
        self.assertEqual((str(are["OnEnter"]), variables_of(git)["AU_SHOWS"]), ("au_show", 1))  # an area has its scripts in one file and its variables in the other
        strip, = [one for one in git["TriggerList"] if "AU_SHOWS" in variables_of(one)]
        self.assertEqual((str(strip["ScriptOnEnter"]), str(strip["Tag"]), len(strip["Geometry"])), ("au_show", "AU_SHOW_1", 4))
        self.assertLessEqual({"au_show.nss", "au_show.ncs"}, {*self.module.files()})

    def test_a_torch_beside_the_chest_is_not_the_chest(self):
        """They hang a hand's breadth away, on both sides, so one of them is what the party passes first"""
        git = self.root[1]
        chest = next(one for one in git["Placeable List"] if "chest" in str(one["TemplateResRef"]))
        self.module.call("place", area="Hall", things=[{"kind": "placeable", "what": "x3_plc_torch003", "x": float(chest["X"]) + dx, "y": float(chest["Y"]) + dy} for dx, dy in ((0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3))])
        self.says("when they use the chest: \"Dust.\"")
        holder, = posting.holders(*self.root)
        self.assertIn("chest", str(holder.keeps["TemplateResRef"]))

    def test_what_stood_there_before_runs_first_and_comes_back(self):
        self.module.call("set_properties", what="plc_chest1", values={"OnUsed": "my_lever"})
        self.says("when they use the chest: \"Dust and more.\"")
        chest = lambda: next(one for one in self.root[1]["Placeable List"] if str(one.get("OnUsed")) in ("au_show", "my_lever"))
        self.assertEqual(scripts_of(chest(), "OnUsed"), ["au_show", "my_lever"])
        self.says("take the text at the chest away")
        self.assertEqual((str(chest()["OnUsed"]), [name for name in variables_of(chest()) if name.startswith("AU_SHOW")]), ("my_lever", []))

    def test_over_somebody_else(self):
        """They say it, so that it stands over them: once, for all who are near"""
        self.module.call("make_person", who="Marta, a human innkeeper", area="Hall")
        said = self.says("\"Welcome!\" floats over Marta's head")
        self.assertIn("when somebody comes to Marta, over Marta's head, for everybody within 20 meters, once for each player, also in the chat", said)
        (holder, one), = posting.everything(*self.root)
        marta = next(one for one in self.root[1]["Creature List"] if "Marta" in posting.name_of(one))
        self.assertEqual((holder.kind, one.over), ("place", str(marta["Tag"])))
        row, = posting.appear(*self.root)
        self.assertEqual(row["spot"][:2], [round(float(marta[f"{axis}Position"]), 2) for axis in "XY"])  # and not where the ground is that somebody steps on
        self.assertIn("stands over the head of the player", self.says("when they use the chest: \"Dust.\" over his head").replace(", over the", ", stands over the"))
        self.assertIn("over Marta's head", self.says("when they come to Marta, \"Hello\" floats over her head"))
        self.assertIn("within 20 m. Say \"when they come to Marta\"", self.says("when somebody enters: \"Come closer\" over Marta's head"))
        self.assertIn("In the chat it stands as well", self.says("\"Psst\" over Marta's head, not in the chat"))
        self.assertEqual(self.says("make the text over Marta's head blue").count("Now "), 1)
        self.assertIn("Nobody in Hall is called Berta", self.refused("\"Welcome!\" over Berta's head"))

    def test_over_a_thing_or_only_at_a_place(self):
        said = self.says("when they use the chest, \"Locked tight\" floats over the chest")
        self.assertRegex(said, "over the [a-z_ ]*chest")
        chest = next(one for one in self.root[1]["Placeable List"] if "AU_SHOWS" in variables_of(one))
        self.assertEqual((int(chest.get("Static", 0)), posting.appear(*self.root)[0]["high"]), (0, 1.3))  # what is static is nobody who could say anything
        self.assertIn("comes to the entrance, on the screen", self.says("\"An echo\" floats over the entrance"))  # nobody and nothing: then it is a place
        self.assertRegex(self.says("\"Deep silence\" in the middle of the hall when somebody enters"), "comes to room \\d+")

    def test_the_answer_names_the_color(self):
        """"Make it gold" was answered with the same words as before, so nobody knew whether it was done"""
        self.assertIn("at the top, in light blue, for 5 seconds", self.says("when somebody enters: \"Cold.\" in pale blue for 5 seconds"))
        self.assertIn("in gold", self.says("make it gold"))
        self.assertIn("in gold fading to dark red", self.says("it fades to dark red"))
        self.assertIn("in #12ab9f", self.says("when they use the chest, \"Dust.\" in #12ab9f over their head"))

    def test_it_is_the_one_thing_that_can_be_opened(self):
        """"A crypt with a chest. When somebody opens it": this library only hears the second sentence, and asked what has to be opened"""
        said = self.says("When somebody opens it, \"Empty...\" appears over their head")
        self.assertIn("What is meant is the plc_chest1", said)
        self.assertEqual(self.there()[-1][:2], ("thing", "used"))
        entries = [gff.Struct(9, TemplateResRef=gff.ResRef("x"), Tag=gff.CExoString("X"), LocName=gff.CExoLocString(gff.Dword(0xFFFFFFFF), {0: name}), HasInventory=gff.Byte(1), Useable=gff.Byte(1), X=gff.Float(x), Y=gff.Float(5)) for x, name in enumerate(("Urn", "Old Chest", "Coffin"))]
        site = types.SimpleNamespace(git={"Placeable List": entries}, lairs=types.SimpleNamespace(ways=types.SimpleNamespace(meters=lambda *spot: 0)))
        told = []
        self.assertEqual([posting.bare(one.name) for one in posting.the_only(site, "opened", told)], ["old chest"])  # a crypt has more that can be opened
        self.assertIn("not the coffin, urn", told[0])
        del entries[1]
        with self.assertRaisesRegex(ValueError, "There are coffin, urn. Say its name"):
            posting.the_only(site, "opened", [])
        self.assertIn("Nobody is there who could die", self.refused("when somebody kills it: \"Quiet.\""))

    def test_every_time_is_not_every_text(self):
        """"Show it every time" changed all texts of the area"""
        for text in ("Cold.", "Dark."):
            self.says(f"when somebody enters: \"{text}\" for 5 seconds")
        self.says("show it every time")
        self.assertEqual([one.often for _, one in posting.everything(*self.root)], ["once", "always"])
        self.says("show all texts every time")
        self.assertEqual([one.often for _, one in posting.everything(*self.root)], ["always", "always"])

    def test_the_area_by_its_own_name_is_the_area(self):
        """"When they enter the crypt" stood in the middle and at once, "when somebody enters" at the top and after a moment"""
        self.assertIn("when somebody enters, after 2 seconds, on the screen, at the top", self.says("when they enter the hall \"Cold.\""))
        self.assertEqual([posting.all_of_it(one, "Old Crypt") for one in ("when they enter the crypt", "when somebody leaves the old crypt: \"Bye.\"", "when they enter the crypt of the king", "when they enter the crypt hall", "beside the crypt")],
                         ["when they enter the area", "when somebody leaves the area: \"Bye.\"", "when they enter the crypt of the king", "when they enter the crypt hall", "beside the crypt"])  # a room of that name has more words

    def test_changed_by_words_about_it(self):
        self.says("when somebody enters: \"Cold.\"")
        self.says("when they use the chest: \"Dust.\"")
        self.assertIn("Now \"Dust.\"", self.says("make the text at the chest gold"))
        self.assertIn("Now \"Cold.\"", self.says("the text on entering stays for 10 seconds, when somebody enters"))
        self.assertIn("Now \"Ashes.\"", self.says("change \"Dust.\" to \"Ashes.\""))
        self.assertIn("Now \"Cold.\"", self.says("the first one is too long, let it stay for 6 seconds"))
        self.assertIn("Now \"Ashes.\"", self.says("let \"Ashes.\" float over their head"))
        self.assertIn("Now \"Ashes.\"", self.says("make it red"))  # the one that was made last
        now = {one.text: one for _, one in posting.everything(*self.root)}
        self.assertEqual((now["Cold."].seconds, now["Ashes."].color, now["Ashes."].how, len(now)), (6, "fe4848", "above", 2))
        self.assertIn("Nothing of it is different now", self.says("make it red"))

    def test_two_at_one_place_come_one_after_the_other(self):
        """On entering both stood at the top of the screen, and the second one wiped the first one away before anybody had read it"""
        self.says("when somebody enters: \"Cold.\" for 5 seconds")
        self.assertIn("It comes when \"Cold.\" has gone", self.says("when somebody enters: \"And dark.\""))
        self.assertEqual([one.after for _, one in posting.everything(*self.root)], [2, 7.5])
        self.assertNotIn("has gone", self.says("when somebody enters: \"Look up\" at the bottom of the screen"))

    def test_removing_leaves_nothing_behind(self):
        before = self.root
        for said in ("when somebody enters: \"Cold.\"", "when they come to the table: \"Warm wine.\"", "when they use the chest: \"Dust.\""):
            self.says(said)
        self.assertIn("Hall shows 3 texts:", self.says("which texts are there?"))
        self.assertIn("Gone from Hall", self.says("remove all texts"))
        self.assertEqual(self.there(), [])
        for old, new in zip(before, self.root):
            self.assertEqual({name: value for name, value in old.items() if value != []}, {name: value for name, value in new.items() if value != []})

    def test_what_can_not_be_is_said_and_changes_nothing(self):
        self.assertIn("What shall it say?", self.refused("when somebody enters, in red"))
        self.assertIn("is called the lamp", self.refused("when the lamp is broken: \"Darkness.\""))
        self.says("when somebody enters: \"Cold.\"")
        self.assertIn("There is no such text at the table", self.refused("make the text at the table red"))
        self.assertIn("there is no such text", self.refused("remove \"Nobody ever said this\""))
        self.assertIn("room for 6", self.refused(f"when somebody enters: \"{'word ' * 120}\" at the top of the screen"))
        self.assertIn("in a window", self.says(f"when somebody enters: \"{'word ' * 120}\""))  # nobody said where: then it comes in one that can be scrolled

    def test_a_script_that_took_its_place_is_told(self):
        self.says("when they use the chest: \"Dust.\"")
        are, git = self.root
        chest = next(one for one in git["Placeable List"] if "AU_SHOWS" in variables_of(one))
        chest["OnUsed"] = "somebody_elses"
        self.assertIn("another script took its place", "\n".join(posting.listed(are, git, "Hall")))
        self.assertEqual(posting.asleep(posting.holders(*self.root)[0]), [])


class Wish(unittest.TestCase):
    WISH = ("A small crypt with a chest. When somebody comes in, \"You feel a cold breath.\" appears on the screen in red for five seconds, and a guard shouts \"Halt!\". An old priest greets everybody with \"Peace be with you.\", "
            "and a sign says \"Do not touch the altar\".")

    def test_only_what_appears_is_ours(self):
        """What people say and what stands on a sign appears on no screen, and nobody says what appears there"""
        self.assertEqual([one.words for one in noticed.hears(self.WISH)], ["When somebody comes in, \"You feel a cold breath.\" appears on the screen in red for five seconds"])
        kinds = [(one.kind, one.words) for one in demands.heard(self.WISH)]
        self.assertIn(("person", "a guard"), kinds)
        self.assertEqual([kind for kind, words in kinds if "cold breath" in words], ["text"])
        self.assertEqual(noticed.hears("a guard who shouts \"Halt!\" when somebody comes near the gate"), [])

    def test_over_somebody_is_counted(self):
        wish = "In the hall \"Welcome!\" floats over Marta's head when somebody enters"
        with paper.opened(test_smallgame.world(), looks_first=False) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="a hall")
            module.call("make_person", who="Marta, a human innkeeper", area="Hall")
            one, = noticed.hears(wish)
            module.call("screen_text", area="Hall", what="when somebody enters: \"Welcome!\" over their head")
            self.assertEqual(noticed.checks(one, module.files(), ["hall"])[:2], (demands.WRONG, "\"Welcome!\" does not stand over Marta"))
            module.call("screen_text", area="Hall", what="\"Welcome!\" over Marta's head")
            self.assertEqual(noticed.checks(one, module.files(), ["hall"]), (demands.THERE, ""))

    def test_the_whole_wish_in_one_call_and_its_count(self):
        with paper.opened(test_smallgame.world(), looks_first=False) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="a hall with a chest. When somebody comes in, \"You feel a cold breath.\" appears on the screen in red for five seconds")
            files = module.files()
            self.assertEqual([one.text for _, one in posting.everything(load_gff(files["hall.are"])[0], load_gff(files["hall.git"])[0])], ["You feel a cold breath."])
            one, = noticed.hears(self.WISH)
            self.assertEqual(noticed.checks(one, files, ["hall"]), (demands.THERE, ""))
            self.assertEqual(noticed.checks(one._replace(words=one.words.replace("in red", "in gold")), files, ["hall"])[0], demands.WRONG)
            self.assertEqual(noticed.checks(one._replace(words=one.words.replace("cold breath", "warm wind")), files, ["hall"])[0], demands.MISSING)


if __name__ == "__main__":
    unittest.main()
