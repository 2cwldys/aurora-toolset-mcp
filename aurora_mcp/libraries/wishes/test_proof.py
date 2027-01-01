"""Tests of whether those who are asked for stand there as it was said. People, clothes and colors are made up, neither the game nor the toolset is needed"""
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import shelf

shelf.load()
import asked  # noqa: E402  the shelf knows where it stands
import proof  # noqa: E402

SHADES = [(150, 20, 20), (20, 30, 160), (240, 240, 240), (60, 60, 60)]  # red, blue, white and dark gray
CHEST, HAND = 2, 16


def item(name, slot, color=None):
    return gff.Struct(slot, LocalizedName=creatures.text(name), BaseItem=gff.Int(16 if slot == CHEST else 1), **({"Cloth1Color": gff.Byte(color)} if color is not None else {}))


def somebody(name, worn=(), race=6, sex=0, hair=0, head=1, **more):
    return gff.Struct(4, FirstName=creatures.text(name), Tag=gff.CExoString("X"), TemplateResRef=gff.ResRef(name.replace(" ", "_").lower()[:16]), Race=gff.Byte(race), Gender=gff.Byte(sex), Color_Hair=gff.Byte(hair),
                      Appearance_Head=gff.Byte(head), Equip_ItemList=gff.List([*worn]), **more)


def area(*people):
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    root["Creature List"] = gff.List([*people])
    gff.write(out, root, b"GIT ")
    return out.getvalue()


def blueprint(comment):
    out = io.BytesIO()
    gff.write(out, gff.Struct(0xFFFFFFFF, Comment=gff.CExoString(comment)), b"UTC ")
    return out.getvalue()


