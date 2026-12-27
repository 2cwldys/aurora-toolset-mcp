"""A skill of the user's own from a sentence: its row in skills.2da, its texts and small picture, and its line in the skill table of each class that may learn it.

The game's own tables say how that hangs together: 25 of its 28 skills are for all classes, and each of those stands in the table of every class, with 1 where it is a skill of the class (a point for a
rank) and 0 where it costs two. The other three (Animal Empathy, Perform, Use Magic Device) have AllClassesCanUse 0, and only the tables of those who can learn them have a line for them."""
import re

from nwn import gff

import hakbox
import modelbox
import palette
import spellbook
import spellfx
from callings import ABILITIES, capital, many_of
from levels import Rules
from rulebench import label, short_code
from spellbook import Words, name_in

FIRST = 28  # rows below are the game's
KEYS = {**{name: column.upper() for name, column in ABILITIES.items()}, **{column.lower(): column.upper() for column in ABILITIES.values()}}
NAMES = {column.upper(): name.title() for name, column in ABILITIES.items()}
LEANS = (  # (what it is about, the ability it goes by if nobody says so, its sign, and the power whose color the sign has)
    (r"herb|plant|garden|farm|wood|forest|nature|weed|flower|mushroom", "WIS", "leaf", "nature"), (r"animal|beast|track|hunt|horse|falcon|hound", "WIS", "paw", "nature"),
    (r"cook|bak|smith|forg|brew|fire|glass|pot(?:ter|tery)", "INT", "flame", "fire"), (r"sail|swim|fish|sea|boat|ship|navigat", "WIS", "drop", "cold"),
    (r"alchem|potion|poison", "INT", "drop", "acid"), (r"medicin|surg|bandag|nurs", "WIS", "cross", "positive"), (r"relig|faith|pray|divin|theolog", "WIS", "sun", "divine"),
    (r"climb|jump|lift|wrestl|row", "STR", "up", "magic"), (r"danc|juggl|acrobat|balanc|escap|rope|knot|lock", "DEX", "chain", "magic"), (r"music|sing|instrument|act|orat|speech|etiquette|diplom|haggl|gambl|stree?t", "CHA", "rings", "sonic"),
    (r"rune|histor|read|languag|decipher|forger|map|star|astro|law|academ|arcan|magic", "INT", "eye", "mind"), (r"weapon|duel|war|tactic", "INT", "sword", "magic"), (r"dead|death|undead|necro|embalm", "INT", "skull", "negative"),
    (r"weather|wind|cloud", "WIS", "cloud", "magic"))
