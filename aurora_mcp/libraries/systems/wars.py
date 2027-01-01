"""A war of two sides over territories: puts it into a module, reads it back, and takes it away again. warwords.py understands the sentence, scripts/au_war.nss does it in the game. All of it are variables of the module, a flag and
a number in each area they fight over, a herald whom players tell for whom they fight, and a script where a player enters the game"""
import re
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import module_check
import pits
import questing
import shared
import sieges
import warwords
import whole
from jobs import spot_of
from module_check import packed, variables_of, with_variables
from shared import says
from warwords import MOST, Rule

SCRIPT, IF, FILE, EVENT = "au_war", "au_war_if", "module.ifo", "Mod_OnClientEntr"
SCRIPTS = Path(__file__).with_name("scripts")
KEEPS, TALK = "AU_NEXT_WAR", "AU_WAR_TALK"  # the variables with the script and the conversation that were there before
FLAGS = {"au_flag0": ("nobody", 126), "au_flag1": ("the first side", 125), "au_flag2": ("the second side", 127)}  # rows of placeables.2da: black and white, red, blue. All three stand on the same stone
ROOMS = (6, 4, 3, 2)  # meters of open floor around a flag, the best first: ten meters around it count
ASKS, NOW, NEW = "How does the war go?", "<CUSTOM47130>", "a herald in a dark red tunic"
GIFTS = (100, 1000, 10000)  # what one can put into the war chest at once
OWN = re.compile(r"AU_WAR_(?:SIDE|LAND|NAME)\d+|AU_WAR_(?:TAKE|REST|GOLD|XP|PRIZE|TRUCE|CHEST|PAYS|EVERY|DRAW|LANDS)|" + sieges.OWN.pattern)
STANDS = "Nothing was changed."


# ---- what is there ---------------------------------------------------------------------------------------------------------------
def info(module):
    return variables_of(module.root(FILE))


def lands(module):
    """The areas they fight over, in the order of their numbers"""
    had = info(module)
    return [code for n in range(1, int(had.get("AU_WAR_LANDS", 0)) + 1) if (code := str(had.get(f"AU_WAR_LAND{n}", ""))) in module.titles]


def rule_of(module):
    """The war that is there, or None"""
    had = info(module)
    return Rule(**{field: type(value)(had.get(f"AU_WAR_{field.upper()}", value)) for field, value in Rule()._asdict().items()}) if "AU_WAR_LANDS" in had else None


def herald(module):
    """(area, number) of whoever players tell for whom they fight, or None"""
    return next(((area, n) for area in sorted(module.titles) for n, one in enumerate(module.those(area)) if int(variables_of(one).get("AU_WAR_HERALD", 0))), None)


def is_flag(one):
    return re.fullmatch(r"AU_FLAG\d", str(one.get("Tag", ""))) is not None


def flags(module, area):
    return [one for one in module.git(area).get("Placeable List") or () if is_flag(one)]


def script_files(rule=None):
    """Those of sieges come along only where there are some"""
    names = [f"{SCRIPT}.nss", f"{SCRIPT}.ncs", f"{IF}.nss", f"{IF}.ncs", f"{SCRIPT}_inc.nss"] + ([f"{sieges.SCRIPT}{end}" for end in (".nss", ".ncs", "_if.nss", "_if.ncs", "_inc.nss")] if sieges.used(rule) else [])
    return {name: (SCRIPTS / name).read_bytes().replace(b"\r\n", b"\n") if name.endswith(".nss") else (SCRIPTS / name).read_bytes() for name in names}


