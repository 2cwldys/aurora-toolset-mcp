"""Tests of settings without the toolset's windows: sheets.py, and what it takes them from, fieldbook.py, itemeffects.py and templates.py. None of them needs the game: its tables are a few small ones here. Numbers
of which a test says that the toolset has them came out of it, when the same was asked of it once"""
import functools
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402
from nwn.gff import Byte, Dword, Float, Int, ResRef, Short, Word  # noqa: E402
from nwn.types import FileMagic, Gender, GenderedLanguage, Language  # noqa: E402

import aurora_mcp  # noqa: E402
import colors  # noqa: E402
import fieldbook  # noqa: E402
import itemeffects  # noqa: E402
import palette  # noqa: E402
import paper  # noqa: E402
import reckoning  # noqa: E402
import templates  # noqa: E402
import test_guests  # noqa: E402
import test_outlines  # noqa: E402
import test_smallgame  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from test_smallgame import table  # noqa: E402

NOBODY = 0xFFFFFFFF
TEXTS = {3001: "Vampire", 3002: "Half-Dragon, Silver", 3003: "Lich", 3010: "Damage Bonus", 3011: "Cold", 3012: "Fire", 3013: "1d6 Damage", 3014: "2 Damage", 3015: "Haste", 3016: "Only Visual", 3020: "Hide", 3021: "Ride"}
TABLES = {
    "placeables": table("Label StrRef ModelName LightColor LightOffsetX LightOffsetY LightOffsetZ", *(f"{name} {name} {model} **** 0 0 0" for name, model in (("Barrel", "plc_a07"), ("Chest_1", "plc_a08"), ("Chest_2", "plc_a09"), ("Well", "plc_b01")))),
    "portraits": table("BaseResRef Sex", "**** 4", "hu_m_01_ 0", "plc_a08_ 4", "PLC_A09_ 4"), "traps": table("Label TrapName", "Spike Minor_Spike_Trap", "Fire Deadly_Fire_Trap"), "bodybag": table("LABEL Name", "Default ****", "Bag Leather_Bag"),
    "encdifficulty": table("LABEL STRREF VALUE", "Easy **** 1", "Hard **** 5"), "waypoint": table("LABEL STRREF RESREF", "Default **** gi_waypoint01", "Map **** gi_waypoint02"), "ranges": table("Label Name", "Short ****", "Long ****"),
    "creaturespeed": table("Label Name 2DAName WALKRATE", "PC **** PLAYER 2", "Slow **** SLOW 1", "Fast **** FAST 3"), "skyboxes": table("LABEL", "None", "Grass_Clear"), "soundeax": table("Label Description", "None ****", "Hall ****"),
    "skills": table("Label Name", "Hide 3020", "Ride 3021"), "crtemplates": table("NAME STRREF", "Vampire 3001", "HalfDragon1 3002", "HalfDragon2 3002", "Lich 3003"),
    "itempropdef": table("Name SubTypeResRef Cost CostTableResRef Param1ResRef", "3010 iprp_dmg 1 1 ****", "3015 **** 5 **** ****", "3016 **** 0 **** ****"), "itemprops": table("0_Melee 1_Ranged StringRef Label", "1 0 **** ****", "1 1 **** ****", "0 1 **** ****"),
    "iprp_dmg": table("Name Label", "3011 Cold", "3012 Fire", "**** Sonic"), "iprp_costtable": table("Name Label", "**** none", "iprp_damage damage"), "iprp_damage": table("Name Cost", "3014 1", "3013 2")}
VAMPIRE = b"[Template]\r\nSTR=6\r\nBONUSAC=6\r\nNEWHD=12\r\nALIGNGOODEVIL=0\r\nNEWRACE=Aberration\r\nSUBRACESTRREF=3001\r\nFEATCOUNT=1\r\nFEATLABEL1=Dodge\r\nSKILLCOUNT=1\r\nSKILLLABEL1=Hide\r\nSKILLRANK1=8\r\n" \
          b"SPECIALABILITYCOUNT=1\r\nSPECIALABILITYLABEL1=Cone_of_Acid\r\nSPECIALABILITYCASTERLEVEL1=5\r\nCQUALITIES=NW_HIDE_A\r\nCWSLASH=nw_claw\r\n"
MAGIC = lambda what, about=0, much=0: gff.Struct(0, PropertyName=Word(what), Subtype=Word(about), CostTable=Byte(1), CostValue=Word(much), Param1=Byte(255), Param1Value=Byte(0), ChanceAppear=Byte(100))
GAME = {f"{name}.2da": data for name, data in TABLES.items()} | {"tmlt_vampire.ini": VAMPIRE, "tmlt_lich.ini": VAMPIRE.replace(b"NW_HIDE_A", b"nw_hide_b").replace(b"CWSLASH", b"CWALL")}
for code, magic in (("nw_hide_a", MAGIC(0, 0, 1)), ("nw_hide_b", MAGIC(1)), ("nw_claw", MAGIC(0, 1, 0))):
    GAME |= {name: data for name, data in paper.prints("item", {code: code}, BaseItem=Int(0), PropertiesList=gff.List([magic])).items() if name.endswith(".uti")}


def wider(data, **more):
    """The same table with these columns behind the others, and one value for all rows"""
    head, *rows = data.decode().split("\r\n")[2:-1]
    return "\r\n".join(["2DA V2.0", "", f"{head} {' '.join(more)}", *(f"{row} {' '.join(map(str, more.values()))}" for row in rows), ""]).encode()


def text(said, **others):
    """In English, and in others such as german"""
    return gff.CExoLocString(Dword(NOBODY), {GenderedLanguage(Language[name.upper()], Gender.MALE): one for name, one in ({"english": said} | others).items() if one})


def told(field):
    return palette.spoken(field)


def blueprint(kind, code, **fields):
    return {f"{code}.{kind}": packed(gff.Struct(NOBODY, TemplateResRef=ResRef(code), Tag=gff.CExoString(code.upper()), **fields), FileMagic(f"{kind.upper()} ".encode()))}


CHEST = dict(LocName=text("Chest"), Appearance=Dword(1), Portrait=ResRef("po_plc_a08_"), HasInventory=Byte(1), Hardness=Byte(5), HP=Short(15), CurrentHP=Short(15))
BLADE = dict(LocalizedName=text("Old Blade"), BaseItem=Int(0), ModelPart1=Byte(11), ModelPart2=Byte(11), ModelPart3=Byte(11), StackSize=Word(1), PropertiesList=gff.List([]))
SHIRT = dict(LocalizedName=text("Quilted Shirt"), BaseItem=Int(2), **{f"ArmorPart_{part}": Byte(1) for part in ("Torso", "LThigh", "RThigh", "Pelvis")})
STANDS = {"Placeable List": ("chest", CHEST, "X Y"), "WaypointList": ("spot", dict(LocalizedName=text("Spot")), "XPosition YPosition"), "TriggerList": ("snare", dict(LocalizedName=text("Snare"), Type=Int(0)), "XPosition YPosition"),
          "SoundList": ("noise", dict(LocName=text("Noise"), Looping=Byte(0), Positional=Byte(1), Priority=Byte(7)), "XPosition YPosition")}


