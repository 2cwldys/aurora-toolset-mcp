"""Own races from a sentence: "a race of frost dwarves, +2 constitution, -2 charisma, resistant to cold, bluish skin". A race begins as the one of the game that it is most like, which lends it
the body, the voices and the faces: a player's body belongs to one of the game's seven. What is its own are the abilities, the feats, the names and the enemies who hate it."""
import re

from nwn import gff

import hakbox
import palette
import spellbook
from callings import ABILITIES, Words, begins, capital, feat, feats_of_the_game, label, many_of, named, one_of, short_code, table_of
from creatures import born_with
from levels import Rules

LIKE = [("Dwarf", r"dwar(?:f|ves|ven)|duergars?"), ("HalfElf", r"half[- ]?el(?:f|ves|ven)"), ("Elf", r"el(?:f|ves|ven)|drows?|fey|fairy|fairies"), ("Gnome", r"gnomes?|gnomish"), ("Halfling", r"halflings?|small folk|hobbits?|kobolds?|goblins?"),
        ("HalfOrc", r"half[- ]?orcs?|half[- ]?orcish|orcs?|orcish|ogres?|half[- ]?giants?|giants?|trolls?"), ("Human", r"humans?|men|people|folk|tieflings?|aasimars?|genasis?")]
NATURE = {"strong": ("Str", 2), "mighty": ("Str", 2), "nimble": ("Dex", 2), "agile": ("Dex", 2), "quick": ("Dex", 2), "tough": ("Con", 2), "hardy": ("Con", 2), "clever": ("Int", 2), "smart": ("Int", 2), "wise": ("Wis", 2), "charming": ("Cha", 2), "beautiful": ("Cha", 2),
          "weak": ("Str", -2), "clumsy": ("Dex", -2), "frail": ("Con", -2), "fragile": ("Con", -2), "stupid": ("Int", -2), "dull": ("Int", -2), "foolish": ("Wis", -2), "naive": ("Wis", -2), "ugly": ("Cha", -2), "gruff": ("Cha", -2)}
ADJECTIVE = {"Dwarf": ("Dwarven", "dwarf"), "Elf": ("Elven", "elf"), "HalfElf": ("Half-Elven", "half-elf"), "Gnome": ("Gnomish", "gnome"), "Halfling": ("Halfling", "halfling"), "HalfOrc": ("Half-Orcish", "half-orc"), "Human": ("Human", "human")}
SKIN = r"(?:with |have |has |of |their |its )*(?P<tone>[a-z][a-z -]*?(?:ish)?)[ -](?:skin(?:ned)?|colou?red)"


def is_race(text):
    return begins(text, "(?:sub)?race")


