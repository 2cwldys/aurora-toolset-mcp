"""Tests of the library people: who is meant by a sentence, and what fits to them. The game's items, creatures and tables are made up"""
import sys
import unittest
from pathlib import Path
from unittest import mock

from nwn import gff

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import creatures  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import people  # noqa: E402
import plans  # noqa: E402
import shelf  # noqa: E402
import worlds  # noqa: E402
from test_harness import as_gff, struct  # noqa: E402


class Numbers(unittest.TestCase):
    def test_numbers_in_words_go_to_twenty(self):
        self.assertEqual([people.number_in(f"{many} soldiers") for many in ("nine", "twelve", "fifteen", "twenty", "a dozen")], [(9, "soldiers")] + [(12, "soldiers")] * 4)  # twelve of one sentence at most


class People(base.WithToolset):
    def test_red_eyes_are_no_beholder(self):
        read = people.Reader([], [{"path": ["Monsters", "Aberrations", name], "resref": "x"} for name in ("Gorm, the All-Seeing Eye", "Troll Chieftain")], {})
        for text, found in ((" a gaunt old man with glowing red eyes ", None), (" an eye ", None), (" a huge troll chieftain ", "Troll Chieftain")):
            read.text = text
            self.assertEqual((read.monster() or (0, {"path": [None]}))[1]["path"][-1], found, text)

    def test_people_go_by_their_sentence(self):
        who = self.society()
        one = who("make a red skinned human subrace tiefling blackguard in black armor with a purplish red glowing battleaxe")
        self.assertEqual((one.title, one.base, one.wears, one.unused, one.ready), ("Tiefling Blackguard", "nw_commale", ["black Full Plate", "purplish red glowing battleaxe"], [], False))
        self.assertLessEqual({"Race": "Human", "Subrace": "Tiefling", "Skin": "red", "Tail": "Devil", "Gender": "Male", "Classes": "Fighter 6, Blackguard 4"}.items(), one.values.items())
        self.assertTrue(one.values["Comment"].endswith("purplish red glowing battleaxe"))
        marta = who("Old Marta: a fat innkeeper, gray hair, in a brown dress")
        self.assertEqual(who("Old Marta: an innkeeper").values["Hair"], "gray")  # her name tells her age
        for said, name in (("Tom the miller, fat, gray beard, brown clothes", "Tom the Miller"), ("Make Tom, a fat miller with a gray beard", "Tom"), ("Captain Vesper, an elven ranger", "Captain Vesper"),
                           ("Guard, a tall one", None), ("Two Wolves, the big ones", None), ("The miller, the fat one", None), ("Old Miller, a fat one", None)):
            self.assertEqual((people.name_first(said) or [None])[0], name, said)
        tom = who("Tom the miller, fat, gray beard, brown clothes")
        self.assertLessEqual({"First Name": "Tom the Miller", "Phenotype": "Large", "Hair": "gray", "Classes": "Commoner 1"}.items(), tom.values.items())
        self.assertNotIn("tom", tom.unused)
        self.assertEqual((marta.code, marta.base, marta.wears), ("old_marta", "nw_comfemale", ["brown Conjurer's Robe"]))
        self.assertLessEqual({"First Name": "Old Marta", "Phenotype": "Large", "Hair": "gray", "Gender": "Female", "Classes": "Commoner 1", "Faction": "Commoner"}.items(), marta.values.items())
        guards = who("two dwarf guards with red beards, level 5, in chainmail and red cloaks with gold trim")
        self.assertEqual((guards.title, guards.many, guards.values["Classes"], guards.values["Faction"], guards.wears[:2]), ("Dwarf Guard", 2, "Fighter 5", "Defender", ["chainmail", "red cloak with gold trim"]))
        listed = who("Name: Grim, Race: Dwarf, Class: Fighter 5, Hair: long, black, Armor: black full plate, Weapon: greatsword, Cloak: none")
        self.assertEqual((listed.title, listed.values["Race"], listed.values["Hair"], listed.wears), ("Grim", "Dwarf", "black", ["black full plate", "greatsword"]))
        goblin = who("a goblin with a red glowing dagger")
        self.assertEqual((goblin.base, goblin.wears, goblin.values.get("Race")), ("nw_goblina", ["red glowing dagger"], None))
        both = who("a warrior with a greatsword and a large shield")
        self.assertEqual((both.wears, both.told), (["chainmail", "greatsword"], ["no large shield: the greatsword takes both hands"]))
        self.assertEqual(who("an archer")[5:7], (1, []))
        self.assertEqual(who("an archer").wears, ["leather armor", "longbow", "Arrow"])
        self.assertEqual(who("a halfling with a ruby and a beard").unused, ["ruby"])  # nobody can wear a gem
        self.assertEqual(who("a black half-dragon fighter").values["Template"], "Half-Dragon, Black")
        self.assertEqual(who('a knight with a dagger called "Doom"').wears[-1], "Doom: dagger")
        self.assertEqual([(one.title, one.code, one.many) for one in (who("two dwarf guards with red beards", {}, given=name) for name in ("Dwarf Guards", "James"))], [("Dwarf Guard", "dwarf_guard", 2), ("James", "james", 2)])

    def test_a_class_that_is_named_twice_has_the_level_that_was_said(self):
        who = self.society()
        for said, classes in (("Merrit: a wizard, wizard 5", "Wizard 5"), ("Merrit: a wizard, wizard 5, in a red robe", "Wizard 5"), ("Merrit: a wizard", "Wizard 3"), ("Merrit: a wizard 4, a famous wizard", "Wizard 4")):
            self.assertEqual(who(said).values["Classes"], classes, said)

    def test_a_table_of_classes_without_names_stops_nobody(self):
        """No name at all was found before each letter, and every person ended in a KeyError"""
        who = self.society()
        with mock.patch.object(people, "class_names", lambda haks=(): {}):
            self.assertEqual(who("Merrit: a guard with a dagger").title, "Merrit")

    def test_a_palette_without_clothes_or_weapons_stops_nobody(self):
        """A hak can bring an item palette of its own, and a guard ended in a StopIteration"""
        who, all_of_it = self.society(), [*self.rows]
        for kept, wears in (("Weapons", ["dagger"]), ("Nothing", [])):
            self.rows[:] = [row for row in all_of_it if row["path"][0] == kept]
            one = who("Merrit: a guard with a dagger")
            self.assertEqual((one.title, one.wears, one.unused), ("Merrit", wears, [] if wears else ["dagger"]), kept)
            self.assertIn("the item palette has nothing that somebody like this mostly wears", one.told[-1])
        self.rows[:] = all_of_it
        with mock.patch.object(people.wardrobe, "understood", side_effect=ValueError("no such thing")):
            self.assertEqual([who(f"Merrit: a wizard{more}").unused for more in ("", " with a quarterstaff")], [[], ["quarterstaff"]])  # what its trade mostly has, nobody has asked for
            self.assertEqual([who(f"Merrit: a guard{more}").unused for more in ("", " in chainmail")], [[], ["chainmail"]])

    def test_what_is_painted_on_a_shield_is_not_who_is_meant(self):
        """ "a noble with a dragon painted on the shield" became a red dragon"""
        for said, rest, seen in (("a noble with a dragon painted on the shield", "a noble with the shield", ["dragon painted on the shield"]), ("a guard with a wolf's head on his shield", "a guard with his shield", ["wolf's head on his shield"]),
                                 ("a sailor with a tattoo of a snake", "a sailor with a tattoo", ["tattoo of a snake"]), ("a lady in a blue gown embroidered with golden lions", "a lady in a blue gown", ["embroidered with golden lions"]),
                                 ("a wizard with a raven on his shoulder", "a wizard", ["raven on his shoulder"]), ("a man in a cloak with a red dragon on it", "a man in a cloak", ["red dragon on it"]),
                                 ("a knight, a dragon on his shield, in black plate", "a knight, his shield, in black plate", ["dragon on his shield"]), ("a knight with a lion emblem on the tabard", "a knight with a emblem on the tabard", ["lion emblem"]),
                                 ("Dragon Tattoo: a sailor", "Dragon Tattoo: a sailor", []), ("a red dragon", "a red dragon", []), ("a wolf with a man on its back", "a wolf with a man on its back", []),
                                 ("a druid with a wolf", "a druid with a wolf", []), ("a bear and a wolf, a bear on the bridge", "a bear and a wolf, a bear on the bridge", []), ("a cultist in a dragon mask", "a cultist in a dragon mask", [])):
            self.assertEqual(people.without_pictures(said), (rest, seen), said)
        beings = [{"path": ["Monsters", "Dragons", "Dragon, Adult Red Dragon"], "resref": "dragon"}, {"path": ["Monsters", "Animals", "Red Dragon"], "resref": "red"}]
        self.society()
        noble = people.understood("a noble with a dragon painted on the shield", self.rows, beings, {})
        self.assertEqual((noble.title, noble.unused), ("Noble", ["dragon painted on the shield"]))
        self.assertFalse(people.is_somebody("a red dragon on it", self.rows, beings, {}))

    def test_hair_that_no_head_of_the_game_has_is_named(self):
        who = self.society()
        self.assertEqual((who("an elf man with a topknot").unused, who("an elf man with a ponytail").unused), (["topknot"], []))
        self.assertEqual(who("a human woman with a bun and a mohawk").unused, ["mohawk"])

    def test_without_takes_away_only_what_it_names(self):
        who = self.society()
        for sentence, wears in (("a warrior with a greatsword without a helmet", ["chainmail", "greatsword"]), ("a warrior in chainmail without a weapon", ["chainmail"]), ("a warrior with a dagger without a shield", ["chainmail", "dagger"]),
                                ("a woman in a brown dress without a cloak, with a dagger", ["brown Conjurer's Robe", "dagger"]), ("a tiefling with a dagger without horns", ["dagger"])):
            one = who(sentence)
            self.assertEqual((one.wears[-len(wears):], one.unused), (wears, []), sentence)
            self.assertNotRegex(" ".join(one.wears).lower(), "without|helm|cloak|shield")
        self.assertEqual((who("an archer without a bow").wears, who("an archer without an axe").wears), (["leather armor"], ["leather armor", "longbow", "Arrow"]))  # nor what such a one has without being told

    def test_a_name_stays_in_one_piece(self):
        who = self.society()
        for name in ("Fire and Ice", "Blade without Mercy", "Doom, the Last One"):
            self.assertEqual(who(f'a knight with a dagger called "{name}" and a red cloak').wears[-2:], ["red cloak", f"{name}: dagger"], name)

    def test_people_belong_to_the_users_world(self):
        """The same sentence gives somebody else in another world, and what it says itself always counts more"""
        who, plain = self.society(), "a guard"
        self.assertEqual(who(plain).wears[0], "chainmail")
        base.in_world(self, "guards wear black and silver", "royal guards wear gold", "guards carry greatswords", "villagers are dwarves", "everybody has pale skin", "guards have beards", "nobles speak in an old-fashioned way")
        guard = who(plain)
        self.assertEqual((guard.wears, guard.values["Skin"], guard.unused), (["black chainmail with silver trim", "greatsword"], "pale", []))
        self.assertIn("clothes of guards from 'guards wear black and silver'", worlds.told())
        self.assertEqual(who("a royal guard").wears[0], "gold chainmail")  # who is meant more closely
        self.assertEqual(who("a guard with a dagger, in red chainmail").wears, ["red chainmail", "dagger"])
        self.assertEqual(who("a guard in chainmail without a weapon").wears, ["black chainmail with silver trim"])  # chainmail, in the colors of the guards
        self.assertEqual((who("a villager").values["Race"], who("an elven villager").values["Race"]), ("Dwarf", "Elf"))
        self.assertEqual(who("a guard with dark skin").values["Skin"], "dark")
        for sentence in ("a female guard", "an elven guard"):
            self.assertNotIn("beard", who(sentence).unused, sentence)
        self.assertEqual(who("a noble").unused, [])  # how somebody talks is nothing to wear
        base.in_world(self, "guards wear red robes")
        self.assertEqual((who(plain).wears[0], who("a cook").wears[0]), ("red Conjurer's Robe", who("a cook").wears[0]))
        worlds.told()

    def test_who_has_no_trade_is_called_what_was_said(self):
        who = self.society()
        for sentence, title, many in (("a bride in a white dress", "Bride", 1), ("a groom", "Groom", 1), ("six wedding guests", "Wedding Guest", 6), ("a ghost", "Ghost", 1), ("the spirit of a drowned sailor", "Ghost Sailor", 1), ("a ghostly woman", "Ghost Woman", 1),
                                      ("three ghosts of pupils", "Ghost Pupil", 3), ("a lighthouse keeper", "Lighthouse Keeper", 1), ("a mermaid", "Mermaid", 1), ("a lazy usher", "Lazy Usher", 1), ("a wise old dockmaster in dark robes", "Old Wise Dockmaster", 1), ("a wise old advisor in dark robes", "Advisor", 1), ("a wise old man", "Old Wise Man", 1), ("a stranger", "Stranger", 1), ("the ghost of the miller: a pale man", "Ghost of the Miller", 1)):
            one = who(sentence)
            self.assertEqual((one.title, one.many), (title, many), sentence)
        self.assertEqual((who("a bride").values["Gender"], who("a groom").values["Gender"], who("a ghost").values["Skin"]), ("Female", "Male", "pale blue"))
        self.assertIn("'mermaid' is only its name", who("a mermaid").told[-1])  # so nobody believes that she has a tail
        for words in ("a bride", "a ghost", "wedding guests", "a lighthouse keeper"):
            self.assertTrue(people.is_somebody(words, self.rows, self.beings, {}), words)

    def test_what_every_robe_is_needs_no_word(self):
        who = self.society()
        for words in ("a long flowing crimson robe", "a crimson silk robe", "a silken robe", "a flowing, long black robe"):
            self.assertEqual((who(f"an old king in {words}").unused, who(f"in {words}").unused), ([], []), words)  # also when somebody who is there gets it
        self.assertEqual(who("a woman with long hair and a blue robe").wears, who("a woman with long hair and a long blue robe").wears)

    def test_a_king_gets_his_crown(self):
        who = self.society()
        for sentence in ("a tall king with a golden crown", "a king with a crown on his head", "a king who wears a crown"):
            king = who(sentence)
            self.assertIn("golden circlet", king.wears, sentence)
            self.assertNotIn("crown", " ".join(king.unused), sentence)

    def test_a_name_after_a_title(self):
        who = self.society()
        for sentence, title, unused in (("King Harald III in chainmail", "King Harald III", []), ("Guard Captain Rolf with a dagger", "Captain Rolf", []), ("Captain Elsbeth in full plate", "Captain Elsbeth", []), ("a captain in full plate", "Captain", []), ("Usher Thomas in a blue robe", "Usher Thomas", []), ("a Guard in chainmail", "Guard", []), ("Sir Edmund of Thorn in full plate", "Sir Edmund of Thorn", [])):
            one = who(sentence)
            self.assertEqual((one.title, one.unused), (title, unused), sentence)
        for words, is_one in (("King Aldric", True), ("Jester Pip with a dagger", True), ("king aldric", False), ("Stone Statue", False), ("Wolf Cloak", False)):
            self.assertEqual(people.is_somebody(words, self.rows, self.beings, {}), is_one, words)

    def test_a_first_name_tells_a_woman_wherever_it_stands(self):
        who = self.society()
        for sentence, sex in (("Marta the cook", "Female"), ("Cook Marta", "Female"), ("Old Marta: an innkeeper", "Female"), ("Captain Elsbeth in full plate", "Female"), ("Guard Rose", "Female"),
                              ("John Garcia: a cook", "Male"), ("Cook Luca", "Male"), ("Guard Rolf of Luskana", "Male"), ("Guard of Luskana", "Male"), ("Brother Ezra", "Male"), ("Marta: a man in a dress", "Male")):
            self.assertEqual(who(sentence).values["Gender"], sex, sentence)

    def test_a_name_before_a_colon_is_somebody_if_what_follows_is(self):
        self.society()
        for words, is_one in (("Skarr: a barbarian with a greataxe, a cloak and a crown", True), ("Tom: an old smith without a beard", True), ("Mira the Bold: a guard in full plate with a closed helmet and a torch", True),
                              ("two guards: old ones", True), ("Frostbite: a longsword that glows", False), ("Statue: a king with a crown", False), ("Old Painting: a guard", False), ("Red Cloak: a wolf cloak", False)):
            self.assertEqual(people.is_somebody(words, self.rows, self.beings, {}), is_one, words)

    def test_who_is_naked_wears_nothing(self):
        who = self.society()
        self.assertEqual((who("a naked man").wears, who("a woman without clothes").wears), (["no armor"], ["no armor"]))  # or the outfit of a commoner stays on
        self.assertNotIn("no armor", who("a guard without armor").wears)

    def test_people_are_changed_by_their_name(self):
        who = self.society()
        files = {"old_marta.utc": as_gff(struct(FirstName=creatures.text("Old Marta"), LastName=creatures.text(""), Appearance_Type=gff.Word(6), Race=gff.Byte(6), Gender=gff.Byte(1), Comment=gff.CExoString("make_person: an old cook"), Equip_ItemList=gff.List([])), b"UTC ")}
        more = who("long red hair and a blue dress", files, given="Old Marta")
        self.assertEqual((more.code, more.base, more.wears, more.values["Hair"], more.values["Comment"]), ("old_marta", "", ["blue Conjurer's Robe"], "red", "make_person: an old cook | long red hair and a blue dress"))
        self.assertFalse(more.values.keys() & {"First Name", "Classes", "Portrait", "Faction", "Race", "Gender"})  # nobody spoke of these
        cloak = who("cloak: dark blue", files, given="old marta")
        self.assertEqual((cloak.wears, cloak.values.keys(), cloak.unused), (["dark blue cloak"], {"Comment"}, []))
        self.assertEqual(who("no cloak, no weapon", files, given="Old Marta").wears, ["no cloak", "no weapon"])
        self.assertEqual(who("Old Marta: level 5", files).values["Classes"], "5")
        for again in ("Old Marta", "old_marta", "an old cook"):
            self.assertEqual(who(again, files)[:4] + (who(again, files).ready,), ("old_marta", "Old Marta", "", {}, True), again)
        self.assertEqual(who("another old cook", files).title, "Cook")
        self.assertEqual(who("called Martha, with gray hair", files, given="Old Marta").values["First Name"], "Martha")
        self.assertEqual(people.lines_of("Name: Grim\nRace: Dwarf\n- Armor: black"), ["Name: Grim, Race: Dwarf, Armor: black"])
        self.assertEqual(people.lines_of("Grim: a smith\n2. Marta: a cook; a guard"), ["Grim: a smith", "Marta: a cook", "a guard"])

    def test_a_number_before_the_colon_is_no_name(self):
        """A local model wrote these, and got one man called "Two dwarf guards" and one called "10 Servants\""""
        self.assertEqual(people.lines_of("Two dwarf guards: in chainmail and red cloaks, stand at the door"), ["Two dwarf guards, in chainmail and red cloaks, stand at the door"])
        self.assertEqual(people.lines_of("3 guests who sit at the table, drinking: a poet in white with a quill, a priest, and an old smith with a hammer and a beard"),
                         ["a poet in white with a quill, sit at the table, drinking", "a priest, sit at the table, drinking", "an old smith with a hammer and a beard, sit at the table, drinking"])
        self.assertEqual(people.lines_of("Two guards: a dwarf and an elf"), ["a dwarf", "an elf"])
        for line, each in (("Two guards: one with a spear, one with an axe", ["a guard with a spear", "a guard with an axe"]),  # both were nobody: "one with a spear"
                           ("two dwarf guards: one with a red beard and one who sleeps", ["a dwarf guard with a red beard", "a dwarf guard who sleeps"]),
                           ("Two old women at the well: one in red, another with a stick", ["an old woman in red, at the well", "an old woman with a stick, at the well"]),
                           ("Two servants: one old, one young with a tray", ["an old servant", "a young servant with a tray"]),
                           ("Two guards: one dwarf with a spear, one elf", ["one dwarf with a spear", "one elf"]),
                           ("9 guests at the tables: a poet, an old priest in white and a merchant", ["a poet, at the tables", "an old priest in white, at the tables", "a merchant, at the tables", "6 guests, at the tables"]),
                           ("Three guards: a captain, a dwarf", ["a captain", "a dwarf", "another guard"]),
                           ("Five guards: a red cloak and a spear", ["Five guards, a red cloak and a spear"])):  # what all of them have
            self.assertEqual(people.lines_of(line), each)
        for line in ("Seven Fingers: a thief in black", "Guard 1: a dwarf", "Two Rivers Tom: a guard", "King Aldric: a guard, a father and a smith", "One guard: old"):
            self.assertEqual(people.lines_of(line), [line])

    def test_a_name_and_who_that_is_are_one_person(self):
        """"King Aldric, an old king with a white beard and a golden crown" became two: a young Aldric in an outfit of the game, and beside him an old king without a name"""
        for line, each in (("King Aldric, an old king with a white beard in a purple robe and a golden crown", ["King Aldric: an old king with a white beard in a purple robe and a golden crown"]),
                           ("Mira, a young elven bard with a lute, and Tom, an old innkeeper in an apron", ["Mira: a young elven bard with a lute", "Tom: an old innkeeper in an apron"]),
                           ("Make King Aldric, an old king in a robe, and his wife Elia, a queen in white", ["King Aldric: an old king in a robe", "Elia: a queen in white, his wife"]),
                           ("King Aldric, an old king with a white beard, a guard and two servants", ["King Aldric: an old king with a white beard", "a guard", "two servants"]),
                           ("Mira, a guard and two servants", ["Mira: a guard", "two servants"]), ("Mira, a bard with a lute, and a guard in chainmail", ["Mira: a bard with a lute", "a guard in chainmail"]),
                           ("Sister Agnes, a nun, Brother Luke, a monk with a book, and three pilgrims in brown", ["Sister Agnes: a nun", "Brother Luke: a monk with a book", "three pilgrims in brown"]),
                           ("Tom, a guard and a drunk", ["Tom: a guard and a drunk"]), ("Captain Thorne, a soldier with a scar", ["Captain Thorne: a soldier with a scar"]),
                           ("King Thorin, an old dwarf with a king's ring and a golden crown", ["King Thorin: an old dwarf with a king's ring and a golden crown"])):
            self.assertEqual(people.lines_of(line), each)
        for line in ("King Aldric, a guard and two servants", "Two guards, a smith and a cook", "an old man, a farmer", "Guard, a man in chainmail", "a king, a guard and a smith", "Tom: a smith, a father and a drunk"):
            self.assertEqual(people.lines_of(line), [line])

    def test_all_words_for_clothes_dress_somebody(self):
        who = self.society()
        for sentence, wears in (("a king in a crimson robe", "crimson Conjurer's Robe"), ("a cultist in crimson_robe", "crimson Cleric's Robe"), ("a judge in black regalia", "black Noble Outfit"), ("a man in a scarlet kimono", "scarlet Conjurer's Robe"), ("a cook in a white apron", "white Commoner's Tunic"),
                                ("a man in green livery with gold trim", "green commoner's outfit with gold trim"), ("a man in brown overalls", "brown Commoner's Tunic"), ("a man in a red waistcoat", "red Commoner's Tunic"), ("a man in a kilt", "Commoner's Tunic"), ("a man in a black tuxedo", "black commoner's outfit")):
            one = who(sentence)
            self.assertEqual((one.wears[0].lower(), one.unused), (wears.lower(), []), sentence)
        self.assertEqual(who("a woman in a blue shirt, mending a net").wears[0], "blue Conjurer's Robe")  # in the game's tunic she stood there half naked
        king = who("a king in golden plate armor with crimson robes")  # only one of them can be worn
        self.assertEqual((king.wears[0], king.unused), ("golden plate armor with crimson cloth", []))
        self.assertIn("'crimson robe': over armor nothing else can be worn, so the cloth of its armor is crimson", king.told)

    def test_two_of_a_trade_are_two_people(self):
        """"Fisherman: a man ..." and "Fisherman: a woman ..." were refused in one call, and in two calls the second made a woman of the first"""
        said, files = self.tool("Guard: a man in blue armor\nGuard: a woman in a red robe")
        self.assertEqual(sorted((name, int(one["Gender"])) for name, one in files.items() if name.endswith(".utc")), [("guard.utc", 0), ("guard2.utc", 1)], said)
        who, there = self.society(), {name: data for name, data in self.tool_files.items() if name.endswith(".utc")}
        self.assertEqual((who("Guard: a woman in green", {"guard.utc": there["guard.utc"]}).base != "", who("Guard: a man in green", there).code), (True, "guard"))  # the same man in other clothes
        self.assertEqual(who("Guard: in green", there).code, "guard")

    def test_who_looks_alike_and_says_something_else_is_somebody_else(self):
        """Three sailors with the same looks and a line of their own each: in one call that was a strange error, and in three calls one man with the last of the lines"""
        def talks(files):
            return {name[:-4]: [line["text"] for line in dialogs.lines_in(self.tool_files[f"{one['Conversation']}.dlg"])] if str(one.get("Conversation", "")) else [] for name, one in files.items() if name.endswith(".utc")}
        lines = ['a sailor in a blue robe who says "One more!"', 'a sailor in a blue robe who says "The sea calls."', "a sailor in a blue robe"]
        said, files = self.tool("\n".join(lines))
        self.assertEqual(talks(files), {"sailor": ["One more!"], "sailor2": ["The sea calls."], "sailor3": []}, said)
        faces = {(int(one["Appearance_Head"]), int(one["Color_Hair"]), int(one["Color_Skin"])) for name, one in files.items() if name.endswith(".utc")}
        self.assertEqual(len(faces), 3)  # each with a face of their own
        for line, who in ((lines[0], "sailor"), (lines[1], "sailor2")):  # the same once more is the same one
            self.assertIn(f"There already: 'Sailor', blueprint {who}:", self.tool(line, there=self.tool_files)[0])
        files = self.tool('a sailor in a blue robe who says "Good night."', there=self.tool_files)[1]  # who says nothing yet gets the words
        self.assertEqual(talks(files), {"sailor": ["One more!"], "sailor2": ["The sea calls."], "sailor3": ["Good night."]})
        files = self.tool('a sailor in a blue robe who says "Ahoy!"', there=self.tool_files)[1]
        self.assertEqual(talks(files)["sailor4"], ["Ahoy!"])
        files = self.tool('Guard: a man in a blue robe who says "Halt!"\nGuard: a man in a blue robe who says "Move on."', there=self.tool_files)[1]  # what they do instead of a name
        self.assertEqual((talks(files)["guard"], talks(files)["guard2"]), (["Halt!"], ["Move on."]))
        files = self.tool('Tom: a sailor in a blue robe who says "One more!"')[1]
        files = self.tool('Tom: a sailor in a blue robe who says "Good night."', there=self.tool_files)[1]  # a name means the one who has it
        self.assertEqual(talks(files), {"tom": ["Good night."]})

    def test_each_of_a_crowd_has_a_face_of_its_own(self):
        """Four guards of one sentence were four times the same man"""
        files = self.tool("four guards in a blue robe\nthree old dwarf guards with red beards\nKing Aldric in a red robe")[1]
        guard, king = files["guard.utc"], files["king_aldric.utc"]
        dwarf = next(one for name, one in files.items() if name.endswith(".utc") and int(one["Race"]) == 0)
        look = lambda one: tuple(int(one[field]) for field in ("Appearance_Head", "Color_Hair", "Color_Skin"))
        crowd = [look(guard), *(look({**guard, **people.another(guard, n)}) for n in (1, 2, 3))]
        self.assertEqual(len({head for head, *_ in crowd}), 4)
        self.assertGreater(len({hair for _, hair, _ in crowd}), 2)
        self.assertEqual(people.another(guard, 0), {})  # the first one is as the blueprint
        same = [people.another(dwarf, n) for n in (1, 2)]
        self.assertFalse(any("Color_Hair" in one for one in same))  # their beards were said to be red
        beards = [people.faces.words_of("pmd0", int(one.get("Appearance_Head", dwarf["Appearance_Head"]))) & {"beard", "old"} for one in ({}, *same)]
        self.assertEqual(beards[1:], beards[:1] * 2)
        self.assertEqual([people.another(king, n) for n in (1, 2)], [{}, {}])  # who has a name is the same one everywhere
        self.assertEqual(people.another({**guard, "Comment": gff.CExoString("by hand")}, 1), {})  # who was not made from a sentence stays as they are
        there = [{"TemplateResRef": "guard"}, {"TemplateResRef": "somebody"}, {"TemplateResRef": "Guard"}]
        self.assertEqual(shelf.own_face(there, guard), people.another(guard, 2))
        self.assertEqual((shelf.own_face([], guard), shelf.face_given({**guard, **people.another(guard, 3)}, guard)), ({}, 3))
        self.assertEqual((shelf.face_given(guard, guard), shelf.face_given({**guard, **people.another(guard, 3), "Appearance_Head": gff.Byte(77)}, guard)), (0, 0))  # a face that somebody chose stays

    def test_a_garment_that_nobody_knows_leaves_the_person(self):
        who = self.society()
        with mock.patch.object(people.Sentence, "fits", lambda self, phrase: "robe" not in phrase.lower()):
            one = who("a cook in a crimson robe with a red cloak")
        self.assertEqual((one.title, one.unused), ("Cook", ["crimson Conjurer's Robe"]))  # said, and in the clothes of a cook
        self.assertEqual(one.wears[:2], [who("a cook").wears[0], "red cloak"])

    def tool(self, who, there=None, **more):
        """make_person as the server has it, with every library on the shelf. The module is a plan. there: its files"""
        self.society()
        plan = plans.Plan(dict(there or {}), ())
        plan.needs_area = lambda: None  # there is one somewhere
        with mock.patch.object(aurora_mcp, "jobs", lambda: plan), mock.patch.object(aurora_mcp, "own_files", lambda: dict(plan.drv.check.files())), mock.patch.object(aurora_mcp, "module_haks", list), \
                mock.patch.object(aurora_mcp, "shown", lambda text: [text]), mock.patch.object(base.palette, "rows", lambda kind, *_: self.rows if kind == "item" else self.beings if kind == "creature" else []):
            said = aurora_mcp.make_person(who, **more)
        self.tool_files = plan.drv.check.files()
        return "\n".join(str(getattr(one, "text", one)) for one in said), {name: module_check.load_gff(data)[0] for name, data in plan.drv.check.files().items()}

    def test_make_person_makes_two(self):
        said, files = self.tool("Grim: an old dwarf guard with a red beard, level 5\na woman in a blue robe")
        self.assertIn("Made 'Grim', blueprint grim", said)
        self.assertEqual((int(files["grim.utc"]["Race"]), int(files["grim.utc"]["ClassList"][0]["ClassLevel"])), (0, 5))
        self.assertEqual(sorted(int(one["Gender"]) for name, one in files.items() if name.endswith(".utc")), [0, 1])

    def test_without_the_library_the_tool_says_so(self):
        with mock.patch.object(shelf, "FOLK", []):
            with self.assertRaisesRegex(ValueError, "No library that is here makes people"):
                self.tool("an old guard")
            self.assertFalse(aurora_mcp.are_people({}, ())("an old guard"))  # and the engine goes on: then it is a thing


if __name__ == "__main__":
    unittest.main()
