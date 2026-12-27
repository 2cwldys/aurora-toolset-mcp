"""Gigaschatten: the well-known module full of tools for persistent worlds, made by Gigaschatten, its original creator, with additions by Mithreas. Nothing of it is in here. This library says in its own words what its parts are good
for, and what has to be thought of, and the library "persistent" reads the parts themselves from the module that the user has open. Thanks to all three: Gigaschatten, Mithreas and Arelith, see LICENSE.txt"""
import re

import readyparts
from readyparts import Kit, Topic, words
from shelf import Library

here = Library(__file__, "1.0", "Gigaschatten, the ready persistent world: what each of its parts does, how it is set up, and what goes wrong with it", words=r"\bgiga\s?schatten\b", needs=("persistent",))
NAME = re.compile(rb"giga\s?schatten", re.I)


def known(files):
    """A module that is built with it says so in the comments of its scripts, also when somebody has given it another name"""
    scripts = [data for name, data in files.items() if name.endswith(".nss")]
    return sum(1 for data in scripts if NAME.search(data)) > 5


def called(pattern, *traits, kinds=("placeable", "door", "trigger")):
    """Those with such a word in their name in any language that also do this"""
    said = words(pattern)
    return lambda part, parts: part.kind in kinds and any(said.search(name) for name in part.names) and all(trait in part.traits for trait in traits)


PORTAL = re.compile(r"^(?:startup: register portal|planar portal)( destination)?$", re.I)


def starts_as(part, parts):
    """The part that puts a portal into the list of all portals when the server starts. One that is placed as it is sends people away, but nobody ever finds it in the list"""
    said = [hit for name in part.names if (hit := PORTAL.match(name))]
    return next((other for other in parts.values() for name in other.names if said and name.lower() == f"startup: register portal{(said[0][1] or '').lower()}"), None)