@functools.cache
def hall():
    """{name: bytes}: a room with a chest, a spot, a trigger and a sound in it, each with a note of its maker, and their blueprints"""
    with paper.opened(test_smallgame.world()) as home:
        home.call("new_area", name="Hall", tileset="tkeep", width=4, height=4)
        files = dict(home.check.kept)
    root, kind = load_gff(files["hall.git"])
    notes, its = load_gff(files["hall.gic"])
    for name, (code, fields, where) in STANDS.items():
        root[name] = gff.List([gff.Struct(whole.LISTS[name], TemplateResRef=ResRef(code), Tag=gff.CExoString(f"{code.upper()}_{n}"), **fields, **{side: Float(10 + 4 * n) for side in where.split()}, **({"Bearing": Float(0)} if name == "Placeable List" else {}))
                               for n in (1, 2)])
        notes[name] = gff.List([gff.Struct(whole.LISTS[name], Comment=gff.CExoString(f"note {n}")) for n in (1, 2)])
        files |= blueprint({"SoundList": "uts", "TriggerList": "utt", "WaypointList": "utw"}.get(name, "utp"), code, **fields)
    return files | {"hall.git": packed(root, kind), "hall.gic": packed(notes, its)} | blueprint("uti", "blade", **BLADE) | blueprint("uti", "quilted", **SHIRT)


def guests():
    """The made-up game in which without_toolset.py plays: what the guests have, what an item can do, and the two triggers of the palette that are no traps"""
    return with_powers(test_guests.world()).with_files(test_outlines.triggers())


def with_powers(small):
    """The same game, in which weapons can have a few powers"""
    return small.with_files({f"{name}.2da": TABLES[name] for name in ("itempropdef", "itemprops", "iprp_dmg", "iprp_costtable", "iprp_damage")} | {"baseitems.2da": wider(small.files["baseitems.2da"], StorePanel=1, PropColumn=0)}
                            )._replace(texts={**small.texts, **TEXTS})


def world():
    small = test_smallgame.world()
    return small.with_files(GAME | {"baseitems.2da": wider(small.files["baseitems.2da"], StorePanel=1, PropColumn=0), "classes.2da": wider(small.files["classes.2da"], Package=0),
                                    "packages.2da": table("Label ClassID Attribute", "Mage 1 INT")})._replace(texts={**small.texts, **TEXTS}, module=hall())


class OnTables(unittest.TestCase):
    def setUp(self):
        self.home = self.enterContext(paper.opened(world()))
        self.on = fieldbook.On(self.home.check.kept, ())

    def made(self, kind, values, **fields):
        new = gff.Struct(NOBODY, **fields)
        fieldbook.set_in(kind, new, values, self.on)
        return new


