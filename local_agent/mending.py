"""A local model mends a fault of this MCP. The program leads, step by step, and the model only ever writes one function anew:

1. the call that failed is played again on paper, in a copy of the project on a branch of its own (fix/NAME). If it works there, nothing is mended
2. it is written down in kept/mended.json: from then on test_mending.py plays it, and it is red
3. the model gets the message and the few functions that the error went through, never whole files, and gives back one of them
4. the program puts it in its place, and plays the call again. Then come the tests of every file that knows the changed one. Red: once more with the message, three times at most
5. green: the lines that changed are shown, and the commit is offered. Only after the user's yes `take` makes it, on that branch. Nothing is ever pushed, and the server that runs stays as it is
6. not mended: a report of all that was found out, for a larger model or for a person

    runtime\\python.exe local_agent\\mending.py try make_person "{'who': 'a smith named Borga'}"           what comes of the call, without mending anything
    runtime\\python.exe local_agent\\mending.py mend make_person "{'who': '...'}" --wanted "Made 'Borga'"     wanted: what has to stand in the answer
    runtime\\python.exe local_agent\\mending.py show NAME     |     take NAME     |     drop NAME

The words of the call go into the test, so they are shown before the commit. What guards the user is never offered to the model (see FENCED), and a function that suddenly deletes files, starts programs or
goes to the internet is refused before it ran once."""
import argparse
import ast
import asyncio
import contextlib
import difflib
import json
import re
import subprocess
import sys
import textwrap
import time
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SERVER = "aurora_mcp"
KEPT = "local_agent/kept/mended.json"
AROUND = 12  # lines before and after the one that matters, in a part of a long function
NAMED = 40  # functions whose names it may choose from, if nothing tells where the fault lies
ROUNDS, PIECES, LONG, TESTS, MOST = 3, 3, 9000, 5, 12  # how often it may try, functions that it sees at once, characters of them, files of tests that it runs, steps that are made again before the call
# who says what may be touched, who waits for a yes, who stops, and who plays on paper: a model that could change these could call anything mended
FENCED = re.compile(r"(?:^|/)(?:allowed|held|hold|turns|paper|rehearsal|byfiles|slips|kept|trials?|update_original|online|test_\w+|conftest)\.py$|/kept/")
RISKY = {"remove", "unlink", "rmtree", "rmdir", "rename", "replace_file", "system", "popen", "Popen", "subprocess", "socket", "urllib", "requests", "urlopen", "eval", "exec", "compile", "__import__", "importlib", "ctypes",
         "environ", "putenv", "kill", "startfile", "winreg", "chmod", "write_bytes", "write_text", "open", "setattr", "delattr", "globals", "shutil"}


# the whole line has to be about the tools: "fix that" alone means what stands in the module
WISHED = re.compile(r"^\W*(?:please |can you |could you )?(?:fix|mend|repair)\b(?: \w+){0,4} (?:in|of) (?:the |your |its )?(?:mcp|(?:own )?tools|own code|program)(?: itself)?\W*$", re.I)


class Problem(Exception):
    """For the user, in plain words"""


class Idle(Problem):
    """It gave a function back as it was: nothing is wrong with that one"""
    def __init__(self, piece):
        super().__init__(f"You gave back {piece.name} as it was. Something has to change.")
        self.piece = piece


class Fault(NamedTuple):
    """A call and what has to come of it. wanted: a pattern for the answer, or "" if it only has to go through"""
    tool: str
    given: dict
    wanted: str = ""
    before: list = []  # [[tool, what it was given]]: what was made before it, for many a fault needs a hall to stand in. What fails among them is passed over
    module: str = ""  # a .mod that it is played in, or "" for a new and empty one. Such a fault can be mended, but not kept as a test: the module is the user's


class Piece(NamedTuple):
    """One function of ours that the error went through"""
    file: str
    name: str  # with its class: Work.link
    text: str
    part: str = ""  # of a long one, the lines that it reads: it changes some of them and doesn't write the whole anew
    kept: tuple = ()  # for each of them which line of the whole it is, -1 for the words that others stand between

    @property
    def read(self):
        """As the model reads it. The lines of a part have numbers, for a 9B that writes forty lines anew gets their indents wrong"""
        return "\n".join(f"{n + 1:>4}| {line}" if n >= 0 else line for n, line in zip(self.kept, self.part.split("\n"))) if self.part else self.text


class Played(NamedTuple):
    fine: bool
    said: str
    places: list  # [[file, function]], where it was raised at the end
    ran: list = []  # [[file, function]] of ours that the call went through, if it gave no error and only the answer is wrong
    did: dict = {}  # {"file function": what it got, gave back and changed in itself}, of those that are watched
    knew: dict = {}  # {"file function": {name: its value when it was done}}, of the same
    where: str = ""  # the kind of error, its line and the values there: "StopIteration" has no message of its own, and the 9B guessed at another line


