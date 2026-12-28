"""Windows of the module's own in the game: a letter with a seal, a notice board with buttons, a question, a field to type a password in. The game keeps such a window as a file NAME.jui, which is JSON: rows and
columns with texts, buttons and pictures in them. Aurora has nothing for it. Here a part is called by its way from the top, such as 2.1, or by its name, and a whole window can be written as lines:

    long text: Wolves at the mill! | height 80
    row
      space
      button: I will go | runs hunt_begins | closes
      button: Not now | closes
      space

    changed(files, "board", {"New": "notice", "Title": "Notice board"})      -> ({"board.jui": bytes, "au_window.nss": ...}, [what was done], [files that go])
    changed(files, "board > 2.2", {"Words": "I'll do it", "Closes": True})   also {"Add": "button: Ask"}, {"Move": "up"}, {"Remove": True}
    changed(files, "board", {"Content": "..."})                              all of it anew
    page(data)                                                               for whoever draws it

What a button does is no part of the game's format. It stands beside the window under "au", and our two scripts go by it: au_window opens it (scripts/au_window.nss), au_windowdo hears the buttons. The file stays
in the module, and the server reads it: from a file the game itself would open it only for who has that file, too. Engine."""
import json
import re
from pathlib import Path
from typing import NamedTuple

import colortext
import module_check
from module_check import in_front, taken_out, variables_of, with_variables

ENDING, SCRIPTS, OPENS, HEARS = ".jui", Path(__file__).with_name("scripts"), "au_window", "au_windowdo"
HANGS = "AU_WINDOW"  # the variable of a thing or a place with the name of the window that it opens
KEEPS = {"OnUsed": "AU_WINDOW_USED", "ScriptOnEnter": "AU_WINDOW_ENTER"}
EVENTS = {"placeable": "OnUsed", "trigger": "ScriptOnEnter"}
CALLED = ("opensawindow", "openswindow", "window")
YES, NO, NOTHING = ("true", "yes", "1", "on", "x"), ("false", "no", "0", "off", ""), ("", "none", "nothing", "remove", "null")
NAME, FILE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}"), re.compile(r"[a-z0-9_]{1,16}")
FILLED = re.compile(r"\s*\{\s*([A-Za-z]\w{0,31})\s*\}\s*")  # words that a script fills in
AROUND, TITLE_BAR = 4, 34  # what the game leaves free around each part, and how high its own bar is
module_check.CHAINS.append({OPENS: KEEPS})
module_check.NAMES[HANGS] = "jui"
plain = lambda text: re.sub(r"[\W_]", "", str(text)).lower()


class Kind(NamedTuple):
    type: str         # as the game calls it
    words: str = ""   # where its words stand: "label", "value", or "elements" for several to choose from
    high: float = 0   # what it needs if nothing is said
    first: object = None  # what stands in it at the beginning, for one that the player changes
    also: dict = {}   # what else the game wants to have


KINDS = {
    "text": Kind("label", "value", 25, also={"text_halign": 1, "text_valign": 0}), "long text": Kind("text", "value", 80, also={"border": False, "scrollbars": 4}),
    "button": Kind("button", "label", 35), "picture button": Kind("button_image", "label", 40), "picture": Kind("image", "value", 120, also={"image_aspect": 0, "image_halign": 0, "image_valign": 0}),
    "switch": Kind("button_select", "label", 35, False), "tick": Kind("check", "label", 25, False), "choice": Kind("combo", "elements", 30, 0),
    "options": Kind("options", "elements", 25, 0, {"direction": 1}), "tabs": Kind("tabbar", "elements", 35, 0, {"direction": 0}), "input": Kind("textedit", "label", 35, "", {"max": 200, "multiline": False, "wordwrap": True}),
    "slider": Kind("slider", "", 25, 0, {"min": 0, "max": 10, "step": 1}), "bar": Kind("progress", "", 25), "color": Kind("color_picker", "", 150, {"r": 255, "g": 255, "b": 255, "a": 255}),
    "space": Kind("spacer"), "row": Kind("row"), "column": Kind("col"), "frame": Kind("group", also={"border": True, "scrollbars": 4})}
OF_TYPE = {kind.type: name for name, kind in KINDS.items()}
ALIKE = {"label": "text", "line": "text", "longtext": "long text", "paragraph": "long text", "story": "long text", "image": "picture", "picturebutton": "picture button", "imagebutton": "picture button", "checkbox": "tick",
         "check": "tick", "combo": "choice", "dropdown": "choice", "list": "choice", "radio": "options", "option": "options", "tab": "tabs", "field": "input", "typing": "input", "progress": "bar", "spacer": "space",
         "gap": "space", "col": "column", "group": "frame", "box": "frame", "toggle": "switch", "colorpicker": "color"}
HOLD = ("row", "column", "frame")
SIDES = {"middle": 0, "left": 1, "right": 2}
PRESSED = ("button", "picture button", "switch")
STARTS = {  # what a new one begins with: title, width, its lines
    "notice": ("A notice", 420, "long text: Wolves at the mill! Whoever drives them away gets 100 gold. | height 90\nrow\n  space\n  button: Close | width 120 | closes\n  space"),
    "question": ("A question", 420, "long text: The door is heavy, and it is quiet behind it. Will you go in? | height 70\nrow\n  space\n  button: Go in | width 130 | closes\n  button: Stay here | width 130 | closes\n  space"),
    "letter": ("A letter", 460, "frame | height 220\n  long text: Dear friend, come to the old mill at midnight, and come alone.\\n\\nM. | height 200\nrow\n  space\n  button: Fold it up | width 140 | closes"),
    "password": ("Speak, friend", 380, "text: What is the word?\ninput: Type it here | name word | most 30\nrow\n  space\n  button: Say it | width 120 | closes\n  button: Go away | width 120 | closes"),
    "choice": ("What shall it be?", 360, "text: The innkeeper looks at you.\noptions: Ale, Mead, Water | name drink\nrow\n  space\n  button: Order | width 120 | closes"),
    "picture": ("A picture", 360, "picture: ls_altar_01 | height 200\ntext: Nobody remembers who this was. | side middle\nrow\n  space\n  button: Close | width 120 | closes\n  space"),
    "empty": ("A window", 400, "text: Something stands here.")}
