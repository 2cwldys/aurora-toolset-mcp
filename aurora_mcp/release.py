"""A module made ready for others: everything it needs in the folders where players put it, a text for them, who made what, and a check that nothing is missing."""
import functools
import json
import re
import shutil
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from nwn import environ, gff

import content
import filenames
import footprint
import hakbox
import rulebook
from module_check import load_gff, named_in, read_module, without_comments
from tilebook import said as words, shipped

TEXT, MOST = "READ ME.txt", 1.5e9  # larger ones are not zipped
GFFS = {"are", "git", "ifo", "utc", "utp", "uti", "utd", "utt", "ute", "uts", "utm", "dlg"}
SCRIPT = re.compile(r"(Mod_)?On[A-Z]\w+|Script\w*|Active|EndConversation|EndConverAbort")
FILE = {"Conversation": "dlg", "Sound": "wav", "Tileset": "set", "EquippedRes": "uti", "InventoryRes": "uti", "Mod_StartMovie": "movie"}
ROW = {"Appearance_Type": "appearance", "PortraitId": "portraits", "SoundSetFile": "soundset", "BaseItem": "baseitems", "LoadScreenID": "loadscreens", "SkyBox": "skyboxes", "Class": "classes",
       "Feat": "feat", "Spell": "spells", "Race": "racialtypes", "Tail_New": "tailmodel", "Wings_New": "wingmodel", "Phenotype": "phenotype", "MusicDay": "ambientmusic", "MusicNight": "ambientmusic",
       "MusicBattle": "ambientmusic", "AmbientSndDay": "ambientsound", "AmbientSndNight": "ambientsound"}
SAID = {"ncs": "script", "dlg": "conversation", "wav": "sound", "set": "tileset", "uti": "item", "utc": "creature", "utp": "placeable", "movie": "movie", "bmu": "music", "track": "ambient sound", "jui": "window", "texture": "picture",
        "picture": "portrait", "hak": "hak", "tlk": "text file (.tlk)"}
IN_CODE = {"ncs": r'\bExecuteScript\s*\(\s*"(\w+)"', "uti": r'\bCreateItemOnObject\s*\(\s*"(\w+)"', "wav": r'\bPlaySound\s*\(\s*"(\w+)"', "movie": r'\bPlayMovie\s*\(\s*"(\w+)"',
           "utc": r'\bCreateObject\s*\(\s*OBJECT_TYPE_CREATURE\s*,\s*"(\w+)"', "utp": r'\bCreateObject\s*\(\s*OBJECT_TYPE_PLACEABLE\s*,\s*"(\w+)"'}
ENDINGS = {"movie": ("wbm", "bik", "mp4"), "texture": ("tga", "dds", "plt"), "picture": ("tga", "dds"), "track": ("wav", "bmu"), "bmu": ("bmu", "wav"), "ncs": ("ncs",)}
FOLDER = {"movie": "MOVIES", "bmu": "MUSIC", "track": "AMBIENT", "picture": "PORTRAITS"}  # where such files lie loose in the user's folder
PRIVATE = re.compile(rb"[A-Za-z]:\\+Users\\+[^\\\"\s]+|/(?:home|Users)/[\w.-]+|[\w.+-]+@[\w-]+\.[a-z]{2,6}\b")


# ---- what a module points to ----------------------------------------------------------------
def asked_by(fields, within=""):
    """("ncs", "name") or ("appearance", 1234) of everything that these fields ask for, also deep in them. within: the name of the list they are from"""
    for key, value in fields.items():
        if isinstance(value, dict):
            yield from asked_by(value, key)
        elif isinstance(value, list):
            if key == "VarTable":
                yield from ((kind, name) for kind, name, _ in named_in(value))
            for one in value:
                if isinstance(one, dict):
                    yield from asked_by(one, key)
        elif isinstance(value, gff.ResRef):
            kind = "ncs" if SCRIPT.fullmatch(key) else FILE.get(key) or ("utc" if key == "ResRef" and within == "CreatureList" else "")
            if kind and (called := str(value).strip().lower()):
                yield kind, called
        elif isinstance(value, int):
            table = ROW.get(key) or (key == "Appearance" and {"Placeable List": "placeables", "Door List": "doortypes"}.get(within))
            # 0 and the highest number mean "none" where something else says it
            if table and int(value) not in {"SoundSetFile": (65535,), "PortraitId": (65535,)}.get(key, ()) and int(value):
                yield table, int(value)


