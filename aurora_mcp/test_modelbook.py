"""Tests of modelbook.py: how a model of the game is told in pieces, which ones come near a wish, and that they are measured once"""
import shutil
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import glb  # noqa: E402
import modelbook  # noqa: E402
from shelf import bench  # noqa: E402

SIX = ((0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7))


def node(name, above, *boxes, picture="oak", more=""):
    """A mesh of boxes (low, high), as text of a model"""
    spots = [f"{x} {y} {z}" for low, high in boxes for z in (low[2], high[2]) for x, y in ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1]))]
    faces = [f"{' '.join(str(c + 8 * n) for c in face)} 1 0 1 2 0" for n in range(len(boxes)) for face in SIX]
    return "\n".join([f"node trimesh {name}", f" parent {above}", f" bitmap {picture}", *([more] if more else []), f" verts {len(spots)}", *spots, " tverts 3", "0 0 0", "1 0 0", "0 1 0", f" faces {len(faces)}", *faces, "endnode"])


def model(name, *nodes, moves=""):
    return "\n".join([f"newmodel {name}", f"setsupermodel {name} NULL", "classification Character", "setanimationscale 1", f"beginmodelgeom {name}", f"node dummy {name}", " parent NULL", "endnode", *nodes, f"endmodelgeom {name}", moves, f"donemodel {name}", ""]).encode()


CHEST = model("box1", node("Box12", "box1", ((-0.5, -0.3, 0), (0.5, 0.3, 0.4))), node("Mesh06", "Box12", ((-0.5, -0.3, 0.4), (0.5, 0.3, 0.6)), more=" orientation 0 0 0 0"), node("Mesh07", "Mesh06", ((-0.1, -0.35, 0.4), (0.1, -0.3, 0.5))),
              node("Shade", "box1", ((-2, -2, 0), (2, 2, 0.01)), picture="plc_trans"),
              moves="newanim open box1\n length 1\n transtime 0.2\n animroot box1\n node trimesh Mesh06\n  parent Box12\n  orientation 1 0 0 1.4\n endnode\ndoneanim open box1")
LEGS = [((x, y, 0), (x + 0.1, y + 0.1, 0.7)) for x in (-0.5, 0.4) for y in (-0.3, 0.2)]
TABLE = model("tab1", node("Top", "tab1", ((-0.5, -0.3, 0.7), (0.5, 0.3, 0.8))), *(node(f"Leg{n}", "tab1", leg) for n, leg in enumerate(LEGS)))
FIGURE = model("fig1", node("Head", "fig1", ((-0.1, -0.1, 1.6), (0.1, 0.1, 1.9)), picture="rock"), node("rforearm", "fig1", ((0.3, -0.1, 1), (0.4, 0.1, 1.3)), picture="rock"), node("Object01", "fig1", ((-0.3, -0.2, 0), (0.3, 0.2, 1.6)), picture="rock"))
SWORD = {f"wswls_{part}_011.mdl": model(f"wswls_{part}_011", node("Box01", f"wswls_{part}_011", box, picture="steel")) for part, box in
         (("b", ((-0.02, -0.2, -0.02), (0.02, 0, 0.02))), ("m", ((-0.02, 0, -0.15), (0.02, 0.05, 0.15))), ("t", ((-0.01, 0.05, -0.03), (0.01, 0.9, 0.03))))}
FILES = {"box1.mdl": CHEST, "tab1.mdl": TABLE, "fig1.mdl": FIGURE, **SWORD}
PALETTE = {"placeable": [("Drow Chest", "drowbox", "tab1"), ("Chest", "plain_chest", "box1"), ("Table, Long", "longtab", "tab1"), ("Statue", "man_of_stone", "fig1"), ("Ghost", "ghost", "none")], "item": [("Longsword", "nw_wswls001", "")]}
MODELS = {code: model for _, code, model in PALETTE["placeable"]}


def files(name, haks=()):
    if name not in FILES:
        raise ValueError(f"{name} isn't there")
    return FILES[name], "the game"


