"""How often does a tool go the slow ways? A hak that is written, a module that is closed and opened anew, an import and a save cost seconds each in the toolset, whatever else the tool does. So they are
counted, on paper, in the usual way (shown first, made after a yes) and in fast mode. A count is the same on every computer, however busy it is.

    runtime\\python.exe aurora_mcp\\trips.py            counts all of it and tells what is another number now
    runtime\\python.exe aurora_mcp\\trips.py write      writes the table into docs/SPEED.md
    runtime\\python.exe aurora_mcp\\trips.py NAME ...    only these, such as levels/grade

What is called are the calls of the kept results (kept.py) that need no installed game, so a new library is in the table as soon as it has one. Engine: it knows no library."""
import contextlib
import functools
import itertools
import re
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
FAULT = re.compile(r"\b(?:Type|Attribute|Name|Key|Index|Assertion|UnboundLocal|ZeroDivision|Recursion)Error\b")  # a call that broke says that, and one that was refused says why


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


USUAL, FAST, AT_ONCE = HOW = ("the usual way", "in fast mode", "in fast mode, all in one do_steps")


def in_one_go(calls):
    """The same calls in as few do_steps as they fit into"""
    import aurora_mcp
    out = []
    for alone, some in itertools.groupby(calls, lambda call: aurora_mcp.by_itself(call[0])):
        some = [*some]
        out += some if alone or len(some) == 1 else [("do_steps", {"steps": [{"tool": tool, **values} for tool, values in some]})]
    return out


def played(world, calls, how=USUAL):
    """Each of these calls [(tool, {value})] in a module on paper -> [Went]. The usual way ends with the user's yes, if anything waits for one"""
    import paper
    from mcp.server.mcpserver.exceptions import ToolError
    out, fast = [], how != USUAL
    calls = in_one_go(calls) if how == AT_ONCE else calls
    with paper.opened(world, looks_first=not fast) as module, counted() as counts:
        if fast:
            module.call("fast_mode", on=True)
        for tool, values in calls:
            for name, do in ((tool, functools.partial(module.call, tool, **values)), *((("make_it", module.yes),) if not fast and tool == calls[-1][0] and values is calls[-1][1] else ())):
                counts.clear()
                began, refused = time.perf_counter(), ""
                try:
                    if not (said := do()):
                        continue
                    refused = next((line for line in str(said[0]).splitlines() if tool == "do_steps" and line.startswith("STOPPED")), "")[:300]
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
    """{case: one [Went] for each of HOW}"""
    import kept
    out = {}
    for case in cases(names):
        calls = [kept.meant(call) for call in case.calls]
        out[case.name] = tuple(played(kept.world_of(case.name.split("/")[0], case.world), calls, how) for how in HOW)
        say(f"{case.name}: " + "; ".join(f"{how} {sum(one.seconds for one in went):.1f} s {in_short(together(went))}" + "".join(f" REFUSED {one.refused}" for one in went if one.refused) for how, went in zip(HOW, out[case.name])))
    return out


def broken(all_of_it):
    """Calls that broke, and weren't refused with words: they made few trips because they did nothing, and no page may take those for their price -> [lines]"""
    return [f"{name}: {one.tool} broke: {one.refused}" for name, went in all_of_it.items() for some in went for one in some if FAULT.search(one.refused)]


def in_short(counts):
    return " ".join(f"{way} {counts[way]}" for way, _ in WAYS if counts[way]) or "nothing"


def rows(all_of_it):
    """The table: one line for each case, and in each column one number for each of HOW"""
    head = ["What was called", "Tools", *(says for _, says in WAYS)]
    lines = [f"| {' | '.join(head)} |", f"|{'---|' * len(head)}"]
    for name, went in all_of_it.items():
        sums, fast = [together(one) for one in went], went[1]
        tools = ", ".join(f"{tool} x {many}" if many > 1 else tool for tool, many in Counter(one.tool for one in fast).items())
        lines.append(f"| {name} | {tools} | {' | '.join(' / '.join(str(one[way]) for one in sums) if any(one[way] for one in sums) else '' for way, _ in WAYS)} |")
    return lines


