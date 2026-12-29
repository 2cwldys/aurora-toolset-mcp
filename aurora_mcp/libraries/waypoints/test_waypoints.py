"""Tests of patrols, posts and notes on the map. Areas, people and scripts are made up: neither the game nor the toolset is needed"""
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import aurora_mcp
import creatures
import demands
import paper
import scenes
import shelf
import switcher
import test_smallgame
import tilesense
import ways
import whole
from module_check import load_gff, packed

shelf.load()
import mapnotes  # noqa: E402  the shelf knows where it stands
import noted  # noqa: E402
import patrols  # noqa: E402

USUAL, WALKING = "nw_c2_default9", {"nw_c2_default9.nss": b"void main() { WalkWayPoints(); }"}
PACES = b"2DA V2.0\r\n\r\n   Label Name 2DAName WALKRATE RUNRATE\r\n0 PC_Movement **** PLAYER 2.00 4.00\r\n1 Immobile **** NOMOVE 0.00 0.00\r\n2 Very_Slow **** VSLOW 0.75 1.50\r\n3 Slow **** SLOW 1.25 2.50\r\n4 Normal **** NORM 1.75 3.50\r\n"


def somebody(tag, x=5.0, y=5.0, name="", spawn=USUAL, rate=4, own=(), **scripts):
    own = gff.List([gff.Struct(0, Name=gff.CExoString(key), Type=gff.Dword(1), Value=gff.Int(value)) for key, value in dict(own).items()])
    return gff.Struct(4, Tag=gff.CExoString(tag), FirstName=creatures.text(name or tag.title()), TemplateResRef=gff.ResRef("x"), Appearance_Type=gff.Word(6), WalkRate=gff.Int(rate), Race=gff.Byte(6), XPosition=gff.Float(x),
                      YPosition=gff.Float(y), ZPosition=gff.Float(0), ScriptSpawn=gff.ResRef(spawn), VarTable=own, ClassList=gff.List([]), **{name: gff.ResRef(script) for name, script in scripts.items()})


def point(tag, x=5.0, y=5.0, own=(), **more):
    own = gff.List([gff.Struct(0, Name=gff.CExoString(key), Type=gff.Dword(1), Value=gff.Int(value)) for key, value in dict(own).items()])
    return gff.Struct(5, Tag=gff.CExoString(tag), XPosition=gff.Float(x), YPosition=gff.Float(y), ZPosition=gff.Float(0), XOrientation=gff.Float(1.0), YOrientation=gff.Float(0.0), VarTable=own, **more)


def door(tag, to="", x=0.0, y=0.0):
    return gff.Struct(8, Tag=gff.CExoString(tag), LinkedTo=gff.CExoString(to), LinkedToFlags=gff.Byte(2 if to else 0), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0), Bearing=gff.Float(0))


def module(**areas):
    """{file: bytes} of a module with these areas: what is in each, people, waypoints and doors"""
    out = {**WALKING, "creaturespeed.2da": PACES}
    for name, those in areas.items():
        root = gff.Struct(0xFFFFFFFF)
        for number, part in {4: "Creature List", 5: "WaypointList", 8: "Door List", 1: "TriggerList"}.items():
            root[part] = gff.List([one for one in those if one.struct_id == number])
        out[f"{name}.git"] = packed(root, b"GIT ")
    return out


