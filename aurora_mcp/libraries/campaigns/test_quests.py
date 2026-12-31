"""Tests of the library "campaigns": what a sentence says about a quest, what is written into the module for it, and whether a player gets through: the conversations and the scripts of the finished module are played here,
without the game, by the machine for scripts of the library "life"."""
import ast
import hashlib
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import erf, gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402
from nwn.types import FileMagic  # noqa: E402

import aurora_mcp  # noqa: E402
import books  # noqa: E402
import chaptering  # noqa: E402
import demands  # noqa: E402
import dialogs  # noqa: E402
import goods  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import questasked  # noqa: E402
import questing  # noqa: E402
import questlines  # noqa: E402
import questplay  # noqa: E402
import questtalk  # noqa: E402
import questwords  # noqa: E402
import ready  # noqa: E402
import shelf  # noqa: E402
import store  # noqa: E402
import terrain  # noqa: E402
import test_foes  # noqa: E402
import test_scripts  # noqa: E402
import test_shops  # noqa: E402
import test_smallgame  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
SCRIPTS, NOBODY = HERE / "scripts", Object.INVALID
PLACES = ("Old Crypt", "Fort Elm", "Wolf Forest", "The Sunken Ruins", "Millbrook")
THERE = {"hermit", "captain rolf", "anna", "marta", "goblin chief", "old hermit"}
DIES, ENTERS, GOT, IN = 5010, 4002, 3007, 3004


def world():
    """The small game of the shops, for it has wares: somebody loses them, and somebody gives them"""
    return test_shops.world()


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


def as_said(words):
    """What a sentence says, without all that it doesn't say"""
    one = questwords.read(words, PLACES, lambda who: who.lower() in THERE)
    return {name: value for name, value in one._asdict().items() if value != one._field_defaults[name]}


class Words(unittest.TestCase):
    def test_the_ring_of_somebody_s_mother_is_a_ring(self):
        """It was a quest to bring the mother home: "My ring can't come back alone" """
        for words, what, more in (("Marta has lost her mother's ring at the well, for 150 gold", "Marta's mother's ring", {"spot": "the well", "gold": 150}),
                                  ("Marta wants her husband's amulet back from the bandits, 300 gold", "Marta's husband's amulet", {"spot": "the bandits", "gold": 300, "held": True}),
                                  ("the captain asks for five healing potions from the smugglers", "healing potions", {"spot": "the smugglers", "many": 5, "held": True}),
                                  ("the priest wants the holy book from the cellar", "holy book", {"spot": "the cellar"}),  # a cellar has nothing in its hands
                                  ("Marta has lost her ring at the well in Fort Elm", "Marta's ring", {"spot": "the well", "where": "Fort Elm"}),
                                  ("Captain Rolf wants the wolf at the bridge in the Wolf Forest dead", "wolf", {"spot": "the bridge", "where": "Wolf Forest"})):
            with self.subTest(words):
                said = as_said(words)
                self.assertEqual({key: value for key, value in said.items() if key not in ("giver", "goal")} | {"spot": said["spot"].removeprefix("the ")}, {"what": what} | more | {"spot": more["spot"].removeprefix("the ")})
                self.assertEqual(said["goal"], "gather" if "many" in more else "kill" if "dead" in words else "fetch")
        self.assertEqual(as_said("Marta asks you to find her mother in the Old Crypt")["goal"], "home")

    def test_what_is_said_about_such_a_place(self):
        quest = questwords.Quest(giver="Marta", goal="fetch", what="Marta's husband's amulet", spot="the bandits", held=True)
        said = questlines.words_of(quest, "Salt Harbor", "Salt Harbor", "Marta", questing.in_words(quest, "has"))
        self.assertIn("I have lost my husband's amulet to the bandits in Salt Harbor.", said["asks"])
        self.assertIn("Marta in Salt Harbor has lost an amulet and asks for it back. It must be with the bandits in Salt Harbor.", said["10"])
        self.assertIn("by the well in the Old Crypt", questlines.words_of(quest._replace(spot="well"), "Fort Elm", "Old Crypt", "Marta", questing.in_words(quest._replace(spot="well"), "by"))["asks"])

    def test_her_cow_bell_does_not_walk_home(self):
        for words, goal in (("Marta wants her cow bell back", "fetch"), ("Marta wants her cow back", "home"), ("Marta has lost her dog collar", "fetch")):
            self.assertEqual(as_said(words)["goal"], goal, words)

    def test_who_asks_for_what(self):
        for words, giver, goal, what, more in (
                ("a quest: Marta has lost her ring in the Old Crypt, for 200 gold", "Marta", "fetch", "Marta's ring", {"where": "Old Crypt", "gold": 200}),
                ("the innkeeper asks for ten wolf pelts and pays 100 gold and 200 xp", "the innkeeper", "gather", "wolf pelts", {"many": 10, "gold": 100, "xp": 200}),
                ("Captain Rolf wants the goblin chief in the Old Crypt dead", "Captain Rolf", "kill", "goblin chief", {"where": "Old Crypt"}),
                ("the priest asks the players to kill the goblin chief in the Old Crypt for 1,300 gold", "the priest", "kill", "goblin chief", {"where": "Old Crypt", "gold": 1300}),
                ("the priest asks the players to bring a letter to Captain Rolf in Fort Elm", "the priest", "bring", "letter", {"where": "Fort Elm", "to": "Captain Rolf"}),
                ("Marta wants a letter delivered to Rolf", "Marta", "bring", "letter", {"to": "Rolf"}),
                ("Marta asks you to find her daughter in the Old Crypt and bring her home", "Marta", "home", "daughter", {"where": "Old Crypt"}),
                ("the farmer's cow is lost in the Wolf Forest", "the farmer", "home", "cow", {"where": "Wolf Forest"}),
                ("the guard asks the players to escort him to Fort Elm", "the guard", "home", "guard", {"to": "Fort Elm"}),
                ("the guard asks the players to escort the merchant to Fort Elm", "the guard", "home", "merchant", {"to": "Fort Elm"}),
                ("the captain wants somebody to explore The Sunken Ruins, 150 xp", "the captain", "reach", None, {"where": "The Sunken Ruins", "xp": 150}),
                ("Rolf sends the players to Fort Elm", "Rolf", "reach", None, {"where": "Fort Elm"}),
                ("the captain asks the players to talk to the hermit in the Wolf Forest", "the captain", "talk", None, {"where": "Wolf Forest", "to": "the hermit"}),
                ("kill the wolves in the Wolf Forest for the hunter, 50 gold", "the hunter", "kill", "wolves", {"many": 0, "where": "Wolf Forest", "gold": 50}),
                ("the captain asks for help with the goblins in the Old Crypt", "the captain", "kill", "goblins", {"many": 0, "where": "Old Crypt"}),
                ("bring ten wolf pelts to the hunter", "the hunter", "gather", "wolf pelts", {"many": 10}),
                ("Marta wants to have her ring back", "Marta", "fetch", "Marta's ring", {}),
                ("Marta misses the amulet of her mother", "Marta", "fetch", "amulet of her mother", {}),
                ("the priest gives 100 xp and a healing potion as a reward for the holy book from the Old Crypt", "the priest", "fetch", "holy book", {"where": "Old Crypt", "xp": 100, "gives": "healing potion"}),
                ("the mayor asks to clear out all goblins in the Old Crypt, only for level 3", "the mayor", "kill", "goblins", {"many": 0, "where": "Old Crypt", "level": 3}),
                ("Marta wants somebody to clear the Old Crypt of its skeletons, for 200 gold", "Marta", "kill", "skeletons", {"many": 0, "where": "Old Crypt", "gold": 200}),  # it was a quest to fetch some from there
                ("the mayor asks the players to rid Fort Elm of the wolves", "the mayor", "kill", "wolves", {"many": 0, "where": "Fort Elm"}),
                ("the priest asks to rid us of the wolves in the Wolf Forest", "the priest", "kill", "wolves", {"many": 0, "where": "Wolf Forest"}),
                ("the captain wants 5 goblins dead, for 0 gold", "the captain", "kill", "goblins", {"many": 5, "free": True}),
                ("Marta has lost her ring in the Old Crypt, for nothing", "Marta", "fetch", "Marta's ring", {"where": "Old Crypt", "free": True}),
                ("the priest pays nothing for the holy book from the Old Crypt", "the priest", "fetch", "holy book", {"where": "Old Crypt", "free": True}),
                ("the smith needs five iron ingots, 80 gold, only after \"The Lost Ring\"", "the smith", "gather", "iron ingots", {"many": 5, "gold": 80, "after": "The Lost Ring"})):
            self.assertEqual(as_said(words), {"giver": giver, "goal": goal, **({"what": what} if what else {}), **more}, words)

    def test_the_users_own_words(self):
        had = as_said('a quest "The Lost Ring": Marta wants her ring back, it lies in the Old Crypt. asks: "Please find my ring!" waits: "No ring yet?" thanks: "My ring! Bless you." journal: "Find it."')
        self.assertEqual(had, {"title": "The Lost Ring", "giver": "Marta", "goal": "fetch", "what": "Marta's ring", "where": "Old Crypt",
                               "says": {"asks": "Please find my ring!", "waits": "No ring yet?", "thanks": "My ring! Bless you.", "10": "Find it."}})
        self.assertEqual(as_said("pays 300 gold and 100 xp"), {"gold": 300, "xp": 100})  # about a quest that is there

    def test_every_kind_of_quest_has_whole_sentences(self):
        for goal, what, many, to in (("fetch", "Marta's ring", 1, ""), ("fetch", "silver amulet", 1, ""), ("gather", "wolf pelts", 10, ""), ("kill", "goblin chief", 1, ""), ("kill", "wolves", 0, ""), ("bring", "letter", 1, "Rolf"), ("talk", "", 1, "the hermit"),
                                     ("reach", "", 1, ""), ("home", "daughter", 1, ""), ("home", "merchant", 1, "Fort Elm")):
            for place in ("Old Crypt", ""):
                said = questlines.words_of(questwords.Quest("T", "Marta", goal, what, many, place, to, 50), "Millbrook", place or to, "Marta")
                self.assertLessEqual({"asks", "waits", "thanks", "later", "goes", "10", "20", "30", "ready"}, said.keys())
                for name, text in said.items():
                    self.assertNotRegex(text, r"[{}]|\s\s|\s[.,?!]|^\s|the the |\bin (?:Old|the The)\b", (goal, what, place, name))
                    self.assertRegex(text, r"^(?:$|[A-Z].*[.!?]$)", (goal, what, name))


