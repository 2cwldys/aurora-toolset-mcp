"""Tests of the bank: what a sentence says about one, what is written into the module and taken out again, and whether it comes out so: players leave gold and things here, borrow, and come back weeks later, without the game, with a real
database, by the machine for scripts of the library "life"."""
import contextlib
import re
import sqlite3
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "doors", "gamescripts", "persistent", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import bankheard  # noqa: E402
import banks  # noqa: E402
import bankwords  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
from bankwords import Rule  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import test_dying  # noqa: E402
from test_pits import source  # noqa: E402
from test_settlements import Question, Town  # noqa: E402

NOBODY, CHATS, AIMS, DAY, WEEK = Object.INVALID, 3017, 3018, 86400, 604800
AREAS = ("Millbrook", "Old Mill")
ALL = "a bank in Old Crypt that keeps gold and up to 3 things, pays 2 % interest a week and lends up to 1000 gold at 5 % a week"
KEPT = {}


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means, where, banker in (
                ("a bank in Millbrook. The banker keeps gold and up to 30 things, pays 2 % interest a week and lends up to 1000 gold", {"interest": 200, "lend": 1000, "things": 30}, "Millbrook", ""),
                ("a bank with interest in gold and things", {"interest": 100}, "", ""), ("In Millbrook: a bank where players leave gold", {}, "Millbrook", ""),
                ("players have accounts at the bank in Millbrook, with 3 percent interest weekly, up to 5000 gold of it", {"interest": 300, "most": 5000}, "Millbrook", ""),
                ("a bank in the castle run by a dwarf in a black robe", {}, "castle", "a dwarf in a black robe"), ("gold in the bank earns half a percent a day", {"interest": 50, "days": 1}, "", ""),
                ("the bank lends 500 gold at 10 % a week", {"lend": 500, "costs": 1000}, "", "")):
            with self.subTest(words):
                rule, order = bankwords.read(words, None, AREAS)
                self.assertEqual(({name: value for name, value in rule._asdict().items() if value != Rule._field_defaults[name]}, order.where, order.banker, order.lost), (means, where, banker, ()))
                self.assertTrue(bankwords.ABOUT.search(words))

    def test_only_what_is_said_changes(self):
        old = Rule(200, 7, 5000, 1000, 500, 20)
        for words, changes in (("1.5 % interest a month", {"interest": 150, "days": 30}), ("no interest", {"interest": 0}), ("all gold earns interest", {"most": 0}), ("nobody can borrow", {"lend": 0, "costs": 0}), ("players can borrow up to 2,000 gold", {"lend": 2000}),
                               ("loans cost 3 % a week", {"costs": 300}), ("loans are free", {"costs": 0}), ("only gold, no things", {"things": 0}), ("the bank keeps 40 things for each", {"things": 40}), ("interest is paid every day", {"days": 1})):
            with self.subTest(words):
                rule, order = bankwords.read(words, old, AREAS)
                self.assertEqual((rule, order), (old._replace(**changes), bankwords.Order()))

    def test_who_and_where(self):
        self.assertEqual(bankwords.read("another banker in Old Mill", None, AREAS)[1], bankwords.Order("Old Mill", "", True))
        self.assertEqual(bankwords.read("Mara is the banker", None, AREAS)[1], bankwords.Order("", "Mara"))
        self.assertEqual(bankwords.read("a bank in Millbrook where a ghost dances", None, AREAS)[1].lost, ("a ghost dances",))

    def test_it_is_heard_in_a_whole_wish(self):
        for wish, words in (("A village with an inn. A bank where players leave their gold. The bank pays 2 % interest a week. Two guards.", ["bank where players leave their gold. The bank pays 2 % interest a week"]),
                            ("a stone bank with a vault and two guards", []), ("a hut on the river bank where players rest", []), ("the bank of the river", [])):
            with self.subTest(wish):
                those = bankheard.hears(wish)
                self.assertEqual([one.words for one in those], words)

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "bank.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("\n## ")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 12)
        for words in said:
            with self.subTest(words):
                old = Rule(7, 9, 7, 7, 7, 7)
                rule, order = bankwords.read(words, old, AREAS)
                self.assertEqual(order.lost, ())
                self.assertTrue(rule != old or order != bankwords.Order())


