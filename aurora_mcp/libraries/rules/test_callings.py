"""Tests of own classes, feats and races. The tables are made up: GitHub has no game."""
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import aurora_mcp  # noqa: F401  puts the libraries on their shelf
import ancestry
import callings
import hakbox
import owntext
import palette
import rulebench
import rules
import shelf
import spellbook
import terrain
import test_spellbook
from test_spellbook import NAMES, table

NAMES = NAMES | {30: "Toughness", 31: "Darkvision", 32: "Iron Will", 33: "Favored Enemy: Dwarves", 34: "Dwarf", 35: "Dwarves", 36: "Human", 37: "Humans", 38: "Lore", 39: "Hide", 40: "Concentration", 41: "Resist Cold Energy", 42: "Elf"}
CLASSES = """Label Short Name Plural Lower Description Icon HitDie AttackBonusTable FeatsTable SavingThrowTable SkillsTable BonusFeatsTable SkillPointBase SpellGainTable SpellKnownTable PlayerClass SpellCaster PrimaryAbil AlignRestrict AlignRstrctType
InvertRestrict Constant PreReqTable MaxLevel XPPenalty ArcSpellLvlMod DivSpellLvlMod EpicLevel Package StatGainTable MemorizesSpells SpellbookRestricted PickDomains PickSchool LearnScroll Arcane ASF SpellcastingAbil SpellTableColumn CLMultiplier
MinCastingLevel MinAssociateLevel CanCastSpontaneously SkipSpellSelection""".split()
FEATS = """LABEL FEAT DESCRIPTION ICON MINATTACKBONUS MINSTR MINDEX MININT MINWIS MINCON MINCHA MINSPELLLVL PREREQFEAT1 PREREQFEAT2 GAINMULTIPLE EFFECTSSTACK ALLCLASSESCANUSE CATEGORY MAXCR SPELLID SUCCESSOR CRValue USESPERDAY MASTERFEAT TARGETSELF Constant
TOOLSCATEGORIES HostileFeat OrReqFeat0 OrReqFeat1 OrReqFeat2 OrReqFeat3 OrReqFeat4 REQSKILL ReqSkillMinRanks REQSKILL2 ReqSkillMinRanks2 MinLevel MinLevelClass MaxLevel MinFortSave PreReqEpic ReqAction""".split()
RACES = """Label Abrev Name ConverName ConverNameLower NamePlural Description Appearance StrAdjust DexAdjust ConAdjust IntAdjust WisAdjust ChaAdjust Favored FeatsTable Biography PlayerRace Constant ExtraFeatsAtFirstLevel ExtraSkillPointsPerLevel
FavoredEnemyFeat AGE AbilitiesPointBuyNumber NormalFeatEveryNthLevel""".split()


