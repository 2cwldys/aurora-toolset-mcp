"""Tests of what lies in a chest by chance: what the words mean, what is written into the thing, and that the script draws what they say. The script is compiled from its source and run here, without the game,
by the machine of the library "life". """
import hashlib
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "libraries" / "life")]  # the engine, and the library with the machine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import bychance  # noqa: E402
import fieldbook  # noqa: E402
import filenames  # noqa: E402
import parcel  # noqa: E402
import release  # noqa: E402
import terrain  # noqa: E402
import test_scripts  # noqa: E402
import test_smallgame  # noqa: E402
import uses  # noqa: E402
from module_check import load_gff, packed, scripts_of, variables_of, with_variables  # noqa: E402
from nwn import gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

OPENED, BROKEN, DIES = 9008, 9002, 5010
SCRIPT = bychance.SCRIPT


def source(name):
    file = bychance.SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Chest(test_scripts.World):
    """draws: what Random gives, one after the other, and 0 when they are used up"""
    def __init__(self, *draws, kind=64, **variables):
        test_scripts.built.setdefault(SCRIPT, Compiler(source, debug_info=True).compile(f"{SCRIPT}.nss")[:2])
        super().__init__({"vars": {f"AU_CHANCE_{name}": value for name, value in variables.items()}})
        self.draws, self.kind, self.asked = [*draws], kind, []

    def Random(self, most):
        self.asked.append(most)
        return min(self.draws.pop(0) if self.draws else 0, most - 1)

    def GetObjectType(self, who):
        return self.kind

    def CreateItemOnObject(self, code, who, many, _):
        self.did.append(("lies", code, many))
        self.beings[item := Object(100 + len(self.beings))] = {"name": code}
        self.beings[who]["items"].append(item)
        return item

    def GetFirstItemInInventory(self, who):
        return (self.beings[who]["items"] or [test_scripts.NOBODY])[0]

    def lies(self, event=OPENED):
        return [one[1:] for one in self.happens(event, SCRIPT) if one[0] == "lies"]


class Draws(unittest.TestCase):
    def test_each_thing_comes_as_often_as_it_stands_there(self):
        self.assertEqual([Chest(n, ITEMS="ruby ruby potion").lies() for n in range(3)], [[("ruby", 1)], [("ruby", 1)], [("potion", 1)]])
        self.assertEqual(Chest(1, 1, ITEMS="ruby potion", MANY=2).lies(), [("potion", 1)] * 2, "each draw is from the whole list")
        self.assertEqual(Chest(0, 2, 1, ITEMS="ruby potion scroll", MANY=3).lies(), [("ruby", 1), ("scroll", 1), ("potion", 1)])

    def test_half_of_the_time_nothing_is_there(self):
        self.assertEqual(Chest(49, 1, 50, ITEMS="ruby potion", MANY=2, IN=50).lies(), [("potion", 1)])

    def test_gold_is_at_least_half_and_at_most_all_of_it(self):
        self.assertEqual((Chest(0, GOLD=100).lies(), Chest(50, GOLD=100).lies(), Chest(0, GOLD=1).lies()), ([("nw_it_gold001", 100)], [("nw_it_gold001", 50)], [("nw_it_gold001", 1)]))

    def test_a_chest_is_filled_once_and_again_only_when_it_was_emptied(self):
        once, again = Chest(ITEMS="ruby"), Chest(ITEMS="ruby", AGAIN=600)
        self.assertEqual((once.lies(), once.lies(), once.lies(BROKEN)), ([("ruby", 1)], [], []))
        self.assertEqual((again.lies(), again.lies()), ([("ruby", 1)], []))
        again.passes(601)
        self.assertEqual(again.lies(), [], "what was left lies there still")
        again.passes(601)
        again.beings[again.me]["items"].clear()
        self.assertEqual(again.lies(), [("ruby", 1)])

    def test_what_stood_there_before_runs_first_with_its_own_event(self):
        for event, name in ((OPENED, "creaks"), (BROKEN, "bursts")):
            chest = Chest(ITEMS="ruby", OPEN="creaks", DEATH="bursts")
            chest.ExecuteScript = lambda script, who, chest=chest: chest.did.append(("ran", script))
            self.assertEqual([one[:2] for one in chest.happens(event, SCRIPT)][:2], [("ran", name), ("lies", "ruby")])

    def test_what_a_dead_one_leaves_can_be_picked_up(self):
        dead = Chest(ITEMS="ruby", GOLD=10, kind=1)
        did = dead.happens(DIES, SCRIPT)
        self.assertEqual([one[0] for one in did], ["lies", "SetDroppableFlag", "lies", "SetDroppableFlag"])
        self.assertTrue(all(one[2] == 1 for one in did if one[0] == "SetDroppableFlag"))

    def test_the_file_is_what_the_source_says(self):
        rows = dict(line.split() for line in (bychance.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if not line.startswith("#"))
        self.assertEqual(rows.get(SCRIPT), hashlib.sha256(source(f"{SCRIPT}.nss")).hexdigest(), "The source was changed: compile it and put its fingerprint into compiled.txt, see libraries/life/scripts")
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):
            self.skipTest("needs the installed game")
        find = lambda name: nwscript if name == "nwscript.nss" else source(name)
        self.assertEqual(Compiler(find, debug_info=False).compile(f"{SCRIPT}.nss")[0], (bychance.SCRIPTS / f"{SCRIPT}.ncs").read_bytes())


