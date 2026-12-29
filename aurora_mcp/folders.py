"""The folders of the palettes: a module can have some of its own beside those of the game. A new one, another name for it, and away with it when nothing lies in it. What a blueprint has as its Category puts it there.

In the palettes of the game a folder holds either blueprints or folders, and has a number if it holds blueprints; only "Treasure" of the placeables has one and holds folders. So it is here: the last part of
"Shops > Chairs" gets a number, "Shops" only holds it. The number is what a blueprint keeps (its PaletteID), and it fits into one byte.
Each kind has two files: the palette itself (KINDpalcus.itp), and the template with nothing but the folders (KINDpal.itp). The real toolset offers the folders of the template, and makes the palette anew from
it whenever it brings something in. One that only stands in the palette is gone then, with all that lay in it. So a module that has folders of its own has a template of its own."""
import re

from nwn import gff
from nwn.types import FileMagic

import palette
from jobs import ENDINGS
from module_check import load_gff, packed
from terrain import found_file

SAID = re.compile(r"\s*folder\s*:\s*", re.I)
NEW, NAME, AWAY = {"new", "add", "make", "create"}, {"name", "rename", "newname", "renameto", "title"}, {"remove", "delete", "away", "takeaway"}
OURS = (*range(100, 250), *range(1, 100))  # the numbers of the game go up to 64, and from 250 on it has some that no palette shows


def meant(name):
    """Whether somebody means a folder with this, and not a blueprint: "folder: Shops > Chairs" """
    return bool(SAID.match(name or ""))


def file_of(kind):
    return f"{palette.FILES[kind]}palcus.itp"


def template_of(kind):
    return f"{palette.FILES[kind]}pal.itp"


def of_game(kind, haks, ending="palstd"):
    """The entries of a palette of the game or of a hak"""
    try:
        return load_gff(found_file(f"{palette.FILES[kind]}{ending}.itp", tuple(haks))[0])[0].get("MAIN", gff.List())
    except ValueError:  # a made-up game has none
        return gff.List()


def bare(entries):
    """The folders without what lies in them"""
    return gff.List([gff.Struct(one.struct_id, **{key: value for key, value in one.items() if key != "LIST"}, **({"LIST": below} if (below := bare(one.get("LIST", ()))) else {})) for one in entries if "RESREF" not in one])


def walked(entries, path=()):
    """(its way from the top, the folder, the list it is in) of each folder"""
    for one in entries:
        if "RESREF" not in one:
            way = (*path, palette.shown(one))
            yield way, one, entries
            yield from walked(one.get("LIST", ()), way)


def low(way):
    return tuple(part.lower() for part in way)


def held(folder):
    """The blueprints in a folder and in those below it"""
    return [row for one in folder.get("LIST", ()) for row in ([one] if "RESREF" in one else held(one))]


def tree(kind, files, haks):
    """What the palette of the module's own blueprints is made of. A module that never had one of this kind has no such file yet"""
    if data := files.get(file_of(kind)):
        return load_gff(data)
    return gff.Struct(0xFFFFFFFF, MAIN=bare(of_game(kind, haks))), FileMagic(b"ITP ")


def own(kind, files, haks=()):
    """[(its way from the top, how many blueprints lie in it)] of those that only this module has"""
    if file_of(kind) not in files:
        return []
    games = of_games(kind, haks)
    return [(way, len(held(one))) for way, one, _ in walked(tree(kind, files, haks)[0].get("MAIN", ())) if low(way) not in games]


def of_games(kind, haks):
    """The ways of all folders that aren't the module's own. Some, such as "Special > Custom 1", only stand in the template"""
    return {low(way) for ending in ("palstd", "pal") for way, *_ in walked(of_game(kind, haks, ending))}


