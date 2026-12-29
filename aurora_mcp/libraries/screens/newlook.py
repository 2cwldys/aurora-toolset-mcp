"""A new look for the game's own windows, on its way into the module: which pictures get it, how it lies in the user's hak, and how it is taken back. Nothing of the game itself is changed. The hak notes how
each window was wished, so one hears later what it has"""
import functools
import io
import re
from typing import NamedTuple

from nwn import gff
from PIL import Image, ImageOps

import allowed
import flatview
import gamepictures
import gamewindows
import hakbox
import reskin
import terrain
from hakfile import Hak
from shelf import bench

NOTE = "au_screens.txt"  # in the hak: WINDOW = LOOK
BACK = re.compile(r"^(?:the )?(?:game'?s? own|original|usual|normal|default|as (?:it was|before)|none|nothing)(?: (?:look|one|again))?$")
FIRST = ("the inventory", "the shop", "the options", "the death screen", "a chest", "trading")  # of many windows these are shown first
SHOWN = 6
WORDS = "AurString_Color"
MAIN = {"the main menu": "gui_pre_bknd3"}  # what lies behind it all
SOFT = 1.2  # of a picture of the user's that lies behind a window: so much larger than the hole it fills may it be before it is told


class Plan(NamedTuple):
    """windows: those that change. dressed: {picture: how it looks now}. files: for the hak. gone: what leaves it. loose: for the folder override of a player. said: what to tell"""
    windows: list
    dressed: dict
    files: dict
    gone: list
    loose: dict
    look: str
    letters: tuple | None
    said: list


def noted(hak):
    """{the title of a window: the look it was given} in this hak"""
    path = hakbox.hak_path(hak)
    held = terrain.over if NOTE in terrain.over else Hak(path) if path.exists() else {}  # first what is only shown so far
    lines = held[NOTE].decode("utf-8", "replace").splitlines() if NOTE in held else []
    return dict(line.split(" = ", 1) for line in lines if " = " in line)


def packed(picture):
    """As a .tga whose rows are packed, as some of the game's own are: a third of the size"""
    out = io.BytesIO()
    picture.save(out, "TGA", compression="tga_rle")
    return out.getvalue()


def both(name, picture):
    """{file: bytes} for each ending that the game has it with: of the same name it takes the one or the other"""
    there = gamewindows.there()
    return ({f"{name}.tga": packed(picture)} if f"{name}.tga" in there or f"{name}.dds" not in there else {}) | ({f"{name}.dds": gamepictures.dds(picture)} if f"{name}.dds" in there else {})


def lettered(name, color):
    """The .gui with its words in this color. What has a color of its own already, such as the red of a warning, keeps it"""
    whole, kind = gff.read(io.BytesIO(flatview.own(f"{name}.gui")))
    for part, _, _ in flatview.rows(whole):
        said = part.get("Obj_Caption") or {}
        if f"{WORDS}R" in said and flatview.plain(said):
            for axis, one in zip("RGB", color):
                said[WORDS + axis] = gff.Float(one / 255)
    out = io.BytesIO()
    gff.write(out, whole, kind)
    return out.getvalue()


@functools.lru_cache(maxsize=512)
def dressed(name, look):
    """The game's own picture in this look. It always begins with the game's, so a second look doesn't lie on top of the first"""
    page = flatview.page_of(name)
    return page and reskin.dressed(page, look)


def meant(what):
    """([Window], [pictures by their own names])"""
    singles = [one for one in re.split(r"[\s,;]+", what.lower()) if f"{one}.tga" in gamewindows.there() or f"{one}.dds" in gamewindows.there()]
    return ([], singles) if singles else (gamewindows.found(what), [])


def planned(what="", look="", picture="", hak="my_things"):
    """What a call would do -> Plan"""
    (windows, singles), look = meant(what), " ".join(look.lower().split()).strip(" .")
    if look and picture:
        raise ValueError("Either a look in words or a picture, one after the other. Nothing was changed.")
    if picture:
        return replaced(windows, singles, picture, hak)
    had = noted(hak)
    if BACK.match(look):
        return taken_back(windows, singles, had, hak)
    how, unknown = reskin.heard(look)
    if how == reskin.Look():
        raise ValueError(f"Nothing of {look!r} is a look that is known here. Say a ground, edges, light and letters, such as \"black marble with gold edges, green light and pale gold letters\". Edges: "
                         f"{', '.join(reskin.METALS)}. Nothing was changed.")
    said = [f"Not used: {', '.join(unknown)}."] if unknown else []
    before = [one for one in windows if one.when == gamewindows.BEFORE]
    during = [one for one in windows if one not in before]
    names = list(dict.fromkeys(singles + [name for one in windows for name in gamewindows.pictures(one)]))
    new = {name: page for name in names if (page := dressed(name, how))}
    inside = {*singles, *(name for one in during for name in gamewindows.pictures(one))}
    files, loose = {}, {}
    for name, page in new.items():
        if name in inside:
            files |= both(name, page)
        if name not in inside or any(name in gamewindows.pictures(one) for one in before):
            loose |= both(name, page)
    if how.letters:
        for some, into in ((during, files), (before, loose)):
            into |= {f"{one}.gui": lettered(one, how.letters) for window in some for one in window.files if f"{one}.gui" in gamewindows.there()}
    if files:
        files[NOTE] = written(had | {one.title: look for one in during} | {name: look for name in singles})
    if also := gamewindows.shared(inside, windows):
        said.append(f"The game uses some of these pictures in other windows, too, so those change a little with it: {', '.join(also[:8])}{f' and {len(also) - 8} more' if len(also) > 8 else ''}.")
    return Plan(windows, new, files, [], loose, look, how.letters, said)


