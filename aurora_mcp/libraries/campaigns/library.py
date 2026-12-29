"""Quests from a sentence: what this library brings along. questwords.py reads the words, questing.py makes it all: who asks for it, the thing or whoever it is about, the journal, the lines. What happens in the game does one script
for all quests, scripts/au_quest.nss."""
import chaptering
import demands
import goods
import jobs
import module_check
import questasked
import questing
import questplay
import questwords
from shelf import Library, bench

EXAMPLE = '"Marta has lost her ring in the Old Crypt, for 200 gold", "the captain wants the goblin chief dead", "the priest asks the players to bring a letter to Rolf"'

here = Library(__file__, "1.0", "quests from a sentence: who asks for what, the journal, the lines and the reward",
               words=r"\b(?:quests?|missions?|errands?|journals?|rewards?|campaigns?)\b",
               parts=[["a quest", r"\bquests?\b|\bmissions?\b|\berrands?\b", "make_quest(the user's words about it)"]],
               needs=("levels", "life", "shops"),
               tries=[("a small village with an old woman, and a quest: the old woman has lost her ring in the village", {
                   "a quest in the journal": lambda old, new: bool(questing.known(new.files)),
                   "somebody asks for it": lambda old, new: any(b"au_quest_if" in data for name, data in new.files.items() if name.endswith(".dlg"))})])


@here.tool(whole=True, takes=questasked.takes, doing="Makes a quest", looks=lambda given: bool(questing.ASKS.search(given.get("what") or "")))
def make_quest(what: str, area: str = "") -> str:
    """A whole quest in the user's words: who asks for what, where it is, for which reward. "Marta has lost her ring in the Old Crypt, for 200 gold", "the captain wants 5 goblins dead", "bring ten wolf pelts to the hunter", "bring
    her daughter home", "talk to", "go to". Makes the journal, the lines, the thing. Own words: asks: "..." thanks: "...". Then "the quest NAME pays 300 gold", "remove the quest NAME", "which quests are there?". A campaign: "the
    story goes on in the module NAME, after QUEST", "this module goes on after the module NAME"."""
    work, haks = bench.jobs(), tuple(bench.module_haks())
    module = questing.opened(work, haks)
    if questing.ASKS.search(what):
        return "\n".join([*questing.listed(module), *chaptering.listed(module.files)])
    if story := chaptering.read(what, [title for _, title, _ in questing.known(module.files)]):
        return "\n".join(goes_on(work, module, story))
    old = questing.about(module.files, what)
    if old and questing.AWAY.search(what):
        return "\n".join(gone(work, module, old))
    if old and not questing.by_name(old, what):
        whole = questwords.read(what, tuple(module.titles.values()), questing.somebody(module))
        old = None if whole.goal and whole.giver else old
    quest = questwords.read(questing.without_name(old, what) if old else what, tuple(module.titles.values()), questing.somebody(module))
    if old and not (quest.goal and quest.giver):
        quest = quest._replace(goal="")
    if old and not quest.goal:
        if not old[2]:
            raise ValueError(f"The quest {old[1]} was written by hand, so it is changed by hand: set_properties(\"journal > {old[0]}\", {{\"10\": \"...\"}}) and write_conversation. Nothing was changed.")
        quest = questing.changed_by(old[2], quest)
    elif not quest.goal or not quest.giver:
        raise ValueError(f"It isn't clear {'who asks for it' if quest.goal else 'what shall be done'}. Say who asks for what, and where it is: {EXAMPLE}. Nothing was changed.")
    there, calls = questing.needs(module, quest, module_area(module, area))
    questing.looked_through(module, quest, wares_of(module), there.goal_at)
    told = [bench.first(tool, **given) for tool, given in calls]
    if calls:
        module = questing.opened(work, haks)
    its_tag = lambda known: next((tag for tag, title, ours in known if ours and (old and tag == old[0] or (ours.giver, ours.goal, ours.what, ours.to) == (quest.giver, quest.goal, quest.what, quest.to))), "")
    lines, talks = written(work, module, quest, there, its_tag(questing.known(module.files)))
    lines += [line for name in dict.fromkeys(talks) for talk in jobs.TALKS if talk is not talk_came for line in talk(work, name)]
    module = questing.opened(work, haks)
    return "\n".join([*told, *lines, *questplay.played(module, its_tag(questing.known(module.files)))])


def wares_of(module):
    return goods.of_the_game(module.haks) + tuple(goods.of_the_module(module.files))


def written(work, module, quest, there, tag=""):
    """-> (what is told, the names of the conversations with new lines). tag: of the quest that this one takes the place of"""
    if tag:
        questing.taken_out(module, tag)
    lines, books, talks = questing.made(module, quest, there, wares_of(module), tag)
    books |= chaptering.remembered(module.files | books, books["module.jrl"])
    return lines + brought(work, module, there.giver_at, books), talks


def goes_on(work, module, story):
    lines, books, area = chaptering.made(module, story)
    return lines + brought(work, module, area, books)


def talk_came(work, name):
    """jobs.TALKS: whoever asked for something has another conversation now, and their quest goes on in it"""
    module, told = questing.opened(work, tuple(bench.module_haks())), []
    for tag, quest in questing.lost_words(module, name):
        there, calls = questing.needs(module, quest, "")
        if not calls:
            told.append(f"The quest {quest.title} is in this conversation, too. " + written(work, module, quest, there, tag)[0][4])
            module = questing.opened(work, module.haks)
    if (story := chaptering.of(module.files)) and (its := questing.those_called(module, story.who)) and chaptering.STORY.encode() not in module.files.get(f"{name}.dlg", b""):
        if str(module.git(its[0][0])["Creature List"][its[0][1]].get("Conversation") or "").lower() == name.lower():
            told.append(goes_on(work, module, story)[2])
    return told


def module_area(module, area):
    if area and not (code := questing.area_called(module, area)):
        raise ValueError(f"No area is called {area!r}. There are: {', '.join(module.titles.values())}. Nothing was changed.")
    return code if area else ""


def brought(work, module, show, books):
    """All that was made goes into the module, and the journal with it"""
    module.plan.drv.check.kept |= module.done() | questing.script_files()
    told = work.brought(module.plan, show)
    if new := {name: data for name, data in books.items() if data != work.drv.check.files().get(name)}:
        work.while_closed(new)
    return told


def gone(work, module, old):
    questing.taken_out(module, old[0])
    books = questing.books.changed("journal", old[0], {"remove": "yes"}, module.files)[0]
    books |= chaptering.remembered(module.files | books, books.get("module.jrl", b""))
    return [f"The quest {old[1]} is gone: from the journal, from what people say, and its thing from where it lay. Whoever was made for it is still there.", *brought(work, module, "", books)]


demands.WHOLE.append(questasked.hears)
jobs.TALKS.append(talk_came)
module_check.CHAINS.append({"au_quest": questing.NEXT})
