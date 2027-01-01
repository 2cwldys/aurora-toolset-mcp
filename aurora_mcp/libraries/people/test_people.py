"""Tests of the library people: who is meant by a sentence, and what fits to them. The game's items, creatures and tables are made up"""
import re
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
import crowds  # noqa: E402
import groups  # noqa: E402
import hakbox  # noqa: E402
import jobs  # noqa: E402
import levels  # noqa: E402
import module_check  # noqa: E402
import palette  # noqa: E402
import paper  # noqa: E402
import people  # noqa: E402
import plans  # noqa: E402
import shelf  # noqa: E402
import terrain  # noqa: E402
import test_smallgame  # noqa: E402
import wardrobe  # noqa: E402
import whereto  # noqa: E402
import worlds  # noqa: E402
from test_harness import as_gff, struct  # noqa: E402


class Numbers(unittest.TestCase):
    def test_numbers_in_words_go_to_twenty(self):
        self.assertEqual([people.number_in(f"{many} soldiers") for many in ("nine", "twelve", "fifteen", "twenty", "a dozen")], [(9, "soldiers")] + [(12, "soldiers")] * 4)  # twelve of one sentence at most


class People(base.WithToolset):
    def test_the_own_name_is_no_word_that_was_not_used(self):
        """"Berta, a baker; two guards. Berta bows" said: Not used: 'berta'. What she does is no longer in it then"""
        who = self.society()
        self.assertEqual(who("Berta: a baker. Berta").unused, [])
        self.assertEqual(who("Berta: a baker. Berta with a ruby").unused, ["ruby"])

    def test_a_rider_has_a_body_for_it_and_a_horse(self):
        who = self.society()
        knight = who("a fat guard on a black horse")
        self.assertEqual((knight.values["Phenotype"], knight.values["Tail"], knight.told, knight.unused), ("5", "Horse, Black, saddle", ["rides a black horse with a saddle"], []))
        pair = who("two mounted guards")
        self.assertEqual((pair.many, pair.values["Phenotype"], "others have horses" in pair.told[0]), (2, "3", True))
        self.assertNotIn("Tail", who("a guard at the gate").values)
        goblin = who("a goblin on a horse")
        self.assertEqual(("Tail" in goblin.values, [line.partition(":")[0] for line in goblin.told if "horse" in line]), (False, ["no horse"]))

    def test_riders_need_room(self):
        rider, walker = gff.Struct(0, Phenotype=gff.Int(3), Tail_New=gff.Dword(29)), gff.Struct(0, Phenotype=gff.Int(0), Tail_New=gff.Dword(0))
        for fields, room in ((rider, jobs.riding.ROOM), (walker, 0.4)):
            work = mock.Mock(blueprints=lambda kind: [{"resref": "guard", "path": ["Guard"]}], files=lambda: {"guard.utc": b"x"}, haks=lambda: [])
            with mock.patch.object(jobs, "load_gff", lambda data: (fields, "UTC")), mock.patch.object(jobs.walk, "ground_of", lambda *_: (-0.3, -0.3, 0.3, 0.3)):
                self.assertAlmostEqual(jobs.Jobs.room_of(work, "creature", "guard"), room)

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
        self.assertEqual((marta.code, marta.base, marta.wears), ("old_marta", "nw_comfemale", ["brown dress"]))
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
                                ("a woman in a brown dress without a cloak, with a dagger", ["brown dress", "dagger"]), ("a tiefling with a dagger without horns", ["dagger"])):
            one = who(sentence)
            self.assertEqual((one.wears[-len(wears):], one.unused), (wears, []), sentence)
            self.assertNotRegex(" ".join(one.wears).lower(), "without|helm|cloak|shield")
        self.assertEqual((who("an archer without a bow").wears, who("an archer without an axe").wears), (["leather armor"], ["leather armor", "longbow", "Arrow"]))  # nor what such a one has without being told

    def test_an_archer_of_any_people_has_a_bow(self):
        """A goblin archer came with a morningstar and a gnoll archer with a battleaxe, for each kept what the creature of the game has in its hand"""
        who = self.society()
        for sentence, base_, wears in (("a goblin archer", "nw_goblinb", []), ("a goblin", "nw_goblina", []), ("a goblin guard", "nw_goblina", []), ("a gnoll archer", "nw_gnoll001", ["longbow", "Arrow"]), ("a gnoll", "nw_gnoll001", []),
                                       ("a gnoll archer with a dagger", "nw_gnoll001", ["dagger"]), ("a gnoll archer without a bow", "nw_gnoll001", []), ("a goblin with a dagger", "nw_goblina", ["dagger"])):
            one = who(sentence)
            self.assertEqual((one.base, one.wears, one.unused), (base_, wears, []), sentence)
        self.assertEqual((who("a halfling archer").wears[1:], who("a human archer").wears[1:]), (["shortbow", "Arrow"], ["longbow", "Arrow"]))  # a longbow is too large for the small
        for sentence, base_, title in (("a lizardfolk archer", "nw_oldwarra", "Lizardfolk Archer"), ("a lizardfolk", "nw_oldwarra", "Lizardfolk"), ("a lizardfolk shaman", "nw_oldmaga", "Lizardfolk Shaman"),
                                       ("two lizardmen", "nw_oldwarra", "Lizardman"), ("a lizardman shaman", "nw_oldmaga", "Lizardman Shaman"), ("a lizard man", "nw_oldwarra", "Lizard Man")):  # the game has none that is called only that: it became a man
            one = who(sentence)
            self.assertEqual((one.base, one.title, one.unused), (base_, title, []), sentence)
        self.assertIn("too large", " ".join(who("a halfling with a longbow").told))
        self.assertNotIn("too large", " ".join(who("a human with a longbow").told))

    def test_who_plays_sells_and_carries_a_lamp(self):
        """A flute player was a commoner without a rapier, a honey seller had the clothes of a farmer, and a lantern in a hand was left out without a word"""
        who, job = self.society(), lambda words: next((job.roles for job in people.JOBS if re.fullmatch(job.words, words, re.I)), "")
        self.assertEqual({job(words) for words in ("bard", "fiddler", "flute player", "drummer", "violinists")}, {"bard"})
        self.assertEqual({job(words) for words in ("merchant", "seller", "hawkers", "stallkeeper")}, {"merchant"})
        self.assertEqual(job("player"), "")  # whoever plays the module is no bard
        dagger = next(row for row in self.rows if row["path"][-1] == "Dagger")
        self.rows.append(dagger | {"path": [*dagger["path"][:-1], "Torch"]})
        guard = who("a guard with a lantern")
        self.assertIn("torch", guard.wears)
        self.assertIn("the game has no lantern that a hand can hold, so it is a torch", guard.told)
        self.assertNotIn("torch", who("a guard").wears)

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

    def test_a_barrel_is_nobody(self):
        """"A barrel stands beside the bar" made a man called Barrel, and a roast boar one called Roast"""
        who = self.society()
        for sentence, what in (("a barrel stands beside the bar", "a barrel"), ("a roast boar lies on the table", "a roast boar"), ("an old chest", "an old chest"), ("A barrel stands beside the bar", "A barrel"), ("A cow bell hangs at the gate", "A cow bell"), ("a witch hat", "a witch hat")):
            with self.assertRaisesRegex(ValueError, f"'{what}' is a thing and nobody: furnish"):
                who(sentence)
        for sentence in ("a cook at the stove", "Barrel: a fat man", "a chair maker sits by the fire", "a stout miller in a chair", "A cow at the gate"):
            self.assertTrue(who(sentence).title, sentence)

    def test_two_with_clothes_of_their_own_are_two(self):
        """"Mira wears a green dress, Jorin a blue coat" was one Mira in a "Jorin Blue Coat" """
        for text, those in (("Mira wears a green dress, Jorin a blue coat", ["Mira wears a green dress", "Jorin wears a blue coat"]),
                            ("Mira in a green dress and Jorin in a blue coat sit at a table", ["Mira wears a green dress and sits at a table", "Jorin wears a blue coat and sits at a table"]),
                            ("Mira, a singer, wears a green dress, and Jorin a blue coat", ["Mira: a singer, wears a green dress", "Jorin wears a blue coat"]),
                            ("The king wears a crown, and Mira a dress", ["The king wears a crown", "Mira wears a dress"]), ("Mira with a lute and Jorin with a drum play music", ["Mira has a lute and plays music", "Jorin has a drum and plays music"]),
                            ("Lia wears a dress and a red hat", ["Lia wears a dress and a red hat"]), ("Mira wears a green dress and Jorin stands at the bar", ["Mira wears a green dress and Jorin stands at the bar"])):
            self.assertEqual(people.lines_of(text), those, text)

    def test_two_in_two_places_are_two(self):
        """"Mira sits at the bar, Jorin at the table" was one Mira Jorin"""
        for text, those in (("Mira sits at the bar, Jorin at the table", ["Mira sits at the bar", "Jorin sits at the table"]), ("Mira plays the lute and Jorin the drum", ["Mira plays the lute", "Jorin plays the drum"]),
                            ("A cook stands at the stove, a maid at the table and a boy by the fire", ["A cook stands at the stove", "a maid stands at the table", "a boy stands by the fire"]),
                            ("Two guards stand at the gate, a maid at the well", ["Two guards stand at the gate", "a maid stands at the well"]), ("A knight stands at the gate, a sword at his belt", ["A knight stands at the gate, a sword at his belt"]),
                            ("Three guards stand at the gate, one of them wears a red cloak", ["two guards stand at the gate and one guard stands at the gate in a red cloak"])):
            self.assertEqual(people.lines_of(text), those, text)

    def test_what_somebody_eats_or_hunts_is_not_what_they_are(self):
        """Five hunters who eat roast boar were five boars"""
        who = self.society()
        for sentence, title in (("five hunters in brown furs eat roast boar", "Hunter"), ("a priest hunts a wolf", "Priest"), ("a tall dark-skinned woman in a red dress", "Tall Woman")):
            one = who(sentence)
            self.assertEqual(one.title, title, sentence)
            self.assertNotIn("boar", one.base)

    def test_what_somebody_wears_ends_before_what_they_do(self):
        """"A queen in a golden gown plays the same scene" had no gown, and nobody was told what got lost"""
        one = self.society()("a queen in a golden gown plays the same scene")
        self.assertIn("golden", one.wears[0])
        self.assertIn("plays the same scene", one.unused)

    def test_who_has_no_trade_is_called_what_was_said(self):
        who = self.society()
        for sentence, title, many in (("a bride in a white dress", "Bride", 1), ("a groom", "Groom", 1), ("six wedding guests", "Wedding Guest", 6), ("a ghost", "Ghost", 1), ("the spirit of a drowned sailor", "Ghost Sailor", 1), ("a ghostly woman", "Ghost Woman", 1),
                                      ("three ghosts of pupils", "Ghost Pupil", 3), ("a lighthouse keeper", "Lighthouse Keeper", 1), ("a mermaid", "Mermaid", 1), ("a lazy usher", "Lazy Usher", 1), ("a village elder", "Village Elder", 1), ("three elders", "Elder", 3), ("the elder of the village", "Elder", 1), ("an elder dwarf", "Old Dwarf", 1), ("a wise old wayfarer in dark robes", "Old Wise Wayfarer", 1), ("a wise old soothsayer in dark robes", "Soothsayer", 1), ("the harbor master", "Harbor Master", 1), ("Twelve people live there", "Commoner", 12), ("five persons", "Commoner", 5), ("a wise old advisor in dark robes", "Advisor", 1), ("a wise old man", "Old Wise Man", 1), ("a stranger", "Stranger", 1), ("the ghost of the miller: a pale man", "Ghost of the Miller", 1)):
            one = who(sentence)
            self.assertEqual((one.title, one.many), (title, many), sentence)
        self.assertEqual((who("a bride").values["Gender"], who("a groom").values["Gender"], who("a ghost").values["Skin"]), ("Female", "Male", "pale blue"))
        self.assertEqual(who("a mermaid").values["Gender"], "Female")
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
                              ("John Garcia: a cook", "Male"), ("Cook Luca", "Male"), ("Guard Rolf of Luskana", "Male"), ("Guard of Luskana", "Male"), ("Brother Ezra", "Male"), ("Marta: a man in a dress", "Male"),
                              ("Pim: her son", "Male"), ("her son Pim stands at the door", "Male"), ("his daughter Kim waits", "Female"), ("his daughter", "Female"), ("Kim: her cook, a man with a beard", "Male")):  # whose they are tells nothing of themselves
            self.assertEqual(who(sentence).values["Gender"], sex, sentence)

    def test_a_name_before_a_colon_is_somebody_if_what_follows_is(self):
        self.society()
        for words, is_one in (("Skarr: a barbarian with a greataxe, a cloak and a crown", True), ("Tom: an old smith without a beard", True), ("Mira the Bold: a guard in full plate with a closed helmet and a torch", True),
                              ("two guards: old ones", True), ("Frostbite: a longsword that glows", False), ("Statue: a king with a crown", False), ("Old Painting: a guard", False), ("Red Cloak: a wolf cloak", False)):
            self.assertEqual(people.is_somebody(words, self.rows, self.beings, {}), is_one, words)

    def test_who_does_something_with_a_thing_is_somebody(self):
        """"A guard reads a book" was no person, for a book stands at the end as in "a guard helmet": make_person refused it as a thing"""
        self.society()
        for words, is_one in (("a guard polishes his greatsword", True), ("a guard reads a book", True), ("an old smith carries a battleaxe by the fire", True), ("two guards carry the battleaxe", True), ("a guard drinks some potion", True),
                              ("a guard battleaxe", False), ("a wolf cloak", False), ("the king's greatsword", False), ("a smith statue carries a battleaxe", False)):
            self.assertEqual(people.is_somebody(words, self.rows, self.beings, {}), is_one, words)

    def test_a_name_before_a_comma_is_somebody_as_well(self):
        """preview(what="Marta, a stout cook in a green apron") knew no shape of that name, though make_person did"""
        self.society()
        for words, is_one in (("Marta, a stout guard in a green cloak", True), ("Old Tom, the smith with one eye", True), ("Tom the smith, fat", True), ("Make Tom, a fat smith", True),
                              ("Frostbite, a longsword that glows", False), ("Statue, a king with a crown", False), ("Red Cloak, a wolf cloak", False), ("A chest, a smith could have made it", False)):
            self.assertEqual(people.is_somebody(words, self.rows, self.beings, {}), is_one, words)

    def test_what_somebody_holds_is_read_before_not_hostile(self):
        """"Two trolls stand behind Grumm with clubs, not hostile": once their place was taken out, "clubs not hostile" was one word that nobody knew, and they had no clubs"""
        who = self.society()
        for words in ("two goblins with daggers not hostile", "two goblins with daggers, not hostile"):
            one = who(words)
            self.assertEqual((one.wears, one.unused, one.values["Faction"]), (["dagger"], [], "Commoner"), words)

    def test_who_raises_a_dagger_has_one(self):
        """High Priestess Nerissa became a dagger with the name "High Priestess Raises a Crooked Dagger\""""
        who = self.society()
        for words in ("a goblin raises a dagger", "a goblin brandishes a dagger", "a goblin who lifts his dagger", "a goblin raises a crooked dagger"):
            one = who(words)
            self.assertEqual((one.wears, one.called.lower() if hasattr(one, "called") else "goblin"), (["dagger"], "goblin"), words)

    def test_a_weapon_that_nobody_sees_is_told(self):
        """A troll is a single model without hands for a weapon. The answer said that it wears a club, and none was to be seen"""
        rules = mock.Mock(haks=(), rows=lambda name: [{"MODELTYPE": "P"}, {"MODELTYPE": "S"}, {"MODELTYPE": "L"}])
        for look, slots, unseen in ((1, ("right hand",), True), (2, ("right hand",), False), (0, ("right hand",), False), (1, ("chest",), False), (9, ("right hand",), False)):
            with mock.patch.object(people.wardrobe, "kind_of", lambda *_: ("", "", slots)):
                self.assertIs(people.holds_unseen({"Appearance_Type": look}, [{"BaseItem": 1}, None], rules), unseen, (look, slots))

    def test_who_attacks_everybody_is_hostile(self):
        """"Who" begins what somebody does, and that is cut off first: a necromancer who attacks everybody was a commoner, and players walked past him"""
        who = self.society()
        for words, side in (("a necromancer who attacks everybody", "Hostile"), ("a guard with a greatsword who attacks on sight", "Hostile"), ("two guards who attack everyone they see", "Hostile"), ("a farmer, attacks all players at once", "Hostile"),
                            ("an old man who always attacks anybody who comes too close, with a red cloak", "Hostile"), ("a farmer who is hostile to players", "Hostile"), ("a farmer who kills strangers on sight", "Hostile"),
                            ("a farmer who attacks wolves", "Commoner"), ("a farmer who attacks everybody who draws a weapon", "Commoner"), ("a farmer who is attacked by everybody", "Commoner"), ("a guard who never attacks anybody", "Defender"), ("a bandit", "Hostile"), ("a bandit with a sword, not hostile", "Commoner"), ("two bandits who are not hostile at first", "Commoner"), ("a farmer who is not yet hostile", "Commoner")):
            one = who(words)
            self.assertEqual((one.values["Faction"], one.unused if side == "Hostile" else []), (side, []), words)
        self.assertIn("red cloak", who("an old man who attacks everybody, with a red cloak").wears)

    def test_who_is_naked_wears_nothing(self):
        who = self.society()
        self.assertEqual((who("a naked man").wears, who("a woman without clothes").wears), (["no armor"], ["no armor"]))  # or the outfit of a commoner stays on
        self.assertNotIn("no armor", who("a guard without armor").wears)

    def test_a_portrait_shows_the_hair_and_the_beard_that_were_said(self):
        """Borin the smith got a red beard, and his portrait went on showing a gray one: that is the first thing a player sees of him"""
        faces = people.faces
        names = [f"{start}_{key}_" for start, listed in faces.PORTRAITS.items() for key in faces.table_of(listed)]
        self.enterContext(mock.patch.object(faces, "portraits", lambda haks=(): {name: n for n, name in enumerate([*names, "borin_himself_"])}))
        shows = lambda one: faces.shown(names.index(one.values["Portrait"]))
        who = self.society()
        borin = who("Borin: a bald dwarven smith with a grey beard")
        self.assertEqual(shows(borin), ("dw_m", {*"innkeeper merchant commoner smith bald beard gray".split()}))
        for said, seen, hidden in (("Aldric: an old king with a white beard", {"beard", "white"}, {"hat"}), ("Alaric: a human wizard with a long grey beard", {"beard", "gray", "wizard"}, {"helmet"})):
            _, words = shows(who(said))
            self.assertEqual((seen <= words, words & hidden), (True, set()), said)
        there = lambda portrait: {"borin.utc": as_gff(struct(FirstName=creatures.text("Borin"), LastName=creatures.text(""), Appearance_Type=gff.Word(0), Race=gff.Byte(0), Gender=gff.Byte(0), PortraitId=gff.Word(portrait), Comment=gff.CExoString("")), b"UTC ")}
        old = there(names.index(borin.values["Portrait"]))
        for said, start, seen, gone in (("a red beard", "dw_m", {"beard", "red"}, {"gray"}), ("a black beard", "dw_m", {"beard", "black"}, {"gray"}), ("make him a woman with blond hair", "dw_f", {"blond"}, {"beard"})):
            with self.subTest(said):
                kin, words = shows(who(said, old, given="Borin"))
                self.assertEqual((kin, seen <= words, gone & words), (start, True, set()))
        for said, those in (("a gray beard", old), ("a blue robe", old), ("a red beard", there(len(names)))):  # it shows that already; nobody spoke of it; and that one somebody has painted
            with self.subTest(said):
                self.assertNotIn("Portrait", who(said, those, given="Borin").values)

    def test_a_weapon_on_the_back_is_in_the_hand_or_in_the_pack_and_it_is_said(self):
        """A hunter with a bow on his back and a dagger at his belt was refused, for a bow takes both hands. An axe on a back came into the hand without a word"""
        who = self.society()
        arms = lambda one: [phrase for phrase in one.wears if re.search("axe|bow|dagger|sword", phrase)]
        shown = "the game shows no weapon on a back or at a belt"
        for said, held, pack, told in (
                ("a guard with a battleaxe on his back", ["battleaxe"], None, [f"{shown}, so the battleaxe is in the hand"]),
                ("a hunter with a longbow on his back and a dagger at his belt", ["longbow"], "nw_wswdg001", [f"{shown}, so the longbow is in the hand", f"the dagger is in the pack, for {shown}"]),
                ("a hunter with a longbow on his back and a dagger in his hand", ["dagger"], "nw_wbwln001", [f"the longbow is in the pack, for {shown}"]),
                ("a farmer with a dagger and a longbow", ["dagger"], "nw_wbwln001", ["the longbow is in the pack, for it takes both hands"]),
                ("a guard with a battleaxe and a red cloak on his back", ["battleaxe"], None, [])):
            with self.subTest(said):
                one = who(said)
                self.assertEqual((arms(one), one.values.get("Add Items"), one.told), (held, pack, told))
                self.assertEqual("Arrow" in one.wears, "longbow" in said)

    def test_people_are_changed_by_their_name(self):
        who = self.society()
        files = {"old_marta.utc": as_gff(struct(FirstName=creatures.text("Old Marta"), LastName=creatures.text(""), Appearance_Type=gff.Word(6), Race=gff.Byte(6), Gender=gff.Byte(1), Comment=gff.CExoString("make_person: an old cook"), Equip_ItemList=gff.List([])), b"UTC ")}
        more = who("long red hair and a blue dress", files, given="Old Marta")
        self.assertEqual((more.code, more.base, more.wears, more.values["Hair"], more.values["Comment"]), ("old_marta", "", ["blue dress"], "red", "make_person: an old cook | long red hair and a blue dress"))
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

    def test_a_race_and_a_trade_are_one_person(self):
        """"Tilda, a human woman, a knight in silver plate" was a woman without a trade, and beside her a knight, a man"""
        for line, each in (("Tilda, a human woman, a knight in silver plate", ["Tilda: a human woman, a knight in silver plate"]), ("Tilda, a young woman with red hair, a knight", ["Tilda: a young woman with red hair, a knight"]),
                           ("Tilda Fenn, the innkeeper, a stout woman in a green dress", ["Tilda Fenn: the innkeeper, a stout woman in a green dress"]), ("Odo, a dwarf, a smith in an apron", ["Odo: a dwarf, a smith in an apron"]),
                           ("Tilda, a human woman, and a knight in silver plate", ["Tilda: a human woman", "a knight in silver plate"]), ("Odo, a man in black, a woman in white", ["Odo: a man in black", "a woman in white"]),
                           ("Odo, a dwarf, two guards", ["Odo: a dwarf", "two guards"]), ("Odo, an old dwarf, a smith and a guard", ["Odo: an old dwarf", "a smith", "a guard"])):
            self.assertEqual(people.lines_of(line), each)
        tilda = self.society()("Tilda: a human woman, a knight in silver plate")
        self.assertEqual((tilda.title, tilda.values["Gender"], tilda.values["Classes"].split()[0], tilda.unused), ("Tilda", "Female", "Fighter", []))

    def test_everyday_trades_are_trades_and_a_word_for_a_woman_is_one(self):
        """A judge was a man called Judge of whom nobody knew what he wears, and a milkmaid a man"""
        who = self.society()
        for sentence, sex in (("a judge", "Male"), ("a sheriff", "Male"), ("a milkmaid", "Female"), ("a shepherdess", "Female"), ("a governess", "Female"), ("a stowaway", "Male"), ("the accused", "Male"), ("a lamplighter", "Male"), ("a chef", "Male")):
            one = who(sentence)
            self.assertEqual((one.values["Gender"], one.unused), (sex, []), sentence)
        self.assertEqual(who("a mermaid").title, "Mermaid")  # she is no maid

    def test_a_word_that_only_makes_another_one_stronger_is_no_color(self):
        """"A very old man", "a strong man" and "a rich dwarf" were refused: what color is 'very'?"""
        who = self.society()
        for sentence in ("a very old man", "a strong man", "a rich dwarf", "a dusty traveler", "a bright young man", "a very tired guard"):
            self.assertNotIn("Skin", {name: value for name, value in who(sentence).values.items() if value in ("very", "strong", "rich", "dusty", "bright")}, sentence)
        self.assertEqual([who(sentence).values["Skin"] for sentence in ("a very light woman", "a black man", "a swarthy sailor", "a sunburned farmer")], ["light", "very dark", "swarthy", "sunburned"])

    def test_what_a_beast_does_is_no_part_of_its_name(self):
        """"The wolf that takes a lamb every night: he ..." stood there as a man of that name"""
        self.assertEqual([people.name_in(line, lambda words: False) for line in ("the wolf that takes a lamb every night: a wolf", "Bruno, a smith: he sings", "Greyfang: a wolf that kills sheep")],
                         [("wolf", "that takes a lamb every night, a wolf"), ("Bruno", "a smith: he sings"), ("Greyfang", "a wolf that kills sheep")])

    def test_a_wig_is_their_own_hair_and_the_answer_says_so(self):
        one = self.society()("a judge with a white wig")
        self.assertIn("the game knows no wigs", " ".join(one.told))
        self.assertEqual((one.values["Hair"], [word for word in one.unused if "wig" in word]), (self.society()("a judge with white hair").values["Hair"], []))

    def test_a_word_before_a_trade_is_part_of_the_name(self):
        """"A storm knight" was a Knight, and 'storm' was not used"""
        who = self.society()
        for sentence, title, many in (("a storm knight in silver plate", "Storm Knight", 1), ("a storm knight", "Storm Knight", 1), ("six storm knights", "Storm Knight", 6), ("an old silk merchant", "Silk Merchant", 1), ("a harbor guard with a spear", "Harbor Guard", 1),
                                      ("a brave knight", "Knight", 1), ("a red knight", "Red Knight", 1), ("Tilda: a storm knight", "Tilda", 1)):
            one = who(sentence)
            self.assertEqual((one.title, one.many), (title, many), sentence)
            if title.split()[-2:-1] in (["Storm"], ["Silk"], ["Harbor"]):
                self.assertEqual([word for word in one.unused if word != "spear"], [], sentence)
                self.assertIn("is only in its name", " ".join(one.told), sentence)

    def test_another_is_one_more_and_nobodys_name(self):
        """The second one was called "Another Knight", so nobody who asked for the knights found them"""
        who = self.society()
        for sentence in ("another knight", "a second knight", "another knight with a spear", "the other knight", "a third knight"):
            self.assertEqual((who(sentence).title, who(sentence).many), ("Knight", 1), sentence)
        self.assertEqual(who("another storm knight").title, "Storm Knight")

    def test_an_animal_has_one_coat_and_the_answer_says_which_others_there_are(self):
        """"A brown wolf" was a gray one, with "Not used: 'brown'" and no word of the wolves in other colors"""
        self.society()
        self.game.update({f"nw_wolf{n}.utc": self.game["nw_goblina.utc"] for n in range(3)})
        wolves = [{"path": ["Animals", "Canine", name], "resref": f"nw_wolf{n}", "tab": "Standard"} for n, name in enumerate(("Wolf", "Dire Wolf", "Winter Wolf"))]
        one = people.understood("a brown wolf", self.rows, [*self.beings, *wolves], {})
        self.assertEqual((one.title, one.unused), ("Wolf", []))
        self.assertIn("'brown': the game has this one in a single coat, for it is one whole model. Beside it in the palette: Dire Wolf, Winter Wolf. make_monster without a model repaints one", one.told)

    def test_a_hat_is_on_the_head_that_was_chosen(self):
        """A farmer with a straw hat had a head with a hat, and "Not used: 'straw hat'" stood in the answer. For a dwarf there is none, and of a plain hat nobody said that"""
        who = self.society()
        for sentence, said, tag in (("a farmer with a straw hat", "straw hat", "hat"), ("a miller with a leather cap", "leather cap", "hat"), ("a pilgrim with a brown hood", "brown hood", "hood")):
            one = who(sentence)
            self.assertIn(tag, people.faces.words_of("pmh0", one.values["Head"]), sentence)
            self.assertEqual(one.unused, [], sentence)
            self.assertIn(f"{said!r}: head {one.values['Head']} of the game has the nearest, a {tag} in a color and shape of its own", one.told)
        self.assertEqual((who("a dwarf miner with a straw hat").unused, who("a dwarf miner with a hat").unused, who("a farmer with a hat").unused), (["straw hat"], ["hat"], []))

    def test_all_words_for_clothes_dress_somebody(self):
        who = self.society()
        for sentence, wears in (("a king in a crimson robe", "crimson Conjurer's Robe"), ("a cultist in crimson_robe", "crimson Cleric's Robe"), ("a judge in black regalia", "black Noble Outfit"), ("a man in a scarlet kimono", "scarlet Conjurer's Robe"), ("a cook in a white apron", "white Commoner's Tunic"),
                                ("a man in green livery with gold trim", "green commoner's outfit with gold trim"), ("a man in brown overalls", "brown Commoner's Tunic"), ("a man in a red waistcoat", "red Commoner's Tunic"), ("a man in a kilt", "Commoner's Tunic"), ("a man in a black tuxedo", "black commoner's outfit")):
            one = who(sentence)
            self.assertEqual((one.wears[0].lower(), one.unused), (wears.lower(), []), sentence)
        self.assertEqual(who("a woman in a blue shirt, mending a net").wears[0], "blue dress")  # in the game's tunic she stood there half naked
        king = who("a king in golden plate armor with crimson robes")  # only one of them can be worn
        self.assertEqual((king.wears[0], king.unused), ("golden plate armor with crimson cloth", []))
        self.assertIn("'crimson robe': over armor nothing else can be worn, so the cloth of its armor is crimson", king.told)

    def test_monks_of_a_monastery_wear_a_habit(self):
        """Two monks at their herbs wore red trousers and bare chests: the monks of the game fight with bare hands"""
        for said, habit in (("a monk tends the herb beds", True), ("an old monk prays at the altar", True), ("two novices copy books", True), ("a monk in a habit", True), ("a monk", False), ("a monk fights the ogre", False)):
            self.assertEqual(bool(people.OF_A_MONASTERY.search(said)), habit, said)

    def test_two_of_a_trade_are_two_people(self):
        """"Fisherman: a man ..." and "Fisherman: a woman ..." were refused in one call, and in two calls the second made a woman of the first"""
        said, files = self.tool("Guard: a man in blue armor\nGuard: a woman in a red robe")
        self.assertEqual(sorted((name, int(one["Gender"])) for name, one in files.items() if name.endswith(".utc")), [("guard.utc", 0), ("guard2.utc", 1)], said)
        who, there = self.society(), {name: data for name, data in self.tool_files.items() if name.endswith(".utc")}
        self.assertEqual((who("Guard: a woman in green", {"guard.utc": there["guard.utc"]}).base != "", who("Guard: a man in green", there).code), (True, "guard"))  # the same man in other clothes
        self.assertEqual(who("Guard: in green", there).code, "guard")

    def with_children(self):
        """The made-up game with its boy and its girl, each a single model, and with rats of two sizes"""
        who = self.society()
        self.game.update({f"{code}.utc": self.game[f"nw_com{sex}.utc"] for code, sex in (("nw_malekid01", "male"), ("nw_femalekid01", "female"))})
        self.beings += [{"path": path, "resref": code, "tab": "Standard"} for path, code in ((["NPCs", "Commoners", "Child, Male"], "nw_malekid01"), (["NPCs", "Commoners", "Child, Female"], "nw_femalekid01"),
                                                                                             (["Monsters", "Animals", "Rat - Small"], "nw_goblina"), (["Monsters", "Animals", "Dire Rat"], "nw_goblinb"))]
        return who

    def test_a_child_in_clothes_of_its_own_stays_a_child(self):
        """No clothes and no hair show on the game's own children, so a girl in a red dress got the body of a woman, and her red hair was "not possible" """
        who = self.with_children()
        for sentence, base, look in (("a girl", "nw_femalekid01", "Halfling"), ("a boy", "nw_malekid01", "Halfling"), ("the game's own girl", "nw_femalekid01", None), ("two of the game's own children", "nw_malekid01", None), ("Tom: the game's own boy", "nw_malekid01", None)):
            self.assertEqual((who(sentence).base, who(sentence).values.get("Appearance")), (base, look), sentence)
            self.assertEqual(who(sentence).unused, [], sentence)
            self.assertEqual(bool(who(sentence).wears), bool(look), sentence)
        self.assertIn("comes with \"the game's own girl\"", " ".join(who("a girl").told))
        for sentence, base, title, more in (("a girl in a red dress", "nw_femalekid01", "Girl", {}), ("a boy with black hair", "nw_malekid01", "Boy", {"Hair": "black"}), ("Lia: a girl with red braids", "nw_femalekid01", "Lia", {"Hair": "red"}),
                                            ("three children in blue clothes", "nw_malekid01", "Child", {}), ("a boy with one eye", "nw_malekid01", "Boy", {}), ("a girl with a scar", "nw_femalekid01", "Girl", {})):
            with self.subTest(sentence):
                one = who(sentence)
                self.assertEqual((one.base, one.title, one.values["Appearance"], one.values["Race"]), (base, title, "Halfling", "Human"))
                self.assertEqual({name: one.values.get(name) for name in more}, more)
                self.assertNotIn("Portrait", one.values)  # that of the child whose blueprint it begins as
                self.assertIn("the body of a halfling, which is as tall as a child", " ".join(one.told))
                self.assertNotIn("not possible", " ".join(one.told))
        self.assertEqual(who("a woman in a red dress").values["Appearance"], "Human")

    def test_who_is_there_keeps_the_face_when_the_race_is_said_again(self):
        """"Bodo: a halfling man in a red tunic" got another head, once there was a Bodo. Only other words ask for another one"""
        who = self.society()
        def there(race, look, subrace=""):
            return {"bodo": {"FirstName": creatures.text("Bodo"), "LastName": creatures.text(""), "Gender": gff.Byte(0), "Race": gff.Byte(race), "Appearance_Type": gff.Word(look), "Subrace": gff.CExoString(subrace),
                             "Appearance_Head": gff.Byte(4), "Color_Skin": gff.Byte(9), "Comment": gff.CExoString("")}}
        for race, name in ((0, "dwarf"), (3, "halfling"), (4, "half-elf"), (5, "half-orc"), (6, "human")):
            with self.subTest(name):
                one = who(f"Bodo: a {name} man in a blue robe", there=there(race, race))
                self.assertEqual((one.code, {"Head", "Skin", "Race", "Appearance"} & {*one.values}), ("bodo", set()))
                self.assertIn("Head", who(f"Bodo: a {name} woman in a blue robe", there=there(race, race)).values)
        changed = who("Bodo: a dwarf in a blue robe", there=there(3, 3)).values
        self.assertEqual((changed["Race"], changed["Appearance"], "Head" in changed), ("Dwarf", "Dwarf", True))
        self.assertFalse({"Head", "Skin"} & {*who("Bodo: a drow in a blue robe", there=there(1, 1, "Drow")).values})  # nor a people that is said again
        self.assertIn("Head", who("Bodo: a drow in a blue robe", there=there(1, 1)).values)

    def test_a_child_that_is_changed_does_not_grow_up(self):
        """"Lia: an elf girl in a red dress" was a woman, once there was a Lia, for with the race the body was that of a grown one. A halfling's child is told from a man by its face"""
        who = self.with_children()
        def lia(race, head=1):
            return {"lia": {"FirstName": creatures.text("Lia"), "LastName": creatures.text(""), "Gender": gff.Byte(1), "Race": gff.Byte(race), "Appearance_Type": gff.Word(3), "Appearance_Head": gff.Byte(head), "Comment": gff.CExoString("")}}
        for race, name in ((1, "elf"), (0, "dwarf"), (6, "human")):
            for sentence in (f"Lia: an {name} girl in a red dress", "Lia in a red dress"):
                one = who(sentence, there=lia(race))
                self.assertEqual((one.code, one.values.get("Appearance", "Halfling")), ("lia", "Halfling"), sentence)
                self.assertNotIn("Head", one.values, sentence)  # its race said once more is no wish for another face
        self.assertEqual(who("Lia: a grown elf woman", there=lia(1)).values["Appearance"], "Elf")
        model = b"# face childhalfling|3||1.0 & hair braid|strands||1.0 on 1\n"
        with mock.patch.object(people, "found_file", lambda name, haks=(): (model, "") if name == "pfa0_head200.mdl" else (_ for _ in ()).throw(ValueError(name))):
            self.assertEqual([people.childs_word(lia(race, head)["lia"]) for race, head in ((3, 200), (3, 1), (1, 1))], ["childhalfling", "", "child"])

    def test_dark_is_a_color_of_hair(self):
        """ "A girl with two dark braids" was blond, and "a red bob cut" left the hair as it was, both without a word"""
        who = self.society()
        for looks, color in (("dark hair", "dark brown"), ("two dark braids", "dark brown"), ("long, dark, curly hair", "dark brown"), ("dark red hair", "dark red"), ("a dark red braid", "dark red"), ("fair hair", "blond"), ("a red bob cut", "red"),
                             ("a black bob-cut", "black"), ("sandy hair", "dark blond"), ("long, red, curly hair", "red"), ("long, straight, black hair", "black")):
            self.assertEqual(who(f"a woman with {looks}").values["Hair"], color, looks)
            self.assertNotRegex(" ".join(who(f"a woman with {looks}").unused), "dark|fair|sandy|red|bob|long", looks)
        self.assertEqual(who("a woman in red, blond hair").values["Hair"], "blond")
        self.assertEqual(who("a dark elf woman with white hair").values["Hair"], "white")

    def test_no_child_has_gray_hair_by_itself(self):
        """A gnome may have gray hair, and "a gnome boy in a yellow shirt" had it, too"""
        who, colors = self.with_children(), ("yellow", "blue", "green", "red", "brown", "black", "white", "gray", "purple", "orange")
        self.assertIn("gray", {who(f"a gnome in a {color} shirt").values["Hair"] for color in colors})
        self.assertFalse({who(f"a gnome {kid} in a {color} shirt").values["Hair"] for color in colors for kid in ("boy", "girl")} & {*people.GRAYS})
        self.assertEqual(who("a gnome boy with white hair").values["Hair"], "white")  # but whoever says so gets it

    def test_a_child_has_a_young_face(self):
        """A boy with one eye had the face of a grown halfling, and one with long hair a full beard"""
        who = self.with_children()
        with mock.patch.object(people, "heads_there", return_value=[*range(1, 12)]):
            for sentence, heads in (("a boy with one eye", (10,)), ("a boy in a blue shirt", (10,)), ("a boy with a ponytail and one eye", (10,)), ("a girl with long red hair", (1, 8)), ("a girl with an eye patch", (1, 8))):
                self.assertIn(who(sentence).values["Head"], heads, sentence)
            self.assertIn("eyepatch", who("a boy with a ponytail and one eye").unused)
            self.assertIn("NOT bald", " ".join(who("a bald boy with an eye patch").told))
            for sentence in ("a halfling boy in a yellow shirt", "Pip: a halfling boy with red hair", "a halfling boy"):  # each halfling has the body of a child, so the race of the body told nothing
                self.assertEqual(who(sentence).values["Head"], 10, sentence)
            self.assertIn(who("a halfling girl with long red hair").values["Head"], (1, 8))
            self.assertNotEqual(who("a halfling cook in a yellow shirt").values["Head"], 10)  # a grown one has any
        self.assertNotIn("eyepatch", who("a guard who keeps one eye on the door").unused)

    def test_children_wear_closed_clothes_whatever_is_said(self):
        """The game cuts dresses, tunics and vests for women low. A girl in one of them looked wrong"""
        who = self.with_children()
        for sentence, color in (("a girl in a red dress", "red"), ("a little girl in a blue gown with black hair", "blue"), ("a girl with red hair", ""), ("a girl in a white tunic", "white"), ("Lia: a girl in a green vest", "green"), ("a schoolgirl in a brown dress", "brown"), ("a pupil, a girl", ""), ("a girl in leather armor", "")):
            one = who(sentence)
            self.assertRegex(one.wears[0].lower(), rf"^{color}.*child's (?:smock|shirt)", sentence)
        self.assertEqual([(who(sentence).base, who(sentence).values.get("Appearance")) for sentence in ("a schoolgirl", "a choir boy")], [("nw_femalekid01", "Halfling"), ("nw_malekid01", "Halfling")])  # she was a man with a beard
        self.assertIn("closed up to the neck", " ".join(who("a girl in a red dress").told))
        for words in ("a girl in a blue robe", "a girl in a wizard's robe", "a schoolgirl in a long black robe", "a girl in a green gown", "a girl in a white blouse"):
            self.assertRegex(" ".join(who(words).wears).lower(), "child's (?:smock|shirt)", words)
        self.assertNotIn("closed up to the neck", " ".join(who("a girl with red hair").told))  # nobody named her clothes
        self.assertIn("which is no armor", " ".join(who("a girl in chainmail").told))
        self.assertNotIn("child", who("a woman in a red dress").wears[0].lower())
        self.assertNotIn("child", who("a man in a child's smock").wears[0].lower())  # it has the size of a child, and he would be a head and two hands in it

    def test_who_is_a_child_and_who_only_has_to_do_with_one(self):
        """A trade made grown people of a beggar boy and of a girl who is a wizard, and a woman with a child's doll was a child"""
        who = self.with_children()
        for sentence in ("a beggar boy in rags", "a girl with black hair, a wizard", "a shepherd boy with brown hair", "three pupils", "a street urchin in rags", "an orphan thief", "Mia, nine years old, with red hair", "a prince, a boy with golden hair",
                         "an elf girl in a green dress", "a halfling girl in a red dress", "the youngest of the girls in a blue dress"):
            one = who(sentence)
            self.assertEqual(one.values["Appearance"], "Halfling", sentence)
            self.assertRegex(" ".join(one.wears).lower(), "child's (?:smock|shirt)", sentence)
        for sentence in ("a teacher of children in a blue robe", "a woman with red hair and a child's doll", "a nanny who looks after three children", "a man with a baby face", "a girl's mother in a red dress", "a young woman in a red dress",
                         "an apprentice with black hair", "a toy seller for children"):
            one = who(sentence)
            self.assertEqual(one.values["Appearance"], "Human", sentence)
            self.assertNotIn("child's", " ".join(one.wears).lower(), sentence)

    def test_how_old_somebody_is_makes_a_child_or_an_old_one(self):
        """"A ten year old boy" had gray hair and was called Old"""
        for said, meant in (("a ten year old boy", "a boy"), ("Mia, nine years old, with red hair", "Mia, a child, with red hair"), ("a six-year-old with braids", "a child with braids"), ("a nine year old princess", "a child princess"), ("a 40 year old smith", "a smith"),
                            ("an 80 year old woman", "an old woman"), ("a twenty-five year old smith", "a smith"), ("an old man", "an old man"), ("a boy of ten", "a boy of ten")):
            self.assertEqual(people.in_years(said), meant)
        boy = self.with_children()("a ten year old boy")
        self.assertEqual((boy.title, boy.values["Appearance"], boy.unused), ("Boy", "Halfling", []))
        self.assertNotIn("gray", boy.values.get("Hair", ""))
        self.assertEqual([self.with_children()(said).title for said in ("Mia, nine years old, with red hair", "Berta, seventy years old")], ["Mia", "Berta"])

    def test_a_kings_daughter_is_no_man(self):
        """"king" came first, and she was a man in a white gown"""
        who = self.society()
        self.assertEqual([who(sentence).values["Gender"] for sentence in ("a king's daughter in a white gown", "a queen's son in a red tunic", "a king in a red robe")], ["Female", "Male", "Male"])

    def test_how_large_a_rat_is_makes_nobody_a_rat(self):
        """The palette has a "Rat - Small", and a small girl in rags became one"""
        who = self.with_children()
        self.assertEqual([who(sentence).base for sentence in ("a small girl", "a small girl in rags", "a dire rat")], ["nw_femalekid01", "nw_femalekid01", "nw_goblinb"])

    def test_a_name_at_the_beginning_means_the_one_who_is_there(self):
        """"Marta in a green dress" put a second Marta there, for only "Marta wears ..." and "Marta: ..." were about her"""
        who, there = self.society(), {"marta": {"FirstName": creatures.text("Marta"), "LastName": creatures.text(""), "Gender": gff.Byte(1), "Race": gff.Byte(6), "Appearance_Type": gff.Word(6), "Comment": gff.CExoString("")}}
        for sentence in ("Marta in a green dress", "Marta with red hair", "Marta has red hair"):
            self.assertEqual((who(sentence, there=there).code, who(sentence, there=there).base), ("marta", ""), sentence)
        self.assertNotEqual(who("Berta in a green dress", there=there).base, "")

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
        self.assertEqual(shelf.own_face(there, guard), people.another(guard, 2) | {"xAppearance_Head": people.another(guard, 2)["Appearance_Head"]})  # the game goes by the second one
        self.assertEqual((shelf.own_face([], guard), shelf.face_given({**guard, **people.another(guard, 3)}, guard)), ({}, 3))
        self.assertEqual((shelf.face_given(guard, guard), shelf.face_given({**guard, **people.another(guard, 3), "Appearance_Head": gff.Byte(77)}, guard)), (0, 0))  # a face that somebody chose stays

    def test_every_race_can_be_somebody(self):
        """"A half-elf woman in a green coat" ended in an error: the colors of hair had a row for each race but that one"""
        self.assertEqual([{*people.RACES} ^ {*table} for table in (people.NATURAL, people.LETTER, people.BODIES)], [set()] * 3)
        for race in people.RACES:
            self.assertEqual(self.society()(f"a {race.lower()} farmer").values["Race"], race)

    def test_who_has_a_name_is_one_person(self):
        """However often they stand somewhere. "Ushers in red coats" are several, though the word stands first and is written large"""
        for title, comment, name in (("Tom", "Tom in a red shirt", True), ("James", "James in a red shirt", True), ("Usher", "Ushers in red coats", False), ("Usher", "five ushers", False), ("Commoner", "Twelve people live there", False),
                                     ("Grim", "Grim: an old dwarf guard", True), ("Lazy Usher", "a lazy usher", False), ("Marta", "a cook called Marta", True), ("Old Marta", "Old Marta sells fish", True)):
            self.assertEqual(people.is_name(title, comment), name, comment)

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

    def test_an_ability_that_is_said_is_what_stands_there_in_the_end(self):
        """"Not used: 'strength 18'", and the levels ended at 19. As a setting it was written first, and then the levels put theirs on it"""
        who = self.society()
        for said, able in (("strength 18", {"Strength": 18}), ("an intelligence of 16 and 8 charisma", {"Intelligence": 16, "Charisma": 8}), ("Wisdom: 14, dexterity score 12", {"Wisdom": 14, "Dexterity": 12})):
            one = who(f"Ragna, a fighter of level 8, {said}")
            self.assertEqual(({name: value for name, value in one.values.items() if name in levels.SCORES.values()}, one.unused, one.values["Classes"], one.many), (able, [], "Fighter 8", 1), said)
        self.assertNotIn("Strength", who("Ragna, a fighter in a belt of strength 4").values)
        said, files = self.tool("Ragna: a fighter of level 8 with strength 18 and 15 dexterity")
        self.assertIn("strength 18; dexterity 15", said)
        ragna = files["ragna.utc"]
        self.assertEqual((int(ragna["Str"]), int(ragna["Dex"]), int(ragna["ClassList"][0]["ClassLevel"])), (18, 15, 8))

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


