"""How often does a tool go the slow ways? A hak that is written, a module that is closed and opened anew, an import and a save cost seconds each in the toolset, whatever else the tool does. So they are
counted, on paper, in the usual way (shown first, made after a yes) and in fast mode. A count is the same on every computer, however busy it is.

    runtime\\python.exe aurora_mcp\\trips.py            counts all of it and tells what is another number now
    runtime\\python.exe aurora_mcp\\trips.py write      writes the table into docs/SPEED.md
    runtime\\python.exe aurora_mcp\\trips.py NAME ...    only these, such as levels/grade

What is called are the calls of the kept results (kept.py) that need no installed game, so a new library is in the table as soon as it has one. Engine: it knows no library."""
import contextlib
import functools
import sys
import time
from collections import Counter
from pathlib import Path
from typing import NamedTuple

HOME = Path(__file__).resolve().parent
PAGE = HOME.parent / "docs" / "SPEED.md"
BEGINS, ENDS = "<!-- made by trips.py -->", "<!-- until here -->"
# what is counted: (its name, what the table calls it). The first four take seconds in the toolset, the others take the computer's time
WAYS = (("hak", "haks written"), ("opened", "module opened anew"), ("import", "imports"), ("save", "saves"), ("drawn", "pictures drawn"), ("shown", "pictures in answers"), ("table", "tables read"), ("file", "files taken apart"))
SLOW = ("hak", "opened", "import", "save")


class Went(NamedTuple):
    tool: str        # what was called
    counts: Counter  # {one of WAYS: how often}
    seconds: float
    refused: str     # what it said, if it wasn't done


@contextlib.contextmanager
def counted():
    """Inside a module on paper -> the Counter that goes on counting. The module on paper puts everything back that was put in the place of a function"""
    import aurora_mcp
    import easel
    import glb
    import hakbox
    import jobs
    import module_check
    import paper
    import tilesense
    counts, before = Counter(), []

    def heard(way, fn):
        @functools.wraps(fn)
        def counting(*given, **more):
            counts[way] += 1
            return fn(*given, **more)
        return counting
    for way, home, names in (("hak", hakbox, ("write",)), ("table", hakbox, ("read_table",)), ("file", module_check, ("load_gff",)), ("drawn", easel, ("painted",)), ("drawn", glb, ("draw",)),
                             ("drawn", tilesense, ("draw",)), ("shown", aurora_mcp, ("picture",))):
        for name in names:
            fn = getattr(home, name)
            paper.everywhere(fn, heard(way, fn))
    for way, kind, name in (("opened", paper.Module, "open"), ("import", paper.Work, "by_import"), ("save", jobs.Jobs, "saved")):
        before.append((kind, name, vars(kind)[name]))
        setattr(kind, name, heard(way, vars(kind)[name]))
    try:
        yield counts
    finally:
        for kind, name, fn in before:
            setattr(kind, name, fn)


def played(world, calls, fast=False):
    """Each of these calls [(tool, {value})] in a module on paper -> [Went]. The usual way ends with the user's yes, if anything waits for one"""
    import paper
    from mcp.server.mcpserver.exceptions import ToolError
    out = []
    with paper.opened(world, looks_first=not fast) as module, counted() as counts:
        if fast:
            module.call("fast_mode", on=True)
        for tool, values in calls:
            for name, do in ((tool, functools.partial(module.call, tool, **values)), *((("make_it", module.yes),) if not fast and tool == calls[-1][0] and values is calls[-1][1] else ())):
                counts.clear()
                began, refused = time.perf_counter(), ""
                try:
                    if not do():
                        continue
                except ToolError as err:
                    refused = " ".join(str(err).split())[:160]
                out.append(Went(name, Counter(counts), time.perf_counter() - began, refused))
    return out


def together(went):
    """All calls of one case in one sum"""
    return sum((one.counts for one in went), Counter())


def cases(names=()):
    import kept
    return [case for case in kept.cases(names) if case.world != kept.INSTALLED]