class Server(test_dying.Server):
    """The finished module with two players in it. base: the database, which goes on when the server starts again"""
    def __init__(self, files, base_=None, now=1_800_000_000):
        for name in ("au_bank", "au_bank_if"):
            test_scripts.built.setdefault(name, Compiler(source, debug_info=True).compile(f"{name}.nss")[:2])
        super().__init__(files)
        self.setup(base_, now)
        self.banker = next(who for who, name in self.vars if name == "AU_BANK")

    def setup(self, base_, now):
        """The database, the clock and what a talk needs"""
        self.clock, self.base = now, base_ or sqlite3.connect(":memory:", isolation_level=None)
        self.base.create_function("strftime", 2, lambda form, when: str(self.clock))
        self.tokens, self.talks, self.params, self.speaker, self.chat, self.saved = {}, None, {}, NOBODY, "", []
        for who in (self.ANNA, self.BERT):
            self.beings[who] |= {"uuid": f"u-{self.beings[who]['name']}", "key": f"k-{self.beings[who]['name']}"}

    def another(self, of, name):
        """One more character of the same player"""
        return self.new(name=name, pc=True, at=self.beings[of]["at"], gold=1000, uuid=f"u-{name}", key=self.beings[of]["key"], effects=[])

    def item(self, who, name, **more):
        self.beings[who]["items"].append(it := self.new(name=name, tag=name.upper(), item=True, **more))
        return it

    def script(self, name, me, event=0, **about):
        before, self.event = self.event, {"event": event, **about}
        machine = test_scripts.Machine(name, self, me)
        machine.run()
        self.event = before
        return machine

    # ---- the talk, as the game leads it: the line, those answers whose script says yes, and what the chosen one does
    def line(self, who, **params):
        self.params, self.speaker = params, who
        if not self.script("au_bank_if", self.banker)._stack.pop_int():
            self.talks = None
            return None
        answers = []
        for n in range(12):
            self.params = {"answer": str(n)}
            if not self.script("au_bank_if", self.banker)._stack.pop_int():
                break
            answers.append(self.tokens[banks.TOKEN + 1 + n])
        self.talks, self.params = (who, answers), {}
        return self.tokens[banks.TOKEN - 1] + self.tokens[banks.TOKEN]

    def goes_on(self, who, *path):
        said = None
        for words in path:
            assert self.talks, f"nobody listens to {words!r}"
            n = next((n for n, one in enumerate(self.talks[1]) if one.startswith(words)), None)
            assert n is not None, f"nobody can say {words!r}: {self.talks[1]}"
            self.params, self.speaker = {"answer": str(n)}, who
            self.script("au_bank", self.banker)
            said = self.line(who)
        self.passes(0)
        return said

    def talk(self, who, *path):
        """-> (what is said at last, the answers one can give then). path: what the player chooses, by its first words"""
        said = self.line(who, begins="1")
        said = self.goes_on(who, *path) if path else said
        return said, self.talks[1] if self.talks else []

    def says(self, who, text):
        self.chat = text
        self.script(str(self.root["Mod_OnPlrChat"]), self.module, CHATS, who=who)
        return self.chat

    def clicks(self, who, at):
        self.script(str(self.root["Mod_OnPlrTarget"]), self.module, AIMS, who=who, at=at)
        self.passes(1)

    def later(self, days):
        self.clock += round(days * DAY)

    def has(self, who):
        return self.base.execute("SELECT gold FROM account WHERE who=?", (self.beings[who]["uuid"],)).fetchone()[0]

    def ActionStartConversation(self, who, talk, *_):
        self.did.append(("talk", who, talk))
        self.line(who, begins="1")

    SqlPrepareQueryCampaign = lambda self, name, sql: Question(name, sql)
    SqlGetError, SqlGetInt, SqlGetString, SqlBindString, SqlBindInt, SqlBindObject, SqlStep, SqlGetObject = (getattr(Town, name) if name in vars(Town) else None for name in ("SqlGetError", "SqlGetInt", "SqlGetString", "SqlBindString", "SqlBindInt", "SqlBindObject", "SqlStep", "SqlGetObject"))
    GetScriptParam = lambda self, name: self.params.get(name, "")
    GetPCSpeaker = lambda self: self.speaker
    GetPCChatSpeaker = GetLastPlayerToSelectTarget = lambda self: self.event["who"]
    GetTargetingModeSelectedObject = lambda self: self.event["at"]
    GetPCChatMessage = lambda self: self.chat
    SetPCChatMessage = lambda self, text: setattr(self, "chat", text)
    SetCustomToken = lambda self, n, text: self.tokens.__setitem__(n, text)
    EnterTargetingMode = lambda self, who, *_: self.did.append(("aims", who))
    IsInConversation = lambda self, who: int(bool(self.talks) and self.talks[0] == who)
    ExportSingleCharacter = lambda self, who: self.saved.append((self.beings[who]["gold"], len(self.beings[who]["items"])))
    GiveGoldToCreature = lambda self, who, n: self.beings[who].__setitem__("gold", self.beings[who]["gold"] + n)
    GetPCPublicCDKey = lambda self, who, single: self.beings[who]["key"]
    GetObjectType = lambda self, who: 2 if self.one(who).get("item") else 1
    GetPlotFlag = lambda self, who: int(bool(self.one(who).get("plot")))
    GetItemCursedFlag = lambda self, who: int(bool(self.one(who).get("cursed")))
    GetHasInventory = lambda self, who: int(bool(self.one(who).get("bag")))
    GetItemStackSize = lambda self, it: self.beings[it].get("stack", 1)
    GetIdentified = lambda self, it: int(not self.one(it).get("unknown"))
    GetFirstItemProperty = GetNextItemProperty = lambda self, it: None
    GetIsItemPropertyValid = lambda self, ip: 0
    GetStringLeft = lambda self, text, n: text[:n]
    GetDistanceBetween = lambda self, one, other: 2.0


