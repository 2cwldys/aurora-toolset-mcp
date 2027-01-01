"""How far do the tools come with a hard wish when no model is in between? Every call is the one that the count of the wish names for what is still missing (`demands.py`), played on paper with the files of the
real game, and then the module is counted by hand like all others. What fails here fails for each model, and it costs five minutes and no graphics card.

    runtime\\python.exe local_agent\\alone.py wedding           what was called, what is missing
    runtime\\python.exe local_agent\\alone.py wedding harvest    several, a line for each
    runtime\\python.exe local_agent\\alone.py "a crypt with three ghouls"     your own words: nobody counts them by hand, so you see only what the libraries hear and find
    runtime\\python.exe local_agent\\alone.py wedding --keep wedding.mod     and the module stays there, with its haks"""
import argparse
import ast
import re
import sys
import time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "local_agent"), str(ROOT / "aurora_mcp")]
import paper
import aurora_mcp
import demands
import fresh  # noqa: F401  ten hard wishes come with it
import hardones
import saved
import unheard  # noqa: F401  ten that nobody mends for
import untold  # noqa: F401  and ten more, written by somebody who had seen no result
import unseen  # noqa: F401  and ten more

ROUNDS = 72  # so often it is asked what is missing
AGAIN = 3  # so often the same call is sent: people who are asked for anew only change their places
TROUBLE = re.compile(r"\bERR\b|Not understood|Not used|LEFT OVER|NOT DONE")
OPEN_AIR = re.compile(r"town|army|pass\b|market|oasis|harbor|camp|village")


def calls(text):
    """The calls that stand in a hint -> [(tool, {argument: value})]"""
    out = []
    for hit in re.finditer(r"\b([a-z_]+)\(", text):
        for end in (n for n, sign in enumerate(text) if sign == ")" and n > hit.end()):
            try:
                tree = ast.parse(text[hit.start():end + 1], mode="eval").body
            except SyntaxError:  # a bracket within quotes
                continue
            if isinstance(tree, ast.Call) and tree.keywords and not tree.args and all(one.arg for one in tree.keywords):  # "place(area, things)" only names a tool
                try:
                    out.append((tree.func.id, {one.arg: ast.literal_eval(one.value) for one in tree.keywords}))
                except ValueError:
                    pass
                break
    return out


def begins(wish, heard):
    """The first call: as the tools say it themselves, else a new area by the name of the first place"""
    some = demands.in_order(heard)
    if made := next((its for one in some if one.kind in ("area", "room") and (its := [call for call in calls(demands.way(one)) if call[0] == "new_area"])), None):
        return made
    said = lambda *kinds: list(dict.fromkeys(one.words for one in some if one.kind in kinds))
    title, rooms, mood = (said("area") or said("room") or ["field"])[0], ", ".join(said("room")), ", ".join(said("mood"))
    given = {} if OPEN_AIR.search(title + wish[:60]) else {"rooms": f"{title}: {rooms}" if rooms else title}
    return [("new_area", {"name": re.sub(r"^(?:an?|the) ", "", title).title()[:30], **given, **({"mood": mood} if mood else {})})]


def together(made):
    """People of one place in one call, as a model is told to do it. made: [(demand, its place, (tool, arguments))] -> [(tool, arguments)]"""
    folk = [(place, given["who"]) for one, place, (tool, given) in made if tool == "make_person" and "name" not in given and one.kind == "person"]
    first = [("make_person", {"area": place, "who": "\n".join(who for where, who in folk if where == place)}) for place in dict.fromkeys(place for place, _ in folk)] if len(folk) > 1 else []
    rest = []
    for one, _, (tool, given) in made:
        if tool == "make_person" and one.kind == "person" and first:
            continue
        rest.append((tool, {"area": given["area"], "who": f"{one.about} {given['who']}"} if "name of" in str(given.get("name", "")) else given))
    every = first + rest
    return [call for n, call in enumerate(every) if call not in every[:n]]  # the bread and its stall are one call, as in ready.next_calls


