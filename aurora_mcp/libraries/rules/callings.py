"""Own feats and classes from a sentence: "a feat: once per day a cone of fire, 4d6 fire damage, needs wisdom 13" and "a storm knight: a warrior who gets lightning powers, d10, only lawful".
A feat that is used is a spell without the casting, so its words, light and script are those of spellbook.py. One that always works is an effect that a script gives, since the game has no words
for it in its tables. A class begins as the one of the game that is most like it, and gets tables of its own only where it differs."""
import dataclasses
import re
from typing import NamedTuple

import creatures
import hakbox
import modelbox
import palette
import spellbook
import spellfx
from levels import Rules
from rulebench import PASSIVE, label, remembered, short_code, table_of
from ruleparts import ALSO, DONORS, EPITHET, NOT_FEATS, SETS
from spellbook import Words, name_in, titled
from spellparts import DOES

ATTACK = {"high": "CLS_ATK_1", "middle": "CLS_ATK_2", "low": "CLS_ATK_3"}
LAW, GOOD = {"neutral": 1, "lawful": 2, "chaotic": 4}, {"neutral": 1, "good": 8, "evil": 16}
CASTS = ("SpellGainTable", "SpellKnownTable", "SpellCaster", "MemorizesSpells", "SpellbookRestricted", "PickDomains", "PickSchool", "LearnScroll", "Arcane", "ASF", "SpellcastingAbil", "SpellTableColumn", "CLMultiplier",
         "MinCastingLevel", "MinAssociateLevel", "CanCastSpontaneously", "SkipSpellSelection")
