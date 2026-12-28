"""wiki_look.py -- how the wiki looks: the pages' names, order and pictures, and what is drawn around their text.

make_wiki.py makes the pages from the docs; this file only decorates them, and wiki_tavern.py draws the inn that the wiki is. To add a page, give it a line in PAGES: without one it still
appears, under "More" and with a plain header. Python 3 standard library only.
"""
import re
from html import escape
from typing import NamedTuple

import wiki_tavern as tavern  # beside this file


class Page(NamedTuple):
    name: str           # in the address, and shown by GitHub with spaces for the hyphens
    icon: str
    title: str
    about: str          # one line, for the header, Home and the cards
    picture: str = ""   # from docs/images, shown under the header


START, MORE_ON_IT, GUIDES, NEWS = "Start here", "For the curious", "Guides", "What is new"
# In the order people read them; Home, the sidebar and the buttons at the end of a page follow it
PAGES = {
    START: {
        "SETUP": Page("Setup", "🚀", "Setup", "Install it and connect it to Claude"),
        "USING": Page("Using-it", "💬", "Using it", "What to say, and what happens while it works"),
        "README": Page("Full-tour", "🎬", "Full tour", "Everything it can do, in moving pictures"),
        "LOCAL_AGENT": Page("Local-agent", "🏠", "The local agent", "A model on your own computer, without a usage limit"),
        "SAFETY": Page("Safety", "🔒", "Safety", "How your module stays safe, and where the limits are"),
        "LINUX": Page("Linux", "🐧", "Linux", "Experimental scripts for Wine"),
    },
    MORE_ON_IT: {
        "CONTEXT": Page("Who-does-what", "🗺️", "Who does what", "You, Claude, the local agent and its helper, on one page"),
        "HOW_IT_WORKS": Page("How-it-works", "🔧", "How it works", "Clicks without a mouse, and reading without guessing"),
        "Tools": Page("Tools", "🧰", "Tools", "Every tool the agent has, and what it does"),
        "QUALITY": Page("Quality", "🛡️", "Quality", "How old things are kept from breaking when something new comes"),
        "SPEED": Page("Speed", "⏱️", "Speed", "How often each wish makes the toolset wait, in the usual way and in fast mode"),
        "WITHOUT_TOOLSET": Page("Without-a-toolset", "📦", "Without a toolset", "Which tools make a module from files alone, and what still needs the toolset"),
        "STATUS": Page("Status", "✅", "Status", "What is proven, and what is not"),
        "TOOLSET_PARITY": Page("By-hand-and-by-agent", "⚖️", "By hand and by an agent", "What our own toolset has of Aurora and of Moonglow, line for line"),
        "DEVELOPING": Page("Working-on-it", "🛠️", "Working on it", "For people who change the tool"),
        "PITFALLS": Page("Pitfalls-for-builders", "🕳️", "Pitfalls for builders", "What went wrong once, and what keeps it from coming back"),
        "ENGINE": Page("Engine-and-libraries", "📚", "Engine and libraries", "What a library may use, and where it hangs itself up"),
    },
}
GUIDE_GROUPS = {
    "The world": {
        "areas": Page("", "🌲", "Areas", "New and larger areas, doors, triggers and waypoints", "larger.jpg"),
        "world": Page("", "🎨", "One world, one look", "What you say about your world is kept for all that comes"),
        "terrain": Page("", "⛰️", "Terrain", "Hills, water, roads, caves and buildings", "building.gif"),
        "caves": Page("", "🦇", "Caves, castles, houses", "Rooms and mood from words, and what lies behind a door", "caves.jpg"),
        "transitions": Page("", "🚪", "Transitions", "Ways between areas, linked in both directions", "transition.gif"),
        "objects": Page("", "🪑", "Placing objects", "People, furniture, doors, sounds and stores"),
    },
    "Who lives there": {
        "creatures": Page("", "🧙", "Creatures", "Classes, skills, spells and equipment", "character.gif"),
        "monsters": Page("", "🐺", "Monsters", "Finding the right creature for a party's level"),
        "encounters": Page("", "⚔️", "Encounters", "Ambushes, balance and experience"),
    },
    "Things to find": {
        "items": Page("", "💎", "Items and shops", "Magic items, armor and merchants", "item.gif"),
        "loot": Page("", "🗝️", "Loot", "Chests, locks and random treasure"),
        "models": Page("", "🛠️", "New models", "Placeables, items, armor and monsters modeled in Blender", "models.jpg"),
    },
    "Rules and magic": {},
    "Stories and scripts": {
        "conversations": Page("", "📜", "Conversations", "Talking, quests and the journal", "conversation.gif"),
        "colors": Page("", "🌈", "Text in color", "Colors and styles for talks, names, descriptions and scripts", "colortext_talk.webp"),
        "scripts": Page("", "🧩", "Scripts", "Writing, compiling and changing scripts", "script.gif"),
        "events": Page("", "🔔", "Events", "When a script runs, and what it can ask for"),
        "recipes": Page("", "🍲", "Script recipes", "Ready-made pieces of NWScript"),
        "nwscript": Page("", "📐", "NWScript", "The language, its limits and compiler errors"),
        "own_windows": Page("", "📋", "Windows in the game", "A notice board, a letter, a question, a password: buttons and fields"),
    },
    "The whole module": {
        "module": Page("", "🏰", "Module setup", "Properties, factions, the journal and testing"),
        "start": Page("", "🧭", "How the agent works", "The first thing it reads before each job"),
        "pitfalls": Page("", "🩹", "When the toolset stumbles", "Faults, what they mean, and the ways around them"),
        "windows": Page("", "🪟", "Step by step", "Working in the toolset's own windows, by names"),
        "haks": Page("", "🗃️", "Haks and 2da tables", "Look into them, change rows, make your own"),
        "custom_content": Page("", "📦", "Custom content", "CEP, haks, and files to share"),
    },
}
TOOL_GROUPS = {
    "session": "🔌 Opening, stopping and going on", "whole jobs in one call": "⚡ Whole jobs in one call", "seeing": "👀 Seeing",
    "hands": "🖱️ Clicking and typing", "by name (background mode)": "🪟 Windows and forms, by name", "the area view": "🗺️ The area view",
    "saving and checking": "💾 Saving and checking", "gameplay": "⚔️ Gameplay", "custom content": "📦 Custom content",
    "learning": "📓 Notes and skills",
}
PICTURES = (  # Home: picture, what to say, page
    ("building.gif", "Make a hamlet with a windmill by a wood", "Guide-terrain"),
    ("transition.gif", "Link the village with the meadow", "Guide-transitions"),
    ("character.gif", "Give the guard full plate and a frost sword", "Guide-creatures"),
    ("item.gif", "Make a longsword that deals cold damage", "Guide-items"),
    ("conversation.gif", "Let the guard greet players differently the second time", "Guide-conversations"),
    ("script.gif", "Write the script for it, and fix its mistakes", "Guide-scripts"),
)


