"""What a wish about a nasher project means, and the call of nasher for it. nasher itself is the one in submodules/, built by tools/extra_nim.py: its commands and their help are read from there, and none of it is
written here a second time.

nasher asks people in a terminal, may start the game, may change the branch in git, and takes the programs it calls from a file in the folder. Nobody sits at a terminal here, and a folder may come from anybody.
So each call says all of that itself (safe)."""
import re
import shlex
import time
from pathlib import Path

import allowed
import fetching
import gitfolder
import modfile
from nwn import environ

NIM = fetching.Fetched("nim", net="nim")
STARTS = ("serve", "play", "test")  # these start the game or a server
MOST = 6000  # letters of an answer
BY_HAND = {"nssCompiler": "nwn_script_comp", "erfUtil": "nwn_erf", "gffUtil": "nwn_gff", "tlkUtil": "nwn_tlk"}
NEW = re.compile(r"^\s*(?:please\s+)?(?:make|create|start|begin|init(?:iali[sz]e)?|turn|save)\b.*\b(?:project|nasher|package)\b", re.I)
TARGET = re.compile(r"^\s*(?:please\s+)?add\s+(?:a\s+)?(?:new\s+)?target\s+\"?(?P<name>[\w-]{1,32})\"?\s*[:,]?\s*(?P<file>[\w $.-]+\.(?:mod|hak|erf|tlk))\s+(?:from|of|out of|with)\s+(?P<sources>.+?)\s*$", re.I)
WISHES = (("help", r"^\s*(?:help|how does|what does)\b"), ("unpack", r"\b(?:unpack|take (?:it |them )?(?:apart|in)|extract)\b"), ("install", r"\binstall\b"), ("pack", r"\b(?:pack|build|release)\b"),
          ("compile", r"\bcompil\w+\b"), ("convert", r"\bconvert\b"), ("list", r"^\s*$|\b(?:targets?|list|show|status|what is in it)\b"))
OVER = re.compile(r"\b(?:over (?:it|the old one|them)|overwrite|replace (?:it|the old one))\b", re.I)
FULL = re.compile(r"^(?:[A-Za-z]:[\\/]|[\\/]|~|\$)")
FILLERS = {"the", "a", "an", "my", "it", "all", "everything", "target", "targets", "module", "project", "with", "nasher", "please", "and", "of", "to", "into", "file", "scripts", "script", "over", "old", "one", "them",
           "overwrite", "replace", "game", "in", "for", "from", "me", "now", "again", "clean", "group", "folder", "this", "its", "do", "does", "how", "what", "is", "just", "only"}


def program_asked(what):
    """[nwn_gff, its words], if that is what somebody wrote, or []"""
    if not re.match(r"\s*nwn_\w+\b", what):
        return []
    try:
        return [word.strip("\"'") for word in shlex.split(what, posix=False)]
    except ValueError as err:
        raise ValueError(f"A quotation mark is missing in {what!r} ({err}).") from None


def wish(what):
    """Which command is meant, or "" """
    if (first := re.match(r"\s*(?:nasher\s+)?(\w+)", what)) and first[1].lower() in STARTS:
        return first[1].lower()
    return next((name for name, words in WISHES if re.search(words, what, re.I)), "")


def wants_programs(what):
    """Whether nasher or one of the others has to be there for it. A project is made, and a target added, without them"""
    return not (NEW.search(what) or TARGET.match(what) or wish(what) in STARTS)


def answer(what, folder, bench):
    if NEW.search(what):
        return made(folder, bench)
    if hit := TARGET.match(what):
        return added(home_of(folder, bench, True), **hit.groupdict())
    asked, command = program_asked(what), wish(what)
    if command in STARTS:
        raise ValueError(f"nasher {command} would start the game or a server, and that is the user's own doing. \"install\" puts the module where the game finds it. Nothing was started.")
    if not asked and not command:
        raise ValueError(f"What shall nasher do? I didn't find it in {what!r}. Say targets, compile, pack, unpack, install, help, or a program such as nwn_gff with its words. Nothing was done.")
    if waits := ready():
        return waits
    if asked:
        return own_program(asked, folder, bench)
    if command == "help":
        topic = next((word for word in re.findall(r"[a-z]+", what.lower()) if word not in FILLERS and word != "help"), "")
        return said(NIM.it.ask("nasher", *[topic][:bool(topic)], "--help", "--no-color"))
    return ran(command, what, home_of(folder, bench, command != "list"))


