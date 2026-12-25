"""The local agent at work for another agent. Nobody sits before it: what a job leaves open it decides itself, all it makes is a draft in the open preview, and whoever gave the job judges it.
Only opened when it is needed, for it brings the local agent's whole program along"""
import asyncio
import json
import re
import time

import lending
import turns
from shelf import bench

agent = lending.program()
from screen import Screen  # noqa: E402  (of the local agent, whose folder is known from here on)
from talks import Talks  # noqa: E402

MOST = 420    # seconds for one job. Then it says what is there
AFTER = 45    # and so many more for these words
ABOUT = 1500  # characters about an area that it begins with
OVER = "The time for this is over, so nothing more is done. Say in one or two short sentences what is there now, and what isn't."
RULES = """You help another agent that builds a Neverwinter Nights module. It gives you one task at a time. You work only through your tools, and that agent looks at what you made.

HOW
- Act at once: call a tool, and don't announce it. Do the whole task and nothing else. What it leaves open you decide yourself, so that it fits the place: nobody answers questions.
- What you make is only shown so far, together with the rest of that wish. That is how it should be: go on as if it was there. What is there already you leave as it is.
- Pass on the words of the task, for the tools understand sentences: "a fat innkeeper with a red beard", "four oak barrels in a row". One call does a whole job, with many things in it.
- Read each answer: it says what is possible and which call comes next. Never repeat a call that failed in the same way. If a thing doesn't work after two tries, leave it out and say so.
- What these tools can't do, others can: more_tools(group). guide(a tool's name) tells more about it.
- At the end say in one to three short sentences what is there now, and what isn't. Only what an answer confirmed. If you were asked to find something out, give the answer itself, short and
  complete, with the names as the tools wrote them: nobody but you has seen their answers.

WHICH TOOL
{which}"""


def rules(names, more=()):
    """What it is told. names: the tools it has. Which tool is for what stands in the local agent's own rules, so both always say the same. more: lines of the libraries"""
    all_of = {one.name for one in bench.server()._tool_manager.list_tools()}
    gone = {name for name in all_of - {*names} if "_" in name}
    part = agent.RULES.partition("WHICH TOOL\n")[2].partition("\n\nSAFE")[0]
    lines = [line for line in re.split(r"\n(?=- |\{)", part) if not line.startswith(("{", "- SHOWN ONLY"))] + [f"- {line}" for line in more]
    return RULES.replace("{which}", "\n".join(line for line in lines if not {*re.findall(r"\w+", line)} & gone))


class Quiet(Screen):
    """Nobody looks at it. It only notes how far the job is"""
    real = False

    def __init__(self, job):
        super().__init__()
        self.job = job

    def typing(self, patience=20):
        return False

    def step(self, text):
        self.job.steps, self.job.now, self.part = self.job.steps + 1, text, ""

    def status(self, doing=""):
        if doing and doing != "Thinking":
            self.job.now = doing

    def far(self, words, done=0, total=0):
        super().far(words, done, total)
        self.job.now = self.part

    def did(self, fine, text):
        if not fine:
            self.job.failed.append(text)

    def answer(self, text):
        self.job.said = [text]

    def more(self, text):
        self.job.said.append(text)

    def note(self, text):
        """Only for people"""

    def trouble(self, text):
        if not self.job.helper.stop.is_set():  # else it is only that somebody stopped it
            self.job.trouble = text


class Hand(agent.Agent):
    def __init__(self, model, tools, job):
        self.job = job
        tools = [one for one in tools if bench.for_helpers(one.name)]
        super().__init__(model, None, tools, Quiet(job), Talks(bench.data / "helpers"), job.helper.stop)
        self.followed = True

    def new(self, messages=()):
        super().new(messages)
        self.messages[0]["content"] = rules(self.names, self.box.rules) + (agent.REMINDER if self.model.tags else "")

    def ending(self, job, answer):
        """The agent that gave the job looks at the draft itself. It gets the helper's own words, and what the steps called wrong"""
        return " ".join(filter(None, (answer, job.truth.wrong([what.split(" (")[0] for what in job.missing()]))))

    async def shown_all(self, job):
        return False  # the other agent asks the user, when all of the wish is shown

    async def confirm(self, question):
        return False

    async def permit(self, _, asked):
        from mcp_types import ElicitResult
        return ElicitResult(action="decline")

    async def away(self, words):
        return False

    async def set_fast(self, on):
        """That is for the user's own agent"""

    async def nothing_asked(self):
        """It has no windows"""

    async def call(self, name, args):
        if self.job.late:
            return OVER, [], False
        text, pictures, fine = await super().call(name, args)
        self.job.passed += len(json.dumps(args, ensure_ascii=False)) + len(text)  # characters that nobody else had to write or to read
        if fine:
            self.job.answered(text, [word.strip() for word in agent.UNUSED.findall(text)])
        return text, pictures, fine

    async def asked(self, name, /, **given):
        """One call of the program itself -> its text, or "" """
        answer = await self.client.call_tool(name, given)
        return "" if answer.is_error else "\n".join(one.text for one in answer.content if one.type == "text")

    async def looks_around(self):
        """What it needs to know before it begins: the module and its own areas, as they are now"""
        out = [await self.asked("inspect_module", name=area) for area in self.job.areas] if self.job.areas else [await self.asked("inspect_module")]
        if self.job.areas:
            out.append(f"Change only: {', '.join(self.job.areas)}")
        self.messages.append({"role": "user", "content": "(No task, only what is there now.\n" + "\n\n".join(one[:ABOUT] for one in out if one) + ")"})

    async def faults(self):
        """[what review_area calls IMPORTANT] in the areas it worked on"""
        out = []
        for area in dict.fromkeys(self.job.areas if self.job.areas else self.job.worked_on()):
            out += [line for line in (await self.asked("review_area", area=area)).splitlines() if line.startswith("IMPORTANT")]
        return out[:4]


async def ends(job):
    """A job that takes too long comes to its end: at first its calls only say so, then it is stopped. One beside a game that starts is stopped at once"""
    began = time.monotonic()
    while (gone := time.monotonic() - began) < MOST + AFTER:
        if game := turns.game():
            job.trouble = lending.GAME.replace("{game}", game)
            break
        job.late = gone > MOST
        await asyncio.sleep(0.2)
    job.helper.stop.set()


async def work(job, model):
    from mcp import Client
    async with Client(bench.server()) as client:
        if not job.hand:
            job.hand = Hand(model, (await client.list_tools()).tools, job)
            job.hand.client = client
            await job.hand.looks_around()
        hand = job.hand
        hand.client, hand.model = client, model
        watch = asyncio.create_task(ends(job))
        try:
            while job.words and not job.helper.stop.is_set():
                hand.waiting = 0  # "yes" is no answer to a preview here
                await hand.work(job.words.pop(0))
                job.words += hand.screen.said()
        finally:
            watch.cancel()
            job.wrote += model.wrote
        if not job.helper.stop.is_set():
            job.faults = await hand.faults()


def do(job):
    """The job from its beginning to its end, in a thread of its own"""
    with lending.loan.lent() as model:
        job.now = "Thinks"
        with job.helper.at_work():
            asyncio.run(work(job, model))
        job.on_card = lending.loan.fits(model)
