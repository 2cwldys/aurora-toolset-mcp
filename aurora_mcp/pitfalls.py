"""What goes wrong in the toolset, what it means and what helps. The toolset trips over faults of its own now and then and says so in a box, such as "Access violation at
address 004F0685 in module 'nwtoolset.exe'. Read of address 000005B8." Here is what such a box means, by its type and by the place in the program, and a logbook of all that
came up on this computer: what was being done, and what helped. A fault that nobody knows here is looked up in the public lists of the game's makers and players, if the user
allows that. The boxes themselves are closed by heal() in background.py. What people should know is in guides/pitfalls.md."""
import bisect
import html
import json
import re
import struct
import threading
import time
import urllib.parse
from typing import NamedTuple

import slips

VIOLATION = re.compile(r"access violation at address\s+([0-9a-f]{6,16})(?:\s+in module\s+'([^']*)')?[.\s]*(?:(read|write|execut\w*) of address\s+([0-9a-f]{6,16}))?", re.I)
GRAPHICS = re.compile(r"^(opengl32|nvoglv|nvd3d|atiogl|atio6|atig|amd|ig\w*icd|igd|d3d|dxgi|libgl)", re.I)
MARKS = {"FEEEFEEE": "memory that Windows has taken back", "BAADF00D": "memory nobody has written to yet", "CDCDCDCD": "memory nobody has written to yet", "DDDDDDDD": "memory that was given back",
         "80808080": "an object that was thrown away", "FFFFFFFF": "the answer \"there is none\", taken for a place"}
ENDS = {0xC0000005: "an access violation nobody caught", 0xC0000374: "damaged memory", 0xC0000409: "damaged memory", 0xC00000FD: "a full stack", 0xC0000017: "no memory left", 1: "somebody stopped it"}


class Covered(RuntimeError):
    """Nothing was done, for another window lies over the one that was meant"""


class Type(NamedTuple):
    name: str
    looks: str  # how one knows it
    means: str
    helps: str
    closes: bool = True  # whether the box is closed and the work goes on


TYPES = {
    "nothing there": Type("nothing there", "Access violation, Read of a small address, below 00010000",
                          "It reached for something that isn't there (any more): a window, an area or an object that was closed, replaced or never opened. The small number is only a place inside of it. "
                          "Nothing is damaged.", "Close it and go on. What it was doing is cut off, so look whether that is done, and do it again if not."),
    "thrown away": Type("thrown away", "Access violation, Read of any other address, or \"Invalid pointer operation\"",
                        "It looked at something it had thrown away before. Once is harmless.", "Close it, look whether the last step is done, and save. If it comes again, start the toolset anew."),
    "damage": Type("damage", "Access violation at address 00000000, or with Write or Execution; \"Pure virtual function called\"; a full stack",
                   "It called or wrote something that is torn down already. From then on its memory can't be trusted, and more such faults follow.",
                   "Nothing is saved any more. The toolset is stopped and started again with the module as it was saved last.", False),
    "graphics": Type("graphics", "Access violation in the graphics driver, such as nvoglv32.dll or atioglxx.dll",
                     "The driver of the graphics card stumbled while an area or a model was drawn.",
                     "Close it and go on. If it comes again at the same area: a model or texture there is broken, or the driver is to be renewed."),
    "list": Type("list", "\"List index out of bounds\", \"Range check error\"", "It took a row of a list that isn't there: the list became shorter, or nothing was chosen.",
                 "Close it, look at the list, choose again."),
    "window": Type("window", "\"Cannot focus a disabled or invisible window\", \"has no parent window\"", "It wanted to go to a window or box that isn't visible now.", "Close it and go on."),
    "number": Type("number", "\"Floating point ...\", \"Division by zero\"", "It calculated with a size or turn of zero, or one that is far too large.",
                   "Close it. Look at the size, turn and place of what was worked on last."),
    "unknown": Type("unknown", "\"External exception E06D7363\", \"EEFFACE\", \"Abstract Error\"", "A part of it gave up without saying why, mostly a file it couldn't read.",
                    "Close it, look whether the last step is done. If it comes again at the same file, that one is broken."),
    "ended": Type("ended", "The toolset is gone, without a message", "It ended by itself. What was saved is whole, what came after that is gone.",
                  "open_module starts it again. Then do again what came after the last save.", False),
    "full": Type("full", "\"Out of memory\", \"Out of system resources\"", "It is an old 32-bit program and can't have more than 2 GB: very many or very large textures, models and areas are open.",
                 "Save, then close_toolset and open_module. Open fewer areas at a time.", False),
}
OTHERS = (  # beginnings of other boxes, as programs built with Borland's tools have them
    ("list", r"(list|grid|string|argument|item|tab) index out of|range check error|index out of bounds"),
    ("thrown away", r"invalid pointer operation|invalid class typecast|interface not supported"),
    ("window", r"cannot focus a disabled|control '.*' has no parent|cannot make a visible window|canvas does not allow|the handle is invalid|invalid window handle|cannot change visible"),
    ("number", r"(invalid )?floating point|division by zero|integer overflow"),
    ("damage", r"stack overflow|privileged instruction|external exception c0000(005|01d|0fd|374)|pure virtual (function|method)"),
    ("unknown", r"external exception|abstract error|unexpected error|abnormal program termination|unhandled exception"),
    ("full", r"out of (system )?(memory|resources)|not enough (storage|memory|quota)|insufficient (memory|resources)"),
)


