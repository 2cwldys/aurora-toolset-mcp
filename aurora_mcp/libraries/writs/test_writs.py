"""Tests of the library "writs": what a sentence says about them, what is written into the module, and whether players get their gain again and again: the talk and the scripts of the finished module are played here without the game,
by the machine for scripts of the library "life" and the game to play in of the library "campaigns"."""
import hashlib
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "rarities", "campaigns", "writs"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import books  # noqa: E402
import demands  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import questing  # noqa: E402
import questtalk  # noqa: E402
import ready  # noqa: E402
import shelf  # noqa: E402
import terrain  # noqa: E402
import test_foes  # noqa: E402
import test_quests  # noqa: E402
import test_rarities  # noqa: E402
import test_scripts  # noqa: E402
import test_smallgame  # noqa: E402
import writasked  # noqa: E402
import writbook  # noqa: E402
import writing  # noqa: E402
import writtalk  # noqa: E402
import writwords  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402
from writwords import Part, Writ  # noqa: E402

if not shelf.SHELF:
    shelf.load()
SCRIPTS, NOBODY = HERE / "scripts", Object.INVALID
PLACES = ("Old Crypt", "Fort Elm", "The Sunken Ruins", "Millbrook")
DIES, OPENS = 5010, 9008
WORK, TELL, TAKE = "Do you have any writs for me?", "What is the writ", "I will do it."


def world():
    """The small game with wares, magic and beasts: writs need all three. For kept results, too"""
    small, foes = test_smallgame.world().files, test_foes.world().files
    return test_rarities.world().with_files({name: data for name, data in foes.items() if small.get(name) != data})


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Words(unittest.TestCase):
    def test_a_list_of_writs(self):
        said = writwords.read("Captain Rolf hands out writs: 10 goblins in the Old Crypt for 200 gold, 5 wolf pelts, see the Old Crypt and Fort Elm, for levels 1 to 5, three a day. For Trusted: the bugbear chief, with a rare ring", PLACES)
        self.assertEqual((said.who, said.noun, said.limit, said.lost), ("Captain Rolf", "writs", (3, 24), ()))
        self.assertEqual(said.writs, (Writ((Part("", "goblins", 10, ("Old Crypt",)),), low=1, high=5, gold=200), Writ((Part("bring", "wolf pelts", 5),), low=1, high=5), Writ((Part("see", "", 2, ("Old Crypt", "Fort Elm")),), low=1, high=5),
                                      Writ((Part("", "bugbear chief", 1),), gives="rare ring", rank="Trusted", besides=True)))

    def test_words_of_all_kinds(self):
        one = lambda words: writwords.read(f"Rolf hands out writs: {words}", PLACES).writs
        for words, means in (("kill 10 goblins and see the Old Crypt", (Writ((Part("kill", "goblins", 10), Part("see", "", 1, ("Old Crypt",)))),)),
                             ('"Rats!": 8 rats, for 40 gold and 60 xp', (Writ((Part("", "rats", 8),), title="Rats!", gold=40, xp=60),)),
                             ("6 ogres for levels 8 and up, for nothing", (Writ((Part("", "ogres", 6),), low=8, high=40, free=True),)),
                             ("3 ogres, one time in five a rare bow", (Writ((Part("", "ogres", 3),), gives="rare bow", luck=20),))):
            with self.subTest(words):
                self.assertEqual(one(words), means)
        self.assertEqual(writwords.read("the hunter offers goblin jobs").writs, (Writ((Part("kill", "goblins", 0),)),))  # how many nobody said
        self.assertEqual(writwords.read("Rolf hands out writs: 5 rats, no limit. Ranks: Recruit, Scout and Captain").limit, (0, 0))
        for words in ("Rolf hands out writs: 5 rats. Ranks: Recruit, Scout and Captain", "The ranks of Captain Rolf are called: Recruit, Scout, Captain", "the ranks are Recruit, Scout, Captain", "the ranks for Rolf: Recruit, Scout, Captain"):
            self.assertEqual(writwords.read(words).ranks, ("Recruit", "Scout", "Captain"), words)

    def test_who_they_are_and_what_they_are_called(self):
        """ "A guard captain named Rolf hands out writs" made him, and then the call broke off, for nobody has all of these words for a name"""
        for words, who in (("A guard captain named Rolf hands out writs: 5 rats", "Rolf: A guard captain"), ("Old Hilda, a witch, offers bounties: 5 rats", "Old Hilda: a witch"), ("a smith called Bertram the Red hands out jobs: 5 rats", "Bertram the Red: a smith"),
                           ("Captain Rolf hands out writs: 5 rats", "Captain Rolf"), ("A guard captain hands out writs: 5 rats", "A guard captain")):
            said = writwords.read(words)
            self.assertEqual((said.who, [part.what for writ in said.writs for part in writ.parts]), (who, ["rats"]), words)

    def test_in_a_whole_wish(self):
        """The goblins of a writ stand nowhere in the village, and whoever hands it out does"""
        wish = "A small village with a well and a guard captain who hands out writs: 10 goblins for 100 gold, 5 wolf pelts, for levels 1 to 5. In the inn sits a bard."
        those = demands.heard(wish)
        writs = [one for one in those if one.kind == "quest"]
        self.assertEqual(len(writs), 1)
        (tool, given), = ready.calls(writs[0].how)
        self.assertEqual((tool, writwords.read(given["what"]).who, len(writwords.read(given["what"]).writs)), ("make_writs", "a guard captain", 2))
        self.assertFalse([one.words for one in those if one.kind != "quest" and re.search("goblin|pelt", one.words)])
        self.assertTrue([one.words for one in those if "bard" in one.words] and [one.words for one in those if "well" in one.words])
        self.assertEqual([one.many for one in writasked.hears("A village without writs")], [0])
        self.assertIn("who hands them out", writasked.hears("A village with some writs")[0].how)


