"""NWNX:EE, which gives a Linux server of the game more script functions and events (https://github.com/nwnxee/unified, GPLv3): what it can do, by words; its include files; which plugins a
module's scripts use; a folder with everything a server needs, written from a sentence; and what its log says. Functions, events and include files are read from submodules/nwnx, if the user has it,
in the version that lies there. Nothing of it is copied into this project. What runs on Linux only is server.sh in that folder, from the one beside this file."""
import functools
import json
import re
import shutil
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import NamedTuple

import allowed
import anvil
import outside
import release
from module_check import without_comments
from outside import here as on_linux
from outside import name_of as as_linux
from shelf import for_whom

SOURCE = allowed.HOME / "submodules" / "nwnx"
VERSION = "8193.37.17"  # the build of the game that the submodule is for; with the submodule its own word counts
GET = "In the project's folder, the user can run 'git submodule update --init --depth 1 submodules/nwnx' (about 65 MB, GPLv3)."
SITE = "https://nwnxee.github.io/unified"

# plugin -> (what for, words that people use for it). Our own words
PLUGINS = {
    "Administration": ("the server itself: passwords, bans, name, shutdown, deleting characters", "admin password ban kick shutdown restart server delete character turd"),
    "Appearance": ("one player sees a creature differently than others do", "looks look different appearance illusion disguise per player"),
    "Area": ("more about areas: weather, fog, transitions and triggers made by script, music, paths", "area weather fog transition trigger tile path music rest"),
    "Chat": ("reads, stops and sends chat messages, and how far talk is heard", "chat talk say speak message whisper shout tell language"),
    "Compiler": ("compiles all scripts of a folder on the server, then ends it", "compile"),
    "Creature": ("changes creatures and characters beyond the toolset: feats, abilities, classes, levels, speed, armor class, hit points", "feat ability class level speed armor hit points race size"),
    "Damage": ("a script sees and changes each attack and its damage, also the module's own damage types", "damage attack hit custom type own damage types"),
    "Diagnostics": ("looks for faults in the server's memory, for people who build plugins", "memory"),
    "Dialog": ("reads and changes the text of a conversation while it runs", "conversation dialog text line"),
    "DotNET": ("scripts in C#", "c# csharp dotnet"),
    "ELC": ("own rules for which characters may enter the server", "legal character enforce validation"),
    "Effect": ("takes effects apart, builds and replaces them", "effect duration icon"),
    "Encounter": ("changes encounters by script", "encounter spawn"),
    "Events": ("runs your script before or after nearly everything that happens, and can stop it", "event when before after stop prevent"),
    "Experimental": ("tries of the makers, at one's own risk", "experimental"),
    "Feat": ("gives feats bonuses and penalties of your own", "feat bonus custom"),
    "Feedback": ("hides messages of the combat log, feedback and journal", "hide message combat log feedback journal"),
    "HTTPClient": ("talks to websites", "http web website internet request api"),
    "Item": ("changes items: weight, value, type, look, armor class", "item weight price value look"),
    "ItemAppearance": ("which looks an item can have, for a crafting menu", "item look appearance craft model"),
    "ItemProperty": ("takes item properties apart and builds them", "item property"),
    "MaxLevel": ("levels up to 60", "level 41 60 above 40 max"),
    "Metrics_InfluxDB": ("sends measurements to InfluxDB", "metrics grafana influx"),
    "NWSQLiteExtensions": ("tables of the game inside its own database", "sqlite 2da"),
    "NoStack": ("which bonuses add up", "stack stacking bonus"),
    "Object": ("more about any object: hit points, variables, saving it as text, dialogs, inventory", "object variable save serialize store position hit points"),
    "Optimizations": ("makes some of the server's work faster", "faster optimize speed up"),
    "Player": ("what one player sees and hears: names, bars, music, quickbar, journal, windows", "player bar quickbar music sound journal gui window camera"),
    "Profiler": ("measures what takes the server's time", "slow lag profile"),
    "Race": ("own races and subraces with bonuses", "race subrace racial"),
    "Redis": ("a Redis database", "redis"),
    "Rename": ("other names for players, for all or for one who looks", "rename name names introduce disguise anonymous"),
    "Resources": ("other haks, .tlk or NWSync than the module says", "nwsync hak tlk"),
    "Reveal": ("shows somebody hidden to one other player", "reveal hidden stealth"),
    "Ruby": ("runs Ruby", "ruby"),
    "SQL": ("a database: MySQL, PostgreSQL or SQLite", "database sql mysql postgres sqlite save persistent"),
    "SWIG": ("the game's inside for C#", "swig"),
    "ServerLogRedirector": ("the game's own log in the same place as that of NWNX", "log"),
    "SkillRanks": ("own bonuses for skills", "skill rank bonus"),
    "Store": ("prices of shops by script", "store shop merchant price black market"),
    "ThreadWatchdog": ("ends a server that hangs, so that it is started anew", "hang freeze watchdog"),
    "Tileset": ("other tiles in an area made by script", "tileset tile"),
    "Tracking": ("numbers about what happens on the server", "tracking statistics"),
    "Tweaks": ("switches for rules and faults of the game, set for the whole server without a script", "tweak rule switch pause parry sneak fix"),
    "Util": ("small helpers: script names, tokens, resources, instruction limit, environment", "util token instruction limit resource"),
    "Visibility": ("hides objects, from all or from one player", "hide invisible show visible only"),
    "Watchcat": ("ends a server that hangs, and says what it did last", "hang freeze stall"),
    "Weapon": ("own rules for weapons: which feats count, finesse, two hands", "weapon finesse focus critical monk"),
    "WebHook": ("sends messages to Discord or Slack", "discord slack webhook message"),
}
NEEDS = {"MaxLevel": ("ELC",), "WebHook": (), "Tracking": (), "SWIG": ("DotNET",)}  # what a plugin can't do without
EVENT_OF = (("NWNX_ON_WEBHOOK", "WebHook"), ("NWNX_ON_HTTPCLIENT", "HTTPClient"), ("NWNX_ON_ELC", "ELC"), ("NWNX_ON_RESOURCE", "Resources"))  # events that another plugin tells to Events
LOGS = "ServerLogRedirector"
CALL, EVENT, INCLUDE = re.compile(r"\bNWNX_([A-Za-z0-9]+)_(\w+)\s*\("), re.compile(r"\bNWNX_(?:ON|SET|CLEAR)_[A-Z][A-Z_]*[A-Z]\b"), re.compile(r'^[ \t]*#include\s+"(\w+)"', re.M)
GUARD = re.compile(r"\bNWNXGetIsAvailable\s*\(|\b\w*PluginExists\s*\(")
GUARDED = """#include "nwnx_core"
// TRUE only on a server that has this NWNX plugin, such as "NWNX_Rename". Without NWNX the first question already says no, and the script goes on
int HasPlugin(string sPlugin) { return NWNXGetIsAvailable() && NWNX_Core_PluginExists(sPlugin); }"""


# ---- what NWNX can do -----------------------------------------------------------------------
class Function(NamedTuple):
    plugin: str
    name: str
    line: str     # as it is declared
    about: str
    include: str


class Event(NamedTuple):
    names: tuple  # those that belong together, such as _BEFORE and _AFTER
    title: str
    self: str     # who OBJECT_SELF is
    data: tuple   # ((tag, kind), ...)


def fold(text):
    return " ".join(text.split())


