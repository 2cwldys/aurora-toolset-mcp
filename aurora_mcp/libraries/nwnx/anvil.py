"""What Anvil can do, for look_up: C# for a server with NWNX:EE, https://github.com/nwn-dotnet/Anvil (MIT, Jorteck and others). It lies in submodules/anvil if somebody has fetched it, and is only read:
its samples, and each function, property and event with what its makers say about it."""
import functools
import re
from pathlib import Path
from typing import NamedTuple

import lookup
import papers
import reference

FOLDER, SAMPLES, SOURCE = "anvil", "docs/samples", "NWN.Anvil/src/main"
THANKS = ("From Anvil: https://github.com/nwn-dotnet/Anvil (MIT License, Copyright (c) 2020 Jorteck: keep that notice in a copy). It is C# and runs only on a server with NWNX:EE and its DotNET plugin, "
          "not in a game that somebody plays alone. The game's toolset doesn't know such scripts.")
TYPE = re.compile(r"^( *)public (?:(?:static|sealed|abstract|partial|readonly|unsafe) )*(?:class|struct|enum|interface|record) (\w+)")
MEMBER = re.compile(r"^ *public (?!.*\b(?:class|struct|enum|interface|record|operator)\b)(?:[\w<>\[\]?.,]+ )+?(\w+)(?=[ (;{=]|$)")
LINES, FEW, WHOLE = 12, 10, 3500  # so many members are told, so many looked for with plain words, and so much of a sample
SHOWS = 0.8  # a sample is long: it has to answer that much of a question


class Member(NamedTuple):
    of: str     # NwPlayer
    name: str   # SendServerMessage
    line: str   # as it is declared
    about: str  # what its makers say
    file: str


def words(name):
    """OnPlayerChat -> On Player Chat"""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", name)


def comment(lines):
    """What the /// lines above it say, without what only a program reads"""
    text = " ".join(line.strip()[3:].strip() for line in lines)
    text = re.sub(r"<param name=\"(\w+)\">(.*?)</param>", r" \1: \2", re.sub(r"<(?:see|paramref|inheritdoc|seealso)\s+(?:\w+=\")([^\"]*)\"\s*/>", lambda hit: hit[1].rsplit("(", 1)[0], text))
    return " ".join(re.sub(r"<[^>]*>", " ", text).split())


def members(text, file):
    """[Member] of one file: what others can call"""
    out, inside, above = [], [], []
    for line in text.split("\n"):
        bare = line.strip()
        if bare.startswith("///"):
            above.append(bare)
        elif bare and not bare.startswith("["):
            deep = len(line) - len(line.lstrip())
            if (hit := TYPE.match(line)) or (hit := MEMBER.match(line)):
                inside = [one for one in inside if one[0] < deep]
                kind = hit.re is TYPE
                out.append(Member(".".join(one[1] for one in inside), hit[2] if kind else hit[1], re.split(r"\s*(?:=>|\{|;| = new\b)", bare)[0], comment(above), file))
                if kind:
                    inside.append((deep, hit[2]))
            above = []
    return out


@functools.lru_cache(2)
def known(home, _):
    """-> ([(name, text)] of the samples, [Member], what searches the first, what searches the second)"""
    read = lambda path: path.read_text("utf-8-sig", "replace").replace("\r\n", "\n")
    samples = [(path.stem, read(path)) for path in sorted((home / SAMPLES).rglob("*.cs"))]
    all_of = [one for path in sorted((home / SOURCE).rglob("*.cs")) for one in members(read(path), path.relative_to(home).as_posix())]
    first = [lookup.Find(words(name), str(n), " ".join([*re.findall(r"(?m)^\s*(?:/{2,3}|/?\*+(?!/))\s*(.+)", text), *map(words, re.findall(r"\b(?:On[A-Z]\w+|[A-Z]\w+(?=\())", text))]), words(name)) for n, (name, text) in enumerate(samples)]
    second = [lookup.Find(f"{words(one.of)} {words(one.name)}", str(n), one.about, words(one.name)) for n, one in enumerate(all_of)]
    return samples, all_of, lookup.Search(first), lookup.Search(second)


