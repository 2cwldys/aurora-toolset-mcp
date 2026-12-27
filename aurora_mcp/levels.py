"""Classes and levels in words: "Fighter 6, Blackguard 4". The game's own tables say what a class needs before somebody can have it. Here that becomes a plan,
and the toolset's Levelup Wizard, which adds hit points, feats, skills and spells, carries it out."""
import copy
import re
from typing import NamedTuple

import hakbox
from palette import text_of

SCORES = {"Str": "Strength", "Dex": "Dexterity", "Con": "Constitution", "Int": "Intelligence", "Wis": "Wisdom", "Cha": "Charisma"}
# (word, its bit in classes.2da, its number in a saved creature)
LAWS, GOODS = (("Lawful", 2, 100), ("Neutral", 1, 50), ("Chaotic", 4, 0)), (("Good", 8, 100), ("Neutral", 1, 50), ("Evil", 16, 0))
ASKED = ("classes", "class", "levels", "level", "class levels", "class level")  # how the setting may be called
HORSE = 1089  # the menu for riding, which every class gets and no creature needs
TOUGH = 40  # one more hit point for each level
MOST = 60


# What makes somebody who they are and has no part in their levels: the Levelup Wizard neither asks for it nor writes it
THEIRS = re.compile(r"FirstName|LastName|Description|Tag|TemplateResRef|Comment|Conversation|Portrait(?:Id)?|x?Appearance_(?:Type|Head)|Color_\w+|BodyPart_\w+|\w+Color|Armor_\w+|Phenotype|Gender|Tail(?:_New)?|Wings(?:_New)?|"
                    r"SoundSetFile|PaletteID|FactionID|Script\w+|VarTable|Equip_ItemList|ItemList|BodyBag|Deity|x?ArmorPart_\w+|xBodyPart_\w+")


def print_of(fields, climb):
    """The same for people who get the very same levels: all that the toolset can look at when it gives them"""
    return repr(climb), repr(sorted((name, repr(value)) for name, value in fields.items() if not THEIRS.fullmatch(name)))


def like(before, after, other):
    """Gives other, who had the same print, what the toolset wrote for the first of them. before, after: that one's fields"""
    for name in dict.fromkeys([*before, *after]):
        if THEIRS.fullmatch(name) or repr(before.get(name)) == repr(after.get(name)):
            continue
        if name in after:
            other[name] = copy.deepcopy(after[name])
        else:
            other.pop(name, None)
    return other


class Climb(NamedTuple):
    levels: list[tuple[str, int, int]]  # (its name in the toolset, its row in classes.2da, level)
    fresh: bool  # another class than it had, or fewer levels: it starts again at level 1
    skills: dict[str, int]
    feats: list[str]
    alignment: str  # "" if the one it has will do
    scores: dict[str, int]
    points: int | None  # hit points at level 1 of a fresh start
    notes: list[str]


def said(text):
    """[("fighter", 6), ("blackguard", 4)] of "Fighter 6, Blackguard 4", "level 6 fighter / 4 blackguard" or "a 10th level wizard". No number: None"""
    out = []
    for piece in re.split(r"\s*(?:[,;/+&]|\band\b|\bwith\b)\s*", str(text).strip().lower()):
        number = re.search(r"\d+", piece)
        name = " ".join(re.sub(r"\b(?:levels?|lvls?|of|in|class|an?|the|\d+(?:st|nd|rd|th)?)\b|[():]", " ", re.sub(r"(?<=[a-z])(?=\d)", " ", piece)).split())
        name = "champion of torm" if name == "champion torm" else name
        if name or number:
            out.append((name, int(number[0]) if number else None))
    if not out:
        raise ValueError(f"Which classes? Say it as 'Fighter 6, Blackguard 4', not {text!r}")
    return out