def guide_page(topic):
    return f"Guide-{topic.replace('_', '-')}"


def of_library(path):
    """A guide of a library says in its first line what its page looks like: <!-- wiki: icon | title | one line about it | part of the wiki | picture, if any -->"""
    found = re.match(r"<!--\s*wiki:(.+?)-->", path.read_text("utf-8"), re.S)
    icon, title, about, head, picture = ([part.strip() for part in found[1].split("|")] if found else ["📄", path.stem, "", "The whole module"]) + ([""] if not found or found[1].count("|") < 4 else [])
    GUIDE_GROUPS.setdefault(head, {})[path.stem] = Page("", icon, title, about, picture)


def looks():
    """{key of a source in make_wiki.py: Page}"""
    found = {key: page for group in PAGES.values() for key, page in group.items()}
    for group in GUIDE_GROUPS.values():
        found.update({f"Guide-{topic}": page._replace(name=guide_page(topic)) for topic, page in group.items()})
    found["Patch-notes"] = Page("Patch-notes", "📰", "Patch notes", "What each update changed, and what it does for you")
    return found


# ---- pictures drawn here -------------------------------------------------
def drawings(pages, carded):
    """{file name in the wiki's images folder: svg}: a header for each of these pages, and a card for those that stand on a board somewhere"""
    drawn = {f"header-{page.name}.svg": tavern.header(page.icon, page.title, page.about) for page in pages}
    drawn.update({f"card-{page.name}.svg": tavern.card(page.icon, page.title) for page in carded})
    return drawn


