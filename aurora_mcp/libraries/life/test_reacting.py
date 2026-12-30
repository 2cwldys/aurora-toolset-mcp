"""Tests of how people react: what the words of a sentence mean, and what is said back as not understood. Neither the game nor the toolset is needed"""
import re
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used
import shelf

shelf.load()
import reacting  # noqa: E402  the shelf knows where it stands
from reacting import Reacts  # noqa: E402


def read(who):
    """[(the sentence without its reactions, Reacts)], line by line"""
    return [reacting.opened(line) for line in reacting.taken(who).split("\n")]


class Words(unittest.TestCase):
    def rows(self, who):
        return [row for _, reacts in read(who) for row in reacts.rows]

    def test_whom_they_greet(self):
        for said, rows in {
            "The guard greets dwarves with 'Well met, cousin!', and women with 'My lady.'": ["sees dwarf | Well met, cousin!", "sees woman | My lady."],
            "a guard who greets evil wizards of level 10 or more with 'Not here.', everybody else with 'Move along.'": ["sees wizard evil level10+ | Not here.", "sees | Move along."],
            "a guard who greets elven women with 'My lady.'": ["sees elf woman | My lady."],
            "a priest who tells elves 'Peace'": ["sees elf | Peace."],
            "A king. He bows to the queen": ["sees @queen | *bows*"],
            "Marta: an old woman, greets members of the thieves guild with 'Shh.' and whoever wears a red cloak with 'Nice cloak!'": ["sees member:thieves_guild | Shh.", "sees wears:red_cloak | Nice cloak!"],
            "a brown dog that barks at strangers": ["sees | *barks*"],
            "a dog that barks at cats and wizards": ["sees @cat | *barks*", "sees wizard | *barks*"],
            "a smith who greets orcs with 'Get out!' and attacks them after 5 seconds": ["sees half-orc | Get out! | -> attacks after 5"],
            "the guards greet women in red cloaks with 'My lady', knights with a salute and everybody else with 'Move along'": ["sees woman wears:red_cloak | My lady.", "sees @knight | *salutes*", "sees | Move along."],
            "the guards greet everybody with 'Halt!'": ["sees | Halt!"],
            "The bard greets elves in elvish: 'Mae govannen!'": ["sees elf | Mae govannen!"],
            "a thief kneels before the king": [],  # so he is found, and warning of something is a talk
            "a gravedigger warns of the ghouls": [],
            "a guard who bows to those who wear a crown": ["sees wears:crown | *bows*"],
            "a guard who greets elves who know him": [],
            "an archer with a bow who greets elves with a deep bow": ["sees elf | *bows*"],
        }.items():
            with self.subTest(said):
                self.assertEqual(self.rows(said), rows)

    def test_what_they_remember(self):
        (rest, reacts), = read("She remembers the player: the second time she says 'You again!', also after a fight or a theft: 'Thief! Out!'")
        self.assertEqual((rest, reacts.rows, reacts.keeps), ("", ("sees again | You again!", "sees attacker | Thief! Out!", "sees thief | Thief! Out!"), "visit"))
        self.assertEqual(read("She remembers the player for ever")[0][1].keeps, "ever")
        self.assertEqual(read("The guard greets dwarves with 'Hail!'")[0][1].keeps, "")

    def test_what_happens_and_what_they_do_then(self):
        for said, rows in {
            "If somebody draws a weapon in the hall, the guards say 'Put that away!', and after ten seconds they attack.": ["weapon | Put that away! | -> attacks after 10"],
            "The baker runs away and calls the guards when she is attacked or somebody steals.": ["attacked or robbed | -> calls guard | -> runs away"],
            "The dog follows whoever feeds it": ["fed | -> follows"],
            "a maid, runs away and calls for help when attacked": ["attacked | -> calls guard | -> runs away"],
            "when a player comes near, she waves and says 'Hello' or 'Hi there'": ["sees | *waves* | Hello! | Hi there!"],
            "she says 'Bye' when somebody leaves": ["leaves | Bye."],
            "When a thief comes in, the guards attack at once": ["sees thief | -> attacks"],
            "The guards attack anyone who draws a weapon": ["weapon | -> attacks"],
            "the wolf runs away from anybody who comes near": ["sees | -> runs away"],
            "If the player is evil, the priest says 'Begone!'": ["sees evil | Begone!"],
            "the cat runs away if you come too close": ["sees | -> runs away"],
            "When a dwarf comes in, Marta says 'Mind the door!'": ["sees dwarf | Mind the door!"],
            "the guards react to a drawn weapon: they shout 'Drop it!' and attack after 5 seconds": ["weapon | Drop it! | -> attacks after 5"],
        }.items():
            with self.subTest(said):
                self.assertEqual(self.rows(said), rows)

    def test_what_befalls_somebody_else(self):
        """"When someone attacks the merchant he yells" was told as not used: it is said of one, and somebody else does it"""
        for said, who, rows in (("When someone attacks the merchant he yells", "the merchant", ["attacked | *yells*"]), ("when someone attacks the merchant he yells 'Help! Murder!'", "the merchant", ["attacked | Help! Murder!"]),
                                ("whoever steals from the baker is attacked by the guards", "the baker", ["robbed | -> calls guard"]), ("If somebody steals from the baker, the guards attack them", "the baker", ["robbed | -> calls guard"]),
                                ("when the merchant is attacked, the guards help him", "the merchant", ["attacked | -> calls guard"]), ("the knights protect the queen", "the queen", ["attacked | -> calls knight"]),
                                ("Whoever attacks Marta is fought by the guards", "Marta", ["attacked | -> calls guard"]), ("the merchant's guards attack whoever robs him", "the merchant", ["robbed | -> calls guard"]),
                                ("a baker who calls the guards when robbed", "a baker", ["robbed | -> calls guard"]), ("the baker attacks whoever robbed her", "the baker", ["sees thief | -> attacks"])):
            with self.subTest(said):
                (rest, reacts), = read(said)
                self.assertEqual((rest, list(reacts.rows), reacts.lost), (who, rows, ()))
        for said in ("The knights defend her against assassins", "When she is attacked, the knights help her", "Whoever attacks her is killed by the knights"):  # and never "her against" as somebody
            with self.subTest(said):
                self.assertEqual([(rest, list(reacts.rows)) for rest, reacts in read(f"a queen in red\n{said}")], [("a queen in red", ["attacked | -> calls knight"])])
        for said in ("Whoever attacks the king or the queen is killed by the knights", "The knights protect the king and the queen"):  # each of the two calls them
            with self.subTest(said):
                self.assertEqual([(rest, list(reacts.rows)) for rest, reacts in read(said)], [("the king", ["attacked | -> calls knight"]), ("the queen", ["attacked | -> calls knight"])])
        said = "a herald who says 'Whoever attacks the king or the queen is killed by the guards!'"
        self.assertEqual(reacting.taken(said), said, "what somebody says stays as it is")
        for said in ("whoever steals from the baker is thrown out", "when somebody kills the king, the queen screams", "Two guards protect the treasure"):  # nobody does what the script knows, or it was never said what
            self.assertFalse(any(reacts.rows for _, reacts in read(said)), said)

    def test_a_chest_that_nobody_may_open(self):
        for said, who, rows, chest in (("a baker who calls the guards when somebody opens her chest", "a baker", ["opened | -> calls guard"], "chest"), ("If somebody opens the big iron chest, the merchant yells 'Thief!' and calls the guards", "the merchant", ["opened | Thief! | -> calls guard"], "big iron chest"),
                                       ("the guards attack whoever opens one of the crates", "the guards", ["opened | -> attacks"], "one of the crates"), ("whoever takes something out of the wardrobe is attacked by the guards", "the guards", ["opened | -> attacks"], "wardrobe"),
                                       ("when his chest is opened, the dwarf attacks", "the dwarf", ["opened | -> attacks"], "chest"), ("If somebody opens Berta's chest, Berta yells 'Thief!' and calls the guards", "Berta", ["opened | Thief! | -> calls guard"], "berta's chest"), ("a merchant who screams when somebody steals from the chest", "a merchant", ["opened | *screams*"], "chest")):
            with self.subTest(said):
                (rest, reacts), = read(said)
                self.assertEqual((rest, list(reacts.rows), reacts.watch, reacts.lost), (who, rows, chest, ()))

    def test_who_changes_places(self):
        for said, who, hours in (("At 10 the guards change places", "the guards", ["10-22"]), ("two guards at the gate who swap posts at noon", "two guards at the gate", ["12-0"]), ("The two guards change places at eight and at 20", "The two guards", ["8-20"]),
                                 ("the guards change places at 8, 12 and 18", "the guards", ["8-12", "18-8"]), ("every four hours the guards switch places", "the guards", ["4-8", "12-16", "20-0"]), ("the sentries trade places with each other in the evening", "the sentries", ["18-6"])):
            with self.subTest(said):
                (rest, reacts), = read(said)
                self.assertEqual((rest, reacts.times), (who, tuple((span, "stand", "", reacting.SWAP) for span in hours)))
        self.assertEqual(read("the guards change places")[0][1].lost, ("change places (when?)",))
        self.assertFalse(read("a guard who changes money at noon")[0][1])

    def test_whom_they_follow_and_where_they_lead(self):
        self.assertEqual(read("the squire follows the knight")[0][1].does, ("follow", "near", "knight"))
        self.assertEqual(read("the old man leads the player to the crypt and waits when they fall behind.")[0][1].does, ("lead", "to", "crypt"))

    def test_rain_hours_and_the_shop(self):
        self.assertEqual(read("When it rains they go inside"), [("everybody", Reacts(times=(("rain", "stand", "in", "inside"),)))])
        self.assertEqual(read("at noon they all come to the long table."), [("everybody", Reacts(times=(("12-14", "sit", "at", "long table"),)))])
        for said, rest in (("at night Marta goes home", "Marta"), ("two guards who go home at night", "two guards"), ("When night falls the merchant goes home", "the merchant")):
            self.assertEqual(read(said), [(rest, Reacts(times=(("20-6", "stand", "in", "home"),)))])
        self.assertEqual(read("a farmer who sleeps at night and works at the field from 6 to 18"), [("a farmer who sleeps at night", Reacts(times=(("6-18", "work", "at", "field"),)))])
        for said, hours in (("The shop is open from eight to six.", "8-18"), ("a trader at the stall, open from 9 to 5", "9-17"), ("a smith, open from 10 am to 8 pm", "10-20")):
            self.assertEqual(read(said)[0][1].shop, hours, said)

    def test_who_somebody_is_stays_in_the_sentence(self):
        """The other readers get it without a word of the reaction, and a line about "she" or "they" goes to the right ones"""
        self.assertEqual(read("a fat baker in a brown dress who bakes at the oven, runs away and calls for help when attacked")[0][0], "a fat baker in a brown dress who bakes at the oven")
        lines = read("a guard\na baker in a dress\nShe runs away when somebody attacks her\nWhen it rains they go inside")
        self.assertEqual([(rest, bool(reacts)) for rest, reacts in lines], [("a guard", False), ("a baker in a dress", True), ("everybody", True)])

    def test_whom_it_is_about_stays_in_its_sentence(self):
        """"Berta, a baker; two guards; if somebody opens her chest, the baker yells": the baker was left out, for that word stood in the text already, and nobody knew who yells"""
        shown = lambda said: re.sub(rf"\s*(?:\bbows?)?{reacting.SIGN}", " ..", " ".join(reacting.taken(said).split()))
        for said, left in (("Berta, a baker; two guards; if somebody opens her chest, the baker yells 'Thief!' and calls the guards", "Berta, a baker; two guards; the baker .."), ("a baker and two guards. If somebody opens the chest, the baker yells 'Thief!'", "a baker and two guards. the baker .."),
                           ("a guard and a maid. When someone attacks the maid, she screams", "a guard and a maid. the maid .."), ("Odo, a merchant, and a guard. When someone attacks the merchant he yells", "Odo, a merchant, and a guard. the merchant .."),
                           ("a baker at the stove, and if somebody opens her chest, the baker yells 'Thief!'", "a baker at the stove .."), ("Berta, a baker. When somebody attacks the baker, she screams", "Berta, a baker ..")):  # these are about one alone
            with self.subTest(said):
                self.assertEqual(shown(said).strip(" ."), left.strip(" ."))
        for said, left in (("Berta, a baker, and two guards. Whoever steals from her is attacked by the guards", "Berta, a baker, and two guards. she .."), ("Berta, a baker, and two guards. She calls the guards when robbed", "Berta, a baker, and two guards. She .."),
                           ("a king and a queen. Whoever attacks her is killed by the knights", "a king and a queen. she .."), ("Berta, a baker\ntwo guards\nWhen somebody attacks her, she screams", "Berta, a baker two guards she .."),
                           ("Berta, a baker. When she is attacked, she screams", "Berta, a baker .."), ("a guard\na baker in a dress\nShe runs away when somebody attacks her", "a guard a baker in a dress ..")):
            with self.subTest(said):  # who "she" is, when several were told of, is for those to say who know people
                self.assertEqual(shown(said).strip(" ."), left.strip(" ."))

    def test_each_keeps_their_own_reactions(self):
        """In "the guards salute the king. A cook works in the kitchen." it was the cook who saluted, and "the others bow" was done by those who sweep"""
        for said, those in {
            "A guard bows to the king and a maid sweeps the floor": [("A guard bows..  and a maid sweeps the floor", ["sees @king | *bows*"])],
            "Two sweep the floor and the others bow to the king": [("Two sweep the floor and the others bow..", ["sees @king | *bows*"])],
            "The king and the queen salute whoever comes in": [("The king and the queen bow..", ["sees | *salutes*"])],
            "Two guards stand at the door. The guards salute the king. A cook works there.": [("Two guards stand at the door. The guards bow.. . A cook works there.", ["sees @king | *salutes*"])],
            "A beggar sits there. When a player comes near, he says 'A coin?'. Two guards patrol.": [("A beggar sits there ... Two guards patrol.", ["sees | A coin?"])],
            "A barkeeper pours beer and greets elves with 'Welcome.' A bard plays.": [("A barkeeper pours beer  ...  A bard plays.", ["sees elf | Welcome."])],
            "two guards at the door and a cook in the kitchen\nThe guards salute the king": [("two guards at the door and a cook in the kitchen", []), ("The guards ..", ["sees @king | *salutes*"])],
            "two guards at the door\nThe guards salute the king": [("two guards at the door ..", ["sees @king | *salutes*"])],
        }.items():
            with self.subTest(said):
                lines = reacting.taken(said).split("\n")
                self.assertEqual([(re.sub(reacting.SIGN, "..", line).strip(), list(reacting.opened(line)[1].rows)) for line in lines], those)
                self.assertNotRegex(" ".join(reacting.opened(line)[0] for line in lines), r"\bbows?\b")  # the verb was only for whoever tells them apart

    def test_who_else_is_named_is_neither_lost_nor_made(self):
        for said, rest, rows in (
            ("A merchant at the stall says 'Buy!' when somebody comes near, and two children play beside her", "A merchant at the stall, and two children play beside her", ["sees | Buy!"]),
            ("He knits when somebody comes near, and two children play", "He knits, and two children play", []),
            ("two servants bow to the king and the queen", "two servants", ["sees @king | *bows*", "sees @queen | *bows*"]),
            ("a guard salutes the king and queen", "a guard", ["sees @king | *salutes*", "sees @queen | *salutes*"]),
            ("two servants bow to the king and sweep", "two servants and sweep", ["sees @king | *bows*"]),
            ("a guard follows the king and the queen", "a guard", []),
            ("A guard with a bow says 'Halt!' when a player comes near", "A guard with a bow", ["sees | Halt!"])):
            with self.subTest(said):
                (left, reacts), = read(said)
                self.assertEqual((left, list(reacts.rows)), (rest, rows))

    def test_whose_shop_it_is(self):
        """The line before can be about everybody, or about somebody else"""
        shops = lambda who: [rest for rest, reacts in read(who) if reacts.shop]
        self.assertEqual(shops("a trader at the bar\nan old man\nat noon they all come to the long table\nThe shop is open from eight to six"), ["a trader at the bar"])
        self.assertEqual(shops("at noon they all come to the long table\nThe shop is open from eight to six"), ["whoever keeps the shop"])
        self.assertEqual(shops("the old man leads the player to the crypt\nThe shop is open from eight to six"), ["whoever keeps the shop"])
        self.assertEqual(shops("a baker at the table\nThe shop is open from eight to six"), ["a baker at the table"])
        self.assertEqual([rest for rest, reacts in read("a baker\nat noon they all come to the long table\nShe runs away when she is attacked") if reacts.rows], ["a baker"])

    def test_what_is_no_reaction_is_left_alone(self):
        for said in ("an innkeeper who greets visitors with 'Welcome!'", "a knight in armor who says 'A bed?'", "the king sits on the throne", "a priest who kneels to the left, and a guard", "a cook who works in the kitchen by day and sleeps at night", "a maid\n\na guard at the door"):
            self.assertEqual(reacting.taken(said), said)

    def test_what_nobody_understands_is_named(self):
        self.assertEqual(read("a ghost who laughs when nobody looks"), [("a ghost", Reacts(lost=("laughs when nobody looks",)))])
        self.assertEqual(read("the guard greets tall plumbers with 'Leaky?'")[0][1].lost, ("greets tall plumbers with 'Leaky?'",))

    def test_reactions_go_again(self):
        self.assertEqual(read("the guard no longer greets dwarves"), [("the guard", Reacts(stops=("sees dwarf",)))])
        self.assertEqual(read("the guard no longer reacts to anything")[0][1].stops, ("all",))


