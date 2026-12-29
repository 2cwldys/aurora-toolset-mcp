"""What people say becomes text in the box in which they would type it. The microphone beside such a box (previewer/page/speak.js) records only between two presses, and the recording comes here, whichever server its page
has. Hex writes it down on this computer (tools/extra_hex.py), and the recording is deleted at once. The words stand in the box, where they are read and changed: nothing is ever sent by itself.

    state()             whether the microphone is there, whether Hex is, and what the page says about fetching it
    heard(data, kind)   a recording -> what is said in it
    chosen("on")        the user has pressed a button about it: "on" fetches Hex if it isn't here, "later" is a not now, "off" takes the microphones away
    leaves("leave")     the user has said that Hex itself shall go: its own uninstaller opens. "leave-all": and what it has gathered goes, too
    answer(way, ..)     all four for a server in Python: what it gives its page
    told()              a line for the terminal of a local agent, and asked_for(words) what its command /speak says

    python dictation.py state|on|later|off|leave|leave-all|fetch|goes, or heard KIND with the recording on stdin      the same for a server in JavaScript, see previewer/dictation.mjs: it prints JSON

Who holds the key of Hex itself needs none of this: Hex types wherever the cursor is. Engine."""
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import allowed
import fetching
import settings
import shelf
from shelf import Offer

SETTING = "voice input"
EAR = fetching.Fetched("hex", net="")  # only the user's own hand begins it, see BY_HAND
KINDS = {"audio/webm": ".webm", "audio/ogg": ".ogg", "audio/mp4": ".m4a", "audio/wav": ".wav"}  # what browsers record. Hex reads all of them
MOST = 6 * 2**20  # bytes of a recording: two minutes are half a megabyte
STALE, REMEMBERED = 90, 900  # seconds after which a fetch that says nothing was cut off, and for which what went wrong is told
BUSY = "It is on its way already."
ANSWERS = ("on", "later", "off")  # what somebody can press when they are asked
LEAVES = ("leave", "leave-all")  # and when they want Hex to go
settings.KNOWN[SETTING] = ({"ask": "a microphone stands beside each box in which you say what you want. If Hex isn't here yet, the page asks you once whether it shall be fetched", "on": "the same, and Hex is fetched",
                            "later": "the microphone is there, and asks only when you press it", "off": "no microphone, and no question about it"}, "Speaking instead of typing: Hex writes down what you say, on this computer. The switch Voice input on the preview page changes this, too")
BY_HAND = ("Hex isn't here yet, and only the user fetches it, for it puts itself into Windows: they press the microphone beside a box, or the switch Voice input on the preview page, or they double-click "
           "tools\\install_hex.cmd. Each says first what comes and how large it is. Never start it yourself.")


STAYS = ("Hex itself stays on the computer, and its key works in every other program. If the user wants it gone, they do that themselves: a right-click on the microphone, the options of our own toolset, /speak remove in the "
         "window of the local agent, or Windows' own list of apps.")


def by_hand(what, choice):
    """What an agent hears that has turned it on for the user if Hex isn't here yet, or off if it is, or """""
    if (what.strip().lower(), choice.strip().lower()) == (SETTING, "off"):
        return STAYS if EAR.it.installed() else ""
    return "" if (what.strip().lower(), choice.strip().lower()) != (SETTING, "on") or EAR.it.installed() else EAR.it.unfit() or BY_HAND


def wanted(tool, given):
    """shelf.Offer.then: they used the switch on the page, and it says what is fetched"""
    return f"The user has turned voice input on. {begins()} There is nothing to do for you: what they say comes to you as if they had typed it."


shelf.OFFERS.append(Offer(SETTING, "Voice input", "A microphone beside each box: what you say is written down on your computer by Hex, and you send it yourself. For the first time Hex is fetched, 35 MB.",
                          lambda tool, given: "", "Yes, fetch it", wanted))  # no card beside a preview: the page asks at the microphone, see speak.js


# ---- whether it is here ----------------------------------------------------------------------------------------------------------
def coming():
    return EAR.it.home / "coming.json"


