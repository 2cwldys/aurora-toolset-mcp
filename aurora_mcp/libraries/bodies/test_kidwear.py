"""What children wear: the shape of the body in it, how it goes along when they move, and the words for it. With a pretend game."""
import io
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import colors
import kidwear
import modelbox
import paper
import test_smallgame
from nwn import gff


class Shape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(paper.opened(test_smallgame.world()))
        cls.at = modelbox.joints("pfa0")
        cls.worn = {name: kidwear.built("pfa0", name) for name in kidwear.CUTS}

    def wide(self, name, low, high):
        """How wide and how deep the trunk is between two heights"""
        some = [spot for spot, links in zip(self.worn[name].spots, self.worn[name].links) if low <= spot[2] <= high and set(links) <= {"torso_g", "pelvis_g"}]
        return tuple(max(spot[n] for spot in some) - min(spot[n] for spot in some) for n in (0, 1))

    def test_it_is_the_body_of_a_child(self):
        """Flat in front, as wide at the waist as at the chest, and arms as thin as the neck"""
        waist, arm, tall = self.at["torso_g"][2], self.at["rbicep_g"][2], self.at["neck_g"][2] - self.at["rfoot_g"][2]
        for name in kidwear.CUTS:
            (chest, deep), (middle, belly) = self.wide(name, arm - 0.1 * tall, arm - 0.03 * tall), self.wide(name, waist - 0.01 * tall, waist + 0.07 * tall)
            self.assertLess(abs(chest / middle - 1), 0.12, name)
            self.assertLessEqual(deep, belly * 1.05, name)
            self.assertLess(chest, 0.2 * tall, name)
            self.assertLess(max(abs(spot[0]) for spot, links in zip(self.worn[name].spots, self.worn[name].links) if spot[2] > arm - 0.02 * tall and set(links) == {"torso_g"}), 0.11 * tall, name)

    def test_nothing_of_it_is_left_behind(self):
        """Each corner hangs on bones that are there, with shares that make one"""
        for name, part in self.worn.items():
            self.assertEqual(len(part.spots), len(part.links))
            for links in part.links:
                self.assertAlmostEqual(sum(links.values()), 1, 3, name)
                self.assertLessEqual(set(links), set(self.at), name)
                self.assertLessEqual(len(links), 4, name)

    def test_nobody_can_look_into_it(self):
        """When she sat down, one saw into the smock from the front, and the hem was a loop in the air: it is closed from below"""
        for name, cut in kidwear.CUTS.items():
            part, hip, foot = self.worn[name], self.at["rthigh_g"][2], self.at["rfoot_g"][2]
            hem = hip + (foot - hip) * cut.down
            middle = {n for n, (x, y, z) in enumerate(part.spots) if abs(x) < 0.004 and abs(y - self.at["rthigh_g"][1]) < 0.03 and abs(z - hem) < 0.1 * (hip - foot)}
            self.assertGreaterEqual(sum(bool(middle & set(face)) for face in part.faces), 16, name)  # the cloth goes on to the middle, all around

    def test_the_smock_goes_along_with_the_legs(self):
        """Seven parts of eight hung on the thighs, and the knees of whoever sat came through the cloth"""
        hip, ankle = self.at["rthigh_g"][2], self.at["rfoot_g"][2]
        low = kidwear.swings((0.0, 0.1, hip + (ankle - hip) * kidwear.CUTS["smock"].down), hip, ankle, self.at, 0.08)
        self.assertLess(low.get("pelvis_g", 0), 0.03)
        self.assertAlmostEqual(low["rthigh_g"], low["lthigh_g"])
        right = kidwear.swings((0.08, 0.0, hip + (ankle - hip) * 0.4), hip, ankle, self.at, 0.08)
        self.assertGreater(right["rthigh_g"], 0.8)


class Words(unittest.TestCase):
    def test_what_is_a_childs_and_in_which_colors(self):
        for phrase, cut, tones in (("blue child's smock", "smock", {"main": "blue"}), ("child's green shirt and brown trousers", "shirt", {"main": "green", "legs": "brown"}), ("a child's dress with red trim", "smock", {"trim": "red"}),
                                   ("child's clothes", "shirt", {})):
            wish = kidwear.understood(phrase)
            self.assertEqual((wish.cut, wish.tones), (cut, tones), phrase)
        for phrase in ("a blue smock", "a child's doll", "a red dress", ""):
            self.assertIsNone(kidwear.understood(phrase), phrase)

    def test_whatever_else_a_child_has_on_is_exchanged(self):
        """Another library, or somebody by hand, may have given them clothes for grown people, or none"""
        robe = paper.prints("item", {"gown": "Low Gown"}, BaseItem=gff.Int(16), ArmorPart_Torso=gff.Byte(50), Cloth1Color=gff.Byte(33), Cloth2Color=gff.Byte(44))
        with paper.opened(test_smallgame.world()):
            for race, look, gender, worn, code, was in ((6, 3, 1, "gown", "kid_smock033044", "Low Gown"), (1, 3, 0, "gown", "kid_shirt033044", "Low Gown"), (6, 3, 0, "", None, ""), (6, 6, 1, "gown", "gown", None), (3, 3, 1, "gown", "gown", None)):
                fields = {"Race": gff.Byte(race), "Appearance_Type": gff.Word(look), "Gender": gff.Byte(gender), "Equip_ItemList": gff.List([gff.Struct(kidwear.CHEST, EquippedRes=gff.ResRef(worn))] if worn else [])}
                self.assertEqual(kidwear.fitted(fields, robe), was, (race, look))
                now, = (str(one["EquippedRes"]) for one in fields["Equip_ItemList"])
                self.assertRegex(now, code or r"^kid_shirt\d{6}$")
                self.assertIsNone(kidwear.fitted(fields, robe))  # it stays
                self.assertEqual(set(kidwear.needed(fields)), {f"{now}.uti"} if was is not None else set())
            made, _ = gff.read(io.BytesIO(kidwear.needed({**fields, "Race": gff.Byte(6), "Equip_ItemList": [gff.Struct(kidwear.CHEST, EquippedRes=gff.ResRef("kid_smock033044"))]})["kid_smock033044.uti"]))
            self.assertEqual((int(made["Cloth1Color"]), int(made["Cloth2Color"]), int(made["Leather2Color"])), (33, 44, colors.number("Leather 2", "dark brown", ())))


if __name__ == "__main__":
    unittest.main()
