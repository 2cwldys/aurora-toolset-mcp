"""The other people's projects in submodules/, read as they lie there: which there are (.gitmodules), what each is for (submodules/README.md), what it needs (its own package.json, .nimble, .csproj, pyproject.toml),
whether that is on this computer, and what its makers wrote about it (its .md files). Nothing of it is written down here a second time, so an update of a submodule, or a new one, is known at once."""
import json
import re
import shutil
import tomllib
from pathlib import Path
from typing import NamedTuple

import lookup
import papers
import reference
from shelf import Hook, Place

HAS = Hook("projects.HAS")  # a program that a library keeps for itself, and whether it is there: {"nim": function}. It is not in the PATH of the computer
USES = Hook("projects.USES")  # what a library does with one: {"anvil": 'look_up(..., where="anvil"), and nwnx_server("make an Anvil plugin called ...")'}
PROGRAMS = {"node": "https://nodejs.org", "dotnet": "https://dotnet.microsoft.com/download", "nim": "https://nim-lang.org/install.html", "python": "https://python.org", "cargo": "https://rustup.rs"}
OWN = {"smak": 'make_placeable and all tools that take a model take .fbx and .obj through it; repair_model lays a picture around one', "moonglow-toolset": 'look_up(..., where="moonglow")',
       "neverwinter.nim": 'look_up("gff.nim", where="formats"), and the test of our compiler', "NWNEEGameData": 'look_up(..., where="game"), "campaigns" or "tables"', "nwscript_utility_scripts": 'look_up(..., where="utility")',
       "ES": "finds the game's folders", "hex": "speak instead of typing, as a finished program", "rust-blender-mcp": "a server of its own beside this one",
       "baku": "a server of its own beside this one", "nwnexplorer": "only to be read"}
DEEP, MANY = 3, 60  # so many folders down stand the papers, and so many of one project are read


class Project(NamedTuple):
    name: str
    url: str
    about: str     # from the table in submodules/README.md
    license: str
    here: bool


def text_of(path):
    try:
        return path.read_text("utf-8-sig", "replace")
    except OSError:
        return ""


def all_of():
    """[Project], as .gitmodules says it"""
    home, said = reference.HOME, {}
    for cells in re.findall(r"(?m)^\| \[([^\]]+)\]\([^)]*\)(.*?) \| (.+?) \| ([^|\n]+) \|$", text_of(home / "README.md")):
        said.setdefault(cells[0].lower(), (papers.plain(cells[2]), papers.plain(cells[3])))
    out = []
    for part in re.split(r"(?m)^\[submodule ", text_of(home.parent / ".gitmodules"))[1:]:
        given = dict(re.findall(r"(?m)^\s*(\w+)\s*=\s*(.+?)\s*$", part))
        name = given.get("path", "").rsplit("/", 1)[-1]
        folder = home / name
        out.append(Project(name, given.get("url", "").removesuffix(".git"), *said.get(name.lower(), ("", "")), folder.is_dir() and any(folder.iterdir())))
    return out


def needs(name):
    """[(program, version, for what)] that this project asks for in its own files, and [what else it takes in, by name]"""
    folder, programs, takes = reference.HOME / name, {}, []
    if said := text_of(folder / "package.json"):
        try:
            data = json.loads(said)
        except ValueError:
            data = {}
        programs["node"] = str((data.get("engines") or {}).get("node", "")), "to run it"
        takes += [f"{one} {version}" for one, version in (data.get("dependencies") or {}).items()]
    for path in sorted(folder.glob("*.nimble")):
        for line in re.findall(r'(?m)^requires\s+(.+)$', text_of(path)):
            for one in re.findall(r'"([^"]+)"', line):
                program, _, version = one.partition(" ")
                if program == "nim":
                    programs["nim"] = version, "to build its programs"
                else:
                    takes.append(one)
    for path in sorted([*folder.glob("*.csproj"), *folder.glob("*/*.csproj")]):
        said = text_of(path)
        if "Test" in path.stem or "Sample" in path.stem:
            continue
        if hit := re.search(r"<TargetFramework>net([\d.]+)<", said):
            programs["dotnet"] = f">= {hit[1]}", "to build a plugin with it"
        takes += [f"{one} {version}" for one, version in re.findall(r'<PackageReference Include="([^"]+)" Version="([^"]+)"', said)]
    if said := text_of(folder / "pyproject.toml"):
        try:
            data = tomllib.loads(said).get("project", {})
        except tomllib.TOMLDecodeError:
            data = {}
        programs["python"] = str(data.get("requires-python", "")), "to run it; the Python of this project will do"
        takes += data.get("dependencies", [])
    if (folder / "Cargo.toml").is_file():
        programs["cargo"] = "", "to build it"
    for path in re.findall(r"(?m)^\s*path\s*=\s*(.+?)\s*$", text_of(folder / ".gitmodules")):
        takes.append(f"{path} (a submodule of its own: git submodule update --init in its folder, only to build it)")
    return [(program, version, why) for program, (version, why) in programs.items()], list(dict.fromkeys(takes))


