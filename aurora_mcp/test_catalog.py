"""Tests of the catalog: that a question in plain words finds its passage, and that all servers can use one file at the same time, also when it is being made, broken or old. Everything here is made up"""
import contextlib
import functools
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import catalog
import lookup
from catalog import Catalog, Find, Search, Source

HERE = Path(__file__).resolve().parent
GUIDES = {"doors": "# Doors\nA door leads from one area to another one. Give it a tag.\n\n## Locks\n- **Locked:** only somebody with the key gets through.\n- A trap hurts whoever opens it.\n",
          "people": "# People\nAn innkeeper stands behind his bar and sells beer.\n\n## Patrols\n- A guard walks from one waypoint to the next.\n- At night he goes home to his bed.\n",
          "water": "# Water\nA stream crosses the meadow. A bridge leads over it.\n\n- The tileset has cliffs, too.\n- A lake lies in the lowest place of a map.\n"}
ASKED = {"who gets through a locked door": 'guide("doors")', "where does the guard walk": 'guide("people")', "a bridge over the stream": 'guide("water")'}


def answer(search, question):
    return next(iter(find.call for _, find in search.answers(question)), "")


class Understood(unittest.TestCase):
    """What a question finds"""
    def search(self, *texts, lines=(), more=()):
        return Search(batches=[catalog.batch([Find(f"guide some, {n}", 'guide("some")', text) for n, text in enumerate(texts)], lines), *more])

    def first(self, search, question):
        return next((find.text for _, find in search.answers(question)), None)

    def test_other_words_forms_and_slips_find_the_same_passage(self):
        texts = ("The innkeeper stands behind the bar.", "A transition leads to another area.", "Wolves hunt at night.", "A loading screen shows while the player waits.", "The tileset has cliffs.", "SetLocalInt keeps a number on an object.",
                 "nw_it_torch001 is a torch.", "Paint the walls red.", "Birds sing in the morning.", "Fish swim.", "Bread is baked in the oven.", "The king sits on his throne.", *("Loading takes a while.", "The screen is dark.", "A tileset is a box of bricks.") * 3)
        search = self.search(*texts)
        for question, n in (("innkeeper", 0), ("the inkeeper", 0), ("a portal to another map", 1), ("how does the wolf hunt", 2), ("the loadingscreen", 3), ("cliffs of the tile set", 4), ("setlocalint", 5), ("set a local int", 5), ("nw_it_torch001", 6), ("who is sitting on the throne", 11)):
            self.assertEqual(self.first(search, question), texts[n], question)
        for question in ("zeppelin with a propeller", "stock market", "what is it"):
            self.assertIsNone(self.first(search, question), question)
        self.assertEqual(search.heard("the inkeeper of a tile set"), "innkeeper tileset")

    def test_a_question_that_is_known_to_be_answered_there_finds_it(self):
        texts = ("Set the plot flag, and nobody can hurt him.", "Give the creature more hit points.", "A creature that dies leaves its things behind.", "The shop opens at eight.")
        lines = ("guide some ~ plot flag: nobody may kill the old king; make him immortal", "guide some ~ nowhere at all: what is this", "guide other: what is that", "guide some ~ LEAVES its: what remains of a dead goblin")
        search = self.search(*texts, lines=lines)
        self.assertEqual(self.first(search, "can I make the king immortal so that nobody may kill him"), texts[0])
        self.assertIsNone(self.first(self.search(*texts), "can I make the king immortal so that nobody may kill him"))
        self.assertEqual(self.first(search, "what remains of a goblin"), texts[2])  # written in other capital letters
        self.assertEqual(len(search.batches[0].asked), 3)  # and what is asked about a place that isn't there goes nowhere
        self.assertIn("king", [word for word, *_ in search.meaning("the old king")[0]])
        self.assertNotIn(lookup.stem("goblin"), search.known)  # it stands in no text here, so it may be a name

    def test_what_nobody_knows_is_no_reason_for_an_answer(self):
        """One common word of four doesn't make it a passage about the question"""
        search = self.search("A door leads to a house.", "A door of an oven.", "The oven burns bread.", "A house with windows.", "Many a door is locked.", "Birds sing.")
        self.assertEqual(search.answers("the zorgblatt of the quuxian frobnicator behind a door"), [])
        self.assertEqual(self.first(search, "a locked door"), "Many a door is locked.")

    def test_ten_thousand_entries_of_a_library_push_no_guide_aside(self):
        """What is rare in the guides stays rare when a library brings thousands of texts with the same words, and a question takes no longer than before"""
        guides = catalog.batch([Find(f"guide some, {n}", 'guide("some")', text) for n, text in enumerate(("A door leads to another area.", "A guard walks from one waypoint to the next.", "Gold is given at the end of a quest.", "Bread is baked in the oven.", "Birds sing."))])
        words = "door guard gold quest opens closes gives takes walks says sword chest night key gate lever torch waits".split()
        many = catalog.batch([Find(f"script zz_{n}", f'read_script("zz_{n}")', f"The {words[n % 18]} {words[n * 7 % 18]} a {words[n * 5 % 17]}, {words[n * 11 % 16]} number {n}.") for n in range(10000)])
        few, all_of_it = Search(batches=[guides]), Search(batches=[guides, many])
        for question in ("which waypoint does the guard walk to", "how do I bake bread", "a door to another area"):
            self.assertEqual(self.first(all_of_it, question), self.first(few, question), question)
        self.assertLess(all_of_it.rare("door"), few.rare("bread") + 3)
        began = time.perf_counter()
        for n in range(5):
            all_of_it.last = None
            all_of_it.answers("does the guard say something about gold when the door opens at night")
        self.assertLess((time.perf_counter() - began) / 5, 0.5)  # it is about 0.02. The limit only has to notice when each passage is looked at for each word


