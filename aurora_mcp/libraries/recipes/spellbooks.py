"""Who learns a spell and when: the column of a class in spells.2da holds the level of the spell, and its own table says from which level of the class on there are places for that. "Fireball only from level 7" is spell level 4
for wizards. Reads the tables only"""
import amounts
import hakbox

SPELLS = [f"SpellLevel{n}" for n in range(10)]


def readers(tables):
    """{column of spells.2da, small: [(name of the class in the plural, {spell level: its first level of the class})]}"""
    try:
        classes = tables.now("classes")
        column, gain, label = (classes.column(name) for name in ("SpellTableColumn", "SpellGainTable", "Label"))
    except ValueError:  # a game from before classes had such a column
        return {}
    out = {}
    for row in classes.rows:
        if row[column] and row[gain] and row[label]:
            try:
                out.setdefault(row[column].lower(), []).append((row[label], firsts(tables.now(row[gain]))))
            except ValueError:
                continue
    return out


def firsts(table):
    """{spell level: the first level of the class that has a place for one}"""
    level, out = table.column("Level"), {}
    for circle, name in enumerate(SPELLS):
        if name.lower() in map(str.lower, table.columns):
            at = table.column(name)
            if found := [int(row[level]) for row in table.rows if row[at] is not None and (row[level] or "").isdigit()]:
                out[circle] = min(found)
    return out


def circle(tables, column, level):
    """The spell level that nobody has before this level of the class -> (spell level, whether there is one so late)"""
    needed, late = 0, True
    for _, first in readers(tables).get(column.lower(), ()):
        there = [one for one, begins in first.items() if one and begins >= level]
        late = late and bool(there)
        needed = max(needed, min(there) if there else max(first, default=0))
    return needed, late


def told(tables, row, names):
    """"wizards and sorcerers from level 5 on (spell level 3)". names: {label of a class: its plural}"""
    out = []
    for column, some in readers(tables).items():
        cell = row.get(column)
        if cell is None or not cell.isdigit():
            continue
        begins = {}
        for label, first in some:
            begins.setdefault(first.get(int(cell)), []).append(names.get(label, label))
        out += [f"{' and '.join(who)} {f'from level {level} on' if level else 'never'}" + f" (spell level {cell})" for level, who in begins.items()]
    return ", ".join(sorted(out)) or "in nobody's spell book"