WORDS_FOR = {"runs": ("runs", "run", "script"), "opens": ("opens", "open"), "closes": ("closes", "close"), "name": ("name", "id", "called"), "width": ("width", "wide"), "height": ("height", "high"), "color": ("color", "colour"),
             "tip": ("tip", "tooltip", "hint"), "side": ("side", "align"), "start": ("start", "first", "begins"), "from": ("from", "min"), "to": ("to", "max"), "step": ("step",), "most": ("most", "letters"),
             "lines": ("lines", "multiline"), "border": ("border",), "across": ("across", "sideways")}
MEANS = {word: name for name, words in WORDS_FOR.items() for word in words}
MARGIN_OF_TITLE = {"middle": -1.0, "mouse": -2.0}
NEEDS = " Nothing was changed."


# ---- the file -------------------------------------------------------------------------------------------------
def read(data):
    """The window of a .jui. One that is no JSON or no window: a ValueError"""
    for how in ("utf-8", "cp1252"):
        try:
            window = json.loads(data.decode(how))
            break
        except UnicodeDecodeError:
            continue
        except ValueError as err:
            raise ValueError(f"It is no JSON: {err}") from None
    if not isinstance(window, dict) or not isinstance(window.get("root"), dict):
        raise ValueError("It is JSON, but no window: a window has a root")
    return window


