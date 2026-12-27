"""The user's own races, classes, feats and skills for the list on the preview page, and the tables of the haks that were made here: what is in them that the game doesn't have, to read"""
import re

import hakbox
import palette
import tilebook
from hakbox import Table
from reading import NPC, part
from scenes import table_in
from switcher import Kind, Row

ABILITIES = {"Str": "strength", "Dex": "dexterity", "Con": "constitution", "Int": "intelligence", "Wis": "wisdom", "Cha": "charisma"}
MOST, LONG = 60, 500  # rows of a table on one page, and characters of one


def own_rows(find, table, label="Label"):
    """[(number, {COLUMN: cell})] of a table that the game doesn't have like that. A row with another label is another thing"""
    data = find(f"{table}.2da")
    if not data or data == (games := tilebook.base()).get(f"{table}.2da"):
        return []
    ours, before = table_in(data), table_in(games[f"{table}.2da"]) if f"{table}.2da" in games else None
    at = ours.column(label)
    known = [row[before.column(label)] for row in before.rows] if before else []
    return [(n, {name.upper(): cell for name, cell in zip(ours.columns, row)}) for n, row in enumerate(ours.rows) if row[at] and (n >= len(known) or known[n] != row[at])]


def said_by(cells, column):
    """What the game writes for this cell, a number of a text"""
    number = str(cells.get(column) or "")
    return number.isdigit() and palette.text_of(int(number)).strip() or ""


def title_of(cells, column="NAME", label="LABEL"):
    return said_by(cells, column) or str(cells[label]).replace("_", " ")


def table_of(find, name):
    """The rows of a table that another one names, as {COLUMN: cell}"""
    data = find(f"{str(name or '').lower()}.2da")
    return [dict(zip(map(str.upper, table.columns), row)) for table in [table_in(data)] for row in table.rows] if data else []


def feats_in(find, name):
    """[(number, its name, the level that gives it or 0)] of the feats that a race or class has by itself"""
    feats, out = table_of(find, "feat"), []
    for row in table_of(find, name):
        number, level = str(row.get("FEATINDEX") or ""), str(row.get("GRANTEDONLEVEL") or "0")
        if number.isdigit() and int(number) < len(feats) and feats[int(number)].get("LABEL") and level != "-1" and str(row.get("LIST") or "3") == "3":
            out.append((int(number), title_of(feats[int(number)], "FEAT"), int(level) if level.isdigit() else 0))
    return out


def gains(cells):
    return ", ".join(f"{int(by):+d} {ability}" for short, ability in ABILITIES.items() if re.fullmatch(r"[+-]?\d+", by := str(cells.get(f"{short.upper()}ADJUST") or "0")) and int(by))


def listed(table, label, said, more=lambda find, cells: b""):
    """-> rows of a Kind. more: what else its page is made of"""
    def rows(files, haks, find):
        return [Row(str(n), title_of(cells, "FEAT" if table == "feat" else "NAME"), said(cells), (repr(sorted(cells.items(), key=str)), said_by(cells, "DESCRIPTION"), more(find, cells))) for n, cells in own_rows(find, table, label)]
    return rows


def page(table, label, facts):
    """-> text of a Kind: what players read of it, and then what the table says"""
    def text(on, code, title):
        cells = dict(own_rows(on.pictures.find, table, label))[int(code)]
        story = said_by(cells, "DESCRIPTION")
        return [*([part(story, "What players read", NPC)] if story else []), *facts(on.pictures.find, cells), part(f"Row {code} of {table}.2da")]
    return text


def race_facts(find, cells):
    favored = str(cells.get("FAVORED") or "")
    classes = table_of(find, "classes")
    return [part(f"{gains(cells) or 'No ability is other than with humans'}. Favored class: {title_of(classes[int(favored)]) if favored.isdigit() and int(favored) < len(classes) else 'any'}."),
            part("Feats of all of them", marks=[(name, f"feat:{n}") for n, name, _ in feats_in(find, cells.get("FEATSTABLE"))] or [("none", "")])]


def class_facts(find, cells):
    feats = {}
    for n, name, level in feats_in(find, cells.get("FEATSTABLE")):
        feats.setdefault(level, []).append((name, f"feat:{n}"))
    return [part(f"{class_said(cells)[:1].upper()}{class_said(cells)[1:]}."), *(part(f"Level {level}", marks=marks) for level, marks in sorted(feats.items()))]


def class_said(cells):
    return f"{'d' + str(cells['HITDIE']) + ' for hit points' if cells.get('HITDIE') else 'nothing for hit points'}, {cells.get('SKILLPOINTBASE') or 0} skill points"


def feat_facts(find, cells):
    feats = table_of(find, "feat")
    name = lambda number: title_of(feats[int(number)], "FEAT") if int(number) < len(feats) and feats[int(number)].get("LABEL") else f"feat {number}"
    marks = [(f"needs {name(n)}", f"feat:{n}") for column in ("PREREQFEAT1", "PREREQFEAT2") if str(n := cells.get(column) or "").isdigit()]
    marks += [("does what a spell does", f"spell:{cells['SPELLID']}")] if cells.get("SPELLID") else []
    return [part(feat_said(cells) + ".", marks=marks)]