# ---- where it is -----------------------------------------------------------------------------------------------------------------
def fought_over(module, order, there, stands):
    """The areas of the war after this sentence. stands: where the herald is, or will be: no place to fight over unless somebody says so"""
    code_of = {title: code for code, title in module.titles.items()}
    named, gone = [code_of[title] for title in order.lands], {code_of[title] for title in order.without}
    if order.every:
        named = [code for code in module.titles if code != stands]
    out = [code for code in dict.fromkeys([*there, *named]) if code not in gone]
    free = [code for code in module.titles if code != stands and code not in out]
    if order.many and len(out) != order.many:
        if len(out) > order.many or len(out) + len(free) != order.many:
            raise ValueError(f"Over which {order.many} areas do they fight? There are: {', '.join(module.titles.values()) or 'none yet'}. {'Make some more first with new_area, or say' if len(out) + len(free) < order.many else 'Say'} \"a war over "
                             f"AREA, AREA and AREA\", or \"every area is a territory\". {STANDS}")
        out += free
    if not out and not gone and len(module.titles) == 1:
        out = [*module.titles]
    if not out:
        raise ValueError(f"{'That was the last territory: \"take the war away\" ends it' if gone else 'Over which areas do they fight'}{'.' if gone else '?'} There are: {', '.join(module.titles.values()) or 'none yet'}. {STANDS}")
    if len(out) > MOST:
        raise ValueError(f"A war has at most {MOST} territories, and these are {len(out)}. {STANDS}")
    return out


def place_for(module, area):
    """The middle of the most open floor for a flag -> (x, y)"""
    for room in ROOMS:
        try:
            return pits.ring(module, area, (room,))[:2]
        except ValueError:
            pass
    return module.plan.ground(area).somewhere(1, 1.0)[0]


# ---- the herald ------------------------------------------------------------------------------------------------------------------
def when(what, n=None):
    return {"if": IF, "if_values": {"is": what} | ({} if n is None else {"n": str(n)})}


def does(what, n=None):
    return {"do": SCRIPT, "do_values": {"does": what} | ({} if n is None else {"n": str(n)})}


def talk(rule, names=(), those=()):
    """What players can ask the herald, and all that follows. names: what the territories are called. those: the numbers of those with a gate"""
    about, names = sieges.talk(rule, names, those), {1: rule.side1, 2: rule.side2}
    joins = [says(f"I fight for {name}.", says("Then take their flags wherever they fly. Stand beside one long enough, with nobody of the others near.", says("I will."), **does("joins", n)), **when("join", n)) for n, name in names.items()]
    full = [says(f"I want to fight for {name}.", says(f"They have more fighters than the others already. Come back later, or fight for {names[3 - n]}.", says("I will think about it.")), **when("full", n)) for n, name in names.items()]
    truce = [says(f"We offer {names[3 - n]} a cease-fire.", says(f"I tell them. If one of them agrees, the weapons rest for {in_time(60 * rule.truce)}.", says("I hope they do."), **does("offers")), **when("offer", n)) for n in names]
    truce += [says(f"We agree to the cease-fire with {names[3 - n]}.", says(f"Then it is so. The weapons rest for {in_time(60 * rule.truce)}.", says("Good."), **does("agrees")), **when("agree", n)) for n in names]
    chest = [says(f"I put {gold:,} gold into our war chest.", says("Your side will thank you for it.", says("It is for all of us."), **does("gives", gold)), **when("gives", gold)) for gold in GIFTS]
    draws = [says("I take my part out of our war chest.", says(f"Here it is. Come again tomorrow: {rule.draw:,} gold a day is the most for each.", says("Thank you."), **does("draws")), **when("draws"))]
    return says(ASKS, says(NOW, *joins, *full, *(truce if rule.truce else ()), *(chest if rule.chest else ()), *(draws if rule.chest and rule.draw else ()), *about,
                           says("I don't want to fight for them any more.", says("As you wish. Nobody is your enemy from now on.", says("Good."), **does("leaves")), **when("in")),
                           says("[The weapons shall rest.]", says("I tell everybody.", says("Good."), **does("rest")), **when("war")),
                           says("[The war goes on.]", says("I tell everybody.", says("Good."), **does("war")), **when("peace")),
                           says("That is all I wanted to know."), **when("says")))