class Crowds(unittest.TestCase):
    """As an agent makes them, in a small made-up game, so also where no game is"""
    def opened(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world()))
        self.module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")

    def crowd(self, who, **more):
        """[the fields of each who stands there], after make_person with these words"""
        said, *_ = self.module.call("make_person", who=who, area="Hall", **more)
        there = module_check.load_gff(self.module.files()["hall.git"])[0]["Creature List"]
        return said, there

    def worn(self, one):
        """What somebody has on, whole: its name, its colors and its pieces"""
        item, = (item for item in one["Equip_ItemList"] if item.struct_id == crowds.CHEST)
        return creatures.called({"FirstName": item["LocalizedName"]}), tuple(int(item[f"{layer}Color"]) for layer in ("Cloth1", "Cloth2", "Leather1")), {field: int(item.get(f"ArmorPart_{field}", 0)) for field in ("Torso", "LThigh", "LShin", "Robe")}

    def test_a_crowd_is_men_and_women_young_and_old(self):
        """"Twelve people live there" was twelve times the same man, half naked"""
        self.opened()
        said, there = self.crowd("Twelve people live there")
        self.assertIn("laced, the 12 are men and women, young and old, each with a face of their own and clothes of their own; say 'men' or 'women' for only these", said)
        men, women = ([one for one in there if int(one["Gender"]) == sex] for sex in (0, 1))
        self.assertEqual((len(men), len(women)), (6, 6))
        self.assertTrue(all(int(one["xAppearance_Head"]) == int(one["Appearance_Head"]) for one in there if "xAppearance_Head" in one))
        self.assertLessEqual({int(one["Appearance_Head"]) for one in women}, people.heads_there("pfh0"))
        old = {people.colors.number("Hair", color) for color in people.GRAYS}
        self.assertEqual([sum(int(one["Color_Hair"]) in old for one in some) for some in (men, women)], [2, 2])
        for some in (men, women):
            self.assertGreater(len({(int(one["Appearance_Head"]), int(one["Color_Hair"]), int(one["Color_Skin"])) for one in some}), 4)
            self.assertGreater(len({self.worn(one)[:2] for one in some}), 4)
        self.assertTrue(all(self.worn(one)[2]["LThigh"] in (4, 8) for one in men))  # long trousers
        self.assertTrue(all(self.worn(one)[2]["Robe"] for one in women))
        voices, faces = (hakbox.read_table(name)[0] for name in ("soundset", "portraits"))
        for one in there:
            self.assertEqual(voices.rows[int(one["SoundSetFile"])][voices.column("GENDER")], str(int(one["Gender"])))
            self.assertIn("_mf"[1 + int(one["Gender"])], faces.rows[int(one["PortraitId"])][faces.column("BaseResRef")])

    def test_a_man_has_the_voice_of_a_man(self):
        """Row 162 of the game's own table has GENDER 0 and is called "Halfling, Female, Typical", so a halfling bard spoke like a woman"""
        table = hakbox.Table(b"2DA V2.0\n\n LABEL RESREF STRREF GENDER TYPE\n0 a a 1 0 3\n1 b b 2 0 3\n2 c c 3 1 3\n3 d d 4 0 3\n")
        called = {1: "Halfling, Female, Typical", 2: "Halfling, Male, Typical", 3: "Halfling, Female, Young", 4: "Halfling, Typical"}
        with mock.patch.object(people.faces.hakbox, "read_table", lambda *_: (table, "")), mock.patch.object(people.faces, "text_of", called.get):
            self.assertEqual([sorted(people.faces.voices.__wrapped__("halfling", female, ())[0]) for female in (False, True)], [[1, 3], [0, 2]])

    def test_what_was_said_of_a_crowd_holds_for_all(self):
        for who, sexes, clothes in (("six women", {1}, 4), ("six men", {0}, 4), ("six guests in red robes", {0, 1}, 1), ("six guards in chainmail", {0}, 1), ("six cooks", {0, 1}, 1)):
            with self.subTest(who):
                self.opened()
                _, there = self.crowd(who)
                self.assertEqual(({int(one["Gender"]) for one in there}, len(there)), (sexes, 6))
                (self.assertGreaterEqual if clothes > 1 else self.assertEqual)(len({self.worn(one)[:2] for one in there}), clothes)
                self.assertGreater(len({(int(one["Gender"]), int(one["Appearance_Head"])) for one in there}), 3)

    def test_only_words_about_heads_choose_a_head(self):
        """"In a dark red coat" gave an old woman a young head: "dark" is a kind of face, too. Nor does a long skirt ask for long hair"""
        for said, asked in (("six villagers in dark red coats", set()), ("six villagers in long green coats", set()), ("six monks in hooded robes", set()), ("six guards in hooded black cloaks", set()), ("six hooded monks", {"hood"}),
                            ("six women with long black hair", {"long"}), ("six scarred, bald pirates with eyepatches", {"scar", "bald", "eyepatch"}), ("four dwarves with braided beards", {"braids", "beard"}), ("a man with short, dark brown hair", {"short"})):
            self.assertEqual(people.looks_said(said), asked, said)

    def test_dwarves_keep_their_beards_and_their_women_have_none(self):
        """One head of a dwarf woman has a beard. As their men have one, all of them got that head, and an old dwarf, for whom there is no head of his own, lost his beard"""
        self.opened()
        _, there = self.crowd("twelve dwarves")
        beards = [(int(one["Gender"]), bool({"beard", "moustache", "goatee"} & people.faces.words_of("pfd0" if int(one["Gender"]) else "pmd0", int(one["Appearance_Head"])))) for one in there]
        self.assertEqual({sex: {beard for one, beard in beards if one == sex} for sex in (0, 1)}, {0: {True}, 1: {False}})
        for sex in (0, 1):
            self.assertGreater(len({int(one["Appearance_Head"]) for one in there if int(one["Gender"]) == sex}), 3)

    def test_old_people_of_one_sentence_differ(self):
        self.opened()
        _, there = self.crowd("six old women")
        self.assertGreater(len({(int(one["Appearance_Head"]), int(one["Color_Hair"])) for one in there}), 4)
        self.assertTrue(all("old" in people.faces.words_of("pfh0", int(one["Appearance_Head"])) for one in there))

    def test_a_king_and_a_queen_look_like_that(self):
        """He stood in the doublet of any noble, and she in the dress of a rich merchant"""
        self.opened()
        for who, robe, title in (("a king", 4, r"[\w ]+ Regalia"), ("the queen", 6, r"[\w ]+ Regalia"), ("a king in dark blue royal clothes", 4, "Dark Blue Regalia"), ("a duke", 0, r"[\w ]+ Doublet and [\w ]+ Trousers"), ("a king in a black coat", 20, "Black Coat")):
            _, there = self.crowd(who)
            name, _, look = self.worn(there[-1])
            self.assertRegex(name, f"^{title}$", who)
            self.assertEqual(look["Robe"], robe, who)

    def test_a_woman_wears_what_was_said(self):
        """A vest over a shirt became a dress, and the words "vest" and "over" were told as not used. A cook had no apron over her dress"""
        self.opened()
        for who, robe, title in (("a farmer woman in a gray vest over a white shirt", 0, "Gray Vest and White Shirt"), ("a cook with a white apron over a blue dress", 38, "White Apron and Blue \\w+"), ("a woman in a green shirt and brown trousers", 0, "Green Shirt and Brown Trousers"),
                                 ("an old woman in a brown coat over a white shirt", 20, "Brown Coat and White Shirt"), ("a woman in a green tunic", None, "Green .*")):
            said, there = self.crowd(who)
            name, _, look = self.worn(there[-1])
            self.assertEqual(int(there[-1]["Gender"]), 1, who)
            self.assertRegex(name, f"^{title}$", who)
            self.assertNotIn("Not used", said, who)
            if robe is not None:
                self.assertEqual(look["Robe"], robe, who)
        self.assertNotIn("Not used", self.crowd("a female merchant")[0])  # her tunic is a noble's where the palette has one, and nobody said that
        said, there = self.crowd("in a dark red cloak", name="Farmer")  # "in Dark Red Cloak" was its name
        self.assertIn("dark_red_cloak (Dark Red Cloak)", said)

    def test_no_child_has_the_body_of_a_grown_one(self):
        """All pieces that the game has for the small body are made for grown people, with their chest, their shoulders and their arms. Whatever is said, a child wears clothes that hide each of them"""
        import kidwear
        self.opened()
        hidden = {*kidwear.MIDDLE, *(f"HIDE{part}{side}" for part in kidwear.HIDDEN for side in "RL")}
        for who, many in (("four children in brown clothes", 4), ("three pupils in blue robes", 3), ("four children", 4), ("a girl in a red dress", 1), ("a girl with red hair in a low cut gown", 1), ("a boy in chainmail", 1), ("a girl in a leather vest", 1),
                          ("a boy with blond hair and no clothes", 1), ("a girl with brown hair in a bikini", 1), ("a beggar boy in rags", 1), ("a girl with black hair, a wizard", 1), ("an elf girl in a green dress", 1), ("a boy in a brown coat", 1)):
            before = len(module_check.load_gff(self.module.files()["hall.git"])[0].get("Creature List", ()))
            _, there = self.crowd(who)
            self.assertEqual(len(there) - before, many, who)
            haks = tuple(shelf.bench.module_haks())
            for one in there[before:]:
                item, = (item for item in one["Equip_ItemList"] if item.struct_id == crowds.CHEST)
                item = item if "ArmorPart_Robe" in item else wardrobe.blueprint(str(item["EquippedRes"]), self.module.files(), haks)
                self.assertEqual(int(one["Appearance_Type"]), 3, who)
                self.assertIn(kidwear.cut_of(item, haks), kidwear.CUTS, who)
        self.assertEqual({int(one["Gender"]) for one in there[:4]}, {0, 1})
        table = hakbox.Table(terrain.found_file("parts_robe.2da", haks)[0])
        for number in kidwear.numbers_of(kidwear.finder(haks))[0].values():
            self.assertEqual([column for column in hidden if table.rows[number][table.column(column)] != "1"], [])

    def test_who_mourns_in_black_has_no_golden_sleeves(self):
        """"Six mourners in black" stood at the coffin in blue and gold"""
        self.assertEqual(crowds.tinted("burgundy doublet with gold sleeves and blue trousers", "black"), "black doublet with dark gray sleeves and black trousers")
        self.assertEqual(crowds.tinted("brown vest over a cream shirt and dark brown trousers", "black"), "black vest over a dark gray shirt and black trousers")
        self.assertEqual(crowds.tinted("burgundy doublet with gold sleeves and blue trousers", "red"), "red doublet with gold sleeves and blue trousers")

    def test_the_girls_of_a_group_of_children_wear_closed_clothes(self):
        """The first of "four children in brown clothes" is a boy, and his sisters got the low cut dress that a woman wears for a man's shirt"""
        robe = paper.prints("item", {"nw_cloth007": "Priest's Robe"}, BaseItem=gff.Int(16), ArmorPart_Torso=gff.Byte(50), ArmorPart_Robe=gff.Byte(3), **{f"{layer}Color": gff.Byte(9) for layer in ("Leather1", "Leather2", "Cloth1", "Cloth2")})
        self.module = self.enterContext(paper.opened(test_smallgame.world().with_files({"nw_cloth007.uti": robe["nw_cloth007.uti"]})))
        self.module.call("new_area", name="Hall", tileset="tkeep", width=6, height=6, rooms="an empty hall")
        for who, many in (("four children in brown clothes", 4), ("three pupils", 3), ("four children", 4)):
            _, there = self.crowd(who)
            some = there[-many:]
            self.assertEqual({int(one["Gender"]) for one in some}, {0, 1}, who)
            for one in some:
                self.assertRegex(self.worn(one)[0], "Child's Smock$" if int(one["Gender"]) else "Child's Shirt and Trousers$", who)
        self.assertEqual(self.worn(there[-3])[1], self.worn(there[-4])[1])  # her smock has the color of his shirt, not that of his trousers
        for one in self.crowd("three pupils in blue robes")[1][-3:]:  # each of them has one
            self.assertRegex(self.worn(one)[0], "Child's Smock$")
        mail = wardrobe.blueprint("nw_aarcl004", {}, ())
        fields = {"Gender": gff.Byte(0), "Equip_ItemList": gff.List([gff.Struct(crowds.CHEST, EquippedRes=gff.ResRef("nw_aarcl004"))])}
        if crowds.protects(mail):
            self.assertEqual(crowds.worn(fields, "two children in chainmail", "", True, 0, young=True), {})  # mail is closed

    def test_a_dress_is_no_robe(self):
        """The game's dress is called Conjurer's Robe there, so "a baker in a brown dress" had a "Brown Conjurer's Robe" on"""
        self.opened()
        for who, name in (("an old baker in a brown dress", "Brown Dress"), ("a woman in a red gown", "Red Gown"), ("a woman in a dress", r"\w+( \w+)? Dress"), ("a cook in a green dress with a white apron", "White Apron and Green Dress"),
                          ("a woman in a green dress and an apron", "Apron and Green Dress"), ("a king in a crimson robe", "Crimson Conjurer's Robe")):
            said, there = self.crowd(who)
            self.assertRegex(self.worn(there[-1])[0], f"^{name}$", who)
            self.assertNotIn("Not used", said, who)

    def test_what_nobody_can_see_is_no_word_that_was_lost(self):
        """"Not used: 'loyal'", as if something were missing from the king's servants"""
        self.opened()
        said, _ = self.crowd("four loyal servants")
        self.assertNotIn("Not used", said)
        self.assertIn("'loyal' can show only in what they say", said)
        said, _ = self.crowd("a grumpy old baker with a blubb")
        self.assertIn("'grumpy' can show only in what is said", said)
        self.assertIn("Not used: 'blubb'", said)

    def test_the_same_name_is_the_same_person(self):
        self.opened()
        for x in (10, 20, 30):
            _, there = self.crowd("Tom in a red shirt", x=x, y=20)
        self.assertEqual(len({(int(one["Gender"]), int(one["Appearance_Head"]), int(one["Color_Hair"]), self.worn(one)[:2]) for one in there}), 1)

    def test_a_crowd_follows_its_blueprint_and_stays_a_crowd(self):
        """Once all are said to wear a coat, each has one, that of a woman is hers, and the faces stay"""
        self.opened()
        _, before = self.crowd("six villagers")
        faces = [(int(one["Gender"]), int(one["Appearance_Head"]), int(one["Color_Hair"])) for one in before]
        self.module.call("make_person", who="in a dark red coat", name="Villager")
        after = module_check.load_gff(self.module.files()["hall.git"])[0]["Creature List"]
        self.assertEqual([(int(one["Gender"]), int(one["Appearance_Head"]), int(one["Color_Hair"])) for one in after], faces)
        self.assertEqual({(self.worn(one)[0], self.worn(one)[2]["Robe"]) for one in after}, {("Dark Red Coat", 20)})
        self.assertEqual({(int(one["Gender"]), self.worn(one)[2]["LThigh"]) for one in after}, {(0, 4), (1, 63)})

    def test_a_crowd_from_before_is_mended_when_it_changes(self):
        """Only the first number of their heads was given once, so the game showed the head of the blueprint on all, and on a woman none. They are still known as a crowd, and follow"""
        self.opened()
        _, there = self.crowd("six villagers")
        fields, form = module_check.load_gff(self.module.files()["hall.git"])
        first = module_check.load_gff(self.module.files()["villager.utc"])[0]
        for one in fields["Creature List"]:
            one["xAppearance_Head"] = first["xAppearance_Head"]
        self.module.check.kept["hall.git"] = module_check.packed(fields, form)
        self.module.call("make_person", who="says 'Hello'", name="Villager")
        after = module_check.load_gff(self.module.files()["hall.git"])[0]["Creature List"]
        self.assertEqual([int(one["Appearance_Head"]) for one in after], [int(one["Appearance_Head"]) for one in there])
        self.assertEqual([int(one["xAppearance_Head"]) for one in after], [int(one["Appearance_Head"]) for one in there])

    def test_what_a_man_wears_becomes_hers(self):
        """In the same colors. A shirt and trousers of the game leave a woman half naked, so they become a dress; a coat, an apron and rags are for both, and armor stays as it is"""
        with paper.opened(test_smallgame.world()):
            for phrase, robe in (("dark green shirt and brown trousers", None), ("dark gray coat over a white shirt", 20), ("leather apron over a gray shirt", 38), ("brown rags", 3)):
                cut, wish = wardrobe.cut_for(phrase)
                his = module_check.load_gff(cut.item(cut.fitted(wish, {"Gender": 0}), "his", ()))[0]
                hers = crowds.turned(his, "his", True)
                self.assertTrue(int(hers["ArmorPart_Robe"]) if robe is None else int(hers["ArmorPart_Robe"]) == robe, phrase)
                self.assertEqual(int(hers["Cloth1Color"]), int(his["Cloth2Color" if robe is None else "Cloth1Color"]), phrase)
            self.assertIsNone(crowds.turned(wardrobe.blueprint("nw_aarcl004", {}, ()), "nw_aarcl004", True))


