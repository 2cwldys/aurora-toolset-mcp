"""Tests of ships that sail: what a sentence says about them, what is written into the module and taken out again, and whether it comes out so: two players travel from port to port here, buy a ship, meet pirates and board each other,
without the game, with a real database, by the machine for scripts of the library "life"."""
import contextlib
import hashlib
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "doors", "gamescripts", "persistent", "systems", "rooms", "seafaring"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import paper  # noqa: E402
import shelf  # noqa: E402
import terrain  # noqa: E402
import test_smallgame  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
import seaheard  # noqa: E402
import seaports  # noqa: E402
import seawords  # noqa: E402
import test_dying  # noqa: E402
import test_stones  # noqa: E402
from seawords import Order, Rule  # noqa: E402

NOBODY, ENTERS = Object.INVALID, 4002
AREAS, SHIPS = ("Millbrook", "Port Elm", "The Isle", "Crypt", "The Merry Gull", "The Black Wake"), ("The Merry Gull", "The Black Wake")
PORTS, DECKS = ("Millbrook", "Port Elm", "The Isle"), ("The Merry Gull", "The Black Wake")
PASSAGE = "a captain takes players between Millbrook, Port Elm and the Isle for 50 gold"
KEPT = {}


def source(name):
    file = HERE / "scripts" / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Words(unittest.TestCase):
    def test_who_sails_where_and_for_how_much(self):
        for words, rule, order in (
                (PASSAGE, {"cost": 50}, Order(PORTS)),
                ("Captain Rolf in Millbrook sails to Port Elm on the Merry Gull", {}, Order(("Millbrook", "Port Elm"), captains=(("Captain Rolf", "Millbrook"),), ferries=("The Merry Gull",))),
                ("a ferryman with a gray beard in Port Elm takes passengers to the Isle for 20 gold", {"cost": 20}, Order(("Port Elm", "The Isle"), captains=(("a ferryman with a gray beard", "Port Elm"),))),
                ("NPCs help you sail from Millbrook to Port Elm, port to port", {}, Order(("Millbrook", "Port Elm"))),
                ("a shipwright in Millbrook sells the Merry Gull for 3,000 gold", {}, Order(("Millbrook",), sold=(("The Merry Gull", 3000),))),
                ("players can own ships and travel the seas with them", {}, Order(sold=(("", seawords.SALE_PRICE),))),
                ("a ferry between Millbrook and Port Elm, the voyage takes two minutes, and players can buy the Merry Gull for 5000 gold. Pirates on the Black Wake attack now and then, and a ghost sings", {"time": 120, "meets": 25},
                 Order(("Millbrook", "Port Elm"), sold=(("The Merry Gull", 5000),), met=("The Black Wake",), lost=("a ghost sings",)))):
            with self.subTest(words):
                self.assertEqual(seawords.read(words, None, AREAS, SHIPS), (Rule()._replace(**rule), order))

    def test_only_what_is_said_changes(self):
        old = Rule(30, 60, 50, 50, 1)
        for words, changes in (("each voyage takes two minutes", {"time": 120}), ("the passage costs 70 gold", {"cost": 70}), ("the passage is free", {"cost": 0}), ("pirates attack every voyage", {"meets": 100}), ("one voyage in four meets pirates", {"meets": 25}),
                               ("no pirates any more", {"meets": 0}), ("every third voyage goes through a storm", {"storm": 33}), ("storms come up sometimes", {"storm": 25}), ("no storms", {"storm": 0}), ("nobody can board the ships of others", {"board": 0})):
            with self.subTest(words):
                self.assertEqual(seawords.read(words, old, AREAS, SHIPS), (old._replace(**changes), Order()))
        for words in ("players can board each other's ships at sea", "ships can be boarded while out at sea"):
            self.assertEqual(seawords.read(words, None, AREAS, SHIPS), (Rule(board=1), Order()), words)

    def test_it_is_heard_in_a_whole_wish(self):
        for wish, words in (("Two villages by the sea. A captain takes players from one to the other for 20 gold. The voyage takes a minute. Two guards.", ["A captain takes players from one to the other for 20 gold. The voyage takes a minute"]),
                            ("A harbor with a ferry to the Isle, and a cook", ["a ferry to the Isle"]), ("A port. Players can buy a ship and sail the seas.", ["Players can buy a ship and sail the seas"]),
                            ("A captain who once sailed to the north and tells players of it", []), ("a ship in the harbor with two sailors", []), ("a merchant ship at anchor", [])):
            with self.subTest(wish):
                self.assertEqual([one.words for one in seaheard.hears(wish)], words)

    def test_every_sentence_of_the_guide_is_understood(self):
        guide = (HERE / "guides" / "seafaring.md").read_text(encoding="utf-8")
        said = [words for line in guide.split("## What can be said")[1].split("\n## ")[0].splitlines() if line.startswith("- **") for words in re.findall(r'"([^"]+)"', line)]
        self.assertGreater(len(said), 14)
        for words in said:
            with self.subTest(words):
                self.assertEqual(seawords.read(words, Rule(7, 7, 7, 7, 1), AREAS, SHIPS)[1].lost, ())
                self.assertTrue(any(seawords.read(words, old, AREAS, SHIPS) != (old, Order()) for old in (Rule(7, 7, 7, 7, 1), Rule(7, 7, 7, 7, 0))))


