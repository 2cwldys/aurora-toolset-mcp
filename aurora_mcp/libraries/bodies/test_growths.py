"""Tails, wings and horns: the words for them, their shapes, how they move, and what gets into the hak. With a pretend game."""
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import bodyforms
import crownforms
import growths
import hakbox
import limbs
import modelbox
import modeltext
import stage
import terrain
import gamepictures
from moves import product
from PIL import Image
from gamemodels import rotated


def dummy(name, parent, at=(0, 0, 0)):
    node = modeltext.Node("dummy", name, parent)
    node.values["position"] = list(at)
    return node


def box(name, parent, low, high, picture):
    node, (a, b, c), (d, e, f) = modeltext.Node("trimesh", name, parent), low, high
    node.values |= {"bitmap": [picture], "render": [1]}
    node.tables["verts"] = [[x, y, z] for x in (a, d) for y in (b, e) for z in (c, f)]
    node.tables["tverts"] = [[u, v, 0] for u in (0, 1) for v in (0, 1)]
    node.tables["faces"] = [[p, q, r, 1, 0, 1, 2, 1] for p, q, r in ((0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3))]
    return node


def model(name, *nodes, moves=(), over="null"):
    one = modeltext.Model(name, "character", over)
    one.nodes, one.moves = [modeltext.Node("dummy", name, None), *nodes], list(moves)
    return modeltext.write(one)


def body(name):
    legs = [dummy(f"{s}{part}", f"{s}{above}" if above != "pelvis_g" else above, at) for s, x in (("l", -0.1), ("r", 0.1)) for part, above, at in (
        ("thigh_g", "pelvis_g", (x, 0, -0.18)), ("shin_g", "thigh_g", (0, 0, -0.45)), ("foot_g", "shin_g", (0, 0, -0.42)))]
    still, lying, root = modeltext.Node("dummy", name, None), modeltext.Node("dummy", "rootdummy", name), modeltext.Node("dummy", name, None)
    lying.tables = {"positionkey": [[0, 0, 0, 0.12]], "orientationkey": [[0, 1, 0, 0, 1.57]]}
    step = modeltext.Node("dummy", "lthigh_g", "pelvis_g")
    step.tables = {"orientationkey": [[0, 1, 0, 0, 0], [0.5, 1, 0, 0, -0.9], [1, 1, 0, 0, 0]]}
    moves = [modeltext.Move("pause1", 2.0, 0.25, name, [], [still]), modeltext.Move("walk", 1.0, 0.25, name, [], [still, step]), modeltext.Move("deadbck", 0.03, 0.25, name, [], [root, lying])]
    return model(name, dummy("rootdummy", name, (0, 0, 1.2)), dummy("pelvis_g", "rootdummy"), dummy("tail", "pelvis_g", (0, -0.16, -0.18)), *legs, moves=moves)


