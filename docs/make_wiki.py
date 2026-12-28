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
  - every study page in aurora_mcp\\study and those of the libraries, under its title: long, with pictures, for people and agents. At its end stand the pitfalls and
    the updates that belong to it, both by themselves;
  - docs\\PITFALLS.md once more, a page for each of its topics;
  - Tools: a reference of every MCP tool, read from the code, so it is never out of date;
  - Find-it: all topics and what people ask, from A to Z, as links, made from the headings and the questions.txt files;
  - Home, _Sidebar and _Footer, with a drawn search bar that leads to GitHub's search in the wiki;
  - the pictures of docs\\images, in the wiki's own images folder, with the headers and cards drawn for the pages.

Nothing is sent anywhere: the script only writes files. Publishing is the work of workflow_harness\\harness.py: "ship" does it once main
is green, and "wiki" does only that. A repository without a wiki needs its first page by hand once: any text, on its Wiki tab on github.com.
Edit the docs here, never the wiki: the next run replaces it.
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
import wiki_find  # noqa: E402
import wiki_look as look  # noqa: E402  (beside this file)
sys.path.insert(0, str(HERE.parent / "aurora_mcp"))  # first: the bundled Python knows a folder of that name itself, and in a copy of the project that is the one of the original
import examples  # noqa: E402  (it needs nothing but Python itself)
import pitfalls  # noqa: E402  (it needs nothing but Python itself)
import study  # noqa: E402  (it needs nothing but Python itself, too)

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
    pages.update({f"Study-{page.name}": page.path for page in study.pages().values()})
    return pages


ENTRY = re.compile(r"(?m)^- \*\*.+(?:\n  .+)*")


def mended():
    """{topic: [its entries]} of docs/PITFALLS.md"""
    return {head: ENTRY.findall(text) for head, text in study.parts((HERE / "PITFALLS.md").read_text("utf-8")) if head and ENTRY.search(text)}


def seen_in(entry):
    """What one sees, the first words of a pitfall -> (them, all the rest)"""
    found = re.match(r"- \*\*(.+?)\*\*,?\s*(.*)", re.sub(r"\n  ", " ", entry), re.S)
    return found[1].strip().rstrip(":"), found[2].lstrip(": ")


def topic_key(head):
    return f"Pitfalls-{'-'.join(re.findall(r'[A-Za-z0-9]+', head))}"


def topic_page(head, entries):
    """The pitfalls of one topic: first everything one may see, then each by itself"""
    rows = [seen_in(entry) for entry in entries]
    anchor = lambda n: f"p{n}"
    out = [f"# Pitfalls: {head}", "", f"{len(rows)} things that went wrong once, and what keeps them from coming back. Each names the files where it was, and the test that watches over it.", "", "## What do you see?", ""]
    out += [f"{n}. [{re.sub(r'[`*]', '', words)}](#{anchor(n)})" for n, (words, _) in enumerate(rows, 1)]
    for n, (words, rest) in enumerate(rows, 1):
        out += ["", f'<a id="{anchor(n)}"></a>', "", f"### {n}. {words}", "", rest[:1].upper() + rest[1:] if not rest.startswith(("(", "`")) else f"Where: {rest}"]
    return "\n".join(out) + "\n"


def belongs(page, entries):
    """The pitfalls about the files of the library that a study page is about, or that it names itself in <!-- pitfalls: file.py, file.js -->"""
    named = [name.strip() for found in re.findall(r"<!--\s*pitfalls:(.+?)-->", page.text, re.S) for name in found.split(",")]
    if "libraries" in page.path.parts:
        named.append(f"libraries/{page.path.parent.parent.name}/")
    return [entry for some in entries.values() for entry in some if any(name in entry for name in named)]


def of_updates():
    """{name of a study page: [(number, title)]} from the line "Wiki" of the patch notes, the newest first"""
    out = {}
    for path in sorted(NOTES.glob("[0-9]*.md"), reverse=True):
        text = path.read_text("utf-8")
        if found := re.search(r"(?m)^- \*\*Wiki\*\* (.*)", text):
            for name in re.findall(r"\]\([^)]*?study/([\w-]+)\.md", found[1]):
                out.setdefault(name, []).append((int(path.stem[:4]), title(text, path.stem).split(": ", 1)[-1]))
    return out


