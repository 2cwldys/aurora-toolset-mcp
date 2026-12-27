"""What is wrong with a module, and where: aurora://check/WHO of panels.py. WHO is somebody who can read one:

    own        this program: checkup.py looks at each file, gameplay.py at the ways between the areas and at what lies in chests
    moonglow   the Moonglow toolset, a program of other people, if somebody has fetched it (tools/extra_moonglow.py). Not a line of what it says comes from here

    of("own", the file, {name: bytes} of what is in it)
      -> {"who", "title", "there": whether it can be asked on this computer, "costs": else what it would download, "found": [{"words", "key", "hint": it may be meant so}]}

A click on what was found goes to "key" (see panels.py). It is found by the names that the sentence uses itself, so that works whoever says it. Nothing is changed here. Engine."""
import re

import checkup
import fetching
import gameplay
import panels
from module_check import LISTS

MOST = 300  # so many are given
READ = {"dlg": "talk", "nss": "script", "ncs": "script"}  # the others are blueprints
FILE = re.compile(r"[\w-]+\.(?:dlg|nss|ncs|ut[cipdmwste])\b")
second = fetching.Fetched("moonglow", net="")  # its script is only opened once somebody asks for it, and nothing is fetched here


def whereabouts(words, files):
    """The KEY of what a sentence is about: a thing in an area, else a file, else the area, else the module, else ''"""
    said = words.lower()
    named = lambda name: bool(name) and re.search(rf"(?<![\w-]){re.escape(name.lower())}(?![\w-])", said) is not None
    area = max((name[:-4] for name in files if name.endswith(".git") and named(name[:-4])), key=len, default="")
    if area and (things := [(kind in said, len(tag), -n, kind) for kind, n, _, tag, *_ in panels.standing(files[f"{area}.git"]) if named(tag)]):
        _, _, n, kind = max(things)
        return f"thing:{area}/{kind}/{-n}"
    for file in FILE.findall(said):
        if (its := file.replace(".ncs", ".nss")) in files:
            return f"{READ.get(file.rpartition('.')[2], 'blueprint')}:{its}"
    return f"area:{area}" if area else "module" if re.search(r"\bmodule\b|players begin|\bhaks?\b", said) else ""


def exactly(resource, at, files):
    """The same for who says it like that: "inn.git", "Door List[0]". '' if the module has no such thing"""
    stem, _, ending = str(resource).lower().rpartition(".")
    row = re.match(r"(\w[\w ]*?)\[(\d+)\]", at or "")
    if ending == "git" and row and row[1] in LISTS and f"{stem}.git" in files:
        return f"thing:{stem}/{LISTS[row[1]]}/{int(row[2])}"
    return whereabouts(str(resource), files) if str(resource).lower() in files else ""


def own(module, files, **how):
    """[(words, KEY, hint)]. how: see checkup.wrong"""
    found = [(line, whereabouts(line, files), False) for line in checkup.wrong(module, **how)]
    found += [(line, whereabouts(line, files), True) for line in gameplay.transitions(files)[1] if line.startswith("one way: ")]
    for area in sorted(name[:-4] for name in files if name.endswith(".git")):
        called = {n: name for kind, n, name, *_ in panels.standing(files[f"{area}.git"]) if kind == "placeable"}  # whoever looks for it knows its name, not its tag
        found += [(f"{called[n]} {words}", f"thing:{area}/placeable/{n}", True) for n, words in gameplay.doubts(files, area)]
    return found


def moonglow(module, files):
    said = second.it.verify(module)
    found = [(one["message"], exactly(one["resource"], one.get("at"), files), one["severity"] != "error") for one in said.get("findings", ())]
    found = [(words if key else f"{one['resource']}: {words}", key, hint) for (words, key, hint), one in zip(found, said.get("findings", ()))]
    return found + [(f"{one['target']} is missing", exactly(one["from"], one.get("path"), files), one["severity"] != "error") for one in said.get("missing", ())]


READERS = {"own": ("This toolset", lambda: True, own), "moonglow": ("Moonglow", lambda: second.it.installed(), moonglow)}


def of(who, module, files):
    if who not in READERS:
        raise ValueError(f"Nobody is called {who}: {', '.join(READERS)}")
    title, there, finds = READERS[who]
    found = sorted(dict.fromkeys(finds(module, files)), key=lambda one: one[2]) if there() else []  # what is surely wrong stands first
    return {"who": who, "title": title, "there": there(), "costs": "" if there() else second.costs(), "many": len(found), "found": [{"words": words[0].upper() + words[1:], "key": key, "hint": hint} for words, key, hint in sorted(found, key=lambda one: one[2])[:MOST]]}