class Rules(unittest.TestCase):
    """Who goes where, as the game's own script looks it up"""
    def of(self, *those, area="hall", **others):
        self.files = module(hall=those, **others)
        self.walkers = patrols.Walkers(self.files, grounds=False)
        return self.walkers.rounds(area)

    def faults(self, *those, **others):
        self.of(*those, **others)
        return patrols.faults(self.walkers, "hall")

    def test_there_and_back_from_the_nearest_one(self):
        one, = self.of(somebody("GUARD", 18, 5), point("WP_GUARD_01", 4, 5), point("WP_GUARD_03", 25, 5), point("WP_GUARD_02", 15, 5))
        self.assertEqual(([way.tag for way in one.stations], one.lost, one.night, one.one_spot), (["WP_GUARD_01", "WP_GUARD_02", "WP_GUARD_03"], (), False, False))
        self.assertEqual(patrols.told(one, self.walkers), "Guard walks from WP_GUARD_01 to 03 and back, and begins at 02, the nearest")
        self.assertEqual(patrols.faults(self.walkers, "hall"), [])

    def test_one_spot_to_stand_at(self):
        """A post is taken if there are no stations. Which way it points counts only with a variable of its own, for the game turns nobody else"""
        for own, looks in ((), "where the last step led"), ({patrols.TURNS: 1}, "the way it points"):
            one, = self.of(somebody("GUARD"), point("POST_GUARD", own=own))
            self.assertEqual(patrols.told(one, self.walkers), f"Guard stands at POST_GUARD and looks {looks}")
        one, = self.of(somebody("GUARD"), point("WP_GUARD_01"))
        self.assertEqual(patrols.told(one, self.walkers), "Guard goes to WP_GUARD_01 and stays there")
        said, = self.faults(somebody("GUARD"), point("POST_GUARD"), point("WP_GUARD_01"))
        self.assertEqual(said, (patrols.MAYBE, "Guard: POST_GUARD is never used, for the game takes WP_GUARD_01 first."))

    def test_stations_that_are_never_found(self):
        """It counts up from 01 with two digits, and what is behind a gap it never looks for. Each is told with the call that puts it right"""
        for tags, found, why, right in (
                (("WP_GUARD_01", "WP_GUARD_02", "WP_GUARD_04", "WP_GUARD_05"), 2, r"WP_GUARD_04 and 05 are never found: there is no WP_GUARD_03, and the game counts up only until one is missing. The walk ends at WP_GUARD_02",
                 "set_properties('hall > WP_GUARD_04', {'Tag': 'WP_GUARD_03'}), then WP_GUARD_05 becomes WP_GUARD_04"),
                (("WP_GUARD_1", "WP_GUARD_2"), 0, "WP_GUARD_1 and WP_GUARD_2 are never found: the game looks for WP_GUARD_01, with two digits. So it doesn't walk", "set_properties('hall > WP_GUARD_1', {'Tag': 'WP_GUARD_01'}), then WP_GUARD_2 becomes WP_GUARD_02"),
                (("WP_GUARD_02",), 0, "WP_GUARD_02 is never found: there is no WP_GUARD_01, and the game begins with that one. So it doesn't walk", "set_properties('hall > WP_GUARD_02', {'Tag': 'WP_GUARD_01'})"),
                (("WP_GUARD_01", "WP_GUARD_03"), 1, "WP_GUARD_03 is never found: there is no WP_GUARD_02.*So it stays at WP_GUARD_01", "set_properties('hall > WP_GUARD_03', {'Tag': 'WP_GUARD_02'})"),
                (("POST_GUARD", "WP_GUARD_02"), 0, "So it stands at POST_GUARD", "{'Tag': 'WP_GUARD_01'}")):
            with self.subTest(tags):
                (weight, said), *more = self.faults(somebody("GUARD"), *(point(tag, n, 5) for n, tag in enumerate(tags, 1)))
                self.assertEqual((weight, more), (patrols.MUST, []))
                self.assertRegex(said, why)
                self.assertIn(right, said)
                self.assertEqual(next(len(one.stations) for one in self.walkers.rounds("hall") if one.kind == "WP"), found)

    def test_of_two_with_one_tag_the_nearest_counts(self):
        near, far = point("WP_GUARD_01", 6, 5), point("WP_GUARD_01", 28, 5)
        (weight, said), = self.faults(somebody("GUARD"), far, near, point("WP_GUARD_02", 9, 5))
        self.assertEqual((weight, said), (patrols.MAYBE, "Guard: WP_GUARD_01 is there more than once. The game takes the one that is nearest when it first looks, and never the others."))
        self.assertEqual(self.walkers.rounds("hall")[0].stations[0].x, 6)

    def test_who_has_no_walk_of_that_name(self):
        for tag, others, weight, said in (("Guard", {}, patrols.MUST, "Guard has the tag Guard, and it is likely that large and small letters count"), ("COOK", {}, patrols.MAYBE, "That is fine if a script makes somebody with it"),
                                          ("COOK", {"cellar": [somebody("GUARD")]}, patrols.ASKS, "Guard in cellar has it, and the game looks only in the area where somebody is")):
            with self.subTest(tag, others=bool(others)):
                (got, what), = self.faults(somebody(tag), point("WP_GUARD_01"), point("WP_GUARD_02"), **others)
                self.assertEqual(got, weight)
                self.assertIn("WP_GUARD_01 and 02: nobody here has the tag GUARD. ", what)
                self.assertIn(said, what)

    def test_who_comes_later_and_where_doors_lead_is_no_fault(self):
        """The blueprint of somebody whom an encounter brings has the tag, and WP_INN_01 can be where one arrives"""
        self.assertEqual(self.faults(point("WP_INN_01"), cellar=[door("OUT", "WP_INN_01")]), [])
        self.of(point("WP_GOBLIN_01"))
        self.files["goblin.utc"] = packed(gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("GOBLIN")), b"UTC ")
        self.assertEqual(patrols.faults(patrols.Walkers(self.files, grounds=False), "hall"), [])

    def test_through_several_areas_with_the_variable(self):
        """Without it the walk ends where the area does"""
        those = {"hall": [somebody("GUARD"), point("WP_GUARD_01"), point("WP_GUARD_03")], "cellar": [point("WP_GUARD_02")]}
        files = module(**those)
        self.assertEqual([way.tag for way in patrols.Walkers(files, grounds=False).rounds("hall")[0].stations], ["WP_GUARD_01"])
        files["module.ifo"] = packed(gff.Struct(0xFFFFFFFF, VarTable=gff.List([gff.Struct(0, Name=gff.CExoString(patrols.CROSSES), Type=gff.Dword(1), Value=gff.Int(1))])), b"IFO ")
        one, = patrols.Walkers(files, grounds=False).rounds("hall")
        self.assertEqual(([(way.area, way.tag) for way in one.stations], one.lost), ([("hall", "WP_GUARD_01"), ("cellar", "WP_GUARD_02"), ("hall", "WP_GUARD_03")], ()))

    def test_settings_of_the_module_that_cannot_be_read(self):
        """As while the toolset writes them. The ways inside the area are told all the same, and nothing stops the picture that asked for them"""
        files = module(hall=[somebody("GUARD"), point("WP_GUARD_01"), point("WP_GUARD_02", 25)]) | {"module.ifo": b""}
        one, = patrols.Walkers(files, grounds=False).rounds("hall")
        self.assertEqual(([way.tag for way in one.stations], one.lost), (["WP_GUARD_01", "WP_GUARD_02"], ()))
        self.assertEqual(patrols.faults(patrols.Walkers(files, grounds=False), "hall"), [])

    # ---- does it walk? --------------------------------------------------------------------------------------------------
    def test_a_script_has_to_begin_the_walk(self):
        """None of the game's people walks because there are waypoints: their OnSpawn begins it, or another of their scripts later"""
        own = {"idle.nss": b"void main() { }", "mine.nss": b"#include \"steps\"\nvoid main() { go(); }", "steps.nss": b"void go() { WalkWayPoints(); }", "calls.nss": b"void main() { ExecuteScript(\"nw_c2_default9\", OBJECT_SELF); }",
               "named.nss": b"void main() { ExecuteScript(GetLocalString(OBJECT_SELF, \"S\"), OBJECT_SELF); }", "talked.nss": b"// WalkWayPoints();\nvoid main() { }"}
        for spawn, more, how, weight, said in ((USUAL, {}, "spawn", None, ""), ("mine", {}, "spawn", None, ""), ("calls", {}, "spawn", None, ""), ("idle", {}, "never", patrols.MUST, "nothing lets it walk: OnSpawn is idle, and none of its scripts calls WalkWayPoints()"),
                                               ("talked", {}, "never", patrols.MUST, "let talked call WalkWayPoints()"), ("", {}, "never", patrols.MUST, "OnSpawn has no script"), ("idle", {"ScriptHeartbeat": USUAL}, "later", patrols.MAYBE, "only once something happens near it"),
                                               ("gone", {}, "?", patrols.MAYBE, "can't be told"), ("named", {}, "?", patrols.MAYBE, "can't be told"), ("gone", {"ScriptHeartbeat": USUAL}, "?", patrols.MAYBE, "can't be told")):
            with self.subTest(spawn, more=more):
                self.of(somebody("GUARD", spawn=spawn, **more), point("WP_GUARD_01"), point("WP_GUARD_02"))
                walkers = patrols.Walkers(self.files | own, grounds=False)
                with mock.patch.object(patrols.terrain, "found_file", side_effect=ValueError):  # the game has none of that name
                    self.assertEqual(walkers.starts(walkers.rounds("hall")[0].who), how)
                    got = patrols.faults(walkers, "hall")
                self.assertEqual([one for one, _ in got], [weight] if weight is not None else [])
                self.assertTrue(not got or said in got[0][1], got)

    def test_stations_for_the_night_need_the_flag(self):
        """WN_ and NIGHT_ are looked for only if somebody has the flag, or their OnSpawn sets it"""
        night = [point("WP_GUARD_01"), point("WP_GUARD_02"), point("WN_GUARD_01", 8), point("WN_GUARD_02", 9)]
        (weight, said), = self.faults(somebody("GUARD"), *night)
        self.assertEqual(weight, patrols.MUST)
        self.assertIn("WN_GUARD_01 and 02 are never used: the game looks for them only if the variable NW_GENERIC_MASTER of Guard has the flag 4194304", said)
        self.assertEqual(self.faults(somebody("GUARD", own={"NW_GENERIC_MASTER": patrols.NIGHT | 16}), *night), [])
        self.assertIn("Guard walks from WN_GUARD_01 to 02 by night and back", [patrols.told(one, self.walkers) for one in self.walkers.rounds("hall")][1])
        self.files["watch.nss"] = b"void main() { SetSpawnInCondition(NW_FLAG_DAY_NIGHT_POSTING); WalkWayPoints(); }"
        self.of(somebody("GUARD", spawn="watch"), *night)
        self.assertEqual(patrols.faults(patrols.Walkers(self.files | {"watch.nss": b"void main() { SetSpawnInCondition(NW_FLAG_DAY_NIGHT_POSTING); WalkWayPoints(); }"}, grounds=False), "hall"), [])

    def test_a_statue_walks_nowhere(self):
        (weight, said), = self.faults(somebody("GUARD", rate=1), point("WP_GUARD_01"), point("WP_GUARD_02"))
        self.assertEqual((weight, said), (patrols.MUST, "Guard: it can't move at all: its Movement Rate is the one of a statue."))

    # ---- for whoever plays in our own toolset ------------------------------------------------------------------------------
    def test_who_walks_about_while_somebody_plays(self):
        """ways.WALKERS, for toolset/page/rounds.js: only those whom something lets walk, by day and by night"""
        self.assertIn(patrols.strolls, [*ways.WALKERS])
        ways_, night = [point("WP_GUARD_02", 15), point("WP_GUARD_01", 4, own={patrols.TURNS: 1})], [point("WN_GUARD_01", 8)]
        of = lambda *those: ways.strolling(module(hall=those), "hall", ())
        day = [[4.0, 5.0, -90.0], [15.0, 5.0, None]]  # east is a quarter turn with the clock from north
        self.assertEqual(of(somebody("COOK"), somebody("GUARD"), *ways_), {"creature/1": {"day": day, "night": day, "pace": 1.75}})
        self.assertEqual(of(somebody("GUARD", own={"NW_GENERIC_MASTER": patrols.NIGHT}), *ways_, *night)["creature/0"]["night"], [[8.0, 5.0, None]])
        self.assertEqual(of(somebody("GUARD"), *ways_, *night)["creature/0"]["night"], day, "without the flag nobody looks for them")
        self.assertEqual(of(somebody("GUARD"), point("POST_GUARD", 12))["creature/0"]["day"], [[12.0, 5.0, None]])
        for what, those in {"nothing lets them walk": (somebody("GUARD", spawn="nothing"), *ways_), "a statue": (somebody("GUARD", rate=1), *ways_), "no way for them": (somebody("GUARD"), point("WP_COOK_01"))}.items():
            with self.subTest(what):
                self.assertEqual(of(*those), {})

    # ---- what somebody asks ----------------------------------------------------------------------------------------------
    def test_why_somebody_does_not_walk(self):
        ask = lambda words, *whom: patrols.asked(self.walkers, "hall", words, whom)
        guard, cook = somebody("GUARD"), somebody("COOK")
        self.of(guard, cook, point("WP_GUARD_01"), point("WP_GUARD_02"))
        self.assertEqual(ask("why doesn't the guard walk?", guard), ["Guard walks from WP_GUARD_01 to 02 and back. Nothing in the files is in its way. In the game nobody walks who sees an enemy, fights or talks"])
        self.assertEqual(ask("a hall with a guard who patrols", guard), ["Guard walks from WP_GUARD_01 to 02 and back"])
        self.assertEqual(ask("who patrols where"), ["Guard walks from WP_GUARD_01 to 02 and back"])
        self.assertRegex(ask("the cook never moves", cook)[0], r"Cook has no station here: no waypoint has the tag WP_COOK_01 or POST_COOK, .*make_person\(who=\"the cook patrols from \.\.\. to \.\.\.\", area='hall'\)")
        self.of(guard, point("WP_GUARD_01"), point("WP_GUARD_02"), point("WP_GUARD_04"))
        self.assertEqual(ask("why does the guard stand still?", guard), ["Guard walks from WP_GUARD_01 to 02 and back"])  # what is wrong stands below

    def test_what_is_open_in_the_module(self):
        """shelf.LOOSE: a line for all of them, and only for what must be put right"""
        self.assertIn(patrols.loose, [*shelf.LOOSE])
        good, bad = [somebody("GUARD"), point("WP_GUARD_01"), point("WP_GUARD_02")], [somebody("GUARD"), point("WP_GUARD_01"), point("WP_GUARD_03")]
        self.assertEqual(patrols.loose(module(hall=good, cellar=[point("WP_COOK_01")])), [])
        self.assertEqual(patrols.loose(module(hall=good, cellar=bad)), ["people who don't walk as their waypoints say, and review_area tells why: Guard in cellar"])


