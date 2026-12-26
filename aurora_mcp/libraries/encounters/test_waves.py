"""Tests of what au_ambush.nss does: it is compiled from its source and run here without the game, in a made-up area: a trigger at the middle, waypoints, players and whoever the script makes. How a fight looks
only the game can show."""
import hashlib
import math
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import terrain  # noqa: E402
import test_smallgame  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript._types import Location  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402
from nwn.types import Vector  # noqa: E402

import test_scripts  # noqa: E402

SCRIPTS = Path(__file__).with_name("scripts")
SCRIPT, BEAT, ENTERS, OPENED = "au_ambush", 7000, 7001, 9008
NOBODY, AREA, ME = Object.INVALID, Object(900), Object(1)


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Place(test_scripts.World):
    """variables: of the trigger, which is 4 m wide. dens: {tag: [spots]}, things: {tag: what is known of it}"""
    def __init__(self, dens=None, things=None, **variables):
        test_scripts.built.setdefault(SCRIPT, Compiler(source, debug_info=True).compile(f"{SCRIPT}.nss")[:2])
        super().__init__({"tag": "AU_AMBUSH_1", "kind": 4, "at": (0, 0), "vars": {"AU_GROUPS": 1, "AU_FROM_1": "DEN"} | variables})
        self.next, self.about = 10, {"hour": 12, "rain": 0, "night": 0}
        for tag, spots in ({"DEN": [(20, 0), (22, 0), (24, 0)]} if dens is None else dens).items():
            for spot in spots:
                self.new(tag=tag, kind=32, at=spot)
        self.things = {tag: self.new(**{"tag": tag, "kind": 64, "at": (5, 5), **about}) for tag, about in (things or {}).items()}

    def new(self, **about):
        self.next += 1
        self.beings[who := Object(self.next)] = {"name": "", "tag": "", "area": AREA, **about}
        return who

    def comes(self, at=(0, 0), **about):
        """A player, who walks to a spot"""
        who = self.new(tag="", kind=1, at=at, pc=True, name="Hero", **about)
        self.walks(who, at)
        return who

    def walks(self, who, at):
        was, self.beings[who]["at"] = self.beings[who].get("in"), at
        self.beings[who]["in"] = max(map(abs, at)) <= 2
        if self.beings[who]["in"] and not was:
            self.runs(ENTERS, enters=who)

    def runs(self, event, script=SCRIPT, me=ME, **about):
        self.event, begun = {"event": event, **about}, len(self.did)
        test_scripts.Machine(script, self, me).run()
        return self.did[begun:]

    def beats(self, times=1):
        """So many heartbeats -> who was made in each"""
        out = []
        for _ in range(times):
            self.passes(6)
            begun = len(self.did)
            self.runs(BEAT)
            out.append(self.made(begun))
        self.passes(3)
        self.now -= 3
        return out

    def made(self, since=0):
        return [one[1] for one in self.did[since:] if one[0] == "makes"]

    def those(self):
        return [who for who, one in self.beings.items() if one.get("code") and not one.get("dead")]

    def fall(self, *those):
        for who in those or self.those():
            self.beings[who]["dead"] = True

    # ---- what the script asks -----------------------------------------------------------------
    GetObjectType = lambda self, who: self.one(who).get("kind", 0)
    GetEnteringObject = lambda self: self.event.get("enters", NOBODY)
    GetIsDM = lambda self, who: int(bool(self.one(who).get("dm")))
    GetIsInCombat = lambda self, who: int(bool(self.one(who).get("fights")))
    GetCurrentAction = lambda self, who: 0 if self.one(who).get("busy") else 65535
    GetIsEnemy = lambda self, who, me: int(not self.one(me).get("tame"))
    GetIsEncounterCreature = lambda self, who: int(bool(self.one(who).get("of_encounter")))
    GetIsDay = lambda self: int(not self.about["night"])
    GetIsDawn = lambda self: 0
    GetLocation = lambda self, who: Location(Vector(*self.one(who)["at"], 0.0), 0.0, AREA)
    ExecuteScript = lambda self, name, who: self.did.append(("script", name)) if name != SCRIPT else self.runs(self.event["event"], me=who)
    ChangeToStandardFaction = lambda self, who, faction: self.beings[who].__setitem__("tame", False)

    def GetDistanceBetween(self, a, b):
        return math.dist(self.one(a)["at"], self.one(b)["at"]) if a in self.beings and b in self.beings else 0.0

    def near(self, those, me, n):
        found = sorted((who for who, one in self.beings.items() if who != me and "at" in one and those(one)), key=lambda who: (self.GetDistanceBetween(who, me), who.id))
        return found[n - 1] if len(found) >= n else NOBODY

    def GetNearestCreature(self, kind, value, me, n, *_):
        return self.near(lambda one: one.get("kind") == 1 and (one.get("pc") if kind == 1 else not one.get("pc") and not one.get("dead")), me, n)

    def GetFirstInPersistentObject(self, *_):
        self.left = [who for who, one in self.beings.items() if one.get("in")]
        return self.GetNextInPersistentObject()

    def GetNextInPersistentObject(self, *_):
        return self.left.pop(0) if self.left else NOBODY

    def CreateObject(self, kind, code, at, *_):
        spot = at.position.x, at.position.y
        self.did.append(("makes", code, spot))
        return self.new(kind=1, at=spot, code=code, tag=code, **({"tame": True} if code == "guard" else {})) if code != "nobody" else NOBODY

    def DestroyObject(self, who, after):
        self.did.append(("goes", self.one(who).get("code")))
        self.waits.append((self.now + after, lambda: self.beings.pop(who, None)))

    def ActionAttack(self, who, _):
        self.beings[self.machine.object_self]["busy"] = True
        self.did.append(("attacks", self.one(self.machine.object_self).get("code"), who))


