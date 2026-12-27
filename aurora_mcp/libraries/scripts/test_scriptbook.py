"""Tests of our own script notes (entries.py and the files in scriptbook/). Names and examples are also checked against the user's own game, where there is one."""
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # it opens the shelf
import entries
import scriptdocs

BOOK = Path(entries.__file__).with_name("scriptbook")
SPEC = """#define ENGINE_STRUCTURE_0 effect
void ApplyEffectToObject(int nDurationType, effect eEffect, object oTarget, float fDuration=0.0f);
// Make an effect.
effect EffectHaste();
// Get an object.
object GetObjectByTag(string sTag);
int    DURATION_TYPE_INSTANT    = 0;
int    DURATION_TYPE_TEMPORARY  = 1;
"""
NOTE = """# EffectHaste
version: NWN:EE
sure: only read
words: faster speed
related: ApplyEffectToObject
sources: nwscript.nss

## Does
Makes somebody faster, once applied.

## Use
Races.

## Pitfalls
- It does nothing until applied.
- It ends on rest.
- A third one.

## Example
```nss
void main()
{
    ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectHaste(), OBJECT_SELF, 6.0);
}
```

## Check
on: statement
find: EffectHaste\\(\\)$
hint: the effect is thrown away
bad: void main() { EffectHaste(); }
good: void main() { effect e = EffectHaste(); }
"""


class Shipped(unittest.TestCase):
    notes = [(path, entries.read(path.read_text("utf-8"))) for path in sorted(BOOK.glob("*.md")) if path.name != "README.md"]

    def test_each_note_has_the_form_and_one_file(self):
        self.assertGreater(len(self.notes), 30)
        topics = [entry.name for _, entry in self.notes]
        for path, entry in self.notes:
            with self.subTest(path.name):
                self.assertEqual(entry.name, path.stem)
                self.assertEqual(entries.problems(entry, topics=topics), [])
        self.assertEqual(len(topics), len({name.lower() for name in topics}), "two notes with one name")

    def test_names_exist_and_examples_compile_with_the_users_game(self):
        try:
            library = scriptdocs.load()
            from nwn.nwscript import comp
            from terrain import found_file
            found_file("x2_inc_switches.nss")
        except (ValueError, OSError) as err:
            self.skipTest(f"no game here: {err}")
        topics, codes = [entry.name for _, entry in self.notes], {}

        def give(name):
            stem = name.removesuffix(".nss")
            if stem in codes:
                return codes[stem]
            try:
                return found_file(name)[0]
            except ValueError:
                return None
        def included(name, seen):
            """The functions of an include and of what it includes"""
            text = (give(f"{name.lower()}.nss") or b"").decode("cp1252", "replace") if name not in seen else ""
            seen.add(name)
            found = set(re.findall(r"(?m)^\s*(?:void|int|float|string|object|vector|location|effect|json)\s+(\w+)\s*\(", text))
            return found.union(*(included(other, seen) for other in re.findall(r'#include\s+"(\w+)"', text)))
        compiler = comp.Compiler(give, debug_info=False)
        for number, (path, entry) in enumerate(self.notes):
            with self.subTest(path.name):
                extra = set().union(*(included(one, set()) for one in re.findall(r'#include\s+"(\w+)"', entry.example)))
                self.assertEqual(entries.problems(entry, {*library.functions, *extra}, library.constants, topics), [])
                codes[f"example{number}"] = entry.example
                compiler.compile(f"example{number}")
                for part, check in enumerate(entry.checks):
                    for kind in ("bad", "good"):
                        codes[f"c{number}_{part}{kind}"] = check[kind]
                        compiler.compile(f"c{number}_{part}{kind}")