# ---- around a page's text ------------------------------------------------
def headings(text):
    """[(level, words, anchor)] as GitHub makes them; what stands in code is no heading"""
    found, used, code = [], {}, False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            code = not code
        elif not code and (m := re.match(r"(#{1,6}) +(.+?)\s*$", line)):
            words = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", m[2]).replace("`", "").replace("**", "")
            anchor = re.sub(r"[^\w\-\ufe0f ]", "", words.lower()).replace(" ", "-")  # GitHub keeps the second half of some icons
            count = used[anchor] = used.get(anchor, -1) + 1
            found.append((len(m[1]), words, f"{anchor}-{count}" if count else anchor))
    return found


def contents(text):
    """Links to the parts of a page, if it has enough of them"""
    parts = [(re.split(r" \(|: | - ", words)[0].rstrip(":").replace("\\", "\\\\"), anchor) for level, words, anchor in headings(text) if level == 2]
    if len(parts) < 3:
        return ""
    return "**On this page:** " + " · ".join(f"[{words}](#{anchor})" for words, anchor in parts) + "\n\n---\n\n"


def no_wiki_links(text):
    """[[1, 2], [3, 4]] is a list here, but a link in GitHub's wikis. Code is left alone."""
    parts = re.split(r"(```.*?```|`[^`\n]*`)", text, flags=re.S)
    return "".join(part if i % 2 else part.replace("[[", "[<span></span>[") for i, part in enumerate(parts))


def picture(name, alt, width="640"):
    return f'<div align="center">\n\n<img src="images/{name}" alt="{escape(alt)}" width="{width}">\n\n</div>\n\n'


def dressed(text, page, alts, before=None, after=None, guide=False):
    """A page with its header, its parts, and the ways to the next pages"""
    if page.name != "Full-tour":  # that one opens with the banner and has its own list of parts
        text = re.sub(r"\A\s*# [^\n]*\n+", "", text)
        top = f'<img src="images/header-{page.name}.svg" alt="{escape(page.title)}: {escape(page.about)}" width="100%">\n\n'
        if page.picture and page.picture not in text:  # one is enough
            top += picture(page.picture, alts.get(page.picture, page.title))
        if guide:
            top += ("> [!NOTE]\n> The agent reads this page by itself before such a job, so you don't have to.\n"
                    "> It shows what you can ask for, and how to do the same by hand.\n\n")
        text = top + contents(text) + text
    text = no_wiki_links(text)
    ways = [f"⬅️ [{before.title}]({before.name})"] if before else []
    ways += ["🏠 [Home](Home)"] + ([f"[{after.title}]({after.name}) ➡️"] if after else [])
    return text.rstrip() + '\n\n<br>\n\n<div align="center">\n\n' + "  ·  ".join(ways) + "\n\n</div>\n"


# ---- the rooms, Home, the sidebar and the footer -------------------------
def grid(cells, columns):
    """A table of pictures. The empty lines make GitHub read what is between them as Markdown."""
    out = ["<table>"]
    for start in range(0, len(cells), columns):
        out.append("<tr>")
        for cell in cells[start:start + columns]:
            out += [f'<td width="{100 // columns}%" valign="top" align="center">', "", cell, "", "</td>"]
        out.append("</tr>")
    return "\n".join([*out, "</table>", ""])


def board(page):
    """What leads to a page: its card, its name, and one line about it"""
    return f'[<img src="images/card-{page.name}.svg" alt="{escape(page.title)}" width="100%">]({page.name})\n\n**[{page.title}]({page.name})**<br>{page.about}'


def rows(pages, head="| | Page | What is in it |"):
    return [head, "|:---:|---|---|", *[f"| {page.icon} | [{page.title}]({page.name}) | {page.about} |" for page in pages], ""]


def guide_rows(guides):
    out = ["| | Guide | What is in it |", "|:---:|---|---|"]
    for head, pages in guides.items():
        out += [f"| | **{head}** | |", *[f"| {page.icon} | [{page.title}]({page.name}) | {page.about} |" for page in pages]]
    return [*out, ""]


def the_curious():
    return [PAGES[START]["LINUX"], *PAGES[MORE_ON_IT].values()]


