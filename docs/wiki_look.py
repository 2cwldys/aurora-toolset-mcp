"""wiki_look.py -- how the wiki looks: the pages' names, order and pictures, and what is drawn around their text.

make_wiki.py makes the pages from the docs; this file only decorates them. To add a page, give it a line in PAGES: without one it still
appears, under "More" and with a plain header. Python 3 standard library only.
"""
import re
from html import escape
from typing import NamedTuple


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
        "STATUS": Page("Status", "✅", "Status", "What is proven, and what is not"),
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
        "scripts": Page("", "🧩", "Scripts", "Writing, compiling and changing scripts", "script.gif"),
        "events": Page("", "🔔", "Events", "When a script runs, and what it can ask for"),
        "recipes": Page("", "🍲", "Script recipes", "Ready-made pieces of NWScript"),
        "nwscript": Page("", "📐", "NWScript", "The language, its limits and compiler errors"),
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
def sky(width, height, body, label):
    """Northern lights over dark hills, as on the project's banner"""
    w, h = width, height
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
        '<defs><linearGradient id="n" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#0b0f24"/><stop offset="1" stop-color="#24305c"/>'
        '</linearGradient><linearGradient id="a" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#2fb487" stop-opacity=".1"/>'
        '<stop offset=".3" stop-color="#2fb487" stop-opacity=".75"/><stop offset=".65" stop-color="#7b5cc4" stop-opacity=".85"/>'
        '<stop offset="1" stop-color="#2fb487" stop-opacity=".45"/></linearGradient><linearGradient id="f" x1="0" x2="0" y1="0" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".35" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f'</linearGradient><mask id="m"><rect width="{w}" height="{h}" fill="url(#f)"/></mask><clipPath id="c"><rect width="{w}" height="{h}" rx="12"/>'
        f'</clipPath></defs><g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="url(#n)"/>'
        f'<path mask="url(#m)" fill="url(#a)" d="M0 {h*.25:.0f}C{w*.2:.0f} {-h*.15:.0f} {w*.3:.0f} {h*.45:.0f} {w*.5:.0f} {h*.15:.0f}'
        f'S{w*.8:.0f} {h*.4:.0f} {w} {h*.05:.0f}V{h*.7:.0f}C{w*.8:.0f} {h*.95:.0f} {w*.7:.0f} {h*.55:.0f} {w*.5:.0f} {h*.75:.0f}'
        f'S{w*.2:.0f} {h*.6:.0f} 0 {h*.85:.0f}Z"/><g fill="#fff">'
        + "".join(f'<circle cx="{(i * 137 + 41) % w}" cy="{(i * 53 + 9) % int(h * .6)}" r="{.7 + i % 3 * .3:.1f}" opacity=".7"/>' for i in range(w // 34))
        + f'</g><path fill="#101a1c" d="M0 {h*.86:.0f}Q{w*.18:.0f} {h*.68:.0f} {w*.4:.0f} {h*.88:.0f}T{w*.75:.0f} {h*.84:.0f}T{w} {h*.8:.0f}V{h}H0Z"/>'
        f'<rect y="{h-3}" width="{w}" height="3" fill="#c99a3b"/>{body}</g></svg>\n')


def icon(x, y, size, sign):
    return (f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="middle" dominant-baseline="central" '
            f'font-family="Segoe UI Emoji,Apple Color Emoji,Noto Color Emoji,sans-serif">{sign}</text>')


def header(page):
    words = 'font-family="Palatino Linotype,Palatino,Book Antiqua,Georgia,serif"'
    return sky(1000, 150, icon(82, 74, 60, page.icon)
               + f'<text x="150" y="72" font-size="42" font-weight="700" fill="#f8e3ac" {words}>{escape(page.title)}</text>'
               + f'<text x="152" y="106" font-size="21" fill="#fff" {words}>{escape(page.about)}</text>', f"{page.title}: {page.about}")


def card(page):
    return sky(360, 120, icon(180, 56, 58, page.icon), page.title)


def drawings(pages):
    """{file name in the wiki's images folder: svg}, for the {page name: Page} given"""
    drawn = {f"header-{name}.svg": header(page) for name, page in pages.items()}
    drawn.update({f"card-{page.name}.svg": card(page) for page in cards()})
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
        if page.picture:
            top += picture(page.picture, alts.get(page.picture, page.title))
        if guide:
            top += ("> [!NOTE]\n> The agent reads this page by itself before such a job, so you don't have to.\n"
                    "> It shows what you can ask for, and how to do the same by hand.\n\n")
        text = top + contents(text) + text
    text = no_wiki_links(text)
    ways = [f"⬅️ [{before.title}]({before.name})"] if before else []
    ways += ["🏠 [Home](Home)"] + ([f"[{after.title}]({after.name}) ➡️"] if after else [])
    return text.rstrip() + '\n\n<br>\n\n<div align="center">\n\n' + "  ·  ".join(ways) + "\n\n</div>\n"


# ---- Home, the sidebar and the footer ------------------------------------
def cards():
    first, more = PAGES[START], PAGES[MORE_ON_IT]
    return [first["SETUP"], first["USING"], first["README"], first["LOCAL_AGENT"], first["SAFETY"], more["Tools"]]


def grid(cells, columns):
    """A table of pictures. The empty lines make GitHub read what is between them as Markdown."""
    out = ["<table>"]
    for start in range(0, len(cells), columns):
        out.append("<tr>")
        for cell in cells[start:start + columns]:
            out += [f'<td width="{100 // columns}%" valign="top" align="center">', "", cell, "", "</td>"]
        out.append("</tr>")
    return "\n".join([*out, "</table>", ""])


def home(alts, guides, updates, more):
    """guides: {head: [Page]}, updates: [(title, page name)] newest first, more: [(title, page name)] of pages not named in PAGES"""
    show = lambda page: (f'[<img src="images/card-{page.name}.svg" alt="{escape(page.title)}" width="100%">]({page.name})\n\n'
                         f"**[{page.title}]({page.name})**<br>{page.about}")
    seen = lambda name, words, page: (f'[<img src="images/{name}" alt="{escape(alts.get(name, words))}" width="100%">]({page})\n\n'
                                      f"*“{words}”*<br>[How it does that]({page})")
    out = ['<img src="images/banner.jpg" alt="Aurora toolset MCP" width="100%">', "",
           '<div align="center">', "", '<img src="images/wiki_book.webp" alt="A giant book with a golden goblet, scrolls, ink and quill, and coins" width="300">', "", "### Say what you want. It is built in the real Aurora toolset.", "",
           "It works in the background with its own cursor, so your mouse and keyboard stay yours.", "",
           "**[🚀 Set it up](Setup)**  ·  **[💬 What to say](Using-it)**  ·  **[🎬 Take the full tour](Full-tour)**", "", "</div>", "",
           "## Where do you want to go?", "", grid([show(page) for page in cards()], 3),
           "## Your first area in four steps", "",
           "| | Do this | |", "|:---:|---|---|",
           "| **1** | Download the project, run `setup.cmd`, then `connect.cmd` | [Setup](Setup) |",
           "| **2** | Close the toolset and start a new Claude session | |",
           "| **3** | Say: *Make a small 8x8 rural area with a pond and a house in my module \"test\"* | [What to say](Using-it) |",
           "| **4** | Play the copy it made. If all is fine, tell it to put it into your module | [Safety](Safety) |", "",
           "> [!TIP]", "> Changed your mind? Just say so while it works. **Ctrl+Alt+End** stops it at once, from any program.", "",
           "## See it work", "", grid([seen(*one) for one in PICTURES], 2),
           "## Guides, by what you want to build", "", "| | Guide | What is in it |", "|:---:|---|---|"]
    for head, pages in guides.items():
        out += [f"| | **{head}** | |", *[f"| {page.icon} | [{page.title}]({page.name}) | {page.about} |" for page in pages]]
    out += ["", "## What is new", "", *[f"- [{title}]({name})" for title, name in updates[:3]], "- 📰 [All patch notes](Patch-notes)", "",
            f"## {MORE_ON_IT}", "", *[f"- {page.icon} [{page.title}]({page.name}): {page.about[0].lower()}{page.about[1:]}"
                                      for page in [PAGES[START]["LINUX"], *PAGES[MORE_ON_IT].values()]], ""]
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


def sidebar(guides, updates, more):
    row = lambda page: f"{page.icon} [{page.title}]({page.name})<br>"
    fold = lambda head, rows, is_open=False: ["<details open>" if is_open else "<details>", f"<summary><b>{head}</b></summary>", "", *rows, "", "</details>", ""]
    out = ["### 🏠 [Home](Home)", "", f"**{START}**", "", *[row(page) for page in PAGES[START].values()], "", f"**{GUIDES}**", ""]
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
