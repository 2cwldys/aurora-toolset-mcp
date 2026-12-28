"""All files that a module can use, and where each is from: the module itself, its haks, the folders in which the user lays single files, and the game. For a window of our own toolset. Engine"""
from collections import Counter

import gamesounds
import hakbox
import reading
import rulebook
import tablebook

GROUPS = {"Pictures": ("dds", "tga", "plt", "bmp", "png", "jpg", "gif"), "Models": ("mdl",), "Sounds and music": ("wav", "bmu", "mp3"), "Scripts": ("nss",), "Tables": ("2da",),
          "Blueprints": ("uti", "utc", "utp", "utd", "utm", "uts", "utt", "ute", "utw"), "Conversations": ("dlg",), "About a surface": ("txi", "mtr", "shd"), "Tilesets": ("set",), "Where one walks": ("wok", "pwk", "dwk")}
OF = {ending: name for name, endings in GROUPS.items() for ending in endings}
REST = "Others"
CALLED = {"dds": "picture", "tga": "picture", "plt": "picture to be dyed", "bmp": "picture", "png": "picture", "jpg": "picture", "gif": "picture", "wav": "sound", "mp3": "sound", "pwk": "where one walks", "dwk": "where one walks",
          "ssf": "voices", "shd": "how light falls", "ini": "settings", "ltr": "names by chance", "ttf": "letters", "ndb": "for finding faults in a script", "gff": "data", "git": "what stands in an area", "gic": "comments of an area",
          "ifo": "about the module", "jrl": "journal", "fac": "factions"}
READ = ("nss", "txi", "mtr", "shd", "set", "ini", "ids", "tml", "2da")  # what is text
SEEN = {*GROUPS["Pictures"]} - {"gif"}
MOST = 300        # files of one answer. The search finds the others
LETTERS = 60_000  # of a text that is read here


def kind_of(name):
    ending = name.rpartition(".")[2]
    return CALLED.get(ending) or tablebook.KINDS.get(ending) or ending


def games(files):
    """[(where, the names that lie there)] of the game: first the folders of the user, then the game itself. files: rulebook.base()"""
    out, own = {}, []
    for one in getattr(files, "maps", [files]):
        folder = getattr(one, "_path", None)
        where = f"your folder {folder.name}" if folder is not None and len(one) else "the game"
        out.setdefault(where, set()).update(name.lower() for name in one)
        own += [where] if where != "the game" and where not in own else []
    out.setdefault("the game", set()).update(path.name.lower() for path in gamesounds.lying().values())  # its music and long sounds lie beside its archives
    return [(where, frozenset(out[where])) for where in (*own, "the game") if where in out]


class Kept:
    """The game's list of files, to be told from another one by which it is, for it can't be compared quickly"""
    def __init__(self):
        self.files, self.told = None, []

    def of(self, files):
        if self.files is not files:
            self.files, self.told = files, games(files)
        return self.told


kept = Kept()


def places(own, haks):
    """[(where, names)], in the order in which this program looks for a file"""
    return [("the module", frozenset(map(str.lower, own))), *((hak, frozenset(map(str.lower, hakbox.files_of(hakbox.hak_path(hak), missing=())))) for hak in haks), *kept.of(rulebook.base())]


def found(group, words, own, haks):
    """{"rows": [[file, what it is, where from]], "many", "groups": [[name, how many]]}: those with all these words in their names, what is one's own first. group: a name of GROUPS, or nothing"""
    asked, where, those = words.lower().split(), {}, places(own, haks)
    for place, names in those:
        for name in names if not asked else (one for one in names if all(word in one for word in asked)):
            where.setdefault(name, []).append(place)
    counts = Counter(OF.get(name.rpartition(".")[2], REST) for name in where)
    if group:
        where = {name: its for name, its in where.items() if OF.get(name.rpartition(".")[2], REST) == group}
    order = {place: n for n, (place, _) in enumerate(those)}
    first = sorted(where, key=lambda name: (order[where[name][0]], not name.startswith(asked[0]) if asked else False, name))[:MOST]
    return {"rows": [[name, kind_of(name), said(where[name])] for name in first], "many": len(where), "groups": [[name, counts[name]] for name in (*GROUPS, REST) if counts[name]]}


def told(words, own, haks, most=60):
    """The same for an agent, in lines"""
    if not words.strip():
        raise ValueError('Among so many files only a search helps: contains="dragon", or a part of the name with its ending, "dragon .mdl"')
    its = found("", words, own, haks)
    if not its["many"]:
        return f"No file in the module, its haks or the game has {words!r} in its name."
    more = f" Here are {most}: name it more closely." if its["many"] > most else ""
    return "\n".join([f"{its['many']} files with {words!r} in their names ({', '.join(f'{n} {name.lower()}' for name, n in its['groups'])}).{more}", *(f"- {name}: {kind}, {where}" for name, kind, where in its["rows"][:most])])


def said(its):
    return f"from {its[0]}" + (f", and also in {' and '.join(its[1:])}" if len(its) > 1 else "")


def code(name, own, haks, find):
    """{"code", "from"} of a script wherever it lies. No code: only the compiled one is there. Not from anywhere: nobody has written it yet"""
    lies = lambda file: next((place for place, names in places(own, haks) if file in names), "")
    if (there := lies(name)) and (data := find(name)) is not None:
        return {"code": data.decode("cp1252", "replace").replace("\r\n", "\n"), "from": there}
    return {"code": None, "from": lies(f"{name.rpartition('.')[0]}.ncs")}


def one(name, own, haks, find):
    """What there is to know of a file -> {"kind", "where", "size", and if it is text "text", or "see" / "hear": the key of what shows it}"""
    name = name.lower()
    its = [place for place, names in places(own, haks) if name in names]
    if not its or (data := find(name) or OF.get(name.rpartition(".")[2]) == "Sounds and music" and gamesounds.data_of(name.rpartition(".")[0], haks) or None) is None:
        raise ValueError(f"There is no file {name} in the module, its haks or the game")
    ending, out = name.rpartition(".")[2], {}
    if ending in READ and b"\0" not in data[:4000]:
        text = data[:LETTERS].decode("cp1252", "replace").replace("\r\n", "\n")
        out = {"text": text, "more": len(data) > LETTERS}
    elif ending in SEEN or ending == "mdl":
        out = {"see": f"file:{name}"}
    elif OF.get(ending) == "Sounds and music":
        out = {"hear": f"file:{name}"}
    if ending == "2da":
        out["opens"] = f"table:{name[:-4]}"
    elif its[0] == "the module" and ending in GROUPS["Blueprints"]:
        out["opens"] = f"blueprint:{name}"
    elif its[0] == "the module" and ending in ("are", "dlg", "nss"):
        out["opens"] = reading.key_of(name)
    return {"kind": kind_of(name), "where": its, "said": said(its), "size": len(data), **out}
