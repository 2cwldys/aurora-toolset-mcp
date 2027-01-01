"""Texts that appear for a moment and go away again: on the screen, over a head, in a small window, on a black screen or in the chat, all of it with what the game itself has. notices.py understands the words,
posting.py hangs them into an area, scripts/au_show.nss shows them in the game, and each stays a row of variables that anybody can read and change in the toolset"""
import demands
import noticed
import notices
import posting
import scenes
import written
from module_check import CHAINS, load_gff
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
    if where["area"] and any(one.kind == "text" for piece in pieces if noticed.hears(piece) for one in demands.apart(piece)[0]):  # the title of a cutscene is part of that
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
    try:
        ground = posting.on_site(bench, work, area, code, title, what)
    except LookupError as err:
        return f"NOT DONE, nothing was changed. {err.args[0]}"
    told = posting.posted(ground.site, ground.words)
    ground.keeps(posting.script_files() if posting.holders(ground.site.are, ground.site.git) else {})
    return "\n".join(told + work.brought(ground.plan, code) + ground.rooms)


demands.WHOLE += [noticed.hears, written.hears]
demands.CHECKS += [written.checks, noticed.checks]
scenes.SHOWS.append(posting.appear)
CHAINS.append({posting.SCRIPT: posting.KEEPS})