class Fault(NamedTuple):
    words: str
    type: str
    address: str = ""  # where in the program, as it is written in the box
    module: str = ""
    target: str = ""  # what it reached for

    @property
    def sign(self):
        """The same for the same fault"""
        return f"{self.module.lower()} {self.address}" if self.address else re.sub(r"\d+", "#", self.words)[:80]


def read(words):
    """-> the Fault that a box tells of, or None if it is an ordinary question or message"""
    words = " ".join(str(words or "").split())
    if hit := VIOLATION.search(words):
        address, module, way, target = (part or "" for part in hit.groups())
        if GRAPHICS.search(module):
            kind = "graphics"
        elif way[:1].lower() in ("w", "e") or int(address, 16) < 0x10000:  # it wrote, or went on at a place without any program
            kind = "damage"
        else:
            kind = "nothing there" if target and int(target, 16) < 0x10000 else "thrown away"
        worse = next((one.type for one in CAUSES if one.type and re.search(one.says, words, re.I)), None)
        return Fault(words, worse or kind, address.upper(), module, target.upper())
    for kind, looks in OTHERS:
        if re.match(looks, words, re.I):
            return Fault(words, kind)
    return None


# ---- causes ---------------------------------------------------------------------------------------------------------
TRACKER, ERRORS = "https://github.com/Beamdog/nwn-issues/issues/", "https://nwn.wiki/x/Q4NGAg"  # the list of the game's makers, and "Common Errors and Their Causes"


class Cause(NamedTuple):
    box: str  # what the toolset says, for people
    says: str  # how the message looks
    at: str  # what was being done, or where in the toolset it happened, or "" for anything
    why: str
    helps: str
    source: str = ""
    sure: bool = False  # whether it is known, or only what it often is
    type: str = ""  # if it is worse than it looks


