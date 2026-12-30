"""Tests of newcomers.py: who came with a wish, how strong they shall be, and that they are it after one yes. The game is made up: its people, its tables and its palette"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

from nwn import gff  # noqa: E402

import newcomers  # noqa: E402
import paper  # noqa: E402
import ratings  # noqa: E402
import test_ratings  # noqa: E402
import test_smallgame  # noqa: E402
import whole  # noqa: E402
import yardstick  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402

nothing = 0xFFFFFFFF
FIGHTER, BEAST, SORCERER, BARBARIAN = 4, 1, 2, 3  # rows of the made-up classes.2da
TABLES = test_ratings.TABLES | {"classes": test_ratings.table("Label HitDie PlayerClass PreReqTable SavingThrowTable", "Goblinoid 8 0 **** SAVES", "Beast 8 0 **** SAVES", "Sorcerer 4 1 **** SAVES", "Barbarian 12 1 **** SAVES", "Fighter 10 1 **** SAVES", "Champion 10 1 CLS_X SAVES")}
RATE = ratings.Ratings(TABLES.get)


def somebody(name, classes=((0, 1),), x=5.0, y=5.0, armed=True, **more):
    """An entry in the Creature List, or a blueprint"""
    fields = gff.Struct(4, TemplateResRef=gff.ResRef(name.lower().replace(" ", "_")[:16]), Tag=gff.CExoString(name.upper()), FirstName=whole.words(name), LastName=whole.words(""), Appearance_Type=gff.Word(1), Race=gff.Byte(6), FactionID=gff.Word(1),
                        ClassList=gff.List([gff.Struct(2, Class=gff.Int(one), ClassLevel=gff.Short(many)) for one, many in classes]), HitPoints=gff.Short(5 * sum(many for _, many in classes)), WalkRate=gff.Int(0), NaturalAC=gff.Byte(0),
                        ChallengeRating=gff.Float(0.25), FeatList=gff.List([]), Equip_ItemList=gff.List([gff.Struct(newcomers.HAND, EquippedRes=gff.ResRef("club"))] if armed else []), XPosition=gff.Float(x), YPosition=gff.Float(y),
                        **{ability: gff.Byte(10) for ability in ratings.SCORES})
    return gff.Struct(4, **{**fields, **more})


def area(*those):
    return base.as_gff(gff.Struct(nothing, **{"Creature List": gff.List([*those])}), b"GIT ")


class Who(unittest.TestCase):
    def test_who_came_with_a_wish(self):
        """Whoever was only moved stood there before, and of three who are alike the two that were there don't count"""
        old = {"mine.git": area(somebody("Goblin", x=1.0), somebody("Goblin", x=2.0), somebody("Ogre", x=3.0))}
        now = load_gff(area(somebody("Goblin", x=9.0), somebody("Goblin", x=2.0), somebody("Goblin", x=7.0), somebody("Ogre", x=30.0), somebody("Wolf")))[0]
        names = lambda before: [str(now["Creature List"][n]["TemplateResRef"]) for n in sorted(newcomers.Guests([], before).came(now, "mine"))]
        self.assertEqual((names(old), names({}), names(None)), (["goblin", "wolf"], ["goblin", "goblin", "goblin", "ogre", "wolf"], []))

    def test_whom_a_wish_speaks_of(self):
        for what, name, yes in (("make this fit for level 5, the goblins, too", "Goblin", True), ("for level 5, also the chief", "Goblin Chief", True), ("make the ogres stronger", "Ogre", True), ("fit all the monsters for level 8", "Wolf", True), ("make them fit, the wolf too", "Wolf", True),
                                ("for level 5, also the goblins and the chief", "Goblin Chief", True), ("also the goblins and the old chief", "Grom, Chief", True), ("also the Goblin and the Goblin Chief", "Goblin", True), ("everybody there, too", "Ogre", True),
                                ("make this fit for level 5", "Goblin", False), ("make the goblin cave fit for level 5", "Goblin", False), ("make this fit, but leave the goblins as they are", "Goblin", False), ("also a chest beside the goblins", "Goblin", False),
                                ("two more traps for the goblins", "Goblin", False), ("make the goblin's chest richer", "Goblin", False), ("also the ogre", "Goblin", False), ("better loot, too", "Goblin", False)):
            self.assertEqual(newcomers.asked(what, name), yes, (what, name))

    def test_wolves_are_the_wolf(self):
        """ "Also the wolves" changed nobody: a wolf and an s are no wolves"""
        for what, name, yes in (("for level 3, also the wolves", "Wolf", True), ("make the harpies stronger", "Harpy", True), ("the lizardmen, too", "Lizardman", True), ("also the wolves", "Goblin", False), ("the thieves, too", "Thief", True)):
            self.assertEqual(newcomers.asked(what, name), yes, (what, name))

    def test_a_level_that_was_said_stays(self):
        """A level 3 goblin was asked for as such: in the words they were made from, or in a later step"""
        names, one = ["Goblinoid", "Fighter"], somebody("Grom")
        made = lambda words: {"grom.utc": base.as_gff(gff.Struct(nothing, Comment=gff.CExoString(words)), b"UTC ")}
        for words, steps, yes in (("make_person: a level 3 goblin", [], True), ("make_person: a goblin, Fighter 6", [], True), ("make_person: a goblin with 3 knives", [], False), ("a note of mine about level 3", [], False),
                                  ("", [["edit_blueprint", {"name": "Grom", "kind": "creature", "values": {"Classes": "Fighter 6"}}]], True), ("", [["edit_blueprint", {"name": "Ogre", "values": {"Classes": "Fighter 6"}}]], False),
                                  ("", [["edit_blueprint", {"name": "Grom", "values": {"Tag": "GROM"}}]], False), ("", [["set_properties", {"what": "creature > Grom", "values": {"classes": "Fighter 6"}}]], True)):
            self.assertEqual(newcomers.Guests(steps, {}).level_was_said(one, made(words) if words else {}, names), yes, (words, steps))