def speaks_for_it(module, at, rule, areas):
    entry = module.those(at[0])[at[1]]
    module.git(at[0], changes=True)
    if "AU_WAR_WAS" not in variables_of(entry):
        with_variables(entry, {"AU_WAR_WAS": int(entry.get("Plot", 0))})
    entry["Plot"] = gff.Byte(1)
    with_variables(entry, {"AU_WAR_HERALD": 1})
    shared.speaks(module, at, talk(rule, [module.titles[area] for area in areas], [n for n, area in enumerate(areas, 1) if sieges.gates(module, area)]), IF, TALK, "war")


def silent(module, at):
    module.git(at[0], changes=True)
    entry = module.those(at[0])[at[1]]
    shared.speaks_no_more(module, entry, IF, TALK)
    entry["Plot"] = gff.Byte(int(variables_of(entry).get("AU_WAR_WAS", 0)))
    with_variables(entry, {"AU_WAR_HERALD": None, "AU_WAR_WAS": None})


# ---- what is written -------------------------------------------------------------------------------------------------------------
def thing(code, tag, name, about, look, what, **more):
    """A placeable of the war. more: the fields in which it is another one than a flag"""
    empty = {event: gff.ResRef("") for event in ("OnClosed", "OnDamaged", "OnDeath", "OnDisarm", "OnInvDisturbed", "OnLock", "OnMeleeAttacked", "OnOpen", "OnTrapTriggered", "OnUnlock", "OnUserDefined", "OnClick", "OnSpellCastAt", "OnUsed", "Conversation")}
    one = gff.Struct(0xFFFFFFFF, **empty, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(tag), LocName=whole.words(name), Description=whole.words(about), Appearance=gff.Dword(look), OnHeartbeat=gff.ResRef(""), Useable=gff.Byte(1), Static=gff.Byte(0), Plot=gff.Byte(1), HasInventory=gff.Byte(0), HP=gff.Short(15), CurrentHP=gff.Short(15), Hardness=gff.Byte(5),
                      Fort=gff.Byte(0), Ref=gff.Byte(0), Will=gff.Byte(0), Faction=gff.Dword(1), AnimationState=gff.Byte(0), AutoRemoveKey=gff.Byte(0), BodyBag=gff.Byte(0), CloseLockDC=gff.Byte(0), DisarmDC=gff.Byte(0), Interruptable=gff.Byte(1),
                      KeyName=gff.CExoString(""), KeyRequired=gff.Byte(0), Lockable=gff.Byte(0), Locked=gff.Byte(0), OpenLockDC=gff.Byte(0), PortraitId=gff.Word(0), TrapDetectable=gff.Byte(0), TrapDetectDC=gff.Byte(0), TrapDisarmable=gff.Byte(0),
                      TrapFlag=gff.Byte(0), TrapOneShot=gff.Byte(0), TrapType=gff.Byte(0), PaletteID=gff.Byte(9), Comment=gff.CExoString(f"The library systems made it: {what}"))
    one.update(more)
    return one


def blueprint(code):
    whose, look = FLAGS[code]
    return thing(code, code.upper(), "Flag", "Whoever stands beside this flag long enough, with nobody of the other side near, takes the place for their side.", look, f"the flag of {whose} in a war over territories", OnHeartbeat=gff.ResRef(SCRIPT))


def blueprints(rule=None):
    return {f"{code}.utp": packed(blueprint(code), FileMagic(b"UTP ")) for code in FLAGS} | (sieges.blueprints(thing, rule) if sieges.used(rule) else {})


def hoisted(module, area):
    """The flag of nobody in the middle of an area, if none is there"""
    if flags(module, area):
        return
    x, y = place_for(module, area)
    its = module.git(area, changes=True)
    one = {key: value for key, value in blueprint("au_flag0").items() if key not in ("PaletteID", "Comment")}
    one |= {"X": gff.Float(x), "Y": gff.Float(y), "Z": gff.Float(module.plan.ground(area).up(x, y) or 0.0), "Bearing": gff.Float(0), "LocName": whole.words(f"{module.titles[area]} (nobody)")}
    its["Placeable List"] = gff.List([*(its.get("Placeable List") or ()), gff.Struct(9, **one)])