class Floor:
    """30 x 30 m of floor. wall: where nobody can be"""
    width = height = 3

    def __init__(self, wall=lambda x, y: False):
        self.wall = wall

    def stands(self, x, y):
        return 0 < x < 30 and 0 < y < 30 and not self.wall(x, y)

    def up(self, x, y, free=False):
        return 0.5


class Drawn(unittest.TestCase):
    """What the page gets for the ways of an area"""
    def drawn(self, *those, wall=lambda x, y: False):
        walkers = patrols.Walkers(module(hall=those))
        walkers.ground = lambda area: Floor(wall)
        return [patrols.drawn(walkers, one) for one in walkers.rounds("hall")], patrols.faults(walkers, "hall")

    def test_ways_stations_and_what_is_never_found(self):
        (one,), _ = self.drawn(somebody("GUARD"), point("WP_GUARD_01", 5, 5), point("WP_GUARD_02", 25, 5), point("WP_GUARD_04", 25, 25), wall=lambda x, y: 14 < x < 16 and y < 20)
        self.assertEqual([stop[3] for stop in one["stops"]], ["Guard 1", "2"])
        self.assertEqual((one["who"], one["night"], one["gaps"], [lost[3] for lost in one["lost"]]), ("Guard", False, [], ["WP_GUARD_04: never found"]))
        way, = one["ways"]
        self.assertGreater(max(y for _, y, _ in way), 19)  # around the wall
        self.assertTrue(all(abs(a[0] - b[0]) < 1.5 and z == 0.5 for a, b in zip(way, way[1:]) for z in (a[2], b[2])))  # close enough to follow the ground
        self.assertRegex(one["said"], r"^walks from WP_GUARD_01 to 02 and back, 3\d m each way, about \d+ seconds")

    def test_where_no_way_leads(self):
        (one,), said = self.drawn(somebody("GUARD"), point("WP_GUARD_01", 5, 5), point("WP_GUARD_02", 25, 5), wall=lambda x, y: 14 < x < 16)
        self.assertEqual((one["ways"], len(one["gaps"])), ([], 1))
        self.assertEqual(said, [(patrols.ASKS, "Guard: no way leads on foot from WP_GUARD_01 to 02 at (25, 5) m. Likely it stops there for a moment and goes on to the next one.")])

    def test_a_post_shows_where_somebody_looks(self):
        (one,), _ = self.drawn(somebody("GUARD"), point("POST_GUARD", own={patrols.TURNS: 1}))
        self.assertEqual(one["stops"], [[5.0, 5.0, 0.5, "Guard's post", -90]])
        (one,), _ = self.drawn(somebody("GUARD"), point("POST_GUARD"))
        self.assertEqual(one["stops"], [[5.0, 5.0, 0.5, "Guard's post"]])

    def test_the_camera_goes_near(self):
        are = {"Width": 12, "Height": 10}
        got = scenes.lined([{"stops": [[60, 50, 0, "1"], [62, 50, 0, "2"]], "lost": [], "ways": [], "gaps": []}], are)
        self.assertEqual(got["size"], [[41.0, 30.0, 0], [81.0, 70.0, 6.0]])  # not so near that nobody knows where it is
        got = scenes.lined([{"stops": [[5, 5, 0, "1"]], "lost": [], "ways": [[[5, 5, 0], [110, 95, 0]]], "gaps": []}], are)
        self.assertEqual(got["size"], [[0.0, 0.0, 0], [120.0, 100.0, 6.0]])
        self.assertEqual(scenes.lined([], are), {})