class Library:
    """What stands in the source of NWNX, read once"""
    def __init__(self, folder=None):
        self.folder = Path(folder or SOURCE)
        paths = [path for part in ("Core", "Compatibility", "Plugins") for path in (self.folder / part).rglob("*.nss")]
        self.paths = {path.stem.lower(): path for path in paths if not re.search(r"_t\d?$", path.stem)}  # the others are the makers' own tests

    @property
    def there(self):
        return "nwnx_core" in self.paths

    @functools.cached_property
    def version(self):
        """The build of the game it is for: 8193.37.17"""
        try:
            text = (self.folder / "CMakeLists.txt").read_text("utf-8")
            return ".".join(re.search(rf"TARGET_NWN_BUILD{part} +(\d+)", text)[1] for part in ("", "_REVISION", "_POSTFIX"))
        except (OSError, TypeError):
            return VERSION

    @functools.cached_property
    def image(self):
        """The Docker image with the same NWNX. Its makers name each by its commit, too, and that one never changes"""
        head = ""
        try:
            inside = self.folder / ".git"
            inside = (self.folder / inside.read_text("utf-8").split(":", 1)[1].strip()) if inside.is_file() else inside
            head = (inside / "HEAD").read_text("utf-8").strip()
            if head.startswith("ref: "):  # a branch: its commit stands in a file of its own
                head = (inside / head[5:]).read_text("utf-8").strip()
        except (OSError, IndexError):
            pass
        return f"nwnxee/unified:{head[:7] if self.there and re.fullmatch(r'[0-9a-f]{40}', head) else f'build{self.version}'}"

    @functools.cache
    def text(self, include):
        return self.paths[include].read_bytes().decode("cp1252", "replace").replace("\r\n", "\n")

    @functools.cached_property
    def functions(self):
        out = []
        for include, path in self.paths.items():
            plugin = path.parent.parent.name if "Plugins" in path.parts else "Core"
            text = self.text(include)
            for found in re.finditer(r"^(?:struct[ \t]+)?\w+[ \t]+(NWNX_\w+)[ \t]*\(([^;{}]*)\)[ \t]*;", text, re.M):
                above = []
                for line in reversed(text[:found.start()].rstrip("\n").split("\n")):
                    if not line.startswith("///"):
                        break
                    above.insert(0, line[3:].strip())
                about = re.split(r"\s@(?!ref|sa|nwn)\w+", " " + " ".join(above).replace("@brief", "", 1))[0]
                out.append(Function(plugin, found[1], fold(found[0]), fold(re.sub(r'@ref \w+ "([^"]*)"|@\w+(?:\{[^}]*\})?', r"\1", about)), include))
        return out

    @functools.cached_property
    def events(self):
        text, out = self.text("nwnx_events") if "nwnx_events" in self.paths else "", []
        for part in re.split(r"\n_{10,}\n", text.split("*/")[0]):
            names = re.findall(r"^\s*- (NWNX_[A-Z_*]+)", part, re.M)
            every = set(re.findall(r'"(NWNX_[A-Z_]+)"', text)) if any("*" in name for name in names) else ()
            names = [real for name in names for real in ([name] if "*" not in name else sorted(e for e in every if re.fullmatch(name.replace("*", ".+"), e)))]
            title, who = re.search(r"##\s*(.+)", part), re.search(r"`OBJECT_SELF`\s*=\s*(.+)", part)
            data = [(row[0], row[1]) for row in re.findall(r"^\s*([A-Z][A-Z0-9_]+)\s*\|\s*(\w+)\s*\|", part, re.M)]
            if names:
                out.append(Event(tuple(names), title[1].strip() if title else "", who[1].strip() if who else "", tuple(dict(data).items())))
        return out

    @functools.cached_property
    def helpers(self):
        """{include: plugins that its functions call besides its own}"""
        out = {}
        for include, path in self.paths.items():
            own = path.parent.parent.name if "Plugins" in path.parts else ""
            out[include] = {name for name, _ in CALL.findall(without_comments(self.text(include)))} & set(PLUGINS) - {own}
        return out

    def include_of(self, plugin):
        return next((f.include for f in self.functions if f.plugin == plugin), "")

    def with_all(self, includes):
        """These includes and all that they include themselves"""
        wanted, todo = {}, list(includes)
        while todo:
            if (name := todo.pop()) in self.paths and name not in wanted:
                wanted[name] = self.paths[name].read_bytes()
                todo += [one.lower() for one in INCLUDE.findall(self.text(name))]
        return wanted


@functools.cache
def library():
    return Library()


def needed():
    if not library().there:
        raise ValueError(f"The files of NWNX aren't here, so its functions, events and include files can't be read. {GET} They are also at {SITE}. Nothing was changed.")
    return library()


SAID = ((r"\bdrop(?:s|ped|ping)?\b", "drop item input"), (r"\bpick\w* \w* ?up|\btakes? (?:an?|the) item", "acquire item"), (r"\bputs? \w* ?on\b|\bwears?\b", "equip"), (r"\btakes? \w+ ?off\b", "unequip"),
        (r"\b(?:logs? in|joins?|connects?)\b", "client connect"), (r"\b(?:logs? out|leaves? the (?:server|game)|disconnects?)\b", "client disconnect"), (r"\bsneak\w*|\bhides? in\b", "stealth"),
        (r"\bsells?\b", "store request sell"), (r"\bbuys?\b", "store request buy"), (r"\brenam\w*|\bother names?\b", "rename name override"), (r"\bdiscord|slack\b", "webhook"),
        (r"\b(?:talks?|says?|speaks?|chats?)\b", "chat message"), (r"\bdatabase\b", "sql query"), (r"\bprices?\b", "mark up gold value"), (r"\bfaster|slower\b", "movement rate"),
        (r"\blooks? at\b", "examine object"), (r"\bopens? (?:his|her|their|the) (?:bag|inventory)\b", "inventory open"), (r"\bmaster\b", "dm"), (r"\btrades?\b", "barter"), (r"\bspells?\b", "spell"),
        (r"\bhid(?:e|den|es)\b(?! in)|\binvisible\b", "visibility override"), (r"\bpaus\w+", "toggle pause"), (r"\bshut\w* down\b", "shutdown"), (r"\bdies|died|killed\b", "death killer"))
EMPTY = set("a an and any are as at be before after by can could do does for from function functions event events get give has have how i if in into is it its make me my nwnx of on one or our own plugin player players "
            "script scripts set some that the their them there this to use used want what when which who whose with without you your happens run runs somebody someone something server".split())


def bare(word):
    """The word without its ending, so that "drops" finds "drop" """
    word = word.lower()
    for ending in ("ing", "ies", "ed", "es", "s"):
        if word.endswith(ending) and len(word) - len(ending) > 2:
            word = word[:-len(ending)] + ("y" if ending == "ies" else "")
            return word[:-1] if ending in ("ing", "ed") and re.search(r"([bdgmnprt])\1$", word) else word
    return word


