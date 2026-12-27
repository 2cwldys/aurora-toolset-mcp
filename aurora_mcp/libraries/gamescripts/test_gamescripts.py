"""Tests of the library gamescripts: the notes, the index, and what is answered. They work on a made-up game: its scripts have the names of the real ones and nothing in them. Where the game is installed, the
real ones are asked as well"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402  it opens the shelf
import gameanswers  # noqa: E402
import gameindex  # noqa: E402
import gamenotes  # noqa: E402
import gametwins  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402
import tilebook  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402
from test_guests import hall  # noqa: E402

HERE = Path(__file__).parent
RUNS = b"NCS V1.0B"
OWN = {  # scripts of the made-up game that no note knows
    "zz_gate.nss": b'void main() { object oGate = GetObjectByTag(GetLocalString(OBJECT_SELF, "Gate")); AssignCommand(oGate, ActionOpenDoor(oGate)); }', "zz_gate.ncs": RUNS,
    "zz_ring.nss": b'int StartingConditional() { return GetIsObjectValid(GetItemPossessedBy(GetPCSpeaker(), "RING")); }', "zz_ring.ncs": RUNS,
    "zz_text.nss": b"void main() { ActionRest(); }",  # without its other half: it can't run
    "zz_odd.nss": b"void main() { this is no script {{{", "zz_odd.ncs": RUNS}


def small(**without):
    """The made-up game with a script for each note. In it stand only the words by which the note knows it"""
    files = dict(OWN)
    for name, record in gameindex.by_name().items():
        files[f"{name}.nss"], files[f"{name}.ncs"] = ("// " + " ".join(word.split("|")[0] for word in gameindex.words_of()[record.family].code)).encode(), RUNS
    return test_smallgame.world().with_files({name: data for name, data in files.items() if name not in without.get("without", ())})


def said(module, tool="look_up", **given):
    out = module.call(tool, **given)
    return out if isinstance(out, str) else "\n".join(map(str, out))


def sentences():
    """{part: [(what somebody says, the scripts that are meant)]}"""
    parts, part = {}, ""
    for line in (HERE / "sentences.txt").read_text("utf-8").splitlines():
        if line.startswith("## "):
            part = line[3:]
        elif line and not line.startswith("#"):
            what, _, meant = line.partition(" | ")
            parts.setdefault(part, []).append((what, set(meant.split())))
    return parts


def written():
    """[(the scripts of the game that do the same, what it is for, the code)] of new scripts"""
    for block in re.split(r"^## ", (HERE / "written.txt").read_text("utf-8"), flags=re.M)[1:]:
        head, _, code = block.partition("\n")
        meant, _, what = head.partition(" | ")
        yield set(meant.split()), what, code


def offered(what, much=None):
    """[(where it stands, the names in it)] of what the library says to it, and whether it says that there is none"""
    rows = gameanswers.rows(what, much) if much else gameanswers.meets(what, (), None)
    ours = [(place, set(re.findall(r"\b[a-z]\w*_\w+", f"{find.where} {find.text}"))) for place, find in rows if not find.where.startswith("the game's own scripts")]
    return ours, len(ours) < len(rows)


class Notes(unittest.TestCase):
    notes = [note for note in gamenotes.every()]

    def test_each_note_says_what_an_answer_needs(self):
        self.assertGreater(len([note for note in self.notes if note.names]), 400)
        for note in self.notes:
            with self.subTest(note.names[:1] or note.does):
                self.assertTrue(note.does and not note.does.endswith(".") and note.does[0].islower() or note.does.startswith(("NPC", "Orc")), note.does)
                self.assertLess(len(f"{note.does} {note.needs}"), 420)
                self.assertNotRegex(f"{note.does} {note.needs} {note.but} {note.say}", r"[{}~]")
                self.assertTrue(note.code if note.names else note.next)
                for name in note.names:
                    self.assertRegex(name, r"^[a-z][a-z0-9_]{1,15}$")

    def test_an_event_has_the_name_that_the_toolset_gives_it(self):
        """An unknown label changes nothing: guide events has them all"""
        table, kinds = {}, {}
        for line in (HERE.parents[1] / "guides" / "events.md").read_text("utf-8").splitlines():
            if line.startswith("## "):
                kinds = {"Module": ["module"], "Area": ["area"], "Creature": ["creature"], "Door": ["thing", "door"], "Trigger": ["trigger", "encounter", "store"]}.get(line.split()[1], [])
            elif line.startswith("| "):
                for kind in kinds:
                    table.setdefault(kind, set()).update(re.findall(r"\bOn[A-Z]\w+", line.split("|")[1]))
        spots = {(note.where, event) for note in self.notes if note.names for event in note.event.split(" + ") if note.where not in ("talk", "item")} | {
            spot for spot in gameindex.gamerules.FIELDS.values() if spot[0] not in ("talk", "store")} | {spot for spot in gameindex.gamerules.EVENTS.values() if spot[0] not in ("talk", "spell")}
        self.assertGreater(len(spots), 40)
        self.assertEqual([spot for spot in sorted(spots) if spot[1] not in table[spot[0]]], [])
        self.assertLessEqual({note.event for note in self.notes if note.where == "talk"}, {"if", "do", "end"})


class Index(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.files = small(without=("nw_d1_templeheal.ncs",)).files
        for where, name, what in ((shelf.bench, "data", Path(folder.name)), (tilebook, "shipped", lambda: self.files)):
            patch = mock.patch.object(where, name, what)
            patch.start()
            self.addCleanup(patch.stop)

    def test_it_is_made_once_and_anew_for_another_game(self):
        with mock.patch.object(gameindex, "made", wraps=gameindex.made) as made:
            self.assertIsNone(gameindex.Shelf().open())  # nobody waits for it who doesn't need it
            first = gameindex.Shelf().open(True)
            again = gameindex.Shelf().open()  # as after a new start of the program
            self.assertEqual((made.call_count, again.records, again.fits, again.named), (1, first.records, first.fits, first.named))
            self.assertEqual(again.known, first.known)
            self.files = {**self.files, "zz_more.nss": b"void main() { ActionRandomWalk(); }", "zz_more.ncs": RUNS}
            more = gameindex.Shelf().open(True)
            self.assertEqual((made.call_count, more.records[more.named["zz_more"]].does), (2, "it wanders about"))
            (shelf.bench.data / "gamescripts.json").write_text("{", "utf-8")  # whoever broke it
            self.assertEqual(gameindex.Shelf().open(True).named, more.named)

    def test_scripts_without_a_note_are_read(self):
        whole = gameindex.Shelf().open(True)
        gate = whole.records[whole.named["zz_gate"]]
        self.assertEqual((gate.does, gate.needs, gate.hand), ("opens the thing whose tag stands in its variable Gate", "the variable Gate (text) on it; something whose tag stands in its variable Gate", False))
        self.assertEqual((whole.records[whole.named["zz_ring"]].does, whole.records[whole.named["zz_ring"]].event), ("true when the player has the item RING", "if"))
        self.assertFalse({"zz_text", "zz_odd"} & whole.named.keys())  # one can't run, and one is no script

    def test_a_note_counts_only_for_the_script_that_it_is_about(self):
        self.files = {**self.files, "nw_d2_naked.nss": b"void main() { ActionRest(); }"}  # another one has its name here
        whole = gameindex.Shelf().open(True)
        self.assertIn("nw_o2_boss", whole.fits)
        self.assertFalse({"nw_d2_naked", "nw_d1_templeheal"} & whole.fits)  # and the last one has no compiled half
        self.assertEqual(whole.records[-1].does if whole.records[-1].names == ("nw_d2_naked",) else [one.does for one in whole.records if "nw_d2_naked" in one.names and not one.hand], ["it sleeps"])


class Answers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = cls.enterClassContext(paper.opened(small(), looks_first=True))  # one for all: the index is made only once

    def test_a_wish_is_answered_with_the_script_and_the_call_that_hangs_it_up(self):
        for question, starts, holds in (
                ("which script makes an innkeeper open the shop?", '- the game\'s script x0_d1_stor_open [write_conversation(NAME, [{"text": "..", "do": "x0_d1_stor_open"}])]: Opens the nearest shop', "Needs: a merchant's store"),
                ("she sits on the chair", '- the game\'s script nw_c2_sitting [set_properties("AREA > TAG", {"OnSpawn": "nw_c2_sitting"})]', "NW_CHAIR"),
                ("everybody goes home at night", '- the game\'s script x2_am_daynight [set_properties("AREA > TAG", ', ""),
                ("only dwarves hear this line", '- the game\'s script xp1_pcisdwarf [write_conversation(NAME, [{"text": "..", "if": "xp1_pcisdwarf"}])]', ""),
                ("what does x2_plc_used_sit do?", '- the game\'s script x2_plc_used_sit [set_properties("AREA > TAG", {"OnUsed": "x2_plc_used_sit", "Useable": true})]: Whoever uses it sits down on it', ""),
                ("he pays me 25 gold", "- the game's script nw_d1_gv100gp ", "its number is fixed: for 25 "),
                ("a weak fire trap", "- the game's script nw_t1_fireminoc ", "Of its kind: nw_t1_fireavgc (medium)"),
                ("open the gate whose tag stands in a variable", "- the game's script zz_gate [read_script(\"zz_gate\")]: Opens the thing whose tag stands in its variable Gate. Nobody has described it by hand", "Needs: the variable Gate (text)")):
            with self.subTest(question):
                text = said(self.module, question=question)
                self.assertIn(f"\n{starts}", f"\n{text}")  # a line of its own. Which one is the first, is for lookup.joined, and test_questions.py asks for it
                self.assertIn(holds, text)
                self.assertLess(len(text), 1500)

    def test_nothing_is_promised_that_the_game_has_not(self):
        text = said(self.module, question="the door closes by itself")
        self.assertIn('- the game\'s own scripts [look_up("DelayCommand", where="functions")]: None of them can close or lock something again after a time.', text)
        self.assertNotIn("the game's script ", text)

    def test_two_wishes_in_one_sentence(self):
        for question, holds in (
                ("the merchant opens his shop only for dwarves", ['[{"text": "..", "if": "xp1_pcisdwarf", "do": "x0_d1_stor_open"}]', "xp1_pcisdwarf [the same call]"]),
                ("the guard attacks me if i am evil", ['"if": "x0_d2_isevil", "do": "x0_d1_attack_one"']),
                ("if he is a dwarf then he opens the shop", ['"if": "xp1_pcisdwarf", "do": "x0_d1_stor_open"']),
                ("he takes the letter and gives me 100 gold", ["None of them can take a certain item away from the player", '"do": "nw_d1_gv100gp"']),  # what isn't there is said beside what is
                ("he heals me and gives me 100 gold", ['"do": "nw_d1_templeheal"', '"do": "nw_d1_gv100gp"', 'A line of a talk has room for one "do": put this at the next one']),
                ("he says this only once and then runs away", ['"if": "x0_d2_oneshot"}', '"do": "nw_d2_leaverun"', 'put this at the next one']),  # to remember it is what this line does
                ("the priest heals me for 50 gold", ['"do": "nw_d1_templeheal"', "its number is fixed: for 50 "]),
                ("fade out and jump to the next chapter", ["None of them can darken the screen", "None of them can go on with the next module"])):
            with self.subTest(question):
                text = said(self.module, question=question)
                for one in holds:
                    self.assertIn(one, text)

    def test_what_needs_no_script_is_said(self):
        self.assertIn("None of them can let somebody attack on sight. A creature of the faction Hostile does so by itself, and needs no script.", said(self.module, question="the guard attacks me when he sees me"))

    def test_who_builds_hears_the_guides_first(self):
        for question in ("how do i make a merchant", "make a conversation with three choices", "which tilesets are there for a city"):
            with self.subTest(question):
                self.assertFalse(said(self.module, question=question).startswith("- the game's"))

    def test_a_script_is_read_by_what_it_does(self):
        self.assertRegex(said(self.module, "read_script", name="the priest heals the whole party"), r"nw_d1_templeheal \[.*\]: Heals the player")
        for name, answer in (("make it rain", "None of them can change the weather.*look_up"), ("nw_d1_templheal", "Is it nw_d1_templeheal")):
            with self.assertRaisesRegex(Exception, answer):
                self.module.call("read_script", name=name)

    def test_a_sentence_that_no_script_contains_is_a_wish(self):
        self.assertIn("keep_chair:", said(self.module, question="ActionSit(", where="game"))  # what stands in one is found as before
        self.assertIn("x0_o2_use_portal", said(self.module, question="a portal that takes the party to another place", where="game"))

    def test_the_call_for_a_talk_works_as_it_stands(self):
        hall(self.module)
        self.module.call("make_person", area="Hall", who="a merchant", name="Smith")
        call = re.search(r"write_conversation\(NAME, (\[.*?\])\)\]", said(self.module, question="the merchant opens his shop in the talk"))[1]
        self.module.call("write_conversation", name="smith_talk", lines=json.loads(call.replace('".."', '"Look around."')))
        self.module.yes()
        self.assertIn(b"x0_d1_stor_open", self.module.files()["smith_talk.dlg"])

    def test_the_call_for_a_thing_brings_the_variable_that_its_script_reads(self):
        with paper.opened(small(), looks_first=True) as module:
            hall(module)
            module.call("place", area="Hall", things=[{"kind": "placeable", "what": "Keep Chest", "x": 5, "y": 15, "tag": "LID"}])
            what, values = json.loads("[" + re.search(r"set_properties\((.*?)\)\]", said(module, question="a trap door leads down to the cellar"))[1] + "]")
            self.assertEqual(what, "AREA > TAG")
            told = said(module, "set_properties", what="Hall > LID", values={name: "WP_CELLAR" if value == "WAYPOINT" else value for name, value in values.items()})
            self.assertNotIn("LOOK", told)
            lid = next(one for one in load_gff(module.files()["hall.git"])[0]["Placeable List"] if one["Tag"] == "LID")
            self.assertEqual((lid["OnUsed"], lid["Useable"], variables_of(lid)), ("nw_o2_trapdoor", 1, {"Destination": "WP_CELLAR"}))


class Twins(unittest.TestCase):
    """Who writes a new script hears of one of the game that does the same, and nobody hears of one that doesn't. written.txt: 41 for usual wishes, and 29 that the game has none for"""
    def ask(self, least):
        told = [(what, meant, "\n".join(gametwins.written("zz_new", True, code, "", [], None))) for meant, what, code in written()]
        self.assertEqual([(what, said) for what, meant, said in told if said and re.match(r"The game has one for this: (\w+)\. ", said)[1] not in meant], [])
        self.assertGreaterEqual(sum(1 for *_, said in told if said), least)

    def test_with_a_made_up_game(self):
        with paper.opened(small(), looks_first=True):
            self.ask(15)
            shop = next(code for meant, what, code in written() if "x0_d1_stor_open" in meant)
            for name, good, before in (("zz_new", False, ""), ("zz_new", True, "void main() { }"), ("x0_d1_stor_open", True, "")):  # it doesn't compile, it was there before, it is a changed copy of the game's own
                self.assertEqual(gametwins.written(name, good, shop, before, [], None), [])
            self.assertEqual(gametwins.written("zz_new", True, "void main() { this is none {{{", "", [], None), [])

    def test_with_the_installed_game(self):
        with paper.opened(None, looks_first=True):
            if not tilebook.shipped():
                self.skipTest("needs the installed game")
            self.ask(20)


