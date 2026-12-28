"""Tests of what is left out of a long answer (asides.py): only what a file names, never a warning, and each line of those files still fits something that a tool says"""
import re
import tempfile
import unittest
from pathlib import Path

import asides

HERE = Path(__file__).resolve().parent
# what the tools say, word by word as it came from them. A line of an asides.txt that fits none of these has been left behind by a new wording
SAID = {
    "new_area": """Made and saved: inn (Inn), City Interior 2, 7 x 7 tiles
Nobody named its size, so it was chosen to fit. Give your own if the user wants another.
4 rooms. Another one: the same words with "plan 2". In the order in which one comes to them, x and y in meters:
1 (way in): Corridor Exit, 1 tile, middle at x 5, y 35, to 2, 3
Mood: light as in InteriorTorchLit; orange light; background sound al_cv_houseamb1
Livingroom 1 1x2 at tile (3, 6), turned 1x
Doors: in 5 doorways
Lights of 49 tiles, 18 of them lit
Every room can be reached on foot.
C:\\nwn\\hak\\my_things.hak is now one of the haks of the module, for which the module was saved, closed and opened again. New things are in the palette under Custom.
1 door in Inn leads nowhere yet, so it is locked and says "Barred from the other side.": NormalDoor at (5.8, 35.0). new_area(inside_of=...) builds what is behind, link_areas joins two; both unlock them.""",
    "make_person": "Made 'Marta', blueprint marta: Human woman.\nMarta: stand behind the bar, (10.9, 65.1)\nnew item white_apron (White Apron and Beige Shirt), put together from pieces of the game",
    "make_item": "Made 'Dawn', blueprint dawn, from Longsword.\nTo give it to somebody: edit_blueprint or set_properties with wears=['dawn'].",
    "make_thing": """Made 'Dawn', blueprint dawn, from Longsword: glow in blue (#0c47ff).
To give it to somebody: edit_blueprint or set_properties with wears=['dawn']. To change it: make_thing again with name='Dawn'.
Made 'Marta's Tent', blueprint tent, scenery, 4.34 x 3.74 x 2.58 m.
To change it: make_thing again with name="Marta's Tent". To go on by hand in Blender: C:\\data\\for_blender\\things\\tent.glb, then make_placeable.""",
    "make_encounter": 'New in Old Crypt: ambush 1.\nAnd it happens again every time. Say "only once" for a single one.\nIt happens once. Say "comes back after ten minutes" for more.',
    "make_quest": 'Quest The Rats (RATS): Marta asks for it.\nThey say: "Will you see to it?" and at the end "Thank you." Other words: "the quest The Rats asks: \'...\' thanks: \'...\'".'}
LEFT = {
    "new_area": """Made and saved: inn (Inn), City Interior 2, 7 x 7 tiles
Nobody named its size, so it was chosen to fit.
4 rooms. In the order in which one comes to them, x and y in meters:
1 (way in): Corridor Exit, 1 tile, middle at x 5, y 35, to 2, 3
Mood: light as in InteriorTorchLit; orange light; background sound al_cv_houseamb1
Every room can be reached on foot.
C:\\nwn\\hak\\my_things.hak is now one of the haks of the module.
1 door in Inn leads nowhere yet, so it is locked and says "Barred from the other side.": NormalDoor at (5.8, 35.0).""",
    "make_person": "Made 'Marta', blueprint marta: Human woman.\nMarta: stand behind the bar, (10.9, 65.1)",
    "make_item": "Made 'Dawn', blueprint dawn, from Longsword.",
    "make_thing": "Made 'Dawn', blueprint dawn, from Longsword: glow in blue (#0c47ff).\nMade 'Marta's Tent', blueprint tent, scenery, 4.34 x 3.74 x 2.58 m.",
    "make_encounter": "New in Old Crypt: ambush 1.\nAnd it happens again every time.\nIt happens once.",
    "make_quest": 'Quest The Rats (RATS): Marta asks for it.\nThey say: "Will you see to it?" and at the end "Thank you."'}


class Asides(unittest.TestCase):
    def test_what_is_known_goes_and_all_else_stays(self):
        for tool, said in SAID.items():
            self.assertEqual(asides.short(tool, said), (LEFT[tool], True), tool)
            self.assertEqual(asides.short(tool, LEFT[tool]), (LEFT[tool], False), tool)

    def test_a_tool_that_nobody_wrote_about_says_all_of_it(self):
        self.assertEqual(asides.short("make_soup", "Made a soup.\n  Too much salt  in it"), ("Made a soup.\n  Too much salt  in it", False))

    def test_a_warning_is_never_touched_and_no_answer_gets_empty(self):
        for said in ("LOOK: To change it: make_thing again with name='Dawn'.", "NOT PLACED. To change it: make_thing again with name='Dawn'.", "To change it: make_thing again with name='Dawn'."):
            self.assertEqual(asides.short("make_thing", said), (said, False))

    def test_each_line_of_the_files_fits_what_a_tool_says(self):
        """Whoever words an answer anew changes its line, too, else it comes back into every long answer and nobody notices"""
        for tool, those in asides.known().items():
            said = "\n".join(SAID.values()) if tool == "every tool" else SAID[tool]
            for one in those:
                self.assertTrue(any(one.search(line) for line in said.split("\n")), f"{tool}: {one.pattern}")

    def test_what_is_written_here_is_what_the_tools_say(self):
        """The beginnings of these sentences stand in the program"""
        code = "\n".join(path.read_text("utf-8") for path in HERE.rglob("*.py") if not path.name.startswith("test_"))
        for words in ("chosen to fit. Give your own if the user wants another", "Another one: the same words with", "To change it: make_thing again with name=", "To go on by hand in Blender: ", "To give it to somebody: edit_blueprint or set_properties with wears=", "Other words: ",
                      "put together from pieces of the game", "for which the module was saved, closed and opened again", "builds what is behind, link_areas joins two; both unlock them", "for a single one", "Lights of "):
            self.assertIn(words, code)

    def test_a_library_brings_its_own_along(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            (home / "libraries" / "soups").mkdir(parents=True)
            (home / "libraries" / "soups" / "asides.txt").write_text("# make_soup\nStir it well\\. ?\n", "utf-8")
            self.assertEqual(asides.short("make_soup", "Made a soup. Stir it well. It is hot.", home), ("Made a soup. It is hot.", True))
            self.assertEqual(asides.short("make_soup", "Made a soup.", home), ("Made a soup.", False))


if __name__ == "__main__":
    unittest.main()
