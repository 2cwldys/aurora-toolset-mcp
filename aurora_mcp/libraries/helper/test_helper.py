"""Tests of the library helper. The local model is made up: a small server that answers as Ollama does. The toolset is made up, too"""
import json
import os
import re
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "aurora_mcp"))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

sys.path.append(str(ROOT / "local_agent"))
import aurora_mcp  # noqa: E402
import errands  # noqa: E402
import hand  # noqa: E402
import lending  # noqa: E402
import settings  # noqa: E402
import shelf  # noqa: E402
import shelving  # noqa: E402
import test_rehearsal  # noqa: E402
import thinktank  # noqa: E402
from test_agent import Ollama, use, words  # noqa: E402

BARREL = [{"what": "Barrel", "x": 5, "y": 35}]


def world(*says):
    """For kept results: a meadow, a well in the palette, and a local model that always says the same, in no time"""
    import test_kept
    well, dragon = ({"what": "Well", "x": 15, "y": 10}, {"what": "Dragon", "x": 5, "y": 5})
    ollama = Ollama([[one | {"eval_count": 40, "prompt_eval_count": 3000}] for one in says or (use("place", area="Green", things=[well, dragon]), words("A well and a dragon stand in the middle."))])
    os.environ.update(AURORA_OLLAMA=ollama.host, AURORA_MODEL="m:1")
    lending.loan.given_back()  # the model of the case before, which has nothing more to say
    errands.jobs.clear()
    return test_kept.world()._replace(instead=((errands, "clock", lambda: 0.0), (thinktank, "clock", lambda: 0.0)))


def names():
    """The same, for who asks it for names"""
    return world(words("Miller's Rest\nThe Old Wheel\nmiller's rest\nFlour and Bones"))


class Lent(test_rehearsal.Stage):
    """A module on the stage, and a local model that says what a test wants"""
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(lending, "loan", lending.Loan()))
        self.enterContext(mock.patch.object(lending.turns, "game", lambda: ""))
        self.enterContext(mock.patch.multiple(errands, jobs=[], at_work=None, said_at=0.0))
        self.enterContext(mock.patch.object(lending, "agreed", []))
        self.addCleanup(self.ends)

    def ends(self):
        for job in errands.jobs:
            job.helper.stop.set()
        if errands.at_work:
            errands.at_work.join(60)
        lending.loan.given_back()

    def model(self, *replies):
        """From here on it answers with these, one after the other, each a list of pieces"""
        ollama = Ollama(replies)
        self.addCleanup(ollama.close)
        self.enterContext(mock.patch.dict(os.environ, AURORA_OLLAMA=ollama.host, AURORA_MODEL="m:1"))
        return ollama

    def allowed(self):
        settings.put("helper", "on")


