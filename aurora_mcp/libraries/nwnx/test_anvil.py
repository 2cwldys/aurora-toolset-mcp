"""Tests of what look_up takes from Anvil's source. The source is made up here, so it needn't be fetched"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402, F401  first: it keeps the tests away from the user's own files

import anvil
import aurora_mcp
import reference
from mcp.server.mcpserver.exceptions import ToolError

HELLO = """/*
 * Say hello to each player that joins the server.
 */
namespace Samples
{
  [ServiceBinding(typeof(HelloService))]
  public class HelloService
  {
    public HelloService() { NwModule.Instance.OnClientEnter += Greet; }
  }
}
"""
LAMP = """namespace Anvil.API
{
  /// <summary>
  /// A lamp that burns oil.
  /// </summary>
  public sealed partial class NwLamp : NwObject
  {
    /// <summary>
    /// Lights this <see cref="NwLamp"/>.
    /// </summary>
    /// <param name="hours">For so long.</param>
    [Obsolete]
    public void LightWick(int hours = 2)
    {
      return Burn(hours);
    }

    private void Burn(int hours) {}

    public string? Oil { get; set; }

    public event Action<NwLamp> OnWentOut
    {
      add => 1;
    }
  }

  public enum LampKind { Small }
}
"""


class Anvil(unittest.TestCase):
    def setUp(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for path, text in {f"{anvil.SAMPLES}/HelloService.cs": HELLO, f"{anvil.SOURCE}/API/NwLamp.cs": LAMP, "CHANGELOG.md": "# Changelog\n## Unreleased\n## 9000.1.2 (NWN 9000)\n## 8999.1\n", "NWN.Anvil/NWN.Anvil.csproj": "<TargetFramework>net12.0</TargetFramework>", f"{anvil.SOURCE}/API/NwLamp.More.cs": "public sealed partial class NwLamp : NwObject\n{\n}\n"}.items():
            (file := home / anvil.FOLDER / path).parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, "utf-8")
        self.enterContext(mock.patch.object(reference, "HOME", home))
        anvil.known.cache_clear()
        self.addCleanup(anvil.known.cache_clear)

    def test_what_others_can_call_with_what_is_said_of_it(self):
        found = anvil.members(LAMP, "NwLamp.cs")
        self.assertEqual([(one.of, one.name) for one in found], [("", "NwLamp"), ("NwLamp", "LightWick"), ("NwLamp", "Oil"), ("NwLamp", "OnWentOut"), ("", "LampKind")])  # not Burn: it is private
        self.assertEqual(found[1].about, "Lights this NwLamp . hours: For so long.".replace(" .", "."))
        self.assertEqual(found[2].line, "public string? Oil")

    def test_plain_words_and_names(self):
        said = aurora_mcp.look_up("say hello when a player joins", "anvil")
        self.assertIn("public class HelloService", said)
        self.assertIn("runs only on a server", said)
        said = aurora_mcp.look_up("light a lamp", "anvil")
        self.assertIn("NwLamp: `public void LightWick(int hours = 2)` Lights this", said)
        self.assertNotIn("HelloService", said)
        self.assertIn("LightWick", anvil.answer("NwLamp.LightWick()"))
        self.assertEqual(anvil.answer("NwLamp").count("class NwLamp"), 1)  # written in two files, and one thing
        self.assertIn("Its samples: HelloService.", anvil.answer("pudding"))

    def test_a_project_begins_with_the_sample_that_fits(self):
        """Its versions are those of the submodule, so an update of it is an update of what is written"""
        with tempfile.TemporaryDirectory() as there:
            what = "make an Anvil plugin called bells that says hello when a player joins"
            self.assertIn("begins with their sample HelloService", anvil.project(what, Path(there)))
            made = {path.name: path.read_text("utf-8") for path in (Path(there) / "anvil/Bells").iterdir()}
            self.assertEqual({*made}, {"Bells.csproj", "HelloService.cs"})
            self.assertRegex(made["Bells.csproj"], r'(?s)net12\.0.*Include="NWN\.Anvil" Version="9000\.1\.2"')
            self.assertRegex(made["HelloService.cs"], r"(?s)Copyright \(c\) 2020 Jorteck.*namespace Bells")
            with self.assertRaisesRegex(ValueError, "there already"):
                anvil.project(what, Path(there))
        self.assertFalse(anvil.makes("make a tavern with an anvil and a script"))
        self.assertFalse(anvil.makes("run my module for 20 players"))

    def test_without_it_the_answer_says_how_to_get_it(self):
        with mock.patch.object(reference, "HOME", Path("nowhere")):
            for where, folder in (("anvil", "anvil"), ("formats", "neverwinter.nim")):
                with self.subTest(where), self.assertRaisesRegex(ToolError, f"--depth 1 submodules/{folder}"):
                    aurora_mcp.look_up("password", where)

    @unittest.skipUnless((Path(__file__).resolve().parents[3] / "submodules/anvil" / anvil.SOURCE).is_dir(), "Anvil isn't fetched here")
    def test_the_real_one(self):
        with mock.patch.object(reference, "HOME", Path(__file__).resolve().parents[3] / "submodules"):
            anvil.known.cache_clear()
            self.assertRegex(anvil.release(reference.HOME / anvil.FOLDER)[0], r"^\d+\.\d+")
            self.assertIn("class ChatHandler", anvil.answer("chat command"))
            self.assertIn("public void GiveGold(int amount", anvil.answer("give a creature gold"))


if __name__ == "__main__":
    unittest.main()
