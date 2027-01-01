"""The study pages: all about one area of the work, for people who operate an agent and for the agents themselves, Claude and local ones alike. The guides stay short, for an agent reads them before each job.
A study page takes its time: pictures, everything one can say, a worked example, and what to do when something goes wrong. They lie in aurora_mcp/study, those of a library in its own folder study.

What was achieved decides what kind of page it gets, so not all of them look alike: see KINDS. A small wish or a mend gets no page, but a line on the page of its area, under "Small things".
The first line says what a page is:

    <!-- study: kind | icon | title | one line about it | what it covers: guides and tools, with commas, or none | picture from docs/images -->

The wiki shows them whole (docs/make_wiki.py). An agent gets them in pieces: guide("study"), guide("study voices"), guide("study voices: step by step"). Only Python itself is needed here."""
import ast
import os
import re
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
PICTURES = HERE.parent / "docs" / "images"
OWED = "owed.txt"  # guides and tools that have no page yet. The list only gets shorter
FIRST = re.compile(r"\A\s*<!--\s*study:(.+?)-->\s*", re.S)
AGENTS = "For agents"


class Kind(NamedTuple):
    part: str        # of the wiki
    about: str
    needs: tuple     # the headings that it must have
    pictures: int    # at least so many
    steps: int = 0   # at least so many numbered headings, "## 1. ..."


KINDS = {
    "feature": Kind("What you can build", "Something new that one can ask for: what it looks like, what to say, step by step", ("Say it like this", "Step by step", "When it goes wrong", AGENTS), 2),
    "system": Kind("Backend: how it works inside", "Something that carries many features, such as engine and libraries: how it works, why it is like that, how to add to it",
                   ("Why it is like that", "How it works", "Add to it", "When it goes wrong", AGENTS), 1),
    "journey": Kind("Journeys", "From the first sentence to something finished, one step after the other", ("Before you begin", "Where to go from here", AGENTS), 3, 4),
    "contribute": Kind("Take part, and make it yours", "How to give something back, and how to use all of this for something of one's own", ("Step by step", "What is looked for", AGENTS), 1),
    "lesson": Kind("Lessons for agents", "A task with its solution, for Claude, a local agent, or both together", ("The task", "One way to do it", "How to check it", "What often goes wrong"), 0),
}
# These stand first in their part, in this order, for whoever reads all of it. The others follow by the names of their files
ORDER = ("previewer", "control", "world", "areas", "ways", "rooms", "people", "faces", "life", "own_movements", "talk", "screen_texts", "cutscenes", "game_windows", "quests", "writs", "dying", "pits", "war", "hunger", "bank", "stones", "undead", "chests", "crystals", "seafaring", "persistent", "settlements", "settlements_inside", "building", "city_of_winds", "cow_crafting", "cow_alive", "cow_players", "gigaschatten", "gigaschatten_systems", "game_scripts", "colors", "pictures", "armor", "slot_by_slot", "dressing", "wearables", "weapons", "dyes", "items", "properties", "rarities", "shops", "own_things", "tails", "monsters", "levels", "scaling", "patrols", "ambushes", "sounds", "music", "skies", "doors", "loading", "rules", "tweaks", "tilesets", "textures", "haks", "extras", "speak", "toolset", "without_the_toolset", "broken", "together", "nasher", "memory", "helper", "nwnx", "dungeon_master",
         "sentence", "driving", "module_files", "long_wish", "inside_preview", "engine", "editors", "projects", "tables", "onto_the_body", "scripts", "asking", "learning", "small_models", "mending", "line", "testing", "from_change_to_page",
         "first_day", "inn", "salt_harbor", "lair", "release", "friends", "server", "pull_requests", "with_claude", "with_a_local_agent", "your_own", "lesson_inn", "lesson_village", "lesson_lair", "lesson_long_wish")


class Page(NamedTuple):
    name: str      # of its file, and what an agent calls it
    kind: str
    icon: str
    title: str
    about: str
    covers: tuple  # names of guides and tools
    picture: str
    path: Path
    text: str      # without its first line

    @property
    def address(self):
        """How its page of the wiki is called"""
        return "-".join(re.findall(r"[A-Za-z0-9]+", self.title))


def files(home=HERE):
    if home == HERE and (other := os.environ.get("AURORA_STUDY")):  # the tests of the code do without them ("none"), so that a new page of the wiki starts none of these: see all_tests.py. Or a folder with pages of their own
        return [] if other == "none" else sorted(Path(other).glob("*.md"))
    return [*sorted((home / "study").glob("*.md")), *sorted((home / "libraries").glob("*/study/*.md"))]


