"""The half of the Dungeon Master that lies in the module: a script that takes the orders of an agent, writes down what players say and do, and says to whoever comes in that a program leads the game. It is laid in with
make_system("an agent can be the Dungeon Master of this module") and taken away again the same way.

The script is made when it is laid in, out of three parts: scripts/au_dm_sql.nss lets the scripts of nwn-dm-mcp ask the game's own database, where they ask that of NWNX. Then come these scripts, read from
submodules/nwn-dm-mcp as they are there now, with their license. And then scripts/au_dm.nss, our own part. So an update of nwn-dm-mcp comes along, and nothing of it lies in this project twice."""
import functools
import re
from pathlib import Path

from nwn import gff

import demands
import dmlive
import module_check
import papers
import questing
import reference
import shared
import shelf
import terrain
from demands import MISSING, THERE, Demand
from module_check import load_gff, variables_of, with_variables
from pitheard import SENTENCE, Files

SCRIPT, FILE, MARK = "au_dm", "module.ifo", "AU_DM"
SCRIPTS = Path(__file__).with_name("scripts")
THEIRS = ("rgx_bridge_inc", "rgx_bridge_dm", "rgx_bridge_poll")  # of nwn-dm-mcp, each needs the one before it
EVENTS = {"Mod_OnModLoad": "AU_NEXT_DM_LOAD", "Mod_OnHeartbeat": "AU_NEXT_DM_BEAT", "Mod_OnPlrChat": "AU_NEXT_DM_CHAT", "Mod_OnClientEntr": "AU_NEXT_DM_COMES", "Mod_OnClientLeav": "AU_NEXT_DM_LEAVES", "Mod_OnPlrDeath": "AU_NEXT_DM_DIES"}
STANDS = "Nothing was changed."
EXAMPLE = "an agent can be the Dungeon Master of this module"
MASTER = r"(?:(?:dungeon|game)\s*master|\bdm\b)"
WHO = r"(?:an?\s+(?:ai|agent|program|computer|assistant)|the\s+(?:ai|agent|computer|assistant)|ai|claude|you)"
ABOUT = re.compile(rf"\b{WHO}\b[^.;!?]{{0,40}}\b(?:be|is|as|act(?:s|ing)?|play(?:s|ing)?|lead(?:s|ing)?|becomes?|run(?:s|ning)?)\b[^.;!?]{{0,30}}{MASTER}|\b(?:ai|computer|agent)\s+{MASTER}|{MASTER}\s+(?:is|shall\s+be)\s+{WHO}\b"
                   rf"|\b(?:an?|the)\s+(?:ai|agent)\s+(?:can\s+|may\s+|shall\s+)?leads?\s+(?:the|this|my)\s+(?:game|module)\b", re.I)
AWAY = re.compile(rf"\b(?:take|remove|switch|turn)\b[^.;]{{0,30}}(?:{MASTER})[^.;]{{0,20}}\b(?:away|off|out)\b|\bremove\s+the\s+(?:ai\s+)?{MASTER}|\bno\s+(?:ai\s+|more\s+)?{MASTER}(?:\s+any\s*more)?\b", re.I)
PERSON = re.compile(r"\b(?:named|called|who\s+(?:stands|guards|sells|sits))\b", re.I)


# ---- the script ------------------------------------------------------------------------------------------------------------------
def source():
    """au_dm.nss, which needs no other file"""
    home = reference.HOME / dmlive.FOLDER
    if missing := [name for name in THEIRS if not (home / "module-scripts" / f"{name}.nss").is_file()]:
        if len(missing) == len(THEIRS):
            raise papers.missing("nwn-dm-mcp", dmlive.FOLDER, "14 MB")
        raise ValueError(f"nwn-dm-mcp has no {', '.join(missing)} any more. {STANDS}")
    mit = "\n".join(f"// {line}".rstrip() for line in (home / "LICENSE").read_text("utf-8").splitlines())
    theirs = "\n".join(re.sub(r'(?m)^\s*#include\s+"(?:nwnx_sql|rgx_bridge_\w+)".*$', "", (home / "module-scripts" / f"{name}.nss").read_text("utf-8")) for name in THEIRS)
    theirs = re.sub(r"\bvoid\s+main\s*\(\s*\)", "void RgxBridgeMain()", theirs)
    own = [(SCRIPTS / f"{name}.nss").read_text("utf-8") for name in ("au_dm_sql", SCRIPT)]
    return "\n".join([own[0], "// ---- nwn-dm-mcp, https://github.com/tim4net/nwn-dm-mcp, from here on " + "-" * 60, mit, theirs, "// ---- to here " + "-" * 60, own[1]]).replace("\r\n", "\n")


@functools.lru_cache(2)
def compiled(text):
    from nwn.nwscript.comp import CompilationError, Compiler
    data = text.encode("cp1252", "replace")
    try:
        return Compiler(lambda name: data if name == f"{SCRIPT}.nss" else terrain.found_file(name)[0], debug_info=False).compile(SCRIPT)[0]
    except CompilationError as err:
        raise ValueError(f"The scripts of nwn-dm-mcp don't fit together with ours any more: {err}. {STANDS}") from None