TOPICS = "Pitfalls by topic"
ROOMS = {  # pages that only lead on, each behind a sign of the inn. {part of the wiki: (its page, what is said there first)}
    "What you can build": (Page("What-you-can-build", "🍺", "What you can build", "Each area by itself: pictures, what to say, step by step"),
        "Take a seat at the bar. Each of these pages is about one thing that you can ask for: what it looks like, the words for it, a whole example step by step, and what to do when it doesn't come out as you meant it."),
    "Backend: how it works inside": (Page("How-it-is-built", "⚙️", "Backend: how it works inside", "The way of a wish, the toolset, the files, the checks: how it works, and why"),
        "Behind the bar, where the work is done. These pages are for whoever wants to know why it works, trust it with a module, or build on it."),
    "Journeys": (Page("Journeys", "🗺️", "Journeys", "From the first sentence to something finished"),
        "A journey goes the whole way, one step after the other, with what to say and a picture of what comes of it. You can follow it word by word."),
    "Lessons for agents": (Page("Lessons-for-agents", "🎓", "Lessons for agents", "Tasks with solutions, for Claude, a local agent, or both together"),
        "Each lesson has a task, one way to do it with the exact calls, how to check it, and what often goes wrong. An agent reads them with `guide('study')`. Give one to a local agent to see how far it gets, or let Claude do the task first and the local agent repeat it."),
    TOPICS: (Page("Pitfalls", "💀", "Pitfalls", "What one sees, why it happens, and what keeps it away"),
        "Every fault that was ever mended here is written down: what one sees, why it was so, and the test that watches over it now. Look up what you see before you search for long."),
    "Take part, and make it yours": (Page("Take-part", "🏆", "Take part", "How to give something back, and how to use all of this for your own purposes"),
        "There is always a free chair. You don't need to be a programmer: a good description of what went wrong helps, and an agent can do the rest with you."),
}


def rooms(learned, guides):
    """{page name: text} of the pages behind the signs"""
    out = {}
    for part, (page, words) in ROOMS.items():
        pages = learned.get(part, [])
        text = [f"# {page.title}", "", words, ""]
        if part == TOPICS:
            text += ["## Which topic is it?", "", *rows([one._replace(title=one.title.removeprefix("Pitfalls: ")) for one in pages], "| | Topic | |"),
                     "## All in one place", "", *rows([PAGES[MORE_ON_IT]["PITFALLS"], GUIDE_GROUPS["The whole module"]["pitfalls"]._replace(name=guide_page("pitfalls"))])]
        elif pages:
            text += [grid([board(one) for one in pages], 3)]
        if part == "What you can build":
            text += ["## All guides, short", "", "What an agent reads before each job, and good to look something up. One line tells what is in it.", "", *guide_rows(guides)]
        elif part == "Backend: how it works inside":
            text += [f"## {MORE_ON_IT}", "", *rows(the_curious())]
        elif part.startswith("Take part"):
            text += ["## Also good to know", "", *rows([PAGES[MORE_ON_IT][key] for key in ("DEVELOPING", "QUALITY", "ENGINE", "PITFALLS")])]
        out[page.name] = "\n".join(text)
    return out


def carded(learned):
    """The pages that stand on a board of a room"""
    return [page for part, pages in learned.items() if part != TOPICS for page in pages]


