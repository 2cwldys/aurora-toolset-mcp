"""Tests of the library encounters: who comes for which words and which level, what is written into an area, and the tool itself in a small made-up game. The words are in test_ambushes.py, the script in test_waves.py"""
import math
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]

import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

from nwn import gff  # noqa: E402

import ambushes  # noqa: E402
import arrivals  # noqa: E402
import demands  # noqa: E402
import expected  # noqa: E402
import foes  # noqa: E402
import lairs  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import shelving  # noqa: E402
import trips  # noqa: E402
import waves  # noqa: E402
import whole  # noqa: E402
import yardstick  # noqa: E402
from module_check import load_gff, variables_of, with_variables  # noqa: E402

nothing = 0xFFFFFFFF
# (folder of the palette, name, challenge), as the game sorts them
BEASTS = [(("Goblins",), "Goblin", 0.25), (("Goblins",), "Goblin Shaman", 3), (("Goblins",), "Goblin Elite", 3), (("Goblins",), "Goblin Chieftain", 11), (("Outlaws",), "Bandit", 0.5), (("Outlaws",), "Bandit Archer", 0.5),
          (("Outlaws",), "Bandit Rogue", 1), (("Outlaws",), "Bandit Mage", 4), (("Outlaws",), "Bandit Captain", 5), (("Undead", "Zombies"), "Zombie", 1), (("Undead", "Zombies"), "Zombie Lord", 7), (("Undead", "Skeletons"), "Skeleton", 0.5),
          (("Undead", "Skeletons"), "Skeleton Mage", 4), (("Undead", "Vampires"), "Vampire", 9), (("Animals", "Canine"), "Wolf", 1), (("Animals", "Canine"), "Dire Wolf", 3), (("Giants", "Trolls"), "Troll", 5), (("Giants", "Trolls"), "Ice Troll", 9)]
code_of = lambda name: "t_" + name.lower().replace(" ", "")[:14]


def bestiary():
    """{name of the file: bytes}: their blueprints and the palette that lists them"""
    out = {f"{code_of(name)}.utc": base.as_gff(gff.Struct(nothing, TemplateResRef=gff.ResRef(code_of(name)), Tag=gff.CExoString(code_of(name)), FirstName=whole.words(name), LastName=whole.words(""), FactionID=gff.Word(1), Race=gff.Byte(6),
                                                                    Appearance_Type=gff.Word(10 + n), ChallengeRating=gff.Float(float(cr))), b"UTC ") for n, (_, name, cr) in enumerate(BEASTS)}

    def shelf_of(rows):
        folders = {}
        for path, name, cr in rows:
            folders.setdefault(path[0] if path else "", []).append((path[1:], name, cr))
        return gff.List([entry for folder, some in folders.items() for entry in ([gff.Struct(0, NAME=gff.CExoString(folder), LIST=shelf_of(some))] if folder else
                                                                                 [gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(code_of(name)), CR=gff.Float(float(cr)), FACTION=gff.CExoString("Hostile")) for _, name, cr in some])])
    return out | {"creaturepalstd.itp": base.as_gff(gff.Struct(nothing, MAIN=shelf_of(BEASTS)), b"ITP ")}