def the_race(bench, text, title=""):
    """Makes a race -> (spellbook.Made, a sentence for somebody of it)"""
    first, rest = named(text, "(?:sub)?race")
    title, rules, words, notes = capital(title or first), Rules(bench.haks), Words(rest), []
    if not title:
        raise ValueError("What is the race called? \"A race of frost dwarves, +2 constitution, -2 charisma, resistant to cold\". Nothing was made.")
    title = one_of(title)
    if len(title) > 32:
        raise ValueError(f"{title!r} is too long for the name of a race: 32 letters at most. Nothing was made.")
    races = bench.change("racialtypes")
    names = {(palette.text_of(int(row[races.column("Name")])) if str(row[races.column("Name")] or "").isdigit() else str(row[0] or "")).lower(): n for n, row in enumerate(races.rows) if row[0]}
    there = names.get(title.lower())
    if there is not None and there < 30:
        raise ValueError(f"The game has the race {title} already (row {there}). Give yours another name. Nothing was made.")
    words.take(r"(?:an? )?(?:new |own |playable )*(?:sub)?race(?: of| called| that| which)?")
    like = words.take(rf"(?:like|similar to|related to|based on|looks? like|body of|bodies of) (?:the |an? )?({'|'.join(p for _, p in LIKE)})")
    where = (like[1] if like else f"{title} {words.text}").lower()
    kind = next((name for name, pattern in LIKE if re.search(rf"\b(?:{pattern})\b", where) and (like or re.search(rf"\b(?:{pattern})\b", title.lower()))), None) or next((name for name, pattern in LIKE if re.search(rf"\b(?:{pattern})\b", where)), None)
    if not kind:
        kind = "Human"
        notes.append("Nobody said which race of the game it looks like, so it has the bodies of humans")
    donor = next(n for n, row in enumerate(rules.rows("racialtypes")) if row.get("Label") == kind)
    base, old, fresh = bench.cells("racialtypes", donor), bench.cells("racialtypes", there) if there is not None else {}, there is None
    # abilities
    gains = {}
    for hit in words.every(rf"([+-]\s?\d+) (?:to |in |on )?({'|'.join(ABILITIES)})|({'|'.join(ABILITIES)}) ([+-]\s?\d+)"):
        gains[ABILITIES[hit[2] or hit[3]]] = int((hit[1] or hit[4]).replace(" ", ""))
    for word, (ability, by) in NATURE.items():
        if ability not in gains and words.take(rf"(?:very )?{word}"):
            gains[ability] = by
    if any(abs(by) > 12 for by in gains.values()):
        raise ValueError("The abilities of a race go from -12 to +12. Nothing was made.")
    tone = words.take(SKIN)
    skin = tone["tone"].strip() if tone else ""
    # its favored class, points and feats
    favored, number = base["Favored"], {row["Label"].replace("_", " "): n for n, row in enumerate(rules.rows("classes")) if row.get("PlayerClass") == "1" and row.get("Label")}
    everybody = {**{n.lower(): v for n, v in number.items()}, **{rules.name(v).lower(): v for v in number.values()}}
    if hit := words.take(rf"(?:favou?red class(?: is|:)?|favou?rs?|(?:are |is )?(?:mostly|usually|often|born)) (?:the |an? )?({'|'.join(sorted(map(re.escape, everybody), key=len, reverse=True))}|any(?: class)?)s?"):
        favored = None if hit[1].startswith("any") else str(everybody[hit[1]])
    extra = {}
    if hit := words.take(r"(?:(\d+|an?|one|two) )?(?:extra|additional|bonus) feats?(?: at (?:the )?(?:first|level 1|1st)(?: level)?)?"):
        extra["ExtraFeatsAtFirstLevel"] = str({"a": 1, "an": 1, "one": 1, "two": 2, None: 1}.get(hit[1]) or int(hit[1]))
    if hit := words.take(r"(?:(\d+|an?|one|two) )?(?:extra|additional|bonus|more) skill ?points?(?: (?:per|each|every|a) level)?"):
        extra["ExtraSkillPointsPerLevel"] = str({"a": 1, "an": 1, "one": 1, "two": 2, None: 1}.get(hit[1]) or int(hit[1]))
    bare = bool(words.take(rf"without (?:the )?(?:feats|gifts|powers) of (?:the )?(?:{'|'.join(p for _, p in LIKE)})|nothing (?:else )?of (?:the )?(?:{'|'.join(p for _, p in LIKE)})"))
    feats, worth = feats_of_the_game(words, bench.haks), 0.0
    powers = []
    for part in re.split(r"[,;.]| and (?=(?:can|once|twice|\d+ times|immune|always)\b)", words.text):
        inside = re.sub(r"^\s*(?:(?:and|who|that|which|they|are|is|have|has|with|can|it|but|also)\s+)+", "", part).strip()
        if not re.search(r"[a-z]{3,}", inside):
            continue
        spell = spellbook.understood(inside, haks=bench.haks, creatures=bench.creatures)
        if not (spell.does or spell.heal or spell.damage and not getattr(spell, "guess", False) or spell.cures or spell.teleports):
            notes += [f"Not used: {inside}. Say it another way if it matters"] if [w for w in re.findall(r"[a-z]{4,}", inside) if w not in spellbook.IDLE] and not re.fullmatch(rf"(?:{'|'.join(p for _, p in LIKE)}|\s)+", inside) else []
            continue
        power, _ = feat(bench, f"{title} {spellbook.titled(spell).split()[-1]}" if len(title) < 20 else "", inside, 1, None)
        powers.append(power)
        worth += power.worth
    given = [] if bare else [int(row[1]) for row in bench.tables(base["FeatsTable"].lower()).rows if str(row[1] or "").isdigit()]
    mine = list(dict.fromkeys([*given, *(n for n, _ in feats), *(p.row for p in powers)]))
    code = short_code(title, 6)
    table = f"race_feat_{code}"
    while fresh and bench.find(f"{table}.2da"):
        table = f"{table[:15]}{next(n for n in '23456789' if not bench.find(f'{table[:15]}{n}.2da'))}"
    if old:
        table = str(old["FeatsTable"]).lower()
    all_feats = bench.tables("feat")
    bench.files[f"{table}.2da"] = table_of(["FeatLabel", "FeatIndex"], [[all_feats.rows[n][0], str(n)] for n in mine])
    row = there if there is not None else hakbox.new_row(races)
    # those who hate it: rangers and the like can choose it as an enemy
    enemy, like_it = bench.cells("feat", int(base["FavoredEnemyFeat"])), str(base["FavoredEnemyFeat"])
    plural = many_of(title)
    was = bench.cells("feat", int(old["FavoredEnemyFeat"])) if str(old.get("FavoredEnemyFeat") or "").isdigit() else {}
    hated = bench.put("feat", "LABEL", f"FavEn_{label(title)}", enemy | {"LABEL": f"FavEn_{label(title)}", "FEAT": bench.text(f"Favored Enemy: {plural}", was.get("FEAT")), "Constant": f"FEAT_FAVORED_ENEMY_{label(title).upper()}"}, 1116)
    for name in dict.fromkeys(str(r["FeatsTable"]).lower() for r in rules.rows("classes") if r.get("PlayerClass") == "1" and r.get("FeatsTable")):
        rows = bench.tables(name)
        at = rows.column("FeatIndex")
        if (model := next((r for r in rows.rows if r[at] == like_it), None)) and not any(r[at] == str(hated) for r in rows.rows):
            rows = bench.change(name)
            rows.rows.append([f"FE_{label(title)}"[:32] if c == "FeatLabel" else str(hated) if c == "FeatIndex" else v for c, v in zip(rows.columns, model)])
    adjust = {f"{ability}Adjust": str(gains.get(ability, 0)) if gains else base[f"{ability}Adjust"] for ability in ABILITIES.values()}
    say = {short: int(adjust[f"{short}Adjust"] or 0) for short in ABILITIES.values()}
    word, being = ADJECTIVE[kind]
    kin = {"Dwarf": r"dwarf", "Elf": r"elf"}.get(kind)
    adjective = re.sub(rf"(?i)\b{kin}$", word, title) if kin else title
    traits = [rules.feat(n) if n < len(rules.rows("feat")) and rules.rows("feat")[n].get("FEAT") else "" for n in given + [n for n, _ in feats]] + [p.title for p in powers]
    about = "\n".join([f"{plural} are kin of the {many_of(ADJECTIVE[kind][1])}, but a people of their own." + (f" They have {skin} skin." if skin else ""), "", "Racial Traits:",
                       "- Ability Adjustments: " + (", ".join(f"{by:+d} {next(k for k, v in ABILITIES.items() if v == a).title()}" for a, by in say.items() if by) or "none"),
                       f"- Favored Class: {rules.name(int(favored)) if favored is not None else 'Any'}", *(f"- {trait}" for trait in dict.fromkeys(filter(None, traits))),
                       *([f"- {extra['ExtraFeatsAtFirstLevel']} additional feat at first level"] if "ExtraFeatsAtFirstLevel" in extra else []), *([f"- {extra['ExtraSkillPointsPerLevel']} additional skill points at each level"] if "ExtraSkillPointsPerLevel" in extra else [])])
    cells = base | adjust | extra | {"Label": label(title), "Abrev": title[:2], "Name": bench.text(title, old.get("Name")), "ConverName": bench.text(adjective, old.get("ConverName")), "ConverNameLower": bench.text(adjective.lower(), old.get("ConverNameLower")),
                                     "NamePlural": bench.text(plural, old.get("NamePlural")), "Description": bench.text(about, old.get("Description")), "Favored": favored, "FeatsTable": table.upper(),
                                     "Biography": bench.text(f"{plural} rarely tell strangers where they come from.", old.get("Biography")), "PlayerRace": "1", "Constant": f"RACIAL_TYPE_{label(title).upper()}", "FavoredEnemyFeat": str(hated)}
    races.rows[row] = [cells.get(c) for c in races.columns]
    faces(bench, donor, row)
    total, ours = sum(say.values()), sum(int(base[f"{a}Adjust"] or 0) for a in ABILITIES.values())
    worth += len(feats) * 0.7 + max(0, total - ours) * 0.8 + int(extra.get("ExtraFeatsAtFirstLevel", 0)) + int(extra.get("ExtraSkillPointsPerLevel", 0))
    notes.append(f"Compared with the game's {many_of(ADJECTIVE[kind][1])}: abilities {total:+d} in sum (theirs {ours:+d}), {len(feats) + len(powers)} gifts more. "
                 + ("STRONGER than any race of the game: take something away, or start it a level lower" if worth > 3 else "a little stronger" if worth > 1 else "about as strong"))
    if skin:
        notes.append(f"Players choose the color of their skin themselves; \"a {title.lower()} smith\" of make_person gets {skin} skin")
    said = [f"{'Made' if fresh else 'Changed'} the race {title}: row {row} of racialtypes.2da, with the bodies of {many_of(ADJECTIVE[kind][1])}. Players find it when they make a character.", about, *(f"  {p.title}: {p.says}" for p in powers), *(f"- {note}" for note in notes)]
    facts = [["Abilities", ", ".join(f"{a} {by:+d}" for a, by in say.items() if by) or "none"], ["Body", ADJECTIVE[kind][1]], ["Favored class", rules.name(int(favored)) if favored is not None else "any"], ["Gifts", str(len(mine))]]
    look = f"{'an' if kind == 'Elf' else 'a'} {ADJECTIVE[kind][1]}" + (f" with {skin} skin" if skin else "")
    return spellbook.Made(title, row, bench.files | bench.fx.written(), bench.scripts, [], facts, about, "\n".join(said), None, "race"), look


