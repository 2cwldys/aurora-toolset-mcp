"""Cutscenes: the camera goes where the user says, people speak and act, the screen fades, and [Esc] ends it. directing.py understands the words, filming.py puts the scene into the area, scripts/au_scene.nss plays it in the
game and previewer/page/reel.js on the page. Each scene stays a row of variables that anybody can read and change in the toolset"""
import re

import demands
import directing
import filming
import filmtype
import posting
import scenes
import scenewish
from module_check import CHAINS, in_front, load_gff, packed, taken_out
from shelf import Library, bench


HAK = "my_things"  # there the letters for titles and lines lie, see filmtype.py


def there(built):
    """[(its head, its moments)] of all scenes of a saved module"""
    return [one for name, data in built.files.items() if name.endswith(".git") for one in filming.scenes_of(load_gff(data)[0]).values()]


def does(built, *kinds):
    return any({*kinds} <= {row["do"] for row in rows} for _, rows in there(built))


here = Library(__file__, "1.0", "cutscenes: the camera moves, people speak and act, from a sentence",
               words=r"\b(?:cut-?\s?scenes?|cinematics?|(?:intro|opening|closing|final)\s+scene|(?:the\s+)?camera\s+(?:shows|looks|flies|circles|zooms|moves|pans|follows|rises|goes|glides))\b",
               parts=[["a cutscene", r"\b(?:cut-?\s?scenes?|cinematics?|intro\s+scene|the\s+camera)\b", "make_cutscene(area, the user's words about it: what happens one after the other)"]],
               needs=("messages", "encounters"),
               tries=[("a crypt with an altar and a priest. When they enter for the first time, a cutscene: the screen fades in, the camera circles the altar, then it looks at the priest, who says \"You are too late.\"", {
                   "one scene": lambda old, new: len(there(new)) == 1,
                   "the priest speaks": lambda old, new: does(new, "shot", "says"),
                   "on entering": lambda old, new: any(head.get("when") == "enter" for head, _ in there(new))})])


def told_there(pieces, where):
    """Words about a cutscene among those for a new place or for what stands there"""
    if where["area"] and any(scenewish.hears(piece) for piece in pieces):
        return {"area": where["area"], "what": ". ".join(piece.strip(" .") for piece in pieces)}


@here.tool(whole=True, takes=told_there, adds=True, doing="Puts a cutscene into {area}", looks=lambda given: bool(posting.ASKS.search(given.get("what") or "")))
def make_cutscene(area: str, what: str) -> str:
    """A cutscene in the user's words: what starts it, then what happens. "when they enter for the first time: the camera circles the altar, looks at the priest, who says 'Too late.', he walks to the door, fade to black"."""
    work = bench.jobs()
    code = work.area(area)
    title = work.shown_name(code) or code
    if posting.ASKS.search(what) and not posting.notices.held(what):
        files = work.drv.check.files()
        return "\n".join(filming.listed(load_gff(files[f"{code}.are"])[0], load_gff(files[f"{code}.git"])[0], title))
    try:
        ground = posting.on_site(bench, work, area, code, title, what)
    except LookupError as err:
        return f"NOT DONE, nothing was changed. {err.args[0]}"
    site, gone = ground.site, posting.GONE.match(ground.words)
    script, brought = directing.read(ground.words), []
    if not gone and not script.plain and not filmtype.known(tuple(bench.module_haks())):
        filming.put(site, script, ground.words)  # what can't be done is said before a hak is touched
        brought = [bench.brought_in(HAK, filmtype.files())]
        work = bench.jobs()
        ground = posting.on_site(bench, work, area, code, title, what)
        site = ground.site
    told = filming.removed(site, gone["what"]) if gone else filming.put(site, script, ground.words)
    files = ground.plan.drv.check.files()
    info, kind = load_gff(files["module.ifo"])
    left = bool(filming.scenes_of(site.git)) or any(filming.scenes_of(load_gff(data)[0]) for name, data in files.items() if name.endswith(".git") and name != f"{code}.git")
    (in_front if left else taken_out)(info, filming.SKIP, filming.SCRIPT)
    ground.keeps({"module.ifo": packed(info, kind)} | (filming.script_files() | posting.script_files() if left else {}))
    return "\n".join(told + work.brought(ground.plan, code) + ground.rooms + brought)


demands.WHOLE.append(scenewish.hears)
demands.CHECKS.append(scenewish.checks)
scenes.REELS.append(filming.reels)
scenes.LETTERS.append(filmtype.read)
CHAINS.append({filming.SCRIPT: filming.KEEPS})
