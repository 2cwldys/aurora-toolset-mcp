"""Which haks a module has, in which order, and what would be missing without one of them. The window of our own toolset shows it, and whoever changes the list asks here first"""
from collections import Counter

from nwn import erf

import content
import hakbox
import palette
import terrain
from module_check import load_gff, plain

SAID = {"set": ("tileset", "tilesets"), "mdl": ("model", "models"), "2da": ("table", "tables"), "itp": ("palette", "palettes"), "bmu": ("piece of music", "pieces of music"), "wav": ("sound", "sounds"),
        **dict.fromkeys(("utc", "uti", "utp", "utd", "utm", "ute", "utt", "uts", "utw"), ("blueprint", "blueprints"))}


def names(hak):
    """The names of all files in it. Only its list is read, however large it is. None: it isn't there"""
    path = hakbox.hak_path(hak)
    if not path.is_file():
        return None
    with path.open("rb") as file:
        return {name.lower() for name in erf.Reader(file).filenames}


def said(files):
    """ "1 tileset, 212 models and 3 tables" """
    many = Counter(SAID[ending] for file in files if (ending := file.rpartition(".")[2]) in SAID)
    parts = [f"{many[words]} {words[many[words] > 1]}" for words in dict.fromkeys(SAID.values()) if many[words]]
    return " and ".join(filter(None, [", ".join(parts[:-1]), parts[-1]])) if parts else "pictures and other files"


def size(hak):
    path = hakbox.hak_path(hak)
    return round(path.stat().st_size / 1e6, 1) if path.is_file() else None


def stands_on(files, haks):
    """{hak: [names of areas]} whose ground is in this hak and nowhere else: without it nobody can open them any more"""
    inside, out = {hak: names(hak) or () for hak in haks}, {}
    for file, data in files.items():
        if not file.endswith(".are"):
            continue
        area = load_gff(data)[0]
        its = f"{str(area.get('Tileset', '')).lower()}.set"
        has = [hak for hak in haks if its in inside[hak]]
        if len(has) == 1 and not in_game(its):
            out.setdefault(has[0], []).append(palette.spoken(area.get("Name")) or file[:-4])
    return out


def in_game(file):
    try:
        return bool(terrain.found_file(file, ())[0])
    except (ValueError, OSError):
        return False


def listed(files, haks, tlk=""):
    """What the window shows: the haks of the module, the highest first, and what else is in the folder"""
    there, needs = content.installed(), stands_on(files, haks)
    mine = {hak.lower() for hak in haks}
    return {"rows": [[hak, size(hak), "It isn't in your hak folder" if (inside := names(hak)) is None else said(inside), needs.get(hak, [])] for hak in haks],
            "others": [[hak, size(hak)] for hak in there["hak"] if hak.lower() not in mine], "folder": there["hak_folder"], "tlk": tlk, "tlks": there["tlk"]}


def wanted(words, files, before):
    """The haks that somebody has written in a row, the highest first. Refuses what isn't there, and what would leave an area without its ground"""
    out = [*dict.fromkeys(one.strip().lower().removesuffix(".hak") for one in words.replace(";", ",").split(",") if one.strip())]
    if lost := [hak for hak in out if hak not in before and not hakbox.hak_path(hak).is_file()]:
        raise ValueError(f"Not in the game's hak folder: {', '.join(lost)}. Copy them there with install_custom_content first. Nothing was changed.")
    for hak, areas in stands_on(files, before).items():
        if hak not in out:
            raise ValueError(f"{', '.join(areas[:3])}{' and others' if len(areas) > 3 else ''} {'stands' if len(areas) == 1 else 'stand'} on the ground of {hak}.hak, and couldn't be opened without it. Take "
                             f"{'that area' if len(areas) == 1 else 'those areas'} away first, or keep the hak. Nothing was changed.")
    return out