def script_files():
    text = source()
    return {f"{SCRIPT}.nss": text.encode("cp1252", "replace"), f"{SCRIPT}.ncs": compiled(text)}


# ---- in the module ---------------------------------------------------------------------------------------------------------------
def is_there(module):
    return bool(variables_of(module.root(FILE)).get(MARK))


def off(module):
    root = module.root(FILE)
    module.changed.add(FILE)
    for event in EVENTS:
        module_check.taken_out(root, event, SCRIPT)
    with_variables(root, {MARK: None, **dict.fromkeys(EVENTS.values())})


def laid(module):
    off(module)
    root = module.root(FILE)
    for event in EVENTS:
        root.setdefault(event, gff.ResRef(""))
        module_check.in_front(root, event, SCRIPT)
    with_variables(root, {MARK: 1})


def told():
    return ["An agent can be the Dungeon Master of this module while it runs, in the game or on a server on this computer:",
            '- lead_server("listen") waits until something happens: who comes, what they say, where they go, who dies. lead_server("let Marta say \\"Welcome!\\", then spawn two wolves by Anna") acts. guide(\'nwnx\') has all of it.',
            "- Whoever comes in is told that a program leads the game and reads what they say. Private tells reach no script.",
            f"- What players say is kept for a day at most, and no more than 500 things, in the file {dmlive.NAME} in the folder database beside their modules. \"Take the dungeon master away\" deletes it.",
            f"- The orders spawn, give, freeze, speak and look at are carried out by the scripts of nwn-dm-mcp by Tim Fournet, https://github.com/tim4net/{dmlive.FOLDER} (MIT). Without NWNX, for they ask the game's own database here."]


def looked_over(module):
    """[(area, what is wrong)]"""
    if not is_there(module):
        return []
    return [("", f"an agent shall be the Dungeon Master, but the script {SCRIPT} doesn't run at {event}: {'no order arrives' if event == 'Mod_OnHeartbeat' else 'the agent does not hear of all that happens'}")
            for event in EVENTS if SCRIPT not in module_check.scripts_of(module.root(FILE), event)]


# ---- in words --------------------------------------------------------------------------------------------------------------------
def about(module, what):
    return bool(ABOUT.search(what) and not PERSON.search(what) or AWAY.search(what)) or is_there(module) and questing.ASKS.search(what) and re.search(MASTER, what, re.I) is not None


def make(work, haks, module, what):
    """make_system, for an agent as Dungeon Master"""
    there = is_there(module)
    if questing.ASKS.search(what):
        return "\n".join(told()) if there else f'No agent can lead this module yet. make_system("{EXAMPLE}") makes it so.'
    if AWAY.search(what):
        if not there:
            raise ValueError(f"No agent leads this module. {STANDS}")
        off(module)
        lines = shared.brought(work, module, {})
        return "\n".join(["No agent can lead this module any more, and nothing that players say is written down.", *([dmlive.forgets()] if shelf.bench.trying() is None else []), *lines])
    files = script_files()  # first: if it can't be made, nothing is changed
    laid(module)
    return "\n".join([*told(), *shared.brought(work, module, files)])


def hears(wish, so_far=()):
    """demands.WHOLE"""
    out = []
    for hit in ABOUT.finditer(wish):
        end = next((one.start() for one in SENTENCE.finditer(wish, hit.end())), len(wish))
        begin = max((one.end() for one in SENTENCE.finditer(wish, 0, hit.start())), default=0)
        words = wish[min(begin, hit.start()):end].strip(" ,.;!\n")
        if not PERSON.search(words):
            out.append(Demand(words, "rule", 1, "", hit.start(), how=f'make_system(what="{EXAMPLE}")'))
    return out[:1]


def takes(pieces, where):
    """shelf.Tool.takes: words about it among those for a new place"""
    said = ". ".join(piece.strip(" .") for piece in pieces)
    return {"what": said} if ABOUT.match(said) and not PERSON.search(said) and not SENTENCE.search(said) else None


def checks(demand, files, areas):
    """demands.CHECKS"""
    if demand.how != f'make_system(what="{EXAMPLE}")':
        return None
    return (THERE, "") if FILE in files and MARK in variables_of(load_gff(files[FILE])[0]) else (MISSING, "no agent can lead the module")


def loose(files):
    """shelf.LOOSE"""
    return [what for _, what in looked_over(Files(files))] if f"{SCRIPT}.ncs" in files and FILE in files else []


shared.SYSTEMS.append(shared.System(about, make, takes))
demands.WHOLE.append(hears)
demands.CHECKS.append(checks)
shelf.LOOSE.append(loose)
module_check.CHAINS.append({SCRIPT: EVENTS})