PLAYS = r'''
import json, pathlib, re, reprlib, sys
sys.path[:0] = [sys.argv[1]]
given = json.loads(sys.argv[2])
import paper, slips
fine, said, places, where, ran = True, "", [], "", {}

watch, did, knew, open_ones = {tuple(one) for one in given["watch"]}, {}, {}, {}
short = reprlib.Repr(maxlevel=2, maxtuple=5, maxlist=5, maxdict=6, maxset=5, maxstring=90, maxother=60)
own = lambda frame: {name: short.repr(value) for name, value in list(getattr(frame.f_locals.get("self"), "__dict__", {}).items())[:80]}

def seen(frame, event, back):
    """Who of ours takes part. A wrong answer has no error that names the place"""
    code = frame.f_code
    if event == "call" and not watch:
        ran.setdefault((code.co_filename, re.sub(r"\.<locals>|\.<\w+>", "", code.co_qualname)))
    elif event in ("call", "return") and watch and (key := name_of(code)) in watch:
        try:
            if event == "call" and key not in did:  # the first time tells enough
                did[key], open_ones[frame] = "", ({name: short.repr(frame.f_locals[name]) for name in code.co_varnames[:code.co_argcount] if name != "self" and name in frame.f_locals}, own(frame))
            elif event == "return" and frame in open_ones:
                got, was = open_ones.pop(frame)
                knew[key] = {name: short.repr(value) for name, value in [*list(frame.f_locals.items())[:30], *list(frame.f_locals.items())[-50:]] if name != "self" and not callable(value)} | {f"self.{name}": value for name, value in own(frame).items()}
                now = {name: value for name, value in own(frame).items() if was.get(name) != value}
                did[key] = f"got {', '.join(f'{name}={value}' for name, value in got.items()) or 'nothing'}"[:200] + (f"; gave {short.repr(back)}" if back is not None else "") + (f"; set {', '.join(f'{name}={value}' for name, value in now.items())}"[:300] if now else "")
        except Exception:
            pass

names = {}
def name_of(code):
    if code not in names:
        path = pathlib.Path(code.co_filename)
        names[code] = (path.relative_to(slips.HERE).as_posix(), code.co_qualname.replace(".<locals>", "")) if path.is_relative_to(slips.HERE) else None
    return names[code]

def line_of(err):
    """The innermost line of ours, and what its names stood for"""
    import linecache
    trace, out = err.__traceback__, ""
    while trace:
        code = trace.tb_frame.f_code
        if pathlib.Path(code.co_filename).is_relative_to(slips.HERE):
            line = linecache.getline(code.co_filename, trace.tb_lineno).strip()
            its = {name: repr(value)[:120] for name, value in trace.tb_frame.f_locals.items() if re.search(rf"\b{re.escape(name)}\b", line) and not callable(value) and name != "self"}
            out = f"{type(err).__name__}{f': {err}' if str(err) else ''}\nin {code.co_name}, at the line: {line[:600]}\n" + "\n".join(f"  {name} was {value}" for name, value in its.items())
        trace = trace.tb_next
    return out.strip()
with paper.opened(None, given["module"] or None) as module:
    for tool, values in given["before"]:
        try:
            module.call(tool, **values)
        except Exception:
            pass
    sys.setprofile(seen if given["wanted"] else None)
    try:
        said = "\n".join(one for one in module.call(given["tool"], **given["given"]) if isinstance(one, str))
    except Exception as err:
        fine, said = False, str(err)
        while err:
            places, where = slips.places(err) or places, line_of(err) or where
            err = err.__cause__
        places = [one for one in places if not re.search(r"(?:^|[.])(?:run|do)$", one[1])]  # what every call goes through
    finally:
        sys.setprofile(None)
if fine and given["wanted"] and not re.search(given["wanted"], said, re.S):
    fine = False
if fine or places:
    ran = {}
ours = {name: pathlib.Path(name).resolve() for name, _ in ran if not name.startswith("<")}
ran = [[ours[name].relative_to(slips.HERE).as_posix(), one] for name, one in ran if name in ours and ours[name].is_relative_to(slips.HERE) and not one.startswith("<")]
print("\nPLAYED" + json.dumps({"fine": fine, "said": said, "places": places, "where": where, "ran": ran, "did": {" ".join(key): value for key, value in did.items() if value}, "knew": {" ".join(key): value for key, value in knew.items()}}))
'''