def read(path):
    """-> Page, or ValueError: what is missing in its first line"""
    text = path.read_text("utf-8")
    parts = [part.strip() for part in found[1].split("|")] if (found := FIRST.match(text)) else []
    if len(parts) != 6 or parts[0] not in KINDS or not all(parts[:5]):
        raise ValueError(f"{path.name} has to begin with: <!-- study: {' or '.join(KINDS)} | icon | title | one line about it | what it covers | picture -->")
    return Page(path.stem, *parts[:4], tuple(one for one in map(str.strip, parts[4].split(",")) if one and one != "none"), parts[5], path, text[found.end():])


def pages(home=HERE):
    """{name: Page}, those of one kind together. A page that can't be read is left out here, and wrong() names it"""
    out = []
    for path in files(home):
        try:
            out.append(read(path))
        except ValueError:
            continue
    return {page.name: page for page in sorted(out, key=lambda page: ([*KINDS].index(page.kind), ORDER.index(page.name) if page.name in ORDER else len(ORDER)))}


def parts(text):
    """[(heading, its text)] of the headings of the second level, what stands before them under \"\""""
    out, code = [["", []]], False
    for line in text.split("\n"):
        code ^= line.lstrip().startswith("```")
        if line.startswith("## ") and not code:
            out.append([line[3:].strip(), []])
        else:
            out[-1][1].append(line)
    return [(head, "\n".join(lines).strip()) for head, lines in out]