def walled(name, free, rest):
    """The walk map of a tile whose rock is as high as its walls: in the small game it lies as low as the floor, and everybody would see through it"""
    spots, faces = [], []
    for some, kind, high in ((free, 0, 0), (rest, 1, 3.4)):
        for x, y in sorted(some):
            faces += [f"  {len(spots)} {len(spots) + a} {len(spots) + b} 1 0 0 0 {kind}" for a, b in ((1, 2), (2, 3))]
            spots += [f"  {x - 5 + a} {y - 5 + b} {high}" for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
    return "\n".join([f"beginwalkmeshgeom {name}", "node aabb walk", f"  parent {name}", "  position 0 0 0", "  orientation 0 0 0 0", f"  verts {len(spots)}", *spots, f"  faces {len(faces)}", *faces, "endnode", f"endwalkmeshgeom {name}", ""]).encode()


def world():
    """The keep of the small game with these creatures in it, for the tool and for kept results"""
    import test_smallgame
    with mock.patch.object(test_smallgame, "walked", walled):  # not around world(): that one is made once for all tests, with or without these walls
        tiles = test_smallgame.tileset()
    return test_smallgame.world().with_files(tiles | bestiary() | paper.prints("waypoint", {"nw_waypoint001": "Waypoint"}))


def bodies():
    """The same game, in which each of them has a body that can be drawn: that of the wolf in the last row of the small game's own table"""
    rows = world().files["appearance.2da"].decode("latin-1").rstrip().splitlines()
    first, _, body = rows[-1].partition(" ")
    return world().with_files({"appearance.2da": "\n".join([*rows, *(f"{n} {body}" for n in range(int(first) + 1, 10 + len(BEASTS))), ""]).encode("latin-1")})


def encounters_takes(pieces, area):
    where = shelf.Where({"area": area})
    where.tool = "make_person"
    return shelf.called("make_encounter").takes(pieces, where)


ROWS = [{"path": [*path, name], "resref": code_of(name), "tab": "Standard", "cr": float(cr)} for path, name, cr in BEASTS]


class Who(unittest.TestCase):
    def setUp(self):
        self.folk = foes.Folk({}, (), yardstick.Yard(get=bestiary().get), ROWS)

    def come(self, words, level=0, around=()):
        bands, told = foes.gather(ambushes.read(words), self.folk, level, around)
        return [" + ".join(f"{many} {foe.name}" for foe, many in band.some) for band in bands], told

    def test_names_families_and_roles(self):
        for words, come in (("four goblins", ["4 Goblin"]), ("two archers and three bandits", ["2 Bandit Archer", "3 Bandit"]), ("three highwaymen", ["3 Bandit"]), ("a dire wolf", ["1 Dire Wolf"]), ("two zombies and a necromancer", ["2 Zombie", "1 Skeleton Mage"]),
                            ("two trolls", ["2 Troll"]), ("goblin mages, two of them", ["2 Goblin Shaman"]), ("four bandits, two archers behind the rocks", ["4 Bandit", "2 Bandit Archer"])):
            self.assertEqual(self.come(words)[0], come, words)
        self.assertEqual(self.come("reinforcements when they raise the alarm", 3, ROWS[4:6])[0][0].split()[-1] in ("Bandit", "Archer"), True)  # more of those who fight there

    def test_a_calling_is_one_of_their_own_people(self):
        """The palette of the game is deeper than the small one: under "Monsters" stand goblins and satyrs, zombies and beholders. "Archers" after goblins were satyrs there, and a necromancer after zombies could be a beholder"""
        deep = [(("Monsters", "Humanoid", "Goblin"), "Goblin", 0.25), (("Monsters", "Humanoid", "Fey"), "Satyr Archer", 4), (("Monsters", "Undead", "Zombie"), "Zombie", 1), (("Monsters", "Undead", "Skeleton"), "Skeleton Mage", 4), (("Monsters", "Aberrations"), "Beholder Mage", 15),
                (("Monsters", "Animals", "Canine"), "Wolf", 1), (("NPCs", "Humans"), "Bandit", 0.5), (("NPCs", "Humans"), "Bandit Archer", 0.5), (("NPCs", "Humans"), "Bandit Mage", 4), (("NPCs", "Elves"), "Drow", 1), (("NPCs", "Elves"), "Elf Ranger", 4)]
        folk = foes.Folk({}, (), yardstick.Yard(get=bestiary().get), [{"path": [*path, name], "resref": code_of(name), "tab": "Standard", "cr": cr} for path, name, cr in deep])
        for words, come in (("four goblins, two archers", ["4 Goblin", "2 Goblin"]), ("two zombies and a necromancer", ["2 Zombie", "1 Skeleton Mage"]), ("two wolves and a mage", ["2 Wolf", "1 Bandit Mage"]), ("two bandits, two archers", ["2 Bandit", "2 Bandit Archer"]), ("two drow, two archers", ["2 Drow", "2 Drow"])):
            bands, told = foes.gather(ambushes.read(words), folk)
            self.assertEqual([" + ".join(f"{many} {foe.name}" for foe, many in band.some) for band in bands], come, words)
        self.assertIn("make_person(who=\"a goblin archer with a short bow and arrows\"), then here \"make them goblin archers\".", foes.gather(ambushes.read("four goblins, two archers"), folk)[1][0])

    def test_a_leader_stays_when_some_of_them_come_from_elsewhere(self):
        """One from the left and one from the right are two, and their leader is measured by both. By one of them he was too strong, and somebody else led them"""
        self.assertEqual(self.come("two zombies, and when all are dead their leader comes")[0], ["2 Zombie", "1 Zombie Lord"])
        self.assertEqual(self.come("one zombie from the left and one from the right, and when all are dead their leader comes")[0], ["1 Zombie", "1 Zombie", "1 Zombie Lord"])

    def test_a_level_chooses_who_and_how_many(self):
        """A number that was said stays, and who comes then is as strong as the level can stand"""
        hard = lambda words, level: foes.hard(foes.gather(ambushes.read(words), self.folk, level)[0])
        for level in (1, 3, 5, 8):
            self.assertLessEqual(abs(hard("bandits", level) - level), 1, level)
            self.assertLessEqual(abs(hard("undead", level) - level), 1, level)
        self.assertEqual(sum(int(part.split()[0]) for part in self.come("six bandits", 9)[0][0].split(" + ")), 6)
        self.assertLess(hard("undead, but easier", 8), hard("undead", 8))
        self.assertEqual(self.come("two goblins and their chief", 3)[0][1], "1 Goblin Elite")
        self.assertRegex(self.come("two goblins and their chief", 3)[1][0], "Goblin Chieftain would lead them, but has a challenge of 11: too strong")

    def test_whom_nobody_has_saved_in_the_toolset_yet_counts_with_their_levels(self):
        """A chief of level 8 who was just made still has the challenge of the commoner he was copied from"""
        own = {"grim.utc": base.as_gff(gff.Struct(nothing, TemplateResRef=gff.ResRef("grim"), FirstName=whole.words("Grim"), LastName=whole.words(""), FactionID=gff.Word(1), Appearance_Type=gff.Word(6), ChallengeRating=gff.Float(0.25),
                                                   ClassList=gff.List([gff.Struct(2, Class=gff.Int(8), ClassLevel=gff.Short(8))])), b"UTC ")}
        folk = foes.Folk(own, (), yardstick.Yard(get=(bestiary() | own).get), [*ROWS, {"path": ["Grim"], "resref": "grim", "tab": "Custom", "cr": 0.25}])
        self.assertEqual((folk.foe("grim").cr, folk.foe("t_goblin").cr), (5, 0.25))

    def test_who_is_not_there_is_said(self):
        with self.assertRaisesRegex(ValueError, 'called "kraken"\\. find_blueprints'):
            self.come("a kraken")
        with self.assertRaisesRegex(ValueError, "Names like it: Goblin"):
            self.come("three golbins")
        with self.assertRaisesRegex(ValueError, "Say who comes"):
            foes.gather(ambushes.Said((ambushes.Group(),)), self.folk)
        self.assertEqual(self.come("two goblin archers")[1][0], "Nobody among them is called archer: ordinary ones come instead. For real ones: make_person(who=\"a goblin archer with a short bow and arrows\"), then here \"make them goblin archers\".")
        self.assertEqual(self.come("four goblins with drums"), (["4 Goblin"], ['Not understood: "with drums".']))


class Written(unittest.TestCase):
    """The fields of each kind and their types are those of the encounters, triggers and waypoints in the game's own modules, so both toolsets and the game read them"""
    SHAPES = {
        "encounter": "Active Byte, CreatureList List, Difficulty Int, DifficultyIndex Int, Faction Dword, Geometry List, LocalizedName CExoLocString, MaxCreatures Int, OnEntered ResRef, OnExhausted ResRef, OnExit ResRef, OnHeartbeat ResRef, "
                     "OnUserDefined ResRef, PlayerOnly Byte, RecCreatures Int, Reset Byte, ResetTime Int, Respawns Int, SpawnOption Int, SpawnPointList List, Tag CExoString, TemplateResRef ResRef, XPosition Float, YPosition Float, ZPosition Float",
        "trigger": "AutoRemoveKey Byte, Cursor Byte, DisarmDC Byte, Faction Dword, Geometry List, HighlightHeight Float, KeyName CExoString, LinkedTo CExoString, LinkedToFlags Byte, LoadScreenID Word, LocalizedName CExoLocString, OnClick ResRef, "
                   "OnDisarm ResRef, OnTrapTriggered ResRef, PortraitId Word, ScriptHeartbeat ResRef, ScriptOnEnter ResRef, ScriptOnExit ResRef, ScriptUserDefine ResRef, Tag CExoString, TemplateResRef ResRef, TrapDetectDC Byte, TrapDetectable Byte, "
                   "TrapDisarmable Byte, TrapFlag Byte, TrapOneShot Byte, TrapType Byte, Type Int, VarTable List, XOrientation Float, XPosition Float, YOrientation Float, YPosition Float, ZOrientation Float, ZPosition Float",
        "waypoint": "Appearance Byte, Description CExoLocString, HasMapNote Byte, LinkedTo CExoString, LocalizedName CExoLocString, MapNote CExoLocString, MapNoteEnabled Byte, Tag CExoString, TemplateResRef ResRef, XOrientation Float, XPosition Float, "
                    "YOrientation Float, YPosition Float, ZPosition Float",
        "who comes": "Appearance Int, CR Float, ResRef ResRef, SingleSpawn Byte", "where they come": "Orientation Float, X Float, Y Float, Z Float", "its corner": "X Float, Y Float, Z Float", "a corner of the trigger": "PointX Float, PointY Float, PointZ Float"}

    def test_each_field_as_the_game_has_it(self):
        strip = lairs.Strip(5.0, 5.0, 0.0, ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)), ((5.0, 5.0),), "")
        made = {"encounter": waves.encounter(1, foes.Foe("wolf", "Wolf", 1.0, 7, True), 2, strip, [(1.0, 1.0, 0.0, 0.0)], 0), "trigger": waves.trigger(1, strip, {"AU_MADE": 1}), "waypoint": waves.waypoint("DEN", "Here", 1.0, 1.0, 0.0, 0.0)}
        self.assertEqual({name: one.struct_id for name, one in made.items()}, {"encounter": 7, "trigger": 1, "waypoint": 5})
        lists = {"who comes": made["encounter"]["CreatureList"], "where they come": made["encounter"]["SpawnPointList"], "its corner": made["encounter"]["Geometry"], "a corner of the trigger": made["trigger"]["Geometry"]}
        self.assertEqual({name: some[0].struct_id for name, some in lists.items()}, {"who comes": 0, "where they come": 2, "its corner": 1, "a corner of the trigger": 3})
        for name, one in (made | {name: some[0] for name, some in lists.items()}).items():
            self.assertEqual(", ".join(f"{field} {type(value).__name__}" for field, value in sorted(one.items())), self.SHAPES[name], name)


    def test_whoever_comes_looks_to_the_players(self):
        """An encounter counts the way of its spawn points from the north, a waypoint from the east. Both counted from the east, so those of an encounter looked past the players"""
        strip, west = lairs.Strip(5.0, 5.0, 0.0, ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0)), ((5.0, 5.0),), ""), (15.0, 5.0, 0.0, math.pi)  # they stand in the east of it
        point = waves.encounter(1, foes.Foe("wolf", "Wolf", 1.0, 7, True), 1, strip, [west], 0)["SpawnPointList"][0]
        mark = waves.waypoint("DEN", "Here", *west)
        self.assertAlmostEqual(float(point["Orientation"]), math.pi / 2, 5)
        self.assertEqual((round(float(mark["XOrientation"])), round(float(mark["YOrientation"]))), (-1, 0))