class Rules:
    """What the game's tables, or those of the module's haks, say"""
    def __init__(self, haks=()):
        self.haks, self.tables = tuple(haks), {}

    def rows(self, name):
        if (name := name.lower()) not in self.tables:
            table = hakbox.read_table(name, self.haks)[0]
            self.tables[name] = [dict(zip(table.columns, row)) for row in table.rows]
        return self.tables[name]

    def about(self, n):
        return self.rows("classes")[n]

    def name(self, n):
        row = self.about(n)
        return text_of(int(row["Name"])) or row["Label"].replace("_", " ")

    def find(self, words):
        """The row of a class by its name, or by a part of it that only one has: "dragon disciple" """
        named = {n: {self.name(n).lower(), row["Label"].lower().replace("_", " ")} for n, row in enumerate(self.rows("classes")) if row.get("Label") and row.get("Name")}
        hits = [n for n, names in named.items() if words in names] or [n for n, names in named.items() if any(words in name for name in names)]
        if len(hits) != 1:
            raise ValueError(f"{'Several classes fit' if hits else 'There is no class'} {words!r}. There are: {', '.join(self.name(n) for n in named)}. Nothing was changed.")
        return hits[0]

    def special(self, n):
        return bool(self.about(n).get("PreReqTable"))

    def attack(self, n, level):
        return int(self.rows(self.about(n)["AttackBonusTable"])[level - 1]["BAB"]) if level else 0

    def fast(self, n):
        return self.attack(n, 10) >= 10

    def magic(self, n, level, arcane=False):
        """The highest level of spells it casts then, -1 for none"""
        about = self.about(n)
        if not about.get("SpellGainTable") or arcane and about.get("Arcane") != "1" or not level:
            return -1
        row = self.rows(about["SpellGainTable"])[level - 1]
        return max((k for k in range(10) if row.get(f"SpellLevel{k}") is not None), default=-1)

    def granted(self, n):
        """{feat: the level at which the class gets it by itself}"""
        return {int(r["FeatIndex"]): int(r["GrantedOnLevel"]) for r in self.rows(self.about(n)["FeatsTable"]) if r.get("List") == "3" and r.get("FeatIndex")} if self.about(n).get("FeatsTable") else {}

    def trained(self, n):
        """Its class skills"""
        return {int(r["SkillIndex"]) for r in self.rows(self.about(n)["SkillsTable"]) if r.get("ClassSkill") == "1"} if self.about(n).get("SkillsTable") else set()

    def needs(self, n):
        """{"BAB": [(6, None)], "SKILL": [(5, 5)], "FEAT": ...} of a prestige class"""
        out = {}
        for row in self.rows(self.about(n)["PreReqTable"]) if self.special(n) else ():
            if row.get("ReqType") and str(row.get("ReqParam1")).isdigit():  # not a script's variable
                out.setdefault(row["ReqType"].upper(), []).append((int(row["ReqParam1"]), int(row["ReqParam2"]) if str(row.get("ReqParam2")).isdigit() else None))
        return out

    def skill(self, n):
        return text_of(int(self.rows("skills")[n]["Name"])) or self.rows("skills")[n]["Label"]

    def feat(self, n):
        return text_of(int(self.rows("feat")[n]["FEAT"])) or self.rows("feat")[n]["LABEL"]

    # ---- alignment ------------------------------------------------------------
    def allows(self, n, law, good):
        about = self.about(n)
        mask, axis = (int(about.get(c) or "0", 16) for c in ("AlignRestrict", "AlignRstrctType"))
        hit = bool(axis & 1 and mask & law or axis & 2 and mask & good)
        return hit if about.get("InvertRestrict") == "1" else not hit

    def alignments(self, classes):
        """{its name: (lawful to chaotic, good to evil)} that all these classes may have"""
        return {"True Neutral" if law == good == "Neutral" else f"{law} {good}": (x, y) for law, a, x in LAWS for good, b, y in GOODS if all(self.allows(n, a, b) for n in classes)}

    # ---- what comes before a prestige class -----------------------------------------
    def lacks(self, need, base):
        """What is missing for a prestige class, with these classes and levels before it: [words]"""
        out = []
        for wanted, _ in need.get("BAB", ()):
            if (has := sum(self.attack(n, level) for n, level in base)) < wanted:
                out.append(f"a base attack bonus of {wanted} (it has {has})")
        for kind, arcane in (("ARCSPELL", True), ("SPELL", False)):
            for wanted, _ in need.get(kind, ()):
                if max((self.magic(n, level, arcane) for n, level in base), default=-1) < wanted:
                    out.append(f"{'arcane ' if arcane else ''}spells of level {wanted}")
        if (either := [n for n, _ in need.get("CLASSOR", ())]) and not {n for n, _ in base} & set(either):
            out.append(f"levels in {' or '.join(self.name(n) for n in either)}")
        if len(gifts := self.gifts(need)) and not any(gifts.get(n, 99) <= level for n, level in base):
            out.append(f"{self.feat(need['FEATOR'][0][0])}, which {' or '.join(f'{self.name(n)} gets at level {level}' for n, level in gifts.items())}")
        return out

    def gifts(self, need):
        """{class: level} that gets one of the feats by itself of which one is needed, such as a druid's wild shape. {} if it is one that people choose"""
        wanted, out = {feat for feat, _ in need.get("FEATOR", ())}, {}
        for n, row in enumerate(self.rows("classes")) if wanted else ():
            if row.get("PlayerClass") == "1" and not self.special(n) and (levels := [level for feat, level in self.granted(n).items() if feat in wanted]):
                out[n] = min(levels)
        return out

    def before(self, need, own):
        """[(class, level)] that make a prestige class possible, if nobody said which. own: classes that it has anyway"""
        usual = [*own, *(n for n, row in enumerate(self.rows("classes")) if row.get("PlayerClass") == "1" and not self.special(n) and n not in own)]
        attack, either, gifts, skills = max((b for b, _ in need.get("BAB", ())), default=0), [n for n, _ in need.get("CLASSOR", ())], self.gifts(need), {s for s, _ in need.get("SKILL", ())}
        spells = [(level, kind == "ARCSPELL") for kind in ("ARCSPELL", "SPELL") for level, _ in need.get(kind, ())]
        casts = lambda n: max((next((l for l in range(1, 21) if self.magic(n, l, arcane) >= level), 99) for level, arcane in spells), default=0)
        fit = lambda n: (n in either, n in gifts, -casts(n), bool(attack) and self.fast(n), *((n in own, len(self.trained(n) & skills)) if attack else (len(self.trained(n) & skills), n in own)),
                         int(self.about(n).get("SkillPointBase") or 0))
        best = max(usual, key=fit)
        level = max([casts(best) if casts(best) < 99 else 1, gifts.get(best, 1), *((ranks or 0) - 3 for _, ranks in need.get("SKILL", ()))])
        if attack and not self.fast(best) and spells:  # an arcane archer: somebody who fights, and a little magic
            fighter = next(n for n in usual if self.fast(n))
            return [(fighter, next(l for l in range(1, 41) if self.attack(fighter, l) + self.attack(best, level) >= attack)), (best, level)]
        return [(best, next(l for l in range(level, 61) if self.attack(best, l) >= attack))]


