"""Tests of the game's own numbers in plain words, through the real server on paper: shown first, made after one yes, read back from the hak. The game in most of them is made up, so they run anywhere; with the installed
one the sentences of many users are tried on its own tables"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parent / "rules")]
sys.path.append(str(HERE.parents[2] / "local_agent"))
import test_harness as base  # noqa: E402  the first import: it sets up what the others need
import changedrows  # noqa: E402
import content  # noqa: E402
import demands  # noqa: E402
import gamechanges  # noqa: E402
import modelbox  # noqa: E402
import numbers_asked  # noqa: E402
import owntables  # noqa: E402
import paper  # noqa: E402
import recipecards  # noqa: E402
import rules  # noqa: E402
import saved  # noqa: E402  (of the local agent)
import test_smallgame  # noqa: E402
import test_spellbook  # noqa: E402
from hakbox import Table  # noqa: E402
from module_check import load_gff  # noqa: E402
from test_smallgame import table  # noqa: E402

GAME = bool(modelbox.game())
NAMES = {3000 + n: name for n, name in enumerate(("Battleaxe", "Longsword", "Armor", "Large Shield", "Helmet", "Dagger", "Quarterstaff", "Cloak", "Gem", "Arrow", "Bolt", "Bullet", "Potion", "Small Shield", "Fighter", "Wizard", "Cleric", "Fireball", "Haste", "Bless", "Cleave",
                                                 "Shield Proficiency", "Dwarf", "Elf", "Goblin", "Goblin", "Wolf", "Hide", "Lore", "Evasion"))}
TEXT = {name: number for number, name in NAMES.items()}
# what it hurts with, a die of how many sides, what it costs, times what, how many in a stack, tenths of a pound, which feat it needs
ITEMS = {"battleaxe": "1 8 10 1 1 70 ****", "longsword": "1 8 15 2 1 40 ****", "armor": "**** **** 1 1 1 10 ****", "largeshield": "**** **** 50 1 1 150 1", "helmet": "**** **** 5 1 1 10 ****", "dagger": "1 4 2 1 1 10 ****", "quarterstaff": "1 6 1 1 1 40 ****",
         "cloak": "**** **** 1 1 1 10 ****", "gem": "**** **** 1 1 10 0 ****", "arrow": "1 6 1 1 99 1 ****", "bolt": "1 8 1 1 99 1 ****", "bullet": "1 4 1 1 99 1 ****", "potions": "**** **** 5 1 10 1 ****", "smallshield": "**** **** 9 1 1 60 1"}


def tables():
    """{file: bytes}: some things of each kind, with a few numbers about them. All are made up"""
    kinds = {row.split()[0]: " ".join(row.split()[1:]) for row in test_smallgame.KINDS} | {"arrow": "WAmAr 2 0x00800 **** ****", "bolt": "WAmBo 2 0x01000 **** ****", "bullet": "WAmBu 0 0x02000 **** ****", "potions": "it_potion 0 0x00000 **** ****",
                                                                                           "smallshield": "AShSw 0 0x00020 7 ****"}
    named = lambda label, name: f"{label} {TEXT[name]}"
    title = {label: name for label, name in zip(ITEMS, NAMES.values())}
    return {
        "baseitems.2da": table("label Name ItemClass ModelType EquipableSlots WeaponWield WeaponSize InvSlotWidth InvSlotHeight NumDice DieToRoll BaseCost ItemMultiplier Stacking TenthLBS ReqFeat0 ReqFeat1 ReqFeat2 ReqFeat3 ReqFeat4",
                               *(f"{named(label, title[label])} {kinds[label]} 1 2 {numbers} **** **** **** ****" for label, numbers in ITEMS.items())),
        "classes.2da": table("Label Name Plural HitDie AttackBonusTable FeatsTable SavingThrowTable SkillsTable SkillPointBase SpellGainTable PlayerClass SpellCaster AlignRestrict AlignRstrctType InvertRestrict PreReqTable MaxLevel XPPenalty Arcane SpellTableColumn SpellcastingAbil",
                             f"{named('Fighter', 'Fighter')} **** 10 a1 cls_feat **** cls_skill 2 **** 1 0 0x00 0x0 0 **** 0 1 0 **** ****", f"{named('Wizard', 'Wizard')} **** 4 a2 cls_feat **** cls_skill 2 cls_spgn 1 1 0x00 0x0 0 **** 0 1 1 Wiz_Sorc INT",
                             f"{named('Cleric', 'Cleric')} **** 8 a2 cls_feat **** cls_skill 2 cls_spgn 1 1 0x00 0x0 0 **** 0 1 0 Cleric WIS"),
        "cls_spgn.2da": table("Level NumSpellLevels SpellLevel0 SpellLevel1 SpellLevel2 SpellLevel3 SpellLevel4", *(f"{n} {(n + 3) // 2} 3 {' '.join('2' if n >= 2 * circle - 1 else '****' for circle in range(1, 5))}" for n in range(1, 21))),
        "spells.2da": table("Label Name Bard Cleric Druid Paladin Ranger Wiz_Sorc Innate Range", f"{named('Fireball', 'Fireball')} **** **** **** **** **** 3 3 L", f"{named('Haste', 'Haste')} **** **** **** **** **** 3 3 S",
                            f"{named('Bless', 'Bless')} **** 1 **** **** **** **** 1 S"),
        "feat.2da": table("LABEL FEAT MINSTR MINDEX MINATTACKBONUS PREREQFEAT1 PREREQFEAT2 ALLCLASSESCANUSE MinLevel MinLevelClass", f"{named('Cleave', 'Cleave')} 13 **** **** **** **** 1 **** ****", f"{named('Shield_Proficiency', 'Shield Proficiency')} **** **** **** **** **** 1 **** ****",
                          f"{named('Evasion', 'Evasion')} **** **** **** **** **** 0 **** ****"),
        "racialtypes.2da": table("Label Name PlayerRace StrAdjust DexAdjust IntAdjust ChaAdjust WisAdjust ConAdjust", f"{named('Dwarf', 'Dwarf')} 1 0 0 0 -2 0 2", f"{named('Elf', 'Elf')} 1 0 2 0 0 0 -2"),
        "appearance.2da": table("LABEL STRING_REF NAME RACE MODELTYPE MOVERATE SIZECATEGORY WALKDIST RUNDIST", "Goblin_A **** a c_goba F NORM 2 1 2", "Goblin_B **** a c_gobb F NORM 2 1 2", "Dog_Wolf **** a c_wolf S FAST 3 2 4"),
        "creaturespeed.2da": table("Label Name 2DAName WALKRATE RUNRATE", "PC_Movement **** PLAYER 2.00 4.00", "Slow **** SLOW 1.25 2.50", "Normal **** NORM 1.75 3.50", "Fast **** FAST 2.25 4.50"),
        "xptable.2da": table("Level C0 C1 C2", *(f"{n} {100 + n} {200 + n} {300 + n}" for n in range(1, 21))),
        "exptable.2da": table("Level XP", *(f"{n} {n * (n - 1) * 500}" for n in range(1, 21)), "21 0xFFFFFFFF"),
        "cls_feat.2da": table("FeatLabel FeatIndex List GrantedOnLevel OnMenu", "Cleave 0 1 -1 0", "Shield 1 3 1 0"), "cls_skill.2da": table("SkillLabel SkillIndex ClassSkill", "Hide 0 1", "Lore 1 0"),
        "skills.2da": table("Label Name Untrained KeyAbility ArmorCheckPenalty AllClassesCanUse", f"{named('Hide', 'Hide')} 1 DEX 1 1", f"{named('Lore', 'Lore')} 1 INT 0 1")}


def small():
    return test_smallgame.world().with_files(tables())._replace(texts=test_smallgame.VOICES | NAMES)


def at(data, label, column):
    """What stands in the row of this name"""
    one = Table(data)
    names = next((n for n, name in enumerate(one.columns) if name.lower() == "label"), 0)
    return next(row[one.column(column)] for row in one.rows if row[names] and row[names].lower() == label.lower())


def said(answer):
    return "\n".join(str(one) for one in answer)


class OnPaper(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(small(), looks_first=True))

    def say(self, what, **more):
        return said(self.module.call("make_rule", what=what, **more))

    def cell(self, file, label, column, hak="my_things"):
        return at(self.module.haks()[hak][f"{file}.2da"], label, column)


class Sentences(OnPaper):
    def test_it_is_shown_first_and_one_yes_makes_it(self):
        shown = self.say("arrows stack to 500")
        self.assertIn("SHOWN ONLY", shown)
        self.assertIn("Arrow: 99 in one stack -> 500 in one stack", shown)
        self.assertIn('values={"Stack Size": 500}', shown)
        self.assertEqual(self.module.haks(), {})
        page = self.module.on_page()[-1]
        self.assertEqual((page["title"], page["said"], page["state"]), ("Arrow: 500 in one stack", "arrows stack to 500", "preview"))
        self.assertIn("Arrow: 99 in one stack → 500 in one stack", page["read"][0]["text"])
        done = said(self.module.yes())
        self.assertIn("Checked in my_things.hak: 1 cell of baseitems.2da is as said, and all else is as it was.", done)
        self.assertEqual([part in text for text in (shown, done) for part in ("Good to know", "To see it")], [True, True, False, True])  # nobody reads the first one twice
        self.assertEqual(self.cell("baseitems", "arrow", "Stacking"), "500")
        self.assertEqual([str(one["Mod_Hak"]) for one in load_gff(self.module.files()["module.ifo"])[0]["Mod_HakList"]], ["my_things"])

    def test_the_table_stays_one_that_the_game_reads(self):
        """The same columns, no row lost, none with another number, and nothing else is another"""
        before = small().files
        for sentence in ("arrows stack to 500", "wizards have a d6", "goblins walk faster", "half of the experience up to level 10", "fireball only from level 7", "nobody can take the feat cleave", "elves get +2 charisma"):
            with self.subTest(sentence=sentence):
                plan = gamechanges.planned(sentence, "my_things", ())
                self.assertTrue(plan.files)
                for file, data in plan.files.items():
                    old, new = Table(before[file]), Table(data)
                    self.assertEqual((new.columns, len(new.rows), new.notes, new.default), (old.columns, len(old.rows), [], old.default))
                    changed = {(n, new.columns[k]) for n, (a, b) in enumerate(zip(old.rows, new.rows)) for k in range(len(new.columns)) if a[k] != b[k]}
                    self.assertEqual(changed, {(cell.row, cell.column) for done in plan.dones for cell in done.cells if f"{cell.table.removesuffix('.2da')}.2da" == file and cell.before != cell.after})

    def test_what_many_people_say(self):
        """A sentence, and which cell is what then. (table, label, column): value"""
        for sentence, cells in {
            "Arrows should stack up to 500 please": {("baseitems", "arrow", "Stacking"): "500"},
            "arrows, bolts and bullets stack to 999": {("baseitems", one, "Stacking"): "999" for one in ("arrow", "bolt", "bullet")},
            "could you make potions weightless": {("baseitems", "potions", "TenthLBS"): "0"},
            "a longsword costs 10 gold": {("baseitems", "longsword", "BaseCost"): "5"},  # the table has it doubled
            "I'd like small shields to be usable by everybody": {("baseitems", "smallshield", "ReqFeat0"): None, ("baseitems", "largeshield", "ReqFeat0"): "1"},
            "let the long sword do d10": {("baseitems", "longsword", "NumDice"): "1", ("baseitems", "longsword", "DieToRoll"): "10"},
            "wizards have a d6 instead of a d4": {("classes", "Wizard", "HitDie"): "6", ("classes", "Fighter", "HitDie"): "10"},
            "fighters get 4 skill points a level": {("classes", "Fighter", "SkillPointBase"): "4"},
            "no experience penalty for more than one class": {("classes", one, "XPPenalty"): "0" for one in ("Fighter", "Wizard", "Cleric")},
            "make goblins walk faster": {("appearance", "Goblin_A", "MOVERATE"): "FAST", ("appearance", "Goblin_B", "MOVERATE"): "FAST", ("appearance", "Dog_Wolf", "MOVERATE"): "FAST"},
            "Fireball only from level 7": {("spells", "Fireball", "Wiz_Sorc"): "4", ("spells", "Haste", "Wiz_Sorc"): "3"},
            "let clerics cast haste as a 4th level spell": {("spells", "Haste", "Cleric"): "4", ("spells", "Haste", "Wiz_Sorc"): "3"},
            "elves get +2 charisma but -2 strength": {("racialtypes", "Elf", "ChaAdjust"): "2", ("racialtypes", "Elf", "StrAdjust"): "-2", ("racialtypes", "Elf", "DexAdjust"): "2"},
            "arows stak to 500": {("baseitems", "arrow", "Stacking"): "500"},
            "arrows stack to 500, potions weigh nothing and wizards have a d6": {("baseitems", "arrow", "Stacking"): "500", ("baseitems", "potions", "TenthLBS"): "0", ("classes", "Wizard", "HitDie"): "6"},
        }.items():
            with self.subTest(sentence=sentence):
                plan = gamechanges.planned(sentence, "my_things", ())
                self.assertEqual((plan.unclear, plan.answers), ([], []))
                self.assertEqual({(file, label, column): at(plan.files[f"{file}.2da"], label, column) for file, label, column in cells}, cells)

    def test_what_no_table_can_do_is_said_with_what_can(self):
        for sentence, answer in {"goblins look a little larger": "Scale", "fireball does more damage": "change_script", "make my game harder": "grade(", "players can't rest": "No Rest", "the sun shines longer": "Minutes/Hour", "a new portrait for players from this picture": "portrait("}.items():
            with self.subTest(sentence=sentence):
                text = self.say(sentence)
                self.assertIn(answer, text)
                self.assertNotIn("SHOWN ONLY", text)
        self.assertEqual(self.module.haks(), {})

    def test_what_is_out_of_bounds_or_missing_changes_nothing(self):
        for sentence, why in {"arrows stack to 60000": "50000", "arrows stack to -5": "1 to 50", "the dagger does 500d6 damage": "1 to 100 dice", "arrows stack": "how much", "a quiver costs 5 gold": "which item", "druids can wear metal armor": "NOT UNDERSTOOD"}.items():
            with self.subTest(sentence=sentence), self.assertRaisesRegex(Exception, f"(?s){why}.*Nothing was changed|Nothing was changed.*{why}"):
                self.say(sentence)
        self.assertEqual(self.module.haks(), {})


class Tables(unittest.TestCase):
    def test_a_table_is_read_once_and_changed_alone(self):
        """The largest has 15,000 rows, and one sentence asks for it many times"""
        data = tables()["baseitems.2da"]
        mine = owntables.to_change(data)
        mine.rows[0][0] = "another"
        self.assertIs(owntables.read(data), owntables.read(bytes(bytearray(data))))
        self.assertEqual(owntables.read(data).rows[0][0], "battleaxe")


class Haks(OnPaper):
    def theirs(self, files, name="theirs"):
        """Somebody else's hak in the module, above all others"""
        base.pack(self.module.home / "hak" / f"{name}.hak", b"HAK ", files)
        self.module.save()
        content.put_on_top(self.module.module, name)
        self.module.open()

    def test_the_hak_of_somebody_else_is_only_read_and_its_rows_come_along(self):
        table_ = Table(tables()["baseitems.2da"])
        table_.rows[9][table_.column("Stacking")] = "200"
        table_.rows.append(["theirbow", *[None] * (len(table_.columns) - 1)])
        self.theirs({"baseitems.2da": table_.data()})
        self.assertIn("Arrow: 200 in one stack -> 500 in one stack", self.say("arrows stack to 500"))
        self.module.yes()
        haks = self.module.haks()
        self.assertEqual((haks["theirs"]["baseitems.2da"], at(haks["my_things"]["baseitems.2da"], "arrow", "Stacking")), (table_.data(), "500"))
        self.assertIn(["theirbow", *[None] * (len(table_.columns) - 1)], Table(haks["my_things"]["baseitems.2da"]).rows)
        self.assertEqual([str(one["Mod_Hak"]) for one in load_gff(self.module.files()["module.ifo"])[0]["Mod_HakList"]], ["my_things", "theirs"])

    def test_one_that_came_above_later_is_put_together_with_it(self):
        """Only the highest hak with a table counts: the user's own goes above theirs, which is said before"""
        self.say("arrows stack to 500")
        self.module.yes()
        table_ = Table(tables()["baseitems.2da"])
        table_.rows.append(["theirbow", *[None] * (len(table_.columns) - 1)])
        self.theirs({"baseitems.2da": table_.data()})
        shown = self.say("potions weigh nothing")
        self.assertIn("my_things.hak goes above theirs.hak", shown)
        self.module.yes()
        mine = Table(self.module.haks()["my_things"]["baseitems.2da"])
        self.assertEqual((at(mine.data(), "arrow", "Stacking"), at(mine.data(), "potions", "TenthLBS"), mine.rows[-1][0]), ("500", "0", "theirbow"))
        self.assertEqual([str(one["Mod_Hak"]) for one in load_gff(self.module.files()["module.ifo"])[0]["Mod_HakList"]], ["my_things", "theirs"])

    def test_what_was_changed_so_far_and_back_again(self):
        self.assertIn("changes nothing", self.say("what have I changed so far?"))
        self.say("arrows stack to 500 and wizards have a d6")
        self.module.yes()
        so_far = self.say("what have I changed so far?")
        for part in ("Arrow: 99 in one stack -> 500 in one stack", "Wizard: a d4 at each level -> a d6 at each level"):
            self.assertIn(part, so_far)
        self.assertNotIn("SHOWN ONLY", so_far)
        self.assertIn("99 in one stack, as it was", self.say("arrows back to how they were"))
        self.module.yes()
        self.assertEqual((self.cell("baseitems", "arrow", "Stacking"), self.cell("classes", "Wizard", "HitDie")), ("99", "6"))
        self.say("everything back to how it was")
        self.module.yes()
        self.assertEqual(self.cell("classes", "Wizard", "HitDie"), "4")
        self.assertIn("changes nothing", self.say("what have I changed so far?"))

    def test_everything_goes_back_in_all_tables(self):
        """ "Everything" is also the word for all items: only their table went back, and nobody said that the others didn't"""
        self.say("arrows stack to 500 and wizards have a d6 and elves get +2 charisma")
        self.say("fighters get evasion at level 2")
        self.module.yes()
        self.assertEqual({*self.module.haks()["my_things"]}, {"baseitems.2da", "classes.2da", "racialtypes.2da", "cls_feat.2da"})
        self.assertIn("Evasion: doesn't get it -> given at level 2 of the class", self.say("what have I changed so far?"))
        text = self.say("everything back to how it was")
        for part in ("500 in one stack -> 99 in one stack, as it was", "a d6 at each level -> a d4 at each level, as it was", "+2 -> no bonus and no penalty, as it was", "given at level 2 of the class -> doesn't get it, as it was"):
            self.assertIn(part, text)
        self.module.yes()
        for file, data in self.module.haks()["my_things"].items():
            self.assertEqual(Table(data).rows, Table(tables()[file]).rows, file)
        self.assertIn("changes nothing", self.say("what have I changed so far?"))

    def test_a_class_goes_back_with_its_lists_and_nothing_else(self):
        self.say("fighters get evasion at level 2 and arrows stack to 500")
        self.module.yes()
        self.assertNotIn("in one stack", self.say("fighters back to how they were"))
        self.module.yes()
        self.assertEqual((Table(self.module.haks()["my_things"]["cls_feat.2da"]).rows, self.cell("baseitems", "arrow", "Stacking")), (Table(tables()["cls_feat.2da"]).rows, "500"))

    def test_new_things_stay_when_everything_goes_back(self):
        """A feat and a class that somebody made: their lines in the lists belong to them, and so does a list of their own"""
        own = {name: Table(tables()[name]) for name in ("feat.2da", "classes.2da", "cls_feat.2da")}
        own["feat.2da"].rows.append(["Parry", *own["feat.2da"].rows[0][1:]])
        own["cls_feat.2da"].rows.append(["Parry", "3", "3", "1", "0"])
        classes = own["classes.2da"]
        classes.rows.append(["Storm", *classes.rows[0][1:]])
        classes.rows[3][classes.column("FeatsTable")], classes.rows[1][classes.column("HitDie")] = "cls_storm", "6"
        files = {name: one.data() for name, one in own.items()} | {"cls_storm.2da": table("FeatLabel FeatIndex List GrantedOnLevel OnMenu", "Cleave 0 3 1 0")}
        base.aurora_mcp.brought_in("my_things", files)
        text = self.say("everything back to how it was")
        self.assertIn("a d6 at each level -> a d4 at each level, as it was", text)
        self.assertIn("new rows stay", text)
        self.module.yes()
        mine = self.module.haks()["my_things"]
        self.assertEqual([Table(mine[name]).rows for name in ("feat.2da", "cls_feat.2da", "cls_storm.2da")], [Table(files[name]).rows for name in ("feat.2da", "cls_feat.2da", "cls_storm.2da")])
        self.assertEqual((self.cell("classes", "Wizard", "HitDie"), self.cell("classes", "Storm", "FeatsTable")), ("4", "cls_storm"))

    def test_only_what_was_named_goes_back(self):
        """ "The charisma of elves back to normal" took their strength back, too: an ability has no table of its own, and nobody looked for its name"""
        self.say("elves get +2 charisma and -2 strength, dwarves get +4 charisma")
        self.module.yes()
        self.assertNotIn("strength", self.say("the charisma of elves back to normal"))
        self.module.yes()
        self.assertEqual([self.cell("racialtypes", race, column) for race, column in (("Elf", "ChaAdjust"), ("Elf", "StrAdjust"), ("Dwarf", "ChaAdjust"))], ["0", "-2", "4"])

    def test_what_stands_in_several_cells_is_told_as_it_was(self):
        """The dice of a weapon are two cells. With only one of them put back, "1d12 -> 2d12" and "2d8 -> 2d12" was said of what had been 1d8"""
        self.say("longswords do 2d12 damage and wizards must be lawful good")
        self.module.yes()
        so_far = self.say("what have I changed so far?")
        for who, was, now in (("Longsword", "1d8 damage", "2d12 damage"), ("Wizard", "any alignment", "lawful good only")):
            back = self.say(f"{who}s back to how they were")
            self.assertEqual([so_far.count(f"{who}: "), back.count(f"{who}: ")], [1, 1], so_far + back)
            self.assertIn(f"{who}: {was} -> {now}", so_far)
            self.assertIn(f"{who}: {now} -> {was}, as it was", back)

    def test_tables_are_compared_without_looking_for_each_column_again(self):
        """With 15,000 rows that took four seconds"""
        self.say("arrows stack to 500 and goblins walk faster")
        self.module.yes()
        ours = owntables.Tables("my_things", ["my_things"])
        with mock.patch.object(Table, "column", autospec=True, side_effect=Table.column) as asked:
            self.assertEqual({*changedrows.differences(ours)}, {"baseitems.2da", "appearance.2da"})
        self.assertEqual(asked.call_count, 0)

    def test_two_wishes_one_after_the_other_are_one_preview(self):
        self.say("arrows stack to 500")
        self.assertIn("step 2", self.say("bolts stack to 300"))
        self.module.yes()
        self.assertEqual((self.cell("baseitems", "arrow", "Stacking"), self.cell("baseitems", "bolt", "Stacking")), ("500", "300"))

    def test_what_is_only_shown_can_be_taken_back_before_the_yes(self):
        self.say("arrows stack to 500 and potions weigh nothing")
        self.assertIn("with what is only shown so far", self.say("what have I changed so far?"))
        self.assertIn("Potion: weighs nothing -> weighs 0.1 pounds, as it was", self.say("potions back to how they were"))
        self.module.yes()
        self.assertEqual((self.cell("baseitems", "arrow", "Stacking"), self.cell("baseitems", "potions", "TenthLBS")), ("500", "1"))

    def test_what_a_local_model_is_tried_with_is_seen_in_the_saved_module(self):
        """There its haks are only names, and the number counts that the game would take"""
        (sentence, checks), = base.aurora_mcp.shelf.SHELF["recipes"].tries
        seen = lambda: [bool(check(None, saved.Built(self.module.module))) for check in checks.values()]
        for line, right in (("potions weigh nothing", False), (sentence, True)):
            self.say(line)
            self.module.yes()
            self.assertEqual(seen(), [right])

    def test_without_a_module_it_is_only_shown(self):
        text = said(self.module.call("preview", what="arrows stack to 500"))
        self.assertIn("Only shown, nothing is made", text)
        self.assertIn("500 in one stack", text)