NUMBER = """// The number of a skill: "Herbalism" as one reads it, or the number itself. It is looked up once and kept in the module, for reading tables is slow
int SkillNumber(string sSkill)
{
    if (sSkill == "0" || StringToInt(sSkill) > 0) return StringToInt(sSkill);
    string sKey = "SKILL_NO_" + GetStringLowerCase(sSkill);
    int nRow = GetLocalInt(GetModule(), sKey) - 1;
    if (nRow >= 0) return nRow;
    int nRows = Get2DARowCount("skills");
    for (nRow = 0; nRow < nRows; nRow++)
        if (GetStringLowerCase(GetStringByStrRef(StringToInt(Get2DAString("skills", "Name", nRow)))) == GetStringLowerCase(sSkill))
        {
            SetLocalInt(GetModule(), sKey, nRow + 1);
            return nRow;
        }
    WriteTimestampedLogEntry("No skill is called " + sSkill);
    return -1;
}

"""
SCRIPTS = {  # what asks for a skill, each for every skill, also those of the game
    "skill_check": "// For a line of a conversation: is the player who talks good enough? The parameters: skill, by its name, and dc, the difficulty\n" + NUMBER + """int StartingConditional()
{
    int nSkill = SkillNumber(GetScriptParam("skill"));
    return nSkill >= 0 && GetIsSkillSuccessful(GetPCSpeaker(), nSkill, StringToInt(GetScriptParam("dc")));
}
""",
    "skill_use": "// OnUsed of a thing: somebody tries a skill on it. Its variables: SKILL, by its name, and DC, the difficulty. GIVES: the file name of what they get. SAYS and FAILS: what they read.\n"
                 "// AGAIN: after how many minutes it can be tried once more, 10 if nothing is said\n" + NUMBER + """void main()
{
    object oPC = GetLastUsedBy();
    if (GetLocalInt(OBJECT_SELF, "SKILL_TRIED"))
    {
        FloatingTextStringOnCreature("There is nothing to be had here for now.", oPC, FALSE);
        return;
    }
    int nSkill = SkillNumber(GetLocalString(OBJECT_SELF, "SKILL"));
    if (nSkill < 0) return;
    int nMinutes = GetLocalInt(OBJECT_SELF, "AGAIN");
    SetLocalInt(OBJECT_SELF, "SKILL_TRIED", TRUE);
    DelayCommand(60.0 * (nMinutes > 0 ? nMinutes : 10), DeleteLocalInt(OBJECT_SELF, "SKILL_TRIED"));
    int bGood = GetIsSkillSuccessful(oPC, nSkill, GetLocalInt(OBJECT_SELF, "DC"));
    string sGives = GetLocalString(OBJECT_SELF, "GIVES"), sSays = GetLocalString(OBJECT_SELF, bGood ? "SAYS" : "FAILS");
    if (bGood && sGives != "") CreateItemOnObject(sGives, oPC);
    if (sSays != "") FloatingTextStringOnCreature(sSays, oPC, FALSE);
}
"""}
EVERYBODY = r"\b(?:every(?:body|one)|any(?:body|one)|all(?: the)?(?: classes| characters| people)?|(?:each|every|any) (?:class|character))\b"
IDLE = {*spellbook.IDLE, *("skill skills learn learns know knows known train trains trained can may could based depends relies goes use uses used using called named custom class classes point points cost costs rank ranks one's "
                           "only just also too well somebody someone people character characters add invent create special another it's its how who what").split()}


def called(text, title="", what="skill", before="an?|the|my|our|new|own|custom", such="a skill called Herbalism, for druids and rangers, based on wisdom"):
    """(its name, the rest) of "a skill called Herbalism that ...", "Sailing: a skill ...", "a new skill Sailing", "new skill: Cooking, for ...". what: the pattern of another thing that is called like that, before: of the words that
    may stand before it, such: an example of one"""
    first, rest = name_in(text)
    if first and re.fullmatch(rf"(?i)(?:(?:{before})\s+)*{what}", first):
        first = ""
    elif first:
        return title or capital(first), rest
    if hit := re.search(rf"(?i:\b{what}\b\s*:?\s*(?:(?:of|called|named)\s+)?)([A-Z][\w']*(?:[ -](?:of |the |and )*[A-Z][\w']*)*)", text) or re.search(
            rf"(?i)\b{what}\b\s*:?\s*(?:called|named|of)\s+([a-z][\w' -]{{1,30}}?)(?=\s*(?:[,;:.]|\b(?:that|which|for|based|with|who|only|everybody|everyone|all)\b|$))", text) or re.match(
            rf"(?i)\s*(?:(?:make|add|invent|create|give)\s+(?:me\s+)?)?([a-z][\w' -]{{1,30}}?),\s*an?\s+(?:\w+\s+){{0,2}}{what}\b", text):
        return title or capital(hit[1]), f"{text[:hit.start(1)]} , {text[hit.end(1):]}"
    if not title:
        raise ValueError(f'"{text}": what is its name? Such as "{such}". Nothing was made.')
    return title, text


def rows_of(rules):
    """{name: row} of all skills, by what the toolset calls them. {} where no table says any: words that name none are read all the same"""
    try:
        rules.rows("skills")
    except (ValueError, OSError):
        return {}
    return {name: n for n, row in enumerate(rules.rows("skills")) if row.get("Label") for name in (rules.skill(n).lower(), row["Label"].lower())}