class Kept(unittest.TestCase):
    """The file: who made it, who reads it, and what may happen to it"""
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.path, self.asked = self.home / "data" / "known.db", []
        for name, text in GUIDES.items():
            (self.home / f"{name}.md").write_text(text, "utf-8", newline="\n")
        self.addCleanup(self.another)

    def another(self):
        """As if another program began: nothing is in memory"""
        catalog.MADE.clear()
        self.asked.clear()

    def sources(self, private=()):
        def finds(name):
            self.asked.append(name)
            return lookup.guide_finds(name, self.home / f"{name}.md")
        return [*(Source(f"guide {name}", (self.home / f"{name}.md",), functools.partial(finds, name)) for name in GUIDES), lookup.of_rows("own", [Find("your notes", 'guide("start")', text) for text in private], private=True)]

    def ask(self, the=None, **more):
        """All questions, to a program that just began or to this one -> the Catalog"""
        if the is None:
            self.another()
            the = Catalog(self.path)
        for question, call in ASKED.items():
            self.assertEqual(answer(the.search(self.sources(**more)), question), call, question)
        return the

    def whole(self):
        with contextlib.closing(sqlite3.connect(self.path)) as base:
            self.assertEqual(base.execute("PRAGMA integrity_check").fetchall(), [("ok",)])
            return base.execute("SELECT count(*) FROM batch").fetchone()[0]

    def test_what_one_program_read_the_next_one_needs_not_read(self):
        the = self.ask()
        self.assertEqual((self.asked, self.whole()), ([*GUIDES], 3))
        self.ask(the)
        self.assertEqual(self.asked, [*GUIDES])  # not at each question
        self.ask()
        self.assertEqual(self.asked, [])  # and not in the next program

    def test_only_what_has_changed_is_made_anew_also_if_its_time_and_size_say_nothing(self):
        self.ask()
        path = self.home / "people.md"
        before = path.stat()
        path.write_bytes(path.read_bytes().replace(b"waypoint", b"signpost"))
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.assertEqual((path.stat().st_size, path.stat().st_mtime_ns), (before.st_size, before.st_mtime_ns))
        the = self.ask()
        self.assertEqual(self.asked, ["people"])
        self.assertEqual(answer(the.search(self.sources()), "from one signpost to the next"), 'guide("people")')
        path.write_text(GUIDES["people"] + "\n## Bards\n- A bard plays the lute in the evening.\n", "utf-8")
        self.assertEqual(answer(the.search(self.sources()), "a bard with a lute"), 'guide("people")')  # while a program runs, the time or the size says it
        self.assertEqual(self.asked, ["people", "people"])

    def test_words_of_the_user_stay_out_of_the_file_and_count_as_unknown(self):
        the = self.ask(private=["Mirabelle is my innkeeper, says the user"])
        self.assertEqual(answer(the.search(self.sources(private=["Mirabelle is my innkeeper, says the user"])), "who is Mirabelle"), 'guide("start")')
        self.assertNotIn(lookup.stem("mirabelle"), the.now.known)
        self.assertIn(lookup.stem("innkeeper"), the.now.known)
        self.assertNotIn(b"irabelle", self.path.read_bytes())

    def test_a_broken_file_is_made_anew(self):
        self.ask()
        good = self.path.read_bytes()
        for what, data in (("no database", b"This is no database. " * 400), ("only half of it", good[:len(good) // 2]), ("empty", b""), ("zeros in the middle", good[:4096] + bytes(8192) + good[12288:])):
            with self.subTest(what):
                self.path.write_bytes(data)
                self.ask()  # each answer is right
                self.ask()
                self.assertEqual((self.asked, self.whole()), ([], 3))

    def test_one_wrong_byte_makes_no_wrong_answer(self):
        self.ask()
        data = self.path.read_bytes()
        at = data.index(b"waypoint")
        self.path.write_bytes(data[:at] + b"w" + b"eypoint" + data[at + 8:])
        self.ask()
        self.assertEqual(self.asked, ["people"])  # that one doesn't count, the others do
        self.ask()
        self.assertEqual(self.asked, [])

    def test_a_file_of_an_older_form_is_made_anew_and_one_of_a_newer_form_stays_as_it_is(self):
        self.path.parent.mkdir()
        with contextlib.closing(sqlite3.connect(self.path)) as base:
            base.execute("CREATE TABLE batch (name TEXT, old INTEGER)")
            base.execute("INSERT INTO batch VALUES ('people', 1)")
            base.commit()
        self.ask()
        self.assertEqual(self.whole(), 3)
        with contextlib.closing(sqlite3.connect(self.path)) as base:
            base.execute(f"PRAGMA user_version={catalog.FORM + 1}")
        before = self.path.read_bytes()
        self.ask()
        self.assertEqual((self.asked, self.path.read_bytes()), ([*GUIDES], before))

    def test_who_finds_the_file_busy_answers_all_the_same_and_writes_later(self):
        self.ask()
        path = self.home / "water.md"
        path.write_text(GUIDES["water"] + "\n- A fountain needs no stream.\n", "utf-8")
        with contextlib.closing(sqlite3.connect(self.path, isolation_level=None)) as other:
            other.execute("BEGIN EXCLUSIVE")
            began = time.perf_counter()
            the = self.ask()
            self.assertLess(time.perf_counter() - began, 30)
            self.assertEqual(self.asked, [*GUIDES])  # it could not even be read
            other.execute("ROLLBACK")
        self.ask(the)
        self.ask()
        self.assertEqual(self.asked, [])

    def test_who_may_not_write_answers_from_memory(self):
        with mock.patch.object(Path, "mkdir", side_effect=PermissionError("read only")):
            the = self.ask()
        self.assertFalse(self.path.exists())
        self.assertFalse(the.unsaved)  # and it doesn't try again at each question
        with mock.patch.object(catalog.sqlite3, "connect", side_effect=RuntimeError("a trial run writes nothing")):
            self.ask()

    def test_what_nobody_asks_for_any_more_goes(self):
        self.ask()
        later = catalog.today() + catalog.AGE - 1
        with mock.patch.object(catalog, "today", lambda: later):  # in use: so it counts from now on
            self.ask()
        (self.home / "water.md").write_text("# Water\nA well stands in the yard, and a stream crosses the meadow under a bridge.\n", "utf-8")
        with mock.patch.object(catalog, "today", lambda: later + 2):
            self.ask()
            self.assertEqual((self.asked, self.whole()), (["water"], 4))
        with mock.patch.object(catalog, "today", lambda: later + catalog.AGE + 1):
            self.ask()
            self.assertEqual(self.whole(), 3)

    def test_other_code_makes_another_batch_and_old_code_keeps_its_own_to_itself(self):
        """While a server runs an update may bring new guides and a new catalog.py: what the old code makes of them must not be what the next server reads"""
        code = self.home / "maker.py"
        code.write_text("one", "utf-8")
        self.enterContext(mock.patch.object(catalog, "HERE", catalog.Code([code])))
        self.ask()
        code.write_text("another", "utf-8")
        self.enterContext(mock.patch.object(catalog, "HERE", catalog.Code([code])))
        self.ask()
        self.assertEqual((self.asked, self.whole()), ([*GUIDES], 6))
        old = catalog.Code([code])
        code.write_text("the newest one", "utf-8")
        with mock.patch.object(catalog, "HERE", old):  # that program began before the update
            self.ask()
        self.assertEqual((self.asked, self.whole()), ([*GUIDES], 6))

    def test_something_large_is_made_once(self):
        made = []
        make = lambda: made.append(1) or b"x" * 300_000
        for _ in range(2):
            self.another()
            the = Catalog(self.path)
            self.assertEqual((len(the.kept("all scripts", "a", make)), len(the.kept("all scripts", "a", make))), (300_000, 300_000))
        self.assertEqual(len(made), 1)
        Catalog(self.path).kept("all scripts", "b", make)
        self.assertEqual(len(made), 2)  # it goes by something else now


class Libraries(unittest.TestCase):
    """What a library puts into lookup.FINDS"""
    def setUp(self):
        self.home, self.asked = Path(tempfile.mkdtemp()), []
        (self.home / "notes").mkdir()
        (self.home / "notes" / "one.txt").write_text("A lantern hangs over the door.", "utf-8")
        self.enterContext(mock.patch.object(lookup, "FINDS", []))
        self.addCleanup(catalog.MADE.clear)

    def finds(self, haks, data):
        self.asked.append(1)
        return [Find("lamps", 'guide("lamps")', path.read_text("utf-8")) for path in sorted((self.home / "notes").iterdir())]

    def search(self):
        self.the = getattr(self, "the", None) or Catalog(self.home / "known.db")
        return self.the.search(lookup.of_libraries((), self.home))

    def test_a_function_is_asked_each_time_as_before(self):
        lookup.FINDS.append(lambda haks, data: self.finds(haks, data))
        for n in range(3):
            self.assertEqual(answer(self.search(), "a lantern over the door"), 'guide("lamps")')
        self.assertEqual(len(self.asked), 3)

    def test_who_says_what_it_goes_by_is_only_asked_when_that_changes(self):
        lookup.FINDS.append(lookup.Steady(lambda haks, data: self.finds(haks, data), lambda haks, data: ["one text", self.home / "notes", self.home / "not there"]))
        for n in range(3):
            self.assertEqual(answer(self.search(), "a lantern over the door"), 'guide("lamps")')
        self.assertEqual(len(self.asked), 1)
        (self.home / "notes" / "two.txt").write_text("A candle burns in the window.", "utf-8")
        self.assertEqual(answer(self.search(), "a candle in the window"), 'guide("lamps")')
        self.assertEqual(len(self.asked), 2)
        catalog.MADE.clear()
        self.the = Catalog(self.home / "known.db")
        self.assertEqual(answer(self.search(), "a candle in the window"), 'guide("lamps")')
        self.assertEqual(len(self.asked), 2)  # the next program reads it from the file

    def test_what_changes_all_the_time_never_fills_the_disk(self):
        count = iter(range(100))
        lookup.FINDS.append(lambda haks, data: [Find("clock", 'guide("clock")', f"A clock strikes {next(count)} times at noon")])
        for n in range(20):
            self.assertEqual(answer(self.search(), "when does the clock strike noon"), 'guide("clock")')
        with contextlib.closing(sqlite3.connect(self.home / "known.db")) as base:
            self.assertLessEqual(base.execute("SELECT count(*) FROM batch").fetchone()[0], catalog.FICKLE)


WORKER = '''
import contextlib, functools, os, sys, time
from pathlib import Path
sys.path.insert(0, {here!r})
import catalog, lookup
home, role = Path({home!r}), sys.argv[1]
if role == "slow":  # it is stopped in the middle of writing
    real, count = catalog.marshal.dumps, []
    def dumps(one):
        count.append(1)
        if len(count) == 20:
            (home / "in the middle").write_text("")
            time.sleep(60)
        return real(one)
    catalog.marshal.dumps = dumps
guides = sorted((home / "guides").glob("*.md"))
sources = [catalog.Source(f"guide {{path.stem}}", (path,), functools.partial(lookup.guide_finds, path.stem, path)) for path in guides]
the = catalog.Catalog(home / "known.db")
(home / f"ready {{role}}").write_text("")
while role != "slow" and not (home / "in the middle").exists():
    time.sleep(0.01)
wrong = []
for turn in range(3):
    search = the.search(sources)
    for n in range(0, len(guides), 7):
        said = [find.call for _, find in search.answers(f"which color has the banner of castle{{n:03}}x")]
        if said[:1] != [f'guide("castle{{n:03}}x")']:
            wrong.append((n, said[:2]))
    time.sleep(0.05)
print(len(the.unsaved), wrong)
'''


class Together(unittest.TestCase):
    """Claude and the local agents each have a server of their own, and all of them read and write the same file"""
    def test_three_at_once_and_one_is_stopped_in_the_middle_of_writing(self):
        home = Path(tempfile.mkdtemp())
        (home / "guides").mkdir()
        for n in range(60):
            (home / "guides" / f"castle{n:03}x.md").write_text(f"# Castle\nThe banner of castle{n:03}x has a color that nobody else has: number {n}.\n\n## Walls\n" + "".join(f"- Tower {k} of castle{n:03}x looks to the river.\n" for k in range(12)), "utf-8")
        (home / "worker.py").write_text(WORKER.format(here=str(HERE), home=str(home)), "utf-8")
        begin = lambda role: subprocess.Popen([sys.executable, "-X", "utf8", str(home / "worker.py"), role], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        slow, one, two = (begin(role) for role in ("slow", "one", "two"))
        self.addCleanup(lambda: [each.kill() for each in (slow, one, two) if each.poll() is None])
        until = time.monotonic() + 60
        while not (home / "in the middle").exists() and slow.poll() is None and time.monotonic() < until:
            time.sleep(0.02)
        self.assertIsNone(slow.poll(), "it should be in the middle of writing now")
        time.sleep(0.3)  # the others answer meanwhile, though they can't write
        slow.kill()
        slow.communicate()
        for each in (one, two):
            said = each.communicate(timeout=60)[0]
            self.assertEqual((each.returncode, said.strip().split(" ", 1)[1]), (0, "[]"), said)
        last = subprocess.run([sys.executable, "-X", "utf8", str(home / "worker.py"), "three"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(last.stdout.strip(), "0 []", last.stderr)
        with contextlib.closing(sqlite3.connect(home / "known.db")) as base:
            self.assertEqual((base.execute("PRAGMA integrity_check").fetchone(), base.execute("SELECT count(*) FROM batch").fetchone()), (("ok",), (60,)))
        self.assertEqual({path.name for path in home.glob("known.db*")}, {"known.db"})


if __name__ == "__main__":
    unittest.main()
