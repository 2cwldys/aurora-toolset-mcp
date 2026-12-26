"""Tests of what is kept of areas, blueprints and all other files of that kind once they were read"""
import gc
import io
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff
from nwn.types import GenderedLanguage

import gfftree
import module_check

ENGLISH, GERMAN = GenderedLanguage.from_id(0), GenderedLanguage.from_id(4)
READ = gff.read  # the tests count how often the other one is asked


def written(fields, kind=b"GIT "):
    out = io.BytesIO()
    gff.write(out, fields, kind)
    return out.getvalue()


def chair(number=1, name="Chair"):
    return gff.Struct(9, Tag=gff.CExoString("CHAIR"), Appearance=gff.Dword(number), Useable=gff.Byte(1), X=gff.Float(-0.0), LocName=gff.CExoLocString(gff.Dword(0xFFFFFFFF), {ENGLISH: name}),
                      VarTable=gff.List([gff.Struct(0, Name=gff.CExoString("AU_SEAT"), Type=gff.Dword(1), Value=gff.Int(1))]))


def hall(*things, **more):
    return written(gff.Struct(0xFFFFFFFF, **{"Placeable List": gff.List(things or [chair(), chair(2)]), "AreaProperties": gff.Struct(100, MusicDay=gff.Int(3)), **more}))


def told(value):
    """Everything about it, with the kind of each value: 1 is a Byte or an Int, 0.0 is not -0.0"""
    if isinstance(value, gff.Struct):
        return type(value), value.struct_id, [(name, told(one)) for name, one in value.items()]
    if isinstance(value, gff.List):
        return type(value), [told(one) for one in value]
    if isinstance(value, gff.CExoLocString):
        return type(value), told(value.strref), [*value.entries.items()]
    return type(value), repr(value)


