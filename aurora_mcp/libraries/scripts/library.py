"""Help with NWScript: every engine function and constant from the user's own nwscript.nss, our own notes in scriptbook/, and short hints after compiling"""
import re

import compiler
import entries
import lookup
import reference
import scriptdocs
import skills
import terrain
from shelf import Library, Place


def functions(text, haks, notes, data):
    return scriptdocs.ask(text, haks, notes, data / "scriptbook")


def in_game(text, where, haks, said, data):
    """A search in the game's scripts also says the signature of a function, and asks here when no script has the text"""
    if where != "game":
        return said
    try:
        engine = scriptdocs.load(haks)
        if not said:
            return f"No script of the game contains {text!r}. As a function:\n{scriptdocs.ask(text, haks, learned=data / 'scriptbook')}"
    except (ValueError, OSError):
        return said  # the search stands without the function file
    function = engine.functions.get(text.strip())
    return f"{function.signature}\n{said}" if function else said


def compiled(script, good, code, before, errors, data):
    return entries.after_compile(script, good, code, before, errors, scriptdocs.names(), data / "scriptbook")


def keep(text, data):
    """save_note("script TOPIC: ...") keeps a note of this library"""
    if script := re.match(r"\s*script\s+([^:]+):\s*(.+)", text, re.S):
        return entries.note(script[1], script[2], data / "scriptbook")


def passages(notes):
    return [lookup.Find(f"script note {note.name}", f'look_up("{note.name}", where="functions")', " ".join([*note.parts.get("Does", "").split(), *note.parts.get("Pitfalls", "").split()]), note.fields.get("words", "")) for note in notes]


def learned(haks, data):
    """The notes that were kept here. They are the user's, so they are read each time and lie in no other file"""
    return passages(entries.read(path.read_text("utf-8"), True) for path in sorted((data / "scriptbook").glob("*.md")))


def finds(haks, data):
    """What this library knows, for look_up: our notes and every engine function"""
    out = passages(entries.everything().values())
    try:
        out += [lookup.Find("function", f'look_up("{one.name}", where="functions")', f"{one.signature}: {one.summary}", " ".join(one.doc)[:300]) for one in scriptdocs.load(haks).functions.values()]
    except (ValueError, OSError):
        pass  # the notes stand without the function file
    return out


def goes_by(haks, data):
    """What finds depends on: our notes, and the nwscript.nss of these haks"""
    try:
        engine = terrain.sign_of("nwscript.nss", haks)
    except (ValueError, OSError):  # no game here
        engine = ()
    return [*entries.books, *engine]


def names(haks):
    """The functions and constants of the game, for a window in which somebody writes a script: [[name, how it is called, what it does]]"""
    engine = scriptdocs.load(haks)
    return [[one.name, one.signature, " ".join(line for line in one.doc if line)] for one in engine.functions.values()] + [[one.name, f"{one.kind} {one.name} = {one.value}", one.note] for one in engine.constants.values()]


here = Library(__file__, "1.0", "script help: every engine function and constant, our own notes with compiled examples, and hints after compiling",
               places={"functions": Place("", "", "", 'notes, engine functions and constants by name or plain words ("make a creature sit")', functions)})
compiler.NAMES.append(names)
compiler.HINTS.append(scriptdocs.hint)
compiler.AFTER.append(compiled)
reference.ALSO.append(in_game)
skills.KEEPERS.append(keep)
lookup.FINDS.append(lookup.Steady(finds, goes_by))
lookup.FINDS.append(learned)
lookup.ALIKE.append(scriptdocs.ALIKE)
