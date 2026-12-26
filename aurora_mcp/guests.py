"""Blueprints that are only guests in a hak.

What is made while no module is open, or before its hak is in the module, has nowhere else to go. So its blueprint lies in the hak, where those find it, too, who add that hak by hand. As soon as the hak is in
a module, the blueprint goes on into the module itself: only there it can be opened and changed. And it leaves the hak, for the game looks into the haks first (nwn.wiki, "Content Load Order"): with a copy left in
there, a sword would be sold and found as it was once made, whatever became of it since.

What a hak had before is no guest, and what somebody put into it themselves isn't either: other modules may count on it. Who is one stands in a folder for each hak, as a copy of what the hak has: NAME while it waits
there, NAME.way while it is in neither of both, and NAME.left if the module has it and only the hak couldn't let go of it, for another program has it open, such as the game. NAME.over is the one of the module that it was
made from: it takes the place of that one, but not of one that somebody changed since.

NAME.home is one that lives in a module and nowhere else, as it was made. Its shape, pictures and sounds are still in the hak, and so a second module with that hak has all of it but the blueprint. NAME.with says which
module and which files those are: whoever takes the hak there is told, and has it with one call, see elsewhere. The one that somebody changed in its module since comes from there, see store.lent."""
import contextlib
import json
import re
from pathlib import Path

import footprint
import hakbox
import parcel
from hakfile import Hak

ROOM = Path(__file__).resolve().parent / "agent_data" / "guests"
BLUEPRINT = re.compile(r"\w+\.ut[cdeimpstw]")
WAITS, ON_ITS_WAY, MAY_GO, HOME = STATES = "", ".way", ".left", ".home"
OVER, WITH = ".over", ".with"
SOUGHT = re.compile(r"\w+\.(?:ut[cdeimpstw]|ncs|dlg)")  # what the game looks for by its name while it runs


def known(hak, *states):
    """{file: the copy of it} of the guests of a hak in these states"""
    folder = ROOM / hakbox.own_name(hak)
    return {path.name.removesuffix(state): path for state in states for path in sorted(folder.glob(f"*.ut?{state}"))} if folder.is_dir() else {}


def about(hak, file):
    """{"module": the name of the one that it lives in, "files": [those of the hak that belong to it]}, as far as it is known"""
    with contextlib.suppress(OSError, ValueError):
        return json.loads((ROOM / hakbox.own_name(hak) / f"{file}{WITH}").read_text("utf-8"))
    return {}


def note(hak, file, state=None, data=b"", over=None, **known_too):
    """How it stands with a guest from now on. None: it is none any more. over: the one of the module that it was made from. known_too: what else is known of it by now, see about"""
    room, more = ROOM / hakbox.own_name(hak), about(hak, file) | {key: value for key, value in known_too.items() if value}
    for ending, words in ((state, data), (OVER, over), (WITH, json.dumps(more).encode() if more else None)) if state is not None else ():
        if words is not None:
            room.mkdir(parents=True, exist_ok=True)
            (room / f"{file}{ending}").write_bytes(words)
    for old in (*STATES, OVER, WITH):
        if old != state and (old not in (OVER, WITH) or state is None or old == OVER and state in (MAY_GO, HOME)):
            (room / f"{file}{old}").unlink(missing_ok=True)


def belonging(files):
    """Those of these files that show or sound. Tables are common to all things of a hak"""
    return [file.lower() for file in files if not BLUEPRINT.fullmatch(file.lower()) and not file.lower().endswith(".2da")]


def inside(hak, state):
    """{file: bytes} of those in this state that the hak has as they are written down. Who was changed in there since, or taken out, is no guest any more"""
    copies = {file: path.read_bytes() for file, path in known(hak, state).items()}
    for file, data in [*copies.items()]:
        if (there := Hak(hakbox.hak_path(hak)).get(file)) != data:
            note(hak, file, HOME if state == MAY_GO and there is None else None, data)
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
    older, own = {*hakbox.files_of(hakbox.hak_path(hak), missing=())} - {*known(hak, WAITS, ON_ITS_WAY, MAY_GO)}, own or {}
    path, fresh = hakbox.write(hak, files, backups=backups)
    for file in map(str.lower, files):
        if BLUEPRINT.fullmatch(file) and file not in older:
            data, home = Hak(path)[file], known(hak, HOME).get(file)
            note(hak, file, MAY_GO if file in own and footprint.same(data, own[file]) else WAITS, data, own.get(file) or home and home.read_bytes(), files=belonging(files))
    return path, fresh


