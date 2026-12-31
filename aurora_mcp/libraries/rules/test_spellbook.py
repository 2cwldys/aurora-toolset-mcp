"""Tests of own spells and texts. The tables and models are made up: GitHub has no game."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import aurora_mcp
import content
import hakbox
import module_check
import newmodule
import owntext
import palette
import rules
import scenes
import shelf
import spellbook
import spelllist
import spellparts
import spellfx
import switcher
import terrain
import tilebook

SPELLS = """Label Name IconResRef School Range VS MetaMagic TargetType ImpactScript Bard Cleric Druid Paladin Ranger Wiz_Sorc Innate ConjTime ConjAnim ConjHeadVisual ConjHandVisual ConjGrndVisual ConjSoundVFX ConjSoundMale
ConjSoundFemale CastAnim CastTime CastHeadVisual CastHandVisual CastGrndVisual CastSound Proj ProjModel ProjType ProjSpwnPoint ProjSound ProjOrientation ImmunityType ItemImmunity SubRadSpell1 SubRadSpell2 SubRadSpell3 SubRadSpell4
SubRadSpell5 Category Master UserType SpellDesc UseConcentration SpontaneouslyCast AltMessage HostileSetting FeatID Counter1 Counter2 HasProjectile TargetShape TargetSizeX TargetSizeY TargetFlags""".split()
NAMES = {1: "Fireball", 2: "Slow", 3: "Haste", 4: "Odd Spell", 5: "Caster Level(s): Wizard / Sorcerer 2\nInnate Level: 2\n\nIt is odd.", 11: "Wizard", 12: "Cleric", 13: "Fighter", 14: "Druid", 15: "Bard", 16: "Sorcerer"}
MODEL = """newmodel vim_test
setsupermodel vim_test NULL
beginmodelgeom vim_test
node dummy vim_test
  parent NULL
endnode
node emitter Flame
  parent vim_test
  colorstart 1.0 0.3 0.1
  colorend 1.0 0.1 0.0
  birthrate 20
  texture fxpa_test
  update Fountain
endnode
endmodelgeom vim_test
newanim impact vim_test
  length 1.0
  transtime 0.1
  animroot vim_test
  node emitter Flame
    parent vim_test
    colorstartkey 2
      0.0 1.0 0.3 0.1
      1.0 0.5 0.1 0.0
  endnode