class Strong(unittest.TestCase):
    def test_all_of_a_fight_together(self):
        """Four who fight together are each four steps below the goal, and whoever may not be changed counts with what they are"""
        near = lambda heap, goal: [None if one is None else round(one, 1) for one in newcomers.wanted(heap, goal)]
        self.assertEqual(near([(1, False, True)] * 4, 7), [3, 3, 3, 3])
        self.assertEqual(near([(1, False, True)], 1.5), [None])  # near enough
        self.assertEqual(near([(1, False, True), (3, False, True)], 9), [5.8, 7.8])  # who is stronger stays so
        self.assertEqual(near([(6, False, False), (1, False, True)], 7), [None, 3.5])
        self.assertEqual(near([(9, False, False), (1, False, True)], 7), [None, None])  # it is too hard already, whoever else becomes weaker
        self.assertEqual(near([(1, True, True)], 5), [5 + yardstick.LEADS])  # a leader alone
        self.assertEqual(near([(1, True, True), (0, False, True), (0, False, True)], 6), [7, 3, 3])  # and with others, who are together below the goal

    def test_who_bears_a_weapon_learns_to_fight(self):
        """The others only get more of their own: a wolf doesn't become a fighter. Whom a player could be goes on with what they are"""
        for who, goal, stays, grows in ((somebody("Goblin"), 4, ((0, 1),), FIGHTER), (somebody("Wolf", ((BEAST, 2),), armed=False), 5, (), BEAST), (somebody("Mage", ((SORCERER, 9),)), 3, (), SORCERER), (somebody("Chief", ((0, 1), (BARBARIAN, 9))), 3, ((0, 1),), BARBARIAN),
                                        (somebody("Hero", ((5, 3), (FIGHTER, 7))), 7, ((5, 3),), FIGHTER)):  # nobody goes on as a champion, whom one only becomes later
            (*others, (which, many)), hard = newcomers.climbed(who, goal, RATE)
            self.assertEqual((tuple(others), which), (stays, grows), yardstick.name_of(who))
            away = lambda levels: abs(yardstick.steps(RATE.challenge(who, (*stays, (grows, levels)), RATE.hit_points(who, (*stays, (grows, levels)))[0])) - goal)
            self.assertEqual(away(many), min(map(away, range(1, 38))), (yardstick.name_of(who), hard))
            self.assertLessEqual(away(many), 0.5, (yardstick.name_of(who), hard))
        self.assertEqual(newcomers.climbed(somebody("Bear", ((BEAST, 6),), armed=False), 0, RATE)[0], ((BEAST, 6),))  # nobody is weaker than by nature

    def test_what_the_new_levels_bring_counts(self):
        """Feats make somebody harder, and whoever loses levels has none of the old ones: so it is asked for, a few times"""
        asked = []

        def grown(classes):
            asked.append(classes)
            return somebody("Goblin", classes, FeatList=gff.List([gff.Struct(1, Feat=gff.Word(1))] * 6 * sum(many for _, many in classes)))
        plain, brings = newcomers.climbed(somebody("Goblin"), 6, RATE)[0], newcomers.climbed(somebody("Goblin"), 6, RATE, grown)
        self.assertLess(brings[0][1][1], plain[1][1])
        self.assertEqual(RATE.challenge(grown(brings[0]), hit=RATE.hit_points(grown(brings[0]))[0]), brings[1])
        self.assertLess(len(asked), 9)

    def test_somebody_else_of_the_same_sort(self):
        rows = [{"path": ["Goblins", name], "resref": name.lower().replace(" ", "_"), "tab": "Standard", "cr": float(cr)} for name, cr in (("Goblin", 0.25), ("Goblin Elite", 3), ("Goblin Warrior", 9), ("Goblin Shaman", 3), ("Goblin Chief", 5), ("Ogre", 3), ("Goblin Friend", 3))]
        looks = {row["resref"]: somebody(row["path"][-1], FactionID=gff.Word(2 if "Friend" in row["path"][-1] else 1)) for row in rows}
        kind = mock.Mock(of={row["resref"]: row for row in rows}, rows=rows, fields=looks.get)
        find = lambda entry, goal: (found := newcomers.another(entry, goal, kind, lambda group: group == 1)) and found["resref"]
        self.assertEqual([find(somebody("Goblin"), goal) for goal in (3, 9, 6)], ["goblin_elite", "goblin_warrior", None])  # no shaman, no chief, no ogre, and nobody who is a friend
        self.assertIsNone(find(somebody("Goblin", FirstName=whole.words("Snik")), 3))  # whom somebody gave a name
        self.assertIsNone(find(somebody("Goblin", Appearance_Type=gff.Word(9)), 3))


