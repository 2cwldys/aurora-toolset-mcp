"""Tests of the user's own scripts: saved from what was made, repeated with other words, in another module, by somebody else, and never with more rights than a call. The game is made up"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files

import allowed
import aurora_mcp
import browser
import hakbox
import jobs
import oldnames
import ownscripts
import palette
import rehearsal
import settings
import shelf
from nwn import gff
from test_harness import as_gff, struct

shelf.load()
import smithy  # noqa: E402  (of the library weapons)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workflow_harness"))


class Words(unittest.TestCase):
    """The file, without a server"""
    def script(self, *steps, **needs):
        return {"name": "one", "needs": needs, "steps": [*steps]}

    def test_words_go_in_as_words(self):
        given = {"what": "{who} at {where}", "next_to": "{where}", "code": "{{who}} {{a.code}}", "x": 5}
        evil = '{guards.code}", "tool": "update_original'
        self.assertEqual(ownscripts.filled(given, {"who": evil, "where": "{who}"}, {}), {"what": evil + " at {who}", "next_to": "{who}", "code": "{who} {a.code}", "x": 5})
        self.assertEqual(ownscripts.filled({"x": "{a.x}", "to": "{a.x} m"}, {}, {"a": {"x": 5.5}}), {"x": 5.5, "to": "5.5 m"})  # a number stays one

    def test_only_the_words_that_were_meant_become_a_name(self):
        said = {"who": "a guard at the well", "things": [{"next_to": "well"}, {"code": "if (a) {b}"}], "note": "wells and farewell"}
        self.assertEqual(ownscripts.with_names(said, {"where": "well", "place": "the well"}),
                         {"who": "a guard at {place}", "things": [{"next_to": "{where}"}, {"code": "if (a) {{b}}"}], "note": "wells and farewell"})

    def test_a_file_that_is_not_in_order_says_why(self):
        for script, why in (([], "steps"), ({"steps": []}, "a list of 1"), (self.script({"tool": "place", "do": 1}), "step 1 is not"), (self.script({"tool": "place", "with": {"area": "{hall}"}}), "asks for {hall}"),
                            (self.script({"tool": "place", "with": {"area": "{a.area}"}, "as": "a"}), "No earlier step is called 'a'"),
                            (self.script({"tool": "a", "as": "a"}, {"tool": "b", "with": {"x": "{a.password}"}}), "What a step made has only"),
                            (self.script({"tool": "a", "as": "a"}, {"tool": "b", "as": "a"}), "no name of its own"), (self.script({"tool": "a", "as": "who"}, who="x"), "no name of its own")):
            self.assertIn(why, " ".join(ownscripts.in_order(script)), script)
        self.assertEqual(ownscripts.in_order({**self.script({"tool": "a", "as": "a"}, {"tool": "b", "with": {"x": "{a.code} {who}"}}, who="x"), "world": "later"}), [])

    def test_what_is_missing_is_answered_with_the_whole_call(self):
        script = self.script({"tool": "a", "with": {"x": "{who} {where}"}}, who="two guards", where="the well")
        self.assertEqual(ownscripts.missing(script, {"who": "a", "where": "b"}), "")
        self.assertIn('It still needs where. Nothing was done. For example: run_skill("one", {"who": "an elf", "where": "the well"})', ownscripts.missing(script, {"who": "an elf", "where": " "}))
        self.assertIn("It knows no when", ownscripts.missing(script, {"who": "a", "where": "b", "when": "c"}))
        self.assertIn("one line", ownscripts.missing(script, {"who": "a\nb", "where": "b"}))

    def test_nothing_private_gets_into_a_file_that_is_passed_on(self):
        """The secret scan of the repository knows the same kinds. Each example is put together here, so the scan doesn't find it in this file"""
        import leaks
        mixed = "aB3dE5fG7hJ9kL2mN4pQ6rS8tU1vW3xY5zA7bC9dE2fG4hJ6"
        examples = {"private key": "-----BEGIN RSA " + "PRIVATE KEY-----", "key of GitHub": "ghp" + "_" + mixed[:36], "key of an AI service": "sk" + "-ant-" + mixed[:40], "key of Hugging Face": "hf" + "_" + mixed[:34],
                    "key of AWS": "AKIA" + "QWERTYUIOPAS2345", "key of Google": "AIza" + mixed[:35], "key of Slack": "xoxb" + "-" + mixed[:24], "key of Discord": "M" + mixed[:24] + "." + mixed[:6] + "." + mixed[5:35],
                    "key of a package index": "npm" + "_" + mixed[:36], "key of a shop": "sk" + "_live_" + mixed[:24], "key of Telegram": "123456789" + ":AA" + mixed[:33],
                    "signed token": "eyJ" + mixed[:12] + ".eyJ" + mixed[:12] + "." + mixed[:12], "address with a password": "https" + "://ann:" + mixed[:12] + "@site.org/", "password": "pass" + 'word = "' + mixed[:14] + '"',
                    "e-mail address": "ann.smith" + "@" + "mailbox.org", "network address": "84.17" + ".201.33", "address of a network card": "3c:52:82" + ":1f:0a:9b", "folder with somebody's name": "C:" + "\\Users\\" + "annsmith\\x"}
        self.assertEqual({kind.name for kind in leaks.KINDS}, {*examples}, "The secret scan knows a new kind: give an example here, and see that ownscripts.PRIVATE knows it")
        for kind in leaks.KINDS:
            hit = kind.looks.search(examples[kind.name])
            self.assertTrue(hit and (not kind.fits or kind.fits(hit)), f"no example of a {kind.name}")
            self.assertTrue(ownscripts.private({"steps": [{"with": {"what": f"see {examples[kind.name]} there"}}]}), kind.name)
        self.assertEqual(ownscripts.private({"what": ["two guards in chainmail, level 5", "Old Marta: 'A bed? 5 gold: pay here'", "a key: to the cellar", "update 115, people 1.0", "12.5, 3.25", "the token of Ann"]}), [])

    def test_a_script_goes_on_working_when_a_tool_gets_another_name(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(oldnames.OLD, {"put_there": oldnames.Now("place", {"where": "area"}, {"things": ["barrel"]})}):
            (Path(folder) / "old_one.json").write_text(json.dumps({"steps": [{"tool": "put_there", "with": {"where": "inn"}, "as": "it"}, {"tool": "furnish", "with": {"area": "inn"}}]}), "utf-8")
            self.assertEqual(ownscripts.Scripts(folder, Path(folder) / "known.json").read("old_one")["steps"], [{"tool": "place", "with": {"things": ["barrel"], "area": "inn"}, "as": "it"}, {"tool": "furnish", "with": {"area": "inn"}}])

    def test_what_a_step_made_is_read_from_the_module(self):
        named = lambda text: gff.CExoLocString(0xFFFFFFFF, {base.GenderedLanguage.from_id(0): text})
        guard = {"TemplateResRef": gff.ResRef("guard"), "Tag": gff.CExoString("GUARD")}
        here = lambda *rows: as_gff(struct(**{"Creature List": gff.List([gff.Struct(4, XPosition=gff.Float(x), YPosition=gff.Float(2), **guard) for x in rows])}), b"GIT ")
        load = lambda data: base.module_check.load_gff(data)[0]
        blueprint = as_gff(struct(FirstName=named("Tom"), LastName=named("Miller"), **guard), b"UTC ")
        self.assertEqual(ownscripts.made_by({"inn.git": here(1)}, {"inn.git": here(1, 7), "guard.utc": blueprint}, load), {"name": "Tom Miller", "code": "guard", "tag": "GUARD", "area": "inn", "x": 7.0, "y": 2.0})
        self.assertEqual(ownscripts.made_by({}, {"guard.utc": blueprint}, load), {"name": "Tom Miller", "code": "guard", "tag": "GUARD"})
        self.assertEqual(ownscripts.made_by({}, {"hall.are": as_gff(struct(Name=named("Old Hall"), Tag=gff.CExoString("Hall")), b"ARE "), "hall.git": here(1)}, load), {"name": "Old Hall", "code": "hall", "area": "hall", "tag": "Hall"})
        self.assertEqual(ownscripts.made_by({"guard.utc": blueprint}, {"guard.utc": blueprint}, load, "Changed 'Tom', blueprint guard.")["code"], "guard")  # it was there already, just the same
        self.assertEqual(ownscripts.made_by({"a.nss": b"1"}, {"a.nss": b"2"}, load), {})


class OwnScripts(base.WithToolset):
    """save_skill, run_skill and make_it as a client calls them, with make_thing and place behind them"""
    def setUp(self):
        super().setUp()
        rows, tables, _ = self.armory(smithy)
        self.files, self.stand, self.tried, self.pages, self.yes = {"inn.git": as_gff(struct(), b"GIT "), "inn.are": as_gff(struct(Name=gff.CExoLocString(0xFFFFFFFF, {base.GenderedLanguage.from_id(0): "The Inn"})), b"ARE ")}, [], [], [], []
        test = self

        class Places:
            def place(work, area, things):
                shown = isinstance(work.drv, rehearsal.OnStage)  # then nothing is made
                stand, files = (test.tried, work.drv.check.kept) if shown else (test.stand, test.files)
                for thing in things:
                    if thing["what"] == "nothing":
                        raise ValueError("There is no 'nothing' in the palette")
                    test.yes += [] if shown else [aurora_mcp.agreed]
                    stand.append((thing["what"], thing.get("next_to")))
                    rows = [gff.Struct(4, TemplateResRef=gff.ResRef(what), XPosition=gff.Float(n), YPosition=gff.Float(1)) for n, (what, _) in enumerate(stand)]
                    files[f"{area}.git"] = as_gff(struct(**{"List": gff.List(rows)}), b"GIT ")
                return [f"OK: {thing['what']}" for thing in things]

        class Work(Places, jobs.Jobs):
            saved = lambda work: None

        class Tried(Places, rehearsal.Staged):
            pass
        self.drv.areas = lambda: []  # those of the module here have no names
        self.recipes = browser.Recipes(self.dir / "stage" / "shown.json")
        self.page = mock.Mock(show=lambda scene, how="browser", picture=True: self.pages.append(scene) or (None, ""), url="http://here")
        real, on_stage = aurora_mcp.brought_in, lambda: isinstance(aurora_mcp.session, rehearsal.OnStage)
        brought = lambda hak, files, blueprints=None: real(hak, files, blueprints) if on_stage() else self.files.update(blueprints or {}) or "Brought in."
        self.enterContext(mock.patch.multiple(aurora_mcp, own_files=lambda: dict(aurora_mcp.session.check.kept if on_stage() else self.files), module_haks=lambda: [], table_for=lambda hak, name: tables[name], brought_in=brought,
                                              jobs=lambda: Tried(aurora_mcp.session.plan) if on_stage() else Work(self.drv, None, None), stage_for=lambda *_: mock.Mock(together=lambda code, *_, **__: f"scene of {code}", fields=lambda file: {}),
                                              page=self.page, recipes=self.recipes, made_here=[], halfway={}, follow_along=lambda given: None, fast_until=0.0, area_file=lambda name: name))
        self.enterContext(mock.patch.object(aurora_mcp.tryout, "pieces", lambda *_, **__: []))
        self.enterContext(mock.patch.object(aurora_mcp, "area_seen", lambda *_: ("the inn", [])))
        self.enterContext(mock.patch.object(palette, "rows", lambda *_: rows))
        self.enterContext(mock.patch.object(settings, "FILE", self.dir / "settings.txt"))
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", self.dir / "workspace"))
        self.folder = self.dir / "workspace" / "scripts"

    def made(self):
        """What is there in the end, after an axe and a barrel were made as an agent does it"""
        for name, given in (("make_thing", {"what": "a black battleaxe with gold trim", "hak": "my_things"}), ("place", {"area": "inn", "things": [{"kind": "item", "what": "black_battlea", "next_to": "the well"}]})):
            error, text, _ = self.call(name, **given)
            self.assertFalse(error, text)

    def saved(self, **more):
        self.made()
        error, text, _ = self.call("save_skill", **{"name": "axe_there", "description": "an axe at some place", "calls": [1, 2], "params": {"what": "a black battleaxe with gold trim", "where": "the well"}, **more})
        self.assertFalse(error, text)
        return json.loads((self.folder / "axe_there.json").read_text("utf-8"))

    def test_saved_from_what_was_made_and_done_with_other_words(self):
        self.assertIn("Nothing that a script can repeat", self.call("save_skill", name="axe_there", description="d")[1])
        self.made()
        self.call("read_lists")  # looking isn't a step
        error, text, _ = self.call("save_skill", name="axe_there", description="an axe")
        self.assertIn("NOTHING IS SAVED YET", text)
        self.assertIn('1. make_thing(what="a black battleaxe with gold trim"', text)
        self.assertIn("2. place(", text)
        self.assertNotIn("3.", text)
        self.assertFalse(self.folder.exists())
        aurora_mcp.made_here.clear()
        script = self.saved()
        self.assertEqual(script["needs"], {"what": "a black battleaxe with gold trim", "where": "the well"})
        self.assertEqual([step["tool"] for step in script["steps"]], ["make_thing", "place"])
        self.assertEqual((script["steps"][0]["with"]["what"], script["steps"][0]["as"], script["steps"][1]["with"]["things"]), ("{what}", "step1", [{"kind": "item", "what": "{step1.code}", "next_to": "{where}"}]))
        self.assertIn("- axe_there(what, where): an axe at some place [script, 2 steps]", self.call("guide", topic="start")[1])
        self.assertIn('For example: run_skill("axe_there", {"what": "a red longsword", "where": "the well"})', self.call("run_skill", name="axe_there", args={"what": "a red longsword"})[1])
        # shown first, and only after a yes it is done
        before = dict(self.files)
        error, text, _ = self.call("run_skill", name="axe_there", args={"what": "a red longsword", "where": "the old tree"})
        self.assertFalse(error, text)
        self.assertEqual((self.pages, self.tried), (["scene of red_longsword", "the inn"], [("red_longsword", "the old tree")]))  # all of its steps were played through
        self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET. Preview 1: 1. run skill axe_there.\nThe script axe_there: an axe at some place\n1. make_thing(what=\"a red longsword\"", text)
        self.assertIn("Then ask the user once whether you shall make it like that. After their yes: make_it(1, user_said=", text)
        self.assertNotIn("not saved here", text)
        self.assertEqual((len(self.stand), self.files), (2, before))
        self.assertIn("NOTHING WAS MADE YET", self.call("make_it")[1])
        error, text, _ = self.call("make_it", user_said="yes, do it")
        self.assertFalse(error, text)
        self.assertEqual(self.stand[-1], ("red_longsword", "the old tree"))
        self.assertIn("All 2 steps are done. To undo all of it: open_module(\"t\", back_to=\"", text)
        self.assertEqual((aurora_mcp.calm, aurora_mcp.agreed), (False, ""))
        self.assertEqual(self.yes, ["", "", "the script axe_there"])  # one yes for all of its steps, and only while they are done

    def test_an_answer_says_in_its_meta_which_libraries_worked(self):
        async def go():
            async with base.Client(aurora_mcp.mcp) as client:
                return [(await client.call_tool(name, args)).meta for name, args in (("make_thing", {"what": "a black battleaxe with gold trim"}), ("place", {"area": "inn", "things": [{"what": "barrel", "x": 1, "y": 1}]}))]
        made, placed = asyncio.run(go())
        self.assertEqual([one.split()[0] for one in made["aurora"]["worked"]], ["weapons"])
        self.assertNotIn("aurora", placed or {})

    def test_in_fast_mode_only_what_was_saved_here_runs_at_once(self):
        script = self.saved()
        with mock.patch.object(aurora_mcp, "free_to_make", lambda: True):
            self.assertIn("All 2 steps are done", self.call("run_skill", name="axe_there", args={"what": "a red longsword", "where": "the tree"})[1])
            self.assertEqual(len(self.stand), 2)
            script["about"] = "changed by hand"
            script["saved_here"] = True  # it may say so, but that proves nothing
            (self.folder / "axe_there.json").write_text(json.dumps(script), "utf-8")
            error, text, _ = self.call("run_skill", name="axe_there", args={"what": "a red longsword", "where": "the tree"})
            self.assertIn("It was not saved here, or was changed since", text)
            self.assertEqual(len(self.stand), 2)
            self.assertFalse(self.call("make_it")[0])
            self.assertEqual(len(self.stand), 3)
            self.assertIn("All 2 steps are done", self.call("run_skill", name="axe_there", args={"what": "a red longsword", "where": "the tree"})[1])  # shown once, and the same as then

    def test_nobody_is_asked_about_a_script_that_can_only_fail(self):
        self.saved()
        error, text, _ = self.call("run_skill", name="axe_there", args={"what": "a red spoon of nothing", "where": "the tree"})
        self.assertTrue(error)
        self.folder.joinpath("odd.json").write_text(json.dumps({"steps": [{"tool": "place", "with": {"area": "inn", "things": [{"what": "nothing", "x": 1, "y": 1}]}}]}), "utf-8")
        error, text, _ = self.call("run_skill", name="odd")
        self.assertTrue(error)
        self.assertIn("The script odd can't run: step 1, place(", text)
        self.assertIn("there is no 'nothing' in the palette. Nothing was done, and there is nothing to ask the user about", text)
        self.assertEqual((self.recipes.all(), len(self.stand), aurora_mcp.wish), ([], 1, None))

    def test_what_was_shown_is_what_runs(self):
        script = self.saved()
        self.call("run_skill", name="axe_there", args={"what": "a red longsword", "where": "the tree"})
        script["steps"].pop(0)
        script["steps"][0]["with"]["things"][0]["what"] = script["needs"].pop("what") and "barrel"
        (self.folder / "axe_there.json").write_text(json.dumps(script), "utf-8")
        error, text, _ = self.call("make_it", user_said="yes")
        self.assertTrue(error)
        self.assertIn("was changed since it was shown. Nothing was done", text)
        self.assertEqual(len(self.stand), 1)

    def test_a_step_may_do_no_more_than_a_call_and_nothing_is_done_before_all_are_checked(self):
        self.folder.mkdir(parents=True)
        fine = {"tool": "place", "with": {"area": "inn", "things": [{"what": "barrel", "x": 1, "y": 1}]}}
        for name, given, why in (*((tool, {}, f"{tool} may not be in a script") for tool in ("update_original", "install_custom_content", "make_release", "close_toolset", "prefer", "resume", "make_it", "open_module", "save_note",
                                                                                            "choose_file", "save_skill", "nwnx_server", "click", "do_steps", "show_in_game", "find_sounds")),
                                 ("run_skill", {"name": "evil"}, "run_skill may not be in a script"), ("format_disk", {}, "there is no tool format_disk here. The script was made with update 1, disks 1.0"),
                                 ("place", {"area": "inn"}, "things"), ("place", {"area": "inn", "things": [], "as_admin": True}, "place has no as_admin"),
                                 ("make_placeable", {"hak": "h", "code": "c", "name": "n", "model": "C:\\somewhere\\else\\x.glb"}, "outside of what you may open")):
            (self.folder / "evil.json").write_text(json.dumps({"made_with": "update 1, disks 1.0", "steps": [fine, {"tool": name, "with": given}]}), "utf-8")
            for free in (False, True):
                with mock.patch.object(aurora_mcp, "free_to_make", lambda free=free: free):
                    error, text, _ = self.call("run_skill", name="evil")
                self.assertTrue(error, name)
                self.assertIn(why, text)
                self.assertIn("step 2", text)
                self.assertIn("Nothing was done", text)
        self.assertEqual((self.stand, self.recipes.all()), ([], []))

    def test_it_stops_at_the_step_that_fails_and_goes_on_there(self):
        self.saved()
        words = {"what": "a red longsword", "where": "the tree"}
        with mock.patch.object(aurora_mcp, "free_to_make", lambda: True):
            with mock.patch.object(type(aurora_mcp.jobs()), "place", mock.Mock(side_effect=ValueError("the palette is locked"))):
                error, text, _ = self.call("run_skill", name="axe_there", args=words)
            self.assertTrue(error)
            for said in ("STOPPED at step 2 of 2: the palette is locked", "Done and still there: step 1.", 'run_skill("axe_there", start=2) goes on there', 'To undo what was done: open_module("t", back_to="'):
                self.assertIn(said, text)
            self.assertIn("red_longsword.uti", self.files)
            error, text, _ = self.call("run_skill", name="axe_there", start=2)
            self.assertFalse(error, text)
            self.assertEqual(self.stand[-1], ("red_longsword", "the tree"))
            self.assertIn("only known in the talk where it ran", self.call("run_skill", name="axe_there", args=words, start=2)[1])

    def test_private_words_are_not_saved_and_become_a_name(self):
        self.made()
        aurora_mcp.made_here[1][1]["things"][0]["next_to"] = "C:" + "\\Users\\" + "somebody\\x"
        error, text, _ = self.call("save_skill", name="axe_there", description="d", calls=[1, 2])
        self.assertTrue(error)
        self.assertIn("this one holds a path on this computer", text)
        self.assertFalse(self.folder.exists())
        self.assertIn("were not said in these calls: 'the moon'", self.call("save_skill", name="axe_there", description="d", calls=[1], params={"where": "the moon"})[1])
        self.assertIn("no call 9", self.call("save_skill", name="axe_there", description="d", calls=[9])[1])

    @unittest.skipIf(os.environ.get("ONLY_A_TRIAL"), "in the other program")
    def test_the_lock_of_a_trial_run_holds_in_a_script(self):
        """It can't be taken off again, so this needs a program of its own"""
        done = subprocess.run([sys.executable, "-X", "utf8", __file__, "OwnScripts.locked"], env={key: value for key, value in os.environ.items() if not key.startswith("AURORA_TRIAL")} | {"ONLY_A_TRIAL": "1"}, capture_output=True, text=True, encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.assertEqual(done.returncode, 0, done.stderr[-3000:])
        self.assertIn("Ran 1 test", done.stderr)

    def locked(self):
        self.saved()
        foreign = lambda hak, files, blueprints=None: str(hakbox.write(hak, {"a.txt": b"x"}))
        with mock.patch.object(aurora_mcp, "free_to_make", lambda: True), mock.patch.object(aurora_mcp, "brought_in", foreign), \
                mock.patch.object(aurora_mcp, "back_up", lambda module, folder: folder / "t_agent_20260101_101010.mod"):
            allowed.trial_only("zz_")
            error, text, _ = self.call("run_skill", name="axe_there", args={"what": "a red longsword", "where": "the tree"})
        self.assertTrue(error, text)
        self.assertIn("this is a trial run", text)
        self.assertIn("No step was done", text)

    def test_recorded_clicks_are_repeated_as_before_and_can_be_a_step(self):
        did = []
        with mock.patch.object(self.drv.memory, "skills", {"press_it": {"description": "d", "params": [], "steps": [], "verified": True, "runs": 0, "failures": 0}}), \
                mock.patch.object(self.drv.memory, "run_skill", lambda name, args, *_: did.append(name) or "Replayed all 0 steps."), mock.patch.object(aurora_mcp, "free_to_make", lambda: True):
            self.assertFalse(self.call("run_skill", name="press_it")[0])
            self.folder.mkdir(parents=True)
            script = {"steps": [{"tool": "run_skill", "with": {"name": "press_it"}}]}
            (self.folder / "with_clicks.json").write_text(json.dumps(script), "utf-8")
            self.assertIn("It was not saved here", self.call("run_skill", name="with_clicks")[1])
            self.assertFalse(self.call("make_it")[0])
        self.assertEqual(did, ["press_it", "press_it"])
        self.assertIn("There is no script 'nothing_here'. There are:\n- with_clicks(): no word about it [script, 1 steps]", self.call("run_skill", name="nothing_here")[1])


if __name__ == "__main__":
    unittest.main()