def lowered(module, area):
    its = module.git(area, changes=True)
    its["Placeable List"] = gff.List([one for one in its.get("Placeable List") or () if not is_flag(one)])
    with_variables(its, {"AU_WAR_LAND": None})
    sieges.lowered(module, area)
    shared.players_fight(module, area, "war", False)


def laid(module, who, rule, areas, gated=()):
    """They fight over these areas from now on, by these rules, and who is the herald. gated: those with a gate -> those of them that have no room for one"""
    root = module.root(FILE)
    module.changed.add(FILE)
    for area in lands(module):
        if area not in areas:
            lowered(module, area)
    for n, area in enumerate(areas, 1):
        hoisted(module, area)
        with_variables(module.git(area, changes=True), {"AU_WAR_LAND": n})
        shared.players_fight(module, area, "war")
    for area in areas:
        if area not in gated:
            sieges.lowered(module, area)
    narrow = [area for area in areas if area in gated and not sieges.raised(module, area, thing, flags(module, area)[0])]
    those = sieges.gated(module, areas)
    if (old := herald(module)) and old != who:
        silent(module, old)
    speaks_for_it(module, who, rule, areas)
    named = {f"AU_WAR_LAND{n}": area for n, area in enumerate(areas, 1)} | {f"AU_WAR_NAME{n}": module.titles[area] for n, area in enumerate(areas, 1)}
    with_variables(root, {f"AU_WAR_{field.upper()}": value for field, value in rule._asdict().items() if field not in sieges.FIELDS} | named | {"AU_WAR_LANDS": len(areas)} | sieges.variables(rule, areas, those, sieges.guard_code(rule)), lambda name: OWN.fullmatch(name) is not None)
    root.setdefault(EVENT, gff.ResRef(""))
    module_check.in_front(root, EVENT, SCRIPT)
    sieges.wired(module, rule)
    return narrow


