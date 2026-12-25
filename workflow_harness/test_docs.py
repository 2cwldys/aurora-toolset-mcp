"""Tests of README and the docs: the cards, buttons and flow charts are drawn as they are described, and the wiki made of all pages is whole. They need only Python, so GitHub gives them a job of their own:
whoever changes a page doesn't wait for the tests of the code"""
import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / folder) for folder in ("docs", "patchnotes", "workflow_harness")]
import make_buttons as buttons  # noqa: E402
import make_cards  # noqa: E402
import make_charts  # noqa: E402
import make_wiki  # noqa: E402
import notes  # noqa: E402
import tests_stay  # noqa: E402


class Pages(unittest.TestCase):
    def test_the_cards_of_the_readme_are_all_there(self):
        self.assertEqual(make_cards.wrong(), [])

    def test_each_link_at_the_top_of_the_readme_is_a_button(self):
        self.assertEqual(buttons.wrong(), [])
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(buttons, "ROOT", Path(folder)), mock.patch.object(buttons, "IMAGES", Path(folder)):
            page = Path(folder, "README.md")
            page.write_text(f"{buttons.START}\n[Start](#-start) [🎲 Play & win](GAME.md)\n[Talk](#-gone)\n{buttons.END}\n\n## 🚀 Start\n\n```\n## 🎲 no heading\n```\n### `Fast` mode, now\n## 🖌\ufe0f Paint\n", "utf-8")
            Path(folder, "GAME.md").write_text("# The game\n\n## 🎮 Rules\n", "utf-8")
            self.assertEqual(buttons.headings(page), [("🚀", "-start"), ("", "fast-mode-now"), ("🖌\ufe0f", "\ufe0f-paint")])
            said = "\n".join(buttons.wrong())
            for part in ("a link at its top is no button yet", 'the button "Talk" leads nowhere: #-gone', "button_start.svg is missing", "button_play_win.svg is missing"):
                self.assertIn(part, said)
            Path(folder, "button_old.svg").write_text("", "utf-8")
            with mock.patch.object(sys, "argv", ["make_buttons.py"]), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(buttons.main(), 0)
            self.assertEqual(buttons.wrong(), ['README.md: the button "Talk" leads nowhere: #-gone'])  # the old picture went away, too
            self.assertIn('<a href="GAME.md"><img src="docs/images/button_play_win.svg" alt="🎲 Play &amp; win" height="44"></a>', page.read_text("utf-8"))
            first, second = (ElementTree.parse(Path(folder, f"button_{name}.svg")).getroot() for name in ("start", "play_win"))
            self.assertEqual([text.text for text in first.iter() if text.tag.endswith("}text")], ["🚀", "Start"])  # the sign of its heading
            self.assertEqual([text.text for text in second.iter() if text.tag.endswith("}text")], ["🎲", "Play & win"])  # its own
            for one in (first, second):
                words = [text for text in one.iter() if text.tag.endswith("}text")][1]
                self.assertLess(int(words.get("x")) + int(words.get("textLength")), int(one.get("width")) - 10)

    def test_each_section_of_the_readme_has_its_number_and_an_arrow_leads_back(self):
        text = (ROOT / "README.md").read_text("utf-8")
        its = buttons.sections(text)
        self.assertGreater(len(its), 15)
        row = text[text.index(buttons.STEPS):text.index(buttons.STEPS_END)]
        self.assertEqual([place for place in re.findall(r'<a href="#([^"]+)">', row)], [place for _, place in its])
        self.assertLess(sum(int(re.search(r'width="(\d+)"', buttons.step(n, "", n == len(its)))[1]) + 5 for n in range(1, len(its) + 1)), 830)  # one row on GitHub's page
        self.assertTrue(text.startswith('<div align="center">' + buttons.TOP) and text.endswith(f"\n{buttons.ARROW}\n"))
        parts = text.split(buttons.ARROW)
        self.assertGreater(len(parts), 8)
        for part in parts[1:-1]:  # one every so often, and always between two parts of the page
            self.assertGreater(sum(map(buttons.tall, part.split("\n"))), buttons.FAR)
            self.assertRegex(part, r'\A\n\n(?:<img src="docs/images/divider\.svg"[^\n]*\n\n)?#{2,3} ')
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(buttons, "ROOT", Path(folder)), mock.patch.object(buttons, "IMAGES", Path(folder)):
            page = Path(folder, "README.md")
            long = "words\n" * 80
            page.write_text(f"{buttons.STEPS}\n{buttons.STEPS_END}\n{buttons.START}\n{buttons.END}\n\n## 🚀 Start & go\n\n{long}\n```\n## no heading\n```\n\n## 🎲 Play\n\nshort\n\n## The end\n", "utf-8")
            for new in ("Later", "Last of all"):  # a section more: numbers and arrows follow, and nothing is there twice
                with mock.patch.object(sys, "argv", ["make_buttons.py"]), contextlib.redirect_stdout(io.StringIO()):
                    buttons.main()
                self.assertEqual(buttons.wrong(), [])
                page.write_text(page.read_text("utf-8").rstrip() + f"\n\n## {new}\n", "utf-8")
                self.assertIn("a number or an arrow is not where it belongs", buttons.wrong()[0])
            with mock.patch.object(sys, "argv", ["make_buttons.py"]), contextlib.redirect_stdout(io.StringIO()):
                buttons.main()
            made = page.read_text("utf-8")
            self.assertEqual([made.count(one) for one in (buttons.TOP, buttons.ARROW, "step_5.svg", "step_6.svg")], [1, 2, 1, 0])
            self.assertIn('<a href="#-start--go"><img src="docs/images/step_1.svg" alt="1: Start &amp; go" title="Start &amp; go" height="22"></a>', made)
            self.assertLess(made.index(buttons.ARROW), made.index("## 🎲 Play"))
            for path in Path(folder).glob("*.svg"):
                ElementTree.parse(path)
            self.assertEqual({path.name for path in Path(folder).glob("*.svg")}, {"to_top.svg", *(f"step_{n}.svg" for n in range(1, 6))})

    def test_the_flow_charts_are_drawn_as_they_are_described(self):
        self.assertEqual(make_charts.wrong(), [])
        for name, (texts, about, forms) in make_charts.CHARTS.items():
            for form, ((wide, high), boxes, ways) in forms.items():
                with self.subTest(chart=name, form=form):
                    self.assertEqual(set(boxes), set(texts))
                    sides = {key: (x - w / 2, y - h / 2, x + w / 2, y + h / 2) for key, (x, y, w, h) in boxes.items()}
                    for key, (left, top, right, low) in sides.items():
                        self.assertTrue(0 < left and 0 < top and right < wide and low < high - 3, key)
                        self.assertFalse([other for other, (l, t, r, b) in sides.items() if other != key and l < right and left < r and t < low and top < b], key)
                    for start, end, _, _ in ways:  # each way ends at a box that is there
                        make_charts.way(boxes, start, end)
        for page in (ROOT / "README.md", *(ROOT / "docs").glob("*.md")):
            self.assertNotIn("```mermaid", page.read_text("utf-8"), f"{page.name}: GitHub lays its buttons over such a chart. Draw it with docs/make_charts.py")

    def test_the_real_chain(self):
        self.assertEqual(notes.chain(), [])

    def test_each_pitfall_says_what_one_sees_and_names_files_that_are_there(self):
        text = notes.PITFALLS.read_text("utf-8")
        entries, there = re.findall(r"(?m)^- .+(?:\n  .+)*", text), {path.name for ending in ("py", "js") for path in ROOT.rglob(f"*.{ending}")}
        self.assertGreater(len(entries), 40)
        for entry in entries:
            self.assertEqual([name for name in re.findall(r"`([\w-]+\.(?:py|js))`", entry) if name not in there], [], entry)
        for part in text.partition("## The toolset's windows")[0].split("\n## ")[1:]:
            self.assertTrue(all(re.match(r"- \*\*.+?\*\*", entry) for entry in re.findall(r"(?m)^- .+", part)), part[:40])
        self.assertTrue(notes.pitfalls(["aurora_mcp/hakbox.py"]))  # who is about to change that file reads them first

    def test_the_page_about_quality_has_a_place_for_the_numbers(self):
        """tests_stay.py count --write puts them there"""
        page = (ROOT / tests_stay.PAGE).read_text("utf-8")
        self.assertRegex(page, r"<!-- counted: .+ -->\nOn \d{4}-\d\d-\d\d, after update \d+, there were \*\*[\d,]+ tests\*\*")
        self.assertEqual(len(tests_stay.COUNTED.findall(page)), 1)

    def test_each_library_stands_in_the_docs(self):
        text = (ROOT / "docs/HOW_IT_WORKS.md").read_text("utf-8")
        missing = [path.parent.name for path in (ROOT / "aurora_mcp/libraries").glob("*/library.py") if f"`libraries/{path.parent.name}`" not in text]
        self.assertEqual(missing, [], "docs/HOW_IT_WORKS.md says in one line for each library what its files are for")

    def test_docs_make_a_whole_wiki(self):
        pages, broken = make_wiki.build()
        self.assertEqual(broken, [])
        guides = [path.stem for path in (*make_wiki.GUIDES.glob("*.md"), *make_wiki.LIBRARIES.glob("*/guides/*.md"))]
        self.assertGreater(len(guides), 20)
        for topic in guides:
            self.assertIn(f"({make_wiki.look.guide_page(topic)})", pages["Home"])
            self.assertIn(f"Guide-{topic}", make_wiki.look.looks(), "docs/wiki_look.py has no line for this guide")
        self.assertIn("### list_door_slots", pages["Tools"])
        self.assertIn("(How-it-works)", pages["Working-on-it"])
        if make_wiki.repository():
            self.assertNotRegex(pages["Full-tour"] + pages["Setup"], r"\]\((\.\./)?(submodules|nwntilemaker)")
        self.assertIn("(Update-0001)", pages["Patch-notes"])
        self.assertIn("(Patch-notes)", pages["_Sidebar"])
        self.assertIn('src="images/banner.jpg"', pages["Full-tour"])
        self.assertNotIn("docs/images", pages["Full-tour"])
        self.assertNotIn(".md", "".join(re.findall(r'href="([^"]*)"', pages["Full-tour"])))  # also the links around pictures lead to pages
        for name, text in pages.items():  # every picture is there, and every link leads to a page and a part of it
            for picture in re.findall(r'src="images/([^"]+)"', text):
                self.assertTrue(picture in make_wiki.DRAWN or (make_wiki.IMAGES / picture).is_file(), f"{name}: {picture}")
            plain = re.sub(r"```.*?```", "", text, flags=re.S)
            for page, part in re.findall(r"\]\(([\w-]*)(?:#([^)]*))?\)", plain) + re.findall(r'href="([\w-]*)(?:#([^"]*))?"', plain):
                if page and not make_wiki.repository() and (make_wiki.ROOT / page).exists():
                    continue  # no git here, so its address on GitHub is unknown
                self.assertIn(page or name, pages, name)
                if part:
                    self.assertIn(part, [anchor for _, _, anchor in make_wiki.look.headings(pages[page or name])] + re.findall(r'<a id="([^"]+)">', pages[page or name]), name)
            self.assertNotIn("[[", re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S), f"{name}: GitHub would make a link of it")
        for svg in make_wiki.DRAWN.values():
            ElementTree.fromstring(svg)


if __name__ == "__main__":
    unittest.main()