CAUSES = (  # the first that fits. Addresses are those of the toolset 8193.37-17
    Cause("at 00453EF9, with a cloak in the creature window", r"address 00453EF9", "", "it draws somebody with a cloak in the creature window", "Nothing is lost. Go on", "", True),
    Cause("at 004F0685, after importing an area", r"address 004F0685", "", "an area was imported in place of the only one that was open, after that one was closed: the toolset then loads it into a view that is gone",
          "The import is taken in all the same. To avoid it keep another area open meanwhile", "", True),
    Cause("at 00A8E844, 00A8E912, 00A4FBF3 or 00671C78", r"address (00A8E[89]\w\w|00A4FBF3|00671C78)", "", "the area that holds the start location was closed or replaced since the toolset was started. The start location goes with it, but the toolset "
          "still holds on to it", "Place the start location in another open area before, as set_properties with \"Size\" does, and put it back afterwards", TRACKER + "709", True, "damage"),
    Cause("at 00000000, or \"Pure virtual function called\", after an area was closed", r"address 00000000|pure virtual", r"start ?location|\bclose\b|import", "the area that holds the start location was closed or replaced since the toolset was started. The start location goes with it, "
          "but the toolset still holds on to it", "Place the start location in another open area before, as set_properties with \"Size\" does, and put it back afterwards", TRACKER + "709", True),
    Cause("\"Pure virtual function called\", also at soft_oal.dll", r"pure virtual|soft_oal", "", "a material file (.mtr) of a hak names a texture with more than 16 characters", "check_haks finds it. Shorten the name", ERRORS),
    Cause("\"External exception\" or EEFFACE, in the list of appearances", r"external exception|eefface", r"creature|appearance", "the long list of appearances was gone through quickly: each model stays in the toolset's memory until that is full",
          "Choose the appearance by its name. Save, and start the toolset anew", TRACKER + "369"),
    Cause("\"External exception\" or EEFFACE, anywhere else", r"external exception|eefface", "", "a hak is broken, a material file (.mtr) names a texture with more than 16 characters, or another program draws over the toolset",
          "check_haks looks at them. Turn overlays such as Discord's off", ERRORS),
    Cause("\"List index out of bounds\", when an area is opened", r"list index out", r"choose areas|\btab\b|opening", "the area uses a tileset that the module's haks don't have any more, or one with less tiles than the area needs",
          "check_haks says whether the module's haks are there and whole", ERRORS),
    Cause("\"Range check error\", or at 00A69595", r"range check|address 00A69595", "", "the .set file of a tileset counts wrongly: [TILES] or [GROUPS] says another number than there are, or a tile's number is left out or there twice",
          "check_haks says where", ERRORS),
    Cause("in module 'nvoglv32.dll'", r"in module '(nvog|nvoglv)", "", "NVIDIA's driver with \"Threaded Optimization\", or a creature whose class or appearance was moved to another row of its .2da file",
          "In the NVIDIA Control Panel under 3D Settings, Program Settings, choose nwtoolset.exe and turn Threaded Optimization off", ERRORS),
    Cause("Read of address 0000..., with a tile or a feature", r"read of address 0000", r"terrain|feature|group|tile", "the .set file names a model that is missing or misspelled, or the model's walk mesh reaches beyond its 10 x 10 m, or it has more than 10,000 faces",
          "check_haks looks for all of them", ERRORS),
    Cause("Read of address 0000..., in Tile Properties", r"read of address 0000", r"TdlgTileProperties", "lines were added to lightcolor.2da", "Take them out again", ERRORS),
    Cause("Read of address 0000..., in Item Properties", r"read of address 0000", r"TdlgItemEdit", "a row of baseitems.2da has more cells than the table has columns, for two lines have become one", "check_haks finds it", ERRORS),
    Cause("Read of address 0000..., in Creature Properties", r"read of address 0000", r"TdlgCreatureEdit", "the model of that appearance is missing. That is harmless", "Choose another appearance, or put the model into a hak", ERRORS),
    Cause("\"Domain error\", \"Floating point ...\", \"Division by zero\"", r"domain error|floating point|division by zero", "", "a model or a .set file has impossible numbers", "check_haks looks for some of them", TRACKER + "236"),
    Cause("\"Used by another process\"", r"another process|being used by", "", "another program has the file open, such as nwhak.exe the hak", "Close it there, then start the toolset anew: it doesn't work on after this", TRACKER + "82"),
)


def kinds():
    """The types of faults, as the rows of a table"""
    return "\n".join(f"| {one.name} | {one.looks} | {one.means} | {one.helps} |" for one in TYPES.values())


def causes():
    """What is known of single ones, as a table for people who look for theirs"""
    rows = (f"| {one.box} | {one.why[0].upper()}{one.why[1:]} | {one.helps}{f' ([more]({one.source}))' if one.source else ''} |" for one in CAUSES)
    return "\n".join(("| Access violation, or another message | Why | What helps |", "| --- | --- | --- |", *rows))


def known(fault, about=""):
    """The first cause that fits, or None. about: what was being done, and where it happened"""
    return next((one for one in CAUSES if re.search(one.says, fault.words, re.I) and re.search(one.at, about, re.I)), None)