class Game(test_quests.Game):
    """The finished module with a player in it, or two of one party. Whoever an encounter calls comes again and again"""
    MATE = Object(501)
    SCRIPTS = "au_writ", "au_writ_if"

    def __init__(self, files, level=3, key=""):
        for name in self.SCRIPTS:
            test_scripts.built.setdefault(name, Compiler(source, debug_info=True).compile(f"{name}.nss")[:2])
        super().__init__(files)
        self.beings[self.HERO]["level"], self.key, self.tokens, self.days, self.lucky = level, key, {}, 0, 0
        self.info = load_gff(files["module.ifo"])[0]

    def comes(self, code):
        """Somebody whom an encounter calls"""
        fields = load_gff(self.files[f"{code}.utc"])[0]
        who = self.new(name=questing.name_of(fields), tag=str(fields.get("Tag", "")), fields=fields, x=0.0, area=NOBODY)
        self.vars |= {(who, key): value for key, value in variables_of(fields).items()}
        self.beings[who]["items"] = [self.thing(load_gff(self.files[f"{it['InventoryRes']}.uti"])[0]) for it in fields.get("ItemList") or ()]
        return who

    def hunts(self, code, many=1, script="au_writ"):
        for _ in range(many):
            who = self.comes(code)
            self.beings[who]["dead"] = True
            if script in module_check.scripts_of(self.beings[who]["fields"], "ScriptDeath"):
                self.runs(script, DIES, me=who, who=self.HERO)
            for it in [*self.beings[who]["items"]]:
                self.gets(it)

    def gets(self, it):
        self.beings[self.HERO]["items"].append(it)
        if "au_writ" in module_check.scripts_of(self.info, "Mod_OnAcquirItem"):
            self.runs("au_writ", 3007, item=it)

    def opens_box(self, box):
        self.runs("au_writ", OPENS, me=box, who=self.HERO)
        for it in [*self.beings[box]["items"]]:
            self.beings[box]["items"].remove(it)
            self.gets(it)

    def walks_into(self, area):
        self.runs("au_writ", 4002, me=next(who for who, one in self.beings.items() if one.get("name") == area), who=self.HERO)

    def carries(self, tag):
        """What stands on each thing with this tag that they carry"""
        return [self.one(it).get("about", "") for it in self.beings[self.HERO]["items"] if self.one(it)["tag"] == tag]

    def bag(self):
        """All that they have but the papers and the book"""
        return [it for it in self.beings[self.HERO]["items"] if self.one(it)["tag"] != writbook.BOOK_TAG and not self.one(it)["tag"].endswith("_WR")]

    def reads(self, *answers):
        """Uses the book of writs, wherever they are, and gives these answers -> all that stands in it"""
        self.opened = None
        book, = (it for it in self.beings[self.HERO]["items"] if self.one(it)["tag"] == writbook.BOOK_TAG)
        assert "au_writ" in module_check.scripts_of(self.info, "Mod_OnActvtItem")
        self.runs("au_writ", 3006, item=book)
        assert self.opened and self.opened[0] == self.HERO, "the book doesn't open"
        self.beings[self.HERO]["talk"] = self.opened[1]
        return self.talks("Hero", *answers)

    def ActionStartConversation(self, who, talk, private, hello):
        self.opened = who, talk

    GetItemActivated, GetItemActivator = lambda self: self.event["item"], lambda self: self.HERO
    GetItemPossessor = lambda self, it, *_: next((who for who, one in self.beings.items() if it in one["items"]), NOBODY)
    SetDescription = lambda self, it, text, *_: self.beings[it].__setitem__("about", text)

    def comes_in(self):
        self.runs("au_writ", 3004)

    def tells(self, text):
        return re.sub(r"<CUSTOM(\d+)>", lambda hit: self.tokens[int(hit[1])], text)

    def talks(self, name, *answers):
        return [self.tells(text) for text in super().talks(name, *answers)]

    SetCustomToken = lambda self, n, text: self.tokens.__setitem__(n, text)
    GetCampaignInt = lambda self, base, name, _: self.kept.get(name, 0)
    SetCampaignInt = lambda self, base, name, value, _: self.kept.__setitem__(name, value)
    GetCalendarYear, GetCalendarMonth, GetTimeHour = lambda self: 1372, lambda self: 1, lambda self: 12
    GetCalendarDay = lambda self: 1 + self.days
    Random = lambda self, n: min(self.lucky, n - 1)
    GetItemStackSize = lambda self, it: self.one(it).get("many", 1)
    SetItemStackSize = lambda self, it, n: self.beings[it].__setitem__("many", n)
    GetItemInSlot = lambda self, *_: NOBODY

    def RemoveJournalQuestEntry(self, tag, who, *_):
        self.vars.pop((who, f"NW_JOURNAL_ENTRY{tag}"), None)

    def AddJournalQuestEntry(self, tag, n, who, party, everybody, back):
        self.vars[who, f"NW_JOURNAL_ENTRY{tag}"] = n if back else max(n, self.at(tag))

    def items_of(self, who):
        return iter(self.beings[who]["items"])

    def GetFirstItemInInventory(self, who):
        self.at_item = self.items_of(who)
        return next(self.at_item, NOBODY)

    GetNextItemInInventory = lambda self, who: next(self.at_item, NOBODY)