class Rows(unittest.TestCase):
    def test_the_most_exact_one_comes_first(self):
        """The script does the first one that fits: "everybody" before "dwarves" would be all that anybody hears"""
        self.assertEqual(reacting.joined(["sees | Move along."], ["sees dwarf | Hail!", "sees dwarf woman | My lady."]), ["sees dwarf woman | My lady.", "sees dwarf | Hail!", "sees | Move along."])

    def test_the_same_beginning_takes_the_place_of_the_old_one(self):
        old = ["sees dwarf | Hail!", "sees elf | Hm."]
        self.assertEqual(reacting.joined(old, ["sees dwarf | You!"]), ["sees elf | Hm.", "sees dwarf | You!"])
        self.assertEqual((reacting.joined(old, [], ["sees elf"]), reacting.joined(old, [], ["all"])), (["sees dwarf | Hail!"], []))

    def test_in_words_for_people(self):
        for row, words in {"sees dwarf | Well met!": ("Greets dwarves", "Well met!"), "sees dwarf woman | *bows*": ("Sees dwarf women", "*bows*"), "sees wizard evil level10+ | Hm.": ("Greets evil wizards of level 10 or more", "Hm."),
                           "sees | Hello! | Hi!": ("Greets everybody", "Hello! / Hi!"), "sees @king | *bows*": ("Sees the king", "*bows*"), "sees man | Sir.": ("Greets men", "Sir."), "sees again | You!": ("Greets those it met before", "You!"),
                           "sees wears:red_cloak | Nice!": ("Greets those with red cloak on", "Nice!"), "leaves | Bye.": ("When somebody leaves", "Bye."), "hour12 | Lunch!": ("At 12 o'clock", "Lunch!"),
                           "attacked or robbed | -> calls guard | -> runs away": ("When attacked or robbed", "calls guard / runs away")}.items():
            self.assertEqual(reacting.in_words(row), words)


class ToBed(unittest.TestCase):
    def test_who_goes_to_sleep_in_the_evening_is_not_up_again_at_ten(self):
        for said, meant in (("In the evening Tobin sleeps in the hut", "at night Tobin sleeps in the hut"), ("he sleeps in the hut in the evening", "he sleeps in the hut at night"), ("In the evening Tobin drinks in the inn", None),
                            ("every evening the baker closes, and the dog sleeps", None)):
            self.assertEqual(reacting.to_bed(said), meant or said)
        self.assertEqual([reacts.times for _, reacts in reacting.Reader("In the evening Tobin sleeps in the inn").taken if reacts.times], [])


if __name__ == "__main__":
    unittest.main()
