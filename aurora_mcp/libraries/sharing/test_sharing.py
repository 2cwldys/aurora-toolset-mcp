"""Tests of the library sharing: two people with a copy of the same module each, on computers of their own, who hand over what they made and take in what the other has made"""
import contextlib
import datetime
import functools
import html
import io
import json
import os
import re
import sys
import tempfile
import time
import types
import unittest
import zipfile
from pathlib import Path
from typing import NamedTuple
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import content  # noqa: E402
import crew  # noqa: E402
import dialogs  # noqa: E402
import exchange  # noqa: E402
import merging  # noqa: E402
import owntext  # noqa: E402
import paper  # noqa: E402
import rulebook  # noqa: E402
import settings  # noqa: E402
import sharing  # noqa: E402
import shelf  # noqa: E402
import shelving  # noqa: E402
import test_callings  # noqa: E402
import test_smallgame  # noqa: E402
import trips  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from nwn import gff  # noqa: E402

MODULE = "modules/on_paper.mod"
KEPT = "modules", "hak", "tlk", "data/together", "data/backups"  # what stays on a computer when its toolset is closed


class Words(unittest.TestCase):
    def test_since_when(self):
        now = time.mktime((2026, 12, 26, 15, 0, 0, 0, 0, -1))  # a Saturday
        day = lambda words: time.strftime("%Y-%m-%d %H:%M", time.localtime(sharing.moment(words, now)))
        for words, when in (("yesterday", "2026-12-25 00:00"), ("today", "2026-12-26 00:00"), ("Monday", "2026-12-21 00:00"), ("last saturday", "2026-12-19 00:00"), ("a week ago", "2026-12-19 15:00"),
                            ("2 hours ago", "2026-12-26 13:00"), ("14:30", "2026-12-26 14:30")):
            self.assertEqual(day(words), when, words)
        self.assertIsNone(sharing.moment("the flood", now))

    def test_what_is_to_be_done(self):
        for words, meant in (("take in bens.zip", ("bens.zip", "")), ("take in bens mill.zip: his for 1, mine for 2", ("bens mill.zip", "his for 1, mine for 2")), ("C:\\x\\bens.zip", ("C:\\x\\bens.zip", "")),
                             ("take in Ben's pack", ("Ben's pack", "")), ("pack the harbor for Anna", ()), ("everything", ()), ("hand over the inn", ())):
            self.assertEqual(sharing.taking(words), meant, words)

    def test_whose_pack_is_meant(self):
        """Hers for Ben is called .._for_ben.zip, and his for her .._for_anna.zip: "Ben's pack" is what Ben has made"""
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(sharing, "folder", lambda write=False: home))
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", home / "none"))
        for n, (name, by, to, what) in enumerate((("tale_all_for_anna", "Ben Miller", "Anna", "all of it"), ("tale_the_inn_for_anna", "Ben Miller", "Anna", "the inn"), ("tale_harbor_for_anna", "Cleo", "Anna", "the harbor"),
                                                  ("dans_mill", "", "", "the mill"), ("tale_all_for_ben", "Anna", "Ben", "all of it"), ("tale_all_for_dan", "Anna", "Dan", "all of it"))):
            with zipfile.ZipFile(home / f"{name}.zip", "w") as out:
                out.writestr("about.json", json.dumps({"format": exchange.FORMAT, "by": by, "for": to, "what": what}))
            os.utime(home / f"{name}.zip", (1_800_000_000 + n, 1_800_000_000 + n))
        (home / "holiday.zip").write_bytes(b"no pack")
        for me in ("Anna", ""):  # also of somebody who has never said her name
            with mock.patch.object(settings, "of", lambda name, me=me: me if name == "my name" else ""):
                for words, file in (("Ben's pack", "tale_the_inn_for_anna"), ("the pack from Ben", "tale_the_inn_for_anna"), ("the inn", "tale_the_inn_for_anna"), ("Cleo's harbor", "tale_harbor_for_anna"), ("the harbor from Cleo", "tale_harbor_for_anna"),
                                    ("Ben", "tale_the_inn_for_anna"), ("Dan's pack", "dans_mill"), ("tale_all_for_anna.zip", "tale_all_for_anna"), ("the file tale_all_for_ben", "tale_all_for_ben")):
                    self.assertEqual(sharing.found(words).stem, file, (me, words))
                for words in ("Eve's pack", "Ben's harbor"):
                    with self.assertRaisesRegex(Exception, "There is no pack .*, only .*tale_harbor_for_anna.zip by Cleo"):
                        sharing.found(words)
                self.assertEqual(sharing.found("holiday").stem, "holiday")  # whoever reads it says that it is no pack
        with mock.patch.object(settings, "of", lambda name: "Anna" if name == "my name" else ""):
            self.assertEqual([sharing.found(words).stem for words in ("the pack", "their newest work")], ["dans_mill"] * 2)

    def test_who_works_where_is_understood(self):
        works = lambda words: (hit := crew.WORKS.fullmatch(words)) and (hit["one"], bool(hit["anyway"]))
        for words, meant in (("I work on the harbor", ("the harbor", False)), ("I'm working on the inn and the mill", ("the inn and the mill", False)), ("I work on the harbor too", ("the harbor", True)),
                             ("work on the harbor together with Anna", ("the harbor", True)), ("pack the harbor for Anna", None), ("the workshop", None)):
            self.assertEqual(works(words), meant, words)
        done = lambda words: (hit := crew.DONE.fullmatch(words)) and (hit["one"] or hit["other"] or "all")
        for words, meant in (("the harbor is done", "the harbor"), ("I'm done with the harbor", "the harbor"), ("I am finished", "all"), ("everything since yesterday", None)):
            self.assertEqual(done(words), meant, words)
        self.assertTrue(crew.ASKED.fullmatch("who works where") and crew.ASKED.fullmatch("where does Anna work"))
        self.assertFalse(crew.ASKED.fullmatch("take in bens.zip"))
        today = datetime.date(2026, 12, 26)
        self.assertEqual([crew.spoken(day, today) for day in ("2026-12-26", "2026-12-25", "2026-12-22", "2026-11-01")], ["since today", "since yesterday", "since Tuesday", "since 2026-11-01"])
        self.assertEqual(crew.rows("Harbor: Anna, since 2026-12-25\nI was here\nInn: x <b>: Anna, since 2026-12-25\n"), {"Harbor": "2026-12-25", "Inn: x <b>": "2026-12-25"})

    def test_its_words_are_not_those_of_a_release_or_of_wolves(self):
        """These words open the library for a local agent, and tell it when a pack that was wished for is still missing"""
        sheet = shelf.SHELF["sharing"].sheet(shelf.SHELF["sharing"].tools[0])["aurora"]
        hears, waits = (lambda said: bool(re.search(sheet["words"], said, re.I))), (lambda said: bool(re.search(sheet["parts"][0][1], said, re.I)))
        for said, opens, pack in (("pack the harbor for Anna", True, True), ("Hand my part over to Bob, please", True, True), ("make a well next to the inn, then pack all of it for Anna", True, True),
                                  ("take in bens.zip and merge his changes", True, False), ("I work on the harbor", True, False), ("Anna and I work together with two friends on this", True, False),
                                  ("pack it for my players", False, False), ("Pack my module for the players of my server", False, False), ("share it with my players", False, False),
                                  ("a pack of wolves that waits for travelers", False, False), ("a knight with a sword in his hand who looks for his son", False, False), ("a tavern together with a stable", False, False)):
            with self.subTest(said):
                self.assertEqual((hears(said), waits(said)), (opens, pack))

    def test_whose_it_shall_be(self):
        asked = ["Bob (somebody), hit points", "Old Mill (area), chest at 3, 5, where it stands", "mill_go (script), line 4, text"]
        mine, theirs = merging.MINE, merging.THEIRS
        for words, whose in (("theirs for 1 and 3, mine for the rest", [theirs, mine, theirs]), ("2 theirs, 1 mine", [mine, theirs, None]), ("theirs", [theirs] * 3), ("everything mine", [mine] * 3),
                             ("theirs for the chest", [None, theirs, None]), ("the script: hers, the rest: mine", [mine, mine, theirs]), ("theirs for 1-2", [theirs, theirs, None]), ("", [None] * 3)):
            self.assertEqual(sharing.choices(words, asked), whose, words)
        for words in ("theirs for 4", "the red one", "theirs for the dragon"):
            with self.assertRaises(ValueError):
                sharing.choices(words, asked)


