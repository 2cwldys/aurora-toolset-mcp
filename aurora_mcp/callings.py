"""Own feats and classes from a sentence: "a feat: once per day a cone of fire, 4d6 fire damage, needs wisdom 13" and "a storm knight: a warrior who gets lightning powers, d10, only lawful".
A feat that is used is a spell without the casting, so its words, light and script are those of spellbook.py. One that always works is an effect that a script gives, since the game has no words
for it in its tables. A class begins as the one of the game that is most like it, and gets tables of its own only where it differs."""
import dataclasses
import re
from typing import NamedTuple

from nwn import gff

import hakbox
import modelbox
import palette
import spellbook
import spellfx
from levels import Rules
from spellbook import MARK, Words, name_in, titled

PASSIVE = "rule_passive"  # the script that gives what works all the time, and those that call it
EVENTS = {"rule_on_enter": ("Mod_OnClientEntr", "GetEnteringObject()", ""), "rule_on_level": ("Mod_OnPlrLvlUp", "GetPCLevellingUp()", ""), "rule_on_respawn": ("Mod_OnSpawnBtnDn", "GetLastRespawnButtonPresser()", ""),
          "rule_on_rest": ("Mod_OnPlrRest", "GetLastPCRested()", "GetLastRestEventType() == REST_EVENTTYPE_REST_FINISHED")}
DONORS = [("Paladin", r"paladins?|holy (?:knights?|warriors?|fighters?)|crusaders?|templars?"), ("Blackguard", r"blackguards?"), ("Barbarian", r"barbarians?|berserkers?|savages?"), ("Monk", r"monks?|martial artists?"), ("Bard", r"bards?|minstrels?|singers?"),
          ("Ranger", r"rangers?|hunters?|archers?"), ("Rogue", r"rogues?|thie(?:f|ves)|scouts?|spy|spies|assassins?|swashbucklers?|duelists?"), ("Druid", r"druids?|shamans?"), ("Cleric", r"clerics?|priests?|healers?"),
          ("Sorcerer", r"sorcerers?|warlocks?|sorceress(?:es)?"), ("Wizard", r"wizards?|mages?|casters?|witch(?:es)?"), ("Fighter", r"fighters?|warriors?|knights?|soldiers?|guards?|samurais?|gladiators?")]
ATTACK = {"high": "CLS_ATK_1", "middle": "CLS_ATK_2", "low": "CLS_ATK_3"}
LAW, GOOD = {"neutral": 1, "lawful": 2, "chaotic": 4}, {"neutral": 1, "good": 8, "evil": 16}
CASTS = ("SpellGainTable", "SpellKnownTable", "SpellCaster", "MemorizesSpells", "SpellbookRestricted", "PickDomains", "PickSchool", "LearnScroll", "Arcane", "ASF", "SpellcastingAbil", "SpellTableColumn", "CLMultiplier",
         "MinCastingLevel", "MinAssociateLevel", "CanCastSpontaneously", "SkipSpellSelection")