def ready():
    """"" if the programs are here, and built from what lies in submodules/ now. Else what to tell the user until then"""
    if not (NIM.download or NIM.lacks() or NIM.it.unfit()) and NIM.it.stale():  # Dependabot brought a newer one
        NIM.download = fetching.Download(NIM.it)
    return NIM.meanwhile()


def home_of(folder, bench, write):
    """The folder of the project, if the user has allowed it"""
    if folder:
        there = allowed.opened(folder, write, True) if FULL.match(folder) else allowed.WORKSPACE / "git" / folder
    elif session := bench.open_now():
        there = gitfolder.place_of("", session.module, write)
    else:
        raise ValueError("Which project? Say its folder, or open_module first. Nothing was done.")
    if not (there / "nasher.cfg").is_file():
        raise ValueError(f"There is no nasher.cfg in {there}, so it is no nasher project. use_nasher(\"make a project of my module\") makes one of the open module. Nothing was done.")
    return there


def made(folder, bench):
    """The open module as a project. The files are those of the folder for git, so both ways go together"""
    if not bench.open_now():
        raise ValueError("Of which module? open_module first. Nothing was written.")
    module = bench.saved_one("")
    place = gitfolder.place_of(folder, module, True)
    with open(module, "rb") as file:
        told = gitfolder.saved(module, modfile.read(file).files, place, nasher=True)
    return f"{told}\nIts nasher.cfg has one target, \"default\": {module.stem.removesuffix('_agent')}.mod. use_nasher(\"pack\") builds it, use_nasher(\"add a target rules: rules.hak from src/rules\") adds one."


def config(there):
    return (there / "nasher.cfg").read_text("utf-8-sig", "replace")


def added(there, name, file, sources):
    """One more target at the end of nasher.cfg. All that stands there stays as it is"""
    text = config(there)
    if re.search(rf'(?m)^\s*name\s*=\s*"{re.escape(name)}"', text):
        raise ValueError(f"There is a target {name} already. Nothing was written.")
    patterns = [one.strip().strip("\"'").replace("\\", "/") for one in re.split(r"\s*(?:;|\band\b|,(?![^{]*\}))\s*", sources) if one.strip()]
    patterns = [one if re.search(r"[*?{]|\.\w+$", one) else f"{one.rstrip('/')}/**" for one in patterns]  # "from src/rules" is all that lies there
    if odd := [one for one in patterns if FULL.match(one) or ".." in one.split("/") or '"' in one]:
        raise ValueError(f"{odd[0]} lies outside of the project. A target takes files from its own folder, such as src/rules. Nothing was written.")
    lines = ["", "[target]", f'name = "{name}"', f'file = "{file.strip()}"', "", "  [target.sources]", *(f'  include = "{one}"' for one in patterns)]
    (there / "nasher.cfg").write_text(text.rstrip() + "\n" + "\n".join(lines) + "\n", "utf-8", newline="\n")
    some = sorted({path for one in patterns for path in there.glob(one if "{" not in one else one.split("{")[0] + "*") if path.is_file()})
    return f"The target {name} is in {there / 'nasher.cfg'}: {file.strip()} from {', '.join(patterns)}. " + (f"{len(some)} file{'s are' if len(some) != 1 else ' is'} there for it now." if some else "No file lies there yet.") + f" use_nasher(\"pack {name}\") builds it." + also(text, name, patterns)


def also(text, name, patterns):
    """The module takes all of src by itself. What goes into a hak lies there as well, and would be in both. Not below [package.sources]: each target inherits that, and the hak would be empty"""
    first = next(iter(targets(text)), ("",))[0]
    if not first or not re.search(r'(?m)^\s*include\s*=\s*"src/\*\*/\*"', text) or not any(one.startswith("src/") for one in patterns):
        return ""
    return f"\nThe target {first} takes all of src, so it has these files, too. If the user wants them only in {name}, these two lines go below the file = line of {first} in nasher.cfg:\n  [target.sources]\n  exclude = \"{patterns[0]}\""


