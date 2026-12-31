"""Models made ready for the game: what a text says stands in the compiled file, too, and that file is as the game's own are"""
import collections
import math
import random
import struct
import unittest
from unittest import mock

import aurora_mcp
import footprint
import hakbox
import hakfile
import modelbox
import modelpack
import modeltext
import paper
import tablebook
import test_haklist
import test_smallgame
import toolset
from modelpack import NotYet, packed

GAME = modelbox.game()
QUAD = """  verts 4
    0 0 0
    1 0 0
    1 1 0
    0 1 0
  tverts 4
    0 0 0
    1 0 0
    1 1 0
    0 1 0
  faces 2
    0 1 2 1 0 1 2 3
    0 2 3 1 0 2 3 3
"""


def text(name, nodes, moves="", over="NULL", kind="character", top=""):
    return (f"{top}newmodel {name}\nsetsupermodel {name} {over}\nclassification {kind}\nsetanimationscale 1\nbeginmodelgeom {name}\nnode dummy {name}\n  parent NULL\nendnode\n{nodes}endmodelgeom {name}\n{moves}donemodel {name}\n").encode()


def node(kind, name, parent, words):
    return f"node {kind} {name}\n  parent {parent}\n{words}endnode\n"


def cube(size=1, group=0):
    """Eight corners, each side with a group of its own, so with hard edges"""
    spots = [(x, y, z) for z in (0, size) for y in (0, size) for x in (0, size)]
    sides = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    faces = [tri for n, (a, b, c, d) in enumerate(sides) for tri in ((a, b, c, group or 1 << n), (a, c, d, group or 1 << n))]
    return (f"  verts 8\n" + "".join(f"    {x} {y} {z}\n" for x, y, z in spots) + "  tverts 1\n    0 0 0\n  faces 12\n" + "".join(f"    {a} {b} {c} {g} 0 0 0 0\n" for a, b, c, g in faces))


class Look:
    """What stands in a compiled model, taken from the file itself"""
    def __init__(self, data):
        self.data, self.raw = data, 12 + struct.unpack_from("<I", data, 4)[0]

    def get(self, form, at):
        return struct.unpack_from("<" + form, self.data, 12 + at)

    def one(self, at):
        return self.get("I", at)[0]

    def text(self, at, size):
        return self.data[12 + at:12 + at + size].split(b"\0")[0].decode("latin1").lower()

    def nodes(self, root=None):
        out, waiting = {}, [self.one(72) if root is None else root]
        while waiting:
            at = waiting.pop()
            out[self.text(at + 32, 32)] = at
            waiting += [self.one(self.one(at + 72) + 4 * n) for n in reversed(range(self.one(at + 76)))]
        return out

    def moves(self):
        return {self.text(at + 8, 64): at for at in (self.one(self.one(120) + 4 * n) for n in range(self.one(124)))}

    def mesh(self, at):
        """(corners, normals, faces) of the part there"""
        at += 112
        many = self.get("H", at + 448)[0]
        lump = lambda where: [struct.unpack_from("<3f", self.data, self.raw + self.one(where) + 12 * n) for n in range(many)]
        return lump(at + 444), lump(at + 468), [self.get("4fI3h3H", self.one(at + 8) + 32 * n) for n in range(self.one(at + 12))]