class Notes(unittest.TestCase):
    """Words for a note on the map"""
    def test_which_sentences_are_about_one(self):
        for said, is_one in (('a map note "The Gilded Oak" at the door of the inn', True), ("a hidden map pin for the cave", True), ("a note on the map that says Mill", True), ("mark the map: Old Mill", False), ('a note "The map is false"', False),
                             ("a map on the wall", False), ("a table with maps", False), ("a marker on the map: Old Mill", True)):
            self.assertEqual(mapnotes.claims("", said, {}), is_one, said)

    def test_what_it_says_is_what_the_user_wrote(self):
        """Letter for letter, also where the words mean something elsewhere: a room, a door, an inn"""
        for said, words, hidden, own in (('a map note "Stairs to the last chamber, letter for letter"', "Stairs to the last chamber, letter for letter", False, True), ("a map note 'The Gilded Oak'", "The Gilded Oak", False, True),
                                         ("a map note that says Old mill at the river", "Old mill at the river", False, True), ("a map pin: Harbor", "Harbor", False, True), ('a hidden map note "Secret vault"', "Secret vault", True, True),
                                         ('a map note "Vault" that is hidden until the king has spoken', "Vault", True, True), ('a map note "The hidden inn"', "The hidden inn", False, True), ("a map note for the old mill", "Old mill", False, False)):
            self.assertEqual(mapnotes.read("", said), (words, hidden, own), said)
        self.assertEqual(mapnotes.read("Town square", "a map note"), ("Town square", False, True))
        for said, why in (("a map note", "What shall the map note say"), ("a map note that says Mill, and one at the gate that says Town", "One map note says one thing"), ('a map note "One" and "Two"', "a line of its own, a map note \"One\"; a map note \"Two\"")):
            with self.assertRaisesRegex(ValueError, why):
                mapnotes.read("", said)

    def test_its_tag_and_file(self):
        self.assertEqual(mapnotes.tag_for("The Gilded Oak", ()), "NOTE_THE_GILDED_OAK")
        self.assertEqual(mapnotes.tag_for("The Gilded Oak", {"NOTE_THE_GILDED_OAK"}), "NOTE_THE_GILDED_OAK_2")
        long = mapnotes.tag_for("The long way down to the drowned bell of the monks", {"NOTE_THE_LONG_WAY_DOWN_TO_THE_DR"})
        self.assertEqual((long, len(long) <= mapnotes.MOST), ("NOTE_THE_LONG_WAY_DOWN_TO_THE_2", True))
        self.assertEqual([mapnotes.code_for(said, ()) for said in ("The Gilded Oak", "Stairs to the last chamber")], ["note_gilded_oak", "note_stairs_last"])
        self.assertEqual(mapnotes.code_for("The Gilded Oak", {"note_gilded_oak"}), "note_gilded_oak2")
        self.assertEqual(mapnotes.tag_for("Ÿ", ()), "NOTE_MAP")

    def test_the_blueprint_is_the_games_own_map_note(self):
        tools = types.SimpleNamespace(own={}, packed=packed)
        _, files, (first, second) = mapnotes.made([("", 'a map note "Mill"'), ("", 'a hidden map note "Vault"')], tools)
        self.assertEqual((first.kind, first.code, first.fresh, second.code, sorted(files)), ("waypoint", "note_mill", True, "note_vault", ["note_mill.utw", "note_vault.utw"]))
        mill, vault = (load_gff(files[f"{one.code}.utw"])[0] for one in (first, second))
        self.assertEqual([(int(one["HasMapNote"]), int(one["MapNoteEnabled"]), int(one["PaletteID"]), mapnotes.note_of(one)) for one in (mill, vault)], [(1, 1, 5, ("Mill", True)), (1, 0, 5, ("Vault", False))])
        self.assertNotIn("SetMapPinEnabled", first.told)
        self.assertIn('SetMapPinEnabled(GetWaypointByTag("NOTE_VAULT"), TRUE);', second.told)
        _, more, (again, other) = mapnotes.made([("", 'a map note "Mill"'), ("", 'a map note "Mill at the river"')], types.SimpleNamespace(own=files, packed=packed))
        self.assertEqual((again.code, again.fresh, other.code), ("note_mill", False, "note_mill_river"))  # the same words are the same note
        of = lambda sentence: mapnotes.made([("", sentence)], tools)[2][0].told
        self.assertIn("not used: 'in the chamber'. If that is where it shall lie, nothing there is called so, or several are", of('a map note "Mill" in the chamber that is hidden at first'))
        self.assertEqual([("not used" in of(sentence)) for sentence in ('a map note "Mill".', 'a hidden map note that says "Mill"', 'a map note called "Mill", hidden until the king has spoken', "a map note that says Mill", 'put a small map note "Mill"')], [False] * 5)
        with self.assertRaisesRegex(ValueError, "A map note is a few words beside a pin, not 300 letters"):
            mapnotes.made([("", f'a map note "{"x" * 300}"')], tools)
        self.assertIn("longer than any in the game's own modules (53 letters)", mapnotes.made([("", f'a map note "{"x" * 60}"')], tools)[2][0].told)

    def test_ways_out_without_a_note(self):
        """Half of the notes in the game's own modules lie within seven meters of a door. For each way out without one there is a call that is ready"""
        near = point("NOTE_CELLAR", 8, 5, HasMapNote=gff.Byte(1), MapNoteEnabled=gff.Byte(0), MapNote=whole.words("Cellar"))
        files = module(hall=[near, door("DOWN", "UP", 5, 5), door("OUT", "IN", 28, 12), door("SHUT", "", 1, 1), door("ROUND", "OUT", 20, 20)], cellar=[door("UP", "DOWN")], street=[door("IN", "OUT")])
        self.assertEqual(noted.checks(demands.Demand("notes on the map at all ways out", "way"), files, ["hall"]), (demands.MISSING, "none tells that one gets to street"))
        self.assertEqual([mapnotes.exits(patrols.Walkers(files), area)[-1] for area in ("cellar", "street")][0], "No note on the map tells that one gets to hall at 0, 0: make_thing(what='a map note \"hall\"', area='cellar', x=0.0, y=0.0)")
        self.assertIn("No way leads out of yard yet", mapnotes.exits(patrols.Walkers(module(yard=[])), "yard")[0])
        self.assertEqual(mapnotes.exits(patrols.Walkers(module(hall=[near, door("DOWN", "UP", 5, 5)], cellar=[door("UP", "DOWN")])), "hall")[1:], ["Each way out has a note on the map."])
        said = mapnotes.exits(patrols.Walkers(files), "hall")
        self.assertEqual(said, ['The map notes here: "Cellar" at (8, 5) m, tag NOTE_CELLAR, hidden at first',
                                "No note on the map tells that one gets to street at 28, 12: make_thing(what='a map note \"street\"', area='hall', x=28.0, y=12.0)"])


