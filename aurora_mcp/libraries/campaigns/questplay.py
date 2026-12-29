"""Plays a quest as soon as it is made, as a player would: takes it on, finds, fights, talks and comes back, and looks whether the journal says that it is done. Whoever asked for the quest hears whether anybody can come to
its end, and if not, where they are stuck. Who can play is the engine's hook compiler.PLAYS, so nothing here knows how it is done"""
import re

import questing
import questlines
from shelf import bench

GAME = "quest"  # a game of its own, so that whoever plays meanwhile goes on in theirs
MOST = 6  # so many quests that one and the same asks for
BEFORE = 4  # so many quests that have to be done first are played, too
OPEN = re.compile(r"^ {4}\d+ (.+)$", re.M)  # an answer that players can give now
APART = re.compile(r"[,;>\n]|\bthen\b", re.I)  # what would be the end of a step
FOREIGN = "which this game doesn't have"  # so a script ends that was compiled for a newer game, and then nothing can be said
MARKS = re.compile(r"\{\w+\}")


class Stuck(ValueError):
    """Players don't come any further, and why"""


def quoted(words):
    return f'"{words}"' if APART.search(words) else words


class Run:
    """One who plays. steps: what they have done so far, as inspect_module("play: ...") takes it"""
    def __init__(self, module):
        self.module, self.steps, self.said, self.area, self.wrong = module, [], "", "", []

    def offers(self, answer):
        """The answer of this pattern that they can give now, or None"""
        return next((one for one in OPEN.findall(self.said) if re.fullmatch(answer, one)), None)

    def do(self, step):
        self.steps.append(step)
        self.said = bench.played_in_words(f"play on: {step}" if self.said else f"play: {', '.join(self.steps)}", GAME)
        self.wrong += [line.partition("WRONG: ")[2] for line in self.said.split("\n") if "WRONG: " in line]
        if self.said.startswith("NOT DONE"):
            raise Stuck(self.said.split("\n")[0].partition(": ")[2].rstrip("."))

    def go(self, area):
        if area != self.area:
            self.do(f"{'go to' if self.area else 'in'} {quoted(self.module.titles[area])}")
            self.area = area

    def called(self, area, n):
        """By their name, or by their tag if others there have the same name"""
        those = self.module.those(area)
        name, tag = questing.name_of(those[n]), str(those[n].get("Tag", ""))
        return quoted(tag if sum(questing.name_of(one) == name for one in those) > 1 and sum(str(one.get("Tag", "")) == tag for one in those) == 1 else name)

    def takes_on(self, area, n, name):
        """Whoever has several quests asks for one after the other, and players take what they get"""
        for _ in range(MOST):
            self.talks(area, n, re.escape(questlines.HELP), re.escape(questlines.YES))
            if f"Journal: {name}" in self.said:
                return
        raise Stuck(f"{questing.name_of(self.module.those(area)[n])} asks for something else each time")

    def ends(self, area, n, name, ready):
        """And whoever has several done hears of one after the other"""
        for _ in range(MOST):
            self.do(f"talk to {self.called(area, n)}")
            found = self.offers(ready)
            if found:
                self.do(f"say {quoted(found)}")
            if not found or f"Journal: {name} (done)" in self.said:
                return

    def talks(self, area, n, *answers):
        """answers: patterns of what they say one after the other, each if they can. The last one they have to say"""
        self.do(f"talk to {self.called(area, n)}")
        for last, answer in enumerate(answers, 1 - len(answers)):
            if found := self.offers(answer):
                self.do(f"say {quoted(found)}")
            elif not last:
                raise Stuck(f"{questing.name_of(self.module.those(area)[n])} gives them no chance to say \"{answer.replace(chr(92), '')}\"")

    def fights(self, area, quest):
        """Whoever has to die, or whoever an encounter calls"""
        if questing.those_called(self.module, quest.what, area):
            return self.do(f"kill all {quoted(quest.what)}")
        for one, _ in questing.callers(self.module, area, quest.what):
            self.do(f"step on {quoted(str(one.get('Tag', '')))}")
            self.do("kill all enemies")
        return None

    def gets(self, area, quest, thing):
        words = f"get {'all ' if quest.many > 1 else ''}{quoted(thing)}"
        try:
            self.do(words)
        except Stuck as err:
            those = questing.carriers(self.module, quest, area)
            if "is no enemy" not in str(err) or not those:
                raise
            self.steps.pop()
            self.do(f"kill all {quoted(questing.name_of(self.module.those(those[0][0])[those[0][1]]))}")
            self.do(words)