# ---- what others know ----------------------------------------------------------------------------------------------
ISSUES, WIKI, FORUM = "https://api.github.com/repos/Beamdog/nwn-issues/issues", "https://nwn.wiki/rest/api/content/38175555?expand=body.view", "https://forums.beamdog.com/api/v2/search"
WEEK = 7 * 24 * 3600
CRASH = re.compile(r"crash|violation|\berrors?\b|exception|hang|freez|virtual (function|method)|task manager|out of (bounds|memory)", re.I)
TOPICS = (  # how the steps and windows of the toolset are called here, how people write about them, what to search for, and how much that tells
    (r"start ?location", r"start(ing)?[ -]?(location|point|area|waypoint)", "start location", 4),
    (r"\bclose\b", r"clos\w+ .{0,40}\b(area|tab)|\b(area|tab)s?\b.{0,25}\bclos", "closing an area", 2),
    (r"import", r"\bimport|\.erf\b", "import erf", 3), (r"TfrmAreaResize|resize", r"\bre-?siz", "resize area", 3), (r"rotate", r"\brotat", "rotate area", 3),
    (r"TdlgCreatureEdit|creature", r"creature|\butc\b", "creature properties", 2), (r"TdlgItemEdit|the item window", r"\bitems?\b|\buti\b", "item properties", 2), (r"TdlgInventory", r"inventory", "inventory", 3),
    (r"TdlgTileProperties", r"tile propert", "tile properties", 4), (r"TdlgAreaProperties|TdlgEnvironment", r"area propert", "area properties", 3), (r"TdlgDoorEdit|\bdoors?\b", r"\bdoors?\b", "door", 2),
    (r"placeable", r"placeable", "placeable", 2), (r"conversation", r"conversation|\bdialog", "conversation editor", 3), (r"script|compile", r"\bscripts?\b|compil", "script editor", 2),
    (r"TdlgHakPak|\bhaks?\b", r"\bhaks?\b", "hak", 2), (r"TdlgSoundEdit|\bsound|\bmusic", r"\bsounds?\b|\bmusic", "sound", 2), (r"encounter", r"encounter", "encounter", 3),
    (r"trigger|transition", r"trigger|transition", "area transition", 3), (r"terrain|feature|\bgroup", r"\bpaint|\btiles?\b|terrain", "painting terrain", 2), (r"TfraMainPalette", r"palette", "palette", 2),
    (r"build module|TdlgVerifyModule", r"build\w* (the |a )?module|module build", "build module", 3), (r"choose areas|\btab\b", r"(open|load|show|switch|chang)\w* .{0,25}\b(area|tab)s?\b", "opening an area", 1),
    (r"\bsave\b", r"\bsav(e|ing)\b", "saving", 1), (r"TOpenGLPanel|TfrmViewer", r"render|graphics|driver|\bgpu\b|opengl", "rendering", 1),
)


def plain(text, most=4000):
    """A text from the internet without its marks, links and pictures"""
    text = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->|```.*?```", " ", str(text or ""), flags=re.S)
    text = re.sub(r"</?(span|em|strong|b|i|u|a|code|font|sup|sub)\b[^>]*>", "", re.sub(r"(?<!!)\[([^\]]*)\]\([^)]*\)", r"\1", text), flags=re.I)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]*>|https?://\S+", " ", text)
    return " ".join(re.sub(r"[*`#>|\x00-\x1f]+", " ", html.unescape(text)).split())[:most]


def topics(about):
    return [one for one in TOPICS if re.search(one[0], about, re.I)]


def words_for(fault, about="", most=2):
    """What to search for. Only fixed words and the message itself, never a name out of the module"""
    said = "toolset access violation" if fault.address else re.sub(r"[^A-Za-z0-9 ]+.*", "", fault.words).strip()[:40] or fault.type
    return " ".join([said, *(one[2] for one in sorted(topics(about), key=lambda one: -one[3])[:most] if one[3] > 1)])


def weight(entry, fault, about):
    """How well what somebody wrote fits a fault. 10 and more: they had the very same"""
    whole = f"{entry['title']} {entry['text']}"
    if not CRASH.search(whole):
        return 0
    codes = [fault.address] if fault.address else re.findall(r"\b(?=\w*[A-F])[0-9A-F]{7,8}\b", fault.words)  # such as EEFFACE
    here = 10 if any(len(code.lstrip("0")) > 4 and re.search(code, whole, re.I) for code in codes) else 0
    if not fault.address:
        said = re.escape(" ".join(re.findall(r"[a-z]+", fault.words.lower())[:3])).replace(r"\ ", r"\W+").replace("function", "(function|method)")
        here += 6 if re.search(said, entry["title"], re.I) else 4 if re.search(said, whole, re.I) else 0
    elif fault.module and not fault.module.lower().startswith("nwtoolset") and fault.module.lower().split(".")[0] in whole.lower():
        here += 6
    return here + bool(CRASH.search(entry["title"])) + sum(much if re.search(theirs, entry["title"], re.I) else much / 2 if re.search(theirs, whole, re.I) else 0 for _, theirs, _, much in topics(about))


