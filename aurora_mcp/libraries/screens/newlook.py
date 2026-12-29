"""A new look for the game's own windows, on its way into the module: which pictures get it, how it lies in the user's hak, and how it is taken back. Nothing of the game itself is changed. The hak notes how
each window was wished, in the order in which that was. What two windows share is made from these notes: it has the look of the one that was asked for last, and when that one goes back, of the one before"""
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
USERS = "a picture of the user's"  # noted in the place of a look: no words can make it anew
BACK = re.compile(r"^(?:the )?(?:game'?s? own|reset|original|usual|normal|default|as (?:it was|before)|none|nothing)(?: (?:look|one|again))?$")
FIRST = ("the inventory", "the shop", "the options", "the death screen", "a chest", "trading")  # of many windows these are shown first
SHOWN = 6
WORDS = "AurString_Color"
MAIN = {"the main menu": "gui_pre_bknd3"}  # what lies behind it all
SOFT = 1.2  # of a picture of the user's that lies behind a window: so much larger than the hole it fills may it be before it is told


class Plan(NamedTuple):
    """windows, singles: what changes, and pictures by their own names. dressed: {picture: how it looks then}. files: for the hak. gone: what leaves it. look: "" for the game's own. letters: their color. said: what to tell.
    loose, loose_gone: the same for the folder override of a player, and loose_rows: what is noted beside that folder, or None if nothing changes there"""
    windows: list
    singles: list
    dressed: dict
    files: dict
    gone: list
    look: str
    letters: tuple | None
    said: list
    loose: dict = {}
    loose_gone: list = []
    loose_rows: dict | None = None


def rows_in(data):
    """{the title of a window, or the name of a picture: the look it was given}, the newest last"""
    return dict(line.split(" = ", 1) for line in data.decode("utf-8", "replace").splitlines() if " = " in line)


def noted(hak):
    """What the note in this hak says"""
    path = hakbox.hak_path(hak)
    held = terrain.over if NOTE in terrain.over else Hak(path) if path.exists() else {}  # first what is only shown so far
    return rows_in(held[NOTE]) if NOTE in held else {}


def folder_of_loose():
    return bench.data / "windows" / "main_menu"


def noted_loose():
    """The same for what comes before a module is loaded. It lies beside the folder, for a player copies all that is in it"""
    path = folder_of_loose().with_suffix(".txt")
    return rows_in(path.read_bytes()) if path.is_file() else {}


def in_hak(hak):
    """{the name of each file that lies in it by now, also of what is only shown so far: a function that gives its bytes}"""
    path = hakbox.hak_path(hak)
    there = {name: (lambda name=name: Hak(path)[name]) for name in hakbox.files_of(path, missing=())} if path.exists() else {}
    return there | {name: (lambda name=name: terrain.over[name]) for name in terrain.over}


def in_folder():
    return {path.name: path.read_bytes for path in folder_of_loose().glob("*") if path.is_file()}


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
    """([Window], [pictures by their own names]): both may be named in one call"""
    if gamewindows.WHOLE.match(" ".join(what.lower().split()).strip(" .")) or not what.strip():
        return gamewindows.found(what), []
    singles, rest = [], []
    for part in re.split(r"\s*(?:,|;|\band\b|\+)\s*", what.lower()):
        its = [one for one in re.findall(r"[^\s.]+", part) if one in gamewindows.of_windows()]
        singles += its
        left = " ".join(one for one in re.findall(r"[^\s.]+", part) if one not in its)
        if not its or gamewindows.stems(left) - {"button"}:
            rest += [left] if left else []
    return gamewindows.found(", ".join(rest)) if rest else [], [*dict.fromkeys(singles)]


def look_of(words):
    return reskin.heard(words)[0]


def has(key, name):
    """Whether what is noted under this key wears this picture: it is its name, or a window that has it"""
    window = gamewindows.by_title().get(key)
    return key == name or window is not None and name in gamewindows.pictures(window)


