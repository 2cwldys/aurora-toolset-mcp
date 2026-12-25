"""What tools were called before. Nobody has to know that a tool got another name: whoever calls the old one, a client, a local model or a script that was saved long ago, gets the answer of the new one. This
is the one place for it, and the old names stand in no list, so they cost no talk anything"""
from typing import NamedTuple


class Now(NamedTuple):
    tool: str
    called: dict = {}  # {an argument as it was called: as it is called now}
    brings: dict = {}  # values that the old tool had by itself, unless the call says otherwise


OLD = {"search_scripts": Now("look_up", {"text": "question"}, {"where": "game"})}


def today(name, given=None, tools=()):
    """-> (the name it has now, its arguments, one line that tells so, or "" if that is its name). tools: those that are there, for a new one may have taken an old name"""
    if name not in OLD or name in tools:
        return name, given, ""
    now = OLD[name]
    given = {**now.brings, **{now.called.get(one, one): value for one, value in (given or {}).items()}} if given is None or isinstance(given, dict) else given
    return now.tool, given, f"({name} is called {now.tool} now.)"
