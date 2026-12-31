"""Tests of projects.py, which reads the projects of others where they lie, and of what programs get of them and of the wiki. The projects are made up here, so none needs to be fetched"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_harness as base  # noqa: F401  first: it keeps the tests away from the user's own files

import aurora_mcp
import projects
import reference
from mcp.server.mcpserver.exceptions import ToolError

MODULES = """[submodule "submodules/lamps"]
	path = submodules/lamps
	url = https://example.org/lamps.git
	branch = main
[submodule "submodules/gone"]
	path = submodules/gone
	url = https://example.org/gone
"""
TABLE = "| Folder | What it is | License |\n|---|---|---|\n| [lamps](https://example.org/lamps) by Ada | Makes lamps | MIT |\n"
FILES = {"lamps/README.md": "# Lamps\n\n## Oil\n\nFill it at dusk.\n\n## Wicks\n\nCut the wick short.\n", "lamps/package.json": '{"engines": {"node": ">=18"}, "dependencies": {"wick": "^2.0"}}',
         "lamps/lamps.nimble": 'version = "1"\nrequires "nim >= 2.0.14"\nrequires "oil >= 3", "glass"\n', "lamps/pyproject.toml": '[project]\nrequires-python = ">=3.10"\ndependencies = ["brass"]\n',
         "lamps/src/Lamp.csproj": '<Project><TargetFramework>net8.0</TargetFramework><PackageReference Include="Flame" Version="1.2" /></Project>',
         "lamps/src/Lamp.Tests.csproj": '<Project><PackageReference Include="NUnit" Version="9" /></Project>', "lamps/CDKEY.md": "## Keys\n\nHow a key is made.\n"}


class Projects(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, text in {".gitmodules": MODULES, "submodules/README.md": TABLE, **{f"submodules/{name}": text for name, text in FILES.items()}}.items():
            (path := self.home / name).parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, "utf-8")
        self.enterContext(mock.patch.object(reference, "HOME", self.home / "submodules"))
        self.enterContext(mock.patch.object(projects.shutil, "which", lambda name: "C:/node.exe" if name == "node" else None))

    def test_what_is_there_and_what_it_needs_stands_in_its_own_files(self):
        programs, takes = projects.needs("lamps")
        self.assertEqual([one[:2] for one in programs], [("node", ">=18"), ("nim", ">= 2.0.14"), ("dotnet", ">= 8.0"), ("python", ">=3.10")])
        self.assertEqual(takes, ["wick ^2.0", "oil >= 3", "glass", "Flame 1.2", "brass"])  # not what only its tests take
        said = aurora_mcp.look_up("lamps", "projects")
        self.assertRegex(said, r"(?s)## lamps: Makes lamps\nhttps://example\.org/lamps, license: MIT.*Needs node >=18 to run it: there.*Needs nim .*NOT on this computer.*Ask the user")
        self.assertRegex(aurora_mcp.look_up("everything", "projects"), r"(?s)- lamps: Makes lamps\. Here, but nim, dotnet is missing.*- gone: .*Not fetched")
        self.assertIn("submodule update --init --depth 1 submodules/gone", aurora_mcp.look_up("gone", "projects"))

    def test_an_update_is_known_at_once(self):
        (self.home / "submodules/lamps/lamps.nimble").write_text('requires "nim >= 3.0"\n', "utf-8")
        (self.home / "submodules/lamps/NEWS.md").write_text("## Lanterns\n\nThey hang now.\n", "utf-8")
        self.assertIn("Needs nim >= 3.0", aurora_mcp.look_up("lamps needs", "projects"))
        self.assertIn("They hang now.", aurora_mcp.look_up("lamps: lanterns", "projects"))

    def test_its_papers_answer_and_how_a_key_is_made_is_none_of_them(self):
        said = aurora_mcp.look_up("lamps: how long is the wick", "projects")
        self.assertIn("Cut the wick short.", said)
        self.assertIn("From lamps: https://example.org/lamps", said)
        self.assertEqual(projects.written("lamps"), ["README.md"])

    def test_a_library_says_how_it_uses_one(self):
        with mock.patch.object(projects, "USES", [{"lamps": lambda: "make_lamp"}]):
            self.assertIn("Our tools use it so: make_lamp", aurora_mcp.look_up("lamps", "projects"))

    def test_programs_get_the_same(self):
        got = json.loads(aurora_mcp.its_projects("lamps"))["projects"]
        self.assertEqual((got[0]["name"], got[0]["here"], got[0]["needs"][1]["here"]), ("lamps", True, False))
        self.assertEqual([one["name"] for one in json.loads(aurora_mcp.its_projects("all"))["projects"]], ["lamps", "gone"])
        self.assertIn("no project", json.loads(aurora_mcp.its_projects("nobody"))["trouble"])


class Real(unittest.TestCase):
    def test_each_submodule_has_its_row_and_its_license(self):
        for one in projects.all_of():
            with self.subTest(one.name):
                self.assertTrue(one.about and one.license, "a row in submodules/README.md")

    def test_what_is_kept_new_is_a_submodule(self):
        import re
        root = reference.HOME.parent
        kept = re.findall(r"dependency-name: submodules/(\S+)", (root / ".github/dependabot.yml").read_text("utf-8"))
        self.assertLessEqual({*kept}, {one.name for one in projects.all_of()})
        self.assertNotIn("nwnx", kept)  # it belongs to one build of the game

    def test_a_file_of_the_game_that_is_missing(self):
        if not (reference.HOME / "neverwinter.nim/neverwinter").is_dir():
            self.skipTest("neverwinter.nim isn't fetched here")
        self.assertIn("GffRoot", aurora_mcp.look_up("gff.nim", "formats"))
        with self.assertRaisesRegex(ToolError, "There is no file"):
            aurora_mcp.look_up("nobody.nim", "formats")


if __name__ == "__main__":
    unittest.main()
