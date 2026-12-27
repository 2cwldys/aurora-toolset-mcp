#!/usr/bin/env python3
"""make_buttons.py -- the buttons at the top of the README, the small numbers above them, and the arrows back to the top.

    runtime\\python.exe docs\\make_buttons.py            makes a button of each link there, a number for each section and an arrow every two screens, and draws them all into docs\\images
    runtime\\python.exe docs\\make_buttons.py --check    is each link a button, does each lead somewhere, are numbers and arrows where they belong, and is each picture as it is drawn here?

A new button: write a link like [Name](#its-heading) or [Name](docs/PAGE.md) between the two marks in README.md, wherever it shall stand, and run this.
Its sign is the one of the heading it leads to, or the first one of the page. A link may bring its own: [🎲 Name](docs/PAGE.md). The first button is the golden one.
A new section gets its number and its arrow from this, too. Python 3 standard library only.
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
STEPS, STEPS_END = "<!-- numbers: docs/make_buttons.py writes one for each section -->", "<!-- /numbers -->"
TOP = '<a id="readme-top"></a>'  # GitHub has no name of its own for the top of a page
ARROW = '<p align="right"><a href="#readme-top"><img src="docs/images/to_top.svg" alt="Back to the top" title="Back to the top" height="32"></a></p>'
FAR = 1400  # so many dots of the page lie between two arrows, or more: about two screens
HIGH, LOW = 44, 22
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


def sections(text):
    """[(what it is called, its anchor)] of the README's sections"""
    plain = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
    return [(SIGN.sub("", line).strip(), anchor(line)) for line in re.findall(r"^## +(.+?)\s*$", plain, re.M)]


def numbers(text):
    """A small number for each section, such as "1 > 2 > 3" """
    rows = [f'<a href="#{place}"><img src="docs/images/step_{n}.svg" alt="{n}: {escape(name)}" title="{escape(name)}" height="{LOW}"></a>' for n, (name, place) in enumerate(sections(text), 1)]
    return "\n".join([STEPS, *rows, STEPS_END])


def tall(line):
    """About how many dots of the page a line takes"""
    if "<img" in line and "divider.svg" not in line:
        return 420 if re.search(r'width="(?:[5-9]\d|100)%"', line) else 60
    return 26 if line.strip() else 8


def with_arrows(text):
    """The page with an arrow back to its top before a heading every two screens or so, and at its end"""
    lines, out, since, code = (text.rstrip("\n") + "\n\n").replace(f"{ARROW}\n\n", "").rstrip("\n").split("\n"), [], 0, False
    for line in lines:
        code ^= line.startswith("```")
        if re.match(r"#{2,3} ", line) and not code:
            at = next((n for n in range(len(out) - 1, max(-1, len(out) - 5), -1) if "divider.svg" in out[n]), len(out))  # the line between two sections stays with the next one
            if since - (goes := sum(map(tall, out[at:]))) > FAR:
                out[at:at], since = [ARROW, ""], goes
        out.append(line)
        since += tall(line)
    return "\n".join([*out, "", ARROW, ""])


def in_readme(button):
    alt = escape(f"{button.sign} {button.title}".strip())  # a sign that its page doesn't have stays with the link
    return f'<a href="{button.leads}"><img src="docs/images/{button.file}" alt="{alt}" height="{HIGH}"></a>'


def readme(text):
    """The README with a button for each link, a number for each section and its arrows"""
    text = text[:text.index(START)] + "\n".join([START, *map(in_readme, buttons(text)), END]) + text[text.index(END) + len(END):]
    if STEPS in text:
        text = with_arrows(text[:text.index(STEPS)] + numbers(text) + text[text.index(STEPS_END) + len(STEPS_END):])
        head = '<div align="center">'  # in one line with it, or a gap opens above the banner
        text = text if TOP in text else text.replace(head, head + TOP, 1) if text.startswith(head) else f"{TOP}\n{text}"
    return text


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