class Tool(unittest.TestCase):
    """The tool in the small game, from the preview to the yes"""
    def say(self, module, what, area="Keep"):
        return module.call("make_encounter", area=area, what=what)[0]

    def root(self, module):
        return load_gff(module.files()["keep.git"])[0]

    def test_one_more_ambush_has_a_spot_of_its_own(self):
        """Both lay where the way is narrowest, so whoever walked in had two fights at once, which nobody had asked for"""
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="four chambers in a row")
            for words in ("an ambush: four goblins", "another ambush: two wolves"):
                self.say(module, words)
            spots = {str(one["CreatureList"][0]["ResRef"]): yardstick.spot(one) for one in self.root(module)["Encounter List"]}
            self.assertEqual(sorted(spots), ["t_goblin", "t_wolf"])
            self.assertGreater(math.dist(*spots.values()), 10)
            before = self.root(module)["Encounter List"][0]
            self.say(module, "another ambush in the second chamber: two skeletons")
            self.say(module, "another ambush in the second chamber: one skeleton")  # who names a place gets it, however full it is
            root = self.root(module)
            bones = [yardstick.spot(one) for one in root["Encounter List"] if str(one["CreatureList"][0]["ResRef"]) == "t_skeleton"]
            self.assertEqual((len(bones), math.dist(*bones) < 1, yardstick.spot(root["Encounter List"][0])), (2, True, yardstick.spot(before)))

    def test_an_ambush_is_shown_made_changed_and_removed(self):
        with paper.opened(world(), looks_first=True) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row, a chest in the last one")
            said = self.say(module, 'an ambush in the second chamber: four goblins, two wolves from both sides')
            self.assertIn("NOTHING WAS MADE YET. Preview 1, step 2", said)
            self.assertRegex(said, r"New in Keep.*: ambush 1 in room \d, at .*\n- At once: 4 x Goblin \(0\.25\), from both sides, .*\n- With them: 2 x Wolf \(1\), from the same place")
            self.assertNotIn("keep.git", module.files())
            self.assertRegex(self.say(module, "which are there?"), "Keep has 1 ambush of ours:\n- 1: at")
            module.yes()
            made = self.root(module)["Encounter List"]
            self.assertEqual({str(one["CreatureList"][0]["ResRef"]): 0 for one in made}, {"t_goblin": 0, "t_wolf": 0})  # nothing that the game's encounters can't do: no trigger
            self.assertEqual(sum(int(one["MaxCreatures"]) for one in made), 6)
            for one, point in [(one, point) for one in made for point in one["SpawnPointList"]]:
                turn, (x, y) = float(point["Orientation"]), yardstick.spot(one)
                self.assertGreater((x - float(point["X"])) * -math.sin(turn) + (y - float(point["Y"])) * math.cos(turn), 0)  # each of them looks to where the players walk in
            self.assertFalse(self.root(module).get("TriggerList"))
            self.assertIn(f"is a fight for level {yardstick.level_there(self.root(module), module.files())}, ", said)  # and whoever asks grade is told the same
            said = self.say(module, "only at night, and when all are dead a troll comes")
            module.yes()
            root = self.root(module)
            self.assertFalse(root.get("Encounter List"))
            self.assertRegex(said, rf"is a fight for level {yardstick.level_there(root, module.files())}\b")  # no encounter tells it any more, the trigger does
            one = root["TriggerList"][0]
            own = variables_of(one)
            self.assertEqual((str(one["ScriptOnEnter"]), own["AU_ONLY"], own["AU_AGAIN"], own["AU_WHO_3"], own["AU_WHEN_3"]), ("au_ambush", "night", -1, "t_troll*1", "dead"))
            self.assertEqual({own["AU_FROM_1"], own["AU_FROM_2"], own["AU_FROM_3"]}, {str(one["Tag"]) for one in root["WaypointList"]})
            self.assertEqual(module.files()["au_ambush.ncs"], waves.script_files()["au_ambush.ncs"])
            self.assertIn("Gone from Keep", self.say(module, "remove the ambush"))
            module.yes()
            self.assertFalse([one for key in waves.HOLDS for one in self.root(module).get(key) or () if str(one["Tag"]).startswith(waves.TAG)])

    def test_a_chest_calls_them_and_keeps_what_it_did_before(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="two chambers, a chest in the last one")
            root = self.root(module)
            for one in root["Placeable List"]:
                if "chest" in yardstick.name_of(one):
                    one["OnOpen"], one["HasInventory"], one["Useable"] = gff.ResRef("my_own"), gff.Byte(1), gff.Byte(1)
            module.take({"keep.git": base.as_gff(root, b"GIT ")})
            self.say(module, "when somebody opens the chest, two zombies come from both sides")
            chests = lambda: [one for one in self.root(module)["Placeable List"] if "chest" in yardstick.name_of(one)]
            rings = [one for one in chests() if "AU_RINGS" in variables_of(one)]
            self.assertEqual([(str(one["OnOpen"]), variables_of(one)["AU_RINGS"], variables_of(one)["AU_RINGS_NEXT"]) for one in rings], [("au_ambush", "AU_AMBUSH_1 1", "my_own")])
            self.assertIn("plc_chest1 called them, and does only what it did before", self.say(module, "remove the ambush at the chest"))
            self.assertEqual({(str(one["OnOpen"]), "AU_RINGS" in variables_of(one)) for one in chests()}, {("my_own", False)})

    def test_a_painting_behind_the_chest_calls_nobody(self):
        """Both were within 30 cm of the spot that was looked for, and the painting was nearer to where players walk"""
        entry = lambda tag, x, y: gff.Struct(9, Tag=gff.CExoString(tag), X=gff.Float(x), Y=gff.Float(y))
        there = [entry("PAINTING", 5.0, 9.7), entry("CHEST", 5.0, 9.8), entry("CHEST_TOO", 8.0, 9.8)]
        site = types.SimpleNamespace(root={"Placeable List": there}, things=lambda name: [(x, 9.8, 0.0, (-0.5, -0.3, 0.5, 0.3)) for x in (5.0, 8.0)])
        self.assertEqual([one["Tag"] for one in waves.named(site, "the chest", types.SimpleNamespace(x=5.0, y=2.0))], ["CHEST", "CHEST_TOO"])
        site.things = lambda name: [(5.0, 4.0, 0.0, (-0.5, -0.3, 0.5, 0.3))]  # nothing stands there
        with self.assertRaisesRegex(ValueError, "is no object that somebody could use"):
            waves.named(site, "the chest", types.SimpleNamespace(x=5.0, y=2.0))

    def test_a_watched_chest_calls_them_and_nobody_calls_in_a_circle(self):
        """Who watches a chest came in front of the first ambush, the second one in front of that, and in the game each of both scripts would have run the other for ever"""
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="two chambers, a chest in the last one")
            chest = lambda: next(one for one in self.root(module)["Placeable List"] if "AU_WATCH_1" in variables_of(one))
            self.say(module, "when somebody opens the chest, two zombies come from both sides")
            root = self.root(module)
            for one in root["Placeable List"]:
                if "AU_RINGS" in variables_of(one):
                    one["OnOpen"] = gff.ResRef("au_react")
                    with_variables(one, {"AU_NEXT_OPENED": "au_ambush", "AU_WATCH_1": "BAKER"})
            module.take({"keep.git": base.as_gff(root, b"GIT ")})
            self.say(module, "another ambush: when somebody opens the chest, a zombie comes from the entrance")
            had = variables_of(chest())
            self.assertEqual((str(chest()["OnOpen"]), len(str(had["AU_RINGS"]).split()), had["AU_NEXT_OPENED"], had.get("AU_RINGS_NEXT")), ("au_react", 4, "au_ambush", None))

    def test_of_several_chests_one_is_meant(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row, a chest in the last one")
            before = self.root(module)["Placeable List"]
            said = self.say(module, "two zombies come when somebody opens the chest")
            self.assertRegex(said, "3 there are called chest: this is the one at .* in room 3. For another one say where, \"the chest in room 4\".")
            self.assertIn("plc_chest1 can be used now. It couldn't before.", said)
            self.say(module, "remove the ambush")
            self.assertEqual([dict(one) for one in self.root(module)["Placeable List"]], [dict(one) for one in before])  # as if nothing had ever been there
            said = self.say(module, "four goblins at the chest in the last chamber")
            self.assertIn("ambush 1 at the chest in room 4", said)
            self.assertNotIn("are called chest", said)
            root = self.root(module)
            for one in [one for one in root["Placeable List"] if "barrel" in yardstick.name_of(one)][:2]:
                one["LocName"] = whole.words("Mushroom 4")
            module.take({"keep.git": base.as_gff(root, b"GIT ")})
            self.assertNotIn("there are called", self.say(module, "two wolves in room 4"))  # a mushroom has a room in its name
            with self.assertRaisesRegex(Exception, "No chest stands in room 2, only in room 3 and 4"):
                self.say(module, "four goblins at the chest in room 2")

    def test_the_right_one_goes(self):
        """ "Remove the ambush at the way in" took the one at the chest: a way in the middle of the area was nearer to that"""
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="two chambers, a chest in the last one")
            self.say(module, "four goblins at the chest")
            self.assertIn("ambush 2 at the entrance", self.say(module, "another ambush at the way in: three bandits"))
            self.assertRegex(self.say(module, "remove the ambush at the way in"), r"Gone from Keep: the ambush at .*three bandits")
            self.assertRegex(self.say(module, "which are there?"), "Keep has 1 ambush of ours:\n- 1: .*four goblins at the chest")

    def test_a_nest_brings_more_until_it_is_gone(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="two chambers, a chest in the last one")
            root = self.root(module)
            nest = next(one for one in root["Placeable List"] if "chest" in yardstick.name_of(one))
            nest["LocName"], nest["Tag"], nest["Static"], nest["Plot"] = whole.words("Nest"), gff.CExoString("NEST"), gff.Byte(1), gff.Byte(1)
            module.take({"keep.git": base.as_gff(root, b"GIT ")})
            said = self.say(module, "a wolf every ten seconds until the nest is destroyed, never more than three")
            self.assertRegex(said, r"- At once: 1 x Wolf \(1\), out of the nest, \d+ m away")  # nobody said from where: a nest is where they come from
            self.assertIn("They come once more every 10 seconds, never more than 3 at once, until the nest is gone.", said)
            self.assertIn("Nest can be destroyed now. It couldn't before.", said)
            own = variables_of(self.root(module)["TriggerList"][0])
            self.assertEqual((own["AU_WHO_1"], own["AU_EVERY"], own["AU_MOST"], own["AU_UNTIL"]), ("t_wolf*1", 10, 3, "NEST"))

    def test_one_sentence_makes_the_rooms_and_who_lies_in_wait(self):
        """The engine made four goblins who stood in the hall, and the ambush was never heard of again"""
        with paper.opened(world()) as module:
            said = module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row. Second chamber: four goblins ambush the party. Last chamber: a chest, two wolves ambush whoever opens it, twelve krakens ambush the party there")[0]
            self.assertRegex(said, r"(?s)Made and saved: keep.*Library encounters took 'four goblins ambush the party', with make_encounter:\nNew in Keep: ambush 1 in room 3, .*Library encounters took 'two wolves ambush whoever opens it', with make_encounter:\n"
                                   r"New in Keep: ambush 2 in room 4, .*LEFT OVER: 'twelve krakens ambush the party there'\. make_encounter\(area=\"Keep\", what=\"in the last chamber, twelve krakens ambush the party .*\"\) would do it, but: nobody .* is called \"krakens\"")
            root = self.root(module)
            self.assertFalse(root.get("Creature List"))  # they come when it begins
            self.assertEqual(([[str(who["ResRef"]) for who in one["CreatureList"]] for one in root["Encounter List"]], [variables_of(one)["AU_WHO_1"] for one in root["TriggerList"]]), ([["t_goblin"]], ["t_wolf*2"]))
            self.assertRegex(module.call("furnish", area="Keep", what="a table and a zombie who ambushes the party", where="the second chamber")[0], r"(?s)1 table.*took 'a zombie who ambushes the party'.*ambush 1 in room 3.*It takes the place of the one that was there")
            before = module.files()["keep.git"]
            self.assertEqual(sum(one is not None for one in map(lambda words: encounters_takes([words], "Keep"), ("ambushes travellers", "who ambush the party", "a merchant who was ambushed"))), 0)  # nobody is named: about another ambush that says nothing
            self.assertEqual(module.files()["keep.git"], before)
        for who in ("three goblins in red cloaks who ambush the party", "Old Grim: a bandit chief who ambushes travellers", "a merchant who was ambushed on the road"):  # these are people of their own
            self.assertEqual(paper.aurora_mcp.without_whole("make_person", {"area": "Keep", "who": who}), ({"area": "Keep", "who": who}, []), who)

    def test_an_ambush_in_each_room(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row, a chest in the last one")
            self.assertRegex(self.say(module, "two wolves in the first and in the last chamber"), r"(?s)ambush 1 in room 2.*ambush 2 in room 4")
            self.assertRegex(self.say(module, "a zombie at the chest in each chamber"), r"(?s)at the chest in room 4.*NOT DONE for one of these rooms: No chest stands in room 2")

    def test_who_comes_can_be_changed_and_no_second_ambush_is_made(self):
        """ "The goblins should be wolves" made one more ambush. What is said of them is about whoever has them, wherever another ambush lies"""
        def there():
            return {number: [dict(some) for some in waves.came(old, kind)] for number, old in waves.ours(self.root(module)).items()}
        kind = mock.Mock(of={row["resref"]: row for row in ROWS})
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row, a chest in the last one")
            self.say(module, "an ambush in the second chamber: four goblins, and when all are dead a troll comes")
            self.say(module, "another ambush at the chest: two bandits")
            for words, first, second in (("the goblins should be wolves", [{"Wolf": 4}, {"Troll": 1}], [{"Bandit": 2}]), ("a zombie instead of the troll", [{"Wolf": 4}, {"Zombie": 1}], [{"Bandit": 2}]), ("only one bandit", [{"Wolf": 4}, {"Zombie": 1}], [{"Bandit": 1}]),
                                         ("two more wolves", [{"Wolf": 6}, {"Zombie": 1}], [{"Bandit": 1}])):
                said = self.say(module, words)
                self.assertEqual((there(), "Changed in Keep: ambush" in said), ({1: first, 2: second}, True), words)
            self.assertRegex(self.say(module, "the wolves come from the chest"), r"Changed in Keep: ambush 1 in room \d.*\n- At once: 6 x Wolf \(1\), from the chest, ")  # though the other one lies there
            self.assertIn("Nothing of it is different now", self.say(module, "the wolves come first"))
            with self.assertRaisesRegex(Exception, "Nobody in an ambush of Keep is called dragons. Those who come: in ambush 1, 6 x Wolf, 1 x Zombie; in ambush 2, 1 x Bandit. Nothing was changed."):
                self.say(module, "the dragons should be wolves")
            self.assertEqual(there(), {1: [{"Wolf": 6}, {"Zombie": 1}], 2: [{"Bandit": 1}]})

    def test_they_can_be_called_what_the_preview_calls_them(self):
        """ "Undead" came out as skeletons and a zombie, the preview said so, and nobody called zombie was known to the ambush"""
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row")
            who = lambda said: [row.partition(": ")[2].partition(", ")[0] for row in said.splitlines() if row.startswith("- ")]
            self.assertEqual(who(self.say(module, "an ambush of six undead for level 5 in the second chamber")), ["4 x Skeleton (0.5) and 2 x Zombie (1)"])
            self.assertEqual(who(self.say(module, "the zombies should be trolls")), ["4 x Skeleton (0.5)", "2 x Troll (5)"])
            self.assertEqual(who(self.say(module, "remove the skeletons")), ["2 x Troll (5)"])

    def test_where_they_come_from_is_said_alone(self):
        """ "From both sides", said of an ambush that was there, looked for a thing called "both sides" and changed nothing"""
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="two chambers")
            self.assertRegex(self.say(module, "an ambush in the second chamber by four goblins"), r"New in Keep: ambush 1 in room \d, .*\n- At once: 4 x Goblin ")
            self.assertRegex(self.say(module, "from both sides, please"), r"Changed in Keep: ambush 1 in room \d, .*\n- At once: 4 x Goblin .*, from both sides, ")
            said = self.say(module, "two of them from behind, the others from the front")
            self.assertRegex(said, r"Changed in Keep: ambush 1 in room \d, .*\n- At once: 2 x Goblin .*, from the front, .*\n- With them: 2 x Goblin .*, from behind, ")
            self.assertIn("Ahead, behind, left and right are as players see it who come from where the area begins.", said)
            ahead, behind = [math.degrees(math.atan2(one["Y"] - part["YPosition"], one["X"] - part["XPosition"])) for part in self.root(module)["Encounter List"] for one in part["SpawnPointList"][:1]]
            self.assertGreater(abs((ahead - behind + 180) % 360 - 180), 90, (ahead, behind))
            self.assertRegex(self.say(module, "and when the goblins are dead a troll comes"), r"Changed in Keep: ambush 1 in room \d, .*\n- At once: 2 x Goblin .*\n- With them: 2 x Goblin .*\n- When all before them are dead: 1 x Troll ")

    def test_nothing_is_changed_when_something_is_missing(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="two chambers")
            before = module.files()
            for what, why in (("four goblins at the well", "Nothing in Keep is called the well"), ("a kraken", "is called \"kraken\""), ("only at night", "There is no ambush in Keep yet"), ("remove the ambush", "is no ambush of ours"), ("goblins in the ninth chamber", "NOT DONE, nothing was changed")):
                try:
                    said = self.say(module, what)
                except (ValueError, RuntimeError, paper.aurora_mcp.ToolError) as err:
                    said = str(err)
                self.assertIn(why, said)
                self.assertEqual(module.files(), before)