def written(window):
    return json.dumps(window, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def kind_of(part):
    return OF_TYPE.get(part.get("type"), str(part.get("type")))


def below(part):
    """The parts that it holds"""
    return part["children"] if isinstance(part.get("children"), list) else []


def walked(root, way=()):
    """(its way from the top, the part, the list it is in) of each part, but not of the root"""
    for n, part in enumerate(below(root), 1):
        yield (*way, n), part, below(root)
        yield from walked(part, (*way, n))


def ours(window, what):
    return window.setdefault("au", {}).setdefault(what, {})


def of(window, what):
    """The same for who only reads"""
    return (window.get("au") or {}).get(what) or {}


def called(way):
    return ".".join(map(str, way))


def names_in(window):
    return {str(part["id"]).lower(): part["id"] for _, part, _ in walked(window["root"]) if part.get("id")}


def at(window, said):
    """(its way, the part, the list it is in) by its way or its name"""
    said = str(said).strip()
    rows = [*walked(window["root"])]
    hits = [row for row in rows if called(row[0]) == said] or [row for row in rows if str(row[1].get("id") or "").lower() == said.lower()]
    if not hits:
        raise ValueError(f"There is no part {said!r} in it. It has: {'; '.join(f'{called(way)} {short(window, part)}' for way, part, _ in rows[:20]) or 'nothing yet'}.{NEEDS}")
    return hits[0]


def way_of(window, part):
    return next(called(way) for way, one, _ in walked(window["root"]) if one is part)


def bound(value):
    """The name under which a script or the player changes a value, or "" """
    return str(value["bind"]) if isinstance(value, dict) and "bind" in value else ""


def words_of(part):
    """What stands in it. "{gold}": a script fills it in"""
    where = KINDS[kind_of(part)].words if kind_of(part) in KINDS else ""
    if not where:
        return ""
    value = part.get(where)
    if name := bound(value):
        return f"{{{name}}}"
    if isinstance(value, dict) and "strref" in value:
        return f"(text {value['strref']} of the game)"
    return ", ".join(str(one[0] if isinstance(one, list) else one) for one in value or ()) if where == "elements" else "" if value is None else str(value)


def short(window, part, most=40):
    words = " ".join(words_of(part).split())
    return " ".join(filter(None, (kind_of(part), f'"{words[:most - 1] + "…" if len(words) > most else words}"' if words else "", f"({part['id']})" if part.get("id") else "")))


# ---- as lines -------------------------------------------------------------------------------------------------
def number(said, what, least=0, most=4000):
    try:
        value = float(str(said).strip().removesuffix("px").strip())
    except ValueError:
        value = -1
    if not least <= value <= most:
        raise ValueError(f"{what} is a number from {least} to {most}, not {said!r}.{NEEDS}")
    return value


def truth(said, what):
    if isinstance(said, bool) or str(said).strip().lower() in (*YES, *NO):
        return said if isinstance(said, bool) else str(said).strip().lower() in YES
    raise ValueError(f"{what} is yes or no, not {said!r}.{NEEDS}")


def escaped(text):
    return str(text).replace("\\", "\\\\").replace("\n", "\\n").replace("|", "\\|")


def plain_again(text):
    return re.sub(r"\\(.)", lambda hit: "\n" if hit[1] == "n" else hit[1], text)


def hue(said):
    """{"r", "g", "b", "a"} of "gold" or "#c08040" """
    color = colortext.rgb(str(said).strip())
    if not color:
        raise ValueError(f"{said!r} is no color. Say one of {', '.join([*colortext.NAMED][:8])} or one like #c08040.{NEEDS}")
    return dict(zip("rgba", (*color, 255)))


def hue_said(value):
    return "#" + "".join(f"{int(value.get(one, 0)):02x}" for one in "rgb") if isinstance(value, dict) and "r" in value else f"{{{bound(value)}}}" if bound(value) else ""


def new_name(window, base):
    has, base = names_in(window), re.sub(r"\W+", "_", str(base).strip().lower(), flags=re.A).strip("_")[:24]
    base = base if NAME.fullmatch(base) else "part"
    return base if base not in has else next(f"{base}{n}" for n in range(2, 999) if f"{base}{n}" not in has)


def made(window, kind, words, settings):
    """A new part of these words and settings. It isn't in the window yet"""
    form = KINDS[kind]
    part = {"type": form.type, "label": None, "value": None, **form.also}
    if kind in HOLD:
        part["children"] = []
    if form.high and "height" not in settings and kind != "options":
        part["height"] = float(form.high)
    if form.first is not None or kind in PRESSED or kind == "bar":  # it is spoken about: by the player who presses it, or by a script
        name = settings.pop("name", None)
        named(window, part, name or new_name(window, words if kind in PRESSED and words else kind.replace(" ", "")))
    if form.first is not None:
        part["value"] = {"bind": part["id"]}
        ours(window, "start")[part["id"]] = form.first
    elif kind == "bar":
        part["value"] = 0.5
    if form.words:
        worded(window, part, words)
        if kind == "options" and "height" not in settings:
            part["height"] = float(form.high * max(1, len(part["elements"])))
    elif words:
        raise ValueError(f"A {kind} has no words, and here stands {words!r}.{NEEDS}")
    for name, said in settings.items():
        put(window, part, name, said)
    return part


def understood(window, text):
    """The parts that lines say, each with what stands farther in below it"""
    out, open_ = [], []
    for n, line in enumerate(text.expandtabs(2).split("\n"), 1):
        if not line.strip():
            continue
        deep = len(line) - len(line.lstrip())
        first, *rest = (one.strip() for one in re.split(r"(?<!\\)\|", line.strip()))
        said, _, words = first.partition(":")
        kind = ALIKE.get(plain(said), " ".join(said.lower().split()))
        if kind not in KINDS:
            raise ValueError(f"Line {n} begins with {said!r}. A line begins with one of: {', '.join(KINDS)}. Then a colon and its words, and settings behind a |.{NEEDS}")
        settings = {}
        for one in filter(None, rest):
            word, _, value = one.replace("=", " ", 1).partition(" ")
            if plain(word) not in MEANS:
                raise ValueError(f"Line {n}: {word!r} is no setting. There are: {', '.join(WORDS_FOR)}.{NEEDS}")
            settings[MEANS[plain(word)]] = plain_again(value.strip()) or "yes"
        while open_ and open_[-1][0] >= deep:
            open_.pop()
        if open_ and open_[-1][2] not in HOLD:
            raise ValueError(f"Line {n} stands farther in, below a {open_[-1][2]}. Only a {', a '.join(HOLD[:-1])} or a {HOLD[-1]} holds others.{NEEDS}")
        part = made(window, kind, plain_again(words.strip()), settings)
        (open_[-1][1]["children"] if open_ else out).append(part)
        if open_ and open_[-1][2] == "frame" and len(open_[-1][1]["children"]) == 2:  # the game lets a frame hold one only
            inner = {"type": "col", "label": None, "value": None, "children": open_[-1][1]["children"]}
            open_[-1][1]["children"] = [inner]
            open_[-1] = (open_[-1][0], inner, "column")
        open_.append((deep, part, kind))
    return out


def told_settings(window, part):
    """{setting: how one says it} of all that isn't as it would be by itself"""
    kind, does = kind_of(part), of(window, "does").get(part.get("id"), {})
    form, start = KINDS[kind], of(window, "start").get(starts(part))
    out = {"name": part["id"]} if part.get("id") else {}
    if part.get("width"):
        out["width"] = f"{part['width']:g}"
    if (part.get("height") or 0) != (form.high * max(1, len(elements_of(part))) if kind == "options" and part.get("direction") == 1 else form.high):
        out["height"] = f"{part.get('height') or 0:g}"
    if kind == "text" and part.get("text_halign") in (0, 2):
        out["side"] = {0: "middle", 2: "right"}[part["text_halign"]]
    if part.get("foreground_color"):
        out["color"] = hue_said(part["foreground_color"])
    if part.get("tooltip"):
        out["tip"] = str(part["tooltip"]) if not bound(part["tooltip"]) else f"{{{bound(part['tooltip'])}}}"
    if start is not None and start != form.first:
        out["start"] = hue_said(start) if kind == "color" else ("yes" if start else "no") if isinstance(start, bool) else elements_of(part)[start] if form.words == "elements" and isinstance(start, int) and 0 <= start < len(elements_of(part)) else str(start)
    elif kind == "bar" and not bound(part.get("value")):
        out["start"] = f"{100 * float(part.get('value') or 0):g}"
    if kind == "slider":
        out |= {name: f"{part[key]:g}" for name, key in (("from", "min"), ("to", "max"), ("step", "step")) if isinstance(part.get(key), (int, float)) and part[key] != form.also[key]}
    if kind == "input":
        out |= ({"most": str(part["max"])} if part.get("max") != form.also["max"] else {}) | ({"lines": "yes"} if part.get("multiline") else {})
    if kind in ("options", "tabs") and part.get("direction") != form.also["direction"]:
        out["across"] = "yes" if part.get("direction") == 0 else "no"
    if kind in ("frame", "long text") and part.get("border") != form.also["border"]:
        out["border"] = "yes" if part.get("border") else "no"
    out |= {name: str(does[name]) for name in ("runs", "opens") if does.get(name)} | ({"closes": ""} if does.get("closes") else {})
    return out


def elements_of(part):
    return [str(one[0] if isinstance(one, list) else one) for one in part.get("elements") or ()] if isinstance(part.get("elements"), list) else []


def beyond(part):
    """What a part has that no line can say"""
    kind = kind_of(part)
    if kind not in KINDS:
        return [kind]
    known = {"type", "label", "value", "children", "id", "width", "height", "foreground_color", "tooltip", "elements", *KINDS[kind].also}
    return [name for name in part if name not in known and part[name] is not None]


def outline(window):
    """All of it as lines, as understood() reads them"""
    out = []
    for way, part, _ in walked(window["root"]):
        kind, words, more = kind_of(part), words_of(part), beyond(part)
        line = f"{'  ' * (len(way) - 1)}{kind}{f': {escaped(words)}' if words else ''}"
        out.append(" | ".join([line, *(f"{name} {escaped(said)}".strip() for name, said in (told_settings(window, part).items() if kind in KINDS else ())), *([f"(and {', '.join(more)})"] if more else [])]))
    return "\n".join(out)


# ---- one setting ----------------------------------------------------------------------------------------------
def named(window, part, name):
    """It is called so from now on, and what it does and begins with goes along"""
    name, old = str(name).strip(), part.get("id")
    if not NAME.fullmatch(name):
        raise ValueError(f"{name!r} can't be the name of a part: a letter first, then letters, digits and _, 32 at most.{NEEDS}")
    if names_in(window).get(name.lower()) not in (None, old):
        raise ValueError(f"Another part is called {name} already.{NEEDS}")
    part["id"] = name
    for what in ("does", "start"):
        if old and old in of(window, what):
            ours(window, what)[name] = ours(window, what).pop(old)
    if bound(part.get("value")) == old and old:
        part["value"] = {**part["value"], "bind": name}


def worded(window, part, words):
    kind = kind_of(part)
    where = KINDS[kind].words
    if not where:
        raise ValueError(f"A {kind} has no words.{NEEDS}")
    if hit := FILLED.fullmatch(words):
        part[where] = {"bind": hit[1]}
        return
    if FILLED.search(words) and kind not in ("long text", "input"):
        raise ValueError(f'What a script fills in stands alone, as "{{gold}}". Put the rest of {words!r} into a text beside it.{NEEDS}')
    if where == "elements":
        those = [one.strip() for one in re.split(r"[;\n]" if re.search(r"[;\n]", words) else ",", words) if one.strip()]
        if not those:
            raise ValueError(f"A {kind} needs what one can choose from: Ale, Mead, Water.{NEEDS}")
        part[where] = [[one, n] for n, one in enumerate(those)] if kind == "choice" else those
        if (start := of(window, "start").get(part.get("id"))) is not None and isinstance(start, int) and start >= len(those):
            ours(window, "start")[part["id"]] = 0
    elif kind in ("picture", "picture button"):
        name = words.strip().lower().rsplit(".", 1)[0] if re.search(r"\.(tga|dds|png|jpg|plt)$", words.strip(), re.I) else words.strip().lower()
        if not FILE.fullmatch(name):
            raise ValueError(f"{words!r} is no name of a picture: up to 16 letters, digits and _.{NEEDS}")
        part[where] = name
    else:
        if kind == "text" and "\n" in words:
            raise ValueError(f"A text has one line. A long text has several.{NEEDS}")
        part[where] = words


def put(window, part, name, said):
    """One setting of a part, by its name in WORDS_FOR"""
    kind = kind_of(part)
    form, off = KINDS.get(kind, Kind(kind)), str(said).strip().lower() in NOTHING
    if name in ("runs", "opens", "closes"):
        if kind not in PRESSED:
            raise ValueError(f"Nobody presses a {kind}, so it does nothing. A button does.{NEEDS}")
        does = ours(window, "does").setdefault(part["id"] if part.get("id") else (named(window, part, new_name(window, words_of(part) or kind)) or part["id"]), {})
        value = truth(said, "Closes") if name == "closes" else "" if off else str(said).strip().lower().removesuffix(ENDING).removesuffix(".nss")
        if value and name != "closes" and not FILE.fullmatch(value):
            raise ValueError(f"{said!r} is no name of a {'script' if name == 'runs' else 'window'}: up to 16 letters, digits and _.{NEEDS}")
        does.pop(name, None)
        if value:
            does[name] = value
        if not does:
            ours(window, "does").pop(part["id"])
    elif name == "name":
        named(window, part, said)
    elif name in ("width", "height"):
        part.pop(name, None)
        if not off and (size := number(said, name.capitalize())):
            part[name] = size
    elif name == "color":
        part.pop("foreground_color", None)
        if not off:
            part["foreground_color"] = hue(said)
    elif name == "tip":
        part.pop("tooltip", None)
        if not off:
            part["tooltip"] = str(said)
    elif name == "side" and kind in ("text", "picture"):
        if plain(said) not in SIDES and plain(said) != "center":
            raise ValueError(f"Side is left, middle or right, not {said!r}.{NEEDS}")
        part["text_halign" if kind == "text" else "image_halign"] = SIDES.get(plain(said), 0)
    elif name == "start" and kind == "bar":
        part["value"] = {"bind": hit[1]} if (hit := FILLED.fullmatch(str(said))) else number(str(said).strip().removesuffix("%"), "Filled", 0, 100) / 100
    elif name == "start" and starts(part):
        ours(window, "start")[starts(part)] = begins(part, kind, said)
    elif name in ("from", "to", "step") and kind == "slider":
        part[{"from": "min", "to": "max", "step": "step"}[name]] = int(number(said, name.capitalize(), 1 if name == "step" else -1000000, 1000000))
    elif name == "most" and kind == "input":
        part["max"] = int(number(said, "Most", 1, 65535))
    elif name == "lines" and kind == "input":
        part["multiline"] = truth(said, "Lines")
        if part["multiline"] and part.get("height") == form.high:
            part["height"] = 100.0
    elif name == "border" and "border" in form.also:
        part["border"] = truth(said, "Border")
    elif name == "across" and kind in ("options", "tabs"):
        part["direction"] = 0 if truth(said, "Across") else 1
        if kind == "options" and part["direction"] == 0:
            part["height"] = float(form.high)
    else:
        raise ValueError(f"A {kind} has no {name}.{NEEDS}")


def starts(part):
    """Under which name it is written what stands in it at the beginning, or "" if it is just its words"""
    form = KINDS.get(kind_of(part))
    return "" if not form else bound(part.get("value")) if form.first is not None else bound(part.get(form.words)) if form.words else ""


def begins(part, kind, said):
    """What stands in it when the window opens"""
    if kind in ("switch", "tick"):
        return truth(said, "Start")
    if kind == "color":
        return hue(said)
    if kind == "slider":
        return int(number(said, "Start", part["min"], part["max"]))
    if those := elements_of(part) if KINDS[kind].words == "elements" else None:
        hit = next((n for n, one in enumerate(those) if one.lower() == str(said).strip().lower()), None)
        if hit is None and not (str(said).strip().isdigit() and int(said) < len(those)):
            raise ValueError(f"{said!r} is none of {', '.join(those)}.{NEEDS}")
        return int(said) if hit is None else hit
    return str(said)


# ---- how large it has to be -----------------------------------------------------------------------------------
def needs(part):
    """(width, height) in points that it takes, about as the game reckons: a letter is 8 wide, and around each part 4 stay free"""
    kind = kind_of(part)
    inner = [needs(one) for one in below(part)]
    if kind == "row":
        wide, high = sum(w for w, _ in inner), max((h for _, h in inner), default=0)
    elif kind in ("column", "frame"):
        wide, high = max((w for w, _ in inner), default=0), sum(h for _, h in inner)
    else:
        words = max((len(one) for one in words_of(part).split("\n")), default=0)
        wide = {"text": 8 * words, "button": 8 * words + 24, "switch": 8 * words + 24, "tick": 8 * words + 30, "long text": 160, "picture": 60, "picture button": 40, "space": 0}.get(kind, 120)
        high = KINDS[kind].high if kind in KINDS else 100
    size = float(part.get("width") or wide), float(part.get("height") or high)
    return size if kind in ("row", "column") else (size[0] + 2 * AROUND, size[1] + 2 * AROUND)


def fitting(window):
    """The height of the whole window, with its bar"""
    return round(needs(window["root"])[1] + (TITLE_BAR if window.get("title") not in (False, None) else 0) + 2 * AROUND + 8)


# ---- a window -------------------------------------------------------------------------------------------------
def begun(start):
    title, wide, lines = STARTS[start]
    window = {"version": 1, "title": title, "root": {"type": "col", "label": None, "value": None, "children": []}, "geometry": {"x": -1.0, "y": -1.0, "w": float(wide), "h": 0.0}, "resizable": False, "collapsed": False, "closable": True,
              "transparent": False, "border": True, "accepts_input": True, "size_constraint": None, "edge_constraint": None, "font": ""}
    window["root"]["children"] = understood(window, lines)
    window["geometry"]["h"] = float(fitting(window))
    return window


def found(files, name):
    """The name of a window of the module, as its file has it, or None"""
    name = str(name).strip().lower().removesuffix(ENDING)
    return name if f"{name}{ENDING}" in files else None


def there(files):
    return sorted(name[:-4] for name in files if name.endswith(ENDING))


def file_name(name, files):
    name = re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower().removesuffix(ENDING)).strip("_")[:16].strip("_")
    if not name:
        raise ValueError(f"A window needs a name, such as board.{NEEDS}")
    return name


