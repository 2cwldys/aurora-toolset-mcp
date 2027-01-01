"""Puts a settlement that players run into a module, reads it back, changes it and takes it off again. townwords.py understands the sentence, scripts/au_town.nss does it in the game. What a settlement is stands in variables of the module;
its clerk, its store fronts, homes, storage and board know by a variable to which one they belong. What players make of it lies in the campaign database au_town, and nothing here touches that"""
import re
from pathlib import Path

from nwn import gff
from nwn.types import FileMagic

import dialogs
import doorways
import living
import meant
import module_check
import partsetup
import partwords
import questing
import questtalk
import townwords
import whole
from jobs import full_names, spot_of
from module_check import load_gff, packed, variables_of, with_variables
from townwords import Rules

FILE, SCRIPT, IF, TALK = "module.ifo", "au_town", "au_town_if", "au_town"
SCRIPTS = Path(__file__).with_name("scripts")
EVENTS = {"Mod_OnModLoad": "AU_NEXT_TOWN_LOAD", "Mod_OnClientEntr": "AU_NEXT_TOWN_IN", "Mod_OnClientLeav": "AU_NEXT_TOWN_OUT", "Mod_OnPlrTarget": "AU_NEXT_TOWN_AIMS"}
CHAT = {"Mod_OnPlrChat": "AU_NEXT_TOWN_CHAT"}  # only where players can found towns: they say the name there
NEXT = EVENTS | CHAT | {"OnEnter": "AU_NEXT_TOWN", "OnFailToOpen": "AU_NEXT_TOWN", "OnUsed": "AU_NEXT_TOWN"}
SLOTS, TOKEN = 12, 47200  # as in au_town_inc.nss
RENT = {"stall": 50, "home": 100}
LOOKS = {"stall": ("au_t_stall", "Store Front", 525, "Click on it to see what is sold here, or to rent it."), "home": ("au_t_home", "Home for Rent", 142, "Click on it to rent this home."),
         "vault": ("au_t_vault", "Storage", 8, "What you put in here is kept for you alone."), "board": ("au_t_board", "Notice Board", 88, "Who leads the town, and what is new."),
         "site": ("au_t_site", "Founding Stone", 238, "Here players can found a town of their own. Click on it to begin a charter, or to sign one."),
         "market": ("au_t_market", "Market for Goods", 525, "The town buys food, wood, cloth, metal and stone here, and sells what it has.")}
FOLDER = 9  # Miscellaneous, placeablepalstd.itp
WARES = {"FOOD": "food bread meat fish cheese apple berry berries grain flour corn egg milk honey vegetable fruit mushroom ale wine", "WOOD": "wood timber lumber plank log beam branch board",
         "CLOTH": "cloth hide pelt leather wool silk linen fur skin", "METAL": "metal ore iron copper tin silver gold steel ingot bar mithral adamant", "STONE": "stone marble granite clay sand brick coal rock"}
TOLD = {"leader": "", "seats": "", "votes": "", "days": "a vote lasts {} days", "term": "somebody is in office for {} days", "fee": "it costs {} gold to become a citizen", "tax": "the tax on sales is {} %", "gold": "the treasury begins with {} gold",
        "limit": "at most {} gold can be taken out of it in a day", "bans": "at most {} can be banished, and one more for each ten citizens"}
STANDS = "Nothing was changed."


# ---- what is there ---------------------------------------------------------------------------------------------------------------
def info(module):
    return variables_of(module.root(FILE))


def keys(module):
    return [one for one in str(info(module).get("AU_TOWNS", "")).split(",") if one]


def rules_of(module, key):
    had = info(module)
    return Rules(**{field: type(usual)(had.get(f"AU_TOWN_{key}_{field.upper()}", usual if field == "leader" else 0)) for field, usual in Rules()._asdict().items()})


def name_of(module, key):
    """Of a settlement. A place on which players can found one has no name yet: there it is that of its area"""
    return str(info(module).get(f"AU_TOWN_{key}") or next((module.titles[area] for area in sorted(areas_of(module, key), key=lambda one: is_inside(module, one))), key))


