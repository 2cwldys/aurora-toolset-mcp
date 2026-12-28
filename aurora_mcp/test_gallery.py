"""What can be made, in pictures: what stands in the study pages comes out of them. With pages of its own, see AURORA_STUDY in study.py"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gallery  # noqa: E402

PAGES = {
    "candles": """<!-- study: feature | x | Candles | Light for a table | none | oak_wish.webp -->
# Candles

"This stands before the part, and nobody says it."

## Say it like this

| You say | What you get |
|---|---|
| *"Three candles on the table"* | Three, with `light` of [their own](lamps.md) |
| *"white wax"* | A color of its own: see below |
| **Yes, light them** or *"light the candles"*, *"let them burn"* | They burn |
| *Blow them all out.* | Dark again |
| You press the button | Nothing that one says |

```python
make_thing("a candle that nobody says")
```

Or *"a candle for each guest"*.

## Step by step

"This is said later."
""",
    "evening": """<!-- study: journey | x | An evening | From dusk to dawn | none | oak_room.webp -->
# An evening

> A tavern with a *warm* fire.

Some words.

> Somebody sings.
""",
    "backend": "<!-- study: system | x | How it works | Wheels | none | flow_page.svg -->\n# How it works\n",
}


class Gallery(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, text in PAGES.items():
            (folder / f"{name}.md").write_text(text, "utf-8")
        self.enterContext(mock.patch.dict(os.environ, AURORA_STUDY=str(folder)))

    def test_what_can_be_made_is_listed_and_not_how_it_works(self):
        self.assertEqual(gallery.listed(), [["candles", "Candles", "Light for a table", "oak_wish.webp", "What you can build"], ["evening", "An evening", "From dusk to dawn", "oak_room.webp", "Journeys"]])

    def test_each_sentence_that_one_says_comes_with_what_it_does(self):
        its = gallery.one("candles")
        self.assertEqual(its["says"], [["Three candles on the table", "Three, with light of their own"], ["Blow them all out.", "Dark again"], ["a candle for each guest", ""],
                                       ["white wax", "A color of its own"], ["light the candles", "They burn"], ["let them burn", "They burn"]])  # what is only a part of a wish stands last
        self.assertEqual((its["title"], its["picture"], its["address"].rpartition("/")[2]), ("Candles", "oak_wish.webp", "Candles"))

    def test_a_journey_gives_the_words_of_its_steps(self):
        self.assertEqual(gallery.one("evening")["says"], [["A tavern with a warm fire.", ""], ["Somebody sings.", ""]])

    def test_another_page_is_refused_by_name(self):
        for name in ("backend", "nothing"):
            with self.subTest(name), self.assertRaisesRegex(ValueError, f"There is no page '{name}'"):
                gallery.one(name)

    def test_the_window_asks_for_both(self):
        import asking
        self.assertEqual(asking.choices("gallery", None, ()), {"rows": gallery.listed()})
        self.assertEqual(asking.choices("gallery evening", None, ()), gallery.one("evening"))


if __name__ == "__main__":
    unittest.main()