def scripts():
    return {f"{one}.{end}": (SCRIPTS / f"{one}.{end}").read_bytes() for one in (OPENS, HEARS) for end in ("nss", "ncs")}


def listed(files):
    """[[file, its title, a few words]] for the list of the module"""
    out = []
    for code in there(files):
        try:
            window = read(files[f"{code}{ENDING}"])
        except ValueError as err:
            out.append([f"{code}{ENDING}", code, str(err)])
            continue
        many = sum(kind_of(part) not in HOLD and kind_of(part) != "space" for _, part, _ in walked(window["root"]))
        out.append([f"{code}{ENDING}", titled(window) or code, f"{code}, {many} part{'s' * (many != 1)}"])
    return out


def offered(files, never=""):
    """[[its name, how a person knows it]] of all windows, for a list to choose from"""
    return [["", "(none)"], *([code, f"{title} ({code})" if title != code else code] for code, title in ((file[:-4], title) for file, title, _ in listed(files)) if code != never)]


def titled(window):
    title = window.get("title")
    return f"{{{bound(title)}}}" if bound(title) else str(title or "") if not isinstance(title, dict) else ""


def of_window(window, name, said):
    """One setting of the whole window -> whether it was one"""
    where, off = window.setdefault("geometry", {}) if not bound(window.get("geometry")) else None, str(said).strip().lower() in NOTHING
    ticks = {"canbemadelarger": "resizable", "resizable": "resizable", "resize": "resizable", "hasacross": "closable", "closable": "closable", "cross": "closable", "seethrough": "transparent", "transparent": "transparent", "border": "border"}
    if name in ("title", "heading"):
        window["title"] = {"bind": hit[1]} if (hit := FILLED.fullmatch(str(said))) else str(said) or False
    elif name in ticks:
        window[ticks[name]] = truth(said, name.capitalize())
    elif name in ("width", "height", "place") and where is None:
        raise ValueError(f"A script says where this window stands and how large it is.{NEEDS}")
    elif name in ("width", "height"):
        if name == "height" and str(said).strip() == "0":
            off = True
        if name == "width" and off:
            raise ValueError(f"Width is a number from 100 to 2000.{NEEDS}")
        where[name[0]] = fitting(window) if off or plain(said) == "auto" else number(said, name.capitalize(), 40 if name == "height" else 100, 2000)
    elif name == "place":
        if plain(said) in ("middle", "center", "mouse", "atthemouse"):
            where["x"] = where["y"] = MARGIN_OF_TITLE["mouse" if "mouse" in plain(said) else "middle"]
        elif hit := re.fullmatch(r"\s*(\d+)\s*[,x ]\s*(\d+)\s*", str(said)):
            where["x"], where["y"] = float(hit[1]), float(hit[2])
        else:
            raise ValueError(f"Place is middle, mouse, or how far from the left and from above, such as 40, 60. It isn't {said!r}.{NEEDS}")
    else:
        return False
    return True