class Sentences(unittest.TestCase):
    """Notes on the map in the middle of a wish. Other libraries heard a map for the wall in them, and the door or the inn of which they tell"""
    def test_each_is_found_and_the_rest_stays(self):
        for text, lines, rest in (
                ('a crypt with three chambers, and a map note "The old crypt" in the first chamber', ['a map note "The old crypt" in the first chamber'], "a crypt with three chambers"),
                ('a note on the map in the hall that says "The Old Guard", and one in the last chamber that says "The Vault" and is hidden at first', ['a map note "The Old Guard" in the hall', 'a hidden map note "The Vault" in the last chamber'], ""),
                ('map notes "Stairs up" and "Stairs down" in the hall, a chest', ['a map note "Stairs up" in the hall', 'a map note "Stairs down" in the hall'], "a chest"),
                ('Map notes: "Stairs, up" at the entrance, "The Tomb" in the hall. A bed.', ['a map note "Stairs, up" at the entrance', 'a map note "The Tomb" in the hall'], "A bed."),
                ("a note on the map at the door of the inn: The Gilded Oak", ['a map note "The Gilded Oak" at the door of the inn'], ""), ("a map note that says Old mill, a well", ["a map note that says Old mill"], "a well"),
                ('a map note, hidden until the king has spoken, that says "Vault", and a bed', ['a hidden map note "Vault"'], "a bed"), ("a map note for the old mill and a well", ["a map note for the old mill"], "a well"),
                ("a guard who says 'There is a note on the map', a chest", [], "a guard who says 'There is a note on the map', a chest"), ("a map on the wall", [], "a map on the wall"), ("a map note", [], "")):
            with self.subTest(text):
                self.assertEqual((noted.lines(text), demands.without(text, demands.apart(text)[0])), (lines, rest))
        one, = noted.hears('a crypt, a map note "The King\'s Rest" in the hall')
        self.assertEqual((one.words, one.kind, one.many, one.start), ('a map note "The King\'s Rest" in the hall', "way", 1, 9))
        self.assertEqual(one.how, """make_thing(what='a map note "The King\\'s Rest" in the hall', area="AREA")""")
        self.assertIn(noted.hears, [*demands.WHOLE])

    def test_whether_a_wish_has_its_notes(self):
        note = lambda said, shown: point("NOTE", HasMapNote=gff.Byte(1), MapNoteEnabled=gff.Byte(shown), MapNote=whole.words(said))
        files = module(hall=[note("Mill", 1), note("Vault", 0)], yard=[])
        for wish, area, state, why in (('a map note "Mill"', "hall", demands.THERE, ""), ('a hidden map note "Vault"', "hall", demands.THERE, ""), ('a map note "Vault"', "hall", demands.WRONG, '"Vault" is hidden at first'),
                                       ('a hidden map note "Mill"', "hall", demands.WRONG, 'players see "Mill" from the start'), ('a map note "Miller"', "hall", demands.MISSING, 'no note on the map says "Miller"'),
                                       ("some notes on the map", "hall", demands.THERE, ""), ("some notes on the map", "yard", demands.MISSING, "there is no note on the map"), ("a hall without map notes", "hall", demands.WRONG, 'one says "Mill"'),
                                       ("a hall without any map notes", "yard", demands.THERE, "")):
            with self.subTest(wish, area=area):
                one, = [one for one in demands.checked(demands.heard(wish), files, [area]) if one.kind == "way"]
                self.assertEqual((one.state, one.why), (state, why))

    def test_a_guards_post_is_there(self):
        """ "Stands at his post" was not as they said: no post is there. It is a waypoint"""
        files = module(hall=[somebody("GUARD"), point("POST_GUARD"), point("WP_COOK_01")])
        self.assertEqual([str(one["Tag"]) for _, one in demands.meant("his post", files, ["hall"])], ["POST_GUARD"])
        self.assertEqual([noted.meant_by(words, files, ["hall"]) for words in ("a signpost", "the post office", "the gate")], [[], [], []])
        one, = [one for one in demands.checked(demands.heard("a guard who stands at his post"), files, ["hall"]) if one.kind == "doing"]
        self.assertEqual(one.state, demands.THERE)


