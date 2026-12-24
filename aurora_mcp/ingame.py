"""Haks where the user's game finds them without a module: loose in its folder development, which a running game watches, or in every module through userpatch.ini. What was put there is
remembered, and only that is taken away again. What lies in development wins over everything, also in the toolset, which looks there only when it starts."""
import hashlib
import json
import re
import shutil
from pathlib import Path

from nwn import environ, erf

import hakbox
import settings

LIST = Path(__file__).resolve().parent / "agent_data" / "in_game.json"
MOST = 400e6
RULES = ("2da", "are", "git", "gic", "ifo", "ncs", "nss", "set")  # these belong to one module and would change the rules of all others
ENTRY = re.compile(r"[ \t]*PatchFile(\d+)[ \t]*=[ \t]*(.*?)[ \t]*", re.I)


def place(alias):
    return Path(environ.resolve_alias(getattr(environ.Alias, alias)))


def known():
    try:
        found = json.loads(LIST.read_text("utf-8"))
    except (OSError, ValueError):
        found = {}
    return {"loose": {}, "haks": [], "everywhere": {}, "made_ini": False, **found}


def remember(state):
    LIST.parent.mkdir(parents=True, exist_ok=True)
    partial = LIST.with_name(LIST.name + ".partial")
    partial.write_text(json.dumps(state, indent=1), "utf-8")
    partial.replace(LIST)


def mark(data):
    return hashlib.sha256(data).hexdigest()[:20]


def stems(haks):
    out = list(dict.fromkeys(hakbox.hak_path(hak).stem for hak in haks))
    for hak in out:
        hakbox.files_of(hakbox.hak_path(hak))  # says what there is if one is missing
    return out


# ---- the running game -----------------------------------------------------------------------
def loose(haks, order=()):
    """The files of these haks into development. order: the haks of the module, the first one wins, so that the game gets the version the module would use
    -> (names written, names left alone because they are the user's, haks)"""
    chosen, state, folder = stems(haks), known(), place("DEVELOPMENT")
    if (much := sum(hakbox.hak_path(hak).stat().st_size for hak in chosen)) > MOST:
        raise ValueError(f"These haks have {much / 1e6:.0f} MB, too much for loose files. Name only the hak you work on.")
    winner = {}
    for hak in reversed(list(dict.fromkeys([*(h.lower() for h in order), *chosen]))):
        winner |= {name.lower(): hak for name in hakbox.files_of(hakbox.hak_path(hak), missing=())}
    wanted = {name.lower() for hak in chosen for name in hakbox.files_of(hakbox.hak_path(hak))} - {hakbox.CREDITS}
    folder.mkdir(parents=True, exist_ok=True)
    written, theirs = [], []
    for hak in {winner[name] for name in wanted}:
        with hakbox.hak_path(hak).open("rb") as handle:
            archive = erf.Reader(handle)
            for name in archive.filenames:
                if name.lower() not in wanted or winner[name.lower()] != hak:
                    continue
                name, data = name.lower(), archive[name]
                target, mine = folder / name, state["loose"].get(name.lower())
                old = target.read_bytes() if target.is_file() else None
                if old is not None and (mine is None or mark(old) != mine[1]) and old != data:
                    theirs.append(name)  # somebody else put it there or changed it
                    continue
                if old is not None and mine is None:
                    continue  # the same, but not from here: it stays when the others go
                if old != data:
                    put(target, data)
                    written.append(name)
                state["loose"][name] = [hak, mark(data)]
    for name, (hak, sha) in list(state["loose"].items()):  # what a hak had before and has no more
        if name not in wanted and hak in chosen:
            gone(folder / name, sha)
            del state["loose"][name]
    state["haks"] = list(dict.fromkeys([*chosen, *state["haks"]]))
    remember(state)
    return sorted(written), sorted(theirs), chosen


def put(target, data):
    partial = target.with_name(target.name + ".partial")
    try:
        partial.write_bytes(data)
        partial.replace(target)
    except PermissionError:
        raise ValueError(f"The game is reading {target.name} just now. Try again in a moment.") from None
    finally:
        partial.unlink(missing_ok=True)


def gone(path, sha):
    """Takes a file away if it is still the one that was put there"""
    if path.is_file() and mark(path.read_bytes()) == sha:
        path.unlink()
        return True
    return False


def away():
    """-> (names taken away, names that somebody changed since, so they stay)"""
    state, folder = known(), place("DEVELOPMENT")
    taken = [name for name, (_, sha) in state["loose"].items() if gone(folder / name, sha)]
    stay = [name for name in state["loose"] if (folder / name).is_file()]
    remember({**state, "loose": {}, "haks": []})
    return taken, stay


def follow(path, order=()):
    """After a hak was written: what lies loose or is used everywhere gets the new files, too, unless the user took it away by hand -> what to say"""
    hak, state, said = path.stem, known(), []
    here = any((place("DEVELOPMENT") / name).is_file() for name, (its, _) in state["loose"].items() if its == hak)
    if hak in state["haks"] and here or settings.of("development") == "on":
        written, theirs, _ = loose([hak], order or state["haks"])
        said.append(f"{len(written)} files also went into the game's folder development, for a game that is running." + kept(theirs))
    if hak in state["everywhere"] and hak in [name.lower().removesuffix(".hak") for name in patches()[0]]:
        everywhere(hak)
        said.append("It is also in userpatch.ini: every module has the change from the next start of the game.")
    return "\n".join(said)


def kept(theirs):
    return f" Left alone, because they weren't put there by this tool: {', '.join(theirs[:12])}{' ...' if len(theirs) > 12 else ''}." if theirs else ""