def areas_of(module, key):
    return [area for area in sorted(module.titles) if variables_of(module.git(area)).get("AU_TOWN") == key]


def those_of(module, key, kind=""):
    """[(area, "Creature List" or "Placeable List" or "Door List", its fields)] of all that belongs to a settlement. kind: only the clerks, "clerk", or only one kind of front"""
    out = []
    for area in sorted(module.titles):
        root = module.git(area)
        for rows in ("Creature List", "Placeable List", "Door List"):
            for one in root.get(rows) or ():
                had = variables_of(one)
                if had.get("AU_TOWN") == key and (not kind or (rows == "Creature List" if kind == "clerk" else had.get("AU_FRONT") == kind and rows == "Placeable List")):
                    out.append((area, rows, one))
    return out


def is_inside(module, area):
    name = f"{area}.are"
    return name in module.files and bool(int(module.root(name).get("Flags", 0)) & 1)


def ways_from(module, area):
    """The areas to which its doors and triggers lead"""
    holds, out = {}, []
    for other in sorted(module.titles):
        root = module.git(other)
        for rows in ("Door List", "WaypointList", "TriggerList"):
            for one in root.get(rows) or ():
                holds.setdefault(str(one.get("Tag", "")), other)
    for rows in ("Door List", "TriggerList"):
        for one in module.git(area).get(rows) or ():
            goal = holds.get(str(one.get("LinkedTo", "")))
            if goal and goal != area and goal not in out:
                out.append(goal)
    return out


def with_houses(module, area):
    """The area, and the insides of its houses, also the cellar below one"""
    out = [area]
    for one in out:
        out += [other for other in ways_from(module, one) if other not in out and is_inside(module, other)]
    return out


def outside_of(module, those):
    """Where whoever is banished finds themselves: the nearest area that doesn't belong to it"""
    near = [other for area in those for other in ways_from(module, area) if other not in those]
    near = near or [other for other in sorted(module.titles) if other not in those]
    return next((one for one in near if not is_inside(module, one)), near[0] if near else "")


# ---- what is written -------------------------------------------------------------------------------------------------------------
def script_files():
    return {name: (SCRIPTS / name).read_bytes().replace(b"\r\n", b"\n") if name.endswith(".nss") else (SCRIPTS / name).read_bytes() for name in ("au_town.nss", "au_town.ncs", "au_town_if.nss", "au_town_if.ncs", "au_town_inc.nss", "au_build_inc.nss", "au_build_do_inc.nss", "au_build_if_inc.nss",
                                                                                                                                                                         "au_found_do_inc.nss", "au_found_if_inc.nss")}


def talk_file():
    """The talk: one line that is made anew each time, twelve answers, and a goodbye. It leads back to itself, which a list of lines can't say, so the links are set here"""
    line = {"text": f"<CUSTOM{TOKEN - 1}><CUSTOM{TOKEN}>", "if": IF, "if_values": {"begins": "1"},
            "replies": [*({"text": f"<CUSTOM{TOKEN + 1 + n}>", "if": IF, "if_values": {"answer": str(n)}, "do": SCRIPT, "do_values": {"answer": str(n)}, "replies": []} for n in range(SLOTS)), {"text": "Goodbye.", "replies": []}]}
    root, kind = load_gff(dialogs.written([dialogs.line_of(line)]))
    for one in list(root["ReplyList"])[:SLOTS]:
        one["EntriesList"] = gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(IF), ConditionParams=gff.List(), IsChild=gff.Byte(1), LinkComment=gff.CExoString("Back to the same line, with the next page"))])
    return packed(root, kind)