def references(files):
    """{("ncs", "name") or ("appearance", 1234): {where it is asked for}} of everything in a module"""
    out, names = defaultdict(set), {}
    for name, data in files.items():
        if name.endswith(".are"):
            names[name[:-4]] = words(load_gff(data)[0].get("Name")) or name[:-4]
    for name, data in files.items():
        stem, _, ending = name.rpartition(".")
        if ending in GFFS:
            where = names.get(stem) if ending in ("are", "git") else "the module" if ending == "ifo" else f"{stem}.{ending}"
            for one in asked_by(load_gff(data)[0]):
                out[one].add(where or stem)
        elif ending == "jui":
            for _, kind, one in filenames.in_window(data):
                out[{"script": "ncs", "window": "jui", "picture": "texture"}[kind], one].add(name)
        elif ending == "nss":
            code = without_comments(data.decode("cp1252", "replace"))
            for kind, pattern in IN_CODE.items():
                for found in re.findall(pattern, code):
                    out[kind, found.lower()].add(name)
    return out


class Places:
    """Where a file is: with the module, its haks or the game, or only in a folder of this user"""
    def __init__(self, files, shelf):
        self.with_it, self.user = shelf.endings, defaultdict(dict)
        self.module = {name.lower() for name in files}
        for alias in ("MUSIC", "AMBIENT", "MOVIES", "PORTRAITS", "OVERRIDE", "DEVELOPMENT"):
            self.user[alias] = self.listed(alias)
        self.game = {name for alias in ("MUSICINSTALL", "AMBIENTINSTALL", "MOVIESINSTALL", "PORTRAITSINSTALL") for name in self.listed(alias)}

    @staticmethod
    def listed(alias):
        try:
            place = environ.resolve_alias(getattr(environ.Alias, alias))
            if alias.endswith("INSTALL"):  # nwn.environ puts "data" twice
                place = environ.get_install_directory() / getattr(environ.Alias, alias).value
            return {p.name.lower(): p for p in Path(place).iterdir() if p.is_file()}
        except (OSError, KeyError, ValueError):
            return {}

    def find(self, kind, name):
        """True: whoever has the module, its haks and the game has it. A path: only this user has it. None: nobody"""
        stems = [f"{name}{size}" for size in ("h", "l", "m", "s", "t", "")] if kind == "picture" else [name]
        for stem in stems:
            for ending in ENDINGS.get(kind, (kind,)):
                if f"{stem}.{ending}" in self.module or ending in self.with_it.get(stem, ()) or f"{stem}.{ending}" in self.game:
                    return True
        for alias in (FOLDER.get(kind), "OVERRIDE", "DEVELOPMENT"):
            found = [path for stem in stems for ending in ENDINGS.get(kind, (kind,)) if alias and (path := self.user[alias].get(f"{stem}.{ending}"))]
            if found:
                return alias, found
        return None