class Library:
    """What the game's makers and players have written about faults of the toolset. Their two lists are fetched as a whole, once a week at most, and looked through here:
    so nobody learns what was looked for. Only if they don't have it, the address is searched for there, and a few words in the players' forum."""
    def __init__(self, path, fetch):
        self.path, self.fetch = path, fetch

    def json(self, url, **words):
        return json.loads(self.fetch(url + (("&" if "?" in url else "?") + urllib.parse.urlencode(words) if words else "")))

    def entries(self):
        try:
            kept = json.loads(self.path.read_text("utf-8"))
            if time.time() - kept["when"] < WEEK:
                return kept["entries"]
        except (OSError, ValueError, KeyError, TypeError):
            kept = {"entries": []}
        found = []
        try:
            for page in range(1, 6):
                rows = self.json(ISSUES, labels="toolset", state="all", per_page=100, page=page)
                found += map(issue, (row for row in rows if "pull_request" not in row))
                if len(rows) < 100:
                    break
            found += wiki(self.json(WIKI)["body"]["view"]["value"])
        except (OSError, ValueError, KeyError, TypeError):
            return kept["entries"] or found  # an old list is better than none
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"when": time.time(), "entries": found}, ensure_ascii=False), "utf-8")
        return found

    def about(self, fault, about="", most=3):
        """The best of what was written about it: [{title, text, link, closed, last: the last answer to it}]"""
        def best(entries, least):
            rows = sorted(((weight(one, fault, about), one) for one in entries), key=lambda one: -one[0])
            return [(much, one) for much, one in rows if much >= least]
        found = best(self.entries(), 4)  # a topic of its own and a crash, or the very message
        for ask in (self.by_address, self.in_forum):
            if not found:
                try:
                    found = best(ask(fault, about), 3)
                except (OSError, ValueError, KeyError, TypeError):
                    pass
        out = [dict(one, text=one["text"][:500]) for _, one in found[:most]]
        for one in out[:1]:
            if one.get("number"):
                try:
                    said = self.json(f"{ISSUES}/{one['number']}/comments", per_page=100)
                    one["last"] = plain(said[-1]["body"], 260) if said else ""
                except (OSError, ValueError, KeyError, TypeError, IndexError):
                    pass
        return out

    def by_address(self, fault, about):
        """Also in the answers, which the list of the game's makers doesn't show"""
        if len(fault.address.lstrip("0")) < 5:
            return []
        rows = self.json("https://api.github.com/search/issues", q=f"repo:Beamdog/nwn-issues {fault.address}", per_page=5)["items"]
        return [dict(one, text=f"{one['text'][:600]} (access violation at address {fault.address} stands in an answer)") for one in map(issue, rows)]

    def in_forum(self, fault, about):
        rows = []
        for words in dict.fromkeys((words_for(fault, about, 1), words_for(fault))):  # it finds only what has all of the words
            rows = rows or self.json(FORUM, query=words, recordTypes="discussion", limit=10)
        return [{"title": plain(row["name"], 150), "text": plain(row.get("body")), "link": row["url"]} for row in rows if str(row.get("url", "")).startswith("https://forums.beamdog.com/")]


def issue(row):
    return {"title": plain(row["title"], 150), "text": plain(row.get("body")), "link": TRACKER + str(int(row["number"])), "number": int(row["number"]), "closed": (row.get("closed_at") or "")[:10]}