class OnPaper(unittest.TestCase):
    """The same with the real tools, in a made-up game"""
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world()))
        self.module.call("new_area", name="Old Crypt", tileset="tkeep", width=8, height=8, rooms="an entrance, a hall, a library, a bedroom")

    def git(self):
        return load_gff(self.module.files()["oldcrypt.git"])

    def patrol(self):
        """A guard with the game's own OnSpawn, who walks from the first room to the last"""
        self.module.call("make_person", who="a guard who patrols from the first room to the last", area="Old Crypt")
        root, kind = self.git()
        root["Creature List"][0]["ScriptSpawn"] = gff.ResRef(USUAL)
        self.module.take({"oldcrypt.git": packed(root, kind), **WALKING})

    def test_the_ways_are_drawn_when_somebody_asks(self):
        """scenes.LINES"""
        self.patrol()
        said = self.module.call("preview", area="Old Crypt > patrols")[0]
        self.assertRegex(said, r"Guard walks from WP_GUARD_1_01 to 02 and back, \d+ m each way")
        scene = self.module.on_page()[-1]
        self.assertEqual(([one["who"] for one in scene["lines"]], [tag[3] for tag in scene["tags"]]), (["Guard"], ["Guard 1", "2"]))
        self.assertEqual((len(scene["lines"][0]["ways"]), len(scene["lines"][0]["gaps"])), (1, 0))
        with mock.patch.object(scenes, "LINES", []), self.assertRaisesRegex(aurora_mcp.ToolError, "patrols"):  # without this library nobody knows the word
            self.module.call("preview", area="Old Crypt > patrols")

    def test_who_walks_has_the_movement_for_it_and_nobody_else(self):
        """Whoever plays sees them walk (toolset/page/rounds.js), and a hall full of people who stay where they are costs nothing for it"""
        self.patrol()
        self.module.call("make_person", who="Berta, a cook", area="Old Crypt")
        self.module.call("preview", area="Old Crypt")
        page = self.module.on_page()[-1]
        moves = {}
        for thing in page["things"]:
            if thing.get("is", ("",))[0] == "creature":
                data = (aurora_mcp.page.folder / thing["model"]).read_bytes()
                moves[thing["name"]] = {name for name in ("walk", "pause1") if f'"{name}"'.encode() in data}
        self.assertEqual(moves, {"Guard": {"walk", "pause1"}, "Berta": {"pause1"}})

    def test_an_area_where_nobody_walks(self):
        self.assertIn("Nobody in oldcrypt has a patrol or a post.", self.module.call("preview", area="Old Crypt > patrols")[0])
        self.assertIn("oldcrypt has no map note yet.", self.module.call("preview", area="Old Crypt > map notes")[0])

    def test_the_review_tells_what_is_wrong_and_answers(self):
        """tilesense.REMARKS"""
        self.patrol()
        self.assertNotIn("WP_GUARD", self.module.call("review_area", area="oldcrypt")[0])
        said = self.module.call("review_area", area="oldcrypt", wish="why doesn't the guard walk?")[0]
        self.assertRegex(said, r"^Guard walks from WP_GUARD_1_01 to 02 and back, .*Nothing in the files is in its way")  # first of all, and nobody counts the words of a question as a wish
        self.assertNotRegex(said, "demands of the user|furnish")
        self.assertIn("demands of the user", self.module.call("review_area", area="oldcrypt", wish="a crypt with a guard who patrols")[0])
        root, kind = self.git()
        next(one for one in root["WaypointList"] if str(one["Tag"]).endswith("_02"))["Tag"] = gff.CExoString("WP_GUARD_1_3")
        self.module.take({"oldcrypt.git": packed(root, kind)})
        said = self.module.call("review_area", area="oldcrypt")[0]
        self.assertIn("IMPORTANT: Guard: WP_GUARD_1_3 is never found: there is no WP_GUARD_1_02", said)
        self.assertRegex(self.module.call("preview", area="Old Crypt > patrols")[0], "IMPORTANT: Guard: WP_GUARD_1_3 is never found")
        with mock.patch.object(tilesense, "REMARKS", []):
            self.assertNotIn("WP_GUARD", self.module.call("review_area", area="oldcrypt")[0])

    def test_people_who_were_told_to_walk_do(self):
        """What the library life writes for a patrol, by day and by night, and for a post has no fault"""
        for who in ("a guard who patrols from the first room to the last", "a watchman who patrols the library by night", "two guards who stand guard at the door", "a cook who works in the bedroom by day and patrols from the first room to the last at night"):
            self.module.call("make_person", who=who, area="Old Crypt")
        files = {**self.module.files(), **WALKING}
        with mock.patch.object(patrols.Walkers, "starts", lambda self, entry: "spawn"):  # the made-up game has none of the scripts
            self.assertEqual([one for one in patrols.faults(patrols.Walkers(files), "oldcrypt") if one[0] > patrols.MAYBE], [])

    def test_a_note_lies_where_it_was_said(self):
        """The words in the quotes are the note's, and those around them say where: "the last chamber" is a room only out there"""
        said = self.module.call("make_thing", what='a map note "Stairs to the last room" in the library', area="Old Crypt")[0]
        self.assertIn('OK: a map note that says "Stairs to the last room", tag NOTE_STAIRS_TO_THE_LAST_ROOM', said)
        one, = [one for one in self.git()[0]["WaypointList"] if mapnotes.note_of(one)]
        rooms = aurora_mcp.jobs().rooms_in("oldcrypt")
        library_ = next(tiles for tiles, kind in rooms.values() if kind == "library")
        self.assertIn((int(float(one["XPosition"]) // 10), int(float(one["YPosition"]) // 10)), library_)
        self.assertEqual(mapnotes.note_of(one), ("Stairs to the last room", True))
        said = self.module.call("preview", area="Old Crypt > map notes")[0]
        self.assertIn('"Stairs to the last room" at (', said)
        self.assertEqual([tag[3] for tag in self.module.on_page()[-1]["tags"]], ["Stairs to the last room"])
        self.assertIn('The map notes here: "Stairs to the last room"', self.module.call("review_area", area="oldcrypt", wish="are there notes on the map?")[0])
        self.assertIn("'kind': 'waypoint', 'what': 'note_mill'", self.module.call("make_thing", what='a map note "Mill"')[0])

    def test_a_note_in_the_words_for_something_else(self):
        """The furniture got a map for the wall, in another room, and nobody said that the note was missing"""
        for tool, given in (("furnish", {"area": "Old Crypt", "what": 'a map note "Books" in the library, a chair'}), ("new_area", {"name": "New Crypt", "tileset": "tkeep", "width": 8, "height": 8, "rooms": 'an entrance, a hall, a library, and a map note "Books" in the library'})):
            with self.subTest(tool):
                said = self.module.call(tool, **given)[0]
                self.assertRegex(said, r"Library waypoints took 'a map note \"Books\" in the library', with make_thing:\n(?:.*\n)*.*OK: a map note that says \"Books\", tag NOTE_BOOKS")
                area = "oldcrypt" if tool == "furnish" else "newcrypt"
                root = load_gff(self.module.files()[f"{area}.git"])[0]
                self.assertEqual([mapnotes.note_of(one) for one in root["WaypointList"] if mapnotes.note_of(one)], [("Books", True)])
                self.assertNotIn("map", " ".join(creatures.called(one).lower() for one in root["Placeable List"]))
        said = self.module.call("make_thing", what='a map note "Soup" in the kitchen', area="Old Crypt")[0]
        self.assertRegex(said, r"Not placed: Old Crypt has no kitchen\. Rooms, their middle in meters: 1 ")  # it lay in the middle of the area, and nobody knew why
        said = self.module.call("make_thing", what='a note on the map in the library that says "One", and one in the bedroom that says "Two" and is hidden at first', area="Old Crypt")[0]
        self.assertRegex(said, r'says "One", tag NOTE_ONE\nOK: a map note that says "Two", tag NOTE_TWO, hidden at first')

    def test_the_list_beside_the_page(self):
        """switcher.SHOWS: the areas where somebody walks, and a click draws them"""
        kind = next(one for one in switcher.SHOWS if one.name == "patrol")
        self.assertEqual(kind.rows(self.module.files(), (), None), [])
        self.patrol()
        self.module.call("make_person", who="a guard who stands guard at the door of the library", area="Old Crypt")
        row, = kind.rows(self.module.files(), (), None)
        self.assertEqual((row.code, row.title, row.said), ("oldcrypt", "Old Crypt", "1 patrol, 1 post"))
        scene = kind.drawn(aurora_mcp.stage_for(own=self.module.files()), "oldcrypt", "Old Crypt")
        drawn = aurora_mcp.page.folder / "scenes" / f"{scene}.json"
        self.assertRegex(drawn.read_text("utf-8"), r'"title": "Old Crypt: who walks where"')


class Between(unittest.TestCase):
    """The engine's way from one place to another, as the lines are drawn"""
    def test_straight_where_nothing_stands_and_around_a_corner(self):
        self.assertEqual(ways.between(Floor(), (5, 5), (25, 8)), [(5, 5), (25, 8)])
        way = ways.between(Floor(lambda x, y: 14 < x < 16 and y < 20), (5, 5), (25, 5))
        self.assertEqual((way[0], way[-1]), ((5, 5), (25, 5)))
        self.assertTrue(3 <= len(way) <= 6 and max(y for _, y in way) > 19.9, way)
        self.assertEqual(ways.between(Floor(lambda x, y: 14 < x < 16), (5, 5), (25, 5)), [])

    def test_a_goal_in_a_wall_is_reached_as_near_as_one_gets(self):
        way = ways.between(Floor(lambda x, y: x > 20), (5, 5), (21, 5))
        self.assertTrue(19 < way[-1][0] <= 20, way)
        self.assertEqual(ways.between(Floor(lambda x, y: x > 20), (5, 5), (28, 5)), [])

    def test_whoever_stands_in_a_deep_doorway_gets_out_of_it(self):
        """A door hung 3.4 meters deep in its wall, and so no way led from it into the room"""
        wall = Floor(lambda x, y: y < 4.4)
        self.assertEqual(ways.between(wall, (15, 1), (25, 8)), [])
        way = ways.between(wall, (15, 1), (25, 8), leaves=5.0)
        self.assertEqual((round(way[0][0]), way[-1]), (15, (25, 8)))
        self.assertEqual(ways.between(wall, (25, 8), (15, 1), leaves=5.0), [], "nobody is sent so deep into a wall")


if __name__ == "__main__":
    unittest.main()