class Packing(unittest.TestCase):
    def ready(self, *args, find=lambda name: None, **more):
        return modelpack.ready(text(*args, **more), find)

    def test_what_the_text_says_stands_in_the_file(self):
        moves = ("newanim sway mill\n  length 2\n  transtime 0.25\n  animroot mill\n  event 1 hit\n  event 0.5 snd_footstep\n  node dummy mill\n    parent NULL\n  endnode\n"
                 "  node trimesh wheel\n    parent mill\n    orientationkey 2\n      0 0 0 1 0\n      2 0 0 1 1.5\n    positionkey 1\n      0 1 2 3\n  endnode\ndoneanim sway mill\n")
        data = self.ready("mill", node("trimesh", "wheel", "mill", "  position 1 2 3\n  orientation 0 0 1 0.5\n  bitmap wood01\n  diffuse 1 0.5 0.25\n  alpha 0.5\n  selfillumcolor 0.1 0.2 0.3\n  transparencyhint 2\n  shadow 0\n" + QUAD)
                          + node("dummy", "hand", "wheel", "  position 0 0 1\n") + node("light", "glow", "mill", "  position 0 0 2\n  color 1 0.5 0\n  radius 5\n  multiplier 2\n  lightpriority 3\n  fadinglight 0\n")
                          + node("emitter", "smoke", "mill", "  update Fountain\n  render Normal\n  blend Lighten\n  texture fxpa_smoke\n  xgrid 4\n  ygrid 2\n  birthrate 12\n  colorstart 1 1 0\n  inherit 1\n  affectedbywind true\n  chunkname NULL\n")
                          + node("reference", "flame", "mill", "  refmodel fx_flame01\n  reattachable 1\n"), moves, kind="door")
        self.assertTrue(modelpack.is_ready(data))
        back = modeltext.from_binary(data)
        self.assertEqual((back.name, back.kind, [(one.kind, one.name, one.parent) for one in back.nodes]), ("mill", "door", [("dummy", "mill", None), ("light", "glow", "mill"), ("emitter", "smoke", "mill"),
                         ("reference", "flame", "mill"), ("trimesh", "wheel", "mill"), ("dummy", "hand", "wheel")]), "what has no shape comes first")
        wheel, glow, smoke, flame = (back.node(name) for name in ("wheel", "glow", "smoke", "flame"))
        near = lambda values, *wanted: [self.assertAlmostEqual(float(a), b, 5) for a, b in zip(values, wanted, strict=True)]
        near(wheel.values["position"], 1, 2, 3)
        near(wheel.values["orientation"], 0, 0, 1, 0.5)
        near(wheel.values["alpha"], 0.5)
        near(wheel.values["selfillumcolor"], 0.1, 0.2, 0.3)
        near(wheel.values["diffuse"], 1, 0.5, 0.25)
        self.assertEqual((wheel.values["bitmap"], wheel.values["transparencyhint"], wheel.values["shadow"], wheel.values["render"]), (["wood01"], [2], [0], [1]))
        self.assertEqual((wheel.tables["verts"], [row[7] for row in wheel.tables["faces"]]), ([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [3, 3]))
        near([*glow.values["color"], *glow.values["radius"], *glow.values["multiplier"]], 1, 0.5, 0, 5, 2)
        self.assertEqual((glow.values["lightpriority"], glow.values["fadinglight"]), ([3], [0]))
        self.assertEqual([smoke.values[word] for word in ("update", "blend", "texture", "xgrid", "inherit", "affectedbywind", "splat")], [["Fountain"], ["Lighten"], ["fxpa_smoke"], [4], [1], [1], [0]])
        near(smoke.values["birthrate"], 12)
        self.assertNotIn("chunkname", smoke.values)
        self.assertEqual((flame.values["refmodel"], flame.values["reattachable"]), (["fx_flame01"], [1]))
        sway, = back.moves
        self.assertEqual((sway.name, sway.length, sway.blend, sway.root, sway.events), ("sway", 2, 0.25, "mill", [(0.5, "snd_footstep"), (1, "hit")]))
        near(sway.nodes[1].tables["orientationkey"][1], 2, 0, 0, 1, 1.5)
        near(sway.nodes[1].tables["positionkey"][0], 0, 1, 2, 3)

    def test_it_begins_with_the_mark_of_a_model_that_is_ready(self):
        self.assertEqual(Look(self.ready("mill", node("trimesh", "w", "mill", "  bitmap a\n" + QUAD))).get("2I", 0), (4, 0))

    def test_each_corner_gets_its_light_and_each_face_its_neighbours(self):
        """What the game would have to work out each time"""
        look = Look(self.ready("box", node("trimesh", "hard", "box", "  bitmap a\n" + cube(2)) + node("trimesh", "round", "box", "  bitmap a\n" + cube(2, 1))))
        spots, normals, faces = look.mesh(at := look.nodes()["hard"])
        self.assertEqual((len(spots), len(faces)), (24, 12), "at a hard edge each side has corners of its own")
        self.assertEqual({tuple(map(round, one)) for one in normals}, {(0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0)})
        for x, y, z, far, ground, *near, a, b, c in faces:
            self.assertAlmostEqual(sum(p * q for p, q in zip((x, y, z), spots[b])), -far, 5)
            self.assertEqual(len({*near} - {-1}), 3, "in a closed box each edge has another face")
            for other, edge in zip(near, ((a, b), (b, c), (c, a))):
                self.assertLessEqual({spots[one] for one in edge}, {spots[one] for one in faces[other][8:]})
        self.assertEqual([*map(round, look.get("6f", at + 132))], [0, 0, 0, 2, 2, 2])
        self.assertAlmostEqual(look.get("f", at + 156)[0], math.sqrt(3), 5)
        self.assertAlmostEqual(look.get("f", at + 112 + 504)[0], 24, 4)
        spots, normals, _ = look.mesh(look.nodes()["round"])
        self.assertEqual(len(spots), 8)
        self.assertTrue(all(math.isclose(math.hypot(*one), 1, abs_tol=1e-5) and min(map(abs, one)) > 0.2 for one in normals))

    def test_a_leaf_with_two_sides_has_light_on_both(self):
        front = QUAD.replace("faces 2\n", "faces 4\n").rstrip("\n") + "\n"
        bent = front.replace("    1 1 0\n", "    1 1 0.004\n", 1)
        for name, words in (("each face has its back", front + "    2 1 0 1 2 1 0 3\n    3 2 0 1 3 2 0 3\n"), ("the back is cut along the other line, so what is left is a hair's breadth", bent + "    3 1 0 1 3 1 0 3\n    3 2 1 1 3 2 1 3\n")):
            with self.subTest(name):
                look = Look(self.ready("leaf", node("trimesh", "leaves", "leaf", "  bitmap a\n" + words)))
                spots, lit, faces = look.mesh(look.nodes()["leaves"])
                for face in faces:
                    for corner in face[8:]:
                        self.assertGreater(sum(a * b for a, b in zip(lit[corner], face[:3])), 0.99, "each side has the light of its own side")

    def test_who_walks_goes_over_corners_that_both_faces_have(self):
        data = self.ready("floor", node("aabb", "walk", "floor", "  bitmap a\n" + cube(4)))
        look, back = Look(data), modeltext.from_binary(data)
        at = look.nodes()["walk"]
        self.assertEqual((look.one(at + 108), look.one(at + 220)), (545, 0), "it isn't drawn")
        self.assertEqual(len(back.node("walk").tables["verts"]), 8)
        tree, waiting, leaves = look.one(at + 112 + 512), [], []
        waiting.append(tree)
        while waiting:
            *box, left, right, face, plane = look.get("6f2IiI", waiting.pop())
            if face >= 0:
                leaves.append(face)
                self.assertEqual((left, right, plane), (0, 0, 0))
            else:
                self.assertIn(plane, (1, 2, 4, 8, 16, 32))
                waiting += [left, right]
        self.assertEqual(sorted(leaves), [*range(12)])

    def test_a_skin_counts_its_bones_in_the_order_of_the_tree(self):
        """And each part has as its number the place in the text. The game's own have it so where the two differ"""
        bones = (node("dummy", "late", "hip", "  position 0 0 1\n") + node("skin", "coat", "man", "  bitmap a\n" + QUAD + "  weights 4\n    hip 1\n    hip 0.25 late 0.75\n    late 2 hip 2\n    side 1\n"))
        data = self.ready("man", node("dummy", "hip", "man", "  position 0 0 2\n") + node("dummy", "side", "man", "  position 3 0 0\n  orientation 0 0 1 1.5707963\n") + bones)
        look = Look(data)
        nodes = look.nodes()
        self.assertEqual([*nodes], ["man", "hip", "late", "side", "coat"])
        self.assertEqual([look.one(at + 28) for at in nodes.values()], [0, 1, 3, 2, 4])
        coat = nodes["coat"] + 112
        self.assertEqual(look.get("5h", look.one(coat + 532)), (-1, 0, 1, 2, -1))
        self.assertEqual(look.get("17h", coat + 576)[:4], (1, 2, 3, 0))
        places = [look.get("3f", look.one(coat + 552) + 12 * n) for n in range(5)]
        self.assertEqual([tuple(round(v, 4) + 0 for v in one) for one in places], [(0, 0, 0), (0, 0, -2), (0, 0, -3), (0, 3, 0), (0, 0, 0)])
        weights = modeltext.from_binary(data).node("coat").tables["weights"]
        self.assertEqual([{str(a): round(b, 4) for a, b in zip(row[::2], row[1::2])} for row in weights], [{"hip": 1}, {"late": 0.75, "hip": 0.25}, {"late": 0.5, "hip": 0.5}, {"side": 1}])

    def test_a_part_has_the_number_that_it_has_in_the_model_whose_movements_it_takes(self):
        files = {"wolf.mdl": text("wolf", node("dummy", "body", "wolf", "") + node("dummy", "tail", "body", "") + node("dummy", "head", "body", ""))}
        own = text("hound", node("dummy", "body", "hound", "") + node("dummy", "head", "body", "") + node("dummy", "collar", "head", "") + node("dummy", "bell", "collar", ""), over="wolf")
        for name in ("text", "compiled"):
            with self.subTest(name):
                look = Look(modelpack.ready(own, files.get))
                self.assertEqual([look.one(at + 28) for at in look.nodes().values()], [0, 1, 3, 0xFFFFFFFF, 4 + 1 + 4], "what hangs from a part that the wolf lacks keeps its place behind all of the wolf's")
                self.assertEqual(look.one(76), 4 + 5 + 1)
            files["wolf.mdl"] = modelpack.ready(files["wolf.mdl"])
        with self.assertRaisesRegex(NotYet, "it moves as wolf does, and that model was not found"):
            modelpack.ready(own)

    def test_water_keeps_its_waves(self):
        """In the text the corners stand in the movement once more, or only in the part that lies still"""
        still = node("animmesh", "pond", "lake", "  bitmap water\n" + QUAD)
        waves = "    sampleperiod 0.5\n    animverts 8\n" + "".join(f"      {x} {y} {z}\n" for z in (1, 2) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1)))
        for shape in ("", QUAD):
            moves = f"newanim wave lake\n  length 1\n  transtime 0\n  animroot lake\n  node dummy lake\n    parent NULL\n  endnode\n  node animmesh pond\n    parent lake\n{shape}{waves}  endnode\ndoneanim wave lake\n"
            pond = modeltext.from_binary(self.ready("lake", still, moves)).moves[0].nodes[1]
            self.assertEqual([*pond.values["sampleperiod"]], [0.5])
            self.assertEqual([row[2] for row in pond.tables["animverts"]], [1] * 4 + [2] * 4)

    def test_what_has_no_known_place_stays_text(self):
        """Nothing is left out in silence: the game reads the text as well"""
        many = "".join(node("dummy", f"b{n}", "man", "") for n in range(18))
        rows = "  verts 18\n" + "".join(f"    {n} {n % 2} 0\n" for n in range(18)) + "  faces 16\n" + "".join(f"    {n} {n + 1} {n + 2} 1 0 0 0 0\n" for n in range(16)) + "  weights 18\n" + "".join(f"    b{n} 1\n" for n in range(18))
        for nodes, words in ((node("trimesh", "wall", "man", "  bitmap a\n  renderhint NormalAndSpecMapped\n" + QUAD), "wall says renderhint, and nobody knows"), (node("dummy", "a" * 32, "man", ""), "longer than the 31 letters"),
                             (node("dummy", "arm", "nobody", ""), "arm hangs from nobody, which isn't there"), (node("dummy", "a", "b", "") + node("dummy", "b", "a", ""), "in a circle"),
                             (many + node("skin", "coat", "man", "  bitmap a\n" + rows), "follows 18 bones"), (node("trimesh", "wall", "man", "  bitmap a\n" + QUAD.replace("0 1 2 1 0", "0 1 9 1 0")), "a corner that isn't there"),
                             (node("danglymesh", "flag", "man", "  bitmap a\n" + QUAD + "  constraints 2\n    1\n    2\n"), "2 constraints for 4 corners")):
            with self.subTest(words), self.assertRaisesRegex(NotYet, words):
                self.ready("man", nodes)
        with self.assertRaisesRegex(NotYet, "works on the text"):
            modelpack.ready(b"# Made by nwntilemaker\n" + text("tile", ""))
        done, stay = modelpack.all_ready({"a.mdl": text("a", ""), "b.mdl": text("b", node("trimesh", "w", "b", "  materialname brick\n" + QUAD)), "c.mdl": b"no model", "d.tga": b"x"}, lambda name: None)
        self.assertEqual(([*done], [*stay]), (["a.mdl"], ["b.mdl", "c.mdl"]))

    def test_a_library_knows_its_own_again(self):
        """Its note stands behind all that the game looks at"""
        note = f"# {footprint.line()}\n# beard:long red on 12\n".encode()
        data = modelpack.ready(note + text("head", node("trimesh", "face", "head", "  bitmap a\n" + QUAD)))
        self.assertEqual(modelpack.beginning(data), note)
        self.assertEqual(modelpack.beginning(note + b"newmodel x"), note + b"newmodel x")
        self.assertEqual([modelpack.beginning(one) for one in (None, b"", self.ready("bare", ""))], [b"", b"", b""])
        self.assertEqual(len(modeltext.from_binary(data).nodes), 2)

    def test_one_that_is_ready_stays_as_it_is(self):
        data = self.ready("mill", "")
        self.assertIs(modelpack.ready(data), data)