def told(one):
    return f"- {one.of + ': ' if one.of else ''}`{one.line}`" + (f" {papers.cut(one.about, 260)}" if one.about else "") + f" [{one.file.rsplit('/', 1)[-1]}]"


def answer(question, haks=(), notes="", data=None):
    """For a look_up only there. The name of a sample, a class or a function gives what is called so, plain words what fits best"""
    home = reference.HOME / FOLDER
    if not (home / SOURCE).is_dir():
        raise papers.missing("Anvil", FOLDER, "6 MB")
    samples, all_of, first, second = known(home, (home / SOURCE).stat().st_mtime_ns)
    asked = question.strip().strip("`").removesuffix(".cs").removesuffix("()").lower()
    of, _, name = asked.rpartition(".")
    sample = next((one for one in samples if one[0].lower() == asked), None)
    exact = [] if sample else [one for one in all_of if one.name.lower() == name and one.of.lower().endswith(of) or one.of.lower() == asked]
    if not (sample or exact):
        sample = next((samples[int(find.call)] for part, find in first.best(question) if part >= SHOWS), None)
        exact = [all_of[int(find.call)] for part, find in second.best(question)[:FEW] if part >= lookup.ENOUGH]
    if not (sample or exact):
        return f"Anvil has nothing that answers {question!r}. Its samples: {', '.join(name for name, _ in samples)}."
    exact = [*{(one.of, one.line): one for one in reversed(exact)}.values()][::-1]  # a class that is written in many files is one
    out = [f"## A sample, {sample[0]}.cs\n```csharp\n{sample[1].strip() if len(sample[1]) <= WHOLE else sample[1][:WHOLE].rsplit(chr(10), 1)[0] + chr(10) + '// ... more in ' + SAMPLES}\n```"] if sample else []
    if exact:
        many = len(exact) - LINES
        out.append("\n".join(["## Functions, properties and events", *map(told, exact[:LINES]), *([f"- ... and {many} more. Ask for one by its name, or with plain words"] if many > 0 else [])]))
    return "\n\n".join([*out, THANKS])


# ---- a server with it -------------------------------------------------------------------------
WANTED = re.compile(r"\b(?:with|and|on|using|use)\s+(?:the\s+)?anvil\b(?!\s+(?:in|at|by|on)\b)|\banvil[ -]servers?\b|\b(?:c#|csharp)[ -]servers?\b", re.I)
WITHOUT = re.compile(r"\b(?:without|no|not? with|leave out|take away|switch off)\s+(?:the\s+)?anvil\b", re.I)
SIGN = "ANVIL_RELOAD_ENABLED"  # stands in server.env of a server that runs with it, and Anvil reads it


class Server:
    """What Anvil's makers put into their image, read from the submodule: its number, the NWNX in it, and the plugins of that NWNX which they took out"""

    def __init__(self):
        home = reference.HOME / FOLDER
        file = next((path for path in home.glob("*") if path.name.lower() == "dockerfile"), None)
        if not file:
            raise papers.missing("Anvil", FOLDER, "6 MB")
        text = file.read_text("utf-8-sig", "replace")
        self.number, self.net = release(home)
        self.image = f"nwndotnet/anvil:{self.number}"
        self.nwnx = hit[1] if (hit := re.search(r"(?mi)^FROM\s+(nwnxee/unified\S*)", text)) else ""
        self.lacks = re.findall(r"NWNX_(\w+)\.so", part[0]) if (part := re.search(r"(?m)^RUN rm -rf(?:.*\\\n)*.*$", text)) else []


def plugins_of(workspace):
    """{name: folder} of the C# plugins of this workspace that were built"""
    return {path.parent.name: path.parent for path in sorted((workspace / "anvil").glob("*/bin/*/*.dll")) if path.stem == path.parent.name == path.parents[2].name}


# ---- a plugin of one's own --------------------------------------------------------------------


