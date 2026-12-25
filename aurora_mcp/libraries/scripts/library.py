"""Help with NWScript: every engine function and constant from the user's own nwscript.nss, our own notes in scriptbook/, and short hints after compiling"""
import re

import compiler
import entries
import reference
import scriptdocs
import skills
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


here = Library(__file__, "1.0", "script help: every engine function and constant, our own notes with compiled examples, and hints after compiling",
               places={"functions": Place("", "", "", 'notes, engine functions and constants by name or plain words ("make a creature sit")', functions)})
compiler.HINTS.append(scriptdocs.hint)
compiler.AFTER.append(compiled)
reference.ALSO.append(in_game)
skills.KEEPERS.append(keep)