def numbered(scripts, haks):
    """The scripts with the numbers of own skills: the game knows SKILL_HERBALISM by its number only"""
    if not any("SKILL_" in code for code in scripts.values()):
        return scripts
    numbers = {label(name).upper(): n for name, n in spellbook.own_skills(Rules(haks)).items()}
    return {name: re.sub(r"\bSKILL_(\w+)", lambda hit: str(numbers.get(hit[1], hit[0])), code) for name, code in scripts.items()}


def understood(text, title, rules):
    """-> {"key", "said": whether somebody said so, "classes": [rows], "dear": [rows that pay two points], "others": None: they can't learn it, "0": it costs them two points, "1": one, "untrained", "armor", "for": what it is for, "unused": [words]}"""
    out, words = {"key": "", "said": True, "classes": [], "dear": [], "others": None, "untrained": True, "armor": False, "for": ""}, Words(re.sub(r"(?i)\bskill\b", " ", text))
    if hit := re.search(r"(?i)\b(?:(?:it|that|which)\s+)?((?:shows|lets|helps|tells|measures|allows|is about)\s+[^.;,]+)|\bfor\s+((?!everybody|everyone)\w+ing\b[^.;,]*)|\bto\s+((?!be\b)[a-z]+\b[^.;,]*)", text):
        if not re.search(rf"(?i)\b(?:{'|'.join(KEYS)})\b", hit[0]):
            out["for"] = hit[1] or f"is for {hit[2]}" * bool(hit[2]) or f"lets one {hit[3]}"
            words = Words(re.sub(r"(?i)\bskill\b", " ", text.replace(hit[0], " ", 1)))
    if hit := words.take(rf"(?:(?:is |it's )?(?:based|depend(?:s|ing)|relies|goes|works|built|rests?)?\s*(?:up)?(?:on|by|with|from)\s+)?(?:the |one's |his |her )?({'|'.join(KEYS)})(?:[- ]based| modifier| bonus)?"):
        out["key"] = KEYS[hit[1]]
    if words.take(r"(?:only |never |not |can't be used |nobody can use it )*(?:(?:with|after|needs?|requires?|requiring|without) (?:some )?training|untrained|trained only|(?:with|without) (?:at least )?(?:a|one) rank)"):
        out["untrained"] = False
    if words.take(r"(?:no|without) armou?r (?:check )?penalty|armou?r (?:doesn't|does not|never) (?:\w+ ?){1,3}"):
        out["armor"] = False
    elif words.take(r"(?:heavy )?armou?r (?:check )?(?:penalty|hinders?|hurts?|counts against|makes it harder|gets in the way)(?: it)?|(?:(?:is )?hindered|worse|harder) (?:by|in|with) (?:heavy )?armou?r"):
        out["armor"] = True
    classes = {name: n for n, row in enumerate(rules.rows("classes")) if row.get("PlayerClass") == "1" and row.get("Name") for name in {rules.name(n).lower(), many_of(rules.name(n).lower())}}
    one = f"(?:{'|'.join(sorted(map(re.escape, classes), key=len, reverse=True))})"
    some = rf"(?:an? |the )?{one}(?:\s*(?:,|and|or|&|,\s*and|,\s*or)\s*(?:an? |the )?{one})*"
    those = lambda said: [classes[name] for name in re.findall(rf"\b{one}\b", said)]
    never = [n for hit in words.every(rf"(?:but|except(?: for)?|not(?: for)?|never)\s+({some})") for n in those(hit[1])]
    double = r"(?:cross[- ]class|(?:two|double|twice)(?: the)?(?: price| points?| costs?)?)(?: skill)?(?: a rank| per rank)?"
    out["dear"] = [n for pattern in (rf"(?:(?:but|and|it|costs?|at)\s+)*{double}\s+(?:for|to)\s+({some})", rf"(?:(?:but|and|it)\s+)*(?:costs?|with)\s+({some})\s+{double}") for hit in words.every(pattern) for n in those(hit[1])]
    named = list(dict.fromkeys(n for hit in words.every(rf"(?:(?:only|just|for|by|that|which|as)\s+)*({some})(?:\s+(?:can|may|could|to))?(?:\s+(?:only|alone))?") for n in those(hit[1])))
    two = bool(words.take(rf"(?:costs? |pays? |at |for |as )*{double}"))
    others = bool(words.take(r"(?:for )?(?:the )?(?:others?|everybody else|everyone else|the rest|all others?|anybody else|anyone else)(?: classes)?"))
    everybody = bool(words.take(EVERYBODY.replace(r"\b", "")))
    everyone = {n for n in classes.values()}
    out["classes"] = [n for n in named if n not in out["dear"]] if named else sorted(everyone - {*never, *out["dear"]}) if not two else []
    out["others"] = "0" if two or named and (others or everybody) or not named and never and others else None
    if not named and not never and not two:
        out["others"] = "1"  # it is for all
    if never and not named:
        out["never"] = never
    out["nobody"] = not (named or never or everybody or two or others or out["dear"])
    if not out["key"]:
        about = f"{title} {text}".lower()
        out["key"], out["said"] = next((key for words_, key, *_ in LEANS if re.search(rf"\b(?:{words_})", about)), "INT"), False
    out["unused"] = [w for w in re.findall(r"[a-z][\w'+-]*|[+-]?\d\w*", words.text) if w not in IDLE and w not in title.lower().split()]
    return out


