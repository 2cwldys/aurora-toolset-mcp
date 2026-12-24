"""Data in as few words as possible: an agent pays for every one of them"""


def word(value):
    if value is None or isinstance(value, (str, list, tuple, dict)) and not value:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, dict):
        return ", ".join(f"{key}: {word(part)}" for key, part in value.items())
    if isinstance(value, (list, tuple)):
        parts = [word(part) for part in value]
        return ("; " if any(isinstance(part, dict) for part in value) else ", ").join(part if (many := parts.count(part)) == 1 else f"{many} x {part}" for part in dict.fromkeys(parts))
    return str(value)


def table(rows, most=12000):
    """[{name: value}] -> the names once, then a line for each; what is the same in all of them is said once"""
    if not rows:
        return "none"
    names = list(dict.fromkeys(name for row in rows for name in row))
    lines = [[word(row.get(name)) for name in names] for row in rows]
    same = [n for n in range(len(names)) if len(rows) > 2 and len({line[n] for line in lines}) == 1]
    kept = [n for n in range(len(names)) if n not in same]
    out = [f"All {len(rows)}: " + "; ".join(f"{names[n]} {lines[0][n]}" for n in same)] if same else []
    out += [" | ".join(names[n] for n in kept)] if kept else []
    size, start = sum(map(len, out)), len(out)
    for n, line in enumerate(lines if kept else ()):
        out.append(" | ".join(line[n] for n in kept))
        size += len(out[-1]) + 1
        if size > most:
            return "\n".join(out[:-1] + [f"... and {len(lines) - (len(out) - 1 - start)} more"])
    return "\n".join(out)
