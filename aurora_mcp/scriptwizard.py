"""A script out of pieces that somebody chooses from a list: when it may happen, and what happens then. For whoever has never written one. What comes out is an ordinary script with a line of explanation above each
piece, so it can be read, learned from and written on. For the window of our own toolset, see toolset/page/scriptwizard.js, and for agents that would rather choose than write. Engine

    asked(files, haks) -> what there is to choose, and what each piece asks for
    code(name, given)  -> the script. given: {"kind": "asks" or "does", "when": one of WHEN, "all": whether every condition counts or one is enough, "only": [piece], "does": [piece], "once": "", "player" or "all"}
                          a piece: {"is": its name, "not": True for the opposite, and its answers}
"""
import functools
import json
import re
from typing import NamedTuple

import levels
import palette
import reading
from module_check import load_gff

NAME = re.compile(r"\w{1,16}")
MOST = 30  # pieces in one script: more than that nobody finds their way through
WHEN = {  # when it runs, and who the player is then
    "talk": ("in a conversation", "GetPCSpeaker()"), "use": ("when somebody uses a thing", "GetLastUsedBy()"), "enter": ("when somebody steps into a trigger or an area", "GetEnteringObject()"),
    "open": ("when somebody opens a chest or a door", "GetLastOpenedBy()"), "unlock": ("when somebody unlocks a chest or a door", "GetLastUnlocked()"), "death": ("when a creature dies", "GetLastKiller()")}
ONCE = {"": "each time", "player": "only once for each player", "all": "only once at all"}


class Ask(NamedTuple):
    """What a piece wants to know. kind: "tag", "file", "text", "number", "name" (of a variable), or "one" of rows. rows: [[value, words]], or the name of a list of asked()"""
    name: str
    words: str
    kind: str = "text"
    rows: object = ()
    now: object = ""
    low: int = 0
    high: int = 1_000_000


class Piece(NamedTuple):
    words: str      # in the list
    says: str       # above its lines in the script, with the answers in it
    lines: str      # what it does, or for a condition what is true or not
    asks: tuple = ()


