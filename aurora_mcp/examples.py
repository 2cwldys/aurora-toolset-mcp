"""One call for each tool, and the calls that stand in a page of the wiki. From here the page Tools has its examples, the search page names the calls of each page (findindex.py), and "Try it here" in our own
toolset knows what a button beside an example does. The examples are examples.txt, and for all other tools a call of the kept results, which every check runs.
Nothing is started and nothing is imported for it: the tools are read off their source, so a page that opens doesn't wait."""
import ast
import functools
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER, LIBRARIES, OWN = HERE / "aurora_mcp.py", HERE / "libraries", HERE / "examples.txt"
SAID = {"true": True, "false": False, "null": None}  # as an agent writes them, and Python doesn't
CODE = re.compile(r"^[ \t]*```[^\n]*\n(.*?)^[ \t]*```|`([^`\n]+)`", re.M | re.S)
APART = ("session", "seeing", "hands", "by name (background mode)", "learning")  # parts of the engine whose tools are for the talk with an agent, or for windows that our own toolset doesn't have
NOT_TRIED = {"make_it", "preview", "update_original", "save_module", "helper", "think_tank", "click_world", "move_camera", "fit_view", "calibrate_view", "show_in_game", "install_custom_content", "look_at_tags", "nwnx_server", "prefer"}
LONG = 260  # letters: a longer call explains nothing


@functools.lru_cache(1)
def tools():
    """((file, function, heading), ...) of each tool: the engine's, and those that libraries bring"""
    out = []
    for path in (SERVER, *sorted(LIBRARIES.glob("*/library.py"))):
        source = path.read_text("utf-8")
        heads = [(n, found[1]) for n, line in enumerate(source.splitlines(), 1) if (found := re.match(r"# -+ (.+?) -+$", line))]
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef) and any(getattr(d, "id", "") == "tool" or getattr(getattr(d, "func", None), "attr", "") == "tool" for d in node.decorator_list):
                out.append((path, node, f"library {path.parent.name}" if path != SERVER else next((head for n, head in reversed(heads) if n < node.lineno), "Tools")))
    return tuple(out)


@functools.lru_cache(1)
def takes():
    """{tool: the names of what it takes, in their order}"""
    return {node.name: tuple(one.arg for one in node.args.args) for _, node, _ in tools()}


def can_be_tried(name):
    """Whether "Try it here" makes sense for it in a window in which a person works"""
    return name not in NOT_TRIED and next(heading for _, node, heading in tools() if node.name == name) not in APART


def value(node):
    """What stands there, or ValueError: a name, a sum or three points are no value"""
    if isinstance(node, ast.Name) and node.id in SAID:
        return SAID[node.id]
    if isinstance(node, (ast.List, ast.Tuple)):
        return [value(one) for one in node.elts]
    if isinstance(node, ast.Dict):
        return {value(key): value(one) for key, one in zip(node.keys, node.values)}
    said = ast.literal_eval(node)
    if said is ...:
        raise ValueError("...")
    return said


def called(text):
    """What a piece of code calls -> (tool, {what is given to it}), with None for what is given if that isn't said in full, or None: it is no call of a tool"""
    begins = re.match(r"\s*(\w+)\(", text)
    if not begins or begins[1] not in takes():
        return None
    name, order = begins[1], takes()[begins[1]]
    try:
        node = ast.parse(text.strip(), mode="eval").body
        if not isinstance(node, ast.Call) or len(node.args) > len(order):
            return name, None
        given = {**{word: value(one) for word, one in zip(order, node.args)}, **{one.arg: value(one.value) for one in node.keywords}}
    except (SyntaxError, ValueError, TypeError):
        return name, None
    return name, given if set(given) <= set(order) else None


def in_text(text):
    """[(code as it stands there, tool, what is given to it or None)] of all calls in a page, each once"""
    out = {}
    for block, words in CODE.findall(text):
        whole = called(block) if block else None
        for piece in ([block] if whole and whole[1] is not None else block.splitlines() if block else [words]):  # one call over several lines, or a call on each
            piece = piece.strip()
            if piece not in out and (found := called(piece)):
                out[piece] = (piece, *found)
    return list(out.values())


@functools.lru_cache(1)
def of_tools():
    """{tool: a call of it}"""
    kept = {}
    for path in (*sorted((HERE / "kept").rglob("*.txt")), *sorted(LIBRARIES.glob("*/kept/*.txt"))):
        had = set()
        for line in path.read_text("utf-8").split("\n---")[0].splitlines():
            found = called(line[6:]) if line.startswith("call: ") else None
            if found and found[1] is not None and found[0] not in had:  # the later calls of a case change what the first one made, and mean little without it
                had.add(found[0])
                kept.setdefault(found[0], []).append(line[6:].strip())
    own = {called(line)[0]: line for line in OWN.read_text("utf-8").splitlines() if line and not line.startswith("#") and called(line)}
    return {name: call for name in takes() if (call := own.get(name) or min(kept.get(name, ()), key=len, default="")) and len(call) <= LONG}