def blueprint(kind):
    code, name, look, about = LOOKS[kind]
    empty = {event: gff.ResRef("") for event in ("OnClosed", "OnDamaged", "OnDeath", "OnDisarm", "OnHeartbeat", "OnInvDisturbed", "OnLock", "OnMeleeAttacked", "OnOpen", "OnTrapTriggered", "OnUnlock", "OnUserDefined", "OnClick", "OnSpellCastAt")}
    fields = gff.Struct(0xFFFFFFFF, **empty, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), LocName=whole.words(name), Description=whole.words(about), Appearance=gff.Dword(look), OnUsed=gff.ResRef(SCRIPT),
                        Conversation=gff.ResRef(TALK), Useable=gff.Byte(1), Static=gff.Byte(0), Plot=gff.Byte(1), HasInventory=gff.Byte(0), HP=gff.Short(15), CurrentHP=gff.Short(15), Hardness=gff.Byte(5), Fort=gff.Byte(0), Ref=gff.Byte(0),
                        Will=gff.Byte(0), Faction=gff.Dword(1), AnimationState=gff.Byte(0), AutoRemoveKey=gff.Byte(0), BodyBag=gff.Byte(0), CloseLockDC=gff.Byte(0), DisarmDC=gff.Byte(0), Interruptable=gff.Byte(1), KeyName=gff.CExoString(""),
                        KeyRequired=gff.Byte(0), Lockable=gff.Byte(0), Locked=gff.Byte(0), OpenLockDC=gff.Byte(0), PortraitId=gff.Word(0), TrapDetectable=gff.Byte(0), TrapDetectDC=gff.Byte(0), TrapDisarmable=gff.Byte(0), TrapFlag=gff.Byte(0),
                        TrapOneShot=gff.Byte(0), TrapType=gff.Byte(0), PaletteID=gff.Byte(FOLDER), Comment=gff.CExoString("The library persistent made it: it belongs to a settlement that players run"))
    return fields


def blueprints(sites=False):
    """sites: also the founding stone, which only a module needs in which players can found towns"""
    return {f"{LOOKS[kind][0]}.utp": packed(blueprint(kind), FileMagic(b"UTP ")) for kind in LOOKS if sites or kind != "site"}


def key_for(name, taken):
    word = re.sub(r"[^A-Z0-9]", "", re.sub(r"^THE\s+", "", name.upper()))[:10] or "TOWN"
    return next(key for n in range(1, 99) if (key := word if n == 1 else f"{word[:8]}{n}") not in taken)


def next_id(module, key, letter):
    taken = {str(variables_of(one).get("AU_FRONT_KEY", "")) for area in module.titles for rows in ("Placeable List", "Door List", "WaypointList") for one in module.git(area).get(rows) or ()}
    return next(one for n in range(1, 999) if (one := f"{key}_{letter}{n}") not in taken)


def wired(module, chat=False):
    """The scripts at the events of the module -> its file"""
    root = module.root(FILE)
    module.changed.add(FILE)
    for event in EVENTS | (CHAT if chat else {}):
        root.setdefault(event, gff.ResRef(""))
        module_check.in_front(root, event, SCRIPT)
    return root


def used(module):
    """Whether anything here still needs the scripts: a settlement, places that are kept, or plots on which players build"""
    return bool(keys(module) or info(module).get("AU_SITES") or info(module).get("AU_TOWN_KEEPS") or "AU_BUILD_COST" in info(module))


def unwired(module):
    if not info(module).get("AU_SITES"):
        module_check.taken_out(module.root(FILE), *CHAT, SCRIPT)
    if not used(module):
        module.changed.add(FILE)
        for event in EVENTS:
            module_check.taken_out(module.root(FILE), event, SCRIPT)


def begins(module, key, name, area):
    """The settlement itself: its areas, where the banished go, and the scripts at the events"""
    root = wired(module)
    with_variables(root, {f"AU_TOWN_{key}": name, "AU_TOWNS": ",".join([*keys(module), key])} | {f"AU_GOODS_{kind}": words for kind, words in WARES.items() if f"AU_GOODS_{kind}" not in info(module)})
    those, told = with_houses(module, area), []
    for one in those:
        belongs(module, one, key)
    told += sent_away(module, key)
    return those, told


