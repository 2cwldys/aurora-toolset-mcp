"""A new, empty module, field by field as the toolset's own wizard makes it. So a new one takes one call and no window: the toolset simply opens it."""
import io
import json
import os
import re
from pathlib import Path

from nwn import erf, gff
from nwn.types import FileMagic, Gender, GenderedLanguage, Language

import footprint

NOBODY = 0xFFFFFFFF
# the scripts the toolset gives a new module: item scripts by tag, horses, dying, resting
EVENTS = {"OnHeartbeat": "", "OnModLoad": "x2_mod_def_load", "OnModStart": "", "OnClientEntr": "x3_mod_def_enter", "OnClientLeav": "", "OnActvtItem": "x2_mod_def_act",
          "OnAcquirItem": "x2_mod_def_aqu", "OnUsrDefined": "", "OnUnAqreItem": "x2_mod_def_unaqu", "OnPlrDeath": "nw_o0_death", "OnPlrDying": "nw_o0_dying",
          "OnPlrEqItm": "x2_mod_def_equ", "OnPlrLvlUp": "", "OnSpawnBtnDn": "nw_o0_respawn", "OnPlrRest": "x2_mod_def_rest", "OnPlrUnEqItm": "x2_mod_def_unequ", "OnCutsnAbort": "",
          "OnPlrChat": "", "OnPlrTarget": "", "OnPlrGuiEvt": "", "OnPlrTileAct": "", "OnNuiEvent": ""}
FACTIONS = ("PC", "Hostile", "Commoner", "Merchant", "Defender")
# how each of the four looks at each of the five: 0 attacks, 50 minds its own business, 100 helps
VIEWS = ((0, 1, 0), (0, 2, 50), (0, 3, 50), (0, 4, 50), (1, 1, 100), (1, 2, 0), (1, 3, 0), (1, 4, 0), (2, 1, 0), (2, 2, 100), (2, 3, 50), (2, 4, 100), (3, 1, 0), (3, 2, 50), (3, 3, 100),
         (3, 4, 100), (4, 1, 0), (4, 2, 50), (4, 3, 100), (4, 4, 100))
KEPT = re.compile(r"[^\w' -]+")  # what may stay in a file name


def written(root, magic):
    out = io.BytesIO()
    gff.write(out, root, FileMagic(magic))
    return out.getvalue()


def words(text=""):
    return gff.CExoLocString(NOBODY, {GenderedLanguage(Language.ENGLISH, Gender.MALE): text} if text else {})


def title(stem):
    """castle_dining_hall -> Castle Dining Hall"""
    text = " ".join(stem.replace("_", " ").split())
    return " ".join(word[:1].upper() + word[1:] for word in text.split()) if text == text.lower() else text


def named(said, fallback="new_module"):
    """A good file name from what someone calls a thing: "The King's Hall!" -> the_kings_hall"""
    return re.sub(r"[^a-z0-9]+", "_", str(said).lower().replace("'", "")).strip("_")[:32].strip("_") or fallback


def files(name):
    """The two files a new module consists of, before its first area"""
    number, text = gff.Int, gff.CExoString
    info = {"Mod_ID": gff.VOID(os.urandom(16)), "Mod_MinGameVer": text("1.89"), "Mod_Creator_ID": number(2), "Mod_Version": gff.Dword(3), "Expansion_Pack": gff.Word(3), "Mod_Name": words(name),
            "Mod_Tag": text("MODULE"), "Mod_Description": words(), "Mod_IsSaveGame": gff.Byte(0), "Mod_CustomTlk": text(""), "Mod_Entry_Area": gff.ResRef(""),
            **{f"Mod_Entry_{key}": gff.Float(0) for key in ("X", "Y", "Z", "Dir_X", "Dir_Y")}, "Mod_Expan_List": gff.List([]), "Mod_DawnHour": gff.Byte(6), "Mod_DuskHour": gff.Byte(18),
            "Mod_MinPerHour": gff.Byte(2), "Mod_StartMonth": gff.Byte(6), "Mod_StartDay": gff.Byte(1), "Mod_StartHour": gff.Byte(13), "Mod_StartYear": gff.Dword(1372), "Mod_XPScale": gff.Byte(10),
            **{f"Mod_{event}": gff.ResRef(script) for event, script in EVENTS.items()}, "Mod_StartMovie": gff.ResRef(""), "Mod_DefaultBic": gff.ResRef(""), "Mod_UUID": text(""),
            "Mod_PartyControl": number(0), **{key: gff.List([]) for key in ("Mod_CutSceneList", "Mod_GVar_List", "Mod_Area_list", "Mod_HakList")}}
    if line := footprint.line():  # a variable, for players read the description
        info["VarTable"] = gff.List([gff.Struct(0, Name=text("aurora_mcp"), Type=gff.Dword(3), Value=text(line))])
    sides = [gff.Struct(n, FactionParentID=gff.Dword(NOBODY), FactionName=text(side), FactionGlobal=gff.Word(1)) for n, side in enumerate(FACTIONS)]
    views = [gff.Struct(n, FactionID1=gff.Dword(one), FactionID2=gff.Dword(other), FactionRep=gff.Dword(view)) for n, (one, other, view) in enumerate(VIEWS)]
    return {"module.ifo": written(gff.Struct(NOBODY, **info), b"IFO "),
            "repute.fac": written(gff.Struct(NOBODY, FactionList=gff.List(sides), RepList=gff.List(views)), b"FAC ")}


def ours(path, data=None, add=False):
    """Whether this module was made here, so it is worked on itself and not in a copy, as long as the toolset has it open"""
    book = Path(data) / "made.json"
    try:
        known = json.loads(book.read_text("utf-8"))
    except (OSError, ValueError):
        known = []
    if add:
        book.parent.mkdir(parents=True, exist_ok=True)
        book.write_text(json.dumps([*[one for one in known if one != str(path)][-49:], str(path)]), "utf-8")
    return str(path) in known


def make(path, data=None):
    """Writes it. Never over a file that is there."""
    if KEPT.search(path.stem) or not path.stem.strip(" .'"):
        raise ValueError(f"A module can't be called {path.stem!r}. Letters, digits, spaces, _ and - are fine, such as {named(path.stem)!r}")
    if path.with_name(f"{path.stem}_agent.mod").exists():
        raise FileExistsError(path.with_name(f"{path.stem}_agent.mod"))
    with path.open("xb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as out:
        for name, content in files(title(path.stem)).items():
            out.add_file_data(name, content)
    if data:
        ours(path, data, add=True)
    return path
