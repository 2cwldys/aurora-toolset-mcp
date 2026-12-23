#!/usr/bin/env python3
"""make_wiki.py -- builds a complete GitHub wiki from this repository's docs.

    docs\\make_wiki.cmd                                    write the wiki's pages into build\\wiki
    runtime\\python.exe docs\\make_wiki.py --out FOLDER     write them into a folder
    ... --out <clone of the .wiki repo> --clean            the same, removing the pages it finds there first
    ... --check                                            convert everything, write nothing, report broken links

Pages:
  - every .md in docs\\, named after its file;
  - README.md of the repository;
  - the patch notes: their list as Patch-notes, and every update as Update-NUMBER;
  - every guide in aurora_mcp\\guides, as Guide-NAME. These are what the agent itself reads;
  - Tools: a reference of every MCP tool, read from the code, so it is never out of date;
  - Home, _Sidebar and _Footer;
  - the pictures of docs\\images, in the wiki's own images folder.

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
ROOT = HERE.parent
NOTES = ROOT / "patchnotes"
GUIDES = ROOT / "aurora_mcp" / "guides"
SERVER = ROOT / "aurora_mcp" / "aurora_mcp.py"
IMAGES = HERE / "images"

# Home and the sidebar, in order. A page that isn't named here goes under "More".
TOPICS = (
    ("Using it", ("README", "SETUP", "USING", "LOCAL_AGENT", "SAFETY", "LINUX")),
    ("Working on it", ("HOW_IT_WORKS", "DEVELOPING", "STATUS", "Tools")),
)
GUIDE_ORDER = ("start", "areas", "terrain", "transitions", "objects", "monsters", "creatures", "encounters", "loot", "items",
               "conversations", "scripts", "nwscript", "events", "recipes", "module", "custom_content", "tilesets")
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s#]+\.md)(#[^)]*)?\)")
OTHER = re.compile(r"(?<!!)\[([^\]]+)\]\((?![a-z]+:|#)([^)\s#]+)(#[^)]*)?\)")
PICTURE = re.compile(r'(!\[[^\]]*\]\(|<img\b[^>]*?\bsrc=")([^)"\s]+)')


def sources():
    """{page name: file}"""
    pages = {path.stem: path for path in sorted(HERE.glob("*.md"))}
    pages.update({name: ROOT / f"{name}.md" for name in ("README",) if (ROOT / f"{name}.md").exists()})
    pages.update({f"Guide-{path.stem}": path for path in sorted(GUIDES.glob("*.md"))})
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
        out.append(line if code else PICTURE.sub(picture, OTHER.sub(elsewhere, LINK.sub(one, line))))
    return "\n".join(out).strip() + "\n"


def title(text, name):
    return next((line.lstrip("# ").strip() for line in text.split("\n") if line.startswith("# ")), name)


def tools_page():
    """The MCP tools with their arguments and descriptions, grouped as in the code."""
    source = SERVER.read_text("utf-8")
    lines, out, group, count = source.splitlines(), [], None, 0
    for node in ast.parse(source).body:
        if not isinstance(node, ast.FunctionDef) or not any(getattr(d, "id", "") == "tool" for d in node.decorator_list):
            continue
        heading = next((m[1] for line in reversed(lines[:node.lineno]) if (m := re.match(r"# -+ (.+?) -+$", line))), "Tools")
        if heading != group:
            group = heading
            out += [f"## {heading[0].upper()}{heading[1:]}", ""]
        spare = [None] * (len(node.args.args) - len(node.args.defaults)) + node.args.defaults
        given = ", ".join(a.arg + (f": {ast.unparse(a.annotation)}" if a.annotation else "")
                          + (f" = {ast.unparse(d)}" if d is not None else "") for a, d in zip(node.args.args, spare))
        out += [f"### {node.name}", "", "```python", f"{node.name}({given})", "```", "", ast.get_docstring(node) or "", ""]
        count += 1
    if not count:
        raise SystemExit("No tools were found in aurora_mcp.py: has the way they are declared changed?")
    return "\n".join([f"# Tools", "", f"All {count} tools the server gives an agent, read from `aurora_mcp/aurora_mcp.py`.", "", *out])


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
    by_file = {path.resolve(): name for name, path in files.items()}
    pages = {name: linked(path.read_text("utf-8"), path, by_file, broken) for name, path in files.items()}
    pages["Tools"] = tools_page()
    guides = [f"Guide-{n}" for n in GUIDE_ORDER if f"Guide-{n}" in pages]
    guides += sorted(n for n in pages if n.startswith("Guide-") and n not in guides)
    topics = [(head, [n for n in names if n in pages]) for head, names in TOPICS]
    updates = [n for n in ("Patch-notes",) if n in pages] + sorted((n for n in pages if n.startswith("Update-")), reverse=True)
    placed = {n for _, names in topics for n in names} | set(guides) | set(updates)
    topics.insert(1, ("What is new", updates[:4]))  # the list has them all
    topics += [("Guides the agent reads", guides), ("More", sorted(set(pages) - placed))]
    banner = ['<img src="images/banner.jpg" alt="Aurora toolset MCP" width="100%">', ""] if (IMAGES / "banner.jpg").exists() else []
    home = ["# Aurora toolset MCP", "", *banner, "Lets an AI agent build Neverwinter Nights modules in the real Aurora toolset, in the "
            "background, while you do other things.", ""]
    side = ["**[Home](Home)**", ""]
    for head, names in topics:
        if names:
            home += [f"## {head}", "", *[f"- [{title(pages[n], n)}]({n})" for n in names], ""]
            side += [f"**{head}**", "", *[f"- [{n.removeprefix('Guide-').replace('_', ' ').replace('-', ' ')}]({n})" for n in names], ""]
    url = repository()
    pages["Home"], pages["_Sidebar"] = "\n".join(home), "\n".join(side)
    pages["_Footer"] = (f"Made by docs/make_wiki.py from {f'[the repository]({url})' if url else 'the repository'}. "
                        "Edit the docs there, never here: the next run replaces every page.\n")
    return pages, broken


def main():
    parser = argparse.ArgumentParser(description="Builds a GitHub wiki from the docs. Writes files only; never publishes.")
    parser.add_argument("--out", type=Path, help="folder for the pages, such as a clone of <repo>.wiki.git")
    parser.add_argument("--clean", action="store_true", help="first remove the .md pages in --out")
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
            for old in out.glob("*.md"):
                old.unlink()
        for name, text in pages.items():
            (out / f"{name}.md").write_text(text, "utf-8", newline="\n")
        if IMAGES.is_dir():
            shutil.copytree(IMAGES, out / "images", dirs_exist_ok=True)
        print(f"Written to {out}. Nothing was published: the top of docs\\make_wiki.py says how.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