def faces(bench, donor, row, most=8):
    """The faces that a player can choose from are listed by race: some of the donor's stand there for this one, too"""
    table = bench.tables("portraits")
    race, sex, name = (table.column(c) for c in ("Race", "Sex", "BaseResRef"))
    if any(r[race] == str(row) for r in table.rows):
        return
    some = [r for gender in ("0", "1") for r in [r for r in table.rows if r[race] == str(donor) and r[sex] == gender and r[name]][:most]]
    table = bench.change("portraits")
    for one in some:
        n = hakbox.new_row(table)
        table.rows[n] = [str(row) if k == race else v for k, v in enumerate(one)]


def own_races(haks=()):
    """{name in small letters: (row, the race of the game whose body it has, its skin)} of races that aren't the game's"""
    rules, out = Rules(haks), {}
    for n, row in enumerate(rules.rows("racialtypes")):
        if n >= 30 and row.get("PlayerRace") == "1" and str(row.get("Name")).isdigit():
            about = palette.text_of(int(row["Description"] or 0))
            tone = re.search(r"They have ([\w -]+) skin\.", about)
            body = next((label_ for label_, _ in LIKE if any(r.get("Label") == label_ and r.get("Appearance") == row.get("Appearance") for r in rules.rows("racialtypes")[:7])), "Human")
            out[palette.text_of(int(row["Name"])).lower()] = n, ADJECTIVE[body][1], tone[1] if tone else ""
    return out


