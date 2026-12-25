"""Tests of people who are placed where they belong and do something there, of the scripts for it, and of doors that lead nowhere. The rooms and the furniture are the pretend ones of
test_furnishing.py: neither the game nor the toolset is needed."""
import io
import math
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff
from nwn.types import FileMagic

import company
import doing
import furniture
import living
import space
import test_furnishing as rooms_there
import walk
import whole
from jobs import spot_of
from living import Wish
from module_check import load_gff

PEOPLE = ("noble", "guard", "commoner", "dog")


def blueprint(name, haks=()):
    """A made-up file of somebody, or of the thing that nobody sees"""
    code, out = name.rsplit(".", 1)[0], io.BytesIO()
    if name == "plc_invisobj.utp":
        gff.write(out, gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString("Invisible"), Appearance=gff.Dword(0), Static=gff.Byte(0)), FileMagic(b"UTP "))
    elif code in PEOPLE:
        gff.write(out, gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), FirstName=whole.words(code.title()), LastName=whole.words(), Appearance_Type=gff.Word(1), ScriptHeartbeat=gff.ResRef("nw_c2_default1"),
                                  ScriptDialogue=gff.ResRef("nw_c2_default4")), FileMagic(b"UTC "))
    else:
        raise ValueError(f"{name} wasn't found")
    return out.getvalue(), "pretend"


class World(unittest.TestCase):
    planned, hall, largest = rooms_there.Furnishing.planned, rooms_there.Furnishing.hall, staticmethod(rooms_there.Furnishing.largest)

    def setUp(self):
        rooms_there.Furnishing.setUp(self)
        for where, what, new in ((living, "found_file", blueprint), (walk, "ground_of", lambda kind, entry, haks=(): (-0.3, -0.3, 0.3, 0.3)),
                                 (doing, "script_files", lambda names: {f"{name}.{ending}": b"" for name in names for ending in ("nss", "ncs")})):
            patch = mock.patch.object(where, what, new)
            patch.start()
            self.addCleanup(patch.stop)

    def settle(self, plan, area, *wishes):
        said = living.settle(plan, area, [Wish(*wish) if isinstance(wish, tuple) else wish for wish in wishes])
        self.root = load_gff(plan.drv.check.kept[f"{area}.git"])[0]
        return "\n".join(said)

    def people(self):
        return [(entry, living.variables_of(entry)) for entry in self.root["Creature List"]]

    def seat_of(self, values, name="AU_AT"):
        return next(one for one in self.root["Placeable List"] if str(one["Tag"]) == str(values[name]))

    def waypoints(self):
        return {str(one["Tag"]): one for one in self.root["WaypointList"]}