def studied(page, entries, updates, guides):
    """The text of a study page for the wiki, with what is known of it elsewhere"""
    out, some = [re.sub(r"<!--\s*pitfalls:.+?-->\s*", "", page.text, flags=re.S).rstrip()], belongs(page, entries)
    if some:
        rows = [f"- **{words}** {rest}" for words, rest in map(seen_in, some)]
        out += ["", "## What went wrong here once", "", f"{len(rows)} faults were mended here. They are written down so that nobody falls into them again.", "", "<details>", "<summary><b>Show them</b></summary>", "", *rows, "", "</details>"]
    if there := updates.get(page.name):
        out += ["", "## Its updates", "", *[f"- [Update {number}](Update-{number:04}): {words}" for number, words in there]]
    if short := [name for name in page.covers if name in guides]:
        out += ["", "## In short", "", "What an agent reads before each such job: " + ", ".join(f"[{look.looks()[f'Guide-{name}'].title}]({look.guide_page(name)})" for name in short) + "."]
    return "\n".join(out) + "\n"


def linked(text, path, by_file, broken, url=None):
    """Links between the repository's .md files become links between pages. Code is left alone. url: where the repository is on the net, or git is asked"""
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
    url = repository() if url is None else url
    out, code = [], False
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.lstrip().startswith("```"):
            code = not code
        out.append(line if code else PICTURE.sub(picture, OTHER.sub(elsewhere, LINK.sub(one, AROUND.sub(around, line)))))
    return "\n".join(out).strip() + "\n"


def title(text, name):
    return next((line.lstrip("# ").strip() for line in text.split("\n") if line.startswith("# ")), name)


@functools.cache
def places():
    """What {places} stands for in a description: the places where scripts can be searched"""
    out = []
    for path in (ROOT / "aurora_mcp" / "reference.py", *sorted(LIBRARIES.glob("*/library.py"))):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            if isinstance(node, ast.Dict):
                out += [f"{key.value}: {value.args[3].value}" for key, value in zip(node.keys, node.values) if isinstance(value, ast.Call) and getattr(value.func, "id", "") == "Place"]
    return ". ".join(out)