def plan(wish, creature, haks=(), values=None):
    """-> Climb. creature: its fields. values: what else is wanted, such as its race or alignment"""
    rules, values, notes = Rules(haks), {k.lower(): v for k, v in (values or {}).items()}, []
    has = [(int(c["Class"]), int(c["ClassLevel"])) for c in creature.get("ClassList", [])] or [(4, 1)]
    wanted = {}
    for name, level in said(wish):
        n = rules.find(name) if name else has[0][0]
        wanted[n] = level or dict(has).get(n, 1)
    prestige = [n for n in wanted if rules.special(n)]
    base = [(n, level) for n, level in wanted.items() if n not in prestige]
    race = race_of(values.get("race"), creature, rules)
    for n in prestige:
        need, name = rules.needs(n), rules.name(n)
        if (races := [r for r, _ in need.get("RACE", ())]) and race not in races:
            raise ValueError(f"Only {' or '.join(race_name(r, rules) for r in races)} can be {name}: set Race, too. Nothing was changed.")
        if (most := int(rules.about(n).get("MaxLevel") or 0)) and wanted[n] > most:
            raise ValueError(f"{name} ends at level {most}. Nothing was changed.")
        if missing := rules.lacks(need, base):
            start = rules.before(need, [c for c, _ in has if not rules.special(c)])
            if base:
                raise ValueError(f"{name} needs {' and '.join(missing)} first. For example: " + ", ".join(f"{rules.name(c)} {level}" for c, level in [*start, (n, wanted[n])]) + ". Nothing was changed.")
            base = start
            notes.append(f"{name} needs {' and '.join(re.sub(r' \(it has .*', '', m) for m in missing)}, so it got {' and '.join(f'{level} level{chr(115) * (level > 1)} of {rules.name(c)}' for c, level in start)} first")
    if not base:  # a prestige class that only asks for skills and feats
        base = rules.before(rules.needs(prestige[0]), [c for c, _ in has if not rules.special(c)])
        notes.append(f"{rules.name(prestige[0])} comes after another class, so it got {' and '.join(f'{level} level{chr(115) * (level > 1)} of {rules.name(c)}' for c, level in base)} first")
    levels = [*base, *((n, wanted[n]) for n in prestige)]
    if (total := sum(level for _, level in levels)) > MOST or len(levels) > 8 or min(level for _, level in levels) < 1:
        raise ValueError(f"A creature has 1 to 8 classes and at most {MOST} levels, not {len(levels)} with {total}. Nothing was changed.")
    fresh = any(dict(levels).get(n, 0) < level for n, level in has)
    # what the prestige classes ask for besides
    known = {int(f["Feat"]) for f in creature.get("FeatList", [])} | {n for n, row in enumerate(rules.rows("feat")) if row.get("LABEL") and str(row["FEAT"]).isdigit() and rules.feat(n).lower() in values}
    feats, skills, ranks = [], {}, [int(s["Rank"]) for s in creature.get("SkillList", [])]
    for n in prestige:
        need = rules.needs(n)
        for skill, least in need.get("SKILL", ()):
            if (ranks[skill] if skill < len(ranks) else 0) < (least or 1):
                skills[rules.skill(skill)] = max(least or 1, skills.get(rules.skill(skill), 0))
        feats += [f for f, _ in need.get("FEAT", ()) if f not in known]
        if (either := [f for f, _ in need.get("FEATOR", ())]) and not known & set(either) and not rules.gifts(need):
            feats.append(either[0])
    if skills or feats:
        notes.append(f"{' and '.join(rules.name(n) for n in prestige)} needs " + ", ".join([*(f"{s} {r}" for s, r in skills.items()), *(rules.feat(f) for f in dict.fromkeys(feats))]) + ": added")
    if fresh:
        feats += [f for f, level in rules.granted(levels[0][0]).items() if level == 1 and f not in known and f != HORSE]
    return Climb([(rules.name(n), n, level) for n, level in levels], fresh, skills, [rules.feat(f) for f in dict.fromkeys(feats)],
                 alignment_of(values.get("alignment"), creature, levels, rules), scores_of(values, creature, levels, race, fresh, rules, notes),
                 int(rules.about(levels[0][0])["HitDie"]) if fresh else None, notes)