class Jobs(Lent):
    def test_it_is_off_until_the_user_wants_it(self):
        for name, given in (("helper", {"task": "a barrel"}), ("think_tank", {"about": "ideas for a cave"})):
            error, text, _ = self.call(name, **given)
            self.assertTrue(error)
            self.assertIn("The user hasn't said yet that you may use the local model", text)
        self.assertIn("No helper was asked yet", self.fine("helper"))
        self.model([words("Nothing to do.")])
        self.assertIn("helper 1 has begun", self.fine("helper", task="look for barrels", user_said="yes, let it help"))
        self.fine("helper", number=1)
        self.assertIn("helper 2 has begun", self.fine("helper", task="look for chairs"))  # it holds for this talk
        self.assertNotIn("THE USER WANTS their local model", self.fine("guide", topic="start"))

    def test_once_it_is_on_each_talk_begins_with_it(self):
        self.assertIn("helper: on", self.fine("prefer", what="helper", choice="on"))
        self.assertIn("THE USER WANTS their local model to do small jobs", self.fine("guide", topic="start"))
        self.model([words("Nothing to do.")])
        self.assertIn("helper 1 has begun", self.fine("helper", task="look for barrels"))

    def test_a_local_agent_has_no_helper_but_thinks_with_its_own_model(self):
        known = {tool.name: tool for tool in base.asyncio.run(aurora_mcp.mcp.list_tools())}
        self.assertEqual(hand.agent.Toolbox([known["helper"], known["think_tank"]]).names, {"think_tank"})
        ollama = self.model([words("Grim Hall\nOld Keep\nThe Stump\nCrow Rest")])
        with mock.patch.dict(os.environ, {lending.ITS: f"m:1 {ollama.host}"}):
            text = self.fine("think_tank", about="two names for a ruin")
        self.assertIn("- Grim Hall\n- Old Keep", text)
        self.assertNotIn("tell the user", text)

    def test_what_it_makes_is_a_draft_that_the_agent_judges(self):
        self.allowed()
        self.camp()
        ollama = self.model([use("place", area="Goblin Camp", things=BARREL) | {"eval_count": 1200}], [use("place", area="Old Yard", things=BARREL)], [use("make_it", number=1)], [words("One more barrel stands in the north.")])
        text = self.fine("helper", task="one more barrel in the north", area="Goblin Camp")
        self.assertIn("helper 1 has begun. Go on with your own part now, but leave Goblin Camp to it.", text)
        text = self.fine("helper", number=1)
        self.assertRegex(text, r"helper 1 is done, after \d+ s and 3 calls\. Its task: one more barrel in the north\nIt says: One more barrel stands in the north\.")
        self.assertIn("2 of its calls in vain, the last one: There is no tool 'make_it'", text)
        self.assertIn("It made step 4 of preview 1, shown only: 4. place Barrel\n", text)
        self.assertIn('preview(area="Goblin Camp")', text)
        self.assertIn('preview(1, drop="4")', text)
        self.assertIn("The local model wrote 1,200 tokens for it, on this computer", text)
        asked = json.dumps(ollama.asked)
        self.assertIn("Your task is only about Goblin Camp. Leave Old Yard as it is.", asked)
        self.assertIn("There is no tool 'make_it'", asked)
        self.assertIn("Change only: Goblin Camp", asked)
        self.assertEqual(len(aurora_mcp.wish.steps), 4)
        self.untouched()

    def test_it_can_be_told_more_and_answers_questions(self):
        self.allowed()
        self.model([use("find_blueprints", kind="placeable", contains="barrel")], [words("There is one: Barrel.")], [use("find_blueprints", kind="placeable", contains="chair")], [words("And one Chair.")])
        self.fine("helper", task="Which barrels does the palette have?")
        text = self.fine("helper", number=1)
        self.assertIn("It says: There is one: Barrel.", text)
        self.assertNotIn("It made", text)
        self.assertIn("helper 1 knows it", self.fine("helper", number=1, task="And which chairs?"))
        text = self.fine("helper", number=1)
        self.assertIn("Its task: And which chairs?\nIt says: And one Chair.", text)
        self.assertIn("1 call.", text)
        self.assertEqual(len(errands.jobs), 1)

    def test_what_is_new_since_the_last_words_is_told(self):
        self.allowed()
        self.camp()
        again = [use("place", area="Goblin Camp", things=BARREL)]
        ollama = self.model(again, again, [use("preview", number=1)], [words("One barrel.")], [use("place", area="Goblin Camp", things=[{"what": "Chair", "x": 15, "y": 35}])], [words("And a chair.")])
        self.fine("helper", task="a barrel", area="Goblin Camp")
        text = self.fine("helper", number=1)
        self.assertIn("It made step 4 of preview 1, shown only: 4. place Barrel\n", text)  # and not two of them
        self.assertIn("That is step 4 of preview 1 already, so nothing was added", json.dumps(ollama.asked))
        self.assertNotIn("You only look with preview", json.dumps(ollama.asked))  # it asked for no area, so it sees its own
        self.fine("helper", number=1, task="and a chair")
        self.assertIn("It made step 5 of preview 1, shown only: 5. place Chair. Its earlier ones: 4\n", self.fine("helper", number=1))

    def test_two_wait_for_each_other_and_never_share_an_area(self):
        self.allowed()
        self.model([0.4, words("Done with it.")], [words("Done as well.")])
        self.fine("helper", task="more barrels", area="Old Yard")
        self.assertIn("helper 1 works on Old Yard already", self.call("helper", task="more chairs", area="old yard")[1])
        self.assertIn("helper 2 waits for its turn", self.fine("helper", task="which chairs are there?"))
        self.assertRegex(self.fine("helper"), r"helper 1, \d+ s, call 1: .*\nhelper 2 waits for its turn: which chairs are there\?")
        self.assertIn("Done as well.", self.fine("helper", number=2))
        self.assertEqual([job.state for job in errands.jobs], ["done", "done"])

    def test_the_agent_hears_of_it_beside_its_own_work(self):
        self.allowed()
        self.model([0.4, words("There is one.")])
        with mock.patch.object(errands, "OFTEN", 0):
            self.fine("helper", task="which barrels are there?")
            self.assertRegex(self.fine("inspect_module"), r"\(helper 1, \d+ s, call 1: .*\)$")
            errands.waited(errands.jobs[0], 10)
            self.assertRegex(self.fine("inspect_module"), r"\(helper 1 is done, \d+ s, 0 calls: which barrels are there\?\. helper\(1\) tells what came of it\.\)$")
            self.assertNotIn("helper 1", self.fine("inspect_module"))  # once is enough

    def test_it_can_be_stopped_and_nothing_is_lost_of_what_it_made(self):
        self.allowed()
        self.camp()
        self.model([use("place", area="Goblin Camp", things=BARREL)], [5.0, words("Too late.")])
        self.fine("helper", task="a barrel and a chair", area="Goblin Camp")
        until = time.monotonic() + 60
        while len(aurora_mcp.wish.steps) < 4 and time.monotonic() < until:
            time.sleep(0.02)
        text = self.fine("helper", number=1, stop=True)
        self.assertIn("helper 1 was stopped", text)
        self.assertIn("It made step 4 of preview 1", text)
        self.untouched()

    def test_one_that_takes_too_long_says_what_is_there(self):
        self.allowed()
        ollama = self.model([0.4, use("find_blueprints", kind="placeable", contains="barrel")], [words("One barrel was found, more I don't know.")])
        with mock.patch.object(hand, "MOST", 0.1):
            self.fine("helper", task="look for everything")
            text = self.fine("helper", number=1)
        self.assertIn("One barrel was found, more I don't know.", text)
        self.assertIn("The time for this is over", json.dumps(ollama.asked[-1]))

    def test_a_game_that_starts_gets_the_graphics_card_at_once(self):
        self.allowed()
        self.model([60.0, words("Too late.")], [60.0, words("Too late.")])
        self.fine("helper", task="look for barrels")
        until = time.monotonic() + 30
        while errands.jobs[0].now != "Thinks" and time.monotonic() < until:
            time.sleep(0.02)
        with mock.patch.object(lending.turns, "game", lambda: "nwmain.exe"):
            text = self.fine("helper", number=1)
            self.assertRegex(text, r"helper 1 was stopped, after \d+ s .*\nWhat stopped it: A game is running \(nwmain\.exe\)")
            self.assertNotIn("Too late", text)
            while lending.loan.model and time.monotonic() < until:
                time.sleep(0.02)
            self.assertIsNone(lending.loan.model)
            self.assertIn("A game is running", self.call("think_tank", about="three ideas")[1])
        begins = iter(("", ""))
        with mock.patch.object(lending.turns, "game", lambda: next(begins, "nwmain.exe")):  # it begins while the think tank is at it
            self.assertIn("A game is running (nwmain.exe)", self.call("think_tank", about="three ideas")[1])
        self.assertLess(time.monotonic(), until)  # and not after a minute, when the model says its next word

    def test_without_a_model_the_agent_hears_why(self):
        self.allowed()
        with mock.patch.dict(os.environ, AURORA_OLLAMA="http://127.0.0.1:9", AURORA_MODEL="m:1"):
            self.fine("helper", task="a barrel")
            text = self.fine("helper", number=1)
        self.assertRegex(text, r"helper 1 could not do it.*\nWhat stopped it: Ollama doesn't answer")
        with mock.patch.object(lending.turns, "game", lambda: "nwmain.exe"):
            self.fine("helper", task="a chair")
            self.assertIn("A game is running (nwmain.exe)", self.fine("helper", number=2))
        self.assertIn("There is no helper 7. There are: helper 1", self.call("helper", number=7)[1])

    def test_what_was_not_done_is_told_unless_a_later_call_did_it(self):
        job = errands.Job(1, "a yard", [], "")
        job.answered("OK: placeable Well at (5, 5) m\nNOT PLACED: 'Dragon'. Nobody is called so\nNOT PLACED: 'Cart'. No room", [])
        job.answered("OK: placeable Cart at (9, 9) m", ["shiny"])
        self.assertEqual((job.left, job.unused), (["'Dragon'. Nobody is called so"], ["shiny"]))

    def test_it_is_told_only_of_tools_that_it_has(self):
        names = {tool.name for tool in aurora_mcp.mcp._tool_manager.list_tools()}
        its = {name for name in names if aurora_mcp.for_helpers(name)}
        text = hand.rules(its, ["Riddles: make_riddle, one sentence for each", "A lamp: make_script does it"])
        self.assertEqual({word for word in re.findall(r"\w+", text) if "_" in word} & (names - its), set())
        for name in ("make_person", "place", "furnish", "make_thing", "shape_terrain", "make_riddle"):
            self.assertIn(name, text)