# ---- for agents ------------------------------------------------------------------------------------------
def plain(text):
    """Without what only a browser needs. A picture is what it shows, in words"""
    text = re.sub(r"<img\b[^>]*?\balt=\"([^\"]*)\"[^>]*>", lambda found: f"[Picture: {found[1]}]" if found[1] else "", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"[Picture: \1]", text)
    text = re.sub(r"</?(?:div|p|br|details|summary|b|sub|table|tr|td|kbd|a)\b[^>]*>|<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"\n\s*\n(?:\s*\n)+", "\n\n", text).strip()


def told(words, home=HERE):
    """What guide("study ...") says. words: "", "voices", "voices: step by step", "voices: 2" or "voices: all" """
    there = pages(home)
    name, _, part = (piece.strip().lower() for piece in words.partition(":"))
    if not name:
        rows = [f"\n{KINDS[kind].part}. {KINDS[kind].about}:" + "".join(f"\n- {page.name}: {page.about}" for page in some) for kind in KINDS if (some := [page for page in there.values() if page.kind == kind])]
        return "Long lessons, each about one area. guide('study NAME') gives its list of parts and what an agent needs first.\n" + "\n".join(rows)
    page = there.get(name.replace(" ", "_")) or there.get(name) or next((page for page in there.values() if name in (page.title.lower(), *page.covers)), None)
    if not page:
        raise ValueError(f"There is no study page {name!r}. There are: {', '.join(there)}.")
    some = [(head, text) for head, text in parts(page.text) if head]
    if part == "all":
        return plain(page.text)
    if part:
        by_number = some[int(part) - 1:int(part)] if part.isdigit() and int(part) else []
        found = by_number or [one for one in some if part in one[0].lower()]
        if not found:
            raise ValueError(f"{page.title} has no part {part!r}. It has: {'; '.join(head for head, _ in some)}.")
        return "\n\n".join(f"## {head}\n{plain(text)}" for head, text in found)
    first = next((text for head, text in some if head == AGENTS), "")
    listed = "\n".join(f"{n}. {head}" for n, (head, _) in enumerate(some, 1))
    return f"# {page.title}\n{page.about}.\n\nIts parts, each with guide('study {page.name}: NUMBER'):\n{listed}" + (f"\n\n## {AGENTS}\n{plain(first)}" if first else "")


def about(topic, home=HERE):
    """The name of the study page that covers this guide or tool, or "" """
    return next((name for name, page in pages(home).items() if topic in page.covers), "")


# ---- whether they are right ------------------------------------------------------------------------------
def tools(home=HERE):
    """{tool: (names of its arguments)} from the code, without starting anything"""
    out = {}
    for path in (home / "aurora_mcp.py", *sorted((home / "libraries").glob("*/library.py"))):
        for node in ast.parse(path.read_text("utf-8")).body if path.is_file() else ():
            if isinstance(node, ast.FunctionDef) and any(getattr(one, "id", "") == "tool" or getattr(getattr(one, "func", None), "attr", "") == "tool" for one in node.decorator_list):
                out[node.name] = tuple(arg.arg for arg in (*node.args.args, *node.args.kwonlyargs))
    return out


def topics(home=HERE):
    return {path.stem for path in (*(home / "guides").glob("*.md"), *(home / "libraries").glob("*/guides/*.md"))}


def calls(text, known):
    """Each call of a tool in these words, as Python reads it -> [(its words, ast.Call or None if Python can't read it)]"""
    out = []
    for piece in re.findall(r"```(?:python)?\n(.*?)```", text, re.S) + re.findall(r"(?<!`)`([^`\n]+)`(?!`)", re.sub(r"```.*?```", "", text, flags=re.S)):
        for found in re.finditer(rf"\b({'|'.join(sorted(known, key=len, reverse=True))})\(", piece) if known else ():
            depth, quote, end = 0, "", None
            for n in range(found.end() - 1, len(piece)):
                sign = piece[n]
                if quote:
                    quote = "" if sign == quote and piece[n - 1] != "\\" else quote
                elif sign in "\"'":
                    quote = sign
                elif sign in "([{":
                    depth += 1
                elif sign in ")]}" and not (depth := depth - 1):
                    end = n + 1
                    break
            words = piece[found.start():end]
            try:
                node = ast.parse(words, mode="eval").body
            except SyntaxError:
                node = None
            out.append((words, node if isinstance(node, ast.Call) else None))
    return out


def steps(page, known):
    """The calls of a page that stand in blocks of their own, in their order -> [(tool, {argument: value})]. A test plays those of each lesson, so that nobody learns what doesn't work"""
    out = []
    for piece in re.findall(r"```python\n(.*?)```", page.text, re.S):
        for _, node in calls(f"```python\n{piece}```", known):
            out.append((node.func.id, {name: ast.literal_eval(value) for name, value in (*zip(known[node.func.id], node.args), *((more.arg, more.value) for more in node.keywords))}))
    return out


def faults(page, known, home=HERE):
    """What is wrong with one page -> [lines]"""
    kind, heads, out = KINDS[page.kind], [head for head, _ in parts(page.text)], []
    out += [f"has no part '## {need}'" for need in kind.needs if need not in heads]
    if (many := sum(bool(re.match(r"\d+\. ", head)) for head in heads)) < kind.steps:
        out.append(f"has {many} numbered steps, '## 1. ...', and a {page.kind} has at least {kind.steps}")
    if not re.match(r"\s*# \S", page.text):
        out.append("needs a title behind its first line: # ...")
    seen = re.findall(r"<img\b[^>]*>|!\[[^\]]*\]\([^)]*\)", page.text)
    if len(seen) < kind.pictures:
        out.append(f"has {len(seen)} pictures, and a {page.kind} has at least {kind.pictures}")
    out += [f"shows a picture without saying in alt=\"...\" what one sees: {one[:90]}" for one in seen if not re.search(r"\balt=\"[^\"]{12,}\"|!\[[^\]]{12,}\]", one) and "divider" not in one]
    if page.picture and home == HERE and not (PICTURES / page.picture).is_file():
        out.append(f"docs/images has no {page.picture}")
    for words, node in calls(page.text, known):
        if node is None:
            out.append(f"has a call that nobody can make as it stands there: {words[:120]}")
            continue
        takes = known[node.func.id]
        if lost := [more.arg for more in node.keywords if more.arg and more.arg not in takes]:
            out.append(f"calls {node.func.id} with {', '.join(lost)}, but it takes: {', '.join(takes)}")
        if len(node.args) > len(takes):
            out.append(f"calls {node.func.id} with too much: {words[:120]}")
    out += [f"covers {name!r}, but no guide and no tool is called so" for name in page.covers if name not in known and name not in topics(home)]
    return [f"{page.path.relative_to(home).as_posix()} {one}" for one in out]


def owed(home=HERE):
    """The guides and tools that may still be without a page"""
    path = home / "study" / OWED
    return [line.strip() for line in path.read_text("utf-8").splitlines() if line.strip() and not line.startswith("#")] if path.is_file() else []


def wrong(home=HERE):
    """Everything that isn't as it should be, over all pages -> [lines]"""
    out, known, names = [], tools(home), {}
    for path in files(home):
        try:
            page = read(path)
        except ValueError as err:
            out.append(str(err))
            continue
        out += faults(page, known, home)
        for key in (page.name, page.address):
            if key in names and names[key] != path:
                out.append(f"{path.name} and {names[key].name} are both called {key!r}")
            names[key] = path
    covered, all_, later = {name for page in pages(home).values() for name in page.covers}, topics(home) | {*known}, owed(home)
    out += [f"{name} has no study page. Write one, or let the page of its area cover it. (Is it a small thing? Then add it to what that page covers, with a line under 'Small things')"
            for name in sorted(all_ - covered - {*later})]
    out += [f"study/{OWED} still names {name}, but {'it has a page now' if name in covered else 'nothing is called so'}: take that line out" for name in later if name in covered or name not in all_]
    return out


if __name__ == "__main__":
    lines = wrong()
    print("\n".join(lines) or f"{len(pages())} study pages, all in order. {len(owed())} guides and tools are still without one")
    raise SystemExit(bool(lines))
