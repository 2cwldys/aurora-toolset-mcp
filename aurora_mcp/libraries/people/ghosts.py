"""Ghosts: in the game one sees through them. No field of a creature does that, so scripts/au_ghost.nss stands in their OnSpawn, in front of what stood there. Who is one says the subrace, which people.py writes
from the words and anybody can change in the toolset"""
from pathlib import Path

from module_check import in_front, scripts_of, taken_out

SCRIPTS, SCRIPT, FIELD, KEEPS = Path(__file__).with_name("scripts"), "au_ghost", "ScriptSpawn", "AU_GHOST_NEXT"


def clear(fields):
    """scenes.SEE_THROUGH: whether one sees through this creature in the game"""
    return SCRIPT in scripts_of(fields, FIELD)


def give(fields, gift=None, files=None, haks=(), title=""):
    """shelf.Giver.give: a ghost gets the script, and who isn't one any more loses it"""
    if str(fields.get("Subrace") or "").strip().lower() == "ghost":
        in_front(fields, FIELD, SCRIPT)
    elif clear(fields):
        taken_out(fields, FIELD, SCRIPT)
    return []


def needed(fields):
    """shelf.Giver.needs: the files of the script, for a module with a ghost"""
    return {f"{SCRIPT}.nss": (SCRIPTS / f"{SCRIPT}.nss").read_bytes().replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": (SCRIPTS / f"{SCRIPT}.ncs").read_bytes()} if clear(fields) else {}