def turned(words, folder, timeout=900):
    """A program of ours in the copy, in its turn and within its limit of the processor -> (whether it went well, what it said)"""
    sys.path[:0] = [] if str(ROOT / SERVER) in sys.path else [str(ROOT / SERVER)]
    import turns
    try:
        done = turns.run([sys.executable, "-X", "utf8", "-W", "ignore", *map(str, words)], "mending", timeout, folder, turns.SMALL,
                         around={"PYTHONDONTWRITEBYTECODE": "1"})  # else a function that is written anew within the same second, and is as long as before, is played as it was
    except subprocess.TimeoutExpired:
        return False, f"It took longer than {timeout} seconds."
    return not done.returncode, f"{done.stdout}\n{done.stderr}"


def played(folder, fault, watch=()):
    """watch: [(file, function)], of whom is told what they got and gave"""
    _, said = turned(["-c", PLAYS, Path(folder) / SERVER, json.dumps({**fault._asdict(), "watch": [*watch]})], folder)
    if not (found := re.search(r"^PLAYED(\{.*\})$", said, re.M)):
        raise Problem(f"The call couldn't be played on paper at all:\n{said.strip()[-1500:]}")
    return Played(**json.loads(found[1]))


def functions(text):
    """{"Work.link": its node}, also those inside of others"""
    out = {}

    def walk(node, inside):
        for one in ast.iter_child_nodes(node):
            if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not isinstance(one, ast.ClassDef):
                    out.setdefault(inside + one.name, one)
                walk(one, f"{inside}{one.name}.")
            else:
                walk(one, inside)
    walk(ast.parse(text), "")
    return out


def lines_of(node):
    return min([node.lineno, *(one.lineno for one in node.decorator_list)]) - 1, node.end_lineno


def pieces(folder, places):
    """The functions that the error went through, the innermost first"""
    out = []
    for file, name in reversed(places):
        path = Path(folder) / SERVER / file
        if FENCED.search(f"{SERVER}/{file}") or any((one.file, one.name) == (file, name) for one in out):
            continue
        text = path.read_text("utf-8")
        if node := functions(text).get(name):
            begin, end = lines_of(node)
            piece = Piece(file, name, textwrap.dedent("\n".join(text.split("\n")[begin:end])))
            if sum(len(one.text) for one in out) + len(piece.text) <= LONG:
                out.append(piece)
        if len(out) == PIECES:
            break
    return out