class SomeOfThem(unittest.TestCase):
    """One line that can't become anybody took all the others along: a whole village was empty for two goats"""
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world()))
        self.module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
        self.module.yes()

    def titles(self):
        """Who stands there"""
        return sorted(creatures.called(one) for one in module_check.load_gff(self.module.files()["hall.git"])[0]["Creature List"])

    def test_the_others_are_made_and_who_is_not_is_named(self):
        told, *_ = self.module.call("make_person", who="Ada: a cook with red hair\ntwo donkeys next to her\nBen: a smith next to Ada\nCid: a guard next to him", area="Hall")
        self.module.yes()
        self.assertEqual(self.titles(), ["Ada", "Ben", "Cid"])
        self.assertRegex(told, r"NOT MADE: 'two donkeys[^']*'\. The game has no")
        self.assertNotIn("Nothing was made", told)
        with self.assertRaisesRegex(Exception, "The game has no.*Nothing was made"):
            self.module.call("make_person", who="two donkeys", area="Hall")

    def test_who_herds_and_what_they_do_besides(self):
        for line, those in {"a boy herds two goats by the well": ["a boy with two goats by the well"], "an old shepherd tends a flock of sheep": ["an old shepherd with five sheep"], "a farmer's wife feeds chickens": ["a farmer's wife with three chickens"],
                            "a guard watches two horses at the gate": ["a guard with two horses at the gate"], "a boy who herds two black goats and hums": ["a boy who hums with two black goats"]}.items():
            self.assertEqual(people.lines_of(line), those, line)
        for line in ("the boy herds the goats", "a stable boy brushes a horse", "a wolf watches the sheep", "a nurse who tends the wounded", "two girls feed the pigs"):  # these are there already, or it is one alone
            self.assertEqual(people.lines_of(line), [line], line)

    def test_two_lines_about_one_name_become_one(self):
        told, *_ = self.module.call("make_person", who="Ada: a cook\nBen: a smith\nAda: red hair and a blue dress\nZoe: a cook\nZoe: a monk", area="Hall")
        self.module.yes()
        self.assertEqual(self.titles(), ["Ada", "Ben", "Zoe"])
        self.assertRegex(told, r"Ada'.*hair red.*Blue Dress")
        self.assertRegex(told, r"NOT MADE: 'Zoe: a monk'\. Two lines are about 'Zoe', and this is the second one")

    def test_a_trade_is_no_name(self):
        self.assertEqual(people.one_line_each(["Guard: an old man", "Guard: a young woman", "Mira: a thin girl", "Mira: weeps at the well", "Mira: she has a doll"]),
                         ["Guard: an old man", "Guard: a young woman", "Mira: a thin girl, who weeps at the well. She has a doll"])

    def test_a_setting_that_can_not_be_takes_nobody_along(self):
        told, *_ = self.module.call("make_person", who="a man with Strength 500\na guard", area="Hall")
        self.module.yes()
        self.assertEqual(self.titles(), ["Guard"])
        self.assertRegex(told, r"NOT MADE: 'a man with Strength 500'\. Strength = 500: it takes a whole number from 0 to 255\.")
        with self.assertRaisesRegex(Exception, "Strength = 500"):
            self.module.call("make_person", who="a man with Strength 500", area="Hall")

    def test_who_has_a_quest_keeps_it_when_they_say_something_new(self):
        self.module.call("make_person", who="Ada: a cook", area="Hall")
        self.module.yes()
        self.module.call("write_conversation", name="ada_talk", speaker="Ada", lines=[{"text": "Help me!", "replies": [{"text": "I will.", "quest": "The Pot", "quest_entry": "1: Ada wants her pot back."}]}])
        self.module.yes()
        told, *_ = self.module.call("make_person", who="Ada says 'Good morning!'", area="Hall")
        self.module.yes()
        self.assertIn("and goes on with what was there: its quest or its shop is still in it", told)
        self.assertEqual([str(one["Conversation"]) for one in module_check.load_gff(self.module.files()["hall.git"])[0]["Creature List"]], ["ada_talk"])
        self.assertEqual([line["text"] for line in dialogs.lines_in(self.module.files()["ada_talk.dlg"])], ["Good morning! Help me!"])

    def test_who_stood_beside_one_of_those_stands_free(self):
        where = lambda beside: whereto.Where("hall", None, None, beside)
        lines, wheres, wishes = aurora_mcp.left_without([1], ["a", "b", "c", "d"], [where((1, "b")), None, where((0, "a")), where((2, "c"))], {0: "x", 1: "y", 3: "z"})
        self.assertEqual((lines, [one.next_to for one in wheres], wishes), (["a", "c", "d"], ["", (0, "a"), (1, "c")], {0: "x", 2: "z"}))