def meant_in(line, haks=()):
    """"a frost dwarf smith" -> ("a dwarf smith, with bluish skin", the row of the race) or (line, None)"""
    for name, (row, body, skin) in sorted(own_races(haks).items(), key=lambda one: -len(one[0])):
        if name and (hit := re.search(rf"(?i)(?<!\w){re.escape(name)}(?!\w)", line)):
            return line[:hit.start()] + body + line[hit.end():] + (f", {skin} skin" if skin and "skin" not in line.lower() else ""), row
    return line, None


def born(fields, row, haks=()):
    """Makes somebody one of this race, who has the body of another one: its feats come, those of the race before go"""
    rules = Rules(haks)
    old, new = born_with(int(fields.get("Race", 6)), rules), born_with(row, rules)
    known = [int(f["Feat"]) for f in fields.get("FeatList", [])]
    known = [f for f in known if f not in old or f in new] + [f for f in new if f not in known]
    fields |= {"Race": gff.Byte(row), "FeatList": gff.List([gff.Struct(1, Feat=gff.Word(f)) for f in known])}


def check(number, tables, find, own=None):
    """What in the row of a race points to nothing -> [words]"""
    row, out = dict(zip(tables("racialtypes").columns, tables("racialtypes").rows[number])), []
    feats = find(f"{str(row.get('FeatsTable')).lower()}.2da")
    if not feats:
        out.append(f"FeatsTable: there is no {row.get('FeatsTable')}.2da")
    else:
        all_ = tables("feat").rows
        out += [f"its table of feats names row {r[1]}, which feat.2da doesn't have" for r in hakbox.Table(feats).rows if str(r[1] or "").isdigit() and int(r[1]) >= len(all_)]
    out += [f"{column}: there is no text {row[column]}" for column in ("Name", "NamePlural", "ConverName", "Description") if not palette.text_of(int(row.get(column) or 0))]
    return out