def number_in(row, name, usual=0):
    value = str(row.get(name) or "")
    return int(value) if value.lstrip("-").isdigit() else usual


class Feats:
    """Which feats somebody gets with their levels. The Levelup Wizard takes some by chance, also epic ones for a guard of level 3. Here it is always the same one: the first that the game recommends for
    the class (packages.2da) and that is allowed at that level (feat.2da, the feats of the class)"""
    def __init__(self, haks=()):
        self.rules = Rules(haks)

    def rows(self, name):
        """None, if the game or the hak has no such table"""
        try:
            return self.rules.rows(name) if name else []
        except ValueError:
            return []

    def of_class(self, n):
        """{feat: "0" to be chosen, "1" also as a gift of the class, "2" only as one, "3" it comes by itself}"""
        return {number_in(row, "FeatIndex", -1): row.get("List") for row in self.rows(self.rules.about(n).get("FeatsTable"))}

    def recommended(self, n):
        """All feats in the order in which they are looked at: first what the package of the class wants, then those of the class, then the rest"""
        packages = self.rows("packages")
        at = number_in(self.rules.about(n), "Package", -1)
        package = packages[at] if 0 <= at < len(packages) else next((row for row in packages if number_in(row, "ClassID", -1) == n), {})
        return list(dict.fromkeys([number_in(row, "FeatIndex", -1) for row in self.rows(package.get("FeatPref2DA"))] + [*self.of_class(n)] + [*range(len(self.rows("feat")))]))

    def allowed(self, feat, has, levels, fields):
        """Whether somebody with these feats and [(class, level)] fulfils what feat.2da asks for"""
        rows = self.rows("feat")
        row = rows[feat] if 0 <= feat < len(rows) else {}
        needs = lambda *names: [number_in(row, name) for name in names if row.get(name) is not None]
        either, total = needs(*(f"OrReqFeat{n}" for n in range(5))), sum(level for _, level in levels)
        race = self.rows("racialtypes")[int(fields.get("Race", 6)):][:1] or [{}]
        ranks = [int(one["Rank"]) for one in fields.get("SkillList", [])]
        skilled = all((ranks[skill] if skill < len(ranks) else 0) >= number_in(row, least, 1) for name, least in (("REQSKILL", "ReqSkillMinRanks"), ("REQSKILL2", "ReqSkillMinRanks2")) for skill in needs(name))
        level = next((level for n, level in levels if n == number_in(row, "MinLevelClass", -1)), 0) if row.get("MinLevelClass") is not None else total
        return bool(row.get("LABEL") and row.get("FEAT") and skilled and (total > 20 or number_in(row, "PreReqEpic") != 1) and level >= number_in(row, "MinLevel") and total <= number_in(row, "MaxLevel", MOST)
                    and row.get("MinFortSave") is None and {*needs("PREREQFEAT1", "PREREQFEAT2")} <= {*has} and (not either or {*either} & {*has})
                    and sum(self.rules.attack(n, level) for n, level in levels) >= number_in(row, "MINATTACKBONUS")
                    and all(int(fields.get(key, 10)) + number_in(race[0], f"{key}Adjust") >= number_in(row, f"MIN{key.upper()}") for key in SCORES)
                    and max((self.rules.magic(n, level) for n, level in levels), default=-1) >= number_in(row, "MINSPELLLVL", -1))

    def gained(self, fields, climb):
        """-> (the feats that come by themselves on the way from its levels to these, those that are chosen). fields: as they were before"""
        now, has = {int(one["Class"]): int(one["ClassLevel"]) for one in fields.get("ClassList", [])}, [int(one["Feat"]) for one in fields.get("FeatList", [])]
        race = self.rows("racialtypes")[int(fields.get("Race", 6)):][:1] or [{}]
        every, come, chosen = number_in(race[0], "NormalFeatEveryNthLevel", 3) or 3, [], []
        for _, n, top in climb.levels:
            table, order, gifts = self.of_class(n), self.recommended(n), self.rows(self.rules.about(n).get("BonusFeatsTable"))
            granted = self.rules.granted(n) if table else {}
            for level in range(now.get(n, 0) + 1, top + 1):
                now[n] = level
                come += [feat for feat, at in granted.items() if at == level and feat != HORSE and feat not in has + come + chosen]
                kinds = [("0", "1")] * (sum(now.values()) % every == 0) + [("1", "2")] * (number_in(gifts[level - 1], "Bonus") if level <= len(gifts) else 0)
                for kind in kinds:
                    free = lambda feat: table.get(feat) in kind or "0" in kind and feat not in table and number_in(self.rows("feat")[feat], "ALLCLASSESCANUSE") == 1
                    chosen += next(([feat] for feat in order if feat not in has + come + chosen and 0 <= feat < len(self.rows("feat")) and free(feat) and self.allowed(feat, has + come + chosen, [*now.items()], fields)), [])
        return come, chosen

    def settled(self, before, after, climb):
        """The feats of somebody after the wizard, [numbers]: what they had before and what comes by itself stays, and what the wizard chose becomes what is chosen here"""
        had, now = ([int(one["Feat"]) for one in fields.get("FeatList", [])] for fields in (before, after))
        come, chosen = self.gained(before, climb)
        granted = {feat for _, n, _ in climb.levels for feat, kind in self.of_class(n).items() if kind == "3"}
        domains = {number_in(row, name, -1) for row in self.rows("domains") for name in ("GrantedFeat", "CastableFeat")}
        may = {feat for _, n, _ in climb.levels for feat, kind in self.of_class(n).items() if kind in ("0", "1", "2")} | {
            n for n, row in enumerate(self.rows("feat")) if number_in(row, "ALLCLASSESCANUSE") == 1 or number_in(row, "PreReqEpic") == 1}
        return list(dict.fromkeys([feat for feat in now if feat in had or feat in granted | domains or feat not in may] + come + chosen))