def on_this_computer(program):
    """Whether it is there. dotnet alone may only run programs: to build one it needs an SDK beside it"""
    if any(program in one and one[program]() for one in HAS):
        return True
    there = shutil.which(program)
    return program == "python" or bool(there and (program != "dotnet" or any((Path(there).resolve().parent / "sdk").glob("[0-9]*"))))


def used(name):
    """How our own tools make use of it"""
    for one in USES:
        if name in one:
            return one[name]() if callable(one[name]) else one[name]
    return OWN.get(name, "")


def told(one):
    """All about one of them, as it is now"""
    out = [f"## {one.name}: {one.about or one.url}", f"{one.url}" + (f", license: {one.license}" if one.license else "")]
    if how := used(one.name):
        out.append(f"Our tools use it so: {how}")
    if not one.here:
        return "\n".join([*out, f"Not fetched yet. In the project's folder the user can run: git submodule update --init --depth 1 submodules/{one.name}"])
    programs, takes = needs(one.name)
    out += [f"Needs {program} {version}".rstrip() + f" {why}: " + ("there" if on_this_computer(program) else f"NOT on this computer, {PROGRAMS.get(program, '')}. Ask the user before anything is installed") for program, version, why in programs]
    if takes:
        out.append(f"It takes in, by itself when it is built: {papers.cut(', '.join(takes), 700)}")
    return "\n".join(out if programs or takes else [*out, "It needs nothing else."])


def written(name):
    """Its .md files, the README first, each as a path below submodules/NAME"""
    folder = reference.HOME / name
    found = [path for path in folder.rglob("*.md") if len(path.relative_to(folder).parts) <= DEEP and not re.search(r"(?i)changelog|license|contributing|node_modules|cdkey", path.as_posix())]
    return [path.relative_to(folder).as_posix() for path in sorted(found, key=lambda path: (len(path.relative_to(folder).parts), path.name.lower() != "readme.md", path.as_posix().lower()))[:MANY]]


def meant(question, some):
    """(the project that is named in the question or None, the rest of the question)"""
    for one in sorted(some, key=lambda one: -len(one.name)):
        if hit := re.search(rf"(?<![\w.-]){re.escape(one.name)}(?![\w-])", question, re.I):
            return one, " ".join((question[:hit.start()] + " " + question[hit.end():]).replace(":", " ").split())
    return None, question


def answer(question, haks=(), notes="", data=None):
    """For a look_up only there: "nasher" all about it, "nasher: rules in its config" what its makers wrote about that, "what is missing" what is not here"""
    some = all_of()
    one, rest = meant(question, some)
    if one:
        asked = lookup.telling(rest)
        if not asked or not one.here or re.fullmatch(r"(?i)\W*(?:needs?|dependenc\w+|requires?|missing|status|version|what|does|it|\W)+", rest):
            return told(one)
        parts = [(f"{path.removesuffix('.md')}: {head}", text, checked) for path in written(one.name) for head, text, checked in papers.parts(one.name, [path])]
        best = papers.fitting(rest, parts, least=0.4)
        return papers.said(best, f"From {one.name}: {one.url}") if best else f"{told(one)}\n\nIts papers say nothing about {rest!r}. They are: {papers.cut(', '.join(written(one.name)), 500)}"
    lines = []
    for one in some:
        lacks = [program for program, *_ in needs(one.name)[0] if not on_this_computer(program)] if one.here else []
        lines.append(f"- {one.name}: {papers.cut(one.about, 150) or one.url}. " + ("Not fetched" if not one.here else f"Here, but {', '.join(lacks)} is missing to build or run it" if lacks else "Ready"))
    return "\n".join(["Projects of others that this one uses. Name one for all about it, and add a question for what its makers wrote: \"nasher: rules in its config\".", *lines])


def data(question):
    """For a program (aurora://projects/...)"""
    some = all_of()
    if question.lower() != "all" and not (some := [one for one in some if one.name.lower() == question.lower()]):
        raise ValueError(f"There is no project {question!r}. aurora://projects/all names them all.")
    return {"projects": [{**one._asdict(), "used": used(one.name), "papers": written(one.name) if one.here else [], "takes": needs(one.name)[1] if one.here else [],
                          "needs": [{"program": program, "version": version, "why": why, "here": on_this_computer(program)} for program, version, why in needs(one.name)[0]] if one.here else []} for one in some]}


reference.PLACES["projects"] = Place("", ".", ".md", 'submodules, what they need and say: "nasher: rules"', answer)