class Asked(OnPaper):
    """A client that tells the user's words along, such as the local agent, hears after each call what of them is there, and with which call it gets the rest"""
    def told(self, tool, wish, **values):
        """-> (the answer, [(the words of what is asked for, its kind, its state)])"""
        client = SimpleNamespace(request_context=SimpleNamespace(meta={"wish": wish}), session=SimpleNamespace(client_params=SimpleNamespace(client_info=SimpleNamespace(name="a-client"))))
        answer = said([base.aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**values, call=client)])
        self.module.save()
        return answer, [(one.words, one.kind, one.state) for one in base.aurora_mcp.ledger.some]

    def both(self, wish, what):
        """Shown, and made after the yes"""
        return self.told("make_rule", wish, what=what), self.told("make_it", wish, number=base.aurora_mcp.open_wish().number, user_said="yes")

    def test_nobody_is_sent_to_make_wizards_and_potions(self):
        """The end of the preview said: "Missing: wizards. First: make_person(...)" """
        for wish in ("wizards have a d6 and potions weigh nothing", "elves get +2 charisma", "Small shields can be used by everybody"):
            for answer, asked in self.both(wish, wish):
                self.assertNotIn(demands.ASKED, answer)
                self.assertEqual(asked, [(wish, "rule", demands.THERE)])
        self.assertEqual(self.told("make_rule", "potions weigh half as much", what="potions weigh half as much")[1], [("potions weigh half as much", "rule", demands.OPEN)])  # the smallest weight there is

    def test_what_was_forgotten_is_named_with_its_call(self):
        wish = "Arrows stack to 500 in my game. Longswords weigh half as much"
        self.assertEqual(self.told("guide", wish, topic="tweaks")[1], [("Arrows stack to 500 in my game", "rule", demands.MISSING), ("Longswords weigh half as much", "rule", demands.MISSING)])
        (shown, asked), _ = self.both(wish, "arrows stack to 500")
        self.assertEqual([state for *_, state in asked], [demands.THERE, demands.MISSING])
        self.assertIn('First: make_rule("Longswords weigh half as much")', shown)

    def test_nobody_is_sent_to_halve_it_twice(self):
        """What counts from the number that is there would be another one each time. And who thinks better of it means the last words"""
        half, other = "longswords weigh half as much", "longswords weigh 3 pounds"
        self.assertEqual([asked for _, asked in self.both(half, half)], [[(half, "rule", demands.THERE)]] * 2)
        self.assertEqual(self.cell("baseitems", "longsword", "TenthLBS"), "20")
        self.assertEqual([asked for _, asked in self.both(f"{half}. No, {other}", other)][1], [(half, "rule", demands.THERE), (f"No, {other}", "rule", demands.THERE)])
        first, last = "arrows stack to 500", "arrows stack to 300"
        self.both(first, first)
        self.assertEqual([asked for _, asked in self.both(f"{first}. {last}", last)][1], [(first, "rule", demands.OPEN), (last, "rule", demands.THERE)])
        self.both("wizards have a d6", "wizards have a d6")
        back = "wizards back to how they were"
        self.assertEqual([asked for _, asked in self.both(back, back)], [[(back, "rule", demands.THERE)]] * 2)
        self.assertEqual(self.cell("classes", "Wizard", "HitDie"), "4")

    def test_only_what_is_surely_a_number_is_heard(self):
        for wish, words in (("a small cave with a goblin, and arrows, bolts and bullets stack to 500", ["arrows, bolts and bullets stack to 500"]), ("Potions weigh 0.5 pounds; wizards have a d6!", ["Potions weigh 0.5 pounds", "wizards have a d6"]),
                            ("give wizards a d6", ["give wizards a d6"]), ("the goblins in my game walk slower", ["the goblins in my game walk slower"]), ("what have I changed so far?", []),
                            ("the charisma of elves back to normal", ["the charisma of elves back to normal"]), ("her strength is back to normal", []),
                            # and these are for those who make people and things
                            ("Two wizards sit at a table with potions, and a goblin walks slowly around it", []), ("a wizard who has a longsword and 500 arrows", []), ("The goblins walk slowly. No light, no wolves", []), ("fighters have shields", []), ("run my module for 12 players", []),
                            ("Swift Elves: a race like elves, 20% smaller, dexterity +4", []), ("he looks like before", [])):
            self.assertEqual([one.words for one in numbers_asked.hears(wish)], words, wish)