BACKUP = "data/backups/on_paper_20261201_120000.mod"  # the very first one always stays, see copies.too_many


def files_of(module):
    return {name: data for name, data in module.files().items() if not name.endswith(".itp")}


@functools.cache
def two_of_them():
    """(the module that both began with, my own work on it, the pack that Ben has made of his): he has a yard, a guard in the mill, and another greeting for the miller. I have a guard and a greeting, too"""
    small = test_smallgame.world()
    with paper.opened(small) as module:
        module.call("new_area", name="Old Mill", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
        module.call("make_person", who="Bob: an old miller who says 'Good day.'", area="Old Mill", x=20, y=20)
        module.close()
        begun, saved = files_of(module), module.module.read_bytes()
    with paper.opened(small._replace(module=begun, beside={BACKUP: saved})) as ben:
        ben.call("new_area", name="Yard", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
        ben.call("make_person", who="Guard: an elf ranger who says 'Who goes there?'", area="Old Mill", x=22, y=20)
        ben.call("write_conversation", name="bob", lines=[{"text": "Welcome to the mill!", "replies": ["Goodbye."]}], speaker="Bob")
        with mock.patch.object(settings, "of", lambda name: "Ben" if name == "my name" else ""), mock.patch.object(exchange, "time", types.SimpleNamespace(strftime=lambda form: "2026-12-24", time=time.time)):
            ben.call("share_work", what="pack everything for Anna")
        pack = next((ben.home / "workspace" / "together").glob("*.zip")).read_bytes()
    with paper.opened(small._replace(module=begun)) as mine:
        mine.call("make_person", who="Guard: a dwarf fighter who says 'Halt!'", area="Old Mill", x=18, y=20)
        mine.call("write_conversation", name="bob", lines=[{"text": "Good morning, traveler.", "replies": ["Goodbye."]}], speaker="Bob")
        return saved, files_of(mine), pack


def world():
    """The small game with a mill on which I have worked, and Ben's pack in the workspace. He began with the same module"""
    saved, mine, pack = two_of_them()
    return test_smallgame.world()._replace(module=mine, beside={"workspace/together/bens_mill.zip": pack, BACKUP: saved})


def differing(key, one, other):
    return [] if exchange.mark_of(key, one) == exchange.mark_of(key, other) else [key, *(whole.differences(one, other) if one[4:8] == b"V3.2" else ())]


class Pack(NamedTuple):
    """A file on its way from one to the other"""
    name: str
    data: bytes
    beside: str


class TwoPeople(unittest.TestCase):
    world = staticmethod(test_smallgame.world)

    def setUp(self):
        self.computers = {}  # {who: {place: bytes}}

    @contextlib.contextmanager
    def at(self, who, **more):
        """The computer of one of them, as it was left, or with a copy of the module that both begin with"""
        mine = self.computers.setdefault(who, {name: data for name, data in self.computers.get("begun", {}).items() if name == MODULE or name == BACKUP})
        with paper.opened(self.world(), **more) as module:
            for name, data in mine.items():
                (module.home / name).parent.mkdir(parents=True, exist_ok=True)
                (module.home / name).write_bytes(data)
            if mine:
                module.open()
            yield module
            module.close()
            mine.clear()
            mine.update({path.relative_to(module.home).as_posix(): path.read_bytes() for name in KEPT for path in (module.home / name).rglob("*") if path.is_file()})

    def begun(self):
        """The module that both begin with"""
        with self.at("begun") as module:
            self.said(module, "new_area", name="Old Mill", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            self.said(module, "make_person", who="Bob: an old miller who says 'Good day.'", area="Old Mill", x=20, y=20)
        self.computers["begun"][BACKUP] = self.computers["begun"][MODULE]

    def said(self, module, tool, **given):
        return "\n".join(part for part in module.call(tool, **given) if isinstance(part, str))

    @staticmethod
    def stronger(module, points):
        fields, kind = load_gff(module.files()["bob.utc"])
        fields["HitPoints"] = gff.Short(points)
        module.take({"bob.utc": packed(fields, kind)})
        module.save()

    def carried(self, module):
        """The newest pack of a computer goes to the others, as by mail"""
        pack = max((module.home / "workspace" / "together").glob("*.zip"), key=lambda one: one.stat().st_mtime)
        return Pack(pack.name, pack.read_bytes(), pack.with_suffix(".html").read_text("utf-8"))

    def taken(self, module, pack, choose=""):
        """Takes in a file that the user has put there"""
        (place := module.home / "workspace" / "together").mkdir(parents=True, exist_ok=True)
        (place / pack.name).write_bytes(pack.data)
        return self.said(module, "share_work", what=f"take in {pack.name}{': ' * bool(choose)}{choose}")

    def whole(self, who):
        with self.at(who) as module:
            return {key: data for key, data in sharing.state().items.items() if not key.endswith(".ncs")}, module.files()

    def test_both_work_at_once_and_have_the_same_afterwards(self):
        """Anna builds a harbor with people and makes the miller older, Ben makes a yard and moves things. Both call somebody a guard, both add a throne of their own to the same table"""
        self.begun()
        with self.at("anna") as anna:
            self.said(anna, "new_area", name="Harbor", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            self.said(anna, "make_person", who="Guard: a dwarf fighter who says 'Halt!'", area="Harbor", x=20, y=20)
            told = self.said(anna, "share_work", what="pack everything for Ben")
            self.assertIn("Harbor", told)
            hers = self.carried(anna)
        with self.at("ben") as ben:
            self.said(ben, "new_area", name="Yard", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            self.said(ben, "make_person", who="Guard: an elf ranger who says 'Who goes there?'", area="Old Mill", x=22, y=20)
            self.said(ben, "share_work", what="pack everything")
            his = self.carried(ben)
            told = self.taken(ben, hers)
            self.assertRegex(told, r"New: .*Harbor \(area\)")
            self.assertIn("Both of you made something called guard", told)
            self.assertNotIn("BOTH CHANGED", told)
        with self.at("anna") as anna:
            told = self.taken(anna, his)
            self.assertIn("Old Mill", told)
        (one, files), (other, _) = self.whole("anna"), self.whole("ben")
        self.assertEqual({*one}, {*other})
        self.assertEqual([difference for key in one for difference in differing(key, one[key], other[key])], [])
        self.assertEqual({sharing.parcel.title(data) for name, data in files.items() if name.endswith(".are")}, {"Old Mill", "Harbor", "Yard"})
        people = {name: load_gff(data)[0] for name, data in files.items() if name.endswith(".utc")}
        self.assertEqual(len(people), 3)
        words = {name: [line.text for line in dialogs.said_in(files[f"{str(one_['Conversation']).lower()}.dlg"])] for name, one_ in people.items()}
        self.assertEqual(sorted(sum(words.values(), [])), ["Good day.", "Halt!", "Who goes there?"])
        with self.at("anna") as anna:  # once more, and nothing is left to do
            self.assertIn("Nothing to do", self.taken(anna, his))

    def test_rules_of_both_with_their_texts(self):
        """Both make a feat: each takes the same rows of the same tables, and the same numbers in a .tlk of the same name"""
        self.world = test_callings.world
        with self.at("begun") as module:
            pass
        packs = {}
        for who, what in (("anna", "Fire Breath: a feat, once per day a cone of fire, 4d6 fire damage"), ("ben", "Frost Breath: a feat, twice per day a cone of cold, 3d6 cold damage")):
            with self.at(who) as module:
                self.said(module, "make_rule", what=what)
                self.said(module, "share_work", what="pack everything")
                packs[who] = self.carried(module)
        with self.at("anna") as anna:
            told = self.taken(anna, packs["ben"])
            self.assertIn("Both of you added to feat", told)
            shelf_, texts = rulebook.Shelf([*anna.haks()]), content.in_module(anna.check)[1]
            table = shelf_.table("feat")
            names = [owntext.text(texts, int(row[table.column("FEAT")])) for row in table.rows if (row[table.column("FEAT")] or "").isdigit() and int(row[table.column("FEAT")]) >= owntext.FIRST]
            self.assertEqual(sorted(names), ["Fire Breath", "Frost Breath"])
            self.assertEqual(rulebook.broken(shelf_, "feat"), [])
        with self.at("ben") as ben:
            self.taken(ben, packs["anna"])
        (one, _), (other, _) = self.whole("anna"), self.whole("ben")
        self.assertEqual({*one}, {*other})
        self.assertEqual([difference for key in one for difference in differing(key, one[key], other[key])], [])

    def test_it_is_shown_first_with_both_sides(self):
        self.begun()
        with self.at("ben") as ben:
            self.stronger(ben, 40)
            self.enterContext(mock.patch.object(settings, "FILE", ben.home / "settings.txt"))
            self.said(ben, "prefer", what="my name", choice="Ben")
            self.said(ben, "share_work", what="pack everything")
            his = self.carried(ben)
        with self.at("anna", looks_first=True) as anna:
            self.stronger(anna, 20)
            before = anna.files()
            told = self.taken(anna, his)
            self.assertIn("NOTHING WAS MADE YET", told)
            self.assertIn("1. BOTH CHANGED Bob (somebody), ", told)
            self.assertEqual(anna.files(), before)
            page = next(one for one in anna.on_page() if one["title"] == "What Ben did")
            self.assertEqual([part["by"] for part in page["read"][:2]][1], "Ben")
            self.said(anna, "share_work", what="take in Ben's pack")
            self.said(anna, "share_work", what=f"take in {his.name}: theirs for 1")
            self.assertEqual(len(base.aurora_mcp.open_wish().steps), 1)  # each takes the place of the one before, whatever the pack is called
            anna.yes()
            self.assertNotEqual(anna.files()["bob.utc"], before["bob.utc"])
            self.assertTrue([*(anna.home / "data" / "backups").glob("*.mod")])  # a copy before

    def test_a_part_for_somebody(self):
        self.begun()
        with self.at("anna") as anna:
            told = self.said(anna, "share_work", what="pack the mill for Ben")
            self.assertIn("take in", told)
            pack = self.carried(anna)
            self.assertIn("_for_ben.", pack.name)
            self.assertIn("Old Mill", html.unescape(pack.beside))
            self.assertEqual({key for key in exchange.read(io.BytesIO(pack.data)).items if key[-4:] in (".are", ".utc", ".dlg")}, {"oldmill.are", "bob.utc", "bob.dlg"})
            with self.assertRaisesRegex(Exception, "nothing called"):
                self.said(anna, "share_work", what="pack the dungeon")
            with self.assertRaisesRegex(Exception, "Nothing in the module is different"):
                self.said(anna, "share_work", what="pack all since the last pack")
            self.said(anna, "new_area", name="Yard", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            for stem, part, way in (("oldmill", "Door List", gff.Struct(8, Tag=gff.CExoString("OUT"), LinkedTo=gff.CExoString("WP_YARD"), X=gff.Float(5), Y=gff.Float(9))), ("yard", "WaypointList", gff.Struct(5, Tag=gff.CExoString("WP_YARD")))):
                fields, kind = load_gff(anna.files()[f"{stem}.git"])
                anna.take({f"{stem}.git": packed(gff.Struct(fields.struct_id, **{**fields, part: gff.List([way])}), kind)})
            anna.save()
            self.assertIn("they lead nowhere until those are there too: from Old Mill to Yard\n", self.said(anna, "share_work", what="pack the mill for Ben"))
            self.assertNotIn("lead nowhere", self.said(anna, "share_work", what="pack everything for Ben"))

    def test_who_works_where(self):
        """Anna says that she works in the mill, and Ben is told so before he builds there: when he opens the module, in what is shown, and when it is made at once"""
        self.begun()
        shared = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(allowed, "once", {(str(allowed.real(shared)), write) for write in (True, False)}))

        def of(who):
            crew.known.clear()
            paper.MAY.append(allowed.real(shared))  # the one folder besides that of the module that the user has named
            return mock.patch.object(settings, "of", lambda name, had=settings.of: {"my name": who, "shared folder": str(shared)}.get(name, "") or had(name))
        with self.at("anna") as anna:
            with self.assertRaisesRegex(Exception, "no shared folder yet"):
                self.said(anna, "share_work", what="I work on the mill")
            with of("Anna"):
                self.assertIn("Anna works on Old Mill", self.said(anna, "share_work", what="I work on the mill and the swamp"))
                self.assertNotIn("Tell the user", self.said(anna, "make_person", who="Ann: a human commoner", area="Old Mill", x=20, y=22))  # it is her own
                self.assertIn("the folder you share", self.said(anna, "share_work", what="pack the mill"))
        self.assertEqual((shared / crew.PLACE / "Anna.txt").read_text("utf-8").splitlines(), [f"{area}: Anna, since {datetime.date.today()}" for area in ("Old Mill", "swamp")])
        with self.at("ben") as ben, of("Ben"):
            self.assertIn("Old Mill: Anna, since today", crew.opened())
            told = [self.said(ben, "make_person", who=f"{name}: a human commoner", area="Old Mill", x=22, y=y) for name, y in (("Tom", 20), ("Tim", 22))]
            self.assertEqual([text.count("Tell the user: Anna works on Old Mill") for text in told], [1, 0])  # once is enough
            self.assertIn("Anna works on swamp", self.said(ben, "new_area", name="Swamp", tileset="tkeep", width=5, height=5, rooms="an empty chamber"))  # it was only planned
            self.assertEqual((crew.shown()["me"], crew.shown()["there"], sorted(crew.shown()["works"])), ("Ben", True, [["Old Mill", "Anna", "since today", False], ["swamp", "Anna", "since today", False]]))  # what the page shows
            self.assertIn("somebody works there already", self.said(ben, "share_work", what="I work on the mill"))
            self.assertFalse((shared / crew.PLACE / "Ben.txt").exists())
            self.assertIn("Ben works on Old Mill", self.said(ben, "share_work", what="I work on the mill too"))
            told = self.said(ben, "share_work", what="who works where")
            self.assertTrue("Old Mill: Anna" in told and "Old Mill: Ben" in told, told)
            self.assertNotIn("Tell the user", self.said(ben, "share_work", what=f"take in {next(shared.glob('*.zip')).name}"))  # it is what she did there
            self.assertIn("done with Old Mill", self.said(ben, "share_work", what="the mill is done"))
        with self.at("ben", looks_first=True) as ben, of("Ben"):
            self.assertIn("Tell the user: Anna works on Old Mill", self.said(ben, "make_person", who="Jim: a human commoner", area="Old Mill", x=24, y=20))
            self.assertIn("Anna works on Old Mill", str(ben.on_page()))
        with of("Ben"), mock.patch.object(crew, "quickly", lambda do: None):  # the drive is off
            self.assertEqual(crew.taken({"oldmill": "Old Mill"}, "place"), [])
            self.assertEqual((crew.shown()["there"], crew.shown()["works"]), (False, []))
            with self.assertRaisesRegex(Exception, "isn't there now"):
                crew.said("I work on the mill")

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("sharing"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, once docs/SPEED.md has them: trips.py write"""
        self.assertEqual(trips.too_many("sharing"), [])


if __name__ == "__main__":
    unittest.main()