@contextlib.contextmanager
def opened():
    with paper.opened(test_dying.world()) as m:
        m.call("new_area", name="Old Crypt", tileset="tkeep", rooms="a hall")
        yield m


def made(*sentences):
    """The module after these sentences, once for all tests -> ({file: bytes}, the answers)"""
    if sentences not in KEPT:
        with opened() as m:
            told = [str(m.call("make_system", what=one)) for one in sentences]
            done = m.files(), told
        KEPT[sentences] = done  # not before the module is closed: that sets everything back
    files, told = KEPT[sentences]
    return dict(files), told


class Written(unittest.TestCase):
    def test_what_is_told_and_written(self):
        files, (told,) = made(ALL)
        for words in ("Banker in Old Crypt", "earns 2 % each week", "1000 gold are 1081 after 28 days", "owe up to 1000 gold", "grows by 5 %", "Up to 3 things"):
            self.assertIn(words, told)
        root = load_gff(files["module.ifo"])[0]
        self.assertEqual([str(root[event]) for event in banks.EVENTS], ["au_bank"] * 2)
        self.assertTrue({"au_bank.nss", "au_bank.ncs", "au_bank_if.ncs", "au_bank_inc.nss", "au_bank.dlg"} <= {*files})
        self.assertEqual(banks.looked_over(bankheard.Files(files)), [])

    def test_only_a_part_changes_and_it_is_read_back(self):
        _, told = made(ALL, "loans cost 3 % a week", "how is the bank?")
        self.assertIn("grows by 3 % each week", told[1])
        self.assertIn("earns 2 % each week", told[2])

    def test_a_second_banker_knows_the_same_accounts(self):
        files, told = made(ALL, "another banker in Old Crypt", "take the bank away")
        self.assertIn("The bank: Banker in Old Crypt and Bank Clerk in Old Crypt", told[1])
        self.assertIn("All bankers know the same accounts", told[1])
        self.assertIn("Banker and Bank Clerk keep no gold any more", told[2])
        self.assertNotIn("AU_BANK", str([variables_of(one) for one in load_gff(files["oldcrypt.git"])[0]["Creature List"]]) if "oldcrypt.git" in files else "")
        self.assertFalse(any(name.startswith("AU_BANK") for name in variables_of(load_gff(files["module.ifo"])[0])))

    def test_all_of_it_goes_again(self):
        with opened() as m:
            m.call("make_person", who="Mara: a woman in a blue dress", area="Old Crypt", x=20, y=20)
            before = m.files()
            m.call("make_system", what="a bank in Old Crypt. Mara is the banker")
            between = m.files()
            told = str(m.call("make_system", what="take the bank away"))
            after = m.files()
        self.assertIn("Mara keeps no gold any more", told)
        self.assertNotEqual(before["module.ifo"], between["module.ifo"])
        area = next(name for name in before if name.endswith(".git") and before[name] != between[name])
        self.assertEqual(test_dying.kept(*({area: load_gff(files[area])[0]} for files in (before, after))), [])
        self.assertEqual(*({key: str(value) for key, value in load_gff(files["module.ifo"])[0].items() if key.startswith("Mod_On") and str(value)} for files in (before, after)))

    def test_what_is_wrong_is_named(self):
        files, _ = made(ALL)
        root, kind = load_gff(files["module.ifo"])
        module_check.taken_out(root, "Mod_OnPlrTarget", "au_bank")
        self.assertIn("nobody can leave things there", str(banks.looked_over(bankheard.Files(files | {"module.ifo": module_check.packed(root, kind)}))))
        with opened() as m, self.assertRaisesRegex(Exception, "There is no bank"):
            m.call("make_system", what="take the bank away")

    def test_the_talk_leads_back_to_itself(self):
        root = load_gff(banks.script_files()["au_bank.dlg"])[0]
        self.assertEqual((len(root["EntryList"]), len(root["ReplyList"])), (1, 13))
        self.assertTrue(all(len(one["EntriesList"]) == 1 for one in list(root["ReplyList"])[:12]))
        self.assertTrue(dialogs.lines_in(banks.script_files()["au_bank.dlg"]))


