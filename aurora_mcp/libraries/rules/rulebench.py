"""The workbench for own rules: writes rows, texts and files, and the scripts that give what works all the time. It knows nothing of what is made on it."""
import re
from typing import NamedTuple

from nwn import gff

import hakbox
import spellfx

PASSIVE = "rule_passive"  # the script that gives what works all the time, and those that call it
PUT_ON = "prop_put_on"    # and the one that gives a thing what its own properties do, of the library weapons
EVENTS = {"rule_on_enter": ("Mod_OnClientEntr", "GetEnteringObject()", "", PASSIVE), "rule_on_level": ("Mod_OnPlrLvlUp", "GetPCLevellingUp()", "", PASSIVE), "rule_on_respawn": ("Mod_OnSpawnBtnDn", "GetLastRespawnButtonPresser()", "", PASSIVE),
          "rule_on_rest": ("Mod_OnPlrRest", "GetLastPCRested()", "GetLastRestEventType() == REST_EVENTTYPE_REST_FINISHED", PASSIVE), "prop_on_equip": ("Mod_OnPlrEqItm", "GetPCItemLastEquipped()", "", PUT_ON)}
WHY = {PASSIVE: "own feats that work all the time", PUT_ON: "what own properties of things do"}


class Bench(NamedTuple):
    """What everything here is made with"""
    tables: object
    talk: object
    find: object
    haks: tuple
    creatures: list
    sounds: object
    own: dict
    fx: spellfx.Effects
    scripts: dict
    files: dict

    def change(self, table):
        self.fx.changed.add(f"{table}.2da")
        return self.tables(table)

    def cells(self, table, n):
        rows = self.tables(table)
        return dict(zip(rows.columns, rows.rows[n]))

    def put(self, table, key, value, cells, first=0):
        """Writes a row, in the place of the one of ours that has this value in the column key -> its number. first: rows below are the game's"""
        rows = self.change(table)
        at = rows.column(key)
        n = next((n for n, row in enumerate(rows.rows) if n >= first and str(row[at] or "").lower() == str(value).lower()), None)  # one of the game's of this name is left alone
        if n is None:
            n = hakbox.new_row(rows)
        if unknown := [c for c in cells if c not in rows.columns]:
            raise ValueError(f"{table}.2da has no column {', '.join(unknown)}. Nothing was made.")
        rows.rows[n] = [None if cells.get(c) is None else str(cells[c]) for c in rows.columns]
        return n

    def text(self, words, old=None):
        return str(self.talk.add(words, int(old) if str(old or "").isdigit() else None))


def label(words):
    return re.sub(r"\W+", "_", words).strip("_")


def short_code(words, long):
    return re.sub(r"[^a-z0-9]+", "", words.lower())[:long] or "own"


def remembered(bench, n, title, effects, lower=None, scale=None):
    """Puts what a feat gives all the time into the script that gives it. The lines of the others stay. lower: the feat that this one is a higher step of: it gives nothing beside this one.
    scale: how large who has it is drawn, instead of effects"""
    lines = lines_there(bench)
    if lower in lines:
        lines[lower] = re.sub(r"(?:, \d+)?\);  // ", f", {n});  // ", lines[lower])
    whole = effects[0] if effects else ""
    for one in effects[1:]:
        whole = f"EffectLinkEffects({whole}, {one})"
    lines[n] = f"    Scale({n}, {scale:.2f});  // {title}" if scale else f"    Give({n}, {whole});  // {title}"
    bench.scripts[PASSIVE] = passives(lines)


SHAPE = "    Shape();  // races with a body of their own, see race_bodies.2da"


def passives(lines):
    """The script. What bodies need stands in it only if a race has one"""
    return PASSIVES.format(lines="\n".join(lines[k] for k in sorted(lines)), bodies=BODIES if -1 in lines else "")


def lines_there(bench):
    """{number of a feat: its line} of the script until now. -1 is the line about bodies"""
    before = bench.scripts.get(PASSIVE) or bench.own.get(f"{PASSIVE}.nss", b"").decode("cp1252", "replace")
    lines = {int(hit[1]): hit[0] for hit in re.finditer(r"(?m)^    (?:Give|Scale)\((\d+), .*$", before)}
    return lines | ({-1: SHAPE} if re.search(r"(?m)^    Shape\(\);", before) else {})


def shaped(bench):
    """From now on the script also gives players the body of their race: which one stands in race_bodies.2da, for no table of the game can say it"""
    lines = lines_there(bench) | {-1: SHAPE}
    bench.scripts[PASSIVE] = passives(lines)


SPAWN = "rule_on_spawn"  # the same for creatures, in place of the script that every new one has
USUAL_SPAWN = "nw_c2_default9"