TAG = functools.partial(Ask, "tag", kind="tag")
MANY = functools.partial(Ask, "many", kind="number", low=1)
GENDER, GOOD, LAW = [["GENDER_MALE", "a man"], ["GENDER_FEMALE", "a woman"]], [["ALIGNMENT_GOOD", "good"], ["ALIGNMENT_NEUTRAL", "neither good nor evil"], ["ALIGNMENT_EVIL", "evil"]], [["ALIGNMENT_LAWFUL", "lawful"], ["ALIGNMENT_NEUTRAL", "neither lawful nor chaotic"], ["ALIGNMENT_CHAOTIC", "chaotic"]]
ABILITY = [[f"ABILITY_{name.upper()}", name] for name in ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")]
LIGHTS = [["VFX_IMP_HEALING_M", "healing"], ["VFX_FNF_SUMMON_MONSTER_1", "somebody is called"], ["VFX_IMP_MAGBLUE", "a blue spark"], ["VFX_FNF_FIREBALL", "a ball of fire"], ["VFX_IMP_LIGHTNING_M", "lightning"],
          ["VFX_FNF_STRIKE_HOLY", "holy light"], ["VFX_FNF_LOS_EVIL_10", "a dark cloud"], ["VFX_FNF_SCREEN_SHAKE", "the ground shakes"]]
ONLY = {
    "item": Piece("the player has an item", "the player has the item {tag}", 'GetIsObjectValid(GetItemPossessedBy(oPC, "{tag}"))', (TAG(words="Its tag", rows="item"),)),
    "gold": Piece("the player has enough gold", "the player has {many} gold", "GetGold(oPC) >= {many}", (MANY(words="How much", now=100),)),
    "level": Piece("the player has a certain level", "the player is of level {many} or higher", "GetHitDice(oPC) >= {many}", (MANY(words="At least", now=5, high=60),)),
    "class": Piece("the player is of a class", "the player is {one}, of level {many} or higher", "GetLevelByClass({one}, oPC) >= {many}", (Ask("one", "Which", "one", "class"), MANY(words="At least of level", now=1, high=60))),
    "race": Piece("the player is of a race", "the player is {one}", "GetRacialType(oPC) == {one}", (Ask("one", "Which", "one", "race"),)),
    "gender": Piece("the player is a man or a woman", "the player is {one}", "GetGender(oPC) == {one}", (Ask("one", "Which", "one", GENDER),)),
    "good": Piece("the player is good or evil", "the player is {one}", "GetAlignmentGoodEvil(oPC) == {one}", (Ask("one", "Which", "one", GOOD),)),
    "law": Piece("the player is lawful or chaotic", "the player is {one}", "GetAlignmentLawChaos(oPC) == {one}", (Ask("one", "Which", "one", LAW),)),
    "ability": Piece("the player is strong, clever ...", "the player has {one} {many} or higher", "GetAbilityScore(oPC, {one}) >= {many}", (Ask("one", "What", "one", ABILITY), MANY(words="At least", now=14, high=100))),
    "skill": Piece("the player is good at a skill", "the player has {many} or more in {one}", "GetSkillRank({one}, oPC) >= {many}", (Ask("one", "Which", "one", "skill"), MANY(words="At least", now=5, high=127))),
    "roll": Piece("a roll of the dice on a skill succeeds", "a roll on {one} against {many} succeeds", "GetIsSkillSuccessful(oPC, {one}, {many})", (Ask("one", "Which", "one", "skill"), MANY(words="How hard it is", now=15, high=100))),
    "quest": Piece("a quest has come so far", "the quest {tag} has come to entry {many} or further", 'GetLocalInt(oPC, "NW_JOURNAL_ENTRY{tag}") >= {many}', (TAG(words="Which: its tag", rows="quest"), MANY(words="At least to entry", now=1))),
    "note": Piece("something was noted about the player", "{name} of the player is {many} or higher", 'GetLocalInt(oPC, "{name}") >= {many}', (Ask("name", "Under which name", "name"), MANY(words="At least", now=1))),
    "night": Piece("it is night", "it is night", "GetIsNight()"),
    "chance": Piece("by chance", "in {many} of 100 cases", "d100() <= {many}", (MANY(words="In how many of 100 cases", now=50, high=100),)),
}
DOES = {
    "give": Piece("gives an item to the player", "gives the player {many} of {file}", 'CreateItemOnObject("{file}", oPC, {many});', (Ask("file", "Which: the name of its blueprint", "file", "item blueprints"), MANY(words="How many", now=1, high=999))),
    "take": Piece("takes an item from the player", "takes the item {tag} from the player, and only one if they have several",
                  'object oTaken = GetItemPossessedBy(oPC, "{tag}");\nif (GetItemStackSize(oTaken) > 1)\n    SetItemStackSize(oTaken, GetItemStackSize(oTaken) - 1);\nelse\n    DestroyObject(oTaken);', (TAG(words="Its tag", rows="item"),)),
    "gold": Piece("gives gold to the player", "gives the player {many} gold", "GiveGoldToCreature(oPC, {many});", (MANY(words="How much", now=100),)),
    "pay": Piece("takes gold from the player", "takes {many} gold from the player, or what they have", "TakeGoldFromCreature({many}, oPC, TRUE);", (MANY(words="How much", now=100),)),
    "xp": Piece("gives experience to the player", "gives the player {many} experience", "GiveXPToCreature(oPC, {many});", (MANY(words="How much", now=100),)),
    "party": Piece("gives experience to the whole party", "gives each player of the party {many} experience",
                   "object oEach = GetFirstFactionMember(oPC);\nwhile (GetIsObjectValid(oEach))\n{{\n    GiveXPToCreature(oEach, {many});\n    oEach = GetNextFactionMember(oPC);\n}}", (MANY(words="How much for each", now=100),)),
    "quest": Piece("writes into the journal", "the journal shows entry {many} of the quest {tag}", 'AddJournalQuestEntry("{tag}", {many}, oPC);', (TAG(words="Which quest: its tag", rows="quest"), MANY(words="Which entry", now=1))),
    "note": Piece("notes something about the player", "notes {name} about the player, for other scripts to ask for", 'SetLocalInt(oPC, "{name}", {many});', (Ask("name", "Under which name", "name"), Ask("many", "Which number", "number", now=1))),
    "shop": Piece("opens a shop", "opens the shop {tag}", 'object oShop = GetObjectByTag("{tag}");\nif (GetObjectType(oShop) == OBJECT_TYPE_STORE)\n    OpenStore(oShop, oPC);', (TAG(words="Its tag", rows="merchant"),)),
    "bring": Piece("brings the player to another place", "brings the player to the waypoint {tag}", 'AssignCommand(oPC, ClearAllActions());\nAssignCommand(oPC, JumpToObject(GetWaypointByTag("{tag}")));', (TAG(words="To which waypoint: its tag", rows="waypoint"),)),
    "creature": Piece("lets a creature appear", "{file} appears at the waypoint {tag}", 'CreateObject(OBJECT_TYPE_CREATURE, "{file}", GetLocation(GetWaypointByTag("{tag}")), TRUE);',
                      (Ask("file", "Which: the name of its blueprint", "file", "creature blueprints"), TAG(words="At which waypoint: its tag", rows="waypoint"))),
    "unlock": Piece("unlocks a door or a chest", "unlocks {tag}", 'SetLocked(GetObjectByTag("{tag}"), FALSE);', (TAG(words="Its tag", rows="door"),)),
    "door": Piece("opens a door", "the door {tag} opens", 'object oDoor = GetObjectByTag("{tag}");\nSetLocked(oDoor, FALSE);\nAssignCommand(oDoor, ActionOpenDoor(oDoor));', (TAG(words="Its tag", rows="door"),)),
    "shut": Piece("shuts and locks a door", "the door {tag} shuts and is locked", 'object oDoor = GetObjectByTag("{tag}");\nAssignCommand(oDoor, ActionCloseDoor(oDoor));\nDelayCommand(1.0, SetLocked(oDoor, TRUE));', (TAG(words="Its tag", rows="door"),)),
    "heal": Piece("heals the player", "heals the player", "ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(GetMaxHitPoints(oPC)), oPC);\nApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_HEALING_M), oPC);"),
    "hurt": Piece("hurts the player", "hurts the player by {many}", "ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage({many}), oPC);", (MANY(words="How much", now=5),)),
    "light": Piece("lets a light or a spell be seen", "one sees {one}", "ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect({one}), GetLocation(oPC));", (Ask("one", "Which", "one", LIGHTS),)),
    "sound": Piece("lets a sound be heard", "one hears {file}", 'AssignCommand(oPC, PlaySound("{file}"));', (Ask("file", "The name of the sound", "file"),)),
    "float": Piece("shows words above the player", "words stand above the player for a moment", 'FloatingTextStringOnCreature("{text}", oPC, FALSE);', (Ask("text", "Which words"),)),
    "say": Piece("says something", "says it aloud", 'SpeakString("{text}");', (Ask("text", "Which words"),)),
    "attack": Piece("attacks the player", "attacks the player", "SetIsTemporaryEnemy(oPC);\nActionAttack(oPC);"),
    "leave": Piece("walks away and is gone", "walks away, and is gone after a while", "ActionMoveAwayFromObject(oPC, FALSE, 40.0);\nSetCommandable(FALSE);\nDestroyObject(OBJECT_SELF, 8.0);"),
}


def named(haks, table, wanted):
    """[[number, name]] of the rows of a table that players can choose"""
    rows = levels.Rules(tuple(haks)).rows(table)
    return sorted(([str(n), palette.text_of(int(row["Name"])) or str(row.get("LABEL") or row.get("Label") or f"number {n}").replace("_", " ")] for n, row in enumerate(rows) if str(row.get(wanted, "1")) == "1" and str(row.get("Name")).isdigit()), key=lambda row: row[1])


lists = functools.lru_cache(maxsize=4)(lambda haks: {"class": named(haks, "classes", "PlayerClass"), "race": named(haks, "racialtypes", "PlayerRace"), "skill": named(haks, "skills", "")})


def titled(fields, tag):
    return next((words for name in ("LocalizedName", "LocName", "LocalizedString") if (words := palette.spoken(fields.get(name)))), tag)


def tags(files):
    """{kind: [[tag, name]]} of what stands in the areas or is a blueprint of the module, so that nobody has to remember them"""
    out = {}
    for file, data in files.items():
        if (kind := {"uti": "item", "utm": "merchant", "utw": "waypoint", "utd": "door", "utp": "door"}.get(file[-3:])) and (tag := str((fields := load_gff(data)[0]).get("Tag", ""))):
            out.setdefault(kind, {})[tag] = titled(fields, tag)
        elif file.endswith(".git"):
            root = load_gff(data)[0]
            for name, kind in (("StoreList", "merchant"), ("WaypointList", "waypoint"), ("Door List", "door"), ("Placeable List", "door")):
                for one in root.get(name, ()):
                    if (name != "Placeable List" or one.get("Locked") or one.get("Lockable")) and (tag := str(one.get("Tag", ""))):
                        out.setdefault(kind, {})[tag] = titled(one, tag)
    return {kind: sorted(map(list, its.items())) for kind, its in out.items()}


def asked(files, haks):
    """What a window shows: {"when", "once", "only", "does": [[name, words, [question]]], "lists": {name: [[value, words]]}}. What a list has in it is there to be chosen, and something else can be typed as well"""
    pieces = lambda those: [[name, one.words, [{"name": ask.name, "words": ask.words, "kind": ask.kind, "rows": ask.rows, "now": ask.now, "low": ask.low, "high": ask.high} for ask in one.asks]] for name, one in those.items()]
    quests = [[tag, palette.spoken(one.get("Name")) or tag] for tag, one in reading.quests_in(files["module.jrl"]).items()] if "module.jrl" in files else []
    return {"when": [[name, words] for name, (words, _) in WHEN.items()], "once": [list(one) for one in ONCE.items()], "only": pieces(ONLY), "does": pieces(DOES), "lists": lists(tuple(haks)) | tags(files) | {"quest": quests}}


def answer(ask, given, title, known):
    """What somebody answered to one question -> (as it stands in the script, as it stands in the line above it)"""
    said = str(given.get(ask.name, "") if given.get(ask.name) is not None else "").strip()
    if not said:
        raise ValueError(f"\"{title}\" lacks an answer: {ask.words}")
    if ask.kind == "number":
        if not re.fullmatch(r"-?\d{1,9}", said) or not ask.low <= int(said) <= ask.high:
            raise ValueError(f"\"{title}\": {ask.words} is a whole number from {ask.low} to {ask.high}, and not {said}")
        return str(int(said)), str(int(said))
    if ask.kind == "one":
        rows = dict(map(tuple, known.get(ask.rows, ()) if isinstance(ask.rows, str) else ask.rows))
        if said not in rows:
            raise ValueError(f"\"{title}\": there is no {said} to choose")
        return said, rows[said] or said
    if ask.kind in ("file", "name", "tag") and not re.fullmatch({"file": r"\w{1,16}", "name": r"\w{1,32}", "tag": r"[\w-]{1,64}"}[ask.kind], said):
        raise ValueError(f"\"{title}\": {ask.words} has only letters, digits and _, and not {said}")
    return said.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n"), " ".join(said.split())


def filled(piece, given, known):
    """-> (its lines, what stands above them)"""
    answers = {ask.name: answer(ask, given, piece.words, known) for ask in piece.asks}
    return piece.lines.format(**{name: code for name, (code, _) in answers.items()}), piece.says.format(**{name: words for name, (_, words) in answers.items()})


def chosen(name, words, haks=()):
    """The same from what an agent wrote instead of code. The kind follows from what is in it"""
    try:
        given = json.loads(words)
    except ValueError as err:
        raise ValueError(f"Code doesn't begin with a brace, so this is a choice from the list, but as JSON it breaks at {str(err).partition(': ')[2] or err}") from None
    return code(name, {"kind": "does" if given.get("does") else "asks"} | given, haks)


def code(name, given, haks=()):
    """The script that does so"""
    if not NAME.fullmatch(name):
        raise ValueError("Its name has 1 to 16 letters, digits and _")
    asks, known = given.get("kind") == "asks", lists(tuple(haks))
    only, does = ([one for one in given.get(part) or () if isinstance(one, dict)] for part in ("only", "does"))
    when, once = str(given.get("when") or "talk"), str(given.get("once") or "")
    if asks and (does or not only):
        raise ValueError("Choose at least one condition" if not only else "A condition only says yes or no: nothing happens in it")
    if not asks and not does:
        raise ValueError("Choose at least one thing that happens")
    if len(only) + len(does) > MOST:
        raise ValueError(f"{len(only) + len(does)} are too many for one script. It has at most {MOST}")
    for what, those in ((when, WHEN), (once, ONCE)):
        if what not in those:
            raise ValueError(f"There is no {what!r} to choose, only {', '.join(filter(None, those))}")
    for those, part in ((only, ONLY), (does, DOES)):
        if lost := [str(one.get("is")) for one in those if one.get("is") not in part]:
            raise ValueError(f"There is no piece {lost[0]}. There are: {', '.join(part)}")
    parts = [(*filled(ONLY[one["is"]], one, known), bool(one.get("not"))) for one in only]
    joined = " && " if given.get("all", True) else " || "
    test = (joined.replace(" ", "\n        ", 1) if len(parts) > 1 else joined).join(f"!({line})" if other else f"({line})" if len(parts) > 1 else line for line, _, other in parts)
    said = (", and " if given.get("all", True) else ", or ").join(("not: " if other else "") + words for _, words, other in parts)
    player = "GetPCSpeaker()" if asks else WHEN[when][1]
    out = [f"// {name}: {'may a line be said?' if asks else WHEN[when][0]}", "int StartingConditional()" if asks else "void main()", "{", f"    object oPC = {player};"]
    if asks:
        return "\n".join([*out, "", f"    // Yes, if {said}", f"    return {test};", "}", ""])
    if when == "death":
        out += ["    while (GetIsObjectValid(GetMaster(oPC))) // a summoned one, and whom it belongs to", "        oPC = GetMaster(oPC);"]
    if when != "talk":
        out += ["    if (!GetIsPC(oPC))", "        return;"]
    if parts:
        out += ["", f"    // Only if {said}", f"    if (!({test}))", "        return;"]
    if once:
        whom = "oPC" if once == "player" else "GetModule()"
        out += ["", f"    // {ONCE[once].capitalize()}", f'    if (GetLocalInt({whom}, "once_{name}"))', "        return;", f'    SetLocalInt({whom}, "once_{name}", TRUE);']
    had = set()
    for one in does:
        lines, words = filled(DOES[one["is"]], one, known)
        for var in re.findall(r"^object (o\w+) =", lines, re.M):  # the same piece twice needs its own names
            if var in had:
                n = next(n for n in range(2, MOST + 2) if f"{var}{n}" not in had)
                lines, var = re.sub(rf"\b{var}\b", f"{var}{n}", lines), f"{var}{n}"
            had.add(var)
        out += ["", f"    // {words[:1].upper()}{words[1:]}", *(f"    {line}" for line in lines.split("\n"))]
    return "\n".join([*out, "}", ""])