class Proof(unittest.TestCase):
    def setUp(self):
        table = {1: {"label": "longsword"}, 10: {"label": "halberd"}, 16: {"label": "armor"}}
        for what, name, does in ((asked, "rows", lambda: ()), (proof.colors, "seen", lambda layer, haks=(): SHADES), (proof.wardrobe, "base_items", lambda haks=(): table),
                                 (proof.faces, "words_of", lambda body, number: frozenset(["beard"] if number == 5 else ["short"]))):
            here = mock.patch.object(what, name, does)
            here.start()
            self.addCleanup(here.stop)

    def states(self, wish, *people, **files):
        files = {"hall.git": area(*people), **{name.replace("__", "."): data for name, data in files.items()}}
        return [(one.words, one.state) for one in demands.checked(demands.heard(wish), files, ("hall",)) if one.kind]

    def test_a_patrol_is_counted_by_its_members(self):
        """ "A patrol waits at the gate": three guards stood there, and nobody was called Patrol"""
        self.assertEqual(proof.members("a patrol"), ["three guards"])
        self.assertEqual(proof.members("a guard"), [])
        self.assertEqual(dict(self.states("A hall. A patrol waits there.", *[somebody("Guard") for _ in range(3)]))["A patrol"], demands.THERE)
        self.assertNotEqual(dict(self.states("A hall. A patrol waits there.", somebody("Guard")))["A patrol"], demands.THERE)

    def test_a_bigger_one_is_a_second_kind_of_them(self):
        bears = [gff.Struct(4, FirstName=creatures.text("Bear"), Tag=gff.CExoString("BEAR"), TemplateResRef=gff.ResRef(code), Race=gff.Byte(8)) for code in ("bear", "bear", "bear2")]
        with mock.patch.object(asked, "rows", lambda: [{"path": ["Animals", "Bear"], "resref": "bear", "tab": "Standard"}]):
            for some, state in ((bears[:2], demands.MISSING), (bears, demands.THERE)):
                self.assertIn(("a bigger one", state), self.states("Two bears and a bigger one guard a cave", *some))

    def test_others_can_ask_who_is_meant(self):
        files = {"hall.git": area(somebody("King Harald"), somebody("The King's Guard"), somebody("Anna", sex=1))}
        self.assertEqual([creatures.called(one) for _, one in demands.meant("the king", files, ("hall",))], ["King Harald"])
        self.assertEqual(proof.meant_by("the long table", files, ("hall",)), [])

    def why(self, wish, *people):
        return " ".join(one.why for one in demands.checked(demands.heard(wish), {"hall.git": area(*people)}, ("hall",)) if one.kind)

    def test_how_many_are_there(self):
        guards = [somebody(f"Guard {n}") for n in range(3)]
        self.assertEqual(self.states("three guards", *guards), [("three guards", "there")])
        self.assertEqual(self.states("three guards", *guards[:2]), [("three guards", "missing")])
        self.assertIn("only 2 of 3", self.why("three guards", *guards[:2]))
        self.assertEqual(self.states("no guards", *guards[:1]), [("no guards", "wrong")])
        self.assertEqual(self.states("remove the old dwarf", somebody("Old Tom", race=0)), [("remove the old dwarf", "wrong")])
        self.assertEqual(self.states("no guards"), [("no guards", "there")])
        self.assertEqual(self.states("a king", somebody("King Tom"), somebody("King Bob")), [("a king", "wrong")])

    def test_ten_more_are_counted_with_those_before(self):
        wish = "Three guards stand there. Two more sleep"
        guards = [somebody(f"Guard {n}") for n in range(5)]
        state = lambda *some: dict(self.states(wish, *some)).get("Two more")
        self.assertEqual((state(*guards), state()), (demands.THERE, demands.MISSING))

    def test_a_turban_is_part_of_the_head(self):
        """"A turban" was left over, and "a white robe and a red turban" laid a turban on the ground. A veil was there as soon as somebody wore any clothes"""
        coat, heads = item("Coat", 2), {14: ["turban", "moustache"], 6: ["short", "headband"]}
        self.enterContext(mock.patch.object(proof.faces, "words_of", lambda body, number: frozenset(heads.get(number, ["short"]))))
        for wish, head, state in (("a merchant with a turban", 14, "there"), ("a merchant with a turban", 1, "wrong"), ("a merchant in a red turban", 14, "open"), ("a sailor with a headband", 6, "there"), ("a merchant with a veil", 1, "wrong")):
            self.assertEqual(self.states(wish, somebody(wish.split()[1].title(), [coat], head=head))[1][1], state, wish)
        self.assertEqual([one.kind for one in demands.heard("A yard. A merchant in a white robe and a red turban stands there.") if "turban" in one.words], ["looks"])

    def test_a_hat_that_belongs_to_the_head_and_a_lamp_that_is_a_torch(self):
        """The game has heads with a hat or a hood on them, and no lantern for a hand"""
        with mock.patch.object(proof.faces, "words_of", lambda body, number: frozenset(["hood"] if number == 2 else ["short"])):
            self.assertEqual([self.states("a guard in a hood", somebody("Guard", head=head))[1][1] for head in (2, 1)], ["there", "wrong"])
        with mock.patch.object(proof.wardrobe, "base_items", lambda haks=(): {1: {"label": "torch"}, 16: {"label": "armor"}}):
            self.assertEqual(self.states("a guard with a lantern", somebody("Guard", [item("Torch", HAND)]))[1], ("a lantern", "there"))
        with mock.patch.object(proof.growths, "on_a_head", lambda fields, haks=(): {"crown"}):
            self.assertEqual(self.states("a king with a crown", somebody("King"))[1], ("a crown", "there"))

    def test_a_kings_guard_is_no_king(self):
        """Neither by a name nor by the sentence that somebody was made from"""
        self.assertEqual(self.states("the king", somebody("The King's Guard")), [("the king", "missing")])
        self.assertEqual(self.states("the king", somebody("Mary"), mary__utc=blueprint("make_person: Mary: a maid who serves the king")), [("the king", "missing")])
        self.assertEqual(self.states("a maid", somebody("Mary", sex=1), mary__utc=blueprint("make_person: Mary: a maid who serves the king")), [("a maid", "there")])

    def test_somebody_behind_each_stall_is_who_the_call_names(self):
        """Eight merchants stood behind eight stalls, and "only 1 of 8" was there: only one of them was called a merchant"""
        wish = "A market square: two stalls with fish and bread, each with somebody behind it who sells them."
        for names, state in ((("Fishmonger", "Baker"), demands.THERE), (("Fishmonger", "Fishmonger"), demands.MISSING), (("Baker",), demands.MISSING), ((), demands.MISSING)):
            self.assertIn(("somebody", state), self.states(wish, *map(somebody, names)), names)
        self.assertIn("Baker: nobody there is called so", self.why(wish, somebody("Fishmonger")))

    def test_a_group_is_there_with_those_it_consists_of(self):
        """Nobody is called "choir": of "a choir of four" four singers stand there, and nobody was found again"""
        singers, family = [somebody("Singer")] * 4, [somebody("Man"), somebody("Woman", sex=1), somebody("Child"), somebody("Child")]
        for wish, people, state in (("a choir of four", singers, demands.THERE), ("a choir of four", singers[:3], demands.MISSING), ("a choir", singers, demands.THERE), ("a choir", singers[:1], demands.MISSING),
                                    ("a family of four", family, demands.THERE), ("a family of four", family[:2], demands.MISSING), ("a patrol of six", [somebody("Guard")] * 6, demands.THERE)):
            self.assertEqual(self.states(wish, *people), [(wish, state)], (wish, len(people)))

    def test_her_son_stands_there_by_his_name(self):
        wish = "Marta begs the player to find her son Pim and pays 100 gold for it"
        self.assertIn(("her son Pim", "there"), self.states(wish, somebody("Pim")))
        self.assertIn(("her son Pim", "missing"), self.states(wish, somebody("Tom")))
        wish = f"Marta, a stout woman with red hair, stands behind the bar. {wish}"  # in this one his call was "a son Pim stands beside the Marta", and he was missing for ever
        self.assertIn(("her son Pim", "there"), self.states(wish, somebody("Pim")))

    def test_whoever_is_named_is_meant(self):
        """"The accused, a thin boy named Wick": he stood there as Wick, and all that was asked of the accused was missing"""
        self.assertEqual([one[0] for one in proof.meant_by("The accused, a thin boy named Wick", {"hall.git": area(somebody("Wick"), somebody("Tom"))}, ("hall",))], ["hall"])
        self.assertEqual(proof.meant_by("The accused, a thin boy named Wick", {"hall.git": area(somebody("Tom"))}, ("hall",)), [])

    def test_whoever_shall_ride_sits_on_that_horse(self):
        table = proof.hakbox.Table(b"2DA V2.0\n\n   LABEL\n" + b"".join(b"%d \"%s\"\n" % (n, b"Horse, Black, saddle" if n == 16 else b"Devil") for n in range(17)))
        rider, walker = ({"Phenotype": gff.Int(kind), "Tail_New": gff.Dword(tail)} for kind, tail in ((3, 16), (0, 0)))
        with mock.patch.object(proof.hakbox, "read_table", lambda name, haks=(): (table, "")):
            for words, fields, found in (("rides a black horse", rider, (True, "")), ("on a brown horse", rider, (False, "rides a black horse with a saddle")), ("rides", walker, (False, "on foot"))):
                self.assertEqual(proof.looks_so(words, ("guard", somebody("Guard", **fields), {}), ()), found, words)
        self.assertEqual(self.states("two mounted guards", somebody("Guard", **rider), somebody("Guard", **walker))[0][1], "wrong")

    def test_what_the_game_has_under_another_name(self):
        """A wig is hair, a crook is a staff, and whoever has one eye wears a patch"""
        table = {50: {"label": "quarterstaff"}, 16: {"label": "armor"}}
        with mock.patch.object(proof.wardrobe, "base_items", lambda haks=(): table):
            staff = gff.Struct(HAND, LocalizedName=creatures.text("Old Friend"), BaseItem=gff.Int(50))
            self.assertEqual(self.states("a guard with a crook", somebody("Guard", [staff]))[1], ("a crook", "there"))
        self.assertEqual([proof.looks_so("a white wig", ("judge", somebody("Judge", hair=row), {}), ())[0] for row in (2, 1)], [True, False])
        self.assertEqual([proof.looks_so(words, ("maid", somebody("Maid", hair=row), {}), ())[0] for words in ("white braids", "a white bun") for row in (2, 1)], [True, False] * 2)
        with mock.patch.object(proof.faces, "words_of", lambda body, number: frozenset(["eyepatch"] if number == 7 else ["short"])):
            self.assertEqual([proof.looks_so("She has one eye", ("x", somebody("Olda", head=head), {}), ())[0] for head in (7, 1)], [True, False])
        brooch = gff.Struct(512, LocalizedName=creatures.text("Silver Brooch"), BaseItem=gff.Int(19))
        self.assertIn(proof.looks_so("a brooch at her collar", ("x", somebody("Olda"), {512: ("silver brooch", brooch), 2: ("green dress", brooch)}), ())[0], (True,))

    def test_race_sex_and_build(self):
        self.assertEqual(self.states("a dwarf guard", somebody("Guard", race=0)), [("a dwarf guard", "there")])
        self.assertIn("Guard is no dwarf", self.why("a dwarf guard", somebody("Guard")))
        self.assertIn("is a man", self.why("a queen", somebody("Queen Ann")))
        self.assertIn("is not fat", self.why("a fat guard", somebody("Guard")))
        self.assertEqual(self.states("a fat guard", somebody("Guard", Phenotype=gff.Int(2))), [("a fat guard", "there")])

    def test_what_no_file_tells_is_said(self):
        self.assertIn("no file tells whether they are loyal", self.why("a loyal guard", somebody("Guard")))

    def test_one_of_them_is_enough_where_one_is_asked_for(self):
        """The check wanted a sword for each of the three guards"""
        wish, sword = "Three guards stand at the gate. One of them holds a sword.", item("Longsword", 16, 1)
        for armed, state in ((1, "there"), (0, "wrong")):
            self.assertIn(("One of them holds a sword", state), self.states(wish, *[somebody("Guard", [sword] if n < armed else []) for n in range(3)]))

    def test_clothes_by_color_and_kind(self):
        wish = "two guards in red"
        red, blue = item("Outfit", CHEST, 0), item("Outfit", CHEST, 1)
        self.assertEqual(self.states(wish, somebody("Guard 1", [red]), somebody("Guard 2", [red])), [("two guards", "there"), ("red", "there")])
        self.assertEqual(self.states(wish, somebody("Guard 1", [red]), somebody("Guard 2", [blue])), [("two guards", "there"), ("red", "wrong")])
        self.assertIn("Guard 2: outfit isn't red", self.why(wish, somebody("Guard 1", [red]), somebody("Guard 2", [blue])))
        self.assertEqual(self.states("a guard in plate armor", somebody("Guard", [item("Silk Robe", CHEST, 0)]))[1], ("plate armor", "wrong"))
        self.assertEqual(self.states("a guard in red robes", somebody("Guard", [item("Full Plate", CHEST, 0)]))[1], ("red robes", "wrong"))
        self.assertEqual(self.states("a guard in a red cloak", somebody("Guard", [red]))[1], ("a red cloak", "wrong"))  # a red outfit is no cloak

    def test_a_patch_of_ours_and_a_scarf(self):
        """A child with one eye had two and nobody said so, and a yellow dress passed for a yellow scarf"""
        looks = lambda words, wears=(), **more: proof.looks_so(words, ("x", somebody("Olda", head=1, **more), dict(wears)), ())[0]
        with mock.patch.object(proof.growths, "on_a_head", lambda fields, haks: {"eye"}):
            self.assertIs(looks("one eye"), True)
        self.assertIs(looks("one eye", Appearance_Type=gff.Word(241)), False)
        dress = {2: ("yellow dress", {})}
        self.assertEqual([looks("a yellow dress", dress), looks("a yellow scarf", dress), looks("a yellow scarf", {512: ("yellow scarf", {})})], [True, False, True])

    def test_weapons_beards_and_hair(self):
        self.assertEqual(self.states("a guard with a longsword", somebody("Guard", [item("Old Friend", HAND)]))[1], ("a longsword", "there"))  # by what it is, not only by its name
        self.assertIn("holds old friend", self.why("a guard with a halberd", somebody("Guard", [item("Old Friend", HAND)])))
        self.assertEqual(self.states("a guard with a white beard", somebody("Guard", head=5, hair=2))[1], ("a white beard", "there"))
        self.assertIn("a head without beard", self.why("a guard with a white beard", somebody("Guard", head=1, hair=2)))
        self.assertIn("hair is red", self.why("a guard with a white beard", somebody("Guard", head=5, hair=0)))

    def test_hair_has_the_color_that_these_words_get(self):
        """Marta got the red of the game's chart, a reddish brown, and then "hair is brown" was said to be wrong"""
        with mock.patch.object(proof.colors, "seen", lambda layer, haks=(): [(120, 80, 40)] * 176):  # all of it looks brown
            self.assertEqual([self.states("a guard with red hair", somebody("Guard", hair=row))[1][1] for row in (proof.colors.HAIR["red"], 3)], ["there", "wrong"])

    def test_what_belongs_to_nobody_is_missing_too(self):
        self.assertEqual(self.states("a guard in red"), [("a guard", "missing"), ("red", "missing")])

    def test_everybody_has_clothes(self):
        dressed, bare = somebody("Guard", [item("Outfit", CHEST, 0)]), somebody("Cook")
        self.assertEqual(self.states("a guard and a cook, and do their clothes", dressed, bare)[-1], ("clothes", "wrong"))

    def test_scars_can_not_be_told_from_files(self):
        """So the demand stays open, and doesn't count as met"""
        self.assertEqual(self.states("a guard with a scar", somebody("Guard"))[1], ("a scar", "open"))


if __name__ == "__main__":
    unittest.main()