def forgotten(window, part):
    """What a part that goes had to do and to begin with goes, too"""
    for one in (part, *(inner for _, inner, _ in walked(part))):
        for what in ("does", "start"):
            for key in {one.get("id"), starts(one)} - {None, ""}:
                of(window, what).pop(key, None)


def of_part(window, way, part, those, name, said):
    """One setting of a part -> what to say"""
    if name in ("remove", "delete"):
        if truth(said, "Remove"):
            forgotten(window, part)
            those.pop(next(n for n, one in enumerate(those) if one is part))
        return f"{short(window, part)} is gone"
    if name in ("add", "addbelow", "addbefore", "addinto"):
        new = understood(window, str(said))
        if not new:
            raise ValueError(f"Add needs a line, such as \"button: Close | closes\".{NEEDS}")
        into = kind_of(part) in HOLD and name in ("add", "addinto")
        if name == "addinto" and not into:
            raise ValueError(f"A {kind_of(part)} holds nothing. A row, a column or a frame does.{NEEDS}")
        if into and kind_of(part) == "frame" and len(below(part)) + len(new) > 1:
            if len(below(part)) != 1 or below(part)[0].get("type") != "col":
                part["children"] = [{"type": "col", "label": None, "value": None, "children": below(part)}]
            part = part["children"][0]
        spot = len(below(part)) if into else next(n for n, one in enumerate(those) if one is part) + (name != "addbefore")
        (part["children"] if into else those)[spot:spot] = new
        return f"{', '.join(short(window, one) for one in new)} {'is' if len(new) == 1 else 'are'} there at {way_of(window, new[0])}"
    if name == "move":
        at_, step = next(n for n, one in enumerate(those) if one is part), {"up": -1, "left": -1, "before": -1, "down": 1, "right": 1, "after": 1}.get(plain(said))
        if step is None:
            raise ValueError(f"Move is up or down, not {said!r}.{NEEDS}")
        if not 0 <= at_ + step < len(those):
            raise ValueError(f"It is the {'first' if step < 0 else 'last'} one there already.{NEEDS}")
        those[at_], those[at_ + step] = those[at_ + step], those[at_]
        return f"{short(window, part)} stands at {way_of(window, part)} now"
    if name in ("words", "choices", "picture", "text"):
        worded(window, part, str(said))
    elif name in MEANS:
        put(window, part, MEANS[name], said)
    else:
        raise ValueError(f"{name!r} is no setting of a part. There are: Words, {', '.join(one.capitalize() for one in WORDS_FOR)}, and Add, Move, Remove.{NEEDS}")
    return short(window, part)