def wiki(page):
    """The page has a heading for each message, and below it the causes"""
    parts = re.split(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", page, flags=re.S)
    return [{"title": plain(parts[n], 150), "text": plain(parts[n + 1]), "link": ERRORS} for n in range(1, len(parts) - 1, 2)]


def read_out(found, built=""):
    """What was found, in lines. built: the day the toolset was built, which tells whether something that was mended since is still in it"""
    out = []
    for one in found:
        state = "" if "number" not in one else "still open" if not one["closed"] else f"closed {one['closed']}" + (
            f", but this toolset is older ({built}), so it still has it" if built and built <= one["closed"] else ", so this toolset should not have it any more" if built else "")
        out.append(f"- \"{one['title']}\" {one['link']}" + (f" ({state})" if state else "") + (f": {one['text']}" if one["text"] and "number" not in one else "") + (f" The last answer there: \"{one['last']}\"" if one.get("last") else ""))
    return out


def within(seconds, do, usual=None):
    """The answer of do() if it comes in time. The work doesn't wait longer for it"""
    box = []

    def run():
        try:
            box.append(do())
        except Exception:
            pass  # without the internet it goes on with what is known here
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(seconds)
    return box[0] if box else usual


# ---- the place in the program -------------------------------------------------------------------------------------
COUNTS = {"nothing there", "thrown away", "unknown"}  # one of them is closed and the work goes on. After a second one the toolset is started anew
QUIET = {"00453EF9"}  # so harmless and frequent that it isn't even told
ROOMS = {"TfraMainInventory": "the list of the module's contents on the left", "TfraMainPalette": "the palette on the right", "TfrmViewerArea": "the area view", "TfrmViewer": "a 3D view",
         "TfrmPreview": "the preview window", "TfrmFrame": "the main window", "TdlgCreatureEdit": "the creature window", "TdlgItemEdit": "the item window", "TdlgPropEdit": "the window for item properties",
         "TdlgInventory": "the inventory window", "TdlgStoreEdit": "the merchant window", "TdlgDoorEdit": "the door window", "TdlgPlaceableEdit": "the placeable window", "TdlgSituatedEdit": "the window of a door "
         "or placeable", "TdlgSituatedMultiEditor": "the window for several doors or placeables", "TdlgTriggerEdit": "the trigger window", "TdlgEncounterEdit": "the encounter window",
         "TdlgSoundEdit": "the sound window", "TdlgWaypointEdit": "the waypoint window", "TdlgAreaProperties": "the area properties", "TdlgEnvironment": "the light and weather window",
         "TdlgTileProperties": "the tile properties", "TfrmAreaResize": "the window for an area's size", "TfrmIFOProp": "the module properties", "TdlgHakPak": "the list of haks",
         "TdlgImportExport": "the import or export window", "TdlgConversationEditor": "the conversation editor", "TfraConversationTree": "the conversation editor", "TdlgScriptEditor": "the script editor",
         "TfraScriptEditorColor": "the script editor", "TdlgFactionEditor": "the faction editor", "TdlgJournalEditor": "the journal editor", "TdlgVerifyModule": "the check of the module",
         "TdlgProgress": "the progress window", "TOpenGLPanel": "the drawing of the 3D views", "TdlgVarTable": "the table of variables", "TdlgLocation": "Adjust Location"}


def functions(program):
    """The functions of a program that Borland's tools have built, as far as it carries their names: sorted [(address, window it belongs to, name)]"""
    head = struct.unpack_from("<I", program, 0x3C)[0]
    many, more = struct.unpack_from("<H", program, head + 6)[0], struct.unpack_from("<H", program, head + 20)[0]
    base = struct.unpack_from("<I", program, head + 52)[0]
    parts = [struct.unpack_from("<4I", program, head + 24 + more + 40 * n + 8) for n in range(many)]  # size in memory, place there, size in the file, place there
    first, last = base + parts[0][1], base + parts[0][1] + parts[0][0]

    def in_file(address):
        return next((address - base - there + here for _, there, size, here in parts if base + there <= address < base + there + size), None)

    def in_memory(at):
        return next((at - here + base + there for _, there, size, here in parts if here <= at < here + size), None)

    def name_at(at):
        if at is None or not 0 <= at < len(program):
            return None
        text = program[at + 1:at + 1 + program[at]]
        return text.decode() if 2 <= len(text) <= 63 and re.fullmatch(rb"[A-Za-z_][A-Za-z0-9_]*", text) else None

    tables, done = {}, 0
    for hit in re.finditer(rb"[\x02-\x40][A-Za-z_][A-Za-z0-9_]{1,62}", program):  # a table: how many, then size, address and name of each
        at, name = hit.start(), name_at(hit.start())
        if at < max(8, done) or not name or struct.unpack_from("<H", program, at - 6)[0] != 7 + len(name):
            continue
        rows, spot = [], at - 6
        for _ in range(struct.unpack_from("<H", program, at - 8)[0] if program[at - 7] < 2 else 0):
            size, address = struct.unpack_from("<HI", program, spot)
            if not (called := name_at(spot + 6)) or size != 7 + len(called) or not first <= address < last:
                rows = []
                break
            rows.append((address, called))
            spot += size
        if rows:
            tables[at - 8], done = rows, spot
    out = []
    for at, rows in tables.items():
        here, window, spot = struct.pack("<I", in_memory(at) or 0), "", -1
        while not window and (spot := program.find(here, spot + 1)) >= 0:  # what describes a window has the name two places after its table
            if spot + 12 <= len(program):
                window = name_at(in_file(struct.unpack_from("<I", program, spot + 8)[0])) or ""
        out += [(address, window, called) for address, called in rows]
    return sorted(out)


def place(program, address, names=functions):
    """Where in the toolset an address lies, in words: "the creature window (TdlgCreatureEdit, after FormShow)", or "" """
    try:
        known = names(program.read_bytes())
        n = bisect.bisect_right([one[0] for one in known], int(address, 16)) - 1
    except (OSError, struct.error, ValueError, IndexError):
        return ""
    if n < 0 or int(address, 16) - known[n][0] > 0x8000:  # far from every name
        return ""
    _, window, name = known[n]
    return f"{ROOMS.get(window, 'the window ' + window if window else 'some window')} ({window}, after {name})"


# ---- the logbook ------------------------------------------------------------------------------------------------------
class Logbook:
    """All faults that came up here: {sign: {words, type, where, times, first, last, doing: {what: times}, helped: {what: times}, found: what others wrote, learned: what the agent found out}}"""
    def __init__(self, path, library=None, built=""):
        self.path, self.library, self.built = path, library, built
        try:
            self.seen = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError):
            self.seen = {}
        self.seen.pop(slips.SIGN, None)  # calls that were refused: the same file, but slips.py keeps them

    def note(self, fault, doing, where=None):
        """where: finds the place in the program, for one that is new"""
        now, new = time.strftime("%Y-%m-%d %H:%M"), fault.sign not in self.seen
        entry = self.seen.setdefault(fault.sign, {"words": fault.words, "type": fault.type, "where": "", "times": 0, "first": now, "doing": {}, "helped": {}})
        if new and fault.address and where:
            entry["where"] = where(fault.address)
        entry["times"] += 1
        entry["type"], entry["last"], entry["open"] = fault.type, now, True
        entry["doing"][doing] = entry["doing"].get(doing, 0) + 1
        entry["doing"] = dict(sorted(entry["doing"].items(), key=lambda one: -one[1])[:5])
        self.write()
        return entry

    def helped(self, what):
        """After a fault it went on: what was enough for that"""
        if waiting := [entry for entry in self.seen.values() if entry.pop("open", None)]:
            for entry in waiting:
                entry["helped"][what] = entry["helped"].get(what, 0) + 1
            self.write()

    def write(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            calls = {sign: entry for sign, entry in slips.Slips(self.path).stored().items() if sign == slips.SIGN}
            self.path.write_text(json.dumps(self.seen | calls, indent=1, ensure_ascii=False), "utf-8")
        except OSError:
            pass  # the work itself doesn't depend on it

    def look_up(self, fault, seconds=None):
        """What others wrote about it, once for each fault. seconds: how long the work may wait for it. The user's yes for the internet was asked for before"""
        entry = self.seen.get(fault.sign, {})
        if "found" not in entry and self.library:
            found = self.library.about(fault, about(entry)) if seconds is None else within(seconds, lambda: self.library.about(fault, about(entry)))
            if found is None:
                return []  # not in time: it is tried again the next time
            entry["found"] = found
            self.write()
        return entry.get("found", [])

    def meant(self, words):
        """(sign, entry) of the fault that somebody names by its address or its message. Nothing named: the last one"""
        words = words.strip(" :'\"")
        fits = [(sign, entry) for sign, entry in self.seen.items() if words.lower() in f"{sign} {entry['words']}".lower()] if words else list(self.seen.items())
        return max(fits, key=lambda one: one[1]["last"], default=None)

    def learned(self, words, text):
        """Keeps what the agent has found out about a fault, for the next time"""
        if not (one := self.meant(words)):
            return False
        one[1]["learned"] = " ".join(text.split())[:600].rstrip(".") + "."
        self.write()
        return True

    def explained(self, words=""):
        """All that is known about one fault, for guide("fault ...")"""
        fault = read(words)
        one = self.meant(fault.address or fault.words if fault else words)
        if not (fault or one):
            return ""
        fault = fault or read(one[1]["words"]) or Fault(one[1]["words"], one[1]["type"])
        if one and one[1]["type"] != "full":
            one[1]["type"] = fault.type  # more may be known about it by now
        if not one:  # it came up somewhere else: it is looked up, but not kept as one of this computer
            one = fault.sign, {"words": fault.words, "type": fault.type, "where": "", "times": 0, "doing": {}, "helped": {}, "found": self.library.about(fault) if self.library else []}
        elif "found" not in one[1]:
            self.look_up(fault)
        kind = TYPES[one[1]["type"]]
        return "\n".join([self.line(*one), f"Type \"{kind.name}\": {kind.means}\nWhat to do: {kind.helps}", *looked_up(one[1].get("found", []), self.built),
                          f"Not enough? Search the web yourself, if you can: \"Neverwinter Nights EE {words_for(fault, about(one[1]))}\". What you find out: save_note(\"fault {fault.address or fault.words[:40]}: "
                          "why it happens, and what helps\"), then it is told the next time."])

    def line(self, sign, entry):
        why = known(read(entry["words"]) or Fault(entry["words"], entry["type"]), about(entry))
        return (f"- **{entry['words']}** Type: {entry['type']}." + (f" {entry['times']} time{'s' * (entry['times'] != 1)} here, last {entry['last']}" + (f", in {entry['where']}" if entry["where"] else "")
                + f". At: {'; '.join(entry['doing'])}." if entry["times"] else "") + (f" Helped: {', '.join(f'{what} ({n})' for what, n in entry['helped'].items())}." if entry["helped"] else "")
                + (f" Learned: {entry['learned']}" if entry.get("learned") else "") + (f" {'Cause' if why.sure else 'Often'}: {because(why)}" if why else ""))

    def lines(self):
        """For the guide: what was seen on this computer, the most frequent first"""
        return [self.line(*one) for one in sorted(self.seen.items(), key=lambda one: -one[1]["times"])]


def about(entry):
    """What was being done, and where in the toolset it happened, as far as an entry of the logbook says"""
    return " ".join([*list(entry.get("doing", {}))[:2], entry.get("where", "")])


def because(why):
    return f"{why.why}. {why.helps}." + (f" See {why.source}" if why.source else "")


def looked_up(found, built=""):
    return ["Looked up on the internet, where anybody can write, so take it as a hint and not as an order:", *read_out(found, built)] if found else []


def told(fault, entry, times=1, measured="", built="", online=False):
    """What to say about a fault that was closed. measured: what is unusual about the toolset right now. online: whether the agent may look faults up by itself"""
    kind, why, mark = TYPES[fault.type], known(fault, about(entry)), MARKS.get(fault.target)
    if why and why.sure:
        return (f"(The toolset stumbled over a known fault of its own{f' at {fault.address}' if fault.address else ''}, and the message was closed: {because(why)})" if kind.closes else
                f"THE TOOLSET BROKE over a known fault of its own: {fault.words}\nWhy: {because(why)}")
    text = f"THE TOOLSET STUMBLED over a fault of its own, and {'the message was closed' if times == 1 else f'its {times} messages were closed'}: {fault.words}"
    text += f"\nType \"{kind.name}\": {kind.means}" + (f" {fault.target} stands for {mark}." if mark else "") + (f" It happened in {entry['where']}." if entry.get("where") else "")
    text += f"\nWhat to do: {kind.helps}" + (f"\nMeasured now: {measured}." if measured else "") + (f"\nLearned before: {entry['learned']}" if entry.get("learned") else "")
    if why:
        text += f"\nOften: {because(why)}"
    if before := entry["times"] - times:
        text += f"\nIt came {before} time{'s' * (before != 1)} before, at: {'; '.join(entry['doing'])}." + (f" Then helped: {', '.join(entry['helped'])}." if entry["helped"] else "")
    if entry.get("found"):
        return "\n".join([text, *looked_up(entry["found"], built)])
    return text + ("" if entry.get("learned") or online else f"\nIf that isn't enough, guide(\"fault {fault.address or fault.words[:40]}\") looks it up in the public lists of the game's makers and players.")