def woken(fields, own, title):
    """A creature gets what its own feats do all the time as soon as it is there -> what to say or "" """
    have, given = {int(f["Feat"]) for f in fields.get("FeatList", [])}, re.findall(r"(?m)^    (?:Give|Scale)\((\d+), ", own.get(f"{PASSIVE}.nss", b"").decode("cp1252", "replace"))
    now = str(fields.get("ScriptSpawn") or "").lower()
    if not have & set(map(int, given)) or now == SPAWN or f"{SPAWN}.ncs" not in own:
        return ""
    if now not in ("", USUAL_SPAWN):
        return f"{title} has an OnSpawn of its own ({now}): let it call ExecuteScript(\"{PASSIVE}\", OBJECT_SELF), or the feats that work all the time do nothing for it"
    fields["ScriptSpawn"] = gff.ResRef(SPAWN)
    return ""


BODIES = '''// The body of the race, as race_bodies.2da has it. Only what is other than it should be changes, and who rides keeps the body for riding until the next time
void Shape()
{
    int nRace = GetRacialType(OBJECT_SELF);
    string sBody = Get2DAString("race_bodies", "Phenotype", nRace);
    int nNow = GetPhenoType(OBJECT_SELF);
    if (sBody == "" || nNow == 3 || nNow == 5 || nNow == 6 || nNow == 8)
        return;
    if (nNow != StringToInt(sBody))
        SetPhenoType(StringToInt(sBody), OBJECT_SELF);
    int nHeads = StringToInt(Get2DAString("race_bodies", "Heads", nRace));
    int nHead = GetCreatureBodyPart(CREATURE_PART_HEAD, OBJECT_SELF);
    if (nHeads > 0 && nHead < 200 && (nHead < 1 || nHead > nHeads))
        SetCreatureBodyPart(CREATURE_PART_HEAD, (nHead + nHeads - 1) % nHeads + 1, OBJECT_SELF);
    string sTail = Get2DAString("body_tails", Get2DAString("race_bodies", "Body", nRace), GetColor(OBJECT_SELF, COLOR_CHANNEL_SKIN));
    if (sTail != "" && GetCreatureTailType(OBJECT_SELF) == CREATURE_TAIL_TYPE_NONE)
        SetCreatureTailType(StringToInt(sTail), OBJECT_SELF);
}

'''
PASSIVES = '''// What own feats do all the time. make_rule writes this script: the game's tables have no words for it.
// It runs for a player who enters, gains a level, rests or comes back to life, and for a creature whose OnSpawn is rule_on_spawn.

// nBetter: a higher step of the same feat, beside which this one gives nothing
void Give(int nFeat, effect eWhat, int nBetter = -1)
{{
    string sTag = "RULE_" + IntToString(nFeat);
    effect eOld = GetFirstEffect(OBJECT_SELF);
    while (GetIsEffectValid(eOld))
    {{
        if (GetEffectTag(eOld) == sTag)
            RemoveEffect(OBJECT_SELF, eOld);
        eOld = GetNextEffect(OBJECT_SELF);
    }}
    if (GetHasFeat(nFeat) && (nBetter < 0 || !GetHasFeat(nBetter)))
        ApplyEffectToObject(DURATION_TYPE_PERMANENT, TagEffect(SupernaturalEffect(eWhat), sTag), OBJECT_SELF);
}}

void Scale(int nFeat, float fSize)
{{
    if (GetHasFeat(nFeat))
        SetObjectVisualTransform(OBJECT_SELF, OBJECT_VISUAL_TRANSFORM_SCALE, fSize);
}}

{bodies}void main()
{{
{lines}
}}
'''


def event_scripts(info, scripts):
    """What the events of the module have to call for these scripts -> ({script: text}, {field of module.ifo: script}). info: the fields of module.ifo. What was called before still is"""
    out, fields = {}, {}
    for name, (field, who, only, does) in EVENTS.items():
        if does not in scripts:
            continue
        before = str(info.get(field) or "").lower()
        if before == name:
            continue
        lines = [f'    ExecuteScript("{before}", OBJECT_SELF);  // as before'] if before else []
        deep = "    "
        if only:
            lines.append(f"    if ({only})")
            deep = "        "
        lines.append(f'{deep}DelayCommand(1.0, ExecuteScript("{does}", {who}));' if does == PASSIVE else f'{deep}ExecuteScript("{does}", {who});')
        out[name] = f"// {field[4:]}: {WHY[does]}, see {does}. make_rule wrote it.\nvoid main()\n{{\n" + "\n".join(lines) + "\n}\n"
        fields[field] = name
    if PASSIVE in scripts:
        out[SPAWN] = f"// OnSpawn of creatures: as usual, and then own feats that work all the time, see {PASSIVE}. make_rule wrote it.\nvoid main()\n{{\n    ExecuteScript(\"{USUAL_SPAWN}\", OBJECT_SELF);\n    DelayCommand(1.0, ExecuteScript(\"{PASSIVE}\", OBJECT_SELF));\n}}\n"
    return out, fields


def table_of(columns, rows):
    made = hakbox.Table(b"2DA V2.0\r\n\r\n   " + " ".join(columns).encode() + b"\r\n0 " + b" ".join([b"****"] * len(columns)) + b"\r\n")
    made.rows = [[None if v is None else str(v) for v in row] for row in rows]
    return made.data()
