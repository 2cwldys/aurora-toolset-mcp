"""The user's own spells for the list on the preview page: those in spells.2da of the module's haks that the game doesn't have"""
import re

import palette
import tilebook
from hakbox import Table
from switcher import Kind, Row

MOMENTS = (("Is being cast", ("ConjHandVisual", "ConjHeadVisual", "ConjGrndVisual")), ("Is cast", ("CastHandVisual", "CastHeadVisual", "CastGrndVisual")), ("Flies", ("ProjModel",)))
WHO = {"Bard": "bard", "Cleric": "cleric", "Druid": "druid", "Paladin": "paladin", "Ranger": "ranger", "Wiz_Sorc": "wizard"}


def own_rows(find):
    """[(number, {column: cell})]"""
    data = find("spells.2da")
    if not data or data == (games := tilebook.base()).get("spells.2da"):
        return []
    table, before = Table(data), Table(games["spells.2da"]) if "spells.2da" in games else None
    label = table.column("Label")
    known = [row[before.column("Label")] for row in before.rows] if before else []
    return [(n, dict(zip(table.columns, row))) for n, row in enumerate(table.rows) if row[label] and (n >= len(known) or known[n] != row[label])]


def title_of(cells):
    number = str(cells.get("Name") or "")
    return number.isdigit() and palette.text_of(int(number)) or str(cells["Label"]).replace("_", " ")


def rows(files, haks, find):
    out = []
    for number, cells in own_rows(find):
        if cells.get("UserType") != "1":  # what a monster or a feat does
            continue
        who = [f"{name} {cells[column]}" for column, name in WHO.items() if cells.get(column)]
        script = str(cells.get("ImpactScript") or "").lower()
        out.append(Row(str(number), title_of(cells), ", ".join(who).capitalize() or f"Level {cells.get('Innate') or 0}", repr(sorted(cells.items(), key=str)).encode() + (files.get(f"{script}.nss") or script and find(f"{script}.nss") or b"")))
    return out


def drawn(on, code, title, **more):
    """Its light in each moment, one beside the other"""
    cells = dict(own_rows(on.pictures.find))[int(code)]
    looks = [(moment, str(cells[column]).lower()) for moment, columns in MOMENTS for column in columns if cells.get(column)]
    script = (on.data_of(f"{str(cells.get('ImpactScript') or '').lower()}.nss") or b"").decode("cp1252", "replace")
    effects = on.table("visualeffects")
    for number in dict.fromkeys(re.findall(r"Effect(?:VisualEffect|Beam|AreaOfEffect)\(\s*(\d+)", script)):
        if int(number) < len(effects.rows):
            parts = dict(zip(effects.columns, effects.rows[int(number)]))
            looks += [("Lands", str(cell).lower()) for column, cell in parts.items() if cell and re.fullmatch(r"Imp_\w+_Node", column)][:2]
    pieces = [on.effect(model, moment) for moment, model in dict.fromkeys(looks) if on.pictures.find(f"{model}.mdl")][:6]
    if not pieces:
        raise ValueError("it has no light of its own")
    return on.together(title, title, pieces, magic=True, **more)


KIND = Kind("spell", "Spells", "No spell of your own yet. Say to your agent: \"a ball of blue fire that freezes\".", rows, drawn)
