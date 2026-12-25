#!/usr/bin/env python3
"""make_wiki.py -- builds a complete GitHub wiki from this repository's docs.

    docs\\make_wiki.cmd                                    write the wiki's pages into build\\wiki
    runtime\\python.exe docs\\make_wiki.py --out FOLDER     write them into a folder
    ... --out <clone of the .wiki repo> --clean            the same, removing the pages it finds there first
    ... --check                                            convert everything, write nothing, report broken links

How it looks is in wiki_look.py: the pages' names and order, their headers, Home and the sidebar.

Pages:
  - every .md in docs\\, under the name wiki_look.py gives it;
  - README.md of the repository, as Full-tour;
  - the patch notes: their list as Patch-notes, and every update as Update-NUMBER;
  - every guide in aurora_mcp\\guides, as Guide-NAME. These are what the agent itself reads;
  - Tools: a reference of every MCP tool, read from the code, so it is never out of date;
  - Home, _Sidebar and _Footer;
  - the pictures of docs\\images, in the wiki's own images folder, with the headers and cards drawn for the pages.

Nothing is sent anywhere: the script only writes files. To publish the wiki:
  1. On github.com, the repository's Wiki tab: create the first page (any text). That makes the wiki's own repository.
  2. Clone it: https://github.com/<owner>/<repo>.wiki.git
  3. runtime\\python.exe docs\\make_wiki.py --out <that clone> --clean
  4. Commit and push the clone.
Run 3 and 4 again whenever the docs change. Edit the docs here, never the wiki: the next run replaces it.
Python 3 standard library only.
"""
import argparse
import ast
import functools
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wiki_look as look  # noqa: E402  (beside this file)
sys.path.append(str(HERE.parent / "aurora_mcp"))
import pitfalls  # noqa: E402  (it needs nothing but Python itself)

ROOT = HERE.parent
NOTES = ROOT / "patchnotes"
GUIDES = ROOT / "aurora_mcp" / "guides"
LIBRARIES = ROOT / "aurora_mcp" / "libraries"  # each with its own guides and tools
SERVER = ROOT / "aurora_mcp" / "aurora_mcp.py"
IMAGES = HERE / "images"

LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s#]+\.md)(#[^)]*)?\)")
OTHER = re.compile(r"(?<!!)\[([^\]]+)\]\((?![a-z]+:|#)([^)\s#]+)(#[^)]*)?\)")
AROUND = re.compile(r'(<a\b[^>]*?\bhref=")([^"#:]+\.md)(#[^"]*)?"')  # a link around a picture
DRAWN = {}  # {file: svg}, the pictures build() drew
PICTURE = re.compile(r'(!\[[^\]]*\]\(|<img\b[^>]*?\bsrc="|<source\b[^>]*?\bsrcset=")([^)"\s]+)')


def sources():
    """{page name: file}"""
    pages = {path.stem: path for path in sorted(HERE.glob("*.md"))}
    pages.update({name: ROOT / f"{name}.md" for name in ("README", "LICENSE") if (ROOT / f"{name}.md").exists()})
    pages.update({f"Guide-{path.stem}": path for path in [*sorted(GUIDES.glob("*.md")), *sorted(LIBRARIES.glob("*/guides/*.md"))]})
    pages.update({f"Update-{path.stem[:4]}": path for path in sorted(NOTES.glob("[0-9]*.md"))})
    if (NOTES / "README.md").is_file():
        pages["Patch-notes"] = NOTES / "README.md"
    return pages


def linked(text, path, by_file, broken):
    """Links between the repository's .md files become links between pages. Code is left alone."""
    def one(match):
        target = (path.parent / match[2]).resolve()
        if "://" in match[2]:
            return match[0]
        if target not in by_file:
            broken.append(f"{path.relative_to(ROOT)} -> {match[2]}")
            return match[0]
        return f"[{match[1]}]({by_file[target]}{match[3] or ''})"

    def around(match):
        target = (path.parent / match[2]).resolve()
        if target not in by_file:
            broken.append(f"{path.relative_to(ROOT)} -> {match[2]}")
            return match[0]
        return f'{match[1]}{by_file[target]}{match[3] or ""}"'

    def picture(match):
        target = (path.parent / match[2]).resolve()
        if "://" in match[2]:
            return match[0]
        if IMAGES not in target.parents or not target.is_file():
            broken.append(f"{path.relative_to(ROOT)} -> {match[2]}")
            return match[0]
        return f"{match[1]}images/{target.relative_to(IMAGES).as_posix()}"

    def elsewhere(match):
        """A link to a folder or another file of the repository leads to it on GitHub"""
        target = (path.parent / match[2]).resolve()
        if match[2].endswith(".md") or match[2] in by_file.values():
            return match[0]
        if ROOT not in target.parents or not target.exists():
            broken.append(f"{path.relative_to(ROOT)} -> {match[2]}")
            return match[0]
        kind = "tree" if target.is_dir() else "blob"
        return f"[{match[1]}]({url}/{kind}/main/{target.relative_to(ROOT).as_posix()}{match[3] or ''})" if url else match[0]
    url = repository()
    out, code = [], False
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.lstrip().startswith("```"):
            code = not code
        out.append(line if code else PICTURE.sub(picture, OTHER.sub(elsewhere, LINK.sub(one, AROUND.sub(around, line)))))
    return "\n".join(out).strip() + "\n"


