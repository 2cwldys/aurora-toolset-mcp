"""Tests of the module as a folder of text files: every file comes back as it was, two people bring together what they did as git does it, and neither side loses anything unasked"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import bothsides  # noqa: E402
import gitfolder  # noqa: E402
import paper  # noqa: E402
import test_panels  # noqa: E402
import test_sharing  # noqa: E402
import textform  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from nwn import gff  # noqa: E402

GIT = shutil.which("git")
PLACE = "workspace/git/on_paper"


class Text(unittest.TestCase):
    def test_every_file_comes_back_as_it_was(self):
        with paper.opened(test_panels.game()) as small:
            for tool, given in test_panels.MADE:
                test_panels.called(tool, **given)
            files = small.check.files()
        seen = set()
        for name, data in files.items():
            if name.rpartition(".")[2] in gitfolder.AS_TEXT:
                with self.subTest(name):
                    said = textform.text(data)
                    self.assertEqual(textform.back(said), textform.written(*load_gff(data)[:2]))
                    self.assertEqual(json.loads(said)["__data_type"], data[:4].decode())
                    seen.add(name.rpartition(".")[2])
        self.assertGreaterEqual(seen, {"are", "git", "ifo", "jrl", "utc"})

    def test_each_field_has_its_line_and_no_digit_too_many(self):
        root = gff.Struct(0xFFFFFFFF, XPosition=gff.Float(0.1), Tag=gff.CExoString("BÄR"), Blob=gff.VOID(b"\x00\xff"), Name=gff.CExoLocString(7, {}), Big=gff.Dword(4294967295), These=gff.List([gff.Struct(3, N=gff.Int(-1))]))
        data = packed(root, b"UTP ")
        said = textform.text(data)
        for line in ('  "XPosition": {"type": "float", "value": 0.1},', '  "Tag": {"type": "cexostring", "value": "BÄR"},', '  "Blob": {"type": "void", "value64": "AP8="},', '  "Name": {"type": "cexolocstring", "value": {"id": 7}},',
                     '      "__struct_id": 3,', '      "N": {"type": "int", "value": -1}'):
            self.assertIn(line, said.splitlines())
        self.assertEqual(textform.back(said), data)
        theirs = json.dumps(json.loads(said), indent=4)  # another program writes it with more lines, and in the order that it likes
        self.assertEqual(textform.back(theirs), data)

    def test_a_file_of_nasher_stays_in_its_way(self):
        """In another way git would show each line of it as a new one. This is what nasher 1.2.3 itself wrote of such a file"""
        root = gff.Struct(0xFFFFFFFF, Version=gff.Dword(3), tag=gff.CExoString("BÄR"), These=gff.List([gff.Struct(3, Zoo=gff.Float(0.123456), Bearing=gff.Float(-3.14159265))]), Empty=gff.List(), A=gff.Float(-0.00001))
        data = packed(root, b"ARE ")
        its = """{
  "__data_type": "ARE ",
  "A": {
    "type": "float",
    "value": 0.0
  },
  "Empty": {
    "type": "list",
    "value": []
  },
  "tag": {
    "type": "cexostring",
    "value": "BÄR"
  },
  "These": {
    "type": "list",
    "value": [
      {
        "__struct_id": 3,
        "Bearing": {
          "type": "float",
          "value": 3.1416
        },
        "Zoo": {
          "type": "float",
          "value": 0.1235
        }
      }
    ]
  }
}
"""
        self.assertEqual(textform.text(data, ""), its)
        self.assertEqual(textform.text(data, its), its)
        self.assertEqual(textform.text(data, its.replace("\n", "\r\n")), its)
        self.assertIn('"Version": {\n    "type": "dword",\n    "value": 3', textform.text(data, its.replace('  "These"', '  "Version": {"type": "dword", "value": 2},\n  "These"')))  # somebody keeps it on purpose
        self.assertIn('"value": 0.123456\n', textform.text(data, its.replace("0.1235", "0.123456")))  # and somebody has told nasher to keep more digits
        ours = textform.text(data)
        self.assertEqual(textform.text(data, ours), ours)
        self.assertNotRegex(ours, textform.NASHERS)
        textform.back(its)

    def test_a_color_written_into_the_text_is_one_in_the_game(self):
        """The text was written past the place that does this, and the game would have shown <red>Beware!</red> with its signs"""
        said = textform.text(made(b"UTP ", LocName=gff.CExoString("Beware!"))).replace("Beware!", "<red>Beware!</red>")
        self.assertRegex(textform.back(said), b"<c...>Beware!</c>")

    def test_what_is_wrong_is_said_with_its_line(self):
        for said, why in (('{\n<<<<<<< HEAD\n"a": 1\n', "line 2: git has left both ways there"), ('{"a": }', "line 1: "), ('{"__data_type": "UTC ", "Tag": {"type": "word", "value": "x"}}', "isn't a file of the game"), ("[]", "isn't a file of the game")):
            with self.assertRaisesRegex(ValueError, why):
                textform.back(said)


class Ways(unittest.TestCase):
    """Two ways to write the same file: ours, and the one of nasher"""
    def setUp(self):
        self.place = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.files = {f"{name}.utc": made(b"UTC ", Tag=gff.CExoString(name)) for name in ("ann", "ben")}

    def written(self, files, known=None, **more):
        plan = gitfolder.planned(files, self.place, gitfolder.Known("", known or {}, {}, {}, {}), **more)
        for path, data in plan.write.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return plan

    def test_a_new_file_is_written_like_the_others_there(self):
        for nasher in (True, False):
            with self.subTest(nasher=nasher):
                shutil.rmtree(self.place / "src", ignore_errors=True)
                self.written({"ann.utc": self.files["ann.utc"]}, nasher=nasher)
                self.written(self.files)
                for path in self.place.rglob("*.json"):
                    self.assertEqual(bool(textform.NASHERS.match(path.read_text("utf-8"))), nasher, path.name)

    def test_a_folder_that_was_deleted_is_written_anew(self):
        """It said that somebody else had changed each file in it"""
        notes = self.written(self.files).notes
        shutil.rmtree(self.place / "src")
        plan = self.written(self.files, notes)
        self.assertEqual((plan.theirs, len(plan.write)), ([], 2))
        (self.place / "src" / "creatures" / "ann.utc.json").unlink()  # one of them: somebody has taken it away
        self.assertEqual(self.written(self.files, notes).theirs, ["ann.utc"])


class Words(unittest.TestCase):
    def test_what_is_wanted(self):
        for words, what, where in (("save as a folder for git", "save", None), ("save the module as a folder", "save", None), ("write it as a folder of text files for git into D:\\my repo\\inn", "save", "D:\\my repo\\inn"),
                                   ("save it for git in inn", "save", "inn"), ("take in the folder", "take", None), ("Read the folder D:\\repo in", "take", "D:\\repo"), ("take in the folder: theirs", "take", None),
                                   ("make a module inn from the folder D:\\repo", "new", "D:\\repo"), ("take in bens.zip", "", None), ("pack the harbor for Anna", "", None), ("I work on the harbor", "", None), ("pack everything", "", None)):
            with self.subTest(words):
                self.assertEqual(gitfolder.meant(words), what)
                if what:
                    self.assertEqual({"save": gitfolder.SAVE, "take": gitfolder.TAKE, "new": gitfolder.NEW}[what].match(words)["where"], where)
        self.assertTrue(gitfolder.SAVE.match("save over the folder")["over"])
        self.assertFalse(gitfolder.SAVE.match("save as a folder for git")["over"])
        self.assertEqual(gitfolder.TAKE.match("take in the folder: mine")["whose"], "mine")


def yard(**more):
    """A small module: an area with a barrel that has a note, and a creature"""
    barrel = gff.Struct(9, TemplateResRef=gff.ResRef("barrel"), Tag=gff.CExoString("BARREL"), X=gff.Float(1.0), Y=gff.Float(1.0), Z=gff.Float(0.0))
    return {"yard.are": made(b"ARE ", Tag=gff.CExoString("YARD")), "yard.git": placed(barrel), "yard.gic": remarks("An old one"), "module.ifo": made(b"IFO ", Mod_Area_list=gff.List([gff.Struct(6, Area_Name=gff.ResRef("yard"))])),
            "repute.fac": factions("PC", "Hostile")} | more


def made(kind, **fields):
    return packed(gff.Struct(0xFFFFFFFF, **fields), kind)


def placed(*things):
    return made(b"GIT ", **{"Placeable List": gff.List(things)})


def remarks(*texts):
    return made(b"GIC ", **{"Placeable List": gff.List([gff.Struct(9, Comment=gff.CExoString(text)) for text in texts])})


def factions(*names):
    return made(b"FAC ", FactionList=gff.List([gff.Struct(n, FactionName=gff.CExoString(name), FactionParentID=gff.Dword(0xFFFFFFFF), FactionGlobal=gff.Word(0)) for n, name in enumerate(names)]))


def thing(tag, at):
    return gff.Struct(9, TemplateResRef=gff.ResRef(tag.lower()), Tag=gff.CExoString(tag), X=gff.Float(at), Y=gff.Float(1.0), Z=gff.Float(0.0))


class BothSides(unittest.TestCase):
    """What becomes of two versions of a whole module, without a folder and without a toolset"""
    def together(self, mine, theirs, whose=None, was=None):
        return bothsides.compared(yard() if was is None else was, mine, theirs, lambda name, clash: whose)

    def test_each_note_stays_with_its_thing(self):
        old = load_gff(yard()["yard.git"])[0]["Placeable List"][0]
        came = self.together(yard(**{"yard.git": placed(old, thing("CHEST", 4.0)), "yard.gic": remarks("An old one", "Mine: the key is with Bob")}),
                             yard(**{"yard.git": placed(thing("WELL", 6.0), old), "yard.gic": remarks("Hers: deep", "An old one, and empty")}))
        self.assertEqual((came.asks, came.gone, sorted(came.joined)), ([], [], ["yard.gic", "yard.git"]))
        tags = [str(one["Tag"]) for one in load_gff(came.new["yard.git"])[0]["Placeable List"]]
        said = [str(one["Comment"]) for one in load_gff(came.new["yard.gic"])[0]["Placeable List"]]
        self.assertEqual(dict(zip(tags, said)), {"BARREL": "An old one, and empty", "CHEST": "Mine: the key is with Bob", "WELL": "Hers: deep"})
        self.assertFalse(any("Comment" in one for one in load_gff(came.new["yard.git"])[0]["Placeable List"]))

    def test_a_comment_is_a_change_too(self):
        """Nobody who plays sees it, but somebody wrote it. If it counted for nothing, it would never come in, and the folder could never be saved again"""
        field = lambda text: {"Comments": gff.CExoString(text)}
        area = lambda name, text: {"yard.are": made(b"ARE ", Tag=gff.CExoString(name), **field(text))}
        came = self.together(yard(**area("GARDEN", "")), yard(**area("YARD", "The roof leaks")))
        self.assertEqual((came.asks, came.joined), ([], ["yard.are"]))
        after = load_gff(came.new["yard.are"])[0]
        self.assertEqual((str(after["Tag"]), str(after["Comments"])), ("GARDEN", "The roof leaks"))
        self.assertEqual([*self.together(yard(), yard(**area("YARD", "The roof leaks"))).new], ["yard.are"])

    def test_an_area_is_one_thing(self):
        """She has taken it away, and he has put something into it. One question, and its three files go or stay together"""
        without = {name: data for name, data in yard(**{"module.ifo": made(b"IFO ", Mod_Area_list=gff.List([]))}).items() if not name.startswith("yard")}
        his = yard(**{"yard.git": placed(thing("CHEST", 4.0))})
        for whose, gone in ((None, []), ("mine", []), ("theirs", ["yard.are", "yard.gic", "yard.git"])):
            came = self.together(his, without, whose)
            self.assertEqual(([name for name, _ in came.asks], sorted(came.gone)), (["yard.are"], gone), whose)
            after = {**his, **came.new}
            self.assertEqual([str(one["Area_Name"]) for one in load_gff(after["module.ifo"])[0]["Mod_Area_list"]], [] if gone else ["yard"], whose)
        came = self.together(yard(), without)
        self.assertEqual((came.asks, sorted(came.gone)), ([], ["yard.are", "yard.gic", "yard.git"]))
        came = self.together(without, his, "theirs")
        self.assertLessEqual({"yard.are", "yard.git", "yard.gic"}, came.new.keys())
        self.assertEqual(self.together(his, yard()), bothsides.Both({}, [], [], [], [], []))  # she did nothing, so nothing comes

    def test_two_factions_with_one_number_are_a_question(self):
        """In the game a faction is its number: one of two with the same would be lost without a word"""
        came = self.together(yard(**{"repute.fac": factions("PC", "Hostile", "Guards")}), yard(**{"repute.fac": factions("PC", "Hostile", "Thieves")}))
        self.assertEqual([(name, clash.what) for name, clash in came.asks], [("repute.fac", "all of it")])
        self.assertEqual(came.stays, ["repute.fac"])

    def test_two_scripts_and_a_file_that_nobody_can_take_apart(self):
        code = lambda *lines: "\r\n".join(lines).encode()
        old, his, hers = code("void main()", "{", "  int a = 1;", "", "  int b = 2;", "}"), code("void main()", "{", "  int a = 5;", "", "  int b = 2;", "}"), code("void main()", "{", "  int a = 1;", "", "  int b = 7;", "}")
        came = self.together({"a.nss": his, "x.2da": b"1"}, {"a.nss": hers, "x.2da": b"2"}, was={"a.nss": old, "x.2da": b"0"})
        self.assertIn(b"a = 5", came.new["a.nss"])
        self.assertIn(b"b = 7", came.new["a.nss"])
        self.assertEqual([(name, clash.what) for name, clash in came.asks], [("x.2da", "all of it")])


class Elsewhere(unittest.TestCase):
    """The folder of a repository lies anywhere. The user is asked for it, though it stands in the middle of a sentence"""
    def test_the_user_is_asked_for_a_folder_and_not_for_its_drive(self):
        import allowed
        import aurora_mcp
        far = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "our module"  # nobody has made it yet
        self.enterContext(mock.patch.object(allowed, "FILE", far.parent / "permissions.txt"))
        self.addCleanup(allowed.once.clear)
        for words, write in ((f'save as a folder for git into "{far}"', True), (f"take in the folder {far}", False), (f"make a module inn from the folder {far}", False)):
            self.assertEqual(aurora_mcp.outside_of("share_work", {"what": words}), [(str(far), write, True)], words)
        pack = far.parent / "bens.zip"
        pack.write_bytes(b"x")
        self.assertEqual(aurora_mcp.outside_of("share_work", {"what": f"take in {pack}: his for 1"}), [(str(pack), False, False)])
        for words in ("pack the harbor for Anna", "take in the folder", "save as a folder for git into inn", "I work on the harbor"):
            self.assertEqual(aurora_mcp.outside_of("share_work", {"what": words}), [], words)
        given = {"what": f'save as a folder for git into "{far}"'}
        said = lambda answer: SimpleNamespace(action="accept", data=SimpleNamespace(answer=answer))
        with self.assertRaises(allowed.NotAllowed) as refused:  # a program that can't ask
            aurora_mcp.allowed_now("share_work", given, None)
        self.assertIn(f"write {far}\n", str(refused.exception))
        with self.assertRaisesRegex(Exception, "did not allow"):
            aurora_mcp.allowed_now("share_work", given, said("No"))
        self.assertFalse(allowed.may(far, True))
        aurora_mcp.allowed_now("share_work", given, said("Always this folder"))
        self.assertIn(f"write {far}\n", allowed.FILE.read_text("utf-8"))
        self.assertTrue(allowed.may(far / "src" / "x.json", True))
        self.assertFalse(allowed.may(far.parent / "else.txt"))  # not all that lies beside it


class Folder(unittest.TestCase):
    """Two people have a copy of the same folder, each on their own computer, as git makes it"""
    world, setUp, at, begun, said, stronger = (vars(test_sharing.TwoPeople)[name] for name in ("world", "setUp", "at", "begun", "said", "stronger"))

    def share(self, module, what):
        return self.said(module, "share_work", what=what)

    @staticmethod
    def folder(module):
        return {path.relative_to(module.home / PLACE).as_posix(): path.read_bytes() for path in (module.home / PLACE).rglob("*") if path.is_file()}

    @staticmethod
    def lay(module, files):
        """What git does with the folder of somebody who fetches"""
        shutil.rmtree(module.home / PLACE, ignore_errors=True)
        for name, data in files.items():
            (module.home / PLACE / name).parent.mkdir(parents=True, exist_ok=True)
            (module.home / PLACE / name).write_bytes(data)

    def test_somebody_else_s_work_comes_with_the_folder(self):
        self.begun()
        with self.at("anna") as anna:
            said = self.share(anna, "save as a folder for git")
            self.assertRegex(said, r"Saved as \d+ files: .*on_paper")
            self.assertIn("no git repository yet", said)
            first = self.folder(anna)
            self.assertIn("src/areas/oldmill.git.json", first)
            self.assertIn("src/creatures/bob.utc.json", first)
            self.assertFalse([name for name in first if name.endswith((".ncs", ".ndb"))])
            self.assertTrue({"nasher.cfg", ".gitignore", ".gitattributes"} <= first.keys())
            self.assertIn("Nothing has changed since the last time", self.share(anna, "save as a folder for git"))
            self.stronger(anna, 99)
            said = self.share(anna, "save as a folder for git")
            self.assertIn("Changed: 1 (bob.utc.json)", said)
            second = self.folder(anna)
            self.assertEqual([name for name in second if first.get(name) != second[name]], ["src/creatures/bob.utc.json"])
            lines = [set(files["src/creatures/bob.utc.json"].decode().splitlines()) for files in (first, second)]
            self.assertEqual(len(lines[1] - lines[0]), 1)  # one value is one line for git
        with self.at("ben") as ben:
            self.lay(ben, first)
            self.assertIn("Nothing there is new", self.share(ben, "take in the folder"))
            self.said(ben, "make_person", who="Guard: an elf ranger who says 'Who goes there?'", area="Old Mill", x=22, y=20)
            self.lay(ben, second)
            said = self.share(ben, "take in the folder")
            self.assertIn("Changed: 1 (bob.utc)", said)
            self.assertEqual(int(load_gff(ben.files()["bob.utc"])[0]["HitPoints"]), 99)
            self.assertIn("guard.utc", ben.files())  # his own work is still there
            said = self.share(ben, "save as a folder for git")
            self.assertIn("guard.utc.json", said)

    def test_neither_loses_anything_unasked(self):
        self.begun()
        with self.at("anna") as anna:
            self.share(anna, "save as a folder for git")
            begun = self.folder(anna)
            self.stronger(anna, 99)
            self.share(anna, "save as a folder for git")
            hers = self.folder(anna)
        with self.at("ben") as ben:
            self.lay(ben, begun)
            self.share(ben, "take in the folder")
            self.stronger(ben, 11)
            self.lay(ben, hers)
            with self.assertRaisesRegex(Exception, "Somebody else has changed these .*bob.utc"):
                self.share(ben, "save as a folder for git")
            self.assertEqual(self.folder(ben), hers)
            with self.assertRaisesRegex(Exception, r"1\. Bob \(bob\.utc\), hit points: yours 11 \| theirs 99"):
                self.share(ben, "take in the folder")
            points = lambda: int(load_gff(ben.files()["bob.utc"])[0]["HitPoints"])
            self.assertEqual(points(), 11)
            self.assertIn("Yours stays", self.share(ben, "take in the folder: mine"))
            self.assertEqual((points(), self.folder(ben)), (11, hers))
            self.assertIn("Changed: 1 (bob.utc.json)", self.share(ben, "save as a folder for git"))  # it was decided
            self.stronger(ben, 12)
            self.lay(ben, hers)
            self.share(ben, "take in the folder: theirs for 1")
            self.assertEqual(points(), 99)

    def test_what_both_have_changed_comes_together_by_itself(self):
        self.begun()
        with self.at("anna") as anna:
            self.share(anna, "save as a folder for git")
            begun = self.folder(anna)
            self.stronger(anna, 99)
            self.said(anna, "make_person", who="Guard: an elf ranger who says 'Who goes there?'", area="Old Mill", x=22, y=20)
            self.share(anna, "save as a folder for git")
            hers = self.folder(anna)
        with self.at("ben") as ben:
            self.lay(ben, begun)
            self.share(ben, "take in the folder")
            fields, kind = load_gff(ben.files()["bob.utc"])
            fields["Tag"] = gff.CExoString("BOB_OF_THE_MILL")
            ben.take({"bob.utc": packed(fields, kind)})
            ben.save()
            self.said(ben, "make_person", who="Miller: an old man who says 'Flour?'", area="Old Mill", x=12, y=12)
            self.lay(ben, hers)
            said = self.share(ben, "take in the folder")
            self.assertRegex(said, r"both changes are in it: \d+ \(.*bob\.utc")
            files = ben.files()
            bob = load_gff(files["bob.utc"])[0]
            self.assertEqual((int(bob["HitPoints"]), str(bob["Tag"])), (99, "BOB_OF_THE_MILL"))
            self.assertLessEqual({"guard", "miller"}, {str(one["TemplateResRef"]) for one in load_gff(files["oldmill.git"])[0]["Creature List"]})
            self.assertLessEqual({"guard.utc", "miller.utc"}, files.keys())
            self.assertIn("Nothing there is new", self.share(ben, "take in the folder"))
            self.share(ben, "save as a folder for git")
            both = self.folder(ben)
        with self.at("anna") as anna:
            self.lay(anna, both)
            self.share(anna, "take in the folder")
            for name in ("bob.utc", "oldmill.git", "miller.utc", "module.ifo"):
                self.assertTrue(bothsides.alike(name, anna.files()[name], files[name]), name)

    def test_undo_doesn_t_take_back_the_work_of_others(self):
        """He takes hers in, and presses Undo. Then hers is new again. A save that wrote his old one over it would have thrown her work away without a word"""
        self.begun()
        with self.at("anna") as anna:
            self.share(anna, "save as a folder for git")
            begun = self.folder(anna)
            self.stronger(anna, 99)
            self.share(anna, "save as a folder for git")
            hers = self.folder(anna)
            self.stronger(anna, 120)
            self.share(anna, "save as a folder for git")
            later = self.folder(anna)
        with self.at("ben") as ben:
            self.lay(ben, begun)
            self.share(ben, "take in the folder")
            old = ben.files()["bob.utc"]
            for now in (hers, later):
                self.lay(ben, now)
                self.share(ben, "take in the folder")
            ben.take({"bob.utc": old})  # as Undo does it, twice
            ben.save()
            with self.assertRaisesRegex(Exception, "Somebody else has changed these .*bob.utc"):
                self.share(ben, "save as a folder for git")
            self.assertEqual(self.folder(ben), later)
            self.assertIn("Changed: 1 (bob.utc)", self.share(ben, "take in the folder"))
            self.assertEqual(int(load_gff(ben.files()["bob.utc"])[0]["HitPoints"]), 120)
        module = SimpleNamespace(notes={"new.utc": ["n", "f"], "bob.utc": ["b", "f"]}, was={"new.utc": b"new", "bob.utc": b"bob"})
        before = gitfolder.gone_back(gitfolder.Known("x", module.notes, module.was, {"new.utc": [["", None, ""]], "gone.utc": [[gitfolder.mark(b"gone"), ["g", "f"], gitfolder.mark(b"gone")]]}, {gitfolder.mark(b"gone"): b"gone"}), {"bob.utc": b"other", "gone.utc": b"gone"})
        self.assertEqual((before.files, before.was), ({"bob.utc": ["b", "f"], "gone.utc": ["g", "f"]}, {"bob.utc": b"bob", "gone.utc": b"gone"}))  # what came new and is gone again, and the other way round

    def test_what_is_only_saved_anew_is_no_change(self):
        """The toolset writes the same area in another way each time. git would show it as somebody's work"""
        self.begun()
        with self.at("anna") as anna:
            self.share(anna, "save as a folder for git")
            before, files = self.folder(anna), anna.files()
            fields, kind = load_gff(files["oldmill.are"])
            fields["Unused"] = gff.CExoString("")  # an empty field is like none
            anna.take({"oldmill.are": packed(fields, kind)})
            anna.save()
            self.assertNotEqual(anna.files()["oldmill.are"], files["oldmill.are"])
            self.assertIn("Nothing has changed since the last time", self.share(anna, "save as a folder for git"))
            self.assertEqual(self.folder(anna), before)

    def test_what_goes_and_what_is_broken(self):
        self.begun()
        with self.at("anna") as anna:
            self.said(anna, "make_script", name="words", code="void Say() { SpeakString(\"Hello\"); }\n")
            self.said(anna, "make_script", name="greet", code='#include "words"\nvoid main() { Say(); }\n')
            self.share(anna, "save as a folder for git")
            files = self.folder(anna)
            self.assertIn("src/scripts/greet.nss", files)
            self.lay(anna, files | {"src/scripts/words.nss": files["src/scripts/words.nss"].replace(b"Hello", b"Good day")})
            before = anna.files().get("greet.ncs")
            self.share(anna, "take in the folder")
            self.assertIn(b"Good day", anna.files()["words.nss"])
            self.assertNotEqual(anna.files().get("greet.ncs"), before)  # whoever takes the changed one in is compiled, too
            files = self.folder(anna)
            self.lay(anna, {name: data for name, data in files.items() if name != "src/scripts/greet.nss"})
            self.assertIn("Gone: 1 (greet.nss)", self.share(anna, "take in the folder"))
            self.assertFalse({"greet.nss", "greet.ncs"} & anna.files().keys())
            had = anna.files()
            self.lay(anna, self.folder(anna) | {"src/creatures/bob.utc.json": b'{\n<<<<<<< HEAD\n'})
            with self.assertRaisesRegex(Exception, r"bob.utc.json, line 2: git has left both ways"):
                self.share(anna, "take in the folder")
            self.assertEqual(anna.files(), had)

    def test_somebody_new_makes_the_module_out_of_the_folder(self):
        self.begun()
        with self.at("anna") as anna:
            self.share(anna, "save as a folder for git")
            files, hers = self.folder(anna), anna.files()
        with self.at("carl") as carl:
            self.lay(carl, files)
            said = self.share(carl, f"make a module mill from the folder {carl.home / PLACE}")
            self.assertIn('open_module("mill")', said)
            with self.assertRaisesRegex(Exception, "not written over"):
                self.share(carl, f"make a module mill from the folder {carl.home / PLACE}")
            made = gitfolder.modfile.read((carl.home / "modules" / "mill.mod").read_bytes()).files
        self.assertEqual(made.keys(), gitfolder.kept(hers).keys())
        for name in ("oldmill.git", "bob.utc", "module.ifo"):
            self.assertEqual(textform.text(made[name]), textform.text(hers[name]))

    @unittest.skipUnless(GIT, "needs git")
    def test_git_brings_two_changes_of_one_area_together(self):
        self.begun()
        with self.at("anna") as anna:
            data = anna.files()["oldmill.git"]
        def moved(name, by):
            root, kind = load_gff(data)
            root["Creature List"][0][name] = gff.Float(float(root["Creature List"][0][name]) + by)
            return textform.text(packed(root, kind))
        place = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, text in (("begun", textform.text(data)), ("hers", moved("XPosition", 1)), ("his", moved("ZPosition", 0.5))):
            (place / name).write_text(text, "utf-8", newline="\n")
        both = subprocess.run([GIT, "merge-file", "-p", "hers", "begun", "his"], cwd=place, capture_output=True, text=True, encoding="utf-8")
        one, was = load_gff(textform.back(both.stdout))[0]["Creature List"][0], load_gff(data)[0]["Creature List"][0]
        self.assertEqual((both.returncode, float(one["XPosition"]) - float(was["XPosition"])), (0, 1.0))


if __name__ == "__main__":
    unittest.main()