# ---- a game to play in -----------------------------------------------------------------------------------------------------------------
class Asked(unittest.TestCase):
    """A quest inside of a whole wish is one thing, and nothing in it is to be built beside the bar"""
    def test_a_quest_in_a_whole_wish(self):
        for wish, words, more in (("A village with an inn, and a quest: the innkeeper wants the rats in the cellar dead, for 50 gold. In the inn sits a bard.", "a quest: the innkeeper wants the rats in the cellar dead, for 50 gold", ["bard", "inn", "village"]),
                                  ('A town, a quest "The Lost Ring": Marta wants her ring back. asks: "Find it!" thanks: "Good." And a well.', 'a quest "The Lost Ring": Marta wants her ring back. asks: "Find it!" thanks: "Good."', ["town", "well"]),
                                  ("A quest where the baker wants 3 bags of flour; a mill", "A quest where the baker wants 3 bags of flour", [])):
            quests = [one for one in demands.heard(wish) if one.kind == "quest"]
            self.assertEqual([one.words for one in quests], [words.rstrip(".") if not words.endswith('."') else words], wish)
            self.assertEqual(ready.calls(quests[0].how), [("make_quest", {"what": quests[0].words.replace('"', "'")})])
            self.assertEqual([word for word in more if not any(word in one.words for one in demands.heard(wish) if one.kind and one.kind != "quest")], [], wish)

    def test_who_only_says_that_there_shall_be_one(self):
        self.assertEqual([(one.words, one.many) for one in questasked.hears("A small crypt with three quests")], [("three quests", 3)])
        said = questasked.hears("A guard, and he gives a quest")[0].how
        self.assertIn("who asks for what", said)
        self.assertEqual(ready.calls(said), [])  # nobody brings it as it stands there
        self.assertEqual([(one.words, one.many) for one in demands.heard("A forest without quests") if one.kind == "quest"], [("without quests", 0)])

    def test_a_story_told_in_several_sentences_is_left_to_who_understands_it(self):
        """The library "wishes" makes a quest of what a whole wish tells. Only one that is all in its own words is made here"""
        one = next(one for one in demands.heard("A baker asks for help: his flour is gone. Make a quest of it, with a reward.") if one.kind == "quest")
        self.assertIn("write_conversation", {tool for tool, _ in ready.calls(one.how)})

    def test_dots_that_somebody_says_leave_nothing_open(self):
        (tool, given), = ready.calls(questasked.hears('A quest: Marta wants her ring back. asks: "My ring... where is it?"')[0].how)
        self.assertEqual((tool, questwords.read(given["what"]).says["asks"]), ("make_quest", "My ring... where is it?"))

    def test_words_that_another_tool_got(self):
        self.assertEqual(questasked.takes(["a quest: Marta has lost her ring"], {}), {"what": "a quest: Marta has lost her ring"})
        self.assertIsNone(questasked.takes(["a quest"], {}))
        self.assertIsNone(questasked.takes(["an old chest"], {}))