def template(kind, root, files, haks):
    """({file name: bytes}, [names of files that go]): the template that fits the palette root, which files don't have yet"""
    name = template_of(kind)
    try:
        games = found_file(name, tuple(haks))[0]
    except ValueError:  # a made-up game has none
        return {}, []
    (whole, magic), there = load_gff(files.get(name) or games), of_games(kind, haks)
    mine = {low(way): (way, one.get("ID")) for way, one, _ in walked(root.get("MAIN", ())) if low(way) not in there}
    main, before = whole.setdefault("MAIN", gff.List()), {low(way) for way, _ in own(kind, files, haks)}
    for way, one, entries in [*walked(main)]:
        if low(way) in before and low(way) not in mine:
            entries[:] = [other for other in entries if other is not one]
    for way, number in mine.values():
        here = main
        for n, part in enumerate(way, 1):
            one = next((one for one in here if "RESREF" not in one and palette.shown(one).lower() == part.lower()), None)
            if one is None:
                one = gff.Struct(1, NAME=gff.CExoString(part))
                here.append(one)
            if n < len(way):
                here = one.setdefault("LIST", gff.List())
            elif number is None:
                one.pop("ID", None)
            else:
                one["ID"] = gff.Byte(number)
    if whole == load_gff(games)[0]:
        return {}, [name] if name in files else []
    if name in files and whole == load_gff(files[name])[0]:
        return {}, []
    return {name: packed(whole, magic)}, []


def known(work, kind, said):
    """A folder of the module's own that its template doesn't have gets into it, else the real toolset neither offers nor keeps it"""
    files, haks, way = work.drv.check.files(), tuple(work.haks()), low(part.strip() for part in said.split(">") if part.strip())
    if not way or not any(low(one)[-len(way):] == way for one, _ in own(kind, files, haks)):
        return
    news, gone = template(kind, tree(kind, files, haks)[0], files, haks)
    if news or gone:
        work.while_closed(news, gone)


def told(kind, files, haks=()):
    """The same for the page: [["Shops > Chairs", how many lie in it]]"""
    return [[" > ".join(way), many] for way, many in own(kind, files, haks)]


def free(kind, entries, files, haks):
    """A number that no folder has, and no blueprint either: one whose folder isn't there would lie in the new one"""
    used = {int(one["ID"]) for those in (entries, of_game(kind, haks), of_game(kind, haks, "pal")) for _, one, _ in walked(those) if "ID" in one}
    field = "ID" if kind == "merchant" else "PaletteID"
    used |= {int(load_gff(data)[0].get(field, 0)) for name, data in files.items() if name.endswith(f".{ENDINGS[kind]}")}
    number = next((n for n in OURS if n not in used), None)
    if number is None:
        raise ValueError(f"The palette of {kind}s has no number left for one more folder. Nothing was changed.")
    return gff.Byte(number)


def parts(said):
    way = tuple(" ".join(part.split()) for part in said.split(">"))
    if not all(way):
        raise ValueError('A folder needs a name: "folder: Chairs", or "folder: Shops > Chairs" for one in another. Nothing was changed.')
    return way


def begun(kind, root, way, files, haks):
    """The new folder is in the tree, with those above it that weren't there"""
    here, games = root["MAIN"], of_games(kind, haks)
    for n, part in enumerate(way, 1):
        there, last = next((one for _, one, entries in walked(here) if entries is here and palette.shown(one).lower() == part.lower()), None), n == len(way)
        if there is None:
            there = gff.Struct(0, NAME=gff.CExoString(part), **({"ID": free(kind, root["MAIN"], files, haks)} if last else {"LIST": gff.List()}))
            here.insert(next((at for at, one in enumerate(here) if "RESREF" in one), len(here)), there)
        elif last:
            raise ValueError(f"The palette of {kind}s has a folder {' > '.join(way)} already. Nothing was changed.")
        elif "ID" in there and not any("RESREF" not in one for one in there.get("LIST", ())):
            if low(way[:n]) in games or there.get("LIST"):
                raise ValueError(f"{' > '.join(way[:n])} holds blueprints, and a folder of the palette holds either blueprints or folders. Nothing was changed. Take another name for the first part, or put {way[-1]} beside it.")
            del there["ID"]  # an empty one of their own becomes one that holds folders
        here = there.setdefault("LIST", gff.List())


