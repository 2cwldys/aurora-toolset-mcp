"""Popup text: a sentence that floats over somebody or something when a player clicks it, such as the words on a sign. For the game it is a conversation of one line without an answer. A thing says it only if a
script begins it, as nearly all of the 721 placeables do that have a conversation in the game's own modules. Engine"""
import dialogs
import meant
from module_check import load_gff
from nwn import gff

CALLED = ("popuptext", "popup", "floatingtext")
PLACEABLE, DOOR = "nw_g0_convplac", "nw_g0_convdoor"  # the game's own: a click on a thing, and on a locked door, begins its talk
ONE_LINE = "nw_od_feedback1"  # a locked door says its one line
BEGIN = {"placeable": ("OnUsed", (PLACEABLE,)), "door": ("OnFailToOpen", (ONE_LINE, DOOR))}
KINDS = ("creature", *BEGIN)
MOST = 300  # letters. More than that nobody reads over a head
LISTS = {"Creature List", "Placeable List", "Door List"}


def said(files, fields):
    """The sentence that floats over it, or "": it has none, or a talk with more than one line"""
    data = files.get(f"{str(fields.get('Conversation', '')).lower()}.dlg")
    lines = dialogs.lines_in(data) if data else ()
    return str(lines[0]["text"]) if len(lines) == 1 and not lines[0]["replies"] else ""


def has(files, name):
    """How many things and blueprints of the module have this conversation"""
    name = name.lower()
    count = lambda one: str(one.get("Conversation", "")).lower() == name
    return sum(sum(count(one) for key in LISTS for one in load_gff(data)[0].get(key, ())) if file.endswith(".git") else count(load_gff(data)[0]) for file, data in files.items() if file.endswith((".git", ".utc", ".utp", ".utd")))


def wakes(kind, fields, one_line=False):
    """-> ({field: value} that it takes until it speaks when a player clicks it, [what the builder should know])"""
    if kind not in BEGIN:
        return {}, []  # people do it by themselves
    (event, own), notes, how = BEGIN[kind], [], {}
    script = str(fields.get(event, "")).lower()
    if not script:
        how[event] = gff.ResRef(own[0] if one_line else own[-1])
    elif script not in own:
        notes.append(f"LOOK: a click runs its script {script} already. Players read this only if that script begins the talk. Without it, set {event} to {own[0] if one_line else own[-1]}")
    if kind == "placeable":
        if fields.get("Static"):
            how["Static"] = gff.Byte(0)
        if not fields.get("Useable"):
            how["Useable"] = gff.Byte(1)
        if fields.get("HasInventory"):
            notes.append('LOOK: a click opens what lies in it, and nobody reads the words. Set Has Inventory to false, and they are read')
    elif not fields.get("Locked"):
        notes.append('LOOK: a door says it when somebody can\'t open it, and this one isn\'t locked. Set Locked to true')
    return how, notes


def put(files, kind, fields, title, words):
    """-> ({file: its new bytes, or None if it goes}, {field: value} for the thing, [what to say]). words: "" takes them off again"""
    if kind not in KINDS:
        raise ValueError(f"Words float over people, placeables and doors, not over a {kind}. Nothing was changed.")
    old, words = str(fields.get("Conversation", "")).lower(), str(words or "").strip()
    now, alone = said(files, fields), old and f"{old}.dlg" in files and has(files, old) == 1
    if not words and not now:  # also beside a whole conversation: a window gives back the empty field as it showed it
        return {}, {}, [f"No words float over {title}"]
    if old and f"{old}.dlg" in files and not now:
        raise ValueError(f'{title} has the conversation {old}, and that is more than one sentence. Empty its field Conversation, and then words can float over it. Nothing was changed.')
    if not words:
        event, own = BEGIN.get(kind, ("", ()))
        off = {event: gff.ResRef("")} if event and str(fields.get(event, "")).lower() in own else {}
        return {f"{old}.dlg": None} if alone else {}, {"Conversation": gff.ResRef(""), **off}, [f"No words float over {title} any more"]
    if len(words) > MOST:
        raise ValueError(f"{len(words)} letters are too many for words that float: {MOST} at most. A conversation holds more. Nothing was changed.")
    lines, notes = dialogs.understood([words])
    if len(lines) != 1 or lines[0]["replies"]:
        raise ValueError("That is more than one line. write_conversation writes a whole talk. Nothing was changed.")
    name = old if now and alone else meant.file_name(f"{title} says", {file[:-4] for file in files if file.endswith(".dlg")})
    how, more = wakes(kind, fields, one_line=True)
    return {f"{name}.dlg": dialogs.written(lines)}, {"Conversation": gff.ResRef(name), **how}, [f"Over {title} floats: {words}", *notes, *more]