class Game(test_scripts.World):
    """The finished module, with one player in it who can talk, open, kill and walk into another area. The journal is the variable that the game itself sets"""
    HERO = Object(500)

    def __init__(self, files):
        for name in ("au_quest", "au_quest_if"):
            test_scripts.built.setdefault(name, Compiler(source, debug_info=True).compile(f"{name}.nss")[:2])
        super().__init__({"name": "Module", "tag": "MODULE"})
        self.files, self.module, self.beings, self.gold, self.xp, self.params, self.speaker, self.masters = files, Object(1), {Object(1): self.beings[Object(1)]}, 0, 0, {}, NOBODY, {}
        self.vars = {(self.module, name): value for name, value in variables_of(load_gff(files["module.ifo"])[0]).items()}
        self.beings[self.HERO], self.next = {"name": "Hero", "tag": "", "pc": True, "x": 0.0, "area": NOBODY, "items": [], "slots": {}, "level": 1}, 900
        for name, data in files.items():
            if name.endswith(".git"):
                area, root = self.new(name=name[:-4], tag=name[:-4]), load_gff(data)[0]
                self.vars |= {(area, key): value for key, value in variables_of(root).items()}
                for one in (*(root.get("Creature List") or ()), *(root.get("Placeable List") or ())):
                    who = self.new(name=questing.name_of(one), tag=str(one.get("Tag", "")), area=area, x=0.0, fields=one, talk=str(one.get("Conversation") or "").lower())
                    self.vars |= {(who, key): value for key, value in variables_of(one).items()}
                    self.beings[who]["items"] = [self.thing(it) for it in one.get("ItemList") or ()]

    def new(self, **about):
        self.next += 1
        self.beings[who := Object(self.next)] = {"items": [], "slots": {}, **about}
        return who

    def thing(self, fields):
        it = self.new(name=questing.name_of(fields), tag=str(fields.get("Tag", "")), fields=fields)
        self.vars |= {(it, key): value for key, value in variables_of(fields).items()}
        return it

    def called(self, name):
        return next(who for who, one in self.beings.items() if one.get("name", "").lower() == name.lower())

    def runs(self, script, event=0, me=None, **about):
        self.event = {"event": event, **about}
        machine = test_scripts.Machine(script, self, me or self.module)
        machine.run()
        return machine

    # ---- what a player does
    def fits(self, line):
        if not line["if"]:
            return True
        self.params = line["if_values"]
        machine = self.runs(line["if"], me=self.speaker)
        return bool(machine._stack.pop_int())

    def talks(self, name, *answers):
        """Clicks on somebody and gives these answers, each by its first words -> all that they say"""
        self.speaker, heard = self.called(name), []
        lines = dialogs.lines_in(self.files[f"{self.beings[self.speaker]['talk']}.dlg"])
        answers = [*answers]
        while line := next((one for one in lines if self.fits(one)), None):
            heard.append(line["text"])
            self.does(line)
            may = [one for one in line["replies"] if self.fits(one)]
            if not may or not answers:
                break
            said = answers.pop(0)
            answer = next((one for one in may if one["text"].startswith(said)), None)
            assert answer, f"nobody can say {said!r} here, only {[one['text'] for one in may]}"
            self.does(answer)
            lines = answer["replies"]
        self.speaker = NOBODY
        assert not answers, f"nobody hears {answers} any more"
        return heard

    def does(self, line):
        if line["quest"]:
            self.AddJournalQuestEntry(line["quest"], line["quest_entry"], self.HERO, 1, 0, 0)
        if line["do"]:
            self.params = line["do_values"]
            self.runs(line["do"], me=self.speaker)
        self.params = {}

    def opens(self):
        """Takes all that lies in the chests of the module"""
        for box in [who for who, one in self.beings.items() if "HasInventory" in one.get("fields", ())]:
            for it in self.beings[box]["items"]:
                self.gets(it)
            self.beings[box]["items"] = []

    def gets(self, it):
        self.beings[self.HERO]["items"].append(it)
        self.event = {}
        if str(load_gff(self.files["module.ifo"])[0].get("Mod_OnAcquirItem", "")).lower() == "au_quest":
            self.runs("au_quest", GOT, item=it)

    def kills(self, name):
        for who in [who for who, one in self.beings.items() if one.get("name") == name and not one.get("dead")]:
            self.beings[who]["dead"] = True
            if str(self.beings[who]["fields"].get("ScriptDeath", "")).lower() == "au_quest":
                self.runs("au_quest", DIES, me=who, who=self.HERO)
            for it in self.beings[who]["items"]:
                self.gets(it)

    def walks_into(self, area):
        code = next(who for who, one in self.beings.items() if one.get("name") == area)
        if str(load_gff(self.files[f"{area}.are"])[0].get("OnEnter", "")).lower() == "au_quest":
            self.runs("au_quest", ENTERS, me=code, who=self.HERO)

    def at(self, tag):
        return self.GetLocalInt(self.HERO, f"NW_JOURNAL_ENTRY{tag}")

    def comes_in(self):
        """The player comes into the module: from the one before, from a saved game, or once more to a server"""
        if str(load_gff(self.files["module.ifo"])[0].get("Mod_OnClientEntr", "")).lower() == "au_quest":
            self.runs("au_quest", IN)

    # ---- what the scripts ask for
    went, dark, key = "", False, ""  # the key is empty for who plays alone
    FadeToBlack = lambda self, *_: setattr(self, "dark", True)
    FadeFromBlack = lambda self, *_: setattr(self, "dark", False)
    SendMessageToPC = lambda self, who, text: self.did.append(("told", text))
    GetPCPublicCDKey = lambda self, *_: self.key
    GetModuleName = lambda self: store.spoken(load_gff(self.files["module.ifo"])[0]["Mod_Name"])
    GetCampaignString = lambda self, base, name, _: self.kept.get(name, "")
    SetCampaignString = lambda self, base, name, value, _: self.kept.__setitem__(name, value)

    def StartNewModule(self, name, *_):
        self.went = name

    GetPCSpeaker = lambda self: self.HERO if self.speaker != NOBODY else NOBODY
    GetEnteringObject = GetLastUsedBy = GetLastKiller = GetModuleItemAcquiredBy = lambda self, *_: self.HERO
    GetModuleItemAcquired = lambda self: self.event["item"]
    GetScriptParam = lambda self, name: str(self.params.get(name, ""))
    GetModule = lambda self: self.module
    GetFirstFactionMember = GetFirstPC = lambda self, *_: self.HERO
    GetNextFactionMember = GetNextPC = lambda self, *_: NOBODY
    GetFactionEqual = lambda self, a, b: int(a == b)
    GetMaster = lambda self, who: self.masters.get(who, NOBODY)
    GetHenchman = lambda self, who, n: ([one for one in self.masters] + [NOBODY] * 9)[n - 1]
    GetMaxHenchmen = lambda self: 1
    AddHenchman = lambda self, master, who: self.masters.__setitem__(who, master)
    RemoveHenchman = lambda self, master, who: self.masters.pop(who, None) and None
    GetEventScript = lambda self, who, event: self.vars.get((who, event), "nw_c2_default1")
    SetEventScript = lambda self, who, event, script: self.vars.__setitem__((who, event), script) or 1
    GetObjectByTag = GetWaypointByTag = lambda self, tag, *_: next((who for who, one in self.beings.items() if one.get("tag") == tag), NOBODY)
    GetIsDead = lambda self, who: int(bool(self.one(who).get("dead")))

    def AddJournalQuestEntry(self, tag, n, who, party, everybody, back):
        self.vars[who, f"NW_JOURNAL_ENTRY{tag}"] = max(n, self.at(tag))

    def GiveGoldToCreature(self, who, n, *_):
        self.gold += n

    def GiveXPToCreature(self, who, n):
        self.xp += n

    def CreateItemOnObject(self, code, who, *_):
        self.beings[who]["items"].append(it := self.thing(load_gff(self.files[f"{code}.uti"])[0] if f"{code}.uti" in self.files else {"Tag": code}))
        return it

    def DestroyObject(self, it, *_):
        for one in self.beings.values():
            one["items"] = [other for other in one["items"] if other != it]