def feat_said(cells):
    uses, least = str(cells.get("USESPERDAY") or ""), [f"{ability} {cells[column]}" for short, ability in ABILITIES.items() if cells.get(column := f"MIN{short.upper()}")]
    how = "At will" if uses == "-1" else f"{uses} times a day" if uses.isdigit() and int(uses) > 1 else "Once a day" if uses == "1" else "Works by itself" if not cells.get("SPELLID") else "Used by hand"
    return how + (f", needs {', '.join(least)}" if least else "")


def skill_said(cells):
    how = f"Skill, by {ABILITIES.get(str(cells.get('KEYABILITY') or '').title(), 'nothing')}" + ("" if cells.get("UNTRAINED") == "1" else ", only with training")
    return how + (", hindered by armor" if cells.get("ARMORCHECKPENALTY") == "1" else "")


def skill_facts(find, cells):
    """Who can learn it, which stands in the tables of the classes and not in its own row"""
    own, two, number = [], [], table_of(find, "skills").index(cells)
    for row in table_of(find, "classes"):
        mark = next((one.get("CLASSSKILL") for one in table_of(find, row.get("SKILLSTABLE")) if str(one.get("SKILLINDEX")) == str(number)), None) if row.get("PLAYERCLASS") == "1" and row.get("LABEL") else None
        if mark is not None:
            (own if mark == "1" else two).append((title_of(row), ""))
    return [part(skill_said(cells) + "."), *([part("One point a rank", marks=own)] if own else []), *([part("Two points a rank", marks=two)] if two else [])]


# ---- whole tables ----
def tables(files, haks, find):
    """Those in haks that were made here and are other than the game's. A hak of somebody else has hundreds, and nobody here made them"""
    names, games = set(), tilebook.base()
    for hak in haks:
        try:
            if (path := hakbox.hak_path(hak)).is_file() and hakbox.ours(path):
                names |= {name.lower() for name in hakbox.files_of(path) if name.lower().endswith(".2da")}
        except (ValueError, OSError):  # one that is missing: the others count
            continue
    out = []
    for name in sorted(names):
        data = find(name)
        if data and data != (old := games.get(name)):
            out.append(Row(name, name[:-4], hakbox.compare(table_in(data), table_in(old)).capitalize() if old else f"A new table with {len(table_in(data).rows)} rows", data))
    return out


def table_page(on, code, title):
    ours, games = table_in(on.pictures.find(code)), tilebook.base()
    old = table_in(games[code]) if code in games else Table(b"2DA V2.0\n\nX\n")
    theirs = {name: n for n, name in enumerate(old.columns)}
    out = []
    for n, row in enumerate(ours.rows):
        before = old.rows[n] if n < len(old.rows) else None
        if other := [f"{name}: {cell}" for name, cell in zip(ours.columns, row) if (cell != before[theirs[name]] if before is not None and name in theirs else cell is not None)]:
            text = ", ".join(other)
            out.append(part(text[:LONG] + "..." * (len(text) > LONG), f"Row {n}" + (", changed" if before is not None and not hakbox.unused(before) else "")))
    more = [part(f"... and {len(out) - MOST} more rows")] if len(out) > MOST else []
    return [part(f"Columns: {', '.join(ours.columns)}")] + (out[:MOST] or [part("No row is another")]) + more


feats_of = lambda find, cells: find(f"{str(cells.get('FEATSTABLE') or '').lower()}.2da") or b""
TAB, NONE = "Races, classes, feats", "None of your own yet. Say to your agent: \"a race of frost dwarves, resistant to cold\", \"a feat that makes the skin as hard as stone, once a day\", or \"a skill called Herbalism for druids\"."
KINDS = [
    Kind("race", TAB, NONE, listed("racialtypes", "Label", lambda cells: ", ".join(filter(None, ("Race", gains(cells)))), feats_of), drawable=False, text=page("racialtypes", "Label", race_facts)),
    Kind("class", TAB, NONE, listed("classes", "Label", lambda cells: f"Class, {class_said(cells)}", feats_of), drawable=False, text=page("classes", "Label", class_facts)),
    Kind("feat", TAB, NONE, listed("feat", "LABEL", lambda cells: f"Feat. {feat_said(cells)}"), drawable=False, text=page("feat", "LABEL", feat_facts)),
    Kind("skill", TAB, NONE, listed("skills", "Label", skill_said, lambda find, cells: repr(skill_facts(find, cells))), drawable=False, text=page("skills", "Label", skill_facts)),
    Kind("table", "Tables", "No table of your own yet. They come by themselves with own looks, spells and rules.", tables, drawable=False, text=table_page)]