def thing_of(files, tag):
    """What the thing of a quest is called"""
    for name in sorted(files):
        if name.endswith(".uti") and str((fields := questing.load_gff(files[name])[0]).get("Tag", "")) == tag:
            return questing.goods.yardstick.store.spoken(fields.get("LocalizedName")) or tag
    return tag


def through(run, tag, name, quest):
    """From the first word to the last"""
    module, (there, calls) = run.module, questing.needs(run.module, quest, "")
    if calls:
        raise Stuck("somebody or something for it isn't there any more")
    giver = questing.those_called(module, quest.giver, there.giver_at)[0]
    walks = quest.goal == "home" and bool(quest.to)
    whom = quest.what if quest.goal == "home" else quest.to if quest.goal in ("bring", "talk") else ""
    other = next(iter(one for one in questing.those_called(module, whom, there.giver_at if walks else there.goal_at) if one != giver or walks), None) if whom else None
    comes = re.escape(questlines.COME)
    ready = "".join(re.escape(part) if not MARKS.fullmatch(part) else ".+" for part in re.split(r"(\{\w+\})", questlines.READY[quest.goal]))
    run.go(there.giver_at)
    run.takes_on(*giver, name)
    if other and walks:
        if other != giver or not run.offers(comes):
            run.talks(*other, comes)
        else:
            run.do(f"say {quoted(questlines.COME)}")
    run.go(there.goal_at)
    if quest.goal == "kill":
        run.fights(there.goal_at, quest)
    elif quest.goal in ("fetch", "gather"):
        run.gets(there.goal_at, quest, thing_of(module.files, tag))
    elif other and not walks:
        run.talks(*other, *([comes] if quest.goal == "home" else []))
    if walks:
        run.ends(*other, name, re.escape(questlines.THERE))
    else:
        run.go(there.giver_at)
        run.ends(*giver, name, ready)


def played(module, tag):
    """-> [what came of it], or nothing if nobody here can play"""
    those = {its: (title, quest) for its, title, quest in questing.known(module.files)}
    title, quest = those.get(tag, ("", None))
    if not quest:
        return []
    todo = [(tag, title, quest)]
    while todo[0][2].after and len(todo) <= BEFORE:
        before = next(((its, name, one) for its, (name, one) in those.items() if name == todo[0][2].after), None)
        if not before or not before[2] or before in todo:
            return []  # it is of another module, or written by hand
        todo.insert(0, before)
    run = Run(module)
    if level := max(one.level for *_, one in todo):
        run.steps.append(f"at level {level}")
    try:
        for its, name, one in todo:
            through(run, its, name, one)
            if f"Journal: {name} (done)" not in run.said:
                raise Stuck(next((f"the journal says no more than {line.removeprefix('Journal: ')}" for line in run.said.split("\n") if line.startswith(f"Journal: {name}")), f"{name} isn't in the journal"))
    except Stuck as err:
        if len(run.steps) < 2 or any(FOREIGN in one for one in run.wrong):
            return []
        return [f"Played, and so far nobody comes to its end: after \"{run.steps[-1]}\" {err}. {mend(str(err))}Then: {again(run)} shows whether they do."]
    but = f" But look at this: {'; '.join(dict.fromkeys(run.wrong))}." if run.wrong else ""
    return [f"Played from the first word to the last, and it can be done.{but} To see it: {again(run)}."]


def mend(why):
    return "link_areas makes a way. " if "leads to" in why else ""


def again(run):
    return f"inspect_module(\"play: {', '.join(run.steps)}\")".replace('"play:', "'play:").replace('")', "')") if any('"' in one for one in run.steps) else f"inspect_module(\"play: {', '.join(run.steps)}\")"