def listed(names):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def the_skill(bench, text, title=""):
    """Makes a skill -> (spellbook.Made, a sentence for somebody who can learn it)"""
    rules = Rules(bench.haks)
    title, rest = called(text, title)
    if len(title) > 40:
        raise ValueError(f"{title!r} is too long for the name of a skill: 40 letters at most. Nothing was made.")
    code, table = f"isk_o_{short_code(title, 10)}", bench.tables("skills")
    old = next((n for n, row in enumerate(table.rows) if str(row[table.column("Label")] or "").lower() == label(title).lower()), None)
    there = rows_of(rules).get(title.lower(), old)
    if there is not None and (there < FIRST or str(bench.cells("skills", there).get("Icon") or "").lower() != code):
        whose = "The game" if there < FIRST else "One of the module's haks"
        raise ValueError(f'{whose} has a skill {title} already (row {there} of skills.2da). It can be used as it is: "8 ranks in {title}", "+4 {title}". Give yours another name. Nothing was made.')
    wish, was = understood(rest, title, rules), bench.cells("skills", old) if old is not None else {}
    players = [n for n, row in enumerate(rules.rows("classes")) if row.get("PlayerClass") == "1" and row.get("Name") and row.get("SkillsTable")]
    given = {n: "0" if n in wish["dear"] else "1" if n in wish["classes"] else None if n in wish.get("never", ()) else wish["others"] for n in players}
    who = learned_by(rules, given)
    use = wish["for"] or f"shows how well a character does in {title.lower()}"
    about = (f"Ability: {NAMES[wish['key']]}.\nRequires Training: {'No' if wish['untrained'] else 'Yes'}.\nClasses: {who}.\n\n{title} {use}.\n\n"
             f"Check: 20-sided die + ranks + the {NAMES[wish['key']].lower()} modifier, against the difficulty of what is tried.{' Armor hinders it.' if wish['armor'] else ''}")
    sign, power = next(((sign, power) for words, _, sign, power in LEANS if re.search(rf"\b(?:{words})", f"{title} {text}".lower())), ("spiral", "magic"))
    cells = {"Label": label(title), "Name": bench.text(title, was.get("Name")), "Description": bench.text(about, was.get("Description")), "Icon": code, "Untrained": str(int(wish["untrained"])), "KeyAbility": wish["key"],
             "ArmorCheckPenalty": str(int(wish["armor"])), "AllClassesCanUse": str(int(None not in given.values())), "Constant": f"SKILL_{label(title).upper()}", "HostileSkill": "0", "HideFromLevelUp": "0"}
    row = bench.put("skills", "Label", label(title), {c: v for c, v in cells.items() if c in table.columns}, FIRST)
    bench.files[f"{code}.tga"] = modelbox.tga(spellfx.icon(sign, spellfx.light("#" + spellfx.POWERS[power].color)))
    lines(bench, rules, row, label(title), given)
    bench.scripts.update(SCRIPTS)
    notes = [] if wish["said"] else [f"Nobody said which ability it goes by, so it is {NAMES[wish['key']].lower()}. \"based on ...\" changes it"]
    notes += ["Nobody said who can learn it, so all classes can. \"for druids and rangers\" keeps it to them"] * wish["nobody"]
    said = [f"{'Changed' if old is not None else 'Made'} the skill {title}: row {row} of skills.2da.", about, f'Use it: "8 ranks in {title}" for a person or a feat that needs it; "Skill Bonus > {title}" on an item; the scripts skill_check for a line of a talk and skill_use for a thing that is tried, '
            f'guide("rules") under A skill; {row} is its number in scripts.', *(f"- {note}" for note in notes)]
    said += [f"- Not used: {', '.join(dict.fromkeys(wish['unused']))}. A skill is only a number that something asks for. What it does is done by who asks: a talk, a thing or a feat"] if wish["unused"] else []
    facts = [["Goes by", NAMES[wish["key"]]], ["Learned by", who], ["Untrained", "yes" if wish["untrained"] else "no"], ["Armor hinders it", "yes" if wish["armor"] else "no"]]
    first = next((n for n in wish["classes"] if len(wish["classes"]) < len(players)), 4)
    person = f"a human {rules.name(first).lower()}"
    return spellbook.Made(title, row, bench.files | bench.fx.written(), bench.scripts, [], facts, f"{title} {use}.", "\n".join(said), None, "skill"), person