TOPICS = (
    Topic("portals", words(r"(?:planar |magic |town )?portals?(?: network)?|teleport(?:er|ation)?s?"), lambda part, parts: called(r"(?:planar )?portal", "takes one away")(part, parts) or called(r"startup: register portal")(part, parts),
          "A player uses a portal once to make it theirs. From then on it is in their list at every other portal, and they choose where to go. One kind only sends, one only receives, and one does both.",
          ("The list shows the name of the area that a portal stands in, not that of the portal, and whose it is counts for the whole area: put one in each area",
           "What is put down is the part that makes the portal when the server starts. A portal placed by itself sends people away, and is in nobody's list. Only the kind that just sends is placed as it is",
           "Dungeon masters see all portals"), "put a planar portal beside the temple", starts_as),
    Topic("the start of the server", words(r"start-?up|loading|register(?:ing)?"), lambda part, parts: called(r"startup")(part, parts),
          "They read what was saved when the server starts, and vanish.", ("Those for the inventory, the recipes and the banished stay in the areas that only the server uses. Without them that comes back empty",)),
    Topic("the arena", words(r"arenas?|duels?|contests?|gladiators?"), called(r"arena|rankings? board"), "Players sign up at the board, eleven at most. Two neighbors in the ranking fight, from the last place up to the first, for up to 4 minutes. Then the one with more of their life left wins, and has the better place.",
          ("It needs eight things: the arena itself, its entry, exit and board, and four waypoints, in and out for each of the two. All are blueprints of the module, and their tags fit each other as they are. The demo areas have no arena",
           "A second arena needs another tag throughout: each of the eight begins with that of the arena", "The ranking is gone when the server starts again")),
    Topic("the court", words(r"courts?|tribunals?|justice|crimes?|prisons?|jails?"), called(r"tribunal"), "A player accuses another at the board, all others judge, and after 15 minutes the trial is over. Whoever loses is banned from the areas of that court, for up to a day, a week or two weeks of real time.",
          ("The board, the mark of the tribunal and the area itself name the same tag",), "put a tribunal board beside the judge"),
    Topic("altars and gods", words(r"altars?|gods?|deit(?:y|ies)|worship|sacrifices?|pray(?:er|ing)?s?"), called(r"altar|deities", kinds=("placeable",)),
          "A player sacrifices to their god there. Each 100 gold raise the presence of the god by 1, up to 100. The more presence, the likelier a prayer is heard, or a believer is raised from the dead.",
          ("Presence falls by 1 on each day of the game, and below 10 the power of the god goes to nothing: a god whom nobody gives anything does nothing",), "put a sacrificial altar in the temple"),
    Topic("where one wakes up after death", words(r"tomb ?stones?|grave ?stones?|respawn(?: points?| stones?)?|bind(?:ing)? (?:points?|stones?)"), called(r"tombstone", "keeps"),
          "A player who uses it comes back to life at this place from then on.", ("The area of the dead has to stay in the module: the way back to life begins there",), "put a tombstone beside the temple"),
    Topic("the way back to life", words(r"soul (?:gates?|guardians?)|back to life|area of the dead"), called(r"soul (?:gate|guardian|shell)", kinds=("placeable", "creature")),
          "They stand in the area of the dead. The gate brings a player back to where they last used a tombstone. That costs experience for each level: 50 up to level 10, 100 up to 20, 200 above, and can cost a level.",
          ("Leave them where they are", "A waiting time counts only if the module has one set")),
    Topic("players who are banned", words(r"bann?(?:ed|ish(?:ed|ment)?)?|soul cages?"), called(r"soul cage"), "A dungeon master catches the soul of a player with an item and puts it in here: that player can't come in any more.", ("It belongs into the area of the dungeon masters, and only there",)),
    Topic("the bodies of the dead", words(r"corpses?|bod(?:y|ies)|carcass(?:es)?"), called(r"corpse|carcass"), "Whoever dies leaves a body that others can carry away, or raise by a spell.", ("The scripts make them when somebody dies: place none by hand",)),
    Topic("places to craft", words(r"craft(?:ing)?|work ?(?:stations?|bench(?:es)?|shops?)|forges?|smith(?:y|ing)|alchemy|tailor(?:ing)?|cook(?:ing)?|carpent(?:er|ering|ry)|recipes?|trade (?:books?|skills?|system)"), called(r"work ?station|trade"),
          "Six crafts, each with a workstation of its own. The recipes are made in the game, in the area for it, and the book tells players what can be made of what.", ("A number says which craft a workstation is for: take the one for the craft, and leave the number",),
          "put a workstation for forging beside the smith"),
    Topic("changing one's things", words(r"enchant(?:ing|ment)?(?: basins?)?|mirrors?|dye(?:ing)?|basins?"), called(r"enchantment|mirror"), "The basin adds a power to the one thing that lies in it, for as much gold as the thing is worth more by it, and the two mirrors change the colors and the form of what a player wears.",
          ("The basin can destroy the thing: the more it is worth, the likelier, and from 10,000 gold on always. It says the chance before",), "put an enchantment basin in the tower"),
    Topic("what buys and what destroys things", words(r"gem scales|scales|trash|rubbish|garbage"), called(r"gem scales|trash"), "The scales pay half of its worth for each gem that is put in. The trash barrel destroys what is put in.", ()),
    Topic("the needs of the body", words(r"wells?|drink(?:ing)?|kegs?|hunger|thirst|tired(?:ness)?"), called(r"well|drink|keg"), "Players get hungry, thirsty and tired, and drink here.",
          ("The quality of the water is a percentage: 80 makes one in five who drink ill",), "put a well in the village"),
    Topic("furniture that players put up", words(r"fixtures?|furniture"), called(r"fixture|tent|putrid|void\w*"), "A player puts it up from the inventory, and takes it along again. It is saved with its area.", ("Give players the item for it. One that is placed in the toolset belongs to nobody",)),
    Topic("the weather, sky and light of an area", words(r"ambien(?:ce|t)|weather|sky|fog|atmosphere|moods?"), called(r"ambience", "sets its area"), "Placed anywhere in an area, it gives it the sky, fog, light and weather of a kind of place, and they change with the hours.",
          ("One for each area. Four switches say what of it counts, 1 is on: sky, fog, light, weather",), "put an ambience for a forest in the Old Wood"),
    Topic("the rules of an area", words(r"area (?:settings?|rules?)|pvp|always rest|explore map"), called(r"area setting"),
          "Placed anywhere in an area, it shows the map, allows fights between players or rest everywhere, or turns off one of the systems there, such as hunger, teleport or remembering where somebody was.",
          ("Its tag is what it does: never change it",), "put an area setting for PvP in the arena"),
    Topic("treasure by its worth", words(r"treasures?|loot|(?:weapon|armou?r) (?:racks?|shrines?|lockers?)|chests?|barrels?|crates?|book ?(?:shel(?:f|ves)|piles?)"), called(r"chest|barrel|crate|book|rack|locker|shrine", "gives things"),
          "It fills itself when it is opened, and again after six hours of the game if it is empty: with gold, and with copies of things from a container in the inventory area. A low one gives up to 2 things worth up to 2,500 gold each, a medium one 3 up to 7,500, a high one 4 up to 22,500.",
          ("Its tag says which container it takes them from, and how much they may be worth: never change it", "What isn't in the container comes in no chest: put your own things there in the game", "Whoever breaks it open instead gets only the gold"), "put a chest in the cellar"),
    Topic("scenes, light and other effects", words(r"effects?|scenes?"), called(r"~?effect"), "They are made when the server starts: a scene of several things, a wall, a light.", ()))