class WhoIsMeant(unittest.TestCase):
    def test_a_new_thing_or_somebody_is_no_number(self):
        """These belong to other tools, whatever numbers and names of the game stand in them"""
        with paper.opened(small()):
            for sentence in ("Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage, reflex half", "a storm knight: a class like a fighter with lightning powers", "a race of dwarves, +2 constitution", "a wizard who knows Fireball", "a longsword that costs 10 gold",
                             "Ring of Protection +1", "a longsword +2", "8d6 and green", "hastes all friends for 1 round per level, wizard 6", "teleports the caster, wizard 4", "shorter, with gold runes", "Class, d10 for hit points, 4 skill points", "a goblin with a longsword",
                             "Put it back to how it was!", "a feat for fighters that gives +2 strength", "a small tower with a wizard and an arrow slit"):
                with self.subTest(sentence=sentence):
                    self.assertFalse(gamechanges.means(sentence, (), True))
                    if rules.kind_of(sentence):
                        self.assertIsNone(rules.asked(sentence, (), True))

    def test_a_number_is_one_even_if_the_words_speak_of_spells(self):
        """"fireball is a level 4 spell" has the word spell in it, and is no new one"""
        with paper.opened(small()):
            for sentence in ("fireball is a level 4 spell", "clerics get fireball as a level 3 spell", "haste is a level 2 spell for wizards"):
                with self.subTest(sentence=sentence):
                    self.assertTrue(rules.kind_of(sentence))
                    self.assertTrue(gamechanges.means(sentence, (), True))

    def test_what_nobody_knows_becomes_no_spell(self):
        """Before, "gold weighs something" made a spell called Gold Arcane Bolt"""
        with paper.opened(small(), looks_first=True) as module, self.assertRaisesRegex(Exception, "how much or what instead"):
            module.call("make_rule", what="gems weigh something")

    def test_a_spell_and_a_number_in_one_call(self):
        world = test_spellbook.world()
        with paper.opened(world.with_files({"baseitems.2da": tables()["baseitems.2da"]})._replace(texts=world.texts | NAMES), looks_first=True) as module:
            text = said(module.call("make_rule", what="Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage, reflex half\narrows stack to 500"))
            self.assertIn("the spell Ice Burst", text)
            self.assertIn("Arrow: 99 in one stack -> 500 in one stack", text)
            module.yes()
            haks = module.haks()["my_things"]
            self.assertEqual(at(haks["baseitems.2da"], "arrow", "Stacking"), "500")
            self.assertIn("Ice_Burst", [row[0] for row in Table(haks["spells.2da"]).rows])

    def test_look_up_finds_what_can_be_said(self):
        with paper.opened(small()) as module:
            self.assertIn("make_rule(", said(module.call("look_up", question="how do I make arrows stack higher?")))
            self.assertIn("arrows stack to", said(module.call("make_rule", what="what can I change?")))


