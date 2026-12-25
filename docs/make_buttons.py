#!/usr/bin/env python3
"""make_buttons.py -- the buttons at the top of the README.

    runtime\\python.exe docs\\make_buttons.py            makes a button of each link there, and draws them all into docs\\images
    runtime\\python.exe docs\\make_buttons.py --check    is each link a button, does each lead somewhere, and is each picture as it is drawn here?

A new button: write a link like [Name](#its-heading) or [Name](docs/PAGE.md) between the two marks in README.md, wherever it shall stand, and run this.
Its sign is the one of the heading it leads to, or the first one of the page. A link may bring its own: [🎲 Name](docs/PAGE.md). The first button is the golden one.
Python 3 standard library only.
"""
import argparse
import re
import sys
from html import escape, unescape
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT, IMAGES = HERE.parent, HERE / "images"
START, END = "<!-- buttons: write a link between these marks, docs/make_buttons.py makes a button of it -->", "<!-- /buttons -->"
HIGH = 44
HEAD = "Palatino Linotype,Palatino,Book Antiqua,Georgia,serif"
SIGNS = "Segoe UI Emoji,Apple Color Emoji,Noto Color Emoji,sans-serif"
SIGN = re.compile("[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF]\ufe0f?")
# Signs that are too thin on a button as the letters of a computer draw them. These are pictures of their own, around the middle of the sign
DRAWN = {"\U0001F58C": '<path d="M-10 10.5q5-3.5 9.5 .5t10-1.5" fill="none" stroke="#1f7f86" stroke-width="3" stroke-linecap="round"/>'
                       '<g transform="translate(1.5 -2) rotate(42)" stroke="#2a1a06" stroke-linejoin="round"><path d="M-1.3-13q1.3-1.8 2.6 0L2.7 0h-5.4z" fill="#a3242f"/>'
                       '<path d="M-3 0h6v4h-6z" fill="#eef2fa"/><path d="M-3.2 4h6.4c1.2 3.8-.7 6.2-3.2 9c-2.5-2.8-4.4-5.2-3.2-9z" fill="#1f7f86"/></g>'}
# How wide each letter of the bold Palatino is, in thousandths of its size. Each text is told its width, so a button fits on computers without that font, too
WIDTHS = {letter: width for width, letters in {
    227: "'", 250: " .,:;", 278: "!", 296: "/", 333: "ijlt-()", 389: "frIJ", 444: "cs?", 500: "aexz0123456789+", 556: "ogvyF", 611: "bdhknpquELPS", 667: "BTXYZ", 714: "RC", 770: "KAUV",
    833: "wDGHNOQ&", 889: "m", 1000: "MW"}.items() for letter in letters}


class Button(NamedTuple):
    title: str
    leads: str
    sign: str

    @property
    def file(self):
        return f"button_{re.sub(r'[^a-z0-9]+', '_', self.title.lower()).strip('_')}.svg"


def anchor(heading):
    """The name GitHub gives a heading: small letters, hyphens for spaces, nothing else but the second half that some icons have, which nobody sees"""
    return re.sub(r"[^\w\-\ufe0f ]", "", heading.strip().lower()).replace(" ", "-")


def headings(path):
    """[(sign, anchor)] of a page"""
    plain = re.sub(r"^```.*?^```", "", path.read_text("utf-8"), flags=re.M | re.S)
    return [((SIGN.search(line) or [""])[0], anchor(line)) for line in re.findall(r"^#{1,6} +(.+?)\s*$", plain, re.M)]


def target(leads):
    """(page, anchor) of a link. The README's own page has no name in it"""
    name, _, place = leads.partition("#")
    return (ROOT / name if name else ROOT / "README.md"), place


def sign_of(leads):
    page, place = target(leads)
    if leads.startswith("http") or not page.is_file():
        return ""
    found = [sign for sign, name in headings(page) if not place or name == place]
    return next((sign for sign in found if sign), "")


def block(text):
    """What stands between the marks"""
    return text[text.index(START) + len(START):text.index(END)]


def buttons(text):
    """[Button] of the README, whether they still are plain links or not"""
    out = []
    for link in re.finditer(r'<a href="([^"]+)"><img src="docs/images/button_\w+\.svg" alt="([^"]+)"[^>]*></a>|\[([^\]]+)\]\(([^)\s]+)\)', block(text)):
        leads, name = (link[1], unescape(link[2])) if link[1] else (link[4], link[3])
        own = SIGN.match(name)
        out.append(Button(name[own.end():].strip() if own else name.strip(), leads, own[0] if own else ""))
    return out


