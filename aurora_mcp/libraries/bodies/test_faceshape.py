"""Somebody's face with sliders: which there are, how somebody looks while one pulls at them, and that make_person makes just that head. With the made-up game, whose heads are boxes"""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import aurora_mcp
import facewords
import faceshape
import growths
import heads
import panels
import settings
import skins
import test_panels
import test_skins
from module_check import load_gff, read_module

ADA = "thing:hall/creature/0"


class Words(unittest.TestCase):
    def test_what_the_sliders_say_is_what_somebody_could_say(self):
        values = {name: 40 for name in facewords.MEASURES}
        found = heads.heard(faceshape.words_for(12, values), growths.SIZES, growths.wanted_color)
        self.assertEqual({*found}, {"face", "said"})  # no "nose" or "ears" of another head beside it
        self.assertEqual(found["face"].color, "12")
        self.assertEqual({*found["face"].form.split()}, {f"{name}=40" for name in values})
        self.assertEqual(faceshape.words_for(3, {"jaw": 70, "nose": -30.4, "nonsense": 5}), "face number 3, jaw width +70%, nose length -30%")


class Sliders(test_panels.Window):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.multiple(aurora_mcp, open_module=test_panels.OPEN, close_toolset=test_panels.CLOSE))  # a new hak opens the module once more, and that as for a user

    def ask(self, words):
        said = test_panels.reads(aurora_mcp.its_choices, words)
        self.assertNotIn("trouble", said, words)
        return said

    def look(self, start, values, key=ADA):
        said = test_panels.reads(aurora_mcp.its_look, f"slid:face/{json.dumps({'of': key, 'start': start, 'set': values})}")
        self.assertNotIn("trouble", said)
        return json.loads((Path(said["folder"]) / "scenes" / f"{said['scene']}.json").read_text("utf-8"))["things"][0]["model"]

    def test_somebody_has_them_and_a_wolf_has_none(self):
        test_panels.called("make_person", who="a wolf", area="Hall")
        self.assertEqual([test_panels.reads(aurora_mcp.its_settings, key)["slides"] for key in (ADA, "blueprint:ada.utc", "thing:hall/creature/1")],
                         [[{"name": "face", "title": "Shape the face"}]] * 2 + [[]])
        self.assertIn("has no face that can be set", test_panels.reads(aurora_mcp.its_choices, "sliders face of thing:hall/creature/1")["trouble"])
        its = self.ask(f"sliders face of {ADA}")
        self.assertEqual((its["who"], {row["name"] for row in its["rows"]}), ("Ada", {*facewords.MEASURES}))
        self.assertEqual([*dict.fromkeys(row["part"] for row in its["rows"])], [*faceshape.PARTS])
        for row in its["rows"]:
            self.assertTrue(row["least"] <= row["now"] <= row["most"], row)
        self.assertEqual(self.ask(f"sliders face of {ADA}"), its)  # whoever comes back finds the same person

    def test_what_is_seen_is_what_is_made(self):
        its, before = self.ask(f"sliders face of {ADA}"), self.sum()
        first, wide = self.look(its["start"], {}), self.look(its["start"], {"jaw": 100})
        self.assertNotEqual(first, wide)
        self.assertEqual(self.sum(), before)  # only looked at
        does = self.ask(f"slid face of {ADA} from {its['start']} " + json.dumps({"jaw": 100}))
        self.assertEqual(does, {"tool": "make_person", "given": {"who": f"face number {its['start']}, jaw width +100%", "name": "ada"}})
        said = test_panels.called(does["tool"], test_panels.by_hand("Ada: another face"), **does["given"])
        self.assertIn("jaw +100 %", said)
        ada = load_gff(read_module(self.file)["hall.git"])[0]["Creature List"][0]
        self.assertGreaterEqual(int(ada["Appearance_Head"]), 200)
        now = {row["name"]: row["now"] for row in self.ask(f"sliders face of {ADA}")["rows"]}
        self.assertEqual(now, {row["name"]: row["now"] for row in its["rows"]} | {"jaw": 100})
        self.assertEqual(self.ask(f"sliders face of {ADA}")["start"], its["start"])

    def test_a_slider_never_wakes_the_painter_and_making_it_does_once(self):
        """Each step of a slider painted a whole new face: twenty seconds on the graphics card, and thirty more pictures that nobody wanted"""
        its, painter = self.ask(f"sliders face of {ADA}"), test_skins.Painter()
        self.enterContext(mock.patch.object(skins.PAINTER, "extra", painter))
        self.enterContext(mock.patch.dict(settings.KNOWN, {"image help": (("ask", "on", "off"), "")}))
        self.enterContext(mock.patch.dict(os.environ, {"AURORA_IMAGE_HELP": "on"}))
        for much in (20, 40, 60):
            self.look(its["start"], {"jaw": much})
        self.assertEqual(painter.asked, [])
        plain, does = self.look(its["start"], {"jaw": 60}), self.ask(f"slid face of {ADA} from {its['start']} " + json.dumps({"jaw": 60}))
        test_panels.called(does["tool"], test_panels.by_hand("Ada: another face"), **does["given"])
        self.assertEqual(len(painter.asked), 1)
        self.assertNotEqual(self.look(its["start"], {"jaw": 60}), plain, "what was painted of just this face is seen from then on")
        self.assertEqual(len(painter.asked), 1)

    def test_a_look_is_still_there_while_the_next_one_is_made(self):
        """All looks had one name, so each new one took away the one before, and a page that was about to fetch it waited for ever. Of many steps only the last ones stay"""
        start = self.ask(f"sliders face of {ADA}")["start"]
        def scene(jaw):
            said = test_panels.reads(aurora_mcp.its_look, f"slid:face/{json.dumps({'of': ADA, 'start': start, 'set': {'jaw': jaw}})}")
            return Path(said["folder"]) / "scenes" / f"{said['scene']}.json"
        with mock.patch.object(panels, "FEW", 2):
            first, second = scene(10), scene(20)
            self.assertEqual((first.is_file(), second.is_file(), scene(10)), (True, True, first))  # whoever comes back finds the same one
            third = scene(30)
            self.assertEqual([one.is_file() for one in (first, second, third)], [True, False, True])

    def test_another_person_begins_anew(self):
        its = self.ask(f"sliders face of {ADA}")
        other = self.ask(f"sliders face of {ADA} from 77")
        self.assertEqual(other["start"], 77)
        self.assertGreater(sum(a["now"] != b["now"] for a, b in zip(its["rows"], other["rows"])), 15)
        test_panels.called("make_person", test_panels.by_hand("a face"), who="face number 77, jaw width +100%", name="ada")
        test_panels.called("make_person", test_panels.by_hand("a face"), who="face number 78", name="ada")  # nothing of the one before stays
        self.assertEqual([row["now"] for row in self.ask(f"sliders face of {ADA}")["rows"]], [row["now"] for row in self.ask(f"sliders face of {ADA} from 78")["rows"]])


if __name__ == "__main__":
    unittest.main()
