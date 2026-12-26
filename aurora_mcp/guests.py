"""Blueprints that are only guests in a hak.

What is made while no module is open, or before its hak is in the module, has nowhere else to go. So its blueprint lies in the hak, where those find it, too, who add that hak by hand. As soon as the hak is in
a module, the blueprint goes on into the module itself: only there it can be opened and changed. And it leaves the hak, for the game looks into the haks first (nwn.wiki, "Content Load Order"): with a copy left in
there, a sword would be sold and found as it was once made, whatever became of it since.

What a hak had before is no guest, and what somebody put into it themselves isn't either: other modules may count on it. Who is one stands in a folder for each hak, as a copy of what the hak has: NAME while it waits
there, NAME.way while it is in neither of both, and NAME.left if the module has it and only the hak couldn't let go of it, for the toolset or the game has it open. NAME.over is the one of the module that it was made
from: it takes the place of that one, but not of one that somebody changed since."""
import contextlib
import re
from pathlib import Path

import footprint
import hakbox
from hakfile import Hak

ROOM = Path(__file__).resolve().parent / "agent_data" / "guests"
BLUEPRINT = re.compile(r"\w+\.ut[cdeimpstw]")
WAITS, ON_ITS_WAY, MAY_GO = STATES = "", ".way", ".left"
OVER = ".over"
SOUGHT = re.compile(r"\w+\.(?:ut[cdeimpstw]|ncs|dlg)")  # what the game looks for by its name while it runs


def known(hak, *states):
    """{file: the copy of it} of the guests of a hak in these states"""
    folder = ROOM / hakbox.own_name(hak)
    return {path.name.removesuffix(state): path for state in states for path in sorted(folder.glob(f"*.ut?{state}"))} if folder.is_dir() else {}


def note(hak, file, state=None, data=b"", over=None):
    """How it stands with a guest from now on. None: it is none any more. over: the one of the module that it was made from"""
    room = ROOM / hakbox.own_name(hak)
    for ending, words in ((state, data), (OVER, over)):
        if ending is not None and words is not None:
            room.mkdir(parents=True, exist_ok=True)
            (room / f"{file}{ending}").write_bytes(words)
    for old in (*STATES, OVER):
        if old != state and (old != OVER or state in (None, MAY_GO)):
            (room / f"{file}{old}").unlink(missing_ok=True)


def inside(hak, state):
    """{file: bytes} of those in this state that the hak has as they are written down. Who was changed in there since, or taken out, is no guest any more"""
    copies = {file: path.read_bytes() for file, path in known(hak, state).items()}
    for file, data in [*copies.items()]:
        if Hak(hakbox.hak_path(hak)).get(file) != data:
            note(hak, file)
            del copies[file]
    return copies


def waiting(hak):
    """{file: bytes} of those that are not in a module yet"""
    return inside(hak, WAITS) | {file: path.read_bytes() for file, path in known(hak, ON_ITS_WAY).items()}


def due(hak, own):
    """{file: bytes} of those that belong into the module that has this hak. own: {file: bytes} of that module. One that it has already stays, unless the guest was made from it and nobody changed it since"""
    over = {file: path.read_bytes() for file, path in known(hak, OVER).items()}
    return {file: data for file, data in waiting(hak).items() if file not in own or file in over and footprint.same(over[file], own[file])}


def sorted_out(haks, own):
    """([those of these haks that are due], [those that aren't, for the module has another one that stays])"""
    come, stay = set(), set()
    for hak in haks:
        its = due(hak, own)
        come |= {*its}
        stay |= {file for file, data in waiting(hak).items() if file not in its and not footprint.same(data, own[file])}
    return sorted(come), sorted(stay - come)


def put(hak, files, backups=None, own=None):
    """hakbox.write for what is made before the hak is in a module: the new blueprints among the files are guests there. own: {file: bytes} of the module that is open -> (the path of the hak, is it new)"""
    older, own = {*hakbox.files_of(hakbox.hak_path(hak), missing=())} - {*known(hak, *STATES)}, own or {}
    path, fresh = hakbox.write(hak, files, backups=backups)
    for file in map(str.lower, files):
        if BLUEPRINT.fullmatch(file) and file not in older:
            data = Hak(path)[file]
            note(hak, file, MAY_GO if file in own and footprint.same(data, own[file]) else WAITS, data, own.get(file))
    return path, fresh


def leave(hak, files=None, backups=None):
    """hakbox.write for a hak that comes into a module now: its guests go out of it -> the same, or None if there is nothing to write"""
    going, gone = inside(hak, WAITS), inside(hak, MAY_GO)
    if not (files or going or gone):
        return None
    done = hakbox.write(hak, files or {}, [file for file in (*going, *gone) if file not in (files or {})], backups)
    for file in (*going, *gone):
        note(hak, file, ON_ITS_WAY if file in going else None, going.get(file))
    return done


def arrived(hak, files):
    """These are in the module itself now"""
    for file, data in waiting(hak).items():
        if file in files:
            note(hak, file, MAY_GO if file in known(hak, WAITS) else None, data)


def back(hak, backups=None):
    """The hak didn't come into the module after all, so those who left it come back. If something has it open, they stay on their way and go along the next time"""
    if away := {file: path.read_bytes() for file, path in known(hak, ON_ITS_WAY).items()}:
        with contextlib.suppress(OSError, ValueError):
            put(hak, away, backups)


def outdone(haks, own):
    """What to say about files of a module that the game never takes, for one of its haks has another one of that name -> [str]. haks: those of the module, the highest first, own: {file: bytes} of it"""
    said, seen = [], set()
    for hak in haks:
        path = hakbox.hak_folder() / f"{hak}.hak"
        both = {file for file in {*own}.intersection(hakbox.files_of(path, missing=())) - seen if SOUGHT.fullmatch(file)}
        seen |= both
        there, going = Hak(path) if both else {}, known(hak, MAY_GO)
        others = sorted(file for file in both if not footprint.same(there[file], own[file]))
        for some, goes in (([file for file in others if (file in going) == goes], goes) for goes in (True, False)):
            if some:
                listed = ", ".join(some[:12]) + (f" and {len(some) - 12} more" if len(some) > 12 else "")
                said.append(f"{hak}.hak still has {listed} as it was before. The game looks there first, until the toolset was closed once." if goes else
                            f"LOOK: {hak}.hak has {listed}, too, and the game looks there first. " + ("What stands in an area already stays as it is there. " if any(map(BLUEPRINT.fullmatch, some)) else "") + (
                                f"To let the module's count: close_toolset, make_hak({hak!r}, remove={some[:12]}), open_module. Ask first, for another module may need it." if hakbox.ours(path) else
                                "That hak isn't yours to change: give the module's another name (edit_blueprint with copy_of)."))
    return said


def free(path):
    """Whether no program has this file open. Windows gives nobody else a name for it until then"""
    with contextlib.suppress(OSError):
        path.rename(path)
        return True
    return False


def let_go(backups=None):
    """Takes those out of the haks whom a module has by now. A hak that the toolset or the game has open keeps them until the next time"""
    for hak in [folder.name for folder in ROOM.iterdir()] if ROOM.is_dir() else ():
        if (gone := inside(hak, MAY_GO)) and free(hakbox.hak_path(hak)):
            with contextlib.suppress(OSError, ValueError, RuntimeError):
                hakbox.write(hak, {}, [*gone], backups)
                for file in gone:
                    note(hak, file)