# The events of a module that its systems need, as the file calls them and as the toolset does
EVENTS = {"Mod_OnModLoad": "OnModuleLoad", "Mod_OnClientEntr": "OnClientEnter", "Mod_OnClientLeav": "OnClientLeave", "Mod_OnHeartbeat": "OnHeartbeat", "Mod_OnActvtItem": "OnActivateItem", "Mod_OnPlrDeath": "OnPlayerDeath",
          "Mod_OnPlrRest": "OnPlayerRest", "Mod_OnSpawnBtnDn": "OnPlayerRespawn"}


def checks(module, there):
    """What only somebody who knows this world would miss"""
    out, tags = [], {}
    for one in there:
        if any(name.lower() in ("planar portal", "planar portal destination") for name in one.part.names):
            out.append((3, one.area, f"{one.named} in {module.titles[one.area]} is in nobody's list, so no player can go there: only its part for the start of the server puts it in. Take it away, and say \"put a planar portal\" at that place"))
    for area in sorted(module.titles):
        if f"{area}.are" in module.files:
            tags.setdefault(str(module.root(f"{area}.are").get("Tag") or ""), []).append(area)
    for tag, those in tags.items():
        if len(those) > 1:
            out.append((3, those[1], f"{' and '.join(module.titles[one] for one in those[:4])} have the same tag {tag}. What is saved for one of them, such as its encounters and portals, comes back in the other: give each a tag of its own"))
    ifo = module.root("module.ifo") if "module.ifo" in module.files else {}
    empty = [name for event, name in EVENTS.items() if ifo and not str(ifo.get(event) or "")]
    if empty:
        out.append((3, "", f"The module runs nothing at {', '.join(empty)}. Its systems need all of these events: take the scripts from the module that you began with"))
    return out


readyparts.KITS.append(Kit("Gigaschatten", known, TOPICS, "a whole persistent world to build in, made by Gigaschatten, with additions by Mithreas. Begin with its module and add your areas: its own areas for the server, the dead, the inventory and the recipes "
                           "stay in it. Each new area needs the two scripts that the others have (\"make the area ... ready\") and a tag of its own", checks))