def sent_away(module, key):
    """Where the banished find themselves: a waypoint in an area outside, if there is one and none is there yet"""
    those, name = areas_of(module, key), name_of(module, key)
    if any(str(one.get("Tag", "")) == f"AU_OUT_{key}" for area in module.titles for one in module.git(area).get("WaypointList") or ()):
        return []
    out = outside_of(module, those)
    spots = module.plan.ground(out).somewhere(1, 1.0) if out else ()
    if not spots:
        return [f"STILL OPEN: there is no area outside of {name}, so whoever is banished is served nowhere there, but can't be sent out. Make one, such as a road, and say then: \"the banished of {name} are sent out\"."]
    x, y = spots[0]
    its = module.git(out, changes=True)
    its["WaypointList"] = gff.List([*(its.get("WaypointList") or ()), living.waypoint(f"AU_OUT_{key}", x, y, module.plan.ground(out).up(x, y) or 0.0, 180, {}, f"Whoever is banished from {name} finds themselves here")])
    return [f"Whoever is banished finds themselves in {module.titles[out]}, at the waypoint AU_OUT_{key}. Move it where you like."]


def belongs(module, area, key):
    git, are = module.git(area, changes=True), f"{area}.are"
    with_variables(git, {"AU_TOWN": key})
    if are in module.files:
        module_check.in_front(module.root(are), "OnEnter", SCRIPT, keeps=git)
        module.changed.add(are)


def written(module, key, rules, old=None):
    module.changed.add(FILE)
    with_variables(module.root(FILE), {f"AU_TOWN_{key}_{field.upper()}": value for field, value in rules._asdict().items() if old is None or getattr(old, field) != value})


def room_for(kind):
    return 1.6 if kind in ("stall", "market") else 1.0


def put_front(module, area, key, name, kind, near=None, rent=0, spot=None, number="", turn=None):
    """One of the things that belong to a settlement -> (its number, its spot)"""
    ground = partsetup.floor_of(module, area)
    size = room_for(kind)
    spot = spot or next(iter(ground.beside(near, size) if near else ground.somewhere(1, size)), None)
    if not spot:
        raise ValueError(f"{module.titles[area]} has no free floor for {LOOKS[kind][1].lower()}. {STANDS}")
    fields = blueprint(kind)
    fields.pop("PaletteID"), fields.pop("Comment")
    number = number or next_id(module, key, kind[0].upper())
    fields["Tag"] = gff.CExoString(number)
    if kind == "stall":
        fields["LocName"] = whole.words(f"Store Front {number.rsplit('S', 1)[-1]}")
    with_variables(fields, {"AU_TOWN": key, "AU_FRONT": kind, "AU_FRONT_KEY": number, **({"AU_RENT": rent} if kind in RENT else {})})
    partsetup.put(module, area, "placeable", fields, spot, module.plan.bearing(area, "placeable", 180 if turn is None else turn, spot))
    return number, spot


GREETS = "Good day. What can I do for you?"


def is_clerk(module, key, area, n):
    """Somebody runs the office from now on. What they had to say before stays, with one answer more, in a conversation of their own: so a quest that they get later stays, too"""
    entry = module.git(area, changes=True)["Creature List"][n]
    name, talk = questing.name_of(entry), str(entry.get("Conversation") or "").lower()
    had = module.files.get(f"{talk}.dlg") if talk else None
    if talk and had is None:
        try:
            had = questing.found_file(f"{talk}.dlg", module.haks)[0]
        except ValueError:
            pass  # nobody can say what it was, and in the game it is silence
    with_variables(entry, {"AU_TOWN": key})
    if not had or not opens(had):
        file = meant.file_name(f"{name} office", {one[:-4] for one in module.files if one.endswith(".dlg")})
        module.new[f"{file}.dlg"] = questtalk.answered(had or dialogs.written([{"text": GREETS, "replies": []}]), [dialogs.line_of({"text": "About the town.", "do": SCRIPT, "do_values": {"opens": "1"}, "replies": []}, 1)])
        with_variables(entry, {"AU_TOWN_TALK": talk if had else None})
        questing.speaks(module, entry, file)
    return f"{name} is the clerk: in their conversation players can say \"About the town.\""


