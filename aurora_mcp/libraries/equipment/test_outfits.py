"""Tests of outfits.py, ornaments.py and dressing.py: a whole outfit from one sentence, what others see of it on the body, later changes, and who wears it"""
import functools
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
from nwn import gff
from PIL import Image

import armorforms as forms
import armory
import aurora_mcp
import doll
import dressing
import glb
import modelbox
import ornaments
import outfits
import paper
import shelf
import shells
import slots
import test_armory
import test_forge
import test_smallgame
import wardrobe
from module_check import load_gff
from test_armory import few_bodies

shelf.load()
STORM = ("a storm knight in silver plate with a winged helmet, a blue cloak, clawed gauntlets, boots with spurs, a belt with pouches, a ring of protection +1, an amulet like a sun, a longbow and blue arrows",
         "a storm knight in silver plate with a blue cloak, a longbow and blue arrows",
         [("helmet", "Winged Helmet", "wings", {}), ("gloves", "Clawed Gauntlets", "claws", {}), ("boots", "Boots with Spurs", "spurs", {}), ("belt", "Belt with Pouches", "pouches", {}),
          ("ring", "Ring of Protection +1", "", {"odd": ("protection", "1")}), ("amulet", "Amulet like a Sun", "", {"sign": "sun"})])
HEARD = (  # a sentence, what is left of it, and each thing: its title, what is on it, and what else was said of it
    STORM,
    ("a farmer in a brown shirt with black boots with silver spurs and a straw hat", "a farmer in a brown shirt with a straw hat", [("boots", "Black Boots with Silver Spurs", "spurs", {"color": "black", "trim": "silver"})]),
    ("a noble lady in a red dress with a gold ring with a ruby, a pearl necklace and white gloves", "a noble lady in a red dress",
     [("ring", "Gold Ring with a Ruby", "", {"color": "gold", "stone": "ruby"}), ("amulet", "Pearl Necklace", "beads", {"stone": "pearl"}), ("gloves", "White Gloves", "", {"color": "white"})]),
    ("a knight with a belt with a silver skull buckle and a sword", "a knight with a sword", [("belt", "Belt with a Silver Skull Buckle", "", {"trim": "silver", "sign": "skull"})]),
    ("a smith with iron gauntlets with claws, a leather belt with small bottles and a hammer", "a smith with a hammer",
     [("gloves", "Iron Gauntlets with Claws", "claws", {"color": "iron", "stuff": "hard"}), ("belt", "Leather Belt with Small Bottles", "bottles", {"stuff": "soft"})]),
    ("an amulet in the shape of a wolf's head on a leather cord", "", [("amulet", "Amulet in the Shape of a Wolf's Head on a Leather Cord", "cord", {"sign": "wolf"})]),
    ("two guards in half plate with horned helmets and spiked gauntlets", "two guards in half plate", [("helmet", "Horned Helmet", "horns", {}), ("gloves", "Spiked Gauntlets", "spikes", {})]),
    ("boots with fur and claws on the gloves", "", [("boots", "Boots with Fur", "fur", {}), ("gloves", "Gloves with Claws", "claws", {})]),
    ("a knight in silver plate with golden wings on the chest and a winged helmet with horns", "a knight in silver plate with golden wings on the chest", [("helmet", "Winged Helmet with Horns", "horns wings", {})]))
NOT_WORN = ("a merchant who sells rings and amulets", "the lord of the rings", "Captain Boots, an old cat burglar", "a man with a ring in his nose", "a druid with a ring of mushrooms around him", "a monk without boots",
            "a knight in spiked black plate with a red skull on the chest and a longsword", "a ranger with a dagger at his belt and a wolf", "a cleric with a symbol of Lathander on the chest", "a belt buckle", "a suit of ring mail")