class Places(unittest.TestCase):
    def test_who_takes_a_place_keeps_its_task(self):
        """Their tag, where they look and what they say were given to the one who stood there, and what they wear belongs to the new one"""
        old, new = somebody("Goblin"), somebody("Goblin Elite", ((0, 1), (BARBARIAN, 2)), Conversation=gff.ResRef(""), ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("gem"))]))
        old["Conversation"], old["ItemList"] = gff.ResRef(""), gff.List([])
        there = gff.Struct(4, **{**old, "Tag": gff.CExoString("GATE"), "Conversation": gff.ResRef("gate_talk"), "XPosition": gff.Float(9.0), "XOrientation": gff.Float(1.0)})
        one = newcomers.in_their_place(there, old, new, "goblin_elite")
        self.assertEqual((str(one["TemplateResRef"]), str(one["Tag"]), str(one["Conversation"]), float(one["XPosition"]), float(one["XOrientation"])), ("goblin_elite", "GATE", "gate_talk", 9.0, 1.0))
        self.assertEqual((yardstick.name_of(one), ratings.classes_of(one), [str(it["InventoryRes"]) for it in one["ItemList"]]), ("Goblin Elite", [(0, 1), (BARBARIAN, 2)], ["gem"]))

    def test_a_copy_is_named_by_its_level(self):
        files = {f"{code}.utc": base.as_gff(somebody("Goblin", classes), b"UTC ") for code, classes in (("goblin", ((0, 1),)), ("goblin_2", ((0, 1), (FIGHTER, 1))), ("room_7", ((0, 1),)))}
        yard = yardstick.Yard(get=lambda name: None)
        self.assertEqual([newcomers.first_of(code, files, yard) for code in ("goblin", "goblin_2", "room_7", "gone")], ["goblin", "goblin", "room_7", "gone"])
        self.assertEqual([newcomers.free_name(code, level, files) for code, level in (("goblin", 6), ("goblin", 2), ("a_goblin_warrior", 12))], ["goblin_6", "goblin_2b", "a_goblin_warr_12"])
        self.assertEqual([newcomers.alike("goblin", classes, files, yard) for classes in (((0, 1), (FIGHTER, 1)), ((0, 2),))], ["goblin_2", ""])  # the same levels again need no second copy