class Server(test_stones.Server):
    """The finished module with two players. Each area is a place of its own, and a copy of one has its own crew"""
    ACTS, ASKS, TOKEN, SOURCE = "au_sail", "au_sail_if", seaports.TOKEN, staticmethod(source)

    def __init__(self, files, base_=None, now=1_800_000_000):
        super().__init__(files, base_, now)
        self.parties, self.copies, self.dice, self.ways, self.weather, self.those = {}, True, [], {}, {}, {}
        for who, one in self.beings.items():
            if who not in (self.module, *self.areas.values()) and one.get("at"):
                one["area"] = self.areas.get(one["at"].area, one["area"])
            one.setdefault("x", 0.0)
        root = {name: load_gff(files[f"{name}.are"])[0] for name in self.areas}
        self.titles = {str(one["Name"]) if isinstance(one["Name"], str) else next(iter(one["Name"].entries.values())): name for name, one in root.items()}
        self.first = {}

    def seal(self):
        """From now on a copy of an area is as it is at this moment"""
        self.first = {name: [(dict(self.beings[who]), {key: value for (one, key), value in self.vars.items() if one == who}) for who in self.beings if self.beings[who].get("area") == area and not self.beings[who].get("pc")] for name, area in self.areas.items()}
        return self

    def area(self, title):
        return self.areas[self.titles[title]]

    def in_it(self, area, tag="", least=""):
        return next(who for who, one in self.beings.items() if one.get("area") == area and (not tag or one["tag"] == tag) and (not least or self.vars.get((who, least))))

    def asks(self, who, to=None):
        """Somebody goes to whoever sails here and asks -> (what is said, the answers)"""
        area = self.beings[who]["area"]
        self.at = self.banker = to or self.in_it(area, least=seaports.SAILOR)
        self.params, self.speaker, self.said = {"opens": "1"}, who, None
        self.script(self.ACTS, self.at)
        self.params = {}
        self.passes(1)
        return self.said, self.talks[1] if self.talks else []

    def does(self, who, *path):
        """What they choose, one after the other -> what is said at last"""
        self.asks(who)
        said = None
        for words in path:
            full = next((one for one in self.talks[1] if words in one), None)
            assert full, f"nobody can say {words!r}: {self.talks[1]}"
            said = self.chooses(who, full)
        return said

    def stands(self, who, title):
        self.beings[who]["area"] = self.area(title)

    def where(self, who):
        area = self.beings[who]["area"]
        return next(title for title, name in self.titles.items() if name == self.beings[area]["code"]), area not in self.areas.values()

    def heard(self, who):
        return " | ".join(one[2] for one in self.did if one[0] == "told" and one[1] == who)

    def here(self, area):
        return [who for who, one in self.beings.items() if one.get("area") == area]

    # ---- what the scripts ask for
    GetFirstPC = lambda self, *_: self.each("pcs", [who for who, one in self.beings.items() if one.get("pc")])
    GetNextPC = lambda self: self.more("pcs")
    GetFirstFactionMember = lambda self, who, *_: self.each("party", [one for one in self.beings if self.beings[one].get("pc") and (one == who or self.parties.get(one) and self.parties.get(one) == self.parties.get(who))])
    GetNextFactionMember = lambda self, *_: self.more("party")
    GetFirstObjectInArea = lambda self, area, *_: self.each("area", self.here(area))
    GetNextObjectInArea = lambda self, *_: self.more("area")
    GetTransitionTarget = lambda self, who: self.ways.get(who, NOBODY)
    SetTransitionTarget = lambda self, who, to: self.ways.__setitem__(who, to)
    GetObjectType = lambda self, who: 8 if self.one(who).get("door") else 1 if "Race" in self.one(who).get("fields", {}) or self.one(who).get("pc") else 64
    GetIsInCombat = lambda self, who: int(who in self.fighting)
    SetWeather = lambda self, area, kind: self.weather.__setitem__(area, kind)
    Random = lambda self, most: (self.dice.pop(0) if self.dice else 99) % max(1, most)
    GetIsEnemy = lambda self, who, to: int(self.beings[who]["fields"].get("FactionID") == 1) if self.beings.get(who, {}).get("fields") else int(self.beings.get(to, {}).get("fields", {}).get("FactionID") == 1)

    def each(self, what, those):
        self.those[what] = those
        return self.more(what)

    def more(self, what):
        return self.those[what].pop(0) if self.those[what] else NOBODY

    def GetNearestObjectByTag(self, tag, me, n=1):
        those = [who for who in self.here(self.one(me).get("area")) if who != me and self.beings[who]["tag"] == tag]
        return those[n - 1] if n <= len(those) else NOBODY

    def JumpToObject(self, to, *_):
        who = self.machine.object_self
        self.beings[who] |= {"area": self.beings[to]["area"], "x": self.beings[to].get("x", 0.0)}
        area = self.beings[who]["area"]
        if self.one(who).get("pc") and str(load_gff(self.files[f"{self.beings[area]['code']}.are"])[0].get("OnEnter") or "") == "au_sail":
            self.waits.append((self.now, lambda: self.script("au_sail", area, ENTERS, who=who)))  # as in the game: whoever arrives sets off what stands there

    def CreateArea(self, code, tag="", title=""):
        if not self.copies:
            return NOBODY
        area = self.new(name=title, code=code, tag=tag)
        for one, its in self.first[code]:
            who = self.new(**one | {"area": area, "items": []})
            self.vars |= {(who, key): value for key, value in its.items()}
            if one.get("door"):
                self.ways[who] = one["door"]
        return area

    def DestroyArea(self, area):
        those = self.here(area)
        if any(self.beings[who].get("pc") for who in those):
            return -2
        for who in (*those, area):
            self.beings.pop(who)
        return 1

    def CreateObject(self, kind, code, where, *_):
        who = super().CreateObject(kind, code, where)
        self.beings[who] |= {"area": self.placed, "x": 0.0}
        return who

    def GetLocation(self, who):
        self.placed = self.beings[who]["area"]  # the script asks for it right before it puts something there
        return self.beings[who].get("at") or test_dying.spot("deck", 0)

    def door(self, title, tag, to_title, to_tag):
        """A way below the deck, and back"""
        there = [self.new(name=tag, tag=tag, area=self.area(title), door=True, x=0.0, at=test_dying.spot(self.titles[title], 1)), self.new(name=to_tag, tag=to_tag, area=self.area(to_title), door=True, x=0.0, at=test_dying.spot(self.titles[to_title], 1))]
        for a, b in (there, there[::-1]):
            self.ways[a] = b
            self.beings[a]["door"] = b
        return there