class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One module for all of it, which takes a few seconds: each test makes its quest and takes it back"""
        cls.opened = paper.opened(world())
        cls.module = cls.opened.__enter__()
        cls.addClassCleanup(cls.opened.__exit__, None, None, None)
        for name in ("Millbrook", "Old Crypt"):
            cls.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        cls.module.call("make_person", area="Millbrook", who="Marta: a young woman in a blue dress")
        cls.module.call("make_person", area="Millbrook", who="Rolf: a guard in chainmail")
        cls.module.call("make_person", area="Millbrook", who="Olga: an old woman in a green dress")

    def quest(self, what, **more):
        return "\n".join(map(str, self.module.call("make_quest", what=what, **more)))

    def game(self):
        return Game({name: bytes(data) for name, data in self.module.files().items()})

    def tearDown(self):
        for tag, title, _ in questing.known(self.module.files()):
            self.quest(f"remove the quest {tag}")

    def test_something_is_found(self):
        said = self.quest("Marta has lost her ring in the Old Crypt, for 200 gold and 50 xp")
        self.assertRegex(said, r"Quest Marta's Ring \(MARTAS_RING\): Marta in Millbrook asks for it, for 200 gold and 50 XP for each player of the party\.\nIt lies in the plc_chest1 at")
        self.assertIn("No way leads into Old Crypt yet", said)  # so nobody knows which end of it is the far one
        game = self.game()
        self.assertEqual(game.talks("Marta", "Not now."), ["I have lost my ring in the Old Crypt. I will give you 200 gold for it. Will you find it and bring it back to me?"])
        self.assertEqual(game.at("MARTAS_RING"), 0)  # who says no can come again
        self.assertEqual(game.talks("Marta", questlines.YES)[-1], "Thank you! I will wait here.")
        self.assertEqual((game.at("MARTAS_RING"), game.talks("Marta", questlines.WHAT)[0]), (10, "Have you found my ring yet?"))
        game.opens()
        self.assertEqual(game.at("MARTAS_RING"), 20)
        self.assertEqual(game.talks("Marta"), ["You have found my ring! Thank you."])
        self.assertEqual((game.at("MARTAS_RING"), game.gold, game.xp, game.beings[game.HERO]["items"]), (30, 200, 50, []))
        self.assertEqual((game.talks("Marta"), game.gold), (["Thank you again for your help."], 200))  # it is paid once
        early = self.game()
        early.opens()  # before anybody asked
        self.assertEqual(early.at("MARTAS_RING"), 0)
        self.assertEqual(early.talks("Marta", questlines.YES)[-1], "You have found my ring! Thank you.")
        self.assertEqual((early.at("MARTAS_RING"), early.gold), (30, 200))

    def test_plain_goods_look_like_what_they_are(self):
        """Honey cakes and a bale of wool had the look of a quartz crystal, and "nobody is called honey" """
        for words, code, icon in (("Marta wants three honey cakes", "q_honey_cake", 99), ("Marta wants a bale of wool", "q_bale_of_wool", 165), ("Marta wants a small bell", "q_small_bell", 48)):
            with self.subTest(words):
                said = self.quest(words)
                self.assertNotRegex(said, "looks like|is called")
                item = load_gff(self.module.files()[f"{code}.uti"])[0]
                self.assertEqual((int(item["ModelPart1"]), int(item["Plot"]), str(item["Comment"])[:12]), (icon, 1, "make_quest: "))

    def test_somebody_else_has_it(self):
        """"From the bandits" was the name of an area that isn't there, and the quest was refused"""
        said = self.quest("Marta wants her husband's ring back from the goblins, 60 gold")
        self.assertIn("1 x Goblin in Old Crypt carries 1 each.", said)
        self.assertNotIn("is no enemy of players", said)
        self.assertIn("Olga is no enemy of players, so they have to strike first", self.quest("Marta wants her letter back from Olga"))  # who was there before stays as they were
        game = self.game()
        self.assertEqual(game.talks("Marta", questlines.YES)[0], "I have lost my husband's ring to the goblins in the Old Crypt. I will give you 60 gold for it. Will you find it and bring it back to me?")
        game.opens()
        self.assertEqual(game.at("MARTAS_HUSBANDS_RING"), 10)  # it lies in no chest
        for name in {one["name"] for one in game.beings.values() if "oblin" in one.get("name", "")}:
            game.kills(name)
        self.assertEqual(game.at("MARTAS_HUSBANDS_RING"), 20)
        self.assertEqual((game.talks("Marta"), game.gold), (["You have found my husband's ring! Thank you."], 60))

    def test_it_lies_beside_what_they_named(self):
        """"At the well" was such an area, too. The chest that is there is far away from it, so another one stands beside it"""
        chest = lambda: [(round(float(one["X"])), round(float(one["Y"])), [questing.name_of(it) for it in one.get("ItemList") or ()]) for one in load_gff(self.module.files()["oldcrypt.git"])[0]["Placeable List"]
                         if "chest" in str(one["TemplateResRef"]).lower()]
        before = chest()
        self.module.call("place", area="Old Crypt", things=[{"kind": "placeable", "what": "Table", "x": 45, "y": 45}])
        self.assertIn("by the table", said := self.quest("Marta has lost her ring at the table in the Old Crypt, for 200 gold"))
        new = [one for one in chest() if one[:2] not in [old[:2] for old in before]]
        self.assertEqual(len(new), 1, said)
        self.assertLess(max(abs(new[0][0] - 45), abs(new[0][1] - 45)), questing.NEAR)
        self.assertEqual(new[0][2], ["Marta's Ring"])
        with self.assertRaisesRegex(Exception, "No area is called '(?:the )?lighthouse', and nothing and nobody in one is"):
            self.quest("Marta has lost her ring at the lighthouse, for 200 gold")

    def test_somebody_has_to_die(self):
        said = self.quest("Rolf wants 3 goblins in the Old Crypt dead")
        self.assertIn("50 gold and 100 XP", said)  # nobody said a reward, and it is told
        root = load_gff(self.module.files()["oldcrypt.git"])[0]
        self.assertEqual({one["FactionID"] for one in root["Creature List"] if str(one["Tag"]) == "GOBLIN"} | {load_gff(self.module.files()["goblin.utc"])[0]["FactionID"]}, {1})  # made to be killed, so they are enemies, whatever this game knows of goblins
        self.assertIn("is no enemy of players, so they have to strike first", self.quest("Marta wants Olga dead"))
        game = self.game()
        game.talks("Rolf", questlines.YES)
        goblins = [who for who, one in game.beings.items() if "oblin" in one.get("name", "")]
        self.assertEqual(len(goblins), 3)
        self.assertEqual(game.talks("Rolf")[0], "Are they dead yet?")
        game.kills(game.beings[goblins[0]]["name"])
        self.assertEqual(game.at("GOBLINS"), 20)
        self.assertEqual((len([one for one in game.did if one[0] == "FloatingTextStringOnCreature"]), game.talks("Rolf")[0]), (2, "So it is done. Thank you, we can sleep again."))
        self.assertEqual((game.gold, game.xp), (50, 100))

    def test_a_letter_goes_to_somebody(self):
        self.quest("Marta asks the players to bring a letter to Rolf, for 30 gold")
        game = self.game()
        self.assertEqual(game.talks("Rolf"), ["Good day to you."])
        game.talks("Marta", questlines.YES)
        self.assertEqual([game.beings[it]["name"] for it in game.beings[game.HERO]["items"]], ["Letter"])
        self.assertEqual(game.talks("Rolf"), ["This is for me? Thank you."])
        self.assertEqual((game.at("LETTER_FOR_ROLF"), game.beings[game.HERO]["items"]), (20, []))
        self.assertEqual(game.talks("Marta"), ["It has arrived? Thank you!"])
        self.assertEqual((game.at("LETTER_FOR_ROLF"), game.gold), (30, 30))

    def test_the_steps_are_a_call_that_can_be_made(self):
        for steps in (["talk to Marta"], ['go to "Cave, Lower"'], ['go to "Smuggler\'s Cave, Lower"']):
            call = questplay.again(mock.Mock(steps=steps))
            self.assertEqual(ast.literal_eval(call[len("inspect_module("):-1]), f"play: {steps[0]}")

    def test_so_many_letters_as_shall_arrive_are_handed_over(self):
        """Marta gave one of the five, and Rolf waited for five: nobody came to the end of it"""
        self.quest("Marta asks the players to bring five letters to Rolf, for 30 gold")
        game = self.game()
        game.talks("Marta", questlines.YES)
        self.assertEqual(len(game.beings[game.HERO]["items"]), 5)
        game.talks("Rolf")
        self.assertEqual((game.at("LETTERS_FOR_ROLF"), game.beings[game.HERO]["items"]), (20, []))

    def playable(self):
        """The scripts as they would be for the small game, which knows only few of the functions"""
        built = {f"{name}.ncs": Compiler(source).compile(f"{name}.nss")[0] for name in ("au_quest", "au_quest_if")}
        self.enterContext(mock.patch.object(questing, "script_files", lambda known=questing.script_files: known() | built))

    def test_a_quest_for_another_game_is_not_judged(self):
        """Its script calls a function that came with a newer game than the one that is here"""
        self.playable()
        names = [name for those in test_smallgame.FUNCTIONS.values() for name in re.findall(r"(\w+)\(", those)]
        called = b"\x05\x00" + names.index("GetPCSpeaker").to_bytes(2, "big")
        newer = {name: data.replace(called, b"\x05\x00" + (5000).to_bytes(2, "big")) for name, data in questing.script_files().items() if name.endswith(".ncs") and called in data}
        self.assertTrue(newer)
        self.enterContext(mock.patch.object(questing, "script_files", lambda known=questing.script_files: known() | newer))
        self.assertNotIn("Played", self.quest("Marta asks the players to bring a letter to Rolf, for 30 gold"))

    def test_each_quest_is_played_as_soon_as_it_is_made(self):
        self.playable()
        said = self.quest("Marta asks the players to bring a letter to Rolf, for 30 gold")
        self.assertIn("Played from the first word to the last, and it can be done.", said)
        self.assertIn('inspect_module("play: in Millbrook, talk to Marta, say I will do it., talk to Rolf, talk to Marta")', said)
        self.assertIn('after "go to Old Crypt" no door and no way out leads to Old Crypt from here', self.quest("Olga has lost her ring in the Old Crypt, for 30 gold"))

    def test_the_play_finds_what_is_missing(self):
        """Somebody takes a line away, and nobody can come to the end any more"""
        self.playable()
        self.quest("Marta asks the players to talk to Rolf, for 30 gold")
        files = self.module.files()
        rolf = next(name for name, data in files.items() if name.endswith(".dlg") and b"So that is why you came" in bytes(data))
        with mock.patch.dict(files, {rolf: questtalk.without(bytes(files[rolf]), "WORD_WITH_ROLF")}), mock.patch.object(self.module.check, "files", lambda: files):
            said = questplay.played(questing.opened(shelf.bench.jobs(), ()), "WORD_WITH_ROLF")
        self.assertIn("Played, and so far nobody comes to its end: after \"talk to Marta\" the journal says no more than", said[0])

    def test_who_has_a_talk_of_their_own_can_be_taken_along(self):
        """Their conversation had no line for it, so nobody could set out with them"""
        self.playable()
        self.module.call("write_conversation", name="rolfs_talk", speaker="Rolf", lines=[{"text": "Halt!", "replies": [{"text": "Good day.", "replies": [{"text": "Move on."}]}, {"text": "Nothing."}]}])
        self.quest("Rolf asks the players to escort him to the Old Crypt, for 30 gold")
        game = self.game()
        game.talks("Rolf", questlines.HELP, questlines.YES)
        game.talks("Rolf", questlines.COME)
        self.assertEqual(game.masters, {game.called("Rolf"): game.HERO})
        game.walks_into("oldcrypt")
        self.assertIn("We are there!", " ".join(game.talks("Rolf", questlines.THERE)))
        self.assertEqual((game.at("WAY_TO_THE_OLD_CRYPT"), game.gold), (30, 30))

    def test_somebody_comes_home(self):
        self.quest("Marta asks you to find her daughter in the Old Crypt and bring her home, 70 gold")
        game = self.game()
        self.assertEqual(game.talks("Daughter"), ["Good day to you."])
        game.talks("Marta", questlines.YES)
        game.beings[game.called("Daughter")]["x"] = 90.0
        game.talks("Daughter", "Come with me.")
        self.assertEqual((game.at("MARTAS_DAUGHTER"), game.masters), (20, {game.called("Daughter"): game.HERO}))
        self.assertEqual(game.talks("Marta")[0], "Where is my daughter?")  # she isn't here yet
        game.beings[game.called("Daughter")]["x"] = 3.0
        self.assertIn("You are back!", game.talks("Marta")[0])
        self.assertEqual((game.at("MARTAS_DAUGHTER"), game.gold, game.masters), (30, 70, {}))

    def test_a_place_is_reached_alone_or_with_somebody(self):
        self.quest("Marta asks the players to explore the Old Crypt, 150 xp")
        game = self.game()
        game.walks_into("oldcrypt")
        self.assertEqual(game.at("WAY_TO_THE_OLD_CRYPT"), 0)
        self.assertIn("So that is how it looks there.", game.talks("Marta", questlines.YES)[-1])  # they were there before
        self.assertEqual((game.at("WAY_TO_THE_OLD_CRYPT"), game.xp), (30, 150))
        self.quest("remove the quest The Way to the Old Crypt")
        self.quest("Marta asks the players to escort Rolf to the Old Crypt, 20 gold")
        game = self.game()
        game.talks("Marta", questlines.YES)
        game.walks_into("oldcrypt")
        self.assertEqual(game.at("WAY_TO_THE_OLD_CRYPT"), 10)  # without him it doesn't count
        game.talks("Rolf", "Come with me.")
        game.walks_into("oldcrypt")
        self.assertEqual(game.at("WAY_TO_THE_OLD_CRYPT"), 20)
        self.assertIn("We are there!", game.talks("Rolf")[0])
        self.assertEqual((game.at("WAY_TO_THE_OLD_CRYPT"), game.gold), (30, 20))

    def test_one_after_the_other_and_a_conversation_of_the_user(self):
        self.module.call("write_conversation", name="olgas_talk", speaker="Olga", lines=[{"text": "Welcome! A bed?", "replies": [{"text": "Yes.", "replies": [{"text": "Sleep well."}]}, {"text": "No."}]}])
        self.quest("Olga needs 2 fish from the Old Crypt, 20 gold")
        said = self.quest("Olga has lost her ring in the Old Crypt, for 90 gold, only after \"Fish\"")
        self.assertIn(f'players can say "{questlines.HELP}"', said[-500:])
        game = self.game()
        self.assertEqual(game.talks("Olga", "Yes."), ["Welcome! A bed?", "Sleep well."])  # all that was there stays
        self.assertIn("I need two fish", game.talks("Olga", questlines.HELP)[-1])
        game.talks("Olga", questlines.HELP, questlines.YES)
        with self.assertRaisesRegex(AssertionError, "nobody can say"):
            game.talks("Olga", questlines.HELP)  # the other one comes later
        game.opens()
        game.talks("Olga", "Here they are.")
        self.assertEqual(game.gold, 20)
        self.assertIn("I have lost my ring", game.talks("Olga", questlines.HELP)[-1])
        self.assertIn("The quest Olga's Ring is in this conversation, too", "\n".join(self.module.call("write_conversation", name="olgas_talk2", speaker="Olga", lines=[{"text": "Hm?", "replies": [{"text": "Nothing.", "replies": [{"text": "Good."}]}]}])))
        self.assertIn("I need two fish", self.game().talks("Olga", questlines.HELP)[-1])
        for tag in ("FISH", "OLGAS_RING"):
            self.quest(f"remove the quest {tag}")
        talk = dialogs.lines_in(self.module.files()["olgas_talk2.dlg"])
        self.assertEqual([[one["text"] for one in talk], [one["text"] for one in talk[0]["replies"]]], [["Hm?"], ["Nothing."]])

    def test_whether_a_quest_is_meant_or_only_its_word(self):
        row = ("GOBLINS", "The Goblins", None)
        for words, meant in (("the quest The Goblins pays 5 gold", True), ("the quest goblins pays 5 gold", True), ('"The Goblins" pays 5 gold', True), ("GOBLINS pays 5 gold", True), ("the goblins quest", True), ("in The Goblins quest it is night", True),
                             ("Anna wants the goblins dead", False), ("Anna wants 3 goblins dead", False)):
            self.assertIs(questing.by_name(row, words), meant, words)

    def test_a_quest_is_changed_and_goes_without_a_trace(self):
        before = self.module.files()
        self.quest("Marta has lost her ring in the Old Crypt, for 200 gold")
        self.quest("the quest Marta's Ring pays 300 gold and asks: \"My ring is gone!\"")
        game = self.game()
        self.assertEqual(game.talks("Marta", questlines.YES)[0], "My ring is gone!")
        game.opens()
        game.talks("Marta")
        self.assertEqual(game.gold, 300)
        self.assertEqual(len([it for one in game.beings.values() for it in one["items"]]), 0)  # one ring, and not two
        self.assertRegex(self.quest("which quests are there?"), r"^Marta's Ring \(MARTAS_RING\): spoken of by Marta in Millbrook; it lies in: plc_chest1 in Old Crypt; for 300 gold\.$")
        self.quest("remove the quest Marta's Ring")
        self.assertEqual([one.get("Tag") for one in books.quests(self.module.files())], [])
        for name in ("millbrook.git", "oldcrypt.git"):
            self.assertNotIn(b"MARTAS_RING", self.module.files()[name])
        self.assertIn("no quest yet", self.quest("which quests are there?"))
        marta = next(one for one in load_gff(self.module.files()["millbrook.git"])[0]["Creature List"] if str(one["Tag"]) == "MARTA")
        self.assertEqual(str(marta.get("Conversation") or ""), "")  # and she is as silent as before
        self.assertLessEqual(before.keys(), self.module.files().keys())

    def test_what_is_wrong_changes_nothing(self):
        before = dict(self.module.files())
        for words, why in (("Berta has lost her ring", "Nobody is called 'Berta'. There are: Marta in Millbrook"), ("a quest", "what shall be done"), ("kill the wolves", "who asks for it"), ("Marta has lost her ring in the Blue Tower", "No area is called 'Blue Tower'"),
                           ("Marta has lost her ring, only after \"The Dragon\"", "No quest is called 'The Dragon'"), ("Marta wants her ring back and gives a flying carpet as a reward", "The game has no 'flying carpet'"),
                           ("Marta asks the players to explore Millbrook", "stands in Millbrook already")):
            with self.assertRaisesRegex(Exception, re.escape(why), msg=words):
                self.quest(words)
        self.assertEqual({name for name, data in self.module.files().items() if before.get(name) != data}, set())