ABILITIES = {"strength": "Str", "dexterity": "Dex", "constitution": "Con", "intelligence": "Int", "wisdom": "Wis", "charisma": "Cha"}
TIMES = {"once": 1, "twice": 2, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
PER_DAY = rf"(?:(\d+|{'|'.join(TIMES)})(?:\s*(?:x|times?|uses?))?\s*(?:/|a|per|each|every)\s*day|(at will|unlimited|as often as (?:it|he|she|they|one) (?:likes?|wants?)))"
class Power(NamedTuple):
    title: str
    row: int  # in feat.2da
    level: int
    uses: int  # a day, -1: always at hand, 0: works by itself
    says: str
    worth: float
    fresh: bool = True  # False: one of the game's


def feats_by_name(haks=()):
    """{name: row of feat.2da}"""
    out = {}
    for n, row in enumerate(Rules(haks).rows("feat")):
        if row.get("LABEL") and str(row.get("FEAT")).isdigit() and (name := palette.text_of(int(row["FEAT"])).strip().lower()):
            out.setdefault(name, n)
    return out


def feats_said(haks):
    """({words: row}, a pattern for any of them) of all feats that one can speak of"""
    names = feats_by_name(haks)
    names |= {re.sub(r" \((.+)\)$", r" in \1", name): n for name, n in names.items()}  # Weapon Focus (longsword) is "weapon focus in longsword" for everybody
    known = {**{said: names[name] for said, name in ALSO.items() if name in names}, **{name: n for name, n in names.items() if name not in NOT_FEATS and len(name) > 4}, **{f"feat {name}": n for name, n in names.items()}}
    return known, rf"(?:the feats? )?({'|'.join(sorted(map(re.escape, known), key=len, reverse=True)) or '-'})(?! \d)"


def named_feat(n, said, haks):
    return n, palette.text_of(int(Rules(haks).rows("feat")[n]["FEAT"])) or said


def feats_of_the_game(words, haks=()):
    """Takes the names of feats out of the words -> [(row, name)]"""
    known, pattern = feats_said(haks)
    return [named_feat(known[hit[1]], hit[1], haks) for hit in words.every(pattern)]


def either_feat(words, haks=()):
    """Takes "Dodge or Mobility" and "one of Dodge, Mobility and Toughness" out of the words -> [[(row, name)]]: one of each group is enough"""
    (known, pattern), found = feats_said(haks), []
    marked, one = Words(""), r"<\d+>"
    marked.text = re.sub(rf"(?<![\w'])(?:{pattern})(?!\w)", lambda hit: found.append(hit[1]) or f"<{len(found) - 1}>", words.text)  # with their names a pattern of several would be endless
    groups = [re.findall(r"<(\d+)>", hit[0]) for hit in marked.every(rf"(?:(?:any|(?:at least )?one)(?: one)? of (?:the |these )?(?:following )?(?:feats )?{one}(?:(?: ?, ?| or | and )(?:or |and )?{one})+"
                                                                   rf"|(?:either )?{one}(?: ?, ?{one})* ?,? or {one}(?: or {one})*)")]
    words.text = re.sub(r"<(\d+)>", lambda hit: found[int(hit[1])], marked.text)
    return [[named_feat(known[found[int(n)]], found[int(n)], haks) for n in group] for group in groups]


# ---- somebody who has one ---------------------------------------------------------------------------------------------------
def heard(line, haks):
    """(the line without it, ((row, name), ...) or None) of "a guard with the feats Dodge and Moon Step", "who has the Iron Hide feat". For every feat: those of the game, of the user's haks and one's own"""
    if not re.search(r"(?i)\bfeats?\b", line):  # many are called like something else as well: a guard with toughness, a knight with an iron hide
        return line, None
    known = {name.removeprefix("feat "): n for name, n in feats_said(haks)[0].items()}
    one, found = f"(?:{'|'.join(sorted(map(re.escape, known), key=len, reverse=True)) or '-'})(?!\\w)", {}
    begin = r"(?i)\s*,?\s*(?:\b(?:and|with|who has|who have|who knows|has|have|having|knows)\s+)*"
    for pattern in (rf"{begin}\b(?:the |a |an |these )?(?:following )?feats?\s*:?\s+(?:called |of )?(?P<all>{one}(?:\s*(?:,\s*and|,|and)\s+{one})*)", rf"{begin}\b(?:the )?(?P<all>{one}(?:\s*(?:,\s*and|,|and)\s+{one})*)\s+(?:as (?:an? |their )?)?feats?\b"):
        while hit := re.search(pattern, line):
            found |= {known[name.lower()]: name for name in re.findall(rf"(?i)(?<!\w){one}", hit["all"])}
            line = line[:hit.start()] + ("" if re.match(r"\s*(?:[,.;]|$)", line[hit.end():]) else " ") + line[hit.end():].lstrip()
    return line.strip(), tuple(found.items()) or None


def give(fields, gift, files, haks, title):
    """Puts the feats into the blueprint"""
    if not gift:
        return []
    has = [int(one["Feat"]) for one in fields.get("FeatList", ())]
    fields["FeatList"] = creatures.feat_list([*has, *(n for n, _ in gift)])
    names = [Rules(haks).feat(n) for n, _ in gift]
    return [f"{title} has the feat{'s' * (len(names) > 1)} {' and '.join(filter(None, [', '.join(names[:-1]), names[-1]]))}."]


def told(gift):
    return f"will have the feat{'s' * (len(gift) > 1)} {', '.join(name for _, name in gift)}" if gift else ""


# ---- one feat --------------------------------------------------------------------------------------------------------------
def uses_in(words):
    """How often a day, or None if nothing was said"""
    if hit := words.take(rf"(?:usable |can be used |used |works )?{PER_DAY}"):
        return -1 if hit[2] else TIMES.get(hit[1]) or int(hit[1])
    return None


def strip_uses(text):
    words = Words(text)
    uses_in(words)
    return words.text


def name_for(spell, first, taken):
    """A name for a power that got none, unlike those that are there"""
    word = DOES[spell.does[0][0]].gift if spell.does and not (spell.damage or spell.heal) else None
    for word in filter(None, (word, spellbook.titled(spell).split()[-1])):
        for one in (f"{first} {word}", *(f"{first} {word}{n}" for n in ROMAN[1:])):
            if one not in taken:
                return one


ROMAN = ("", " II", " III", " IV", " V", " VI", " VII", " VIII", " IX", " X")


def code_for(bench, title):
    """The name of its files: no other feat has it"""
    rows = bench.tables("feat")
    icon, code = rows.column("ICON"), short_code(title, 11)
    used = {str(row[icon] or "").lower() for row in rows.rows if str(row[0] or "").lower() != label(title).lower()}
    return next(one for one in (code, *(f"{code[:9]}{n}" for n in range(2, 99))) if f"ife_{one}" not in used)


def feat(bench, title, sentence, level=1, uses=None, of=None, needs=None, everyone=False, first=1116, theme="", under=None, better=None):
    """Makes a feat -> Power. level: when one gets it. of: (row, name) of the class it belongs to, which gives it its strength; without one all levels count. needs: more cells of feat.2da. theme: the first word of a name that nobody said.
    under: row of masterfeats.2da, if it is one of a choice. better: row of the feat that this one is a higher step of"""
    words = Words(sentence)
    said = uses_in(words)
    uses = said if said is not None else uses
    spell = spellbook.understood(f"{words.text.strip()}, wizard {min(9, (level + 1) // 2)}", title, bench.haks, bench.creatures, bench.sounds)
    spell.notes = [note for note in spell.notes if not note.startswith(("STRONG", "Weak", "It lasts"))]
    spell.title = title or re.sub("^Arcane ", f"{theme} " if theme else "Arcane ", titled(spell))
    weak = all(DOES[key].weak or not DOES[key].harms for key, *_ in spell.does)
    theirs = None if spell.summons else game_spell(words.text, bench)
    works = theirs is None and not (spell.damage or spell.heal or spell.cures or spell.summons or spell.teleports or not weak) and spell.does and uses in (None, 0) and (spell.who != "enemies" or spell.harms) and not re.search(r"\b(?:for|lasts?) \w+ (?:round|minute|turn|hour)", sentence.lower())
    old = next((dict(zip(bench.tables("feat").columns, row)) for n, row in enumerate(bench.tables("feat").rows) if n >= first and str(row[0] or "").lower() == label(spell.title).lower()), {})
    code, category, target = code_for(bench, spell.title), None, None
    cells = {c: None for c in bench.tables("feat").columns} | {"LABEL": label(spell.title)}  # the row is kept now, filled below
    if works:
        uses, spell.way, spell.who = 0, "self", "self"
        says = f"{' and '.join(spellbook.says(spell, one) for one in spell.does)}, all the time".replace("it moves", "one moves")
        effects = [spellbook.effect_code(spell, one) for one in spell.does]
    elif theirs is not None:  # one of the game's spells as a power: a row of its own that runs the game's script
        uses, spells = 1 if uses in (None, 0) else uses, bench.change("spells")
        new, about = bench.cells("spells", theirs), palette.text_of(int(bench.cells("spells", theirs)["Name"])).strip()
        at = spells.column("Label")
        row = next((n for n, r in enumerate(spells.rows) if n >= 840 and str(r[at] or "") == label(spell.title)), None)
        row = hakbox.new_row(spells) if row is None else row
        category, target, effects = new["Category"], "1" if new.get("Range") == "P" else "0", []
        says = f"works like the spell {about}."
        spell.does, spell.damage, spell.heal, spell.unused = [], [], None, []
        spell.notes = [note for note in spell.notes if "wasn't said" not in note]
        spell.power, spell.level = {"I": "mind", "E": "mind", "N": "negative"}.get(new.get("School"), "magic"), int(new.get("Innate") or 1)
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
    step = [] if better is None else [palette.text_of(int(bench.cells("feat", better)["FEAT"]))]  # the step before it, which asked for all the rest
    asks = f"Prerequisite: {', '.join([*step, *filter(None, [asked_words({k: v for k, v in (needs or {}).items() if not step or not k.startswith('PREREQ')}, bench.haks)])]) or (f'{of[1]} level {level}' if of else 'None')}"
    hard = "" if works or not spell.harms or spell.save in ("", "none") else f" The save is against 10 + half of the {'levels of ' + of[1] if of else 'levels'} + the charisma modifier."
    text = f"Type of Feat: {kinds}\n{asks}\nSpecifics: {says[:1].upper() + says[1:]}{'.' if works else ''}{hard}\nUse: {use}"
    cells |= {"LABEL": label(spell.title), "FEAT": bench.text(spell.title, old.get("FEAT")), "DESCRIPTION": bench.text(text, old.get("DESCRIPTION")), "ICON": f"ife_{code}", "GAINMULTIPLE": "0", "EFFECTSSTACK": "0", "ALLCLASSESCANUSE": str(int(everyone)),
              "CATEGORY": category, "MAXCR": "1" if category else None, "CRValue": "0.5" if of else "1", "USESPERDAY": str(uses) if uses else None, "TARGETSELF": target, "Constant": f"FEAT_{label(spell.title).upper()}", "TOOLSCATEGORIES": "6" if of else "1",
              "HostileFeat": "1" if not works and spell.harms else None if works else "0", "PreReqEpic": "0", "ReqAction": "1", **(needs or {})}
    if under is not None:
        cells["MASTERFEAT"] = str(under)
    if better is not None:
        cells["PREREQFEAT1"] = str(better)
        rows = bench.tables("feat")
        rows.rows[better][rows.column("SUCCESSOR")] = str(n)
    if not works:
        cells["SPELLID"] = str(row)
        new |= {"Name": cells["FEAT"], "SpellDesc": cells["DESCRIPTION"], "Label": label(spell.title), "IconResRef": f"ife_{code}", "FeatID": str(n), "UserType": "3", "ConjTime": "0", "ConjSoundVFX": None, "ConjSoundMale": None, "ConjSoundFemale": None, "VS": None,
                "MetaMagic": "0x00", "UseConcentration": "0", "SpontaneouslyCast": "0", **{c: None for c in spell.levels}, "Innate": str(spell.level)}
        spells.rows[row] = [new.get(c) for c in spells.columns]
        bench.fx.changed.add("spells.2da")
    else:
        remembered(bench, n, spell.title, effects, better)
    bench.tables("feat").rows[n] = [None if cells.get(c) is None else str(cells[c]) for c in bench.tables("feat").columns]
    color = spell.color or spellfx.light("#" + spellfx.POWERS[spell.power].color)
    bench.files[f"ife_{code}.tga"] = modelbox.tga(spellfx.icon(spellbook.sign_of(spell), color))
    worth = max(0.5, spellbook.strength(spell)) * (0.6 if works else 0.35 * min(3, uses if uses > 0 else 3) ** 0.5)
    return Power(spell.title, n, level, uses, says, worth), spell


def game_spell(text, bench):
    """The row of a spell of the game, if the words are its name and nothing else: "darkness", "can cast Haste" """
    name = re.sub(r"^\W*(?:(?:they|it|he|she|one|can|may|casts?|uses?|the|spell)\s+)*|\W+$", "", text.lower())
    n = spellbook.names_of_spells(bench.haks).get(re.sub(r"\s+", " ", name))
    return n if n is not None and n < 840 and bench.cells("spells", n).get("ImpactScript") else None


def stature(bench, title, factor):
    """A feat that lets who has it be drawn larger or smaller -> Power"""
    n, name = None, f"{title} Stature"
    old = next((dict(zip(bench.tables("feat").columns, row)) for row in bench.tables("feat").rows[1116:] if str(row[0] or "") == label(name)), {})
    says = f"is {abs(factor - 1) * 100:.0f}% {'larger' if factor > 1 else 'smaller'} than others with such a body"
    cells = {"LABEL": label(name), "FEAT": bench.text(name, old.get("FEAT")), "DESCRIPTION": bench.text(f"Type of Feat: Racial\nPrerequisite: None\nSpecifics: One of this people {says}.\nUse: Always at work.", old.get("DESCRIPTION")), "ICON": "ife_tough", "GAINMULTIPLE": "0", "EFFECTSSTACK": "0",
             "ALLCLASSESCANUSE": "0", "CRValue": "0", "Constant": f"FEAT_{label(name).upper()}", "TOOLSCATEGORIES": "6", "HostileFeat": "0", "PreReqEpic": "0", "ReqAction": "1"}
    n = bench.put("feat", "LABEL", label(name), cells, 1116)
    remembered(bench, n, name, [], scale=factor)
    return Power(name, n, 1, 0, says, 0.0)


FIRST_LEVEL = r"(?:the )?(?:first level|1st level|level (?:1|one)\b|(?:character )?creation)"
TAKEN = r"(?:(?:chosen|taken|choose|take|picked|learned|had)(?: it)? )"
FIRST_ONLY = rf"(?:(?:and|it|that|which|one|they) )*(?:(?:can|may) )?(?:(?:be )?{TAKEN})?(?:only (?:(?:can|may) )?(?:(?:be )?{TAKEN})?(?:at|on) {FIRST_LEVEL}|(?:at|on) {FIRST_LEVEL} only)"


# ---- what is needed --------------------------------------------------------------------------------------------------------------
def needs_in(words, haks=()):
    """Takes "needs strength 15, Power Attack and 5 ranks in Hide" -> {"ability": {}, "feats": [], "skills": [], "attack": 0, "spells": (level, arcane), "races": [], "classes": []}"""
    out = {"ability": {}, "feats": [], "either": [], "skills": [], "attack": 0, "fortitude": 0, "spells": None, "races": [], "classes": [], "level": 0, "from": 0, "lost": []}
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
    SAVE = r"(fort(?:itude)?|reflex|will)(?: saves?| saving throws?)?(?: bonus)?"
    for found in part.every(rf"(?:an? )?(?:base )?{SAVE}(?: of)? \+?(\d+)|\+?(\d+) (?:base )?{SAVE}"):
        if (found[1] or found[4]).startswith("fort"):
            out["fortitude"] = int(found[2] or found[3])
        else:
            out["lost"].append(f"The game can ask for a fortitude save, and for no {found[1] or found[4]} save, so that one isn't needed")
    if found := part.take(r"(arcane |wizard )?spells? of level (\d)|(arcane )?(?:level|lvl) (\d) (?:arcane )?spells?"):
        out["spells"] = (int(found[2] or found[4]), bool(found[1] or found[3]))
    skills = {rules.skill(n).lower(): n for n, row in enumerate(rules.rows("skills")) if row.get("Label")}
    listed = "|".join(sorted(map(re.escape, skills), key=len, reverse=True)) or "-"
    for found in part.every(rf"(\d+)(?: ranks?)?(?: in| of)? ({listed})|({listed})(?: rank)? (\d+)"):
        out["skills"].append((skills[found[2] or found[3]], int(found[1] or found[4])))
    out["either"] = either_feat(part, haks)
    out["feats"] = feats_of_the_game(part, haks)
    for n, row in enumerate(rules.rows("racialtypes")):
        if row.get("PlayerRace") == "1" and part.take(rf"(?:an? )?{re.escape(row['Label'].lower())}(?:es|s)?|(?:an? )?{re.escape((palette.text_of(int(row['Name'])) if str(row.get('Name')).isdigit() else row['Label']).lower())}s?"):
            out["races"].append((n, row["Label"]))
    for n, row in enumerate(rules.rows("classes")):
        if row.get("PlayerClass") == "1" and row.get("Name") and (found := part.take(rf"(?:(?:an? )?{re.escape(rules.name(n).lower())}s?(?:(?: of)?(?: level)? (\d+))?|(?:(\d+) )?levels? of {re.escape(rules.name(n).lower())})(?: levels?)?")):
            out["classes"].append((n, rules.name(n)))
            out["level"] = int(found[1] or found[2] or 0)
    if found := part.take(r"(?:character )?(?:level|lvl) (\d+)|(\d+)(?:st|nd|rd|th) level|epic(?: levels?)?"):
        out["from"] = int(found[1] or found[2] or 21)
    if len(re.findall(r"(?:^|,|\band\b)\s*\bor\b(?=\s*(?:,|$|\band\b))", part.text.strip())) > sum(max(0, len(out[kind]) - 1) for kind in ("races", "classes")):
        out["lost"].append("\"Or\" works between feats, and between classes. All else that was said is needed together")
    words.text = words.text[:hit.start()] + " , " + part.text + words.text[hit.end():]
    return out


def feat_cells(needs):
    """The same as cells of feat.2da"""
    out = {f"MIN{column.upper()}": str(n) for column, n in needs["ability"].items()}
    out |= {f"PREREQFEAT{k}": str(n) for k, (n, _) in enumerate(needs["feats"][:2], 1)}
    out |= {f"OrReqFeat{k}": str(n) for k, (n, _) in enumerate(needs["either"][0][:5] if needs["either"] else [])}
    out |= {key: str(value) for (skill, ranks), names in zip(needs["skills"][:2], (("REQSKILL", "ReqSkillMinRanks"), ("REQSKILL2", "ReqSkillMinRanks2"))) for key, value in zip(names, (skill, ranks))}
    if needs["attack"]:
        out["MINATTACKBONUS"] = str(needs["attack"])
    if needs["fortitude"]:
        out["MinFortSave"] = str(needs["fortitude"])
    if needs.get("first"):
        out["MaxLevel"] = "1"
    if needs["spells"]:
        out["MINSPELLLVL"] = str(needs["spells"][0])
    if needs["level"] and len(needs["classes"]) == 1:
        out |= {"MinLevel": str(needs["level"]), "MinLevelClass": str(needs["classes"][0][0])}
    if needs["from"] > 20:
        out["PreReqEpic"] = "1"
    return out


def no_room(needs, haks=()):
    """What of the needs of a feat the table of the game has no column for -> [words]. It isn't written, so who asked for it has to know"""
    rules, out = Rules(haks), list(needs["lost"])
    skills, either = [f"{rules.skill(n)} {ranks}" for n, ranks in needs["skills"]], [" or ".join(name for _, name in group) for group in needs["either"]]
    for what, those, most in (("two feats", [name for _, name in needs["feats"]], 2), ("two skills", skills, 2), ("one choice between feats", either, 1)):
        if len(those) > most:
            out.append(f"The game can ask for {what} at most, so {' and '.join(those[:most])} {'are' if most > 1 else 'is'} needed, and {' and '.join(those[most:])} {'are' if len(those) > most + 1 else 'is'} NOT"
                       + (": let one of the first two need it, if that is a feat of yours" if what == "two feats" else ""))
    if either and (more := [name for _, name in needs["either"][0][5:]]):
        out.append(f"The game can choose between five feats at most, so {' and '.join(more)} {'are' if len(more) > 1 else 'is'} NOT enough")
    if needs["level"] and len(needs["classes"]) > 1:
        out.append(f"The game can ask for the level of one class only, so {' and '.join(name for _, name in needs['classes'])} can choose it from their first level on")
    return out


def asked_words(cells, haks=()):
    if not cells:
        return ""
    rules, say = Rules(haks), []
    say += [f"{word.title()} {cells[key]}" for word, column in ABILITIES.items() if (key := f"MIN{column.upper()}") in cells]
    say += [rules.feat(int(cells[key])) for key in ("PREREQFEAT1", "PREREQFEAT2") if key in cells]
    say += [" or ".join(rules.feat(int(cells[key])) for k in range(5) if (key := f"OrReqFeat{k}") in cells)] * ("OrReqFeat0" in cells)
    say += [f"{rules.skill(int(cells[a]))} {cells[b]}" for a, b in (("REQSKILL", "ReqSkillMinRanks"), ("REQSKILL2", "ReqSkillMinRanks2")) if a in cells]
    return ", ".join(say + ([f"base attack bonus {cells['MINATTACKBONUS']}"] if "MINATTACKBONUS" in cells else []) + ([f"fortitude save +{cells['MinFortSave']}"] if "MinFortSave" in cells else []) + ([f"spells of level {cells['MINSPELLLVL']}"] if "MINSPELLLVL" in cells else []) + ([f"{rules.name(int(cells['MinLevelClass']))} level {cells['MinLevel']}"] if "MinLevelClass" in cells else []) + ["level 21"] * ("PreReqEpic" in cells) + ["only at 1st level"] * ("MaxLevel" in cells))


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


def understood(text, title="", haks=(), creatures=()):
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
    one = Calling(title, 4, prestige=prestige or any(needs[k] for k in ("feats", "either", "skills", "attack", "spells", "races", "classes")), needs=needs)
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
    if hit := words.take(r"(?<![+-]\d )(?:good|strong|high|best)?\s*((?:(?:fortitude|reflex(?:es)?|will|all)(?:\s*(?:,|and|&)\s*)?)+) sav(?:es?|ing throws?)(?: (?:good|strong|high))?"):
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
    said, words.text = gifts_in(words.text, haks, creatures)
    one.powers += [(1, None, "", sentence) for sentence in said]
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


def gifts_in(text, haks=(), creatures=(), bench=None):
    """What is given in words among others -> ([a sentence for each: "+2 armor", "once a day a cone of fire, 4d6 fire damage"], what is left)"""
    out, left = [], []
    for part in re.split(r"[;.]|,(?! (?:\d+d\d+|\d+ (?:fire|cold|points)|reflex|will|fort\w*|no save|only enemies|for |lasts?|(?:once|twice|\d+ times|\d+/day|at will)(?: (?:a|per|each) day)?\s*(?:[,;.]|$)))| and (?=(?:can|once|twice|\d+ times|immune|always|resists?|[+-]\d|regenerates?|an? |has|is)\b)", text):
        inside = re.sub(r"^\s*(?:(?:and|who|that|which|they|he|she|are|is|have|has|with|can|it|but|also|always|gets?|gains?)\s+)+", "", part).strip(" ,")
        if not re.search(r"[a-z]{3,}", inside):
            continue
        spell = spellbook.understood(inside, haks=haks, creatures=creatures)
        if bench and uses_in(alone := Words(inside)) is not None and game_spell(alone.text, bench) is not None:
            out.append(inside)
        elif spell.does or spell.heal or spell.damage and re.search(r"\d", inside) and not any("wasn't said" in note for note in spell.notes) or spell.cures or spell.teleports or spell.summons:
            out.append(inside)
        else:
            left.append(part)
    return out, " , ".join(left)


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
    one, rules = understood(text, title, bench.haks, bench.creatures), Rules(bench.haks)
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
            if not more[0] and (n := game_spell(strip_uses(more[1]), bench)) is not None:
                more[0] = f"{theme or one.title} {palette.text_of(int(bench.cells('spells', n)['Name'])).strip()}"
            if not more[0]:
                spell = spellbook.understood(more[1], haks=bench.haks, creatures=bench.creatures)
                fits = re.sub("^Arcane", theme or one.title, spellbook.titled(spell))
                more[0] = fits if fits not in [p.title for p in powers] and not (spell.does and DOES[spell.does[0][0]].gift and spell.damage == []) else name_for(spell, theme or one.title, [p.title for p in powers])
            power, spell = feat(bench, more[0], more[1], level, second, (number, one.title), theme=theme)
            if power.title in [p.title for p in powers]:
                raise ValueError(f"Two powers would be called {power.title}: give them names, such as \"at level 5 Big Wave: a wave of fire ...\". Nothing was made.")
            powers.append(power)
            one.unused += spell.unused
    powers.sort(key=lambda p: p.level)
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
        rows = [[rules.skill(n), "SKILL", str(n), str(r)] for n, r in wanted["skills"]] + [[label(name), "FEAT", str(n), None] for n, name in wanted["feats"]] + [[label(name), "FEATOR", str(n), None] for group in wanted["either"][:1] for n, name in group] + [["Base_Attack", "BAB", str(wanted["attack"]), None]] * bool(wanted["attack"])
        rows += [[name, "RACE", str(n), None] for n, name in wanted["races"]] + [[name.replace(" ", "_"), "CLASSOR", str(n), None] for n, name in wanted["classes"]]
        rows += [["Spells", "ARCSPELL" if wanted["spells"][1] else "SPELL", str(wanted["spells"][0]), None]] if wanted["spells"] else []
        if not rows:
            rows = [["Base_Attack", "BAB", "5", None]]
            one.needs["attack"] = 5
            one.notes.append("Nobody said what it needs first, so it is a base attack bonus of 5")
        if wanted["ability"]:
            one.notes.append("A class can't ask for abilities, so those were left out")
        if wanted["level"] or wanted["from"]:
            one.notes.append("A class can't ask for a level, so that was left out. \"An attack bonus of 5\" or \"8 ranks in Lore\" is what the game's own ask for")
        if wanted["fortitude"]:
            one.notes.append("A class can't ask for a save, so that was left out")
        if len(wanted["either"]) > 1:
            one.notes.append(f"The game can ask for one choice between feats only, so {' or '.join(name for _, name in wanted['either'][0])} is needed, and {' and '.join(' or '.join(name for _, name in group) for group in wanted['either'][1:])} NOT")
        one.notes += wanted["lost"]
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
    notes = [*one.notes, *filter(None, [how_it_went(powers)]), balanced(one, base, cells, rules, powers, own_choice, choice.rows)]
    said = [f"{'Made' if fresh else 'Changed'} the {'prestige ' if one.prestige else ''}class {one.title}: row {number} of classes.2da, begun as {rules.name(one.donor)}.", about, "Level by level:", *plan, *(["Its powers:"] if says else []), *says,
            *(f"- {note}" for note in notes), *([f"- Not used: {', '.join(dict.fromkeys(one.unused))}. Say them another way if they matter"] if one.unused else [])]
    facts = [["Hit die", f"d{cells['HitDie']}"], ["Attack at 20", f"+{bench.tables(attack.lower()).rows[19][0]}"], ["Skill points", cells["SkillPointBase"]], ["Powers", str(len(powers))]] + ([["Begun as", rules.name(one.donor)]])
    person = f"a human {rules.name(one.donor).lower()}"
    return spellbook.Made(one.title, number, bench.files | bench.fx.written(), bench.scripts, looks, facts, "\n".join(plan), "\n".join(said), first, "class"), person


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
    asks = [f"Base attack bonus +{needs['attack']}"] * bool(needs.get("attack")) + [name for _, name in needs.get("feats", ())] + [" or ".join(name for _, name in group) for group in needs.get("either", ())[:1]] + [f"{rules.skill(n)} {r}" for n, r in needs.get("skills", ())] + [" or ".join(name for _, name in needs["races"])] * bool(needs.get("races")) + \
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


def steps_of(sentence):
    """A feat or a property in several steps -> the sentence of each: "+1/+2/+3 armor", "2d6/4d6/6d6 fire damage", "2d6 fire damage, in 3 steps" """
    row = r"[+-]?\d+(?:d\d+)?(?:\s?/\s?[+-]?\d+(?:d\d+)?)+(?!\s*(?:a )?day)"
    told = re.search(r"[,;]?\s*(?:with|in|has|of)?\s*(\d+|two|three|four|five) (?:steps?|ranks?|stages?|tiers?|levels?)(?! of)\b", sentence, re.I)
    rows = [[n.strip() for n in hit[0].split("/")] for hit in re.finditer(row, sentence) if not re.search(r"reduction (?:of )?$", sentence[:hit.start()]) and hit[0] != "1/2"]
    many = max(map(len, rows), default=0) or (TIMES.get(told[1].lower()) or int(told[1]) if told else 1)
    if many > 10:
        raise ValueError("That are more than 10 steps, and 10 are the most. Nothing was made.")
    if told and many > 1:
        sentence = sentence[:told.start()] + sentence[told.end():]
    if rows:
        return [re.sub(row, lambda hit: hit[0] if re.search(r"reduction (?:of )?$", sentence[:hit.start()]) else (parts := [n.strip() for n in hit[0].split("/")])[min(k, len(parts) - 1)], sentence) for k in range(many)]
    # without a row of numbers each step is as much more as the first
    more = lambda k: re.sub(r"([+-])(\d+)|(\d+)(?=d\d)", lambda hit: f"{hit[1] or ''}{int(hit[2] or hit[3]) * (k + 1)}", sentence)
    return [more(k) for k in range(many)]


def options_in(words):
    """Takes out "a choice of fire, cold or acid" -> ["fire", "cold", "acid"], and {of} stands in its place. [""] if there is none"""
    options = [""]
    if hit := words.take(r"(?:with )?(?:a |the |your |one's |their )?(?:own )?(?:choice|choose|chosen|choosing) (?:of |between |from |among )?((?:[a-z ]+?)(?:\s*(?:,|\bor\b|\band\b)\s*(?:or |and )?(?!(?:once|twice|thrice|one|two|three|four|five|at|an?|per|with|for|only|needs?|every|in|reflex|will|fort\w*|it)\b)[a-z]+)+)"):
        options = [one for one in re.split(r"\s*(?:,|\bor\b|\band\b)\s*", hit[1]) if one]
        words.text = words.text[:hit.start()] + " {of} " + words.text[hit.start() + 1:]
    return options


def the_feat(bench, text, title=""):
    """A feat that people choose, or that a race or class of the game gets; in steps or as a choice, if that is said -> spellbook.Made"""
    first, rest = named(text, "feat")
    title, words, rules, notes = capital(title or first), Words(re.sub(r"(?i)^\s*(?:an? )?(?:new |own )*feat(?: that| which|:)?\s*", "", rest)), Rules(bench.haks), []
    if title and (n := feats_by_name(bench.haks).get(title.lower())) is not None and n < 1116:
        raise ValueError(f"The game has a feat {title} already (row {n}). Give yours another name. Nothing was made.")
    # who has it without choosing it
    classes = {rules.name(n).lower(): n for n, row in enumerate(rules.rows("classes")) if row.get("PlayerClass") == "1" and row.get("Name")}
    races = {name: n for n, row in enumerate(rules.rows("racialtypes")) if row.get("PlayerRace") == "1" and str(row.get("Name")).isdigit()
             for name in (palette.text_of(int(row["Name"])).lower(), palette.text_of(int(row["NamePlural"] or 0)).lower() if str(row.get("NamePlural")).isdigit() else "") if name}
    either = lambda names: "|".join(sorted(map(re.escape, names), key=len, reverse=True)) or "-"
    gets = r"(?:gets?|gains?|learns?|receives?|have|has) (?:it|this)(?: for free| by itself)?"
    given = {}  # row of the class: level
    for hit in words.every(rf"(?:every |each |all |an? )?({either(classes)})s? {gets}(?: (?:at|from|on) (?:the )?(?:level (\d+)|(\d+)(?:st|nd|rd|th) level))?"):
        given[classes[hit[1]]] = int(hit[2] or hit[3] or 1)
    born = [races[hit[1]] for hit in words.every(rf"(?:every |each |all |an? )?({either(races)})s? {gets}(?: from birth| at (?:the )?(?:level 1|first level))?")]
    newborn = words.take(FIRST_ONLY)
    needs, only = needs_in(words, bench.haks) | {"first": bool(newborn)}, []
    for hit in words.every(rf"(?:only )?for (?:an? |the )?((?:{either(classes)})s?(?:\s*(?:,|and|or)\s*(?:{either(classes)})s?)*)(?: only)?"):
        only += [n for name, n in classes.items() if re.search(rf"\b{re.escape(name)}s?\b", hit[1])]
    if hit := words.take(r"(?:from|at) (?:character )?level (\d+)(?: on)?"):
        needs["from"] = int(hit[1])
    only += [n for n, _ in needs["classes"]]
    if needs["races"]:
        notes.append(f"The game can't ask for a race before one chooses a feat. Say \"every {needs['races'][0][1].lower()} has it\" instead, and they have it from the start")
    if 0 < needs["from"] <= 20:
        notes.append(f"The game can't ask for level {needs['from']} of a character, only for the level of one class, an attack bonus or ranks of a skill: \"needs fighter {needs['from']}\"")
    notes += no_room(needs, bench.haks)
    # a choice, and steps
    options = options_in(words)
    count, sentence = len(bench.tables("feat").rows), re.sub(r"\s+,", ",", words.text).strip(" ,")
    cells, powers, spells, master = feat_cells(needs), [], [], None
    whole = title or capital(spellbook.titled(spellbook.understood(sentence.replace("{of}", options[0]), haks=bench.haks, creatures=bench.creatures, sounds=bench.sounds)))
    if len(options) > 1:
        color = spellfx.light("#" + spellfx.POWERS[spellbook.power_in(sentence) or "magic"].color)
        code = short_code(whole, 11)
        bench.files[f"ifm_{code}.tga"] = modelbox.tga(spellfx.icon("spiral", color))
        table = bench.tables("masterfeats")
        old = next((dict(zip(table.columns, row)) for row in table.rows if str(row[0] or "") == label(whole)), {})
        master = bench.put("masterfeats", "LABEL", label(whole), {"LABEL": label(whole), "STRREF": bench.text(whole, old.get("STRREF")), "DESCRIPTION": bench.text(f"One chooses between {', '.join(options[:-1])} and {options[-1]}. Each of them is a feat of its own.", old.get("DESCRIPTION")),
                                                                  "ICON": f"ifm_{code}"})
    for option in options:
        # "a cone of {of}, 4d6 damage": the kind of damage comes from the choice, too
        lower, spoken = None, re.sub(r"(?<=\d) (?:points? of )?damage", f" {option} damage", sentence.replace("{of}", option)) if option else sentence
        for k, step in enumerate(steps_of(spoken)):
            name = f"{whole}{f' ({option})' if option else ''}{ROMAN[k]}"
            power, spell = feat(bench, name, step, 5, None, None, {**{c: v for c, v in cells.items() if c != "MaxLevel" or lower is None}, **({"PREREQFEAT2": cells["PREREQFEAT1"]} if lower is not None and "PREREQFEAT1" in cells else {})}, everyone=not only and not given and not born, under=master, better=lower)
            lower = power.row
            powers.append(power)
            spells.append(spell)
    for n in dict.fromkeys([*only, *given]):
        name = rules.about(n)["FeatsTable"].lower()
        table = bench.change(name)
        at = table.column("FeatIndex")
        for k, power in enumerate(powers):
            table.rows[:] = [row for row in table.rows if row[at] != str(power.row)]
            table.rows.append([{"FeatLabel": label(power.title), "FeatIndex": str(power.row), "List": "3" if n in given and k == 0 else "0", "GrantedOnLevel": str(given[n]) if n in given and k == 0 else "-1", "OnMenu": "1" if power.uses else "0"}.get(c) for c in table.columns])
    for n in born:
        table = bench.change(rules.rows("racialtypes")[n]["FeatsTable"].lower())
        if not any(row[1] == str(powers[0].row) for row in table.rows):
            table.rows.append([label(powers[0].title), str(powers[0].row)])
    who = [f"{many_of(rules.name(n))} get it at level {level}" for n, level in given.items()] + [f"{palette.text_of(int(rules.rows('racialtypes')[n]['NamePlural'] or 0))} have it from the start" for n in born]
    who = "; ".join(who) or f"for {'all classes' if not only else ' and '.join(rules.name(n) for n in dict.fromkeys(only))}, chosen when one gains a level"
    unused = list(dict.fromkeys(w for spell in spells for w in spell.unused if w not in ("choice", "steps")))
    said = [f"{'Made' if powers[0].row >= count else 'Changed'} the feat {whole}: row{'s' * (len(powers) > 1)} {', '.join(str(p.row) for p in powers)} of feat.2da, {who}."]
    said += [f"{f'{p.title}: ' if len(powers) > 1 else ''}{palette.text_of(int(bench.cells('feat', p.row)['DESCRIPTION']))}" for p in powers]
    said += [f"- {note}" for note in dict.fromkeys([*notes, *(note for note in spells[0].notes if not note.startswith("For "))])] + ([f"- {how_it_went(powers)}"] if how_it_went(powers) else []) + ([f"- Not used: {', '.join(unused)}. Say them another way if they matter"] if unused else [])
    looks = [look for look in dict.fromkeys(bench.fx.shown) if look[1] and look[0] != "ends"]
    power = powers[0]
    facts = [["Use", "all the time" if not power.uses else "at will" if power.uses < 0 else f"{power.uses} a day"], ["Needs", asked_words(cells, bench.haks) or "nothing"]] + ([["Choice", ", ".join(options)]] if len(options) > 1 else [])
    return spellbook.Made(whole, power.row, bench.files | bench.fx.written(), bench.scripts, looks, facts, power.says, "\n".join(said), power, "feat"), "a human fighter"


def how_it_went(powers):
    """Which way the gifts work, since the game's tables have no words for them"""
    always, like = [p.title for p in powers if p.fresh and not p.uses], [p.title for p in powers if p.fresh and p.uses and p.says.startswith("works like the spell")]
    used = [p.title for p in powers if p.fresh and p.uses and p.title not in like]
    return "; ".join([f"{', '.join(always)}: a feat, and the script {PASSIVE} gives what it does"] * bool(always) + [f"{', '.join(used)}: a feat with a script of its own"] * bool(used) + [f"{', '.join(like)}: a feat that runs the game's own spell"] * bool(like))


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