def lacking(files, shelf, tlk=""):
    """-> ([what is missing, in words], {"MUSIC": [files that only this user has], ...})"""
    asked, places = references(files), Places(files, shelf)
    for (table, row), where in list(asked.items()):  # music and ambient sounds: a row names a file
        if table in ("ambientmusic", "ambientsound") and (there := shelf.table(table)) and 0 < row < len(there.rows) and (name := there.rows[row][there.column("Resource")]):
            asked["bmu" if table == "ambientmusic" else "track", name.lower()] |= where
        if table == "portraits" and (there := shelf.table(table)) and row < len(there.rows) and (name := there.rows[row][there.column("BaseResRef")]):
            asked["picture", f"po_{name.lower()}"] |= where
    gone, only_here = defaultdict(list), defaultdict(list)
    for (kind, name), where in sorted(asked.items(), key=lambda one: str(one[0])):
        if isinstance(name, int):
            if (there := shelf.table(kind)) is not None and rulebook.label(there, name) is None and (kind, name) not in the_games():
                gone["row", f" of {kind}.2da"].append((str(name), where))
            continue
        found = places.find(kind, name)
        if found is None and (kind, name) not in the_games():
            gone[SAID.get(kind, kind), ""].append((name, where))
        elif found and found is not True:
            only_here[found[0]] += found[1]
    said = []
    for (what, of), ones in gone.items():
        shown = [f"{name} ({', '.join(sorted(where)[:2])}{f' and {len(where) - 2} more' if len(where) > 2 else ''})" for name, where in ones[:8]]
        said.append(f"{len(ones)} {what}{'s' if len(ones) > 1 else ''}{of} nowhere to be found: {'; '.join(shown)}{' ...' if len(ones) > 8 else ''}")
    texts = {number for data in files.values() if data[4:8] == b"V3.2" for number in own_texts(data)}
    if texts and not tlk:
        said.append(f"{len(texts)} names or descriptions come from a .tlk of its own, but the module has none")
    return said, only_here


@functools.cache
def the_games():
    """What the game's own creatures, conversations and scripts point to: some of it was never there, and that is nobody's fault"""
    game = shipped()
    return set(references({name: game[name] for name in game if name.rpartition(".")[2] in GFFS or name.endswith(".nss")}))


def own_texts(data):
    """The numbers of texts from a .tlk of the module's own, in the names and descriptions of a file"""
    out = []

    def walk(fields):
        for value in fields.values():
            if isinstance(value, gff.CExoLocString):
                number = getattr(value, "strref", None)
                if number is not None and 0x1000000 <= int(number) < 0xFFFFFFFF:
                    out.append(int(number))
            elif isinstance(value, dict):
                walk(value)
            elif isinstance(value, list):
                for one in value:
                    if isinstance(one, dict):
                        walk(one)
    walk(load_gff(data)[0])
    return out


def from_others(files):
    """{module: how many files came from it}, by the note that each of them keeps, see takeover.py"""
    return Counter(one for data in files.values() if (one := footprint.of_others(data)))


def private(files):
    """Names of folders and mail addresses in texts and scripts that everybody could read"""
    out = []
    for name, data in files.items():
        if name[-4:] not in (".ncs", ".ndb", ".gic") and (found := {hit.decode("latin1") for hit in PRIVATE.findall(data)}):
            out.append(f"{name}: {', '.join(sorted(found)[:3])}")
    return out


# ---- the package ----------------------------------------------------------------------------
class Parcel:
    """What one release holds"""
    def __init__(self, module):
        self.files = {name.lower(): data for name, data in read_module(module).items()}
        self.info = load_gff(self.files["module.ifo"])[0]
        self.haks, self.tlk = content.in_module(self)
        self.tlk = self.tlk.lower().removesuffix(".tlk")
        self.shelf = rulebook.Shelf(self.haks, for_others=True)
        self.title = words(self.info.get("Mod_Name")) or Path(module).stem.removesuffix("_agent")
        self.about = words(self.info.get("Mod_Description"))
        self.game = str(self.info.get("Mod_MinGameVer") or "")

    def fields(self, name):  # as content.in_module asks for them
        return self.info