@functools.cache
def strongest():
    """What {strongest} stands for in guide start: the line of each library for its strongest tools"""
    calls = [node for path in sorted(LIBRARIES.glob("*/library.py")) for node in ast.walk(ast.parse(path.read_text("utf-8"))) if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Library"]
    return "\n".join(f"   - {more.value.value}" for call in calls for more in call.keywords if more.arg == "start" and isinstance(more.value, ast.Constant))  # a function only says it on some computers


def tools_page():
    """The MCP tools with their arguments and descriptions, grouped as in the code."""
    out, index, group, count = [], [], None, 0
    for path, node, heading in examples.tools():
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
        out += ["For example:", "", "```python", shown_call, "```", ""] if (shown_call := examples.of_tools().get(node.name)) else []
        words = re.sub(r"^QUICKEST way to (\w)", lambda m: m[1].upper(), words).replace(", or to ", ", or ")
        first = re.split(r"(?<=[.:;])\s", " ".join(words.split()), maxsplit=1)[0].rstrip(".:;").replace("|", "\\|")
        index.append(f"| [`{node.name}`](#{node.name}) | {first} |")
        count += 1
    if not count:
        raise SystemExit("No tools were found in aurora_mcp.py: has the way they are declared changed?")
    return "\n".join(["# Tools", "", f"All {count} tools the server gives an agent. You never call them yourself: say what you want, and the agent picks them.",
                      "", "Click a name for the details. Each has an example. In [our own toolset](A-toolset-of-our-own#read-the-wiki-and-try-it-at-once) this page opens in the window, and a button beside each example tries it in your own module.", *index, "", "<br>", "", *out])


@functools.cache
def repository():
    try:
        url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True,
                             timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
    return re.sub(r"^git@github\.com:", "https://github.com/", re.sub(r"\.git$", "", url))


def called():
    """-> ({page: file}, how each looks, the study pages, {page: its name in the wiki})"""
    files = sources()
    for path in sorted(LIBRARIES.glob("*/guides/*.md")):
        look.of_library(path)
    known, studies = look.looks(), study.pages()
    known.update({f"Study-{page.name}": look.Page(page.address, page.icon, page.title, page.about, page.picture) for page in studies.values()})
    return files, known, studies, {key: known[key].name if key in known else key for key in [*files, "Tools"]}


def written_in():
    """{name of a page in the wiki: the file to change it in}"""
    files, _, _, named = called()
    drawn = {page: HERE / "wiki_look.py" for page in ("Home", "_Sidebar", "_Footer", *(page.name for page, _ in look.ROOMS.values()))}
    return drawn | {named[key]: path for key, path in files.items()} | {topic_key(head): HERE / "PITFALLS.md" for head in mended()} | {"Tools": SERVER, wiki_find.NAME: HERE / "wiki_find.py"}


def filled(known):
    """Reads a file as an agent gets it: {workspace} in the guides is the real folder then, and {types} the kinds of faults"""
    more = "\n".join(f"   - {path.stem}: {known[f'Guide-{path.stem}'].about}" for path in sorted(LIBRARIES.glob("*/guides/*.md")))
    return lambda path: path.read_text("utf-8").replace("{workspace}", "workspace").replace("{types}", pitfalls.kinds()).replace("{libraries}", more).replace("{strongest}", strongest())


def readable(url):
    """{address: (title, text)} of the pages that can be read in a window of ours, as they lie here. Not the updates and the pitfalls: they are for who works on this project, and many"""
    files, known, studies, named = called()
    by_file, whole = {path.resolve(): named[key] for key, path in files.items()}, filled(known)
    texts = {key: linked(studies[key[6:]].text if key.startswith("Study-") else whole(path), path, by_file, [], url) for key, path in files.items() if not key.startswith("Update-") and key not in ("LICENSE", "PITFALLS", "Patch-notes")}
    texts["Tools"] = tools_page()
    return {named[key]: (known[key].title if key in known else title(text, key), text) for key, text in texts.items()}


def build():
    """-> ({page: text}, [broken links])"""
    (files, known, studies, named), broken = called(), []
    by_file = {path.resolve(): named[key] for key, path in files.items()}
    whole = filled(known)
    entries, told_of, guided = mended(), of_updates(), study.topics()
    texts = {key: linked(studied(studies[key[6:]], entries, told_of, guided) if key.startswith("Study-") else whole(path), path, by_file, broken) for key, path in files.items()}
    for head, some in entries.items():
        key = topic_key(head)
        texts[key], known[key] = linked(topic_page(head, some), HERE / "PITFALLS.md", by_file, broken), look.Page(key, "🕳️", f"Pitfalls: {head}", f"{len(some)} things that went wrong once, and what keeps them away")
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
    learned = {kind.part: [f"Study-{page.name}" for page in studies.values() if page.kind == name] for name, kind in study.KINDS.items()} | {look.TOPICS: [key for key in texts if key.startswith("Pitfalls-")]}
    learned = {part: chain(keys) for part, keys in learned.items() if keys}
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
    behind_signs = [page for page, _ in look.ROOMS.values()]
    pages |= {page.name: look.dressed(text, page, alts) for page, text in zip(behind_signs, look.rooms(learned, guides).values())}
    pages["Home"], pages["_Sidebar"] = look.home(alts, guides, updates, more, repository()), look.sidebar(guides, updates, more, learned, repository())
    pages["_Footer"] = look.footer(repository())
    found = look.Page(wiki_find.NAME, "🔎", "Find it", "All topics, and what people ask, from A to Z")
    asked = wiki_find.questions([*sorted((ROOT / "aurora_mcp").glob("questions.txt")), *sorted(LIBRARIES.glob("*/questions.txt"))])
    topical = {page.name: (page.title, page.about, pages[page.name]) for key, page in known.items() if page.name in pages}  # not the updates, nor the pages that only lead on
    pages[found.name] = look.dressed(wiki_find.page({known[f"Study-{name}"].name: some for name, some in asked.items() if name in studies}, topical, look.headings), found, alts)
    DRAWN.clear()
    DRAWN.update(look.drawings([*[page for key, page in known.items() if key in texts and page.name != "Full-tour"], *shown.values(), *behind_signs, found], look.carded(learned)))
    DRAWN.update(look.tavern.bars())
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
        print(f"Written to {out}. Nothing was published: \"harness.py wiki\" does that.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