def changed(files, what, values):
    """what: "board", or "board > 1.2" and "board > accept" for a part of it -> ({file: its new bytes}, [what was done], [files that go]). A ValueError changes nothing"""
    name, _, which = (part.strip() for part in str(what).partition(">"))
    values, told, gone = {plain(key): value for key, value in values.items()}, [], []
    if not name:
        raise ValueError(f"Which window? {'There are: ' + ', '.join(there(files)) if there(files) else 'There is none yet'}. \"window > board\" with {{\"New\": \"notice\"}} makes one.{NEEDS}")
    code = found(files, name)
    if code is None or "new" in values:
        if code is not None:
            raise ValueError(f"There is a window {code} already.{NEEDS}")
        start = plain(values.pop("new", "") if "new" in values else "" if values.keys() & {"content"} else "missing")
        if start == "missing":
            raise ValueError(f"There is no window {name!r}. {'There are: ' + ', '.join(there(files)) if there(files) else 'There is none yet'}. {{\"New\": \"notice\"}} makes it.{NEEDS}")
        start = "empty" if start in ("", *YES) else start
        if start not in STARTS:
            raise ValueError(f"A new window begins as one of: {', '.join(STARTS)}. Not as {start!r}.{NEEDS}")
        code, window = file_name(name, files), begun(start)
        if f"{code}{ENDING}" in files:
            raise ValueError(f"There is a window {code} already.{NEEDS}")
        told.append(f"New window {code}, which begins as a {start}" if start != "empty" else f"New window {code}")
    else:
        window = read(files[f"{code}{ENDING}"])
    fits = not bound(window.get("geometry")) and fitting(window) == round(float((window.get("geometry") or {}).get("h") or 0))  # then it grows with what is put in
    if which:
        way, part, those = at(window, which)
        for key, said in sorted(values.items(), key=lambda pair: pair[0] in ("move", "add", "addbelow", "addbefore", "addinto", "remove", "delete")):
            told.append(of_part(window, way, part, those, key, said))
    else:
        if any(plain(key) in ("remove", "delete") and truth(said, "Remove") for key, said in values.items()):
            if users := openers(files, code):
                raise ValueError(f"The window {code} is opened by {', '.join(users[:6])}. Take it from there first.{NEEDS}")
            return {}, [f"The window {code} is gone"], [f"{code}{ENDING}"]
        for key, said in values.items():
            if key == "content":
                if any(beyond(part) for _, part, _ in walked(window["root"])):
                    raise ValueError(f"The window {code} has parts that lines can't say, and they would be lost. Change its parts one by one.{NEEDS}")
                window["root"]["children"] = []
                window.pop("au", None)
                window["root"]["children"] = understood(window, str(said))
                told.append(f"{len([*walked(window['root'])])} parts")
            elif key in ("add", "addinto"):
                told.append(of_part(window, (), window["root"], [], "addinto", said))
            elif key in ("copyto", "copy"):
                new = file_name(said, files)
                if len(values) > 1:
                    raise ValueError(f'{{"Copy To": "its name"}} stands alone.{NEEDS}')
                if f"{new}{ENDING}" in files:
                    raise ValueError(f"There is a window {new} already.{NEEDS}")
                return {f"{new}{ENDING}": files[f"{code}{ENDING}"]}, [f"New window {new}, like {code}"], []
            elif key in ("name", "filename"):
                new = file_name(said, files)
                if new != code and f"{new}{ENDING}" in files:
                    raise ValueError(f"There is a window {new} already.{NEEDS}")
                if new != code and (users := openers(files, code)):
                    raise ValueError(f"The window {code} is opened by {', '.join(users[:6])}, and they know it by this name.{NEEDS}")
                if new != code and f"{code}{ENDING}" in files:
                    gone.append(f"{code}{ENDING}")
                code = new
                told.append(f"called {new}")
            elif of_window(window, key, said):
                told.append(f"{key.capitalize()} = {said}")
            else:
                raise ValueError(f"{key!r} is no setting of a window. There are: Title, Width, Height, Place, Has A Cross, Can Be Made Larger, Border, See Through, Content, Name, Add, Remove.{NEEDS}")
    if fits and (which or "height" not in values) and not bound(window.get("geometry")):
        window["geometry"]["h"] = float(fitting(window))
    told = [*dict.fromkeys(told), *doubts(window, code, files)]
    return {f"{code}{ENDING}": written(window), **{one: data for one, data in scripts().items() if files.get(one) != data}}, told, gone


def doubts(window, code, files):
    """What the builder should know"""
    out = []
    if not bound(window.get("geometry")) and (high := fitting(window)) > (has := float((window.get("geometry") or {}).get("h") or 0)) + 2:
        out.append(f"LOOK: all of it needs a height of about {high}, and the window has {has:g}. {{\"Height\": \"auto\"}} makes it fit")
    does = of(window, "does")
    idle = [short(window, part) for _, part, _ in walked(window["root"]) if kind_of(part) in ("button", "picture button") and not does.get(part.get("id"))]
    if idle:
        out.append(f"LOOK: nothing happens with {', '.join(idle[:4])} yet. {{\"Closes\": true}}, {{\"Opens\": \"another window\"}} or {{\"Runs\": \"a script\"}}")
    if not window.get("closable") and not any(one.get("closes") or one.get("opens") for one in does.values()):
        out.append("LOOK: nobody can close it: it has no cross, and no button closes it")
    for one in does.values():
        if (to := one.get("opens")) and to != code and f"{to}{ENDING}" not in files:
            out.append(f"LOOK: there is no window {to} yet")
        if (script := one.get("runs")) and f"{script}.nss" not in files and f"{script}.ncs" not in files:
            out.append(f"LOOK: there is no script {script} in the module yet")
    return out


