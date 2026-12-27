"""wiki_find.py -- the page "Find it" of the wiki: every topic and the things people ask, from A to Z, as links. It is made from the headings of the pages and from the questions.txt files that
look_up learns its questions from, so nobody writes it by hand. Python 3 standard library only."""
import re
import unicodedata

NAME = "Find-it"
EVERYWHERE = 3  # a heading that stands on so many pages says nothing about any of them: "Step by step", "When it goes wrong"


def questions(files):
    """{name of a study page: [what people ask about it]}: the lines "lesson NAME: question; question" of the questions.txt files"""
    out = {}
    for path in files:
        for line in path.read_text("utf-8").splitlines():
            if found := re.match(r"lesson ([\w-]+)(?: ~ [^:]+)?: (.+)", line):
                out.setdefault(found[1], []).extend(one.strip() for one in found[2].split(";") if one.strip())
    return out


def topics(pages, headings):
    """[(words, address, about)] of all pages and of their parts. pages: {address: (title, one line, text)}. headings: text -> [(level, words, anchor)]"""
    parts = {name: [(words, anchor) for level, words, anchor in headings(text) if level == 2] for name, (_, _, text) in pages.items()}
    often = {}
    for found in parts.values():
        for word in {words.lower() for words, _ in found}:
            often[word] = often.get(word, 0) + 1
    out = [(title, name, about) for name, (title, about, _) in pages.items()]
    out += [(words, f"{name}#{anchor}", f"in {pages[name][0]}") for name, found in parts.items() for words, anchor in found if often[words.lower()] < EVERYWHERE]
    return out


def letter(words):
    first = unicodedata.normalize("NFKD", re.sub(r"^\W+", "", words))[:1].upper()
    return first if "A" <= first <= "Z" else "#"


def listed(rows):
    """Under each letter its lines, and a line of letters that leads to them. rows: [(words, address, what stands behind)]"""
    by = {}
    for words, address, about in sorted({(row[0].lower(), row[1]): row for row in rows}.values(), key=lambda row: (row[0].lower().lstrip("\"'*"), row[1])):
        said = words.replace("[", "(").replace("]", ")")
        by.setdefault(letter(words), []).append(f"- [{said}]({address})" + (f" <sub>{about}</sub>" if about else ""))
    return by


def page(questions_, pages, headings):
    """The text of the page. questions_: {address of a page: [question]}"""
    asked = listed([(words[:1].upper() + words[1:], name, pages[name][0]) for name, some in questions_.items() if name in pages for words in some])
    known = listed(topics(pages, headings))
    out = ["# Find it", "", "Everything this wiki knows about, from A to Z. Your browser finds a word on this page with **Ctrl+F**. Or ask your agent in your own words: it names the page.", ""]
    for head, by, mark in (("What people ask", asked, "q"), ("All topics", known, "t")):
        out += [f"## {head}", "", " · ".join(f"[{key}](#{mark}-{'0' if key == '#' else key.lower()})" for key in sorted(by)), ""]
        for key in sorted(by):
            out += [f'<a id="{mark}-{"0" if key == "#" else key.lower()}"></a>', "", f"**{key}**", "", *by[key], ""]
    return "\n".join(out)