def race_of(name, creature, rules):
    if name is None:
        return int(creature.get("Race", 6))
    return next((n for n, row in enumerate(rules.rows("racialtypes")) if row.get("Label") and str(name).strip().lower() in (race_name(n, rules).lower(), row["Label"].lower())), -1)


def race_name(n, rules):
    row = rules.rows("racialtypes")[n]
    return (text_of(int(row["Name"])) if str(row.get("Name")).isdigit() else "") or row["Label"]


def alignment_of(wish, creature, levels, rules):
    """The alignment it has to get, or "" """
    fits = rules.alignments([n for n, _ in levels]) or rules.alignments([levels[-1][0]])  # a fallen paladin
    if wish is not None:
        wish = "True Neutral" if str(wish).strip().lower() == "neutral" else str(wish).strip()
        if wish.lower() not in {name.lower() for name in fits}:
            raise ValueError(f"{' and '.join(rules.name(n) for n, _ in levels)} can't be {wish}, only {', '.join(fits)}. Nothing was changed.")
        return next(name for name in fits if name.lower() == wish.lower())
    now = int(creature.get("LawfulChaotic", 50)), int(creature.get("GoodEvil", 50))
    away = {name: abs(x - now[0]) + abs(y - now[1]) for name, (x, y) in fits.items()}
    best = min(away, key=away.get)
    return best if away[best] > 25 else ""