SUIT = "outfit: silver plate; clawed gauntlets; boots with spurs; ring with a ruby; gold ring"
SMALL = {  # what the small made-up game lacks: label, class, how it is made, its places, wide and high, one of them and its name
    "boots": ("it_boots", 2, "0x00004", 2, 2, "nw_it_mboots001", "Striding Boots"), "gloves": ("it_glove", 0, "0x00008", 2, 1, "nw_it_mglove001", "Gloves of the Hand"), "bracer": ("it_bracer", 0, "0x00008", 2, 1, "nw_it_mbracer001", "Bracers of Armor"),
    "belt": ("it_belt", 0, "0x00400", 2, 1, "nw_it_mbelt001", "Swordsman's Belt"), "ring": ("it_ring", 0, "0x00180", 1, 1, "nw_it_mring001", "Ring of Protection +1"), "amulet": ("it_neck", 0, "0x00200", 1, 2, "nw_it_mneck001", "Amulet of Will")}


@functools.cache
def world():
    """The small made-up game with three bodies and with everything that somebody can wear, for a kept result, too. It has pictures of white and of black gloves"""
    small = test_armory.world()
    begin, there = len(test_smallgame.KINDS), small.files["baseitems.2da"].decode().split("\r\n")
    rows = [*(f"{row} {'MinRange' if n == 0 else '0'}" for n, row in enumerate(there[2:-1])), *(f"{begin + n} {label} 1 {kind} {made} {bits} {' '.join(['****'] * 7)} {wide} {high} 0" for n, (label, (kind, made, bits, wide, high, *_)) in enumerate(SMALL.items()))]
    files = {"baseitems.2da": "\r\n".join([*there[:2], *rows, ""]).encode()}
    for n, (*_, code, name) in enumerate(SMALL.values()):
        files |= paper.prints("item", {code: name}, BaseItem=gff.Int(begin + n), ModelPart1=gff.Byte(1), PropertiesList=gff.List([]), Comment=gff.CExoString(""), Cost=gff.Dword(900), Description=gff.CExoLocString(0xFFFFFFFF, {}))
    files |= {name: data for name, data in paper.prints("item", {**{code: name for code, (name, *_) in test_smallgame.GOODS.items()}, **{code: name for *_, code, name in SMALL.values()}}).items() if name.endswith(".itp")}
    for number, light in ((7, 235), (8, 25)):
        page = io.BytesIO()
        Image.new("RGBA", (64, 32), (light, light, light, 255)).save(page, "TGA")
        files[f"iit_glove_{number:03}.tga"] = page.getvalue()
    files["pmh0_head001.mdl"] = test_smallgame.model("pmh0_head001", test_smallgame.mesh("head001", test_smallgame.box(0.12, 0.14, 0.2, 0.02), "pmh0_head001"))  # one that fits into a round helmet. The usual one has corners
    return small.with_files(files)


def modeled_world():
    """The same with a shield that somebody modeled in Blender: a red board with a rim of gold and a boss"""
    game, folder = world(), Path(tempfile.mkdtemp())
    round_ = lambda name, wide, front, back, colored: test_forge.bar(name, ((front, wide), (back, wide)), *colored, sides=16).moved(lambda q: (q[0], q[2], -q[1]), lambda n: (n[0], n[2], -n[1]))
    red, gold = ("cloth1", (0.4, 0.02, 0.02)), ("gold", (0.75, 0.42, 0.08))
    glb.write(folder / "sun.glb", [round_("board", 0.3, -0.12, -0.09, red), round_("rim", 0.33, -0.11, -0.1, gold), round_("boss", 0.08, -0.16, -0.12, gold)])
    data = (folder / "sun.glb").read_bytes()
    shutil.rmtree(folder)
    return game._replace(beside={**game.beside, "workspace/sun.glb": data})


def worn(files, code):
    """{place: the fields of what somebody wears there}"""
    kept = world().files | files
    return {wardrobe_place(one.struct_id): load_gff(kept[f"{str(one['EquippedRes']).lower()}.uti"])[0] for one in load_gff(files[f"{code}.utc"])[0]["Equip_ItemList"]}