def key(wide, high, inner):
    """A small key in the colors of the buttons. inner: what is on it, and beside it"""
    return (f'<defs><linearGradient id="f" x2="0" y2="1"><stop stop-color="#33407a"/><stop offset="1" stop-color="#161d40"/></linearGradient></defs>'
            f'<rect x=".75" y=".75" width="{wide - 1.5}" height="{high - 1.5}" rx="6" fill="url(#f)" stroke="#c99a3b" stroke-width="1.5"/>{inner}</svg>\n')


def step(n, name, last=False):
    """The small number of a section, with a > to the next one"""
    wide, words = 20 if n < 10 else 24, long(str(n), 13)
    whole = wide if last else wide + 9
    on = f'<path d="M{wide + 4} 7.5l3.5 3.5l-3.5 3.5" fill="none" stroke="#c99a3b" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{whole}" height="{LOW}" viewBox="0 0 {whole} {LOW}" role="img" aria-label="{escape(name)}"><title>{escape(name)}</title>'
            + key(wide, LOW, f'<text x="{(wide - words) / 2:g}" y="15.5" font-family="{HEAD}" font-size="13" font-weight="700" fill="#f8e3ac" textLength="{words}" lengthAdjust="spacingAndGlyphs">{n}</text>' + on * (not last)))


def pictures(text):
    out = {button.file: drawn(button, not n) for n, button in enumerate(buttons(text))}
    if STEPS in text:
        its = sections(text)
        out |= {f"step_{n}.svg": step(n, name, n == len(its)) for n, (name, _) in enumerate(its, 1)}
        out["to_top.svg"] = ('<svg xmlns="http://www.w3.org/2000/svg" width="36" height="32" viewBox="0 0 36 32" role="img" aria-label="Back to the top"><title>Back to the top</title>'
                             + key(36, 32, '<path d="M18 24V9M11 15.5l7-7l7 7" fill="none" stroke="#f8e3ac" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'))
    return out


def drawn_already():
    return [path for some in ("button_*.svg", "step_*.svg", "to_top.svg") for path in IMAGES.glob(some)]


def wrong():
    """What is missing, old, or leads nowhere"""
    text = (ROOT / "README.md").read_text("utf-8")
    run = "Run: runtime\\python.exe docs\\make_buttons.py"
    out = [] if text == readme(text) else [f"README.md: a link at its top is no button yet, or a number or an arrow is not where it belongs. {run}"]
    for button in buttons(text):
        page, place = target(button.leads)
        if not button.leads.startswith("http") and (not page.is_file() or place and place not in [name for _, name in headings(page)]):
            out.append(f'README.md: the button "{button.title}" leads nowhere: {button.leads}')
    wanted = pictures(text)
    there = {path.name: path.read_text("utf-8") for path in drawn_already()}
    out += [f"docs/images/{name} {'is old' if name in there else 'is missing'}. {run}" for name, svg in wanted.items() if there.get(name) != svg]
    return out + [f"docs/images/{name} belongs to no link. {run}" for name in sorted({*there} - {*wanted})]


def main():
    parser = argparse.ArgumentParser(description="Makes the buttons at the top of the README, its numbers and its arrows")
    parser.add_argument("--check", action="store_true", help="draw nothing, only say what is old or missing")
    page = ROOT / "README.md"
    text = page.read_text("utf-8")
    if parser.parse_args().check:
        print("\n".join(faults := wrong()) or f"{len(buttons(text))} buttons and {len(sections(text))} sections, all in order")
        return 1 if faults else 0
    if (new := readme(text)) != text:
        page.write_text(new, "utf-8", newline="\n")
    wanted = pictures(new)
    for name, svg in wanted.items():
        (IMAGES / name).write_text(svg, "utf-8", newline="\n")
    for path in drawn_already():
        if path.name not in wanted:
            path.unlink()
    print(f"{len(buttons(new))} buttons, {len(sections(new)) if STEPS in new else 0} numbers, {new.count(ARROW)} arrows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