def written(rows):
    return "".join(f"{title} = {look}\r\n" for title, look in rows.items()).encode()


def taken_back(windows, singles, had, hak):
    """The game's own again: what this tool put into the hak for these windows goes. What another window that keeps its look needs stays"""
    path = hakbox.hak_path(hak)
    held = {*(hakbox.files_of(path, missing=()) if path.exists() else ()), *terrain.over}
    if not had:
        raise ValueError(f"The hak {hak} gives none of the game's windows another look, so there is nothing to take back.")
    going = {one.title for one in windows} | {*singles}
    stay = {title: look for title, look in had.items() if title not in going}
    keep = {name for one in gamewindows.windows() if one.title in stay for name in (*gamewindows.pictures(one), *one.files)} | {*stay}
    names = {name for one in windows for name in (*gamewindows.pictures(one), *one.files)} | {*singles}
    gone = sorted(file for file in held if file.rpartition(".")[2] in ("tga", "dds", "gui") and file.rpartition(".")[0] in names - keep)
    if not gone and stay == had:
        raise ValueError(f"These have no look of your own in the hak {hak}. It has: {', '.join(had)}.")
    return Plan(windows, {}, {NOTE: written(stay)}, gone, {}, "", None, [])


def replaced(windows, singles, picture, hak):
    """A picture of the user's in place of one of the game's: of one that is named, or of what lies behind the main menu"""
    if len(windows) == 1 and windows[0].title in MAIN:
        singles = [MAIN[windows[0].title]]
    if len(singles) != 1:
        raise ValueError("A picture takes the place of one of the game's: name that one, as game_screens(\"the inventory\") lists them, or \"the main menu\" for what lies behind it. Nothing was changed.")
    name = singles[0]
    was = flatview.page_of(name)
    with Image.open(allowed.opened(picture)) as file:
        new = ImageOps.exif_transpose(file).convert("RGBA")
    said = []
    if min(new.width / was.width, new.height / was.height) * SOFT < 1:
        said.append(f"The picture is {new.width} x {new.height}, and the game's is {was.width} x {was.height}: it comes out a little soft.")
    page = ImageOps.fit(new, was.size, Image.Resampling.LANCZOS)
    page = page if was.mode == "RGBA" else page.convert("RGB")
    before = not any(name in gamewindows.pictures(one) for one in gamewindows.windows() if one.when != gamewindows.BEFORE)
    files = both(name, page)
    look = f"a picture of the user's ({name})"
    return Plan(windows, {name: page}, {} if before else files | {NOTE: written(noted(hak) | {name: "a picture of the user's"})}, [], files if before else {}, look, None, said)


def shown_of(plan):
    """[(title, picture)]: the windows as they look then, the first of many"""
    if not plan.windows:
        return [(name, page.convert("RGBA")) for name, page in list(plan.dressed.items())[:SHOWN]]
    some = sorted(plan.windows, key=lambda one: FIRST.index(one.title) if one.title in FIRST else len(FIRST))[:SHOWN]
    return [(one.title, gamewindows.view(one, None, plan.dressed, plan.letters, gamewindows.MANY if len(some) == 1 else 1 if len(one.files) > 2 else 2)) for one in some]


def loose_ones(files, name="main_menu"):
    """Writes what no hak can bring into a folder of its own -> what to say. The user's own game stays as it is"""
    folder = bench.data / "windows" / name
    folder.mkdir(parents=True, exist_ok=True)
    for file, data in files.items():
        (folder / file).write_bytes(data)
    return (f"What comes before a module is loaded can't come with a hak: the game shows it before it opens one. So these {len(files)} files are in {folder}. Whoever wants to see them copies them into the "
            "folder override of their Neverwinter Nights folder, and takes them out again for the game's own.")


def out_of(hak, gone):
    """Takes these files out of the hak, those that are still there"""
    path = hakbox.hak_path(hak)
    if there := [file for file in gone if path.exists() and file in hakbox.files_of(path, missing=())]:
        hakbox.write(hak, {}, there, bench.data / "backups")


def in_a_room(picture):
    """The window in front of a dim room, for one sees through most of them"""
    page = Image.new("RGBA", (picture.width + 24, picture.height + 24), gamewindows.ROOM)
    page.alpha_composite(picture.convert("RGBA"), (12, 12))
    return page