class Reading(unittest.TestCase):
    def book(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "shipped").mkdir()
        (folder / "shipped" / "EffectHaste.md").write_text(NOTE, "utf-8")
        self.enterContext(mock.patch.object(entries, "books", [folder / "shipped"]))
        self.enterContext(mock.patch.object(entries, "failed", {}))
        return folder / "learned"

    def test_a_note_is_read_and_answers_in_a_few_lines(self):
        entry = entries.read(NOTE)
        self.assertEqual((entry.name, entry.fields["sure"], len(entry.checks)), ("EffectHaste", "only read", 1))
        self.assertIn("EffectHaste(), OBJECT_SELF", entry.example)
        brief = entry.brief()
        self.assertEqual([line for line in brief.split("\n") if line.startswith("Watch out")], ["Watch out: It does nothing until applied.", "Watch out: It ends on rest."])
        self.assertNotIn("A third one", brief)
        self.assertIn("A third one", entry.whole())

    def test_the_form_is_checked(self):
        broken = NOTE.replace("sure: only read", "sure: surely").replace("## Use\nRaces.\n", "").replace("good: void main() { effect e = EffectHaste(); }", "good: void main() { EffectHaste(); }")
        said = " | ".join(entries.problems(entries.read(broken)))
        for part in ("sure is one of", "no section Use", "its pattern finds the good example"):
            self.assertIn(part, said)
        said = " | ".join(entries.problems(entries.read(NOTE.replace("Makes somebody", "GetNothing() makes somebody")), {"EffectHaste", "ApplyEffectToObject"}, {"DURATION_TYPE_TEMPORARY"}))
        self.assertIn("there is no function GetNothing", said)
        self.assertNotIn("no constant", said)

    def test_without_a_library_there_is_nothing_and_all_works(self):
        with mock.patch.object(entries, "books", []):
            self.assertEqual((entries.everything(), entries.find("faster"), entries.hints("void main() { EffectHaste(); }")), ({}, [], []))
            self.assertIn("EffectHaste", scriptdocs.Library(SPEC).answer("EffectHaste"))

    def test_found_by_name_and_plain_words_and_joined_with_the_signature(self):
        self.book()
        self.assertEqual([e.name for e in entries.find("how do I make someone faster")], ["EffectHaste"])
        self.assertEqual(entries.find("open a door"), [])
        with mock.patch.object(scriptdocs, "load", lambda haks=(): scriptdocs.Library(SPEC)):
            told = scriptdocs.ask("EffectHaste")
            self.assertLess(told.index("effect EffectHaste()"), told.index("Watch out: It does nothing"))
            self.assertLess(scriptdocs.ask("faster speed").index("Watch out"), 500)
            self.assertIn("## Pitfalls", scriptdocs.ask("EffectHaste more"))


class Hints(unittest.TestCase):
    """The shipped checks, on code as an agent writes it"""
    def hint(self, body, before=""):
        return " | ".join(entries.hints("void main()\n{\n" + body + "\n}\n", before))

    def test_certain_mistakes_are_named(self):
        for body, words in (("    ApplyEffectToObject(DURATION_TYPE_TEMPORARY,\n        EffectLinkEffects(EffectHaste(), EffectACIncrease(2)), OBJECT_SELF);", "line 3: DURATION_TYPE_TEMPORARY without"),
                            ("    DelayCommand(2.0, ApplyEffectToObject(DURATION_TYPE_PERMANENT, EffectHaste(), OBJECT_SELF, 9.0));", "duration is ignored"),
                            ("    EffectLinkEffects(EffectHaste(), EffectHaste());", "thrown away"),
                            ("    object o = GetFirstPC();\n    while (GetIsObjectValid(o))\n    {\n        SendMessageToPC(o, \"}\");\n    }", "never ends"),
                            ("    int n = 0;\n    if (n = 1) return;", "To compare write ==")):
            self.assertIn(words, self.hint(body), body)

    def test_good_code_gets_no_hint(self):
        for body in ("    ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectHaste(), OBJECT_SELF, RoundsToSeconds(3));",
                     "    ApplyEffectAtLocation(DURATION_TYPE_PERMANENT, EffectVisualEffect(1), GetLocation(OBJECT_SELF), 0.0);",
                     "    effect e = EffectLinkEffects(EffectHaste(),\n        EffectHaste());\n    e =\n        SupernaturalEffect(e);",
                     "    object o = GetFirstPC();\n    while (GetIsObjectValid(o)) { o = GetNextPC(); }",
                     "    // EffectHaste();\n    SpeakString(\"if (n = 1) EffectHaste();\");",
                     "    for (i = 0; i < 3; i++) { }\n    DelayCommand(1.0, ActionSpeakString(\"x\"));\n    if (GetPCSpeaker() == OBJECT_SELF) return;",
                     # habits of the game's own scripts, which work
                     "    ApplyEffectToObject(DURATION_TYPE_TEMPORARY, eVis, OBJECT_SELF);\n    ApplyEffectToObject(DURATION_TYPE_PERMANENT, EffectHeal(9), OBJECT_SELF);",
                     "    ApplyEffectToObject(DURATION_TYPE_INSTANT, eVis, OBJECT_SELF, 1.0);\n    ActionPlayAnimation(ANIMATION_LOOPING_TALK_NORMAL);",
                     "    if (nClass = GetLevelByClass(1)) return;"):
            self.assertEqual(self.hint(body), "", body)

    def test_only_what_is_new_is_judged_and_never_more_than_three(self):
        old = "void main()\n{\n    EffectHaste();\n}\n"
        self.assertEqual(self.hint("    EffectHaste();", old), "")
        new = self.hint("    EffectHaste();\n    int n;\n    if (n = 1) return;", old)
        self.assertNotIn("thrown away", new)
        self.assertIn("To compare", new)
        many = "".join(f"    ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectHaste(), oPC);\n    EffectHaste();\n    if (n = {n}) return;\n    while (n = TRUE) {{ }}\n" for n in range(3))
        self.assertEqual(len(entries.hints("void main()\n{\n" + many + "}\n")), 3)