ABILITIES = {"strength": "Str", "dexterity": "Dex", "constitution": "Con", "intelligence": "Int", "wisdom": "Wis", "charisma": "Cha"}
TIMES = {"once": 1, "twice": 2, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
PER_DAY = rf"(?:(\d+|{'|'.join(TIMES)})(?:\s*(?:x|times?|uses?))?\s*(?:/|a|per|each|every)\s*day|(at will|unlimited|as often as (?:it|he|she|they|one) (?:likes?|wants?)))"
# what a class gets that is only said to have powers of a kind: (level, uses a day or 0 for all the time, the name behind its power, the sentence). {x}: the kind of damage, {p}: the power
SETS = {
    "harm": [(1, 3, "Touch", "a bolt of {p}, 1d6 {x} damage per level up to 5d6"), (3, 0, "Skin", "resists {x} 10"), (6, 0, "Weapon", "+2 weapon damage"), (9, 1, "Burst", "a wave of {p} around the caster, 1d6 {x} damage per level up to 10d6, reflex half, only enemies"),
             (12, 2, "Shield", "self only, burns those who hit it, +2 armor, 1 minute"), (15, 1, "Stride", "self only, hastes, 1 minute"), (18, 1, "Storm", "rain of {p}, 1d6 {x} damage per level up to 20d6, huge circle, reflex half, only enemies"),
             (23, 0, "Heart", "resists {x} 30"), (28, 0, "Fury", "+4 weapon damage")],
    "heal": [(1, 3, "Touch", "a touch that heals 1d8+1 per level up to 10"), (3, 0, "Mercy", "+1 saves"), (6, 1, "Cleansing", "a touch that cures poison, disease and blindness"), (9, 1, "Circle", "heals 3d8+1 per level up to 20, all friends in a large circle"),
             (12, 0, "Life", "regenerates 1"), (15, 1, "Shelter", "all friends in a large circle, +4 armor, +2 saves, 1 minute"), (18, 1, "Return", "a touch that raises the dead"), (23, 0, "Grace", "regenerates 2")],
    "mind": [(1, 3, "Gaze", "dazes one, will negates, 3 rounds"), (3, 0, "Calm", "immune to fear"), (6, 1, "Friend", "charms one, will negates, 1 minute"), (9, 1, "Blur", "self only, 20% concealment, 1 minute"),
             (12, 1, "Blast", "a cone, stuns, will negates, 2 rounds"), (15, 0, "Wall", "+3 saves"), (18, 1, "Command", "dominates one, will negates, 1 minute"), (23, 0, "Truth", "true sight")],
    "nature": [(1, 3, "Grasp", "entangles all in a medium circle, reflex negates, 4 rounds"), (3, 0, "Bark", "+2 armor"), (6, 1, "Sting", "poisons one, fortitude negates"), (9, 0, "Root", "+2 constitution"),
               (12, 1, "Hide", "self only, stone skin, 5 minutes"), (15, 0, "Sap", "regenerates 1"), (18, 1, "Wrath", "a rain of thorns, 1d6 piercing damage per level up to 15d6, huge circle, reflex half, only enemies"), (23, 0, "Heartwood", "+4 armor")],
}
EPITHET = {"fire": "Flame", "cold": "Frost", "electricity": "Storm", "acid": "Acid", "sonic": "Thunder", "divine": "Radiant", "negative": "Shadow", "mind": "Mind", "nature": "Wild", "positive": "Healing", "magic": "Arcane"}


class Bench(NamedTuple):
    """What everything here is made with"""
    tables: object
    talk: object
    find: object
    haks: tuple
    creatures: list
    sounds: object
    own: dict
    fx: spellfx.Effects
    scripts: dict
    files: dict

    def change(self, table):
        self.fx.changed.add(f"{table}.2da")
        return self.tables(table)

    def cells(self, table, n):
        rows = self.tables(table)
        return dict(zip(rows.columns, rows.rows[n]))

    def put(self, table, key, value, cells, first=0):
        """Writes a row, in the place of the one of ours that has this value in the column key -> its number. first: rows below are the game's"""
        rows = self.change(table)
        at = rows.column(key)
        n = next((n for n, row in enumerate(rows.rows) if n >= first and str(row[at] or "").lower() == str(value).lower()), None)  # one of the game's of this name is left alone
        if n is None:
            n = hakbox.new_row(rows)
        if unknown := [c for c in cells if c not in rows.columns]:
            raise ValueError(f"{table}.2da has no column {', '.join(unknown)}. Nothing was made.")
        rows.rows[n] = [None if cells.get(c) is None else str(cells[c]) for c in rows.columns]
        return n

    def text(self, words, old=None):
        return str(self.talk.add(words, int(old) if str(old or "").isdigit() else None))


class Power(NamedTuple):
    title: str
    row: int  # in feat.2da
    level: int
    uses: int  # a day, -1: always at hand, 0: works by itself
    says: str
    worth: float
    fresh: bool = True  # False: one of the game's


def label(words):
    return re.sub(r"\W+", "_", words).strip("_")


def short_code(words, long):
    return re.sub(r"[^a-z0-9]+", "", words.lower())[:long] or "own"


def feats_by_name(haks=()):
    """{name: row of feat.2da}"""
    out = {}
    for n, row in enumerate(Rules(haks).rows("feat")):
        if row.get("LABEL") and str(row.get("FEAT")).isdigit() and (name := palette.text_of(int(row["FEAT"])).strip().lower()):
            out.setdefault(name, n)
    return out


ALSO = {"sneak attack": "sneak attack (+1d6)", "heavy armor": "armor proficiency (heavy)", "medium armor": "armor proficiency (medium)", "light armor": "armor proficiency (light)", "shields": "shield proficiency", "low light vision": "low-light vision",
        "uncanny dodge": "uncanny dodge i", "rage": "barbarian rage (1x per day)", "martial weapons": "weapon proficiency (martial)", "simple weapons": "weapon proficiency (simple)", "exotic weapons": "weapon proficiency (exotic)",
        **{f"{how} {word}": f"resist {name} energy" for how in ("resistant to", "resistance to", "resists", "resistance against", "used to") for word, name in
           (("cold", "cold"), ("frost", "cold"), ("ice", "cold"), ("fire", "fire"), ("heat", "fire"), ("acid", "acid"), ("electricity", "electrical"), ("lightning", "electrical"), ("sound", "sonic"), ("thunder", "sonic"))}}
NOT_FEATS = {"sleep", "darkness", "invisibility", "haste", "poison", "artist", "lucky", "expertise", "thug", "sap"}  # words that mean something else in a sentence, unless "feat" stands before them


def feats_of_the_game(words, haks=()):
    """Takes the names of feats out of the words -> [(row, name)]"""
    names, out = feats_by_name(haks), []
    known = {**{said: names[name] for said, name in ALSO.items() if name in names}, **{name: n for name, n in names.items() if name not in NOT_FEATS and len(name) > 4}, **{f"feat {name}": n for name, n in names.items()}}
    if not known:
        return out
    pattern = "|".join(sorted(map(re.escape, known), key=len, reverse=True))
    for hit in words.every(rf"(?:the feats? )?({pattern})(?! \d)"):
        n = known[hit[1]]
        out.append((n, palette.text_of(int(Rules(haks).rows("feat")[n]["FEAT"])) or hit[1]))
    return out


# ---- one feat --------------------------------------------------------------------------------------------------------------
def uses_in(words):
    """How often a day, or None if nothing was said"""
    if hit := words.take(rf"(?:usable |can be used |used |works )?{PER_DAY}"):
        return -1 if hit[2] else TIMES.get(hit[1]) or int(hit[1])
    return None


def feat(bench, title, sentence, level=1, uses=None, of=None, needs=None, everyone=False, first=1116, theme=""):
    """Makes a feat -> Power. level: when one gets it. of: (row, name) of the class it belongs to, which gives it its strength; without one all levels count. needs: more cells of feat.2da. theme: the first word of a name that nobody said"""
    words = Words(sentence)
    said = uses_in(words)
    uses = said if said is not None else uses
    spell = spellbook.understood(f"{words.text.strip()}, wizard {min(9, (level + 1) // 2)}", title, bench.haks, bench.creatures, bench.sounds)
    spell.notes = [note for note in spell.notes if not note.startswith(("STRONG", "Weak", "It lasts"))]
    spell.title = title or re.sub("^Arcane ", f"{theme} " if theme else "Arcane ", titled(spell))
    works = not (spell.damage or spell.heal or spell.cures or spell.summons or spell.teleports or spell.harms) and spell.does and uses in (None, 0) and spell.who != "enemies" and not re.search(r"\b(?:for|lasts?) \w+ (?:round|minute|turn|hour)", sentence.lower())
    old = next((dict(zip(bench.tables("feat").columns, row)) for n, row in enumerate(bench.tables("feat").rows) if n >= first and str(row[0] or "").lower() == label(spell.title).lower()), {})
    code, category, target = short_code(spell.title, 11), None, None
    cells = {c: None for c in bench.tables("feat").columns} | {"LABEL": label(spell.title)}  # the row is kept now, filled below
    if works:
        uses, spell.way, spell.who = 0, "self", "self"
        says = f"{' and '.join(spellbook.says(spell, one) for one in spell.does)}, all the time".replace("it moves", "one moves")
        effects = [spellbook.effect_code(spell, one) for one in spell.does]
    else:
        uses = 1 if uses in (None, 0) else uses
        if "resistance" not in sentence.lower():
            spell.resist = False  # a power, no spell
        spell.seconds = (spell.seconds[0], False) if spell.seconds and spell.seconds[0] >= 60 else spell.seconds
        spells = bench.change("spells")
        at = spells.column("ImpactScript")
        spell.code = f"ft_{code}"
        rows, columns = spellbook.look_of(spell, bench.fx)
        row = next((n for n, r in enumerate(spells.rows) if str(r[at] or "").lower() == spell.code), None)
        if row is None:
            row = hakbox.new_row(spells)
        by = "CHARISMA"
        strong = f"GetLevelByClass({of[0]}, oCaster)" if of else "GetHitDice(oCaster)"
        bench.scripts.update(spellbook.scripts(spell, row, rows, (strong, by)))
        says = spellbook.story(spell).replace("per caster level", f"per level of {of[1]}" if of else "per level").replace("The caster", "The user").replace("the caster", "the user")
        new = spellbook.row_of(spell, row, columns, 0, 0, spells.columns)
        category, target = new["Category"], "1" if spell.way in ("self", "wave") and not spell.teleports else "0"
        effects = []
    n = bench.put("feat", "LABEL", label(spell.title), cells, first)
    kinds = "Class" if of else "General"
    use = "Always at work." if works else f"Selected. {f'{uses} time{chr(115) * (uses != 1)} per day.' if uses > 0 else 'As often as wanted.'}"
    asks = f"Prerequisite: {asked_words(needs, bench.haks) or (f'{of[1]} level {level}' if of else 'None')}"
    hard = "" if works or not spell.harms or spell.save in ("", "none") else f" The save is against 10 + half of the {'levels of ' + of[1] if of else 'levels'} + the charisma modifier."
    text = f"Type of Feat: {kinds}\n{asks}\nSpecifics: {says[:1].upper() + says[1:]}{'.' if works else ''}{hard}\nUse: {use}"
    cells |= {"LABEL": label(spell.title), "FEAT": bench.text(spell.title, old.get("FEAT")), "DESCRIPTION": bench.text(text, old.get("DESCRIPTION")), "ICON": f"ife_{code}", "GAINMULTIPLE": "0", "EFFECTSSTACK": "0", "ALLCLASSESCANUSE": str(int(everyone)),
              "CATEGORY": category, "MAXCR": "1" if category else None, "CRValue": "0.5" if of else "1", "USESPERDAY": str(uses) if uses else None, "TARGETSELF": target, "Constant": f"FEAT_{label(spell.title).upper()}", "TOOLSCATEGORIES": "6" if of else "1",
              "HostileFeat": "1" if not works and spell.harms else None if works else "0", "PreReqEpic": "0", "ReqAction": "1", **(needs or {})}
    if not works:
        cells["SPELLID"] = str(row)
        new |= {"Name": cells["FEAT"], "SpellDesc": cells["DESCRIPTION"], "Label": label(spell.title), "IconResRef": f"ife_{code}", "FeatID": str(n), "UserType": "3", "ConjTime": "0", "ConjSoundVFX": None, "ConjSoundMale": None, "ConjSoundFemale": None, "VS": None,
                "MetaMagic": "0x00", "UseConcentration": "0", "SpontaneouslyCast": "0", **{c: None for c in spell.levels}, "Innate": str(spell.level)}
        spells.rows[row] = [new.get(c) for c in spells.columns]
        bench.fx.changed.add("spells.2da")
    else:
        remembered(bench, n, spell.title, effects)
    bench.tables("feat").rows[n] = [None if cells.get(c) is None else str(cells[c]) for c in bench.tables("feat").columns]
    color = spell.color or spellfx.light("#" + spellfx.POWERS[spell.power].color)
    bench.files[f"ife_{code}.tga"] = modelbox.tga(spellfx.icon(spellbook.sign_of(spell), color))
    worth = max(0.5, spellbook.strength(spell)) * (0.6 if works else 0.35 * min(3, uses if uses > 0 else 3) ** 0.5)
    return Power(spell.title, n, level, uses, says, worth), spell


def remembered(bench, n, title, effects):
    """Puts what a feat gives all the time into the script that gives it. The lines of the others stay"""
    before = bench.scripts.get(PASSIVE) or bench.own.get(f"{PASSIVE}.nss", b"").decode("cp1252", "replace")
    lines = {int(hit[1]): hit[0] for hit in re.finditer(r"(?m)^    Give\((\d+), .*$", before)}
    whole = effects[0]
    for one in effects[1:]:
        whole = f"EffectLinkEffects({whole}, {one})"
    lines[n] = f"    Give({n}, {whole});  // {title}"
    bench.scripts[PASSIVE] = PASSIVES.format(lines="\n".join(lines[k] for k in sorted(lines)))


SPAWN = "rule_on_spawn"  # the same for creatures, in place of the script that every new one has
USUAL_SPAWN = "nw_c2_default9"


def woken(fields, own, title):
    """A creature gets what its own feats do all the time as soon as it is there -> what to say or "" """
    have, given = {int(f["Feat"]) for f in fields.get("FeatList", [])}, re.findall(r"(?m)^    Give\((\d+), ", own.get(f"{PASSIVE}.nss", b"").decode("cp1252", "replace"))
    now = str(fields.get("ScriptSpawn") or "").lower()
    if not have & set(map(int, given)) or now == SPAWN or f"{SPAWN}.ncs" not in own:
        return ""
    if now not in ("", USUAL_SPAWN):
        return f"{title} has an OnSpawn of its own ({now}): let it call ExecuteScript(\"{PASSIVE}\", OBJECT_SELF), or the feats that work all the time do nothing for it"
    fields["ScriptSpawn"] = gff.ResRef(SPAWN)
    return ""


PASSIVES = '''// What own feats do all the time. make_rule writes this script: the game's tables have no words for it.
// It runs for a player who enters, gains a level, rests or comes back to life, and for a creature whose OnSpawn is rule_on_spawn.

void Give(int nFeat, effect eWhat)
{{
    string sTag = "RULE_" + IntToString(nFeat);
    effect eOld = GetFirstEffect(OBJECT_SELF);
    while (GetIsEffectValid(eOld))
    {{
        if (GetEffectTag(eOld) == sTag)
            RemoveEffect(OBJECT_SELF, eOld);
        eOld = GetNextEffect(OBJECT_SELF);
    }}
    if (GetHasFeat(nFeat))
        ApplyEffectToObject(DURATION_TYPE_PERMANENT, TagEffect(SupernaturalEffect(eWhat), sTag), OBJECT_SELF);
}}

void main()
{{
{lines}
}}
'''


def event_scripts(info):
    """What the events of the module have to call -> ({script: text}, {field of module.ifo: script}). info: the fields of module.ifo. What was called before still is"""
    out, fields = {}, {}
    for name, (field, who, only) in EVENTS.items():
        before = str(info.get(field) or "").lower()
        if before == name:
            continue
        lines = [f'    ExecuteScript("{before}", OBJECT_SELF);  // as before'] if before else []
        deep = "    "
        if only:
            lines.append(f"    if ({only})")
            deep = "        "
        lines.append(f'{deep}DelayCommand(1.0, ExecuteScript("{PASSIVE}", {who}));')
        out[name] = f"// {field[4:]}: own feats that work all the time, see {PASSIVE}. make_rule wrote it.\nvoid main()\n{{\n" + "\n".join(lines) + "\n}\n"
        fields[field] = name
    out[SPAWN] = f"// OnSpawn of creatures: as usual, and then own feats that work all the time, see {PASSIVE}. make_rule wrote it.\nvoid main()\n{{\n    ExecuteScript(\"{USUAL_SPAWN}\", OBJECT_SELF);\n    DelayCommand(1.0, ExecuteScript(\"{PASSIVE}\", OBJECT_SELF));\n}}\n"
    return out, fields


# ---- what is needed --------------------------------------------------------------------------------------------------------------
def needs_in(words, haks=()):
    """Takes "needs strength 15, Power Attack and 5 ranks in Hide" -> {"ability": {}, "feats": [], "skills": [], "attack": 0, "spells": (level, arcane), "races": [], "classes": []}"""
    out = {"ability": {}, "feats": [], "skills": [], "attack": 0, "spells": None, "races": [], "classes": []}
    hit = re.search(r"[,;.]?\s*\b(?:(?:which |that |it |one )?(?:needs?|requires?|requiring|prerequisites?:?|only with|after)\b)(.*?)(?=[;.]|$|,?\s*(?:(?:and|it|he|she|they|gets?|gains?)\s+)*(?:at|from|on) (?:the )?(?:level \d|\d+(?:st|nd|rd|th) level))", words.text)
    if not hit:
        return out
    part = Words(hit[1])
    rules = Rules(haks)
    for ability, column in ABILITIES.items():
        if found := part.take(rf"{ability}(?: of)? (\d+)|(\d+) {ability}"):
            out["ability"][column] = int(found[1] or found[2])
    if found := part.take(r"(?:an? )?(?:base )?attack(?: bonus)?(?: of)? \+?(\d+)|\+(\d+) (?:base )?attack(?: bonus)?"):
        out["attack"] = int(found[1] or found[2])
    if found := part.take(r"(arcane |wizard )?spells? of level (\d)|(arcane )?(?:level|lvl) (\d) (?:arcane )?spells?"):
        out["spells"] = (int(found[2] or found[4]), bool(found[1] or found[3]))
    skills = {rules.skill(n).lower(): n for n, row in enumerate(rules.rows("skills")) if row.get("Label")}
    listed = "|".join(sorted(map(re.escape, skills), key=len, reverse=True)) or "-"
    for found in part.every(rf"(\d+)(?: ranks?)?(?: in| of)? ({listed})|({listed})(?: rank)? (\d+)"):
        out["skills"].append((skills[found[2] or found[3]], int(found[1] or found[4])))
    out["feats"] = feats_of_the_game(part, haks)
    for n, row in enumerate(rules.rows("racialtypes")):
        if row.get("PlayerRace") == "1" and part.take(rf"(?:an? )?{re.escape(row['Label'].lower())}(?:es|s)?|(?:an? )?{re.escape((palette.text_of(int(row['Name'])) if str(row.get('Name')).isdigit() else row['Label']).lower())}s?"):
            out["races"].append((n, row["Label"]))
    for n, row in enumerate(rules.rows("classes")):
        if row.get("PlayerClass") == "1" and row.get("Name") and part.take(rf"(?:an? )?{re.escape(rules.name(n).lower())}s?(?: levels?)?"):
            out["classes"].append((n, rules.name(n)))
    words.text = words.text[:hit.start()] + " , " + part.text + words.text[hit.end():]
    return out


def feat_cells(needs):
    """The same as cells of feat.2da"""
    out = {f"MIN{column.upper()}": str(n) for column, n in needs["ability"].items()}
    out |= {f"PREREQFEAT{k}": str(n) for k, (n, _) in enumerate(needs["feats"][:2], 1)}
    out |= {key: str(value) for (skill, ranks), names in zip(needs["skills"][:2], (("REQSKILL", "ReqSkillMinRanks"), ("REQSKILL2", "ReqSkillMinRanks2"))) for key, value in zip(names, (skill, ranks))}
    if needs["attack"]:
        out["MINATTACKBONUS"] = str(needs["attack"])
    if needs["spells"]:
        out["MINSPELLLVL"] = str(needs["spells"][0])
    return out


def asked_words(cells, haks=()):
    if not cells:
        return ""
    rules, say = Rules(haks), []
    say += [f"{word.title()} {cells[key]}" for word, column in ABILITIES.items() if (key := f"MIN{column.upper()}") in cells]
    say += [rules.feat(int(cells[key])) for key in ("PREREQFEAT1", "PREREQFEAT2") if key in cells]
    say += [f"{rules.skill(int(cells[a]))} {cells[b]}" for a, b in (("REQSKILL", "ReqSkillMinRanks"), ("REQSKILL2", "ReqSkillMinRanks2")) if a in cells]
    return ", ".join(say + ([f"base attack bonus {cells['MINATTACKBONUS']}"] if "MINATTACKBONUS" in cells else []) + ([f"spells of level {cells['MINSPELLLVL']}"] if "MINSPELLLVL" in cells else []))


def named(text, kind):
    """(name, the rest) of "a storm knight: ...", "a class of storm knights who ...", "Storm Knight, a prestige class ..." """
    title, rest = name_in(text)
    if title:
        return re.sub(rf"(?i)^(?:(?:an?|the|new|own|prestige|{kind})\s+)+(?:of |called )?", "", title), rest
    if hit := re.match(rf"\s*(?:(?:an?|the|new|own|playable|prestige|make|add)\s+)*(?:{kind}\s*(?:of|called|named|:)?\s+)?(?:(?:an?|the)\s+)?([a-z][\w' -]{{1,30}}?)\s*:\s+", text, re.I):
        whole = hit[1] if not re.fullmatch(kind, hit[1], re.I) else ""
        return capital(whole), (f"{kind} " if re.search(rf"\b{kind}\b", hit[0], re.I) else "") + ("prestige " if "prestige" in hit[0].lower() else "") + text[hit.end():]
    if hit := re.match(rf"\s*(?:(?:an?|the|new|own|playable|prestige|make|add)\s+)*{kind}\s+(?:of|for)\s+(?:the\s+)?([a-z][\w' -]{{1,30}}?)(?=\s*(?:,|;|\.|\bwho\b|\bthat\b|\bwith\b|$))", text, re.I):
        return capital(hit[1]), ("prestige " if "prestige" in hit[0].lower() else "") + text[hit.end():]
    return "", text


def capital(words):
    return " ".join(w if w in ("of", "the", "and") else w[:1].upper() + w[1:] for w in words.strip().split())


def one_of(words):
    """dwarves -> dwarf"""
    first, _, last = words.rpartition(" ")
    last = re.sub(r"(?i)^(.*)(?<=[lr])ves$", r"\1f", last) if last.lower().endswith("ves") else last[:-3] + "y" if last.lower().endswith("ies") and len(last) > 4 else re.sub(r"(?i)(?<=(?:ch|sh|ss))es$", "", last) if re.search(r"(?i)(?:ch|sh|ss)es$", last) else \
        last[:-3] + "man" if last.lower().endswith("men") and last.lower() not in ("women", "omen") else last[:-1] if last.lower().endswith("s") and not last.lower().endswith("ss") else last
    return f"{first} {last}".strip()


def many_of(words):
    first, _, last = words.rpartition(" ")
    if last.lower() in ("people", "folk", "kin", "men", "tribe", "clan"):
        return words
    last = last + "s" if last.lower().endswith("human") else last[:-1] + "ves" if re.search(r"(?i)[lr]f$", last) else last[:-1] + "ies" if re.search(r"(?i)[^aeiou]y$", last) else last[:-3] + "men" if last.lower().endswith("man") else last + ("es" if re.search(r"(?i)(?:ch|sh|s|x)$", last) else "s")
    return f"{first} {last}".strip()


# ---- a class ------------------------------------------------------------------------------------------------------------------
@dataclasses.dataclass
class Calling:
    title: str
    donor: int
    die: int = 0
    attack: str = ""
    saves: tuple = ()
    points: int = 0
    skills: list = dataclasses.field(default_factory=list)
    align: tuple | None = None  # (mask, axis)
    prestige: bool = False
    most: int = 0
    casts: int | None = None  # the class whose spells it casts
    own_spells: list = dataclasses.field(default_factory=list)  # [(row, level)]
    bonus: int | None = None  # a feat to choose every so many levels, 0: none
    raises: list = dataclasses.field(default_factory=list)  # [(ability, by, level or 0 for every fourth)]
    powers: list = dataclasses.field(default_factory=list)  # [(level, uses, title, sentence)] or [(level, row, name)]
    needs: dict = dataclasses.field(default_factory=dict)
    notes: list = dataclasses.field(default_factory=list)
    unused: list = dataclasses.field(default_factory=list)


def aligned(words):
    """"only lawful", "never evil", "lawful good" -> (AlignRestrict, AlignRstrctType) of classes.2da: what is forbidden, on which of the two scales"""
    NAMES = "lawful|chaotic|good|evil|neutral"
    if hit := words.take(rf"(?:not|never|non|no|any(?:thing)? but|except)[- ](?:be )?({NAMES})(?: ones?| people| characters?)?"):
        law = hit[1] in ("lawful", "chaotic")
        return (LAW if law else GOOD)[hit[1]], 1 if law else 2 if hit[1] != "neutral" else 3
    if hit := words.take(rf"(?:only |must be |always |has to be |(?:any )?)?((?:{NAMES})(?:(?:[ -]|\s*(?:or|and)\s*)(?:{NAMES}))*)(?: only| alignments?| characters?| people)?"):
        said = re.findall(NAMES, hit[1])
        either = re.search(r"\b(?:or)\b", hit[1])
        law, good = [w for w in said if w in ("lawful", "chaotic")], [w for w in said if w in ("good", "evil")]
        mask = sum(bit for w, bit in LAW.items() if w not in law) * bool(law) | sum(bit for w, bit in GOOD.items() if w not in good and not (law and w == "neutral")) * bool(good)
        if said == ["neutral"]:
            return 0x1E, 3
        if either and "neutral" in said:
            mask &= ~1
        return mask, 3 if law and good else 1 if law else 2
    return None


def understood(text, title="", haks=()):
    """-> Calling"""
    first, rest = named(text, "class")
    title, rules = capital(title or first), Rules(haks)
    words = Words(rest)
    if not title:
        raise ValueError("What is the class called? Begin with its name: \"Storm Knight: a warrior who gets lightning powers, d10, only lawful\". Nothing was made.")
    title = one_of(title) if not name_in(text)[0] else title
    if len(title) > 32:
        raise ValueError(f"{title!r} is too long for the name of a class: 32 letters at most. Nothing was made.")
    prestige, needs = bool(words.take(r"(?:an? )?prestige(?: class)?")), needs_in(words, haks)
    one = Calling(title, 4, prestige=prestige or any(needs[k] for k in ("feats", "skills", "attack", "spells", "races", "classes")), needs=needs)
    words.take(r"(?:an? )?(?:new |own |base )*class(?:es)?(?: of| called)?")
    number = {name: n for n, row in enumerate(rules.rows("classes")) if row.get("PlayerClass") == "1" and row.get("Label") for name in [row["Label"].replace("_", " ")]}
    # what it casts comes before what it is, or "casts cleric spells" would make a cleric of it
    if hit := words.take(r"(?:(?:who|that|and|which) )?(?:casts?|knows?|learns?|has|with|uses?|gets?) (?:the )?(?:(\w+)(?:'s|s'?)? )?(?:spells|magic)(?: (?:like|of|as) (?:an? |the )?(\w+))?(?!\s*:)"):
        caster = next((number[name] for name, pattern in DONORS if name in number and rules.about(number[name]).get("SpellGainTable") and re.fullmatch(pattern, (hit[2] or hit[1] or "").rstrip("s"))), None)
        one.casts = caster if caster is not None else number.get("Cleric" if re.search(r"divine|holy", hit[0]) else "Wizard")
    if hit := words.take(r"(?:no|without(?: any)?) (?:spells|magic)"):
        one.casts = -1
    if hit := re.search(r"(?:own |its )?spells?\s*:\s*([^;.]+)", words.text):
        names, listed = spellbook.names_of_spells(haks), hit[1]
        for name in sorted(names, key=len, reverse=True):
            if found := re.search(rf"(?<!\w){re.escape(name)}(?:\s*\(?(?:level )?(\d)\)?)?(?!\w)", listed):
                row = rules.rows("spells")[names[name]]
                one.own_spells.append((names[name], int(found[1]) if found[1] else max(0, int(float(row.get("Innate") or 1)))))
                listed = listed[:found.start()] + listed[found.end():]
        one.unused += [w for w in re.findall(r"[a-z]{3,}", listed) if w not in spellbook.IDLE]
        words.text = words.text[:hit.start()] + " , " + words.text[hit.end():]
        one.casts = one.casts if one.casts not in (None, -1) else number.get("Sorcerer")
    donors = [(hit.start(), name) for name, pattern in [*DONORS, *((name, re.escape(name.lower()) + "s?") for name in number)] if name in number and (hit := re.search(rf"\b(?:{pattern})\b", words.text))]
    if donors:
        name = min(donors)[1]
        one.donor = number[name]
        words.take(rf"(?:(?:like|similar to|based on|a kind of) )?(?:an? |the )?(?:{'|'.join([p for n, p in DONORS if n == name] + [re.escape(name.lower()) + 's?'])})")
    elif one.casts not in (None, -1):
        one.donor = one.casts
    elif any(re.search(rf"\b(?:{pattern})\b", title.lower()) for _, pattern in DONORS):
        one.donor = number.get(next(name for name, pattern in DONORS if re.search(rf"\b(?:{pattern})\b", title.lower())), 4)
    else:
        one.notes.append("Nobody said which class it is like, so it begins as a fighter")
    if hit := words.take(r"(?:hit (?:die|dice|points?)(?: of|:)? )?(?:1?d)(4|6|8|10|12)(?: (?:hit (?:die|dice|points?)|a level|per level))?(?! \w+ damage)"):
        one.die = int(hit[1])
    if hit := words.take(r"(high|full|good|best|strong|medium|middle|average|low|weak|poor|bad) (?:base )?attack(?: bonus)?"):
        one.attack = "high" if hit[1] in ("high", "full", "good", "best", "strong") else "middle" if hit[1] in ("medium", "middle", "average") else "low"
    if hit := words.take(r"(?:good|strong|high|best)?\s*((?:(?:fortitude|reflex(?:es)?|will|all)(?:\s*(?:,|and|&)\s*)?)+) sav(?:es?|ing throws?)(?: (?:good|strong|high))?"):
        one.saves = tuple(k in hit[1] or "all" in hit[1] for k in ("fort", "reflex", "will"))
    if hit := words.take(r"(\d+) skill ?points?(?: (?:per|a|each) level)?"):
        one.points = int(hit[1])
    if hit := words.take(r"(?:(?:no|without) (?:bonus|extra) feats?)"):
        one.bonus = 0
    elif hit := words.take(r"(?:a |an )?(?:bonus|extra) feats? (?:every|each|per) (\d+|two|three|four|five)?(?:nd|rd|th)? ?levels?"):
        one.bonus = max(1, int(TIMES.get(hit[1], hit[1] or 1)))
    if hit := words.take(r"(?:up to|at most|only|ends at|max(?:imum)?) (\d+) levels?|(?<!every )(?<!each )(?<!for )(\d+) levels?(?: at most| long)?(?=\s*(?:[,;.]|and\b|$))|ends at level (\d+)"):
        one.most = int(next(g for g in hit.groups() if g))
    skills = {rules.skill(n).lower(): n for n, row in enumerate(rules.rows("skills")) if row.get("Label")}
    listed = "|".join(sorted(map(re.escape, skills), key=len, reverse=True)) or "-"
    if hit := words.take(rf"(?:(?:class )?skills?(?: in| are|:)?|trained in|good at|skilled in) ((?:(?:{listed})(?:\s*(?:,|and|&)\s*)*)+)"):
        one.skills = [skills[name] for name in re.findall(listed, hit[1])]
    one.align = aligned(words)
    for hit in words.every(rf"(?:gains? |gets? )?\+(\d) ({'|'.join(ABILITIES)})(?: (?:at|from) level (\d+)| every (?:4|four)(?:th)? levels?)"):
        one.raises.append((ABILITIES[hit[2]], int(hit[1]), int(hit[3] or 0)))
    # powers that are told one by one: "at level 5 a cone of fire, 5d6 fire damage, twice a day"
    marks = list(re.finditer(r"(?:(?<=[,;.])|^|\band\b|\bwith\b)\s*(?:it |he |she |they )?(?:(?:gets?|gains?|learns?|receives?)\s+)?(?:at |from |on )?(?:the )?(?:level (\d+)|(\d+)(?:st|nd|rd|th) level)\s*:?\s*(?:it |he |she |they )?(?:gets?|gains?|learns?|can)?", words.text))
    if marks:
        parts = [(int(m[1] or m[2]), words.text[m.end():(marks[k + 1].start() if k + 1 < len(marks) else len(words.text))]) for k, m in enumerate(marks)]
        words.text = words.text[:marks[0].start()]
        for level, part in parts:
            if not 1 <= level <= 40:
                raise ValueError(f"A class has the levels 1 to 40, not {level}. Nothing was made.")
            inside = Words(part)
            one.powers += [(level, n, name) for n, name in feats_of_the_game(inside, haks)]
            if re.search(r"[a-z]{4,}", re.sub(r"\b(?:and|the|with|feat|power)\b", "", inside.text)):
                called, sentence = name_in(re.sub(r"^[\s,:]+|[\s,;.]+$", "", inside.text))
                one.powers.append((level, None, called, sentence))
    one.powers += [(1, n, name) for n, name in feats_of_the_game(words, haks)]
    if hit := words.take(r"(?:(?:who|that|which|and) )?(?:gets?|has|have|with|gains?|learns?|uses?)?\s*(?:the )?([a-z ]*?)\s*(?:powers?|abilities|gifts?)(?: of (?:the )?([a-z]+(?: and [a-z]+)?))?"):
        power = spellbook.power_in(f"{hit[1]} {hit[2] or ''}") or spellbook.power_in(title.lower()) or "magic"
        one.powers += powers_of(power, bool(rules.about(one.donor).get("SpellGainTable") if one.casts is None else one.casts >= 0))
        one.bonus = 4 if one.bonus is None and rules.about(one.donor)["Label"] == "Fighter" else one.bonus
    one.unused += [w for w in dict.fromkeys(re.findall(r"[a-z][a-z'-]+", words.text)) if w not in spellbook.IDLE | {"level", "class", "good", "special", "never", "must"}]
    if not one.powers and not one.own_spells and one.casts is None:
        power = spellbook.power_in(title.lower())
        if power:
            one.powers = powers_of(power, bool(rules.about(one.donor).get("SpellGainTable")))
            one.bonus = 4 if one.bonus is None and rules.about(one.donor)["Label"] == "Fighter" else one.bonus
            one.notes.append(f"Its powers weren't said, so it got those of its name ({power})")
        else:
            one.notes.append(f"It has no powers of its own yet: say \"with lightning powers\", or \"at level 5 a cone of fire, 5d6 fire damage, twice a day\"")
    return one


def powers_of(power, casts):
    """The set of powers of this kind. casts: it has spells as well, so every second one is enough"""
    kind = "heal" if power == "positive" else power if power in ("mind", "nature") else "harm"
    said = spellbook.DEALS.get(power, power)
    word = {"negative": "shadow", "divine": "holy light", "magic": "magic", "electricity": "lightning", "sonic": "thunder", "nature": "thorns"}.get(power, power)
    return [(level, uses, f"{EPITHET[power]} {name}".replace("Storm Storm", "Tempest"), sentence.format(x=said, p=word)) for level, uses, name, sentence in SETS[kind][::2 if casts else 1]]


def level_plan(bench, one, table, saves, powers, bonus):
    """The levels in lines: attack, saves, what is new"""
    rules_attack, out = bench.tables(table.lower()), []
    save, at = bench.tables(saves.lower()), [bench.tables(saves.lower()).column(c) for c in ("FortSave", "RefSave", "WillSave")]
    raised = {}
    for ability, by, level in one.raises:
        for n in [level] if level else range(4, 41, 4):
            raised.setdefault(n, []).append(f"+{by} {ability}")
    for level in range(1, (one.most or 40) + 1):
        new = [p.title + (f" ({p.uses}/day)" if p.uses > 0 else "") for p in powers if p.level == level] + raised.get(level, []) + ["a feat of its choice"] * (level in bonus)
        if level <= 20 or new:
            out.append(f"{level:>2}: attack +{rules_attack.rows[level - 1][0]}, saves {'/'.join(f'+{save.rows[level - 1][k]}' for k in at)}" + (f" | {', '.join(new)}" if new else ""))
    return out


def the_class(bench, text, title=""):
    """Makes a class -> spellbook.Made"""
    one, rules = understood(text, title, bench.haks), Rules(bench.haks)
    classes = bench.change("classes")
    base = bench.cells("classes", one.donor)
    names = {(palette.text_of(int(r[2])) if str(r[2] or "").isdigit() else str(r[0] or "")).lower(): n for n, r in enumerate(classes.rows) if r[0]}
    there = names.get(one.title.lower())
    if there is not None and (there < 43 or str(bench.cells("classes", there).get("Name") or "0").isdigit() and int(bench.cells("classes", there)["Name"]) < 0x1000000):
        raise ValueError(f"There is a class {one.title} already (row {there}). Give yours another name. Nothing was made.")
    old, fresh = bench.cells("classes", there) if there is not None else {}, there is None
    number = there if there is not None else hakbox.new_row(classes)
    code = short_code(one.title, 6)
    while fresh and bench.find(f"cls_feat_{code}.2da"):
        code = f"{code[:5]}{next(n for n in '23456789' if not bench.find(f'cls_feat_{code[:5]}{n}.2da'))}"
    if one.prestige:
        one.most = one.most or 40
        one.die = one.die or int(base["HitDie"])
    # powers
    powers, looks = [], []
    theme = EPITHET.get(spellbook.power_in(one.title.lower()), "")
    for level, second, *more in one.powers:
        if len(more) == 1:  # one of the game's
            powers.append(Power(more[0], second, level, 0, more[0], 0.8, False))
            if one.donor != number and second in rules.granted(one.donor) and not one.prestige:
                powers.pop()
        else:
            power, spell = feat(bench, more[0], more[1], level, second, (number, one.title), theme=theme)
            if power.title in [p.title for p in powers]:
                raise ValueError(f"Two powers would be called {power.title}: give them names, such as \"at level 5 Big Wave: a wave of fire ...\". Nothing was made.")
            powers.append(power)
            one.unused += spell.unused
    looks = [(look[0], look[1]) for look in dict.fromkeys(bench.fx.shown) if look[1] and look[0] != "ends"][:8]
    # its tables
    attack = ATTACK.get(one.attack) or base["AttackBonusTable"]
    saves = base["SavingThrowTable"] if not one.saves else {(1, 1, 1): "CLS_SAVTHR_MONK", (1, 0, 1): "CLS_SAVTHR_CLER", (1, 1, 0): "CLS_SAVTHR_WILD", (0, 1, 1): "CLS_SAVTHR_BARD", (1, 0, 0): "CLS_SAVTHR_FIGHT", (0, 1, 0): "CLS_SAVTHR_ROG",
                                                           (0, 0, 1): "CLS_SAVTHR_WIZ"}[tuple(map(int, one.saves))]
    feats = bench.tables(base["FeatsTable"].lower())
    f = {c: feats.column(c) for c in ("FeatLabel", "FeatIndex", "List", "GrantedOnLevel", "OnMenu")}
    known, rows = rules.rows("feat"), []
    for row in feats.rows:
        n = int(row[f["FeatIndex"]]) if str(row[f["FeatIndex"]] or "").isdigit() else None
        only = known[n].get("MinLevelClass") == str(one.donor) if n is not None and n < len(known) else False  # nobody else can have those of a fighter
        gift = row[f["List"]] == "3" and not re.search(r"(?i)prof|horse|mount", f"{row[f['FeatLabel']]} {known[n].get('Constant') if n is not None and n < len(known) else ''}")
        if n is None or only or one.prestige and gift:
            continue
        rows.append(list(row))
    for p in powers:
        rows = [row for row in rows if str(row[f["FeatIndex"]]) != str(p.row)]
        rows.append([{"FeatLabel": label(p.title), "FeatIndex": str(p.row), "List": "3", "GrantedOnLevel": str(p.level), "OnMenu": "1" if p.uses else "0"}.get(c) for c in feats.columns])
    written = lambda name, columns, rows_: bench.files.__setitem__(f"{name}.2da", table_of(columns, rows_))
    written(f"cls_feat_{code}", feats.columns, rows)
    choice = bench.tables(base["BonusFeatsTable"].lower())
    if one.bonus is not None:
        own_choice = [["1" if one.bonus and (n == 1 or n % one.bonus == 0) else "0"] for n in range(1, 61)]
        written(f"cls_bfeat_{code}", ["Bonus"], own_choice)
        bonus_table = f"CLS_BFEAT_{code}".upper()
    else:
        own_choice, bonus_table = choice.rows, base["BonusFeatsTable"]
    skills_table = base["SkillsTable"]
    if one.skills:
        table = bench.tables(skills_table.lower())
        at, sure = table.column("SkillIndex"), table.column("ClassSkill")
        have = {str(row[at]) for row in table.rows}
        rows = [[*row[:sure], "1", *row[sure + 1:]] if str(row[at]) in map(str, one.skills) else list(row) for row in table.rows]
        rows += [[{"SkillLabel": rules.rows("skills")[n]["Label"], "SkillIndex": str(n), "ClassSkill": "1"}.get(c) for c in table.columns] for n in one.skills if str(n) not in have]
        skills_table = f"CLS_SKILL_{code}".upper()
        written(skills_table.lower(), table.columns, rows)
    raised = None
    if one.raises:
        raised, columns = f"cls_stat_{code}", ["Level", "Str", "Dex", "Con", "Wis", "Int", "Cha", "NaturalAC"]
        gains = {}
        for ability, by, level in one.raises:
            for n in [level] if level else range(4, 61, 4):
                gains.setdefault(n, {})[ability] = str(by)
        written(raised, columns, [[str(n), *(gains.get(n, {}).get(c) for c in columns[1:])] for n in range(1, 61)])
    asks, wanted = None, one.needs
    if one.prestige:
        rows = [[rules.skill(n), "SKILL", str(n), str(r)] for n, r in wanted["skills"]] + [[label(name), "FEAT", str(n), None] for n, name in wanted["feats"]] + [["Base_Attack", "BAB", str(wanted["attack"]), None]] * bool(wanted["attack"])
        rows += [[name, "RACE", str(n), None] for n, name in wanted["races"]] + [[name.replace(" ", "_"), "CLASSOR", str(n), None] for n, name in wanted["classes"]]
        rows += [["Spells", "ARCSPELL" if wanted["spells"][1] else "SPELL", str(wanted["spells"][0]), None]] if wanted["spells"] else []
        if not rows:
            rows = [["Base_Attack", "BAB", "5", None]]
            one.needs["attack"] = 5
            one.notes.append("Nobody said what it needs first, so it is a base attack bonus of 5")
        if wanted["ability"]:
            one.notes.append("A class can't ask for abilities, so those were left out")
        asks = f"CLS_PRES_{code}".upper()
        written(asks.lower(), ["LABEL", "ReqType", "ReqParam1", "ReqParam2"], [[label(str(r[0])), *r[1:]] for r in rows])
    cells, goes_on = dict(base), ""
    if one.prestige and one.casts is None and not one.own_spells and base.get("SpellGainTable"):  # as with the pale master: the spells of the class before grow on
        goes_on = "ArcSpellLvlMod" if base.get("Arcane") == "1" else "DivSpellLvlMod"
        cells |= {c: bench.cells("classes", 4).get(c) for c in CASTS} | {goes_on: "1"}
    if one.casts == -1:
        cells |= {c: bench.cells("classes", 4).get(c) for c in CASTS}
    elif one.casts is not None:
        cells |= {c: bench.cells("classes", one.casts).get(c) for c in CASTS}
    if one.own_spells:
        spells, column = bench.change("spells"), capital(one.title).replace(" ", "").replace("'", "")[:16]
        if column not in spells.columns:
            spells.columns.append(column)
            for row in spells.rows:
                row.append(None)
        k = spells.column(column)
        for row in spells.rows:
            row[k] = None
        for n, level in one.own_spells:
            spells.rows[n][k] = str(level)
        cells |= {"SpellTableColumn": column, "SpellbookRestricted": cells.get("SpellbookRestricted") or "0"}
        one.notes.append(f"It has its own list of {len(one.own_spells)} spells" + (", which is short: say more with \"spells: Name level, ...\"" if len(one.own_spells) < 8 else ""))
    about = class_text(one, base, cells, rules, powers, attack, saves)
    lower = one.title.lower()
    cells |= {"Label": label(one.title), "Short": bench.text(one.title[:3], old.get("Short")), "Name": bench.text(one.title, old.get("Name")), "Plural": bench.text(many_of(one.title), old.get("Plural")), "Lower": bench.text(lower, old.get("Lower")),
              "Description": bench.text(about, old.get("Description")), "Icon": f"ir_{code}", "HitDie": str(one.die or base["HitDie"]), "AttackBonusTable": attack, "FeatsTable": f"CLS_FEAT_{code}".upper(), "SavingThrowTable": saves, "SkillsTable": skills_table,
              "BonusFeatsTable": bonus_table, "SkillPointBase": str(one.points or base["SkillPointBase"]), "Constant": f"CLASS_TYPE_{label(one.title).upper()}", "PreReqTable": asks, "MaxLevel": str(one.most), "XPPenalty": "0" if one.prestige else "1",
              "EpicLevel": "10" if one.prestige else "-1", "StatGainTable": raised or None, "PlayerClass": "1"}
    if one.align:
        cells |= {"AlignRestrict": f"0x{one.align[0]:02x}", "AlignRstrctType": f"0x{one.align[1]:x}", "InvertRestrict": "0"}
    pack = bench.cells("packages", int(base["Package"]))
    was = bench.cells("packages", int(old["Package"])) if old and str(old.get("Package")).isdigit() else {}
    cells["Package"] = str(bench.put("packages", "Label", label(one.title), pack | {"Label": label(one.title), "Name": bench.text(one.title, was.get("Name")), "Description": bench.text(about.split("\n\n")[0], was.get("Description")), "ClassID": str(number),
                                                                                    "PlayerClass": "1"}, 132))
    classes.rows[number] = [cells.get(c) for c in classes.columns]
    first = next((p for p in powers if p.fresh), None)
    power = spellbook.power_in(" ".join([one.title.lower(), text.lower()]))
    sign = {"fire": "flame", "cold": "flake", "electricity": "bolt", "acid": "drop", "sonic": "rings", "divine": "sun", "negative": "skull", "mind": "spiral", "nature": "leaf", "positive": "cross"}.get(power, "sword")
    bench.files[f"ir_{code}.tga"] = modelbox.tga(spellfx.icon(sign, spellfx.light("#" + spellfx.POWERS[power or "magic"].color)))
    plan = level_plan(bench, one, attack, saves, powers, {n for n, row in enumerate(own_choice[:one.most or 40], 1) if str(row[0]) == "1"})
    says = [f"  {p.title} (level {p.level}{f', {p.uses}/day' if p.uses > 0 else ', at will' if p.uses < 0 else ''}): {p.says}" for p in powers if p.fresh]
    notes = [*one.notes, balanced(one, base, cells, rules, powers, own_choice, choice.rows)]
    said = [f"{'Made' if fresh else 'Changed'} the {'prestige ' if one.prestige else ''}class {one.title}: row {number} of classes.2da, begun as {rules.name(one.donor)}.", about, "Level by level:", *plan, *(["Its powers:"] if says else []), *says,
            *(f"- {note}" for note in notes), *([f"- Not used: {', '.join(dict.fromkeys(one.unused))}. Say them another way if they matter"] if one.unused else [])]
    facts = [["Hit die", f"d{cells['HitDie']}"], ["Attack at 20", f"+{bench.tables(attack.lower()).rows[19][0]}"], ["Skill points", cells["SkillPointBase"]], ["Powers", str(len(powers))]] + ([["Begun as", rules.name(one.donor)]])
    person = f"a human {rules.name(one.donor).lower()}"
    return spellbook.Made(one.title, number, bench.files | bench.fx.written(), bench.scripts, looks, facts, "\n".join(plan), "\n".join(said), first, "class"), person


def table_of(columns, rows):
    made = hakbox.Table(b"2DA V2.0\r\n\r\n   " + " ".join(columns).encode() + b"\r\n0 " + b" ".join([b"****"] * len(columns)) + b"\r\n")
    made.rows = [[None if v is None else str(v) for v in row] for row in rows]
    return made.data()


def forbidden(one, base):
    """Who may be of this class, in words"""
    mask, axis = one.align or (int(base.get("AlignRestrict") or "0", 16), int(base.get("AlignRstrctType") or "0", 16))
    law = [w for w, bit in LAW.items() if axis & 1 and mask & bit]
    good = [w for w, bit in GOOD.items() if axis & 2 and mask & bit]
    allowed = lambda gone, scale: [w for w in scale if w not in gone]
    out = []
    if law:
        out.append(" or ".join(allowed(law, ["lawful", "neutral", "chaotic"])))
    if good:
        out.append(" or ".join(allowed(good, ["good", "neutral", "evil"])))
    return "any" if not out else ", ".join(out) if base.get("InvertRestrict") != "1" or one.align else "neutral in one way at least"


def class_text(one, base, cells, rules, powers, attack, saves):
    """What the player reads when they choose a class, in the way of the game"""
    good = [name for name, column in (("Fortitude", "FortSave"), ("Reflex", "RefSave"), ("Will", "WillSave")) if rules.rows(saves.lower())[9][column] == "7"]
    high = {"1": "High", "2": "Medium", "3": "Low"}.get(attack[-1], "As its table says")
    skills = sorted({rules.skill(n) for n in {*rules.trained(one.donor), *one.skills}})
    needs = one.needs or {}
    asks = [f"Base attack bonus +{needs['attack']}"] * bool(needs.get("attack")) + [name for _, name in needs.get("feats", ())] + [f"{rules.skill(n)} {r}" for n, r in needs.get("skills", ())] + [" or ".join(name for _, name in needs["races"])] * bool(needs.get("races")) + \
        [" or ".join(name for _, name in needs["classes"])] * bool(needs.get("classes")) + ([f"{'arcane ' if needs['spells'][1] else ''}spells of level {needs['spells'][0]}"] if needs.get("spells") else [])
    own = [p.title for p in powers]
    story = f"{many_of(one.title)} follow a calling of their own" + (f", with powers such as {', '.join(own[:3])}" if own else "") + "."
    return "\n".join([story, "", f"Hit Die: d{one.die or base['HitDie']}", f"Base Attack Bonus: {high}", f"High Saves: {', '.join(good) or 'none'}", f"Skill Points: {one.points or base['SkillPointBase']} + Int Modifier",
                      f"Class Skills: {', '.join(skills)}", f"Alignment: {forbidden(one, base)}", *([f"Requirements: {', '.join(asks)}"] if asks and one.prestige else []),
                      *(["Spells: each level counts as one more of the class that cast them before"] if "1" in (cells.get("ArcSpellLvlMod"), cells.get("DivSpellLvlMod")) and not cells.get("SpellGainTable") else [f"Spells: as {rules.name(one.casts)}, by {cells['SpellcastingAbil']}"] if one.casts not in (None, -1) else [f"Spells: as {rules.name(one.donor)}"] if cells.get("SpellGainTable") else []),
                      *([f"Class Features: {', '.join(f'{p.title} ({p.level})' for p in powers)}"] if powers else [])])


def balanced(one, base, cells, rules, powers, own_choice, choice):
    """Compares it with the class it began as, over 20 levels"""
    count = lambda rows: sum(str(row[0]) == "1" for row in rows[:20])
    attack = lambda name: {"1": 20, "2": 15, "3": 10}.get(str(name)[-1], 15)
    value = (int(cells["HitDie"]) - int(base["HitDie"])) * 0.5 + (attack(cells["AttackBonusTable"]) - attack(base["AttackBonusTable"])) * 0.6 + (int(cells["SkillPointBase"]) - int(base["SkillPointBase"])) * 0.5 + (count(own_choice) - count(choice)) * 1.0
    value += sum(p.worth for p in powers if p.level <= 20) + sum(1.0 if level else 5.0 for *_, level in one.raises) + (8 if one.casts not in (None, -1) and not base.get("SpellGainTable") else -8 if one.casts == -1 and base.get("SpellGainTable") else 0)
    saves = [sum(int(rules.rows(cells_["SavingThrowTable"].lower())[19][c]) for c in ("FortSave", "RefSave", "WillSave")) for cells_ in (cells, base)]
    value += (saves[0] - saves[1]) / 3
    parts = [f"{count(own_choice)} feats to choose instead of {count(choice)}"] * (count(own_choice) != count(choice)) + [f"d{cells['HitDie']} instead of d{base['HitDie']}"] * (cells["HitDie"] != base["HitDie"]) + [f"{len([p for p in powers if p.level <= 20])} powers more"] * bool(powers)
    how = "about as strong" if -4 <= value <= 5 else f"STRONGER ({value:+.0f} on a scale where a feat is 1): take a power away, or give it a smaller hit die" if value > 5 else f"weaker ({value:+.0f}, where a feat is 1): there is room for more powers"
    return f"Compared with the game's {rules.name(one.donor)} over 20 levels: {how}" + (f" ({', '.join(parts)})" if parts else "")


def the_feat(bench, text, title=""):
    """A feat that people choose -> spellbook.Made"""
    first, rest = named(text, "feat")
    title, words = capital(title or first), Words(re.sub(r"(?i)^\s*(?:an? )?(?:new |own )*feat(?: that| which|:)?\s*", "", rest))
    if title and (n := feats_by_name(bench.haks).get(title.lower())) is not None and n < 1116:
        raise ValueError(f"The game has a feat {title} already (row {n}). Give yours another name. Nothing was made.")
    needs, rules = needs_in(words, bench.haks), Rules(bench.haks)
    classes = []
    for n, row in enumerate(rules.rows("classes")):
        if row.get("PlayerClass") == "1" and row.get("Name") and words.take(rf"(?:only )?for (?:an? |the )?{re.escape(rules.name(n).lower())}s?(?: only)?"):
            classes.append(n)
    classes += [n for n, _ in needs["classes"]]
    count = len(bench.tables("feat").rows)
    power, spell = feat(bench, title, words.text.strip(" ,"), 5, None, None, feat_cells(needs), everyone=not classes)
    for n in classes:
        name = rules.about(n)["FeatsTable"].lower()
        table = bench.change(name)
        at = table.column("FeatIndex")
        if not any(row[at] == str(power.row) for row in table.rows):
            table.rows.append([{"FeatLabel": label(power.title), "FeatIndex": str(power.row), "List": "0", "GrantedOnLevel": "-1", "OnMenu": "1" if power.uses else "0"}.get(c) for c in table.columns])
    said = [f"{'Made' if power.row >= count else 'Changed'} the feat {power.title}: row {power.row} of feat.2da, for {'all classes' if not classes else ' and '.join(rules.name(n) for n in classes)}, chosen when one gains a level.",
            palette.text_of(int(bench.cells("feat", power.row)["DESCRIPTION"])), *(f"- {note}" for note in spell.notes if not note.startswith("For ")), *([f"- Not used: {', '.join(spell.unused)}. Say them another way if they matter"] if spell.unused else [])]
    looks = [look for look in dict.fromkeys(bench.fx.shown) if look[1] and look[0] != "ends"]
    facts = [["Use", "all the time" if not power.uses else "at will" if power.uses < 0 else f"{power.uses} a day"], ["Needs", asked_words(feat_cells(needs), bench.haks) or "nothing"]]
    return spellbook.Made(power.title, power.row, bench.files | bench.fx.written(), bench.scripts, looks, facts, power.says, "\n".join(said), power, "feat"), "a human fighter"


def begins(text, words):
    """Whether a sentence speaks of one: "a race of ...", "Storm Knight: a class like ...", "Seer, a prestige class ...", and not "a guard, class fighter" """
    many = r"(?:(?:an?|the|my|new|own|playable|prestige|base|make|add)\s+)"
    return bool(re.search(rf"^\s*(?:{many}*|[^:,]{{1,40}}:\s*{many}*|[^:,]{{1,40}},\s*{many}+)(?:{words})\b(?!\s+(?:skills?|rooms?|tracks?|courses?|horses?|taverns?|inns?|of (?:strength|students|pupils|children)))", text.lower()))


def is_class(text):
    low = text.lower()
    return begins(text, "class") or bool(re.search(r"(?<![\w])d(?:4|6|8|10|12)\b", low) and re.search(r"\bpowers?\b|\bonly (?:lawful|good|evil|chaotic|neutral)\b|\bnever (?:lawful|good|evil|chaotic|neutral)\b|skill points|\b(?:high|full|middle|low) attack\b", low))


def is_feat(text):
    return begins(text, "feat|talent")


def check(kind, number, tables, find, own=None):
    """What in the row of a class or feat points to nothing -> [words]"""
    own, name = own or {}, {"class": "classes", "feat": "feat"}[kind]
    row, out = dict(zip(tables(name).columns, tables(name).rows[number])), []
    there = lambda file: file.lower() in own or find(file.lower()) is not None
    for column in ("AttackBonusTable", "FeatsTable", "SavingThrowTable", "SkillsTable", "BonusFeatsTable", "PreReqTable", "StatGainTable", "SpellGainTable", "SpellKnownTable"):
        if row.get(column) and not there(f"{row[column]}.2da"):
            out.append(f"{column}: there is no {row[column]}.2da")
    icon = row.get("Icon") or row.get("ICON")
    if icon and not there(f"{icon}.tga") and not there(f"{icon}.dds"):
        out.append(f"there is no picture {icon}")
    for column in ("Name", "Description", "FEAT", "DESCRIPTION"):
        if row.get(column) and not palette.text_of(int(row[column])):
            out.append(f"{column}: there is no text {row[column]}")
    if kind == "class" and row.get("FeatsTable") and find(f"{row['FeatsTable'].lower()}.2da"):
        feats, all_ = hakbox.Table(find(f"{row['FeatsTable'].lower()}.2da")), tables("feat")
        at = feats.column("FeatIndex")
        out += [f"its table of feats names row {r[at]}, which feat.2da doesn't have" for r in feats.rows if str(r[at] or "").isdigit() and (int(r[at]) >= len(all_.rows) or not all_.rows[int(r[at])][0])][:3]
    if row.get("SPELLID") and own:
        spells = tables("spells")
        script = str(spells.rows[int(row["SPELLID"])][spells.column("ImpactScript")]).lower()
        if f"{script}.ncs" not in own and find(f"{script}.ncs") is None:
            out.append(f"the script {script} isn't compiled")
    return out
