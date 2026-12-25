"""Searches the original game's scripts and tables, and Finaldeath's utility scripts, if their submodules are there. Only reads.

The game's files belong to its makers and are only for looking things up. Nothing here copies them into a module.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from shelf import Hook, Place

HOME = Path(__file__).resolve().parent.parent / "submodules"
# Libraries add theirs
PLACES = {
    "game": Place("NWNEEGameData", "nwscript/game", ".nss", "its standard scripts"),
    "campaigns": Place("NWNEEGameData", "nwscript/module", ".nss", "the scripts of all official modules"),
    "tables": Place("NWNEEGameData", "2da", ".2da", 'rows of the .2da tables, or a whole one by its name, such as "armor.2da"'),
    "utility": Place("nwscript_utility_scripts", ".", ".nss", "Finaldeath's helper functions (MIT license)"),
}


ALSO = Hook("reference.ALSO")  # what libraries add to what search_scripts found: also(text, where, haks, said, data) -> said


def files(where):
    """-> (folder, its files). ValueError says how to get them"""
    repository, inside, kind = PLACES[where][:3]
    folder = HOME / repository / inside
    found = sorted(p for p in folder.rglob("*") if p.suffix.lower() == kind) if folder.is_dir() else []
    if not found:
        raise ValueError(f"The {repository} files aren't here. They are optional: in the project's folder, the user can run "
                         f"'git submodule update --init --depth 1 submodules/{repository}'. read_script reads the game's own scripts without them.")
    return folder, found


def read(path):
    return path.read_bytes().decode("cp1252", "replace").replace("\r\n", "\n")


def named(path, folder):
    return path.relative_to(folder).with_suffix("" if path.suffix.lower() == ".nss" else path.suffix).as_posix()


def search(text, where="game", most=60):
    """Lines that contain the text, as 'script:line  text'. Tables: whole rows below their column names, or a whole table by its file name."""
    wanted = text.strip().lower()
    if len(wanted) < 3:
        raise ValueError("Search for at least 3 characters")
    folder, found = files(where)
    if where == "tables" and wanted.endswith(".2da"):
        tables = [p for p in found if p.name.lower() == wanted]
        if not tables:
            raise ValueError(f"There is no table {text}")
        return [f"{named(p, folder)}\n{read(p).rstrip()}" for p in tables]

    def hits(path):
        if wanted.encode("cp1252", "replace") not in path.read_bytes().lower():
            return []
        lines = read(path).split("\n")
        rows = [(n, line) for n, line in enumerate(lines, 1) if wanted in line.lower()]
        if where != "tables":
            return [f"{named(path, folder)}:{n}  {line.strip()[:200]}" for n, line in rows]
        columns = next((line for line in lines[1:] if line.strip() and not line.upper().startswith("DEFAULT")), "")
        return [f"{named(path, folder)}  {' '.join(columns.split())}", *(f"    {' '.join(line.split())}" for _, line in rows if line != columns)]
    with ThreadPoolExecutor(8) as pool:
        per_file = [h for h in pool.map(hits, found) if h]
    # The files with the most matches would hide the others: a few lines from each first
    few = max(3, most // max(1, len(per_file)))
    out = [line for h in per_file for line in h[:few] + ([f"    ... {len(h) - few} more in this one"] if len(h) > few else [])]
    if len(out) > most:
        out = out[:most] + [f"... and more: {len(per_file)} files contain it. Search for something longer."]
    return out


def script(name):
    """A campaign's or utility script by its name, or by its path as search gives it. -> (text, where it is from), or None"""
    wanted, matches = name.lower().removesuffix(".nss").strip("/"), []
    for where in ("utility", "campaigns", "nwnx"):
        try:
            folder, found = files(where)
        except ValueError:
            continue
        for path in found:
            short = named(path, folder).lower()
            if short == wanted or "/" not in wanted and path.stem.lower() == wanted:
                matches.append((path, folder, where))
    texts = {read(path) for path, _, _ in matches}
    if len(texts) > 1:
        raise ValueError(f"Several scripts are called {name}: " + ", ".join(named(p, f) for p, f, _ in matches[:20]) + ". Give one of these.")
    if not matches:
        return None
    path, folder, where = matches[0]
    return read(path), (f"Finaldeath's utility scripts, {named(path, folder)} (MIT license, (c) 2020 Finaldeath: keep that notice in a copy)"
                        if where == "utility" else f"NWNX:EE, {named(path, folder)} (GPLv3, https://github.com/nwnxee/unified)" if where == "nwnx" else f"the original campaigns, {named(path, folder)}")
