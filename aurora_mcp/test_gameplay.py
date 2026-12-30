"""Tests of gameplay.gear, and of what wardrobe.py knows about things that somebody wears"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nwn import gff
from nwn.types import FileMagic

import gameplay
import modelbox
import paper
import terrain
import test_smallgame
import wardrobe
import whole
from module_check import load_gff, packed

GAME = bool(modelbox.game())
OURS = {"as_it_is", "nw_death_temple", "nw_goblina_5", "nw_journal_entry"}  # look like a file of the game, but are an argument, a waypoint, and two examples of names
MAGIC = {  # tables of properties with two rows, in numbers of the texts below
    "itempropdef.2da": test_smallgame.table("Name Label SubTypeResRef Cost CostTableResRef Param1ResRef GameStrRef Description", "1 Ability IPRP_ABILITIES 1.2 1 **** 5001 ****", "1 Armor **** 0.9 1 **** 5002 ****"),
    "iprp_abilities.2da": test_smallgame.table("Name Label", "5003 Str"), "iprp_costtable.2da": test_smallgame.table("Name Label ClientLoad", "IPRP_BASE1 Base1 0", "IPRP_BONUSCOST Bonus 0"),
    "iprp_bonuscost.2da": test_smallgame.table("Name Label", "**** ****", "5004 One", "5005 Two")}
TEXTS = {5001: "Enhancement Bonus:", 5002: "Armor Bonus:", 5003: "Strength", 5004: "+1", 5005: "+2"}


def worn(**things):
    """Equip_ItemList of {name of the place: code}"""
    return gff.List([gff.Struct(wardrobe.SLOTS[place.replace("_", " ")][1], EquippedRes=gff.ResRef(code)) for place, code in things.items()])


def world():
    """The small game with a knight in the module, who has a brother of the same kind in the hall with another sword"""
    small = test_smallgame.world()
    strong = gff.List([gff.Struct(0, PropertyName=gff.Word(0), Subtype=gff.Word(0), CostTable=gff.Byte(1), CostValue=gff.Word(2), Param1=gff.Byte(255)), gff.Struct(0, PropertyName=gff.Word(1), Subtype=gff.Word(65535), CostTable=gff.Byte(1), CostValue=gff.Word(1), Param1=gff.Byte(255))])
    look = dict(LastName=whole.words("of Thorn"), ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("nw_wswdg001"))]))
    knight = paper.prints("creature", {"knight": "Aldric"}, **look, Equip_ItemList=worn(chest="nw_aarcl007", right_hand="fang", left_hand="nw_ashlw001", boots="zz_gone"))
    there = gff.Struct(4, Tag=gff.CExoString("GUARD_2"), TemplateResRef=gff.ResRef("knight"), FirstName=whole.words("Aldric"), XPosition=gff.Float(12), YPosition=gff.Float(4.5), **look, Equip_ItemList=worn(chest="nw_aarcl007", right_hand="nw_waxbt001"))
    fang = paper.prints("item", {"fang": "Fang"}, BaseItem=gff.Int(1), PropertiesList=strong)
    there = whole.with_things(there, lambda file: load_gff(small.files[file])[0])  # as the toolset saves an area: all that somebody has is whole in there
    return small.with_files(MAGIC)._replace(texts={**small.texts, **TEXTS}, module={
        "knight.utc": knight["knight.utc"], "fang.uti": fang["fang.uti"], "hall.git": packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([there])}), FileMagic(b"GIT "))})


class Ways(unittest.TestCase):
    def test_a_door_leads_back_to_the_waypoint_beside_a_trigger(self):
        """Whoever comes through a door to a trigger arrives beside it, at a waypoint with a name of its own. That is a way back, and no other waypoint is"""
        text, byte, listed = gff.CExoString, gff.Byte, lambda **rows: packed(gff.Struct(0xFFFFFFFF, **{name.replace("_", " "): gff.List(its) for name, its in rows.items()}), FileMagic(b"GIT "))
        tree = gff.Struct(1, Tag=text("T_TREE"), Type=gff.Int(1), LinkedTo=text("D_HOUSE"), LinkedToFlags=byte(1))
        spots = [gff.Struct(5, Tag=text(tag), XPosition=gff.Float(5), YPosition=gff.Float(5)) for tag in ("WP_T_TREE", "WP_POND")]
        for goal, wrong in (("WP_T_TREE", []), ("WP_POND", ["one way: trigger 'T_TREE' in forest leads to door 'D_HOUSE', which doesn't lead back to it"])):
            door = gff.Struct(8, Tag=text("D_HOUSE"), LinkedTo=text(goal), LinkedToFlags=byte(2))
            links, problems = gameplay.transitions({"village.git": listed(Door_List=[door]), "forest.git": listed(TriggerList=[tree], WaypointList=spots)})
            self.assertEqual((len(links), problems), (2, wrong))


class NamedInOurCode(unittest.TestCase):
    @unittest.skipUnless(GAME, "needs the installed game")
    def test_every_file_of_the_game_that_we_name_is_there(self):
        """A shop that a guide says to copy, and the crates before a secret door, were files that the game never had"""
        there = {name.lower().rpartition(".")[0] for name in terrain.game_files()}
        begins = {name[:size] for name in there for size in range(4, len(name))}  # some are named without their number
        folder, unknown = Path(__file__).resolve().parent, {}
        for path in (*folder.glob("*.py"), *folder.glob("libraries/*/*.py"), *folder.glob("guides/*.md"), *folder.glob("libraries/*/guides/*.md")):
            if not path.name.startswith("test_"):
                for _, name in re.findall(r"""(["'`])((?:plc|nw|x[0-3]|tm_pl|dag|tnp|as_[a-z]{2}|al_[a-z]{2})_[a-z0-9_]*[a-z0-9])\1""", path.read_text("utf-8")):
                    if name not in there and name not in begins and name not in OURS:
                        unknown.setdefault(name, path.name)
        self.assertEqual(unknown, {})


class Gear(unittest.TestCase):
    def test_somebody_is_asked_what_they_wear(self):
        """Place by place, from head to foot, for the blueprint and for each one who was placed and has something else"""
        with paper.opened(world()) as module, mock.patch.object(wardrobe, "TELLS", [lambda place, item, haks: "Heavy" if place == "chest" else ""]):
            said, = module.call("inspect_module", name="Aldric")
            self.assertEqual(said.splitlines(), [
                "Aldric of Thorn, blueprint knight, from head to foot:", "- chest: Full Plate (nw_aarcl007). Heavy", "- boots: zz_gone, which is NOT THERE: neither in the module, nor in its haks, nor in the game",
                "- right hand: Fang (fang, longsword). Enhancement Bonus: Strength +2, Armor Bonus: +1", "- left hand: Large Shield (nw_ashlw001)",
                "- nothing: head, neck, cloak, arms, left ring, right ring, belt, arrows, bolts, bullets", "- in the pack: nw_wswdg001",
                "Aldric of Thorn, in hall at 12.0, 4.5, from head to foot:", "- chest: Full Plate (nw_aarcl007). Heavy", "- right hand: Battleaxe (nw_waxbt001)",
                "- nothing: head, neck, cloak, arms, left ring, right ring, belt, boots, left hand, arrows, bolts, bullets", "- in the pack: nw_wswdg001"])
            for name in ("the knight", "aldric of thorn", "Thorn", "KNIGHT"):
                self.assertEqual(module.call("inspect_module", name=name), [said], name)
            self.assertNotIn("blueprint", module.call("inspect_module", name="guard_2")[0])
            self.assertIn("not in the saved module", module.call("inspect_module", name="Berta")[0])

    @unittest.skipUnless(GAME, "needs the installed game")
    def test_magic_is_told_in_the_words_of_the_game(self):
        for code, magic in (("nw_it_mring001", ["Armor Bonus: +1"]), ("nw_it_mbracer001", ["Enhancement Bonus: Dexterity +1"]), ("nw_wswls001", [])):
            self.assertEqual(wardrobe.magic_of(wardrobe.blueprint(code, {}, ())), magic, code)

    def test_a_dagger_is_no_henchmans(self):
        """The first "Dagger" of the game's palette is one that a henchman wants back, which can't be sold"""
        row = lambda code, tab="Standard": {"path": ["Weapons", "Dagger"], "resref": code, "tab": tab}
        self.assertEqual([wardrobe.found("dagger", [*some])["resref"] for some in ((row("nw_hen_gri3qt"), row("nw_wswdg001")), (row("nw_wswdg001"), row("mine", "Custom")), (row("nw_hen_gri3qt"),))], ["nw_wswdg001", "mine", "nw_hen_gri3qt"])
        self.assertIsNone(wardrobe.found("dagger", []))

    def test_an_item_of_the_module_comes_before_what_its_name_means_elsewhere(self):
        """A module with a "Robe" of its own: whoever should wear it got the robe of a conjurer"""
        game, own = [{"path": ["Armor", name], "resref": code, "tab": "Standard"} for name, code in (("Conjurer's Robe", "nw_cloth005"), ("Longsword", "nw_wswls001"))], {"path": ["Special", "Robe"], "resref": "templerobe", "tab": "Custom"}
        self.assertEqual([wardrobe.found("robe", rows)["resref"] for rows in (game, [*game, own])], ["nw_cloth005", "templerobe"])
        wear = wardrobe.understood("a dark red robe", [*game, own])
        self.assertEqual((wear.row["resref"], wear.slot, bool(wear.dyes)), ("templerobe", None, True))
        self.assertEqual(wardrobe.found("sword", [*game, own | {"resref": "sword"}])["resref"], "nw_wswls001")  # its file name alone is nobody's word for it


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    unittest.main()
