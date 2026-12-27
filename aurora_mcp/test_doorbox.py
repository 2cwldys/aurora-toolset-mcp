"""Tests of doorbox.py, which makes a door that the game opens out of parts and what moves: made-up boards in the small made-up game. How doors look is the matter of a library"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import doorbox  # noqa: E402
import glb  # noqa: E402
import hakbox  # noqa: E402
import modeltext  # noqa: E402
import moves  # noqa: E402
import moving  # noqa: E402
import test_smallgame  # noqa: E402
from doorbox import Fit, Wing  # noqa: E402
from module_check import load_gff  # noqa: E402
from PIL import Image  # noqa: E402

WOOD = glb.Material("wood", (1, 1, 1, 1), Image.new("RGBA", (16, 16), (120, 80, 40, 255)), False)


def board(name, left, right, high=2.9, front=-0.05, back=0.05, low=0.0):
    """A box as a glb.Part"""
    part = glb.Part(WOOD, [], [], [], [], name)
    for corners, normal in (([(left, front, low), (right, front, low), (right, front, high), (left, front, high)], (0.0, -1.0, 0.0)), ([(right, back, low), (left, back, low), (left, back, high), (right, back, high)], (0.0, 1.0, 0.0))):
        first = len(part.spots)
        part.spots, part.normals, part.laid = part.spots + corners, part.normals + [normal] * 4, part.laid + [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
        part.faces += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
    return part


def tables():
    return {"table": hakbox.Table(test_smallgame.table("Label StrRef ModelName BlockSight VisibleModel SoundAppType Name", "Wooden 1 keep_door 1 1 0 1")), "sounds": hakbox.Table(test_smallgame.table("Label Opened", "none ****", "medium_wood a"))}


class Doors(unittest.TestCase):
    def setUp(self):
        prints = test_smallgame.world().files
        self.enterContext(mock.patch.object(doorbox.modelbox, "blueprint", lambda kind, code, title, values, *more: {"kind": kind, "code": code, "title": title, **values, "more": more}))
        self.assertIn("nw_door_normal.utd", prints)

    def built(self, parts, wings, size=Fit(), **more):
        return doorbox.built("zz_door", "Test Door", parts, wings, size, **{**tables(), **more})

    def test_a_leaf_turns_to_whichever_side_it_is_opened(self):
        """And each moment where one movement ends is the one where the next begins: moving.checked read that already"""
        files, row, parts, bones, shown = self.built([board("frame", -1.05, -1.0), board("leaf", -1.0, 1.0)], [Wing("leaf", (-1.0, 0.0, 0.0), turn=(0, 0, -105))])
        self.assertEqual({*shown}, {"closed", "opening1", "opened1", "closing1", "opening2", "opened2", "closing2", "die", "dead"})
        end = lambda name: [p for part in moves.posed([part for part in parts if part.name == "leaf"], bones, shown[name], 0.0) for p in part.spots]
        self.assertLess(min(p[1] for p in end("opened1")), -1.5)
        self.assertGreater(max(p[1] for p in end("opened2")), 1.5)
        model = files["zz_door.mdl"].decode("ascii")
        self.assertIn("newanim trans zz_door", model)  # it shines blue in the doorway if it leads to another area
        table = hakbox.Table(files["genericdoors.2da"])
        self.assertEqual((row, str(table.rows[row][table.column("ModelName")]), str(table.rows[row][table.column("SoundAppType")])), (1, "zz_door", "1"))
        self.assertEqual(int(files["zz_door.utd"]["GenericType_New"]), row)

    def test_what_fades_away_is_gone_when_it_is_open(self):
        """A movement of one second ends at 1.0, and that is a moment and not the way forwards: this gave a veil that nobody saw while it was closed"""
        files, *_ = self.built([board("leaf", -1.0, 1.0)], [Wing("leaf", seen=0.0)])
        found = {name.split()[0]: text for name, text in ((one, one) for one in files["zz_door.mdl"].decode("ascii").split("newanim ")[1:])}
        seen = lambda name: [float(line.split()[1]) for line in found[name].split("alphakey", 1)[1].split("endlist")[0].strip().splitlines()]
        self.assertEqual((seen("closed")[0], seen("opened1")[0]), (1.0, 0.0))
        self.assertEqual((seen("opening1")[0], seen("opening1")[-1]), (1.0, 0.0))
        self.assertEqual((seen("closing2")[0], seen("closing2")[-1]), (0.0, 1.0))
        rows = {"open1": [(0.0, (1.0,)), (1.0, (0.0,))]}
        self.assertEqual(moving.values(rows, (1.0,), "opened1", "open1", 1.0, 1.0), [(0.0, (0.0,))])
        self.assertEqual(moving.values(rows, (1.0,), "opening1", "open1", 1, 1.0), rows["open1"])

    def test_nobody_walks_through_a_closed_door_and_everybody_through_an_open_one(self):
        """For a turning leaf, one that slides, and one that doesn't hang in the middle"""
        for wing, size in ((Wing("leaf", (-1.0, 0.0, 0.0), turn=(0, 0, -100)), Fit()), (Wing("leaf", slide=(0, 0, 3)), Fit()), (Wing("leaf", (-1.0, 0.0, 0.0), turn=(0, 0, -100)), Fit(x=0.5, y=0.2))):
            files, *_ = self.built([board("leaf", -1.0, 1.0)], [wing], size)
            map_ = files["zz_door.dwk"].decode("ascii")
            boxes = {}
            for text in map_.split("node trimesh ")[1:]:
                name = text.split()[0].rpartition("_")[2]
                rows = text.split("verts ")[1].split("faces ")[0].splitlines()[1:]
                boxes[name] = [tuple(map(float, row.split())) for row in rows if row.strip()]
            closed, opened = boxes["closed"], boxes["open1"]
            self.assertAlmostEqual((min(p[0] for p in closed) + max(p[0] for p in closed)) / 2, size.x, 2)
            self.assertAlmostEqual((min(p[1] for p in closed) + max(p[1] for p in closed)) / 2, size.y, 2)
            self.assertFalse([p for p in opened if abs(p[0] - size.x) < 0.7 and abs(p[1] - size.y) < 0.4], "it is in the way when it is open")
            for spot in ("closed_01", "closed_02", "open1_01", "open2_01"):
                self.assertIn(f"_DWK_dp_{spot}", map_)

    def test_how_large_a_doorway_is(self):
        """By the door that its tileset has for it: also one that is an arch, and one that doesn't hang in the middle"""
        self.assertEqual(doorbox.fits(0), Fit())
        square = test_smallgame.model("t_door", test_smallgame.mesh("leaf", test_smallgame.box(2.4, 0.2, 3.0), "keep_wood"))
        size = doorbox.measured(modeltext.read(square))
        self.assertEqual((size.wide, size.high, size.side, size.x, size.y), (2.4, 3.0, 3.0, 0.0, 0.0))
        aside = test_smallgame.model("t_door", test_smallgame.mesh("leaf", test_smallgame.box(2.4, 0.2, 3.0), "keep_wood", at=(0.4, 0.3, 0)))
        size = doorbox.measured(modeltext.read(aside))
        self.assertEqual((size.wide, size.x, size.y), (2.4, 0.4, 0.3))
        arch = test_smallgame.model("t_door", test_smallgame.mesh("leaf", test_smallgame.box(3.0, 0.2, 2.0), "keep_wood"), test_smallgame.mesh("top", test_smallgame.box(1.6, 0.2, 1.2, 2.0), "keep_wood"))
        size = doorbox.measured(modeltext.read(arch))
        self.assertEqual((size.wide, size.high, size.side), (3.0, 3.2, 2.0))
        with self.assertRaises(ValueError):
            doorbox.measured(modeltext.read(test_smallgame.model("t_door", test_smallgame.mesh("leaf", test_smallgame.box(0.2, 0.2, 3.0), "keep_wood"))))


if __name__ == "__main__":
    unittest.main()