doneanim impact vim_test
donemodel vim_test
"""
SCRIPT = 'void main()\n{\n    effect e = EffectVisualEffect(VFX_IMP_60);\n    if (GetSpellId() == 3) SpeakString("odd");\n}\n'


def table(columns, rows):
    made = hakbox.Table(b"2DA V2.0\r\n\r\n   " + " ".join(columns).encode() + b"\r\n")
    made.rows = [[None if row.get(c) is None else str(row[c]) for c in columns] for row in rows]
    return made.data()


def game(first=0x1000000):
    """first: what is added to the numbers of its texts. They stand in for those of a module's own .tlk, or, with 0, for the game's"""
    text = lambda n: first + n
    spell = lambda label, name, **more: {"Label": label, "Name": text(name), "SpellDesc": text(5), "UserType": 1, "School": "V", "Range": "L", "Innate": 3, "ImpactScript": "x_" + label.lower(), "ConjHandVisual": "vim_test"} | more
    casts = lambda label, name, column, learns, **more: {"Label": label, "Name": text(name), "PlayerClass": 1, "SpellTableColumn": column, "SpellGainTable": "gain", "MemorizesSpells": learns} | more
    files = {"spells.2da": table(SPELLS, [spell("Fireball", 1, Wiz_Sorc=3), spell("Slow", 2, Wiz_Sorc=3, Bard=3), spell("Haste", 3, Wiz_Sorc=3), spell("Odd", 4, Wiz_Sorc=2)]),
             "classes.2da": table(["Label", "Name", "PlayerClass", "SpellTableColumn", "SpellGainTable", "MemorizesSpells"],
                                  [{"Label": "Fighter", "Name": text(13), "PlayerClass": 1}, casts("Wizard", 11, "Wiz_Sorc", 1), casts("Cleric", 12, "Cleric", 1), casts("Druid", 14, "Druid", 1), casts("Bard", 15, "Bard", 0), casts("Sorcerer", 16, "Wiz_Sorc", 0)]),
             "racialtypes.2da": table(["Label", "Name"], []), "feat.2da": table(["LABEL", "FEAT"], []), "skills.2da": table(["Label", "Name"], []), "itempropdef.2da": table(["Label", "Name"], []),
             "gain.2da": table(["Level", *(f"SpellLevel{n}" for n in range(10))], [{"Level": n, **{f"SpellLevel{s}": 2 for s in range(10) if s * 2 - 1 <= n}} for n in range(1, 21)]),
             "visualeffects.2da": table(["Label", "Type_FD", "Imp_Impact_Node", "ProgFX_Duration", "SoundImpact"], [{"Label": f"VFX_IMP_{n}", "Type_FD": "F", "Imp_Impact_Node": "vim_test", "ProgFX_Duration": 0} for n in range(560)]),
             "progfx.2da": table(["Label", "Type", "Param1"], [{"Label": "Beam", "Type": 5, "Param1": "vim_test"}]),
             "vfx_persistent.2da": table(["LABEL", "SHAPE", "RADIUS", "ONENTER", "ONEXIT", "HEARTBEAT", "NUMACT01", "MODEL01"], [{"LABEL": f"VFX_PER_{n}", "SHAPE": "C", "RADIUS": 5, "NUMACT01": 4, "MODEL01": "vim_test"} for n in range(47)]),
             "iprp_spells.2da": table(["Label", "Name", "CasterLvl", "InnateLvl", "Cost", "SpellIndex", "PotionUse", "WandUse", "GeneralUse", "Icon"], [{"Label": "Fireball", "SpellIndex": 0}]),
             "des_crft_scroll.2da": table(["Label", "Wiz_Sorc", "Cleric", "Paladin", "Druid", "Ranger", "Bard"], [{"Label": "FIREBALL", "Wiz_Sorc": "NW_X"}]),
             "nw_it_sparscr309.uti": module_check.packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("nw_it_sparscr309"), BaseItem=gff.Int(75), PropertiesList=gff.List([])), b"UTI "),
             "x_odd.nss": SCRIPT.encode(), "vim_test.mdl": MODEL.encode(), "vco_mehanfire02.mdl": MODEL.replace("vim_test", "vco_mehanfire02").encode()}
    return files


# What spells take from the include files of the game, in our own words: so their scripts can be compiled
INCLUDES = {"x2_inc_spellhook.nss": "int X2PreSpellCastCode() { return TRUE; }\n", "x0_i0_spells.nss": """const int SPELL_TARGET_ALLALLIES = 1;
const int SPELL_TARGET_STANDARDHOSTILE = 2;
const int SPELL_TARGET_SELECTIVEHOSTILE = 3;
int spellsIsTarget(object oTarget, int nTargetType, object oSource) { return oTarget != oSource; }
int GetScaledDuration(int nActualDuration, object oTarget) { return nActualDuration; }
int MyResistSpell(object oCaster, object oTarget, float fDelay = 0.0) { return 0; }
int MySavingThrow(int nSavingThrow, object oTarget, int nDC, int nSaveType = SAVING_THROW_TYPE_NONE, object oSaveVersus = OBJECT_SELF, float fDelay = 0.0) { return Random(2); }
void RemoveSpellEffects(int nSpell_ID, object oCaster, object oTarget) { RemoveEffect(oTarget, GetFirstEffect(oTarget)); }
void RemoveSpecificEffect(int nEffectTypeID, object oTarget) { RemoveEffect(oTarget, GetFirstEffect(oTarget)); }
void spellsDispelMagic(object oTarget, int nCasterLevel, effect eVis, effect eImpac, int bAll = TRUE, int bBreachSpells = FALSE) { RemoveEffect(oTarget, eVis); }
"""}


def world():
    """The same as a whole small game, for kept results: also with what flies and is heard when a spell is cast. Its scripts are compiled there"""
    import paper
    import test_smallgame
    return paper.World(game(0) | test_smallgame.functions() | {name: code.encode() for name, code in INCLUDES.items()} | {"vpr_los.mdl": MODEL.replace("vim_test", "vpr_los").encode(), "vs_chant_evoc_lm.wav": b"RIFF", "vs_chant_evoc_lf.wav": b"RIFF"}, NAMES)


class Made(unittest.TestCase):
    def setUp(self):
        self.files = game()
        self.enterContext(mock.patch.object(terrain, "game_files", lambda: self.files))
        self.enterContext(mock.patch.object(palette, "own", lambda n: NAMES.get(n - 0x1000000, "")))
        self.enterContext(mock.patch.object(palette, "game_text", lambda n: ""))
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(content, "destination", lambda name: self.dir))
        self.own = {}

    def read(self, sentence, title="", **more):
        return spellbook.understood(sentence, title, **more)

    def make(self, what, name=""):
        # the texts of the game stand in for a module's own .tlk here, so ours are looked at by number behind them
        talk = owntext.Talk("", "zz")
        with mock.patch.object(owntext, "Talk", lambda used, hak: talk), mock.patch.object(owntext, "FIRST", 0x1001000):
            return rules.made(what, name, "zz", lambda t: hakbox.Table(self.files[f"{t}.2da"]), self.own)

    def row(self, made, table_, n):
        rows = hakbox.Table(made.files[f"{table_}.2da"])
        return {c: v for c, v in zip(rows.columns, rows.rows[n]) if v is not None}


class Sentences(Made):
    def test_the_whole_of_a_sentence(self):
        one = self.read("Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half, leaves frost on the ground")
        self.assertEqual((one.title, one.levels, one.way, one.power, one.radius, one.save, one.half, one.leaves, one.tone, one.school, one.range), ("Ice Burst", {"Wiz_Sorc": 3}, "ball", "fire", 1.67, "Reflex", True, "cold", "blue", "V", "L"))
        self.assertEqual([(dice.words(), kind) for dice, kind in one.damage], [("5d6", "cold")])
        self.assertEqual((one.unused, one.notes), ([], []))

    def test_many_ways_to_say_it(self):
        for text, wanted in {
            "a holy light that heals 2d8 for clerics of level 2": dict(levels={"Cleric": 2}, way="touch", power="divine", harms=False),
            "a curse with green smoke that slows for a minute": dict(smoke=True, tone="green", seconds=(60, False), save="Will", half=False, school="N"),
            "an explosion of ice around the caster, 1d6 cold per level up to 8d6, wizard 3 and druid 4": dict(way="wave", power="cold", levels={"Wiz_Sorc": 3, "Druid": 4}),
            "a cloud of poisonous gas that poisons everyone, druid 5": dict(way="field", seconds=(6, True), save="Fortitude"),
            "a red lightning bolt, 1d8 electricity damage per level, up to 10d8, sorcerer 4, reflex half": dict(way="line", power="electricity"),
            "hastes all friends for 1 round per level, wizard 6": dict(who="friends", way="wave", radius=10.0, seconds=(6, True)),
            "teleports the caster, wizard 4": dict(teleports=True, way="self"),
            "the caster becomes immune to fear and resists fire 20": dict(who="self", range="P", does=[("resist", 20, "fire"), ("immune", 0, "fear")]),
            "a scream that stuns and deafens enemies in a cone, bard 4, will negates, no spell resistance": dict(way="cone", resist=False, levels={"Bard": 4}),
            "a black ray that drains life, 4d6 negative damage": dict(way="beam", drains=True, save="none"),
            "turns the target to stone, wizard 6": dict(does=[("petrify", 0, "")], save="Fortitude"),
            "+2 weapon damage for all friends for a minute": dict(damage=[], does=[("harder", 2, "")], who="friends"),
            "cures poison and disease, druid 3": dict(cures=[("cure", "poison and disease")], harms=False),
        }.items():
            with self.subTest(text):
                one = self.read(text)
                self.assertEqual({key: getattr(one, key) for key in wanted}, wanted)
                self.assertEqual(one.unused, [])

    def test_like_one_of_the_game(self):
        one = self.read("like Fireball, but purple and with thunder", sounds=lambda words: f"found_{words}")
        self.assertEqual((one.damage[0][0].most, one.radius, one.tone, one.voice, one.levels, one.copy_of), (10, 6.67, "purple", "found_thunder", {"Wiz_Sorc": 3}, -1))
        self.assertEqual(self.read("like Slow but for clerics of level 4").levels, {"Cleric": 4})
        self.assertEqual(self.read("like Odd Spell, but green").copy_of, 3)
        with self.assertRaisesRegex(ValueError, "No spell of the game is called 'firebal'.*Nothing was made"):
            self.read("like Firebal, but green")

    def test_what_nobody_said_is_named(self):
        one = self.read("a fire spell with a big hat")
        self.assertEqual(one.unused, ["hat"])
        self.assertTrue(any("wasn't said" in note for note in one.notes) and any("fits its strength" in note for note in one.notes))
        self.assertTrue(any("STRONG" in note for note in self.read("a ball of fire, 20d6 fire damage in a huge circle, wizard 1").notes))
        with self.assertRaisesRegex(ValueError, "Nothing was made"):
            self.read("a ball of fire, 200d6 damage")

    def test_a_spell_for_one_kind_of_creature(self):
        """"turns all undead" became a wave of shadow that harmed everybody"""
        for text, only, does, way in (("turns all undead around the caster, cleric 3", "undead", ["turn"], "wave"), ("a spell that turns undead", "undead", ["turn"], "wave"),
                                      ("a wave of holy light, 1d10 divine damage per level up to 20d10 to the undead, will save or they are turned 1 round per level", "undead", ["turn"], "wave"),
                                      ("a bolt of light, 5d6 damage to undead only", "undead", [], "bolt"), ("a cone of fire that only hurts animals, 4d6", "animals", [], "cone"), ("a wave that heals all living creatures for 2d8", "living", [], "wave"),
                                      ("6d6 negative damage, turns the target to stone", "", ["petrify"], "bolt"), ("a ball of fire, 5d6 fire damage", "", [], "ball")):
            one = self.read(text)
            self.assertEqual((one.only, [key for key, *_ in one.does], one.way, one.unused), (only, does, way, []), text)
        self.assertEqual(self.read("a spell that heals the living only, 3d8").heal.words(), "3d8")
        for text, harms in (("a spell that heals 3d8", True), ("a spell that heals the living only, 3d8", False), ("a spell that heals undead only, 3d8", False)):  # "The undead are harmed instead", for a spell that passes them by
            one = self.read(text)
            self.assertEqual(("harmed instead" in spellbook.story(one), "DAMAGE_TYPE_POSITIVE" in spellbook.strike(one, {"hit": 68, "stays": []})), (harms, harms), text)
        self.assertEqual(self.read("a bolt of light, 5d6 damage to undead only").damage[0][1], "divine")
        said = spellbook.strike(self.read("turns all undead around the caster, cleric 3"), {"hit": 98, "stays": []})
        self.assertIn("if (nRace != RACIAL_TYPE_UNDEAD)  // it does nothing to others\n        return;\n    SignalEvent", said)
        self.assertIn("effect eLasting = EffectTurned();", said)
        self.assertIn("nRace == RACIAL_TYPE_UNDEAD || nRace == RACIAL_TYPE_CONSTRUCT", spellbook.strike(self.read("a wave that heals all living creatures for 2d8"), {"hit": 68, "stays": []}))

    def test_a_shield_that_wears_out(self):
        """What it absorbs was thrown at the target as damage, and so was what it does to attackers"""
        one = self.read("Ice Shield: damage reduction 25/+5 that absorbs 10 points per level up to 150, hurts attackers for 1d6 cold damage, the skin turns to ice, 1 turn per level, wizard 5")
        self.assertEqual((one.damage, one.harms, one.absorbs, one.skin, one.power, one.who, one.unused), ([], False, (10, True, 150), "ice", "cold", "friends", []))
        said = spellbook.strike(one, {"hit": 0, "stays": [465]})
        self.assertIn("EffectDamageReduction(25, DAMAGE_POWER_PLUS_FIVE, (nLevel > 15 ? 150 : nLevel * 10))", said)
        self.assertIn("EffectDamageShield(0, DAMAGE_BONUS_1d6, DAMAGE_TYPE_COLD)", said)
        self.assertIn("gone sooner when it has taken 10 points of damage per caster level, to a maximum of 150", spellbook.story(one))
        self.assertIn("for 1d6 points of cold damage", spellbook.story(one))
        for text, absorbs in (("stone skin that absorbs 100 points", (100, False, 0)), ("a spell that absorbs 50 damage", (50, False, 0)), ("damage reduction 10/+3, absorbs 5 points per level", (5, True, 0)), ("damage reduction 25/+5 that absorbs 10 damage per level up to 150", (10, True, 150)), ("stone skin", None)):
            one = self.read(text)
            self.assertEqual((one.absorbs, one.damage, one.harms), (absorbs, [], False), text)
        self.assertIn("EffectDamageReduction(10, DAMAGE_POWER_PLUS_THREE, 100)", spellbook.strike(self.read("stone skin that absorbs 100 points"), {"hit": 0, "stays": []}))
        one = self.read("whoever strikes the caster takes 3d6 fire damage")
        self.assertEqual(one.does, [("damageshield", 0, "2d10 fire")])
        self.assertTrue(any("can't throw 3d6" in note for note in one.notes), one.notes)

    def test_which_sentences_are_spells(self):
        for text in ("a spell Ice Burst: shards of ice fly from the hand, 6d6 cold damage", "A new spell Ice Burst, 6d6 cold damage", "make a cold spell Ice Burst that deals 6d6 cold damage", "the spell: Ice Burst, a ball of ice"):
            self.assertEqual(self.read(text).title, "Ice Burst", text)  # it became "Arcane Burst"
        for text in ("New spell: a ball of fire, 5d6 fire damage", "a spell that Selene casts", "a spell like Fireball, but green"):
            self.assertEqual(spellbook.name_in(text)[0], "", text)
        for text in ("a ball of fire, 5d6 fire damage", "like Fireball, but green", "a fire spell", "a curse with green smoke", "Ice Burst: heals 2d8", "Ice Shield: a shield of cold around the caster, 2d6 damage", "a spell that throws longswords, 3d6 damage"):
            self.assertTrue(spellbook.is_spell(text), text)
        for text in ("a frost mage who knows Fireball", "an old wizard, level 5", "a sword that deals 1d6 fire damage", "a table with a candle", "a cursed knight", "a potion that heals 2d8", "a guard like Marta",
                     "a longsword called Sunray, +2, 1d6 fire damage", "a round wooden shield, 1d6 cold damage", "two scimitars with 1d6 acid damage", "a black +3 warhammer that deals 1d6 sonic damage"):  # shown as a spell they became one
            self.assertFalse(spellbook.is_spell(text), text)

    def test_who_knows_what(self):
        self.assertEqual(spellbook.known_in("a frost mage, level 9, who knows Haste and Slow, with a red cloak"), ("a frost mage, level 9, with a red cloak", [(2, "Haste"), (1, "Slow")]))
        self.assertEqual(spellbook.known_in("a smith who knows the king"), ("a smith who knows the king", []))


class Tables(Made):
    def test_all_that_a_spell_needs(self):
        done = self.make("Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half, leaves frost on the ground")
        row = self.row(done, "spells", 4)
        self.assertEqual({key: row.get(key) for key in ("Label", "Wiz_Sorc", "Cleric", "Range", "TargetType", "MetaMagic", "ImmunityType", "HostileSetting", "ItemImmunity", "ImpactScript", "TargetShape", "TargetSizeX", "Category", "FeatID")},
                         {"Label": "Ice_Burst", "Wiz_Sorc": "3", "Cleric": None, "Range": "L", "TargetType": "0x3E", "MetaMagic": "0x3f", "ImmunityType": "Cold", "HostileSetting": "1", "ItemImmunity": "1", "ImpactScript": "sp_ice_burst",
                          "TargetShape": "sphere", "TargetSizeX": "1.67", "Category": "11", "FeatID": None})
        self.assertEqual(self.row(done, "iprp_spells", 1) | {"Name": ""}, {"Label": "Ice_Burst", "Name": "", "CasterLvl": "5", "InnateLvl": "3", "Cost": "11250", "SpellIndex": "4", "PotionUse": "0", "WandUse": "1", "GeneralUse": "1", "Icon": "iss_ice_burst"})
        self.assertEqual(self.row(done, "des_crft_scroll", 4), {"Label": "ICE_BURST", "Wiz_Sorc": "SC_ICE_BURST"})
        self.assertEqual(self.row(done, "spells", 0)["Label"], "Fireball")  # the game's rows stay
        self.assertEqual(sorted(done.scripts), ["sp_ice_burst", "sp_ice_burst_a", "sp_ice_burst_b"])
        self.assertIn("const int THIS_SPELL = 4;", done.scripts["sp_ice_burst"])
        self.assertEqual(spellbook.sentence_in(done.scripts["sp_ice_burst"]), done.made[0].spell.sentence)
        scroll = module_check.load_gff(done.files["sc_ice_burst.uti"])[0]
        self.assertEqual([(int(p["PropertyName"]), int(p["Subtype"])) for p in scroll["PropertiesList"]], [(15, 1), (63, 9), (63, 10)])
        self.assertTrue({"is_ice_burst.tga", "iss_ice_burst.tga"} <= set(done.files))
        self.assertIn("Save: Reflex 1/2\nSpell Resistance: Yes", str(done.talk.texts[-2]))

    def test_every_script_is_whole(self):
        kinds = ["5d6 fire damage and 2d6 acid damage, fortitude half, poisons, a ray, wizard 4", "heals 1d8+1 per level up to 5, cleric 1", "a cloud of acid, 2d6 acid damage, wizard 4", "a cone that stuns, blinds and frightens, bard 5",
                 "dispels magic, wizard 3", "a touch that drains life, 4d6 negative damage, curses, wizard 5", "teleports, wizard 4", "a touch that raises the dead, cleric 6", "self only, +2 armor, regenerates 3, sheds light, cleric 3",
                 *(f"a spell, wizard 9, {words}" for words in ("stone skin", "20% concealment", "+4 strength", "-4 strength", "+20% speed", "-30% speed", "+3 damage", "+2 saves", "-2 armor", "vulnerable to fire", "drains 2 levels", "confuses", "sleep", "kills",
                                                               "silences", "knocks down", "entangles", "holds", "charms", "dominates", "deafens", "dazes", "disease", "spell resistance 20", "true sight", "burns those who hit it", "ultravision"))]
        names = {name for name in re.findall(r"\b([A-Z]\w+)\(", " ".join(do.code for do in spellparts.DOES.values()))}
        self.assertTrue(all(name.startswith("Effect") for name in names))
        for text in kinds:
            with self.subTest(text):
                done = self.make(text)
                self.assertEqual(done.made[0].spell.unused, [])
                for name, script in done.scripts.items():
                    code = re.sub(r"//.*", "", script)
                    self.assertEqual([code.count(a) for a in "{("], [code.count(a) for a in "})"], name)
                    self.assertFalse(re.search(r"\b(?:None|nan)\b|\{\w+\}|, \)|\(,|;;|_\W", code), code)
                    self.assertLessEqual(len(name), 16)

    def test_a_spell_is_changed_by_its_name(self):
        first = self.make("Ice Burst: a ball of fire, wizard 3, 5d6 cold damage in a small circle, reflex half")
        self.files |= {name: data for name, data in first.files.items() if name.endswith(".2da")}
        self.own = {f"{name}.nss": text.encode() for name, text in first.scripts.items()}
        talk = first.talk
        with mock.patch.object(palette, "own", lambda n: str(talk.texts[n - 0x1001000]) if n >= 0x1001000 else NAMES.get(n - 0x1000000, "")):
            done = self.make("8d6 and green", "Ice Burst")
        one = done.made[0]
        self.assertEqual((one.row, one.told[:23], one.spell.radius, one.spell.tone), (4, "Changed the spell Ice B", 1.67, "green"))
        self.assertEqual([(dice.words(), kind) for dice, kind in one.spell.damage], [("8d6", "cold")])
        self.assertEqual(len(hakbox.Table(done.files["spells.2da"]).rows), 5)
        with self.assertRaisesRegex(ValueError, "The game has a spell called Fireball already"):
            self.make("Fireball: a ball of ice, 5d6 cold damage")

    def test_a_hak_that_comes_into_another_module(self):
        first = self.make("Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage, reflex half")
        self.files.update(first.files)
        row = first.made[0].row
        texts = {0x1001000 + n: str(text) for n, text in enumerate(first.talk.texts)}
        with mock.patch.object(palette, "own", lambda n: texts.get(n, NAMES.get(n - 0x1000000, ""))):  # no script of it is there: it is made anew in its row
            self.assertEqual(self.make("Ice Burst: a ball of blue fire, wizard 3, 6d6 cold damage, reflex half").made[0].row, row)

    def test_a_copy_keeps_the_games_script(self):
        done = self.make("like Odd Spell, but green, cleric 4")
        script = done.scripts["sp_green_odd_sp"] if "sp_green_odd_sp" in done.scripts else next(iter(done.scripts.values()))
        self.assertIn("if (3 == 3)", script)
        self.assertRegex(script, r"EffectVisualEffect\(560/\*VFX_IMP_60\*/\)")
        row = self.row(done, "spells", 4)
        self.assertEqual((row["Cleric"], row.get("Wiz_Sorc")), ("4", None))

    def test_the_check_names_what_points_to_nothing(self):
        done = self.make("Ice Burst: a ball of fire, wizard 3, 5d6 fire damage")
        look = lambda name: hakbox.Table(done.files[f"{name}.2da"] if f"{name}.2da" in done.files else self.files[f"{name}.2da"])
        own = {f"{name}.nss": text.encode() for name, text in done.scripts.items()}
        with mock.patch.object(palette, "own", lambda n: "a text"):
            self.assertEqual(spellbook.check(4, look, lambda name: done.files.get(name) or self.files.get(name), own)[-1], "the script sp_ice_burst isn't compiled")
            said = spellbook.check(4, look, self.files.get, {})
        self.assertEqual(said[:2], ["IconResRef: there is no is_ice_burst", "ImpactScript: there is no sp_ice_burst"])

    def test_people_learn_it(self):
        one = lambda n, level: gff.Struct(2, Class=gff.Int(n), ClassLevel=gff.Short(level), MemorizedList3=gff.List([gff.Struct(3, Spell=gff.Word(0)), gff.Struct(3, Spell=gff.Word(0))]))
        mage, guard = gff.Struct(0xFFFFFFFF, ClassList=gff.List([one(1, 9)])), gff.Struct(0xFFFFFFFF, ClassList=gff.List([one(0, 5)]))
        self.assertEqual(spellbook.taught(mage, [(1, "Slow")], uses=1), ["knows Slow as Wizard, level 3"])
        self.assertEqual([int(s["Spell"]) for s in mage["ClassList"][0]["MemorizedList3"]], [0, 1])
        self.assertEqual(spellbook.taught(mage, [(1, "Slow"), (2, "Haste")]), ["knows Slow as Wizard, level 3", "knows Haste as Wizard, level 3"])  # two of one level share its two places
        self.assertEqual([int(s["Spell"]) for s in mage["ClassList"][0]["MemorizedList3"]], [1, 2])
        self.assertIn("special ability", spellbook.taught(guard, [(1, "Slow")])[0])
        self.assertEqual([(int(s["Spell"]), int(s["SpellCasterLevel"])) for s in guard["SpecAbilityList"]], [(1, 5)] * 2)


class Light(Made):
    def test_what_falls_from_the_sky_is_not_blue(self):
        self.assertIsNone(self.read("Rain of Embers: fire rains from the sky, wizard 4, 6d6 fire damage").color)
        self.assertEqual(self.read("Frost Ray: a sky blue ray, wizard 2, 3d6 cold damage").tone, "sky blue")

    def test_a_model_in_another_color(self):
        fx = spellfx.Effects(lambda name: hakbox.Table(self.files[f"{name}.2da"]), self.files.get)
        name = fx.model("vim_test", spellfx.light("blue"))
        self.assertNotEqual(name, "vim_test")
        text = fx.files[f"{name}.mdl"].decode()
        self.assertIn(f"newmodel {name}", text)
        start = [float(v) for v in re.search(r"colorstart ([\d. ]+)", text)[1].split()]
        self.assertGreater(start[2], start[0])
        self.assertEqual(fx.model("vim_test", spellfx.light("orange")) == "vim_test", spellfx.alike(fx.color_of("vim_test"), spellfx.light("orange")))
        self.assertEqual(fx.model("not_there", (1, 2, 3)), "not_there")

    def test_every_power_and_icon(self):
        self.assertTrue(all(sign in spellfx.SIGNS for do in spellparts.DOES.values() for sign in [do.sign]))
        for sign in spellfx.SIGNS:
            self.assertEqual((spellfx.icon(sign, (255, 80, 0)).size, spellfx.icon(sign, (255, 80, 0), True).mode), ((32, 32), "RGBA"))


class Texts(Made):
    def test_a_talk_of_our_own(self):
        talk = owntext.Talk("", "zz_mine")
        a, b = talk.add("Ice Burst"), talk.add("It’s cold")
        talk.save(self.dir / "old")
        self.assertEqual((owntext.text("zz_mine", a), owntext.text("zz_mine", b), owntext.text("zz_mine", b + 1), owntext.text("", a)), ("Ice Burst", "It's cold", "", ""))
        again = owntext.Talk("zz_mine", "other")
        self.assertEqual((again.name, again.new_to_module, again.add("Fire Burst", a), again.add("new")), ("zz_mine", False, a, b + 1))
        again.save(self.dir / "old")
        self.assertEqual((owntext.text("zz_mine", a), len(list((self.dir / "old").iterdir()))), ("Fire Burst", 1))

    def test_texts_count_before_they_are_a_file(self):
        talk = owntext.Talk("", "zz_mine")
        number = talk.add("Ice Burst")
        with mock.patch.object(owntext, "over", {"zz_mine.tlk": talk.data()}):  # so while a wish is only shown
            self.assertEqual((aurora_mcp.module_tlk(), owntext.text("zz_mine", number)), ("zz_mine", "Ice Burst"))
            again = owntext.Talk("zz_mine", "other")  # the next spell goes on in the same one
            self.assertEqual((again.name, again.add("Ember Rain"), again.copy_of), ("zz_mine", number + 1, ""))
        self.assertEqual((owntext.text("zz_mine", number), [*self.dir.iterdir()]), ("", []))

    def test_a_trial_run_has_a_talk_of_its_own(self):
        with mock.patch.dict("os.environ", {"AURORA_TRIAL_HAK": "zz_own"}):
            self.assertEqual([owntext.Talk("", hak).name for hak in ("my_things", "zz_mine")], ["zz_own", "zz_mine"])

    def test_somebody_elses_talk_is_copied(self):
        from nwn import tlk
        from nwn.types import Language
        with (self.dir / "theirs.tlk").open("wb") as file:
            tlk.write(file, [tlk.Entry("theirs 0"), tlk.Entry("theirs 1")], Language.ENGLISH)
        before = (self.dir / "theirs.tlk").read_bytes()
        talk = owntext.Talk("theirs", "zz_mine")
        number = talk.add("ours")
        talk.save()
        self.assertEqual([owntext.text("zz_mine", 0x1000000 + n) for n in (0, 1)] + [owntext.text("zz_mine", number)], ["theirs 0", "theirs 1", "ours"])
        self.assertEqual((talk.name, talk.copy_of, talk.new_to_module, (self.dir / "theirs.tlk").read_bytes()), ("zz_mine", "theirs", True, before))
        with self.assertRaisesRegex(ValueError, "Nothing was changed"):
            owntext.Talk("gone", "zz_mine")

    def test_a_hak_made_for_another_talk_is_found(self):
        talk = owntext.Talk("", "zz_mine")
        number = talk.add("Storm Knight")
        talk.save()
        table = lambda n: f"2DA V2.0\n\n  Label Name Color\n0 Old 6000 ****\n1 New {n} 0xFFFFFFFF\n".encode()
        self.assertEqual(owntext.speechless({"classes.2da": table(number), "a.mdl": b"x"}, "zz_mine"), {})
        lost = owntext.speechless({"classes.2da": table(number + 1), "feat.2da": table(number)}, "zz_mine")
        self.assertEqual((lost, owntext.where(lost)), ({"classes": [1]}, "classes (row 1)"))
        self.assertEqual(owntext.speechless({"classes.2da": table(number)}, ""), {"classes": [1]})

    def test_added_haks_say_that_their_names_are_missing(self):
        path = self.dir / "zz_hak.hak"
        path.write_bytes(b"")
        files = {"classes.2da": b"2DA V2.0\n\n  Label Name\n0 New 16777219\n"}
        with mock.patch.object(hakbox, "hak_path", lambda name: path), mock.patch.object(hakbox, "ours", lambda _: True), mock.patch.object(hakbox, "contents", lambda _: files):
            for used, words in (("", "most likely zz_hak"), ("gone", "one .tlk, here gone.tlk")):
                with mock.patch.object(aurora_mcp, "module_tlk", lambda: used):
                    self.assertRegex(aurora_mcp.without_words("zz_hak"), rf"NOT DONE.*classes \(row 0\).*{words}")

    def test_a_closed_module_gets_it(self):
        module = newmodule.make(self.dir / "zz.mod")
        content.put_on_top(module, "zz_hak")
        content.use_tlk(module, "zz_hak")
        info = module_check.load_gff(module_check.read_module(module)["module.ifo"])[0]
        self.assertEqual((str(info["Mod_CustomTlk"]), [str(h["Mod_Hak"]) for h in info["Mod_HakList"]], str(info["Mod_Name"])), ("zz_hak", ["zz_hak"], "Zz"))


class Tool(Made):
    def test_it_needs_a_module(self):
        with mock.patch.object(aurora_mcp, "session", None), self.assertRaisesRegex(ValueError, "open_module first"):
            shelf.called("make_rule").do("a fire spell")

    def test_a_hak_with_names_from_another_talk_is_left_alone(self):
        rule, one = shelf.called("make_rule").do, mock.Mock(files={"classes.2da": b"2DA V2.0\n\n  Label Name\n0 New 16777300\n"})
        one.talk.texts = ["only one"]
        with mock.patch.object(aurora_mcp, "session", mock.Mock()), mock.patch.dict(rule.__globals__, planned=lambda *_: one), mock.patch.object(hakbox, "hak_path", lambda name: self.dir / f"{name}.hak"), \
                mock.patch.object(aurora_mcp, "brought_in") as brought, self.assertRaisesRegex(ValueError, r"nobody finds the names in classes \(row 0\).*such as zz_mine_2. Nothing was made"):
            rule("a storm knight", hak="zz_mine")
        brought.assert_not_called()
        one.talk.save.assert_not_called()

    def test_a_preview_writes_nothing(self):
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(hakbox, "hak_path", lambda name: self.dir / f"{name}.hak"), aurora_mcp.only_tried() as files:
            self.assertIn("Made the spell Fire Bolt", shelf.called("make_rule").do("a fire spell"))
        self.assertIn("spells.2da", files)
        with mock.patch.object(owntext, "over", files):
            self.assertIn("Fire Bolt", [str(text) for text in owntext.read(aurora_mcp.module_tlk())])  # its name, for whoever shall know it
        self.assertEqual(list(self.dir.iterdir()), [])

    def test_preview_shows_what_the_tool_would_make(self):
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(hakbox, "hak_path", lambda name: self.dir / f"{name}.hak"), mock.patch.object(aurora_mcp, "stage_for") as stage, mock.patch.object(aurora_mcp, "there_already", return_value=None), mock.patch.object(aurora_mcp, "are_people"), \
                mock.patch.object(aurora_mcp.tilebook, "every", return_value=[]):
            stage.return_value.together.return_value = "the scene"
            what = "Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage"
            scene, title, told, steps = aurora_mcp.seen_words([what], "", "", {})
            self.assertEqual((scene, title, steps), ("the scene", "Ice Burst", [["make_rule", {"what": what, "name": "", "hak": "my_things"}]]))
            self.assertIn("Shown: the spell Ice Burst", told[0])
            self.assertEqual(aurora_mcp.seen_tool("make_rule", {"what": what})[:2], ("the scene", "Ice Burst"))

    def test_the_page_lists_own_spells_and_draws_their_light(self):
        kind = next(one for one in switcher.SHOWS if one.name == "spell")
        before = game()
        self.enterContext(mock.patch.object(tilebook, "base", lambda: before))
        self.assertEqual(kind.rows({}, (), self.files.get), [])  # those of the game are no news
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(hakbox, "hak_path", lambda name: self.dir / f"{name}.hak"), aurora_mcp.only_tried() as files:
            shelf.called("make_rule").do("Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage")
        find = lambda name: files.get(name) or self.files.get(name)
        with mock.patch.object(owntext, "over", files), mock.patch.object(palette, "text_of", lambda number: "Ice Burst"):
            [row] = kind.rows({}, (), find)
        self.assertEqual((row.title, row.said), ("Ice Burst", "Wizard 3"))
        [(_, cells)] = spelllist.own_rows(find)
        [other] = kind.rows({f"{cells['ImpactScript'].lower()}.nss": b"another"}, (), find)
        self.assertNotEqual(row.look, other.look)  # another script is another light
        on = scenes.Stage(self.dir / "stage", files=files)
        with mock.patch.object(on.pictures, "find", find), mock.patch.object(scenes.Stage, "person", lambda on: ""):
            scene = json.loads((self.dir / "stage" / "scenes" / f"{kind.drawn(on, row.code, row.title, state='saved')}.json").read_text("utf-8"))
        self.assertEqual((scene["title"], scene["state"], scene["magic"]), ("Ice Burst", "saved", True))
        self.assertIn("Is being cast", [thing["name"] for thing in scene["things"]])

    def test_what_a_sentence_gives_to_somebody(self):
        giver = next(one for one in shelf.GIVERS if one.heard.__module__ == shelf.called("make_rule").do.__module__)
        line, gift = giver.heard("a wizard who knows Fireball", ())
        self.assertNotIn("Fireball", line)
        self.assertEqual((giver.told(gift), giver.told(None), giver.heard("an old smith", ())), ("will know Fireball", "", ("an old smith", None)))


class Nothing(Made):
    def test_what_speaks_of_no_spell_becomes_none(self):
        """Each of these became the spell Arcane Bolt, with a script and a scroll"""
        for line in ("I want a new icon for the longsword", "a new item property value", "the inn should have a cellar"):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "no word of it speaks of a spell.*Nothing was made"):
                self.make(line)
        for line in ("a ball of blue fire", "something with lightning", "Zap: a nice surprise", "a spell that hurts", "makes everybody faster", "for wizards, level 3"):
            with self.subTest(line=line):
                self.assertTrue(self.make(line).files)

    def test_a_skill_or_a_property_never_becomes_a_spell(self):
        """"A skill called Herbalism" became the spell Herbalism, with a scroll of it, and nobody said so"""
        self.enterContext(mock.patch.object(rules, "KINDS", []))  # as if the library weapons, which makes properties, wasn't there
        lines = {"skill": ("a skill called Herbalism that wizards and druids can learn, based on wisdom", "a new skill Sailing", "Sailing: a skill for rangers", "Herbalism, a wisdom skill for druids", "new skill: Cooking",
                           "add a custom skill Cooking that heals 1d6", "skill Cooking: based on wisdom", "make me a druid skill called Brewing"),
                 "property": ("a weapon property called Soulbiting: +1d6 damage against elves and it heals the wielder", "a custom item property Thunderstrike for melee weapons that stuns on hit",
                              "Soulbiting: a property that heals the wielder", "Frostbrand: a weapon enchantment, 1d6 cold damage on hit", "a new magic property for swords that burns", "own armor property Thorns: 1d4 damage back",
                              "a property for shields that blinds with a will save")}
        for kind, those in lines.items():
            for line in those:
                with self.subTest(line=line):
                    self.assertEqual(rules.kind_of(line), kind)
                    if kind == "property":
                        with self.assertRaisesRegex(ValueError, "makes a property of one's own.*Nothing was made"):
                            self.make(line)
        with self.assertRaisesRegex(ValueError, "property of one's own"):
            self.make("Ice Burst: a ball of blue fire, wizard 3\na new weapon property Sharpness")

    def test_who_only_has_a_skill_or_a_property_is_something_else(self):
        for line, kind in (("a feat that gives skill focus in lore", "feat"), ("a class like a rogue with 8 skill points", "class"), ("Clear Mind: a spell that raises each skill, wizard 2", "spell"), ("a guard with the skill Listen", ""),
                           ("Sleep Well: an enchantment that puts everybody to sleep, wizard 1", "spell"), ("the property of the miller", ""), ("an old skill trainer", ""), ("a property in the village with a garden", ""),
                           ("a race with a bonus to one skill", "race"), ("the area properties", "")):
            with self.subTest(line=line):
                self.assertEqual(rules.kind_of(line), kind)


class Others(Made):
    """What another library knows, such as the numbers in the game's own tables, goes to it through the same tool: rules.ASKED"""
    def setUp(self):
        super().setUp()
        theirs = lambda line, haks, sure: "stack" in line and not (sure and "fire" in line)
        self.enterContext(mock.patch.object(rules, "ASKED", [rules.Asked(theirs, self.theirs, lambda what, hak: ("their page", "Stacks", [f"Shown: {what}"]), lambda what: what.endswith("?"))]))
        self.enterContext(mock.patch.object(hakbox, "hak_path", lambda name: self.dir / f"{name}.hak"))
        self.rule = shelf.called("make_rule").do

    def theirs(self, what, hak):
        if "too many" in what:
            raise ValueError("1 to 99")
        return f"Theirs in {hak}: {what}"

    def test_a_line_that_another_library_knows_goes_to_it(self):
        with mock.patch.object(aurora_mcp, "session", None):
            self.assertEqual(self.rule("arrows stack to 500", hak="mine"), "Theirs in mine: arrows stack to 500")  # what it needs, only that library knows
            self.assertEqual(shelf.called("make_rule").sees("arrows stack to 500"), ("their page", "Stacks", ["Shown: arrows stack to 500"]))
            with aurora_mcp.only_tried() as files:
                text = self.rule("Ice Burst: a ball of blue fire, wizard 3, 5d6 cold damage\narrows stack to 500")
        self.assertRegex(text, "(?s)Made the spell Ice Burst.*\nTheirs in my_things: arrows stack to 500$")
        self.assertIn("spells.2da", files)

    def test_words_that_could_be_a_spell_are_one_unless_the_other_is_sure(self):
        self.assertEqual(rules.parted("a fire spell that stacks")[1], [])
        self.assertEqual(rules.parted("they stack beside the fireplace")[1], [(rules.ASKED[0], "they stack beside the fireplace")])
        self.assertEqual(rules.parted("more fire in a stack", "Ice Burst")[1], [])  # with a name something made here is changed

    def test_what_is_made_already_is_told_if_the_rest_fails(self):
        with mock.patch.dict(self.rule.__globals__, ruled=lambda what, name, hak: "Made the spell."), mock.patch.object(aurora_mcp, "session", None):
            self.assertEqual(self.rule("a fire spell\ntoo many in a stack"), "Made the spell.\nNOT DONE: 1 to 99")
            with self.assertRaisesRegex(ValueError, "^1 to 99$"):
                self.rule("too many in a stack")

    def test_a_question_makes_nothing(self):
        asks = lambda what: rules.only_asks({"what": what})
        self.assertEqual([asks(what) for what in ("how do they stack?", "arrows stack to 500", "a fire spell", "a fire spell\nhow do they stack?")], [True, None, None, None])


if __name__ == "__main__":
    unittest.main()
