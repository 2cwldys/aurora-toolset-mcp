"""Own races from a sentence: "a race of frost dwarves, +2 constitution, -2 charisma, resistant to cold, bluish skin". A race begins as the one of the game that it is most like, which lends it
the body, the voices and the faces: a player's body belongs to one of the game's seven. What is its own are the abilities, the feats, the names and the enemies who hate it."""
import re

from nwn import gff

import hakbox
import palette
import rulebench
import shelf
import spellbook
from callings import ABILITIES, TIMES, Words, begins, capital, feat, feats_of_the_game, game_spell, gifts_in, how_it_went, many_of, name_for, named, one_of, stature, strip_uses
from creatures import born_with
from levels import Rules
from rulebench import label, short_code, table_of
from ruleparts import ADJECTIVE, LIKE, NATURE, SIZES

SKIN = r"(?:with |have |has |of |their |its )*(?P<tone>[a-z][a-z -]*?(?:ish)?)[ -](?:skin(?:ned)?|colou?red)"
GROWS = r"(?:with |have |has |and |of |their |its )*(?P<what>(?:(?!(?:with|have|has|and|no) )[a-z][a-z'-]* ){0,6}(?:horns?|antlers|tails?|wings|beards?|braids?|mane|hair))(?= *(?:[,;.]|and |with |$))"  # what a people is known by


def is_race(text):
    return begins(text, "(?:sub)?race")