class Named(OnTables):
    """fieldbook.py: what a name in a window stands for"""
    def test_a_setting_has_the_name_in_the_window_and_those_that_people_use(self):
        for name in ("Hit Points", "hitpoints", "HP", "eHP"):
            self.assertEqual(self.made("placeable", {name: 40}), {"HP": 40, "CurrentHP": 40}, name)
        for name in ("Locked", "xbLocked", "Lock"):
            self.assertEqual(self.made("door", {name: "yes"}), {"Locked": 1}, name)
        self.assertEqual(self.made("creature", {"OnSpawn": "", "cbPerceptionRange": "long"}), {"ScriptSpawn": "", "PerceptionRange": 1})
        self.assertEqual(self.made("placeable", {"No Interrupt": True, "Interruptable": True}), {"Interruptable": 0}, "The box in the window asks the opposite of what the file has, and people name either")

    def test_a_wrong_value_changes_nothing_and_says_what_there_is(self):
        chest = gff.Struct(NOBODY, HP=Short(5))
        for values, why in (({"HP": 10, "Colour": "red"}, r"No setting called 'Colour'\. Nothing was changed\. There are: Basic: Name, Tag"), ({"HP": 10, "Hardness": 900}, "Hardness = 900: it goes from 0 to 250, not 900"), ({"HP": 10, "Hardness": "soft"}, "it is a number, not 'soft'"),
                            ({"HP": 10, "Locked": "maybe"}, "either yes or no"), ({"HP": 10, "Appearance": "Ship"}, "there is no.*'Ship'. There are: Barrel; Chest 1; Chest 2; Well"), ({"HP": 10, "Appearance": "chest"}, "several fit 'chest'. There are: Chest"),
                            ({"HP": 10, "Appearance": 99}, "there is no row 99"), ({"HP": 10, "OnUsed": "a name that is far too long"}, "1 to 16 letters"), ({"HP": 10, "Add Items": "Golden Goose"}, "Golden Goose"), ({"HP": 10, "Variables": "seven"}, "is no variable")):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, f"(?s)(?=.*{why}).*Nothing was changed"):
                fieldbook.set_in("placeable", chest, values, self.on)
            self.assertEqual(chest, {"HP": 5})

    def test_a_number_is_the_whole_number(self):
        """"5/-" was refused as fitting several: Resist 5 / - and Resist 50 / -"""
        rows = [(1, ["Resist 50 / -"]), (2, ["Resist 5 / -"]), (3, ["Resist 100 / -"])]
        for said, row in (("5/-", 2), ("resist 5", 2), ("50/-", 1)):
            self.assertEqual(fieldbook.pick(said, rows, numbers=False), row, said)
        with self.assertRaisesRegex(ValueError, "there is no '10'"):  # not the 100
            fieldbook.pick("10", rows, numbers=False)

    def test_what_is_missing_yet_is_said_and_set(self):
        self.assertEqual(self.made("door", {"OnOpen": "gate_open", "Conversation": "gate_talk", "Destination Tag": "Cellar"}, LinkedToFlags=Byte(0)),
                         {"OnOpen": "gate_open", "Conversation": "gate_talk", "LinkedTo": "Cellar", "LinkedToFlags": 1})
        self.assertEqual([note.split(":")[0] for note in self.on.notes], ["There is no script gate_open yet", "There is no conversation gate_talk yet", "No door and no waypoint has the tag Cellar yet"])
        self.on.notes.clear()
        self.assertEqual((self.made("door", {"Destination Tag": "SPOT_1"})["LinkedToFlags"], self.on.notes), (2, []), "It is a waypoint, and the file says which of them it is")

    def test_words_in_other_languages_stay(self):
        """The toolset only shows one of them. A name that is a text of the game keeps its number, too: the game looks at that where there are no words"""
        named = self.made("placeable", {"Name": "Old Chest"}, LocName=gff.CExoLocString(Dword(3001), {GenderedLanguage(Language.GERMAN, Gender.MALE): "Truhe"}))["LocName"]
        self.assertEqual((int(named.strref), [*named.entries.values()]), (3001, ["Old Chest"]))
        named = self.made("placeable", {"Name": "Old Chest"}, LocName=text("Chest", german="Truhe"))["LocName"]
        self.assertEqual([*named.entries.values()], ["Old Chest", "Truhe"])
        self.assertEqual(int(self.made("placeable", {"Name": ""}, LocName=gff.CExoLocString(Dword(3001), dict(text("x").entries)))["LocName"].strref), NOBODY, "Without a word the old text of the game would be back")

    def test_buttons_of_which_only_one_is_in(self):
        ware = gff.List([gff.Struct(97869, BaseItem=Int(2))])
        self.assertEqual(self.made("merchant", {"Store will ONLY buy the following items": True}, WillNotBuy=ware), {"WillNotBuy": [], "WillOnlyBuy": ware})
        self.assertEqual(self.made("merchant", {"Has Limited Gold": True, "Will Identify Items": False}, StoreGold=Int(-1), IdentifyPrice=Int(90)), {"StoreGold": 1000, "IdentifyPrice": -1})
        self.assertEqual(self.made("sound", {"Play at night": True}), {"Times": 2, "Hours": 0})
        self.assertEqual(self.made("sound", {"8 PM": True, "9 PM": True}, Times=Byte(3)), {"Times": 0, "Hours": 3 << 20})
        self.assertEqual(self.made("sound", {"Hours": "22 to 1, 5"})["Hours"], 1 << 22 | 1 << 23 | 1 | 1 << 5)
        with self.assertRaisesRegex(ValueError, "say which of its kind shall be chosen instead"):
            self.made("sound", {"Play at night": False})

    def test_the_shape_of_a_part_stands_twice_in_an_item(self):
        """The second number is the one that counts, for there are more than 255 shapes. A name of a field has 16 letters at most, so the toolset cuts off the last one of a thigh"""
        self.assertEqual(self.made("item", {"Top": 30, "Top Color": 2, "Bottom Color": 3}, ModelPart1=Byte(11), ModelPart3=Byte(11), xModelPart3=Word(61)), {"ModelPart1": 13, "xModelPart1": 13, "ModelPart3": 302 & 255, "xModelPart3": 302})
        thighs = self.made("item", {"Thighs": 300})
        self.assertEqual(thighs, {"ArmorPart_LThigh": 44, "xArmorPart_LThig": 300, "ArmorPart_RThigh": 44, "xArmorPart_RThig": 300})
        self.assertLessEqual(max(map(len, thighs)), 16)
        self.assertEqual(self.made("item", {"cbTorso": "Part 003"}), {"ArmorPart_Torso": 3, "xArmorPart_Torso"[:16]: 3})  # as the toolset's list has it, and change_armor with it

    def test_whoever_comes_is_called_by_name(self):
        """Several creatures of the game are called Goblin. All but the first stood there as nw_goblinb"""
        rows = [{"resref": code, "path": ["Humanoids", name], "tab": "Standard"} for code, name in (("nw_goblina", "Goblin"), ("nw_goblinb", "Goblin"), ("NW_WOLF", "Wolf, gray"))]
        its = {"CreatureList": [{"ResRef": "nw_goblina"}, {"ResRef": "nw_goblinb", "SingleSpawn": 1}, {"ResRef": "nw_wolf"}, {"ResRef": "nobody_has_it"}]}
        with mock.patch.object(fieldbook.palette, "rows", lambda *_: rows):
            ask = fieldbook.beasts.asks
            self.assertEqual(ask.now(its, "CreatureList", fieldbook.On({})), [["nw_goblina", "Goblin", 1, []], ["nw_goblinb", "Goblin", 1, ["single"]], ["nw_wolf", "Wolf, gray", 1, []],
                                                                                                    ["nobody_has_it", "nobody_has_it", 1, []]])

    def test_things_lie_beside_each_other_in_a_bag(self):
        """A shape is one square wide and two high here. Ten of them fill the first row"""
        chest = self.made("placeable", {"Has Inventory": "11 blade, quilted (drops)"})
        self.assertEqual([(str(one["InventoryRes"]), int(one["Repos_PosX"]), int(one["Repos_Posy"]), one.get("Dropable")) for one in chest["ItemList"]][9:], [("blade", 9, 0, None), ("blade", 0, 2, None), ("quilted", 1, 2, 1)])
        self.assertEqual([one.struct_id for one in chest["ItemList"]], [*range(12)])
        fieldbook.set_in("placeable", chest, {"Remove Items": "10 Old Blades"}, self.on)
        self.assertEqual([(str(one["InventoryRes"]), int(one["Repos_PosX"])) for one in chest["ItemList"]], [("blade", 0), ("quilted", 1)])
        fieldbook.set_in("placeable", chest, {"Has Inventory": False}, self.on)
        self.assertEqual(chest, {"HasInventory": 0})

    def test_each_ware_has_its_page_in_a_shop(self):
        """All of them are weapons here. The table says 1 for these, and the toolset puts them on the page that has the number 4"""
        shop = self.made("merchant", {"Inventory": "blade x2, quilted (infinite)"})
        self.assertEqual([(page.struct_id, [(str(one["InventoryRes"]), one.get("Infinite")) for one in page.get("ItemList", ())]) for page in shop["StoreList"]], [(0, []), (1, []), (2, []), (3, []), (4, [("blade", None)] * 2 + [("quilted", 1)])])

    def test_variables_have_the_kind_that_their_value_has(self):
        chest = self.made("placeable", {"Variables": "nForm = 1, sTreasure = 'Chief, the great', fHigh = 2, sCode = 12, sRoom = '12'"})
        self.assertEqual({str(one["Name"]): (int(one["Type"]), one["Value"]) for one in chest["VarTable"]}, {"nForm": (1, 1), "sTreasure": (3, "Chief, the great"), "fHigh": (2, 2.0), "sCode": (1, 12), "sRoom": (3, "12")})
        self.assertEqual([one for one in self.on.notes if "begins with s" in one], ["LOOK: sCode begins with s as texts do, and holds a number now. In quotes it is a text: sCode = '12'"])
        fieldbook.set_in("placeable", chest, {"Variables": "nForm = none"}, self.on)
        self.assertEqual([str(one["Name"]) for one in chest["VarTable"]], ["sTreasure", "fHigh", "sCode", "sRoom"])