@contextlib.contextmanager
def opened(*areas):
    with mock.patch.object(seaports, "is_ship", lambda module, area: module.titles[area] in DECKS), paper.opened(test_dying.world()) as m:
        for name in areas or (*PORTS, *DECKS, "Below"):
            m.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        yield m


def made(*sentences, before=()):
    """The module after these sentences, once for all tests -> ({file: bytes}, the answers, the files before)"""
    if (sentences, before) not in KEPT:
        with opened() as m:
            for tool, given in before:
                m.call(tool, **dict(given))
            had, told = m.files(), [str(m.call("make_system", what=one)) for one in sentences]
            done = m.files(), told, had
        KEPT[sentences, before] = done  # not before the module is closed: that sets everything back
    files, told, had = KEPT[sentences, before]
    return dict(files), told, had


class Written(unittest.TestCase):
    PIRATES = (("make_person", (("who", "three pirates, hostile"), ("area", "The Black Wake"))),)

    def test_what_is_told_and_written(self):
        files, (first, second, third), _ = made(PASSAGE, "they travel on the Merry Gull, and it takes 36 seconds", "players can buy the Merry Gull for 500 gold")
        for words in ("Ports: Millbrook (Captain ", "Port Elm (Captain ", "50 gold for each of them", "takes a minute", "They close their eyes"):
            self.assertIn(words, first)
        self.assertIn("on the deck of the Merry Gull", second)
        self.assertIn("takes 36 seconds", second)
        self.assertIn("buy the Merry Gull for 500 gold", third)
        self.assertEqual(seaports.looked_over(seaheard.Files(files)), [])
        self.assertTrue({"au_sail.nss", "au_sail.ncs", "au_sail_if.ncs", "au_sail_inc.nss", "au_sail.dlg", "au_plank.utp"} <= {*files})
        self.assertEqual(len({spoken for name in ("millbrook", "portelm", "theisle") for one in load_gff(files[f"{name}.git"])[0]["Creature List"] if (spoken := str(one.get("Tag")))}), 3)  # each port has a captain of its own

    def test_whoever_is_there_sails(self):
        """A captain who stands in the port already is asked, and nobody new comes"""
        files, _, before = made("Captain Rolf in Millbrook takes players to Port Elm for 5 gold", before=(("make_person", (("who", "Captain Rolf: a sailor"), ("area", "Millbrook"))),))
        there = load_gff(files["millbrook.git"])[0]["Creature List"]
        self.assertEqual((len(there), len(load_gff(before["millbrook.git"])[0]["Creature List"])), (1, 1))
        self.assertEqual(variables_of(there[0])[seaports.SAILOR], 1)

    def test_all_of_it_goes_without_a_trace(self):
        files, told, before = made(PASSAGE, "they travel on the Merry Gull", "players can buy the Merry Gull for 500 gold", "the pirates of the Black Wake attack every voyage", "players can board each other's ships at sea", "no ship goes to the Isle any more", "take the ships away")
        self.assertIn("Player against player is on there", told[4])
        self.assertNotIn("Isle", told[5].split("\n")[0])
        self.assertIn("No ship sails any more", told[-1])
        for name in ("millbrook.git", "portelm.git", "theisle.git", "themerrygull.git", "theblackwake.git", "themerrygull.are"):
            now, then = load_gff(files[name])[0], load_gff(before[name])[0]
            for root in (now, then):  # whoever was made for it stays
                root.pop("Creature List", None)
            self.assertEqual(test_dying.kept({name: then}, {name: now}), [])
            self.assertEqual([str(one["Tag"]) for one in now.get("WaypointList") or ()], [])
        self.assertFalse(any(name.startswith("AU_SAIL") for name in variables_of(load_gff(files["module.ifo"])[0])))
        self.assertFalse(any(str(one.get("Tag")).startswith("AU_") or seaports.SAILOR in variables_of(one) for name in files if name.endswith(".git") for one in load_gff(files[name])[0].get("Creature List") or ()))

    def test_what_is_wrong_is_named(self):
        files, *_ = made(PASSAGE)
        root, kind = load_gff(files["portelm.git"])
        root["Creature List"] = gff.List([])
        self.assertIn("nobody whom players can ask", str(seaports.looked_over(seaheard.Files(files | {"portelm.git": packed(root, kind)}))))
        with opened("Millbrook", "Crypt") as m:
            for words, why in (("a captain takes players to other ports", "Between which ports"), ("take the ships away", "No ship sails here"), ("a ferry from Millbrook to the moon", "Between which ports")):
                with self.subTest(words), self.assertRaisesRegex(Exception, why):
                    m.call("make_system", what=words)
            self.assertIn("No ship sails yet", str(m.call("make_system", what="how do the ships sail?")))
            self.assertIn("STILL OPEN: there is no ship yet", str(m.call("make_system", what="players can buy a ship for 900 gold. A captain takes them from Millbrook to the Crypt")))

    def test_what_is_a_ship(self):
        def module(title, tileset="ttr01", flags=0):
            return SimpleNamespace(titles={"a": title}, git=lambda area: {}, root=lambda name: {"Tileset": tileset, "Flags": flags})
        for one, so in ((module("The Merry Gull", "TSS13"), True), (module("Pirate Ship"), True), (module("Pirate Ship", flags=1), False), (module("Shipton"), False), (module("Millbrook"), False)):
            self.assertEqual(seaports.is_ship(one, "a"), so, one.titles)

    def test_the_scripts_are_compiled_as_they_are(self):
        rows = dict(line.split() for line in (HERE / "scripts" / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        for name in ("au_sail", "au_sail_if"):
            self.assertFalse(re.search(r"[^\x00-\x7f]", source(f"{name}.nss").decode()))
            self.assertEqual(rows[name], hashlib.sha256(source(f"{name}.nss")).hexdigest(), "The source was changed: compile it and put its fingerprint into compiled.txt")
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        for name in ("au_sail", "au_sail_if"):
            self.assertEqual(Compiler(lambda one: nwscript if one == "nwscript.nss" else source(one), debug_info=False).compile(f"{name}.nss")[0], (HERE / "scripts" / f"{name}.ncs").read_bytes(), name)


class Played(unittest.TestCase):
    DECK = (PASSAGE, "they travel on the Merry Gull, and it takes 36 seconds")
    OWN = (*DECK, "players can buy the Merry Gull for 500 gold", "players can board each other's ships at sea")

    def start(self, *said, before=(), **about):
        self.sea = Server(made(*said, before=before)[0], **about)
        for who in (self.sea.ANNA, self.sea.BERT):
            self.sea.stands(who, "Millbrook")
            self.sea.beings[who] |= {"x": 0.0, "gold": 1000}
        return self.sea.seal(), self.sea.ANNA, self.sea.BERT

    def test_without_a_ship_one_is_there_at_once(self):
        sea, anna, bert = self.start(PASSAGE)
        said, answers = sea.asks(anna)
        self.assertIn("A passage costs 50 gold", said)
        self.assertEqual(answers, ["I want to go to Port Elm.", "I want to go to the Isle."])
        sea.does(anna, "the Isle")
        sea.passes(5)
        self.assertEqual((sea.where(anna), sea.where(bert)), (("The Isle", False), ("Millbrook", False)))
        self.assertEqual(sea.beings[anna]["gold"], 950)

    def test_a_voyage_on_deck(self):
        sea, anna, bert = self.start(*self.DECK)
        sea.does(anna, "Port Elm")
        sea.passes(5)
        self.assertEqual(sea.where(anna), ("The Merry Gull", False))
        sea.asks(anna)
        sea.passes(18)
        self.assertIn("Cast off! We sail to Port Elm.", sea.heard(anna))
        self.assertIn("on our way to Port Elm", sea.asks(anna)[0])
        self.assertEqual(sea.talks[1], [])  # who only travels doesn't say where the ship goes
        sea.does(bert, "Port Elm")  # the ship is at sea: he gets one that looks the same
        sea.passes(5)
        self.assertEqual(sea.where(bert), ("The Merry Gull", True))
        self.assertNotEqual(sea.beings[anna]["area"], sea.beings[bert]["area"])
        sea.passes(90)
        self.assertEqual((sea.where(anna), sea.where(bert)), (("Port Elm", False), ("Port Elm", False)))
        self.assertIn("Land ahead! This is Port Elm.", sea.heard(bert))
        sea.passes(200)
        self.assertEqual(len([one for one in sea.beings.values() if one.get("code") == "themerrygull"]), 1)  # the copy is gone

    def test_the_party_comes_along(self):
        sea, anna, bert = self.start(*self.DECK)
        sea.parties = {anna: 1, bert: 1}
        said = sea.does(anna, "Port Elm")
        self.assertIn("How many are you?", said)
        self.assertEqual(sea.talks[1], ["Only me, for 50 gold.", "All 2 of us, for 100 gold.", "Let me think about it."])
        sea.chooses(anna, "All 2 of us, for 100 gold.")
        sea.passes(5)
        self.assertEqual(sea.beings[anna]["area"], sea.beings[bert]["area"])
        self.assertEqual((sea.beings[anna]["gold"], sea.beings[bert]["gold"]), (900, 1000))

    def test_who_has_no_gold_or_fights_stays(self):
        sea, anna, bert = self.start(*self.DECK)
        sea.beings[anna]["gold"] = 49
        self.assertIn("you don't have so much", sea.does(anna, "Port Elm"))
        sea.fighting.add(bert)
        self.assertIn("Not while you fight", sea.does(bert, "Port Elm"))
        sea.passes(9)
        self.assertEqual((sea.where(anna)[0], sea.where(bert)[0], sea.beings[anna]["gold"]), ("Millbrook", "Millbrook", 49))

    def test_who_comes_back_too_late_is_brought_ashore(self):
        """Their game broke down at sea, and when they are there again the voyage is over"""
        sea, anna, _ = self.start(*self.DECK)
        sea.does(anna, "Port Elm")
        sea.passes(5)
        ship = sea.beings[anna]["area"]
        sea.beings[anna] |= {"area": NOBODY, "pc": False}
        sea.passes(120)
        sea.beings[anna] |= {"area": ship, "pc": True}
        self.assertEqual(str(load_gff(sea.files["themerrygull.are"])[0]["OnEnter"]), "au_sail")
        sea.script("au_sail", ship, ENTERS, who=anna)
        sea.passes(5)
        self.assertEqual(sea.where(anna)[0], "Port Elm")

    def owns(self, *said, **about):
        sea, anna, bert = self.start(*self.OWN, *said, **about)
        sea.does(anna, "buy a ship: the Merry Gull", "Here is the gold")
        return sea, anna, bert

    def test_a_ship_of_one_s_own(self):
        sea, anna, _ = self.start(*self.OWN)
        self.assertIn("She costs 500 gold", sea.does(anna, "buy a ship: the Merry Gull"))
        self.assertIn("She is yours, captain!", sea.chooses(anna, "Here is the gold."))
        self.assertEqual(sea.beings[anna]["gold"], 500)
        sea.chooses(anna, "Take me aboard the Merry Gull.")
        sea.passes(5)
        self.assertEqual(sea.where(anna)[0], "The Merry Gull")
        said, answers = sea.asks(anna)
        self.assertEqual((said, answers), ("We lie in Millbrook. Where do we sail, captain?", ["Set course for Port Elm.", "Set course for the Isle.", "Out to the open sea.", "I want to go ashore."]))
        self.assertIsNone(sea.chooses(anna, "Set course for the Isle."))
        sea.passes(60)
        self.assertEqual(sea.where(anna)[0], "The Merry Gull")  # it is hers: she goes ashore when she likes
        self.assertIn("We lie in the Isle", sea.asks(anna)[0])
        sea.chooses(anna, "I want to go ashore.")
        sea.passes(5)
        self.assertEqual(sea.where(anna)[0], "The Isle")

    def test_it_is_still_hers_after_a_restart(self):
        sea, anna, _ = self.owns()
        sea.does(anna, "Take me aboard")
        sea.passes(5)
        sea.does(anna, "Set course for Port Elm")
        sea.passes(60)
        again = Server(sea.files, sea.base, sea.clock + 99).seal()
        again.stands(again.ANNA, "Millbrook")
        self.assertIn("Your Merry Gull lies in Port Elm.", again.asks(again.ANNA)[0])
        again.stands(again.ANNA, "Port Elm")
        self.assertIn("Take me aboard the Merry Gull.", again.asks(again.ANNA)[1])
        again.stands(again.BERT, "Port Elm")
        self.assertNotIn("Take me aboard the Merry Gull.", again.asks(again.BERT)[1])

    def test_friends_come_aboard_and_may_steer(self):
        sea, anna, bert = self.owns()
        self.assertFalse([one for one in sea.asks(bert)[1] if "aboard" in one])
        sea.parties = {anna: 1, bert: 1}
        sea.does(bert, "Take me aboard the Merry Gull of Anna")
        sea.passes(5)
        self.assertEqual(sea.where(bert)[0], "The Merry Gull")
        self.assertIn("Set course for Port Elm.", sea.asks(bert)[1])
        sea.parties = {}
        self.assertEqual(sea.asks(bert)[1], ["I want to go ashore."])

    def test_two_owners_have_two_ships_and_each_its_cabins(self):
        sea, anna, bert = self.start(*self.OWN)
        up, down = sea.door("The Merry Gull", "HATCH", "Below", "STAIRS")
        sea.seal()
        for who in (anna, bert):
            sea.does(who, "buy a ship", "Here is the gold", "Take me aboard")
            sea.passes(5)
        ships = [sea.beings[who]["area"] for who in (anna, bert)]
        self.assertNotEqual(*ships)
        self.assertEqual(sea.ways[up], down)
        hatch = sea.in_it(ships[1], "HATCH")
        cabins = sea.beings[sea.ways[hatch]]["area"]
        self.assertNotEqual(cabins, sea.area("Below"))
        self.assertEqual(sea.ways[sea.ways[hatch]], hatch)
        for who, ship, below in ((anna, ships[0], sea.area("Below")), (bert, ships[1], cabins)):  # below the deck one hears what is called out, and can ask where they are
            sea.beings[who]["area"] = ship
            sea.does(who, "Set course for Port Elm")
            sea.beings[who]["area"] = below
        sea.passes(60)
        self.assertIn("Land ahead", sea.heard(anna))
        self.assertIn("Land ahead", sea.heard(bert))

    PIRATES = (*OWN, "the pirates of the Black Wake attack every voyage")

    def test_pirates(self):
        sea, anna, bert = self.start(*self.PIRATES, before=Written.PIRATES)
        sea.does(anna, "Port Elm")
        sea.passes(5)
        ship = sea.beings[anna]["area"]
        sea.dice = [0, 99, 0]
        sea.passes(45)
        self.assertIn("The Black Wake comes alongside, with ropes and hooks! To arms!", sea.heard(anna))
        pirates = [who for who in sea.here(ship) if sea.beings[who]["name"] == "Pirate"]
        self.assertEqual(len(pirates), 2)  # the third waits on their own deck
        self.assertIn("The Black Wake lies alongside.", sea.asks(anna)[0])
        rope = sea.in_it(ship, "AU_PLANK")
        self.assertEqual(sea.beings[rope]["name"], "Over to the Black Wake")
        sea.script("au_sail", rope, 9012, who=anna)
        wake = sea.beings[anna]["area"]
        self.assertEqual((sea.beings[wake]["code"], wake != sea.area("The Black Wake")), ("theblackwake", True))
        left = [who for who in sea.here(wake) if sea.beings[who]["name"] == "Pirate"]
        self.assertEqual(len(left), 1)
        for who in (*pirates, *left):
            sea.beings[who]["dead"] = True
        sea.passes(120)
        self.assertEqual(sea.beings[anna]["area"], wake)  # nobody leaves without her
        sea.script("au_sail", sea.in_it(wake, "AU_PLANK"), 9012, who=anna)
        sea.passes(80)
        self.assertIn("The ropes are cut. The Black Wake falls behind.", sea.heard(anna))
        sea.passes(60)
        self.assertEqual(sea.where(anna)[0], "Port Elm")
        sea.passes(200)
        self.assertNotIn(wake, sea.beings)
        self.assertFalse([who for who in sea.beings if sea.beings[who]["tag"] == "AU_PLANK"])

    def both_at_sea(self):
        sea, anna, bert = self.start(*self.OWN)
        for who in (anna, bert):
            sea.does(who, "buy a ship", "Here is the gold", "Take me aboard")
            sea.passes(5)
            sea.does(who, "Out to the open sea")
        sea.passes(7)
        return sea, anna, bert

    def test_players_board_each_other(self):
        sea, anna, bert = self.both_at_sea()
        self.assertIn("Nothing but water", sea.asks(anna)[0])
        sea.does(anna, "Lay us alongside the Merry Gull")
        self.assertIn("comes alongside, with ropes and hooks!", sea.heard(bert))
        ships = [sea.beings[who]["area"] for who in (anna, bert)]
        sea.does(anna, "Take me across")
        sea.passes(5)
        self.assertEqual(sea.beings[anna]["area"], ships[1])
        self.assertEqual(sea.asks(anna)[1], ["Take me across."])  # she isn't the captain here
        sea.does(bert, "Cut the ropes!")
        sea.passes(13)
        self.assertNotIn("The ropes are cut", sea.heard(bert))  # who was caught needs longer
        sea.passes(24)
        self.assertIn("The ropes are cut", sea.heard(bert))
        self.assertEqual(sea.beings[anna]["area"], ships[1])  # she stays where she is
        self.assertNotIn("Take me across.", sea.asks(anna)[1])
        sea.beings[anna]["area"] = ships[0]
        self.assertIn("too far away", sea.does(anna, "Lay us alongside"))  # and gets away for a while

    def test_nobody_is_boarded_unless_somebody_said_so(self):
        sea, anna, bert = self.both_at_sea()
        sea.vars[sea.module, "AU_SAIL_BOARD"] = 0
        self.assertFalse([one for one in sea.asks(anna)[1] if "alongside" in one])

    def test_an_empty_ship_sails_home(self):
        sea, anna, bert = self.both_at_sea()
        ship = sea.beings[anna]["area"]
        sea.stands(anna, "Port Elm")
        self.assertIn("Your Merry Gull is at sea.", sea.asks(anna)[0])
        sea.passes(150)
        self.assertEqual(sea.vars[ship, "AU_SEA_STATE"], 0)
        self.assertIn("Your Merry Gull lies in Millbrook.", sea.asks(anna)[0])

    def test_a_storm(self):
        sea, anna, _ = self.start(*self.DECK, "every voyage goes through a storm")
        sea.dice = [99, 0]
        sea.does(anna, "Port Elm")
        sea.passes(5)
        ship = sea.beings[anna]["area"]
        sea.passes(24)
        self.assertEqual(sea.weather[ship], 1)
        sea.passes(60)
        self.assertEqual(sea.weather[ship], -1)
        self.assertIn("The storm is over.", sea.heard(anna))
        self.assertEqual(sea.where(anna)[0], "Port Elm")

    def test_where_no_area_can_be_copied(self):
        """An old game, or our own toolset: the ship as it was built does it for one at a time"""
        sea, anna, bert = self.start(*self.DECK)
        sea.copies = False
        for who in (anna, bert):
            sea.does(who, "Port Elm")
            sea.passes(20)
        self.assertEqual((sea.where(anna)[0], sea.where(bert)[0]), ("The Merry Gull", "Port Elm"))


if __name__ == "__main__":
    unittest.main()