def built(wish, look, note=lambda line: None):
    """The tools make a module of a wish. look: is given its path while its haks are still there -> (what that returned, [(tool, arguments, answer)], the count by our own checks)"""
    log, tries, vain = [], {}, []  # vain: what was refused, or accepted and changed nothing
    with paper.opened(None) as game, mock.patch.object(aurora_mcp, "told_along", lambda call: (wish, "local agent")):
        def do(tool, given, anew=False):
            """anew: what it needs was only just made"""
            if ((tool, given) in vain or [one[:2] for one in log].count((tool, given)) >= AGAIN) and not anew:  # the same words get the same answer
                note(f"-- not sent again: {tool}, just these words changed nothing before, or were sent {AGAIN} times")
                return False
            before, began = game.files(), time.time()
            try:
                answer = "\n".join(map(str, game.call(tool, **given)))
            except Exception as err:  # what a model would read, too
                answer = f"ERR {type(err).__name__} {err}"
            if answer.startswith("ERR") or game.files() == before:
                vain.append((tool, given))
            elif tool != "make_person":  # now there is a desk, and who was to sit at it finds it
                vain.clear()
            log.append((tool, given, answer))
            note(f"## {tool}({', '.join(f'{key}={str(value)[:150]!r}' for key, value in given.items())}) {time.time() - began:.1f} s")
            for line in filter(TROUBLE.search, answer.splitlines()):
                note(f"     {line[:300]}")
            return not answer.startswith("ERR")

        now = lambda: demands.checked(heard, game.files(), tuple(sorted(name[:-4] for name in game.files() if name.endswith(".are"))))
        heard = demands.heard(wish)
        for tool, given in begins(wish, heard):
            if not do(tool, given) and not game.areas() and len(given) > 1:  # nothing can be put into a place that isn't there: then a plain one of that name
                do(tool, {"name": given["name"]})
        area = next((one.place for one in heard if one.place and one.kind in ("area", "room")), "") or next(iter(game.areas()), "")
        for _ in range(ROUNDS):
            if not (todo := demands.next_ones(now(), tries, most=12)):
                break
            made = []
            for one in todo:
                key, place = (one.start, one.words), one.area or one.place or area
                its = calls(demands.way(one, tries.get(key, 0)).replace("AREA", place))
                tries[key] = tries.get(key, 0) + 1
                made += [(one, place, call) for call in its]
                if not its:
                    note(f"-- no call for {one.kind} {one.words!r}")
            fine = False
            for tool, given in together(made):
                fine = do(tool, given, fine and tool == "new_area")  # its house was put there just before
        return look(Path(game.module)), log, demands.told(now(), 40)


def taken(path):
    """The module at this path and the haks and texts made for it, while they are there -> {name of the file: bytes}, with "" for the module"""
    return {"": path.read_bytes()} | {one.name: one.read_bytes() for kind in ("hak", "tlk") for one in sorted((path.parent.parent / kind).glob(f"*.{kind}"))}


def keep(where, files, log):
    """The module, and beside it all that was called and answered. Its haks lie there, too: without them whoever wears a gown of ours has no body"""
    if where:
        for name, data in files.items():
            Path(where).with_name(name or Path(where).name).write_bytes(data)
        Path(where).with_suffix(".log").write_text("\n\n".join(f"## {tool} {values}\n{answer}" for tool, values, answer in log), "utf-8")


def main():
    said = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    said.add_argument("wishes", nargs="+", metavar="wish", help=f"{', '.join(sorted(hardones.HARD))}, or a wish of your own in quotes")
    said.add_argument("--keep", metavar="FILE", help="where the module of the last wish shall lie afterwards, and beside it its haks and all that was called and answered")
    given = said.parse_args()
    if unknown := [name for name in given.wishes if name not in hardones.HARD and " " not in name]:
        said.error(f"no wish is called {', '.join(unknown)}. There are: {', '.join(sorted(hardones.HARD))}")
    for name in given.wishes:
        if name not in hardones.HARD:
            files, log, ours = built(name, taken, print)
            print(f"{ours}\n{sum(answer.startswith('ERR') for *_, answer in log)} of {len(log)} calls refused")
            keep(given.keep, files, log)
            continue
        quiet = name in hardones.APART or len(given.wishes) > 1  # of those apart only the count may be told: whoever knew what is missing would mend just that
        note = (lambda line: None) if quiet else print
        (right, files), log, ours = built(hardones.HARD[name][0], lambda path: (hardones.found(name, saved.Built(path), note=note), taken(path)), note)
        note(ours)
        missing = ", ".join(words for words, fine in right if not fine)
        print(f"{name}: {hardones.counted(right)}, {sum(answer.startswith('ERR') for *_, answer in log)} of {len(log)} calls refused" + (f". Missing: {missing}" if missing and name not in hardones.APART else ""), flush=True)
        if name not in hardones.APART:
            keep(given.keep, files, log)


if __name__ == "__main__":
    main()
