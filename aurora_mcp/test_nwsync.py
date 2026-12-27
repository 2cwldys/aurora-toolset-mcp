"""Tests of the folder from which NWSync takes a module's haks: its list, its packed files, and what is told about it. No server and no game takes part, so they say nothing about those two"""
import io
import json
import shutil
import struct
import tempfile
import unittest
from hashlib import sha1
from pathlib import Path
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files
import pyzstd
from nwn import compressedbuf
from nwn.nwsync import manifest

import hakbox
import nwsync
import release

HOME = base.HOME


def digest(data):
    return sha1(data).digest()


class List(unittest.TestCase):
    FILES = {"b_floor.2da": b"2DA V2.0", "a_same.tga": b"picture", "z_same.dds": b"picture", "a_same.dds": b"picture", "my_things.tlk": b"TLK V3.0"}

    def about(self, files=None):
        return {name: (digest(data), len(data)) for name, data in (files or self.FILES).items()}

    def test_byte_for_byte(self):
        """As the makers of the usual tools describe it: the files by SHA-1, and each further name of the same bytes with the place of the first"""
        table, picture, texts = (digest(self.FILES[name]) for name in ("b_floor.2da", "a_same.tga", "my_things.tlk"))
        entry = {table: (8, b"b_floor", 2017), picture: (7, b"a_same", 3), texts: (8, b"my_things", 2018)}
        order = sorted(entry)
        wanted = b"NSYM" + struct.pack("<3I", 3, 3, 2) + b"".join(struct.pack("<20sI16sH", one, *entry[one]) for one in order)
        wanted += b"".join(struct.pack("<I16sH", order.index(picture), *second) for second in ((b"a_same", 2033), (b"z_same", 2033)))
        self.assertEqual(nwsync.listed(self.about()), wanted)
        self.assertEqual(nwsync.listed(dict(reversed(self.about().items()))), wanted)  # the same files are the same list, in whatever order they came

    def test_another_reader_understands_it(self):
        read = manifest.read(io.BytesIO(nwsync.listed(self.about())))
        self.assertEqual({one.resref: (one.sha1, one.size) for one in read.entries}, self.about())
        self.assertEqual(nwsync.read_list(nwsync.listed(self.about())), self.about())

    def test_what_is_no_list(self):
        whole = nwsync.listed(self.about())
        nobody = whole[:-22] + struct.pack("<I16sH", 9, b"z_same", 2033)
        for text in (b"", b"NSYM", b"ERF V1.0" * 4, whole[:-1], whole + b"\0", whole[:4] + struct.pack("<I", 2) + whole[8:], nobody):
            with self.assertRaises(ValueError):
                nwsync.read_list(text)
        with self.assertRaisesRegex(ValueError, "up to 16 letters"):
            nwsync.listed(self.about({"a_name_that_is_too_long.tga": b"x"}))


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.notes, self.out = self.dir / "nwsync.json", self.dir / "inn"
        for folder in ("hak", "tlk"):
            shutil.rmtree(HOME / folder, ignore_errors=True)
            (HOME / folder).mkdir(parents=True)
        self.enterContext(mock.patch.object(hakbox, "ours", lambda path: path.stem.startswith("inn_")))
        self.hak("inn_top", {"floor.2da": b"2DA V2.0\r\n\r\n   A\r\n0 1\r\n", "empty.txt": b"", "wall.tga": b"wall" * 5000, "talk.nss": b"void main() {}"})
        self.hak("inn_low", {"floor.2da": b"2DA V2.0\r\n\r\n   A\r\n0 2\r\n", "roof.tga": b"wall" * 5000, "talk.ncs": b"NCS V1.0", "talk.ndb": b"NDB V1.0"})
        (HOME / "tlk" / "ceptext.tlk").write_bytes(b"TLK V3.0" + bytes(32))

    def hak(self, name, files):
        base.pack(HOME / "hak" / f"{name}.hak", b"HAK ", files)

    def more(self, files, without=""):
        """inn_top with these files besides"""
        kept = hakbox.contents(HOME / "hak" / "inn_top.hak")
        self.hak("inn_top", {name: data for name, data in {**kept, **files}.items() if name != without})

    def parcel(self, *haks, texts="ceptext"):
        path = self.dir / "inn_agent.mod"
        base.write_mod(path, {}, haks or ("inn_top", "inn_low"))
        out = release.Parcel(path)
        out.tlk = texts
        return out

    def files(self):
        return {path.relative_to(self.out).as_posix(): path.read_bytes() for path in self.out.rglob("*") if path.is_file()}

    def test_whoever_joins_gets_what_the_module_shows(self):
        made = nwsync.publish(self.parcel(), self.out, self.notes)
        there = self.files()
        listed = manifest.read(io.BytesIO(there[f"manifests/{there['latest'].decode()}"])).entries
        self.assertEqual(sha1(there[f"manifests/{made.hash}"]).hexdigest(), there["latest"].decode())
        got = {one.resref: compressedbuf.decompress(there[f"data/sha1/{one.repository_path}"]) for one in listed}
        self.assertEqual({one: digest(data) for one, data in got.items()}, {one.resref: one.sha1 for one in listed})
        self.assertIn(b"0 1", got["floor.2da"])  # the upper hak wins
        self.assertEqual({"empty.txt", "floor.2da", "roof.tga", "talk.ncs", "wall.tga", "ceptext.tlk"}, {*got})  # and no scripts to read
        self.assertEqual((got["wall.tga"], got["empty.txt"], made.files), (b"wall" * 5000, b"", len(got)))
        self.assertEqual(len([one for one in there if one.startswith("data/")]), len({*got.values()}))  # the same picture under two names lies there once
        about = json.loads(there[f"manifests/{made.hash}.json"])
        self.assertEqual((about["version"], about["sha1"], about["total_files"], about["total_bytes"], about["includes_module_contents"]), (3, made.hash, len(got), sum(map(len, got.values())), False))
        self.assertFalse([one for one in there if one.endswith(".partial")])

    def test_each_packed_file_says_how_large_it_is(self):
        """The usual tools unpack in one go and need it, see Moonglow's findings"""
        nwsync.publish(self.parcel(), self.out, self.notes)
        packed = next(data for data in self.files().values() if data[:4] == b"NSYC" and data[12:16] == struct.pack("<I", 20000))
        self.assertEqual(packed[:24], b"NSYC" + struct.pack("<5I", 3, 2, 20000, 1, 0))
        self.assertEqual(pyzstd.get_frame_info(packed[24:]).decompressed_size, 20000)

    def test_nothing_of_this_computer_is_in_it(self):
        nwsync.publish(self.parcel(), self.out, self.notes, "https://files.example.org/inn")
        for name, data in self.files().items():
            for word in (str(self.dir), str(HOME), HOME.as_posix(), "example.org"):
                self.assertNotIn(word.encode(), data, name)
        self.more({"readme.txt": b"see C:\\Users\\ann\\notes"})
        self.assertRegex(" ".join(nwsync.publish(self.parcel(), self.out, self.notes).known), r"Private words .*readme\.txt in inn_top\.hak: C:\\Users\\ann")

    def test_once_more(self):
        first = nwsync.publish(self.parcel(), self.out, self.notes)
        again = nwsync.publish(self.parcel(), self.out, self.notes)
        self.assertEqual((again.hash, again.fresh), (first.hash, 0))
        self.assertEqual(nwsync.behind(self.parcel(), self.out), [])
        self.more({"door.tga": b"door"})
        self.assertEqual(nwsync.behind(self.parcel(), self.out), ["door.tga"])
        later = nwsync.publish(self.parcel(), self.out, self.notes)
        self.assertEqual((later.fresh, later.hash == first.hash, nwsync.newest(self.out)), (1, False, later.hash))
        self.assertIn(f"manifests/{first.hash}", self.files())  # a server that runs already may still name it

    def test_a_missing_hak_stops_it(self):
        with self.assertRaisesRegex(ValueError, r"needs gone\.hak, away\.tlk, and that isn't on this computer.*Nothing was made"):
            nwsync.publish(self.parcel("inn_top", "gone", texts="away"), self.out, self.notes)
        self.assertFalse(self.out.exists() or self.notes.exists())

    def test_what_is_not_ours_stays(self):
        self.out.mkdir()
        (self.out / "latest").write_text("theirs")
        for doing in (nwsync.publish, nwsync.loose):
            with self.assertRaisesRegex(ValueError, "wasn't made by this tool"):
                doing(self.parcel(), self.out, self.notes)
        self.assertEqual(self.files(), {"latest": b"theirs"})

    def test_a_file_that_the_game_does_not_take(self):
        with mock.patch.object(nwsync, "OLD_MOST", 19000):
            self.assertRegex(" ".join(nwsync.publish(self.parcel(), self.out, self.notes).known), r"wall\.tga in inn_top\.hak has 0 MB\. Games before version 87")
        before = self.files()
        with mock.patch.object(nwsync, "MOST", 19000), self.assertRaisesRegex(ValueError, "Make it smaller"):
            nwsync.publish(self.parcel(), self.out, self.notes)
        self.assertEqual(self.files(), before)
        self.assertEqual(nwsync.publish(self.parcel(), self.out, self.notes).fresh, 0)  # the folder is still ours

    def test_damage_is_found_and_mended(self):
        made = nwsync.publish(self.parcel(), self.out, self.notes)
        self.assertEqual(nwsync.faults(self.out), [])
        table = self.out / nwsync.place_of(digest(b"2DA V2.0\r\n\r\n   A\r\n0 1\r\n"))
        for harm in (lambda: table.unlink(), lambda: table.write_bytes(b"<html>404"), lambda: table.write_bytes(table.read_bytes()[:-3]),
                     lambda: table.write_bytes(compressedbuf.compress(b"something else", nwsync.FILE))):
            harm()
            self.assertRegex(" ".join(nwsync.faults(self.out)), r"^floor\.2da is missing or damaged \(data/sha1/")
            self.assertEqual((nwsync.publish(self.parcel(), self.out, self.notes).fresh, nwsync.faults(self.out)), (1, []))
        listed = self.out / "manifests" / made.hash
        listed.write_bytes(listed.read_bytes()[:-1])
        self.assertRegex(nwsync.faults(self.out)[0], "it is damaged")
        listed.unlink()
        self.assertRegex(nwsync.faults(self.out)[0], "is missing")
        (self.out / "latest").write_text("<html>")
        self.assertRegex(nwsync.faults(self.out)[0], "latest")
        self.assertEqual((nwsync.publish(self.parcel(), self.out, self.notes).hash, nwsync.faults(self.out)), (made.hash, []))

    def test_single_files_for_the_folder_development(self):
        """Only of haks that were made here, and what an upper hak of somebody else covers isn't among them: in the module it doesn't show either"""
        self.hak("theirs", {"wall.tga": b"their wall"})
        parcel = self.parcel("theirs", "inn_top", "inn_low")
        inside = nwsync.loose(parcel, self.out, self.notes)
        self.assertEqual({*inside}, {"empty.txt", "floor.2da", "roof.tga", "talk.ncs"})
        self.assertEqual({*self.files()}, {*inside})
        (self.out / "of the user.txt").write_text("stays")
        self.more({"door.tga": b"door"}, without="empty.txt")
        self.assertEqual({*nwsync.loose(parcel, self.out, self.notes)}, {"door.tga", "floor.2da", "roof.tga", "talk.ncs"})
        self.assertEqual({*self.files()}, {"door.tga", "floor.2da", "roof.tga", "talk.ncs", "of the user.txt"})
        with self.assertRaisesRegex(ValueError, "None of the module's haks was made with this tool"):
            nwsync.loose(self.parcel("theirs"), self.dir / "other", self.notes)
        self.assertFalse((self.dir / "other").exists())


if __name__ == "__main__":
    unittest.main()
