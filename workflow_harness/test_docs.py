"""Tests of README and the docs: the cards, buttons and flow charts are drawn as they are described, their numbers are those of the code, and the wiki made of all pages is whole. They need only Python, so GitHub gives them a job of their own:
whoever changes a page doesn't wait for the tests of the code"""
import ast
import contextlib
import functools
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
os.environ.pop("AURORA_STUDY", None)  # these tests look at the study pages, all others do without them
sys.path[:0] = [str(ROOT / folder) for folder in ("docs", "patchnotes", "workflow_harness")]
import doubles  # noqa: E402
import make_buttons as buttons  # noqa: E402
import make_cards  # noqa: E402
import make_charts  # noqa: E402
import make_wiki  # noqa: E402
import notes  # noqa: E402
import study  # noqa: E402  (make_wiki knows where it lies)
import findindex  # noqa: E402
import tests_stay  # noqa: E402
import wiki_tavern as tavern  # noqa: E402


@functools.cache
def the_wiki():
    """All its pages, made once for all of these tests -> ({name: text}, [broken links])"""
    return make_wiki.build()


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

    def test_each_kind_of_check_has_its_live_badge_in_the_readme(self):
        """A new file in .github/workflows needs one, too. Each shows what its last run on main said, and leads to it"""
        text, place = (ROOT / "README.md").read_text("utf-8"), r"github\.com/2cwldys/aurora-toolset-mcp/actions/workflows/([\w.-]+)"
        badges = re.findall(rf'<a href="https://{place}\?query=branch%3Amain"><img src="https://img\.shields\.io/github/actions/workflow/status/2cwldys/aurora-toolset-mcp/([\w.-]+)\?branch=main&label=[\w%]+&[^"]*" alt="[^"]{{12,}}"', text)
        self.assertEqual(sorted(leads for leads, _ in badges), sorted(file.name for file in (ROOT / ".github" / "workflows").glob("*.yml")))
        self.assertTrue(all(leads == shows for leads, shows in badges), badges)
        live = re.findall(r'<img src="https://img\.shields\.io[^>]*>', text)
        self.assertEqual({re.search(r'height="(\d+)"', one)[1] if "height=" in one else "" for one in live}, {"18"}, "at that height they fit in one row, see the remark above them")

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
        for part in parts[1:-1]:  # one every so often, and always between two parts of the page. The last one stands at the end, however near that is
            self.assertGreater(sum(map(buttons.tall, part.split("\n"))), buttons.FAR if part is not parts[-2] else 0)
            self.assertRegex(part, r'\A\n\n(?:<img src="docs/images/divider\.svg"[^\n]*\n\n)?#{2,3} ')
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(buttons, "ROOT", Path(folder)), mock.patch.object(buttons, "IMAGES", Path(folder)):
            page = Path(folder, "README.md")
            line = f"## A\n{'words' + chr(10) * 2}" + "words\n" * (buttons.FAR // 26 - 5) + '\n<img src="docs/images/divider.svg" alt="" width="100%">\n\n## B\nend'
            self.assertEqual(buttons.with_arrows(line).count(buttons.ARROW), 1)  # the thin line before B is no picture, and belongs to B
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

    def test_the_wiki_is_made_from_its_own_copy(self):
        """The bundled Python knows the folder aurora_mcp of the original by itself. A copy of the project, made for a check, took the pages from there"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in ("study", "pitfalls"):
            (folder / f"{name}.py").write_text("raise SystemExit('from another folder')", "utf-8")
        done = subprocess.run([sys.executable, "-X", "utf8", "-c", "import sys, runpy\nsys.path.insert(0, sys.argv[1])\nprint(runpy.run_path(sys.argv[2], run_name='only looked at')['study'].__file__)",
                               str(folder), str(ROOT / "docs" / "make_wiki.py")], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual((Path(done.stdout.strip()), done.stderr), (ROOT / "aurora_mcp" / "study.py", ""))

    def test_each_page_of_the_wiki_knows_the_file_it_is_made_from(self):
        """python workflow_harness/wiki.py compare names it when a page in the wiki says something else"""
        files = make_wiki.written_in()
        self.assertEqual([name for name in the_wiki()[0] if name not in files], [])
        self.assertEqual([str(path) for path in files.values() if not path.is_file()], [])
        self.assertEqual({name for name in make_wiki.study.owed()} - {*make_wiki.study.topics(), *make_wiki.study.tools()}, set())

    def test_docs_make_a_whole_wiki(self):
        pages, broken = the_wiki()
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

    def test_the_inn_has_a_door_behind_every_sign(self):
        """Home shows a room and twelve signs. GitHub allows no script there, so each is a picture with a link, and the five parts of the room have to fit together to the point"""
        def size(name):  # of a .webp with movement or see-through parts: it says so itself
            data = (make_wiki.IMAGES / name).read_bytes()
            self.assertEqual(data[12:16], b"VP8X", name)
            return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1, len(data)
        pages, _ = the_wiki()
        for name, (page, words, about) in [one for beam in tavern.SIGNS.values() for one in beam.items()]:
            self.assertIn(page, pages)
            self.assertIn(f'title="{about}"', pages["Home"])
            self.assertTrue(size(f"sign_{name}.webp") and size(f"sign_{name}_tall.webp"), "a phone gets the one with larger letters")
        self.assertTrue(all(len(beam) == 4 for beam in tavern.SIGNS.values()), "each is a quarter of its beam")
        parts = [size(f"tavern_{name}.webp") for name, *_ in tavern.ROOM]
        self.assertEqual([wide for wide, _, _ in parts], [wide for _, wide, *_ in tavern.ROOM])
        self.assertEqual(len({high for _, high, _ in parts}), 1)
        self.assertLess(sum(weight for *_, weight in parts), 4_000_000, "everybody who opens the wiki loads the whole room")
        self.assertIn(")[<img", tavern.room())  # nothing between two parts, not even a space
        tall = tavern.signs("above", "https://github.com/a/b")
        self.assertEqual(tall.count('srcset="https://github.com/a/b/wiki/images/sign_'), 4, "GitHub mends the address of a picture on Home, but not that of its version for phones")

    def test_the_wiki_can_be_searched(self):
        """A drawn bar at the top of Home and the sidebar, and a page with all topics, made by itself. That its links lead somewhere is seen above"""
        pages, _ = the_wiki()
        for name in ("Home", "_Sidebar"):
            self.assertIn("(Find-it)" if name == "_Sidebar" else 'href="Find-it"', pages[name])
            self.assertRegex(pages[name], r'<img src="images/search_(wide|side)_light\.svg"')
        self.assertLess(pages["_Sidebar"].index("search_side"), pages["_Sidebar"].index("(Home)"), "at the top")
        look = make_wiki.look
        self.assertEqual([look.tavern.live(url) for url in ("https://github.com/a/b-c", "")], ["https://a.github.io/b-c/", "Find-it"])  # where GitHub Pages puts a project's page
        self.assertIn('width="100%"></picture>](https://a.github.io/b-c/)', look.home({}, {}, [], [], "https://github.com/a/b-c"))  # the bar itself leads there
        self.assertIn('href="https://github.com/a/b-c/search?type=wikis"', look.home({}, {}, [], [], "https://github.com/a/b-c"))
        self.assertIn("(https://a.github.io/b-c/)", look.sidebar({}, [], [], {}, "https://github.com/a/b-c"))
        self.assertTrue({f"search_{kind}_{shade}.svg" for kind in ("wide", "side") for shade in ("light", "dark")} <= set(make_wiki.DRAWN))
        for page in study.pages().values():
            self.assertIn(f"]({page.address})", pages["Find-it"], page.name)
        self.assertNotIn("[When it goes wrong]", pages["Find-it"], "a heading of many pages says nothing about any of them")

    def test_each_pitfall_stands_on_the_page_of_its_topic(self):
        text = notes.PITFALLS.read_text("utf-8")
        some = make_wiki.mended()
        self.assertEqual(sum(map(len, some.values())), len(re.findall(r"(?m)^- \*\*", text)))
        page = make_wiki.topic_page("Doors", ["- **A door is red:** (`doors.py`): it was painted. Test: `test_red`.", "- **It creaks** (`doors.py`): no oil.\n  Now there is."])
        self.assertIn("1. [A door is red](#p1)", page)
        self.assertIn("### 2. It creaks", page)
        self.assertIn("Where: (`doors.py`): no oil. Now there is.", page)

    def test_the_pages_of_a_part_have_an_order(self):
        """Whoever reads the backend from its beginning gets the way of a wish first, and among what one can build come first the preview, then the land, who lives there, what they wear, and what one meets"""
        there = study.pages()
        of_kind = lambda kind: [name for name, page in there.items() if page.kind == kind]
        self.assertEqual(of_kind("system")[:3], ["sentence", "driving", "module_files"])
        self.assertEqual(of_kind("feature")[:3], ["previewer", "control", "world"])
        self.assertLess(of_kind("feature").index("people"), of_kind("feature").index("armor"))
        self.assertEqual({*study.ORDER} - {*there}, set(), "study.ORDER names a page that is gone")
        self.assertEqual({*there} - {*study.ORDER}, set(), "put the page into study.ORDER, where a reader would look for it")

    def test_each_page_about_something_to_build_says_how_one_asks_for_it(self):
        """The window "What you can make" of our own toolset shows these sentences, and nothing where a page has none"""
        import gallery
        without = [name for name, *_, kind in gallery.listed() if kind == study.KINDS["feature"].part and not gallery.one(name)["says"]]
        self.assertEqual(without, [], 'write a few whole wishes below "## Say it like this", each one as *"what one says"*')

    def test_a_page_knows_its_updates(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(make_wiki, "NOTES", Path(folder)):
            for number, line in ((301, "small: [The Gilded Oak](../aurora_mcp/study/inn.md)"), (302, "feature: [Voices](../aurora_mcp/libraries/speech/study/voices.md) and [The Gilded Oak](../aurora_mcp/study/inn.md)"), (303, "none: only the checks are faster")):
                (Path(folder) / f"0{number}-x.md").write_text(f"# Update {number}: Thing {number}\n\n{notes.EXPLAINED}{line}\n", "utf-8")
            told = make_wiki.of_updates()
        self.assertEqual(told, {"voices": [(302, "Thing 302")], "inn": [(302, "Thing 302"), (301, "Thing 301")]})
        page = study.pages()["inn"]
        self.assertIn("- [Update 302](Update-0302): Thing 302\n- [Update 301](Update-0301): Thing 301", make_wiki.studied(page, {}, told, set()))
        self.assertNotIn("Its updates", make_wiki.studied(page, {}, {}, set()))


class Questions(unittest.TestCase):
    def test_a_question_of_a_user_names_the_page_of_the_wiki(self):
        """In a process of its own: the server keeps its files elsewhere in a test, and that has to be set before anything else is read"""
        done = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "aurora_mcp" / "test_wikipages.py"), "Asked"], capture_output=True, text=True, encoding="utf-8", timeout=600, cwd=ROOT)
        if "No module named 'mcp'" in done.stderr:
            self.skipTest("needs our packages, and python3 alone has none: the Windows computers of GitHub ask them")
        self.assertEqual(done.returncode, 0, done.stderr[-3000:])


class Search(unittest.TestCase):
    """The search bar that answers while one types: aurora_mcp/findindex.py makes its list, previewer/page/find.js finds in it"""
    ASKED = {"can it make boats": "Areas-and-the-land", "how do my friends play this": "Play-it-with-friends", "can people have their own voice": "Conversations-and-voices",
             "can I have custom classes and races": "Spells-classes-and-races-of-your-own", "is there a way to make shops": "Shops", "quests with a reward": "Quests",
             "change how the sky looks": "A-sky-from-a-sentence", "monsters patrol a route": "Patrols-and-the-map", "my own music": "Music-for-every-place",
             "what happens when a player dies": "When-a-player-dies", "a loading screen": "Loading-screens-of-your-own-places", "weapons with glowing runes": "Gear-with-a-name-and-magic",
             "shoop": "Shops", "tavren": "A-tavern-with-people-in-it", "musci": "Music-for-every-place"}

    def test_the_list_holds_every_page_and_part_of_the_project(self):
        with mock.patch.object(findindex.study, "pages", wraps=study.pages) as asked:
            data = findindex.index()
        self.assertLess(asked.call_count, 4, "all pages are read for each question, and whoever opens the window waits for it")
        addresses = {row[1] for row in data["pages"]}
        self.assertEqual([page.name for page in study.pages().values() if page.address not in addresses], [])
        self.assertLess(len(json.dumps(data)), 400_000, "a small file")

    def test_what_somebody_types_finds_the_page(self):
        if not (node := shutil.which("node")):
            self.skipTest("no Node.js here")
        with tempfile.TemporaryDirectory() as folder:
            self.assertTrue(findindex.write(folder))
            script = ("import { readFileSync } from 'node:fs'; import { pathToFileURL } from 'node:url';"
                      "const { find } = await import(pathToFileURL(process.argv[1])); const index = JSON.parse(readFileSync(process.argv[2], 'utf8'));"
                      "console.log(JSON.stringify(JSON.parse(process.argv[3]).map((q) => find(index, q, 3).map((one) => one.address))));")
            done = subprocess.run([node, "--input-type=module", "-e", script, str(ROOT / "previewer" / "page" / "find.js"), str(Path(folder) / "find.json"), json.dumps(list(self.ASKED))],
                                  capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        for (question, page), found in zip(self.ASKED.items(), json.loads(done.stdout)):
            self.assertIn(page, found, question)


class Drawn(unittest.TestCase):
    """Our own windows show the pages of the wiki, too: previewer/page/wikipage.js"""
    def test_each_page_looks_right_in_our_own_windows(self):
        """GitHub draws them for the wiki. In the window a line under a picture had its stars left, and a link with the whole address led nowhere"""
        try:
            import browser
        except ImportError:
            self.skipTest("needs our packages, and python3 alone has none: the check before each push draws them")
        node, program = shutil.which("node"), browser.on_windows()
        if not program or not node or subprocess.run([node, "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"], creationflags=browser.NO_WINDOW).returncode:
            self.skipTest("needs Node.js 22 and a browser")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            findindex.write(Path(folder) / "find")
            (Path(folder) / "index.html").write_text("<!doctype html><title>Pages</title>", "utf-8")
            places = {"page": ROOT / "previewer" / "page", "images": ROOT / "docs" / "images"}

            class Served(http.server.SimpleHTTPRequestHandler):
                protocol_version = "HTTP/1.1"  # the line stays open. With 1.0 the server closes it right after the last byte, and Windows cut the end of the largest file off then: "Failed to fetch"
                extensions_map = http.server.SimpleHTTPRequestHandler.extensions_map | {".js": "text/javascript"}  # Windows may know it as something else

                def translate_path(self, path):
                    first, _, rest = path.split("?")[0].lstrip("/").partition("/")
                    return str(places[first] / rest) if first in places else str(Path(folder) / path.lstrip("/"))

                def log_message(self, *_):
                    pass

            class Server(http.server.ThreadingHTTPServer):
                request_queue_size = 64  # else it sends the sixth away while the computer is busy

            with Server(("127.0.0.1", 0), Served) as server:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                got = subprocess.run([node, str(Path(__file__).with_name("drawn_pages.mjs")), program, folder, "", f"http://127.0.0.1:{server.server_port}/index.html", findindex.WIKI],
                                     capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=280)
                server.shutdown()
        self.assertEqual(got.returncode, 0, got.stderr[-2000:])
        saw = json.loads(got.stdout)
        self.assertEqual({"marks": saw["marks"], "nowhere": saw["nowhere"], "gone": saw["gone"]}, {"marks": [], "nowhere": [], "gone": []})
        self.assertGreater(min(saw["pages"], saw["pictures"]), 100)


class Study(unittest.TestCase):
    """The long pages of the wiki. Agents read them as well, in pieces"""
    def test_each_page_is_in_order_and_what_has_none_is_known(self):
        self.assertEqual(study.wrong(), [])

    def test_an_agent_gets_them_in_pieces(self):
        said, there = study.told(""), study.pages()
        for page in there.values():
            self.assertIn(f"\n- {page.name}: {page.about}", said)
        inn = study.told("inn")
        self.assertIn("\n3. 2. The barkeep\n", inn)
        self.assertIn("## For agents", inn)
        self.assertLess(len(inn), 4000, "what every agent gets first has to be short")
        self.assertEqual(study.told("inn: 3"), study.told("inn: the barkeep"))
        self.assertRegex(study.told("inn: 3"), r"\[Picture: Marta stands behind the bar")
        self.assertNotRegex(study.told("inn: all"), r"<img|<div|<!--")
        self.assertEqual(study.told("preview"), study.told("previewer"))  # by the tool that it is about
        self.assertEqual(study.told("The Gilded Oak"), inn)
        with self.assertRaisesRegex(ValueError, "There is no study page 'dragons'. There are: .*previewer"):
            study.told("dragons")
        with self.assertRaisesRegex(ValueError, "has no part 'cellar'. It has: Before you begin"):
            study.told("inn: cellar")

    def test_what_is_wrong_with_a_page_is_said(self):
        good = ('<!-- study: lesson | L | A lamp | How one is made | make_lamp, lamps | -->\n# A lamp\n\n## The task\n\nLight.\n\n## One way to do it\n\n```python\nmake_lamp("red", area="Hall")\n```\n\n'
                "## How to check it\n\nLook.\n\n## What often goes wrong\n\nNothing.\n")
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            for part in ("study", "guides"):
                (home / part).mkdir()
            (home / "aurora_mcp.py").write_text('@tool\ndef make_lamp(what, area=""):\n    pass\n\n\n@tool\ndef light(what):\n    pass\n', "utf-8")
            (home / "guides/lamps.md").write_text("# Lamps\n", "utf-8")

            def wrong(text, owed="light\n"):
                (home / "study/lamp.md").write_text(text, "utf-8")
                (home / "study" / study.OWED).write_text(owed, "utf-8")
                return "\n".join(study.wrong(home))
            self.assertEqual(wrong(good), "")
            self.assertEqual(study.steps(study.read(home / "study/lamp.md"), study.tools(home)), [("make_lamp", {"what": "red", "area": "Hall"})])
            for old, new, said in (
                    ("| lesson |".replace("| ", "", 1), "poem |", "has to begin with: <!-- study:"), ("## The task", "## Task", "has no part '## The task'"), ('area="Hall"', 'color="red"', "calls make_lamp with color, but it takes: what, area"),
                    ('area="Hall")', 'area=)', "has a call that nobody can make"), ('("red", area="Hall")', '("red", "Hall", "tall")', "calls make_lamp with too much"), ("Look.", '<img src="x.jpg" alt="Lamp">', "without saying in alt"),
                    ("make_lamp, lamps |", "make_lamp, lamps, oil |", "covers 'oil', but no guide and no tool is called so"), ("# A lamp", "A lamp", "needs a title")):
                self.assertIn(old, good)
                self.assertIn(said, wrong(good.replace(old, new, 1)), new)
            self.assertIn("light has no study page. Write one", wrong(good, ""))
            self.assertIn("still names lamps, but it has a page now", wrong(good, "light\nlamps\n"))
            self.assertIn("still names oil, but nothing is called so", wrong(good, "light\noil\n"))

    def test_no_page_has_a_line_of_the_games_own_scripts(self):
        """They belong to the makers of the game. We say in our own words what they do"""
        sys.path[:0] = [str(ROOT / "aurora_mcp")]
        import find_game  # noqa: F401  it tells by the environment where the game is
        if not os.environ.get("NWN_ROOT"):
            self.skipTest("needs the installed game")
        import tilebook
        words = lambda line: " ".join(re.findall(r"[a-z0-9]+", line.lower()))
        ours = {said for page in study.pages().values() for line in page.text.splitlines() if (said := words(line)).count(" ") > 5}
        files = tilebook.shipped()
        theirs = {said for name in files if name.endswith(".nss") for line in files[name].decode("cp1252", "replace").splitlines() if line.count(" ") > 5 and (said := words(line)) in ours}
        self.assertGreater(len(ours), 1000)
        self.assertEqual(theirs, set())

    def test_what_a_lesson_teaches_comes_out(self):
        """Each lesson is played call by call, as an agent would do it. Its last look at the wish has to find what the page says"""
        sys.path[:0] = [str(ROOT / "aurora_mcp")]
        import find_game  # noqa: F401  it tells by the environment where the game is
        if not os.environ.get("NWN_ROOT"):
            self.skipTest("needs the installed game")
        import shelf
        shelf.load()
        import paper
        known, lessons = study.tools(), [page for page in study.pages().values() if page.kind == "lesson"]
        for page in lessons:
            with self.subTest(page.name), paper.opened(None, looks_first=True) as module:
                looks = [module.call(tool, **given) for tool, given in study.steps(page, known) if tool != "helper"]  # that one needs the user's yes for their graphics card
                found = re.search(r"\| The list of the wish \| (\d+ of \d+)\.", page.text)
                last = [text for answer in looks for text in ([answer] if isinstance(answer, str) else answer) if isinstance(text, str) and "demands of the user" in text][-1]
                self.assertIn(f"{found[1]} demands of the user", last)


class Programs(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_no_name_stands_for_two_things_in_one_file(self):
        """Those that only this job looks at. The others: test_engine_rule.py"""
        self.assertEqual(doubles.twice(lambda file: file.startswith(doubles.APART)), [])


class Counts(unittest.TestCase):
    """Numbers that the pages name: 91 shapes, 28 kinds of rooms. Each is counted in the code or its data, read without loading it, for here is only Python"""
    WORDS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")

    def test_each_number_is_that_of_the_code(self):
        def said(path, name):
            """What stands behind `name =` in a file of aurora_mcp, as ast has it"""
            tree = ast.parse((ROOT / "aurora_mcp" / path).read_text("utf-8"))
            return next(node.value for node in tree.body if isinstance(node, ast.Assign) and any(getattr(one, "id", "") == name for one in node.targets))

        keys = lambda path, name: len(said(path, name).keys)
        pages = [ROOT / "README.md", ROOT / "docs/USING.md", ROOT / "docs/HOW_IT_WORKS.md", ROOT / "docs/make_cards.py", *(page.path for page in study.pages().values())]
        text = "\n".join(path.read_text("utf-8") for path in pages)
        voices = json.loads((ROOT / "tools/extra_voices.json").read_text("utf-8"))
        counts = {  # {how a page says it: how many there are}
            r"(\w+) shapes\b": sum(file.read_text("utf-8").count("\n@shape(") for file in (ROOT / "aurora_mcp/libraries/things").glob("*.py")),
            r"(\w+) kinds(?= of rooms| in ten styles|, from crypt)": len({one.elts[1].id for one in said("libraries/rooms/interiors.py", "ROOMS").elts}),
            r"(\w+) styles(?=:| \|)|kinds in (\w+) styles": len(said("furniture.py", "STYLES").elts) + 1,  # and plain, which has no words of its own
            r"(\w+) kinds: knocks": keys("libraries/sounds/noises.py", "KINDS") + keys("libraries/sounds/voices.py", "VOICES"),
            r"(\w+) tails\b": keys("libraries/bodies/bodyforms.py", "TAILS"),
            r"(\w+) kinds of wings": keys("libraries/bodies/bodyforms.py", "WINGS"),
            r"(\w+) kinds of horns": keys("libraries/bodies/bodyforms.py", "HORNS"),
            r"(\w+) (?:skin |hair )?colors\b(?= with| for|:)": said("colors.py", "MOST").value + 1,
            r"(?i)(six) dyes\b": len(said("colors.py", "LAYERS").keys) - 4,  # without the four of the body
            r"mixed from (\d+) (?:of them|voices)|There are (\d+), and each person": len(set(re.findall(r'"voices/(\w+)\.bin"', json.dumps(voices)))),
        }
        at_least = {r"[Mm]ore than (\d+) trades": len(said("libraries/people/people.py", "JOBS").elts),
                    r"[Mm]ore than ([\d,]+) pictures of the game": sum(1 for line in (ROOT / "aurora_mcp/textures.txt").read_text("utf-8").splitlines() if line.strip() and not line.startswith("#"))}
        number = lambda word: int(word.replace(",", "")) if word[0].isdigit() else self.WORDS.index(word.lower()) + 1 if word.lower() in self.WORDS else None
        for pattern, there, fits in [*((pattern, there, int.__eq__) for pattern, there in counts.items()), *((pattern, there, int.__lt__) for pattern, there in at_least.items())]:
            with self.subTest(pattern):
                found = [n for hit in re.finditer(pattern, text) if (n := number(next(one for one in hit.groups() if one))) is not None]
                self.assertTrue(found, "no page says it in these words any more: change the test with the words")
                self.assertEqual([n for n in found if not fits(n, there)], [], f"there are {there}")


class Theirs(unittest.TestCase):
    """What others write and agents read here. GitHub fetches it for this, so a pull request of dependabot is tried with their newest state"""
    def test_what_reads_it_needs_none_of_our_packages(self):
        """GitHub's look at the docs has a plain Python. The harness runs this file with such a one, too, also where Moonglow isn't fetched"""
        import moonglow
        self.assertTrue(callable(moonglow.findings))

    @unittest.skipUnless((ROOT / "submodules/moonglow-toolset/docs/findings.md").is_file(), "Moonglow isn't fetched here")
    def test_what_the_makers_of_moonglow_found_out_can_be_read(self):
        import moonglow
        some = moonglow.findings()
        self.assertGreater(len(some), 120, "They write it down in another way now: aurora_mcp/moonglow.py has to learn it")  # 181 in version 5.41.0
        self.assertGreater(sum(bool(checked) for _, _, checked in some), len(some) // 2, "Most of them say how they were checked")
        for head, text, _ in some[::12]:
            with self.subTest(head):
                self.assertIn(text[:80], moonglow.answer(head, (), (), None))


    def test_what_each_project_is_and_needs_can_be_read(self):
        """An update of theirs is taken as it is. If one says it in another way than before, this is red before anybody takes it"""
        import projects
        for one in projects.all_of():
            with self.subTest(one.name):
                self.assertTrue(one.about and one.license, "it has no row in submodules/README.md")
                self.assertIn(one.url, projects.answer(one.name))
        some = {one.name for one in projects.all_of() if one.here}
        for name, program in {"nasher": "nim", "neverwinter.nim": "nim", "anvil": "dotnet", "nwn-dm-mcp": "python", "smak": "node"}.items():
            if name in some:
                with self.subTest(name):
                    self.assertIn(program, [needed for needed, *_ in projects.needs(name)[0]])
                    self.assertIn("README.md", projects.written(name))

    def test_what_anvil_can_do_can_be_read(self):
        sys.path.append(str(ROOT / "aurora_mcp/libraries/nwnx"))
        import anvil
        import reference
        home = reference.HOME / anvil.FOLDER
        if not (home / anvil.SOURCE).is_dir():
            self.skipTest("Anvil isn't fetched here")
        samples, members, *_ = anvil.known(home, 0)
        self.assertGreater(len(samples), 8)  # 13 in release 8193.37.3, and 5764 members
        self.assertGreater(len(members), 4000, "They write it in another way now: aurora_mcp/libraries/nwnx/anvil.py has to learn it")
        self.assertRegex(" ".join(anvil.release(home)), r"^\d+\.\d+\S* net\d")

    def test_the_dungeon_master_still_has_what_our_words_need(self):
        sys.path.append(str(ROOT / "aurora_mcp/libraries/nwnx"))
        import dmseat
        import reference
        if not (reference.HOME / dmseat.FOLDER / "src").is_dir():
            self.skipTest("nwn-dm-mcp isn't fetched here")
        self.addCleanup(lambda: dmseat.now.end())
        self.assertEqual(dmseat.lost(dmseat.seat().can), [])


class PicturesOfTheToolset(unittest.TestCase):
    """docs/make_shots.py takes them in the real window with the installed game. What can be looked at without both: that each picture it cuts is one that the wiki has, and that its screen is taken"""
    def test_each_picture_it_takes_is_in_the_wiki_and_its_screen_is_taken(self):
        script = (ROOT / "docs" / "shots.mjs").read_text("utf-8")
        program = (ROOT / "docs" / "make_shots.py").read_text("utf-8")
        cuts = dict(re.findall(r'"(\w+)": \("(\w+)", ', program))
        self.assertGreater(len(cuts), 15)
        pages = "".join(f.read_text("utf-8") for f in [*(ROOT / "aurora_mcp" / "study").glob("*.md"), *(ROOT / "aurora_mcp" / "libraries").glob("*/study/*.md"), ROOT / "README.md"])
        for name, screen in {**cuts, "turned": "turned"}.items():
            with self.subTest(name):
                self.assertTrue((ROOT / "docs" / "images" / f"toolset_{name}.webp").is_file())
                self.assertIn(f"toolset_{name}.webp", pages)
                self.assertTrue(re.search(rf"\b(?:shot|asked)\('{screen}'\)", script), f"docs/shots.mjs never takes the screen {screen}")


if __name__ == "__main__":
    unittest.main()