def game(first=0x1000000):
    text = lambda n: first + n
    files = test_spellbook.game(first)
    base = {"HitDie": 10, "AttackBonusTable": "CLS_ATK_1", "SavingThrowTable": "CLS_SAVTHR_FIGHT", "SkillsTable": "cls_skill_all", "BonusFeatsTable": "cls_bfeat_all", "SkillPointBase": 2, "PlayerClass": 1, "AlignRestrict": "0x00", "AlignRstrctType": "0x0",
            "InvertRestrict": 0, "MaxLevel": 0, "XPPenalty": 1, "ArcSpellLvlMod": 0, "DivSpellLvlMod": 0, "EpicLevel": -1, "Package": 0}
    casts = lambda label, name, column, arcane, ability: base | {"Label": label, "Name": text(name), "HitDie": 4, "AttackBonusTable": "CLS_ATK_3", "SavingThrowTable": "CLS_SAVTHR_WIZ", "FeatsTable": "cls_feat_all", "SpellGainTable": "gain", "MemorizesSpells": 1,
                                                                 "SpellTableColumn": column, "Arcane": arcane, "SpellcastingAbil": ability, "SpellCaster": 1}
    named = [base | {"Label": "Fighter", "Name": text(13), "FeatsTable": "cls_feat_all"}, casts("Wizard", 11, "Wiz_Sorc", 1, "INT"), casts("Cleric", 12, "Cleric", 0, "WIS"), casts("Druid", 14, "Druid", 0, "WIS"), casts("Bard", 15, "Bard", 1, "CHA")]
    files["classes.2da"] = table(CLASSES, [{"Label": f"Beast{n}"} for n in range(4)] + named + [{"Label": f"Beast{n}"} for n in range(9, 43)])  # the fighter is row 4 here as in the game
    levels = range(1, 61)
    for n, by in ((1, 1), (2, 0.75), (3, 0.5)):
        files[f"cls_atk_{n}.2da"] = table(["BAB"], [{"BAB": int(level * by)} for level in levels])
    for name, good in {"fight": "Fort", "wiz": "Will", "cler": "Fort Will", "bard": "Ref Will"}.items():
        files[f"cls_savthr_{name}.2da"] = table(["Level", "FortSave", "RefSave", "WillSave"], [{"Level": n, **{f"{k}Save": 2 + n // 2 if k in good else n // 3 for k in ("Fort", "Ref", "Will")}} for n in levels])
    files["cls_bfeat_all.2da"] = table(["Bonus"], [{"Bonus": int(n % 2 == 0)} for n in levels])
    files["cls_skill_all.2da"] = table(["SkillLabel", "SkillIndex", "ClassSkill"], [{"SkillLabel": "Lore", "SkillIndex": 0, "ClassSkill": 0}, {"SkillLabel": "Concentration", "SkillIndex": 2, "ClassSkill": 1}])
    files["cls_feat_all.2da"] = table(["FeatLabel", "FeatIndex", "List", "GrantedOnLevel", "OnMenu"], [{"FeatLabel": "Toughness", "FeatIndex": 0, "List": 0, "GrantedOnLevel": -1, "OnMenu": 0}, {"FeatLabel": "FavoredEnemyDwarf", "FeatIndex": 3, "List": 2, "GrantedOnLevel": -1, "OnMenu": 0}])
    files["skills.2da"] = table(["Label", "Name"], [{"Label": "Lore", "Name": text(38)}, {"Label": "Hide", "Name": text(39)}, {"Label": "Concentration", "Name": text(40)}])
    feat = lambda label, name: {"LABEL": label, "FEAT": text(name), "DESCRIPTION": text(5), "ALLCLASSESCANUSE": 1}
    files["feat.2da"] = table(FEATS, [feat("Toughness", 30), feat("Darkvision", 31), feat("IronWill", 32), feat("FavoredEnemyDwarf", 33), feat("ResistCold", 41)] + [{"LABEL": f"Of_the_game_{n}"} for n in range(5, 1116)])
    files["packages.2da"] = table(["Label", "Name", "Description", "ClassID", "PlayerClass"], [{"Label": f"Package{n}"} for n in range(132)])
    race = lambda label, name, many: {"Label": label, "Name": text(name), "NamePlural": text(many), "Description": text(5), "Appearance": name, **{f"{a}Adjust": 0 for a in ("Str", "Dex", "Con", "Int", "Wis", "Cha")}, "Favored": 4, "FeatsTable": "race_feat_all", "PlayerRace": 1, "FavoredEnemyFeat": 3}
    files["racialtypes.2da"] = table(RACES, [race("Dwarf", 34, 35), race("Elf", 42, 42), {}, {}, {}, {}, race("Human", 36, 37)] + [{"Label": f"Beast{n}", "PlayerRace": 0} for n in range(7, 30)])
    files["appearance.2da"] = table(["LABEL", "STRING_REF", "RACE", "SIZECATEGORY"], [{"LABEL": f"Look{n}", "RACE": {34: "D", 36: "H", 42: "E"}.get(n, "X"), "SIZECATEGORY": 3} for n in range(60)])
    files["masterfeats.2da"] = table(["LABEL", "STRREF", "DESCRIPTION", "ICON"], [{"LABEL": "WeaponFocus"}])
    files["race_feat_all.2da"] = table(["FeatLabel", "FeatIndex"], [{"FeatLabel": "Darkvision", "FeatIndex": 1}])
    files["portraits.2da"] = table(["BaseResRef", "Sex", "Race"], [{"BaseResRef": f"po_{n}_", "Sex": n % 2, "Race": n // 4} for n in range(8)] + [{}] * 2)
    return files


def world():
    """The same as a whole small game, for kept results"""
    import paper
    return paper.World(test_spellbook.world().files | game(0), NAMES)


class Lives(test_spellbook.Made):
    def setUp(self):
        super().setUp()
        self.files.clear()
        self.files.update(game())
        self.enterContext(mock.patch.object(palette, "own", lambda n: NAMES.get(n - 0x1000000, "")))

    def one(self, sentence, name="", info=None):
        self.talk = owntext.Talk("", "zz")
        with mock.patch.object(owntext, "Talk", lambda used, hak: self.talk), mock.patch.object(owntext, "FIRST", 0x1001000):
            return rules.made(sentence, name, "zz", lambda t: hakbox.Table(self.files[f"{t}.2da"]), self.own, info=info)

    def kept(self, made):
        """The next one is made after this one is in the hak"""
        self.files.update(made.files)
        self.own.update({f"{n}.nss": text.encode() for n, text in made.scripts.items()})
        texts = dict(self.talk.texts) if isinstance(self.talk.texts, dict) else dict(enumerate(self.talk.texts))
        mock.patch.object(palette, "own", lambda n: str(texts.get(n - 0x1001000) or NAMES.get(n - 0x1000000, ""))).start()
        self.addCleanup(mock.patch.stopall)


class Classes(Lives):
    def test_a_class_has_all_its_tables(self):
        made = self.one("a storm knight: a warrior who gets lightning powers, d10, only lawful")
        row = self.row(made, "classes", 43)
        self.assertEqual({k: row[k] for k in ("Label", "HitDie", "AlignRestrict", "AlignRstrctType", "FeatsTable", "BonusFeatsTable", "PlayerClass", "MaxLevel", "EpicLevel", "Package")},
                         {"Label": "Storm_Knight", "HitDie": "10", "AlignRestrict": "0x05", "AlignRstrctType": "0x1", "FeatsTable": "CLS_FEAT_STORMK", "BonusFeatsTable": "CLS_BFEAT_STORMK", "PlayerClass": "1", "MaxLevel": "0", "EpicLevel": "-1", "Package": "132"})
        self.assertEqual(self.row(made, "packages", 132)["ClassID"], "43")
        feats = hakbox.Table(made.files["cls_feat_stormk.2da"]).rows
        self.assertEqual([(row[0], row[2], row[3]) for row in feats if row[2] == "3"][:3], [("Storm_Touch", "3", "1"), ("Storm_Skin", "3", "3"), ("Storm_Weapon", "3", "6")])
        self.assertEqual(len(hakbox.Table(made.files["classes.2da"]).rows), 44)  # all rows of the game are still there
        self.assertIn(" 1: attack +1, saves +2/+0/+0 | Storm Touch (3/day), a feat of its choice", made.made[0].told)
        self.assertNotIn("Not used", made.made[0].told)

    def test_its_powers_do_something(self):
        made = self.one("a storm knight: a warrior who gets lightning powers, d10, only lawful", info={"Mod_OnClientEntr": "my_enter", "Mod_OnPlrRest": ""})
        touch = next(n for n, row in enumerate(hakbox.Table(made.files["feat.2da"]).rows) if row[0] == "Storm_Touch")
        cells = self.row(made, "feat", touch)
        self.assertGreaterEqual(touch, 1116)
        spell = self.row(made, "spells", int(cells["SPELLID"]))
        self.assertEqual((cells["USESPERDAY"], spell["FeatID"], spell["UserType"], spell["ImpactScript"]), ("3", str(touch), "3", "ft_stormtouch"))
        script = made.scripts["ft_stormtouch"]
        self.assertIn("GetLevelByClass(43, oCaster)", script)
        self.assertNotIn("X2PreSpellCastCode()", script)
        always = made.scripts["rule_passive"]
        self.assertEqual(len(re.findall(r"(?m)^    Give\(", always)), 4)
        self.assertIn('ExecuteScript("my_enter", OBJECT_SELF);', made.scripts["rule_on_enter"])
        self.assertEqual(made.fields["Mod_OnClientEntr"], "rule_on_enter")
        for name, text in made.scripts.items():
            self.assertEqual(text.count("{"), text.count("}"), name)

    def test_what_works_all_the_time_adds_up(self):
        self.kept(self.one("Frost Skin: a feat, resists cold 10"))
        made = self.one("Iron Hide: a feat, +2 armor", info={"Mod_OnClientEntr": "rule_on_enter"})
        self.assertRegex(made.scripts["rule_passive"], r"(?s)Give\(1116, .*Frost Skin.*Give\(1117, .*Iron Hide")
        self.assertNotIn("rule_on_enter", made.scripts)  # it is called already, and must not call itself

    def test_a_prestige_class_asks_for_something(self):
        made = self.one("Shadow Priest: a prestige class like a cleric, needs base attack 4, Iron Will, 5 ranks in Hide and spells of level 2, d8, never good, 10 levels, at level 1 a black ray, 3d6 negative damage, 3 times a day, at level 3 darkvision")
        row = self.row(made, "classes", 43)
        self.assertEqual((row["PreReqTable"], row["MaxLevel"], row["EpicLevel"], row["DivSpellLvlMod"], row["HitDie"], row["AlignRestrict"], row["AlignRstrctType"], row.get("SpellGainTable")), (row["FeatsTable"].replace("FEAT", "PRES"), "10", "10", "1", "8", "0x08", "0x2", None))
        asked = hakbox.Table(made.files[f"{row['PreReqTable'].lower()}.2da"]).rows
        self.assertEqual([r[1:] for r in asked], [["SKILL", "1", "5"], ["FEAT", "2", None], ["BAB", "4", None], ["SPELL", "2", None]])
        self.assertIn(" 3: attack +1, saves +1/+1/+3 | Darkvision", made.made[0].told)
        self.assertNotIn("11: attack", made.made[0].told)

    def test_spells_of_its_own(self):
        made = self.one("Hexer: a class like a wizard, spells: Fireball 2, Slow 1, d6")
        spells = hakbox.Table(made.files["spells.2da"])
        self.assertEqual([row[spells.column("Hexer")] for row in spells.rows[:3]], ["2", "1", None])
        self.assertEqual(self.row(made, "classes", 43)["SpellTableColumn"], "Hexer")

    def test_skills_saves_and_scores(self):
        made = self.one("Seer: a class like a wizard, middle attack, good fortitude and will saves, 4 skill points, skills lore and hide, +1 wisdom every 4 levels, bonus feats every 3 levels")
        row = self.row(made, "classes", 43)
        self.assertEqual((row["AttackBonusTable"], row["SavingThrowTable"], row["SkillPointBase"]), ("CLS_ATK_2", "CLS_SAVTHR_CLER", "4"))
        self.assertEqual({r[1]: r[2] for r in hakbox.Table(made.files["cls_skill_seer.2da"]).rows}, {"0": "1", "1": "1", "2": "1"})
        self.assertEqual(hakbox.Table(made.files["cls_stat_seer.2da"]).rows[3][4], "1")
        self.assertEqual([r[0] for r in hakbox.Table(made.files["cls_bfeat_seer.2da"]).rows[:6]], ["1", "0", "1", "0", "0", "1"])

    def test_gifts_without_a_level(self):
        made = self.one("Sentinel: a class like a fighter, +2 will saves, immune to fear, +1 natural armor")
        self.assertEqual(len(re.findall(r"(?m)^    Give\(", made.scripts["rule_passive"])), 3)
        self.assertNotIn("Not used", made.made[0].told)

    def test_changed_it_stays_where_it_is(self):
        self.kept(self.one("a storm knight: a warrior who gets lightning powers, d10, only lawful"))
        made = self.one("a storm knight: a warrior who gets lightning powers, d12, only lawful")
        self.assertIn("Changed the class Storm Knight: row 43", made.made[0].told)
        self.assertEqual(self.row(made, "classes", 43)["HitDie"], "12")
        self.assertEqual(len(hakbox.Table(made.files.get("feat.2da", self.files["feat.2da"])).rows), len(hakbox.Table(self.files["feat.2da"]).rows))
        with self.assertRaisesRegex(ValueError, "is a class, and those are made anew"):
            self.one("d12", "Storm Knight")
        self.assertIn(("Storm Knight"), [callings.capital(name) for name in [callings.one_of("storm knights")]])

    def test_mistakes_are_explained(self):
        for text, words in {"a class like a fighter": "What is the class called", "Fighter: a class like a wizard": "There is a class Fighter already", "Hexer: a class like a wizard, at level 50 darkvision": "levels 1 to 40, not 50",
                            "Dwarf: a race like elves": "The game has the race Dwarf already", "Toughness: a feat, +2 armor": "The game has a feat Toughness already"}.items():
            with self.subTest(text), self.assertRaisesRegex(ValueError, f"{words}.*Nothing was made"):
                self.one(text)

    def test_which_sentences(self):
        for text, kind in {"a class of witches, d6": "class", "Storm Knight: a warrior with lightning powers, d10": "class", "a race of frost dwarves": "race", "Fire Breath: a feat, a cone of fire, 4d6 fire damage": "feat", "a guard, class fighter, level 3": "", "a race horse": "",
                           "a wizard with the feat Toughness": "", "a sword, 1d8 fire damage": ""}.items():
            self.assertEqual(rules.kind_of(text), kind, text)


class Feats(Lives):
    def test_a_feat_to_choose(self):
        made = self.one("Fire Breath: a feat, once per day, a cone of fire, 4d6 fire damage, reflex half, needs Toughness and constitution 13 and 5 ranks in Concentration")
        cells = self.row(made, "feat", 1116)
        self.assertEqual({k: cells.get(k) for k in ("LABEL", "ALLCLASSESCANUSE", "USESPERDAY", "PREREQFEAT1", "MINCON", "REQSKILL", "ReqSkillMinRanks", "TARGETSELF", "HostileFeat")},
                         {"LABEL": "Fire_Breath", "ALLCLASSESCANUSE": "1", "USESPERDAY": "1", "PREREQFEAT1": "0", "MINCON": "13", "REQSKILL": "2", "ReqSkillMinRanks": "5", "TARGETSELF": "0", "HostileFeat": "1"})
        self.assertIn("GetHitDice(oCaster)", made.scripts["ft_firebreath"])
        self.assertIn("ife_firebreath.tga", made.files)
        self.assertEqual(made.fields, {})  # nothing of it works all the time

    def test_only_for_some(self):
        made = self.one("Iron Hide: a feat, +2 armor, only for wizards")
        self.assertEqual(self.row(made, "feat", 1116)["ALLCLASSESCANUSE"], "0")
        self.assertIn("1116", [row[1] for row in hakbox.Table(made.files["cls_feat_all.2da"]).rows])

    def needs(self, said, *columns):
        """({column: cell} of a feat that needs this, what the answer says of it)"""
        made = self.one(f"Iron Hide: a feat, +2 armor, {said}")
        cells = self.row(made, "feat", 1116)
        return [cells.get(c) for c in columns], made.made[0].told

    def test_one_feat_of_several_is_enough(self):
        any_of = [f"OrReqFeat{k}" for k in range(5)]
        for said, both, either in (("needs Toughness or Iron Will and 5 ranks in Hide", None, ["0", "2", None]), ("needs either Toughness or Iron Will", None, ["0", "2", None]), ("needs Darkvision, and Toughness or Iron Will", "1", ["0", "2", None]),
                                   ("needs Toughness, Iron Will or Darkvision", None, ["0", "2", "1"]), ("needs one of Toughness, Iron Will and Darkvision", None, ["0", "2", "1"]), ("needs Toughness and Iron Will", "0", [None, None, None])):
            with self.subTest(said):
                (first, *those), told = self.needs(said, "PREREQFEAT1", *any_of)
                self.assertEqual((first, those[:3]), (both, either))
                self.assertNotIn("NOT", told)
        self.assertIn("Prerequisite: Toughness or Iron Will, Hide 5", self.needs("needs Toughness or Iron Will and 5 ranks in Hide")[1])
        made = self.one("Shadow Priest: a prestige class like a cleric, needs Lore 5 and Toughness or Iron Will, d8")
        asks = [row[:3] for row in hakbox.Table(next(data for name, data in made.files.items() if name.startswith("cls_pres_"))).rows]
        self.assertEqual(asks, [["Lore", "SKILL", "0"], ["Toughness", "FEATOR", "0"], ["Iron_Will", "FEATOR", "2"]])
        self.assertIn("Toughness or Iron Will", made.made[0].told)

    def test_what_the_table_has_no_room_for_is_said(self):
        """A third needed feat or skill was left out without a word: who asked for it thought that it counts"""
        for said, columns, cells, words in (
                ("needs Toughness, Iron Will and Darkvision", ("PREREQFEAT1", "PREREQFEAT2", "OrReqFeat0"), ["0", "2", None], "two feats at most, so Toughness and Iron Will are needed, and Darkvision is NOT"),
                ("needs 3 ranks in Lore, 4 ranks in Hide and 5 ranks in Concentration", ("REQSKILL", "REQSKILL2"), ["0", "1"], "so Lore 3 and Hide 4 are needed, and Concentration 5 is NOT"),
                ("needs Toughness or Iron Will, and Darkvision or Resist Cold Energy", ("OrReqFeat0", "OrReqFeat1", "OrReqFeat2"), ["0", "2", None], "so Toughness or Iron Will is needed, and Darkvision or Resist Cold Energy is NOT"),
                ("needs fighter 4 or wizard 4", ("MinLevel",), [None], "the level of one class only"),
                ("needs a will save of +6", ("MinFortSave",), [None], "for no will save"),
                ("needs Toughness or strength 15", ("PREREQFEAT1", "MINSTR"), ["0", "15"], "All else that was said is needed together")):
            with self.subTest(said):
                self.assertEqual(self.needs(said, *columns)[0], cells)
                self.assertIn(words, self.needs(said)[1])
        self.assertIn("so Darkvision is NOT enough", self.needs("needs one of Toughness, Iron Will, Resist Cold Energy, Toughness, Iron Will and Darkvision")[1])
        for said in ("needs Toughness and Iron Will", "needs fighter 4", "needs Bravery in woods or courage", "needs fighter or wizard", "needs strength 15 and 3 ranks in Lore"):
            self.assertNotRegex(self.needs(said)[1], "NOT|at most|together|one class only", said)
        self.assertIn("A class can't ask for a level", self.one("Shadow Priest: a prestige class like a cleric, needs fighter 4, d8").made[0].told)

    def test_a_save_and_the_first_level(self):
        for said in ("needs a fortitude save of +8", "needs +8 fortitude", "needs base fort save 8", "needs a fortitude save bonus of 8"):
            self.assertEqual(self.needs(said, "MinFortSave")[0], ["8"], said)
        for said in ("only at first level", "can only be taken at 1st level", "it can be chosen only at level 1", "at first level only", "only at character creation"):
            self.assertEqual(self.needs(said, "MaxLevel")[0], ["1"], said)
        self.assertIn("Prerequisite: Toughness, fortitude save +8, only at 1st level", self.needs("needs Toughness and a fortitude save of +8, only at first level")[1])
        self.assertEqual(self.needs("needs Toughness, every elf gets it at level 1", "MaxLevel")[0], [None])
        rows = hakbox.Table(self.one("Iron Hide: a feat, +1/+2 natural armor, only at first level").files["feat.2da"])
        self.assertEqual([row[rows.column("MaxLevel")] for row in rows.rows[1116:]], ["1", None])  # or nobody could ever take the second step

    def test_steps(self):
        made = self.one("Iron Hide: a feat, +1/+2/+4 natural armor, needs Toughness")
        rows = hakbox.Table(made.files["feat.2da"])
        at = {c: rows.column(c) for c in ("LABEL", "SUCCESSOR", "PREREQFEAT1", "PREREQFEAT2")}
        self.assertEqual([[row[k] for k in at.values()] for row in rows.rows[1116:]], [["Iron_Hide", "1117", "0", None], ["Iron_Hide_II", "1118", "1116", "0"], ["Iron_Hide_III", None, "1117", "0"]])
        self.assertRegex(made.scripts["rule_passive"], r"(?s)Give\(1116, EffectACIncrease\(1, AC_NATURAL_BONUS\), 1117\);.*Give\(1117, EffectACIncrease\(2, AC_NATURAL_BONUS\), 1118\);.*Give\(1118, EffectACIncrease\(4, AC_NATURAL_BONUS\)\);")
        self.assertEqual(callings.steps_of("a cone of fire, 2d6 fire damage, in 3 steps")[2], "a cone of fire, 6d6 fire damage")
        self.assertEqual(callings.steps_of("damage reduction 5/+1"), ["damage reduction 5/+1"])

    def test_a_choice(self):
        made = self.one("Dragon Breath: a feat, 3/day a cone of a choice of fire, cold or acid, 4d6 damage, reflex half")
        rows, at = hakbox.Table(made.files["feat.2da"]), hakbox.Table(self.files["feat.2da"]).column("MASTERFEAT")
        self.assertEqual([(row[0], row[at]) for row in rows.rows[1116:]], [("Dragon_Breath_fire", "1"), ("Dragon_Breath_cold", "1"), ("Dragon_Breath_acid", "1")])
        self.assertEqual(self.row(made, "masterfeats", 1)["LABEL"], "Dragon_Breath")
        self.assertIn("DAMAGE_TYPE_COLD", made.scripts["ft_dragonbreatc" if "ft_dragonbreatc" in made.scripts else [n for n in made.scripts if n.startswith("ft_")][1]])
        self.assertEqual(len([n for n in made.scripts if n.startswith("ft_")]), 3)

    def test_somebody_has_it(self):
        """"With the feats Dodge and Moon Step" was a rest that nobody understood, and the answer advised to make a sky"""
        theirs = hakbox.Table(self.files["feat.2da"])
        theirs.rows.append([{"LABEL": "MoonStep", "FEAT": str(0x1000000 + 60), "ALLCLASSESCANUSE": "1"}.get(c) for c in theirs.columns])
        self.files["feat.2da"] = theirs.data()
        with mock.patch.dict(NAMES, {60: "Moon Step"}):
            for line, rest, some in (("a wizard with the feat Moon Step", "a wizard", ((1116, "Moon Step"),)), ("a guard with the feats Toughness, iron will and Moon Step, in chainmail", "a guard, in chainmail", ((0, "Toughness"), (2, "iron will"), (1116, "Moon Step"))),
                                     ("a guard who has the Iron Will feat and a sword", "a guard and a sword", ((2, "Iron Will"),)), ("a guard with Toughness and Iron Will as feats", "a guard", ((0, "Toughness"), (2, "Iron Will"))),
                                     ("a guard with toughness", "a guard with toughness", None), ("a man known for his feats", "a man known for his feats", None)):
                with self.subTest(line):
                    self.assertEqual(callings.heard(line, ()), (rest, some))
            fields = {"FeatList": [{"Feat": 3}, {"Feat": 0}]}
            self.assertEqual(callings.give(fields, ((0, "Toughness"), (1116, "moon step")), {}, (), "Mira"), ["Mira has the feats Toughness and Moon Step."])
            self.assertEqual([int(one["Feat"]) for one in fields["FeatList"]], [3, 0, 1116])
        self.assertEqual((callings.give({}, None, {}, (), "x"), callings.told(None), callings.told(((0, "Toughness"),))), ([], "", "will have the feat Toughness"))

    def test_a_race_or_class_of_the_game_gets_it(self):
        made = self.one("Deep Sight: a feat, darkvision and +2 search, every elf has it, fighters get it at level 3")
        self.assertIn("1116", [r[1] for r in hakbox.Table(made.files["race_feat_all.2da"]).rows])
        self.assertIn(["1116", "3", "3"], [r[1:4] for r in hakbox.Table(made.files["cls_feat_all.2da"]).rows])
        self.assertIn("Fighters get it at level 3; Elf have it from the start", made.made[0].told)

    def test_what_it_asks_for(self):
        made = self.one("Iron Hide: a feat, +2 armor, needs wizard 5")
        self.assertEqual([self.row(made, "feat", 1116).get(k) for k in ("MinLevel", "MinLevelClass", "ALLCLASSESCANUSE")], ["5", "5", "0"])
        self.assertIn("can't ask for level 9", self.one("Iron Hide: a feat, +2 armor, needs level 9").made[0].told)

    def test_creatures_have_it_from_the_start(self):
        own = {"rule_passive.nss": b"    Give(1116, EffectACIncrease(2));  // Iron Hide\n", "rule_on_spawn.ncs": b""}
        some = lambda script, feat: gff.Struct(0, FeatList=gff.List([gff.Struct(1, Feat=gff.Word(feat))]), ScriptSpawn=gff.ResRef(script))
        one, other, plain = some("nw_c2_default9", 1116), some("my_spawn", 1116), some("nw_c2_default9", 5)
        self.assertEqual((rulebench.woken(one, own, "Ann"), str(one["ScriptSpawn"])), ("", "rule_on_spawn"))
        self.assertIn("has an OnSpawn of its own (my_spawn)", rulebench.woken(other, own, "Ben"))
        rulebench.woken(plain, own, "Cid")
        self.assertEqual((str(other["ScriptSpawn"]), str(plain["ScriptSpawn"])), ("my_spawn", "nw_c2_default9"))


class Races(Lives):
    def test_a_race_has_all_it_needs(self):
        made = self.one("a race of frost dwarves, +2 constitution, -2 charisma, resistant to cold, bluish skin")
        row = self.row(made, "racialtypes", 30)
        self.assertEqual((row["Label"], row["ConAdjust"], row["ChaAdjust"], row["StrAdjust"], row["PlayerRace"], row["Appearance"], row["FavoredEnemyFeat"]), ("Frost_Dwarf", "2", "-2", "0", "1", "34", "1116"))
        self.assertEqual([r[1] for r in hakbox.Table(made.files["race_feat_frostd.2da"]).rows], ["1", "4"])
        self.assertIn("1116", [r[1] for r in hakbox.Table(made.files["cls_feat_all.2da"]).rows])
        self.assertEqual(sum(r[2] == "30" for r in hakbox.Table(made.files["portraits.2da"]).rows), 4)
        self.assertEqual(made.people, ["a dwarf with bluish skin"])
        self.assertIn("Frost Dwarves are kin of the dwarves", made.made[0].told)

    def test_somebody_of_it(self):
        self.kept(self.one("a race of frost dwarves, +2 constitution, bluish skin"))
        self.assertEqual(ancestry.meant_in("a frost dwarf smith"), ("a dwarf smith, bluish skin", 30))
        self.assertEqual(ancestry.meant_in("a dwarf smith"), ("a dwarf smith", None))
        one = gff.Struct(0, Race=gff.Byte(0), FeatList=gff.List([gff.Struct(1, Feat=gff.Word(n)) for n in (1, 0)]))
        self.files["race_feat_frostd.2da"] = table(["FeatLabel", "FeatIndex"], [{"FeatLabel": "x", "FeatIndex": 4}])
        ancestry.born(one, 30)
        self.assertEqual((int(one["Race"]), [int(f["Feat"]) for f in one["FeatList"]]), (30, [0, 4]))

    def test_what_grows_on_a_people_is_on_everybody_of_it(self):
        """Horns, tail and beard of a race were "Not used", so nobody of it had them"""
        made = self.one("a race of emberkin: dark red skin, black ram horns and a long forked tail, +2 charisma")
        self.assertEqual(made.people, ["a human with dark red skin, black ram horns and a long forked tail"])
        self.assertNotIn("Not used", made.made[0].told)
        self.assertIn("SetCreatureTailType", made.made[0].told)
        self.kept(made)
        self.assertEqual(ancestry.known_in("an emberkin smith"), "an emberkin smith, black ram horns, a long forked tail")
        self.assertEqual(ancestry.known_in("an emberkin smith with one broken horn"), "an emberkin smith with one broken horn, a long forked tail")
        self.assertEqual(ancestry.known_in("a smith"), "a smith")
        self.assertIn(ancestry.known_in, [giver.means for giver in shelf.GIVERS])
        plain = self.one("a race of tailors: once a day a tail attack")  # part of something else
        self.assertNotIn("known by", plain.made[0].told)

    def test_people_without_the_games_tables(self):
        """On a computer without the game, such as GitHub's, a sentence about somebody stays as it is"""
        line = "a dwarf smith who knows the woods"
        with mock.patch.object(ancestry.Rules, "rows", side_effect=ValueError("There is no racialtypes.2da in the module's haks or the game.")):
            self.assertEqual((ancestry.meant_in(line), spellbook.known_in(line)), ((line, None), (line, [])))

    def test_a_library_can_give_it_a_body(self):
        """And the script gives it to its players, for no table of the game can say so"""
        meant, asked = SimpleNamespace(title="the body of a cat", shown="with the body of a cat"), []
        cat = shelf.Shape(lambda name, text: (text.replace("whiskers", ""), meant) if "whiskers" in text else (text, None), lambda *given: asked.append(given[:3]) or ["It purrs"])
        with mock.patch.object(shelf, "SHAPES", [cat]):
            made = self.one("a race of tabaxi: whiskers, +2 dexterity")
            row = self.row(made, "racialtypes", 30)
            self.assertEqual((row["Appearance"], row["DexAdjust"]), ("6", "2"))
            self.assertEqual(asked, [(meant, "Tabaxi", 30)])
            self.assertEqual(made.people, ["a human, with the body of a cat, undressed"])
            told = made.made[0].told
            self.assertIn("with the body of a cat. Players find it", told)
            self.assertIn("- It purrs", told)
            self.assertNotIn("Not used", told)
            self.assertNotIn("Nobody said which race", told)
            script = made.scripts["rule_passive"]
            self.assertEqual(script.count("    Shape();"), 1)
            self.assertIn("nNow == 3 || nNow == 5 || nNow == 6 || nNow == 8", script)  # who rides
            self.assertIn("rule_on_enter", made.scripts)
            self.kept(made)
            self.one("a race of tabaxi: +2 dexterity")  # said again without it
            self.assertEqual(asked[-1], (None, "Tabaxi", 30))
            again = self.one("Quick Feet: a feat, 15% faster")  # what comes later leaves the line where it is
            self.assertEqual(again.scripts["rule_passive"].count("    Shape();"), 1)

    def test_without_such_a_library_it_has_the_body_of_a_human(self):
        with mock.patch.object(shelf, "SHAPES", []):
            made = self.one("a race of lizardfolk: green scales, a long tail, a snout, +2 strength")
        self.assertIn("the bodies of humans", made.made[0].told)
        self.assertIn("Not used: a snout", made.made[0].told)
        self.assertNotIn("rule_passive", made.scripts)

    def test_every_number_can_be_said(self):
        made = self.one("Rock Kin: a race like dwarves, small, 20% smaller, +4 hide and spot, +2 fortitude, -2 will, +2 saves against poison, 50% immune to fire, damage reduction 5/+1, +2 natural armor, +20% speed, twice a day a cone of acid, 2d6 acid damage, age 60, "
                        "32 points to buy abilities, a feat every 2 levels")
        row = self.row(made, "racialtypes", 30)
        self.assertEqual((row["AGE"], row["AbilitiesPointBuyNumber"], row["NormalFeatEveryNthLevel"]), ("60", "32", "2"))
        look = self.row(made, "appearance", int(row["Appearance"]))
        self.assertEqual((look["RACE"], look["SIZECATEGORY"]), ("D", "2"))
        always = made.scripts["rule_passive"]
        for one in ("EffectSkillIncrease(SKILL_HIDE, 4)", "EffectSkillIncrease(SKILL_SPOT, 4)", "SAVING_THROW_FORT, 2", "EffectSavingThrowDecrease(SAVING_THROW_WILL, 2)", "SAVING_THROW_TYPE_POISON", "EffectDamageImmunityIncrease(DAMAGE_TYPE_FIRE, 50)",
                    "EffectDamageReduction(5, DAMAGE_POWER_PLUS_ONE)", "EffectACIncrease(2, AC_NATURAL_BONUS)", "EffectMovementSpeedIncrease(20)", ", 0.80);  // Rock Kin Stature"):
            self.assertIn(one, always)
        self.assertNotIn("Not used", made.made[0].told)
        self.assertIn("the script rule_passive gives what it does", made.made[0].told)

    def test_a_body_of_its_own_stays_when_the_race_is_changed(self):
        sentence = "Rock Kin: a race like dwarves, large size, +2 strength"
        self.kept(self.one(sentence))
        looks, races = hakbox.Table(self.files["appearance.2da"]), hakbox.Table(self.files["racialtypes.2da"])
        n = int(races.rows[30][races.column("Appearance")])
        looks.rows[n][looks.column("RACE")] = "X"
        self.files["appearance.2da"] = looks.data()
        for more in ("", ", resist fire 5"):
            made = self.one("Rock Kin: a race like dwarves, small size, +4 strength" + more)
            row = self.row(made, "racialtypes", 30)
            self.assertEqual((row["Appearance"], row["StrAdjust"]), (str(n), "4"))
            look = self.row(made, "appearance", n)
            self.assertEqual((look["RACE"], look["SIZECATEGORY"]), ("X", "2"))
            self.assertIn("a body of its own (models with the letter X)", made.made[0].told)
        self.assertEqual(self.row(self.one("Rock Kin: a race like dwarves"), "racialtypes", 30)["Appearance"], str(n))

    def test_a_look_of_a_race_follows_its_words(self):
        self.kept(self.one("Rock Kin: a race like dwarves, large size"))
        for sentence, letter, size in (("Rock Kin: a race like elves", "E", "3"), ("Rock Kin: a race like dwarves", "D", "3"), ("Rock Kin: a race like dwarves, small size", "D", "2")):
            made = self.one(sentence)
            look = self.row(made, "appearance", int(self.row(made, "racialtypes", 30)["Appearance"]))
            self.assertEqual((look["LABEL"], look["RACE"], look["SIZECATEGORY"]), ("Rock_Kin", letter, size), sentence)

    def test_faster_slower_and_the_kind_of_damage(self):
        made = self.one("Rok: a race like elves, 10% slower\nZip: a feat, 15% faster and +2 lightning damage")
        self.assertIn("EffectMovementSpeedDecrease(10)", made.scripts["rule_passive"])
        self.assertIn("EffectMovementSpeedIncrease(15)", made.scripts["rule_passive"])
        self.assertIn("EffectDamageIncrease(DAMAGE_BONUS_2, DAMAGE_TYPE_ELECTRICAL)", made.scripts["rule_passive"])

    def test_a_choice_ends_where_other_words_begin(self):
        made = self.one("Drake Breath: a feat with a choice of fire, cold or acid, once per day, a cone, 4d6 damage, reflex half")
        self.assertIn("rows 1116, 1117, 1118 of", made.made[0].told)

    def test_a_spell_of_the_game_as_a_power(self):
        made = self.one("Moon Kin: a race like elves, once a day fireball")
        self.assertIn("Moon Kin Fireball: a feat that runs the game's own spell", made.made[0].told)
        spells = made.files["spells.2da"].decode()
        line = next(l for l in spells.splitlines() if "Moon_Kin_Fireball" in l)
        self.assertIn(self.row(made, "spells", int(line.split()[0]))["ImpactScript"].lower(), self.files["spells.2da"].decode().lower())

    def test_what_nobody_understands_is_no_gift(self):
        self.assertIn("Not used: once a day gloomy", self.one("Moon Kin: a race like elves, once a day gloomy").made[0].told)

    def test_words_for_scores_and_a_power(self):
        made = self.one("Moon Kin: a race like elves, clever but frail, once a day invisible for 1 minute")
        row = self.row(made, "racialtypes", 30)
        self.assertEqual((row["IntAdjust"], row["ConAdjust"], row["Appearance"]), ("2", "-2", "42"))
        self.assertIn("ft_moonkinbles", made.scripts)

    def test_the_check_names_what_points_to_nothing(self):
        self.kept(self.one("a race of frost dwarves\na storm knight: a warrior who gets lightning powers, d10"))
        tables, own = lambda t: hakbox.Table(self.files[f"{t}.2da"]), {n.replace(".nss", ".ncs"): b"" for n in self.own}
        self.assertEqual((ancestry.check(30, tables, self.files.get, own), callings.check("class", 43, tables, self.files.get, own)), ([], []))
        self.files.pop("race_feat_frostd.2da"), self.files.pop("cls_feat_stormk.2da")
        self.assertRegex(" ".join(ancestry.check(30, tables, self.files.get, own) + callings.check("class", 43, tables, self.files.get, own)), "(?i)no race_feat_frostd.*no cls_feat_stormk")


if __name__ == "__main__":
    unittest.main()