def the_race(bench, text, title=""):
    """Makes a race -> (spellbook.Made, a sentence for somebody of it)"""
    first, rest = named(text, "(?:sub)?race")
    title, rules, notes, own_shape = capital(title or first), Rules(bench.haks), [], None
    for one in shelf.SHAPES:  # a library may know a body of its own for them
        rest, own_shape = one.heard(title, rest)
        if own_shape:
            break
    words = Words(rest)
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
    if own_shape and not like:
        kind = "Human"
    elif not kind:
        kind = "Human"
        notes.append("Nobody said which race of the game it looks like, so it has the bodies of humans")
    donor = next(n for n, row in enumerate(rules.rows("racialtypes")) if row.get("Label") == kind)
    base, old, fresh = bench.cells("racialtypes", donor), bench.cells("racialtypes", there) if there is not None else {}, there is None
    if own_shape:  # such a body has the bones of a human
        base["Appearance"] = "6"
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
    grown_on = [] if own_shape else [hit["what"].strip() for hit in words.every(GROWS)]  # a body of its own has them already
    known_by = one_line(grown_on)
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
    if hit := words.take(r"(?:(?:first|starting) )?age(?:d)?(?: of| from)? (\d+)|(?:grown[- ]up|adult) (?:at|with) (\d+)(?: years)?"):
        extra["AGE"] = hit[1] or hit[2]
    if hit := words.take(r"(\d+) (?:ability )?points? (?:to buy|for|to spend on) (?:the )?abilities"):
        extra["AbilitiesPointBuyNumber"] = hit[1]
    if hit := words.take(r"a feat every (\d+|two|three|four|five)(?:nd|rd|th)? levels?"):
        extra["NormalFeatEveryNthLevel"] = str(TIMES.get(hit[1]) or int(hit[1]))
    size = words.take(r"(?:(?:of )?(tiny|small|medium|large|huge) (?:size|stature|bodies)|size:? (tiny|small|medium|large|huge))|(?:are |is )?(small|large)(?= *[,;.])")
    size = next((g for g in size.groups() if g), "") if size else ""
    grown = words.take(r"(\d+)\s?% (taller|larger|bigger|smaller|shorter)(?: than \w+)?")
    feats, worth = feats_of_the_game(words, bench.haks), 0.0
    powers = []
    said, left = gifts_in(words.text, bench.haks, bench.creatures, bench)
    for part in left.split(","):
        inside = part.strip()
        if [w for w in re.findall(r"[a-z]{4,}", inside) if w not in spellbook.IDLE] and not re.fullmatch(rf"(?:{'|'.join(p for _, p in LIKE)}|and|\s)+", inside):
            notes.append(f"Not used: {inside}. Say it another way if it matters")
    for inside in said:
        spell = spellbook.understood(inside, haks=bench.haks, creatures=bench.creatures)
        theirs = game_spell(strip_uses(inside), bench)
        name = name_for(spell, title, [p.title for p in powers]) if theirs is None else f"{title} {palette.text_of(int(bench.cells('spells', theirs)['Name'])).strip()}"
        power, _ = feat(bench, name, inside, 1, None)
        powers.append(power)
        worth += power.worth
    if grown:
        factor = max(0.3, min(3.0, 1 + int(grown[1]) / 100 * (1 if grown[2] in ("taller", "larger", "bigger") else -1)))
        powers.append(stature(bench, title, factor))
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
    plural = title if re.search(r"(?i)(?:folk|kin|men|people)$", title) else many_of(title)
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
    about = "\n".join([(f"{plural} are a people of their own, {own_shape.shown}." if own_shape else f"{plural} are kin of the {many_of(ADJECTIVE[kind][1])}, but a people of their own.") + (f" They have {skin} skin." if skin else "") + (f" They are known by {known_by}." if grown_on else ""), "", "Racial Traits:",
                       "- Ability Adjustments: " + (", ".join(f"{by:+d} {next(k for k, v in ABILITIES.items() if v == a).title()}" for a, by in say.items() if by) or "none"),
                       f"- Favored Class: {rules.name(int(favored)) if favored is not None else 'Any'}", *(f"- {trait}" for trait in dict.fromkeys(filter(None, traits))),
                       *([f"- {extra['ExtraFeatsAtFirstLevel']} additional feat at first level"] if "ExtraFeatsAtFirstLevel" in extra else []), *([f"- {extra['ExtraSkillPointsPerLevel']} additional skill points at each level"] if "ExtraSkillPointsPerLevel" in extra else [])])
    cells = base | adjust | extra | {"Label": label(title), "Abrev": title[:2], "Name": bench.text(title, old.get("Name")), "ConverName": bench.text(adjective, old.get("ConverName")), "ConverNameLower": bench.text(adjective.lower(), old.get("ConverNameLower")),
                                     "NamePlural": bench.text(plural, old.get("NamePlural")), "Description": bench.text(about, old.get("Description")), "Favored": favored, "FeatsTable": table.upper(),
                                     "Biography": bench.text(f"{plural} rarely tell strangers where they come from.", old.get("Biography")), "PlayerRace": "1", "Constant": f"RACIAL_TYPE_{label(title).upper()}", "FavoredEnemyFeat": str(hated)}
    kept = str(old.get("Appearance") or "")
    own_body = kept.isdigit() and int(kept) > 6 and (letter := str(bench.cells("appearance", int(kept)).get("RACE") or "")) not in GAME_BODIES
    shape = bench.cells("appearance", int(base["Appearance"]))
    if kept.isdigit() and int(kept) > 6:  # it has a look already, and what was done to that since then stays, unless it is like another race now
        cells["Appearance"] = kept
        if not own_body:
            same = bench.cells("appearance", int(kept)).get("RACE") == shape["RACE"]
            cells["Appearance"] = str(look_changed(bench, cells, {} if same else shape, SIZECATEGORY=shape["SIZECATEGORY"]))
    if size:  # it stands with the look: so it gets a look of its own, that is as the donor's in all else
        cells["Appearance"] = str(look_changed(bench, cells, SIZECATEGORY=str(SIZES[size])))
        notes.append(f"Its size is {size}: that counts for armor class, attack, hiding and which weapons it can hold" + ("" if grown else ". It is drawn as large as before; \"30% larger\" changes that"))
    if way := how_it_went(powers):
        notes.append(way)
    races.rows[row] = [cells.get(c) for c in races.columns]
    faces(bench, donor, row)
    for one in shelf.SHAPES if own_shape or not fresh else ():
        notes += one.made(own_shape, title, row, bench)
    if own_shape:
        rulebench.shaped(bench)
    total, ours = sum(say.values()), sum(int(base[f"{a}Adjust"] or 0) for a in ABILITIES.values())
    worth += len(feats) * 0.7 + max(0, total - ours) * 0.8 + int(extra.get("ExtraFeatsAtFirstLevel", 0)) + int(extra.get("ExtraSkillPointsPerLevel", 0))
    notes.append(f"Compared with the game's {many_of(ADJECTIVE[kind][1])}: abilities {total:+d} in sum (theirs {ours:+d}), {len(feats) + len(powers)} gifts more. "
                 + ("STRONGER than any race of the game: take something away, or start it a level lower" if worth > 3 else "a little stronger" if worth > 1 else "about as strong"))
    if skin:
        notes.append(f"Players choose the color of their skin themselves; \"a {title.lower()} smith\" of make_person gets {skin} skin")
    if grown_on:
        notes.append(f"\"a {title.lower()} smith\" of make_person has {known_by}, too. A player chooses head and hair, and gets tail and wings only from a script: SetCreatureTailType, SetCreatureWingType")
    bodies = own_shape.title if own_shape else f"a body of its own (models with the letter {letter})" if own_body else f"the bodies of {many_of(ADJECTIVE[kind][1])}"
    said = [f"{'Made' if fresh else 'Changed'} the race {title}: row {row} of racialtypes.2da, with {bodies}. Players find it when they make a character.", about, *(f"  {p.title}: {p.says}" for p in powers), *(f"- {note}" for note in notes)]
    facts = [["Abilities", ", ".join(f"{a} {by:+d}" for a, by in say.items() if by) or "none"], ["Body", own_shape.title.removeprefix("the body of ") if own_shape else ADJECTIVE[kind][1]], ["Favored class", rules.name(int(favored)) if favored is not None else "any"], ["Gifts", str(len(mine))]]
    look = f"{'an' if kind == 'Elf' else 'a'} {ADJECTIVE[kind][1]}" + (f" with {skin} skin" if skin else "") + (f", {known_by}" if grown_on else "") + (f", {own_shape.shown}, undressed" if own_shape else "")  # its body is what is new
    return spellbook.Made(title, row, bench.files | bench.fx.written(), bench.scripts, [], facts, about, "\n".join(said), None, "race"), look