class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One module for all of it, which takes a few seconds: each test makes its writs and takes them back"""
        cls.opened = paper.opened(world())
        cls.module = cls.opened.__enter__()
        cls.addClassCleanup(cls.opened.__exit__, None, None, None)
        for name in ("Millbrook", "Old Crypt"):
            cls.module.call("new_area", name=name, tileset="Keep", rooms="three chambers")
        cls.module.call("make_person", area="Millbrook", who="Captain Rolf: a guard in chainmail")
        cls.before = {name: bytes(data) for name, data in cls.module.files().items()}

    def writs(self, what, **more):
        return "\n".join(map(str, self.module.call("make_writs", what=what, **more)))

    def game(self, **about):
        return Game({name: bytes(data) for name, data in self.module.files().items()}, **about)

    def code(self, said):
        """The blueprint of those whom an encounter calls and who count for this writ"""
        return next(name[:-4] for name, data in self.module.files().items() if name.endswith(".utc") and said in variables_of(load_gff(data)[0]).values())

    def tearDown(self):
        if writing.OURS.encode() in self.module.files().get("module.jrl", b""):
            self.writs("Captain Rolf hands out no more writs")
        for name in ("millbrook", "oldcrypt"):  # trolls of one test make the crypt too dangerous for the players of the next one
            if load_gff(self.module.files()[f"{name}.git"])[0].get("Encounter List"):
                self.module.call("make_encounter", area=name, what="remove all of them")

    def takes(self, game, title):
        return game.talks("Captain Rolf", WORK, f'{TELL} "{title}"', TAKE)

    def test_a_hunt_again_and_again(self):
        said = self.writs("Captain Rolf hands out writs: 3 goblins for 100 gold and 40 xp, for levels 2 to 5, two a day")
        self.assertIn("kill three goblins. Levels 2 to 5. It pays 100 gold and 40 XP.", said)
        self.assertIn("It begins anew 10 minutes after the last one is dead.", said)
        game, code = self.game(), self.code("GOBLINS")
        self.assertEqual(self.takes(game, "Goblins"), ["Good day to you.", "I have writs for whoever wants to earn something. Which one is it?", "Kill three goblins. It pays 100 gold and 40 XP.", "Good. Come back to me when it is done."])
        self.assertEqual(game.at("GOBLINS"), 10)
        game.hunts(code, 2)
        self.assertEqual(game.talks("Captain Rolf", WORK, "How far am I with")[-1], "2 / 3 goblins.")
        self.assertEqual(game.at("GOBLINS"), 10)
        game.hunts(code, 2)  # one more than anybody asked for
        self.assertEqual(game.at("GOBLINS"), 20)
        self.assertEqual(game.talks("Captain Rolf", WORK, "I have killed three goblins.")[-1], "Well done. Here is what I promised.")
        self.assertEqual((game.gold, game.xp, game.at("GOBLINS")), (100, 40, 0))
        self.takes(game, "Goblins")  # and again
        game.hunts(code, 3)
        game.talks("Captain Rolf", WORK, "I have killed three goblins.")
        self.assertEqual((game.gold, game.xp), (200, 80))
        self.assertEqual(game.talks("Captain Rolf", WORK, "Is there nothing else?")[-1], "No more writs for you today. Come back in 24 hours.")
        with self.assertRaisesRegex(AssertionError, "nobody can say"):
            self.takes(game, "Goblins")
        game.days = 1
        self.assertEqual(self.takes(game, "Goblins")[-1], "Good. Come back to me when it is done.")

    def test_who_is_no_longer_or_not_yet_meant_gets_none(self):
        self.writs("Captain Rolf hands out writs: 3 goblins, for levels 2 to 5")
        for level, first in ((1, "I have nothing for you now."), (6, "I have nothing for you now."), (2, "I have writs"), (5, "I have writs")):
            self.assertTrue(self.game(level=level).talks("Captain Rolf", WORK)[-1].startswith(first), level)

    def test_nothing_counts_before_it_was_taken_or_after_it_was_given_up(self):
        self.writs("Captain Rolf hands out writs: 2 goblins, for 100 gold")
        game, code = self.game(), self.code("GOBLINS")
        game.hunts(code, 2)
        self.takes(game, "Goblins")
        self.assertEqual(game.talks("Captain Rolf", WORK, "How far am I with")[-1], "0 / 2 goblins.")
        game.hunts(code)
        self.assertEqual(game.talks("Captain Rolf", WORK, "How far am I with", "I give it up.")[-1], "As you wish. Somebody else will do it.")
        self.assertEqual(game.at("GOBLINS"), 0)
        game.hunts(code)
        self.takes(game, "Goblins")
        self.assertEqual(game.talks("Captain Rolf", WORK, "How far am I with")[-1], "0 / 2 goblins.")

    def test_things_are_brought_and_taken_away(self):
        said = self.writs("Captain Rolf hands out writs: 4 goblin ears, for 80 gold")
        self.assertIn("carry one each, and they come again", said)
        files = self.module.files()
        code = next(str(row["ResRef"]) for name in ("millbrook", "oldcrypt") for one in load_gff(files[f"{name}.git"])[0].get("Encounter List") or () for row in one["CreatureList"])  # copies of earlier tests are still in the palette
        game = self.game()
        self.takes(game, "Goblin Ears")
        game.hunts(code, 5)
        self.assertEqual(game.at("GOBLIN_EARS"), 20)
        game.talks("Captain Rolf", WORK, "I have brought you four goblin ears.")
        self.assertEqual((game.gold, len(game.bag())), (80, 1))  # the fifth is theirs, and counts the next time
        self.takes(game, "Goblin Ears")
        self.assertEqual(game.talks("Captain Rolf", WORK, "How far am I with")[-1], "1 / 4 goblin ears.")

    def test_what_nobody_carries_lies_in_chests_and_comes_again(self):
        self.module.call("place", area="Old Crypt", things=[{"kind": "placeable", "what": "plc_chest1", "x": x, "y": 15} for x in (12, 16)])
        self.writs("Captain Rolf hands out writs: 3 silver spoons from the Old Crypt, for 50 gold")
        game = self.game()
        boxes = [who for who, one in game.beings.items() if (who, "AU_WRIT_1_LAYS") in game.vars]
        self.assertEqual(sum(game.vars[box, "AU_WRIT_1_MANY"] for box in boxes), 3)
        for box in boxes:
            game.opens_box(box)
        self.assertEqual(game.beings[game.HERO]["items"], [])  # who has no writ finds none
        self.takes(game, "Silver Spoons of the Old Crypt")
        for _ in range(2):  # opened twice in one minute it is empty
            for box in boxes:
                game.opens_box(box)
        self.assertEqual((len(game.bag()), game.at(next(iter(self.tags())))), (3, 20))
        game.talks("Captain Rolf", WORK, "I have brought you three silver spoons")
        self.takes(game, "Silver Spoons of the Old Crypt")
        game.passes(601)
        for box in boxes:
            game.opens_box(box)
        self.assertEqual(len(game.bag()), 3)

    def tags(self):
        return [tag for tag, *_ in writing.known(self.held())]

    def held(self):
        class Held:
            files = self.module.files()
            root = staticmethod(lambda name: load_gff(self.module.files()[name])[0])
        return Held

    def test_places_count_once_each_and_go_with_other_work(self):
        self.writs("Captain Rolf hands out writs: kill 1 goblin and see the Old Crypt and Millbrook, for 70 gold")
        game, (tag,) = self.game(), self.tags()
        self.takes(game, "Goblin")
        for area in ("oldcrypt", "oldcrypt"):
            game.walks_into(area)
        self.assertEqual(game.talks("Captain Rolf", WORK, "How far am I with")[-1], "0 / 1 goblin, 1 / 2 places.")
        game.hunts(self.code(tag))
        game.walks_into("millbrook")
        self.assertEqual(game.at(tag), 20)

    def test_ranks_open_more_and_pay_more(self):
        said = self.writs("Captain Rolf hands out writs: 1 goblin for 100 gold, no limit. For Scout: 1 troll for 200 gold. Ranks: Recruit, Scout, Captain")
        self.assertIn("Recruit (0), Scout (3), Captain (10)", said)
        game, code = self.game(), self.code("GOBLIN")
        self.assertEqual(game.talks("Captain Rolf", WORK, "What do you think of me?")[-1], "To me you are a Recruit. 3 more writs done, and you are a Scout.")
        with self.assertRaisesRegex(AssertionError, "nobody can say"):
            self.takes(game, "Troll")
        for _ in range(3):
            self.takes(game, "Goblin")
            game.hunts(code)
            game.talks("Captain Rolf", WORK, "I have killed the goblin.")
        self.assertIn("Scout", [one[1] for one in game.did if one[0] == "FloatingTextStringOnCreature"])
        self.assertEqual(self.takes(game, "Troll")[-2], "Kill the troll. It pays 220 gold, and with some luck an uncommon thing.")  # a tenth more, and what the rank brings
        self.assertIn("Rat (0), Fox (3)", self.writs("the ranks of Captain Rolf are called: Rat, Fox"))
        self.assertIn("rank Fox", self.writs("which writs are there?"))
        self.assertIn("Levels 3 to 6, from the rank Fox on.", self.writs("the writ Troll is only for levels 3 to 6"))
        self.assertEqual([variables_of(load_gff(data)[0]).get("AU_WRIT_1") for name, data in sorted(self.module.files().items()) if name.startswith("q_") and name.endswith(".utc") and b"AU_WRIT_1" in data and b"TROLL" in data], ["TROLL"])

    def test_one_chief_is_no_hunt_for_ten_of_his_people(self):
        """An encounter that calls one zombie lord was enough for the writ, so players would have waited for him ten times"""
        self.writs("Captain Rolf hands out writs: the zombie lord")
        said = self.writs("Captain Rolf hands out writs: 10 zombies")
        self.assertRegex(said, r"New in .*ambush \d")
        self.assertNotIn("New in", self.writs("Captain Rolf hands out writs: 9 zombies"))  # and those are enough for the next one, too

    def test_a_rare_prize_is_one_of_several_and_fits_the_level(self):
        said = self.writs("Captain Rolf hands out writs: 1 goblin, with a rare ring, for levels 4 to 6")
        self.assertRegex(said, r"It pays \d+ gold and \d+ XP for each level and a rare ring\.")
        self.assertIn("The rare ring is one of these:", said)
        game, code = self.game(level=4), self.code("GOBLIN")
        gives = str(game.vars[game.module, "AU_WRIT_GOBLIN_GIVES"]).split()
        self.assertEqual((len(gives), {f"{one}.uti" in game.files for one in gives}), (writing.SAME, {True}))
        got = []
        for game.lucky in range(3):
            self.takes(game, "Goblin")
            game.hunts(code)
            game.talks("Captain Rolf", WORK, "I have killed the goblin.")
            got.append(game.GetTag(game.beings[game.HERO]["items"][-1]))
        self.assertEqual(len({*got}), 3)
        self.assertEqual(game.gold % 4, 0)  # so much for each of four levels

    def test_a_writ_is_a_paper_that_says_how_far_they_are(self):
        said = self.writs("Captain Rolf hands out writs: 3 goblins for 100 gold and 40 xp, 2 wolf pelts")
        self.assertIn("a Book of Writs", said)
        game, code = self.game(), self.code("GOBLINS")
        self.assertEqual((game.carries("GOBLINS_WR"), game.carries(writbook.BOOK_TAG)), ([], []))
        self.takes(game, "Goblins")
        text = "Kill three goblins.\n\nGo to Captain Rolf in Millbrook when it is done. It pays 100 gold and 40 XP.\n\n"
        self.assertEqual((game.carries("GOBLINS_WR"), len(game.carries(writbook.BOOK_TAG)), game.carries("WOLF_PELTS_WR")), ([f"{text}So far: 0 / 3 goblins."], 1, []))
        game.hunts(code, 2)
        self.assertEqual(game.carries("GOBLINS_WR"), [f"{text}So far: 2 / 3 goblins."])
        game.hunts(code)
        self.assertEqual(game.carries("GOBLINS_WR"), [f"{text}It is done: 3 / 3 goblins."])
        game.talks("Captain Rolf", WORK, "I have killed three goblins.")
        self.assertEqual((game.carries("GOBLINS_WR"), len(game.carries(writbook.BOOK_TAG)), game.gold), ([], 1, 100))

    def test_nobody_can_drop_or_sell_them_and_the_book_can_be_used_for_ever(self):
        self.writs("Captain Rolf hands out bounties: 3 goblins for 100 gold")
        files = self.module.files()
        paper, = (load_gff(data)[0] for name, data in files.items() if name.endswith(".uti") and str(load_gff(data)[0].get("Tag", "")) == "GOBLINS_WR")
        book = load_gff(files["au_writ_book.uti"])[0]
        for one in (paper, book):
            self.assertEqual((int(one["Plot"]), int(one["Cursed"]), int(one["Identified"])), (1, 1, 1))
        self.assertEqual(questing.name_of(paper), "Bounty: Goblins")
        self.assertEqual([(int(one["PropertyName"]), int(one["Subtype"]), int(one["CostValue"])) for one in book["PropertiesList"]], [(15, 335, 13)])
        self.assertNotIn("<CUSTOM", next(iter(paper["Description"].entries.values())))

    def test_the_book_shows_all_of_them_anywhere_and_one_can_be_given_up_in_it(self):
        self.writs("Captain Rolf hands out writs: 3 goblins for 100 gold, 2 trolls for 300 gold, for levels 1 to 9")
        game, code = self.game(), self.code("GOBLINS")
        self.takes(game, "Goblins")
        self.takes(game, "Trolls")
        game.hunts(code)
        self.assertEqual(game.reads("Goblins")[-1], "Kill three goblins. Go to Captain Rolf in Millbrook when it is done. It pays 100 gold. So far: 1 / 3 goblins.")
        self.assertEqual(game.reads("Goblins", "I give it up.", "No,")[-1], '"Goblins": what was done for it so far is lost. Is it to be given up?')
        self.assertEqual(len(game.carries("GOBLINS_WR")), 1)
        self.assertEqual(game.reads("Goblins", "I give it up.", "Yes")[-1], "It is struck out.")
        self.assertEqual((game.at("GOBLINS"), game.carries("GOBLINS_WR"), len(game.carries("TROLLS_WR"))), (0, [], 1))
        with self.assertRaisesRegex(AssertionError, "nobody can say"):
            game.reads("Goblins")
        game.hunts(self.code("TROLLS"), 2)
        self.assertIn("It is done: 2 / 2 trolls.", game.reads("Trolls", "I go and hand it in.")[-1])
        game.talks("Captain Rolf", WORK, "I have killed two trolls.")
        self.assertEqual(game.reads(), ["Its pages are empty: you have no writ at the moment."])

    def test_who_is_new_and_has_a_name_hands_them_out(self):
        self.assertIn("Hilda in Millbrook hands out 1 bounty", self.writs("A hunter named Hilda offers bounties: 2 goblins for 100 gold", area="Millbrook"))
        game = self.game()
        self.assertEqual(game.talks("Hilda", "Do you have any bounties for me?", "What is the bounty", TAKE)[-1], "Good. Come back to me when it is done.")
        self.assertIn("Hilda hands out no bounties any more", self.writs("Hilda hands out no more bounties"))

    def test_what_is_lost_comes_again_and_blocks_nothing(self):
        self.writs("Captain Rolf hands out writs: 3 goblins for 100 gold")
        game, code = self.game(), self.code("GOBLINS")
        self.takes(game, "Goblins")
        game.beings[game.HERO]["items"] = []
        game.hunts(code)
        self.assertEqual((len(game.carries("GOBLINS_WR")), len(game.carries(writbook.BOOK_TAG))), (1, 1))
        game.beings[game.HERO]["items"] = []
        game.comes_in()
        self.assertEqual((len(game.carries("GOBLINS_WR")), len(game.carries(writbook.BOOK_TAG))), (1, 1))
        game.comes_in()
        self.assertEqual((len(game.carries("GOBLINS_WR")), len(game.carries(writbook.BOOK_TAG))), (1, 1))

    def test_who_has_no_room_leaves_nothing_on_the_ground(self):
        self.writs("Captain Rolf hands out writs: 2 goblins for 100 gold")
        game, code, given = self.game(), self.code("GOBLINS"), []
        makes = game.CreateItemOnObject

        def falls(code, who, *_):
            it = makes(code, who)
            game.beings[who]["items"].remove(it)
            given.append(it)
            return it
        game.CreateItemOnObject = falls
        gone = []
        game.DestroyObject = lambda it, *_: gone.append(it)
        self.takes(game, "Goblins")
        self.assertTrue(given)
        self.assertEqual(gone, given)
        game.hunts(code, 2)
        self.assertEqual(game.at("GOBLINS"), 20)

    def test_without_things_to_carry(self):
        said = self.writs("Captain Rolf hands out writs without items: 3 goblins for 100 gold")
        self.assertIn("Nobody carries a paper or a book for them.", said)
        game = self.game()
        self.takes(game, "Goblins")
        self.assertEqual(game.beings[game.HERO]["items"], [])
        self.writs("Captain Rolf hands out writs with items")
        game = self.game()
        self.takes(game, "Goblins")
        self.assertEqual((len(game.carries("GOBLINS_WR")), len(game.carries(writbook.BOOK_TAG))), (1, 1))
        for words, rest, bare in (("Rolf hands out writs: 5 rats, without papers", "Rolf hands out writs: 5 rats", True), ("Rolf hands out writs with no items: 5 rats", "Rolf hands out writs: 5 rats", True),
                                  ("Rolf hands out writs: 5 rats, with a book", "Rolf hands out writs: 5 rats, with a book", None), ("Rolf hands out writs: 5 rats, with a rare ring", "Rolf hands out writs: 5 rats, with a rare ring", None),
                                  ("Rolf hands out writs: 5 rats, without a paper or a book. Ranks: Recruit, Scout", "Rolf hands out writs: 5 rats. Ranks: Recruit, Scout", True)):
            self.assertEqual(writbook.said_of(words), (rest, bare), words)

    def test_writs_of_before_work_without_a_paper(self):
        self.writs("Captain Rolf hands out writs: 2 goblins for 100 gold")
        game, code = self.game(), self.code("GOBLINS")
        for name in [name for who, name in game.vars if who == game.module and (name.endswith("_PAPER") or name in ("AU_WRITS_BOOK", "AU_WRIT_GOBLINS_SAYS"))]:
            del game.vars[game.module, name]
        self.takes(game, "Goblins")
        game.hunts(code, 2)
        game.talks("Captain Rolf", WORK, "I have killed two goblins.")
        self.assertEqual((game.gold, game.beings[game.HERO]["items"]), (100, []))

    def test_a_server_that_began_anew_knows_them_and_nobody_waits_for_its_calendar(self):
        self.writs("Captain Rolf hands out writs: 2 goblins for 100 gold, one a day")
        game, code = self.game(key="ABC"), self.code("GOBLINS")
        game.days = 9
        self.takes(game, "Goblins")
        game.hunts(code)
        later = self.game(key="ABC")
        later.kept = game.kept
        later.comes_in()
        self.assertEqual(later.at("GOBLINS"), 10)
        later.hunts(code)
        later.talks("Captain Rolf", WORK, "I have killed two goblins.")
        self.assertEqual((later.gold, later.at("GOBLINS")), (100, 0))
        self.assertEqual(self.takes(later, "Goblins")[-1], "Good. Come back to me when it is done.")  # day 1 is before day 9
        alone = self.game()
        self.takes(alone, "Goblins")
        self.assertEqual(alone.kept, {})  # an older saved game would know less than a database

    def test_it_is_changed_and_goes_without_a_trace(self):
        self.writs("Captain Rolf hands out writs: 3 goblins for 100 gold, 4 goblin ears, see the Old Crypt")
        self.assertIn("It pays 300 gold.", self.writs("the writ Goblins pays 300 gold"))
        self.assertEqual(self.game().vars[Object(1), "AU_WRIT_GOBLINS_GOLD"], 300)
        self.assertIn("hands out 2 writs", self.writs("remove the writ Goblin Ears"))
        self.assertNotIn("Ears", self.writs("which writs are there?"))
        self.assertIn("hands out 3 writs", self.writs("Captain Rolf also hands out a writ: 2 trolls, for 500 gold"))
        self.writs("Captain Rolf hands out no more writs")
        files = self.module.files()
        self.assertEqual([name for name, data in files.items() if re.search(rb"AU_WRIT|au_writ", data) and not name.startswith(("au_writ", "q_", "itempalcus"))], [])  # the blueprints stay in the palette, and nothing gives them to anybody
        self.assertEqual([name for name, data in files.items() if name.endswith(".utc") and (b"au_writ" in data or b"goblin_ear" in data)], [])  # nobody carries ears any more that nobody asks for
        self.assertIn("Nobody hands out writs", self.writs("which writs are there?"))

    def test_half_a_name_is_enough_if_only_one_begins_so(self):
        """ "The writ Goblins pays 300 gold" made a second one, Writ Goblins, with an ambush of ten "writ goblins", for the first one is called Goblins of the Old Crypt"""
        self.writs("Captain Rolf hands out writs: 3 goblins in the Old Crypt for 100 gold, 4 goblin ears for 20 gold")
        self.assertIn("It pays 300 gold.", self.writs("the writ Goblins pays 300 gold"))
        listed = self.writs("which writs are there?")
        self.assertEqual([listed.count(name) > 0 for name in ("Goblin Ears", "Goblins of the Old Crypt", "Writ Goblins")], [True, True, False])
        self.assertIn("hands out 1 writ", self.writs("remove the writ Goblins"))
        rows = [("A", Writ(title="Goblins of the Old Crypt"), "ROLF"), ("B", Writ(title="Goblins of the Mine"), "ROLF")]
        with self.assertRaisesRegex(ValueError, "Goblins of the Old Crypt and Goblins of the Mine begin like that"):
            shelf.SHELF["writs"].tools[0].do.__globals__["spoken_of"]("the writ Goblins pays 3 gold", rows)

    def test_a_quest_and_a_new_talk_leave_them_there(self):
        self.writs("Captain Rolf hands out writs: 1 goblin for 100 gold")
        said = "\n".join(map(str, self.module.call("write_conversation", name="rolf_new", speaker="Captain Rolf", lines=[{"text": "Halt!", "replies": [{"text": "I am only passing."}]}])))
        self.assertIn("still hands out writs in it", said)
        game = self.game()
        self.assertEqual(self.takes(game, "Goblin")[0], "Halt!")
        self.module.call("make_quest", what="Captain Rolf has lost his ring in the Old Crypt, for 10 gold")
        self.assertIn(WORK, [one["text"] for one in dialogs.every(dialogs.lines_in(self.module.files()["rolf_new.dlg"])) if one["if"] == writtalk.IF])
        self.module.call("make_quest", what="remove the quest Captain Rolf's Ring")
        ours = lambda name: b"au_writ" in self.module.files()[name]
        self.assertEqual((ours("captain_rolf.dlg"), ours("rolf_new.dlg")), (False, True))  # nobody speaks the old one any more, and it offered the writs for ever
        self.writs("Captain Rolf hands out no more writs")
        self.assertEqual((ours("captain_rolf.dlg"), ours("rolf_new.dlg")), (False, False))

    def test_what_is_wrong_changes_nothing(self):
        before = {name: bytes(data) for name, data in self.module.files().items()}
        for what, why in (("hands out writs: 5 goblins", "who hands them out"), ("Captain Rolf hands out writs: kill 5 flumphs", "is called 'flumphs'"), ("Captain Rolf hands out writs: 5 goblins in the Moon", "No area is called"),
                          ("Captain Rolf hands out writs: 5 goblins for 9 gold, for rank 8", "There is no rank"), ("Captain Rolf hands out writs: 5 goblins, after \"The Dragon\"", "No quest is called"), ("remove the writ Dragons", "Which one"),
                          ("Captain Rolf hands out writs", "what has to be done")):
            with self.subTest(what), self.assertRaisesRegex(Exception, why):
                self.writs(what)
        self.assertEqual({name for name, data in self.module.files().items() if before.get(name) != bytes(data)}, set())


class Files(unittest.TestCase):
    def test_the_scripts_are_compiled_as_they_are(self):
        rows = dict(line.split() for line in (SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        both = hashlib.sha256(source("au_writ_inc.nss"))
        self.assertEqual(rows, {name: hashlib.sha256(source(f"{name}.nss") + source("au_writ_inc.nss")).hexdigest() for name in ("au_writ", "au_writ_if")}, f"The source was changed ({both.hexdigest()[:8]}): compile it and put its fingerprint into compiled.txt")
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        for name in rows:
            self.assertFalse(re.search(r"[^\x00-\x7f]", source(f"{name}.nss").decode()))
            self.assertEqual(Compiler(lambda one: nwscript if one == "nwscript.nss" else source(one)).compile(f"{name}.nss")[0], (SCRIPTS / f"{name}.ncs").read_bytes(), name)

    def test_every_kind_of_writ_has_whole_sentences(self):
        for parts in ((Part("kill", "goblins", 10),), (Part("kill", "goblin chief", 1, ("Old Crypt",)),), (Part("bring", "wolf pelts", 5),), (Part("see", "", 2, ("Old Crypt", "Fort Elm")),), (Part("kill", "rats", 2), Part("see", "", 1, ("Fort Elm",)))):
            for writ in (Writ(parts, "One", 1, 5, 10, 20), Writ(parts, "One", 1, 5, gives="rare ring", luck=20), Writ(parts, "One", 1, 5, free=True)):
                writer = writing.Writer("ROLF", "Captain Rolf", ranks=(("Newcomer", 0), ("Ally", 3)))
                for text in [one["text"] for one in dialogs.every([dialogs.line_of({"text": "Hello.", "replies": writtalk.lines_for(writer, [("ONE", writ)])})])] + [*writtalk.in_journal(writer, writ, "Old Crypt").values()]:
                    self.assertRegex(re.sub(r"<CUSTOM\d+>", "3", text), r"^[A-Z0-9](?!.*(?:\s\s|\s[.,?!]|the the |\ba [aeiou]|\bin Old\b)).*[.!?]$", (writ, text))


if __name__ == "__main__":
    unittest.main()
