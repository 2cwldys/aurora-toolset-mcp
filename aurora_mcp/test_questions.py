"""Tests that look_up finds what people ask for: test_questions.txt has some hundred real questions and where each is answered. What helps one question can hurt ten others, so all of them are asked each time.
runtime\\python.exe aurora_mcp\\test_questions.py says it with all that is known on this computer, also the game's tables and the pages of the wiki. The tests of all files together do without these pages"""
import fnmatch
import time
import unittest
from pathlib import Path
from typing import NamedTuple
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files

import aurora_mcp
import catalog
import lookup
import plainwords
import reference
import shelf
import tilebook
from catalog import Find, place_of

HERE = Path(__file__).resolve().parent
FIRST = 0.83  # so many of the questions find their place at once
MAYBE = ("lesson", "function", "table", "script")  # what not everybody has: without the game, or among all tests, a place of these is left out


class Asked(NamedTuple):
    line: int
    question: str
    places: tuple
    known: bool  # whether it is found


def asked():
    rows = [(n, line.strip()) for n, line in enumerate((HERE / "test_questions.txt").read_text("utf-8").splitlines(), 1) if line.strip() and not line.startswith("#")]
    return [Asked(n, *(lambda question, *places: (question, tuple(places)))(*(one.strip() for one in line.lstrip("? ").split("|"))), not line.startswith("?")) for n, line in rows]


def written():
    """[(its file and line, the place, the words that stand there, its questions)] of each questions.txt"""
    out = []
    for path in (HERE / "questions.txt", *(library.folder / "questions.txt" for library in shelf.SHELF.values())):
        for n, line in enumerate(path.read_text("utf-8").splitlines() if path.is_file() else (), 1):
            if line.strip() and not line.startswith("#"):
                place, _, questions = line.rpartition(": ")
                name, _, words = (one.strip() for one in place.partition(" ~ "))
                out.append((f"{path.parent.name}/{path.name}, line {n}", name, words, [one.strip() for one in questions.split(";")]))
    return out


def fits(place, find):
    """Whether a passage is this place"""
    name, _, words = (one.strip().lower() for one in place.partition("~"))
    here, said = place_of(find).lower(), f"{find.where} {find.text}".lower()
    if name == "faults":
        return here in ("faults of the toolset", "a fault that came up here")
    return fnmatch.fnmatchcase(here, name) and (words in said or all(word in said for word in words.split()))


def game():
    try:
        return tilebook.shipped()
    except Exception:  # its folder is unknown
        return {}


class Questions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shelf.SHELF:
            shelf.load()
        cls.search = aurora_mcp.looked_through()
        cls.finds = {}  # {what place_of calls it: [passage]}
        for one in cls.search.batches:
            for row in one.finds:
                cls.finds.setdefault(place_of(Find(*row)).lower(), []).append(Find(*row))

    def there(self, place):
        """Whether a passage is this place, of all that is known here"""
        name = place.partition("~")[0].strip().lower()
        if name.startswith("script "):  # its library makes the passage only when somebody asks for it
            return f"{name.removeprefix('script ')}.nss" in game()
        some = [self.finds[name]] if name in self.finds else self.finds.values() if "*" in name or name == "faults" else []
        return any(fits(place, find) for one in some for find in one)

    def told(self, question):
        """-> ([the passages of the answer, best first], whether they are an answer, or only the nearest there is)"""
        if rows := lookup.chosen(aurora_mcp.found_here(question, self.search), question):
            return [find for find, _ in rows], True
        return [find for _, find in self.search.best(question)[:2]], False

    def test_each_question_finds_its_place_among_the_first_three(self):
        first, many, lost, took = 0, 0, [], []
        for one in asked():
            places = [place for place in one.places if place != "nothing" and (place.split()[0] not in MAYBE or self.there(place))]
            if not places and "nothing" not in one.places:  # it takes the game or a page of the wiki to answer it
                continue
            began = time.perf_counter()
            finds, sure = self.told(one.question)
            took.append(time.perf_counter() - began)
            at = next((n for n, find in enumerate(finds, 1) if sure and any(fits(place, find) for place in places)), 1 if "nothing" in one.places and not sure else 0)
            if not 0 < at < 4 and places[:1] != one.places[:1]:  # it is asked about a page that isn't here, and nothing else has to answer it
                continue
            many, first = many + 1, first + (at == 1)
            if one.known and not 0 < at < 4:
                lost.append(f"line {one.line}: {one.question}\n    wanted {' | '.join(one.places)}\n    {'told' if sure else 'nothing here answers it, the nearest were'} "
                            + " | ".join(f"{find.where}: {find.text[:70]}" for find in finds[:3]))
        self.assertFalse(lost, f"{len(lost)} of {many} questions no longer find their place. Say in questions.txt how people ask for it, or in synonyms.txt what means the same:\n" + "\n".join(lost))
        self.assertGreater(many, 250)
        self.assertGreater(first / many, FIRST, f"{first} of {many} questions have the right place first")
        self.assertLess(sorted(took)[len(took) // 2], 0.2)  # it is about 0.01. The limit only has to notice when everything is read anew for each question

    def test_each_place_that_should_answer_is_there(self):
        """A heading was renamed, or a sentence written anew: then the line says where the words stood"""
        gone = [f"test_questions.txt, line {one.line}: {place}" for one in asked() for place in one.places if place != "nothing" and place.split()[0] not in MAYBE and not self.there(place)]
        gone += [f"{where}: {name}{' ~ ' * bool(words)}{words}" for where, name, words, _ in written() if (name.split()[0] not in MAYBE or name.lower() in self.finds)
                 and not any(words.lower() in f"{find.where} {find.text}".lower() for find in self.finds.get(name.lower(), ()))]
        self.assertFalse(gone, "no passage is this place any more, so write there which one answers it now:\n" + "\n".join(gone))

    def test_the_test_doesnt_know_its_own_answers(self):
        """A question of the test that is written down in questions.txt is found, but says nothing about all those that nobody wrote down"""
        def words(question):
            return frozenset(map(lookup.stem, lookup.telling(question)))
        mine = {words(question): where for where, _, _, questions in written() for question in questions if len(words(question)) > 2}
        self.assertFalse([f"{mine[words(one.question)]}: {one.question}" for one in asked() if words(one.question) in mine])


if __name__ == "__main__":
    unittest.main()
