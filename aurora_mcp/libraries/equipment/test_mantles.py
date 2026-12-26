"""Tests of mantles.py and capes.py: cloaks of an own cut, their words, cloth, bones and dyes, and later changes"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
import aurora_mcp
import capes
import mantles
import modelbox
import modeltext
import plans
import shelf
from module_check import load_gff
from relief import DYE

RAGGED = "a ragged black cloak with a silver skull on the back and a fur collar"
SAID = (  # sentence, cut, edge, extras, sign, colors that were said
    (RAGGED, "long", "ragged", {"fur"}, "skull", {"Cloth 1": "black", "Metal 2": "silver"}),
    ("a half cape over the left shoulder", "half", "straight", set(), "", {}),
    ("a long blue cloak split in two, with a high collar and gold border", "split", "straight", {"collar", "border"}, "", {"Cloth 1": "blue", "Metal 2": "gold", "Cloth 2": "gold"}),
    ("a black mantle of raven feathers", "long", "straight", {"feathers"}, "", {"Cloth 1": "black", "Leather 1": "black"}),
    ("a wide blue cloak with a mantle of white feathers", "wide", "straight", {"feathers"}, "", {"Cloth 1": "blue", "Leather 1": "white"}),
    ("a short red cape with a white fur collar and gold clasps", "short", "straight", {"fur"}, "", {"Cloth 1": "red", "Leather 2": "white", "Metal 1": "gold"}),
    ("a pointed purple cloak lined in yellow with a red dragon on the back", "long", "pointed", set(), "dragon", {"Cloth 1": "purple", "Cloth 2": "yellow", "Leather 1": "red"}),
    ("own cloak: cloth 1 red, cloth 2 gold, leather 2 white", "long", "straight", set(), "", {"Cloth 1": "red", "Cloth 2": "gold", "Leather 2": "white"}),
)
OTHERS = "a red cloak", "a red cloak with gold trim", "a red hooded cloak", "a cloak of protection", "a cloak stand with a skull", "a statue in a ragged cloak", "a black battleaxe with gold trim", "spiked black plate"
GAME = bool(modelbox.game())


class Words(unittest.TestCase):
    def test_what_is_said_is_understood(self):
        for sentence, cut, edge, extras, sign, dyes in SAID:
            with self.subTest(sentence):
                order = mantles.understood(sentence)
                self.assertEqual((order.cape.cut, order.cape.edge, {*order.cape.extras}, (order.cape.sign or [""])[0], order.dyes, order.unused), (cut, edge, extras, sign, dyes, ()))
                self.assertTrue(mantles.is_about(sentence))
        self.assertEqual(mantles.understood("a ragged cloak with a purple squirrel").unused, ("a purple squirrel",))
        self.assertTrue(mantles.understood("a half cape over the right shoulder").cape.right)

    def test_the_cloaks_of_the_game_are_not_ours(self):
        for sentence in OTHERS:
            self.assertFalse(mantles.is_about(sentence), sentence)

    def test_later_changes_keep_the_rest(self):
        order = mantles.order_of((RAGGED, "no fur, a red lining", "a straight hem", "the skull in gold"))
        self.assertEqual((order.cape.edge, order.cape.extras, order.cape.sign[0], order.dyes), ("straight", frozenset(), "skull", {"Cloth 1": "black", "Cloth 2": "red", "Metal 2": "gold"}))

    def test_a_cloak_in_a_sentence_about_somebody(self):
        for line, words, rest in (("a knight in plate, with a ragged red cloak with a gold dragon on the back and a longsword", "a ragged red cloak with a gold dragon on the back", "a knight in plate and a longsword"),
                                  ("an elf ranger with a green cloak split in two and a bow", "a green cloak split in two", "an elf ranger and a bow")):
            got = mantles.worn_in(line)
            self.assertEqual(got[1], words)
            self.assertEqual(" ".join(line.replace(got[0], " ", 1).split()), rest)
        self.assertIsNone(mantles.worn_in("a guard in a red cloak"))
        for more in ("a sword", "a hammer", "a golden crown", "red eyes"):  # it was painted onto the cloak, and the hand stayed empty
            for joint in (" and ", ", ", ", with "):
                self.assertEqual(mantles.worn_in(f"a knight in plate with a ragged black cloak{joint}{more}")[1], "a ragged black cloak")
        self.assertEqual(mantles.worn_in("a knight with a ragged black cloak with a sword on the back and a sword")[1], "a ragged black cloak with a sword on the back")

    def test_what_is_worn_is_heard_before_what_grows_on_somebody(self):
        """Both hear "a pair of white wings" and "a tail". With bodies in front, the cloak lost its own words to them, and "spiked black plate" was no longer own armor"""
        order = [shelf.of(giver.heard).name for giver in shelf.GIVERS]
        self.assertNotIn("equipment", order[order.index("bodies"):] if "bodies" in order else ())
        for sentence, worn in (("a knight with a ragged black cloak with a pair of white wings on the back", "a ragged black cloak"), ("a knight in spiked black plate with a tail of a fox on the belt", "spiked black plate")):
            self.assertIn(worn, [gift[1] for gift in aurora_mcp.gifts_in([sentence], ())[1][0] if isinstance(gift, tuple)], sentence)


@unittest.skipUnless(GAME, "needs the bones of the game's cloaks")
class Cloth(unittest.TestCase):
    def test_every_cut_hangs_on_the_bones_of_every_body(self):
        for name, cut in capes.CUTS.items():
            for body in ("pmh0", "pfh0", "pmd0", "pmo2"):
                whole, frame = capes.built(body, capes.Cape(name)), capes.frame_of(body)
                bones = {n.name for n in frame.bones}
                self.assertTrue(all(abs(sum(w.values()) - 1) < 1e-6 and {*w} <= bones and len(w) <= 4 for w in whole.links))
                heights = [p[2] for p in whole.spots]
                self.assertLess(max(heights), frame.neck[2] + 0.1)
                self.assertGreater(min(heights), frame.at["cm4_g"][2] - 0.42 * frame.big)
        low = lambda **how: min(p[2] for p in capes.built("pmh0", capes.Cape(**how)).spots)
        self.assertLess(low(cut="long"), low(cut="knee"))
        self.assertLess(low(cut="knee"), low(cut="short"))
        left, right = (sum(p[0] for p in capes.built("pmh0", capes.Cape("half", right=side)).spots) for side in (False, True))
        self.assertLess(left, 0 < right and right)

    def test_each_part_has_a_color_field_of_its_own(self):
        shows = lambda *extras, sign=None: {*capes.built("pmh0", capes.Cape(extras=frozenset(extras), sign=sign)).material.numbers.getdata()}
        plain = shows()
        self.assertLessEqual({DYE["cloth1"], DYE["cloth2"], DYE["metal1"], DYE["metal2"]}, plain)
        self.assertEqual((shows("feathers") - plain, shows("fur") - plain, shows(sign=("dragon", "leather1")) - plain), ({DYE["leather1"]}, {DYE["leather2"]}, {DYE["leather1"]}))

    def test_the_model_has_the_bones_as_the_game_has_them(self):
        whole = capes.built("pfh0", capes.Cape())
        model, game = modeltext.from_text(capes.as_model("pfh0", 200, whole, "cloak_200").decode()), capes.frame_of("pfh0").model
        self.assertEqual((model.name, model.over, model.nodes[-1].kind), ("pfh0_cloak_200", game.over, "skin"))
        there, ways, was = {n.name: n for n in model.nodes}, model.ways(), game.ways()
        for node in capes.frame_of("pfh0").bones:
            for spot in ((0, 0, 0), (1, 0, 0), (0, 0, 1)):  # the same place and the same turn: its movements are the game's
                self.assertTrue(all(abs(a - b) < 1e-4 for a, b in zip(ways[there[node.name]](spot), was[node](spot))), node.name)


@unittest.skipUnless(GAME, "needs the installed game")
class Tools(unittest.TestCase):
    """make_thing and make_person as the server has them"""
    def setUp(self):
        self.plan, self.hak = plans.Plan({}, ()), {}
        self.plan.needs_area = lambda: None  # there is one somewhere
        for name, does in (("jobs", lambda: self.plan), ("own_files", lambda: dict(self.plan.drv.check.files())), ("module_haks", list), ("shown", lambda text, *_: [str(text)]),
                           ("brought_in", lambda _, files, blueprints=None: self.hak.update(files) or self.plan.drv.check.kept.update(blueprints or {}) or "In.")):
            patch = mock.patch.object(aurora_mcp, name, does)
            patch.start()
            self.addCleanup(patch.stop)
        few = mock.patch.object(modelbox, "BODIES", ["pmh0", "pfh0"])
        few.start()
        self.addCleanup(few.stop)

    def test_somebody_wears_the_cloak_of_his_sentence(self):
        aurora_mcp.make_person("Ann: a human knight in spiked black plate, with a ragged red cloak with a gold dragon on the back and a longsword", hak="no_such_hak")
        files = self.plan.drv.check.files()
        worn = {one.struct_id: load_gff(files[f"{one['EquippedRes']}.uti"])[0] for one in load_gff(files["ann.utc"])[0]["Equip_ItemList"] if f"{one['EquippedRes']}.uti" in files}
        self.assertRegex(str(worn[64]["Comment"]), "gold dragon")
        self.assertRegex(str(worn[2]["Comment"]), "spiked black plate")
        number = next(re.search(r"\d+", name)[0] for name in self.hak if re.match(r"cloak_\d+\.plt", name))
        self.assertLessEqual({f"pfh0_cloak_{number}.mdl", f"icloak_m_{number}.plt", "cloakmodel.2da"}, {*self.hak})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    unittest.main()