def made(names, layouts, rows, held):
    """What these pictures and .gui files are by these notes -> ({picture: how it looks}, {file: bytes} to write, [files that go]). Each look counts only for what it names: one for letters changes no picture"""
    pages, files, gone = {}, {}, []
    for name in names:
        lies = [file for file in (f"{name}.tga", f"{name}.dds") if file in held]
        if rows.get(name) == USERS and lies:
            pages[name] = gamepictures.read_picture(held[lies[0]](), lies[0][-4:])
            continue
        look = next((one for key, words in reversed(rows.items()) if words != USERS and has(key, name) and (one := look_of(words)).pictures), None)
        if look and (page := dressed(name, look)):
            pages[name] = page
            files |= both(name, page)
        else:
            gone += lies
    for name in layouts:
        color = next((one for key, words in reversed(rows.items()) if key in gamewindows.by_title() and name in gamewindows.by_title()[key].files and (one := look_of(words).letters)), None)
        if color and f"{name}.gui" in gamewindows.there():
            files[f"{name}.gui"] = lettered(name, color)
        elif f"{name}.gui" in held:
            gone.append(f"{name}.gui")
    return pages, files, sorted(set(gone) - {*files})


def concerned(windows, singles):
    """([pictures], [.gui files]) that these have"""
    return list(dict.fromkeys([*singles, *(name for one in windows for name in gamewindows.pictures(one))])), [name for one in windows for name in one.files]


def comes_before(name):
    """Whether only windows have this picture that the game shows before it opens a hak"""
    return not any(name in gamewindows.pictures(one) for one in gamewindows.windows() if one.when != gamewindows.BEFORE)


def planned(what="", look="", picture="", hak="my_things"):
    """What a call would do -> Plan"""
    (windows, singles), look = meant(what), " ".join(look.lower().split()).strip(" .")
    if look and picture:
        raise ValueError("Either a look in words or a picture, one after the other. Nothing was changed.")
    if picture:
        return replaced(windows, singles, picture, hak)
    if BACK.match(look):
        return taken_back(windows, singles, gamewindows.WHOLE.match(what.lower().strip(" .")) or not what.strip(), hak)
    how, unknown, said = reskin.read(look)
    if how == reskin.Look():
        raise ValueError(f"Nothing of {look!r} is a look that is known here. Say a ground, edges, light and letters, such as \"black marble with gold edges, green light and pale gold letters\". Edges: "
                         f"{', '.join(reskin.METALS)}. Nothing was changed.")
    if empty := [one.title for one in windows if not gamewindows.pictures(one)]:
        raise ValueError(f"No picture of {' and '.join(empty)} was found in the game. Nothing was changed.")
    said = [f"Not used: {', '.join(unknown)}. What isn't named stays as the game has it."] * bool(unknown) + said
    before, early = [one for one in windows if one.when == gamewindows.BEFORE], [name for name in singles if comes_before(name)]
    during, own = [one for one in windows if one not in before], [name for name in singles if name not in early]
    pages, files, gone, loose, loose_gone, rows = {}, {}, [], {}, [], None
    if during or own:
        noted_now = later(noted(hak), during, own, look)
        pages, files, gone = made(*concerned(during, own), noted_now, in_hak(hak))
        files[NOTE] = written(noted_now)
        said += theirs(concerned(during, ())[0], own, noted_now)
    if before or early:
        rows = later(noted_loose(), before, early, look)
        more, loose, loose_gone = made(*concerned(before, early), rows, in_folder())
        said += theirs(concerned(before, ())[0], early, rows)
        pages = more | pages
    inside = concerned(during, own)[0] if how.pictures else []
    if also := gamewindows.shared(inside, windows):
        said.append(f"The game uses some of these pictures in other windows, too, so those change a little with it: {', '.join(also[:8])}{f' and {len(also) - 8} more' if len(also) > 8 else ''}.")
    return Plan(windows, singles, pages, files, gone, look, how.letters, said, loose, loose_gone, rows)


def later(rows, windows, singles, look):
    """The notes with these at their end: what is asked for last counts"""
    new = [*(one.title for one in windows), *singles]
    return {key: words for key, words in rows.items() if key not in new} | dict.fromkeys(new, look)


def theirs(names, singles, rows):
    """What to say of the pictures of the user's that stay although their window gets another look"""
    return [f"{name} keeps the user's picture: game_screens(\"{name}\", \"the game's own\") takes it back." for name in names if rows.get(name) == USERS and name not in singles]


def written(rows):
    return "".join(f"{title} = {look}\r\n" for title, look in rows.items()).encode()


