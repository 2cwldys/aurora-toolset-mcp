"""Ideas from the local model: it takes one role after the other, for a few short rounds, and then picks the best of what was said. Nothing is made here, and only the best is told.
Another role is one more line in ROLES or DOUBTS."""
import json
import re
import time

import lending
import naming
import progress
import worlds
from shelf import bench

ROLES = {
    "a storyteller": "people who want something, what happened here before, what somebody hides, and what comes of it if nobody does anything",
    "a builder of places": "what one sees, hears, opens and climbs there, light and dark, and a second way to the same goal",
    "a player who has seen it all": "what would surprise you, what you would try that nobody thought of, and what you would tell your friends",
    "the keeper of this world": "what belongs here and is there already, and how it can matter once more",
}
DOUBTS = {
    "a player who does everything in the wrong order": "who comes too early, kills whom they should talk to, sells the key, or leaves in the middle",
    "a player with the wrong character": "who is alone, silent, too weak or too strong for it, or can't do what it asks for",
    "a builder who looks for what is missing": "things that can get lost, doors that stay shut, people who may be dead or away by then",
    "a storyteller who believes nothing": "what makes no sense, what nobody would do, and what is told but never matters",
}
EACH = 3         # ideas in each round
MANY = 10        # names, if nobody says how many
MOST = 24
clock = time.monotonic
ABOUT = 1200     # characters about the area
FAULTS = re.compile(r"\b(?:go(?:es)? wrong|problems?|holes?|flaws?|weak\w*|critici[sz]\w*|feedback|boring|missing|improve|better|break(?:s|ing)?)\b", re.I)
LISTS = re.compile(r"\b(?:names?|nicknames?|titles?|rumou?rs?|sayings?|proverbs?|curses|greetings?|one[- ]liners?|lines|riddles?|signs?|gossip|insults?|toasts?|inscriptions?|descriptions?)\b", re.I)
# what makes a good one, for lists of these. The first that fits
HINTS = ((r"rumou?rs?|gossip", "Each is one sentence that somebody whispers over a beer, with a person or a place in it. Some are true, some are wrong."),
         (r"names? (?:for|of) (?:\w+ ){0,3}(?:inns?|taverns?|mills?|villages?|towns?|cit(?:y|ies)|places?|ships?|swords?|streets?|shops?|caves?|houses?|castles?|islands?)|titles?", "Each has two or three words and a story behind it."),
         (r"names?|nicknames?", "Each is a whole name as such somebody bears it there: a first name of two or three syllables, and a family name or a byname that says something about them. No plain words such as Hammer."),
         (r"descriptions?|inscriptions?", "Each is one or two sentences that make somebody curious."),
         (r"insults?|curses|toasts?|greetings?|one[- ]liners?|lines|sayings?|proverbs?", "Each is something that somebody says out loud, in their own way of speaking."))
COUNT = re.compile(r"\b(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen|twenty)\b", re.I)
KNOW = """You think along with somebody who builds adventures for Neverwinter Nights, a role-playing game in a fantasy world. You write plain, short English.
They want: {about}"""


def many(about, usual):
    """How many are wanted"""
    if not (hit := COUNT.search(about)):
        return usual
    return max(1, min(MOST, int(hit[1]) if hit[1].isdigit() else {"one": 1, "fifteen": 15, "twenty": 20}.get(hit[1].lower()) or naming.how_many(f"{hit[1]} barrels")[0]))


def lines_in(text, most):
    """The ideas in what it wrote: one in each line, without numbers, stars and headings"""
    out = []
    for line in text.splitlines():
        line = re.sub(r"^\W*(?:\d+\s*[.):]\s*|(?:idea|name)\s*\d*\s*:\s*)?", "", line.replace("**", "")).strip().strip('"').strip()
        if line and not line.endswith(":") and line.lower() not in map(str.lower, out):
            out.append(line)
    return out[:most]


def said(model, words, **options):
    """What it answers to that, alone -> the text"""
    lending.free()
    form = {"format": options.pop("format")} if "format" in options else {}
    try:
        answer = model.ask("/api/chat", {**model.question([{"role": "user", "content": words}], [], **options), "stream": False, **({"think": False} if model.can_think else {}), **form}, 180, lending.AGame)
    except lending.program().Stopped:
        lending.free()  # which says what the game is called
        raise lending.program().Problem("It was stopped, for a game had begun. It is closed again: ask once more.") from None
    model.wrote += answer.get("eval_count") or 0
    return str((answer.get("message") or {}).get("content") or "")


def around(area):
    """What it has to know: the user's world, and who and what is in that area. Asked as a helper asks, so nothing that the user says meanwhile gets lost"""
    import asyncio

    import drafts
    out = [f"Of all their world they said:\n{world.short()}"] if (world := worlds.now(area)) else []
    if area and bench.its_module():
        from mcp import Client

        async def look():
            async with Client(bench.server()) as client:
                answer = await client.call_tool("inspect_module", {"name": area})
                return next((line for one in answer.content if one.type == "text" for line in one.text.splitlines() if line.startswith("People there: ")), "")
        with drafts.Helper("the think tank", bench.its_module()).at_work():
            there = asyncio.run(look())
        out += [f"It is about the area {area}. {there[:ABOUT]}"] if there else []
    return out