def leave(hak, files=None, backups=None):
    """hakbox.write for a hak that comes into a module now: its guests go out of it -> the same, or None if there is nothing to write"""
    going, gone = inside(hak, WAITS), inside(hak, MAY_GO)
    if not (files or going or gone):
        return None
    done = hakbox.write(hak, files or {}, [file for file in (*going, *gone) if file not in (files or {})], backups)
    for file, data in (going | gone).items():
        note(hak, file, ON_ITS_WAY if file in going else HOME, data)
    return done


def arrived(hak, files, module=""):
    """These are in the module itself now. module: its name"""
    for file, data in waiting(hak).items():
        if file in files:
            note(hak, file, MAY_GO if file in known(hak, WAITS) else HOME, data, module=module)


def at_home(hak, blueprints, belong, module):
    """These come into the module itself, and never were guests. belong: {blueprint: [the files that were made with it]}, which are in the hak now"""
    for file, data in blueprints.items():
        if BLUEPRINT.fullmatch(file):
            its = belonging(belong.get(file, ()))
            note(hak, file, HOME if its else None, data, module=module, files=its)


def back(hak, backups=None):
    """The hak didn't come into the module after all, so those who left it come back. If something has it open, they stay on their way and go along the next time"""
    if away := {file: path.read_bytes() for file, path in known(hak, ON_ITS_WAY).items()}:
        with contextlib.suppress(OSError, ValueError):
            put(hak, away, backups)


def elsewhere(hak, own=()):
    """{file: (bytes, the name of the module)} of the blueprints that live in other modules, while all that belongs to them is in this hak. own: the files of the module that asks. One that the hak has itself is no
    matter: every module with that hak has it"""
    there = {*hakbox.files_of(hakbox.hak_path(hak), missing=())}
    return {file: (path.read_bytes(), its.get("module", "")) for file, path in known(hak, HOME).items() if file not in there and file not in own and there.intersection((its := about(hak, file)).get("files", ()))}


def at_hand(hak, own):
    """{file: bytes} that whoever makes something for this hak goes by: own, those of the module that is open. While none is, the blueprints that live in one, as they were made: who makes one of them once more
    means that one, and it keeps its number"""
    return own or {file: data for file, (data, _) in elsewhere(hak).items()}


def few(names, most=8):
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def called(there):
    """{what people call it: [files]} of these, {file: (bytes, module)}. One whose name would be taken for several goes by its file name"""
    out = {}
    for file, (data, _) in there.items():
        title = " ".join(parcel.title(data).split())
        out.setdefault(title if title and not re.search(r"[,;>\"]", title) else file[:-4], []).append(file)
    return out


def told_of(hak, own, module=""):
    """What whoever takes this hak into a module has to know: what else is in it, and how to have it there, too. module: the name of that one, for what somebody threw out of it themselves is no news"""
    there = {file: one for file, one in elsewhere(hak, own).items() if one[1] != module}
    if not there:
        return ""
    name, names, homes = hakbox.hak_path(hak).stem, [*called(there)], [*dict.fromkeys(one for _, one in there.values() if one)]
    return (f"{name}.hak also has what belongs to {few(names)}, made for {few(homes, 3) or 'other modules'}. No blueprint of {'it' if len(names) == 1 else 'them'} is in this module. To "
            f"have {'it' if len(names) == 1 else 'some of them'} here, too: store(\"take\", \"{name} > {', '.join(names[:3])}\"){f', or all of them with \"{name} > everything\"' if len(names) > 3 else ''}.")


def whose(haks, own, what, endings, part=False):
    """A line for whoever asks for something by its name that lives in another module, while one of these haks has all that belongs to it, or "". endings: of the kinds that would do, such as utp. part: every
    name with these words in it counts"""
    said, out = " ".join(str(what).lower().split()), []
    for hak in haks if said else ():
        there = {file: one for file, one in elsewhere(hak, own).items() if file[-3:] in endings}
        if hits := {name: files for name, files in called(there).items() if any(said in one if part else said == one for one in (name.lower(), *(file[:-4] for file in files)))}:
            names, homes = [*hits], [*dict.fromkeys(there[file][1] for files in hits.values() for file in files if there[file][1])]
            one = len(names) == 1
            out.append(f"{few(names)} {'was' if one else 'were'} made for {few(homes, 3) or 'another module'}, and only what belongs to {'it' if one else 'them'} is in {hak}.hak. "
                       f"store(\"take\", \"{hak} > {', '.join(names[:3])}\") brings {'it' if one else 'them'} into this module. ")
    return "".join(out)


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
                for file, data in gone.items():
                    note(hak, file, HOME, data)