def measured(names=(), say=lambda *_: None):
    """{case: ([Went] the usual way, [Went] in fast mode)}"""
    import kept
    out = {}
    for case in cases(names):
        calls = [kept.meant(call) for call in case.calls]
        out[case.name] = tuple(played(kept.world_of(case.name.split("/")[0], case.world), calls, fast) for fast in (False, True))
        say(f"{case.name}: " + ", in fast mode ".join(f"{sum(one.seconds for one in went):.1f} s {in_short(together(went))}" for went in out[case.name]))
    return out


def in_short(counts):
    return " ".join(f"{way} {counts[way]}" for way, _ in WAYS if counts[way]) or "nothing"


def rows(all_of_it):
    """The table: one line for each case, the usual way / fast mode in each column"""
    head = ["What was called", "Tools", *(says for _, says in WAYS)]
    lines = [f"| {' | '.join(head)} |", f"|{'---|' * len(head)}"]
    for name, (usual, fast) in all_of_it.items():
        a, b = together(usual), together(fast)
        tools = ", ".join(f"{tool} x {many}" if many > 1 else tool for tool, many in Counter(one.tool for one in fast).items())
        lines.append(f"| {name} | {tools} | {' | '.join('' if not a[way] and not b[way] else f'{a[way]} / {b[way]}' for way, _ in WAYS)} |")
    return lines


def by_tool(all_of_it, mine):
    """The second table: what one call of each tool of a library costs in fast mode at most. mine: {tool: its library}"""
    most = {}
    for name, (_, fast) in all_of_it.items():
        for one in fast:
            weigh = lambda went: ([sum(went.counts[way] for way in SLOW)] + [went.counts[way] for way, _ in WAYS])
            if one.tool in mine and not one.refused and (one.tool not in most or weigh(one) > weigh(most[one.tool][1])):
                most[one.tool] = name, one
    head = ["Tool", "Library", *(says for _, says in WAYS), "Seen in"]
    out = [f"| {' | '.join(head)} |", f"|{'---|' * len(head)}"]
    for tool, library in sorted(mine.items(), key=lambda pair: pair[::-1]):
        name, one = most.get(tool, ("", None))
        out.append(f"| {tool} | {library} | {' | '.join(str(one.counts[way] or '') if one else '' for way, _ in WAYS)} | {name or 'not measured yet: it needs a kept result with a made-up game'} |")
    return out


def on_page():
    """The first table of docs/SPEED.md: {case: {one of WAYS: "1 / 2"}}"""
    names = [way for way, _ in WAYS]
    lines = PAGE.read_text("utf-8").partition(BEGINS)[2].partition(ENDS)[0].strip().split("\n\n")[0].split("\n")[2:]
    return {cells[0]: dict(zip(names, cells[2:])) for line in lines for cells in [[cell.strip() for cell in line.split("|")[1:-1]]]}


def others(found, page):
    """What goes the slow ways more or less often than the page says -> [lines]. Only these are compared: how many files are read changes with every second commit, and nobody feels it. page: on_page()"""
    now = {name: dict(zip((way for way, _ in WAYS), (cell.strip() for cell in line.split("|")[3:-1]))) for name, line in zip(found, rows(found)[2:])}
    said = [f"{name} isn't on the page yet" for name in found if name not in page]
    return said + [f"{name}: {says} {now[name][way] or 'none'}, the page has {page[name][way] or 'none'}" for name in found if name in page for way, says in WAYS if way in SLOW and now[name][way] != page[name][way]]


def main(given):
    import shelf
    if not shelf.SHELF:
        import aurora_mcp  # noqa: F401  (it opens the shelf)
    write, names = given[:1] == ["write"], [name for name in given if name != "write"]
    found = measured(names, print)
    lines = [*rows(found), "", *by_tool(found, {one.do.__name__: name for name, library in shelf.SHELF.items() for one in library.tools})]
    print("\n".join([*lines, "", *(others(found, on_page()) or ["The page says the same."])]))
    if write and not names:  # a few of them are no table
        text = PAGE.read_text("utf-8")
        PAGE.write_text(f"{text.partition(BEGINS)[0]}{BEGINS}\n" + "\n".join(lines) + f"\n{ENDS}{text.partition(ENDS)[2]}", "utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.path[:0] = [str(HOME)]
    sys.exit(main(sys.argv[1:]))