def likely(folder, fault, was):
    """The functions that took part in a wrong answer, those first that speak of what is missing in it: for "woman" the one that knows WOMAN.
    If only a number is wrong, the words beside it lead to the one who writes that line"""
    said = {word.lower() for word in re.findall(r"[^\W\d_]{3,}", was.said)}
    wanted = {word.lower() for word in re.findall(r"[^\W\d_]{3,}", re.sub(r"\\\w", " ", fault.wanted))}
    trees, out = {}, []
    for file, name in was.ran:
        if FENCED.search(f"{SERVER}/{file}"):
            continue
        if file not in trees:
            text = (Path(folder) / SERVER / file).read_text("utf-8")
            trees[file] = functions(text), text.split("\n")
        if node := trees[file][0].get(name):
            begin, end = lines_of(node)
            text = textwrap.dedent("\n".join(trees[file][1][begin:end]))
            code = text.replace(ast.get_docstring(node, clean=False) or "\0", "").lower()
            has = {word for word in wanted if re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", code)}
            if len(text) <= LONG // 2:
                out.append((Piece(file, name, text), has))
            elif has:
                out.append((Piece(file, name, text, *part_of(text, has)), has))
            elif len(text) <= LONG:
                out.append((Piece(file, name, text), has))
    often = {word: sum(word in has for _, has in out) * (4 if word in said else 1) for word in wanted}
    return [piece for piece, _ in sorted(out, key=lambda one: -sum(1 / often[word] for word in one[1]))]


BETWEEN = "    # ... more lines stand here ..."


def part_of(text, words):
    """The lines of a long function that speak of these words, with those around them -> (the text, which line of the whole each is)"""
    lines, keep = text.split("\n"), {0}
    about = re.compile(rf"(?<![a-z])(?:{'|'.join(map(re.escape, sorted(words)))})(?![a-z])", re.I)
    spots = [n for n, line in enumerate(lines) if about.search(line)]
    for around in range(AROUND + 1):  # as far around all of them as it can read
        more = keep | {n for spot in spots for n in range(spot - around, spot + around + 1) if 0 <= n < len(lines)}
        if sum(len(lines[n]) + 1 for n in more) > LONG // 2:
            break
        keep = more
    kept, last = [], -1
    for n in sorted(keep):
        kept += [-1] * (n != last + 1) + [n]
        last = n
    return "\n".join(lines[n] if n >= 0 else BETWEEN for n in kept), tuple(kept)


def chosen(fault, was, some, model, did):
    """Which of them it wants to read: a wrong answer comes out of hundreds of functions, and the outermost one is hardly ever the one"""
    if len(some) <= PIECES:
        return fitting(some)
    shown = some[:NAMED]
    about = lambda one: (ast.get_docstring(ast.parse(one.text).body[0]) or one.text.split("\n")[0]).split("\n")[0][:150]
    said = model("\n\n".join([
        "You look for a fault in a Python program. A call gives a wrong answer. Which of the functions below decides what is wrong in it?",
        f"THE CALL: {told(fault)}\nWHAT CAME OF IT: {was.said.strip()[:900]}\nWHAT IS WANTED: The answer has to match this pattern: {fault.wanted}",
        "THE FUNCTIONS THAT RAN, AND WHAT THEY DID:\n" + "\n".join(f"{n}. {one.name}: {about(one)}{f'{chr(10)}   {it}' if (it := did.get(f'{one.file} {one.name}')) else ''}" for n, one in enumerate(shown, 1)),
        f"ANSWER with the numbers of the {PIECES} likeliest, the likeliest first, with commas between. Nothing else."]))
    numbers = [int(one) - 1 for one in re.findall(r"\d+", said) if 0 < int(one) <= len(shown)]
    return fitting([*(shown[n] for n in dict.fromkeys(numbers[:PIECES])), *some])


def fitting(some):
    """As many of them as it can read at once"""
    out = []
    for one in some:
        if one not in out and len(out) < PIECES and sum(len(old.read) for old in out) + len(one.read) <= LONG:
            out.append(one)
    return out


def told(fault):
    return f"{fault.tool}({', '.join(f'{key}={value!r}' for key, value in fault.given.items())})"


def asked(fault, was, some, tried, did={}, knew={}):
    """What the model reads: one page, and one answer that it can give"""
    def values(one):
        """What its names stood for at its end, those that are in what it reads: "said=[(7, True, 'woman')]" shows a wrong sign at once"""
        those = [f"{name} = {value}" for name, value in knew.get(f"{one.file} {one.name}", {}).items() if re.search(rf"(?<![\w.]){re.escape(name)}(?!\w)", one.read)]
        return f"(When it was done: {'; '.join(those)[:900]})\n" if those else ""
    wish = f"The answer has to match this pattern: {fault.wanted}" if fault.wanted else "The call has to go through, and do what its words ask for."
    first = "".join(f"  {tool}({', '.join(f'{key}={value!r}' for key, value in values.items())})\n"[:200] for tool, values in fault.before[-4:])
    return "\n\n".join([
        "You mend a fault in a Python program. A call of one of its tools fails. Write ONE of the functions below anew, so that the call works and everything else goes on as before.",
        f"{f'BEFORE IT CAME:{chr(10)}{first}' if first else ''}THE CALL: {told(fault)}\nWHAT CAME OF IT: {was.said.strip()[:1500]}{f'{chr(10)}THE ERROR: {was.where}' if was.where else ''}\nWHAT IS WANTED: {wish}",
        *[f"FILE {one.file}, {'PART OF THE ' if one.part else ''}FUNCTION {one.name}:\n{f'(In this call it {it}){chr(10)}' if (it := did.get(f'{one.file} {one.name}')) else ''}{values(one)}```python\n{one.read}\n```" for one in some],
        *[f"YOU TRIED THIS ALREADY, AND IT WAS NOT RIGHT:\n{one[:1800]}" for one in tried[-1:]],
        "RULES: change as little as you can. Keep the name of the function and its arguments. Mend the kind of fault and not only these very words. Delete no files, start no programs, read nothing from the internet.\n"
        + (f"ANSWER with the number of the line that has to change, and then that line as it has to be in one ```python block, without its number. Nothing else." if some[0].part else
           "ANSWER with one line that says what was wrong, and then the whole function in one ```python block. Nothing else.")
        + (f"\nIs nothing wrong in {some[0].name}, for it only passes on what others decided? Then ANSWER with the one word: ELSEWHERE" if did else "")])


def answered(text, some):
    """-> (the function that it wrote anew, its new text, what it says was wrong), or Problem with what the model shall do better"""
    if re.fullmatch(r"\W*(?:ANSWER\W+)?ELSEWHERE\W*", text.strip()):
        raise Idle(some[0])
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", text, re.S)
    if not blocks and some[0].part and (bare := re.fullmatch(r"\W*(?:line\s*)?(\d+)\W*\n(.+)", text.strip(), re.S | re.I)):  # the number and the line, as the 9B gives them
        text, blocks = f"{bare[1]}\n```", [bare[2]]
    if not blocks:
        raise Problem("There was no ```python block with the whole function in your answer.")
    new = textwrap.dedent(blocks[-1]).strip("\n")
    numbers = re.findall(r"\d+", re.sub(r"```.*", "", re.sub(r"<think>.*?</think>", "", text, flags=re.S), flags=re.S))
    if some[0].part and len(blocks) == 1 and numbers and not re.match(r"\s*(?:\d+\|)?\s*(?:async )?def ", new):
        new = numbered(some[0], int(numbers[-1]), blocks[0])
    elif len(blocks) == 2 and any(one.part for one in some):
        new = exchanged(*blocks, [one for one in some if one.part])
    elif part := next((one for one in some if one.part and re.match(rf"(?:@.*\n)*\s*(?:async )?def {re.escape(one.name.rpartition('.')[2])}\b", new)), None):
        new = compared(part, new)
    try:
        written = [one for one in ast.parse(new).body if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef))]
    except SyntaxError as err:
        raise Problem(f"Your function can't be read by Python: {err.msg}, line {err.lineno}.") from err
    fits = [(one, node) for node in written for one in some if one.name.rpartition(".")[2] == node.name]
    if len(written) != 1 or len(ast.parse(new).body) != 1 or not fits:
        raise Problem(f"Give back exactly one function, and nothing beside it. It has to be one of: {', '.join(one.name for one in some)}.")
    piece, node = fits[0]
    old = ast.parse(piece.text).body[0]
    if ast.dump(old.args) != ast.dump(node.args) or [*map(ast.dump, old.decorator_list)] != [*map(ast.dump, node.decorator_list)] or type(old) is not type(node):
        raise Problem(f"The arguments of {piece.name} have to stay as they are, for others call it: {ast.unparse(old).split(chr(10))[0]}")
    if ast.dump(old) == ast.dump(node):
        raise Idle(piece)
    if dared := sorted(named(node) & RISKY - named(old)):
        raise Problem(f"This function may not begin to use {', '.join(dared)}.")
    why = next((line.strip() for line in re.sub(r"<think>.*?</think>", "", text, flags=re.S).split("```")[0].splitlines() if line.strip()), "")
    return piece, new, why[:300] if re.search(r"[^\W\d_]{3,}.*\s", re.sub(r"(?i)\b(?:line|answer|number)\b", "", why)) else f"A line of {piece.name} was wrong"


