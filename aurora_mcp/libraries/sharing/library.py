"""Several people on one module: what this library brings along. sharing.py knows the words for it. What belongs to what, and how two versions become one, is the engine's exchange.py"""
import crew
import shelf
import sharing
from shelf import Library

here = Library(__file__, "1.0", "several people on the same module: work handed over in a pack, and theirs taken in",
               words=r"\b(?:hand (?:it |this |that )?over|pack (?:it|this|that|the|all|everything|my)\b|share|together with|co-?workers?|team|merge|who works where|(?:i|i'm|i am) work(?:ing)? on|(?:her|his|their) (?:version|work|pack|changes))\b",
               parts=[["a pack for somebody", r"\b(?:pack|hand)\b.*\bfor\b", "share_work(\"pack the harbor for Anna\")"]],
               settings={"my name": (r"[^\n<>|]{0,40}", "How you are called in what you hand over to others who work on the same module. Empty: without a name"),
                         "shared folder": (r"[^\n<>|]{0,300}", "A folder that all who work on the module reach, such as one in the network or a cloud folder: packs go there, and the list of who works where. Empty: none")},
               start='Several people on one module: share_work("pack the harbor for Anna"), and share_work("take in anna.zip") brings hers in. share_work("I work on the harbor") tells the others, once they share a folder.',
               traps={"share_work": "take in only shows what would come. What both changed is a question for the user: tell them both sides, then call it again with their answer: \"take in x.zip: theirs for 1\""},
               tries=[("pack the harbor for Anna, she works on the same module", {"a pack": lambda old, new: any(sharing.folder().glob("*.zip"))})])


@here.tool(doing="Shares the work: {what}", whole=True, looks=lambda given: not sharing.taking(given.get("what", "")), instead=lambda given: sharing.taking(given.get("what", ""))[:1])
def share_work(what: str):
    """Several people on one module: "pack the harbor for Anna", "take in bens.zip", "I work on the harbor".

    pack: areas, people, things, scripts, conversations by name, several with commas, "all since yesterday", "all since the last pack" or "everything". All they need comes along, also rows, models and texts
    of the user's own haks. The answer says what is missing, and what others made: the user has to ask them before it goes on to somebody.
    take in: the file of another. It is shown first, and nothing of the user's is replaced without their word. What only they changed comes in, what both changed is asked with a number, both sides beside each
    other: ask the user, then call it once more with their answer, "take in bens.zip: his for 1 and 3, mine for the rest". What nobody decides stays as the user has it.
    "I work on the harbor", "the harbor is done", "who works where": a small list in the folder that all of them share, prefer("shared folder", ...). Whoever changes something there is told about it.
    Names, tags and numbers that both used for different things get out of each other's way by themselves. If both take in the other's pack, both have the same in the end."""
    return sharing.taken_in(*sharing.taking(what)) if sharing.taking(what) else crew.said(what) or sharing.handed_over(what)


shelf.TAKEN.append(crew.taken)
shelf.OPENED.append(crew.opened)