def lair():
    """The keep of the small game, whose palette has goblins, and whose fighters stand in the row where the real game has them"""
    small, rows = test_smallgame.training(), {}
    head, *lines = small.files["classes.2da"].decode().split("\r\n")[2:-1]
    lines[0], lines[4] = f"0{lines[4][1:]}", f"4{lines[0][1:]}"
    people = {"t_goblin": ("Goblin", ((3, 1),), 0.25), "t_elite": ("Goblin Elite", ((3, 1), (4, 6)), 4), "t_chief": ("Goblin Chief", ((3, 1),), 0.25), "nw_commale": ("Commoner", ((3, 1),), 0.25)}
    look = {key: value for key, value in load_gff(small.files["nw_commale.utc"])[0].items() if key not in ("TemplateResRef", "FirstName", "Tag")}
    for code, (name, classes, cr) in people.items():
        own = {"FactionID": gff.Word(2 if name == "Commoner" else 1), "ChallengeRating": gff.Float(float(cr)), "WalkRate": gff.Int(0), "HitPoints": gff.Short(5 * sum(many for _, many in classes)), "NaturalAC": gff.Byte(0),
               "ClassList": gff.List([gff.Struct(2, Class=gff.Int(one), ClassLevel=gff.Short(many)) for one, many in classes]), "Equip_ItemList": gff.List([gff.Struct(newcomers.HAND, EquippedRes=gff.ResRef("nw_waxbt001"))])}
        rows |= {file: data for file, data in paper.prints("creature", {code: name}, **look | own).items() if file.endswith(".utc")}
    palette = {"creaturepalstd.itp": base.as_gff(gff.Struct(nothing, MAIN=gff.List([gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(code), CR=gff.Float(float(cr)), FACTION=gff.CExoString("Hostile")) for code, (name, _, cr) in people.items()])), b"ITP ")}
    return small.with_files(rows | palette | {"classes.2da": "\r\n".join(["2DA V2.0", "", head, *lines, ""]).encode(), "packages.2da": test_smallgame.table("Label ClassID FeatPref2DA", "Fighter 4 packfeats"),
                                              "itemvalue.2da": test_smallgame.table("LABEL MAXSINGLEITEMVALUE", *(f"{n} {n * 100}" for n in range(1, 21))), "traps.2da": test_smallgame.table("Label TrapScript DetectDCMod DisarmDCMod", "MinorSpike t_spike 10 22"), "t_spike.nss": b"void main() {}"})