def title(text, name):
    return next((line.lstrip("# ").strip() for line in text.split("\n") if line.startswith("# ")), name)


def tools():
    """(file, function, heading) of each tool: the engine's, and those that libraries bring"""
    for path in (SERVER, *sorted(LIBRARIES.glob("*/library.py"))):
        source = path.read_text("utf-8")
        lines = source.splitlines()
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef) and any(getattr(d, "id", "") == "tool" or getattr(getattr(d, "func", None), "attr", "") == "tool" for d in node.decorator_list):
                yield path, node, f"library {path.parent.name}" if path != SERVER else next((m[1] for line in reversed(lines[:node.lineno]) if (m := re.match(r"# -+ (.+?) -+$", line))), "Tools")


def places():
    """What {places} stands for in a description: the places where scripts can be searched"""
    out = []
    for path in (ROOT / "aurora_mcp" / "reference.py", *sorted(LIBRARIES.glob("*/library.py"))):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            if isinstance(node, ast.Dict):
                out += [f"{key.value}: {value.args[3].value}" for key, value in zip(node.keys, node.values) if isinstance(value, ast.Call) and getattr(value.func, "id", "") == "Place"]
    return ". ".join(out)


def strongest():
    """What {strongest} stands for in guide start: the line of each library for its strongest tools"""
    calls = [node for path in sorted(LIBRARIES.glob("*/library.py")) for node in ast.walk(ast.parse(path.read_text("utf-8"))) if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Library"]
    return "\n".join(f"   - {more.value.value}" for call in calls for more in call.keywords if more.arg == "start" and isinstance(more.value, ast.Constant))  # a function only says it on some computers


def tools_page():
    """The MCP tools with their arguments and descriptions, grouped as in the code."""
    out, index, group, count = [], [], None, 0
    for path, node, heading in tools():
        if heading != group:
            group = heading
            shown = look.TOOL_GROUPS.get(heading, f"{heading[0].upper()}{heading[1:]}") if path == SERVER else f"📚 Library: {path.parent.name}"
            out += [f"## {shown}", ""]
            index += ["", f"**{shown}**", "", "| Tool | What it does |", "|---|---|"]
        spare = [None] * (len(node.args.args) - len(node.args.defaults)) + node.args.defaults
        given = ", ".join(a.arg + (f": {ast.unparse(a.annotation)}" if a.annotation else "")
                          + (f" = {ast.unparse(d)}" if d is not None else "") for a, d in zip(node.args.args, spare))
        words = (ast.get_docstring(node) or "").replace("{places}", places())
        out += [f"### {node.name}", "", "```python", f"{node.name}({given})", "```", "", words, ""]
        words = re.sub(r"^QUICKEST way to (\w)", lambda m: m[1].upper(), words).replace(", or to ", ", or ")
        first = re.split(r"(?<=[.:;])\s", " ".join(words.split()), maxsplit=1)[0].rstrip(".:;").replace("|", "\\|")
        index.append(f"| [`{node.name}`](#{node.name}) | {first} |")
        count += 1
    if not count:
        raise SystemExit("No tools were found in aurora_mcp.py: has the way they are declared changed?")
    return "\n".join(["# Tools", "", f"All {count} tools the server gives an agent. You never call them yourself: say what you want, and the agent picks them.",
                      "", "Click a name for the details.", *index, "", "<br>", "", *out])


@functools.cache
def repository():
    try:
        url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True,
                             timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return re.sub(r"^git@github\.com:", "https://github.com/", re.sub(r"\.git$", "", url))


def build():
    """-> ({page: text}, [broken links])"""
    files, broken = sources(), []
    for path in sorted(LIBRARIES.glob("*/guides/*.md")):
        look.of_library(path)
    known = look.looks()
    named = {key: known[key].name if key in known else key for key in [*files, "Tools"]}
    by_file = {path.resolve(): named[key] for key, path in files.items()}
    more = "\n".join(f"   - {path.stem}: {known[f'Guide-{path.stem}'].about}" for path in sorted(LIBRARIES.glob("*/guides/*.md")))
    # {workspace} in the guides is the real folder when the agent reads them, and {types} the kinds of faults
    whole = lambda path: path.read_text("utf-8").replace("{workspace}", "workspace").replace("{types}", pitfalls.kinds()).replace("{libraries}", more).replace("{strongest}", strongest())
    texts = {key: linked(whole(path), path, by_file, broken) for key, path in files.items()}
    texts["Guide-pitfalls"] += f"\n## Known faults\nIs yours among them? The addresses are those of the toolset 8193.37-17.\n\n{pitfalls.causes()}\n"
    texts["Tools"] = tools_page()
    alts = {m[1]: m[2] for m in re.finditer(r'src="docs/images/([^"]+)" alt="([^"]+)"', (ROOT / "README.md").read_text("utf-8"))}
    pages = {}

    def chain(keys, guide=False):
        """Pages that follow each other: their buttons lead from one to the next"""
        found = [(key, known[key]) for key in keys if key in texts]
        for i, (key, page) in enumerate(found):
            before, after = (found[i - 1][1] if i else None), (found[i + 1][1] if i + 1 < len(found) else None)
            pages[page.name] = look.dressed(texts[key], page, alts, before, after, guide)
        return [page for _, page in found]

    chain([key for group in look.PAGES.values() for key in group])
    groups = {head: [f"Guide-{topic}" for topic in topics] for head, topics in look.GUIDE_GROUPS.items()}
    chain([key for keys in groups.values() for key in keys], guide=True)
    guides = {head: [known[key] for key in keys if key in texts] for head, keys in groups.items()}
    chain(["Patch-notes"])
    numbers = sorted(key for key in texts if key.startswith("Update-"))
    shown = {key: look.Page(key, "📰", *update_title(texts[key], key)) for key in numbers}
    for i, key in enumerate(numbers):
        pages[key] = look.dressed(texts[key], shown[key], alts, shown[numbers[i - 1]] if i else None,
                                  shown[numbers[i + 1]] if i + 1 < len(numbers) else None)
    updates = [(title(texts[key], key), key) for key in reversed(numbers)]
    more = []
    for key in sorted(set(texts) - set(known) - set(numbers)):  # new, and not in wiki_look.py yet
        page = look.Page(key, "📄", title(texts[key], key), "")
        pages[key] = look.dressed(texts[key], page, alts)
        more.append((page.title, key))
        shown[key] = page
    pages["Home"], pages["_Sidebar"] = look.home(alts, guides, updates, more), look.sidebar(guides, updates, more)
    pages["_Footer"] = look.footer(repository())
    DRAWN.clear()
    DRAWN.update(look.drawings({**{page.name: page for key, page in known.items() if key in texts and page.name != "Full-tour"}, **shown}))
    return pages, broken


def update_title(text, key):
    """"Update 13: The docs as a wiki" -> ("Update 13", "The docs as a wiki")"""
    return (*title(text, key).split(": ", 1), "")[:2]


def main():
    parser = argparse.ArgumentParser(description="Builds a GitHub wiki from the docs. Writes files only; never publishes.")
    parser.add_argument("--out", type=Path, help="folder for the pages, such as a clone of <repo>.wiki.git")
    parser.add_argument("--clean", action="store_true", help="first remove the .md pages and drawn pictures in --out")
    parser.add_argument("--check", action="store_true", help="write nothing, report broken links")
    args = parser.parse_args()
    if not args.check and not args.out:
        parser.error("give --out FOLDER or --check")
    out = args.out.resolve() if args.out else None
    if out and (out == ROOT or out in ROOT.parents or any(p == out or p in out.parents for p in
                                                          (HERE, ROOT / "aurora_mcp", ROOT / "vendor", ROOT / "runtime"))):
        parser.error("--out must be a folder of its own, not one of this repository's")
    pages, broken = build()
    print(f"{len(pages)} pages" + "".join(f"\n  broken link: {b}" for b in broken))
    if out:
        out.mkdir(parents=True, exist_ok=True)
        if args.clean:
            for old in [*out.glob("*.md"), *out.glob("images/header-*.svg"), *out.glob("images/card-*.svg")]:
                old.unlink()
        for name, text in pages.items():
            (out / f"{name}.md").write_text(text, "utf-8", newline="\n")
        if IMAGES.is_dir():
            shutil.copytree(IMAGES, out / "images", dirs_exist_ok=True)
        (out / "images").mkdir(exist_ok=True)
        for name, svg in DRAWN.items():
            (out / "images" / name).write_text(svg, "utf-8", newline="\n")
        print(f"Written to {out}. Nothing was published: the top of docs\\make_wiki.py says how.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