@unittest.skipUnless(GAME, "needs the installed game")
class AsTheGames(unittest.TestCase):
    """The game's own compiled models, read, packed again and compared with what they were. From them was learned how each part lies in the file"""
    def pairs(self, many, wanted=lambda look: True):
        """[(name, the game's, ours)]"""
        names = [name for name in sorted(GAME) if name.endswith(".mdl")]
        random.Random(7).shuffle(names)
        for name in names:
            if modelpack.is_ready(data := GAME[name]) and wanted(look := Look(data)):
                model = modeltext.from_binary(data)
                yield name, look, Look(packed(model, modelpack.numbered(model.over, GAME.get)))
                if not (many := many - 1):
                    return

    def test_faces_corners_and_boxes_are_as_theirs(self):
        right, all_of = collections.Counter(), collections.Counter()

        def count(what, good):
            right[what] += bool(good)
            all_of[what] += 1
        close = lambda a, b, slack: all(abs(p - q) <= slack * max(1, abs(p)) for p, q in zip(a, b, strict=True))
        for name, theirs, ours in self.pairs(60):
            nodes, packed_ = theirs.nodes(), ours.nodes()
            count("order", [*nodes] == [*packed_])
            self.assertEqual({*nodes}, {*packed_}, name)
            self.assertEqual((theirs.get("4B", 112)[2:], theirs.get("7f", 136)), (ours.get("4B", 112)[2:], ours.get("7f", 136)))
            for a, b in ((nodes[one], packed_[one]) for one in nodes):
                self.assertEqual(theirs.one(a + 108), ours.one(b + 108))
                if not theirs.one(a + 108) & 32 or not theirs.get("H", a + 560)[0]:
                    continue
                (spots, lit, faces), (own_spots, own_lit, own) = theirs.mesh(a), ours.mesh(b)
                self.assertEqual([face[4] for face in faces], [face[4] for face in own], "the ground of each")
                self.assertTrue(close(theirs.get("10f", a + 172), ours.get("10f", b + 172), 1e-4), "its colors")
                self.assertEqual(ours.get("B", b + 548), theirs.get("B", a + 548))
                count("box", close(theirs.get("6f", a + 132), ours.get("6f", b + 132), 2e-3))
                count("reach", close(theirs.get("f", a + 156), ours.get("f", b + 156), 2e-3))
                for face, mine in zip(faces, own):
                    count("neighbours", face[5:8] == mine[5:8])
                    if math.hypot(*modelpack.crossed(*(spots[c] for c in face[8:]))) > 1e-3:
                        count("side", close(face[:4], mine[:4], 2e-2))
                        if theirs.one(a + 108) & 512 == 0:
                            for c, d in zip(face[8:], mine[8:]):
                                count("light", sum(p * q for p, q in zip(lit[c], own_lit[d])) > 0.98)
        share = {what: right[what] / all_of[what] for what in all_of}
        for what, least in {"order": 0.7, "box": 0.95, "reach": 0.9, "neighbours": 0.95, "side": 0.995, "light": 0.94}.items():
            self.assertGreater(share[what], least, f"{what}: {share}")

    def test_none_of_theirs_begins_with_nothing(self):
        """Every number at the front of a file is held against theirs, also those that no reader looks at"""
        begins = collections.Counter(Look(data).get("2I", 0) for name, data in GAME.items() if name.endswith(".mdl") and modelpack.is_ready(data) and len(data) > 300)
        self.assertGreater(begins[modelpack.MARK, 0], 1000)
        self.assertFalse([one for one in begins if not one[0]])

    def test_bones_and_movements_are_as_theirs(self):
        for name, theirs, ours in self.pairs(6, lambda look: any(look.one(at + 108) & 64 for at in look.nodes().values()) and look.data[180:184] != b"NULL" and not look.text(8, 64).startswith("c_wing")):
            for a, b in ((at, ours.nodes()[one]) for one, at in theirs.nodes().items() if theirs.one(at + 108) & 64):
                held, own = ({bone: (seat, look.get("4f", look.one(at + 652) + 16 * n), look.get("3f", look.one(at + 664) + 12 * n))
                              for n, (bone, seat) in enumerate(zip(look.nodes(), look.get(f"{look.one(at + 648)}h", look.one(at + 644)))) if seat >= 0} for look, at in ((theirs, a), (ours, b)))
                self.assertEqual({*held}, {*own}, name)
                for bone in held:
                    (_, turn, spot), (_, own_turn, own_spot) = held[bone], own[bone]
                    self.assertLess(math.dist(spot, own_spot) + min(math.dist(turn, own_turn), math.dist(turn, [-v for v in own_turn])), 0.04, f"{name}: {bone}")
        count = 0
        for name, theirs, ours in self.pairs(8, lambda look: look.one(124)):
            self.assertEqual([*theirs.moves()], [*ours.moves()])
            for a, b in zip(theirs.moves().values(), ours.moves().values()):
                mine = ours.nodes(ours.one(b + 72))
                for p, q in ((at, mine[one]) for one, at in theirs.nodes(theirs.one(a + 72)).items()):
                    keys, own = (sorted(look.get("i2H", look.one(at + 84) + 12 * n)[:2] for n in range(look.one(at + 88))) for look, at in ((theirs, p), (ours, q)))
                    self.assertEqual(keys, own, name)
                    count += len(keys)
        self.assertGreater(count, 50)

    def test_parts_have_their_numbers(self):
        """A movement of the model above finds each part by its number: a wrong one, and an arm swings the leg"""
        right = all_of = 0
        for name, theirs, ours in self.pairs(40, lambda look: look.text(168, 64) not in ("", "null")):
            mine = ours.nodes()
            numbers = [(theirs.one(at + 28), ours.one(mine[one] + 28)) for one, at in theirs.nodes().items()]
            right, all_of = right + sum(a == b for a, b in numbers), all_of + len(numbers)
        self.assertGreater(right / all_of, 0.95)