class Ideas(Lent):
    def test_roles_think_and_the_best_is_told_with_its_reason(self):
        self.allowed()
        base.in_world(self, "never: elves or guns", "mountains with dwarves")
        rounds = [[words(f"1. **The {who} hides a key.**\n2. An elf sings in the {who}.\n- Nobody opens the {who}\n4. One too many")] for who in ("well", "mill", "forge", "crypt")]
        ollama = self.model(*rounds, [words(json.dumps({"best": [{"number": 3, "why": "It moves."}, {"number": 3, "why": "again"}, {"number": 8, "why": "It is dark."}]}))])
        text = self.fine("think_tank", about="ideas for the dwarves' mine")
        self.assertIn("From the local model m:1, 5 rounds", text)
        self.assertIn("1. The mill hides a key. Why: It moves. (a builder of places)\n2. Nobody opens the crypt Why: It is dark. (the keeper of this world)\n3. The well hides a key. (a storyteller)", text)
        self.assertIn("Left out, for in this world there is never: ", text)
        self.assertNotIn("elf sings", text)
        self.assertIn("tell the user which ideas came from their local model", text)
        self.assertIn("mountains with dwarves", ollama.asked[0]["messages"][0]["content"])
        self.assertIsNone(aurora_mcp.wish)

    def test_names_are_many_and_all_different(self):
        self.allowed()
        self.model([words("Brokk\n2. brokk\nDurgan Ashbeard\n\nHere are more:")], [words("Durgan Ashbeard\nHilda\nOrsik")])
        text = self.fine("think_tank", about="four names for dwarven smiths")
        self.assertIn("2 rounds", text)
        self.assertTrue(text.splitlines()[1:5] == ["- Brokk", "- Durgan Ashbeard", "- Hilda", "- Orsik"], text)

    def test_a_plan_is_doubted_by_others_than_those_who_invent(self):
        self.allowed()
        ollama = self.model(*[[words("The key can get lost: a second one lies in the well.")]] * 4, [words("no list")])
        text = self.fine("think_tank", about="what could go wrong in the quest of the lost key?", area="Old Yard")
        self.assertIn("The key can get lost", text)
        self.assertIn("faults that this may have", ollama.asked[0]["messages"][0]["content"])
        self.assertIn("It is about the area Old Yard. People there: ", ollama.asked[0]["messages"][0]["content"])

    def test_how_many_are_wanted(self):
        for about, count in (("ten names", 10), ("names", 7), ("12 rumors", 12), ("fifteen titles", 15), ("99 names", thinktank.MOST), ("three ideas", 3)):
            self.assertEqual(thinktank.many(about, 7), count, about)