def check(parcel):
    """-> ([what is missing or broken], [good to know], {folder: files that only this user has})"""
    wrong, only_here = lacking(parcel.files, parcel.shelf, parcel.tlk)
    known = []
    if gone := [hak for hak in parcel.haks if not hakbox.hak_path(hak).is_file()]:
        wrong.insert(0, f"haks that aren't installed: {', '.join(gone)}")
    if parcel.tlk and not tlk_path(parcel.tlk).is_file():
        wrong.append(f"the text file {parcel.tlk}.tlk isn't in the tlk folder")
    for hak in parcel.shelf.archives:
        if hakbox.ours(hakbox.hak_path(hak)):
            wrong += [f"{hak}.hak: {line[8:]}" for line in rulebook.check(parcel.shelf, hak, 40).splitlines() if line.startswith("BROKEN: ")][:8]
            archive, game = parcel.shelf.archives[hak].in_memory(), parcel.shelf.game
            if same := [n for n in archive.filenames if n.lower() in game and archive[n] == game[n.lower()]]:
                known.append(f"{hak}.hak holds {len(same)} files exactly as the game has them ({', '.join(same[:4])}): they can go, make_hak(hak, remove=[...])")
    known += [line for line in rulebook.order(parcel.shelf) if line.startswith("Tables don't")]
    if found := private(parcel.files):
        known.append(f"Private words that everybody could read: {'; '.join(found[:6])}{' ...' if len(found) > 6 else ''}")
    for alias in ("OVERRIDE", "DEVELOPMENT"):
        if loose := only_here.get(alias):
            known.append(f"Only in this user's {alias.lower()} folder, so better in a hak (make_hak): {', '.join(sorted({p.name for p in loose})[:12])}")
    return wrong, known, only_here


def tlk_path(name):
    return Path(environ.resolve_alias(environ.Alias.TLK)) / f"{name}.tlk"


def thanks(parcel, haks):
    """Who made what others gave, from the lists in the haks"""
    out = []
    for hak in haks:
        if hakbox.CREDITS in parcel.shelf.names.get(hak, ()):
            for line in hakbox.credited(parcel.shelf.archives[hak][parcel.shelf.names[hak][hakbox.CREDITS]]).values():
                out.append(line.split(" | ", 1)[1])
    return list(dict.fromkeys(out))


def read_me(parcel, name, version, about, inside, leave_out, credit):
    """The text for players"""
    folders = list(dict.fromkeys(path.split("/")[0] for path in inside))
    title = f"{parcel.title}, version {version}"
    out = [title, "=" * len(title), "A module for Neverwinter Nights: Enhanced Edition" + (f", {parcel.game} or later" if parcel.game[:1].isdigit() else "")]
    if about := (about or parcel.about).strip():
        out += ["", about]
    out += ["", "HOW TO PLAY IT", "1. Close the game.", "2. Open your folder \"Neverwinter Nights\". On Windows and Mac it is in Documents, on Linux in .local/share in your home folder.",
            f"3. Copy {'this folder' if len(folders) == 1 else 'these folders'} into it: {', '.join(folders)}. If you are asked, say yes to joining folders.",
            f'4. Start the game: New Game, Other Modules, "{name}".']
    if leave_out:
        out += ["", "YOU ALSO NEED", *(f"{hak}.hak, from the page of its makers, in your folder hak" for hak in leave_out)]
    out += ["", "WHAT IS IN IT", *inside]
    if credit:
        out += ["", "THANKS TO", *(f"- {one}" for one in credit)]
    return "\r\n".join(out) + "\r\n"


def next_version(folder, name):
    """1.0 the first time, then one step further than the last"""
    done = [tuple(map(int, found[1].split("."))) for path in folder.glob(f"{name} *") if path.is_dir() and (found := re.fullmatch(re.escape(name) + r" (\d+(?:\.\d+)+)", path.name))]
    if not done:
        return "1.0"
    last = max(done)
    return ".".join(map(str, (*last[:-1], last[-1] + 1)))