def parts(name):
    """The words in a name: SetPCNameOverride, NWNX_ON_USE_FEAT_BEFORE"""
    return {bare(word) for word in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", name.removeprefix("NWNX_"))}


def words_of(text):
    more = " ".join(add for pattern, add in SAID if re.search(pattern, text, re.I))
    said = [bare(word) for word in re.findall(r"[A-Za-z#]+", text) if word.lower() not in EMPTY]
    return Counter({**dict.fromkeys((bare(word) for word in more.split()), 2), **{word: 2 for word in said}})


def weigh(wanted, *fields):
    """fields: (words, how much one of them counts)"""
    return sum(max((weight * much for words, weight in fields if word in words), default=0) for word, much in wanted.items())


def found(text, most=6):
    """What of NWNX does that, from words, or from a piece of a name -> lines"""
    wanted = words_of(text)
    if not wanted:
        raise ValueError('Say what it should do, such as "rename players" or "when a player drops an item".')
    plugins = sorted(((weigh(wanted, (parts(name), 3), ({bare(w) for w in words.split()}, 2), ({bare(w) for w in re.findall(r"\w+", what)}, 1)), name) for name, (what, words) in PLUGINS.items()), reverse=True)
    best = [name for much, name in plugins[:3] if much >= max(3, plugins[0][0] * 0.6)]
    if re.match(r"\W*(?:which event |what happens )?when(?:ever)?\b", text, re.I):
        best = ["Events"]
    out = ["Plugins: " + "; ".join(f"{name}: {PLUGINS[name][0]}" for name in best) + "."] if best else []
    if not library().there:
        return [*out, f"Its functions and events can't be read here. {GET} They are also at {SITE}."]
    lib, exact = library(), re.findall(r"NWNX_\w+", text)
    rare = Counter(word for one in lib.functions for word in parts(one.name))
    much = lambda one: weigh({word: n * (1 if rare[word] < 25 else 0.5) for word, n in wanted.items()}, (parts(one.name), 3), ({bare(w) for w in re.findall(r"[A-Za-z]+", one.about)}, 1.2)) + (
        2 if one.plugin in best else 0) + (99 if any(name.lower() in one.name.lower() for name in exact) else 0) - len(parts(one.name)) * 0.2
    functions = sorted(((much(one), -n, one) for n, one in enumerate(lib.functions) if one.plugin != "Redis" or "redi" in wanted), reverse=True)
    events = sorted(((max(weigh(wanted, (parts(name), 3)) for name in one.names) + weigh(wanted, (parts(one.title) | {bare(w) for w in one.self.split()}, 1)) - 0.5 * len(parts(one.title))
                      + (99 if any(name.startswith(tuple(exact)) for name in one.names) and exact else 0), -n, one) for n, one in enumerate(lib.events)), reverse=True)
    top = max([functions[0][0] if functions else 0, events[0][0] if events else 0, 5])
    for _, _, one in [row for row in events if row[0] >= max(5, top * 0.7)][:3]:
        close = sorted(one.names, key=lambda name: -weigh(wanted, (parts(name), 3)))
        near = [name for name in close if weigh(wanted, (parts(name), 3)) == weigh(wanted, (parts(close[0]), 3))][:4]
        out.append(f"Event {', '.join(near)}. OBJECT_SELF: {one.self.rstrip('. ') or 'see nwnx_events'}." + (f" Data: {', '.join(f'{tag} ({kind})' for tag, kind in one.data[:10])}." if one.data else ""))
    for _, _, one in [row for row in functions if row[0] >= max(5, top * 0.6)][:most]:
        out.append(f"{one.line}  // {one.include}{': ' + one.about[:170] if one.about else ''}")
    if not any(line.startswith(("Event", *("void", "int", "string", "struct", "object", "float", "effect", "itemproperty", "json", "location"))) for line in out[1 if best else 0:]):
        out.append("No function or event has these words. Try others, or read_script(\"nwnx_...\") of the plugin.")
    return out


HOW_EVENTS = ('An event: NWNX_Events_SubscribeEvent("NWNX_ON_..._BEFORE", "my_script") in the module\'s OnModuleLoad. In my_script NWNX_Events_GetEventData("TAG") gives the data, StringToObject() an object of it, '
              "and NWNX_Events_SkipEvent() in a _BEFORE stops it.")


def about(text):
    lines = found(text)
    out = [f"NWNX for build {library().version}:", *lines]
    if any(line.startswith("Event") for line in lines):
        out.append(HOW_EVENTS)
    if library().there:
        out.append("Its includes go into the module with nwnx_server(\"get the includes\"). Ask before the first call, so that the module still works without NWNX (guide nwnx): if (HasPlugin(\"NWNX_"
                   f"{next((name for name in PLUGINS if lines[0].startswith(f'Plugins: {name}:')), 'Events')}\")) ...")
    return "\n".join(out)


# ---- what a module uses ---------------------------------------------------------------------
class Uses:
    """Which plugins the scripts of a module call. files: {name: bytes}"""
    def __init__(self, files):
        self.plugins, self.events, self.unknown, self.bare, self.missing, self.versions = defaultdict(set), defaultdict(set), defaultdict(set), [], set(), []
        lib = library()
        code = {name[:-4].lower(): without_comments(data.decode("cp1252", "replace")) for name, data in files.items() if name.lower().endswith(".nss")}
        self.includes = {name for name in code if name in lib.paths or name.startswith(("nwnx_", "inc_nwnx"))}
        known, names = {one.name for one in lib.functions}, {name for one in lib.events for name in one.names}
        handlers = {hit.lower() for text in code.values() for hit in re.findall(r'\bNWNX_\w+\s*\([^;]*?"(\w{1,16})"\s*[,)]', text)}
        for name, text in code.items():
            if name in self.includes:
                if lib.there and name in lib.paths and re.sub(r"\s+", "", without_comments(lib.text(name))) != re.sub(r"\s+", "", text):
                    self.versions.append(name)
                continue
            calls = [(plugin, function) for plugin, function in CALL.findall(text)]
            for plugin, function in calls:
                self.note(plugin, name)
                full = f"NWNX_{plugin}_{function}"
                if plugin not in (*PLUGINS, "Core", "Consts") or known and full not in known and not re.search(rf"\b(?!return\b)\w+\s+{full}\s*\([^;{{}}]*\)\s*\{{", text):
                    self.unknown[full].add(name)
            for event in set(EVENT.findall(text)):
                self.heard(event, name)
                if names and event not in names and not event.startswith(tuple(one for one, _ in EVENT_OF)):
                    self.unknown[event].add(name)
            asked = [one.lower() for one in INCLUDE.findall(text)]
            for one in asked:
                if one.startswith("nwnx_") and one not in code:
                    self.missing.add(one)
                for plugin in lib.helpers.get(one, ()):
                    self.note(plugin, name)
            reach = {name, *asked, *(two.lower() for one in asked for two in INCLUDE.findall(code.get(one, "")))}
            if calls and "main" in text and name not in handlers and not any(GUARD.search(code.get(one, "")) for one in reach - self.includes):
                self.bare.append(name)
        for name, data in files.items():  # scripts whose text isn't in the module: the names stand in what was compiled, too
            if name.lower().endswith(".ncs") and name[:-4].lower() not in code and b"NWNX_" in data:
                for hit in set(re.findall(rb"NWNX_\w+", data)):
                    hit = hit.decode("latin1")
                    if hit.startswith("NWNX_ON_"):
                        self.heard(hit, name[:-4])
                    elif hit[5:] in PLUGINS:
                        self.plugins[hit[5:]].add(name[:-4])

    def note(self, plugin, script):
        if plugin in PLUGINS:
            self.plugins[plugin].add(script)

    def heard(self, event, script):
        self.events[event].add(script)
        self.plugins["Events"].add(script)
        for beginning, plugin in EVENT_OF:
            if event.startswith(beginning):
                self.plugins[plugin].add(script)

    def on(self, more=()):
        """The plugins to switch on, with those that they need"""
        out = {*self.plugins, *more}
        return sorted(out | {need for plugin in out for need in NEEDS.get(plugin, ())})

    def told(self):
        """What to know about the scripts -> lines"""
        out = [f"Without NWNX these do nothing: {plugin} ({PLUGINS[plugin][0]}): {listed(scripts)}" for plugin, scripts in sorted(self.plugins.items())]
        if self.bare:
            out.append(f"NOT GUARDED: {listed(self.bare)}. Without NWNX a script stops at its first NWNX call, and the rest of it isn't done. Ask first (change_script), with nwnx_core included:\n{GUARDED}")
        for name, scripts in sorted(self.unknown.items())[:12]:
            instead = " It is NWNX_Core_PluginExists now." if name.endswith("Util_PluginExists") else ""
            out.append(f"NOT IN NWNX {library().version}: {name} ({listed(scripts)}).{instead or near(name)}")
        if self.missing:
            out.append(f"Includes that the module doesn't have: {', '.join(sorted(self.missing))}. nwnx_server(\"get the includes\") brings them.")
        if self.versions:
            out.append(f"Includes of another version than {library().version}: {listed(self.versions)}. nwnx_server(\"get the includes\") renews them, then compile the scripts that use them again.")
        return out


def near(name):
    """The function that has nearly this name"""
    import difflib
    close = difflib.get_close_matches(name, [one.name for one in library().functions] + [n for one in library().events for n in one.names], 1, 0.8)
    return f" Do you mean {close[0]}?" if close else ""


def listed(names, most=8):
    names = sorted(names)
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def includes_for(files, text=""):
    """{file: bytes} of the include files that the module's scripts need, or that the words name"""
    lib, uses = needed(), Uses(files)
    said = {bare(word) for word in re.findall(r"[A-Za-z]+", text)}
    wanted = {"nwnx_core", *uses.missing, *uses.versions, *(lib.include_of(p) for p in uses.plugins), *re.findall(r"\bnwnx_\w+", text.lower())}
    wanted |= {lib.include_of(plugin) for plugin in PLUGINS if bare(plugin) in said or f"nwnx_{plugin}".lower() in text.lower()}
    if re.search(r"\b(?:all|every)\b", text, re.I):
        wanted |= {lib.include_of(plugin) for plugin in PLUGINS}
    if unknown := {name for name in re.findall(r"\bnwnx_\w+", text.lower())} - set(lib.paths) - {f"nwnx_{plugin}".lower() for plugin in PLUGINS}:
        raise ValueError(f"NWNX {lib.version} has no {', '.join(sorted(unknown))}. It has: {', '.join(sorted(lib.paths))}. Nothing was changed.")
    return {f"{name}.nss": data for name, data in lib.with_all(sorted(wanted - {""})).items()}


# ---- a server from a sentence ---------------------------------------------------------------
class Setting(NamedTuple):
    pattern: str
    key: str
    value: object  # a text, or what makes one of the match
    says: str


YES = r"(?:is|=|:|to|of|as)?\s*"
WISHES = (
    Setting(r"\bports?\s*" + YES + r"(\d{2,5})\b", "NWN_PORT", lambda m: m[1], "port {}"),
    Setting(r"\b(?:for |up to |max(?:imum)?(?: of)? )*(\d{1,3})\s*(?:players?|people|persons|slots|friends)\b", "NWN_MAXCLIENTS", lambda m: m[1], "{} players"),
    Setting(r"\blevels? (\d+) ?(?:to|-|until) ?(\d+)\b", "NWN_MINLEVEL NWN_MAXLEVEL", lambda m: (m[1], m[2]), "levels {} to {}"),
    Setting(r"\b(?:max(?:imum)? level|levels? (?:up )?to) " + YES + r"(\d+)\b", "NWN_MAXLEVEL", lambda m: m[1], "levels up to {}"),
    Setting(r"\b(?:no|without|disable) (?:pvp|player killing)\b|\bpvp (?:off|none)\b", "NWN_PVP", "0", "players can't fight each other"),
    Setting(r"\bparty pvp\b|\bpvp (?:only )?(?:between|for|of) part(?:y|ies)\b", "NWN_PVP", "1", "only parties can fight each other"),
    Setting(r"\b(?:full |with |allow )?pvp(?: on| allowed)?\b", "NWN_PVP", "2", "players can fight each other"),
    Setting(r"\b(?:very hard|very difficult|deadly)\b(?: difficulty)?", "NWN_DIFFICULTY", "4", "very difficult"),
    Setting(r"\b(?:hard ?core|hard|difficult|normal|d&d) (?:difficulty|rules)\b", "NWN_DIFFICULTY", "3", "full rules"),
    Setting(r"\beasy\b(?: difficulty)?", "NWN_DIFFICULTY", "1", "easy"),
    Setting(r"\b(?:not|isn'?t|never|un)[ -]?(?:public|listed)\b|\bprivate\b|\bonly for (?:my )?friends\b", "NWN_PUBLICSERVER", "0", "not in the public list"),
    Setting(r"\bpublic(?:ly)?(?: listed)?\b|\bin the (?:public |server )?list\b|\blisted\b", "NWN_PUBLICSERVER", "1", "in the game's public list of servers"),
    Setting(r"\blocal (?:vault|characters)\b|\bown characters from (?:home|their computers?)\b", "NWN_SERVERVAULT", "0", "characters stay on the players' computers"),
    Setting(r"\bserver ?vault\b", "NWN_SERVERVAULT", "1", "characters stay on the server"),
    Setting(r"\b(?:any|illegal) characters?\b|\bno (?:elc|legal characters?)\b", "NWN_ELC", "0", "characters aren't checked"),
    Setting(r"\b(?:only )?legal characters?\b|\belc\b", "NWN_ELC", "1", "only legal characters"),
    Setting(r"\bone party\b", "NWN_ONEPARTY", "1", "all in one party"),
    Setting(r"\breload\w* when (?:it is )?empty\b|\bstart\w* anew when (?:it is )?empty\b", "NWN_RELOADWHENEMPTY", "1", "starts the module anew when nobody is left"),
    Setting(r"\bno pause\b|\bwithout pause\b", "NWN_PAUSEANDPLAY", "0", "players can't pause"),
)
NAMED = re.compile(r"\b(?:called|named|(?:server ?)?name(?: is| it)?|call it)\s*[:=]?\s*(?:\"([^\"]+)\"|'([^']+)'|“([^”]+)”|((?:[A-Z][\w'’-]*|of|the|and|in)(?: (?:[A-Z][\w'’-]*|of|the|and|in))*))")
SECRET = re.compile(r"\b(?:(dm|dungeon master|admin(?:istrator)?|player)s?'?s? )?passwords?\s*" + YES + r"(?:\"([^\"]*)\"|'([^']*)'|(\S+))", re.I)
PLAIN = {"NWN_PORT": "5121", "NWN_MAXCLIENTS": "32", "NWN_MINLEVEL": "1", "NWN_MAXLEVEL": "40", "NWN_PVP": "1", "NWN_DIFFICULTY": "3", "NWN_PUBLICSERVER": "0", "NWN_SERVERVAULT": "1", "NWN_ELC": "1",
         "NWN_ILR": "1", "NWN_ONEPARTY": "0", "NWN_PAUSEANDPLAY": "1", "NWN_RELOADWHENEMPTY": "0", "NWN_AUTOSAVEINTERVAL": "0", "NWN_GAMETYPE": "0"}
RANGE = {"NWN_PORT": (1024, 65535), "NWN_MAXCLIENTS": (1, 254), "NWN_MINLEVEL": (1, 60), "NWN_MAXLEVEL": (1, 60)}
IDLE = set("a an and also as at be can could for from have host i in is it let linux me module my nwnx on our please prepare put ready run server servers set so start that the then to up us use using want we "
           "with you your make new everything needs needed folder docker game people players player but not only which will should would like now again it's its play them they their of this by".split())


def understood(text):
    """-> ({setting: value}, {password's setting: value}, [plugins named], [what was understood], [words that said nothing])"""
    settings, secrets, said, left = {}, {}, [], text
    take = lambda hit: left[:hit.start()] + " " * (hit.end() - hit.start()) + left[hit.end():]
    while hit := SECRET.search(left):
        value = next((one for one in hit.groups()[1:] if one is not None), "")
        who = {"d": "NWN_DMPASSWORD", "a": "NWN_ADMINPASSWORD"}.get((hit[1] or "p")[0].lower(), "NWN_PLAYERPASSWORD")
        secrets[who] = value.rstrip(",.;") if hit[4] else value
        left = take(hit)
    if hit := NAMED.search(left):
        settings["NWN_SERVERNAME"] = next(one for one in hit.groups() if one).strip()
        said.append(f"called \"{settings['NWN_SERVERNAME']}\"")
        left = take(hit)
    for wish in WISHES:
        if hit := re.search(wish.pattern, left, re.I):
            values = wish.value(hit) if callable(wish.value) else wish.value
            values = values if isinstance(values, tuple) else (values,)
            keys = wish.key.split()
            if not any(key in settings for key in keys):
                settings |= dict(zip(keys, values))
                said.append(wish.says.format(*values))
            left = take(hit)
    for key, value in settings.items():
        if key in RANGE and not RANGE[key][0] <= int(value) <= RANGE[key][1]:
            raise ValueError(f"{value} can't be: {key[4:].lower()} goes from {RANGE[key][0]} to {RANGE[key][1]}. Nothing was made.")
    if int(settings.get("NWN_MINLEVEL", 1)) > int(settings.get("NWN_MAXLEVEL", 60)):
        raise ValueError("The lowest level is above the highest. Nothing was made.")
    plugins = [name for name in PLUGINS if re.search(rf"\b(?:nwnx_)?{name}\b(?= plugin)|\bplugins?:? (?:[\w, ]*\W)?{name}\b|\b(?:with|and) (?:the )?{name}\b(?! vault)", left, re.I)]
    for name in plugins:
        left = re.sub(rf"\b(?:nwnx_)?{name}\b", " ", left, flags=re.I)
    if int(settings.get("NWN_MAXLEVEL", 40)) > 40:
        plugins.append("MaxLevel")
        said.append("levels above 40 need the plugin MaxLevel, and exptable.2da with a row for each of them in a hak")
    rest = [word for word in re.findall(r"[\w'’-]{2,}", left) if word.lower() not in IDLE and word.lower() not in ("plugin", "plugins")]
    return settings, secrets, list(dict.fromkeys(plugins)), said, rest


def quoted(value):
    """A value as both a shell and docker compose read it"""
    if re.search(r"[\r\n\0]", value):
        raise ValueError("A name or password is one line. Nothing was made.")
    if "'" not in value:
        return f"'{value}'"
    if not re.search(r'["\\$`]', value):
        return f'"{value}"'
    raise ValueError("A name or password can't hold ' together with one of \" \\ $ `. Nothing was made.")


def read_settings(path):
    """{name: value} and the plugins that somebody asked for, from a file of settings"""
    try:
        text = path.read_text("utf-8")
    except OSError:
        return {}, []
    extra = re.search(r"(?m)^# also switched on, for somebody asked for them: (.+)$", text)
    return ({key: value.strip()[1:-1] if value.strip()[:1] in ("'", '"') else value.strip() for key, value in re.findall(r"(?m)^(\w+)=(.*)$", text)}, [one.strip() for one in extra[1].split(",")] if extra else [])


SETTINGS_HEAD = """# Settings of the server. Change them here or tell the agent; server.sh and docker-compose.yml read them. After a change: bash server.sh restart
# Passwords stand in passwords.env, never here.
# NWNX: https://nwnxee.github.io/unified tells the settings of each plugin
"""
SECRETS_HEAD = """# Passwords. git ignores this file: don't send it to others. Empty: none. In single quotes, one line each.
# DM and admin without a password: then nobody can enter as one through this server.
"""
SECRETS = ("NWN_PLAYERPASSWORD", "NWN_DMPASSWORD", "NWN_ADMINPASSWORD")

COMPOSE = """# The server in Docker: bash server.sh start. Settings are in server.env, passwords in passwords.env.
services:
  nwserver:
    image: {image}
    env_file:
      - server.env
      - passwords.env
    environment:
      NWN_TAIL_LOGS: "n"
    ports:
      - "{port}:{port}/udp"
    volumes:
      - ./home:/nwn/home
      - ./logs:/nwn/run/logs.0
    stdin_open: true
    tty: true
    stop_grace_period: 60s
    restart: unless-stopped
"""

SCRIPT = Path(__file__).with_name("server.sh")  # goes into the folder of each server


def folder_of(module):
    return allowed.WORKSPACE / "servers" / re.sub(r"[^\w.-]+", "_", Path(module).stem.removesuffix("_agent"))


def written(path, text):
    """With the line ends of Linux: a shell script with others doesn't run"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8", newline="\n")


def brought(source, target):
    """Copies a file, unless it is there already as it is"""
    target.parent.mkdir(parents=True, exist_ok=True)
    if not (target.is_file() and (new := source.stat()) and (old := target.stat()).st_size == new.st_size and abs(old.st_mtime - new.st_mtime) < 2):
        partial = target.with_name(target.name + ".partial")
        shutil.copy2(source, partial)
        partial.replace(target)


def prepare(module, text):
    """Writes the folder of a server -> (folder, what to say). What players made on it, passwords and settings that somebody changed there stay"""
    with_anvil, no_anvil = anvil.WANTED.search(text), anvil.WITHOUT.search(text)
    wishes, secrets, asked, said, rest = understood(anvil.WITHOUT.sub(" ", text) if no_anvil else anvil.WANTED.sub(" ", text))
    for value in (*wishes.values(), *secrets.values()):
        quoted(value)
    parcel = release.Parcel(module)
    folder, name = folder_of(module), Path(module).stem.removesuffix("_agent")
    if not re.fullmatch(r"[\w .-]+", name):
        raise ValueError(f"The module's name {name!r} has letters that a server may stumble over. Save it under another name first. Nothing was made.")
    uses, home, lib = Uses(parcel.files), folder / "home", library()
    kept, extra = read_settings(folder / "server.env")
    extra = list(dict.fromkeys([*extra, *asked]))
    of_anvil = anvil.Server() if not no_anvil and (with_anvil or anvil.SIGN in kept) else None  # who chose it once keeps it until they say otherwise
    kept = kept if of_anvil else {key: value for key, value in kept.items() if not key.startswith("ANVIL_")}
    image = of_anvil.image if of_anvil else lib.image
    plugins = uses.on(extra)
    wrong, _, only_here = release.check(parcel)
    pack, names = {f"modules/{name}.mod": Path(module)}, {}
    for hak in parcel.haks:
        if (path := release.hakbox.hak_path(hak)).is_file() and path != release.hakbox.games_own(hak.lower()):
            pack[f"hak/{hak.lower()}.hak"] = path
            if hak != hak.lower() and " " not in hak:
                names[f"hak/{hak.lower()}.hak"] = f"hak/{hak}.hak"
    if parcel.tlk:
        pack |= {f"tlk/{path.name.lower()}": path for path in (release.tlk_path(parcel.tlk), release.tlk_path(f"{parcel.tlk}f")) if path.is_file()}
    built = anvil.plugins_of(allowed.WORKSPACE) if of_anvil else {}
    pack |= {f"anvil/Plugins/{one}/{path.relative_to(where).as_posix()}": path for one, where in built.items() for path in where.rglob("*") if path.is_file()}
    pack |= {f"override/{path.name}": path for alias in ("OVERRIDE", "DEVELOPMENT") for path in only_here.get(alias, ())}
    list_of = folder / "made.json"
    before = set(release.remembered(list_of).get("home", ()))
    for target, source in pack.items():
        brought(source, home / target)
    for gone in before - set(pack):
        (home / gone).unlink(missing_ok=True)
    written(list_of, json.dumps({"home": sorted(pack)}, indent=1))
    written(home / "names.txt", "".join(f"{small} {wanted}\n" for small, wanted in names.items()))

    settings = {**PLAIN, "NWN_SERVERNAME": parcel.title.replace("\n", " ") or name, **{k: v for k, v in kept.items() if not re.fullmatch(r"NWNX_\w+_SKIP(?:_ALL)?", k)}, **wishes, "NWN_MODULE": name}
    more = {"NWNX_CORE_LOG_LEVEL": "6"}
    if "SQL" in plugins:
        more |= {"NWNX_SQL_TYPE": "SQLITE", "NWNX_SQL_DATABASE": name.replace(" ", "_").lower()}
    if "MaxLevel" in plugins:
        more["NWNX_MAXLEVEL_MAX"] = str(max(41, int(settings["NWN_MAXLEVEL"])))
    if of_anvil:
        more[anvil.SIGN] = "false"
    if "Experimental" in plugins:
        more["NWNX_CORE_LOAD_EXPERIMENTAL_PLUGIN"] = "y"
    settings = {**more, **settings, **({"NWNX_MAXLEVEL_MAX": more["NWNX_MAXLEVEL_MAX"]} if "NWN_MAXLEVEL" in wishes and "MaxLevel" in plugins else {})}
    line = lambda key, value: f"{key}={quoted(value)}\n"
    env = SETTINGS_HEAD + "".join(line(k, v) for k, v in settings.items() if not k.startswith("NWNX_"))
    env += "\n# NWNX: every plugin is off, except those that the module's scripts use\nNWNX_CORE_SKIP_ALL='y'\n" + "".join(line(f"NWNX_{plugin.upper()}_SKIP", "n") for plugin in sorted({*plugins, LOGS}))
    env += "".join(line(k, v) for k, v in settings.items() if k.startswith("NWNX_"))
    if extra:
        env += f"# also switched on, for somebody asked for them: {', '.join(extra)}\n"
    written(folder / "server.env", env)
    old = read_settings(folder / "passwords.env")[0]
    if secrets or not (folder / "passwords.env").is_file():
        written(folder / "passwords.env", SECRETS_HEAD + "".join(line(key, {**dict.fromkeys(SECRETS, ""), **old, **secrets}[key]) for key in dict.fromkeys((*SECRETS, *old))))
    written(folder / ".gitignore", "passwords.env\nlogs/\nhome/servervault/\nhome/database/\nhome/cryptographic_secret\n")
    written(folder / "docker-compose.yml", COMPOSE.format(image=image, port=settings["NWN_PORT"]))
    written(folder / "server.sh", SCRIPT.read_text("utf-8"))
    (folder / "logs").mkdir(exist_ok=True)

    much = sum(source.stat().st_size for source in pack.values())
    out = [f"Prepared: {folder}, {len(pack)} files for the server ({much / 1e6:.0f} MB), for build {lib.version if not of_anvil else of_anvil.number} of the game with {image}."]
    out.append(f"Understood: {', '.join(said)}." if said else "")
    out.append(f"Chosen: port {settings['NWN_PORT']}/udp, {settings['NWN_MAXCLIENTS']} players, \"{settings['NWN_SERVERNAME']}\", {'in' if settings['NWN_PUBLICSERVER'] == '1' else 'not in'} the public list. All of it is in server.env.")
    out.append(f"NWNX plugins switched on: {', '.join(plugins)}." if plugins else "No script of the module uses NWNX yet, so all its plugins are off.")
    out.append("Passwords are in passwords.env, which git ignores." if any({**old, **secrets}.values()) else "There is no password yet: whoever knows the address can enter. passwords.env takes them, and git ignores it.")
    if of_anvil:
        out.append(f"With Anvil {of_anvil.number}, for plugins in C#. {'Its plugins from this workspace: ' + ', '.join(built) if built else 'There is no built plugin in this workspace yet: it starts without one'}. The first start downloads about 340 MB, "
                   "and it needs Docker: without it server.sh starts only NWNX.")
        if of_anvil.nwnx and of_anvil.nwnx != lib.image:
            out.append(f"Its NWNX is {of_anvil.nwnx}, and the include files here are those of {lib.image}. If a script says that a function is not there, that is why.")
        if gone := sorted({*plugins} & {*of_anvil.lacks}):
            out.append(f"MISSING: Anvil's server has no {', '.join(gone)}, and the scripts of this module use {'it' if len(gone) == 1 else 'them'}.")
    if "SQL" in plugins:
        out.append(f"SQL uses {settings['NWNX_SQL_TYPE']}: for MySQL or PostgreSQL set NWNX_SQL_TYPE, _HOST, _USERNAME and _DATABASE in server.env, and NWNX_SQL_PASSWORD in passwords.env.")
    if "Redis" in plugins and "NWNX_REDIS_HOST" not in settings:
        out.append("Redis needs NWNX_REDIS_HOST in server.env.")
    out += [f"MISSING OR BROKEN: {one}" for one in wrong] + uses.told()
    if later(parcel.game, lib.version):
        out.append(f"The module wants game {parcel.game} or later, and this server is {lib.version}: it won't load it.")
    if rest:
        out.append(f"Not understood, so not used: {', '.join(dict.fromkeys(rest))}.")
    return folder, [line for line in out if line]


def later(wanted, there):
    """Is the first build later than the other? "1.89.8193.37" and "8193.37-17" both name one, "1.89" doesn't"""
    first, second = ([int(n) for n in re.findall(r"\d+", hit[0])] if (hit := re.search(r"\b8\d{3}\b[\d.-]*", text or "")) else [] for text in (wanted, there))
    return bool(first) and first > second[:len(first)]


# ---- on Linux -------------------------------------------------------------------------------
def native(folder, *words, wait=100):
    """Runs server.sh and gives what it said. A program of Linux gives nothing back to one of Windows, so it writes a file. "" if it is still at work"""
    said = folder / "logs" / "told.txt"
    said.parent.mkdir(exist_ok=True)
    said.unlink(missing_ok=True)
    script, bash = as_linux(folder / "server.sh"), "/bin/bash"
    began = outside.begin([bash, script, "--told", *words])
    end = time.time() + wait
    while time.time() < end:
        if said.is_file():
            began.poll()
            return said.read_text("utf-8", "replace")
        time.sleep(0.3)
    return ""


def to_do(folder):
    """What the user does with the folder if this computer isn't the server"""
    return (for_whom("Give the user these three commands, with their own server's name (Docker must be on it, see server.sh for the way without):\n",
                     "THREE COMMANDS START IT, with your own server's name in them. Docker must be on it, and server.sh says how it goes without:\n") +
            f"  scp -r \"{folder}\" you@your-server:{folder.name}\n  ssh you@your-server\n  cd {folder.name} && bash server.sh start\n"
            f"Players outside of {for_whom('their', 'your')} network reach it only if port {read_settings(folder / 'server.env')[0].get('NWN_PORT', '5121')}/udp is open in the server's firewall and router. "
            "Afterwards \"bash server.sh log\" writes logs/nwnx.txt: " + for_whom("copied into the workspace, nwnx_server(\"what went wrong in nwnx.txt\") reads it.", "put its lines in here if something is wrong."))


def operate(folder, how):
    """start, stop, restart, status, log on this computer, or the words for the user"""
    if not (folder / "server.sh").is_file():
        raise ValueError(f"There is no server in {folder} yet. nwnx_server(\"run my module\") prepares it.")
    if not on_linux():
        return to_do(folder) if how == "start" else f"The server runs on Linux, not here. There, in its folder: bash server.sh {how}"
    if how in ("start", "restart") and not allowed.may_go_online("server"):
        no = ("no server", False) in allowed.once
        raise allowed.NotAllowed(("The user said no, so it was not started." if no else f"It is prepared, but not started: that downloads the server and opens a port, and only the user allows it. They can add this "
                                  f"line to {allowed.FILE}: {allowed.ONLINE['server'].line}\nOnly the user changes that file, never you.") + f"\nThey can also start it themselves: cd '{as_linux(folder)}' && bash server.sh start")
    said = native(folder, how)
    if not said:
        return f"server.sh {how} is still at work: the first start downloads about 300 MB, with Anvil 340 MB. Ask again with nwnx_server(\"status\")."
    ended = re.search(r"ended (\d+)\s*$", said)
    body = said[:ended.start()].strip() if ended else said
    if ended and ended[1] != "0":
        return f"NOT DONE: server.sh {how} ended with a fault.\n{body[-1500:]}\n{told_of(body)}".strip()
    return body[-3000:]


# ---- its log --------------------------------------------------------------------------------
class Cause(NamedTuple):
    looks: str
    means: str   # {0}, {1}: what the pattern found
    helps: str
    ends: bool = False  # the server doesn't run after it


CAUSES = tuple(Cause(re.compile(looks, re.I), *more) for looks, *more in (
    (r"Expected build ([\d.]+), got build ([\d.]+)", "NWNX is made for build {0} of the game, and the server is build {1}.", "Take both of the same build: the Docker image has the right pair, or the NWNX release with the number of your server.", True),
    (r"POSTFIX VERSION MISMATCH: EXPECTED: (\d+), GOT: (\d+)", "NWNX is made for the last number {0} of the game's build, and the server has {1}. It runs, but may crash.", "Take NWNX and the server of the same build."),
    (r"Could not determine build version", "NWNX doesn't know this server program.", "Use nwserver-linux of the dedicated server package, not one from Steam.", True),
    (r"object '([^']*NWNX\w*\.so)' from LD_PRELOAD cannot be preloaded", "The system didn't load {0}, so the server runs without NWNX.", "Is NWNX_FOLDER the unpacked NWNX-EE.zip, and the system 64-bit x86 with a recent glibc? The Docker image has all of it."),
    (r"Unable to load plugin '([^']+)': .*?((?:GLIBC|GLIBCXX|CXXABI)_[\d.]+)' not found", "The plugin {0} needs a newer system ({1}).", "Use the Docker image, or a newer Linux."),
    (r"Unable to load plugin '([^']+)': ([^:\s]+): cannot open shared object file", "The plugin {0} needs the library {1}, which the system doesn't have.", "Install the package that holds it, or use the Docker image, which has all of them. If no script needs the plugin, switch it off."),
    (r"Unable to load plugin '([^']+)': (.+)", "The plugin {0} wasn't loaded: {1}", "Is it of the same release as NWNX_Core.so? Unpack NWNX-EE.zip anew."),
    (r"Plugin '(\w+)' is not loaded but NWScript '(\w*)' tried to call function '(\w+)'", "The script {1} calls {0}_{2}, but the plugin {0} is switched off.", "nwnx_server(\"run my module\") prepares the folder anew and switches on what the scripts use now. By hand: {0}_SKIP=n in capitals, in server.env."),
    (r"Plugin '(\w+)' does not have an event '(\w+)' registered\. \(NWScript: '(\w*)'", "The script {2} calls {0}_{1}, which this NWNX doesn't have.", "The include files belong to another version: nwnx_server(\"get the includes\"), then compile that script again."),
    (r"Plugin (\w+) does not expose a function named '(\w+)'", "{0} has no function {1} in this version.", "Get the includes anew and compile the scripts that use it again."),
    (r"Bad NWNX ABI call detected: \"([^\"]+)\" from (\w+)\.nss|NWNX ABI has changed", "A script was compiled with include files of a very old NWNX.", "nwnx_server(\"get the includes\"), then compile all scripts that use NWNX again."),
    (r"Plugin '(\w+)' failed event '(\w+)'\. Error: (.+)", "{0}_{1} gave up: {2}", "Look at what the script hands to it: often an object that isn't there any more, or an argument of the wrong kind."),
    (r"Script chunk '(.*?)' for event '(\w+)' failed with error -> (.+)", "The piece of script for {1} doesn't compile: {2}", "Correct that text, or subscribe a script of its own instead."),
    (r"NWNX function '(\w+)\W+\w*' in ExecuteScriptChunk\(\) was blocked", "NWNX functions in ExecuteScriptChunk are switched off.", "Use a script of its own, or NWNX_CORE_ALLOW_NWNX_FUNCTIONS_IN_EXECUTE_SCRIPT_CHUNK=y in server.env."),
    (r"(?:Targeting \w+, but no \w+ support|Invalid database type selected|Reconnect attempt \d+ out of \d+ failed: (.*)|Database connection lost)", "NWNX_SQL has no connection to its database. {0}", "Check NWNX_SQL_TYPE, _HOST, _USERNAME and _DATABASE in server.env and the password in passwords.env. In Docker, localhost is the container itself."),
    (r"Failed to prepare statement: (.+)|Failure Message\. Query ID: '\w+', \"(.+?)\"|Query failed due to error '(.+?)'", "The database didn't understand a query: {0}", "Look at its text and at whether the table is there. Each database has a language of its own."),
    (r"needs (NWNX_\w+)=(\w+)", "A function works only with the setting {0}.", "Put {0}={1} into server.env, then restart."),
    (r"(NWNX_\w+) not specified", "The setting {0} isn't there.", "Put it into server.env, or switch the plugin off."),
    (r"No xp threshold set for level (\d+)", "exptable.2da has no row for level {0}, so 40 is the highest.", "Add the rows up to your highest level to exptable.2da in a hak."),
    (r"(?:ThreadWatchdog has detected \d+ successive LongStalls|Watchcat .* ran out of patience)", "The server hung, and the watchdog ended it.", "Look at the script that ran last: a loop without an end, or far too many objects. The plugin Profiler shows what takes the time.", True),
    (r"NWNX ([\d.-]+) \(\w*\) has crashed\. Fatal error: (.+?) \(\d+\)", "The server crashed: {1}.", "The last lines before it say what it was doing. If a _BEFORE event or a new NWNX call stands there, take that out and try again.", True),
    (r"ASSERTION FAILURE", "NWNX found something that can't be, mostly in what a script gave it.", "The lines after it name the place."),
    (r"fatal error '(.+?)' during setup", "NWNX could not start: {0}", "Correct what it names, then restart.", True),
    (r"too many instructions", "A script did too much at once and was cut off.", "Split its work with DelayCommand, or raise the limit with NWNX_Util_SetInstructionLimit."),
    (r"unable to load module(?: \"?([^\"\n]+)\"?)?", "The server didn't load the module. {0}", "Is it in home/modules, with its name exactly as NWN_MODULE in server.env, capitals too? Are all haks in home/hak, and is the server at least as new as the toolset?", True),
    (r"(?:missing|unable to (?:open|load|find)|could(?:n't| not) (?:open|load|find)|can(?:'t|not) find)\b[^\n]*?([\w-]+\.(?:hak|tlk))|(?:missing|required) hak[^\n]*?([\w-]+)\W*$", "The file {0} isn't there.", "Put it into home/hak or home/tlk, in the capitals and small letters the module uses. nwnx_server(\"run my module\") does that."),
    (r"port is already allocated|address already in use", "Another program has this port already, perhaps the server itself from before.", "bash server.sh stop, or another port: nwnx_server(\"run my module on port 5122\").", True),
    (r"permission denied while trying to connect to the Docker", "This user may not use Docker.", "sudo usermod -aG docker $USER, then log in anew. Or run it with sudo.", True),
    (r"Cannot connect to the Docker daemon", "Docker isn't running.", "sudo systemctl start docker", True),
    (r"manifest(?: for \S+)? (?:unknown|not found)|pull access denied", "That Docker image isn't there (any more).", "Take another one of https://hub.docker.com/r/nwnxee/unified/tags for the same build, in docker-compose.yml.", True),
    (r"exec format error", "The computer has another kind of processor, such as ARM.", "NWNX is made for 64-bit x86.", True),
    (r"error while loading shared libraries: (\S+):", "The server needs the library {0}, which the system doesn't have.", "Install it, or use Docker.", True),
    (r"crashed 5 times in a row", "It crashed again and again, so server.sh stopped trying.", "Look at the first fault above.", True),
))
LINE = re.compile(r"^(?:[\w.-]+\s+\|\s)?(?:([FEWNID]) )?(?:\[([\d: -]+)\] )?(?:\[(NWNX_\w+)\] )?(?:\[([\w.]+):(\d+)\] )?(.*)$")


def told_of(text, most=8):
    """What a log says: the faults with their causes, each once, the grave ones first"""
    faults, others, on = {}, Counter(), []
    for raw in re.sub(r"\x1b\[[\d;]*m", "", text).replace("\r", "").split("\n"):
        level, _, plugin, _, _, message = LINE.fullmatch(raw).groups()
        if hit := re.search(r"Loaded plugin (?:NWNX_)?(\w+)|Loading plugin '(?:NWNX_)?(\w+)'", message):
            on += [name for name in [hit[1] or hit[2]] if name not in on and name != "Core"]
            continue
        if level == "I" and plugin and plugin != f"NWNX_{LOGS}" or not message.strip():
            continue
        for cause in CAUSES:
            if hit := cause.looks.search(message):
                known = [one.strip() for one in hit.groups() if one]
                known += [""] * (4 - len(known))
                means = cause.means.format(*known).strip()
                faults.setdefault(means, [cause, cause.helps.format(*known), raw.strip(), 0])[3] += 1
                break
        else:
            if level in ("F", "E") or re.search(r"\berror\b", message, re.I) and level != "W":
                others[f"{plugin + ': ' if plugin else ''}{message.strip()[:220]}"] += 1
    out = []
    for means, (cause, helps, raw, times) in sorted(faults.items(), key=lambda one: not one[1][0].ends)[:most]:
        out.append(f"{'STOPPED IT: ' if cause.ends else '- '}{means}{f' ({times} times)' if times > 1 else ''}\n  What helps: {helps}\n  It said: {raw[:260]}")
    if len(faults) > most:
        out.append(f"... and {len(faults) - most} kinds of faults more")
    if others:
        out.append("Not known here, as it said it:\n" + "\n".join(f"  {line}{f' ({n} times)' if n > 1 else ''}" for line, n in others.most_common(6)))
    if on:
        out.append(f"Plugins that were loaded: {', '.join(on)}.")
    return "\n".join(out)


def log_text(folder, words=""):
    """The log that the words name, or the newest of this server -> (text, where from)"""
    if hit := re.search(r"\"([^\"]+\.(?:txt|log))\"|'([^']+\.(?:txt|log))'|(\S+\.(?:txt|log))\b", words, re.I):
        path = allowed.opened(next(one for one in hit.groups() if one))
        if not path.is_file():
            raise ValueError(f"There is no {path}. The user can put the server's log into {allowed.WORKSPACE}.")
        paths = [path]
    else:
        paths = [path for path in (folder / "logs" / name for name in ("nwnx.txt", "told.txt", "nwserverLog1.txt", "nwserverError1.txt")) if path.is_file() and path.stat().st_size]
    if not paths:
        raise ValueError(f"There is no log of {folder.name} yet. On the server, in its folder, \"bash server.sh log\" writes logs/nwnx.txt. The user can copy that into {folder / 'logs'} or the workspace, "
                         "then ask again.")
    read = lambda path: path.read_bytes()[-2_000_000:].decode("utf-8", "replace")
    return "\n".join(map(read, paths)), ", ".join(f"{path.name} of {time.strftime('%Y-%m-%d %H:%M', time.localtime(path.stat().st_mtime))}" for path in paths)


BUTTONS = {"run my module": "Get it ready", "get the includes": "Get the includes"}  # what does the same in the window of our own toolset
BUTTON = re.compile(rf"nwnx_server\(\"({'|'.join(BUTTONS)})\"\)")


def looked_at(folder, words=""):
    if len(words) > 300 or words.count("\n") > 2:
        text, where = words, "what you gave"
    else:
        if on_linux() and (folder / "server.sh").is_file() and not re.search(r"\.(?:txt|log)\b", words):
            native(folder, "log", wait=30)
        text, where = log_text(folder, words)
    found = told_of(text)
    return f"From {where}:\n" + (for_whom(found, BUTTON.sub(lambda hit: f"\"{BUTTONS[hit[1]]}\"", found)) or "No fault in it.\nIts last lines:\n" + "\n".join(line[:200] for line in text.strip().split("\n")[-8:]))


# ---- one sentence ---------------------------------------------------------------------------
HELD = re.compile(r"\b(?:only prepare|prepare only|just prepare|don'?t start|not start)", re.I)


def wish(text):
    """What a sentence wants: log, includes, stop, restart, status, check, find or run"""
    said = text.strip().lower()
    if len(text) > 300 or re.search(r"\b(?:what|why)\b.*\b(?:wrong|fail\w*|crash\w*|not work\w*|doesn'?t|didn'?t|won'?t|errors?)\b|\blogs?\b(?! ?in| ?out)|\.log\b|\bcrash(?:ed|es)\b|\berrors?\b", said):
        return "log"
    if re.search(r"\bincludes?\b|\bnwnx_\w+\.nss\b", said):
        return "includes"
    if re.match(r"\W*(?:which|what|how|when|whenever|is there|are there|can|does|find|who|search)\b", said) and not re.search(r"\bis (?:it|the server|my server) (?:running|up|on)\b", said):
        return "find"
    if re.search(r"\bre-?start\b", said):
        return "restart"
    if re.search(r"\b(?:stop|shut (?:it )?down|switch (?:it )?off|end) ?(?:it|the|my|server|$)", said):
        return "stop"
    if re.search(r"\bstatus\b|\b(?:is|does) (?:it|the server|my server) (?:still )?(?:run|up|on)", said):
        return "status"
    if re.search(r"\b(?:check|which plugins|without nwnx)\b", said):
        return "check"
    return "run" if re.search(r"\b(?:run|start|host|server|prepare|launch|port|docker)\b|\b\d+ players\b", said) else "find"


def answer(what, module=None, bring=None, open_now=""):
    """module: the saved .mod that is meant, or None. bring: puts files into the open module and says so. open_now: the name of the one that is open"""
    does = wish(what)
    if does == "find":
        return about(what)
    if module is None and does in ("run", "check", "includes") and not (does == "includes" and "development" in what.lower()):
        raise ValueError("Which module? Open it (open_module), or name it: nwnx_server(what, module=\"NAME\"). Nothing was done.")
    if module is None and does != "includes":
        there = sorted((path for path in (allowed.WORKSPACE / "servers").glob("*/server.sh")), key=lambda path: -path.stat().st_mtime)
        if not there and not (does == "log" and (len(what) > 300 or re.search(r"\.(?:txt|log)\b", what))):
            raise ValueError("No server was prepared yet. nwnx_server(\"run my module\", module=\"NAME\") does it.")
    folder = folder_of(module) if module else there[0].parent if does != "includes" and there else allowed.WORKSPACE / "servers"
    if does == "log":
        return looked_at(folder, what)
    if does in ("stop", "restart", "status"):
        try:
            if does == "restart" and module and on_linux():  # with the module as it is now
                prepare(module, "")
            return operate(folder, does)
        finally:
            allowed.stay_offline(what="server")
    if does == "run":
        try:
            folder, said = prepare(module, what)
            running = operate(folder, "restart" if on_linux() and "It runs" in native(folder, "status", wait=20) else "start") if not HELD.search(what) else (
                "Not started, as they wished.")
            return "\n".join([*said, "", running])
        except allowed.NotAllowed as err:
            return "\n".join([*said, "", str(err)])
        finally:
            allowed.stay_offline(what="server")
    files = release.read_module(module) if module else {}
    if does == "check":
        uses = Uses(files)
        lines = uses.told()
        return "\n".join([f"{Path(module).stem}: {'NWNX plugins in use: ' + ', '.join(uses.on()) if uses.plugins else 'no script uses NWNX'}.", *lines] + (
            ["Every script asks before it calls NWNX, so the module works without it, too."] if uses.plugins and not uses.bare else []) + ([] if library().there else [f"Names of functions weren't checked. {GET}"]))
    made = includes_for(files, what)
    names = ", ".join(name[:-4] for name in sorted(made))
    if "development" in what.lower():
        return in_development(made, names)
    if Path(module).stem != open_now or bring is None:
        raise ValueError(f"The includes go into the open module, and {Path(module).stem} isn't open. open_module(\"{Path(module).stem}\") first. Nothing was changed.")
    old = {name.lower(): data for name, data in files.items()}
    fresh = {name: data for name, data in made.items() if old.get(name) != data}
    if not fresh:
        return f"The module has them already, in the version for build {library().version}: {names}."
    bring(fresh)
    again = sorted(name[:-4] for name, data in old.items() if name.endswith(".nss") and name not in made and {one.lower() for one in INCLUDE.findall(data.decode("cp1252", "replace"))} & {n[:-4] for n in fresh if n in old})
    return (f"In the module now, for build {library().version}: {', '.join(name[:-4] for name in sorted(fresh))}. Scripts begin with #include \"nwnx_...\" of the plugin."
            + (f" Compile these again, they use an include that changed: {', '.join(again)}." if again else "") + f"\nSo that the module still works without NWNX, ask before the first call:\n{GUARDED}")


def in_development(made, names):
    """The includes loose in the user's folder development, where the game and a toolset that starts later find them, for every module"""
    import ingame
    state, folder, theirs = ingame.known(), ingame.place("DEVELOPMENT"), []
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in made.items():
        target, mine = folder / name, state["loose"].get(name)
        old = target.read_bytes() if target.is_file() else None
        if old is not None and old != data and (mine is None or ingame.mark(old) != mine[1]):
            theirs.append(name)
            continue
        if old is None or mine is not None:
            ingame.put(target, data)
            state["loose"][name] = ["nwnx", ingame.mark(data)]
    ingame.remember(state)
    return f"In the folder development, for every module: {names}. The toolset looks there only when it starts: close_toolset, then open_module. show_in_game(\"off\") takes them away again.{ingame.kept(theirs)}"


def starts(what):
    """Would this start something on this computer? Then the user is asked first"""
    return wish(what) in ("run", "restart") and not HELD.search(what) and on_linux()