def hiding(haks):
    """Files in development that differ from those of the module's haks: the toolset and the game would show them instead"""
    folder = place("DEVELOPMENT")
    there = {p.name.lower(): p for p in folder.iterdir() if p.is_file()} if folder.is_dir() else {}
    out = []
    for hak in haks if there else ():
        path = hakbox.hak_path(hak)
        if not path.is_file():
            continue
        with path.open("rb") as handle:
            archive = erf.Reader(handle)
            for name in archive.filenames:
                if (loose_one := there.pop(name.lower(), None)) and loose_one.read_bytes() != archive[name]:
                    out.append(name.lower())
    return sorted(out)


# ---- every module ---------------------------------------------------------------------------
def patches():
    """The haks in userpatch.ini, in their order -> ([names], its lines, the first and the last line of the part [Patch])"""
    path = place("HD0") / "userpatch.ini"
    lines = path.read_bytes().decode("cp1252", "replace").splitlines() if path.is_file() else []
    begin = next((n for n, line in enumerate(lines) if line.strip().lower() == "[patch]"), None)
    if begin is None:
        return [], lines, None, None
    end = next((n for n in range(begin + 1, len(lines)) if lines[n].lstrip().startswith("[")), len(lines))
    found = sorted((int(hit[1]), hit[2]) for line in lines[begin + 1:end] if (hit := ENTRY.fullmatch(line)))
    return [name for _, name in found], lines, begin, end


def write_patches(names, lines, begin, end):
    """Only the lines of the list change. They count up without a gap: the game stops at the first number that is missing"""
    new = [f"PatchFile{number:03}={name}" for number, name in enumerate(names)]
    if begin is None:
        lines = [*lines, *([""] if lines and lines[-1].strip() else []), "[Patch]", *new]
    else:
        inside = [line for line in lines[begin + 1:end] if not ENTRY.fullmatch(line)]
        lines = [*lines[:begin + 1], *new, *inside, *lines[end:]]
    put(place("HD0") / "userpatch.ini", ("\r\n".join(lines) + "\r\n").encode("cp1252", "replace"))


def everywhere(hak):
    hak = stems([hak])[0]
    source, state = hakbox.hak_path(hak), known()
    if rules := sorted({name.rpartition(".")[2].lower() for name in hakbox.files_of(source)} & set(RULES)):
        raise ValueError(f"{hak}.hak holds files of the kind {', '.join(rules)}. They belong to one module: in all others, and on servers, they would mix up the rules. "
                         "Only pictures, models and sounds are for every module. Make a hak with those alone.")
    target = place("PATCH") / source.name
    if target.resolve() != source.resolve():
        if target.is_file() and mark(target.read_bytes()) not in (state["everywhere"].get(hak), mark(source.read_bytes())):
            raise ValueError(f"{target} is there already and wasn't put there by this tool. Give your hak another name.")
        target.parent.mkdir(parents=True, exist_ok=True)
        put(target, source.read_bytes())
    names, *rest = patches()
    if hak not in [n.lower().removesuffix(".hak") for n in names]:
        fresh = not (place("HD0") / "userpatch.ini").is_file()
        write_patches([*names, hak], *rest)
        state["made_ini"] = state["made_ini"] or fresh
    state["everywhere"][hak] = mark(source.read_bytes())
    remember(state)
    return f"{hak}.hak counts in every module from the next start of the game (userpatch.ini). Haks of a module win over it, and the toolset doesn't look at it."


def nowhere():
    """Takes away the lines and copies that were put there -> names"""
    state, taken = known(), []
    for hak, sha in state["everywhere"].items():
        names, *rest = patches()
        left = [n for n in names if n.lower().removesuffix(".hak") != hak]
        if len(left) < len(names):
            write_patches(left, *rest)
            taken.append(hak)
        copy = place("PATCH") / f"{hak}.hak"
        if copy.resolve() != hakbox.hak_path(hak).resolve():
            gone(copy, sha)
    ini = place("HD0") / "userpatch.ini"
    if state["made_ini"] and ini.is_file() and ini.read_bytes().strip().lower() == b"[patch]":
        ini.unlink()
    remember({**state, "everywhere": {}, "made_ini": False})
    return taken


def told():
    """What is there now, in words"""
    state, out = known(), []
    there = {p.name.lower() for p in place("DEVELOPMENT").iterdir() if p.is_file()} if place("DEVELOPMENT").is_dir() else set()
    if mine := there & set(state["loose"]):
        out.append(f"In development: {len(mine)} files of {', '.join(state['haks'])}, put there by this tool. They count in every module, also in the toolset.")
    if theirs := sorted(there - set(state["loose"])):
        out.append(f"In development, from somebody else: {len(theirs)} files ({', '.join(theirs[:8])}{' ...' if len(theirs) > 8 else ''}).")
    names = patches()[0]
    if names:
        out.append(f"In every module (userpatch.ini): {', '.join(names)}. {seen(names)}")
    if settings.of("development") == "on":
        out.append("Every change of a hak goes into development at once (settings.txt).")
    return "\n".join(out) or "Nothing: development is empty, and there is no userpatch.ini."


def seen(names):
    """Did the game load them at its last start? Only its technical log is read, never the one with the talks"""
    log, ini = place("LOGS") / "nwengineLog.txt", place("HD0") / "userpatch.ini"
    if not log.is_file() or log.stat().st_mtime < ini.stat().st_mtime:
        return "The game wasn't started since."
    with log.open("r", encoding="utf-8", errors="replace") as lines:
        loaded = " ".join(line.lower() for line in lines if "KeyTable" in line)
    missing = [n for n in names if n.lower().removesuffix(".hak") not in loaded]
    return "The game's log of its last start doesn't name " + ", ".join(missing) + "." if missing else "The game loaded them at its last start."