def openers(files, code):
    """Who opens a window: things and places of the areas, other windows, lines of conversations"""
    code, out = code.lower(), []
    for name, data in files.items():
        if name.endswith(ENDING) and name != f"{code}{ENDING}":
            try:
                if any(str(one.get("opens", "")).lower() == code for one in of(read(data), "does").values()):
                    out.append(f"the window {name[:-4]}")
            except ValueError:
                continue
        elif name.endswith(".git"):
            for rows in (module_check.load_gff(data)[0].get(key, ()) for key in ("Placeable List", "TriggerList")):
                out += [f"{one.get('Tag') or 'a thing'} in {name[:-4]}" for one in rows if str(variables_of(one).get(HANGS, "")).lower() == code]
        elif name.endswith(".dlg") and HANGS.encode() in data:
            lines = module_check.load_gff(data)[0]
            if any(str(one.get("Key", "")) == HANGS and str(one.get("Value", "")).lower() == code for key in ("EntryList", "ReplyList") for line in lines.get(key, ()) for one in line.get("ActionParams", ())):
                out.append(f"the conversation {name[:-4]}")
    return out


def page(data, code):
    """For whoever draws it: {"title", "w", "h", "x", "y", "cross", "border", "through", "root": the parts, each with its way, kind, words and settings}"""
    window = read(data)
    does, start, at_ = of(window, "does"), of(window, "start"), window.get("geometry") if not bound(window.get("geometry")) else None

    def drawn(part, way):
        kind = kind_of(part)
        out = {"way": called(way), "kind": kind, "words": words_of(part), "name": part.get("id") or "", "w": part.get("width") or 0, "h": part.get("height") or 0, "color": hue_said(part.get("foreground_color")), "does": does.get(part.get("id")) or {},
               "tip": str(part.get("tooltip") or "") if not bound(part.get("tooltip")) else ""}
        if (first := start.get(starts(part))) is not None:
            out["start"] = hue_said(first) if kind == "color" else first
        elif kind == "bar" and not bound(part.get("value")):
            out["start"] = part.get("value")
        out |= {"those": elements_of(part)} if kind in KINDS and KINDS[kind].words == "elements" else {}
        out |= {name: part[key] for name, key in (("side", "text_halign"), ("pictureside", "image_halign"), ("fit", "image_aspect"), ("across", "direction"), ("border", "border"), ("low", "min"), ("high", "max"), ("lines", "multiline"), ("margin", "margin"), ("padding", "padding")) if part.get(key) is not None}
        return out | ({"below": [drawn(one, (*way, n)) for n, one in enumerate(below(part), 1)]} if "children" in part else {})
    return {"code": code, "title": titled(window), "bar": window.get("title") is not False, "w": (at_ or {}).get("w") or 400, "h": (at_ or {}).get("h") or fitting(window), "x": (at_ or {}).get("x", -1), "y": (at_ or {}).get("y", -1), "cross": window.get("closable") is not False,
            "border": window.get("border") is not False, "through": bool(window.get("transparent")) and not bound(window.get("transparent")), "needs": fitting(window), "root": drawn(window["root"], ())}


# ---- what stands at the right in our toolset ------------------------------------------------------------------
def field(label, kind, now, title="", note="", **more):
    return {"label": label, "kind": kind, "now": now, **({"title": title} if title else {}), **({"note": note} if note else {}), **more}


def size(label, now, title="", note=""):
    return field(label, "number", round(now or 0), title, note, low=0, high=2000, step=5)


def tabs(files, code, way=""):
    """{tab: [its fields]} of a window, or of one of its parts"""
    window = read(files[f"{code}{ENDING}"])
    where = window.get("geometry") if not bound(window.get("geometry")) and window.get("geometry") else {}
    if not way:
        x, y = where.get("x", -1), where.get("y", -1)
        place = "mouse" if x == -2 or x == -3 else "middle" if x < 0 else f"{x:g}, {y:g}"
        basic = [field("Title", "text", titled(window), note="What stands in its bar. Without any it has no bar."),
                 *([size("Width", where.get("w")), size("Height", where.get("h"), note=f"All that is in it takes about {fitting(window)}. 0 makes it fit."),
                    field("Place", "text", place, note='"middle" of the screen, at the "mouse", or how far from the left and from above, such as 40, 60.')] if where else []),
                 *(field(label, "tick", bool(window.get(key))) for label, key in (("Has A Cross", "closable"), ("Can Be Made Larger", "resizable"), ("Border", "border"), ("See Through", "transparent")) if not bound(window.get(key)))]
        return {"Basic": basic, "Who opens it": [field("Who opens it", "said", "\n".join(openers(files, code)) or "Nobody yet.", note='A sign that is used, or a trigger that somebody enters, has the field "Opens A Window". In a conversation the script au_window opens it, with the value AU_WINDOW and its name.')],
                "As lines": [field("Content", "long", outline(window), "All of it as lines", "What stands farther in lies in the row, column or frame above it.")]}
    _, part, _ = at(window, way)
    kind = kind_of(part)
    if kind not in KINDS:
        return {"Basic": [field("Kind", "said", f"A {kind}. It stays as it is: whoever made this window did it with another tool or a script.")]}
    form, does, settings = KINDS[kind], of(window, "does").get(part.get("id"), {}), told_settings(window, part)
    basic, looks = [], []
    if form.words:
        label, note = {"elements": ("Words", "What one can choose from, with a comma between two."), "picture": ("Words", "The name of a picture of the game, of a hak, or of the module.")}.get("elements" if form.words == "elements" else "picture" if "picture" in kind else "", ("Words", "" if kind in PRESSED else '"{gold}" alone: a script fills it in.'))
        basic.append(field(label, "long" if kind == "long text" else "text", words_of(part), {"picture": "Picture", "picture button": "Picture", "input": "Grey words in it"}.get(kind, "Choices" if form.words == "elements" else ""), note))
    if starts(part) or kind == "bar":
        title, first = "At the beginning", of(window, "start").get(starts(part), form.first)
        if kind in ("switch", "tick"):
            basic.append(field("Start", "tick", bool(first), "On at the beginning"))
        elif form.words == "elements":
            basic.append(field("Start", "list", settings.get("start") or next(iter(elements_of(part)), ""), title, rows=[[one, one] for one in elements_of(part)]))
        elif kind == "bar" and not bound(part.get("value")):
            basic.append(field("Start", "number", round(100 * float(part.get("value") or 0)), "How full it is", low=0, high=100, step=1))
        else:
            basic.append(field("Start", "text", hue_said(first) if kind == "color" else "" if first is None else str(first), title))
    if kind == "slider":
        basic += [field(label, "number", part.get(key) if isinstance(part.get(key), int) else 0, low=-1000000, high=1000000, step=1) for label, key in (("From", "min"), ("To", "max"), ("Step", "step"))]
    if kind == "input":
        basic += [field("Most", "number", int(part.get("max") or 0), "Letters at most", low=1, high=65535, step=1), field("Lines", "tick", bool(part.get("multiline")), "Several lines")]
    if kind in ("options", "tabs"):
        basic.append(field("Across", "tick", part.get("direction") == 0, "Beside each other"))
    if part.get("id") or form.words:
        used = "Under this name a script finds it." if kind not in PRESSED and form.first is None else "Under this name it is kept on the player what they typed or chose." if form.first is not None else ""
        basic.append(field("Name", "text", part.get("id") or "", note=used, most=32))
    pressed = [field("Closes", "tick", bool(does.get("closes")), "Closes the window"), field("Opens", "list", does.get("opens", ""), "Opens another window", rows=offered(files, "" if does.get("opens") == code else code)),
               field("Runs", "text", does.get("runs", ""), "Runs a script", "The player is OBJECT_SELF in it.", **{"from": "script"})] if kind in PRESSED else []
    if kind != "space" or part.get("width"):
        looks += [size("Width", part.get("width"), note="0: as wide as there is room."), size("Height", part.get("height"))]
    if kind == "space" and not looks:
        looks = [size("Width", 0, note="0: all the room that is left."), size("Height", 0)]
    if kind in ("text", "picture"):
        now = part.get("text_halign" if kind == "text" else "image_halign")
        looks.append(field("Side", "list", next((name for name, n in SIDES.items() if n == now), "middle"), rows=[[name, name.capitalize()] for name in ("left", "middle", "right")]))
    if kind not in (*HOLD, "space", "picture"):
        looks.append(field("Color", "text", settings.get("color", ""), note="Such as gold, or #c08040."))
    if "border" in form.also:
        looks.append(field("Border", "tick", bool(part.get("border"))))
    if kind not in HOLD and kind != "space" and not bound(part.get("tooltip")):
        looks.append(field("Tip", "text", str(part.get("tooltip") or ""), "What appears when the mouse is over it"))
    return {"Basic": basic[:1] + pressed + basic[1:], "Looks": looks}  # what a button does is the first question of whoever puts one in


