"""Patrols, posts and notes on the map. patrols.py reads who walks where as the game itself finds it, and what is wrong with it; mapnotes.py makes the notes that a player sees on the map, and noted.py finds them in a longer sentence.
This library has no tool: review_area tells what is wrong, preview("Old Crypt > patrols") draws the ways, make_thing makes the notes"""
import re

import demands
import mapnotes
import noted
import parcel
import patrols
import plans
import scenes
import shelf
import switcher
import tilesense
import ways
from module_check import load_gff
from shelf import Library, Maker


def walking(built):
    """Those in the areas of a saved module who walk from one station to another"""
    return [one for name, data in built.files.items() if name.endswith(".git") for one in patrols.rounds_of(name[:-4], data) if one.who and len(one.stations) > 1]


def on_the_map(built):
    """[(what it says, whether players see it from the start)] of all notes on the maps of a saved module"""
    return [note[:2] for name, data in built.files.items() if name.endswith(".git") for note in mapnotes.notes_in(data)]


here = Library(__file__, "1.0", "who walks where, why a guard stands still, and notes on the map of an area",
               words=r"\b(?:patrols?|patrolling|waypoints?|way points?|guard posts?|walks? (?:back and forth|its rounds?|the rounds?)|rounds of|map ?(?:notes?|pins?|markers?)|notes? on the map)\b",
               parts=[["who walks where", r"\b(?:patrols?|patrolling|waypoints?|way points?|walk(?:s|ing)? the rounds?|(?:doesn't|does not|won't|don't|never|stopped) (?:walk|patrol|move)\w*)\b", 'preview(area="AREA > patrols"), and review_area(area, the user\'s words)'],
                      ["a note on the map", mapnotes.SAYS.pattern, mapnotes.EXAMPLE]],
               tries=[("a crypt with three chambers, and a skeleton guard who patrols from the first chamber to the last one", {
                   "somebody walks through it": lambda old, new: bool(walking(new)),
                   "a skeleton": lambda old, new: bool(new.who(".*skeleton"))}),
                      ("a note on the map in the first chamber that says \"The Old Guard\", and one in the last chamber that says \"The Vault\" and is hidden at first", {
                          "the first note": lambda old, new: ("The Old Guard", True) in on_the_map(new),
                          "the hidden one": lambda old, new: ("The Vault", False) in on_the_map(new),
                          "the guard still walks": lambda old, new: bool(walking(new))})])

SEEN = re.compile(r"(?:the |all )?(?:patrols?|routes?|rounds?|walks?|posts?|guard posts?|(?:patrols? )?ways|who walks where)", re.I)
MAP = re.compile(r"(?:the |all )?(?:map(?: notes?| pins?| markers?)?|notes?(?: on the map)?|pins?)", re.I)
KNOWN = {}  # {what an area's things look like: how many walk there, in words, or ""}, for the page asks for its list after each step


def lines(seen, files, haks, area):
    """scenes.LINES: "patrols" and "map notes" of an area"""
    if SEEN.fullmatch(seen):
        walkers = patrols.Walkers(files, haks)
        those = walkers.rounds(area)
        maybe = [f"Maybe: {what}" for weight, what in patrols.faults(walkers, area) if weight < patrols.ASKS]  # the graver ones are told anyway
        return [patrols.drawn(walkers, one) for one in those], [*filter(None, (patrols.told(one, walkers) for one in those)), *maybe] or [f"Nobody in {area} has a patrol or a post."]
    if MAP.fullmatch(seen):
        notes = mapnotes.notes_in(files[f"{area}.git"])
        stops = [[x, y, z, said + ("" if shown else " (hidden at first)")] for said, shown, _, x, y, z in notes]
        return [{"who": "Map notes", "said": f"{len(notes)}", "night": False, "stops": stops, "ways": [], "gaps": [], "lost": []}] * bool(notes), [*map(mapnotes.in_words, notes)] or [f"{area} has no map note yet."]
    return None


def remarks(files, haks, area, wish):
    """tilesense.REMARKS: what is wrong with those who walk here, and an answer if the user's words are about them, or about notes on the map"""
    git, walkers, out = files.get(f"{area}.git") or b"", patrols.Walkers(files, haks), []
    if walk := patrols.ASKED.search(wish):
        out += [(patrols.TOLD, what) for what in patrols.asked(walkers, area, wish, [entry for _, entry in demands.meant(wish, files, (area,)) if "ClassList" in entry])]
    if walk or patrols.SPEAKS.search(git):
        out += patrols.faults(walkers, area)
    if mapnotes.SAYS.search(wish):
        out += [(patrols.TOLD, what) for what in mapnotes.exits(walkers, area)]
    return out


def rows(files, haks, find):
    """switcher.Kind.rows: the areas where somebody has a patrol or a post"""
    walkers, out = patrols.Walkers(files, haks, grounds=False), []
    for area in walkers.areas():
        if (mark := switcher.digest(files[f"{area}.git"])) not in KNOWN:
            those = [one for one in walkers.rounds(area) if one.stations] if patrols.SPEAKS.search(files[f"{area}.git"]) else []
            posts = sum(one.one_spot for one in those)
            KNOWN[mark] = ", ".join(switcher.counted(many, word) for many, word in ((len(those) - posts, "patrol"), (posts, "post")) if many)
        if KNOWN[mark] and f"{area}.are" in files:
            out.append(switcher.Row(area, parcel.title(files[f"{area}.are"]) or area, KNOWN[mark], mark))
    return out


def drawn(on, code, title, **more):
    """switcher.Kind.drawn: the area from above, with the ways of all who walk there"""
    plan = plans.Plan(on.own, on.haks)
    found, (are, git) = plan.tileset(code), (load_gff(on.own[f"{code}.{ending}"])[0] for ending in ("are", "git"))
    return on.area(code, f"{title}: who walks where", are, git, found, person=on.person(), **scenes.lined(lines("patrols", on.own, on.haks, code)[0], are), **more)


shelf.MAKERS.append(Maker(mapnotes.claims, mapnotes.made, lines=noted.lines))
demands.WHOLE.append(noted.hears)
demands.CHECKS.append(noted.checks)
demands.MEANT.append(noted.meant_by)
shelf.LOOSE.append(patrols.loose)
scenes.LINES.append(lines)
ways.WALKERS.append(patrols.strolls)
tilesense.REMARKS.append(remarks)
switcher.SHOWS.append(switcher.Kind("patrol", "Patrols", "Nobody walks anywhere yet. Ask for it: \"a guard who patrols from the gate to the well\".", rows, drawn))