def wardrobe_place(bit):
    return next(name for name, (_, number, *_) in wardrobe.SLOTS.items() if number == bit)


def title(fields):
    return next(iter(fields["LocalizedName"].entries.values()))


def colors(fields, piece):
    """{layer: number} that one piece of an armor has for itself"""
    return {layer: int(fields[name]) for n, layer in enumerate(doll.CLOTH) if (name := f"APart_{doll.PLACES.index(piece)}_Col_{n}") in fields}


class Words(unittest.TestCase):
    def test_each_thing_of_a_sentence_is_heard(self):
        for sentence, rest, things in HEARD:
            pieces, wants = outfits.apart(sentence)
            self.assertEqual(outfits.without(pieces, {*range(len(wants))}), rest)
            self.assertEqual([(one.what, one.title, " ".join(sorted(one.more)), {name: value for name in ("color", "trim", "stuff", "sign", "stone", "odd") if (value := getattr(one, name))}) for one in wants], things, sentence)

    def test_what_nobody_wears(self):
        """A merchant sells rings and wears none, and Captain Boots is a name"""
        for sentence in NOT_WORN:
            pieces, wants = outfits.apart(sentence)
            self.assertEqual((wants, outfits.without(pieces, set())), ([], sentence))

    def test_an_item_reads_its_own_words_again(self):
        """All that is known of a thing are the words in its comment: they mean the same later on"""
        for sentence, _, _ in HEARD:
            wants = outfits.apart(sentence)[1]
            self.assertEqual([outfits.wanted(one.said) for one in wants], wants)

    def test_each_word_means_the_place_that_the_table_of_slots_names(self):
        for words in ("helmet", "great helm", "sallet", "boots", "shoes", "sabatons", "sandals", "gloves", "gauntlets", "mittens", "bracers", "vambraces", "belt", "girdle", "ring", "signet ring", "amulet", "necklace", "pendant", "medallion", "talisman", "holy symbol"):
            want = outfits.thing(f"a {words}")
            place, pieces = slots.meant(words)
            self.assertEqual(outfits.THINGS[want.what].place, place, words)
            shown = {name for part in outfits.THINGS[want.what].parts for name in outfits.both(part)}
            self.assertLessEqual(shown, {name for piece in slots.SLOTS[place].pieces for name in slots.PIECES[piece].parts}, words)

    def test_only_a_look_of_its_own_is_made_here(self):
        """"A gold ring" is a thing that lies somewhere, and the game has boots. "A gold ring with a ruby" it has not"""
        for sentence, ours in (("boots with spurs", True), ("a gold ring with a ruby", True), ("silver plate with clawed gauntlets", True), ("a pair of boots", False), ("a gold ring", False), ("a ring of stones", False), ("a table with boots with spurs", False),
                               ("silver plate with gauntlets", False), ("a merchant with boots with spurs", False)):
            self.assertEqual(outfits.claims(sentence), ours, sentence)

    def test_a_later_sentence_changes_what_it_names(self):
        order = armory.order_of((SUIT,))
        for sentence, piece, more, others in (("boots: black instead", "boots", "spurs", {"color": "black"}), ("no spurs", "boots", "", {}), ("boots with fur", "boots", "fur", {}), ("boots: gold trim", "boots", "spurs", {"trim": "gold"}),
                                              ("boots: no spurs but wings", "boots", "wings", {}), ("ring2: a sapphire", "ring2", "", {"stone": "sapphire", "color": "gold"}), ("gauntlets with spikes", "gloves", "spikes", {})):
            after = outfits.changed(order, sentence)
            want = outfits.want_of(after, piece)
            self.assertEqual((" ".join(sorted(want.more)), {name: value for name in ("color", "trim", "stone") if (value := getattr(want, name))}), (more, others), sentence)
            self.assertEqual([key for key, one in outfits.pieces_of(after) if one != outfits.want_of(order, key)], [piece], sentence)
            self.assertEqual(after.look, order.look, sentence)
        self.assertEqual([key for key, _ in outfits.pieces_of(outfits.changed(order, "no boots"))], ["gloves", "ring", "ring2"])
        red = outfits.changed(order, "red instead")
        self.assertEqual((red.main, red.things), ("red", order.things))

    def test_boots_with_fur_leave_the_suit_as_it_is(self):
        """"Fur" is a word for hide armor, too: a whole set of ice blue plate had become one"""
        order = armory.order_of((test_armory.SET, "boots with fur and claws on the gloves"))
        self.assertEqual((order.look.kind, order.main), ("plate", "ice blue"))
        self.assertEqual([(key, sorted(want.more)) for key, want in outfits.pieces_of(order)], [("boots", ["fur"]), ("gloves", ["claws"])])

    def test_wings_belong_to_what_was_said_to_have_them(self):
        """A winged helmet gave the armor wings on the chest, and "golden wings on the chest" went to the helmet"""
        for sentence, chest, helmet in (("silver plate with a winged helmet", "", "wings"), ("silver plate with golden wings on the chest", "wings", ""), ("silver plate with a winged skull on the chest", "winged skull", ""),
                                        ("silver plate with golden wings on the chest and a horned helmet", "wings", "horns")):
            order = armory.order_of((outfits.whole(sentence) or sentence,), "armor")
            helm = outfits.want_of(order, "helmet")
            self.assertEqual((order.look.signs.get("chest", ("",))[0], " ".join(sorted(helm.more)) if helm else ""), (chest, helmet), sentence)

    def test_what_the_user_reads_names_what_others_see(self):
        order = armory.order_of((STORM_KEPT,))
        said = ". ".join(dressing.told_of(order, [("armor", "Knight's Plate", "plate"), *((piece, want.title, piece) for piece, want in outfits.pieces_of(order))], True, "Knight's"))
        self.assertIn("others see gauntlets only as the hands of the armor, boots only as its shins and feet and a belt only as its belt, so I gave the armor the same look there", said)
        self.assertIn("nobody sees an amulet on the body: it has a picture of its own in the inventory", said)
        self.assertNotRegex(said, "left over|slot|suit piece")