# A sentence, and what is another then in the installed game: (table, label, column): value. Or a word of the answer, if no table can do it, or of what is asked for
USERS = {
    "arrows stack to 500": {("baseitems", "arrow", "Stacking"): "500"},
    "potions weigh nothing": {("baseitems", "potions", "TenthLBS"): "0"},
    "a longsword costs 10 gold": {("baseitems", "longsword", "BaseCost"): "5"},
    "small shields can be used by everybody": {("baseitems", "smallshield", "ReqFeat0"): None},
    "let the long sword do d10": {("baseitems", "longsword", "DieToRoll"): "10"},
    "monks walk slower": {("ruleset", "MOVEMENT_SPEED_BONUS_MONK_CAP", "Value"): "1.5f"},
    "fighters get 4 skill points a level": {("classes", "Fighter", "SkillPointBase"): "4"},
    "wizards have a d6": {("classes", "Wizard", "HitDie"): "6"},
    "no experience penalty for more than one class": {("classes", "Fighter", "XPPenalty"): "0", ("classes", "Bard", "XPPenalty"): "0"},
    "half of the experience up to level 10": {},
    "nobody can take the feat Devastating Critical": {},
    "Fireball only from level 7": {("spells", "Fireball", "Wiz_Sorc"): "4"},
    "make goblins walk faster": {("appearance", "Goblin_A", "MOVERATE"): "FAST"},
    "ogres look a little larger": "Scale",
    "a new appearance from the model c_mything": "make_monster(",
    "a new portrait for players from this picture": "portrait(",
    "a new sound set": "soundset",
    "my own loading screen in the list": "loading_screen(",
    "a new item property value": "iprp_damagecost",
    "I want a new icon for the longsword": "no word of it speaks of a spell",
    "a new piece of ambient music from song.bmu": "make_music(",
    "arrows, bolts and bullets stack to 999 and weigh nothing": {("baseitems", "bullet", "Stacking"): "999", ("baseitems", "bolt", "TenthLBS"): "0"},
    "wizards get a d6 and sorcerers too": {("classes", "Sorcerer", "HitDie"): "6"},
    "rogues and bards get 8 skill points, fighters 4": {("classes", "Bard", "SkillPointBase"): "8", ("classes", "Fighter", "SkillPointBase"): "4"},
    "elves get +2 charisma but -2 strength": {("racialtypes", "Elf", "ChaAdjust"): "2", ("racialtypes", "Elf", "StrAdjust"): "-2"},
    "halflings can't be chosen by players": {("racialtypes", "Halfling", "PlayerRace"): "0"},
    "remove the alignment restriction from paladins": {("classes", "Paladin", "AlignRestrict"): "0x00"},
    "level cap of 20": {("exptable", "21", "XP"): "0xFFFFFFFF"},
    "Reduce the xp from monsters by 25 percent": {},
    "greatswords do 2d8": {("baseitems", "greatsword", "NumDice"): "2", ("baseitems", "greatsword", "DieToRoll"): "8"},
    "all exotic weapons are 30% more expensive": {},
    "full plate should only weigh 30 pounds": {},
    "rapiers crit on 15-20": {("baseitems", "rapier", "CritThreat"): "6"},
    "let clerics cast haste as a 4th level spell": {("spells", "Haste", "Cleric"): "4"},
    "ban harm and implosion": {("spells", "Harm", "Cleric"): None, ("spells", "Implosion", "Cleric"): None},
    "resting only takes 5 seconds": {},
    "hide and move silently are class skills for fighters": {},
    "rangers get evasion at level 9": {},
    "longbows are allowed for wizards": "feat",
    "arows stak to 500": {("baseitems", "arrow", "Stacking"): "500"},
    "potions stack to 60000": "50000",
    "arrows stack to -5": "Nothing was changed",
    "the dagger does 500d6 damage": "1 to 100 dice",
    "druids can wear metal armor": "No table joins classes and items",
    "gold weighs something": "how much or what instead",
    "make my game harder": "grade(",
    "the sun shines longer": "Minutes/Hour",
    "nobody can rest in my module": "No Rest",
}


