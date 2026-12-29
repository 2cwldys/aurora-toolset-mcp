"""Texts that appear for a moment and go away again: on the screen, over a head, in a small window, on a black screen or in the chat, all of it with what the game itself has. notices.py understands the words,
posting.py hangs them into an area, scripts/au_show.nss shows them in the game, and each stays a row of variables that anybody can read and change in the toolset"""
import re

import demands
import lairs
import noticed
import notices
import posting
import scenes
import ways
from module_check import CHAINS, load_gff, packed
from shelf import Library, bench


def shows(built):
    """[(Holder, Notice)] of a saved module"""
    return [pair for name, data in built.files.items() if name.endswith(".git") and f"{name[:-4]}.are" in built.files for pair in posting.everything(load_gff(built.files[f"{name[:-4]}.are"])[0], load_gff(data)[0])]


here = Library(__file__, "1.0", "texts that appear on the screen for a moment, from a sentence",
               words=r"\b(?:pop-?\s?ups?|(?:text|message|words?|notice|line)s?\s+(?:that\s+)?(?:appears?|pops?|shows?|floats?|flash(?:es)?|on\s+(?:the|their)\s+screen)|on\s+(?:the|their)\s+screen|floating\s+text|screen\s+text|title\s+card|black\s+screen|server\s+message)\b",
               parts=[["a text on the screen", r"\b(?:on\s+(?:the|their)\s+screen|pop-?\s?up|floating\s+text|over\s+(?:their|the\s+player's)\s+head|title\s+card|black\s+screen)\b", "screen_text(area, the user's words about it)"]],
               needs=("levels", "encounters"),
               tries=[("a small crypt with a chest. When somebody comes in, \"You feel a cold breath.\" stands on the screen in pale blue for five seconds, once", {
                   "one text": lambda old, new: len(shows(new)) == 1,
                   "on entering": lambda old, new: any(one.when == "enter" and holder.kind == "area" for holder, one in shows(new)),
                   "five seconds": lambda old, new: any(one.seconds == 5 for _, one in shows(new))}),
                      ("when they open the chest, \"The lid creaks...\" floats over their head", {
                          "at the chest": lambda old, new: any(one.when == "opened" and one.how == "above" for _, one in shows(new)),
                          "the first one stays": lambda old, new: any("cold breath" in one.text for _, one in shows(new))}),
                      ("make the text at the chest gold, and also write it into the chat", {
                          "still two": lambda old, new: len(shows(new)) == 2,
                          "it is gold": lambda old, new: any(one.when == "opened" and one.color for _, one in shows(new)),
                          "in the chat": lambda old, new: any(one.when == "opened" and one.chat == "1" for _, one in shows(new))})])


def shown_there(pieces, where):
    """Words about a text among those for a new place or for what stands there: "a crypt with a chest. When somebody opens it, 'It is empty' appears on the screen" """
    if where["area"] and any(noticed.hears(piece) for piece in pieces):
        return {"area": where["area"], "what": ". ".join(piece.strip(" .") for piece in pieces)}


@here.tool(whole=True, takes=shown_there, adds=True, doing="Puts a text for the screen into {area}", looks=lambda given: bool(posting.ASKS.search(given.get("what") or "")))
def screen_text(area: str, what: str) -> str:
    """A text that appears for a moment: in the user's words, what it says in quotes, when, where, how long, color, for whom. "when they open the chest: 'The lid creaks', in red at the top of the screen for 5 seconds, once, also in the
    chat". Or floats over their head, in a window, on a black screen. Then "make it gold", "which are there?", "remove it"."""
    work = bench.jobs()
    code = work.area(area)
    title = work.shown_name(code) or code
    if posting.ASKS.search(what) and not notices.split(what)[1]:
        files = work.drv.check.files()
        return "\n".join(posting.listed(load_gff(files[f"{code}.are"])[0], load_gff(files[f"{code}.git"])[0], title))
    lost, rooms, halls = [], [], work.indoors(code)
    texts = notices.split(what)[1]
    held = notices.QUOTE.sub(lambda hit: f"\"{texts.index(next(filter(None, hit.groups())))}\"", what)  # a room that somebody only reads of is no room to look for
    held = posting.all_of_it(held, title)
    said, there = bench.rooms_named(held, area, lost=lost, told=rooms, anywhere=True) if halls else (held, True)
    if not there:
        return f"NOT DONE, nothing was changed. {' '.join(lost)}"
    what = notices.QUOTE.sub(lambda hit: f"\"{texts[int(next(filter(None, hit.groups())))]}\"", said)
    plan = work.plan()  # which saves what the user has open
    files = plan.drv.check.files()
    (are, are_kind), (git, git_kind) = load_gff(files[f"{code}.are"]), load_gff(files[f"{code}.git"])
    ours = re.compile(rf"{posting.TAG}\d|text: ", re.I)
    boxes = [row for row in work.all_in(code) if not ours.match(row[0] or "")]

    def called(name):
        if hits := [box for _, box in work.called_so(code, name, boxes)]:
            return hits
        there = sorted({one for one, _ in boxes if one})
        raise ValueError(f"Nothing in {title} is called {name}. Place it first and say this again, or name something that is there: {', '.join(there[:16])}. Nothing was changed.")
    site = posting.Site(are, git, code, title, lairs.Lairs(ways.Ways(work.ground(code), ways.entrances(git, code, files, plan.entry)), called, {n: tiles for n, (tiles, _) in halls.items()}, title), called)
    told = posting.posted(site, what)
    plan.drv.check.kept |= {f"{code}.are": packed(are, are_kind), f"{code}.git": packed(git, git_kind)} | (posting.script_files() if posting.holders(are, git) else {})
    return "\n".join(told + work.brought(plan, code) + rooms)


demands.WHOLE.append(noticed.hears)
demands.CHECKS.append(noticed.checks)
scenes.SHOWS.append(posting.appear)
CHAINS.append({posting.SCRIPT: posting.KEEPS})
