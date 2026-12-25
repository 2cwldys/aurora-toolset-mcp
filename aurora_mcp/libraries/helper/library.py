"""The local model as a helper: what this library brings along. lending.py has the model, errands.py the jobs that it does for the user's agent, hand.py is the local agent at work on one, thinktank.py asks it for ideas"""
import re

import errands
import lending
import shelf
import thinktank
from shelf import Library

here = Library(__file__, "1.0", "gives small jobs to the local model of this computer, and asks it for ideas",
               words=r"\b(?:brain ?storm\w*|think ?tank|(?:some|a few|three|five|ten|more|any) (?:\w+ )?ideas?|ideas? for|(?:local|other|small) (?:agents?|models?)|helpers?)\b",
               start=lambda: errands.WANTED if lending.wished() else "",
               settings={"helper": ({"off": "it asks you before it uses the local model", "on": "it gives small jobs to the local model by itself, and looks at what comes of them"},
                                    "Whether an agent such as Claude may let the local model of this computer do small jobs, which costs no credits")})
shelf.NEWS.append(errands.news)


@here.tool(beside=True, without="it is the helper itself", doing="The helper: {task}")
def helper(task: str = "", area: str = "", number: int = 0, stop: bool = False, user_said: str = "") -> str:
    """Give a small, clear job to the local model of this computer while you do the bigger part: helper(task="four drunken sailors at the tables", area="The Rusty Anchor"). It costs no credits.
    It answers at once. helper(1) waits for it and tells what it made, helper(1, task="...") tells it more, stop ends it, helper() lists all. Only if the user wants that: guide("helper").

    area: the only one that it may change, or several with commas. A new area gets just this name. Without one it may change any: for looking something up.
    task: whole sentences, as you would tell somebody who sees nothing of this talk: who, what, where, how many, and what shall stay as it is.
    All it makes is shown only, in the open preview, together with your own steps. You look at it, and the user says yes to all of it."""
    if number or not task.strip():
        if not number:
            return errands.listed()
        job = errands.named(number)
        if stop:
            job.helper.stop.set()
            errands.waited(job, 10)
            return f"{errands.told(job)}" if job.state not in errands.WORKS else f"helper {number} ends with its next step."
        if task.strip():
            lending.may(user_said)
            job.given(task.strip())
            return f"helper {number} knows it. helper({number}) waits for it."
        return errands.told(job) if errands.waited(job) else f"Still at work: {job.in_short()}. Go on with your own part, and ask again with helper({number})."
    lending.may(user_said)
    job = errands.begun(" ".join(task.split()), [one for part in re.split(r"[,;\n]", area) if (one := part.strip())])
    return (f"helper {job.number} {'waits for its turn' if len([one for one in errands.jobs if one.state in errands.WORKS]) > 1 else 'has begun'}. Go on with your own part now"
            + (f", but leave {' and '.join(job.areas)} to it" if job.areas else "") + f". helper({job.number}) waits for it and tells what it made. make_it comes when it is done.")


@here.tool(beside=True, doing="Thinks about {about}")
def think_tank(about: str, area: str = "", user_said: str = "") -> str:
    """Ideas from the local model, without credits: "five ideas for the smugglers' cave", "what could go wrong in this quest?", "ten names for dwarven smiths", "rumors for the inn".

    area: for something that shall happen in this one. It then knows who and what is there.
    Several short rounds with different roles, then the best of it, checked against the user's world. It takes up to a minute. They are suggestions: you decide, and say whose ideas they were."""
    lending.may(user_said)
    return thinktank.asked(" ".join(about.split()), area.strip())