def on_its_way():
    """{"words": how far it is} or {"trouble": why it didn't come}, or {}"""
    try:
        said = json.loads(coming().read_text("utf-8"))
        return said if time.time() - said["at"] < (REMEMBERED if said.get("trouble") else STALE) else {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def keeps(**said):
    """How far the fetching is, for all who ask, each in a program of its own"""
    file = coming()
    file.parent.mkdir(parents=True, exist_ok=True)
    part = file.with_suffix(f".{os.getpid()}.partial")
    part.write_text(json.dumps({"at": time.time(), **said}), "utf-8")
    with contextlib.suppress(PermissionError):  # somebody reads it just now, and the next word comes in a moment
        part.replace(file)
    part.unlink(missing_ok=True)


def state():
    """What a page needs to know. offer: what it says before anything is fetched, "" if there is nothing to fetch. asks: nobody has answered that yet, so the page asks by itself, once"""
    way, it = on_its_way(), EAR.it  # first how far it is: when it arrives between these two looks, it is here, and not lost
    if (here := it.installed()) and not way.get("leaves"):
        way = {}
    choice = settings.of(SETTING)
    return {"tip": tip(here), "leaves": bool(way.get("leaves")), "leave": going() if here else [], "gathered": it.gathers() if here else "", "choice": choice, "here": here, "asks": choice == "ask" and not (here or it.unfit() or way), "unfit": it.unfit(), "coming": way.get("words", ""), "trouble": way.get("trouble", ""), "ready": it.pinned["ready"],
            "offer": "" if here or it.unfit() else "Press the microphone and speak: what you say stands in the box as text. You read it, change it, and send it yourself.\n"
            f"For that {it.told()}."}


def tip(here):
    """What the microphone says when the mouse rests on it"""
    if here:
        return "Speak instead of typing. Press, speak, press once more: then you read it here before you send it. With the right button of the mouse you can remove Hex"
    if EAR.it.unfit():
        return "Speak instead of typing. For that it needs Hex: press, and you read how it comes to this computer"
    return f"Speak instead of typing. For that it needs Hex, {EAR.it.costs()}, and its speech model of {EAR.it.model()}: press, and you are asked before anything is fetched"


def going():
    """What the page says before Hex goes: lines. The last one is only there if nothing here can open its uninstaller"""
    version = EAR.it.version()
    return [f"Hex{f' {version}' if version else ''} writes down what you say, here and in every other program in which you hold its key. Without it you type as before, and you can fetch it again whenever you like.",
            "Its own uninstaller opens, and you go through it." if EAR.it.uninstaller() else f"{EAR.it.by_windows()}."]


def told():
    """For the terminal of a local agent, where Hex itself types what is said: one line, or \"\""""
    choice = settings.of(SETTING)
    if choice == "off":
        return ""
    if EAR.it.installed():
        return "You can speak, too: hold the key of Hex, and what you say lands in this line. Enter sends it."
    return "" if choice == "on" and on_its_way() else "You can speak instead of typing: /speak says how."


def asked_for(words=""):
    """What /speak of a local agent answers. "yes" fetches Hex: the user has written it themselves, after they read what comes. "on" and "off" are for the microphones of all windows"""
    word = " ".join(words.lower().split())
    if word in ("remove", "remove yes", "remove all"):
        if not EAR.it.installed():
            return "Hex isn't here, so there is nothing to remove."
        if word == "remove" or not EAR.it.uninstaller():
            size = EAR.it.gathers()
            return "\n".join([*going(), *(["/speak remove yes opens it." + (f" /speak remove all deletes what Hex has gathered, too, {size}: its speech model, its settings and its history." if size else "")] if EAR.it.uninstaller() else [])])
        return leaves("leave-all" if word == "remove all" else "leave")
    if word == "off":
        settings.put(SETTING, "off")
        return "No microphone in the windows any more, and no word about it. /speak on brings it back. The key of Hex is its own: that one works as long as Hex is open."
    if word in ("on", "yes"):
        settings.put(SETTING, "on")
    if not EAR.it.installed():
        if word == "yes":
            return begins()
        if said := EAR.it.unfit() or on_its_way().get("words"):
            return f"{said.rstrip('.')}."
        trouble = on_its_way().get("trouble", "")
        return (f"The last try went wrong: {trouble}\n" if trouble else "") + f"You can speak instead of typing. For that {EAR.it.told()}.\n/speak yes fetches it. /speak off, and nobody speaks of it again."
    if (way := on_its_way()).get("leaves") and way.get("words"):
        return f"{way['words']}."
    says = EAR.it.says()
    return ("Hold the key of Hex and speak, here or in any other program: what you say lands where the cursor is, and Enter sends it. You can do that while your agent works, too.\n"
            + (f"Hex says of itself: {says}" if says else "Hex gives no answer just now. Its key only works while Hex is open.") + "\nWhich key that is stands in the settings of Hex. /speak remove takes Hex away again.")


# ---- getting it --------------------------------------------------------------------------------------------------------------------
def begins():
    """The user has pressed the button that says what is fetched. It goes on in a program of its own, whoever ends meanwhile, and every page sees how far it is -> what to tell them"""
    if EAR.it.installed():
        return "Hex is here."
    if why := EAR.it.unfit():
        return why
    if on_its_way().get("words"):
        return BUSY
    keeps(words="Hex is being fetched")
    alone("fetch")
    return f"Hex is being fetched, {EAR.it.costs()}. Then its own setup opens on this computer, and the user goes through it."


def alone(*words):
    """This file in a program of its own, that nobody sees"""
    subprocess.Popen([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), *words], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def leaves(word):
    """The user has pressed the button that says what goes -> what to tell them. Like begins it goes on by itself"""
    if not EAR.it.installed():
        return "Hex isn't here."
    if on_its_way().get("words"):
        return BUSY
    keeps(words="The uninstaller of Hex opens", leaves=True)
    alone("goes", word)
    return "The uninstaller of Hex opens on this computer: go through it."


def fetches(does=None, **more):
    """The program of begins, and of leaves: does(tells) is what takes a while"""
    last = [0.0]

    def tells(name, done, size, *words):
        if time.monotonic() - last[0] > 0.9 or done == size:
            last[0] = time.monotonic()
            keeps(words=f"{name} {' '.join(words)}" if words else f"Hex is being fetched: {done / 1e6:.0f} of {size / 1e6:.0f} MB", **more)
    try:
        does(tells) if does else EAR.it.install(tells=tells)
    except Exception as err:  # whatever it is, the page tells it
        keeps(trouble=str(err) or type(err).__name__, **more)
        return
    if more.get("leaves") and settings.of(SETTING) in ("ask", "on"):
        settings.put(SETTING, "later")  # who has just removed it isn't asked at once whether they want it
    coming().parent.mkdir(parents=True, exist_ok=True)
    coming().unlink(missing_ok=True)
    with contextlib.suppress(OSError):
        coming().parent.rmdir()


def chosen(choice):
    """The user has pressed a button about it, themselves -> state()"""
    settings.put(SETTING, choice)
    if choice == "on":
        begins()
    return state()


# ---- what is said --------------------------------------------------------------------------------------------------------------------
def heard(data, kind):
    """A recording of a page -> its words. The file is gone again whatever came of it"""
    ending = KINDS.get(kind.partition(";")[0].strip().lower())
    if not ending or not 0 < len(data) <= MOST:
        raise ValueError("That is no recording that can be written down here. Nothing was kept of it.")
    allowed.TEMP.mkdir(parents=True, exist_ok=True)
    swept(allowed.TEMP)
    with tempfile.TemporaryDirectory(prefix="spoken_", dir=allowed.TEMP, ignore_cleanup_errors=True) as own:
        (file := Path(own) / f"spoken{ending}").write_bytes(data)
        try:
            return EAR.it.write_down(file)
        finally:
            for _ in range(20):  # a program that was stopped holds it for a moment
                with contextlib.suppress(OSError):
                    file.unlink(missing_ok=True)
                    break
                time.sleep(0.1)


def swept(folder):
    """What a program left behind that was ended in the middle: nobody's voice stays here"""
    for old in folder.glob("spoken_*"):
        with contextlib.suppress(OSError):
            if time.time() - old.stat().st_mtime > 600:
                for file in old.glob("*"):
                    file.unlink()
                old.rmdir()


def answer(way=(), kind="", data=None):
    """What a server gives its page for speak/WAY: chosen, heard for a recording, else state, and in "trouble" what went wrong"""
    try:
        if way and way[0] in LEAVES:
            leaves(way[0])
            return state()
        return chosen(way[0]) if way and way[0] in ANSWERS else {"text": heard(data, kind)} if data is not None else state()
    except Exception as err:  # the page says it, and one can type as before
        return {"trouble": str(err) or type(err).__name__}


def main(argv):
    if argv[:1] == ["fetch"]:
        fetches()
        return
    if argv[:1] == ["goes"]:
        fetches(lambda tells: EAR.it.takes_away(tells, argv[1:] == ["leave-all"]), leaves=True)
        return
    said = answer(kind=argv[1], data=sys.stdin.buffer.read(MOST + 1)) if argv[:1] == ["heard"] and len(argv) > 1 else answer(argv)
    sys.stdout.buffer.write(json.dumps(said, ensure_ascii=False).encode())


if __name__ == "__main__":
    main(sys.argv[1:])