def in_readme(button):
    alt = escape(f"{button.sign} {button.title}".strip())  # a sign that its page doesn't have stays with the link
    return f'<a href="{button.leads}"><img src="docs/images/{button.file}" alt="{alt}" height="{HIGH}"></a>'


def readme(text):
    """The README with a button for each link"""
    return text[:text.index(START)] + "\n".join([START, *map(in_readme, buttons(text)), END]) + text[text.index(END) + len(END):]


def long(text, size):
    return round(sum(WIDTHS.get(letter, 600) for letter in text) * size / 1000)


def drawn(button, first=False):
    """The picture: a key with a light upper edge and a shadow below, in the colors of the banner. The first one is golden"""
    sign, words = button.sign or sign_of(button.leads) or "\U0001F517", long(button.title, 18)
    own = DRAWN.get(sign.rstrip("\ufe0f"))
    wide = 44 + words + 18
    top, bottom, text, edge = ("#ffe9b0", "#c9943a", "#2a1a06", "#fff4d2") if first else ("#33407a", "#161d40", "#f8e3ac", "#c99a3b")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{HIGH}" viewBox="0 0 {wide} {HIGH}" role="img" aria-label="{escape(button.title)}"><title>{escape(button.title)}</title>'
            f'<defs><linearGradient id="f" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>'
            f'<rect x="1" y="5" width="{wide - 2}" height="38" rx="10" fill="{"#6d4a12" if first else "#070a1a"}"/>'
            f'<rect x="1.75" y="1.75" width="{wide - 3.5}" height="37" rx="9.5" fill="url(#f)" stroke="{edge}" stroke-width="1.5"/>'
            f'<path d="M12 4H{wide - 12}" stroke="#fff" stroke-opacity="{".7" if first else ".28"}" stroke-width="1.5" stroke-linecap="round"/>'
            + (f'<g transform="translate(24 20.5)">{own}</g>' if own else f'<text x="13" y="26.5" font-family="{SIGNS}" font-size="17">{sign}</text>') +
            f'<text x="42" y="26.5" font-family="{HEAD}" font-size="18" font-weight="700" fill="{text}" textLength="{words}" lengthAdjust="spacingAndGlyphs">{escape(button.title)}</text></svg>\n')


def pictures(text):
    return {button.file: drawn(button, not n) for n, button in enumerate(buttons(text))}


def wrong():
    """What is missing, old, or leads nowhere"""
    text = (ROOT / "README.md").read_text("utf-8")
    run = "Run: runtime\\python.exe docs\\make_buttons.py"
    out = [] if text == readme(text) else [f"README.md: a link at its top is no button yet. {run}"]
    for button in buttons(text):
        page, place = target(button.leads)
        if not button.leads.startswith("http") and (not page.is_file() or place and place not in [name for _, name in headings(page)]):
            out.append(f'README.md: the button "{button.title}" leads nowhere: {button.leads}')
    wanted = pictures(text)
    there = {path.name: path.read_text("utf-8") for path in IMAGES.glob("button_*.svg")}
    out += [f"docs/images/{name} {'is old' if name in there else 'is missing'}. {run}" for name, svg in wanted.items() if there.get(name) != svg]
    return out + [f"docs/images/{name} belongs to no link. {run}" for name in sorted({*there} - {*wanted})]


def main():
    parser = argparse.ArgumentParser(description="Makes the buttons at the top of the README")
    parser.add_argument("--check", action="store_true", help="draw nothing, only say what is old or missing")
    page = ROOT / "README.md"
    text = page.read_text("utf-8")
    if parser.parse_args().check:
        print("\n".join(faults := wrong()) or f"{len(buttons(text))} buttons, all in order")
        return 1 if faults else 0
    if (new := readme(text)) != text:
        page.write_text(new, "utf-8", newline="\n")
    wanted = pictures(new)
    for name, svg in wanted.items():
        (IMAGES / name).write_text(svg, "utf-8", newline="\n")
    for path in IMAGES.glob("button_*.svg"):
        if path.name not in wanted:
            path.unlink()
    print(f"{len(wanted)} buttons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
