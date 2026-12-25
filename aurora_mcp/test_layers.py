"""An engine first, with libraries on top: the engine never imports what knows how to make things. See "Engine and libraries" in docs/DEVELOPING.md"""
import unittest
from pathlib import Path

import shelf
from shelving import check, imported, twice, unknown

HERE = Path(__file__).resolve().parent
shelf.load()
# A library lives in a folder of its own, aurora_mcp/libraries/NAME (see shelf.py). These don't yet: they still lie among the files of the engine. Each other file there is engine
LIBRARIES = {
    "life": "company doing living",
    "rooms": "arrange furniture insides interiors moods rooms",
    "people": "faces people",
    "clothes": "cloaks tailor wardrobe",
    "weapons": "smithy",
    "things": "maker paintbox recipes shapebox things workshop",
    "monsters": "monsters moves",
    "tilesets": "hardplaces tilemix tilesets",
    "textures": "sharper swatchbook",
}
# Where the engine still imports from a library. This list only gets shorter: nothing new goes in, and what is mended goes out.
# aurora_mcp.py isn't in it: it holds the tools of all libraries until each brings its own
STILL = {
    "creatures": "faces wardrobe",
    "doll": "wardrobe",
    "driver": "rooms",
    "flags": "swatchbook",
    "jobs": "cloaks faces furniture insides interiors moods rooms wardrobe",
    "land": "moods rooms",
    "meant": "furniture people",
    "modelbox": "moves swatchbook things tilemix",
    "modeltext": "tilemix",
    "plans": "furniture insides interiors moods rooms",
    "rulebook": "sharper tilemix",
    "scenes": "wardrobe",
    "stage": "moves tilemix",
    "tilesense": "tilemix",
}


class Layers(unittest.TestCase):
    def setUp(self):
        self.files = {path.stem: path for path in HERE.glob("*.py") if not path.stem.startswith("test_")}
        self.library = {file: name for name, files in LIBRARIES.items() for file in files.split()}
        self.folders = {path.parent.name: path.parent for path in sorted(HERE.glob("libraries/*/library.py"))}
        self.library.update({path.stem: name for name, folder in self.folders.items() for path in folder.glob("*.py")})

    def test_every_file_of_a_library_is_there_once(self):
        named = [file for files in LIBRARIES.values() for file in files.split()]
        self.assertEqual(set(named) - set(self.files), set(), "Not there any more: take them out of LIBRARIES")
        self.assertEqual(len(named), len(set(named)), "A file belongs to one library")

    def test_the_engine_imports_no_library(self):
        found = {(file, one) for file, path in self.files.items() if file not in self.library and (file != "aurora_mcp" or self.library.get(one) in self.folders)
                 for one in imported(path.read_text("utf-8")) if one in self.library}
        known = {(file, one) for file, ones in STILL.items() for one in ones.split()}
        self.assertEqual(sorted(found - known), [], "The engine must not import a library. Let the library register itself, or hand over what is needed as an argument. Is the first one a library itself? Then add it to LIBRARIES")
        self.assertEqual(sorted(known - found), [], "Mended: take these out of STILL")

    def test_every_library_in_a_folder_is_whole(self):
        self.assertEqual(shelf.BROKEN, {})
        self.assertEqual({*shelf.SHELF}, {*self.folders})
        names = [path.stem for folder in self.folders.values() for path in folder.glob("*.py") if path.stem != "library"] + [*self.files]
        self.assertEqual(sorted({name for name in names if names.count(name) > 1}), [], "Files are imported by their name, so each name is there once")
        for name in self.folders:
            self.assertEqual(check(name), [], f"{name}: see docs/ENGINE.md")

    def test_every_name_comes_from_somewhere(self):
        """A file that was moved forgets an import easily, and only the one sentence that needs it would show that"""
        self.assertEqual(unknown("import a\nb = a.c\ndef f(x):\n    global g\n    g = x\n    return [y for y in b if y] + d\n"), ["d"])
        for file, path in [*self.files.items(), *((path.stem, path) for folder in self.folders.values() for path in folder.glob("*.py"))]:
            self.assertEqual(unknown(path.read_text("utf-8")), [], f"{file} uses names that nothing gives it")

    def test_no_name_at_the_top_of_a_file_is_given_twice(self):
        """The second one would replace the first without a word, for everybody who uses it"""
        for file, path in [*self.files.items(), *((path.stem, path) for folder in self.folders.values() for path in folder.glob("*.py"))]:
            self.assertEqual(twice(path.read_text("utf-8")), [], file)

    def test_imports_are_found_wherever_they_stand(self):
        self.assertEqual(sorted(imported("import a, b.c\ndef f():\n    from d import e\n    import g as h\nfrom . import i\n")), ["a", "b", "d", "g"])


if __name__ == "__main__":
    unittest.main()