class Closed(OnTables):
    """What the toolset does besides when a window is closed with OK"""
    def closed(self, kind, **fields):
        return fieldbook.closed(kind, gff.Struct(NOBODY, **fields), self.on)

    def test_a_thing_has_all_that_the_game_knows_today(self):
        for kind, before, after in (("item", {"ModelPart1": Byte(61)}, {"ModelPart1": 61, "Cursed": 0, "xModelPart1": 61}), ("item", {"ArmorPart_LThigh": Byte(5)}, {"ArmorPart_LThigh": 5, "Cursed": 0, "ArmorPart_Robe": 0, "xArmorPart_LThig": 5, "xArmorPart_Robe": 0}),
                                    ("door", {"GenericType": Byte(1)}, {"GenericType_New": 1}), ("waypoint", {}, {"Appearance": 1}), ("merchant", {}, {"WillNotBuy": [], "WillOnlyBuy": []}), ("placeable", {"Portrait": ResRef("po_plc_a09_")}, {"PortraitId": 3, "Static": 0, "BodyBag": 0}),
                                    ("placeable", {"Portrait": ResRef("po_my_own_")}, {"Portrait": "po_my_own_", "Static": 0, "BodyBag": 0})):  # one that no table lists has no number
            with self.subTest(kind=kind, before=before):
                self.assertEqual(self.closed(kind, **before), after)
        man = self.closed("creature", Wings=Byte(3), Tail=Byte(0), DecayTime=Dword(8000), SkillList=gff.List([gff.Struct(0, Rank=Byte(4))]))
        self.assertEqual(man, {"DecayTime": 8000, "IsImmortal": 0, "Lootable": 0, "StartingPackage": 0, "Wings_New": 3, "Tail_New": 0, "SkillList": [{"Rank": 4}, {"Rank": 0}]})

    def test_how_loud_a_sound_is_among_all_others(self):
        self.assertEqual([int(self.closed("sound", Looping=Byte(loops), Positional=Byte(there), Priority=Byte(7))["Priority"]) for loops, there in ((1, 0), (1, 1), (0, 0), (0, 1))], [2, 3, 19, 20])  # the toolset has these numbers

    def test_a_new_look_brings_its_picture(self):
        """A barrel that has become a chest showed the barrel to whoever looked at it more closely"""
        looks = lambda **values: {key: value for key, value in self.made("placeable", values, Portrait=ResRef("po_plc_a08_"), PortraitId=Word(2)).items() if key != "Appearance"}
        self.assertEqual(looks(Appearance="Chest 2"), {"PortraitId": 3})
        self.assertEqual(looks(Appearance="Well"), {"Portrait": "po_plc_a08_", "PortraitId": 2}, "This look has no picture, so the old one stays")
        self.assertEqual(looks(Portrait="hu_m_01_", Appearance="Chest 2"), {"PortraitId": 1}, "A picture that somebody names counts, whatever was named first")


class Tools(unittest.TestCase):
    """The tools themselves, on a module that is open as files, and what is in it once it is saved"""
    def setUp(self):
        self.home = self.enterContext(paper.opened(world()))
        self.home.on_disk = dict(self.home.check.kept)

    def fields(self, file):
        self.home.rounded_off()
        return load_gff(self.home.check.kept[file])[0]