@unittest.skipUnless(GAME, "needs the tables of the installed game")
class Game(unittest.TestCase):
    def test_no_example_of_a_recipe_becomes_a_new_rule(self):
        """"A feat at every level" has the word feat in it, and "wizards have weak will saves" sounds like a spell"""
        with paper.opened():
            for card in recipecards.all_cards():
                for said_ in card.field("example").split(" | ") if not card.answers else ():
                    with self.subTest(example=said_):
                        self.assertIsNotNone(rules.asked(said_, (), bool(rules.kind_of(said_))))

    def test_what_many_users_say_about_the_installed_game(self):
        """Every change is one of the game's tables with the same columns and rows, and nothing in it is another but what was said"""
        with paper.opened(looks_first=True) as module:
            game = paper.game()
            for sentence, wanted in USERS.items():
                with self.subTest(sentence=sentence):
                    if isinstance(wanted, str):
                        try:
                            text = said(module.call("make_rule", what=sentence))
                        except Exception as err:
                            text = str(err)
                        self.assertIn(wanted, text)
                        self.assertNotIn("SHOWN ONLY", text)
                        continue
                    self.assertTrue(gamechanges.means(sentence, (), False))
                    plan = gamechanges.planned(sentence, "my_things", ())
                    self.assertEqual((plan.unclear, plan.answers), ([], []))
                    self.assertTrue(plan.files)
                    for file, data in plan.files.items():
                        old, new = Table(game[file]), Table(data)
                        self.assertEqual((new.columns, new.rows[len(old.rows):], new.default), (old.columns, new.rows[len(old.rows):] if file.startswith("cls_") else [], old.default))
                        changed = {(n, new.columns[k]) for n, (a, b) in enumerate(zip(old.rows, new.rows)) for k in range(len(new.columns)) if a[k] != b[k]}
                        self.assertEqual(changed, {(cell.row, cell.column) for done in plan.dones for cell in done.cells if f"{cell.table.removesuffix('.2da')}.2da" == file and cell.before != cell.after and cell.row < len(old.rows)})
                    self.assertEqual({(file, label, column): at(plan.files[f"{file}.2da"], label, column) for file, label, column in wanted}, wanted)


if __name__ == "__main__":
    unittest.main()
