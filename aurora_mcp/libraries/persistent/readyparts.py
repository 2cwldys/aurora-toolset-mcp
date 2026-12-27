"""What the ready parts of a module are good for. A Topic is recognized by what the scripts of a part do (ownparts.py), and not by a name: a door that keeps something in the database under a class and a number is a home for rent,
whatever it is called. A library that knows one world better puts its own topics in front, see KITS"""
import re
from collections.abc import Callable
from typing import NamedTuple

import goods
import ownparts
import partwords
from shelf import Hook

KITS = Hook("readyparts.KITS", within="use_ready_part")  # of libraries that know a ready world: Kit


class Topic(NamedTuple):
    title: str              # "homes that players rent"
    said: re.Pattern        # how people speak of it
    fits: Callable          # fits(Part, parts) -> whether it is one
    how: str                # what it does, and what is needed for it
    care: tuple = ()        # what goes wrong with it
    example: str = ""       # a sentence for use_ready_part
    makes_it: Callable = lambda part, parts: None  # makes_it(Part, parts) -> the part that has to stand there so that this one comes to be when the server starts, or None


class Kit(NamedTuple):
    title: str              # "Gigaschatten"
    known: Callable         # known(files) -> whether this module is built with it
    topics: tuple
    about: str              # what one has to know first
    checks: Callable = lambda module, parts: []  # checks(module, parts) -> [(weight, area or "", what)]


def words(text):
    return re.compile(rf"\b(?:{text})\b", re.I)


def identity(part):
    """The settings that say which one it is: ([texts], [numbers]). Only both together are one of many: "house" and 3. A number alone is a kind, such as which craft a workbench is for"""
    those = part.of("which")
    texts, numbers = ([one for one in those if one.kind == kind] for kind in ("text", "number"))
    return (texts, numbers) if texts and numbers else ([], [])


def key_of(part):
    texts, numbers = identity(part)
    return (frozenset(one.name for one in (*texts, *numbers)), frozenset((one.name, one.value) for one in texts)) if texts else None


def partners(part, parts):
    """The other parts that belong to it: the sign of a home has the same class and number as its door"""
    mine = key_of(part)
    return [other for other in parts.values() if mine and other.file != part.file and key_of(other) == mine and set(other.events.values()) != set(part.events.values())]


is_ = lambda part, *traits: all(trait in part.traits for trait in traits)
TOPICS = (
    Topic("homes that players rent", words(r"(?:rentable |rented )?(?:homes?|houses?|apartments?|flats?|quarters?|lodgings?|player housing)|rooms? (?:for rent|to rent|that [\w ]*rent)|rent(?:ed|al|able)?"),
          lambda part, parts: part.kind == "door" and bool(identity(part)[0]) and is_(part, "keeps"),
          "The door opens only for whoever has rented it, and a sign beside it takes the rent. Door and sign belong together by the same kind and number.",
          ("Each home needs a number of its own: two with the same number are one home with two doors",), "the door of the mill becomes a home for rent, 500 gold, 7 days"),
    Topic("shops that players run", words(r"(?:player|players'|players|own|rented|rentable) (?:shops?|stores?|stalls?|stands?)|(?:shops?|stores?|stalls?|stands?) (?:for|that) (?:players?|rent|[\w ]*rent)|market stalls?"),
          lambda part, parts: part.kind == "placeable" and bool(identity(part)[0]) and is_(part, "holds things", "keeps things"),
          "A player rents it at its sign, puts things into it, and others buy them there, also while the owner is away.", ("Each needs a number of its own",), "put a shop for players beside the well, 1000 gold, 14 days"),
    Topic("chests that keep what is in them", words(r"(?:storage|persistent|bank|shared|stash|store ?house) ?(?:chests?|box(?:es)?|containers?|crates?)?|(?:chests?|containers?|box(?:es)?) (?:that|which) (?:keeps?|stores?|saves?)[\w ]*"),
          lambda part, parts: part.kind == "placeable" and is_(part, "holds things", "keeps things", "kept by its tag") and "takes gold" not in part.traits,
          "What players put into it is still there after the server was started again. It is kept under the tag of the chest.", ("Two with the same tag have the same things in them, and one can overwrite the other",),
          "put a storage chest beside the innkeeper"),
    Topic("places where one gathers something", words(r"(?:ore|mineral|gem|iron|gold|silver|copper|coal|crystal) ?(?:veins?|deposits?|lodes?|rocks?)|veins?|(?:gathering|mining|resource)(?: \w+)?|(?:berry |herb )?bush(?:es)?|resources?|(?:fruit )?trees?|"
                                                     r"(?:clay|sand)(?: pits?)?"),
          lambda part, parts: part.kind == "placeable" and bool(part.of("thing")) and bool(part.of("chance")), "Players get a thing there, with a chance that is set.", ("What it gives has to be a blueprint of an item that exists",),
          "an ore vein beside the pond that gives iron ore, 40 %"),
    Topic("ways to another place", words(r"passages?|secret doors?|teleporters?|(?:magic |hidden )?ways?|portals?|ladders?|holes?"),
          lambda part, parts: part.kind in ("door", "placeable", "trigger") and bool(part.of("goal")) and is_(part, "takes one away"),
          "Whoever uses it comes out where its goal is. The goal is found by its tag, and that has to be the only one.", ("It leads one way. The way back is a second one",), "a passage beside the altar that leads to the well"),
    Topic("boards for messages", words(r"(?:message|notice|bulletin|quest) boards?|boards?"), lambda part, parts: part.kind == "placeable" and is_(part, "keeps", "kept by its tag") and "holds things" not in part.traits,
          "Players leave messages that stay.", ("All with the same tag show the same messages",), "put a message board beside the inn"),
    Topic("settings for a whole area", words(r"(?:area )?(?:settings?|marks?|ambien(?:ce|t)|weather|sky|atmosphere)"), lambda part, parts: part.kind == "placeable" and is_(part, "sets its area", "vanishes"),
          "Placed anywhere in an area, it sets something for all of it when the server starts, and vanishes. In the toolset it stays to be seen.", ("One of a kind for each area",), ""),
    Topic("treasure", words(r"treasures?|loot(?: chests?)?|treasure chests?|(?:weapon|armou?r) (?:racks?|stands?|chests?)|chests?|barrels?|crates?|bookshel(?:f|ves)"),
          lambda part, parts: part.kind == "placeable" and is_(part, "holds things", "gives things") and not part.of("thing") and not is_(part, "keeps") and "takes gold" not in part.traits,
          "It is filled when somebody opens it.", (), "put a treasure chest in the cellar"),
    Topic("seats", words(r"seats?|chairs?|benches|bench|stools?|thrones?|(?:to )?sit(?: on)?"), lambda part, parts: is_(part, "is a seat"), "Players sit down on it.", (), "put a chair beside the table"),
    Topic("rewards for getting there", words(r"rewards?|experience (?:areas?|triggers?)|explorer(?:'s)? rewards?"), lambda part, parts: part.kind == "trigger" and is_(part, "gives experience"), "Whoever walks into it gets experience.", (), ""),
    Topic("notes for whoever comes by", words(r"notes?|hints?|descriptions?"), lambda part, parts: part.kind == "trigger" and bool(part.of("text")), "Whoever walks into it reads its text.", (), ""))