STORM_KEPT = "outfit: silver plate; winged helmet; clawed gauntlets; boots with spurs; belt with pouches; amulet like a sun"


class OnPaper(unittest.TestCase):
    """As an agent calls it, in a small made-up game, so also where no game is"""
    def setUp(self):
        self.enterContext(few_bodies())
        self.module = self.enterContext(paper.opened(world()))
        self.module.call("new_area", name="Hall", tileset="tkeep", width=2, height=2)

    def told(self, tool, **values):
        return "\n".join(one for one in self.module.call(tool, **values) if isinstance(one, str))

    def test_every_place_is_filled_and_belongs_together(self):
        said = self.told("make_person", who="Aldric: a human knight in silver plate with a winged helmet, clawed gauntlets, boots with spurs, a belt with pouches, a ring of protection +1, an amulet like a sun and a longsword")
        things = worn(self.module.files(), "aldric")
        self.assertEqual({place: title(fields) for place, fields in things.items()}, {
            "head": "Winged Helmet", "chest": "Aldric's Plate", "boots": "Boots with Spurs", "arms": "Clawed Gauntlets", "right hand": "Longsword", "left ring": "Ring of Protection +1", "neck": "Amulet like a Sun", "belt": "Belt with Pouches"})
        self.assertIn("so I gave the armor the same look there", said)
        self.assertNotIn("Not used", said)
        self.told("make_thing", name="Boots with Spurs", what="black instead")
        said = self.told("inspect_module", name="Aldric")  # what do they wear?
        for line in ("- head: Winged Helmet (winged_helmet). Made here for Aldric's outfit", "- chest: Aldric's Plate (aldrics_plate). Made here for Aldric's outfit, from 'silver plate'", "- left ring: Ring of Protection +1 (ringprotect_1). Made here for Aldric's outfit. Nobody sees it on the body",
                     "- arms: Clawed Gauntlets (clawed_gauntl). Made here for Aldric's outfit. Others see it only as the hands of what is worn on the body",
                     "- boots: Boots with Spurs (boots_spurs). Made here for Aldric's outfit, then 'black instead'. Others see it only as the shins and feet of what is worn on the body", "- right hand: Longsword (nw_wswls001)",
                     "- nothing: cloak, right ring, left hand, arrows, bolts, bullets"):
            self.assertIn(line, said.splitlines())

    def test_boots_and_the_feet_of_the_armor_change_together(self):
        self.told("make_thing", name="Thorn", what="silver plate with boots with spurs and clawed gauntlets")
        code = lambda name: next(file for file, data in self.module.files().items() if file.endswith(".uti") and title(load_gff(data)[0]) == name)
        armor, boots = code("Thorn Plate"), code("Boots with Spurs")
        before = {name: load_gff(self.module.files()[name])[0] for name in (armor, boots)}
        self.told("make_thing", name="Boots with Spurs", what="black instead")
        after = {name: load_gff(self.module.files()[name])[0] for name in (armor, boots)}
        self.assertEqual({name for name in after[armor] if after[armor][name] != before[armor].get(name)} - {"Comment"}, {name for name in after[armor] if name.startswith("APart_")})  # black steel, no other boots
        black = armory.chart({"Metal 1": "black"})["metal1"]
        self.assertEqual({colors(after[armor], piece)["metal1"] for piece in ("RShin", "LShin", "RFoot", "LFoot")}, {black})
        self.assertEqual((colors(after[armor], "RHand"), colors(before[armor], "RFoot")), ({}, {}))
        self.assertNotEqual(after[boots]["ModelPart1"], 0)

    def test_boots_are_laid_over_the_clothes_of_the_game(self):
        """Somebody in a tunic keeps it: only the shins and feet of it are ours"""
        self.told("make_person", who="Tom: an old man in a commoner's tunic with boots with spurs")
        things, tunic = worn(self.module.files(), "tom"), load_gff(world().files["nw_cloth001.uti"])[0]
        self.assertEqual((title(things["chest"]), title(things["boots"])), ("Tom's Clothes", "Boots with Spurs"))
        self.assertEqual({name for name, value in things["chest"].items() if name.startswith("ArmorPart_") and int(value) != int(tunic.get(name, 0))}, {"ArmorPart_RShin", "ArmorPart_LShin", "ArmorPart_RFoot", "ArmorPart_LFoot"})
        self.assertEqual({name: int(things["chest"][name]) for name in tunic if name.endswith("Color")}, {name: int(value) for name, value in tunic.items() if name.endswith("Color")})

    def test_a_coat_keeps_its_name_with_other_boots(self):
        """"Tom's Clothes" hid that he has on what was asked for: nobody could tell, and the coat was asked for once more"""
        self.told("make_person", who="Tom: a man in a blue coat and brown boots")
        self.assertEqual(title(worn(self.module.files(), "tom")["chest"]), "Tom's Blue Coat")

    def test_another_shirt_keeps_the_boots(self):
        """The boots were still worn, but the new shirt had feet of its own, so nobody saw them any more"""
        self.told("make_person", who="Gus: a man in a commoner's tunic with boots with spurs and white gloves")
        before = worn(self.module.files(), "gus")
        said = self.told("make_person", name="Gus", who="leather armor")
        after, leather = worn(self.module.files(), "gus"), load_gff(world().files["nw_aarcl001.uti"])[0]
        self.assertEqual({place: title(fields) for place, fields in after.items()}, {place: title(fields) for place, fields in before.items()} | {"chest": "Gus's Leather Armor"})
        for piece in ("RShin", "LFoot", "RHand"):
            self.assertEqual((int(after["chest"][f"ArmorPart_{piece}"]), colors(after["chest"], piece)), (int(before["chest"][f"ArmorPart_{piece}"]), colors(before["chest"], piece)), piece)
        self.assertEqual((int(after["chest"]["ArmorPart_Torso"]), said.count("Changed 'Gus'")), (int(leather["ArmorPart_Torso"]), 1))
        self.assertIn("still wear Boots with Spurs and White Gloves, so I gave Gus's Leather Armor the same shins and feet and hands", said)
        said = self.told("make_person", name="Gus", who="a commoner's outfit and black gloves")
        self.assertEqual(colors(worn(self.module.files(), "gus")["chest"], "RHand")["leather1"], armory.chart({"Leather 1": "black"})["leather1"])

    def test_a_robe_hides_what_is_under_it(self):
        """Nobody sees the shins of whoever wears the robe of a conjurer, so only its feet tell of the boots"""
        said = self.told("make_person", who="Hal: an old man in a conjurer's robe with boots with spurs and a belt with pouches")
        self.assertRegex(said, "[Oo]thers see boots only as the feet of what somebody wears on the body, so I gave these clothes the same look there. The robe of these clothes hides a belt")

    def test_white_gloves_are_seen_without_a_new_model(self):
        """They were "not used": the game shows gloves only as the hands of the clothes, and those stayed as they were"""
        before = self.module.haks()
        said = self.told("make_person", who="Ann: a human woman in a commoner's tunic with white gloves")
        things = worn(self.module.files(), "ann")
        white = armory.chart({"Leather 1": "white"})["leather1"]
        self.assertEqual({colors(things["chest"], piece)["leather1"] for piece in ("RHand", "LHand")}, {white})
        self.assertEqual((title(things["arms"]), int(things["arms"]["ModelPart1"])), ("White Gloves", 7))
        self.assertIn("With a picture of the game and without magic: white_gloves", said)
        self.assertNotIn("Not used", said)
        self.assertEqual(self.module.haks(), before)

    def test_a_red_sash_is_seen_on_clothes_of_the_game(self):
        """"A farmer with a red sash" had red trousers, and nobody said that there was no sash. On a robe of an own shape it stays a part of the robe, with its long ends"""
        said = self.told("make_person", who="Bert: a man in a commoner's tunic with a red sash around his waist")
        things = worn(self.module.files(), "bert")
        red = armory.chart({"Cloth 1": "red"})["cloth1"]
        self.assertEqual((int(things["chest"]["ArmorPart_Belt"]), colors(things["chest"], "Belt")["cloth1"], title(things["belt"])), (4, red, "Red Sash"))
        self.assertNotEqual(int(things["chest"]["Cloth1Color"]), red)
        self.assertNotIn("Not used", said)
        for line, suit in (("a merchant in a blue robe with a red sash", "a blue robe with a red sash"), ("a guard in chainmail with a red sash", "chainmail with a red sash")):
            self.assertEqual(dressing.heard(line)[1][:2], ("own", suit))
        self.assertEqual(outfits.apart("a sailor with a dagger in his sash")[1], [])

    def test_who_should_show_a_sash_wears_no_coat_over_it(self):
        """The clothes that nobody named were a coat for some farmers, and the sash that somebody did name was under it"""
        for n, color in enumerate(("red", "black", "brown", "gray", "white", "blond", "auburn", "dark brown")):
            said = self.told("make_person", who=f"Farmer {'ABCDEFGH'[n]}do: {'a woman, ' * (n > 5)}a farmer with {color} hair and a red sash")
            chest = next(things["chest"] for name in self.module.files() if name.endswith(".utc") and f"{'abcdefgh'[n]}do" in name for things in [worn(self.module.files(), name[:-4])])
            self.assertEqual((int(chest["ArmorPart_Robe"]), int(chest["ArmorPart_Belt"])), (0, 4), (color, said))

    def test_everybody_with_white_gloves_shows_them(self):
        """The second one got the "White Gloves" of the first by their name, and nobody saw them on their hands"""
        white, black = (armory.chart({"Leather 1": color})["leather1"] for color in ("white", "black"))
        for who in ("Ann: a human woman in a commoner's tunic with white gloves", "Bea: a human woman in a commoner's tunic with white gloves", "Tom: a man in a commoner's tunic with white gloves and boots with spurs"):
            self.told("make_person", who=who)
        now = lambda: {code: (title(things["arms"]), colors(things["chest"], "LHand")["leather1"]) for code in ("ann", "bea", "tom") for things in [worn(self.module.files(), code)]}
        self.assertEqual(now(), dict.fromkeys(("ann", "bea", "tom"), ("White Gloves", white)))
        self.assertEqual(sum(b"White Gloves" in data for name, data in self.module.files().items() if name.endswith(".uti")), 1)
        said = self.told("make_thing", name="White Gloves", what="black instead")
        self.assertEqual({tone for _, tone in now().values()}, {black})
        self.assertIn("(anns_clothes) shows it on the body, too", said)
        self.assertEqual({int(worn(self.module.files(), code)["chest"]["ArmorPart_RHand"]) for code in ("ann", "tom")}, {3})  # the hands of the game as before, also beside boots of our own

    def test_boots_that_were_made_alone_are_seen_on_whoever_gets_them(self):
        """By their name or by their file name they were worn, and the feet of the clothes stayed as they were"""
        boots = lambda code: (title((things := worn(self.module.files(), code))["boots"]), int(things["chest"]["ArmorPart_RFoot"]), colors(things["chest"], "RFoot").get("leather2"))
        self.told("make_thing", name="Boots of the Night", what="black boots with spurs")
        said = self.told("make_person", who="Gus: a man in a commoner's tunic with the Boots of the Night")
        self.assertIn("wear Boots of the Night, so I gave Gus's", said)
        self.told("make_person", who="Hal: a man in a commoner's tunic with black boots with spurs")
        self.assertEqual((boots("gus")[0], boots("hal")[0]), ("Boots of the Night", "Black Boots with Spurs"))
        self.assertEqual(boots("gus")[2], boots("hal")[2])
        self.told("make_thing", name="Boots of the Night", what="red instead")
        self.assertEqual((boots("gus")[2], boots("hal")[2]), tuple(armory.chart({"Leather 2": color})["leather2"] for color in ("red", "black")))
        hal = load_gff(self.module.files()["hal.utc"])[0]
        stands = {**hal, "Equip_ItemList": gff.List([gff.Struct(one.struct_id, TemplateResRef=one["EquippedRes"]) for one in hal["Equip_ItemList"]])}  # whoever stands in an area has the things themselves
        for fields in (hal, stands):  # as edit_blueprint(wears=["boots_night"]) and set_properties do it
            (clothes, code), *_ = aurora_mcp.armed(["boots_night"], who=("hal", lambda: fields))
            self.assertEqual((code, title(load_gff(self.module.files()[f"{clothes}.uti"])[0])), ("boots_night", "Hal's Clothes"))
        self.told("make_thing", what="boots with fur")
        self.told("make_person", who="Ida: a woman in a commoner's tunic with boots with fur")
        self.assertEqual([title(load_gff(data)[0]) for name, data in self.module.files().items() if name.endswith(".uti") and b"Fur" in data], ["Boots with Fur"])  # nobody had them yet, so these were meant

    def test_a_changed_thing_says_how_it_looks_now(self):
        """"Changed 'Boots with Spurs', blueprint boots_spurs: boots." said neither whether they are white now, nor that "sparkly" was not used"""
        self.told("make_thing", name="Boots with Spurs", what="boots with spurs")
        for words, now in (("white instead", "boots, white, with spurs."), ("gold spurs", "boots, white, with spurs, edges and fittings gold."), ("sparkly instead", "boots, white, with spurs, edges and fittings gold. Not used: 'sparkly'.")):
            self.assertIn(f"Changed 'Boots with Spurs', blueprint boots_spurs: {now}", self.told("make_thing", name="Boots with Spurs", what=words))
        self.told("make_thing", name="Raven Cloak", what="a blue cloak with a skull on the back")
        self.assertIn("only its colors, as you said: 'green instead'", self.told("make_thing", name="Raven Cloak", what="green instead"))

    def test_plain_clothes_get_the_name_that_was_given(self):
        """"A leather armor" that should be called Old Leather was "in the palette already", as Leather Armor, and the name was gone without a word"""
        said = self.told("make_thing", name="Old Leather", what="a leather armor")
        made = [fields for name, data in self.module.files().items() if name.endswith(".uti") for fields in [load_gff(data)[0]] if title(fields) == "Old Leather"]
        self.assertEqual(len(made), 1, said)
        self.assertIn("Made 'Old Leather'", said)
        self.assertEqual(int(made[0]["ArmorPart_Torso"]), int(armory.wardrobe.blueprint("nw_aarcl001", {}, ())["ArmorPart_Torso"]))
        self.assertIn("is in the palette already", self.told("make_thing", what="a leather armor"))
        self.assertIn("Changed 'Old Leather'", self.told("make_thing", name="Old Leather", what="black instead"))

    def test_the_boots_of_two_are_told_apart(self):
        """Both had "Boots with Spurs", and "black instead" went to the armor of both"""
        for who in ("Eli: a man in a commoner's tunic with boots with fur", "Fay: a woman in a commoner's tunic with boots with fur"):
            self.told("make_person", who=who)
        named = lambda code: {place: title(fields) for place, fields in worn(self.module.files(), code).items()}
        self.assertEqual((named("eli")["boots"], named("fay")["boots"]), ("Boots with Fur", "Fay's Boots with Fur"))
        before = {code: colors(worn(self.module.files(), code)["chest"], "RFoot") for code in ("eli", "fay")}
        self.told("make_thing", name="Fay's Boots with Fur", what="red instead")
        after = {code: colors(worn(self.module.files(), code)["chest"], "RFoot") for code in ("eli", "fay")}
        self.assertEqual((after["eli"], after["fay"]["leather2"]), (before["eli"], armory.chart({"Leather 2": "red"})["leather2"]))
        self.assertEqual(named("fay")["boots"], "Fay's Boots with Fur")

    def test_an_armor_is_worn_by_its_name(self):
        """"In the spikyguard armor" gave somebody the plate of the game: nothing is called "spikyguard armor", only "Spikyguard" """
        self.told("make_thing", name="Spikyguard", what="spiked black plate")
        for who, code in (("Bo: a man in the spikyguard armor", "bo"), ("Cy: a knight in the spikyguard and with a longsword", "cy"), ("Di: a woman wearing Spikyguard", "di")):
            self.told("make_person", who=who)
            self.assertEqual(title(worn(self.module.files(), code)["chest"]), "Spikyguard", who)


class Ornaments(unittest.TestCase):
    """What sits on boots, gauntlets and belts, on the body of the small made-up game"""
    def test_each_ornament_is_on_the_thing_and_on_the_armor(self):
        with paper.opened(world()):
            body = shells.Body("pmh0")
            for what, extras in ornaments.EXTRAS.items():
                noun = "gauntlets" if what == "gloves" else what
                plain = armory.order_of((f"outfit: silver plate; {noun}",))
                parts = outfits.THINGS[what].parts
                bare = {name: len(whole.faces) for name, (whole, _) in forms.suit(body, outfits.on_body(plain), parts).items()}
                for name in extras:
                    want = outfits.wanted(f"{noun} with {name}")
                    self.assertEqual(want.more, {name}, (what, name))
                    order = armory.order_of((f"outfit: silver plate; {want.said}",))
                    self.assertTrue(any(len(whole.faces) > bare[part] for part, (whole, _) in forms.suit(body, outfits.on_body(order), parts).items()), (what, name))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    unittest.main()