def targets(text):
    """[(name, its groups)] in the order of nasher.cfg"""
    out = []
    for part in re.split(r"(?mi)^\s*\[target\]\s*$", text)[1:]:
        if name := re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', part):
            out.append((name[1], re.findall(r'(?m)^\s*group\s*=\s*"([^"]+)"', part)))
    return out


def outside_of(there):
    """Each path in nasher.cfg that leads out of the project, and that the user hasn't allowed. Somebody else may have written that file"""
    out = []
    for value in re.findall(r'=\s*"([^"\n]+)"', config(there)):
        value = re.split(r"[*?{\[](?!\w+\})", value)[0] if "$" not in value else value
        if "$" in value.replace("$target", "").replace("${target}", "") and not re.search(r"\$\{?([\w-]+)", value)[1] in re.findall(r'(?m)^\s*"?([\w-]+)"?\s*=', config(there)):
            out.append(value)  # it comes from the environment, and nobody sees here where it leads
        elif (FULL.match(value) and "$" not in value or ".." in re.split(r"[\\/]", value)) and not allowed.may(there / value, True):
            out.append(value)
    return list(dict.fromkeys(out))


def safe(there, command, over):
    """What each call says itself, whatever a file in the folder says: see the top"""
    bins = NIM.it.home / "bin"
    words = [*(f"--{key}:{bins / f'{name}.exe'}" for key, name in BY_HAND.items()), "--branch:", "--removeDeleted:false", "--useModuleFolder:false", "--onMultipleSources:error", "--no-color", "--default"]
    if command in ("pack", "install"):
        words += [f"--overwritePackedFile:{'always' if over or command == 'pack' else 'default'}", f"--overwriteInstalledFile:{'always' if over else 'never'}", "--abortOnCompileError:true"]
    return words


def around():
    """Where the game and the user's folder for it are, so that nasher doesn't have to guess"""
    return {"NWN_ROOT": str(environ.get_install_directory()), "NWN_HOME": str(environ.resolve_alias(environ.Alias.HD0))}


def ran(command, what, there):
    known, over = targets(config(there)), bool(OVER.search(what))
    if away := outside_of(there):
        raise allowed.NotAllowed(f"nasher.cfg in {there} leads to places outside of the project: {', '.join(away[:5])}. Show that to the user. They can allow such a folder in {allowed.FILE}. Nothing was done.")
    words = [word.strip(",.;:\"'") for word in re.findall(r"\"[^\"]+\"|\S+", what)]
    files = [word for word in words if re.search(r"\.(?:mod|hak|erf|tlk|nss)$", word, re.I)]
    names = {name.lower(): name for name, groups in known for name in (name, *groups)}
    some = [names[word.lower()] for word in words if word.lower() in names]
    if odd := [word for word in words if word.lower() not in names and word not in files and word.lower() not in FILLERS and not any(re.fullmatch(pattern, word, re.I) for _, pattern in WISHES[1:])]:
        raise ValueError(f"There is no target {odd[0]!r} in {there / 'nasher.cfg'}. It has: {', '.join(name for name, _ in known)}. Nothing was done.")
    if re.search(r"\b(?:all|everything) targets\b|\ball\b", what, re.I) and not some and command != "unpack":
        some = ["all"]
    more = [f"--file:{allowed.opened(file) if FULL.match(file) else file}" for file in files]
    if re.search(r"\bclean\b", what, re.I) and command != "unpack":
        more.append("--clean")
    before = {path: stamp(path) for path in there.rglob("*") if path.is_file() and ".git" not in path.parts}
    texts = {path: path.read_bytes() for path in before if path.suffix.lower() in KEPT and ".nasher" not in path.parts} if command == "unpack" else {}
    done = NIM.it.ask("nasher", command, *some, *more, *safe(there, command, over), folder=there, more=around())
    told = in_whole_lines(said(done))
    if command == "install" and "already exists" in told and not over:
        told += "\nOne with that name is in the game's folder already, and it stayed as it is. Ask the user whether it may be replaced. After their yes: use_nasher(\"install over it\")."
    told += replaced(there, texts)
    before |= {path: stamp(path) if path.read_bytes() == data else None for path, data in texts.items() if path.is_file()}  # written anew it may say the same, and something else within one tick of the clock
    return "\n".join([told, *(changed(there, before) if command in ("pack", "unpack", "convert") else [])])


KEPT = (".json", ".nss", ".2da", ".nwnt", ".txt", ".ini", ".cfg")


