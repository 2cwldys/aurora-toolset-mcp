"""The memory of a module: what this library brings along. chronicle.py keeps what was wished, made and decided in it, in a file of the user's own. The engine tells it about each step that is made
(shelf.MADE) and asks it when a module is opened (shelf.OPENED)"""
import chronicle
import shelf
from shelf import Library, bench

here = Library(__file__, "1.0", "what was wished, made and decided in a module, also in earlier talks",
               words=r"\b(?:yesterday|last (?:time|week|night)|earlier|so far|remember|what did (?:we|you|i)|where (?:were|did) we|still (?:open|to do|missing)|to ?do|story|decided)\b",
               start='When the user decides something for this module ("the cellar comes later", "no, never at night"): story(keep="their words").')
shelf.MADE.append(chronicle.made)
shelf.OPENED.append(chronicle.opened)


@here.tool(looks=True, doing="Looks into the story of the module")
def story(ask: str = "", keep: str = "") -> str:
    """What was wished, made and decided in the open module, also in earlier talks, and what is still open. ask: only what is about these words: "cellar". keep: what the user decided, in their words.

    keep="the cellar comes later" is told in each talk that opens this module, until keep="forget the cellar". It is for this module and what shall become of it. How all of their world looks and who lives
    there belongs into world(), and what they like everywhere into prefer.
    keep="wish: a dining hall with the king and his loyal servants" puts the user's own words above what was just made, or above what you make next. What is made is written down by itself."""
    module = bench.now().module
    return "\n".join(filter(None, (chronicle.kept(module, keep) if keep.strip() else "", chronicle.told(module, ask) if ask.strip() or not keep.strip() else "")))
