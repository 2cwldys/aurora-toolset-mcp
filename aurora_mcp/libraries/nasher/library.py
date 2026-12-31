"""nasher and the programs of neverwinter.nim, as their makers wrote them: what this library brings along. project.py knows how each command is asked for and what may not happen by itself"""
import project
import projects
from shelf import Library, Net, bench

here = Library(
    __file__, "1.0", "a module as a nasher project, for git and for teams that use nasher: make one, list its targets, compile, pack, unpack and install, and the programs of neverwinter.nim",
    words=r"\b(?:nasher(?:\.cfg)?|neverwinter\.nim|nwn_(?:gff|erf|tlk|script_comp|asm|key\w*|resman\w*|nwsync\w*|twoda|ssf)|build targets?)\b",
    online={"nim": Net("get nim", "get Nim and its C compiler, and the packages that nasher and neverwinter.nim need, to build both on this computer",
                       "The Aurora agent wants to get Nim with its C compiler (108 MB from nim-lang.org) and a few small packages from github.com, to build nasher and neverwinter.nim out of the copies in "
                       "submodules. That takes some minutes. All of it stays in the folder tools/nim. Is that all right?")},
    tries=[("make a nasher project of my module and tell me its targets", {"a project": lambda old, new: any((project.allowed.WORKSPACE / "git").glob("*/nasher.cfg"))})])


@here.tool(asks=("nim", lambda given: project.wants_programs(given["what"]) and project.NIM.lacks()), doing="nasher: {what}", whole=True)
def use_nasher(what: str, folder: str = ""):
    """nasher, which builds a module out of a folder of text files, and the programs of neverwinter.nim.

    what: "make a project of my module", "targets", "compile", "pack", "pack haks", "unpack", "unpack D:\\\\their.mod", "install", "add a target rules: rules.hak from src/rules/**", "help pack",
    or a program with its words: "nwn_gff -i area.are -k json".
    folder: the project, where its nasher.cfg lies. Empty: that of the open module.
    pack writes the file into the project, install copies it to the game's folder too. A file that is there already is replaced only with "over it" in what: ask the user first.
    unpack keeps what somebody changed in the folder since. It never commits, never changes the branch, and starts no game and no server."""
    return project.answer(what, folder, bench)


projects.HAS.append({"nim": lambda: not (project.NIM.lacks() or project.NIM.it.unfit())})
projects.USES.append({"nasher": project.uses, "neverwinter.nim": project.uses_programs})