def opens(data):
    return any(str(one.get("Script", "")).lower() == SCRIPT for one in load_gff(data)[0].get("ReplyList") or ())


def no_clerk(module, area, entry):
    """They have their old conversation again. If something was added to it since, such as a quest, they keep that, only without the town"""
    module.git(area, changes=True)
    talk, before = str(entry.get("Conversation") or "").lower(), str(variables_of(entry).get("AU_TOWN_TALK", ""))
    now = module.files.get(f"{talk}.dlg")
    if now and opens(now):
        root, kind = load_gff(now)
        for one in root["EntryList"]:
            one["RepliesList"] = questtalk.numbered(link for link in one.get("RepliesList") or () if str(root["ReplyList"][int(link["Index"])].get("Script", "")).lower() != SCRIPT)
        left = questtalk.without(packed(root, kind), lambda link, lines: False) or packed(root, kind)
        old = module.files.get(f"{before}.dlg") if before else dialogs.written([{"text": GREETS, "replies": []}])
        if old and dialogs.lines_in(left) == dialogs.lines_in(old):
            questing.speaks(module, entry, before)
        else:
            module.new[f"{talk}.dlg"] = left
    with_variables(entry, {"AU_TOWN": None, "AU_TOWN_TALK": None})


def home_doors(module, key, those):
    """The doors that can be a home, the best first: from outside into a house of its own"""
    out = []
    for area in those:
        for one in module.git(area).get("Door List") or ():
            goal = str(one.get("LinkedTo", ""))
            into = next((other for other in those if any(str(thing.get("Tag", "")) == goal for rows in ("Door List", "WaypointList") for thing in module.git(other).get(rows) or ())), "") if goal else ""
            if not into or into == area or is_inside(module, area) or "AU_FRONT_KEY" in variables_of(one):
                continue
            people = len(module.git(into).get("Creature List") or ())
            if not people:  # where somebody lives already nobody moves in
                out.append((not re.search(r"\b(?:home|house|cottage|hut|room|apartment)\b", module.titles[into], re.I), area, one, into))
    return [row[1:] for row in sorted(out, key=lambda row: (row[0], row[1], str(row[2].get("Tag", ""))))]


def is_home(module, key, name, area, entry, rent):
    """This door is a home for rent from now on, with a sign beside it"""
    tag, had = str(entry.get("Tag", "")), variables_of(entry)
    if had.get("AU_FRONT_KEY"):
        for _, _, sign in those_of(module, key, "home"):
            if variables_of(sign).get("AU_FRONT_KEY") == had["AU_FRONT_KEY"]:
                with_variables(sign, {"AU_RENT": rent})
        return f"{module.titles[area]}: that door is a home for rent already. It costs {rent} gold a week now."
    number = next_id(module, key, "H")
    if str(entry.get("OnFailToOpen") or "").lower() == "au_barred":
        doorways.free_again(entry)
    was = " ".join(f"{field}={int(entry.get(field, 0))}" for field in ("Locked", "Lockable", "KeyRequired", "Plot", "OpenLockDC"))
    module.git(area, changes=True)
    module_check.in_front(entry, "OnFailToOpen", SCRIPT)
    with_variables(entry, {"AU_TOWN": key, "AU_FRONT_KEY": number, "AU_TOWN_WAS": was})
    entry |= {"Locked": gff.Byte(1), "Lockable": gff.Byte(1), "KeyRequired": gff.Byte(1), "Plot": gff.Byte(1), "OpenLockDC": gff.Byte(100)}
    spot = min(doorways.spots(module.plan, area), key=lambda one: abs(one.x - float(entry["X"])) + abs(one.y - float(entry["Y"])))
    side = partsetup.beside_door(module, area, spot)
    put_front(module, area, key, name, "home", (float(entry["X"]), float(entry["Y"]), 0, (-1.2, -1.2, 1.2, 1.2)), rent, side, number)
    called = next(iter(full_names(entry)), "") or tag or "The door"
    return f"{called} at {float(entry['X']):.0f}, {float(entry['Y']):.0f} m in {module.titles[area]} is a home for rent, {rent} gold a week. Its sign stands beside it."