class Heard(unittest.TestCase):
    """What the wiki's own sentences did not do when they were tried on paper"""
    def test_what_is_lost_in_a_preview_lies_somewhere(self):
        with paper.opened(world(), looks_first=True) as module:
            for name in ("Millbrook", "Old Crypt"):
                module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
            module.call("make_person", area="Millbrook", who="Marta: a young woman in a blue dress")
            module.call("make_quest", what="Marta has lost her ring in the Old Crypt, for 200 gold")
            self.assertRegex("\n".join(map(str, module.call("make_quest", what="which quests are there?"))), r"it lies in: plc_chest1 in Old Crypt; for 200 gold")

    def test_the_end_of_an_area_s_name_is_the_area_if_only_one_ends_so(self):
        said = as_said("Marta asks you to find her daughter in the crypt and bring her home")
        self.assertEqual((said["goal"], said["where"], said["what"]), ("home", "Old Crypt", "daughter"))
        self.assertEqual(as_said("Marta has lost her ring in the forest, for 5 gold")["where"], "Wolf Forest")
        self.assertEqual(questwords.placed("a ring in the crypt", ("Old Crypt", "New Crypt")), ("a ring", "crypt"))  # which one? nothing is guessed
        self.assertEqual(as_said("Marta has lost her ring at the ruins, for 5 gold")["spot"].removeprefix("the "), "ruins")  # "at" is a thing beside which it lies

    def test_a_title_in_the_middle_of_the_wish_leaves_nothing_behind(self):
        """The thing was called "Marta's ring. A quest", in the bag and in the journal"""
        for words in ('Marta has lost her ring in the Old Crypt. A quest "The Lost Ring"', 'Marta has lost her ring in the Old Crypt, a quest called "The Lost Ring"',
                      'Marta has lost her ring in the Old Crypt, for 10 gold. The quest is called "The Lost Ring".',
                      'Marta has lost her ring in the Old Crypt. A quest "The Lost Ring": asks: "Where is it?"', 'a quest "The Lost Ring": Marta has lost her ring in the Old Crypt'):
            said = as_said(words)
            self.assertEqual((said["title"], said["what"], said["where"]), ("The Lost Ring", "Marta's ring", "Old Crypt"), words)

    def test_somebody_is_nobody_who_could_ask(self):
        for words in ("somebody lost a ring in the Old Crypt", "somebody has lost a ring", "everybody wants the goblins dead"):
            self.assertNotIn("giver", as_said(words), words)

    def test_a_potion_as_a_reward_is_not_the_strongest_one(self):
        wares = [goods.Ware(f"cure{n}", f"Potion of Cure {name} Wounds", "Miscellaneous > Potions > Potion of Cure", price, True, 49) for n, (name, price) in enumerate((("Light", 20), ("Moderate", 33), ("Serious", 66), ("Critical", 280)))]
        self.assertEqual([questing.reward("healing potion", wares, level)[1].split()[-2] for level in (1, 3, 8)], ["Moderate", "Serious", "Critical"])
        self.assertEqual(questing.reward("Potion of Cure Critical Wounds", wares, 1)[0], "cure3")  # named: that one


