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


TOPICS = (
    Topic("the start of the server", words(r"start-?up|loading|register(?:ing)?"), lambda part, parts: called(r"startup")(part, parts),
          "They read what was saved when the server starts, or put a portal where they stand, and vanish.", ("Those for the inventory, the recipes and the banished stay in the areas that only the server uses. Without them that comes back empty",)),
    Topic("portals", words(r"(?:planar |magic |town )?portals?(?: network)?|teleport(?:er|ation)?s?"), called(r"(?:planar )?portal", "takes one away"),
          "A player chooses among the portals that are active for them, and is there. One kind only sends, one only receives, and one does both.", ("The name of a portal is what players read in the list: give each one of its own",),
          'put a planar portal called "Millbrook" beside the temple'),
    Topic("the arena", words(r"arenas?|duels?|contests?|gladiators?"), called(r"arena|rankings? board"), "Players fight for a place in a ranking. The next two are let in at the entry, and the exit lets them out.",
          ("Entry, exit, board and four waypoints, in and out for each of the two, find the arena by its tag with a word behind it. Take the names of the tags from the arena in the demo areas, and give a second arena other ones throughout",)),
    Topic("the court", words(r"courts?|tribunals?|justice|crimes?|prisons?|jails?"), called(r"tribunal"), "Players accuse others at the board, and a trial lasts 15 minutes of play. A penalty lasts a day, a week or two weeks.",
          ("The board, the mark of the tribunal and the area itself name the same tag",), "put a tribunal board beside the judge"),
    Topic("altars and gods", words(r"altars?|gods?|deit(?:y|ies)|worship|sacrifices?|pray(?:er|ing)?s?"), called(r"altar|deities", kinds=("placeable",)),
          "A player sacrifices to their god there. A god has presence and power from 0 to 100, and may raise a believer from the dead.", (), "put a sacrificial altar in the temple"),
    Topic("where one wakes up after death", words(r"tomb ?stones?|grave ?stones?|respawn(?: points?| stones?)?|bind(?:ing)? (?:points?|stones?)"), called(r"tombstone", "keeps"),
          "A player who uses it comes back to life at this place from then on.", ("The area of the dead has to stay in the module: the way back to life begins there",), "put a tombstone beside the temple"),
    Topic("the way back to life", words(r"soul (?:gates?|guardians?)|back to life|area of the dead"), called(r"soul (?:gate|guardian|shell)", kinds=("placeable", "creature")),
          "They stand in the area of the dead. The gate brings a player back after a waiting time, for the penalty that dying costs.", ("Leave them where they are",)),
    Topic("players who are banned", words(r"bann?(?:ed|ish(?:ed|ment)?)?|soul cages?"), called(r"soul cage"), "A dungeon master catches the soul of a player with an item and puts it in here: that player can't come in any more.", ("It belongs into the area of the dungeon masters, and only there",)),
    Topic("the bodies of the dead", words(r"corpses?|bod(?:y|ies)|carcass(?:es)?"), called(r"corpse|carcass"), "Whoever dies leaves a body that others can carry away, or raise by a spell.", ("The scripts make them when somebody dies: place none by hand",)),
    Topic("places to craft", words(r"craft(?:ing)?|work ?(?:stations?|bench(?:es)?|shops?)|forges?|smith(?:y|ing)|alchemy|tailor(?:ing)?|cook(?:ing)?|carpent(?:er|ering|ry)|recipes?|trade (?:books?|skills?|system)"), called(r"work ?station|trade"),
          "Six crafts, each with a workstation of its own. The recipes are made in the game, in the area for it, and the book tells players what can be made of what.", ("A number says which craft a workstation is for: take the one for the craft, and leave the number",),
          "put a workstation for forging beside the smith"),
    Topic("changing one's things", words(r"enchant(?:ing|ment)?(?: basins?)?|mirrors?|dye(?:ing)?|basins?"), called(r"enchantment|mirror"), "The basin adds powers to the one thing that lies in it, and the two mirrors change the colors and the form of what a player wears.", (), "put an enchantment basin in the tower"),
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
          "It fills itself when it is opened, and again after six hours of the game: with gold and copies of things from a container in the inventory area. Up to 2,500 gold is each thing worth in a low one, 7,500 in a medium and 22,500 in a high one.",
          ("Its tag says which container it takes them from, and how much they may be worth: never change it", "What isn't in the container comes in no chest: put your own things there in the game"), "put a chest in the cellar"),
    Topic("scenes, light and other effects", words(r"effects?|scenes?"), called(r"~?effect"), "They are made when the server starts: a scene of several things, a wall, a light.", ()))


# The events of a module that its systems need, as the file calls them and as the toolset does
EVENTS = {"Mod_OnModLoad": "OnModuleLoad", "Mod_OnClientEntr": "OnClientEnter", "Mod_OnClientLeav": "OnClientLeave", "Mod_OnHeartbeat": "OnHeartbeat", "Mod_OnActvtItem": "OnActivateItem", "Mod_OnPlrDeath": "OnPlayerDeath",
          "Mod_OnPlrRest": "OnPlayerRest", "Mod_OnSpawnBtnDn": "OnPlayerRespawn"}


def checks(module, there):
    """What only somebody who knows this world would miss"""
    out, tags = [], {}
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