def one_line(some):
    """["horns", "a tail"] -> "horns and a tail" """
    return ", ".join(some[:-1]) + " and " * (len(some) > 1) + some[-1] if some else ""


def look_changed(bench, race, more=None, **changes):
    """Changes the look of an own race, and nothing else of it: its row in appearance.2da, which it gets now if it still stands on one of the game's -> its number.
    race: the cells of its row in racialtypes.2da, whose Appearance the caller writes. RACE is the letter of its body's models"""
    n, name = int(race["Appearance"]), race["Label"]
    before = bench.cells("appearance", n)
    cells = before | (more or {}) | {"LABEL": name, "STRING_REF": race["Name"]} | changes
    if before["LABEL"] != name:
        return bench.put("appearance", "LABEL", name, cells)
    table = bench.change("appearance")
    table.rows[n] = [cells.get(c) for c in table.columns]
    return n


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


GAME_BODIES = ("", "A", "D", "E", "G", "H", "O")


def body_of(rules, race):
    """Which bodies a race has: the letter of its models. Humans and half-elves share them"""
    number = str(race.get("Appearance") or "")
    return rules.rows("appearance")[int(number)].get("RACE") if number.isdigit() and int(number) < len(rules.rows("appearance")) else None


def own_races(haks=()):
    """{name in small letters: (row, the race of the game whose body it has, its skin, what else it is known by)} of races that aren't the game's"""
    rules, out = Rules(haks), {}
    try:
        races = rules.rows("racialtypes")
    except ValueError:  # no table, so no race of anybody's own
        return out
    for n, row in enumerate(races):
        if n >= 30 and row.get("PlayerRace") == "1" and str(row.get("Name")).isdigit():
            about = palette.text_of(int(row["Description"] or 0))
            tone, more = re.search(r"They have ([\w -]+) skin\.", about), re.search(r"They are known by ([\w ,'-]+)\.", about)
            like = [r for r in rules.rows("racialtypes")[:7] if r.get("Label") in ADJECTIVE and body_of(rules, r) == body_of(rules, row)]
            body = next((r["Label"] for r in like if r.get("Appearance") == row.get("Appearance")), "Human" if not like or any(r["Label"] == "Human" for r in like) else like[0]["Label"])
            out[palette.text_of(int(row["Name"])).lower()] = n, ADJECTIVE[body][1], tone[1] if tone else "", more[1] if more else ""
    return out


def known_in(line, haks=()):
    """"a emberkin smith" -> "a emberkin smith, black ram horns, a forked tail": what grows on everybody of that people, unless the line says something else of it"""
    for name, (*_, more) in sorted(own_races(haks).items(), key=lambda one: -len(one[0])):
        if name and re.search(rf"(?i)(?<!\w){re.escape(name)}(?!\w)", line):
            return line + "".join(f", {one}" for one in re.split(r", | and ", more) if one and not re.search(rf"\b{one.split()[-1].rstrip('s')}s?\b", line.lower()))
    return line


def meant_in(line, haks=()):
    """"a frost dwarf smith" -> ("a dwarf smith, with bluish skin", the row of the race) or (line, None)"""
    for name, (row, body, skin, _) in sorted(own_races(haks).items(), key=lambda one: -len(one[0])):
        if name and (hit := re.search(rf"(?i)(?<!\w){re.escape(name)}(?!\w)", line)):
            return line[:hit.start()] + body + line[hit.end():] + (f", {skin} skin" if skin and "skin" not in line.lower() else ""), row
    return line, None


def born(fields, row, haks=()):
    """Makes somebody one of this race, who has the body of another one: its feats come, those of the race before go"""
    rules = Rules(haks)
    old, new = born_with(int(fields.get("Race", 6)), rules), born_with(row, rules)
    known = [int(f["Feat"]) for f in fields.get("FeatList", [])]
    known = [f for f in known if f not in old or f in new] + [f for f in new if f not in known]
    look = str(rules.rows("racialtypes")[row].get("Appearance"))
    if look.isdigit() and int(look) > 6:
        fields["Appearance_Type"] = gff.Word(int(look))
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