class Chapters(unittest.TestCase):
    """A story in two modules: what was done in the first one is known in the second"""
    def test_what_is_said(self):
        titles, Story = ("The Dragon", "The Lost Ring"), chaptering.Story
        for words, wanted in (("the story goes on in the module Storm Coast, after The Dragon", Story("on", "Storm Coast", after="The Dragon")),
                              ("after The Dragon the story continues in the next module, \"Storm Coast\"", Story("on", "Storm Coast", after="The Dragon")),
                              ("Captain Rolf sends the players to the next module Storm Coast once The Lost Ring is done", Story("on", "Storm Coast", after="The Lost Ring", who="Captain Rolf")),
                              ("the next module is Chapter 2, campaign The Long Winter", Story("on", "Chapter 2", "The Long Winter")),
                              ("Rolf takes them to the module Storm Coast. asks: \"The ship is ready.\"", Story("on", "Storm Coast", who="Rolf", says="The ship is ready.")),
                              ("this module goes on after the module Dragon Keep", Story("before", "Dragon Keep")), ("this is chapter 2 of the campaign Winter, it follows the module Dragon Keep.mod", Story("before", "Dragon Keep", "Winter")),
                              ("the quests stay when the server restarts", Story("keep")), ("remember how far everybody is in the campaign Winter", Story("keep", campaign="Winter")),
                              ("the story ends here", Story("ends")), ("there is no next module", Story("ends")),
                              ("Rolf sends the players to Fort Elm", None), ("Marta has lost her ring in the Old Crypt", None), ("Marta wants to keep her quest book", None),
                              ("the quests are not lost when the server restarts", Story("keep")), ("nobody's progress shall be never lost", Story("keep")),
                              # a lost thing and the word "quest" make a quest, not the wish to keep how far somebody is
                              ("Marta has lost her ring, a quest called The Ring", None), ("a quest \"The Silver Bell\": Marta has lost her silver bell in the Old Crypt", None),
                              ("Marta has lost her ring in the Old Crypt. A quest \"The Ring\": asks: \"Will you fetch it?\"", None)):
            self.assertEqual(chaptering.read(words, titles), wanted, words)

    def two(self, name, *calls):
        """The files of a module made with these calls"""
        with paper.opened(world()) as module:
            module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
            said = ["\n".join(module.call(tool, **given)) for tool, given in calls]
            return dict(module.files()), said

    def test_the_story_goes_on_in_the_next_module(self):
        marta = ("make_person", {"area": "Millbrook", "who": "Marta: a young woman in a blue dress"})
        quest = lambda what: ("make_quest", {"what": what})
        first, said = self.two("Millbrook", marta, quest("Marta has lost her ring, for 10 gold"), quest("the story goes on in the module Storm Coast, after Marta's Ring, campaign Long Winter"), quest("which quests are there?"))
        self.assertIn("Marta in Millbrook sends all players there once Marta's Ring is over", said[2])
        self.assertIn("the game looks for Storm Coast.mod", said[2])
        self.assertRegex(said[3], r"kept in the campaign database LongWinter\.\nThe story goes on in the module Storm Coast: Marta sends all players there once Marta's Ring is over\.$")
        game = self.play(first)
        self.assertNotIn("The way to Storm Coast is open. Are you ready to go?", game.talks("Marta", questlines.YES))
        game.opens()
        self.assertEqual(game.talks("Marta"), ["You have found my ring! Thank you."])
        self.assertEqual(game.talks("Marta", "Not now."), ["The way to Storm Coast is open. Are you ready to go?"])
        self.assertEqual(game.went, "")
        game.talks("Marta", "Let us go.")
        game.passes(3)
        self.assertEqual((game.went, game.kept, game.dark), ("Storm Coast", {"Q_MARTAS_RING": 30, "AU_KNOWS": " MARTAS_RING  "}, True))
        with tempfile.TemporaryDirectory() as folder:
            path = self.saved(Path(folder) / "Millbrook.mod", first)
            with mock.patch.object(chaptering, "found", lambda *_: path):
                second, said = self.two("Storm Coast", ("make_person", {"area": "Storm Coast", "who": "Rolf: a guard in chainmail"}), quest("this module goes on after the module Millbrook"),
                                        quest("Rolf wants a goblin chief dead, 5 gold, only after Marta's Ring"), quest("which quests are there?"))
        self.assertIn("Quests from there: Marta's Ring", said[1])
        self.assertIn("campaign database LongWinter", said[1])
        self.assertIn("Marta's Ring (MARTAS_RING): begun in the module Millbrook.", said[3])
        chief = re.search(r"\((GOBLIN_CHIEF\w*)\)", said[3])[1]
        new = self.play(second)  # who begins in the second module
        self.assertEqual(new.talks("Rolf"), ["Good day to you."])
        came = self.play(second, game.kept)
        self.assertEqual(came.at("MARTAS_RING"), 30)
        came.talks("Rolf", questlines.YES)
        self.assertEqual([came.at(tag) for tag in ("MARTAS_RING", chief)], [30, 10])
        saved = self.play(second, came.kept | {f"Q_{chief}": 30}, saved=came)  # an older saved game knows better than the database, which has what came later
        self.assertEqual((saved.talks("Rolf")[0], saved.kept[f"Q_{chief}"]), ("Is it done yet?", 10))
        twice = self.play(second, game.kept | {f"Q_{chief}": 30})  # they loaded an old game of the first module, and come here once more
        self.assertEqual([twice.at(tag) for tag in ("MARTAS_RING", chief)], [30, 0])
        self.assertNotIn(f"Q_{chief}", {name for name, value in twice.kept.items() if value})
        back = self.play(second, came.kept | {"AU_KNOWS": f" MARTAS_RING {chief} "})  # from a third module, whose journal has both
        self.assertEqual(back.at(chief), 10)

    def test_a_server_remembers_and_who_plays_alone_can_begin_anew(self):
        files, _ = self.two("Millbrook", ("make_person", {"area": "Millbrook", "who": "Marta: a young woman in a blue dress"}), ("make_quest", {"what": "Marta has lost her ring, for 10 gold"}), ("make_quest", {"what": "the quests stay when the server restarts"}))
        self.assertEqual(variables_of(load_gff(files["module.ifo"])[0])["AU_CAMPAIGN"], "OnPaper")  # the name of its file, without anything but letters and digits
        game = self.play(files, key="ABCD")
        game.talks("Marta", questlines.YES)
        self.assertEqual(self.play(files, game.kept, key="ABCD").talks("Marta")[0], self.play(files, game.kept, saved=game).talks("Marta")[0])
        anew = self.play(files, game.kept)
        self.assertEqual((anew.at("MARTAS_RING"), anew.kept["Q_MARTAS_RING"]), (0, 0))

    def test_nobody_stays_in_the_dark(self):
        """The next module isn't there: then it becomes bright again, and says which file is missing"""
        files, _ = self.two("Millbrook", ("make_person", {"area": "Millbrook", "who": "Marta: a young woman in a blue dress"}), ("make_quest", {"what": "Marta sends the players to the module Storm Coast"}))
        game = self.play(files)
        game.talks("Marta", "Where do we go", "Let us go.") if "Good day to you." in game.talks("Marta") else game.talks("Marta", "Let us go.")
        game.passes(3)
        self.assertTrue(game.dark)
        game.passes(12)
        self.assertFalse(game.dark)
        self.assertIn(("told", "The module Storm Coast did not start. Is Storm Coast.mod in the folder modules?"), game.did)

    def play(self, files, kept=(), key="", saved=None):
        """saved: the game that was saved, for whoever loads it has all variables of then"""
        game = Game(files)
        game.kept, game.key = dict(kept), key
        if saved:
            game.vars |= {(who, name): value for (who, name), value in saved.vars.items() if who == saved.HERO}
        game.comes_in()
        return game

    def saved(self, path, files):
        with path.open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as out:
            for name, data in files.items():
                out.add_file_data(name, data)
        return path

    def test_a_quest_made_by_hand_goes_along(self):
        """Another script wrote its entries, and the database hears of them when everybody leaves. The module has no quest of ours, only this one"""
        by_hand = ("set_properties", {"what": "journal > RATS", "values": {"Name": "Rats", "10": "The rats have to go.", "20 end": "They are gone."}})
        files, _ = self.two("Millbrook", ("make_person", {"area": "Millbrook", "who": "Marta: a young woman in a blue dress"}), by_hand, ("make_quest", {"what": "Marta sends the players to the module Storm Coast"}))
        game = self.play(files)
        game.AddJournalQuestEntry("RATS", 20, game.HERO, 1, 0, 0)
        game.talks("Marta", "Let us go.")
        self.assertEqual((game.kept["Q_RATS"], game.kept["AU_KNOWS"]), (20, " RATS  "))
        with tempfile.TemporaryDirectory() as folder:
            path = self.saved(Path(folder) / "Millbrook.mod", files)
            with mock.patch.object(chaptering, "found", lambda *_: path):
                second, _ = self.two("Storm Coast", ("make_quest", {"what": "this module goes on after the module Millbrook"}))
                third = self.saved(Path(folder) / "Storm Coast.mod", self.two("Storm Coast", ("make_person", {"area": "Storm Coast", "who": "Rolf: a guard in chainmail"}), ("make_quest", {"what": "this module goes on after the module Millbrook"}),
                                                                             ("make_quest", {"what": "Rolf sends the players to the module High Peak"}))[0])
            came = self.play(second, game.kept)
            self.assertEqual(came.at("RATS"), 20)
            holder = store.Holder(third)
            both = {name: holder[name] for name in holder.names}
            holder.close()
        on = self.play(both, game.kept)  # it has no quest of its own, and what was done two modules ago still goes along
        on.talks("Rolf", "Let us go.")
        self.assertEqual((on.kept["Q_RATS"], on.kept["AU_KNOWS"]), (20, "  RATS "))

    def test_its_file_is_what_the_next_module_has_to_name(self):
        """Not its title, and not the copy that is worked in"""
        module = mock.Mock()
        module.plan.drv.module = Path("Dragon Keep_agent.mod")
        self.assertEqual((chaptering.file_of(module), chaptering.base("The Long Winter, part 2")), ("Dragon Keep", "TheLongWinterpart2"))

    def test_it_ends_and_stays_with_whoever_says_it(self):
        said = self.two("Millbrook", ("make_person", {"area": "Millbrook", "who": "Marta: a young woman in a blue dress"}), ("make_quest", {"what": "Marta sends the players to the module Storm Coast"}),
                        ("write_conversation", {"name": "marta_talk", "speaker": "Marta", "lines": [{"text": "Welcome.", "replies": ["Goodbye."]}]}))
        self.assertIn('players can say "Where do we go from here?"', said[1][2])
        self.assertIn(b"AU_STORY", said[0]["marta_talk.dlg"])
        ends = self.two("Millbrook", ("make_person", {"area": "Millbrook", "who": "Marta: a young woman in a blue dress"}), ("make_quest", {"what": "Marta sends the players to the module Storm Coast"}), ("make_quest", {"what": "the story ends here"}))[0]
        self.assertFalse(any(b"AU_STORY" in data for data in ends.values()))
        with self.assertRaisesRegex(Exception, "It isn't clear who sends the players there"):
            self.two("Millbrook", ("make_quest", {"what": "the story goes on in the module Storm Coast"}))