class Words(unittest.TestCase):
    def setUp(self):
        self.on = fieldbook.On({})
        ways = {"ruby": "Ruby", "nw_it_mpotion001": "Healing Potion"}
        self.enterContext(base.mock.patch.object(fieldbook, "things_in", lambda said, on: [(next((code for code, name in ways.items() if part.split(" x")[0].strip().lower() in (code, name.lower())), None) or self.fail(part), {},
                                                                                         int((part.split(" x") + ["1"])[1]), set()) for part in (one.strip() for one in said.replace(";", ",").split(",")) if part]))
        self.enterContext(base.mock.patch.object(fieldbook, "by_name", lambda codes, kind, on: {code: ways.get(code, code) for code in codes}))

    def test_a_sentence_says_all_of_it_in_any_order(self):
        whole = {"items": [("ruby", 3), ("nw_it_mpotion001", 1)], "many": 2, "in": 50, "gold": 100, "again": 20}
        for said in ("2 of: Ruby x3, Healing Potion; in 50 %; up to 100 gold; again after 20 minutes", "two of ruby x3, healing potion, up to 100 gold, in 50 percent of the cases, filled again after 20 min"):
            with self.subTest(said):
                self.assertEqual(bychance.understood(said, self.on), whole)
        self.assertEqual(bychance.understood("Ruby", self.on), {"items": [("ruby", 1)], "many": 1, "in": 100, "gold": 0, "again": 0})
        self.assertEqual(bychance.understood("up to 30 gold", self.on)["gold"], 30)
        self.assertIsNone(bychance.understood("none", self.on))
        for said, why in (("11 of: Ruby", "at most 10"), ("0 of: Ruby", "at least 1"), ("Ruby x21", "at most 20"), ("in 50 %", "needs items"), ("Ruby; in 101 %", "at most 100")):
            with self.subTest(said), self.assertRaisesRegex(ValueError, why):
                bychance.understood(said, self.on)

    def test_it_is_written_into_the_chest_and_read_back_and_taken_off(self):
        chest = gff.Struct(9, Tag=gff.CExoString("CHEST"), HasInventory=gff.Byte(0), Useable=gff.Byte(0), Static=gff.Byte(1), OnOpen=gff.ResRef("creaks"))
        said = "2 of: Ruby x3, Healing Potion; in 50 %; up to 100 gold; again after 20 minutes"
        files, told = bychance.put("placeable", chest, "Chest", said, self.on)
        self.assertEqual({*files}, {"au_bychance.nss", "au_bychance.ncs"})
        self.assertEqual(told, [f"In Chest by chance: {said}", "Chest can be opened now", "LOOK: its script creaks still runs, too. If that one fills it as well, there is more in it"])
        self.assertEqual((scripts_of(chest, "OnOpen"), scripts_of(chest, "OnDeath")), (["au_bychance", "creaks"], ["au_bychance"]))
        self.assertEqual((variables_of(chest)["AU_CHANCE_ITEMS"], int(chest["Static"]), int(chest["Useable"])), ("ruby ruby ruby nw_it_mpotion001", 0, 1))
        self.assertEqual(bychance.told(bychance.now(chest, self.on)), said)
        bychance.put("placeable", chest, "Chest", "Ruby", self.on)  # what isn't said any more is gone
        self.assertEqual(bychance.told(bychance.now(chest, self.on)), "1 of: Ruby")
        self.assertEqual(bychance.put("placeable", chest, "Chest", "none", self.on), ({}, ["Nothing lies in Chest by chance any more"]))
        self.assertEqual((scripts_of(chest, "OnOpen"), scripts_of(chest, "OnDeath"), variables_of(chest), bychance.now(chest, self.on)), (["creaks"], [], {}, None))

    def test_a_variable_that_holds_something_else_hides_no_chest(self):
        """Somebody wrote "two" into it by hand, and the settings of that chest didn't open any more"""
        on, both = fieldbook.On({}), {bychance.ITEMS: "nw_wswdg001", bychance.GOLD: 20}
        for values in ({bychance.MANY: "two"}, {bychance.MANY: 2.5}, {bychance.IN: "half", bychance.AGAIN: ""}):
            with self.subTest(values):
                chest = gff.Struct(9)
                with_variables(chest, both | values)
                its = bychance.now(chest, on)
                self.assertEqual((its["items"][0][0], its["many"], its["in"], its["gold"], its["again"]), ("nw_wswdg001", 1, 100, 20, 0))
        chest = gff.Struct(9)
        with_variables(chest, {bychance.ITEMS: 5, bychance.GOLD: "much"})
        self.assertIsNone(bychance.now(chest, on))

    def test_who_dies_leaves_it_once_and_gives_experience_as_before(self):
        guard = gff.Struct(4, ScriptDeath=gff.ResRef("nw_c2_default7"))
        _, told = bychance.put("creature", guard, "Guard", "Ruby; up to 10 gold", self.on)
        self.assertEqual((told, scripts_of(guard, "ScriptDeath")), (["With Guard by chance: 1 of: Ruby; up to 10 gold"], ["au_bychance", "nw_c2_default7"]))
        with self.assertRaisesRegex(ValueError, "dies only once"):
            bychance.put("creature", guard, "Guard", "Ruby; again after 5 minutes", self.on)
        with self.assertRaisesRegex(ValueError, "not in a door"):
            bychance.put("door", guard, "Gate", "Ruby", self.on)