def scores_of(values, creature, levels, race, fresh, rules, notes):
    """The abilities it has to get: those the game recommends for its class if it starts afresh, and always enough for its spells"""
    first, out = rules.about(levels[0][0]), {}
    if fresh:
        out = {SCORES[key]: int(first[key]) for key in SCORES if str(first.get(key)).isdigit()}
    extra = rules.rows("racialtypes")[race] if 0 <= race < len(rules.rows("racialtypes")) else {}
    for n, level in levels:
        key = str(rules.about(n).get("SpellcastingAbil") or "").capitalize()
        if key in SCORES and (top := rules.magic(n, level)) > 0:
            least, name = 10 + top - int(extra.get(f"{key}Adjust") or 0), SCORES[key]
            if out.get(name, int(creature.get(key, 10))) < least and name.lower() not in values:
                out[name] = least
                notes.append(f"{name} {least}, or it couldn't cast its spells of level {top}")
    return {name: value for name, value in out.items() if name.lower() not in values}


def abilities_in(wish, haks=()):
    """[(row in spells.2da, how often a day, caster level or None)] of "Cone of Fire 2, Fireball 1 (level 9), no Fear" """
    rows, names = Rules(haks).rows("spells"), {}
    for n, row in enumerate(rows):
        if str(row.get("Name")).isdigit() and (name := text_of(int(row["Name"]))):
            names.setdefault(name.lower(), n)
    listed = "|".join(sorted(map(re.escape, names), key=len, reverse=True))
    found = list(re.finditer(rf"(?:(no|without)\s+)?(?<!\w)({listed})(?!\w)(?:\s*(?:x|:|=)?\s*(\d+)(?:\s*x)?)?(?:\s*[(]?\s*(?:caster )?level\s*:?\s*(\d+)\s*[)]?)?", str(wish), re.I))
    left = str(wish)
    for hit in found:
        left = left.replace(hit[0], " ", 1)
    if (left := " ".join(re.sub(r"[,;]|\band\b", " ", left).split())) or not found:
        raise ValueError(f"No special ability is called {left or wish!r}. They have the names of the tab Special Abilities, such as 'Cone of Fire 2, Fireball 1 (level 9)'. Nothing was changed.")
    return [(names[hit[2].lower()], 0 if hit[1] else int(hit[3] or 1), int(hit[4]) if hit[4] else None) for hit in found]


def cells(names, haks=()):
    """{name: (tab, column)} of those that are skills or feats, by their names in the toolset: "Hide", "Cleave" """
    rules, out = Rules(haks), {}
    for table, column, key, place in (("skills", "Name", "Label", ("Skills", "Rank")), ("feat", "FEAT", "LABEL", ("Feats", "Assigned"))):
        known = {(text_of(int(row[column])) or row[key]).lower() for row in rules.rows(table) if row.get(key) and str(row.get(column)).isdigit()} if names else set()  # as Rules.skill and .feat call them
        out |= {name: place for name in names if name.strip().lower() in known and name not in out}
    return out