class Loans(unittest.TestCase):
    def test_the_model_stays_for_a_while_and_makes_room_for_a_game(self):
        log, game = [], [""]

        class Opened:
            def __enter__(self): log.append("loaded"); return mock.Mock(wrote=5, read=5)
            def __exit__(self, *_): log.append("given back")
        program = mock.Mock(ready=lambda *_: Opened(), Problem=RuntimeError)
        nap = time.sleep
        with mock.patch.object(lending, "program", lambda: program), mock.patch.object(lending.turns, "game", lambda: game[0]), mock.patch.object(lending.time, "sleep", lambda _: nap(0.01)):
            loan = lending.Loan()
            with loan.lent() as one, loan.lent() as two:
                self.assertEqual((one.wrote, log), (0, ["loaded"]))
                self.assertIsNot(one, two)
            with loan.lent():
                self.assertEqual(log, ["loaded"])
            game[0] = "nwmain.exe"
            until = time.monotonic() + 60
            while len(log) < 2 and time.monotonic() < until:
                nap(0.01)
            self.assertEqual(log, ["loaded", "given back"])
            with self.assertRaisesRegex(RuntimeError, "A game is running"), loan.lent():
                pass
            game[0] = ""
            with loan.lent():
                pass
            loan.model.ask = mock.Mock(side_effect=OSError("closed"))  # it was that of a local agent, whose window is gone
            with loan.lent():
                self.assertEqual(log, ["loaded", "given back"] * 2 + ["loaded"])
            loan.given_back()

    def test_two_are_never_loaded_for_long(self):
        """A local agent was opened while a helper's model was there: 16 GB hold only one of them"""
        folder = Path(base.HOME) / "two_ollamas"
        folder.mkdir(exist_ok=True)
        log = []

        class Opened:
            def __enter__(self): return mock.Mock(host="http://127.0.0.1:1")
            def __exit__(self, *_): log.append("given back")
        program = mock.Mock(ready=lambda *_: Opened(), engine=mock.Mock(HOME=folder, address=lambda: ""))
        with mock.patch.object(lending, "program", lambda: program), mock.patch.object(lending.turns, "game", lambda: ""), mock.patch.object(lending, "IDLE", 600), mock.patch.dict(os.environ):
            for name in ("AURORA_MODEL", "AURORA_OLLAMA", lending.ITS):
                os.environ.pop(name, None)
            loan = lending.Loan()
            (folder / "address").write_text("http://127.0.0.1:1", "utf-8")
            with loan.lent():
                pass
            self.assertFalse(loan.twice())
            (folder / "address").write_text("http://127.0.0.1:2", "utf-8")
            until = time.monotonic() + 60
            while not log and time.monotonic() < until:
                time.sleep(0.05)
            self.assertEqual((log, loan.model), (["given back"], None))

    def test_an_ollama_that_runs_already_is_shared(self):
        engine = lending.program().engine
        ollama = Ollama(())
        self.addCleanup(ollama.close)
        folder = Path(base.HOME) / "some_ollama"
        folder.mkdir(exist_ok=True)
        with mock.patch.object(engine, "HOME", folder), mock.patch.dict(os.environ):
            for name in ("AURORA_MODEL", "AURORA_OLLAMA", lending.ITS):
                os.environ.pop(name, None)
            self.assertEqual(lending.loan.wanted(), (None, None))
            (folder / "address").write_text(ollama.host, "utf-8")
            self.assertEqual(lending.loan.wanted(), (None, ollama.host))
            for wrong in ("http://127.0.0.1:9", "http://example.com:80", "nonsense"):
                (folder / "address").write_text(wrong, "utf-8")
                self.assertEqual(engine.address(), "")
            os.environ[lending.ITS] = "small:4b http://127.0.0.1:5"
            self.assertEqual(lending.loan.wanted(), ("small:4b", "http://127.0.0.1:5"))


class Library(unittest.TestCase):
    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("helper"), [])
        self.assertIn("helper", shelf.SHELF)


if __name__ == "__main__":
    unittest.main()