def off(module):
    """Everything is as it was before, and the herald stays"""
    root = module.root(FILE)
    module.changed.add(FILE)
    for area in lands(module):
        lowered(module, area)
    if at := herald(module):
        silent(module, at)
    module_check.taken_out(root, EVENT, SCRIPT)
    sieges.wired(module, None)
    with_variables(root, {}, lambda name: OWN.fullmatch(name) is not None)


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def in_time(seconds):
    many, unit = (seconds // 60, "minute") if seconds % 60 == 0 and seconds >= 60 else (seconds, "second")
    return f"{many} {unit}{'s' * (many != 1)}"


def told(module):
    rule, at, areas = rule_of(module), herald(module), lands(module)
    those = [f"{module.titles[area]} at {spot[0]:.0f}, {spot[1]:.0f} m" for area in areas for spot in [spot_of(one) for one in flags(module, area)[:1]]]
    gets = " and ".join(filter(None, (f"{rule.gold} gold" if rule.gold else "", f"{rule.xp} experience" if rule.xp else "")))
    end = "With one territory nobody ever wins the war: they hold it as long as they can." if len(areas) < 2 else \
        f"The side that holds {'both' if len(areas) == 2 else f'all {len(areas)}'} has won{f', each of them who is in the game then gets {rule.prize} gold' if rule.prize else ''}, and it begins anew: no flag belongs to anybody then."
    return [f"A war: {rule.side1} (red flags) against {rule.side2} (blue flags). They fight over {len(areas)} {'territories' if len(areas) > 1 else 'territory'}: {', '.join(those)}.",
            f"- Players tell {questing.name_of(module.those(at[0])[at[1]])} in {module.titles[at[0]]} for whom they fight: \"{ASKS}\". The side with more players takes nobody until both are alike." if at else "- MISSING: nobody is the herald, so no player can join a side.",
            f"- Who stands within ten meters of a flag for {in_time(rule.take)}, with nobody of the other side there, takes it. {f'Each who stood there gets {gets}' if gets else 'It brings them nothing but the place'}. After that it is safe for {in_time(60 * rule.rest)}.",
            f"- {end}",
            *([f"- Each side has a war chest. Its fighters put gold into it at the herald, {f'and each territory brings {rule.pays} gold into it every {in_time(60 * rule.every)}, as long as one of that side is in the game' if rule.pays else 'and nothing else comes into it'}. "
               f"{f'Each may take {rule.draw} gold out of it once a day' if rule.draw else 'Nobody takes anything out'}{', and' if len(areas) > 1 else '.'}{' those of the side that wins the war share out their own among all who are in the game.' if len(areas) > 1 else ''}"] if rule.chest else []),
            f"- Who holds what, {'what lies in the chests, ' if rule.chest else ''}and who fights for whom, is kept over a restart. Whoever leads the game can let the weapons rest at the herald.",
            *sieges.told(module, rule, areas),
            *([f"- A cease-fire: somebody of one side offers it at the herald, and somebody of the other agrees within five minutes. Then the weapons rest for {in_time(60 * rule.truce)}, and no territory can be taken."] if rule.truce else []),
            f"- Players can hurt each other everywhere in {'these areas' if len(areas) > 1 else 'this area'} from now on. Elsewhere it is as the area has it, but both sides are enemies there, too."]


def not_done(module, words):
    """What was left over of a sentence. A name alone is an area that isn't there"""
    if re.fullmatch(warwords.NAME, bare := re.sub(r"^(?:the|over)\s+|\s+(?:is|becomes)\s+an?\s+territory\b.*$", "", words)):
        return f"NOT DONE: no area is called {bare}. There are: {', '.join(module.titles.values())}. Make it with new_area, and say then: \"{bare} is a territory, too\"."
    return f"NOT DONE: {words}." if words == warwords.NEEDS_IT else f"NOT DONE, not understood: {words}."


def looked_over(module):
    """[(area, what is wrong)]"""
    out, had = [], info(module)
    if "AU_WAR_LANDS" not in had:
        return out
    for n in range(1, int(had["AU_WAR_LANDS"]) + 1):
        area = str(had.get(f"AU_WAR_LAND{n}", ""))
        if area not in module.titles:
            out.append(("", f"the war has a territory {area!r}, and no area has this file name, so nobody ever holds all. make_system(\"{had.get(f'AU_WAR_NAME{n}', area)} is no territory any more\")"))
            continue
        if int(variables_of(module.git(area)).get("AU_WAR_LAND", 0)) != n:
            out.append((area, f"this is territory {n} of the war, and the area doesn't know: its variable AU_WAR_LAND has to be {n}"))
        if len(there := flags(module, area)) != 1:
            out.append((area, f"a territory of the war has {len(there) or 'no'} flag{'s' * (len(there) != 1)}, and needs one"))
        elif str(there[0].get("OnHeartbeat") or "").lower() != SCRIPT:
            out.append((area, f"the flag of the war runs no {SCRIPT} at OnHeartbeat, so nobody can take it"))
        if int(module.root(f"{area}.are").get("PlayerVsPlayer", 3)) in (0, 1):
            out.append((area, "players can't hurt each other in this territory of the war: Player vs. Player has to be Full"))
    if not herald(module):
        out.append(("", "nobody is the herald of the war, so no player can join a side. make_system(\"NAME is the herald\")"))
    out += sieges.looked_over(module, had, {n: area for n in range(1, int(had["AU_WAR_LANDS"]) + 1) if (area := str(had.get(f"AU_WAR_LAND{n}", ""))) in module.titles})
    if SCRIPT not in module_check.scripts_of(module.root(FILE), EVENT):
        out.append(("", f"the script {SCRIPT} doesn't run when a player enters the game, so nobody fights for their side any more after they come back"))
    return out
