"""Tests of the script wizard: each of its pieces, with each answer that there is to choose, becomes a script that the compiler takes. None of them needs the game. That the scripts do what is said of them is
tested in libraries/gamescripts/test_enacting.py"""
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import paper  # noqa: E402
import scriptwizard as wizard  # noqa: E402
import test_smallgame  # noqa: E402
import toolset  # noqa: E402

try:
    from nwn.nwscript import comp
except (ImportError, OSError):
    comp = None
GAME = test_smallgame.functions()
KNOWN = {"class": [["0", "Barbarian"], ["10", "Wizard"]], "race": [["1", "Elf"]], "skill": [["3", "Discipline"]]}
SAID = {"tag": "OLD-KEY_1", "file": "zz_ring", "name": "times_here", "text": 'He said: "No \\ never"'}


def answers(piece):
    """Every way to answer a piece, so that each choice was there once"""
    choices = {ask.name: [value for value, _ in (KNOWN[ask.rows] if isinstance(ask.rows, str) else ask.rows)] for ask in piece.asks if ask.kind == "one"}
    rest = {ask.name: SAID.get(ask.kind, ask.now or 1) for ask in piece.asks if ask.kind != "one"}
    return [rest | {name: value} for name, those in choices.items() for value in those] or [rest]


class Written(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(wizard, "lists", lambda haks: KNOWN))

    def compiled(self, **given):
        code = wizard.code("t", given)
        if comp:
            try:
                comp.Compiler({**GAME, "t.nss": code.encode("cp1252")}.get, debug_info=False).compile("t")
            except comp.CompilationError as err:
                self.fail(f"{err}\n{code}")
        return code

    def test_each_piece_with_each_answer_is_a_script_that_compiles(self):
        for name, piece in wizard.ONLY.items():
            for given in answers(piece):
                with self.subTest(name, given=given):
                    self.assertIn("return ", self.compiled(kind="asks", only=[{"is": name, **given}]))
        for name, piece in wizard.DOES.items():
            for given in answers(piece):
                with self.subTest(name, given=given):
                    self.assertIn("void main()", self.compiled(kind="does", does=[{"is": name, **given}]))

    def test_many_of_them_at_each_moment_go_together(self):
        """The same piece twice in one script has names of its own each time"""
        every = [{"is": name, **answers(piece)[0]} for name, piece in wizard.DOES.items()]
        for when in wizard.WHEN:
            for once in wizard.ONCE:
                with self.subTest(when, once=once):
                    self.compiled(kind="does", when=when, once=once, does=every[:3])
        code = self.compiled(kind="does", when="death", all=False, only=[{"is": "night"}, {"is": "gold", "many": 5, "not": True}], does=[*every, *(one for one in every if one["is"] in ("take", "shop", "door"))])
        self.assertIn("object oDoor3 = ", code)
        self.assertIn("if (!((GetIsNight())\n        || !(GetGold(oPC) >= 5)))", code)

    def test_a_script_says_in_words_what_it_does(self):
        code = wizard.code("reward", {"kind": "does", "when": "use", "once": "player", "only": [{"is": "class", "one": "10", "many": 3}], "does": [{"is": "xp", "many": 50}]})
        for line in ("// reward: when somebody uses a thing", "object oPC = GetLastUsedBy();", "// Only if the player is Wizard, of level 3 or higher", "// Only once for each player", 'GetLocalInt(oPC, "once_reward")', "// Gives the player 50 experience"):
            self.assertIn(line, code)
        self.assertIn("    // Yes, if not: it is night\n    return !(GetIsNight());\n", wizard.code("may", {"kind": "asks", "only": [{"is": "night", "not": True}]}))

    def test_what_is_missing_or_wrong_is_said_and_nothing_slips_into_the_script(self):
        does = lambda **one: {"kind": "does", "does": [one]}
        for given, said in ((does(**{"is": "gold"}), '"gives gold to the player" lacks an answer: How much'), (does(**{"is": "gold", "many": "a lot"}), "whole number from 1 to 1000000"), (does(**{"is": "gold", "many": 0}), "whole number"),
                            (does(**{"is": "shop", "tag": 'X"); DestroyObject(oPC); //'}), "only letters, digits and _"), (does(**{"is": "light", "one": "VFX_NO"}), "no VFX_NO to choose"), (does(**{"is": "fly"}), "no piece fly"),
                            ({"kind": "does"}, "at least one thing"), ({"kind": "asks"}, "at least one condition"), ({"kind": "asks", "only": [{"is": "night"}], "does": [{"is": "heal"}]}, "only says yes or no"),
                            (does(**{"is": "heal"}) | {"when": "never"}, "no 'never' to choose"), ({"kind": "does", "does": [{"is": "heal"}] * 31}, "31 are too many")):
            with self.subTest(said):
                self.assertRaisesRegex(ValueError, re.escape(said), wizard.code, "t", given)
        self.assertRaisesRegex(ValueError, "1 to 16 letters", wizard.code, "a name with blanks", does(**{"is": "heal"}))