SAME = tuple(frozenset(line.split()) for line in ("ore vein mineral deposit lode mine iron", "bush shrub berry herb", "tree wood log timber", "chest box trunk coffer", "grave tombstone gravestone tomb", "board sign notice message", "forge smithy smith forging anvil",
                                                  "workbench workstation station bench", "seat chair stool", "home house quarter apartment flat room lodging", "storage store keep stash", "stall shop store", "passage way portal teleporter"))


def plain(text):
    return set(goods.plain(re.sub(r"[()/:_~-]", " ", text)).split()) - {"the", "a", "an", "of", "for", "that", "player", "can", "with"}


def alike(said, name):
    """How well words fit a name: 1 for each word that is in it, less for one that means the same"""
    said, name = plain(said), plain(name)
    return sum(1 if word in name else 0.4 if any(word in same and same & name for same in SAME) else 0 for word in said) - 0.05 * len(name - said)


def kits_for(files):
    return [kit for kit in KITS if kit.known(files)]


def topics_for(files):
    return [topic for kit in kits_for(files) for topic in kit.topics] + [*TOPICS]


def sorted_out(parts, topics):
    """[(Topic, [Part])] of those that this module has, each part only in the first that it fits. And those that fit none"""
    out, rest = {}, []
    for part in parts.values():
        if topic := next((topic for topic in topics if topic.fits(part, parts)), None):
            out.setdefault(topics.index(topic), []).append(part)
        else:
            rest.append(part)
    return [(topics[n], out[n]) for n in sorted(out)], rest


def meant(order, parts, topics):
    """-> (the Part that an order means, its Topic or None, [others that could be meant]). Where another part has to stand so that it comes to be, that one is meant"""
    part, topic, others = asked_for(order, parts, topics)
    maker = topic.makes_it(part, parts) if topic else None
    return maker or part, topic, [other for other in others if other is not maker]


def asked_for(order, parts, topics):
    """The same by the words alone. Its own name comes first, then what it is good for"""
    said = partwords.bare(order.what)
    if not said:
        return None, None, []
    rows, rest = sorted_out(parts, topics)
    of = {part.file: topic for topic, those in rows for part in those}
    placed = [part for part in parts.values() if part.kind not in ("creature", "item", "store")]
    hangs = bool(order.of) or not (order.beside or order.at) or bool(words("doors?|gates?").search(said))  # a door hangs in a doorway, and stands beside nothing
    exact = [part for part in parts.values() if said.lower() in (part.code, *(name.lower() for name in part.names))]
    if exact := [part for part in exact if part.kind != "door" or hangs]:
        return exact[0], of.get(exact[0].file), exact[1:]
    topic, pool = next(((topic, those) for topic, those in rows if topic.said.search(said)), (None, []))
    if topic and words("signs?").search(said) and (signs := [other for part in pool for other in partners(part, parts)]):  # "a rent sign" is what belongs to the home
        return signs[0], topic, signs[1:]
    pool = pool or [part for part in placed if max((alike(said, name) for name in part.names), default=0) >= max(1, 0.6 * len(plain(said))) - 0.3]
    better = lambda part: (max((alike(f"{said} {order.thing}", name) for name in part.names), default=0), not part.name.startswith("~"), -len(part.name))
    pool = sorted(pool, key=better, reverse=True)
    pool = [part for part in pool if part.kind != "door" or hangs] or pool
    return (pool[0], topic or of.get(pool[0].file), pool[1:]) if pool else (None, None, [])