class Ambush(unittest.TestCase):
    def test_it_begins_when_a_player_walks_in_and_happens_once(self):
        place = Place(AU_WHO_1="goblin*2 shaman*1", AU_SAYS_1="Get them!")
        self.assertEqual(place.beats(3), [[]] * 3)
        hero = place.comes(at=(-30, 0))
        self.assertEqual(place.beats(2), [[]] * 2)
        place.walks(hero, (0, 1))
        self.assertEqual([one for one in place.did if one[0] == "makes"], [("makes", "goblin", (20, 0)), ("makes", "goblin", (22, 0)), ("makes", "shaman", (24, 0))])
        place.passes(3)
        self.assertEqual([one for one in place.did if one[0] == "attacks"], [("attacks", "goblin", hero)] * 2 + [("attacks", "shaman", hero)])
        self.assertEqual(test_scripts.says(place.did), ["Get them!"])
        self.assertEqual(place.beats(3), [[]] * 3)
        place.fall()
        place.walks(hero, (-30, 0))
        place.walks(hero, (0, 0))
        self.assertEqual(place.beats(20), [[]] * 20)

    def test_waves_one_after_the_other(self):
        place = Place(AU_GROUPS=4, AU_WHO_1="goblin*2", AU_WHO_2="wolf*1", AU_FROM_2="DEN", AU_WHO_3="orc*1", AU_WHEN_3="after 20", AU_FROM_3="DEN", AU_WHO_4="chief*1", AU_WHEN_4="dead", AU_FROM_4="DEN")
        place.comes()
        self.assertEqual(place.made(), ["goblin", "goblin", "wolf"])  # the second group comes with the first
        self.assertEqual(place.beats(5), [[], [], ["orc"], [], []])  # 18 seconds later, which is nearest to 20
        place.fall(*place.those()[1:])
        self.assertEqual(place.beats(2), [[], []])  # one is left
        place.fall()
        self.assertEqual(place.beats(2), [["chief"], []])
        place.fall()
        self.assertEqual(place.beats(9), [[]] * 9)

    def test_nobody_appears_beside_a_player(self):
        place = Place(AU_WHO_1="goblin*3")
        place.comes(at=(21, 3))
        place.comes()
        self.assertEqual([one[2] for one in place.did if one[0] == "makes"], [(20, 0), (22, 0), (24, 0)])  # they stand at all three, so there is no better one
        place = Place(dens={"DEN": [(20, 0), (22, 0), (24, 0), (-15, 0)]}, AU_WHO_1="goblin*2")
        place.comes(at=(21, 3))
        place.comes()
        self.assertEqual([one[2] for one in place.did if one[0] == "makes"], [(-15, 0)] * 2)
        place = Place(dens={}, AU_WHO_1="goblin*1")  # somebody deleted the waypoints
        place.comes()
        self.assertEqual([one[2] for one in place.did if one[0] == "makes"], [(0, 0)])

    def test_never_more_at_once(self):
        place = Place(AU_WHO_1="goblin*3 orc*2", AU_MOST=2)
        place.comes()
        self.assertEqual((place.made(), place.beats(2)), (["goblin", "goblin"], [[], []]))
        place.fall(place.those()[0])
        self.assertEqual(place.beats(2), [["goblin"], []])
        place.fall()
        self.assertEqual(place.beats(2), [["orc", "orc"], []])

    def test_a_nest_makes_more_until_it_is_gone(self):
        place = Place(things={"NEST": {}}, AU_WHO_1="spider*1", AU_EVERY=10, AU_MOST=3, AU_UNTIL="NEST")
        hero = place.comes()
        self.assertEqual([len(one) for one in place.beats(6)], [0, 1, 1, 0, 0, 0])  # 3 at most
        place.fall()
        self.assertEqual(sum(len(one) for one in place.beats(4)), 3)
        place.fall()
        place.walks(hero, (60, 0))  # in the same area, but far away
        self.assertEqual(place.beats(9), [[]] * 9)
        place.walks(hero, (0, 0))
        self.assertEqual(len(place.those()), 1)
        self.assertEqual([len(one) for one in place.beats(5)], [0, 1, 1, 0, 0])
        place.beings.pop(place.things["NEST"])
        place.fall()
        self.assertEqual(place.beats(9), [[]] * 9)

    def test_every_ten_seconds_are_ten_on_the_average(self):
        place = Place(AU_WHO_1="rat*1", AU_EVERY=10)
        place.comes()
        self.assertEqual(sum(len(one) for one in place.beats(25)), 15)

    def test_it_comes_back(self):
        place = Place(AU_WHO_1="goblin*1", AU_AGAIN=60)
        hero = place.comes()
        self.assertEqual(place.beats(20), [[]] * 20)  # it lives
        place.fall()
        self.assertEqual([len(one) for one in place.beats(13)], [0] * 11 + [1, 0])  # while they stand there
        place.fall()
        place.beats()
        place.walks(hero, (-30, 0))
        self.assertEqual(place.beats(30), [[]] * 30)
        place.walks(hero, (0, 0))
        self.assertEqual(len(place.those()), 1)

    def test_who_wins_does_not_wait_for_ever(self):
        place = Place(AU_WHO_1="goblin*2", AU_AGAIN=60)
        hero = place.comes()
        place.beats(2)
        place.fall(place.those()[0])
        place.beings.pop(hero)  # they left the area
        place.beats(9)
        self.assertEqual(len(place.those()), 1)
        place.beats(3)
        self.assertEqual(place.those(), [])
        place.comes()
        self.assertEqual(len(place.those()), 2)

    def test_only_at_night_and_with_every_night(self):
        place = Place(AU_WHO_1="skeleton*2", AU_ONLY="night", AU_AGAIN=-1)
        place.comes()
        self.assertEqual(place.beats(3), [[]] * 3)
        place.about["night"] = 1
        self.assertEqual(place.beats(2), [["skeleton"] * 2, []])  # they stand there as night falls
        place.beings[place.those()[0]]["fights"] = True
        place.about["night"] = 0
        place.beats(2)
        self.assertEqual(len(place.those()), 1)  # who fights stays
        place.fall()
        place.beats(3)
        place.about["night"] = 1
        self.assertEqual(place.beats(2), [["skeleton"] * 2, []])

    def test_once_at_night_is_once(self):
        place = Place(AU_GROUPS=2, AU_WHO_1="skeleton*1", AU_WHO_2="lich*1", AU_WHEN_2="dead", AU_FROM_2="DEN", AU_ONLY="night")
        place.about["night"] = 1
        place.comes()
        self.assertEqual(place.made(), ["skeleton"])
        for night in (0, 1, 0, 1):
            place.about["night"] = night
            self.assertEqual(place.beats(4), [[]] * 4)
        self.assertEqual(place.those(), [])

    def test_when_it_fits(self):
        for only, fits, other in (("rain", {"rain": 1}, {"rain": 2}), ("snow", {"rain": 2}, {}), ("day", {}, {"night": 1}), ("22-4", {"hour": 23}, {"hour": 4}), ("22-4", {"hour": 3}, {"hour": 21}), ("11-14", {"hour": 11}, {"hour": 14}),
                                  ("night rain", {"night": 1, "rain": 1}, {"night": 1})):
            for about, many in ((fits, 1), (other, 0)):
                place = Place(AU_WHO_1="wolf*1", AU_ONLY=only)
                place.about |= about
                place.comes()
                self.assertEqual(len(place.made()), many, (only, about))

    def test_an_alarm(self):
        rows = {"AU_GROUPS": 2, "AU_WHO_1": "goblin*2", "AU_WHO_2": "orc*1", "AU_WHEN_2": "alarm", "AU_FROM_2": "DEN"}
        place = Place(**rows)
        place.comes()
        self.assertEqual(place.beats(2), [[], []])
        place.beings[place.those()[1]]["fights"] = True
        self.assertEqual(place.beats(2), [["orc"], []])
        guards = Place(AU_WHO_1="orc*2", AU_WHEN_1="alarm")  # nobody of this ambush is there before: those who stand around
        guard, far = guards.new(kind=1, at=(10, 0), tag="GUARD"), guards.new(kind=1, at=(70, 0), tag="GUARD")
        guards.comes(at=(-20, 0))
        guards.beings[far]["fights"] = True
        self.assertEqual(guards.beats(2), [[], []])
        guards.beings[guard]["fights"] = True
        self.assertEqual(guards.beats(2), [["orc", "orc"], []])

    def test_a_chest_calls_them(self):
        place = Place(things={"CHEST": {}}, AU_GROUPS=2, AU_WHO_1="rat*1", AU_WHO_2="ghoul*2", AU_WHEN_2="rung", AU_FROM_2="DEN")
        chest = place.things["CHEST"]
        place.vars |= {(chest, "AU_RINGS"): "AU_AMBUSH_1 2", (chest, "AU_RINGS_NEXT"): "nw_o2_generalmed"}
        place.comes()
        place.beats(2)
        place.fall()
        place.beats(5)  # the ambush itself is long over
        self.assertEqual(place.runs(OPENED, me=chest)[:3], [("script", "nw_o2_generalmed"), ("makes", "ghoul", (20, 0)), ("makes", "ghoul", (22, 0))])
        self.assertEqual([one for one in place.runs(OPENED, me=chest) if one[0] != "attacks"], [("script", "nw_o2_generalmed")])  # it is opened once more

    def test_somebody_dies(self):
        place = Place(AU_WHO_1="ghost*1", AU_WHEN_1="dies KING")
        king = place.new(kind=1, at=(9, 9), tag="KING")
        place.comes(at=(-10, 0))
        self.assertEqual(place.beats(2), [[], []])
        place.fall(king)
        self.assertEqual(place.beats(2), [["ghost"], []])

    def test_who_is_no_enemy_becomes_one_and_who_waits_is_sent_again(self):
        place = Place(AU_WHO_1="guard*1")
        hero = place.comes()
        place.passes(2)
        self.assertEqual(place.beings[place.those()[0]]["tame"], False)
        self.assertEqual(len([one for one in place.did if one[0] == "attacks"]), 1)
        place.beings[place.those()[0]]["busy"] = False
        place.beats()
        self.assertEqual([one for one in place.did if one[0] == "attacks"], [("attacks", "guard", hero)] * 2)

    def test_a_dungeon_master_and_the_dead_call_nobody(self):
        for about in ({"dm": True}, {"dead": True}):
            place = Place(AU_WHO_1="goblin*1")
            place.comes(**about)
            place.beats(2)
            self.assertEqual(place.made(), [], about)

    def test_a_name_that_is_gone_stops_nothing(self):
        place = Place(AU_GROUPS=2, AU_WHO_1="nobody*2", AU_WHO_2="orc", AU_WHEN_2="dead", AU_FROM_2="DEN")
        place.comes()
        self.assertEqual(place.beats(2), [["orc"], []] if place.made() == ["nobody"] * 2 else [[], []])

    def test_an_encounter_sends_those_who_came(self):
        place = Place()
        place.beings[ME]["kind"] = 256
        near, far, other = (place.new(kind=1, at=at, code="wolf", tag="", of_encounter=mine) for at, mine in (((20, 0), True), ((60, 0), True), ((10, 0), False)))
        hero = place.new(kind=1, at=(0, 0), pc=True)
        self.assertEqual(place.runs(13000, enters=hero), [])
        self.assertEqual(place.passes(2), [("attacks", "wolf", hero)])

    def test_it_was_compiled_as_it_is(self):
        import hashlib
        rows = dict(line.split() for line in (SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(rows, {SCRIPT: hashlib.sha256(source(f"{SCRIPT}.nss")).hexdigest()}, "The source was changed: compile it and put its fingerprint into compiled.txt, see libraries/life/scripts")
        self.assertTrue((SCRIPTS / f"{SCRIPT}.ncs").read_bytes().startswith(b"NCS V1.0"))
        self.assertFalse(re.search(r"[^\x00-\x7f]", source(f"{SCRIPT}.nss").decode()))


class Compiled(unittest.TestCase):
    def test_the_file_is_what_the_source_says(self):
        """compiled.txt has the fingerprint of the source that au_ambush.ncs was made from, so a changed source without a new .ncs is seen on every computer"""
        self.assertEqual((SCRIPTS / "compiled.txt").read_text("utf-8").split()[-1], hashlib.sha256(source(f"{SCRIPT}.nss")).hexdigest())

    def test_the_real_functions_give_the_same_bytes(self):
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        find = lambda name: nwscript if name == "nwscript.nss" else source(name)
        self.assertEqual(Compiler(find, debug_info=False).compile(f"{SCRIPT}.nss")[0], (SCRIPTS / f"{SCRIPT}.ncs").read_bytes())


if __name__ == "__main__":
    unittest.main()