class Offered(unittest.TestCase):
    def test_the_guide_for_agents_names_each_piece_and_what_it_asks_for(self):
        guide = (Path(__file__).resolve().parent / "guides" / "scripts.md").read_text("utf-8")
        for name, piece in (*wizard.DOES.items(), *wizard.ONLY.items()):
            asks = ", ".join(ask.name for ask in piece.asks)
            self.assertIn(f"`{name}`{f' ({asks})' if asks else ''} {piece.words}", guide)
        for name in (*wizard.WHEN, *filter(None, wizard.ONCE)):
            self.assertIn(f"`{name}` ", guide)

    def test_what_the_module_has_is_there_to_be_chosen(self):
        small = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.assertTrue(small)
        self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."))
        self.enterContext(mock.patch.object(aurora_mcp, "looks_first", lambda: False))
        aurora_mcp.session = None
        does = lambda tool, **given: aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**given)
        does("open_module", module="lamp_shop", create=True)
        does("new_area", name="Shop", tileset="tkeep", width=2, height=2)
        does("set_properties", what="journal > RATS", values={"10": "The cellar is full of rats."})
        asked = lambda name: json.loads(json.dumps(asking.choices(name, aurora_mcp.session, aurora_mcp.module_haks())))
        with self.subTest("what the user likes is a list, too"):
            rows = {row["name"]: row for row in asked("options")["rows"]}
            self.assertEqual((rows["web"]["now"], rows["web"]["by"], [one for one, _ in rows["web"]["choices"]]), ("ask", "", ["ask", "offline"]))
            self.assertIn("Only by hand", rows["game folder"]["by"])
        its = asked("wizard")
        self.assertIn("RATS", dict(its["lists"]["quest"]))
        for name in ("class", "skill", "race"):
            self.assertTrue(its["lists"][name] and all(words and not words.isdigit() for _, words in its["lists"][name]), its["lists"][name])
        for part in ("only", "does"):
            for name, words, questions in its[part]:
                for one in questions:
                    self.assertTrue(one["words"] and (one["kind"] != "one" or one["rows"]), (name, one))
        with self.subTest("an agent chooses from the same list"):
            told = str(does("make_script", name="lever", code='{"when": "use", "once": "all", "does": [{"is": "say", "text": "Click"}]}'))
            self.assertIn("COMPILED" if comp else "lever", told)
            self.assertIn("// Only once at all", aurora_mcp.session.check.files()["lever.nss"].decode())
            self.assertRaisesRegex(Exception, "as JSON it breaks at", does, "make_script", name="lever", code='{"does": [}')
            self.assertRaisesRegex(Exception, "lacks an answer", does, "make_script", name="lever", code='{"only": [{"is": "gold"}]}')
        self.assertIn('AddJournalQuestEntry("RATS", 10, oPC);', asked('wizard code rats {"kind": "does", "does": [{"is": "quest", "tag": "RATS", "many": 10}]}')["code"])


if __name__ == "__main__":
    unittest.main()
