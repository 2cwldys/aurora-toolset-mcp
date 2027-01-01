"""Tests of a wedding, a funeral or a feast said in one word, and of what goes with such sentences: who sits in the water, what is brought, what growls unseen. Only hearing, and no game is needed"""
import io
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import creatures
import demands
import shelf
from nwn import gff

shelf.load()
import doing  # noqa: E402  the shelf knows where they stand
import insides  # noqa: E402
import interiors  # noqa: E402
import listened  # noqa: E402
import occasions  # noqa: E402
import whereto  # noqa: E402


class Heard(unittest.TestCase):
    def heard(self, wish, kind):
        return [one for one in demands.heard(wish) if one.kind == kind]

    def lost(self, wish):
        return [one.words for one in demands.heard(wish) if not one.kind and one.state == demands.OPEN]


class Occasions(Heard):
    def lines(self, wish):
        return [json.loads(f'"{line}"').split("\n") for one in self.heard(wish, "mood") for line in re.findall(r'who="((?:[^"\\]|\\.)*)"', one.how)]

    def test_a_wedding_brings_its_people(self):
        """"A wedding in a cathedral" was an empty cathedral, and the wedding was no word that anybody knew"""
        wish = "A wedding in a cathedral."
        (bride, priest, guests), = self.lines(wish)
        self.assertEqual((bride, guests), ("a bride and a groom stand before the altar", "eight wedding guests sit in the pews"))
        self.assertIn("gives a sermon", priest)
        self.assertEqual([one.place for one in self.heard(wish, "mood")], ["Cathedral"])
        self.assertIn("flowers", next(one.how for one in self.heard(wish, "thing")))
        self.assertEqual(self.lost(wish), [])

    def test_a_tavern_has_no_altar(self):
        self.assertNotIn("altar", str(self.lines("A wedding in a tavern.")))
        self.assertIn("coffin in the middle", next(one.how for one in self.heard("A funeral in a hall.", "thing")))

    def test_a_wedding_on_the_green_brings_its_people_too(self):
        """It was an empty meadow with the name Wedding. A funeral in a graveyard was none, and its word for the mood had the whole place refused"""
        for wish, there, lines in (("A wedding on the village green.", "an arch of flowers", ("a bride and a groom stand in front of the arch", "six wedding guests stand around the bride and watch")),
                                   ("A funeral in the graveyard.", 'an oak coffin", area="AREA", next_to="the graveyard', ("six mourners in black stand around the coffin",))):
            (feast,) = self.heard(wish, "mood")
            self.assertTrue(feast.how.startswith(f'make_thing(what="{there}"'), feast.how)
            self.assertIn('"), then make_person(', feast.how)
            for line in lines:
                self.assertIn(line, self.lines(wish)[0])
            self.assertNotIn("the room", feast.how)
            place = next(one.how for one in self.heard(wish, "area"))
            self.assertRegex(place, r'rooms="a (?:village green|graveyard)"')
            self.assertNotIn("mood=", place)
            self.assertEqual(self.lost(wish), [])

    def test_whoever_is_told_of_comes_only_once(self):
        wish = "A royal wedding in a cathedral. The bride and the groom stand before the altar, and a bishop marries them."
        self.assertEqual(self.lines(wish), [["eight wedding guests sit in the pews"]])
        self.assertEqual(self.lines(wish[:-1] + ", and guests sit in the pews."), [])
        self.assertEqual(self.lost(wish), [])

    def test_all_of_them(self):
        for wish, who in (("A tavern with a feast.", "lord"), ("A trial in a courtroom.", "judge"), ("A masked ball in a palace.", "couples"), ("A coronation in a throne room.", "king"), ("A mass in a temple.", "villagers")):
            (lines,) = self.lines(wish)
            self.assertIn(who, str(lines))
            self.assertEqual(self.lost(wish), [])

    def test_a_wedding_dress_is_none(self):
        for wish in ("A merchant sells a wedding dress.", "A tavern. A cook prepares a feast for the king.", "A hall. A bard tells of a wedding in a cathedral.", "A trial of strength."):
            self.assertEqual(self.lines(wish), [], wish)

    def test_it_is_no_light(self):
        """The wedding went into mood=.. of new_area, which knows no such weather"""
        self.assertNotIn("mood=", next(one.how for one in self.heard("A wedding in a cathedral.", "room")))

    def test_who_is_missing_is_named(self):
        one, = self.heard("A wedding in a cathedral.", "mood")
        state, why = occasions.checks(one, {}, [])
        self.assertEqual(state, demands.MISSING)
        self.assertIn("a bride and a groom", why)
        self.assertEqual(occasions.checks(self.heard("A cave. It is dark.", "mood")[0], {}, []), None)

    def test_guests_in_the_pews_are_more_than_two(self):
        many = lambda wish: [one.many for one in self.heard(wish, "person")]
        self.assertEqual(many("A chapel. Guests sit in the pews."), [6])
        self.assertEqual(many("A chapel. Three guests sit in the pews."), [3])
        self.assertEqual(many("A tavern. Guests drink."), [2])