class Words(unittest.TestCase):
    def understood(self, sentence, *names):
        rest, does = doing.understood(sentence, names)
        return rest, does.day and tuple(does.day)[:3], does

    def test_what_somebody_does(self):
        for sentence, rest, act in (
                ("a fat king who sits on the throne in a red robe", "a fat king in a red robe", ("sit", "on", "throne")),
                ("the king sits on the throne", "the king", ("sit", "on", "throne")),
                ("two guards at the door in chainmail", "two guards in chainmail", ("", "at", "door")),
                ("a guard guarding the door", "a guard", ("guard", "at", "door")),
                ("a knight stands guard beside the throne", "a knight", ("guard", "beside", "throne")),
                ("a dancing jester", "a jester", ("dance", "", "")),
                ("a maid sweeping the floor", "a maid", ("sweep", "at", "floor")),
                ("an old priest praying at the altar, in a white robe", "an old priest in a white robe", ("pray", "at", "altar")),
                ("a wizard reading a book at the desk", "a wizard", ("read", "at", "desk")),
                ("a bard playing the lute near the fireplace", "a bard", ("play", "near", "fireplace")),
                ("Marta: a cook who works at the stove with a white apron", "Marta: a cook with a white apron", ("work", "at", "stove")),
                ("an innkeeper behind the bar", "an innkeeper", ("", "behind", "bar"))):
            with self.subTest(sentence):
                self.assertEqual(self.understood(sentence)[:2], (rest, act))

    def test_what_is_no_doing(self):
        for sentence in ("an old dwarf guard with a red beard", "a man in a work shirt", "a woman with a sleeping cat on her lap", "a man with a drinking horn", "a red dragon", "a guard with a longsword on his belt", "a walking skeleton"):
            with self.subTest(sentence):
                rest, _, does = self.understood(sentence)
                self.assertEqual((rest, does), (sentence, doing.Doing()))

    def test_talk_laughter_and_lines(self):
        rest, act, does = self.understood("four noble guests who sit at the table, talk with each other and laugh")
        self.assertEqual((rest, act, does.day.to, does.also), ("four noble guests", ("sit", "at", "table"), "each other", ("talk", "laugh")))
        rest, _, does = self.understood("a jester, *does a cartwheel*, says \"Ha!\" and \"Boo\"")
        self.assertEqual((rest, does.says), ("a jester", ("*does a cartwheel*", "Ha!", "Boo")))
        self.assertEqual(doing.understood("a jester, *bows*", speech=False)[1].says, ())
        self.assertEqual(self.understood("king's patrons speaking to eachother")[2].day.to, "each other")
        rest, act, does = self.understood("three villagers huddled together around the fire, chatting")
        self.assertEqual((rest, act, does.huddle), ("three villagers", ("talk", "around", "fire"), True))
        self.assertEqual(self.understood("two nobles talking about the war, in blue dresses")[0], "two nobles in blue dresses")

    def test_patrols_and_the_hours(self):
        self.assertEqual(self.understood("a guard who patrols between the well and the gate")[2].day.stations, ("well", "gate"))
        self.assertEqual(self.understood("a guard who walks from the gate to the well, then to the stables")[2].day.stations, ("gate", "well", "stables"))
        self.assertEqual(self.understood("a guard who patrols between Old Oak and the well", "Old Oak")[2].day.stations, ("old oak", "well"))
        rest, act, does = self.understood("a blacksmith who works at the forge by day and drinks in the inn at night")
        self.assertEqual((rest, act, tuple(does.night)[:3]), ("a blacksmith", ("work", "at", "forge"), ("drink", "in", "inn")))
        rest, act, does = self.understood("by day he guards the gate, at night he sleeps in the barracks")
        self.assertEqual((rest, act, tuple(does.night)[:3]), ("", ("guard", "at", "gate"), ("sleep", "in", "barracks")))

    def test_trades(self):
        for sentence, trade in (("a fat king", "ruler"), ("the queen", "ruler"), ("four noble guests", "guest"), ("Old Marta: a cook", "cook"), ("a court jester", "jester"), ("a knight of the king", "guard"), ("a woman with a cat", ""), ("two palace guards", "guard"),
                                ("a barmaid", "servant"), ("a red dragon", "")):
            self.assertEqual(doing.trade_of(sentence), trade, sentence)
        self.assertEqual(doing.trade_of("the queen", True), "consort")