class InAModule(Tools):
    def set(self, what, **more):
        return "\n".join(map(str, self.home.call("set_properties", what=what, **more)))

    def thing(self, tag, rows="Placeable List"):
        root = self.fields("hall.git")
        return next(one for one in root[rows] if str(one["Tag"]) == tag)

    def notes(self, rows="Placeable List"):
        return [str(one.get("Comment")) for one in self.fields("hall.gic")[rows]]

    def test_a_placed_thing_is_changed_and_its_blueprint_is_not(self):
        said = self.set("Hall > CHEST_1", values={"Hardness": 9, "Comments": "Mind the lid", "Locked": True})
        self.assertIn("Set and saved: Hardness = 9, Comments = Mind the lid, Locked = True", said)
        self.assertEqual([int(self.thing(tag)["Hardness"]) for tag in ("CHEST_1", "CHEST_2")], [9, 5])
        self.assertEqual(int(self.fields("chest.utp")["Hardness"]), 5)
        self.assertEqual((self.notes(), "Comment" in self.thing("CHEST_1")), (["Mind the lid", "note 2"], False))
        self.assertNotIn("Comment", self.fields("hall.are"))

    def test_a_note_goes_with_its_thing(self):
        """In the file it has no name on it: the third note belongs to the third thing"""
        root, kind = load_gff(self.home.check.kept["hall.git"])
        del root["Placeable List"][0]
        self.home.check.kept["hall.git"] = packed(root, kind)
        self.set("Hall > CHEST_2", values={"Hardness": 9})
        self.assertEqual(self.notes(), ["note 2"])

    def test_notes_go_with_their_things_when_a_room_is_furnished_anew(self):
        """A chest had the note about the bed that was taken away"""
        work = aurora_mcp.jobs()
        plan = work.plan()
        root, kind = load_gff(plan.drv.check.kept["hall.git"])
        del root["Placeable List"][0]
        plan.drv.check.kept["hall.git"] = packed(root, kind)
        work.brought(plan, "hall")
        self.assertEqual([str(one.get("Comment")) for one in load_gff(self.home.check.kept["hall.gic"])[0]["Placeable List"]], ["note 2"])

    def test_the_picture_of_a_thing_that_was_brought_in_stays(self):
        """Its blueprint calls it by its name. Beside that stood the number of none, and the toolset believed the number. With the name alone it wrote the number of none itself"""
        for what, values in (("Hall", {"No Rest": True}), ("Hall > CHEST_1", {"Hardness": 9})):
            self.set(what, values=values)
            self.assertEqual({key: value for key, value in self.thing("CHEST_1").items() if "Portrait" in key}, {"PortraitId": 2})

    def test_a_trigger_is_as_the_toolset_leaves_it(self):
        self.set("Hall > SNARE_1", values={"Trigger Type": "Trap", "Trap Type": "Deadly Fire Trap"})
        its = self.thing("SNARE_1", "TriggerList")
        self.assertEqual([int(its[key]) for key in ("Type", "TrapFlag", "TrapType", "LoadScreenID", "PortraitId", "TrapDetectable")], [2, 1, 1, 0, 0, 1])

    def test_a_thing_is_turned_half_a_turn_at_most(self):
        for facing, bearing in (("west", -math.pi / 2), ("east", math.pi / 2), ("north", None), (30, None)):
            self.set("Hall > CHEST_1", values={"Facing": facing})
            way = float(self.thing("CHEST_1")["Bearing"])
            self.assertLessEqual(abs(way), math.pi + 0.001)
            if bearing:
                self.assertAlmostEqual(abs(way), abs(bearing), 3)

    def test_the_settings_of_an_area_stand_in_two_files(self):
        self.set("Hall", values={"Music, Day": "ambientmusic_7", "No Rest": True, "Shadow Opacity": 40, "Name": "Great Hall"})
        ground, its = (self.fields(f"hall.{part}") for part in ("are", "git"))
        self.assertEqual((int(its["AreaProperties"]["MusicDay"]), int(ground["NoRest"]), int(ground["ShadowOpacity"]), told(ground["Name"])), (7, 1, 40, "Great Hall"))
        self.assertIs(type(ground["ShadowOpacity"]), Byte)
        self.assertNotIn("MusicDay", ground)

    def test_a_mood_writes_each_number_as_the_toolset_does(self):
        """The shadow was a number of four bytes, where the file has one"""
        self.set("Hall", values={"Mood": "stormy night"})
        ground = self.fields("hall.are")
        self.assertEqual({name for name, usual in whole.ARE.items() if usual is not None and name in ground and type(ground[name]) is not type(usual) and not isinstance(usual, list)}, set())

    def test_the_module_has_settings_too(self):
        self.set("module", values={"XP Scale": 25, "Dawn Start Hour": 5, "Description": "A lamp shop", "OnModuleLoad": ""})
        info = self.fields("module.ifo")
        self.assertEqual((int(info["Mod_XPScale"]), int(info["Mod_DawnHour"]), told(info["Mod_Description"])), (25, 5, "A lamp shop"))

    def test_where_players_begin_is_set_at_each_pace(self):
        """In fast mode, and where all of a call comes in together, it ended with an AttributeError: the call is played on a stage first, and nobody can paint the start there"""
        self.home.call("shape_terrain", area="Hall", steps=[{"do": "paint", "what": "Floor", "box": [0, 0, 4, 4]}])
        for fast in (False, True):
            with self.subTest(fast=fast):
                aurora_mcp.fast_mode(fast)
                said = self.set("module", values={"Name": f"Fast: {fast}", "Start": f"Hall at CHEST_{1 + fast}, facing south"})
                info = load_gff(self.home.check.kept["module.ifo"])[0]
                self.assertIn("Players begin in Hall at", said)
                self.assertEqual((told(info["Mod_Name"]), str(info["Mod_Entry_Area"]), round(float(info["Mod_Entry_Dir_Y"]))), (f"Fast: {fast}", "hall", -1))
                self.assertLess(math.dist((float(info["Mod_Entry_X"]), float(info["Mod_Entry_Y"])), (14 + 4 * fast,) * 2), 3)

    def test_two_things_on_one_spot_are_told_apart_at_each_pace(self):
        """A candle on a table: played on a stage first, whichever stood nearest to the spot was changed, and that was the first one of both"""
        for fast in (False, True):
            with self.subTest(fast=fast):
                aurora_mcp.fast_mode(False)
                self.set("Hall > CHEST_2", values={"X": 14, "Y": 14, "Name": "Candle", "Tag": "CHEST_2"})
                aurora_mcp.fast_mode(fast)
                self.set("Hall > CHEST_2", values={"Tag": "CANDLE"})
                self.set("Hall > CANDLE", values={"X": 20})
                self.assertEqual([(str(one["Tag"]), told(one["LocName"]), float(one["X"])) for one in self.fields("hall.git")["Placeable List"]], [("CHEST_1", "Chest", 14), ("CANDLE", "Candle", 20)])
                self.set("Hall > CANDLE", values={"Tag": "CHEST_2"})

    def test_what_belongs_to_a_place_goes_along_at_each_pace(self):
        """Where the creatures of an encounter appear is counted from the corner of the area. On a stage they stayed behind, and a crate that was made larger there stayed as it was in the game, for static scenery can't grow"""
        root, kind = load_gff(self.home.check.kept["hall.git"])
        root["Encounter List"] = gff.List([gff.Struct(7, Tag=gff.CExoString("RATS"), LocalizedName=text("Rats"), TemplateResRef=ResRef("rats"), XPosition=Float(10), YPosition=Float(12), ZPosition=Float(0),
                                                      SpawnPointList=gff.List([gff.Struct(5, X=Float(11), Y=Float(13), Z=Float(0), Orientation=Float(0))]))])
        self.home.check.kept["hall.git"] = packed(root, kind)
        for fast in (False, True):
            with self.subTest(fast=fast):
                aurora_mcp.fast_mode(False)
                self.set("Hall > CHEST_1", values={"Static": True})
                aurora_mcp.fast_mode(fast)
                self.set("Hall > RATS", values={"X": 20 + fast, "Y": 12})
                self.assertEqual([[float(point[side]) for side in "XY"] for point in self.thing("RATS", "Encounter List")["SpawnPointList"]], [[21 + fast, 13]])
                self.assertIn("Chest: not static any more", self.set("Hall > CHEST_1", values={"Scale": 1.5 + fast}))
                self.assertEqual(int(self.thing("CHEST_1")["Static"]), 0)

    def test_a_sound_is_moved_like_all_else_at_each_pace(self):
        """No window of the toolset says where it stands, only the mouse moves it there. In the files it stands as all others do"""
        for fast in (False, True):
            with self.subTest(fast=fast):
                aurora_mcp.fast_mode(fast)
                self.set("Hall > NOISE_1", values={"X": 22 + fast, "Y": 24.5})
                self.assertEqual([float(self.thing("NOISE_1", "SoundList")[f"{side}Position"]) for side in "XY"], [22 + fast, 24.5])
                self.set("Hall > NOISE_1", values={"Next To": "CHEST_1"})
                self.assertLess(math.dist([float(self.thing("NOISE_1", "SoundList")[f"{side}Position"]) for side in "XY"], (14, 14)), 3)
                for what, why in (("NOISE_1", "A sound has no front and no size of its own. X and Y move it"), ("SNARE_1", "A trigger has no front and no size of its own, for it is a piece of ground")):
                    with self.assertRaisesRegex(Exception, why):
                        self.set(f"Hall > {what}", values={"Facing": "south"})

    def test_a_look_that_is_written_whole_is_done_at_each_pace(self):
        """Played on a stage first, a new skin ended with an AttributeError: nothing was left for a window, and what nobody had asked for was looked for there. The page of the previews called it a fault"""
        root, kind = load_gff(self.home.check.kept["hall.git"])
        tom = load_gff(aurora_mcp.found_file("nw_commale.utc", ())[0])[0]
        root["Creature List"] = gff.List([gff.Struct(4, **{**tom, "Tag": gff.CExoString("TOM"), "XPosition": Float(5), "YPosition": Float(5), "ZPosition": Float(0), "XOrientation": Float(0), "YOrientation": Float(1)})])
        self.home.check.kept["hall.git"] = packed(root, kind)
        for fast in (False, True):
            with self.subTest(fast=fast):
                aurora_mcp.fast_mode(fast)
                self.assertNotIn("fault", self.set("Hall > TOM", values={"Skin": 5 + fast, "Tag": "TOM"}))
                self.assertEqual(int(self.thing("TOM", "Creature List")["Color_Skin"]), 5 + fast)

    def test_a_new_blueprint_and_its_copies(self):
        said = "\n".join(map(str, self.home.call("edit_blueprint", name="strongbox", copy_of="chest", values={"Name": "Strongbox", "Hardness": 20, "Appearance": "Chest 2"})))
        self.assertIn("Saved strongbox", said)
        new = self.fields("strongbox.utp")
        self.assertEqual((told(new["LocName"]), int(new["Hardness"]), str(new["TemplateResRef"]), int(new["PortraitId"])), ("Strongbox", 20, "strongbox", 3))
        self.assertIn("strongbox", [str(one.get("RESREF")) for one in self.fields("placeablepalcus.itp")["MAIN"]])
        self.set("Hall > CHEST_2", values={"Tag": "SAFE", "Hardness": 30})
        said = "\n".join(map(str, self.home.call("edit_blueprint", name="chest", values={"Hardness": 7, "HP": 99})))
        self.assertIn("2 placed copies of chest changed, too\nBut SAFE of its own keeps Hardness: set_properties changes that", said)
        self.assertEqual([(int(self.thing(tag)["Hardness"]), int(self.thing(tag)["HP"])) for tag in ("CHEST_1", "SAFE")], [(7, 99), (30, 99)])

    def test_a_copy_follows_a_blueprint_that_is_older_than_the_toolset(self):
        """The number of its picture and a rank for each skill of today stand in each copy as soon as the area is saved, but not in an old blueprint. They looked like something of its own, so the
        copy kept its old picture and learned nothing"""
        self.home.call("edit_blueprint", name="tom", copy_of="nw_commale", values={"Hide": 1})
        (tom, kind), (root, its) = (load_gff(self.home.check.kept[name]) for name in ("tom.utc", "hall.git"))
        tom["SkillList"] = gff.List(tom["SkillList"][:1])
        root["Creature List"] = gff.List([gff.Struct(4, **{**tom, "Tag": gff.CExoString("TOM_1"), "XPosition": Float(5), "YPosition": Float(5), "ZPosition": Float(0), "XOrientation": Float(0), "YOrientation": Float(1)})])
        self.home.check.kept |= {"tom.utc": packed(tom, kind), "hall.git": packed(root, its)}
        self.set("Hall", values={"No Rest": True})
        self.assertEqual([len(one["SkillList"]) for one in (self.fields("tom.utc"), self.thing("TOM_1", "Creature List"))], [1, 2])
        self.assertEqual([("PortraitId" in one, "Portrait" in one) for one in (self.fields("chest.utp"), self.thing("CHEST_1"))], [(False, True), (True, False)])
        said = "\n".join(str(part) for name, values in (("tom", {"Hide": 3}), ("chest", {"Appearance": "Chest 2"})) for part in self.home.call("edit_blueprint", name=name, values=values))
        self.assertNotIn("of its own keeps", said)
        self.assertEqual((int(self.thing("TOM_1", "Creature List")["SkillList"][0]["Rank"]), int(self.thing("CHEST_1")["PortraitId"])), (3, 3))

    def test_nothing_is_written_if_one_of_several_values_is_wrong(self):
        before = dict(self.home.check.kept)
        for call in (lambda: self.set("Hall > CHEST_1", values={"Hardness": 9, "Locked": "maybe"}), lambda: self.set("Hall > CHEST_1", values={"Category": "Tools"}), lambda: self.home.call("edit_blueprint", name="mine", copy_of="chest", values={"Hardness": 999}),
                     lambda: self.set("Hall", values={"No Rest": True, "Music, Day": "polka"})):
            with self.assertRaisesRegex(Exception, "Nothing was changed"):
                call()
            self.assertEqual(self.home.check.kept, before)