def learned_by(rules, given):
    """Who can learn it, for one point a rank or for two. given: {class: "1", "0" or None}. The shorter list is the one that names them"""
    those = lambda mark: listed([rules.name(n) for n, one in given.items() if one == mark])
    count = lambda mark: sum(one == mark for one in given.values())
    if not count(None):
        if not count("0") or not count("1"):
            return "All" + ", for two points a rank" * bool(count("0"))
        return f"All, for one point a rank. Two points: {those('0')}" if count("0") <= count("1") else f"All, for two points a rank. One point: {those('1')}"
    return (f"All but {those(None)}" if count(None) < count("1") + count("0") else listed([rules.name(n) for n, one in given.items() if one])) + (f". Two points a rank: {those('0')}" if count("0") else "")


def lines(bench, rules, row, name, given):
    """Writes the line of a skill into the tables of the classes. given: {class: "1", "0" or None}. A table that several classes share, and not all of them the same way, is copied for those who get another line"""
    shared = {}
    for n, mark in given.items():
        shared.setdefault(rules.about(n)["SkillsTable"].lower(), []).append((n, mark))
    for table, those in shared.items():
        usual = min({mark for _, mark in those}, key=lambda mark: -sum(one == mark for _, one in those) * 100 + min(n for n, one in those if one == mark))  # what most of them get, and of those the first
        for mark in dict.fromkeys([usual, *(mark for _, mark in those)]):
            file = table
            if mark != usual:
                first = next(n for n, one in those if one == mark)
                file = f"cls_skill_{short_code(rules.about(first)['Label'], 6)}"
                bench.files[f"{file}.2da"] = bench.tables(table).data()
                classes = bench.change("classes")
                for n, one in those:
                    if one == mark:
                        classes.rows[n][classes.column("SkillsTable")] = file.upper()
            put(bench, file, row, name, mark, bench.files if mark != usual else None)


def put(bench, table, row, name, mark, files=None):
    rows = bench.tables(table) if files is None else hakbox.Table(files[f"{table}.2da"])
    at = rows.column("SkillIndex")
    kept = [one for one in rows.rows if str(one[at]) != str(row)]
    new = [[{"SkillLabel": name, "SkillIndex": str(row), "ClassSkill": mark}.get(c) for c in rows.columns]] if mark is not None else []
    if kept + new == rows.rows:
        return
    rows.rows[:] = kept + new
    if files is None:
        bench.change(table)
    else:
        files[f"{table}.2da"] = rows.data()