def exchanged(old, new, some):
    """The long function in which these lines are others now"""
    flat = lambda text: [line.strip() for line in text.strip("\n").split("\n")]
    was, spots = flat(old), []
    for one in some:
        lines = one.text.split("\n")
        spots += [(lines, n) for n in range(len(lines) - len(was) + 1) if [line.strip() for line in lines[n:n + len(was)]] == was]
    if len(spots) != 1 or not any(was):
        raise Problem("Your first block has to hold lines exactly as they stand in the function, and " + ("those stand there more than once: take one more line with them." if spots else "no such lines are there."))
    (lines, n), new = spots[0], textwrap.dedent(new).strip("\n").split("\n")
    right = lines[n][:len(lines[n]) - len(lines[n].lstrip())]
    return "\n".join([*lines[:n], *(right + line if line.strip() else "" for line in new), *lines[n + len(was):]])


def numbered(piece, n, new):
    """The long function with another line n, or several in its place, as far to the right as it was"""
    if n - 1 not in piece.kept:
        raise Problem(f"There is no line {n} in what you read.")
    lines, new = piece.text.split("\n"), textwrap.dedent(re.sub(r"(?m)^ *\d+\| ?", "", new)).strip("\n").split("\n")
    right = lines[n - 1][:len(lines[n - 1]) - len(lines[n - 1].lstrip())]
    lines[n - 1:n] = [right + line if line.strip() else "" for line in new]
    return "\n".join(lines)


def compared(piece, new):
    """The whole function, if the model gave back the part that it read with some lines changed: the 9B does that whatever it is told. Lines that it left out stay"""
    bare = lambda lines: [line.strip() for line in lines]
    right = lambda line: len(line) - len(line.lstrip())
    was, now, whole = piece.part.split("\n"), new.split("\n"), piece.text.split("\n")
    changes, shift = [], 0
    for kind, a, b, c, d in difflib.SequenceMatcher(None, bare(was), bare(now), False).get_opcodes():
        if kind == "equal":
            shift = right(was[b - 1]) - right(now[d - 1])
            continue
        lines = ["" if not line.strip() else " " * max(0, right(line) + shift) + line.lstrip() for line in now[c:d] if "more lines" not in line]
        old = [n for n in piece.kept[a:b] if n >= 0]
        if kind == "delete" or not lines:
            continue
        if kind == "insert":
            at = piece.kept[a - 1] + 1 if a else 0
            changes.append((at, at, lines))
        elif len(old) > len(lines) + 4 or old != [*range(old[0], old[0] + len(old))] if old else True:
            raise Problem("Too much of the function is others now. Give two ```python blocks: first the one line that you change, exactly as it stands there, and then the same line as it has to be.")
        else:
            changes.append((old[0], old[-1] + 1, lines))
    for begin, end, lines in reversed(changes):
        whole[begin:end] = lines
    return "\n".join(whole)