class Items(Tools):
    def setUp(self):
        super().setUp()
        self.item = gff.Struct(NOBODY, BaseItem=Int(0))

    def effects(self):
        return itemeffects.Effects(self.item, reckoning.Book())

    def test_an_effect_goes_by_the_names_that_the_toolset_shows(self):
        its = self.effects()
        its.add("Damage Bonus > Cold", "1d6 Damage")
        its.add("haste")
        self.assertEqual(its.told(), ["Damage Bonus : Cold [1d6 Damage]", "Haste"])
        self.assertEqual({key: int(value) for key, value in self.item["PropertiesList"][0].items()}, {"PropertyName": 0, "Subtype": 0, "CostTable": 1, "CostValue": 1, "Param1": 255, "Param1Value": 0, "ChanceAppear": 100})
        its.remove("Damage Bonus")
        self.assertEqual(its.told(), ["Haste"])

    def test_what_an_item_can_not_have_is_said_with_what_it_can(self):
        its = self.effects()
        its.add("Haste")
        for call, why in ((lambda: its.add("Only Visual"), "No effect Only Visual for this kind of item.*There are: Damage Bonus; Haste"), (lambda: its.add("Damage Bonus"), "needs one of these after it: Cold; Fire"),
                          (lambda: its.add("Damage Bonus > Sonic"), "There are: Cold; Fire"), (lambda: its.add("Damage Bonus > Fire", "3d6"), "'3d6'. There are: 2 Damage; 1d6 Damage"), (lambda: its.add("Haste"), "it has that already"), (lambda: its.remove("Keen"), "0 effects are called 'Keen'.*It has: Haste")):
            with self.assertRaisesRegex(ValueError, f"(?s){why}"):
                call()
        self.assertEqual(its.told(), ["Haste"])

    def test_the_window_is_told_all_that_comes_and_goes_with_a_property_of_our_own(self):
        """It adds one row for one click. The cold and the healing of such a property stood in the text of the answer and not on the thing"""
        its = self.effects()
        rows = its.book.rows
        its.book.rows = lambda name: [{"Property": "1", "Choice": None, "Strength": None, "Gives": "0", "About": "0", "Much": "1", "More": None}] if name == itemeffects.PARTS else rows(name)
        brought = {"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}
        self.assertEqual(its.whole([{"effect": "Haste"}]), ([{"effect": "Haste"}, brought], []))
        self.assertEqual(its.told(), [])  # it only says it
        self.assertEqual(its.whole([{"effect": "Haste"}, {"effect": "damage bonus > cold", "value": "2 Damage"}])[0][2:], [])  # what was asked for by name wins
        self.assertEqual(its.whole([{"effect": "Nonsense"}], ["Nothing"]), ([{"effect": "Nonsense"}], ["Nothing"]))
        import sheets
        self.assertEqual(self.effects().changed(*sheets.Sheets.all_of(None, self.item, [{"effect": "Haste"}], [])), ["Haste"])  # without a window nothing is told twice: it would be refused
        self.item.pop("PropertiesList")
        its.add("Haste")
        self.assertEqual(its.whole([], ["Haste"]), ([], ["Haste", "Damage Bonus : Cold [1d6 Damage]"]))
        self.assertEqual(len(its.told()), 2)
        import jobs
        told, work = [], jobs.Jobs(mock.MagicMock(), None, None)
        for name, value in {"effects": lambda add, remove: told.append((add, remove)) or [], "haks": lambda: (), "source": lambda *_: self.item, "any_area": mock.DEFAULT, "item_values": lambda values, _: values, "outfit": mock.DEFAULT,
                            "choose_blueprint": mock.DEFAULT, "opened": mock.DEFAULT, "fill": lambda *_, **__: [], "as_wanted": mock.DEFAULT, "renew": lambda *_: [], "files": lambda: {}, "called": lambda kind, name: (name, name)}.items():
            self.enterContext(mock.patch.object(work, name, mock.MagicMock() if value is mock.DEFAULT else value))
        self.enterContext(mock.patch.object(reckoning, "Book", lambda haks=(): its.book))
        self.item["PropertiesList"] = gff.List()
        self.enterContext(mock.patch.object(jobs, "load_gff", lambda data: (self.item, None)))
        work.drv.check.files.return_value = {"blade.uti": b"blade"}
        work.blueprint("item", "blade", {}, effects=[{"effect": "Haste"}])
        self.assertEqual(told, [([{"effect": "Haste"}, brought], [])])

    def test_a_blade_gets_its_effects_and_its_shape_in_one_call(self):
        said = "\n".join(map(str, self.home.call("edit_blueprint", name="frost", copy_of="blade", values={"Item Name": "Frost", "Top": 3}, effects=[{"effect": "Damage Bonus > Cold", "value": "2 Damage"}])))
        self.assertIn("Its effects: Damage Bonus : Cold [2 Damage]", said)
        new = self.fields("frost.uti")
        self.assertEqual((told(new["LocalizedName"]), int(new["xModelPart3"]), len(new["PropertiesList"]), int(new["Cursed"])), ("Frost", 31, 1, 0))


    def test_single_pieces_of_an_armor(self):
        """change_armor gives each piece as the toolset's list has it, "Part 004". Both hands are two pieces"""
        self.home.call("change_armor", name="my_shirt", pieces={"torso": 3, "hand": 4}, copy_of="quilted", values={"Item Name": "My Shirt"})
        shirt, before = self.fields("my_shirt.uti"), self.fields("quilted.uti")
        self.assertEqual([int(shirt[f"ArmorPart_{part}"]) for part in ("Torso", "LHand", "RHand", "LThigh")], [3, 4, 4, 1])
        self.assertEqual((told(shirt["LocalizedName"]), told(before["LocalizedName"]), before["ArmorPart_Torso"]), ("My Shirt", "Quilted Shirt", 1))


class Templates(Tools):
    """Vampires, liches and dragons. What the toolset made of the game's own people is kept here in numbers"""
    def setUp(self):
        super().setUp()
        self.book, self.files = reckoning.Book(), self.home.check.kept
        self.find = whole.finder(self.files, ())

    def somebody(self, **more):
        fields = load_gff(test_smallgame.world().files["nw_commale.utc"])[0]
        return gff.Struct(NOBODY, **{**fields, "HitPoints": Short(2), **more})

    def of(self, n, level):
        return {"ClassList": gff.List([gff.Struct(2, Class=Int(n), ClassLevel=Short(level))])}

    def test_a_larger_hit_die_brings_half_of_what_it_is_larger_for_each_level(self):
        """The first level of a class for players always has all of it. The toolset has these numbers: a fighter of level 6, a farmer, a wolf and a boy who became vampires"""
        rules = {row["Label"]: n for n, row in enumerate(self.book.rules.rows("classes"))}
        for name, die, level, before, after in (("Fighter", 10, 6, 37, 44), ("Commoner", 4, 1, 21, 25), ("Commoner", 4, 1, 2, 6)):
            self.assertEqual(int(self.book.rules.about(rules[name])["HitDie"]), die, name)
            self.assertEqual(templates.tougher(self.somebody(HitPoints=Short(before), **self.of(rules[name], level)), 12, self.book), after)
        old = self.somebody(HitPoints=Short(25), TemplateList=gff.List([gff.Struct(5, TemplateID=Word(0))]), **self.of(rules["Commoner"], 1))
        self.assertEqual(templates.tougher(old, 12, self.book), 25, "A lich who was a vampire has the die of both already")

    def test_somebody_becomes_a_vampire(self):
        man = self.somebody()
        name, hide = templates.given(man, "vampire", self.book, self.find)
        self.assertEqual((name, hide), ("Vampire", None))
        self.assertEqual({key: str(man[key]) for key in ("Str", "NaturalAC", "GoodEvil", "Race", "Subrace")}, {"Str": "16", "NaturalAC": "6", "GoodEvil": "0", "Race": "7", "Subrace": "Vampire"})
        self.assertEqual(([int(one["Feat"]) for one in man["FeatList"]], [int(one["Rank"]) for one in man["SkillList"]]), ([0, 2], [8, 0]))
        self.assertEqual([(one.struct_id, str(one["EquippedRes"])) for one in man["Equip_ItemList"]], [(templates.HANDS[0], "nw_claw"), (templates.HIDE, "nw_hide_a")])
        self.assertEqual([(int(one["Spell"]), int(one["SpellCasterLevel"]), int(one["SpellFlags"])) for one in man["SpecAbilityList"]], [(0, 5, 1)])

    def test_one_sees_what_somebody_was_made_into(self):
        """All half-dragons are made of one template, and only the subrace tells their color"""
        man = self.somebody()
        self.assertEqual(templates.has(man, self.book), [])
        for said in ("Half-Dragon, Red", "Lich"):
            self.assertIn(said, templates.offered(self.book))
            templates.given(man, said, self.book, self.find)
        self.assertEqual(templates.has(man, self.book), ["Half-Dragon, Red", "Lich"])

    def test_who_has_a_hide_gets_one_of_both(self):
        said = "\n".join(map(str, self.home.call("edit_blueprint", name="old_tom", copy_of="nw_commale", values={"Template": "Vampire"})))
        self.assertIn("Saved old_tom: Template = Vampire", said)
        said = "\n".join(map(str, self.home.call("edit_blueprint", name="old_tom", values={"Template": "Lich", "First Name": "Tom"})))
        self.assertIn("creature hide: lich_skin, which has what its old skin could do and what this one can", said)
        tom, skin = self.fields("old_tom.utc"), self.fields("lich_skin.uti")
        self.assertEqual([(one.struct_id, str(one["EquippedRes"])) for one in tom["Equip_ItemList"]], [(templates.HANDS[0], "nw_claw"), (templates.HIDE, "lich_skin")])  # the toolset passes over a weapon that is called CWALL
        self.assertEqual(([int(one["PropertyName"]) for one in skin["PropertiesList"]], str(skin["TemplateResRef"])), ([0, 1], "lich_skin"))
        self.assertEqual((str(tom["Subrace"]), [int(one["TemplateID"]) for one in tom["TemplateList"]], told(tom["FirstName"])), ("Vampire; Vampire", [0, 3], "Tom"))

    def test_what_there_is_is_said_if_none_fits(self):
        with self.assertRaisesRegex(ValueError, "There is no template 'Ghoul'. There are: Vampire; Half-Dragon, Silver; Lich; and Half-Dragon, .*Nothing was changed"):
            templates.given(self.somebody(), "Ghoul", self.book, self.find)


class People(Tools):
    def made(self, name, **more):
        said = "\n".join(map(str, self.home.call("edit_blueprint", name=name, **more)))
        return said, self.fields(f"{name}.utc")

    def test_somebody_is_changed_by_the_names_in_the_window(self):
        said, tom = self.made("tom", copy_of="nw_commale", values={"First Name": "Tom", "Strength": 14, "Hair": "red", "Hide": 3, "Fortitude Bonus": 2, "Perception Range": "Long", "OnSpawn": "tom_wakes", "Inventory": "blade"})
        self.assertIn("There is no script tom_wakes yet: write_script makes it", said)
        self.assertEqual((told(tom["FirstName"]), int(tom["Str"]), int(tom["SkillList"][0]["Rank"]), int(tom["fortbonus"]), int(tom["PerceptionRange"]), str(tom["ScriptSpawn"]), len(tom["ItemList"])), ("Tom", 14, 3, 2, 1, "tom_wakes", 1))
        self.assertEqual(int(tom["Color_Hair"]), colors.numbers({"Hair": "red"}, (), colors.BODY)[0]["Hair"])
        self.assertEqual(int(tom["Wings_New"]), 0)

    def test_levels_bring_what_comes_with_them(self):
        _, before = self.made("tom", copy_of="nw_commale", values={"Strength": 14})
        said, after = self.made("tom", values={"Classes": "Fighter 3"})
        self.assertIn("classes: Fighter 3", said)
        self.assertGreater(int(after["MaxHitPoints"]), int(before["MaxHitPoints"]))
        self.assertGreaterEqual(int(before["MaxHitPoints"]), 1, "Somebody of level 1 had no hit points at all")

    def test_what_was_said_is_what_somebody_has_after_the_levels_too(self):
        """The toolset's wizard takes its levels first, and then the numbers are typed in"""
        _, mage = self.made("mage", copy_of="nw_commale", values={"Classes": "Wizard 8", "Intelligence": 30, "Hide": 2})
        self.assertEqual((int(mage["Int"]), int(mage["SkillList"][0]["Rank"]), [int(one["ClassLevel"]) for one in mage["ClassList"]]), (30, 2, [8]))
        _, other = self.made("other", copy_of="nw_commale", values={"Classes": "Wizard 8"})
        self.assertEqual(int(other["Int"]), 12, "Two of eight levels bring a point each")

    def test_whichever_way_it_comes_in_it_becomes_the_same(self):
        """Directly, all at once, or shown first and then a yes. Somebody of level 8 had two points more than was said, as soon as they were shown first: the levels came on top of it"""
        calls = [dict(name="mage", copy_of="nw_commale", values={"Classes": "Wizard 8", "Intelligence": 30, "Hide": 2, "OnSpawn": "mage_wakes"}), dict(name="mage", values={"Strength": 14, "Hair": "red"}),
                 dict(name="other", copy_of="nw_commale", values={"Intelligence": 15}), dict(name="other", values={"Classes": "Commoner 4"})]
        ways, heard = [], []
        for looks_first, at_once in ((False, False), (False, True), (True, False)):
            with paper.opened(world(), looks_first=looks_first) as home, mock.patch.object(paper.Paper, "in_one_go", at_once):
                heard.append("\n".join(str(one) for call in calls for one in home.call("edit_blueprint", **call)) + "\n".join(map(str, home.yes())))
                ways.append([{key: repr(value) for key, value in load_gff(home.files()[file])[0].items() if key != "Comment"} for file in ("mage.utc", "other.utc")])
        self.assertEqual((ways[0][0]["Int"], ways[0][0]["Str"], ways[0][1]["Int"]), (repr(Byte(30)), repr(Byte(14)), repr(Byte(16))), "What was said together with levels holds, and later ones add to it")
        for way in ways[1:]:
            self.assertEqual(way, ways[0])
        for text in heard:
            self.assertIn("There is no script mage_wakes yet: write_script makes it", text)
        self.assertIn("Saved mage: Strength = 14", heard[1], "Whoever sees nothing first has to read what is set now")

    def test_what_they_wear_already_stays_to_the_last_scratch(self):
        self.made("tom", copy_of="nw_commale", values={}, wears=["armor: quilted shirt"])
        _, tom = self.made("tom", values={"Strength": 12}, wears=["right hand: blade"])
        self.assertEqual(sorted(str(one["EquippedRes"]) for one in tom["Equip_ItemList"]), ["blade", "quilted"])


if __name__ == "__main__":
    unittest.main()