def by_tool(all_of_it, mine):
    """The second table: what one call of each tool of a library costs in fast mode at most. mine: {tool: its library}"""
    most = {}
    for name, (_, fast, *_) in all_of_it.items():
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
    """The first table of docs/SPEED.md: {case: {one of WAYS: "1 / 2 / 1"}}"""
    names = [way for way, _ in WAYS]
    lines = PAGE.read_text("utf-8").partition(BEGINS)[2].partition(ENDS)[0].strip().split("\n\n")[0].split("\n")[2:]
    return {cells[0]: dict(zip(names, cells[2:])) for line in lines for cells in [[cell.strip() for cell in line.split("|")[1:-1]]]}


def others(found, page):
    """What goes the slow ways more or less often than the page says -> [lines]. Only these are compared: how many files are read changes with every second commit, and nobody feels it. page: on_page()"""
    now = {name: dict(zip((way for way, _ in WAYS), (cell.strip() for cell in line.split("|")[3:-1]))) for name, line in zip(found, rows(found)[2:])}
    said = [f"{name} isn't on the page yet" for name in found if name not in page]
    return said + [f"{name}: {says} {now[name][way] or 'none'}, the page has {page[name][way] or 'none'}" for name in found if name in page for way, says in WAYS if way in SLOW and now[name][way] != page[name][way]]


def too_many(library, page=None):
    """For the test of a library: what it costs more in fast mode, with all of a wish in one do_steps, than docs/SPEED.md says or than the usual way -> [lines]. Of its wishes only the two that go the
    slow ways most often are counted anew, for this is done in each run of the tests. page: on_page()"""
    page, out, weigh = page or on_page(), [], {}
    number = lambda cell, n: int(cell.split(" / ")[n]) if cell else 0
    for name, its in page.items():
        if name.split("/")[0] == library:
            more = [f"{name}: {says} {number(its[way], 2)} in one do_steps, and only {number(its[way], 0)} in the usual way" for way, says in WAYS if way in SLOW and number(its[way], 2) > number(its[way], 0)]
            weigh[name] = sum(number(its[way], 2) for way in SLOW)  # all of them together: one import more is none too many if the module is opened once less for it
            out += [] if weigh[name] <= sum(number(its[way], 0) for way in SLOW) or more and answers(calls_of(name)) else more
    for name in sorted(weigh, key=weigh.get, reverse=True)[:2]:
        went = of_case(name, AT_ONCE)
        now = together(went)
        out += [*broken({name: (went,)}), *[f"{name}: {says} {now[way]} in one do_steps, the page says {number(page[name][way], 2)}. Find out why, or if it has to be: trips.py write" for way, says in WAYS if way in SLOW and now[way] > number(page[name][way], 2)]]
    return out


def answers(calls):
    """How many of these calls take the place of an earlier one, such as the user's answer to what that one asked. The usual way makes only the last of them, and fast mode each: nobody answers before they were asked"""
    import aurora_mcp
    of = [(tool, own.instead(values) if callable(own.instead) else values.get("area") or "the one in front") for tool, values in calls if (own := aurora_mcp.library_tool(tool)) and own.instead]
    of = [str(one) for one in of if one[1]]
    return len(of) - len({*of})


def calls_of(name):
    import kept
    return [kept.meant(call) for case in cases() if case.name == name for call in case.calls]


def of_case(name, how):
    import kept
    case = next(iter(cases([name])))
    return played(kept.world_of(name.split("/")[0], case.world), calls_of(name), how)


def main(given):
    import shelf
    if not shelf.SHELF:
        import aurora_mcp  # noqa: F401  (it opens the shelf)
    write, names = given[:1] == ["write"], [name for name in given if name != "write"]
    found = measured(names, print)
    lines = [*rows(found), "", *by_tool(found, {one.do.__name__: name for name, library in shelf.SHELF.items() for one in library.tools})]
    print("\n".join([*lines, "", *(others(found, on_page()) or ["The page says the same."])]))
    if faults := broken(found):
        print("\n".join(["", *faults, "Nothing was written: mend that first." if write else ""]))
        return 1
    if write and not names:  # a few of them are no table
        text = PAGE.read_text("utf-8")
        PAGE.write_text(f"{text.partition(BEGINS)[0]}{BEGINS}\n" + "\n".join(lines) + f"\n{ENDS}{text.partition(ENDS)[2]}", "utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.path[:0] = [str(HOME)]
    sys.exit(main(sys.argv[1:]))