FRAME = ("nui_windowh", "nui_header", "nui_button_n", "nui_button_h", "nui_button_a", "nui_checkbox_n", "nui_checkbox_x", "nui_radial_n", "nui_radial_x", "nui_shld_down", "nui_slider", "nui_progress", "nui_close")  # what the game draws them with


def pictured(its, stage, open_):
    """The same page with the pictures that belong to it, out of the user's own game and haks -> {name: where the page finds it}, and the letters of the game. stage: a scenes.Stage, open_(data, ending): a picture"""
    names, out = {*FRAME}, {}

    def those(part):
        if "picture" in part["kind"] and part["words"] and "{" not in part["words"]:
            names.add(part["words"].lower())
        for one in part.get("below", ()):
            those(one)
    those(its["root"])
    for name in names:
        for ending in ("tga", "dds"):
            if data := stage.data_of(f"{name}.{ending}"):
                try:
                    out[name] = stage.flat(open_(data, f".{ending}"), clear=True)
                    break
                except (ValueError, OSError):  # one that nobody can read stands there as an empty frame
                    continue
    return its | {"pictures": out, "letters": stage.letters("fnt_maintext.ttf")}


# ---- its words -------------------------------------------------------------------------------------------------
def texts(window):
    """[(what holds it, its place there, the text, the way to its part or "" for the window itself, what it is)] of all that a player reads in it"""
    out = [(window, "title", window.get("title"), "", "title")]
    for way, part, _ in walked(window["root"]):
        way, words = ".".join(map(str, way)), KINDS[kind_of(part)].words if kind_of(part) in KINDS and "picture" not in kind_of(part) else ""
        if words == "elements" and isinstance(part.get(words), list):
            out += [(one, 0, one[0], way, "choice") if isinstance(one, list) and one else (part[words], n, one, way, "choice") for n, one in enumerate(part[words])]
        elif words:
            out.append((part, words, part.get(words), way, "words"))
        out.append((part, "tooltip", part.get("tooltip"), way, "tip"))
    start = of(window, "start")
    out += [(start, name, text, "", f"{name} at the beginning") for name, text in start.items()]
    return [one for one in out if isinstance(one[2], str) and one[2]]


# ---- who opens it ---------------------------------------------------------------------------------------------
def opened_by(entry):
    """The window that a thing or a place opens, or "" """
    return str(variables_of(entry).get(HANGS, "") or "").lower()


def hang(kind, entry, title, said, files):
    """A thing opens a window when somebody uses it, a trigger when somebody steps in -> ({file: its bytes} that the module needs, [what to say])"""
    if kind not in EVENTS:
        raise ValueError(f"A window opens from a placeable that is used, or a trigger that is entered, not from a {kind}. In a conversation the script {OPENS} opens it, with the value {HANGS} = its name.{NEEDS}")
    event, off = EVENTS[kind], str(said or "").strip().lower() in NOTHING
    if off:
        was = taken_out(entry, event, OPENS)
        with_variables(entry, {HANGS: None})
        return {}, [f"{title} opens no window{' any more' if was else ''}"]
    if not (code := found(files, said)):
        raise ValueError(f"There is no window {said!r} in the module. {'There are: ' + ', '.join(there(files)) if there(files) else 'There is none yet'}.{NEEDS}")
    notes = []
    if kind == "placeable":
        from nwn import gff
        if entry.get("Static") or not entry.get("Useable"):
            entry |= {"Useable": gff.Byte(1), "Static": gff.Byte(0)}
            notes.append(f"{title} can be used now")
        if entry.get("HasInventory"):
            notes.append(f"LOOK: {title} has an inventory, and both open with one click")
    in_front(entry, event, OPENS)
    with_variables(entry, {HANGS: code})
    return {one: data for one, data in scripts().items() if files.get(one) != data}, [f"{title} opens the window {code}", *notes]