def release(home):
    """(its number, the .NET that it is made for), as the submodule says it"""
    read = lambda name: path.read_text("utf-8-sig", "replace") if (path := home / name).is_file() else ""
    number, net = re.search(r"(?m)^## (\d+(?:\.\d+)+)", read("CHANGELOG.md")), re.search(r"<TargetFramework>(net[\d.]+)<", read("NWN.Anvil/NWN.Anvil.csproj"))
    if not number or not net:
        raise ValueError("Anvil says its version in another way than before, so no project was written: aurora_mcp/libraries/nwnx/anvil.py, release, has to learn it.")
    return number[1], net[1]


MAKES = re.compile(r"\b(?:make|write|create|start|begin)\s+(?:me\s+)?(?:an?\s+|the\s+|some\s+)?(?:new\s+|small\s+)*(?:(?:anvil|c#|csharp)\s+)+(?:server\s+)?(?:plugin|project|script)s?\b(?:\s+(?:called|named)\s+\"?(?P<name>[A-Za-z]\w*)\"?)?(?:\s*(?::|that|which|for|with|,)\s*(?P<does>.+))?", re.I | re.S)
PROJECT = """<Project Sdk="Microsoft.NET.Sdk">
  <!-- A plugin for a server with Anvil {release}. "dotnet build -c Release" on a computer with the .NET SDK, then the folder bin/{name} goes into anvil/Plugins of the server -->
  <PropertyGroup>
    <TargetFramework>{net}</TargetFramework>
    <Nullable>enable</Nullable>
    <RootNamespace>{name}</RootNamespace>
    <EnableDynamicLoading>true</EnableDynamicLoading>
    <AppendTargetFrameworkToOutputPath>false</AppendTargetFrameworkToOutputPath>
    <OutputPath>bin/$(AssemblyName)</OutputPath>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="NWN.Anvil" Version="{release}" ExcludeAssets="runtime" />
  </ItemGroup>
</Project>
"""
EMPTY = """using Anvil.API;
using Anvil.Services;

namespace {name}
{{
  // Anvil makes one of these when the server starts
  [ServiceBinding(typeof({name}Service))]
  public class {name}Service
  {{
    public {name}Service()
    {{
    }}
  }}
}}
"""


def makes(what):
    """Do these words want a plugin made? -> the hit, or None"""
    return MAKES.search(what)


def project(what, workspace):
    """Writes a C# project that begins with the sample that fits best -> what to say. Nothing that is there is written over"""
    hit = makes(what)
    home, does = reference.HOME / FOLDER, (hit["does"] or "").strip(" .")
    if not (home / SOURCE).is_dir():
        raise papers.missing("Anvil", FOLDER, "6 MB")
    samples, _, first, _ = known(home, (home / SOURCE).stat().st_mtime_ns)
    sample = next((samples[int(find.call)] for part, find in first.best(does) if part >= lookup.ENOUGH), None) if does else None
    name = hit["name"] or "MyPlugin"
    name = name[0].upper() + name[1:]
    folder = workspace / "anvil" / name
    if folder.exists():
        raise ValueError(f"{folder} is there already. Change it, or say another name: \"... called Harbor\". Nothing was written.")
    number, net = release(home)
    folder.mkdir(parents=True)
    (folder / f"{name}.csproj").write_text(PROJECT.format(name=name, release=number, net=net), "utf-8")
    code = f"// Begun with a sample of Anvil, {SAMPLES}/.../{sample[0]}.cs\n// MIT License, Copyright (c) 2020 Jorteck. The whole license: https://github.com/nwn-dotnet/Anvil/blob/main/LICENSE\n" + re.sub(
        r"(?m)^namespace [\w.]+", f"namespace {name}", sample[1]) if sample else EMPTY.format(name=name)
    (folder / f"{sample[0] if sample else name + 'Service'}.cs").write_text(code, "utf-8")
    return "\n".join([f"Written: {folder}, a C# project for Anvil {number}" + (f". It begins with their sample {sample[0]}: change it to what is wanted." if sample else ". No sample of Anvil does that, so it begins empty."),
                      'Functions and events: look_up("give a creature gold", where="anvil").', f"It was not built: that needs the .NET SDK for {net}, dotnet build -c Release. nwnx_server(\"run my module with Anvil\") then puts it into the folder of the server. By hand bin/{name} goes into anvil/Plugins in the home folder "
                      f"of a server that runs the Docker image nwndotnet/anvil:{number}."])