class Named(unittest.TestCase):
    """The items stand in a variable, and whoever looks for what a thing needs only looked into its fields"""
    def setUp(self):
        chest = gff.Struct(9, Tag=gff.CExoString("CHEST"), TemplateResRef=gff.ResRef("chest"), OnOpen=gff.ResRef(SCRIPT), VarTable=gff.List())
        with_variables(chest, {bychance.ITEMS: "our_ruby our_ruby our_gem", "AU_CHANCE_OPEN": "creaks", "sFriend": "our_ruby our_gem"})
        made = lambda kind, **fields: packed(gff.Struct(0xFFFFFFFF, **fields), kind)
        self.files = {"hall.are": made(b"ARE "), "hall.git": made(b"GIT ", **{"Placeable List": gff.List([chest])}), "our_ruby.uti": made(b"UTI ", TemplateResRef=gff.ResRef("our_ruby")), "our_gem.uti": made(b"UTI "),
                      "our_coin.uti": made(b"UTI "), "creaks.nss": b"void main() {}", f"{SCRIPT}.nss": b"void main() {}"}

    def test_what_may_lie_in_it_belongs_to_it(self):
        """Whoever kept the chest in a set, or brought its area into another module, had a list of items that weren't there, and an item could be taken away without a word"""
        asked = release.references(self.files)
        self.assertEqual([asked.get(one) for one in (("uti", "our_ruby"), ("uti", "our_gem"), ("ncs", "creaks"), ("uti", "our_coin"))], [{"hall"}] * 3 + [None])
        self.assertEqual({*parcel.chosen(["hall"], self.files)}, self.files.keys() - {"our_coin.uti"})
        self.assertEqual([row[:3] for row in uses.used(self.files, "blueprint:our_gem.uti")["rows"]], [["thing:hall/placeable/0", "CHEST", "its variable AU_CHANCE_ITEMS, in hall"]])

    def test_an_item_that_gets_another_name_is_still_drawn(self):
        root = load_gff(self.files["hall.git"])[0]
        self.assertTrue(filenames.renamed(root, {"our_ruby": "our_rub2", "creaks": "creak2"}))
        has = variables_of(root["Placeable List"][0])
        self.assertEqual((has[bychance.ITEMS], has["AU_CHANCE_OPEN"], has["sFriend"]), ("our_rub2 our_rub2 our_gem", "creak2", "our_ruby our_gem"))


if __name__ == "__main__":
    unittest.main()
