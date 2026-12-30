"""Tests of who hears what somebody says in our own toolset (agents.mjs): with files as aurora_mcp/present.py writes them, and taken out by inbox.py as an agent's server does it. Without a window"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aurora_mcp"))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import browser  # noqa: E402
import inbox  # noqa: E402

NODE = shutil.which("node")
YARD = {"module": "D:/modules/yard_agent.mod", "area": "Hall", "chosen": ["Ada (hall > creature/0)"]}


@unittest.skipUnless(NODE, "Node.js is not here")
class Agents(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="agents_", ignore_cleanup_errors=True))).resolve()
        (self.data / "agents").mkdir()

    def here(self, number, name, old=0, box=None, **more):
        file = self.data / "agents" / f"{number}.json"
        box = box or self.data / "inbox" / f"agent-{number}"
        file.write_text(json.dumps({"name": name, "box": str(box), "at": time.time() - old, **more}), "utf-8")
        os.utime(file, (time.time() - old,) * 2)
        return box

    def does(self, *steps, module="yard_agent.mod"):
        """Each step is a line of JavaScript with `its`, the Agents, and `out`, a list"""
        code = f"""import {{ Agents, around, local, starts }} from {json.dumps((HERE / 'agents.mjs').as_uri())};
            import {{ rm }} from 'node:fs/promises';
            const out = [], told = [], its = new Agents({json.dumps(str(self.data))}, {{ news: (state) => told.push(state), clock: () => Date.now() + (globalThis.later ?? 0) }});
            its.module = {json.dumps(module)};
            {' '.join(steps)}
            console.log(JSON.stringify(out));"""
        got = subprocess.run([NODE, "--input-type=module", "-e", code], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60, creationflags=browser.NO_WINDOW)
        self.assertEqual(got.returncode, 0, got.stderr[-1500:])
        return json.loads(got.stdout)

    def test_who_is_there(self):
        """First whoever works on this module. Two that are called alike get numbers"""
        self.here(1, "Claude", module="tavern", does="Makes a shop in Hall")
        self.here(2, "Claude", module="yard")
        self.here(3, "Local agent", wakes=True)
        self.here(4, "Fallen", old=60)  # no sign of life for a minute
        self.here(5, "Thief", box=self.data.parent)  # a box elsewhere is none of ours
        (self.data / "agents" / "6.partial").write_text("{", "utf-8")
        (self.data / "agents" / "7.json").write_text("{", "utf-8")
        [there] = self.does("out.push((await its.state()).there);")
        self.assertEqual([(one["name"], one["here"], one["busy"], one["wakes"]) for one in there], [("Claude 2", True, True, False), ("Claude 1", False, True, False), ("Local agent", False, True, True)])
        self.assertNotIn("box", there[0], "the page needs no folder")

    def test_nobody_is_there_and_the_first_who_comes_hears_it(self):
        number, waits, heard = self.does(f"out.push(await its.says({{ text: ' a well ', about: {json.dumps(YARD)} }}));", "out.push((await its.state()).said[0].to);",
                                         f"await rm((await import('node:fs')).globSync({json.dumps((self.data / 'inbox').as_posix() + '/*.txt')})[0]); out.push((await its.state()).said[0].to);")
        self.assertEqual((number, waits, heard), (1, [{"id": "", "name": "", "heard": False}], [{"id": "", "name": "", "heard": True}]))

    def test_one_hears_it_and_knows_what_this_is(self):
        self.here(1, "Claude", module="yard")
        self.here(2, "Local agent", module="tavern")
        self.does(f"await its.says({{ text: 'larger', to: ['1'], about: {json.dumps(YARD)} }});", f"await its.says({{ text: 'smaller', to: ['2'], about: {json.dumps(YARD | {'chosen': [], 'stands': [3.25, 40]})} }});")
        self.assertEqual(inbox.take(self.data / "inbox"), [])
        self.assertEqual(inbox.take(self.data / "inbox" / "agent-1"), ['larger\n(Said in our own toolset. Open there: the module yard, the area Hall. Chosen there: Ada (hall > creature/0). That is "this" and "these".)'])
        self.assertEqual(inbox.take(self.data / "inbox" / "agent-2"),
                         ['smaller\n(Said in our own toolset. Open there: the module yard, the area Hall. They play in it just now and stand at 3.3, 40.0 in Hall: that is "here". You have tavern open: open_module("yard") first.)'])

    def test_of_both_the_first_does_it(self):
        self.here(1, "Claude", module="yard")
        self.here(2, "Local agent", module="yard")
        self.does(f"await its.says({{ text: 'a hearth', to: ['1', '2'], about: {json.dumps(YARD)} }});")
        [first], [later] = (inbox.take(self.data / "inbox" / f"agent-{n}") for n in (2, 1))
        self.assertTrue(first.endswith("(Claude hears this, too, and leaves the work to you, for you were the first.)"), first)
        self.assertTrue(later.endswith("(Local agent has heard this before you and does it. Don't make it a second time: only keep in mind what of it concerns your own work.)"), later)

    def test_of_both_claude_leads_and_the_local_agent_helps(self):
        """Both were told the same, and the quicker one did all of it: mostly the local agent, for it listens all the time"""
        self.here(1, "Claude", module="yard", does="Makes a shop")
        self.here(2, "Local agent", module="yard", wakes=True)
        boxes = [self.data / "inbox" / f"agent-{n}" for n in (1, 2)]
        glob = json.dumps(boxes[0].as_posix() + "/*.json")
        [waits] = self.does(f"await its.says({{ text: 'a tavern with ten guests', to: ['2', '1'], about: {json.dumps(YARD)} }});", "out.push((await its.state()).said[0]);")
        self.assertEqual(waits, {"number": 1, "text": "a tavern with ten guests", "first": "", "lead": "Claude", "to": [{"id": "1", "name": "Claude", "heard": False}]})
        self.assertFalse(inbox.waiting(boxes[1]))  # it hears of its part from the one who leads
        [said] = inbox.take(boxes[0])
        self.assertRegex(said, r"(?s)^a tavern with ten guests\n\(Said in our own toolset\..*\n\(They have chosen both of you, the local agent, too, and you lead\..*helper\(task=.*user_said=")
        with self.subTest("it doesn't come: after a minute the local agent does it alone"):
            alive = f"const {{ utimes }} = await import('node:fs/promises'), after = async (late) => {{ globalThis.later = late; for (const n of [1, 2]) await utimes({json.dumps((self.data / 'agents').as_posix())} + `/${{n}}.json`, new Date(Date.now() + late), new Date(Date.now() + late)); await its.looks(); return (await its.state()).said[0]; }};"
            [before, after] = self.does(alive, "await its.says({ text: 'a well', to: ['1', '2'] });", "out.push((await after(50000)).to.length, await after(61000));")
            self.assertEqual((before, [one["name"] for one in after["to"]], after.get("lead")), (1, ["Claude", "Local agent"], None))
            [alone], [late] = inbox.take(boxes[1]), inbox.take(boxes[0])
            self.assertTrue(alone.endswith("(Claude would lead here and hasn't heard this yet. So all of it is yours alone.)"), alone)
            self.assertIn("the local agent has begun with this alone", late)
        with self.subTest("it is taken back from both"):
            self.assertEqual(self.does("const one = await its.says({ text: 'a wall', to: ['1', '2'] }); out.push(await its.back(one), (await its.state()).said.length);"), [True, 0])
            self.assertFalse(any(map(inbox.waiting, boxes)))
        with self.subTest("it ends before it has heard it"):
            file = json.dumps(str(self.data / "agents" / "1.json"))
            [to] = self.does("await its.says({ text: 'a gate', to: ['1', '2'] });", f"await rm({file});", "await its.looks(); out.push((await its.state()).said[0].to);")
            self.assertEqual(([one["name"] for one in to], inbox.waiting(boxes[0])), (["Local agent"], False))
            self.assertIn("a gate", inbox.take(boxes[1])[0])

    def test_nobody_leads_who_rests(self):
        """Nothing from outside wakes Claude. So the local agent begins at once, and Claude reads later that it is done"""
        self.here(1, "Claude", module="yard", old=20)
        file = self.data / "agents" / "1.json"
        file.write_text(json.dumps(json.loads(file.read_text("utf-8")) | {"at": time.time() - 600}), "utf-8")
        self.here(2, "Local agent", module="yard", wakes=True)
        [said] = self.does("await its.says({ text: 'a well', to: ['1', '2'] });", "out.push((await its.state()).said[0]);")
        self.assertEqual((said.get("lead"), sorted(one["name"] for one in said["to"])), (None, ["Claude", "Local agent"]))
        self.assertTrue(inbox.take(self.data / "inbox" / "agent-2")[0].endswith("(Claude hears this, too, and leaves the work to you, for you were the first.)"))

    def test_it_can_be_taken_back_until_somebody_has_heard_it(self):
        self.here(1, "Claude")
        self.assertEqual(self.does("const one = await its.says({ text: 'a', to: ['1'] }); out.push(await its.back(one), await its.back(one), (await its.state()).said.length);"), [True, False, 0])
        self.assertFalse(inbox.waiting(self.data / "inbox" / "agent-1"))
        glob = json.dumps((self.data / "inbox" / "agent-1").as_posix() + "/*.txt")
        self.assertEqual(self.does(f"const one = await its.says({{ text: 'b', to: ['1'] }}); await rm((await import('node:fs')).globSync({glob})[0]); out.push(await its.back(one), (await its.state()).said[0].to[0].heard);"), [False, True])

    def test_whoever_goes_leaves_it_to_the_next_one(self):
        self.here(1, "Claude")
        file = json.dumps(str(self.data / "agents" / "1.json"))
        [to] = self.does(f"await its.says({{ text: 'a well', to: ['1'], about: {json.dumps(YARD)} }}); await rm({file}); out.push((await its.state()).said[0].to[0]);")
        self.assertEqual(to, {"id": "", "name": "", "heard": False, "gone": "Claude"})
        self.assertEqual((inbox.take(self.data / "inbox" / "agent-1"), inbox.take(self.data / "inbox")), ([], ['a well\n(Said in our own toolset. Open there: the module yard, the area Hall. Chosen there: Ada (hall > creature/0). That is "this" and "these".)']))

    def test_what_nobody_heard_in_an_hour_is_over(self):
        self.assertEqual(self.does("await its.says({ text: 'a well' }); globalThis.later = 3601000; out.push((await its.state()).said.length);"), [0])
        self.assertFalse(inbox.waiting(self.data / "inbox"))

    def test_nothing_to_say_and_nobody_to_say_it_to(self):
        self.assertEqual(self.does("for (const what of [{ text: '  ' }, { text: 'a', to: ['9'] }]) await its.says(what).catch((err) => out.push(err.message));"),
                         ["There is nothing to say yet.", "They are gone meanwhile. Say it to somebody else."])

    def test_the_page_is_told_only_what_is_new(self):
        self.here(1, "Claude")
        self.assertEqual(self.does("await its.looks(); await its.looks(); await its.says({ text: 'a', to: ['1'] }); await its.looks(); out.push(told.length);"), [2])

    def test_whoever_works_on_the_graphics_card_is_seen_too(self):
        """The painter and the voices are no agents: nobody can say anything to them, but the page tells what they do"""
        card = self.data / "agents" / "card.json"
        looks = "out.push(await its.state());"
        for text, seen in ((json.dumps({"name": "The painter", "does": "Paints a picture: a sword", "beside": True, "at": time.time(), "more": 1}), {"name": "The painter", "does": "Paints a picture: a sword", "beside": True}),
                           (json.dumps({"name": "The painter", "does": "", "beside": False, "at": time.time() - 60}), None), ("{", None)):
            card.write_text(text, "utf-8")
            with self.subTest(text):
                self.assertEqual(self.does(looks), [{"card": seen, "there": [], "said": []}])
        card.unlink()
        self.assertEqual(self.does(looks), [{"card": None, "there": [], "said": []}])

    def test_the_line_says_whether_the_local_agent_waits_for_the_painter(self):
        painter, there = {"name": "The painter", "does": "Paints 3 pictures: a sword.", "beside": False}, {"id": "1", "name": "Local agent", "wakes": True, "busy": True, "here": True, "does": ""}
        claude = there | {"id": "2", "name": "Claude", "wakes": False, "does": "Makes a shop"}
        waits = there | {"does": "Waits for the graphics card: a picture from words"}
        cases = [({"card": None, "there": [there]}, "Local agent waits for you and hears you at once."),
                 ({"card": painter, "there": []}, "The painter: Paints 3 pictures: a sword."),
                 ({"card": painter, "there": [claude]}, "The painter: Paints 3 pictures: a sword. Claude is at work: Makes a shop"),
                 ({"card": painter, "there": [there]}, "The painter: Paints 3 pictures: a sword. The local agent waits for the card and hears you then."),
                 ({"card": painter, "there": [waits]}, "The painter: Paints 3 pictures: a sword. The local agent waits for the card and hears you then."),
                 ({"card": painter, "there": [claude, waits]}, "The painter: Paints 3 pictures: a sword. The local agent waits for the card. Claude is at work: Makes a shop"),
                 ({"card": painter | {"beside": True}, "there": [there]}, "The painter: Paints 3 pictures: a sword. The local agent goes on beside it and hears you at once."),
                 ({"card": painter | {"beside": True}, "there": [there | {"does": "Makes a well"}]}, "The painter: Paints 3 pictures: a sword. The local agent goes on beside it. Local agent is at work: Makes a well"),
                 ({"card": None, "who": "all", "there": [claude, there]}, "Claude leads, and gives parts of it to the local agent."),
                 ({"card": None, "who": "all", "there": [claude | {"does": "", "busy": False}, there]}, "Claude rests, so the local agent does it alone. Write to Claude in its own window, and it leads."),
                 ({"card": None, "who": "all", "there": [claude, claude | {"id": "3", "name": "Claude 2"}]}, "All of them hear it, and whoever is first does it. So nothing is made twice."),
                 ({"card": None, "there": [claude, there], "said": [{"number": 1, "text": "a tavern", "first": "", "lead": "Claude", "to": [{"id": "2", "name": "Claude", "heard": False}]}]}, '"a tavern": Claude hears it with its next step, and leads.'),
                 ({"card": painter | {"does": "Paints a picture: a longsword with a blue gem in its hilt"}, "there": [there]}, "The painter: Paints a picture: a longsword with a... The local agent waits for the card and hears you then.")]
        code = f"""import {{ registerHooks }} from 'node:module';
            registerHooks({{ resolve: (name, about, next) => (name.startsWith('.') && about.parentURL?.endsWith('/agentbar.js') ? {{ url: 'data:text/javascript,export const $=0,element=0,notice=0,send=0,show=0', shortCircuit: true }} : next(name, about)) }});
            const {{ AgentBar }} = await import({json.dumps((HERE / 'page' / 'agentbar.js').as_uri())});
            console.log(JSON.stringify({json.dumps([case for case, _ in cases])}.map((case_) => Object.assign(Object.create(AgentBar.prototype), {{ said: [], heard: new Map(), who: '', ...case_ }}).line()[0])));"""
        got = subprocess.run([NODE, "--input-type=module", "-e", code], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60, creationflags=browser.NO_WINDOW)
        self.assertEqual(got.returncode, 0, got.stderr[-1500:])
        self.assertEqual(json.loads(got.stdout), [line for _, line in cases])

    def test_the_local_agent_opens_only_where_it_can(self):
        root = json.dumps(str(self.data))
        (self.data / "runtime").mkdir()
        (self.data / "runtime" / "python.exe").touch()
        none, linux, shut, own = self.does(f"out.push(local('C:/none', {{}}, 'win32'), local({root}, {{}}, 'linux'), local({root}, {{ TOOLSET_WINDOW: 'address' }}, 'win32'), local({root}, {{}}, 'win32')); if (starts({root}, null)) throw new Error('it began');")
        self.assertEqual((none, linux, shut), (None, None, None))
        self.assertEqual((own[:2], Path(own[-1])), (["cmd.exe", "/d"], self.data / "local_agent" / "agent.cmd"))


if __name__ == "__main__":
    unittest.main()