def no_home(module, area, entry):
    module.git(area, changes=True)
    module_check.taken_out(entry, "OnFailToOpen", SCRIPT)
    for field, value in (part.split("=") for part in str(variables_of(entry).get("AU_TOWN_WAS", "")).split()):
        entry[field] = type(entry[field])(int(value))
    with_variables(entry, {"AU_TOWN": None, "AU_FRONT_KEY": None, "AU_TOWN_WAS": None})


def gone(module, key, kind="", most=0):
    """Takes things of a settlement away, the last ones first. kind "": all of them. most: so many"""
    those = those_of(module, key, kind)[::-1]
    for area, rows, one in those[:most or None]:
        if rows == "Creature List":
            no_clerk(module, area, one)
        elif rows == "Door List":
            no_home(module, area, one)
        else:
            its = module.git(area, changes=True)
            its["Placeable List"] = gff.List([other for other in its["Placeable List"] if other is not one])
            number = variables_of(one).get("AU_FRONT_KEY")
            for at in sorted(module.titles) if variables_of(one).get("AU_FRONT") == "home" else ():
                for door in module.git(at).get("Door List") or ():
                    if variables_of(door).get("AU_FRONT_KEY") == number:
                        no_home(module, at, door)
    return len(those[:most or None])


def off(module, key):
    """The settlement is a place like any other again. The database of the server keeps what players had"""
    gone(module, key)
    for area in sorted(module.titles):
        git = module.git(area)
        if variables_of(git).get("AU_TOWN") == key:
            module.git(area, changes=True)
            if f"{area}.are" in module.files:
                module_check.taken_out(module.root(f"{area}.are"), "OnEnter", SCRIPT, keeps=git)
                module.changed.add(f"{area}.are")
            with_variables(git, {"AU_TOWN": None})
        if any(str(one.get("Tag", "")) == f"AU_OUT_{key}" for one in git.get("WaypointList") or ()):
            module.git(area, changes=True)["WaypointList"] = gff.List([one for one in git["WaypointList"] if str(one.get("Tag", "")) != f"AU_OUT_{key}"])
    root, left = module.root(FILE), [one for one in keys(module) if one != key]
    module.changed.add(FILE)
    goods = not left and not info(module).get("AU_SITES") and "AU_BUILD_COST" not in info(module)
    with_variables(root, {"AU_TOWNS": ",".join(left) or None}, lambda name: name == f"AU_TOWN_{key}" or name.startswith(f"AU_TOWN_{key}_") or goods and name.startswith("AU_GOODS_"))
    unwired(module)


def keeps(module, on):
    root = module.root(FILE)
    module.changed.add(FILE)
    if on:
        wired(module)
    more = {}
    if on and not info(module).get("AU_CAMPAIGN") and "au_quest.ncs" in module.files:  # the library campaigns keeps the quests in it
        more["AU_CAMPAIGN"] = re.sub(r"\W", "", str(next(iter(full_names({"LocName": root.get("Mod_Name")})), "")).lower())[:16] or "world"
    with_variables(root, {"AU_TOWN_KEEPS": 1 if on else None} | more)
    unwired(module)
    return ("Where players stand, their wounds and the time of day are kept over a restart." + (" So is how far they are in their quests." if more or info(module).get("AU_CAMPAIGN") else "")) if on else "Places and the time are not kept over a restart any more."