def taken_back(windows, singles, all_of_it, hak):
    """The game's own again: what this tool put into the hak, or into the folder, for these goes. What another window shares with them gets the look of that one"""
    named, told, both_places = {*(one.title for one in windows), *singles}, [], []
    for rows, held in ((noted(hak), in_hak(hak)), (noted_loose(), in_folder())):
        going = [key for key in rows if all_of_it or key in named or key not in gamewindows.by_title() and
                 (its := [one for one in gamewindows.windows() if one.when != gamewindows.NAMED and has(one.title, key)]) and all(one in windows for one in its)]  # a picture that only these windows have goes with them
        stay = {key: words for key, words in rows.items() if key not in going}
        its = [one for title, one in gamewindows.by_title().items() if title in going], [key for key in going if key not in gamewindows.by_title()]
        both_places.append((its, stay, *made(*concerned(*its), stay, held)))
        told += [f"{key} keeps the look that it got by its own name: {words}." if words != USERS else theirs([key], (), stay)[0]
                 for key, words in stay.items() if key not in gamewindows.by_title() and going and any(has(one.title, key) for one in windows)]
    (its, stay, pages, files, gone), (early, rows, more, loose, loose_gone) = both_places
    if not any((*its, *early)):
        if not (had := [*stay, *rows]):
            raise ValueError(f"The hak {hak} gives none of the game's windows another look, so there is nothing to take back.")
        raise ValueError(f"These have no look of your own in the hak {hak}. It has: {', '.join(had)}.")
    if any(its):
        files[NOTE] = written(stay)
    went = [*its[0], *early[0]]
    others = [title for title, one in gamewindows.by_title().items() if title in stay | rows and title not in {one.title for one in went} and any(has(title, name) for name in (*pages, *more))]
    if others:
        told.insert(0, f"What it shares with {' and '.join(others)} looks as it does there.")
    if not all_of_it and (none := [one.title for one in windows if one not in went]):
        told.insert(0, f"{', '.join(none)} had none.".capitalize())
    return Plan(went, [*its[1], *early[1]], more | pages, files, gone, "", None, told, loose, loose_gone, rows if any(early) else None)


def replaced(windows, singles, picture, hak):
    """A picture of the user's in place of one of the game's: of one that is named, or of what lies behind the main menu"""
    if len(windows) == 1 and windows[0].title in MAIN and not singles:
        windows, singles = [], [MAIN[windows[0].title]]
    if len(singles) != 1 or windows:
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
    look, files = f"a picture of the user's ({name})", both(name, page)
    if comes_before(name):
        return Plan([], singles, {name: page}, {}, [], look, None, said, files, [], later(noted_loose(), (), singles, USERS))
    return Plan([], singles, {name: page}, files | {NOTE: written(later(noted(hak), (), singles, USERS))}, [], look, None, said)


def shown_of(plan):
    """[(title, picture)]: the windows as they look then, the first of many, and the pictures that were named"""
    some = sorted(plan.windows, key=lambda one: FIRST.index(one.title) if one.title in FIRST else len(FIRST))[:SHOWN]
    return ([(one.title, gamewindows.view(one, None, plan.dressed, plan.letters, gamewindows.MANY if len(some) == 1 else 1 if len(one.files) > 2 else 2)) for one in some]
            + [(name, page.convert("RGBA")) for name in plan.singles if (page := plan.dressed.get(name) or flatview.page_of(name))])[:SHOWN]


def loose_ones(plan):
    """Writes what no hak can bring into a folder of its own -> what to say. The user's own game stays as it is"""
    folder = folder_of_loose()
    folder.mkdir(parents=True, exist_ok=True)
    for file in plan.loose_gone:
        (folder / file).unlink(missing_ok=True)
    for file, data in plan.loose.items():
        (folder / file).write_bytes(data)
    folder.with_suffix(".txt").write_bytes(written(plan.loose_rows))
    if not plan.look:
        return f"Out of {folder} went {', '.join(plan.loose_gone)}. Whoever has copied them into the folder override takes them out there, too."
    return (f"What comes before a module is loaded can't come with a hak: the game shows it before it opens one. So these {len(plan.loose)} files are in {folder}. Whoever wants to see them copies them into the "
            "folder override of their Neverwinter Nights folder, and takes them out again for the game's own."
            + (f" What was there before and has gone: {', '.join(plan.loose_gone)}. Take that out of override, too." if plan.loose_gone else ""))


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
