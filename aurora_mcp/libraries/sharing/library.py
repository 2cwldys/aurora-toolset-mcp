"""Several people on one module, and friends who play it: what this library brings along. sharing.py and friends.py know the words for it. What belongs to what, and how two versions become one, is the engine's
exchange.py, and what NWSync takes is its nwsync.py"""
import crew
import friends
import gitfolder
import projects
import shelf
import sharing
from shelf import Library, bench

PLAYERS = r"(?![^.!?\n]*\bplayers?\b)"  # "pack it for my players" wants a release, and that is make_release
BEGINS = r"(?:^|[.!?,;:\n]\s*|\b(?:and|then|please|also|now|just|you|to)\s+)"  # before a verb: in "a pack of wolves waits for travelers" and "a sword in his hand" it is none

FRIENDS = r"(?:my |our |some |a |the |two |three )?(?:friends?|group|testers?)"

here = Library(__file__, "1.2", "several people on the same module: work handed over in a pack or a folder for git, and theirs taken in; and friends who play it on a server and get its haks by themselves (NWSync)",
               words=rf"\b(?:hand (?:(?:it|this|that|(?:the|my|our) (?:\w+ )?\w+|\w+) )?over|pack (?:it|this|that|the|all|everything|my)\b{PLAYERS}|share\b{PLAYERS}|work\w* together|"
                     r"together with (?:me|us|my|others?|(?:a|two|three|some) (?:friends?|others?)|somebody|someone)|co-?workers?|team|merge|who works where|(?:i|i'm|i am) work(?:ing)? on|"
                     rf"(?:her|his|their) (?:version|work|pack|changes)|(?:for|with|into|use|in) git(?:hub)?|git(?:hub)? (?:repo\w*|folder)|nwsync|delta ?patcher|(?:let|so(?: that)?|can) {FRIENDS} (?:can )?(?:play|test|try|join)|(?:play|test|try)\w*(?: \w+){{0,4}} (?:with|together with) {FRIENDS})\b",
               parts=[["a pack for somebody", rf"{BEGINS}(?:pack (?!of\b)[^.!?\n]*\bfor\b{PLAYERS}|hand [^.!?\n]*\bover\b)", "share_work(\"pack the harbor for Anna\")"]],
               settings={"my name": (r"[^\n<>|]{0,40}", "How you are called in what you hand over to others who work on the same module. Empty: without a name"),
                         "shared folder": (r"[^\n<>|]{0,300}", "A folder that all who work on the module reach, such as one in the network or a cloud folder: packs go there, and the list of who works where. Empty: none")},
               start='Several people on one module: share_work("pack the harbor for Anna"), and share_work("take in anna.zip") brings hers in. share_work("I work on the harbor") tells the others, once they share a folder. With git: share_work("save as a folder for git"), share_work("take in the folder"). Friends who only play it: play_with_friends("let my friends play this").',
               traps={"share_work": "take in only shows what would come. What both changed is a question for the user: tell them both sides, then call it again with their answer: \"take in x.zip: theirs for 1\""},
               tries=[("let my friends play this, they shall get the haks by themselves", {"a folder for NWSync": lambda old, new: any((friends.allowed.WORKSPACE / "nwsync").glob("*/latest"))}),
                      ("pack the harbor for Anna, she works on the same module", {"a pack": lambda old, new: any(sharing.folder().glob("*.zip"))})])


@here.tool(doing="Shares the work: {what}", whole=True, looks=lambda given: gitfolder.meant(given.get("what", "")) in ("save", "new") or not (gitfolder.meant(given.get("what", "")) or sharing.taking(given.get("what", ""))), instead=lambda given: sharing.pack_of(given.get("what", "")),
           places=lambda given: gitfolder.places(given.get("what", "")) or sharing.places(given.get("what", "")))
def share_work(what: str):
    """Several people on one module: "pack the harbor for Anna", "take in bens.zip", "I work on the harbor".

    pack: areas, people, things, scripts, conversations by name, several with commas, "all since yesterday", "all since the last pack" or "everything". All they need comes along, also rows, models and texts
    of the user's own haks. The answer says what is missing, and what others made: the user has to ask them before it goes on to somebody.
    take in: the file of another. It is shown first, and nothing of the user's is replaced without their word. What only they changed comes in, what both changed is asked with a number, both sides beside each
    other: ask the user, then call it once more with their answer, "take in bens.zip: his for 1 and 3, mine for the rest". What nobody decides stays as the user has it.
    "I work on the harbor", "the harbor is done", "who works where": a small list in the folder that all of them share, prefer("shared folder", ...). Whoever changes something there is told about it.
    Names, tags and numbers that both used for different things get out of each other's way by themselves. If both take in the other's pack, both have the same in the end.
    With git: "save as a folder for git" (or "for git into D:\\repo"), a text file for each thing. "take in the folder" after the user has fetched. "make a module inn from the folder D:\\repo". You never commit."""
    if folder := gitfolder.said(what):
        return folder
    return sharing.taken_in(*sharing.taking(what)) if sharing.taking(what) else crew.said(what) or sharing.handed_over(what)


@here.tool(doing="Gets it ready for friends: {what}", beside=True)
def play_with_friends(what: str):
    """Friends get your haks by themselves on a server (NWSync).

    what, in the user's words: "let my friends play this", "my address is https://files.example.org/inn".

    Writes the folder for the web space, reads it back, and says step by step what is left for the user: where it goes, and how the server is started. It starts and sends nothing. Save first.
    "It doesn't work": looks the folder over and says what to try. "Clean it up": what only older lists named goes. "with DeltaPatcher", for those who don't want NWSync or can't get it to work: prepares that way instead.
    To play alone they need no server: make_release packs a .zip."""
    return friends.answer(what, bench.saved_one(""))


shelf.TAKEN.append(crew.taken)
shelf.OPENED.append(crew.opened)
shelf.CREW.append(crew.shown)
projects.USES.append({"nasher": "share_work(\"save as a folder for git\") writes a nasher project, nasher.cfg and all, and reads one", "deltapatcher": "play_with_friends(\"with DeltaPatcher\")"})