class Shown(unittest.TestCase):
    """Who would come, for the preview: it is read from the area as it is saved"""
    def words(self, root):
        """{when they come: who}, and the spots"""
        coming = arrivals.would_come(root)
        told = {}
        for code, *_, words in coming:
            told.setdefault(words, []).append(code)
        return told, coming

    def root(self, module, *sentences):
        module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row, a chest in the last one")
        for what in sentences:
            module.call("make_encounter", area="Keep", what=what)
        return load_gff(module.files()["keep.git"])[0]

    def test_all_at_once(self):
        with paper.opened(world()) as module:
            root = self.root(module, "an ambush in the second chamber: four goblins, two wolves from both sides")
            told, coming = self.words(root)
            self.assertEqual(told, {"Ambush 1, at once": ["t_goblin"] * 4 + ["t_wolf"] * 2})
            self.assertEqual(len({(x, y) for _, x, y, *_ in coming}), 6)
            begins = yardstick.spot(root["Encounter List"][0])
            for _, x, y, _, turn, _ in coming:  # each looks to where the players walk in, as it is written, see from_north
                self.assertGreater((begins[0] - x) * -math.sin(math.radians(turn)) + (begins[1] - y) * math.cos(math.radians(turn)), 0)

    def test_one_after_the_other(self):
        with paper.opened(world()) as module:
            root = self.root(module, "an ambush in the second chamber: three zombies, 20 seconds later two skeletons, and when all are dead a troll, only at night",
                             "another ambush in the last chamber: when somebody opens the chest, two wolves come", "another ambush at the way in: a wolf every ten seconds, never more than three")
            told, coming = self.words(root)
            self.assertEqual(told, {"Ambush 1, at once, only at night": ["t_zombie"] * 3, "Ambush 1, 20 seconds later": ["t_skeleton"] * 2, "Ambush 1, when all before them are dead": ["t_troll"], "Ambush 2, when somebody uses or opens the plc_chest1": ["t_wolf"] * 2,
                                    "Ambush 3, at once and every 10 seconds": ["t_wolf"]})
            marks = {(round(float(one["XPosition"]), 2), round(float(one["YPosition"]), 2)): one for one in root["WaypointList"]}
            for code, x, y, _, turn, _ in coming:
                near, mark = min((math.dist((x, y), at), at) for at in marks)
                self.assertLess(near, 6 * arrivals.BEFORE, code)
                if near < 0.1:  # they look as the waypoint does
                    self.assertAlmostEqual(-math.sin(math.radians(turn)), float(marks[mark]["XOrientation"]), 2)
                    self.assertAlmostEqual(math.cos(math.radians(turn)), float(marks[mark]["YOrientation"]), 2)
            self.assertEqual(len({(round(x, 1), round(y, 1)) for _, x, y, *_ in coming}), len(coming))  # nobody stands in somebody else

    def test_encounters_made_in_the_toolset(self):
        """The game draws by lot who of the list comes, and how many: each of them is shown once, and the words say so"""
        spots = lambda *some: gff.List([gff.Struct(2, X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0), Orientation=gff.Float(turn)) for x, y, turn in some])
        who = lambda *codes: gff.List([gff.Struct(0, ResRef=gff.ResRef(code), Appearance=gff.Int(1), CR=gff.Float(1), SingleSpawn=gff.Byte(0)) for code in codes])
        own = lambda **more: gff.Struct(7, LocalizedName=whole.words("Goblins"), Tag=gff.CExoString("GOBS"), XPosition=gff.Float(5), YPosition=gff.Float(5), ZPosition=gff.Float(0), MaxCreatures=gff.Int(4), **more)
        come = lambda one: arrivals.would_come(gff.Struct(nothing, **{"Encounter List": gff.List([one])}))
        words = "Goblins, up to 4, such as"
        self.assertEqual(come(own(CreatureList=who("NW_Goblina", "nw_wolf"), SpawnPointList=spots((1, 1, math.pi / 2)))), [("nw_goblina", 1, 1, 0, 90, words), ("nw_wolf", 1 - arrivals.BEFORE, 1, 0, 90, words)])
        self.assertEqual([one[0] for one in come(own(CreatureList=who("nw_wolf"), SpawnPointList=spots((1, 1, 0), (2, 1, 0), (3, 1, 0))))], ["nw_wolf"] * 3)
        self.assertEqual(come(own(CreatureList=who("nw_wolf"))), [("nw_wolf", 5, 5, 0, 0, "Goblins, up to 4, from somewhere out of sight, such as")])  # without a spawn point the game looks for one itself
        self.assertEqual(come(own(SpawnPointList=spots((1, 1, 0)))), [])
        off, on = own(CreatureList=who("nw_wolf"), SpawnPointList=spots((1, 1, 0)), Active=gff.Byte(0)), own(CreatureList=who("nw_troll"), SpawnPointList=spots((9, 9, 0)), Active=gff.Byte(1))
        self.assertEqual([(one[0], one[-1]) for one in arrivals.would_come(gff.Struct(nothing, **{"Encounter List": gff.List([off, on])}))], [("nw_troll", words), ("nw_wolf", "Goblins, up to 4, switched off so far, such as")])
        self.assertEqual(arrivals.would_come(gff.Struct(nothing)), [])

    def test_the_preview_shows_them(self):
        with paper.opened(bodies(), looks_first=True) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="three chambers in a row, a chest in the last one")
            module.call("make_encounter", area="Keep", what="an ambush in the second chamber: four goblins")
            scene = module.on_page()[-1]
            self.assertEqual([words for *_, words in scene["tags"]], ["Ambush 1, at once: 4 × Goblin"])
            self.assertIn(["Pale: not there yet", "Ambush 1, at once: 4 × Goblin"], scene["facts"])
            self.assertEqual([(thing["is"], thing["comes"]) for thing in scene["things"] if thing.get("comes")], [(["coming", "t_goblin", ""], "Ambush 1, at once")] * 4)
            self.assertFalse(scene.get("notes"))