class Together(unittest.TestCase):
    """Several people in one sentence, and sentences about those who stand there already"""
    opened, crowd = Crowds.opened, Crowds.crowd
    SAID = (("the king and his four loyal servants", "the king | four loyal servants"), ("an innkeeper, his wife and their daughter", "an innkeeper | the wife beside him | the daughter beside the innkeeper"), ("the king and his loyal servants", "the king | the loyal servants"), ("the king and servants", "the king | servants"),
            ("a knight and his squire", "a knight | the squire beside him"), ("the king, his wife and three servants", "the king | the queen | three servants"), ("two drunks and the innkeeper", "two drunks | the innkeeper"),
            ("guards at the door and servants at the tables", "guards at the door | servants at the tables"), ("a man, woman and child", "a man | a woman | a child"), ("a merchant and her daughter", "a female merchant | the daughter beside her"),
            # with names
            ("Tom and Marta", "Tom | Marta"), ("Old Tom and his wife Marta", "Old Tom | the wife Marta beside him"), ("Sir Roland and his squire Tom", "Sir Roland | the squire Tom beside him"), ("Tom the smith and Marta the baker", "Tom the smith | Marta the baker"),
            ("King Aldric, an old king with a white beard, and Queen Mira in a green dress", "King Aldric: an old king with a white beard | Queen Mira in a green dress"), ("Thorild and her husband", "Thorild: a woman | the husband beside her"),
            ("Marta, a fat innkeeper, and her husband Tom", "Marta: a fat female innkeeper | the husband Tom"), ("Tom, the smith, his wife and two children", "Tom: the smith | the wife | two children"),
            ("Tom: a knight with his squire and a guard", "Tom: a knight | the squire beside him | a guard"), ("Marta, a baker and a widow", "Marta: a baker and a widow"),
            # what is said of all of them
            ("a king and queen on their thrones", "a king on a throne | a queen on a throne"), ("a man and a woman in rags", "a man in rags | a woman in rags"), ("a guard and a mage in a red robe", "a guard | a mage in a red robe"),
            ("Tom, Marta and Rolf sit at the table", "Tom sits at the table | Marta sits at the table | Rolf sits at the table"), ("a smith and Marta talk", "a smith talks | Marta talks"),
            ("a king and a queen sit on their thrones, two guards stand at the door and a jester dances for them", "a king sits on a throne | a queen sits on a throne | two guards stand at the door | a jester dances for them"),
            ("the king sits on his throne and the queen stands beside him", "the king sits on his throne | the queen stands beside him"), ("two guards stand at the door while a jester dances", "two guards stand at the door | a jester dances"),
            # a word for several
            ("a family of four", "a man | a woman | two children"), ("a choir of four", "four singers"), ("an audience of ten", "ten onlookers"), ("a council of five wizards", "five wizards"),
            ("a patrol of six walks around the camp", "six guards walk around the camp"), ("a noble couple", "a nobleman | a noblewoman"), ("three couples dancing", "three men dancing | three women dancing"), ("the king with his court", "the king | three courtiers"),
            ("a bandit chief and five of his men", "a bandit chief | five bandits"), ("Captain Rolf with his men", "Captain Rolf | guards"), ("a king surrounded by his loyal knights", "a king | the loyal knights"),
            ("a group of pilgrims led by an old priest", "four pilgrims | an old priest"), ("a priest with a large congregation", "a priest | nine villagers"), ("half a dozen guards and lots of villagers", "six guards | eight villagers"),
            ("an adventuring party", "a fighter | a cleric | a wizard | a rogue"), ("a small group of five guards", "five guards"),
            # some of them
            ("a captain and six guards, two of them with crossbows", "a captain | four guards | two guards with crossbows"), ("two guards, one with a crossbow and the other with a sword", "a guard with a crossbow | a guard with a sword"),
            ("three sisters, one old with a stick, one fat and one young", "an old sister with a stick | a fat sister | a young sister"), ("four guests, one of them drunk", "three guests | one drunk guest"))
    # several sentences: who goes on, who is new, and of whom something was said already
    SENTENCES = (("The king sits on the throne. Two guards stand at the door. A cook works in the kitchen.", "The king sits on the throne | Two guards stand at the door | A cook works in the kitchen."),
                 ("the king and his four servants. Two of the servants sweep the floor and the others bow to the king", "the king | two servants sweep the floor | two servants bow.."),
                 ("four servants. Two sweep the floor and two bow to the king", "two servants sweep the floor | two servants bow.."), ("six guards. Two of them stand at the door, one sleeps and one sings", "two guards stand at the door | a guard sleeps | a guard sings | two guards"),
                 ("the king should wear a dark red cloak. Both guards in red cloaks", "the king should wear a dark red cloak | the two guards in red cloaks"),
                 ("Old Tom is a farmer. He wears a gray coat. His wife Marta sells eggs.", "Old Tom is a farmer. He wears a gray coat | the wife Marta beside him sells eggs."),
                 ("A merchant sells fish. Her daughter plays beside her.", "A female merchant sells fish | the daughter plays beside her."),
                 ("a priest and three acolytes. The acolytes light the candles, the priest prays at the altar.", "a priest prays at the altar | three acolytes light the candles"),
                 ("There is a king on the throne. There are two guards beside him. The guards have halberds.", "There is a king on the throne | two guards beside him, with halberds"),
                 ("Put a king on the throne. Put two guards beside him. Give the guards red cloaks.", "Put a king on the throne | two guards beside him, with red cloaks"),
                 ("A king sits on the throne. The old king greets everybody.", "An old king sits on the throne and bows.."),
                 ("The guard at the gate has a spear. The guard at the tower has a bow.", "The guard at the gate has a spear | The guard at the tower has a bow."),
                 ("A cook works for the king. The king is old.", "A cook works for the king | The king is old."), ("Marta is a baker. Marta sells bread.", "Marta is a baker. Marta sells bread."),
                 ("Marta and Tom are married. Marta cooks. Tom cuts wood.", "Marta is married. Marta cooks | Tom is married. Tom cuts wood."),
                 ("St. Mary prays at the altar. Dr. Faust reads a book.", "St. Mary prays at the altar | Dr. Faust reads a book."),
                 ("A bandit chief and five of his men sit around a fire. One of the bandits plays the flute. The chief counts coins.",
                  "A bandit chief sits around a fire and counts coins | a bandit sits around a fire and plays the flute | four bandits sit around a fire"),
                 ("Four guests sit at the tables. Two of them play cards and the others drink.", "two guests sit at the tables and play cards | two guests sit at the tables and drink"),
                 ("Four guards. Two stand at the door, the others walk around.", "two guards stand at the door | two guards walk around"),
                 ("Four guards. Two of them stand at the door. The other two walk around.", "two guards stand at the door | two guards walk around"),
                 ("Three guards stand at the gate. One of them is an old dwarf.", "an old dwarf guard stands at the gate | two guards stand at the gate"),
                 ("Three bards. One sings, one plays the lute and the third dances.", "a bard sings | a bard plays the lute | a bard dances"), ("Two sisters. One is a witch, the other is a priestess.", "a female witch | a female priestess"),
                 ("Captain Rolf commands six guards. The guards stand in a row.", "Captain Rolf commands six guards | six guards stand in a row."), ("A mother and her two children. The children play in the middle.", "A mother | two children play in the middle"),
                 ("A merchant with two bodyguards. The bodyguards never leave his side. The merchant sells swords.", "A merchant sells swords | two bodyguards never leave his side"),
                 ("An elf archer. An elf mage. A dwarf warrior.", "An elf archer | An elf mage | A dwarf warrior."), ("Nobles in fine clothes. They dance. The musicians play the lute.", "Nobles in fine clothes. They dance | The musicians play the lute."),
                 ("Grim: a dwarf smith with a red beard. He hates elves. The dwarf hammers at the anvil.", "Grim: a dwarf smith with a red beard. He hates elves. The dwarf hammers at the anvil"),
                 ("a man in a red shirt. He is very old. Very ugly. He limps.", "a man in a red shirt. He is very old. Very ugly. He limps."), ("a patrol of four guards walks through the market", "four guards walk through the market"),
                 ("two guards at the door, a cook in the kitchen and a merchant with her daughter", "two guards at the door | a cook in the kitchen | a female merchant | the daughter beside her"),
                 ("the king, his wife and his four servants. Two of the servants sweep the floor and the others bow to the king", "the king | the queen | two servants sweep the floor | two servants bow.."))
    SENTENCES += (("Four loyal servants bring wine. Two guards stand beside the thrones. The guards wear red cloaks.", "Four loyal servants bring wine | Two guards stand beside the thrones, in red cloaks"),
                  ("Four men. Two guard the door, the others sleep.", "two men guard the door | two men sleep"), ("Six servants. One cook works in the kitchen.", "Six servants | One cook works in the kitchen."),
                  ("Four men. One guards the door, the others sleep.", "a man guards the door | three men sleep"))
    # "Marta, a barkeep" is one, and "she", "he" and "they" are whoever fits: all went to those who were told of last
    SENTENCES += (("Marta, a stout barkeep in a red apron, stands behind the bar. Two dwarves drink at a table. The barkeep smiles. She has gray hair.",
                   "Marta: a stout barkeep in a red apron, stands behind the bar and smiles, with gray hair | Two dwarves drink at a table"),
                  ("Old Tom, a fat miller, and an elven bard with a lute. The miller has a red beard. She sings.", "Old Tom: a fat miller with a red beard | a female elven bard with a lute. She sings."),
                  ("Marta, a baker, and Tom, a smith. He is fat. She is thin.", "Marta: a baker, thin | Tom: a smith. He is fat"), ("Marta sits at the table. Two dwarves drink. She sings.", "Marta sits at the table. Marta sings. | Two dwarves drink"),
                  ("Two guards stand at the door. A cook works in the kitchen. They wear red cloaks.", "Two guards stand at the door, in red cloaks | A cook works in the kitchen"),
                  ("A king and a queen sit on their thrones. The king is old.", "A king sits on a throne, old | a queen sits on a throne"), ("A king with a white beard. A jester dances. He is thin.", "A king with a white beard | A jester dances. He is thin."),
                  ("Captain Vesper, an elven ranger, and her wolf. She has a bow.", "Captain Vesper: a female elven ranger with a bow | the wolf beside her"))
    # who belongs to somebody stays beside them, if nobody says where they are or what they do
    BESIDE = (("her daughter", "her daughter beside her"), ("his wife Marta sells eggs", "his wife Marta beside him sells eggs"), ("his squire", "his squire beside him"), ("their two children", "their two children beside them"),
              ("two bodyguards", "two bodyguards beside them"), ("a big black dog", "a big black dog beside them"), ("her daughter in a blue dress", "her daughter beside her in a blue dress"), ("her daughter plays", "her daughter beside her plays"),
              ("her son with a cat on his shoulder", "her son beside her with a cat on his shoulder"))
    THERE = ("her daughter plays at the well", "his squire sleeps", "his wife who cooks in the kitchen", "their children in the middle", "his four servants", "two guards", "a spear", "his wife sits at the table", "her son behind the counter")
    ONE = ("a knight and his sword", "a king with his golden crown", "a soldier and drunk", "a smith and father of three", "Tom: a guard and a drunk", "a noble with a dragon on his robe", "a guard in black and gold",
           "King Aldric: a king with a jester on his robe", "a servant serves the king and his guests", "a merchant who sells dogs and cats",
           "two dwarf guards with red beards and red cloaks", "a cook who sings and dances", "a knight of the order of the rose and thorn", "many years ago he was a king and warrior", "the leader of the band", "a guard of the city and castle",
           "a circle of stones and a druid", "a pair of guards", "a bard with her lute", "A shepherd with a staff counts at the well", "a maid with a tray cooks")

    def test_a_giant_animal_is_no_giant(self):
        """"In the cellar live two giant rats" made two hill giants: the first word that the palette knows was taken"""
        rows = [{"path": ["Monsters", *group, name], "resref": name.lower()} for group, name in ((("Giant", "Common"), "Hill Giant"), (("Animals", "Other"), "Rat"), (("Animals", "Other"), "Dire Rat"), (("Animals", "Other"), "Bat"),
                (("Insects", "Beetles"), "Stag Beetle"), (("Insects", "Spiders"), "Giant Spider"), (("Insects", "Spiders"), "Dire Spider"), (("Giant", "Trolls"), "Troll"))]
        for said, name, called in (("two giant rats", "Dire Rat", "giant rat"), ("huge rats", "Dire Rat", "huge rat"), ("a giant bat", "Bat", ""), ("a giant beetle", "Stag Beetle", ""), ("a giant spider", "Giant Spider", ""), ("a huge spider", "Dire Spider", "huge spider"),
                                   ("a giant troll", "Troll", ""), ("a giant", "Hill Giant", ""), ("a giant with a rat", "Hill Giant", ""), ("a giant, a rat", "Hill Giant", ""), ("a rat", "Rat", "")):
            read = people.Reader([], rows, {})
            read.text = said
            self.assertEqual((read.monster()[1]["path"][-1], read.kin), (name, called), said)

    def test_two_who_do_something_with_each_other(self):
        """"A sailor argues with a cook" let the cook go to work, and "talks with the captain" made one more captain. Who is there already, or was spoken of, is that one"""
        self.opened()
        somebody = aurora_mcp.are_people(aurora_mcp.own_files(), ())
        for lines, there, parts in ((["a sailor argues with a cook"], [], ["a sailor argues with the cook", "a cook argues with the sailor"]),
            (["two girls dance with two boys"], [], ["two girls dance with the boys", "two boys dance with the girls"]),
            (["a squire spars with the captain"], [], ["a squire spars with the captain", "a captain spars with the squire"]),
            (["a squire spars with the captain"], [["captain", "captain"]], ["a squire spars with the captain"]),
            (["a captain waits", "a squire talks with the captain"], [], ["a captain waits", "a squire talks with the captain"]),
            (["a man talks with a red beard"], [], ["a man talks with a red beard"])):
            self.assertEqual(whereto.apart(lines, whereto.People(somebody, shelf.folk(), there)), parts, lines)
    def test_each_of_several_has_a_sentence_of_their_own(self):
        """"The king and his four loyal servants" was a king alone, and nobody was told"""
        self.opened()
        somebody = aurora_mcp.are_people(aurora_mcp.own_files(), ())
        for words, those in (*self.BESIDE, *((words, words) for words in self.THERE)):
            with self.subTest(words):
                self.assertEqual(groups.beside(words, "with"), those)
        self.assertEqual(groups.beside("a big black dog", "and"), "a big black dog")  # it belongs to nobody
        for words, are in (("a crown on him", False), ("a long cloak behind her", False), ("a hood over her", False), ("a boy behind him", True), ("an old woman with him", True)):
            self.assertEqual(bool(somebody(words)), are, words)
        reactions = (("a guard follows the king and the queen", "a guard .."), ("The guard greets dwarves with 'Hail', and women with 'My lady'", "The guard .."))
        for line, those in (*self.SAID, *self.SENTENCES, *reactions, *((line, line) for line in self.ONE)):
            with self.subTest(line):
                pieces = [piece for one in aurora_mcp.lines_about(line)[0] for piece in whereto.apart([one], whereto.People(somebody, shelf.folk()))]
                self.assertEqual(re.sub("[\U000f0000-\U000fffff]+", "..", " | ".join(pieces)).strip(), those)  # "..": how they react, which the library life keeps in signs

    def test_with_whom_somebody_is_does_nothing_for_them(self):
        """"A farmer with a dog stands at the door" was a farmer who did nothing, and a dog at the door"""
        for line, those in (("A smith with a dog waits in front of the inn", ["A smith waits in front of the inn", "a dog beside them"]), ("A smith with a child stands at the door", ["A smith stands at the door", "a child beside them"]), ("A smith with a child kneels before the altar", ["A smith kneels before the altar", "a child beside them"]),
                            ("A king with two guards at the door", ["A king with two guards at the door"])):  # make_person tells them apart
            self.assertEqual(people.lines_of(line), those, line)

    def test_what_a_name_and_others_do_together(self):
        """"Berta, a baker, and two guards sweep the floor" was Berta alone, with two guards among her clothes"""
        for line, each in (("Berta, a baker, and two guards sweep the floor", ["Berta: a baker sweeps the floor", "two guards sweep the floor"]),
                           ("Berta, a baker, and Otto, a smith, sweep the floor", ["Berta: a baker sweeps the floor", "Otto: a smith sweeps the floor"]),
                           ("Berta, a baker, two guards and a dog wait at the door", ["Berta: a baker waits at the door", "two guards wait at the door", "a dog waits at the door"]),
                           ("Berta, a baker, and a guard watch the door. They wear red cloaks", ["Berta: a baker watches the door", "a guard watches the door. They wear red cloaks"]),
                           ("Hilda, a smith, and a guard on the bridge", ["Hilda: a smith", "a guard on the bridge"]),
                           ("Berta, a baker who sweeps the floor, and two guards at the door", ["Berta: a baker who sweeps the floor", "two guards at the door"]),
                           ("Berta, a baker with a red apron and two braids sweeps the floor", ["Berta: a baker with a red apron and two braids sweeps the floor"])):
            self.assertEqual(people.lines_of(line), each)

    def test_a_list_goes_on_about_who_is_in_it(self):
        """"Berta, a baker; two guards. The baker .." made Berta, two guards and one more baker, who did what was said"""
        self.opened()
        same = "; "  # what stands between them there, else a line break
        for text, those in ((f"Berta, a baker{same}two guards{same}the baker sweeps the floor", ["Berta: a baker sweeps the floor", "two guards"]), ("Berta, a baker\ntwo guards\nShe sweeps the floor", ["Berta: a baker sweeps the floor", "two guards"]),
                            ("Berta, a baker; two guards. Whoever steals from the baker is attacked by the guards", ["Berta: a baker ..", "two guards"]), ("Berta, a baker\ntwo guards\nwhoever steals from the baker is attacked by the guards", ["Berta: a baker ..", "two guards"]),
                            ("Marta: a fat innkeeper; Tom: a thin cook; the innkeeper pours ale; the cook has gray hair", ["Marta: a fat innkeeper pours ale", "Tom: a thin cook with gray hair"]), ("Harold, a blacksmith; a guard; the smith yells when robbed", ["Harold: a blacksmith ..", "a guard"]),
                            ("two guards at the door\nthe guards wear red cloaks", ["two guards at the door, in red cloaks"]), ("a king\na queen\nthe king bows and the queen smiles", ["a king bows", "a queen smiles"]), ("a dwarf smith; a dwarf guard; the dwarf smith has a red apron", ["a dwarf smith with a red apron", "a dwarf guard"]),
                            ("Berta, a baker; two guards; if somebody opens her chest, the baker yells 'Thief!'", ["Berta: a baker ..", "two guards"]), ("a guard and a maid. When someone attacks the maid, she screams", ["a guard", "a maid .."]),
                            ("Berta, a baker; two guards; if somebody opens Berta's chest, Berta yells 'Thief!'", ["Berta: a baker. Berta ..", "two guards"]), ("Tom Miller sweeps the floor\nAnna Miller cooks soup", ["Tom Miller sweeps the floor", "Anna Miller cooks soup"]),
                            ("Berta, a baker, and two guards. Whoever steals from her is attacked by the guards", ["Berta: a baker ..", "two guards"]), ("a king and a queen. Whoever attacks her is killed by the knights", ["a king", "a queen .."]),
                            ("Berta, a baker\nOdo, a merchant\nWhen somebody attacks her, she screams", ["Berta: a baker ..", "Odo: a merchant"]), ("Odo, a merchant, and a dog. When someone attacks him he yells", ["Odo: a merchant ..", "a dog"]),
                            # and these are somebody else, or somebody who stands there already
                            ("the king sits on the throne\nthe guard stands at the door\nthe guard stands at the throne", ["the king sits on the throne", "the guard stands at the door", "the guard stands at the throne"]), ("a guard at the gate; the guard at the tower", ["a guard at the gate", "the guard at the tower"]),
                            ("a guard at the gate; the guard captain sits there", ["a guard at the gate", "the guard captain sits there"]), ("a viking; the king sits on the throne", ["a viking", "the king sits on the throne"]), ("two guards; she sweeps the floor", ["two guards", "she sweeps the floor"]),
                            ("a merchant; the merchant's daughter sits there", ["a merchant", "the merchant's daughter sits there"])):
            with self.subTest(text):
                self.assertEqual([re.sub("(?:\\bbows? ?)?[\U000f0000-\U000fffff]+", "..", one).strip() for one in aurora_mcp.lines_about(text)[0]], those)

    def test_the_baker_is_whoever_is_one(self):
        """Whatever their name is: the words that Berta was made from say it, also after others were said of her. And who only gets something to say isn't placed twice"""
        self.opened()
        self.crowd("Berta, a baker")
        for said in ("The baker has gray hair", "The baker greets everybody with 'Good morning!'", "The baker is old and greets everybody with 'Bread!'", "Berta greets everybody with 'Good evening!'"):
            told, there = self.crowd(said)
            self.assertEqual([str(one["Tag"]) for one in there], ["BERTA"], f"{said}: {told}")
        self.assertIn("'Good evening!'", told)
        self.assertEqual([str(one["Tag"]) for one in self.crowd("a baker in a red apron")[1]], ["BERTA", "BAKER"])  # but that is one more

    def test_she_who_sings_is_a_woman(self):
        """What somebody does is taken out before one looks who they are, and "she" went with it"""
        for said, name, sexes in (("A bard with a lute. She sings.", "", [1]), ("A bard with a lute. He sings.", "", [0]), ("Two guards stand at the door. A bard plays. She sings.", "", [0, 0, 1]), ("A bard says 'Hail. She is mine'.", "", [0]),
                                  ("Kethryl sings. She has red hair.", "", [1]), ("an elven bard. She sings.", "Vesper", [1])):
            self.opened()
            _, there = self.crowd(said, name=name)
            self.assertEqual(sorted(int(one["Gender"]) for one in there), sexes, said)

    def test_him_her_and_them_are_somebody(self):
        """"A jester juggles before them": them was nobody, and he juggled in the middle of the room. Two guards "behind him" stood at the door"""
        self.opened()
        somebody = aurora_mcp.are_people(aurora_mcp.own_files(), ())
        for text, last in (("Three guests talk beside the throne. A jester juggles before them.", "A jester juggles before the guests."), ("Two nobles sit at the table. A servant stands behind them.", "A servant stands behind the nobles."),
                           ("A king sits on his throne. A jester dances before him. Two guards stand behind him.", "Two guards stand behind the king."), ("The king and the queen sit on their thrones. A jester dances before them.", "A jester dances before the king."),
                           ("Marta sells eggs. A boy sits next to her.", "A boy sits next to Marta."), ("A merchant waits there. A guard stands behind her.", "A guard stands behind the merchant."), ("Old Tom: a fat innkeeper\na drunk who sleeps behind him", "a drunk who sleeps behind Old Tom"),
                           ("The king stands there. The queen talks to a guard. A maid stands behind her.", "A maid stands behind the queen."), ("a merchant\nan old man talks to a boy next to him", "an old man talks to a boy next to him"),
                           ("A mother stands there. A boy stands behind her chair.", "A boy stands behind her chair."), ("The king sits on the throne and the queen sits beside him.", "the queen sits beside the king."), ("a knight\na squire beside him", "a squire beside him"),
                           ("a wolf\na king with a crown on him", "a king with a crown on him")):
            with self.subTest(text):
                self.assertEqual(whereto.apart(aurora_mcp.lines_about(text)[0], whereto.People(somebody, shelf.folk()))[-1], last)

    def test_a_number_is_how_many_and_no_name(self):
        """"Two guards stand beside the thrones": one guard stood there, and his name was Two, for "guards" is also what Marta does"""
        for line in ("Two guards in red cloaks", "Both guards", "Some guards at the door", "Several cooks work here", "Every guard", "Those guards stand there", "The guards at the door", "Loyal guards in red", "Tired cooks work here", "Tired guards at the door",
                     "City guards in red cloaks", "Royal guards", "Drunken guards who sleep"):
            self.assertEqual(people.name_in(line, lambda word: False), ("", line))
        for line, name in (("Marta guards the door", "Marta"), ("Marta cooks", "Marta"), ("Old Marta cooks in the kitchen", "Old Marta"), ("Marta sits at the table", "Marta")):
            self.assertEqual(people.name_in(line, lambda word: False)[0], name)
        self.opened()
        own, items = aurora_mcp.own_files(), aurora_mcp.item_rows()
        creatures = aurora_mcp.palette.rows("creature", own, ())
        for piece in dict.fromkeys(piece for _, those in (*self.SAID, *self.SENTENCES) for piece in those.split(" | ")):
            if (number := people.NUMBERS.get(piece.split()[0].lower(), 1)) == 1:
                continue
            with self.subTest(piece):
                one = shelf.folk().understood(piece[:1].upper() + piece[1:], items, creatures, own, (), "", {}, piece)
                self.assertNotIn(one.title.lower().split()[0], {*people.HOW_MANY, *people.NUMBERS})
                self.assertEqual(one.many, number)

    def test_the_men_of_a_goblin_chief_are_goblins(self):
        for line, those in (("a goblin chief and five of his men", ["a goblin chief and five goblins"]), ("an orc warlord and four of his men", ["an orc warlord and four orcs"]), ("a pirate captain, his first mate and the crew", ["a pirate captain, his first mate and five sailors"]),
                            ("a merchant and his men", ["a merchant and guards"]), ("a priest with his men", ["a priest with pilgrims"]),
                            ("a merchant and three pack camels", ["a merchant and three pack camels"]), ("a goblin chief and his pack", ["a goblin chief and goblins"])):  # the camels had been "three guards camels"
            self.assertEqual(groups.told_apart(line, people.beings(), people.WOMAN, people.MAN, people.plain), those, line)

    def test_a_caravan_is_all_of_its_people(self):
        """ "A caravan waits at the gate" was one old man called Caravan. Of an adventuring party only the last one did what was said of all"""
        told = lambda line: ", ".join(groups.told_apart(line, people.beings(), people.WOMAN, people.MAN, people.plain)).replace(" and ", ", ").split(", ")
        self.assertEqual(told("a caravan waits at the gate"), ["two merchants wait at the gate", "two guards wait at the gate", "three pack camels wait at the gate"])
        self.assertEqual(told("a circus troupe rests at the well"), ["a juggler rests at the well", "an acrobat rests at the well", "a jester rests at the well"])
        self.assertEqual(told("an adventuring party sits at the table"), [f"{who} sits at the table" for who in ("a fighter", "a cleric", "a wizard", "a rogue")])
        for line in ("the caravan master waits", "two guards of a caravan", "a caravan guard sleeps", "the leader of an adventuring party waits"):  # one of them is not all of them
            self.assertEqual(told(line), [line])

    def test_who_somebody_is_ends_before_what_they_do(self):
        """"Servants pour wine for the king" was a king, and "a farmer feeds a wolf" a wolf"""
        self.opened()
        items, beings, own = aurora_mcp.item_rows(), base.palette.rows("creature", {}, ()), {}
        for line, title, many, female in (("servants pour wine for the king", "Servant", 3, 0), ("a cook for the king", "Cook", 1, 0), ("an advisor to the king", "Advisor", 1, 0), ("a farmer feeds a wolf", "Farmer", 1, 0), ("a ranger with a wolf", "Ranger", 1, 0),
                                          ("an old man at the table", "Old Man", 1, 0), ("an usher at the door", "Usher", 1, 0), ("two maids offer cake to the guests", "Maid", 2, 1), ("a merchant counts her coins", "Merchant", 1, 1),
                                          ("a bard sings for the queen", "Bard", 1, 0), ("a noble lady waits for her knight", "Lady", 1, 1), ("the smith's daughter", "Smith's Daughter", 1, 1), ("two guards beside the king", "Guard", 2, 0),
                                          ("an orc who serves the wizard", "Orc", 1, 0), ("a man who is a wizard", "Wizard", 1, 0), ("a woman from the hills who works as a smith", "Smith", 1, 1), ("a wolf howls at the moon", "Wolf", 1, 0), ("a wolf guards the bridge", "Wolf", 1, 0), ("a dwarf bouncer at the door", "Dwarf Bouncer", 1, 0), ("an elf usher at the door", "Elf Usher", 1, 0),
                                          ("the guard captain in plate", "Guard Captain", 1, 0), ("two dwarf guards at the door", "Dwarf Guard", 2, 0), ("a dwarf guards the door", "Dwarf", 1, 0), ("a captain of the guard", "Guard Captain", 1, 0), ("the townsfolk", "Townsfolk", 3, 0), ("two children", "Child", 2, 0),
                                          ("Marta", "Marta", 1, 1), ("Old Marta sits at the table", "Old Marta", 1, 1), ("Tom sits down", "Tom", 1, 0), ("Queen Mira", "Queen Mira", 1, 1), ("Guard Tom", "Guard Tom", 1, 0)):
            with self.subTest(line):
                who = people.understood(line, items, beings, own)
                self.assertEqual((who.title, who.many, int(who.values.get("Gender") == "Female")), (title, many, female))

    def test_a_trade_before_a_name_is_nobody_new(self):
        """"The groom Tomas stands at the door" made a Groom Tomas, though Tomas stood there: he was told once as "Tomas: a groom", and once with his trade"""
        self.opened()
        self.crowd("Tomas: a smith in a black coat")
        self.crowd("Hilda Stone: a stout baker")
        for said in ("the smith Tomas stands in the middle of the room", "the smith Tomas in a red coat", "the fat baker Hilda has gray hair"):
            told, there = self.crowd(said)
            self.assertEqual(sorted(creatures.called(one) for one in there), ["Hilda Stone", "Tomas"], f"{said}: {told}")
        self.assertEqual(len(self.crowd("the smith Rolf")[1]), 3)  # nobody has that name
        self.assertEqual(whereto.meant_by("smith Tomas", [{"tomas grey"}, {"tomas white"}]), [])  # which of them, nobody can tell

    def test_the_king_is_the_one_who_stands_there(self):
        """"The guards in red cloaks" made two more guards, and "the king in a blue robe" a second king"""
        named = lambda there: sorted((creatures.called(one), len([item for item in one["Equip_ItemList"] if item.struct_id == wardrobe.SLOTS["cloak"][1]])) for one in there)
        for first, then, after in (("two guards", "the guards in red cloaks", [("Guard", 1)] * 2), ("two guards", "both guards wear blue cloaks", [("Guard", 1)] * 2), ("a king and two guards", "his guards in red cloaks", [("Guard", 1), ("Guard", 1), ("King", 0)]),
                                   ("a guard", "the old guard in a red cloak", [("Guard", 1)]), ("a guard", "the guard captain in a red cloak", [("Guard", 0), ("Guard Captain", 1)]), ("King Aldric, an old king", "the king should wear a red cloak", [("King Aldric", 1)]),
                                   ("two guards", "the guard in a red cloak", [("Guard", 0), ("Guard", 0), ("Guard", 1)]), ("two guards", "a guard in a red cloak", [("Guard", 0), ("Guard", 0), ("Guard", 1)]), ("two guards", "the guards", [("Guard", 0)] * 2)):
            with self.subTest(then):
                self.opened()
                self.crowd(first)
                said, there = self.crowd(then)
                self.assertEqual(named(there), after)
                self.assertEqual("which one is meant" in said, then == "the guard in a red cloak")
                self.assertEqual("already, so nobody was made" in said, then == "the guards")

    def test_a_verb_nobody_knows_makes_no_others(self):
        """"The old women work under a tree" wasn't understood, and three more stood there, called Old Work"""
        self.opened()
        self.crowd("two old women")
        said, there = self.crowd("the old women flombulate under a tree")
        self.assertIn("NOT UNDERSTOOD: 'flombulate under a tree'. 2 who are called so are in", said)
        self.assertEqual([str(one["Tag"]) for one in there], ["OLD_WOMAN"] * 2)
        said, there = self.crowd("a young man flombulates")
        self.assertIn("Made 'Man'", said)
        self.assertIn("Not used: 'flombulates'", said)

    def test_in_a_second_area_they_have_a_place_too(self):
        """Two guards of the same kind stood in the middle of the second hall, with nothing to do"""
        self.opened()
        self.crowd("two guards")
        self.module.call("new_area", name="Tower", tileset="tkeep", width=6, height=6, rooms="an empty hall")
        said, *_ = self.module.call("make_person", who="two guards", area="Tower")
        self.assertRegex(said, "There already: 'Guard'")
        there = module_check.load_gff(self.module.files()["tower.git"])[0]["Creature List"]
        posts = [str(one["Tag"]) for one in module_check.load_gff(self.module.files()["tower.git"])[0]["WaypointList"]]
        self.assertEqual([len(there), said.count("stand guard at the door"), sum(tag.startswith("POST_") for tag in posts)], [2, 1, 2])


if __name__ == "__main__":
    unittest.main()
