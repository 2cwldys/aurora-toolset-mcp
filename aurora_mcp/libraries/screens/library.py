"""The game's own windows in a look of one's own: what this library brings along. gamewindows.py knows them by plain names, flatview.py draws them, reskin.py gives their pictures another look, newlook.py brings
it into the module and takes it back"""
import re

import gamewindows
import hakbox
import newlook
import shelf
from shelf import Library, bench

EVERY = "all windows"
SCREENS = r"(?:(?:the\s+)?game'?s?\s+(?:own\s+)?(?:windows?|screens?|menus?|buttons?|interface|pictures\s+of\s+its\s+windows)|user\s+interface|\bui\b|\bhud\b|main\s+menu|title\s+screen|mouse\s+(?:cursor|pointer)s?|" \
          r"(?:inventory|shop|journal|character\s+sheet|options?|death|dialog|dialogue)\s+(?:window|screen|menu|panel)s?|skin\s+(?:for|of)\s+the\s+(?:ui|interface|windows?))"

here = Library(__file__, "1.0", "the game's own windows, buttons and pointers in a look of one's own",
               words=rf"\b{SCREENS}\b", parts=[["the look of the game's windows", rf"\b{SCREENS}\b", "game_screens(which windows, how they shall look)"]],
               tries=[("give the inventory and the shop of the game dark oak with silver edges and pale gold letters", {
                   "both have the look": lambda old, new: {"the inventory", "the shop"} <= {title for hak in new.haks for title in newlook.noted(hak)}})])


def only_looks(given):
    return not (given.get("look") or given.get("picture"))


@here.tool(whole=True, looks=only_looks, sees=lambda **given: seen(**given), doing="Gives the game's windows a new look")
def game_screens(what: str = EVERY, look: str = "", picture: str = "", hak: str = "my_things"):
    """The game's own windows in a new look: "black marble with gold edges and gold letters". what: "the inventory, the shop". See guide.

    look: a ground, edges, light and letters, each with its color; "the game's own" takes it back. Without look and picture it shows the windows and names their pictures.
    picture: a file of the user's in place of one of the game's pictures, which is named in what: "dth_deathopts", or "the main menu" for what lies behind it."""
    if only_looks({"look": look, "picture": picture}):
        return told(what, hak)
    plan = newlook.planned(what, look, picture, hak)
    said = [*done(plan, hak)]
    pictures = newlook.shown_of(plan)
    return ["\n".join(said), *([bench.picture(gamewindows.beside(pictures).convert("RGB"))] if pictures else [])]


def done(plan, hak):
    """Brings it into the module -> what to say"""
    names = titles(plan)
    if not plan.look:
        yield f"{names}: the game's own look again."
    elif plan.files:
        yield f"{names}: {plan.look}."
    if plan.files:
        yield bench.brought_in(hak, plan.files, meanwhile=(lambda module: hakbox.rid_of(hak, plan.gone, bench.data / "backups")) if plan.gone else None)
        hakbox.rid_of(hak, plan.gone, bench.data / "backups")  # if no module is open, nobody has done it meanwhile
        yield "Players see it when they come into the module."
    if plan.loose_rows is not None:
        yield newlook.loose_ones(plan)
    yield from plan.said


def titles(plan):
    if len(plan.windows) > 6 and len(plan.windows) == len(gamewindows.found("")) and not plan.singles:
        return "All windows of the game"
    names = [*(one.title for one in plan.windows), *plan.singles]
    return ", ".join(names[:6]) + (f" and {len(names) - 6} more" if len(names) > 6 else "")


def seen(what=EVERY, look="", picture="", hak="my_things"):
    """shelf.Tool.sees: the windows themselves, as they look then"""
    plan = newlook.planned(what, look, picture, hak)
    on, said, back = bench.stage_for(), [*plan.said], not plan.look
    title = f"The game's windows: {plan.look or 'as the game has them'}"
    pictures = newlook.shown_of(plan)
    parts = [{"by": name, "picture": on.flat(newlook.in_a_room(one))} for name, one in pictures]
    if len(plan.windows) > len(pictures):
        said.append(f"{len(plan.windows)} windows change. These are {len(pictures)} of them.")
    if plan.loose_rows is not None:
        said.append("What comes before a module is loaded can't come with a hak. Its files go into a folder of their own, and I say where players put them.")
    said.append("What the game itself writes into its windows, such as names and lists, may keep its own color." if plan.letters else "The game's own windows again." if back else "The letters stay white.")
    return on.written("game_screens", {"title": title, "said": " ".join(look.split()), "read": parts, "state": "preview", "number": bench.next_preview()}), title, said


def told(what, hak):
    """Which windows there are, what they are made of, and the look each has"""
    windows, singles = newlook.meant(what)
    had, haks = newlook.noted_loose() | newlook.noted(hak), bench.module_haks()
    lines = [f"{name}: {size_of(name)}, in {', '.join(one.title for one in gamewindows.windows() if name in gamewindows.pictures(one))}{f', {had[name]}' if name in had else ''}" for name in singles]
    if singles and not windows:
        return ["\n".join(lines), bench.picture(gamewindows.sheet(singles, haks).convert("RGB"))]
    lines += [f"{one.title}{f' (also: ' + ', '.join(one.words) + ')' if one.words and len(windows) < 4 else ''}: {several(len(gamewindows.pictures(one)))}{f', {had[one.title]}' if one.title in had else ''}" for one in windows]
    if len(windows) < 4:
        lines += [f"Pictures of {one.title}: " + ", ".join(f"{name} {size_of(name)}" for name in gamewindows.pictures(one)) for one in windows]
    few = sorted(windows, key=lambda one: newlook.FIRST.index(one.title) if one.title in newlook.FIRST else len(newlook.FIRST))[:newlook.SHOWN]
    whole = gamewindows.beside([(one.title, gamewindows.view(one, haks, most=gamewindows.MANY if len(few) == 1 else 1)) for one in few])
    if gamewindows.WHOLE.match(what.lower().strip()):
        lines.append(f"Only if you name them: {', '.join(one.title for one in gamewindows.windows() if one.when == gamewindows.NAMED)}.")
        lines.append(f"Before a module is loaded: {', '.join(one.title for one in gamewindows.windows() if one.when == gamewindows.BEFORE)}. No hak changes those.")
    return ["\n".join(lines), bench.picture(whole.convert("RGB"))]


def several(many):
    return f"{many} picture{'s' * (many != 1)}"


def size_of(name):
    page = newlook.flatview.page_of(name)
    return f"{page.width}x{page.height}" if page else ""