class Books(base.WithToolset):
    def setUp(self):
        super().setUp()
        self.addCleanup(shutil.rmtree, allowed.WORKSPACE / "data", True)
        modelbook.pieces.cache_clear()
        self.addCleanup(modelbook.pieces.cache_clear)
        rows = lambda kind, own, haks: [{"path": ["Things", name], "resref": code, "tab": "Standard"} for name, code, _ in PALETTE[kind]]
        swords = tuple(name[:-4] for name in SWORD)
        for one in (mock.patch.object(bench, "data", allowed.WORKSPACE / "data"), mock.patch.object(modelbook, "found_file", files), mock.patch.object(modelbook, "book", modelbook.Book()), mock.patch.object(modelbook.palette, "rows", rows),
                    mock.patch.object(modelbook, "models_of", lambda kind, code, own, haks: (MODELS[code],) if kind == "placeable" else swords)):
            one.__enter__()
            self.addCleanup(one.__exit__, None, None, None)

    def names(self, *models):
        return [row[0] for row in modelbook.whole(models)["pieces"]]

    def test_a_model_is_told_in_pieces_by_words(self):
        self.assertEqual(self.names("box1"), ["body", "lid"])  # what turns when it opens is the lid, with all that is on it, and the shadow is nothing
        self.assertEqual(modelbook.measured("box1")["size"], [1.0, 0.65, 0.6])
        self.assertEqual(self.names("tab1"), ["body", "posts"])
        self.assertEqual(modelbook.measured("tab1")["pieces"][1][1:5], [4, [-0.5, -0.3, 0], [0.5, 0.3, 0.7], [0.1, 0.1, 0.7]])  # four, and how thick each is
        self.assertEqual(self.names("fig1"), ["body", "head", "right forearm"])
        self.assertEqual(self.names(*(name[:-4] for name in SWORD)), ["handle", "guard", "blade"])
        self.assertIsNone(modelbook.measured("none"))

    def test_a_wish_finds_what_comes_near(self):
        near = lambda wish: [like.code for like in modelbook.closest(wish)]
        self.assertEqual(near("a black iron chest with an X lattice on its lid"), ["plain_chest", "drowbox"])
        self.assertEqual(near("an old drow chest"), ["drowbox", "plain_chest"])
        self.assertEqual(near("two tables")[0], "longtab")
        self.assertEqual(near("a curved sword with a guard like wings"), ["nw_wswls001"])
        self.assertEqual(near("a teapot"), [])
        self.assertEqual(near("a ghost"), [])  # nothing of it is seen
        self.assertIn("lid 1 x 0.65 x 0.2, z 0.4 to 0.6, top", modelbook.told(modelbook.closest("chest")[0]))

    def test_the_parts_have_the_names_of_the_pieces_and_nothing_is_lost(self):
        parts = modelbook.parts("tab1")
        self.assertEqual({p.name for p in parts}, {"body", "posts"})
        self.assertEqual(sum(len(p.faces) for p in parts), modelbook.measured("tab1")["triangles"])
        self.assertEqual(modelbook.page(modelbook.closest("chest"), side=80).size, (160, 96))

    def test_small_pieces_go_to_the_body_and_not_away(self):
        """A wolf without its paws: what is too small to be told alone was added to a copy"""
        many = model("many1", node("Trunk", "many1", ((-1, -1, 0), (1, 1, 2))), *(node(f"Knob{n}", "many1", ((n / 5, 1, n / 9), (n / 5 + 0.05 + n / 40, 1.1 + n / 60, 0.1 + n / 7))) for n in range(14)))
        with mock.patch.dict(FILES, {"many1.mdl": many}):
            self.assertEqual(sum(len(p.faces) for p in modelbook.parts("many1")), 15 * 12)
            self.assertLessEqual(len({p.name for p in modelbook.parts("many1")}), modelbook.MOST + 1)

    def test_a_creature_stands_as_in_the_game(self):
        """Its leg hangs from a bone that the resting movement turns to the ground, and it looks to the front as everything else"""
        bones = [modelbook.moves.Bone("root", None, (0, 0, 0), (0, 0, 0, 1))]
        bones.append(leg := modelbook.moves.Bone("leg", bones[0], (0, 0, 1), (0, 0, 0, 1)))
        leg.picture, leg.spots, leg.laid, leg.faces, leg.weights = "rock", [(0, 0, 1), (0, 1, 1), (0.1, 1, 1)], [(0, 0)] * 3, [(0, 1, 2)], [{"leg": 1.0}] * 3
        rest = modelbook.moves.Move("cpause1", 1.0, 0.25, {"leg": [(0.0, (-0.7071068, 0, 0, 0.7071068))]}, {}, [])
        with mock.patch.object(modelbook.modelbox, "game", lambda: {"c_beast.mdl": b""}), mock.patch.object(modelbook.skeletons, "skeleton", lambda name: (bones, name, 1.0)), \
                mock.patch.object(modelbook.skeletons, "game", lambda: {}), mock.patch.object(modelbook.moves, "of_donor", lambda *_: {"cpause1": rest}):
            (_, _, [face], picture), = modelbook.standing("c_beast")
            self.assertEqual([[round(v, 2) + 0 for v in spot] for spot, _ in face], [[0, 0, 1], [0, 0, 0], [-0.1, 0, 0]])
            self.assertEqual((picture, modelbook.standing("box1")), ("rock", []))

    def test_each_is_measured_once(self):
        modelbook.told(modelbook.closest("chest")[0])
        self.assertTrue((bench.data / "modelbook.json").is_file())
        modelbook.pieces.cache_clear()
        with mock.patch.object(modelbook, "book", modelbook.Book()), mock.patch.object(modelbook, "pieces", side_effect=AssertionError("measured again")):
            self.assertEqual(modelbook.measured("box1")["size"], [1.0, 0.65, 0.6])

    def test_the_nearest_creature(self):
        """The last noun decides, not how it is: a black terror is no bear. More words of the wish win over what a library says for one of them"""
        looks = {n: (label, "") for n, label in enumerate(("Bear_Black", "Dog_Dire_Wolf", "Dog_Wolf", "Golem_Bone", "Golem_Iron", "Golem_Stone", "Spider_Giant", "Giant_Hill", "Invisible_Dragon_10"))}
        first = lambda wish, builds=None: next((label for _, label, _ in modelbook.creature(wish, looks, builds)), None)
        self.assertEqual([first(wish) for wish in ("Frost Wolf", "a dire wolf", "Giant Spiders", "Fire Giant", "Giant Scorpion", "Black Terror", "Dragon")], ["Dog_Wolf", "Dog_Dire_Wolf", "Spider_Giant", "Giant_Hill", None, None, None])
        self.assertEqual([first(wish, {"golem": "Golem_Stone"}) for wish in ("Crystal Golem", "Iron Golem")], ["Golem_Stone", "Golem_Iron"])

    def test_what_a_wish_is_about(self):
        for wish, head in (("a black iron chest with a lattice", "black iron chest"), ("bent black iron lamp post with a crystal", "black iron lamp post"), ("make me a throne", "throne"), ("Statue of a Wolf", "statue")):
            self.assertEqual(modelbook.head_of(wish), head)

    def test_how_much_two_things_look_alike(self):
        def thing(*boxes):
            out = []
            for low, high in boxes:
                spots = [(x, y, z) for z in (low[2], high[2]) for x, y in ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1]))]
                out.append(glb.Part(None, spots, [], [], [*SIX]))
            return out
        chest = thing(((-0.65, -0.4, 0), (0.65, 0.4, 0.6)), ((-0.6, -0.25, 0.6), (0.6, 0.25, 1)))
        self.assertEqual(modelbook.likeness(chest, chest), (1.0, 1.0))
        box, slab, tall, spiked = thing(((-0.5, -0.3, 0), (0.5, 0.3, 0.7))), thing(((-1, -1, 0), (1, 1, 0.12))), thing(((-0.1, -0.1, 0), (0.1, 0.1, 2.5))), [*chest, *thing(((-0.1, -0.1, 1), (0.1, 0.1, 1.5)))]
        self.assertGreater(modelbook.likeness(box, chest)[0], 0.7)
        self.assertGreater(modelbook.likeness(spiked, chest)[0], 0.7)
        self.assertLess(modelbook.likeness(slab, chest)[0], 0.2)
        post = lambda *more: thing(((-0.1, -0.1, 0), (0.1, 0.1, 2.5)), *more)
        self.assertGreater(modelbook.likeness(post(((-0.1, -1, 2.3), (0.1, 0, 2.5))), post())[0], 0.25)  # with an arm to the front
        self.assertLess(modelbook.likeness(tall, chest)[0], 0.3)
        self.assertEqual(modelbook.likeness(slab, chest)[1], 1.54)

    def test_a_shoulder_as_large_as_a_door_is_asked_about(self):
        """Three of the game say what is usual, less say nothing. It is a question, and the piece stays as it is"""
        sizes = {f"pmh0_shor{n:03}": {"size": [0.2 + n / 100, 0.2, 0.3]} for n in range(1, 9)} | {"pmh0_neck001": {"size": [0.1, 0.1, 0.1]}}
        part = lambda wide: glb.Part(None, [(0, 0, 0), (wide, 0.2, 0.3)], [], [], [])
        with mock.patch.object(modelbook, "measured", sizes.get), mock.patch.object(modelbook.modelbox, "game", lambda: {f"{name}.mdl": b"" for name in sizes}):
            self.assertEqual(modelbook.worn("shor")[0], (0.22, 0.25, 0.27))
            self.assertEqual(modelbook.unlike({"shor": part(0.3), "neck": part(3)}), [])
            self.assertIn("shor is 0.90 m wide, the game's are 0.22 to 0.27. Wanted?", modelbook.unlike({"shor": part(0.9)})[0])

    def test_a_sword_as_long_as_a_house_is_asked_about(self):
        """The three parts of the game's swords together say what is usual. A kind that the game has no model of says nothing"""
        part = lambda long: [glb.Part(None, [(0, 0, 0), (0.1, 0.05, long)], [], [], [])]
        with mock.patch.object(modelbook.modelbox, "game", lambda: dict(FILES)):
            self.assertEqual([round(v, 2) for v in modelbook.held("wswls")], [1.1, 1.1])
            self.assertEqual((modelbook.too_long("wswls", "longsword", part(1.4)), modelbook.too_long("wspsc", "scythe", part(9))), ([], []))
            self.assertIn("it is 3.00 m long, and the game's own (longsword) are 1.10 to 1.10. Wanted?", modelbook.too_long("wswls", "longsword", part(3))[0])

    def test_the_walls_of_a_tileset(self):
        """A shelf before the wall and a beam above it are no walls, and a bridge between two grounds is no usual tile"""
        tile = lambda *boxes: model("t", *(node(f"b{n}", "t", box) for n, box in enumerate(boxes)))
        wall, shelf, beam, floor = ((3, -5, 0), (4, 5, 3)), ((2.5, -1, 0), (3, 1, 5)), ((2, -5, 3), (3, 5, 4)), ((-5, -5, -0.1), (5, 5, 0))
        half = [("room", 0), ("wall", 0), ("wall", 0), ("room", 0)]
        rooms = types.SimpleNamespace(tiles={0: half, 1: half, 2: [("room", 0)] * 4}, edges={1: ["bridge", "", "", ""]}, models={0: "half", 1: "bridge", 2: "plain"}, haks=(), interior=True)
        with mock.patch.dict(FILES, {"half.mdl": tile(wall, shelf, beam, floor)}):
            self.assertEqual(modelbook.walls(rooms), {"triangles": 48, "height": 3, "thick": 1})
            rooms.interior = False
            self.assertEqual(modelbook.walls(rooms), {"triangles": 48, "height": 0, "thick": 0})
        rooms.tiles = {2: [("room", 0)] * 4}
        self.assertIsNone(modelbook.walls(rooms))

    def test_a_broken_book_is_begun_anew(self):
        bench.data.mkdir(parents=True, exist_ok=True)
        (bench.data / "modelbook.json").write_text("{", "utf-8")
        self.assertEqual(modelbook.measured("tab1")["triangles"], 60)


if __name__ == "__main__":
    unittest.main()
