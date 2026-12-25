"""An engine first, with libraries on top: the engine never imports what knows how to make things. See "Engine and libraries" in docs/DEVELOPING.md"""
import ast
import builtins
import symtable
import unittest
from pathlib import Path

import shelf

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


def imported(source):
    """The names of all modules that a source imports, also those inside of functions"""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (one.name.split(".")[0] for one in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module.split(".")[0]


def unknown(source):
    """The names that a source uses and nothing gives it, such as those of a file that it forgot to import"""
    top = symtable.symtable(source, "x", "exec")
    given, used = {*dir(builtins), "__file__", "__name__"}, set()

    def look(table):
        for one in table.get_symbols():
            if one.is_global() and not one.is_local() or table is top:
                if one.is_assigned() or one.is_imported() or one.is_namespace():
                    given.add(one.get_name())
                if one.is_referenced():
                    used.add(one.get_name())
        for inner in table.get_children():
            look(inner)
    look(top)
    return sorted(used - given)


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

    def test_a_library_names_those_that_it_needs(self):
        for name, folder in self.folders.items():
            for path in folder.glob("*.py"):
                others = {self.library[one] for one in imported(path.read_text("utf-8")) if self.library.get(one) in self.folders} - {name}
                if not path.stem.startswith("test_"):
                    self.assertLessEqual(others, {*shelf.SHELF[name].needs}, f"{name}/{path.name} uses them: say needs=(...) in its library.py")

    def test_every_library_in_a_folder_is_whole(self):
        self.assertEqual(shelf.BROKEN, {})
        self.assertEqual({*shelf.SHELF}, {*self.folders})
        names = [path.stem for folder in self.folders.values() for path in folder.glob("*.py") if path.stem != "library"] + [*self.files]
        self.assertEqual(sorted({name for name in names if names.count(name) > 1}), [], "Files are imported by their name, so each name is there once")
        for name, one in shelf.SHELF.items():
            self.assertTrue(one.what and list(one.folder.glob("test_*.py")), f"{name} needs a line about what it is for, and tests")
            for path in one.guides.values():
                self.assertRegex(path.read_text("utf-8"), r"\A<!-- wiki: [^|]+\|[^|]+\|[^|]+\|[^|]+(\|[^|]+)?-->\n# ", f"{path.name} begins with its line for the wiki: see shelf.py")

    def test_every_name_comes_from_somewhere(self):
        """A file that was moved forgets an import easily, and only the one sentence that needs it would show that"""
        self.assertEqual(unknown("import a\nb = a.c\ndef f(x):\n    global g\n    g = x\n    return [y for y in b if y] + d\n"), ["d"])
        for file, path in [*self.files.items(), *((path.stem, path) for folder in self.folders.values() for path in folder.glob("*.py"))]:
            self.assertEqual(unknown(path.read_text("utf-8")), [], f"{file} uses names that nothing gives it")

    def test_no_name_at_the_top_of_a_file_is_given_twice(self):
        """The second one would replace the first without a word, for everybody who uses it"""
        for file, path in [*self.files.items(), *((path.stem, path) for folder in self.folders.values() for path in folder.glob("*.py"))]:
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
