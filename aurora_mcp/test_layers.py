"""An engine first, with libraries on top: the engine never imports what knows how to make things. See "Engine and libraries" in docs/DEVELOPING.md"""
import ast
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Each file that isn't named here is engine
LIBRARIES = {
    "life": "company doing living",
    "rooms": "arrange furniture insides interiors rooms",
    "people": "faces people",
    "clothes": "cloaks tailor wardrobe",
    "weapons": "smithy",
    "things": "maker paintbox recipes shapebox things workshop",
    "monsters": "monsters moves voices",
    "tilesets": "hardplaces tilemix tilesets",
    "sounds": "ambience moods noises soundbook",
    "textures": "sharper swatchbook",
    "nwnx": "nwnx",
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
    "scenes": "soundbook voices wardrobe",
    "stage": "moves tilemix",
    "tilesense": "tilemix",
}


def imported(source):
    """The names of all modules that a source imports, also those inside of functions"""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (one.name.split(".")[0] for one in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module.split(".")[0]


class Layers(unittest.TestCase):
    def setUp(self):
        self.files = {path.stem: path for path in HERE.glob("*.py") if not path.stem.startswith("test_")}
        self.library = {file: name for name, files in LIBRARIES.items() for file in files.split()}

    def test_every_file_of_a_library_is_there_once(self):
        named = [file for files in LIBRARIES.values() for file in files.split()]
        self.assertEqual(set(named) - set(self.files), set(), "Not there any more: take them out of LIBRARIES")
        self.assertEqual(len(named), len(set(named)), "A file belongs to one library")

    def test_the_engine_imports_no_library(self):
        found = {(file, one) for file, path in self.files.items() if file not in self.library and file != "aurora_mcp"
                 for one in imported(path.read_text("utf-8")) if one in self.library}
        known = {(file, one) for file, ones in STILL.items() for one in ones.split()}
        self.assertEqual(sorted(found - known), [], "The engine must not import a library. Let the library register itself, or hand over what is needed as an argument. Is the first one a library itself? Then add it to LIBRARIES")
        self.assertEqual(sorted(known - found), [], "Mended: take these out of STILL")

    def test_no_name_at_the_top_of_a_file_is_given_twice(self):
        """The second one would replace the first without a word, for everybody who uses it"""
        for file, path in self.files.items():
            names = []
            for node in ast.parse(path.read_text("utf-8")).body:
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                    names.append(node.name)
                elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id not in {one.id for one in ast.walk(node.value) if isinstance(one, ast.Name)}:  # not X = more(X)
                    names.append(node.targets[0].id)
            self.assertEqual(sorted({name for name in names if names.count(name) > 1}), [], file)

    def test_imports_are_found_wherever_they_stand(self):
        self.assertEqual(sorted(imported("import a, b.c\ndef f():\n    from d import e\n    import g as h\nfrom . import i\n")), ["a", "b", "d", "g"])


if __name__ == "__main__":
    unittest.main()