def picture(light=90):
    import io

    out = io.BytesIO()
    page = Image.new("RGBA", (16, 16), (light, light // 2, 20, 255))
    page.paste((light // 2, light // 3, 10, 255), (0, 0, 8, 16))
    page.save(out, "TGA")
    return out.getvalue()


class Words(unittest.TestCase):
    def test_horns_take_nothing_away_from_the_rest_of_the_sentence(self):
        import shelf

        shelf.load()
        import people  # a library of its own, which the shelf has just opened
        heard = next(one.heard for one in shelf.GIVERS if (home := shelf.of(one.heard)) and home.name == "bodies")
        line, wishes = heard("a tiefling with ram horns, in black armor, with a purplish red glowing axe")
        self.assertEqual([*wishes], ["horns"])
        self.assertEqual([part for part in people.cut(line) if part[1]], [("", "a tiefling"), ("in", "black armor"), ("with", "a purplish red glowing axe"), ("", "without horns")])

    def test_a_crown_is_worn_unless_the_words_say_where_it_is(self):
        import shelf

        shelf.load()
        heard = next(one.heard for one in shelf.GIVERS if (home := shelf.of(one.heard)) and home.name == "bodies")
        for line, rest, form, color in (("a king with a crown", "a king", "", ""), ("a crowned king", "a king", "", ""), ("an old king in a crimson robe and a crown", "an old king in a crimson robe", "", ""),
                                        ("a king wearing a golden crown, in plate", "a king in plate", "", "golden"), ("a queen with a tiara of silver on her head", "a queen", "tiara", "silver"),
                                        ("a lich with a spiked iron crown", "a lich", "spiked", "iron"), ("a queen who wears a diadem", "a queen", "diadem", ""), ("the king without his crown", "the king", "none", "")):
            left, wishes = heard(line)
            self.assertEqual((left, wishes["crown"].form, wishes["crown"].color), (rest, form, color), line)
        for line, rest, form, color in (("a bride with a wreath of daisies on her head", "a bride", "daisies", ""), ("a poet with a golden laurel wreath", "a poet", "laurel", "golden"), ("a girl with flowers in her hair", "a girl", "flowers", ""), ("a lady with a wreath of white roses", "a lady", "roses", "white")):
            left, wishes = heard(line)  # made in the same way, for it goes around the same head
            self.assertEqual((left, wishes["crown"].form, wishes["crown"].color), (rest, form, color), line)
        for line in ("a guard in a tabard with a golden crown", "a knight with a crown on the chest", "the crown prince", "a guard with a crown emblem"):
            self.assertEqual(heard(line), (line, None))

    def test_the_tip_belongs_to_the_tail_whatever_is_named_behind_it(self):
        """The sentence of docs/USING.md. The horns were black for a day, and the tip as blond as the hair"""
        import shelf

        shelf.load()
        heard = next(one.heard for one in shelf.GIVERS if (home := shelf.of(one.heard)) and home.name == "bodies")
        for said in ("a red skinned tiefling with a long forked tail with a black tip and ram horns", "a tiefling with a forked tail with a black tip, ram horns, and a red robe",
                     "a tiefling with ram horns and a forked tail with a black tip", "a tiefling with a spiked tail with black spikes and ram horns"):
            wishes = heard(said)[1]
            self.assertEqual((wishes["tail"].tip, wishes["horns"]), ("black", growths.Wish("ram")), said)
        self.assertEqual(heard("a tiefling with a forked tail and black spike horns")[1]["horns"], growths.Wish("straight", "black"))

    def wish(self, *pieces):
        found = {}
        for piece in pieces:
            left, found = growths.taken_out(f" {piece} ", found)
        return " ".join(left.split()), found

    def test_each_form_is_found_by_its_words(self):
        for said, what, form in (("a long forked tail", "tail", "forked"), ("a thin whip-like tail", "tail", "whip"), ("a cat's tail", "tail", "cat"), ("bushy fox tail", "tail", "fox"), ("thick scaly tail", "tail", "scaled"),
                                 ("a short tail", "tail", "short"), ("a spiked tail", "tail", "spiked"), ("ram horns", "horns", "ram"), ("swept back horns", "horns", "swept"), ("small horns", "horns", "stubs"),
                                 ("one broken horn", "horns", "broken"), ("bat wings", "wings", "bat"), ("large feathered wings", "wings", "angel")):
            left, found = self.wish(said)
            self.assertEqual((left, list(found), found[what].form), ("", [what], form), said)

    def test_colors_belong_to_the_right_part(self):
        self.assertEqual(self.wish("a tiefling", "a forked tail", "a black tip")[1]["tail"], growths.Wish("forked", tip="black"))
        self.assertEqual(self.wish("a black tipped tail")[1]["tail"], growths.Wish(tip="black"))
        self.assertEqual(self.wish("a dark red tail")[1]["tail"].color, "dark red")
        self.assertEqual(self.wish("golden ram horns")[1]["horns"], growths.Wish("ram", "golden"))
        self.assertEqual(self.wish("a tail in the color of his hair")[1]["tail"].color, "hair")
        self.assertEqual(self.wish("skin colored bat wings")[1]["wings"], growths.Wish("bat", "skin"))
        both = self.wish("straight horns in the color of his skin, a fox tail in the color of his hair and dragon wings")[1]
        self.assertEqual({what: wish.color for what, wish in both.items()}, {"tail": "hair", "wings": "", "horns": "skin"})  # each color belongs to what stands before it

    def test_what_is_none_of_these_stays(self):
        for said in ("long ponytail", "red skinned horned tiefling", "horns", "an old wizard"):
            self.assertEqual(self.wish(said), (said, {}))
        left, found = self.wish("the game's devil tail")
        self.assertEqual((left, found["tail"].games), ("devil tail", True))

    def test_give_somebody_a_tail(self):
        names = ["Guard", "Old Marta"]
        self.assertEqual(growths.given_to("give the guard a spiked tail", names), ("Guard", "a spiked tail"))
        self.assertEqual(growths.given_to("Give Old Marta ram horns", names), ("Old Marta", "ram horns"))
        self.assertIsNone(growths.given_to("give the guard a sword", names))
        self.assertIsNone(growths.given_to("an orc with a tail", names))

    def test_every_form_can_be_asked_for(self):
        for what, forms in growths.FORMS.items():
            for name in forms:
                self.assertTrue(any(growths.form_of(what, word) == name for word in (name, name.rstrip("ed"), "feathered", "ram", "stubs")), f"{what} {name}")


class Shapes(unittest.TestCase):
    def test_each_tail_is_smooth_closed_and_hangs_behind(self):
        for form in bodyforms.TAILS:
            for close in (False, True):
                grown = bodyforms.tail(form, close=close)
                spots = [p for _, part in grown.layers for p in part.spots]
                many = sum(len(part.faces) for _, part in grown.layers)
                self.assertLess(many, 1400, form)
                self.assertGreater(min(p[2] for p in spots), -0.98, form)  # its joint is 1.03 m up
                self.assertLess(max(p[1] for p in spots), 0.15, form)
                for _, part in grown.layers:
                    self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in part.laid), form)
                    self.assertTrue(all(abs(sum(link.values()) - 1) < 1e-6 and len(link) <= 2 for link in part.links), form)
                    self.assertTrue(all(math.isfinite(v) for p in (*part.spots, *part.normals) for v in p), form)

    def test_small_folk_get_all_of_it_smaller(self):
        big, small = (max(math.dist(p, (0, 0, 0)) for _, part in bodyforms.tail("spiked", size).layers for p in part.spots) for size in (1.0, 0.66))
        self.assertAlmostEqual(small, big * 0.66, 5)

    def test_the_sides_of_a_surface_look_out(self):
        _, part = bodyforms.tail("whip").layers[0]
        for a, b, c in part.faces[:200]:
            p, q, r = (part.spots[n] for n in (a, b, c))
            flat = limbs.cross(limbs.less(q, p), limbs.less(r, p))
            self.assertGreater(limbs.dot(flat, part.normals[a]) + limbs.dot(flat, part.normals[b]) + limbs.dot(flat, part.normals[c]), 0)

    def test_its_picture_takes_the_colors_of_the_wearer_or_its_own(self):
        files = limbs.limb_files("tl_x", bodyforms.tail("spade", tip="tattoo1"), "tail")
        self.assertEqual(sorted(files), ["tl_x.mdl", "tl_xa.plt", "tl_xb.plt"])
        self.assertEqual({files["tl_xa.plt"][n] for n in range(25, 2000, 2)}, {limbs.DYE["skin"]})
        self.assertEqual({files["tl_xb.plt"][n] for n in range(25, 2000, 2)}, {limbs.DYE["tattoo1"]})
        self.assertIn("tl_xb.dds", limbs.limb_files("tl_x", bodyforms.tail("spade", tint=(200, 190, 160)), "tail"))
        skins = [node for node in modeltext.read(files["tl_x.mdl"]).nodes if node.kind == "skin"]
        self.assertEqual([node.values["bitmap"] for node in skins], [["tl_xa"], ["tl_xb"]])
        self.assertEqual(len(skins[0].tables["weights"]), len(skins[0].tables["verts"]))

    def test_horns_grow_out_of_the_head_on_both_sides(self):
        faces = limbs.surface(modeltext.read(model("h", box("skull", "h", (-0.1, -0.12, 0), (0.1, 0.12, 0.25), "x"))))
        for form in bodyforms.HORNS:
            (_, part), = bodyforms.horns(form, faces)
            left, right = min(p[0] for p in part.spots), max(p[0] for p in part.spots)
            self.assertLess(left, -0.05, form)
            self.assertGreater(right, 0.05, form)
            self.assertGreater(max(p[2] for p in part.spots), 0.25, form)
            self.assertLess(max(abs(p[0]) for p in part.spots), 0.4, form)


    def test_crowns_go_around_the_head(self):
        for small in (1.0, 0.7):
            box_ = box("skull", "h", (-0.1 * small, -0.12 * small, 0), (0.1 * small, 0.12 * small, 0.25 * small), "x")
            faces = limbs.surface(modeltext.read(model("h", box_)))
            for form, kind in crownforms.CROWNS.items():
                layers = crownforms.crown(form, faces, (200, 160, 50))
                self.assertEqual(len(layers), 1 + len({stone[0] for stone in kind.stones}) + (1 + 2 * len(kind.bloom)) * (kind.metal == "leaf"), form)
                metal = layers[0][1]
                around = {round(math.degrees(math.atan2(p[0], p[1])) / 45) % 8 for p in metal.spots}
                self.assertEqual(around, {*range(8)}, form)  # closed
                self.assertTrue(all(abs(p[0]) > 0.099 * small or abs(p[1]) > 0.119 * small for p in metal.spots[:3 * (kind.many + 1)]), form)  # nothing of the skull looks through
                for sheet, part in layers:
                    self.assertIsNotNone(sheet.tint)
                    self.assertTrue(all(0 <= v <= 1 for spot in part.laid for v in spot), form)


class Moves(unittest.TestCase):
    def setUp(self):
        files = {"pmh0.mdl": body("pmh0")}
        shelf = type("Shelf", (), {"model": lambda self, name: modeltext.read(files[f"{name}.mdl"])})()
        self.gait, self.path = limbs.Gait("pmh0", shelf, "tail"), bodyforms.path_of("spade")
        self.moves = {name: (seconds, bones) for name, seconds, _, bones in limbs.swung(self.gait, self.path, [0.03] * bodyforms.SEVEN)}

    def spots(self, name, n):
        """Where its joints are at the n-th key frame"""
        seconds, bones = self.moves[name]
        changes = next(move[3] for move in self.gait.moves if move[0] == name)
        time = seconds * n / 12
        frame = self.gait.frames(changes, seconds, max(seconds / 12, 0.001))[n if seconds > 0.1 else -1]
        spot, turn = frame["tail"]
        out = [limbs.add(spot, rotated(self.path[0], turn))]
        for keys, (a, b) in zip(bones, zip(self.path, self.path[1:])):
            turn = product(turn, limbs.at_time(keys, time, limbs.between))
            out.append(limbs.add(out[-1], rotated(limbs.less(b, a), turn)))
        return out, frame

    def test_it_sways_and_comes_back_to_where_it_began(self):
        for name in ("pause1", "walk"):
            _, bones = self.moves[name]
            self.assertTrue(any(len(keys) > 2 for keys in bones), name)
            for keys in bones:
                self.assertLess(math.dist(keys[0][1], keys[-1][1]), 1e-6)

    def test_it_stays_out_of_the_legs(self):
        for n in range(13):
            spots, frame = self.spots("walk", n)
            for a, b, r in limbs.Gait.LEGS:
                (p, _), (q, _) = frame[a], frame[b]
                for spot in spots[2:]:
                    line = limbs.less(q, p)
                    much = min(1, max(0, limbs.dot(limbs.less(spot, p), line) / limbs.dot(line, line)))
                    self.assertGreater(math.dist(spot, limbs.add(p, line, much)), r - 0.02)

    def test_the_dead_have_it_on_the_ground(self):
        spots, _ = self.spots("deadbck", 0)
        self.assertGreater(min(p[2] for p in spots[2:]), -0.02)
        self.assertLess(max(p[2] for p in spots[3:]), 0.35)

    def test_a_model_of_bones_carries_the_movements(self):
        names = [f"tailb{n + 1}" for n in range(7)]
        data = limbs.sway_model("tw_x", self.path, names, "tail", [(name, seconds, 0.25, bones) for name, (seconds, bones) in self.moves.items()])
        read = modeltext.read(data)
        self.assertEqual([move.name for move in read.moves], ["pause1", "walk", "deadbck"])
        self.assertEqual([node.name for node in read.moves[0].nodes], ["tw_x", "tail", *names])


class Making(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        rows = "".join(f"{n} **** ****\n" for n in range(4, 80))
        self.tables = {"tailmodel": f"2DA V2.0\n\n LABEL MODEL ENVMAP\n0 (None) **** ****\n1 Lizard c_tailliz ****\n2 Bone c_tailbone ****\n3 Devil c_taildevil ****\n{rows}",
                       "wingmodel": f"2DA V2.0\n\n LABEL MODEL ENVMAP\n0 (None) **** ****\n1 Demon c_wingsdm ****\n2 Angel c_wingsan ****\n3 Bat c_wingbat ****\n{rows}"}
        wing = modeltext.Move("pause1", 1.0, 0.25, "c_wingsan", [], [modeltext.Node("dummy", "c_wingsan", None)])
        self.game = {"pmh0.mdl": body("pmh0"), "pmd0.mdl": body("pmd0"), "feathers.tga": picture(), "pmh0_head001.mdl": model("pmh0_head001", box("face", "pmh0_head001", (-0.1, -0.1, 0), (0.1, 0.1, 0.25), "pmh0_head001")), "pmh0_head001.plt": modelbox.plt(Image.new("L", (16, 16), 90), Image.new("L", (16, 16), 0))}
        for name in ("c_wingsan", "c_wingsdm", "c_wingbat"):
            self.game[f"{name}.mdl"] = model(name, dummy("wings", name), box("wing", "wings", (0, -0.5, 0), (0.1, 0, 0.5), "feathers"), moves=[wing])
        for what, value in (("hak_folder", lambda: self.folder), ("games_own", lambda name: self.folder / "none")):
            self.enterContext(mock.patch.object(hakbox, what, value))
        self.enterContext(mock.patch.object(modelbox, "palette_row", lambda number, color: [(v, 20 * number, color) for v in range(256)]))

    def shelf(self):
        return growths.Shelf("mine", lambda name: hakbox.Table(self.tables[name].encode()), self.game.get, self.folder / "kept")

    def dressed(self, *pieces, wears=(), before=None, **values):
        found = {}
        for piece in pieces:
            _, found = growths.taken_out(f" {piece} ", found)
        self.one = self.shelf()
        return growths.dressed(found, ({"Appearance": "Human", "Gender": "Male", "Head": 1} if before is None else {}) | {"Skin": "104", "Hair": "15"} | values, before, wears, self.one)

    def test_a_plain_tiefling_gets_one_in_the_color_of_the_skin(self):
        out, told = self.dressed(Tail="Devil")
        self.assertEqual(out, {"Tail": "Tail, spade skin 104 hair 15"})
        self.assertIn("in the color of its skin", told[0])
        self.assertIn("the game's devil tail", told[1])
        name = next(name[:-4] for name in self.one.files if name.startswith("tl_") and name.endswith(".mdl"))
        self.assertEqual(sorted(self.one.files), ["tailmodel.2da", f"{name}.mdl", f"{name}a.dds", f"{name}b.dds", "tw_spade.mdl"])
        self.assertEqual(self.one.numbered(out)["Tail"], "4")
        self.assertEqual(modeltext.read(self.one.files[f"{name}.mdl"]).over, "tw_spade")
        self.assertTrue(all(len(name.rsplit(".", 1)[0]) <= 16 for name in self.one.files))

    def test_a_monster_that_is_new_is_no_human(self):
        """"A skeleton with a long white beard" got a human head to choose, and was refused: a skeleton has no setting called Head"""
        _, found = growths.taken_out(" a long white beard ", {})
        made = lambda looks: growths.dressed(found, {"Skin": "104", "Hair": "16"}, None, (), self.shelf(), (), {"Appearance_Type": looks})
        self.assertEqual("Head" in made(63)[0], False)
        self.assertTrue(growths.NUMBERS.get(6))  # and 6 is a human, whom it takes for anybody of whom nothing is known

    def test_the_games_own_stays_if_it_is_wanted(self):
        self.assertEqual(self.dressed("the game's devil tail", Tail="Devil"), ({}, []))
        self.assertEqual(self.one.files, {})

    def test_tails_for_every_color_of_skin(self):
        one, shades = self.shelf(), [(n, 255 - n, 40) for n in range(176)]
        with mock.patch.object(modelbox, "palette_row", lambda number, color: [shades[color] if number == 0 else (9, 9, 9)] * 256):
            rows = growths.tails_for_all(one, growths.Wish("spade"), 105, many=4)
        self.assertEqual((len(rows), len(set(rows))), (176, 4))
        self.assertNotEqual(rows[0], rows[175])
        self.assertEqual(rows, sorted(rows, key=rows.index))  # neighbors share one
        self.assertEqual(sum(name.startswith("tl_spade") and name.endswith(".mdl") for name in one.files), 4)

    def test_the_same_one_is_not_made_twice(self):
        self.dressed("a forked tail", "a black tip")
        hakbox.write("mine", self.one.files)
        self.tables["tailmodel"] = self.one.files["tailmodel.2da"].decode()
        out, _ = self.dressed("a forked tail", "a black tip")
        self.assertEqual((out["Tail"], self.one.files), ("Tail, forked black tip skin 104", {}))
        self.dressed("a forked tail")
        self.assertNotIn("tw_forked.mdl", self.one.files)  # it moves like the other one

    def test_small_folk_and_cloaks_have_their_own(self):
        out, told = self.dressed("a spiked tail", wears=["red cloak"], Appearance="Dwarf")
        self.assertEqual(out["Tail"], "Tail, spiked small folk under a cloak skin 104 hair 15")
        self.assertTrue(any(re.fullmatch(r"tl_spike_\w{4}sc\.mdl", name) for name in self.one.files))
        self.assertIn("close under the cloak", told[0])

    def test_wings_take_the_skin_or_a_color(self):
        out, told = self.dressed(Wings="Demon")
        name = f"wg_demon_{growths.mark(('skin', 104))}"
        self.assertEqual((out["Wings"], sorted(self.one.files)), ("Wings, demon, skin 104", [f"{name}.mdl", f"{name}a.dds", "wingmodel.2da"]))
        made = modeltext.read(self.one.files[f"{name}.mdl"])
        self.assertEqual((made.over, made.moves, made.node("wing").values["bitmap"], made.node("wing").parent), ("c_wingsdm", [], [f"{name}a"], "wings"))
        self.assertEqual(self.dressed("angel wings", Wings="Angel")[0], {"Wings": "Angel"})  # the game has these
        out, _ = self.dressed("black angel wings", Wings="Angel")
        self.assertTrue(any(re.fullmatch(r"wg_angel_\w{4}a\.dds", name) for name in self.one.files))

    def test_horns_make_a_new_head_and_change_later(self):
        out, told = self.dressed("ram horns")
        self.assertEqual(out, {"Head": 200})
        made = modeltext.read(self.one.files["pmh0_head200.mdl"])
        self.assertEqual([node.values.get("bitmap") for node in made.nodes if stage.is_seen(node)], [["pmh0_head200"]] * 2)  # any other name is silver in the toolset
        self.assertEqual([name for name in self.one.files if "head" in name and not name.endswith(".mdl")], ["pmh0_head200.dds"])  # bone is no color of the wearer
        hakbox.write("mine", self.one.files)
        self.assertEqual(self.dressed("ram horns")[0], {"Head": 200})
        self.assertEqual(self.one.files, {})
        out, _ = self.dressed("black straight horns", Head=200)  # not on top of the ones it has
        self.assertEqual(out, {"Head": 201})
        self.assertEqual(sum(stage.is_seen(node) for node in modeltext.read(self.one.files["pmh0_head201.mdl"]).nodes), 2)

    def test_what_the_wish_has_made_so_far_counts_as_there(self):
        """Nothing of it is in the hak before the yes, and the second one with the same horns got the same head once more"""
        self.assertEqual(self.dressed("ram horns")[0], {"Head": 200})
        with mock.patch.object(terrain, "over", self.one.files):
            self.assertEqual(self.dressed("ram horns")[0], {"Head": 200})
            self.assertEqual(self.one.files, {})
            self.assertEqual(self.dressed("black straight horns")[0], {"Head": 201})
        self.dressed("a forked tail")
        with mock.patch.object(terrain, "over", self.one.files), mock.patch.dict(self.tables, tailmodel=self.one.files["tailmodel.2da"].decode()):
            self.dressed("a forked tail")
            self.assertEqual(self.one.files, {})

    def test_a_head_is_dyed_by_the_toolset_and_one_fits_every_skin(self):
        self.dressed("ram horns in the color of his hair", Skin="104")
        self.assertEqual(sorted(self.one.files), ["pmh0_head200.mdl", "pmh0_head200.plt"])
        light, numbers = modelbox.painted("", self.one.files["pmh0_head200.plt"])
        half = light.width // 2
        self.assertEqual({*numbers.crop((half, 0, light.width, light.height)).get_flattened_data()}, {limbs.DYE["hair"]})  # the horns
        self.assertIn(limbs.DYE["skin"], {*numbers.crop((0, 0, half, light.height)).get_flattened_data()})
        for n, node in enumerate(node for node in modeltext.read(self.one.files["pmh0_head200.mdl"]).nodes if stage.is_seen(node)):
            self.assertTrue(all(n / 2 - 0.01 <= float(row[0]) <= n / 2 + 0.51 for row in node.tables["tverts"]))
        hakbox.write("mine", self.one.files)
        self.assertEqual((self.dressed("ram horns in the color of his hair", Skin="60")[0], self.one.files), ({"Head": 200}, {}))

    def test_tails_and_wings_wait_for_no_dyes_and_have_the_colors_of_the_body(self):
        """The toolset leaves a .plt on them white"""
        for skin in (104, 48, 60, 8, 40):
            self.dressed("a spiked tail", "bat wings", "ram horns", Skin=str(skin))
            files = {name: data for name, data in self.one.files.items() if name.endswith((".plt", ".dds"))}
            self.assertFalse([name for name in files if name.endswith(".plt")])
            for start in ("tl_spike", "wg_bat"):
                seen = gamepictures.read_picture(next(data for name, data in files.items() if name.startswith(start) and not name.endswith("b.dds")), ".dds").convert("RGB")
                blues = sorted(b for _, _, b in seen.get_flattened_data())
                self.assertAlmostEqual(blues[len(blues) // 2], skin, delta=9, msg=f"{start} {skin}")  # .dds rounds colors

    def test_new_colors_bring_a_new_tail(self):
        out, _ = self.dressed("a forked tail", "bat wings", "ram horns", Skin="104")
        hakbox.write("mine", self.one.files)
        numbers = self.one.numbered(out)
        self.tables |= {name: self.one.files[f"{name}.2da"].decode() for name in self.tables}
        who = {"Appearance_Type": 6, "Gender": 0, "Appearance_Head": out["Head"], "Tail_New": int(numbers["Tail"]), "Wings_New": int(numbers["Wings"]), "Color_Skin": 104, "Color_Hair": 15}
        new, _ = self.dressed(before=who, Skin="60")
        self.assertEqual((new["Tail"], new["Wings"], new["Head"]), ("Tail, forked skin 60 hair 15", "Wings, bat, skin 60", 201))
        self.assertEqual({k: v for k, v in self.dressed(before=who)[0].items()}, out)  # nothing new: the same ones

    def test_a_body_in_one_piece_is_told(self):
        out, told = growths.dressed({"tail": growths.Wish("cat")}, {}, {"Appearance_Type": 300}, (), self.shelf())
        self.assertEqual(out, {})
        self.assertIn("in one piece", told[0])

    def test_a_picture_becomes_gray_around_the_middle_of_the_colors(self):
        files = limbs.recolored("c_wingbat", "wg_x", self.game.get, "skin")
        gray, numbers = modelbox.painted("wg_xa", files["wg_xa.plt"])
        dots = sorted(gray.convert("L").tobytes())
        self.assertTrue(70 < dots[len(dots) // 2] < 190, dots[len(dots) // 2])
        self.assertEqual(set(numbers.tobytes()), {limbs.DYE["skin"]})


if __name__ == "__main__":
    unittest.main()