class Newcomers(unittest.TestCase):
    def test_somebody_new_lives_among_others(self):
        """Not in the first area by the alphabet, and never where it shall be done"""
        with paper.opened(world()) as module:
            for name in ("Aldgate", "Millbrook", "Bramble Mine"):
                module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
            module.call("make_person", area="Millbrook", who="Rolf: a guard in chainmail")
            for what in ("the farmer asks the players to escort the merchant to Aldgate, 10 gold", "the smith needs five iron ingots from the Bramble Mine"):
                self.assertRegex("\n".join(module.call("make_quest", what=what)), r"the (?:farmer|smith) in Millbrook asks for it")
            lives = {str(one["Tag"]): name for name in ("aldgate", "millbrook", "bramblemine") for one in load_gff(module.files()[f"{name}.git"])[0].get("Creature List", ())}
            self.assertEqual(lives, dict.fromkeys(("ROLF", "FARMER", "MERCHANT", "SMITH"), "millbrook"))


class Encounters(unittest.TestCase):
    """A hunt for those whom an encounter calls: nobody of them stands in the area before players come"""
    def test_those_of_an_encounter_count(self):
        with paper.opened(test_foes.world()) as module:
            for name in ("Millbrook", "Wolf Den"):
                module.call("new_area", name=name, tileset="Keep", rooms="two chambers")
            module.call("make_person", area="Millbrook", who="Rolf: a guard in chainmail")
            module.call("make_encounter", area="Wolf Den", what="three goblins in the last chamber")
            said = "\n".join(module.call("make_quest", what="Rolf wants 2 goblins in Wolf Den dead, for nothing"))
            self.assertIn("asks for it, for nothing.\nIt counts when 2 of those die whom the encounter in Wolf Den calls.", said)
            files = module.files()
            root = load_gff(files["wolfden.git"])[0]
            calls = [str(one["ResRef"]) for one in root["Encounter List"][0]["CreatureList"]]
            self.assertEqual((calls, len(root.get("Creature List", ()))), (["q_t_goblin"], 0))  # a blueprint of its own: goblins elsewhere don't count
            fields = load_gff(files["q_t_goblin.utc"])[0]
            self.assertEqual((str(fields["ScriptDeath"]), "GOBLINS" in variables_of(fields).values()), ("au_quest", True))
            with self.assertRaisesRegex(Exception, "The game has no 'flying carpet'"):  # there is no chest in the den, and none may have come for a quest that isn't made
                module.call("make_quest", what="Rolf has lost his sword in Wolf Den and gives a flying carpet as a reward")
            self.assertEqual({name for name, data in module.files().items() if files.get(name) != data}, set())

    def test_two_people_want_the_same(self):
        """The first quest was called The Goblins. "Anna wants 3 goblins dead" was then a change of it, and as the word goblins was its name, somebody called 3 was made, to be killed. The second one also made a copy of the
        copy, so those of the first quest never came again"""
        with paper.opened(test_foes.world()) as module:
            for name in ("Millbrook", "Wolf Den"):
                module.call("new_area", name=name, tileset="Keep", rooms="two chambers")
            module.call("make_encounter", area="Wolf Den", what="three goblins in the last chamber")
            for who in ("Rolf", "Anna"):
                module.call("make_person", area="Millbrook", who=f"{who}: a guard in chainmail")
            people = lambda: [str(one["Tag"]) for name in ("millbrook", "wolfden") for one in load_gff(module.files()[f"{name}.git"])[0].get("Creature List") or ()]
            quest, before = lambda what: "\n".join(module.call("make_quest", what=what)), people()
            quest("Rolf wants 2 goblins in Wolf Den dead, for 10 gold")
            self.assertIn("Quest The Goblins, for Anna (GOBLINS_FOR_ANNA): Anna in Millbrook asks for it, for 20 gold", quest("Anna wants 3 goblins in Wolf Den dead, for 20 gold"))
            quest("Anna wants 3 goblins in Wolf Den dead, for 30 gold")  # said again is no third one
            quest("the quest The Goblins pays 15 gold")
            self.assertEqual([(title, quest.giver, quest.many, quest.gold) for _, title, quest in questing.known(module.files())], [("The Goblins", "Rolf", 2, 15), ("The Goblins, for Anna", "Anna", 3, 30)])
            self.assertEqual(people(), before)
            files = module.files()
            self.assertEqual([str(row["ResRef"]) for row in load_gff(files["wolfden.git"])[0]["Encounter List"][0]["CreatureList"]], ["q_t_goblin"])
            self.assertEqual([name for name in files if name.startswith("q_") and name.endswith(".utc")], ["q_t_goblin.utc"])
            self.assertLessEqual({"GOBLINS", "GOBLINS_FOR_ANNA"}, {*variables_of(load_gff(files["q_t_goblin.utc"])[0]).values()})  # each that dies counts for both
            quest("remove the quest The Goblins, for Anna")
            self.assertEqual([title for _, title, _ in questing.known(module.files())], ["The Goblins"])

    def test_who_else_calls_one(self):
        """What a quest gives to a copy, everybody of that copy has. So one that stands somewhere, or that another encounter calls, isn't written over"""
        crowd = lambda *codes: {"CreatureList": [{"ResRef": code} for code in codes]}
        ours, theirs = crowd("Q_WOLF"), crowd("wolf", "q_wolf")
        there = lambda those=(), *crowds: SimpleNamespace(titles={"den": "Den"}, those=lambda area: those, git=lambda area: {"Encounter List": list(crowds)})
        here = {id(row) for row in ours["CreatureList"]}
        for module, elsewhere in ((there((), ours), False), (there((), ours, theirs), True), (there([{"TemplateResRef": "Q_Wolf"}], ours), True), (there([{"TemplateResRef": "wolf"}], ours, crowd("wolf")), False)):
            self.assertIs(questing.called_elsewhere(module, "q_wolf", here), elsewhere)