class Whole(unittest.TestCase):
    """The tool in the small game, from the preview to the yes"""
    ROOMS = "three chambers in a row"
    say = lambda self, module, what: module.call("grade", area="Keep", what=what)[0]

    def goblins(self, module, room, many=3, name="Goblin"):
        """They stand side by side where the floor of the first, second or last chamber is free"""
        x, y = self.spots[room - 1]
        return module.call("place", area="Keep", things=[{"what": name, "x": x - 2 + 2 * n, "y": y} for n in range(many)])[0]

    def opened(self, looks_first=True, rooms=ROOMS):
        module = self.enterContext(paper.opened(lair(), looks_first=looks_first))
        self.spots = [(round(float(x)), round(float(y))) for x, y in re.findall(r"open floor [^:;]*? around ([\d.]+), ([\d.]+)", module.call("new_area", name="Keep", tileset="Keep", rooms=rooms)[0])]
        return module

    def there(self, module):
        """[(their blueprint, how many levels, their challenge, the level that they were made for)]"""
        return [(str(one["TemplateResRef"]), sum(many for _, many in ratings.classes_of(one)), float(one["ChallengeRating"]), variables_of(one).get("AU_LEVEL")) for one in load_gff(module.files()["keep.git"])[0]["Creature List"]]

    def test_whoever_came_with_the_wish_fits_after_one_yes(self):
        """Chests and traps came out for level 5, and the goblins beside them stayed as the palette has them, fit for level 1"""
        module = self.opened()
        self.goblins(module, 1)
        self.goblins(module, 2, 1, "Goblin Chief")
        said = self.say(module, "make this fit for a level 5 party of four")
        self.assertRegex(said, r"(?s)Keep for level 5:\n- No container that players can open\nWho fights there:\n- 3 x Goblin at [^:]*: level 3 instead of 1 \(Commoner 1, Fighter 2\), challenge 2 instead of 0\.25\n- Goblin Chief at [^:]*: level 11 instead of 1 \(Commoner 1, Fighter 10\), challenge 7 instead")
        self.assertNotIn("keep.git", module.files())
        said = self.goblins(module, 3, 2)  # they come later in the same wish: only what is new is told
        self.assertRegex(said, r"Then done once more, for it goes by what stands there\. grade make this fit for a level 5 party of four \(Keep\): - 2 x Goblin at [^:]*: Goblin Elite takes the place, challenge 4 instead of 0\.25\n")
        module.yes()
        self.assertEqual(self.there(module), [("t_goblin_3", 3, 2.0, 5)] * 3 + [("t_chief_11", 11, 7.0, 5)] + [("t_elite", 7, 4.0, 5)] * 2)
        self.assertIn("Nothing had to change", self.say(module, "make this fit for a level 5 party of four"))
        self.assertIn("Nothing there is out of line", self.say(module, "does it fit level 5?"))

    def test_whoever_stood_there_before_stays_until_somebody_speaks_of_them(self):
        module = self.opened()
        self.goblins(module, 1)
        module.yes()
        before = module.files()
        said = self.say(module, "make this fit for a level 5 party of four")
        self.assertRegex(said, r'- 3 x Goblin at [^:]*: stay, though too weak: as hard as one of 0\.8, a fair fight is one of 5\. Stood there before\. To change them say "also the Goblin" in what')
        self.assertEqual(module.files(), before)
        self.assertIn("level 3 instead of 1", self.say(module, "make this fit for a level 5 party of four, the goblins, too"))
        module.yes()
        self.assertEqual(self.there(module), [("t_goblin_3", 3, 2.0, 5)] * 3)
        self.assertRegex(self.say(module, "make this fit for level 8"), r"- 3 x Goblin at .*: level \d+ instead of 3")  # they are ours now, and go with the next level
        module.yes()
        code, levels, *_ = self.there(module)[0]
        self.assertEqual((code, levels > 3), (f"t_goblin_{levels}", True))  # no copy of a copy
        self.assertIn("As the user wants it", self.say(module, "make this fit for level 14, but leave the goblins as they are"))

    def test_without_previews_it_is_said_who_stays(self):
        """Each call is a wish of its own then, and nobody can tell who is new"""
        module = self.opened(False)
        self.goblins(module, 1)
        self.assertIn("Stood there before. To change them say", self.say(module, "make this fit for level 5"))
        self.assertEqual({one[:2] for one in self.there(module)}, {("t_goblin", 1)})
        self.assertIn("level 3 instead of 1", self.say(module, "make this fit for level 5, also the goblins"))
        self.assertEqual({one[:2] for one in self.there(module)}, {("t_goblin_3", 3)})

    def test_each_room_has_its_own_level(self):
        module = self.opened(rooms=f"{self.ROOMS}, harder from chamber to chamber, level 3 to 9")
        self.goblins(module, 1)
        self.goblins(module, 2)
        said = self.goblins(module, 3)
        self.assertRegex(said, r"grade harder from chamber to chamber, level 3 to 9 \(Keep\): .*3 x Goblin at [^:]*: level \d+ instead of 1")
        module.yes()
        self.assertEqual([one[3] for one in self.there(module)], [3] * 3 + [6] * 3 + [9] * 3)
        levels = [one[1] for one in self.there(module)][::3]
        self.assertEqual((levels, len({*levels})), (sorted(levels), 3))

    def test_a_level_in_the_words_for_a_new_place_is_for_all_of_it(self):
        """ "Loot for a level 5 party" says who plays there. The chests got theirs, and nobody asked for whom the goblins are"""
        module = self.opened(rooms=f"{self.ROOMS}, loot for a level 5 party")
        self.assertRegex(self.goblins(module, 1), r"grade make this fit, loot for a level 5 party \(Keep\): .*3 x Goblin at .*level 3 instead of 1")
        module.yes()
        self.assertEqual(self.there(module), [("t_goblin_3", 3, 2.0, 5)] * 3)

    def test_somebody_else_of_the_palette_takes_the_place(self):
        """Who is just as in the palette makes room for somebody stronger of the same sort, if one fits: nobody has to climb levels in the toolset then"""
        module = self.opened()
        self.goblins(module, 1, 2)
        self.assertRegex(self.say(module, "make this fit for a level 6 party of four"), r"- 2 x Goblin at [^:]*: Goblin Elite takes the place, challenge 4 instead of 0\.25\n")
        module.yes()
        self.assertEqual(self.there(module), [("t_elite", 7, 4.0, 6)] * 2)
        self.assertFalse([one for one in module.files() if one.endswith(".utc")])


if __name__ == "__main__":
    unittest.main()