class Wished(unittest.TestCase):
    """What a wish says of an ambush is heard as a whole, and seen in the files"""
    def heard(self, wish):
        return [(one.words, one.many) for one in demands.heard(wish) if one.kind == "fight"]

    def test_an_ambush_in_a_wish(self):
        for wish, some in (("A mine with three chambers. Four goblins ambush the party in the second chamber, two goblin archers behind the rocks, and when they are dead a troll comes. A chest stands in the last one.",
                            [("Four goblins ambush the party in the second chamber, two goblin archers behind the rocks, and when they are dead a troll comes", 7)]),
                           ("a crypt where four skeletons and a ghoul ambush the party at the entrance, only at night, and an old priest", [("four skeletons and a ghoul ambush the party at the entrance, only at night", 5)]),
                           ("a road with an ambush of six bandits at the bridge, a cottage and a well", [("an ambush of six bandits at the bridge", 6)]),
                           ("a spider nest, a spider every ten seconds until the nest is destroyed, never more than five", [("a spider every ten seconds until the nest is destroyed, never more than five", 1)]),
                           ("a tavern with five guests, but no ambushes please", [("no ambushes", 0)]), ('a guard who says "Beware of the ambush!"', []), ("waves of the sea and a lighthouse", [])):
            self.assertEqual(self.heard(wish), some, wish)
        self.assertEqual([one.words for one in demands.heard("a crypt where four skeletons ambush the party, and an old priest") if one.kind == "person"], ["an old priest"])  # none of them has to stand there

    def test_who_only_speaks_of_an_ambush_asks_for_none(self):
        """The merchant was gone, and in his place an ambush of one merchant lay on the road"""
        for wish in ("a wounded merchant who was ambushed on the road", "a trader whose caravan was waylaid by ogres", "a ranger who hunts the goblins that ambush travellers", "a guard who warns of ambushes in the forest", "a survivor of an ambush", "a scout afraid of an ambush",
                     "a dead adventurer, killed in an ambush", "a farmer who wants revenge for the ambush", "the site of an old ambush: a broken cart, two skeletons and arrows", "a map of the ambush on the table", "a good place for an ambush", "an old soldier who survived three waves of orcs",
                     "a bard who sings of the encounter with the dragon", "a chance encounter with a merchant", "a dragon and her spawn", "a quest: find out who ambushed the caravan", "the innkeeper says that bandits ambush travellers near the mill",
                     "a sign that says: beware of goblins who ambush travellers", "a farmer who won't sleep until the wolves are gone", "the players spawn in the last room", "a spawn point for the party at the gate", "a dragon who spawns wyrmlings"):
            self.assertEqual(self.heard(wish), [], wish)
        for wish, words, many in (("a camp of bandits who ambush travellers on the road", "bandits who ambush travellers on the road", 1), ("two guards at the gate and four goblins ambush the party", "four goblins ambush the party", 4), ("a road where merchants are ambushed by two wolves", "merchants are ambushed by two wolves", 2),
                                  ("a good spot for an ambush by six orcs", "an ambush by six orcs", 6), ("I want to be ambushed by three wolves", "I want to be ambushed by three wolves", 3), ("the players spawn in the hall, four goblins ambush them there", "four goblins ambush them there", 4),
                                  ("In the second chamber, four goblins ambush the party, and a chest", "In the second chamber, four goblins ambush the party", 4), ("wolves that hunt the party ambush it at the ford", "wolves that hunt the party ambush it at the ford", 1)):
            self.assertEqual(self.heard(wish), [(words, many)], wish)
        one = next(one for one in demands.heard("Old Grim: a bandit chief in black leather who ambushes travellers") if one.kind == "fight")
        self.assertEqual((one.words, one.about, one.how), ("who ambushes travellers", "a bandit chief in black leather", 'make_encounter(area="AREA", what="the bandit chief in black leather ambushes travellers")'))

    def test_what_wakes_when_somebody_takes_or_opens_something(self):
        """Nobody said ambush. Who "they" are, and how many, stands in the sentence before"""
        for wish, many, call in (("A temple with an altar and four statues of knights. They come to life when somebody touches the altar.", 4, "four statues of knights come to life when somebody touches the altar"),
                                 ("A gallery with two suits of armor and a sword on a pedestal. The suits of armor come to life when somebody takes the sword.", 2, "the two suits of armor come to life when somebody takes the sword"),
                                 ("A hall with a stone dragon and a chest. The stone dragon wakes when somebody opens the chest.", 1, "The stone dragon wakes when somebody opens the chest"),
                                 ("A crypt. A ghost wakes when somebody takes the crown.", 1, "A ghost wakes when somebody takes the crown")):
            with self.subTest(wish):
                fights = [one for one in demands.heard(wish) if one.kind == "fight"]
                self.assertEqual([(one.many, one.how) for one in fights], [(many, f'make_encounter(area="AREA", what="{call}")')])
        crown = next(one for one in demands.heard("A crypt. A ghost wakes when somebody takes the crown.") if one.words == "crown")
        self.assertIn('make_thing(what="a crown on a pedestal"', crown.how)  # without it there is nothing to take
        self.assertEqual([one for one in demands.heard("A bedroom with a bed. A child wakes when somebody opens the door.") if one.kind == "fight"], [])

    def test_which_room_is_meant(self):
        for before, words, full in (("a mine with three chambers, ", "four goblins ambush the party in the second one", "four goblins ambush the party in the second chamber"), ("a chest in the last chamber, ", "two wolves ambush the party there", "two wolves ambush the party in the last chamber"),
                                    ("three rooms. Second room: a bed, ", "two wolves ambush the party", "in the second room, two wolves ambush the party"), ("Room 3: ", "two wolves ambush the party at the door", "two wolves ambush the party at the door in room 3"),
                                    ("Bridge: ", "two wolves ambush the party", "at the bridge, two wolves ambush the party"), ("a bridge over the river, ", "four bandits ambush the party there", "four bandits ambush the party at the bridge"), ("", "Last chamber: two wolves", "in the last chamber, two wolves"),
                                    ("a long table, an iron chest, ", "two ghouls ambush whoever opens it", "two ghouls ambush whoever opens the chest"), ("a lever, ", "two ghouls come when somebody pulls it", "two ghouls come when somebody pulls the lever"),
                                    ("", "Ambush at the bridge: four goblins", "Ambush at the bridge: four goblins"), ("", "Ambush in room 3: two wolves", "Ambush in room 3: two wolves"), ("", "The old kitchen: two rats", "in the old kitchen, two rats"), ("a well, ", "there are two wolves in the first room", "there are two wolves in the first room")):
            self.assertEqual(expected.in_full(words, before), full)

    def test_whoever_lies_in_wait_is_nobody_who_is_missing(self):
        """review_area asked for four goblins more, for nobody of an ambush stands there"""
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="Keep", rooms="two chambers")
            said = module.call("review_area", area="Keep", wish="Two chambers and an old king. Four goblins ambush the party in the second chamber, two wolves from both sides.")[0]
            self.assertRegex(said, r"IMPORTANT: the wish names king, and nobody in keep is called so")
            self.assertIn("make_encounter(area=\"keep\", what=\"Four goblins ambush the party in the second chamber, two wolves from both sides\")", said)

    def test_whether_they_lie_in_wait(self):
        """Never without the area, and never because of others who are there"""
        ambush = gff.Struct(7, Tag=gff.CExoString("AU_AMBUSH_1"), XPosition=gff.Float(5.0), YPosition=gff.Float(5.0))
        waves.with_variables(ambush, {"AU_SAID": "an ambush at the bridge: four bandits | add two wolves", "AU_MADE": 1})
        area = lambda *some: {"a.git": base.as_gff(gff.Struct(nothing, **{"Encounter List": gff.List([*some])}), b"GIT ")}
        see = lambda words, files: expected.checks(next(one for one in demands.heard(words) if one.kind == "fight"), files, ["a"])
        self.assertEqual(see("four bandits ambush the party", {})[0], demands.MISSING)
        self.assertEqual(see("four bandits ambush the party", area())[0], demands.MISSING)
        self.assertEqual(see("four bandits ambush the party", area(ambush)), (demands.THERE, ""))
        self.assertEqual(see("two wolves ambush the party", area(ambush)), (demands.THERE, ""))
        self.assertRegex(see("a dragon ambushes the party", area(ambush))[1], "others lie in wait there, but no dragon")
        self.assertEqual(see("no ambushes", area(ambush)), (demands.WRONG, "1 still there"))
        self.assertEqual(see("no ambushes", area()), (demands.THERE, ""))


class Kept(unittest.TestCase):
    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("encounters"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, which docs/SPEED.md has: trips.py write"""
        self.assertEqual(trips.too_many("encounters"), [])


if __name__ == "__main__":
    unittest.main()