class Compiling(unittest.TestCase):
    def test_compiling_says_what_is_wrong_with_the_new_lines(self):
        """The whole way: compile_script of the server asks this library about a script that the agent changed"""
        bad = "void main()\n{\n    EffectHaste();\n    int n = 0;\n    if (n = 1) return;\n}\n"
        desk = mock.Mock(form=lambda: {"class": "TdlgScriptEditor", "title": "Script Editor"}, tabs=lambda: [], pid=7, compiled=(), fast=True, pasted=False)
        driver, result = mock.Mock(question=lambda: None, codes={"one": bad}, check=mock.Mock(stale={}), desktop=desk), ["0 Errors. Script 'one' compiled successfully", [], ("x",)]
        driver.verdict = lambda *given: aurora_mcp.Driver.verdict(driver, *given)
        with tempfile.TemporaryDirectory() as folder, mock.patch.multiple(aurora_mcp, background=lambda: desk, now=lambda: driver, shown=lambda text, *_: [text], DATA=Path(folder),
                untouched={"one": "void main()\n{\n    EffectHaste();\n}\n"}), mock.patch.object(aurora_mcp.compiler, "result", lambda *_: tuple(result)):
            told = aurora_mcp.compile_script("one")[0]
            self.assertIn("Hint, line 5: = puts a value into the variable", told)
            self.assertNotIn("thrown away", told)  # that line was there before
            self.assertEqual(aurora_mcp.untouched, {})
            self.assertNotIn("Hint", aurora_mcp.compile_script("one")[0])  # nothing of it is new any more


class Learning(unittest.TestCase):
    def test_a_correction_that_compiles_is_kept_and_told_again(self):
        with tempfile.TemporaryDirectory() as folder:
            bad, good = "void main()\n{\n    object o = GetObjByTag(\"Marta\");\n}", "void main()\n{\n    object o = GetObjectByTag(\"Marta\");\n}"
            self.assertEqual(entries.after_compile("one", False, bad, "", ["UNDEFINED"], {"GetObjectByTag"}, folder), [])
            entries.after_compile("one", True, good, "", [], {"GetObjectByTag"}, folder)
            told = entries.corrected_before("GetObjectByTag", folder)
            self.assertEqual(len(told), 1)
            self.assertIn("GetObjByTag", told[0])
            with mock.patch.object(scriptdocs, "load", lambda haks=(): scriptdocs.Library(SPEC)):
                self.assertIn("Once wrong here", scriptdocs.ask("GetObjectByTag", learned=folder))
            entries.after_compile("one", True, good, "", [], {"GetObjectByTag"}, folder)
            self.assertEqual(len(json.loads((Path(folder) / "corrected.json").read_text("utf-8"))), 1)

    def test_a_noted_fact_is_an_entry_of_ones_own_and_becomes_a_draft_without_module_texts(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(entries, "books", []):
            self.assertIn("Kept", entries.note("tavern doors", 'The door "Martas cellar" needs the key tag. See C:\\Users\\somebody\\x.mod', folder))
            entries.note("tavern doors", "SetLocked first.", folder)
            (entry,) = entries.find("tavern doors", folder)
            self.assertTrue(entry.learned)
            self.assertIn("SetLocked first", entry.brief())
            self.assertIn("learned on this computer", entry.brief())
            draft = entries.contribution("tavern-doors", folder)
            self.assertIn("NOTHING WAS SENT", draft)
            self.assertNotIn("Martas", draft)
            self.assertNotIn("somebody", draft)
            self.assertIn("no note of your own", entries.contribution("nothing", folder))


if __name__ == "__main__":
    unittest.main()