class Files(unittest.TestCase):
    def test_lines_come_into_a_conversation_and_go_again(self):
        """What the toolset or a user has written stays as it is, with its sounds and its links"""
        data = dialogs.written([dialogs.line_of({"text": "Hello.", "sound": "hi", "replies": [{"text": "Bye."}]})])
        line = {"text": "Help!", "if": questtalk.IF, "if_values": {"quest": "Q", "line": "asks"}, "replies": [{"text": "Yes.", "do": questtalk.DO, "do_values": {"quest": "Q", "to": 10}, "replies": [{"text": "Go."}]}]}
        first = questtalk.first_said(data, [dialogs.line_of(line)])
        self.assertEqual([one["text"] for one in dialogs.lines_in(first)], ["Help!", "Hello."])
        self.assertEqual(questtalk.without(first, "Q"), data)
        self.assertIsNone(questtalk.without(first, "OTHER"))
        answer = questtalk.answered(data, [dialogs.line_of({"text": "Work?", "if": questtalk.IF, "if_values": {"quest": "Q", "line": "asks"}, "replies": [{"text": "Yes, there is."}]}, 1)])
        (start,) = dialogs.lines_in(answer)
        self.assertEqual((start["sound"], [one["text"] for one in start["replies"]], start["replies"][0]["replies"][0]["text"]), ("hi", ["Work?", "Bye."], "Yes, there is."))
        self.assertEqual(questtalk.without(answer, "Q"), data)

    def test_the_scripts_are_compiled_as_they_are(self):
        rows = dict(line.split() for line in (SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(rows, {name: hashlib.sha256(source(f"{name}.nss")).hexdigest() for name in ("au_quest", "au_quest_if")}, "The source was changed: compile it and put its fingerprint into compiled.txt")
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        for name in rows:
            self.assertFalse(re.search(r"[^\x00-\x7f]", source(f"{name}.nss").decode()))
            self.assertEqual(Compiler(lambda one: nwscript if one == "nwscript.nss" else source(one)).compile(f"{name}.nss")[0], (SCRIPTS / f"{name}.ncs").read_bytes(), name)

    def test_who_was_there_before_still_runs(self):
        entry = gff.Struct(4, ScriptDeath=gff.ResRef("au_react"))
        module_check.with_variables(entry, {"AU_NEXT_DIES": "my_death"})
        questing.hung(entry, "ScriptDeath")
        questing.hung(entry, "ScriptDeath")
        self.assertEqual(module_check.scripts_of(entry, "ScriptDeath"), ["au_react", "au_quest", "my_death"])  # what life takes away and puts back stands in front


if __name__ == "__main__":
    unittest.main()