class Asked(unittest.TestCase):
    """sentences.txt: what people say. A script that fits has to be among the first three in nine of ten cases, at the first place in seven of ten, and none may be promised where there is none"""
    def ask(self, parts, first=0.9, three=0.95):
        every = sentences()
        for part in parts:
            hits = []
            for what, meant in every[part]:
                names = [names for _, names in offered(what, None if part == "wishes" else 3)[0]]
                hits.append(next((n for n, some in enumerate(names, 1) if meant & some), 0))
            missed = [what for (what, _), hit in zip(every[part], hits) if not hit]
            self.assertGreaterEqual(hits.count(1) / len(hits), first, missed)
            self.assertGreaterEqual(1 - hits.count(0) / len(hits), three, missed)
        self.assertEqual([what for what, _ in every["nothing"] if offered(what)[0]], [])
        ours = [what for what, _ in every["building"] if any(place >= 0.9 for place, _ in offered(what)[0])]
        self.assertEqual(ours, [])

    def test_without_the_game_nobody_is_disturbed(self):
        with paper.opened(test_smallgame.world(), looks_first=True) as module, mock.patch.object(tilebook, "shipped", dict):
            self.assertNotIn("the game's script", said(module, question="she sits on the chair"))

    def test_with_a_made_up_game(self):
        with paper.opened(small(), looks_first=True):
            self.ask(["wishes"])

    def test_with_the_installed_game(self):
        with paper.opened(None, looks_first=True):
            if not tilebook.shipped():
                self.skipTest("needs the installed game")
            self.ask(["wishes"])
            self.ask(["read"], 0.6, 0.8)
            for note in gamenotes.every():
                if note.next.startswith("look_up"):
                    with self.subTest(note.next):
                        topic = re.match(r'look_up\("(.+?)", where="functions"\)$', note.next)[1]
                        self.assertNotIn("Nothing", str(aurora_mcp.look_up(topic, where="functions"))[:60])

    def test_what_is_denied_is_not_what_is_wanted(self):
        with paper.opened(small(), looks_first=True):
            fits = lambda what: max((place for place, _ in offered(what)[0]), default=0)
            for wanted, denied in (("the villagers go home at night", "the villagers should never go home at night"), ("she sits down on the chair", "she doesn't sit down on the chair"), ("the monster drops treasure", "stop the monster from dropping treasure")):
                self.assertLess(fits(denied), 0.9, denied)
                self.assertGreater(fits(wanted), fits(denied) + 0.1, wanted)
            self.assertGreater(fits("monsters shall not follow me through the door"), 0.85)  # and this one says the same as the note
            self.assertEqual(offered("do it for every player")[0], [])

    def test_no_line_of_the_game_stands_in_this_library(self):
        """Its study page is looked at by test_docs.py, with all others: a job of the code isn't run again when only a page changes"""
        try:
            files = tilebook.shipped()
        except Exception:  # its folder is unknown
            files = {}
        if not files:
            self.skipTest("needs the installed game")
        words = lambda line: " ".join(re.findall(r"[a-z0-9]+", line.lower()))
        ours = {words(re.sub(r"^\w+: ", "", line)) for path in [*HERE.glob("gamebook/*.txt"), *HERE.glob("*.txt"), *HERE.glob("guides/*.md")] for line in path.read_text("utf-8").splitlines()}
        ours = {line for line in ours if line.count(" ") > 5}
        same = {line for name in files if name.endswith(".nss") for line in map(words, files[name].decode("cp1252", "replace").splitlines()) if line in ours}
        self.assertEqual(same, set())


if __name__ == "__main__":
    unittest.main()
