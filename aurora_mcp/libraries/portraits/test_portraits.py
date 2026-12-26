"""Tests of portraits: how they are wished, painted, and given to a blueprint and to all who stand somewhere. In the small game that the tests make up"""
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from PIL import Image, ImageStat  # noqa: E402

import allowed  # noqa: E402
import aurora_mcp  # noqa: E402
import hakbox  # noqa: E402
import likeness  # noqa: E402
import paper  # noqa: E402
import scenes  # noqa: E402
import shelving  # noqa: E402
import sitting  # noqa: E402
import test_smallgame  # noqa: E402
from likeness import How  # noqa: E402
from module_check import load_gff  # noqa: E402


class Words(unittest.TestCase):
    def test_a_portrait_is_heard_in_the_sentence_about_somebody(self):
        for line, rest, how in (("an old smith with a white beard, with a portrait of his own", "an old smith with a white beard", ""), ("a queen in red, with her own portrait on dark blue", "a queen in red", "on dark blue"),
                                ("two guards in chainmail, each with their own portrait and a spear", "two guards in chainmail with a spear", ""), ("a cook with a portrait that shows his real face, in green", "a cook, in green", ""),
                                ("Old Bess: a barmaid who gets a painted portrait against a dark green wall, says 'Ahoy'", "Old Bess: a barmaid, says 'Ahoy'", "against a dark green wall"),
                                *((line, line, None) for line in ("a painter who paints portraits", "a guard in front of a portrait of the king", "a smith who has his own shop and a portrait of his wife", "a woman who looks sad"))):
            self.assertEqual(likeness.heard(line), (rest, how), line)

    def test_somebody_who_is_there_is_given_one(self):
        there = ["King Aldric", "Cook", "Old Bess"]
        for line, who in (("give the king a portrait of his own", ("King Aldric", "a portrait of his own")), ("Give Bess her own portrait on dark red", ("Old Bess", "her own portrait on dark red")),
                          ("make the cook a red scarf", None), ("give the baker a portrait of his own", None), ("a cook with a portrait of his own", None)):
            self.assertEqual(likeness.given_to(line, there), who, line)

    def test_how_it_shall_look(self):
        for words, how, unused in (("", How(), []), ("closer, without helmet, on dark red", How("face", back=(128, 0, 0), bare=("head",)), []), ("to the waist, looks to the right", How("half", -24.0), []),
                                   ("whole body from the front, without cloak and weapons", How("whole", 0.0, bare=("cloak", "right hand", "left hand")), []), ("in profile", How(side=72.0), []),
                                   ("head and shoulders", How(), []), ("a portrait of his face only, pale blue behind him", How("face", back=(110, 110, 255)), []), ("with a parrot", How(), ["parrot"])):
            self.assertEqual(likeness.how_of(words), (how, unused), words)
        self.assertEqual([likeness.color_in(words) for words in ("wine", "very dark blood red", "purple", "stone wall")], [(90, 31, 43), (32, 6, 6), (128, 0, 128), ()])

    def test_its_files_have_names_that_the_game_takes(self):
        pages = {letter: Image.new("RGB", (wide, wide * 25 // 16), "red") for letter, wide in likeness.SIZES.items()}
        for name, more in (("king_aldric", ""), ("a_guard_with_a_long_name", ""), ("king", "another look"), ("Zoë the 3rd", "")):
            files = likeness.files_of(likeness.code_of(name, more), pages)
            self.assertTrue(all(len(file[:-4]) <= 16 and file == file.lower() for file in files), files.keys())
        self.assertEqual(sorted((file[-5], *Image.open(io.BytesIO(data)).size) for file, data in files.items()), [("h", 256, 512), ("l", 128, 256), ("m", 64, 128), ("s", 32, 64), ("t", 16, 32)])
        self.assertNotEqual(likeness.code_of("a_guard_with_a_long_name"), likeness.code_of("a_guard_with_a_long_nose"))

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("portraits"), [])


class Given(unittest.TestCase):
    """The whole way, as an agent calls it"""
    def begun(self, first=False):
        self.enterContext(mock.patch.dict(os.environ))
        module = self.enterContext(paper.opened(test_smallgame.world(), looks_first=first))
        module.call("new_area", name="Royal Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
        return module

    def numbers(self):
        """{blueprint: number of its portrait}, [(blueprint, number) of all who stand somewhere]"""
        return {name[:-4]: int(load_gff(data)[0]["PortraitId"]) for name, data in aurora_mcp.own_files().items() if name.endswith(".utc")}, [(str(one["TemplateResRef"]).lower(), int(one["PortraitId"])) for one in self.people()]

    def people(self):
        return [one for name, data in aurora_mcp.own_files().items() if name.endswith(".git") for one in load_gff(data)[0].get("Creature List", ())]

    def in_hak(self, module):
        return {name: data for name, data in hakbox.contents(module.home / "hak" / "my_things.hak").items() if name.startswith("po_") or name == "portraits.2da"}

    def test_each_of_a_crowd_has_the_picture_of_their_own_look(self):
        module = self.begun()
        module.call("make_person", who="King Aldric, a king in full plate, with a portrait of his own on dark blue", area="Royal Hall", x=20, y=30)
        module.call("make_person", who="four servants", area="Royal Hall", next_to="King Aldric")
        king, before = self.numbers()[0]["king_aldric"], self.in_hak(module)
        self.assertEqual(sorted(before), sorted(["portraits.2da", *(f"po_king_aldric_{letter}.tga" for letter in "hlmst")]))
        said = module.call("portrait", of="everybody in Royal Hall")
        self.assertRegex(said[0], r"^King Aldric, .*portraits of their own look, also 5 placed copies\. Players see it when they talk to them\.")
        prints, stand = self.numbers()
        table = hakbox.read_table("portraits", ("my_things",))[0]
        self.assertEqual(prints["king_aldric"], king)  # still his row, painted anew
        self.assertIn(("king_aldric", king), stand)
        looks = {}
        for one in self.people():
            looks.setdefault(sitting.look_of(one), set()).add(int(one["PortraitId"]))
        self.assertTrue(all(len(numbers) == 1 for numbers in looks.values()) and len(set().union(*looks.values())) == len(looks), looks)
        for _, number in stand:
            self.assertIn(f"po_{table.rows[number][table.column('BaseResRef')]}h.tga", self.in_hak(module))

    def test_the_same_clothes_in_other_colors_are_another_look(self):
        """Of six villagers each wears the item of the first one, dyed anew where they stand. By its name alone all of them had one picture"""
        module = self.begun()
        module.call("make_person", who="six men", area="Royal Hall")
        there, files = self.people(), aurora_mcp.own_files()
        looks = [sitting.look_of(one, files) for one in there]
        self.assertEqual((len(there), len({look[:2] for look in looks}), len(set(looks))), (6, 6, 6))
        plain = {key: value for key, value in there[1].items() if key != "Equip_ItemList"} | {"Equip_ItemList": there[0]["Equip_ItemList"]}
        self.assertEqual(sitting.look_of(plain, files)[0], looks[1][0])  # the same face in other clothes
        self.assertNotEqual(sitting.look_of(plain, files), looks[1])
        self.assertEqual(sitting.look_of(load_gff(files["man.utc"])[0], files), looks[0])  # the first one looks like the blueprint

    def test_who_looks_different_later_is_painted_anew_in_the_same_way(self):
        module = self.begun()
        module.call("make_person", who="King Aldric, a king in full plate, with a portrait of his own on dark blue", area="Royal Hall", x=20, y=30)
        first, number = self.in_hak(module), self.numbers()
        module.call("make_person", who="says 'Welcome'", name="King Aldric")
        self.assertEqual(self.in_hak(module), first)  # nothing of him looks different
        module.call("make_person", who="in a robe", name="King Aldric")
        second = self.in_hak(module)
        self.assertEqual((self.numbers(), sorted(second)), (number, sorted(first)))
        self.assertNotEqual(second["po_king_aldric_h.tga"], first["po_king_aldric_h.tga"])
        self.assertGreater(ImageStat.Stat(Image.open(io.BytesIO(second["po_king_aldric_h.tga"])).crop((0, 0, 40, 400))).mean[2], 20)  # it is still on blue
        page = allowed.WORKSPACE / "mine.png"
        page.parent.mkdir(exist_ok=True)
        Image.new("RGB", (300, 300), "lime").save(page)
        self.assertIn("a portrait from your picture", module.call("portrait", of="King Aldric", picture=str(page))[0])
        module.call("make_person", who="in leather armor", name="King Aldric")
        self.assertEqual(Image.open(io.BytesIO(self.in_hak(module)["po_king_aldric_h.tga"])).convert("RGB").getpixel((100, 100)), (0, 255, 0))  # what the user gave is never painted over

    def test_it_is_shown_before_it_is_made(self):
        module = self.begun(first=True)
        module.call("make_person", who="King Aldric, a king in full plate", area="Royal Hall", x=20, y=30)
        module.yes()
        number, scene = self.numbers()[0]["king_aldric"], []
        with mock.patch.object(scenes.Stage, "together", lambda self, pieces, *given, wrapped=scenes.Stage.together, **more: scene.extend(pieces) or wrapped(self, pieces, *given, **more)):
            said = module.call("portrait", of="King Aldric")
        self.assertIn("NOTHING WAS MADE YET", str(said))
        self.assertEqual((self.numbers()[0]["king_aldric"], (module.home / "hak" / "my_things.hak").exists()), (number, False))
        module.yes()
        self.assertNotEqual(self.numbers()[0]["king_aldric"], number)
        self.assertIn("po_king_aldric_h.tga", self.in_hak(module))

    def test_a_name_that_nobody_has(self):
        module = self.begun()
        with self.assertRaisesRegex(Exception, r"Nobody has a blueprint in it yet: make_person makes somebody\. Nothing was changed\."):
            module.call("portrait", of="Bob")
        module.call("make_person", who="King Aldric, a king in full plate\na cook", area="Royal Hall", x=20, y=30)
        with self.assertRaisesRegex(Exception, r"Nobody of this module is called 'Bob'\. There are: Cook, King Aldric\. Nothing was changed\."):
            module.call("portrait", of="the cook and Bob")
        page = allowed.WORKSPACE / "mine.png"
        page.parent.mkdir(exist_ok=True)
        Image.new("RGB", (300, 300), "lime").save(page)
        with self.assertRaisesRegex(Exception, "One picture is for one of them, and these are 2: Cook, King Aldric"):
            module.call("portrait", of="everybody", picture=str(page))


if __name__ == "__main__":
    unittest.main()