def make(module, folder, notes, version="", about="", leave_out=()):
    """Writes the folder and the .zip. notes: a file that remembers what was put there -> what to say"""
    parcel = Parcel(module)
    wrong, known, only_here = check(parcel)
    name, leave = Path(module).stem.removesuffix("_agent"), [Path(h).name.lower().removesuffix(".hak") for h in leave_out]
    if unknown := [h for h in leave if h not in [hak.lower() for hak in parcel.haks]]:
        raise ValueError(f"The module has no hak {', '.join(unknown)}. It has: {', '.join(parcel.haks) or 'none'}")
    version = re.sub(r"^v(?=\d)", "", version.strip()) or next_version(folder, name)
    if not re.fullmatch(r"[\w.+-]{1,20}", version):
        raise ValueError(f"{version!r} can't be a version. Examples: 1.0, 1.2.1, 2.0-beta")
    pack = {f"modules/{name}.mod": Path(module)}
    haks = [hak.lower() for hak in parcel.haks if hakbox.hak_path(hak).is_file() and hakbox.hak_path(hak) != hakbox.games_own(hak.lower())]
    pack |= {f"hak/{hak}.hak": hakbox.hak_path(hak) for hak in haks if hak not in leave}
    if parcel.tlk:
        pack |= {f"tlk/{path.name}": path for path in (tlk_path(parcel.tlk), tlk_path(f"{parcel.tlk}f")) if path.is_file()}  # the second one: for women
    for alias, paths in only_here.items():
        pack |= {f"{'override' if alias == 'DEVELOPMENT' else alias.lower()}/{path.name}": path for path in paths}
    credit = thanks(parcel, [hak for hak in haks if hak not in leave])
    out = folder / f"{name} {version}"
    before = set(remembered(notes).get(str(out), ()))
    if out.exists() and not before:
        raise ValueError(f"{out} is there already and wasn't made by this tool. Choose another version")
    for path, source in pack.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    (out / TEXT).write_text(read_me(parcel, name, version, about, list(pack), leave, credit), "utf-8-sig", newline="")
    for gone in before - set(pack):  # what this tool put there last time, and nothing else
        (out / gone).unlink(missing_ok=True)
    remember(notes, out, list(pack))
    inside = sorted(p for p in out.rglob("*") if p.is_file())
    much, zipped = sum(p.stat().st_size for p in inside), out.with_name(f"{out.name}.zip")
    if much <= MOST:
        partial = zipped.with_name(zipped.name + ".partial")
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for path in inside:
                archive.write(path, path.relative_to(out).as_posix())
        partial.replace(zipped)
    others = [hak for hak in haks if hak not in leave and not hakbox.ours(hakbox.hak_path(hak))]
    said = [f"{'NOT COMPLETE' if wrong else 'Ready'}: {out}" + (f" and {zipped.name} ({zipped.stat().st_size / 1e6:.1f} MB)" if much <= MOST else f" ({much / 1e9:.1f} GB, too much to zip it here)"),
            "In it: " + ", ".join(pack) + f", {TEXT}"]
    said += [f"MISSING OR BROKEN: {one}" for one in wrong] + [f"Note: {one}" for one in known]
    if others:
        said.append(f"Not made with this tool: {', '.join(others)}. If somebody else made them, ask the user whether they may be passed on. If not, make it again with leave_out: then the text tells players to get them.")
    if there := from_others(parcel.files):
        said.append(f"From other modules: {', '.join(f'{name} ({many} {'files' if many > 1 else 'file'})' for name, many in there.items())}. Whoever publishes this module asks the makers of those parts first, unless they made them themselves. Tell the user.")
    if credit:
        said.append(f"The text names {len(credit)} author{'s' if len(credit) > 1 else ''} of free sounds and other parts.")
    return "\n".join(said)


def remembered(notes):
    try:
        return json.loads(notes.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def remember(notes, out, inside):
    notes.parent.mkdir(parents=True, exist_ok=True)
    notes.write_text(json.dumps({**remembered(notes), str(out): inside}, indent=1), "utf-8")
