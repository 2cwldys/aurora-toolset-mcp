"""What stands in an area does something by itself only through what hangs on it: the scripts at its events, its variables, and whether anybody can use it. set_properties names them as the toolset's windows do,
and here stands the field of the file for each. So a script is hung up with all that it needs in one step, and a preview knows it before the yes. For variables the toolset has a window of their own, which has
no labels that a tool could fill in: they are always written on files. Engine: it knows no library."""
import contextlib
import json
import re

from nwn import gff

from module_check import hung, keeps_in, scripts_of, with_variables

ALL = {name: name for name in ("OnOpen", "OnLock", "OnUnlock", "OnDamaged", "OnDeath", "OnSpellCastAt", "OnTrapTriggered", "OnDisarm", "OnHeartbeat", "OnUserDefined")} | {"OnClose": "OnClosed", "OnPhysicalAttacked": "OnMeleeAttacked"}
EVENTS = {  # {the label in the window: the field of the file}. guides/events.md says when each of them comes
    "creature": {"OnSpawn": "ScriptSpawn", "OnHeartbeat": "ScriptHeartbeat", "OnPerception": "ScriptOnNotice", "OnCombatRoundEnd": "ScriptEndRound", "OnConversation": "ScriptDialogue", "OnPhysicalAttacked": "ScriptAttacked",
                 "OnDamaged": "ScriptDamaged", "OnDeath": "ScriptDeath", "OnDisturbed": "ScriptDisturbed", "OnBlocked": "ScriptOnBlocked", "OnRested": "ScriptRested", "OnSpellCastAt": "ScriptSpellAt", "OnUserDefined": "ScriptUserDefine"},
    "placeable": {**ALL, "OnUsed": "OnUsed", "OnInventoryDisturbed": "OnInvDisturbed", "OnLeftClick": "OnClick"},
    "door": {**ALL, "OnAreaTransitionClick": "OnClick", "OnFailToOpen": "OnFailToOpen"},
    "trigger": {"OnEnter": "ScriptOnEnter", "OnExit": "ScriptOnExit", "OnHeartbeat": "ScriptHeartbeat", "OnUserDefined": "ScriptUserDefine", "OnClick": "OnClick", "OnTrapTriggered": "OnTrapTriggered", "OnDisarm": "OnDisarm"},
    "encounter": {"OnEnter": "OnEntered", "OnExit": "OnExit", "OnExhausted": "OnExhausted", "OnHeartbeat": "OnHeartbeat", "OnUserDefined": "OnUserDefined"},
    "store": {"OnOpenStore": "OnOpenStore", "OnStoreClosed": "OnStoreClosed"}}
VARIABLE = re.compile(r"\s*variables?\b[\s:>]*(.*?)\s*", re.I | re.S)  # "Variable Destination": "WP_CELLAR", or several in "Variables": "Destination = WP_CELLAR, Count = 3"
ONE = re.compile(r"""(?:^|[,;\n])\s*([^\s=:,;"'][^=:,;\n"']*?)\s*[=:]\s*("[^"\n]*"|'[^'\n]*'|[^,;\n]*?)\s*(?=$|[,;\n])""")
MOST = 2 ** 31  # so far a whole number of the game goes


def plain(name):
    return re.sub(r"[\W_]+", "", name).lower()


NAMES = {kind: {plain(name): field for label, field in events.items() for name in (field, label)} for kind, events in EVENTS.items()}  # some know the one, some the other


def meant(value, name=""):
    """A whole number, a number with a point, or a text: a script asks for each of them in another way, so "3" is a number, and "'3'" is a text. None: it shall go. So say the words none and nothing, too. name: of the variable. 2 in fHigh is 2.0, for a script
    that asks for a number with a point finds no whole one"""
    if not isinstance(value, str):
        return float(value) if type(value) is int and re.match(r"f[A-Z_]", name) else int(value) if isinstance(value, bool) else value
    text = value.strip()
    if len(text) > 1 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    if text.lower() in ("none", "nothing"):  # as fieldbook.variables takes it for a blueprint
        return None
    if text.lower() in ("true", "false"):
        return int(text.lower() == "true")
    if re.fullmatch(r"-?\d+", text) and -MOST <= int(text) < MOST:
        return float(text) if re.match(r"f[A-Z_]", name) else int(text)
    return float(text) if re.fullmatch(r"-?\d*\.\d+", text) else text or None


def slips(variables):
    """[What to say] of numbers in variables that are called as texts are, such as sCode = 3: that is taken as it is written, and may be a slip"""
    odd = [name for name, value in variables.items() if re.match(r"s[A-Z_]", name) and isinstance(value, (int, float))]
    return [f"LOOK: {', '.join(odd)} begins with s as texts do, and holds a number now. In quotes it is a text: {odd[0]} = '{variables[odd[0]]}'"] if odd else []


def several(text):
    """{name: value} from "Destination = WP_CELLAR, Count = 3" """
    with contextlib.suppress(ValueError):
        if isinstance(said := json.loads(text), dict):
            return {name: meant(value, name) for name, value in said.items()}
    if not (found := {hit[1]: meant(hit[2], hit[1]) for hit in ONE.finditer(text)}) or ONE.sub("", text).strip(" ,;\n"):
        raise ValueError(f"The variables {text!r} say nothing to me. One: {{\"Variable Destination\": \"WP_CELLAR\"}}. Several: {{\"Variables\": \"Destination = WP_CELLAR, Count = 3\"}}. Nothing was changed.")
    return found


def is_on(value):
    return str(value).strip().lower() in ("true", "1", "yes", "on")


def taken(kind, values):
    """What of the settings of a thing hangs on it -> ({field: value}, {variable: value}, those that only its window knows)"""
    fields, variables, left = {}, {}, {}
    for name, value in values.items():
        if its := VARIABLE.fullmatch(name):
            variables |= {its[1]: meant(value, its[1])} if its[1] else several(str(value))
        elif field := NAMES.get(kind, {}).get(plain(name)):
            fields[field] = gff.ResRef(str(value).strip().lower().removesuffix(".nss"))
        elif kind == "placeable" and plain(name) in ("useable", "usable"):
            fields |= {"Useable": gff.Byte(is_on(value))} | ({"Static": gff.Byte(0)} if is_on(value) else {})  # what is static can't be touched, whatever else it says
        else:
            left[name] = value
    return fields, variables, left


def scripts_in(fields):
    return [str(value) for value in fields.values() if isinstance(value, gff.ResRef) and str(value)]


def hang(entry, fields, variables):
    """Writes them into the fields of a thing, or variables into those of an area -> [what is to be told]"""
    said = []
    for name, value in fields.items():
        if not isinstance(value, gff.ResRef):
            entry[name] = value
            said.append(f"{name} = {value}")
            continue
        was = next((one for one in scripts_of(entry, name) if not keeps_in(one, name)), "")
        stays = hung(entry, name, str(value))
        said.append(f"{name} = {value}{f' (was {was})' if was not in ('', str(value)) else ''}{f'. {stays}' if stays else ''}")
    if variables:
        with_variables(entry, variables)
        said += [f"variable {name} is gone" if value is None else f"variable {name} = {value} ({'whole number' if isinstance(value, int) else 'number' if isinstance(value, float) else 'text'})" for name, value in variables.items()]
    return said