class Unseen(Heard):
    def sound(self, wish):
        return [re.search(r'what="([^"]*)', one.how)[1] for one in self.heard(wish, "mood") if one.how.startswith("make_sound")]

    def test_something_growls(self):
        self.assertEqual(self.sound("A cave. Something growls behind the boulder."), ["growling near the boulder, now and then"])
        self.assertEqual(self.sound("A house. Somebody screams."), ["screaming, everywhere, now and then"])
        self.assertEqual(set(self.sound("A mine. Something growls in the dark behind a collapsed tunnel.")), {"growling near the collapsed tunnel, now and then"})

    def test_who_can_be_seen_is_somebody(self):
        self.assertEqual(self.sound("A house. A child laughs."), [])
        self.assertEqual(len(self.sound("A house. A child cries behind the door.")), 1)

    def test_the_foreman_says_nothing_of_it(self):
        """He was a foreman who "counts nuggets, and something growls in the dark" """
        wish = "A mine. A foreman counts nuggets, and something growls in the dark."
        self.assertNotIn("growls", next(one.how for one in self.heard(wish, "person")))
        self.assertEqual([one.words for one in self.heard(wish, "person")], ["A foreman"])


class Toys(Heard):
    def test_with_what_somebody_plays(self):
        """A cat with a quill stood still, and the quill was asked for besides"""
        for wish, does in (("A room. A cat plays with a quill.", "plays with a quill"), ("A room. A child plays with a doll.", "plays with a doll"), ("A tavern. Two men play cards.", "play cards")):
            self.assertEqual([one.words for one in self.heard(wish, "doing")], [does])
            self.assertEqual(self.lost(wish), [])
        self.assertIn("sits on the ground", doing.over_it("a child plays with a doll"))

    def test_who_sleeps_over_books_sits_at_the_desk(self):
        self.assertEqual(doing.over_it("the wizard sleeps over his books"), "the wizard sleeps at the desk")


class Rails(Heard):
    def test_the_rails_of_a_mine_are_laid_with_it(self):
        """make_thing knew no shape of this name, and was asked for it three times"""
        wish = "A dwarven mine with rails and a broken cart."
        self.assertIn('rooms="a dwarven mine, rails"', self.heard(wish, "area")[0].how)
        self.assertEqual([one.words for one in self.heard(wish, "thing")], ["a broken cart"])
        self.assertEqual([one.kind for one in demands.heard("A ship. A sailor leans at the rails.") if one.words == "rails"], [])

    def test_the_moans_of_a_ghost_are_no_wind(self):
        root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
        root["SoundList"] = gff.List([gff.Struct(6, LocName=creatures.text("Moans"), Tag=gff.CExoString("S"), Sounds=gff.List([gff.Struct(0, Sound=gff.ResRef("as_pl_crptvoice1"))]))])
        gff.write(out, root, b"GIT ")
        moans = next(one for one in self.heard("A graveyard. A ghost drifts between the graves and moans.", "mood") if one.words == "moans")
        self.assertEqual(listened.checks(moans, {"yard.git": out.getvalue()}, ["yard"])[0], demands.THERE)


class BeforeIt(unittest.TestCase):
    def test_before_the_altar_is_in_front_of_it(self):
        """A coffin "before the altar" stood in a corner of the chapel"""
        self.assertEqual(whereto.in_front("a coffin before the altar"), "a coffin in front of the altar")
        self.assertEqual(whereto.in_front("before the altar"), "in front of the altar")
        for stays in ("a clock that strikes before the dawn", "a stone that says 'Kneel before the king'", "a sword from before the war"):
            self.assertEqual(whereto.in_front(stays), stays)


class Baths(Heard):
    def test_who_soaks_sits_in_the_water(self):
        self.assertIn("sits", doing.over_it("a merchant soaks in the water"))
        self.assertIn("sit", doing.over_it("two merchants bathe in the pool"))

    def test_steam_of_a_pool_is_no_fog(self):
        self.assertEqual([one.words for one in self.heard("A bathhouse with a steaming pool.", "mood")], [])
        self.assertEqual([one.words for one in self.heard("A bathhouse with a steaming pool.", "thing")], ["a steaming pool"])

    def test_a_bathhouse_has_a_bathing_hall(self):
        self.assertIn("bathing hall", insides.fitting("Bathhouse", "a bathhouse", "")[3])

    def test_it_is_known_by_what_stands_in_it(self):
        """A pool stood in the changing room, for nothing told that the other one is for bathing"""
        self.assertEqual(interiors.kind_of(["statue"] * 2 + ["bench"] * 4 + ["wardrobe", "side table", "plant"]), "bathhouse")
        self.assertNotEqual(interiors.kind_of(["side table", "wardrobe", "wardrobe", "stool", "mirror"]), "bathhouse")

    def test_mourning_and_advice(self):
        """A widow prayed "the death of her husband", and the son whom a mother mourns stood beside her"""
        for does, line in (("mourns the death of her husband", "weeps"), ("mourns at a grave", "weeps at the grave"), ("mourns her son", "weeps"), ("gives advice to adventurers", "talks")):
            wish = f"A hall. A widow {does}."
            self.assertEqual([one.words for one in self.heard(wish, "doing")], [does])
            self.assertEqual([(one.words, one.how) for one in self.heard(wish, "person")], [("A widow", f'make_person(area="AREA", who="A widow {line}")')])
            self.assertEqual(self.lost(wish), [], does)

    def test_what_is_brought(self):
        for does in ("brings towels", "brings soap and towels", "fetches bandages", "drifts between the graves", "mops up a puddle"):
            wish = f"A hall. A servant {does}."
            self.assertEqual([one.words for one in self.heard(wish, "doing")], [does])
            self.assertEqual(self.lost(wish), [], does)
        self.assertEqual(self.lost("A hall. Two maids bring fresh towels."), [])


if __name__ == "__main__":
    unittest.main()