class Played(unittest.TestCase):
    def setUp(self):
        self.town = Server(made(ALL)[0])
        self.anna, self.bert = self.town.ANNA, self.town.BERT

    def gold(self, who):
        return self.town.beings[who]["gold"], self.town.has(who)

    def test_gold_in_and_out(self):
        said, answers = self.town.talk(self.anna)
        self.assertIn("You have no gold here yet. What lies here earns 2 % a week.", said)
        self.assertNotIn("I want some of my gold.", answers)
        said, _ = self.town.talk(self.anna, "I want to leave", "100 gold")
        self.assertTrue(said.startswith("It is in good hands.\n\nYou have 100 gold here."))
        self.assertEqual(self.gold(self.anna), (900, 100))
        self.town.talk(self.anna, "I want to leave", "All that I have with me, 900")
        self.assertEqual(self.gold(self.anna), (0, 1000))
        self.assertIn("You have no gold with you.", self.town.talk(self.anna, "I want to leave")[0])
        self.town.talk(self.anna, "I want some", "All of it, 1000")
        self.assertEqual(self.gold(self.anna), (1000, 0))
        self.assertEqual(self.town.saved[-1][0], 1000)

    def test_any_sum_said_in_the_chat(self):
        said, _ = self.town.talk(self.anna, "I want to leave", "Another sum")
        self.assertIn("Say the number in the chat", said)
        self.assertEqual(self.town.says(self.anna, "hello"), "hello")
        self.assertEqual(self.town.says(self.bert, "350"), "350")
        self.assertEqual(self.town.says(self.anna, "350 gold"), "")
        self.assertIn("350 gold. Is that right?", self.town.goes_on(self.anna, "I have said it"))
        self.town.goes_on(self.anna, "Yes")
        self.assertEqual(self.gold(self.anna), (650, 350))
        self.assertEqual(self.town.says(self.anna, "350"), "350")
        for wrong in ("5,000", "99999999999"):
            self.town.talk(self.anna, "I want to leave", "Another sum")
            self.town.says(self.anna, wrong)
            self.town.goes_on(self.anna, "I have said it", *(["Yes"] if self.town.vars.get((self.anna, "AU_B_SAID")) else []))
            self.assertEqual(self.gold(self.anna), (650, 350))

    def test_nobody_takes_out_more_than_is_theirs(self):
        self.town.talk(self.anna, "I want to leave", "100 gold")
        self.town.talk(self.anna, "I want some", "Another sum")
        self.town.says(self.anna, "5000")
        said = self.town.goes_on(self.anna, "I have said it", "Yes")
        self.assertIn("You don't have that much here.", said)
        self.assertEqual(self.gold(self.anna), (900, 100))

    def test_it_earns_only_what_lay_there_all_the_time(self):
        self.town.talk(self.anna, "I want to leave", "100 gold")
        self.town.later(6.9)
        self.town.talk(self.anna, "I want to leave", "All that")
        self.town.later(0.2)
        self.assertIn("You have 1002 gold here", self.town.talk(self.anna)[0])
        self.town.later(7)
        self.assertIn("You have 1022 gold here", self.town.talk(self.anna)[0])

    def test_after_a_restart(self):
        self.town.talk(self.anna, "I want to leave", "All that")
        again = Server(self.town.files, self.town.base, self.town.clock + 4 * WEEK)
        self.assertIn("You have 1081 gold here", again.talk(again.ANNA)[0])
        self.assertIn("You have no gold here yet", again.talk(again.BERT)[0])

    def test_a_loan_grows_and_is_paid_back(self):
        said, _ = self.town.talk(self.anna, "I want to borrow", "As much as I can get, 1000")
        self.assertIn("You owe us 1000 gold. It grows by 5 % a week.", said)
        self.assertEqual(self.gold(self.anna), (2000, -1000))
        self.assertNotIn("I want to borrow gold.", self.town.talk(self.anna)[1])
        self.assertNotIn("I want some of my gold.", self.town.talk(self.anna)[1])
        self.town.later(14)
        self.assertIn("You owe us 1102 gold", self.town.talk(self.anna)[0])
        self.assertIn("Your debt is less by 1102 gold", self.town.talk(self.anna, "I want to pay", "All that")[0])
        self.assertEqual(self.gold(self.anna), (0, 898))

    def test_a_new_character_gets_no_second_loan(self):
        self.town.talk(self.anna, "I want to borrow", "As much")
        cara = self.town.another(self.anna, "Cara")
        _, answers = self.town.talk(cara)
        self.assertNotIn("I want to borrow gold.", answers)
        self.assertIn("I want to borrow gold.", self.town.talk(self.bert)[1])
        self.town.talk(cara, "I pay the 1000 gold that Anna owes.")
        self.assertEqual((self.town.beings[cara]["gold"], self.town.has(self.anna)), (0, 0))
        self.assertIn("I want to borrow gold.", self.town.talk(cara)[1])

    def test_things(self):
        sword, letter, sack = self.town.item(self.anna, "Fine Sword"), self.town.item(self.anna, "Royal Letter", plot=True), self.town.item(self.anna, "Sack", bag=True)
        arrows, theirs = self.town.item(self.anna, "Arrow", stack=20), self.town.item(self.bert, "Shield")
        self.town.talk(self.anna, "What about my things?", "I want to leave something")
        self.town.passes(1)
        for it in (sword, letter, sack, arrows, theirs):
            self.town.clicks(self.anna, it)
        told = " ".join(self.town.told(self.anna))
        for words in ("Fine Sword is kept", "Royal Letter can't be left here", "No bags", "Arrow (20) is kept", "in your own bag"):
            self.assertIn(words, told)
        self.assertEqual([self.town.beings[it]["name"] for it in self.town.beings[self.anna]["items"]], ["Royal Letter", "Sack"])
        self.town.clicks(self.anna, NOBODY)
        self.assertIn("Fine Sword", self.town.talks[1])  # the talk goes on where it was
        self.assertNotIn("Fine Sword", self.town.talk(self.bert, "What about my things?")[1])
        said, _ = self.town.talk(self.anna, "What about my things?", "Fine Sword")
        self.assertIn("There is no magic in it.", said)
        self.town.goes_on(self.anna, "Give it to me")
        self.assertEqual(len(self.town.beings[self.anna]["items"]), 3)
        self.assertNotIn("Fine Sword", self.town.talk(self.anna, "What about my things?")[1])

    def test_there_is_room_for_so_many(self):
        those = [self.town.item(self.anna, f"Ring {n}") for n in range(4)]
        self.town.talk(self.anna, "What about my things?", "I want to leave something")
        for it in those:
            self.town.clicks(self.anna, it)
        self.assertIn("There is no more room: 3 things", self.town.told(self.anna)[-1])
        self.assertEqual(len(self.town.beings[self.anna]["items"]), 1)
        self.assertNotIn("I want to leave something here.", self.town.talk(self.anna, "What about my things?")[1])

    def test_the_question_opens_the_talk(self):
        self.town.params, self.town.speaker = {"opens": "1"}, self.anna
        self.town.script("au_bank", self.town.banker)
        self.town.passes(1)
        self.assertIn(("talk", self.anna, "au_bank"), self.town.did)


class Script(unittest.TestCase):
    def test_what_stood_there_before_still_runs(self):
        with opened() as m:
            m.call("make_system", what="players get hungry and thirsty")
            m.call("make_system", what=ALL)
            root = load_gff(m.files()["module.ifo"])[0]
        self.assertEqual(module_check.scripts_of(root, "Mod_OnPlrChat"), ["au_bank", "au_needs"])


if __name__ == "__main__":
    unittest.main()