def replaced(there, texts):
    """What an unpack has written over, kept beside it. nasher holds on to what somebody changed here only until the next pack: after that it counts as handed on, and theirs takes its place"""
    lost = {path: data for path, data in texts.items() if not path.is_file() or path.read_bytes() != data}
    if not lost:
        return ""
    place = there / ".nasher" / "replaced" / time.strftime("%Y-%m-%d %H-%M-%S")
    for path, data in lost.items():
        (to := place / path.relative_to(there)).parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(data)
    return f"\nHow {'this file was' if len(lost) == 1 else f'these {len(lost)} files were'} before lies in {place}. Tell the user, if they have changed something there themselves."


WIDE = 65  # nasher breaks its lines there, also in the middle of a path


def in_whole_lines(text):
    """What nasher says without its line breaks: a path in two pieces is of no use to anybody"""
    out, last = [], ""
    for one in text.split("\n"):
        if out and one.startswith("... "):
            begins = [hit.end() for hit in re.finditer(" ", last)][:2]  # behind "Prompt:", "Compile Error:" or "..."
            in_a_path = re.search(r"[\\/]\S*$", out[-1]) and WIDE in (len(last) - at for at in begins)
            out[-1] += ("" if in_a_path else " ") + one[4:]
        else:
            out.append(one)
        last = one
    return "\n".join(out)


def stamp(path):
    """When it was written, and how long it is. The clock of Windows stands still for up to 16 ms, so the time alone doesn't tell"""
    return (seen := path.stat()).st_mtime_ns, seen.st_size


def changed(there, before):
    """What is new or another one in the folder now, seen with our own eyes: nasher says what it wanted to do"""
    now = {path: stamp(path) for path in there.rglob("*") if path.is_file() and not {".git", ".nasher"} & {*path.relative_to(there).parts}}
    new, other = [path for path in now if path not in before], [path for path in now if path in before and before[path] != now[path]]
    name = lambda some: gitfolder.some([path.relative_to(there).as_posix() for path in some])
    lines = [f"{words}: {len(some)} ({name(some)})" for words, some in (("New in the folder", new), ("Changed in the folder", other)) if some] or ["Nothing in the folder is different from before."]
    return [*lines, *([f"These are in unknown/, for no rule in nasher.cfg says where they belong: {name(lost)}"] if (lost := [path for path in new if path.relative_to(there).parts[0] == "unknown"]) else [])]


def own_program(words, folder, bench):
    """One of neverwinter.nim, with the words that its makers gave it. Each path among them has to be one that the agent may use"""
    name, *rest = words
    if name not in (names := [one for one in NIM.it.programs() if one != "nasher"]):
        raise ValueError(f"neverwinter.nim has no {name}. It has: {', '.join(names)}. Nothing was done.")
    where = home_of(folder, bench, True) if folder else allowed.WORKSPACE
    for word in rest:
        path = re.sub(r"^--?[\w-]+[=:](?=.*[\\/])", "", word)
        if FULL.match(path) or ".." in re.split(r"[\\/]", path):
            allowed.opened(path if FULL.match(path) else where / path, True)
    return said(NIM.it.ask(name, *rest, folder=where, more=around()))


def said(done):
    """What a program said, with the end of it if that is long: there stands what became of it"""
    text = re.sub(r"\x1b\[[\d;]*m", "", "\n".join(one.strip() for one in (done.stdout or "", done.stderr or "") if one.strip()))
    text = text if len(text) <= MOST else f"… {len(text) - MOST} letters before that …\n{text[-MOST:]}"
    if done.returncode:
        raise ValueError(f"It stopped with a fault:\n{text or f'number {done.returncode}, without a word'}")
    return text or "Done. It said nothing."


def uses():
    return "use_nasher makes a project of the open module, lists its targets, compiles, packs, unpacks and installs. " + here_now()


def uses_programs():
    return "look_up(\"gff.nim\", where=\"formats\"), the test of our compiler, and use_nasher(\"nwn_gff -i area.are -k json\") runs any of its programs. " + here_now()


def here_now():
    if why := NIM.it.unfit():
        return why
    return f"Not built yet: with the user's yes that takes {NIM.costs()}" if NIM.lacks() else f"Built here from the copy in submodules, with Nim {NIM.it.version()}"