class Scripts(unittest.TestCase):
    def test_the_game_walks_by_itself(self):
        spot = {"x": 1, "y": 2, "z": 0, "turn": 90}
        life = doing.applied("Bob", "guard", post=spot, trade="guard")
        self.assertEqual((life.variables, life.scripts, life.needs), ({}, {}, []))
        self.assertEqual([(one["tag"], one["variables"]) for one in life.waypoints], [("POST_Bob", {"X2_L_WAYPOINT_SETFACING": 1})])
        life = doing.applied("Bob", "patrol", route=[spot] * 11, trade="guard")
        self.assertEqual([one["tag"] for one in life.waypoints][::10], ["WP_Bob_01", "WP_Bob_11"])
        life = doing.applied("Bob", "patrol", "guard", route=[spot, spot], post_night=spot, before={"VarTable": [{"Name": "NW_GENERIC_MASTER", "Value": 16}]})
        self.assertEqual((life.variables, [one["tag"] for one in life.waypoints]), ({"NW_GENERIC_MASTER": 0x400010}, ["WP_Bob_01", "WP_Bob_02", "NIGHT_Bob"]))

    def test_own_scripts_keep_those_before(self):
        life = doing.applied("Ann", "sit", at="au_seat_1", says=["Hello", "*laughs*"], group="talk1", before={"ScriptHeartbeat": "my_beat", "ScriptDialogue": "x2_def_onconv"})
        self.assertEqual(life.scripts, {"ScriptHeartbeat": "au_life", "ScriptDialogue": "au_talk"})
        self.assertEqual({name: value for name, value in life.variables.items() if name != "AU_EVERY"}, {"AU_DO": "sit", "AU_AT": "au_seat_1", "AU_GROUP": "talk1", "AU_SAYS": 2, "AU_SAY_1": "Hello", "AU_SAY_2": "*laughs*", "AU_NEXT": "my_beat"})
        again = doing.applied("Ann", "dance", before={"ScriptHeartbeat": "au_life", "VarTable": [{"Name": "AU_NEXT", "Value": "my_beat"}]})
        self.assertEqual((again.variables["AU_NEXT"], again.needs), ("my_beat", ["au_life"]))
        self.assertEqual(doing.applied("Bob", "guard", "sleep", at_night="au_spot_1", up=0.6)[0], {"AU_DO": "guard", "AU_DO_N": "sleep", "AU_AT_N": "au_spot_1", "AU_UP": 0.6})

    def test_every_script_was_compiled_as_it_is(self):
        known = dict(line.split() for line in (doing.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(known, {file.stem: doing.print_of(file.stem) for file in doing.SCRIPTS.glob("*.nss")}, "A source was changed: compile it in the toolset, put the new .ncs beside it, and its fingerprint into scripts/compiled.txt")
        for name in known:
            self.assertTrue((doing.SCRIPTS / f"{name}.ncs").read_bytes().startswith(b"NCS V1.0"), name)

    def test_sources_and_python_know_the_same_words(self):
        source = (doing.SCRIPTS / "au_life.nss").read_text("utf-8")
        for do in doing.ORDER:
            self.assertRegex(source, rf"\b{do}\b", do)
        for name in ("AU_DO_N", "AU_AT_N", "AU_GROUP", "AU_UP", "AU_SAYS", "AU_EVERY", "AU_SAY_", "AU_SOUND", "AU_SOUNDS", "AU_NEXT"):
            self.assertIn(f'"{name}"', source)
        self.assertTrue(all(len(line) < 90 and line.encode("cp1252") for lines in doing.LINES.values() for line in lines))


class Places(World):
    def test_a_king_and_his_guests(self):
        plan, area, layout, _ = self.hall()
        said = self.settle(plan, area, ("a king who sits on the throne", "noble", 1, "King"), ("the queen", "noble", 1, "Queen"), ("four noble guests who talk with each other", "noble", 4, "Guest"), ("two guards at the door", "guard", 2, "Guard"),
                           ("a jester who dances", "commoner", 1, "Jester"), ("two servants", "commoner", 2, "Servant"))
        self.assertIn("King: sit on the throne", said)
        everybody = self.people()
        self.assertEqual(len(everybody), 11)
        king, queen, guests, guards, jester, servants = everybody[0], everybody[1], everybody[2:6], everybody[6:8], everybody[8], everybody[9:]
        throne = next(thing for thing in layout.things if thing.role == "throne")
        self.assertLess(math.dist(spot_of(self.seat_of(king[1])), (throne.x, throne.y)), 0.1)
        seat = self.seat_of(king[1])
        self.assertEqual((int(seat["Static"]), int(seat["Useable"]), str(seat["OnUsed"])), (0, 1, "x2_plc_used_sit"))
        seats = [str(values["AU_AT"]) for _, values in (king, queen, *guests)]
        self.assertEqual(len(set(seats)), 6)  # never two on one
        spots = [spot_of(self.seat_of(values)) for _, values in (king, queen, *guests)]
        self.assertGreater(min(math.dist(a, b) for n, a in enumerate(spots) for b in spots[:n]), 0.6)
        for values in (one[1] for one in guests):
            self.assertEqual(str(values["AU_DO"]), "sit")
            self.assertGreaterEqual(int(values["AU_SAYS"]), 3)
        self.assertEqual(len({str(one[1]["AU_GROUP"]) for one in guests}), 1)  # they are close enough to talk
        x, y, way = layout.room.doors[0]
        for entry, values in guards:
            u, v = spot_of(entry)[0] - x, spot_of(entry)[1] - y
            self.assertGreater(abs(u * way[1] - v * way[0]), 1.2)  # beside the doorway, not in it
            self.assertLess(math.hypot(u, v), 8)  # at the mouth of the passage to it
            self.assertGreater(float(entry["XOrientation"]) * way[0] + float(entry["YOrientation"]) * way[1], 0.99)  # looking into the room
            self.assertFalse(values)
            self.assertIn(f"POST_{entry['Tag']}", self.waypoints())
        self.assertEqual(str(jester[1]["AU_DO"]), "dance")
        self.assertLess(math.dist(spot_of(jester[0]), (throne.x, throne.y)), 9)
        self.well(layout)

    def well(self, layout):
        """Nobody stands in a doorway, in a thing or in somebody else, or beside the floor"""
        room = company.Company(layout.room.space.ground, whole.written(self.root, b"GIT "), furniture.Store(), layout.room.tiles, [door[:2] for door in layout.room.doors])
        those = [entry for entry, _ in self.people()]
        for n, entry in enumerate(those):
            under = company.cells(*spot_of(entry), 0.5, 0.5)
            self.assertFalse(under & room.doorways, entry["Tag"])
            self.assertTrue(under <= room.room.high.keys(), entry["Tag"])
            self.assertFalse(under & room.layout.taken, entry["Tag"])
            for other in those[:n]:
                self.assertGreater(math.dist(spot_of(entry), spot_of(other)), 0.45)

    def test_natural_distance_unless_a_crowd_was_wanted(self):
        plan, area, layout, _ = self.hall()
        self.settle(plan, area, ("six strangers", "commoner", 6, "Stranger"))
        far = lambda: min(math.dist(spot_of(a), spot_of(b)) for n, (a, _) in enumerate(self.people()) for b, _ in self.people()[:n])
        self.assertGreaterEqual(far(), 2.4)
        self.well(layout)
        plan, area, layout, _ = self.hall()
        self.settle(plan, area, ("six strangers in a tight crowd", "commoner", 6, "Stranger"))
        spots = [spot_of(entry) for entry, _ in self.people()]
        self.assertTrue(0.7 < far() < 1.6)
        self.assertLess(max(math.dist(a, b) for a in spots for b in spots), 6)

    def test_without_a_throne_the_next_best_and_it_is_told(self):
        plan, area, layout, _ = self.hall("a plain tavern")
        said = self.settle(plan, area, ("the king sits on the throne", "noble", 1, "King"))
        self.assertIn("NOT as said: no throne is there for King", said)
        self.assertEqual(str(self.people()[0][1]["AU_DO"]), "sit")
        plan, area, said = self.planned("one large chamber, empty")
        said = self.settle(plan, area, ("a man who sits on a chair", "commoner", 1, "Man"))
        self.assertIn("no free seat for Man", said)
        self.assertNotEqual(str(self.people()[0][1].get("AU_DO", "")), "sit")

    def test_no_place_for_one_too_many_on_a_bench(self):
        plan, area, _ = self.planned("one large chamber, empty")
        plan.fitted_out(area, "one bench", "")
        said = self.settle(plan, area, ("nine men who sit on the bench", "commoner", 9, "Man"))
        seats = [values for _, values in self.people() if str(values.get("AU_DO")) == "sit"]
        self.assertTrue(2 <= len(seats) <= 4, len(seats))
        self.assertEqual(len({str(values["AU_AT"]) for values in seats}), len(seats))
        self.assertTrue(all(str(self.seat_of(values)["TemplateResRef"]) == "plc_invisobj" for values in seats))
        self.assertIn("no free seat", said)

    def test_what_was_said_about_the_place_wins(self):
        plan, area, layout, _ = self.hall()
        x, y = layout.frame.at(layout.frame.long * 0.5, 0)
        self.settle(plan, area, Wish("a king", "noble", 1, "King", ((x, y),)), ("a guard beside the throne", "guard", 1, "Guard"))
        king, guard = (entry for entry, _ in self.people())
        self.assertLess(math.dist(spot_of(king), (x, y)), 0.02)
        throne = next(thing for thing in layout.things if thing.role == "throne")
        self.assertLess(math.dist(spot_of(guard), (throne.x, throne.y)), 3)

    def test_an_innkeeper_a_cook_and_a_priest(self):
        for words, sentence, role in (("a tavern", "an innkeeper", "bar"), ("a kitchen", "a cook", "stove"), ("a chapel", "a priest", "altar"), ("a smithy", "a smith", "anvil")):
            with self.subTest(sentence):
                plan, area, layout, _ = self.hall(words)
                self.settle(plan, area, (sentence, "commoner", 1, "Somebody"))
                entry, = (entry for entry, _ in self.people())
                things = [thing for thing in layout.things if thing.role == role]
                if things:
                    self.assertLess(min(company.Company.gap_to(thing, *spot_of(entry)) for thing in things), 2.2)
                self.well(layout)

    def test_a_patrol_walks_waypoints_of_its_own(self):
        plan, area, layout, _ = self.hall()
        said = self.settle(plan, area, ("two guards who patrol between the throne and the door", "guard", 2, "Guard"))
        self.assertIn("by 2 waypoints", said)
        tags = {str(entry["Tag"]) for entry, _ in self.people()}
        self.assertEqual(len(tags), 2)  # the game finds the waypoints by the tag
        self.assertEqual(set(self.waypoints()), {f"WP_{tag}_{n:02}" for tag in tags for n in (1, 2)})
        self.assertNotIn("au_life.nss", plan.drv.check.kept)
        said = self.settle(plan, area, ("a guard who patrols between the moon and the sun", "guard", 1, "Lost"))
        self.assertGreater(len([tag for tag in self.waypoints() if tag.startswith("WP_GUARD")]), 5)  # around the room instead

    def test_somebody_who_is_there_already(self):
        plan, area, layout, _ = self.hall()
        self.settle(plan, area, ("a noble who dances", "noble", 1, "Noble"))
        self.assertIsNone(living.there_already(plan.drv.check.kept, area, ["a guard at the door"]))
        self.assertIsNone(living.there_already(plan.drv.check.kept, area, ["the noble in a red robe"]))
        wishes = living.there_already(plan.drv.check.kept, area, ["the noble sits on the throne"])
        self.assertEqual([(wish.entries, wish.many) for wish in wishes], [((0,), 1)])
        self.settle(plan, area, *wishes)
        (entry, values), = self.people()
        self.assertEqual((str(values["AU_DO"]), str(entry["ScriptDialogue"])), ("sit", "au_talk"))
        first = str(values["AU_AT"])
        self.settle(plan, area, *living.there_already(plan.drv.check.kept, area, ["the noble patrols the hall"]))
        (entry, values), = self.people()
        self.assertEqual((values, str(entry["ScriptHeartbeat"]), str(entry["ScriptDialogue"])), ({}, "nw_c2_default1", "nw_c2_default4"))  # nothing is left of the seat
        self.assertTrue(self.waypoints())
        self.settle(plan, area, *living.there_already(plan.drv.check.kept, area, ["the noble sits on the throne"]))
        self.assertFalse(self.waypoints())
        self.assertEqual(str(self.people()[0][1]["AU_AT"]), first)

    def test_day_and_night(self):
        plan, area, layout, _ = self.hall("a bedroom")
        self.settle(plan, area, ("a guard who guards the door by day and sleeps at night", "guard", 1, "Guard"))
        (entry, values), = self.people()
        self.assertEqual((str(values["AU_DO"]), str(values["AU_DO_N"])), ("guard", "sleep"))
        self.assertIn(f"POST_{entry['Tag']}", self.waypoints())
        self.assertIn(str(values["AU_AT_N"]), self.waypoints())
        self.assertEqual({name for name in plan.drv.check.kept if name.startswith("au_")}, {"au_life.nss", "au_life.ncs"})

    def test_a_seat_that_is_taken_stays_taken(self):
        plan, area, layout, _ = self.hall()
        for name in ("One", "Two", "Three"):
            self.settle(plan, area, ("a noble guest", "noble", 1, name))
        self.assertEqual(len({str(values["AU_AT"]) for _, values in self.people()}), 3)

    def test_players_can_sit_too(self):
        plan, area, layout, _ = self.hall("a dining room")
        many = living.seats_for_players(plan, area)
        root = load_gff(plan.drv.check.kept[f"{area}.git"])[0]
        self.assertEqual(many, sum(str(one.get("OnUsed", "")) == living.SIT for one in root["Placeable List"]))


class Doors(World):
    def door(self, plan, area):
        return load_gff(plan.drv.check.kept[f"{area}.git"])[0]["Door List"][0]

    def test_a_door_to_nowhere_is_barred_until_it_is_linked(self):
        plan, area, _, _ = self.hall()
        barred, free = living.doors(plan, area)
        self.assertEqual((len(barred), free), (1, []))
        door = self.door(plan, area)
        self.assertEqual([int(door[name]) for name in ("Locked", "KeyRequired", "Plot")], [1, 1, 1])
        self.assertEqual((str(door["OnFailToOpen"]), str(living.variables_of(door)["AU_TEXT"])), ("au_barred", living.BARRED))
        self.assertIn("au_barred.ncs", plan.drv.check.kept)
        self.assertIn("1 door leads nowhere yet", living.told_of_doors(barred, free)[0])
        self.assertEqual(living.doors(plan, area), ([], []))  # once is enough
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        root["Door List"][0]["LinkedTo"], root["Door List"][0]["LinkedToFlags"] = gff.CExoString("Else"), gff.Byte(1)
        plan.drv.check.kept[f"{area}.git"] = living.packed(root, kind)
        barred, free = living.doors(plan, area)
        self.assertEqual((barred, len(free)), ([], 1))
        door = self.door(plan, area)
        self.assertEqual([int(door[name]) for name in ("Locked", "KeyRequired", "Plot")] + [str(door["OnFailToOpen"])], [0, 0, 0, ""])
        self.assertFalse(living.variables_of(door))

    def test_doors_that_somebody_made_on_purpose_stay(self):
        plan, area, _, _ = self.hall()
        root, kind = load_gff(plan.drv.check.kept[f"{area}.git"])
        for name, value in (("OnClick", gff.ResRef("my_door")), ("Conversation", gff.ResRef("my_talk")), ("Locked", gff.Byte(1))):
            root["Door List"][0].update({"OnClick": gff.ResRef(""), "Conversation": gff.ResRef(""), "Locked": gff.Byte(0)} | {name: value})
            plan.drv.check.kept[f"{area}.git"] = living.packed(root, kind)
            self.assertEqual(living.doors(plan, area), ([], []), name)

    def test_a_door_between_two_rooms_leads_somewhere(self):
        floor = lambda many: mock.Mock(up=lambda x, y, free=False: 0.0 if abs(x) < many and abs(y) < 10 and (abs(x) > 0.3 or abs(y) < 1) else None)
        door = {"X": 0.0, "Y": 0.0, "Bearing": math.pi / 2}
        self.assertTrue(living.leads_on(floor(10), door))
        steps = mock.Mock(up=lambda x, y, free=False: 0.0 if -10 < x < 2 and abs(y) < (10 if x < 0 else 2) else None)
        self.assertFalse(living.leads_on(steps, door))  # a few steps behind a way out are no room


if __name__ == "__main__":
    unittest.main()