# ---- what is told ----------------------------------------------------------------------------------------------------------------
def leaders(rules):
    who = f"{rules.seats} leaders, each called {rules.leader}" if rules.seats > 1 else f"one leader, called {rules.leader}"
    how = f"chosen by the citizens: a vote lasts {rules.days} real days, and they are in office for {rules.term}" if rules.votes else "named by a dungeon master"
    return f"{who}, {how}" + (". More than half of them have to sign what they decide" if rules.seats > 1 else "")


def told(module, key):
    rules, name, count = rules_of(module, key), name_of(module, key), lambda kind: len(those_of(module, key, kind))
    those, rents = areas_of(module, key), lambda kind: " or ".join(dict.fromkeys(str(variables_of(one).get("AU_RENT", 0)) for _, _, one in those_of(module, key, kind)))
    clerks = [f"{questing.name_of(one)} in {module.titles[area]}" for area, _, one in those_of(module, key, "clerk")]
    lines = [f"{name} is a settlement that players run. It has {', '.join(module.titles[one] for one in those) or 'no area'}.", f"- The office: {', '.join(clerks) or 'NOBODY, so nobody can join or vote'}.", f"- {leaders(rules)[:1].upper()}{leaders(rules)[1:]}.",
             f"- To become a citizen costs {rules.fee} gold. Of each sale the town gets {rules.tax} %. The treasury begins with {rules.gold} gold" + (f", and at most {rules.limit} can be taken out in a day." if rules.limit else "."),
             "- Nobody can be banished." if rules.bans < 0 else f"- {rules.bans} can be banished, and one more for each ten citizens" + (f". Whoever is in disguise gets in with Bluff or Perform against {rules.disguise}." if rules.disguise else ".")]
    for kind, one, more in (("stall", "store front", "store fronts"), ("home", "home for rent", "homes for rent")):
        if n := count(kind):
            lines.append(f"- {n} {one if n == 1 else more}, {rents(kind)} gold for each real week{', only for citizens' * bool(rules.own)}.")
    others = [word for kind, word in (("vault", "storage and a bank"), ("board", "a notice board"), ("market", "a market for goods")) if count(kind)]
    lines += [f"- Also {' and '.join(filter(None, (', '.join(others[:-1]), others[-1])))}."] if others else []
    if rules.need:
        lines.append(f"- Each real week it uses up {rules.need} gold worth of food, wood, cloth, metal and stone. It buys them for {rules.buys} % of their worth and sells them for {rules.sells} %. What is missing it buys for gold, and if there is none it decays.")
    return lines


def looked_over(module):
    """[(area or "", what is wrong)]"""
    out = []
    for key in keys(module):
        name, those = name_of(module, key), areas_of(module, key)
        if not those_of(module, key, "clerk"):
            out.append(("", f"{name} has no clerk, so nobody can become a citizen or vote there"))
        if not those:
            out.append(("", f"no area belongs to {name}, so nobody is turned away there"))
        elif rules_of(module, key).bans >= 0 and not any(str(one.get("Tag", "")) == f"AU_OUT_{key}" for area in module.titles for one in module.git(area).get("WaypointList") or ()):
            out.append((those[0], f"the waypoint AU_OUT_{key} is missing, so nobody can be sent out of {name}"))
        doors = {variables_of(one).get("AU_FRONT_KEY") for _, rows, one in those_of(module, key) if rows == "Door List"}
        signs = [variables_of(one).get("AU_FRONT_KEY") for _, _, one in those_of(module, key, "home")]
        out += [(area, f"the sign of a home in {name} has no door any more") for area, _, one in those_of(module, key, "home") if variables_of(one).get("AU_FRONT_KEY") not in doors]
        out += [("", f"a home in {name} has no sign, so nobody can rent it") for _ in doors - set(signs)]
        stalls = [variables_of(one).get("AU_FRONT_KEY") for kind in ("stall", "home") for _, _, one in those_of(module, key, kind)]
        out += [("", f"two fronts in {name} have the same AU_FRONT_KEY {one}: whoever rents one has both") for one in sorted({one for one in stalls if stalls.count(one) > 1})]
    return out