class Kept(unittest.TestCase):
    def setUp(self):
        self.trees = gfftree.Trees()
        self.reads = self.enterContext(mock.patch.object(gfftree.gff, "read", wraps=gff.read))
        self.now = self.enterContext(mock.patch.object(gfftree.time, "monotonic", return_value=1000.0))

    def test_every_kind_of_value_comes_back_as_it_was(self):
        data = hall(chair(), gff.Struct(1), A=gff.Byte(1), B=gff.Char(-1), C=gff.Word(1), D=gff.Short(-1), E=gff.Dword(1), F=gff.Int(1), G=gff.Dword64(1), H=gff.Int64(-1), I=gff.Float(1), J=gff.Double(1),
                    K=gff.CExoString("1"), L=gff.ResRef("1"), M=gff.VOID(b"1"), N=gff.CExoLocString(gff.Dword(7), {GERMAN: "Stuhl", ENGLISH: "Chair"}), O=gff.List([]), P=gff.Float(0), Q=gff.Double(-0.0), R=gff.Float(math.inf))
        right, kind = READ(io.BytesIO(data))
        for _ in range(3):
            fields, its = self.trees.read(data)
            self.assertEqual((told(fields), its, type(its)), (told(right), kind, type(kind)))
            self.assertEqual(written(fields), data)
        self.assertEqual(self.reads.call_count, 1)

    def test_whoever_changes_what_he_got_changes_it_for_nobody_else(self):
        data = hall()
        right = told(READ(io.BytesIO(data))[0])
        for _ in range(3):  # the first one is what was read, the others come from what was put away
            fields, _ = self.trees.read(data)
            self.assertEqual(told(fields), right)
            things = fields["Placeable List"]
            things[0]["Tag"] = gff.CExoString("THRONE")
            things[0]["LocName"].entries[ENGLISH] = "Throne"
            things[0]["LocName"].strref = gff.Dword(1)
            things[0]["VarTable"][0]["Value"] = gff.Int(2)
            things[0]["VarTable"].append(gff.Struct(0))
            del things[0]["X"]
            things.pop()
            fields["AreaProperties"].MusicDay = gff.Int(4)
            fields["New"] = gff.Byte(1)
        self.assertEqual(self.reads.call_count, 1)

    def test_so_it_is_for_everybody_who_reads_a_file_of_the_module(self):
        data = hall(Comments=gff.CExoString("quiet"))
        with mock.patch.object(gfftree, "read", self.trees.read):
            module_check.load_gff(data)[0]["Placeable List"].clear()
            self.assertEqual(len(module_check.load_gff(data)[0]["Placeable List"]), 2)
        self.assertEqual(self.reads.call_count, 1)

    def test_the_same_bytes_in_another_language_are_another_text(self):
        data = hall(chair(name="B\xf6r"))
        read = lambda page: mock.patch.object(gfftree, "get_codepage", lambda: page)
        with read("cp1252"):
            self.trees.read(data)
        with mock.patch("nwn.gff._reader.get_codepage", lambda: "cp1251"), read("cp1251"):
            self.assertEqual(self.trees.read(data)[0]["Placeable List"][0]["LocName"].entries[ENGLISH], "B\u0446r")
        with read("cp1252"):
            self.assertEqual(self.trees.read(data)[0]["Placeable List"][0]["LocName"].entries[ENGLISH], "B\xf6r")

    def test_it_holds_so_much_and_never_more(self):
        halls = [hall(chair(n)) for n in range(6)]
        size = len(halls[0])
        trees = gfftree.Trees(size * 3)
        for _ in range(3):  # all of them again and again: those that fit in stay, the others are read each time
            for data in halls:
                trees.read(data)
                self.assertLessEqual(trees.size, size * 3)
        self.assertEqual(self.reads.call_count, 6 + 3 + 3)
        self.now.return_value += gfftree.REST + 1
        trees.read(halls[0])  # somebody still wants this one
        trees.read(halls[4])
        trees.read(halls[4])
        self.assertEqual(self.reads.call_count, 13)
        self.assertEqual((len(trees.held), len(trees.asked), trees.size), (3, 3, size * 3))
        trees.read(halls[0])
        self.assertEqual(self.reads.call_count, 13)
        trees.read(hall(*[chair(n) for n in range(60)]))  # a giant drives nobody out who was asked for just now
        self.assertLessEqual(trees.size, size * 3)
        self.assertFalse([one for one in trees.held if len(one[1]) != 16])  # nor is any file itself held, only what is in it

    def test_the_collector_of_python_waits_until_a_file_is_read(self):
        """It took as long as all the reading once the areas of a large module were put away"""
        on = []
        self.reads.side_effect = lambda file: (on.append(gc.isenabled()), READ(file))[1]
        self.trees.read(hall())
        with self.assertRaises(Exception):
            self.trees.read(hall()[:-8])
        self.assertEqual((on, gc.isenabled()), ([False, False], True))
        gc.disable()
        self.addCleanup(gc.enable)
        self.trees.read(hall(chair(3)))
        self.assertFalse(gc.isenabled())  # whoever has turned it off wants it so

    def test_what_the_reader_leaves_behind_does_not_pile_up(self):
        trees, data = gfftree.Trees(0), hall(*[chair(n) for n in range(20)])
        before = len(gc.get_objects())
        for _ in range(200):
            trees.read(data)
        self.assertLess(len(gc.get_objects()) - before, 20 * 200)  # all of them would be several times as many

    def test_equal_structs_and_texts_are_there_once(self):
        data = hall(*[gff.Struct(9, Tag=gff.CExoString("BENCH"), LocName=gff.CExoLocString(gff.Dword(5), {ENGLISH: "Bench"}), X=gff.Float(n)) for n in range(50)])
        self.trees.read(data)
        benches = next(one for one in next(iter(self.trees.held.values())).what if isinstance(one, tuple) and one[0] is gff.List)[1:]
        self.assertEqual((len(benches), len({id(one[0]) for one in benches}), len({id(one[2]) for one in benches}), len({id(one[3]) for one in benches})), (50, 1, 1, 1))
        self.assertEqual([one["X"] for one in self.trees.read(data)[0]["Placeable List"]], [*range(50)])

    def test_a_damaged_file_says_so_each_time(self):
        for data in (b"", b"GIT V3.2", hall()[:-8], b"NCS V1.0B\0\0\0\0"):
            said = []
            for reads in (lambda one: gff.read(io.BytesIO(one)), self.trees.read, self.trees.read):
                try:
                    said.append(told(reads(data)[0]))
                except Exception as err:
                    said.append((type(err), str(err)))
            self.assertEqual(said, [said[0]] * 3)


if __name__ == "__main__":
    unittest.main()