def home(alts, guides, updates, more, url):
    """The inn. guides: {head: [Page]}, updates: [(title, page name)] newest first, more: [(title, page name)] of pages not named in PAGES, url: of the repository, or \"\" """
    seen = lambda name, words, page: (f'[<img src="images/{name}" alt="{escape(alts.get(name, words))}" width="100%">]({page})\n\n'
                                      f"*“{words}”*<br>[How it does that]({page})")
    behind = [f"| [{words}]({page}) | {about} |" for beam in tavern.SIGNS.values() for page, words, about in beam.values()]
    behind += [f"| [{page.title}]({page.name}) | {page.about} |" for page in (PAGES[START]["SAFETY"], PAGES[START]["LOCAL_AGENT"], PAGES[MORE_ON_IT]["Tools"])]
    out = ['<img src="images/banner.jpg" alt="Aurora toolset MCP" width="100%">', "",
           tavern.bar(url, "search_wide"), "",
           '<div align="center"><sub>Click the bar and type: it finds the page while you type. '
           + (f'Every single word: <a href="{url}/search?type=wikis">GitHub\'s own search</a>. ' if url else '') + 'All topics and questions: <a href="Find-it">Find it</a>. '
           'Or just ask your agent: it names the page.</sub></div>', "",
           tavern.signs("above", url), "", tavern.room(), "", tavern.signs("below", url), "", tavern.signs("under it", url), "",
           '<div align="center">', "", "### Come in and sit down by the fire. Say what you want, and it is built in the real Aurora toolset.", "",
           "It works in the background with its own cursor, so your mouse and keyboard stay yours.", "",
           "<sub>Every sign is a door, and so are the people: ask the guard about safety, the bar about what you can have, and the big table about what others say.</sub>", "", "</div>", "",
           "## Your first area in four steps", "",
           "| | Do this | |", "|:---:|---|---|",
           "| **1** | Download the project, run `setup.cmd`, then `connect.cmd` | [Setup](Setup) |",
           "| **2** | Close the toolset and start a new Claude session | |",
           "| **3** | Say: *Make a small 8x8 rural area with a pond and a house in my module \"test\"* | [What to say](Using-it) |",
           "| **4** | Play the copy it made. If all is fine, tell it to put it into your module | [Safety](Safety) |", "",
           "> [!TIP]", "> Changed your mind? Just say so while it works. **Ctrl+Alt+End** stops it at once, from any program: [Stay in control](Stay-in-control).", "",
           "## See it work", "", grid([seen(*one) for one in PICTURES], 2),
           "## What is new", "", *[f"- [{title}]({name})" for title, name in updates[:5]], "- 📰 [All patch notes](Patch-notes)", "",
           "## Where do you want to go?", "",
           "| | What is there |", "|---|---|", *behind, "",
           "<details>", "<summary><b>Every guide, by what you want to build</b></summary>", "", *guide_rows(guides), "</details>", "",
           f"## {MORE_ON_IT}", "", *[f"- {page.icon} [{page.title}]({page.name}): {page.about[0].lower()}{page.about[1:]}" for page in the_curious()], ""]
    if more:
        out += ["## More", "", *[f"- [{title}]({name})" for title, name in more], ""]
    return "\n".join(out)


def by_the_hundred(updates, newest=20):
    """[(what the list is called, [its updates])]: the newest by themselves, for nobody looks through three hundred lines"""
    out, older = [("The newest updates", updates[:newest])], updates[newest:]
    while older:
        first = int(re.search(r"\d+", older[0][0])[0])
        many = sum(int(re.search(r"\d+", title)[0]) > (first - 1) // 100 * 100 for title, _ in older)
        out.append((f"Updates {int(re.search(r'\d+', older[many - 1][0])[0])} to {first}", older[:many]))
        older = older[many:]
    return out


def sidebar(guides, updates, more, learned, url=""):
    row = lambda page: f"{page.icon} [{page.title}]({page.name})<br>"
    fold = lambda head, rows, is_open=False: ["<details open>" if is_open else "<details>", f"<summary><b>{head}</b></summary>", "", *rows, "", "</details>", ""]
    out = [tavern.bar(url, "search_side"), "", "### 🏠 [Home](Home)", "", "### 🔎 [Find it](Find-it)", "", f"**{START}**", "", *[row(page) for page in PAGES[START].values()], "", "**The rooms**", ""]
    for part, (page, _) in ROOMS.items():
        out += fold(f"{page.icon} {page.title}", [f"➡️ [{page.about.partition(':')[0].partition(',')[0]}]({page.name})<br>", *[row(one._replace(title=one.title.removeprefix("Pitfalls: "))) for one in learned.get(part, [])]], part == "What you can build")
    out += [f"**{GUIDES}**", ""]
    for head, pages in guides.items():
        out += fold(head, [row(page) for page in pages])
    out += [f"**{NEWS}**", "", "📰 [Patch notes](Patch-notes)", ""]
    for head, some in by_the_hundred(updates):
        out += fold(head, [f"[{title.removeprefix('Update ')}]({name})<br>" for title, name in some])
    out += [f"**{MORE_ON_IT}**", "", *[row(page) for page in PAGES[MORE_ON_IT].values()], ""]
    if more:
        out += ["**More**", "", *[f"[{title}]({name})<br>" for title, name in more], ""]
    return "\n".join(out)


def footer(url):
    links = f" · [Repository]({url}) · [Report a problem]({url}/issues)" if url else ""
    return (f'<div align="center">\n\n🏠 [Home](Home){links}\n\n<sub>Made from the repository\'s docs by docs/make_wiki.py. '
            "Change the docs there: the next run replaces these pages.</sub>\n\n</div>\n")