def fitting(ideas, world):
    """-> (those that fit the user's world, [what never belongs there and was in the others])"""
    fine, never = [], []
    for idea in ideas:
        if against := world.against(idea) if world else []:
            never += [text for text, _ in against]
        else:
            fine.append(idea)
    return fine, [*dict.fromkeys(never)]


def listed(model, know, about, world):
    """Names, rumors and such: many short ones, all different"""
    count, out, never = many(about, MANY), [], []
    for n in range(3):
        progress.say(f"{len(out)} of {count} are found", n + 1, 3)
        wanted = count - len(out)
        hint = next((words for kind, words in HINTS if re.search(rf"\b(?:{kind})\b", about, re.I)), "")
        text = said(model, f"{know}\nWrite {wanted + 2}, one in each line and nothing else. No numbers, no explanations. All different in sound and kind. {hint}"
                    + (f"\nThese are there already: {'; '.join(out)}" if out else ""), temperature=0.9, num_predict=60 * (wanted + 2))
        fine, wrong = fitting(lines_in(text, wanted + 2), world)
        out, never = [*dict.fromkeys([*out, *fine])][:count], never + wrong
        if len(out) >= count:
            break
    return "\n".join(f"- {one}" for one in out), [*dict.fromkeys(never)], n + 1


def picked(model, know, ideas, count):
    """The best of them, each with a reason -> [(idea, who had it, why)]"""
    text = "\n".join(f"{n}. {idea}" for n, (idea, _) in enumerate(ideas, 1))
    shape = {"type": "object", "properties": {"best": {"type": "array", "minItems": count, "maxItems": count, "items": {
        "type": "object", "properties": {"number": {"type": "integer", "minimum": 1, "maximum": len(ideas)}, "why": {"type": "string", "maxLength": 200}}, "required": ["number", "why"]}}}, "required": ["best"]}
    answer = said(model, f"{know}\n\nThese were said:\n{text}\n\nPick the {count} best: concrete, possible with people, things, doors, words and light in one place, not what everybody has seen a hundred times, "
                  f"and all of a different kind. Say for each in one short sentence why.", temperature=0.2, num_predict=120 * count, format=shape)
    out = []
    try:
        for one in json.loads(answer)["best"]:
            idea, who = ideas[int(one["number"]) - 1]
            if idea not in [had for had, *_ in out]:
                out.append((idea, who, " ".join(str(one.get("why") or "").split())))
    except (ValueError, KeyError, TypeError, IndexError):  # it wrote something else: then the first of each role
        out = []
    left = [(idea, who, "") for idea, who in sorted(ideas, key=lambda one: ideas.index(one) % EACH) if idea not in [had for had, *_ in out]]
    return [*out, *left][:count]


def asked(about, area=""):
    if not about:
        raise ValueError("Say what the ideas are for: think_tank(\"five ideas for the smugglers' cave\")")
    began, world = clock(), worlds.now(area)
    with lending.loan.lent() as model:
        know = "\n\n".join([KNOW.replace("{about}", about), *around(area)])
        if LISTS.search(about) and not FAULTS.search(about):
            text, never, rounds = listed(model, know, about, world)
        else:
            roles, ideas, never = DOUBTS if FAULTS.search(about) else ROLES, [], []
            for n, (who, what) in enumerate(roles.items(), 1):
                progress.say(f"{who} thinks", n, len(roles) + 1)
                fine, wrong = fitting(lines_in(said(model, f"{know}\n\nYou are {who}. You think of {what}.\nGive {EACH} {'faults that this may have, and what would mend each' if roles is DOUBTS else 'ideas'}. One in each line, "
                                                            "in one sentence of at most 35 words, with real names, things and places. Nothing else.", temperature=0.8, num_predict=70 * EACH + 40), EACH), world)
                ideas, never = ideas + [(idea, who) for idea in fine], [*dict.fromkeys(never + wrong)]
            if not ideas:
                raise RuntimeError("The local model wrote nothing that can be used. Think of something yourself.")
            progress.say("the best are picked", len(roles) + 1, len(roles) + 1)
            best, rounds = picked(model, know, ideas, min(many(about, 3), len(ideas), 6)), len(roles) + 1
            text = "\n".join(f"{n}. {idea}{f' Why: {why}' if why else ''} ({who})" for n, (idea, who, why) in enumerate(best, 1))
        wrote, name = model.wrote, model.name
    return (f"From the local model {name}, {rounds} round{'s' * (rounds != 1)} in {clock() - began:.0f} s. It wrote {wrote:,} tokens on this computer.\n{text}"
            + (f"\nLeft out, for in this world there is never: {'; '.join(never)}" if never else "")
            + ("" if lending.its_own() else "\nThese are suggestions: take what fits, change it, and tell the user which ideas came from their local model."))