class Haks(unittest.TestCase):
    """The way there: make_hak(..., ["compiled"])"""
    def setUp(self):
        small = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."))
        self.addCleanup(setattr, aurora_mcp, "session", None)
        aurora_mcp.session = None
        test_haklist.hak(small.home, "oak", {"mill.mdl": text("mill", node("trimesh", "w", "mill", "  bitmap a\n" + QUAD)), "b.mdl": text("b", node("trimesh", "w", "b", "  materialname brick\n" + QUAD))}, ours=False)

    def test_all_models_of_a_hak_are_made_ready(self):
        call = lambda hak, *files: aurora_mcp.mcp._tool_manager.get_tool("make_hak").fn(hak=hak, files=[*files])
        with self.assertRaisesRegex(Exception, "made by someone else, so it stays as it is. Copy the models into a hak of your own first"):
            call("oak", "compiled")
        said = call("my_oak", "oak > mill.mdl", "oak > b.mdl", "compiled")
        self.assertIn("1 model made ready for the game: 0.0 MB instead of 0.0 MB. 1 stays as text, which the game reads as well: b.mdl (w says materialname, and nobody knows where a compiled model keeps that).", said)
        box = hakfile.Hak(hakbox.hak_path("my_oak"))
        self.assertEqual({name: modelpack.is_ready(data) for name, data in box.beginnings(".mdl").items()}, {"mill.mdl": True, "b.mdl": False})
        self.assertEqual(tablebook.inside("my_oak", [])["text"], 1)
        self.assertIn("No model in it is text that could be made ready", call("my_oak", "compiled"))


if __name__ == "__main__":
    unittest.main()