def changed(work, name, kind, values):
    """name: "folder: Shops > Chairs". values: {"New": true}, {"Name": "Seats"} or {"Remove": true} -> what to say"""
    if kind not in palette.FILES:
        raise ValueError(f"Each kind has a palette of its own: give kind, one of {', '.join(palette.FILES)}. Nothing was changed.")
    (key, value), *more = [*(values or {}).items()] or [("", "")]
    does, yes = re.sub(r"[\W_]", "", str(key)).lower(), str(value).strip().lower() in ("true", "yes", "1")
    if more or does not in NEW | NAME | AWAY or does not in NAME and not yes:
        raise ValueError('A folder has {"New": true}, {"Name": "another name"} or {"Remove": true}, one of them alone. Nothing was changed.')
    files, haks, way = work.drv.check.files(), tuple(work.haks()), parts(SAID.sub("", name, count=1))
    root, magic = tree(kind, files, haks)
    root.setdefault("MAIN", gff.List())
    if does in NEW:
        begun(kind, root, way, files, haks)
        said = f"the palette of {kind}s has the folder {' > '.join(way)}. A blueprint with this as its Category lies in it"
    else:
        way, folder, entries = named(kind, root, way, files, haks)
        said = renamed(way, folder, entries, " ".join(str(value).split())) if does in NAME else gone(kind, root, way, folder, entries)
    news, away = template(kind, root, files, haks)
    work.while_closed({file_of(kind): packed(root, magic), **news}, away)
    if file_of(kind) not in files and hasattr(work.drv, "palettes"):
        work.drv.palettes()  # it was the first file of its kind, and has to list what is there
    return f"Set and saved: {said}"


def named(kind, root, way, files, haks):
    """The one folder of the module's own that is called so, by the end of its way like a Category"""
    mine, hits = {low(one) for one, _ in own(kind, files, haks)}, [one for one in walked(root["MAIN"]) if low(one[0])[-len(way):] == low(way)]
    hits = [one for one in hits if len(one[0]) == len(way)] or hits
    if len(hits) != 1:
        there = "; ".join(" > ".join(one) for one, _ in own(kind, files, haks))
        raise ValueError(f"{'Several folders' if hits else 'No folder'} of the palette of {kind}s {'are' if hits else 'is'} called {' > '.join(way)}. Nothing was changed. "
                         + (f"Of its own the module has: {there}" if there else "The module has none of its own yet"))
    if low(hits[0][0]) not in mine:
        raise ValueError(f"The folder {' > '.join(hits[0][0])} belongs to the game, and stays as it is. Nothing was changed. The module can have others beside it.")
    return hits[0]


def renamed(way, folder, entries, new):
    if not new or ">" in new:
        raise ValueError("The new name is one name, without >. Nothing was changed.")
    if any(one is not folder and "RESREF" not in one and palette.shown(one).lower() == new.lower() for one in entries):
        raise ValueError(f"There is a folder {new} beside it already. Nothing was changed.")
    folder.pop("STRREF", None)
    folder["NAME"] = gff.CExoString(new)
    return f"the folder {' > '.join(way)} is called {new} now, and all that lies in it stays there"


def gone(kind, root, way, folder, entries):
    if inside := held(folder):
        names = [palette.shown(row) or str(row["RESREF"]) for row in inside]
        raise ValueError(f"In {' > '.join(way)} lie{'s' if len(names) == 1 else ''} {', '.join(names[:8])}{f' and {len(names) - 8} more' if len(names) > 8 else ''}. Nothing was changed. "
                         "Give each another Category first, then the folder can go.")
    entries[:] = [one for one in entries if one is not folder]
    for up in range(len(way) - 1, 0, -1):  # one that only held this one is of no use, and nothing could be put into it
        above, its, there = next((one, entry, those) for one, entry, those in walked(root["MAIN"]) if one == way[:up])
        if its.get("LIST") or "ID" in its or "NAME" not in its:
            break
        there[:] = [one for one in there if one is not its]
    return f"the folder {' > '.join(way)} is gone from the palette of {kind}s"