def named(node):
    return {one.id if isinstance(one, ast.Name) else one.attr for one in ast.walk(node) if isinstance(one, (ast.Name, ast.Attribute))} | {
        name.name.split(".")[0] for one in ast.walk(node) if isinstance(one, (ast.Import, ast.ImportFrom)) for name in one.names} | {
        (one.module or "").split(".")[0] for one in ast.walk(node) if isinstance(one, ast.ImportFrom)}


def put_in(folder, piece, new):
    """The new text in the place of the old one, as far to the right"""
    path = Path(folder) / SERVER / piece.file
    lines = path.read_text("utf-8").split("\n")
    begin, end = lines_of(functions("\n".join(lines))[piece.name])
    right = lines[begin][:len(lines[begin]) - len(lines[begin].lstrip())]
    lines[begin:end] = [right + line if line.strip() else "" for line in new.split("\n")]
    text = "\n".join(lines)
    ast.parse(text)
    path.write_text(text, "utf-8", newline="\n")


def tests_of(folder, file):
    """The tests of everybody who knows this file by name, its own first"""
    stem = Path(file).stem
    known = re.compile(rf"^\s*(?:import|from)\b[^#\n]*\b{re.escape(stem)}\b", re.M)
    own = Path(folder) / SERVER / file
    some = [path for path in sorted((Path(folder) / SERVER).rglob("test_*.py")) if "__pycache__" not in path.parts and (path.parent == own.parent != Path(folder) / SERVER or known.search(path.read_text("utf-8")))]
    return sorted(some, key=lambda path: (path.stem != f"test_{stem}", path.as_posix()))


def git(folder, *words, **more):
    done = subprocess.run(["git", "-C", str(folder), *words], capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **more)
    if done.returncode:
        raise Problem(f"git {words[0]} didn't work: {(done.stderr or done.stdout).strip()[-800:]}")
    return done.stdout