# ---- somebody who has ranks in one -------------------------------------------------------------------------------------------
def heard(line, haks):
    """(the line without it, ((row, ranks or 0 for as many as their level allows, name), ...) or None) of "a druid with 8 ranks in Herbalism", "a smith, skilled in Lore". For every skill, also those of the game"""
    if not re.search(r"(?i)\branks?\b|\b(?:skilled|trained|practised|practiced|versed)\s+(?:in|at)\b", line):
        return line, None
    names = rows_of(Rules(haks))
    one = f"(?:{'|'.join(sorted(map(re.escape, names), key=len, reverse=True))})"
    found, begin = {}, r"(?i)\s*,?\s*(?:\b(?:and|with|who has|who is|has|having|is)\s+)*"
    for pattern in (rf"{begin}\b(?P<n>\d+)\s+ranks?\s+(?:in|of)\s+(?P<x>{one})(?!\w)", rf"{begin}\b(?P<x>{one})\s*:?\s+(?P<n>\d+)\s+ranks?\b",
                    rf"{begin}\b(?:well |very |highly )?(?:skilled|trained|practi[sc]ed|versed)\s+(?:in|at)\s+(?P<x>{one})(?!\w)(?P<n>)"):
        while hit := re.search(pattern, line):
            found[names[hit["x"].lower()]] = int(hit["n"] or 0), hit["x"]
            line = line[:hit.start()] + ("" if re.match(r"\s*(?:[,.;]|$)", line[hit.end():]) else " ") + line[hit.end():].lstrip()
            while more := re.match(rf"(?i)(.{{{hit.start()}}})\s*(?:,|and|,\s*and)\s+(?P<n>\d*)\s*(?:ranks?\s+)?(?:in\s+|of\s+)?(?P<x>{one})(?!\w)", line):  # "8 ranks in Herbalism and 4 in Lore"
                found[names[more["x"].lower()]] = int(more["n"] or hit["n"] or 0), more["x"]
                line = more[1] + line[more.end():]
    return line.strip(), tuple((n, ranks, name) for n, (ranks, name) in found.items()) or None


def give(fields, gift, files, haks, title):
    """Puts the ranks into the blueprint. The list there has one entry for each row of skills.2da"""
    if not gift:
        return []
    rules, level = Rules(haks), sum(int(one["ClassLevel"]) for one in fields.get("ClassList", ())) or 1
    ranks = [int(one["Rank"]) for one in fields.get("SkillList", ())]
    ranks += [0] * (len(rules.rows("skills")) - len(ranks))
    for n, many, _ in gift:
        ranks[n] = min(127, many or level + 3)
    fields["SkillList"] = gff.List([gff.Struct(0, Rank=gff.Byte(rank)) for rank in ranks])
    high = [f"{rules.skill(n)} {ranks[n]}" for n, *_ in gift if ranks[n] > level + 3]
    return [f"{title} has {listed([f'{ranks[n]} ranks in {rules.skill(n)}' for n, *_ in gift])}." + (f" A player of level {level} could have {level + 3} at most: {', '.join(high)} is more." if high else "")]


def told(gift):
    return f"will have ranks in {listed([name for *_, name in gift])}" if gift else ""


def check(number, tables, find, own=None):
    """What in the row of a skill points to nothing -> [words]"""
    own, skills, classes, out = own or {}, tables("skills"), tables("classes"), []
    row = dict(zip(skills.columns, skills.rows[number]))
    if not any(f"{str(row['Icon']).lower()}{ending}" in own or find(f"{str(row['Icon']).lower()}{ending}") is not None for ending in (".tga", ".dds")):
        out.append(f"there is no picture {row['Icon']}")
    out += [f"{column}: there is no text {row[column]}" for column in ("Name", "Description") if not palette.text_of(int(row[column] or 0))]
    names = {str(one[classes.column("SkillsTable")]).lower() for one in classes.rows if one[classes.column("SkillsTable")] and str(one[classes.column("PlayerClass")]) == "1"}
    learns = [name for name in sorted(names) if (find(f"{name}.2da") is not None) and any(str(one[tables(name).column("SkillIndex")]) == str(number) for one in tables(name).rows)]
    return out + ["no class has it in its table"] * (not learns)