class Mending:
    """One fault, in a copy of its own"""
    def __init__(self, name, root=ROOT, say=print):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", name):
            raise Problem("A name for it has small letters, digits and -, such as borga-has-no-name.")
        self.name, self.root, self.say = name, Path(root), say
        self.home = self.root / "local_agent" / "agent_data" / "mending" / name
        self.copy, self.branch = self.home / "copy", f"fix/{name}"

    def begin(self):
        if self.home.exists():
            raise Problem(f"There is a mending called {self.name} already. Look at it with: show {self.name}, or throw it away with: drop {self.name}")
        self.home.mkdir(parents=True)
        git(self.root, "worktree", "add", "-q", "-b", self.branch, str(self.copy), "HEAD")

    def keep(self, fault, why=""):
        """The call as a test, for good. One in a module of the user's stays out of it"""
        if fault.module:
            return
        path = self.copy / KEPT
        rows = json.loads(path.read_text("utf-8")) if path.is_file() else []
        row = {"name": self.name, "tool": fault.tool, "given": fault.given, "before": fault.before, "wanted": fault.wanted, "was": why}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([*(one for one in rows if one["name"] != self.name), row], indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")

    def note(self, **what):
        path = self.home / "state.json"
        now = {**(json.loads(path.read_text("utf-8")) if path.is_file() else {}), **what}
        path.write_text(json.dumps(now, indent=1, ensure_ascii=False), "utf-8")
        return now

    def red(self, file):
        """What went wrong in the tests of who knows this file, and was right before"""
        out = []
        for path in tests_of(self.copy, file)[:TESTS]:
            self.say(f"  tests: {path.name}")
            fine, said = turned([path], self.copy)
            if fine:
                continue
            changed = (self.copy / SERVER / file).read_text("utf-8")
            git(self.copy, "checkout", "-q", "--", f"{SERVER}/{file}")
            try:
                before, _ = turned([path], self.copy)
            finally:
                (self.copy / SERVER / file).write_text(changed, "utf-8", newline="\n")
            if before:
                out.append(f"{path.name} was green before, and is red now:\n{said.strip()[-1200:]}")
                break  # the first one tells enough, and each costs time
        return out

    def mend(self, fault, model):
        """model(text) -> its answer. -> True, if it is mended"""
        self.begin()
        was = played(self.copy, fault)
        self.note(fault=fault._asdict(), was=was.said, state="open")
        if was.fine:
            self.note(state="works")
            self.say("This call works in the newest state of the project, so there is nothing to mend. If it fails for you, start the server anew.")
            return False
        rest, tried = likely(self.copy, fault, was), []  # nothing in it if an error told the place
        seen = played(self.copy, fault, [(one.file, one.name) for one in rest[:NAMED]]) if rest else was
        did, knew = seen.did, seen.knew
        some = chosen(fault, was, rest, model, did) if rest else pieces(self.copy, was.places)
        if not some:
            self.note(state="left")
            return self.left(fault, was, some, ["It fails in a place that a model may not change."])
        rounds = ROUNDS * (1 + bool(rest))  # where it lies has to be found, too

        def without(piece):
            """It isn't that one: the others that it chose come first, and then it chooses anew"""
            nonlocal some
            rest[:] = [one for one in rest if one != piece]
            if others := [one for one in some if one != piece]:
                some = others
            elif rest:
                some = chosen(fault, was, rest, model, did)
        for n in range(rounds):
            read = some[:1] if rest else some  # of three the 9B took the one that writes the words, and not the one that decides
            self.say(f"Try {n + 1} of {rounds}: {', '.join(one.name for one in read)}")
            try:
                piece, new, why = answered(model(asked(fault, was, read, tried, did, knew)), read)
                put_in(self.copy, piece, new)
            except Problem as err:
                tried.append(str(err))
                if isinstance(err, Idle):
                    without(err.piece)
                continue
            now = played(self.copy, fault)
            trouble = [f"The call still fails:\n{now.said.strip()[:900]}\n{now.where}".rstrip()] if not now.fine else self.red(piece.file)
            if not trouble:
                self.keep(fault, was.said.strip().split("\n")[0][:200])
                self.note(state="mended", why=why, file=piece.file, function=piece.name, now=now.said[:1500])
                return True
            tried.append(f"{new}\n\nWHAT CAME OF IT: {trouble[0]}")
            git(self.copy, "checkout", "-q", "--", f"{SERVER}/{piece.file}")
            if rest and not now.fine and now.said == was.said and n < rounds - 1:  # it changed nothing at all, so the fault lies elsewhere
                without(piece)
        self.note(state="left")
        return self.left(fault, was, some, tried)

    def left(self, fault, was, some, tried):
        """So that the work isn't lost"""
        words = [f"# {self.name}: not mended", "", f"The call: `{fault.tool}({json.dumps(fault.given, ensure_ascii=False)})`", "", f"What came of it: {was.said.strip()[:3000]}", "", f"Wanted: {fault.wanted or 'that it goes through'}", "",
                 "Where it lies, the innermost first:", *[f"- {SERVER}/{one.file}, {one.name}" for one in some], "", *[part for n, one in enumerate(tried) for part in (f"## Try {n + 1}", "", "```", one, "```", "")]]
        (self.home / "report.md").write_text("\n".join(words), "utf-8", newline="\n")
        self.say(f"I couldn't mend it. What I found out stands in {self.home / 'report.md'}, for a larger model or for a person.")
        return False

    def state(self):
        path = self.home / "state.json"
        if not path.is_file():
            raise Problem(f"There is no mending called {self.name}.")
        return json.loads(path.read_text("utf-8"))

    def message(self):
        now = self.state()
        return f"{(now['why'] or 'A call that failed works now').rstrip('.')[:100]}\n\n{now['fault']['tool']} answered: {now['was'].strip().splitlines()[0][:200]}\nMended in {now['function']} ({now['file']}) by the local model, and kept as a test.\n"

    def changes(self):
        """The lines that are others now, without the test"""
        return git(self.copy, "diff", "-U1", "--", f"{SERVER}/{self.state()['file']}").split("\n@@", 1)[-1].partition("\n")[2].rstrip()

    def unasked(self, file):
        """The harness runs all tests, and takes its time for it"""
        more = len(tests_of(self.copy, file)) - TESTS
        return f" {more} more files know it: runtime\\python.exe workflow_harness\\harness.py check, there, runs all." if more > 0 else ""

    def shown(self):
        """What changed, and the commit that is offered"""
        now = self.state()
        if now["state"] != "mended":
            return f"{self.name}: {dict(works='the call works already', left='not mended, see report.md', open='not finished').get(now['state'], now['state'])}"
        git(self.copy, "add", "--intent-to-add", "--", KEPT) if not now["fault"]["module"] else None
        return (f"{self.name} is mended: {now['why']}\n\n{git(self.copy, 'diff')}\nThe call works, and the tests are green: {', '.join(path.name for path in tests_of(self.copy, now['file'])[:TESTS])}.{self.unasked(now['file'])} The words of the call stand in the test and can be read by whoever gets the commit.\n"
                f"Offered: a commit on the branch {self.branch}, with this text:\n\n{self.message()}\nAfter the user's yes: mending.py take {self.name}. Nothing is pushed, and your server stays as it is until you merge the branch.")

    def take(self):
        """The commit, after the user's yes"""
        now = self.state()
        if now["state"] != "mended":
            raise Problem(self.shown())
        git(self.copy, "add", "--", f"{SERVER}/{now['file']}", *([] if now["fault"]["module"] else [KEPT]))
        git(self.copy, "commit", "-q", "-F", "-", input=self.message())
        self.note(state="taken")
        return f"{git(self.copy, 'log', '-1', '--format=%h %s').strip()}, on the branch {self.branch}."

    def drop(self):
        """The copy goes, and the branch with it unless its commit was taken"""
        taken = self.state()["state"] == "taken"
        git(self.root, "worktree", "remove", "--force", str(self.copy))
        if not taken:
            git(self.root, "branch", "-D", self.branch)
        for path in self.home.iterdir():
            path.unlink()
        self.home.rmdir()
        return f"{self.name} is gone{', and its commit stays on ' + self.branch if taken else ''}."


async def in_chat(agent, screen, model, root=ROOT, wanted=""):
    """/mend: the last call that failed is looked at. /mend Human woman: the last one that built something, and its answer has to say these words. Each step that the user should decide is asked: nothing of it happens by itself"""
    steps = [list(one) for one in agent.steps_before]
    if not (steps if wanted else agent.slip):
        screen.note("Nothing was built in this talk yet, so there is no answer to look at." if wanted else
                    "No call has failed in this talk, so there is nothing to mend. Did one go through and say something wrong? Then write what it should have said: /mend Human woman")
        return
    tool, given = steps.pop() if wanted else agent.slip[:2]
    one = Mending(f"{re.sub('[^a-z0-9]+', '-', tool.lower())[:24]}-{time.strftime('%m%d-%H%M%S')}", root, screen.note)
    screen.note(f"I play {tool} again in a copy of the project, and look for the fault there. That takes some minutes. Your module isn't touched, and the server goes on as it is.")
    try:
        mended = await asyncio.to_thread(one.mend, Fault(tool, given, r"\s+".join(map(re.escape, wanted.split())), steps[-MOST:]), asks_of(model))
        if not mended:
            if one.state()["state"] == "works":
                screen.note(f"Played again in an empty module, {tool} does say \"{wanted}\". Take more of the line, with the words before it, or start me anew if the server is older than the project." if wanted else
                            "After the same steps in an empty module this call works. So it has to do with what is in yours, or the server is older than the project: start me anew, and try once more.")
                one.drop()
            return
        now = one.state()
        screen.answer(f"{now['why']}\n\nI changed {now['function']} in {now['file']}. The call works there now, and the tests of those who use it are green:\n\n{one.changes()}")
        if await agent.confirm(f"Shall I make a commit of it, on the branch {one.branch}? The words of the call stand in its test. Nothing is pushed."):
            screen.note(one.take() + " Your server has it after you merged that branch and started it anew.")
        else:
            screen.note(f"Nothing was committed. It stays in {one.copy} until you say: mending.py drop {one.name}")
    except (Problem, OSError) as err:
        screen.trouble(f"I couldn't look for it: {err}")
    finally:
        screen.status()


def asks_of(model):
    """A model as a function: what it is asked -> what it says"""
    def asks(text):
        # as the chat asks it, or it would be loaded anew. Without thinking: the 9B thought for minutes about three lines, and a function is never longer than so many tokens
        return model.ask("/api/chat", {**model.question([{"role": "user", "content": text}], [], temperature=0.2, num_predict=3000), "stream": False, **({"think": False} if model.can_think else {})}, 600)["message"]["content"]
    return asks


@contextlib.contextmanager
def local_model(name=None):
    """The one of this computer, for as long as it is needed"""
    sys.path[:0] = [] if str(HERE) in sys.path else [str(HERE)]
    import agent
    with agent.ready(name) as model:
        yield asks_of(model)


def main():
    said = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    said.add_argument("do", choices=["try", "mend", "show", "take", "drop"])
    said.add_argument("what", help="the tool, or the name of a mending")
    said.add_argument("given", nargs="?", default="{}", help="what the tool was called with")
    said.add_argument("--wanted", default="", help="a pattern that the answer has to match")
    said.add_argument("--module", default="", help="a .mod that the call belongs to. Only a copy of it is used")
    said.add_argument("--name", default="", help="what the mending is called")
    said.add_argument("--model")
    on = said.parse_args()
    try:
        if on.do in ("try", "mend"):
            fault = Fault(on.what, ast.literal_eval(on.given), on.wanted, on.module)
            if on.do == "try":
                now = played(ROOT, fault)
                print("It works:" if now.fine else "It fails:", now.said, *[f"  {file}, {name}" for file, name in now.places], sep="\n")
                return 0
            one = Mending(on.name or re.sub(r"[^a-z0-9]+", "-", on.what.lower()).strip("-"))
            with local_model(on.model) as model:
                mended = one.mend(fault, model)
            print(one.shown() if mended else "")
            return 0 if mended else 1
        print(getattr(Mending(on.what), {"show": "shown"}.get(on.do, on.do))())
    except (Problem, ValueError, SyntaxError) as err:
        print(err)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
