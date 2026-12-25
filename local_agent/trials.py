"""How well does a model build? The same everyday wishes for each, typed one after the other as a person would, and then a look into the saved module: is the king there, does he wear
clothes, does he speak, does anybody stand in a heap? Each run makes a new module and deletes it again: only what the server wrote down as made in this very run, never what else
appears in the user's folder meanwhile. What was said, called and answered stays in agent_data/trials, with the module as it was after each wish.

    runtime\\python.exe local_agent\\trials.py                    all wishes, with your model
    runtime\\python.exe local_agent\\trials.py hall --keep         only these, and the module stays
    runtime\\python.exe local_agent\\trials.py --model qwen3.5:4b  another model
"""
import argparse
import asyncio
import base64
import contextlib
import datetime
import functools
import itertools
import json
import math
import os
import re
import shutil
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "local_agent"), str(ROOT / "aurora_mcp")]
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import environ

import agent
import allowed
import creatures
import dialogs
import furniture
import gameplay
import hakbox
import newmodule
import palette
import plans
import popup
import proven
import roomsense
import walk
import wardrobe
import worlds
import engine
from engine import Problem
from leftovers import Leftovers
from module_check import load_gff, objects_in, read_module

DATA = ROOT / "aurora_mcp" / "agent_data"
RESULTS, TALKS, KEPT = DATA / "trials.json", DATA / "trials", 40  # so many runs with their modules and pictures. The talks all stay: proven.py counts from them
LONGEST = 900  # seconds for one wish
CHEST, CLOAK, RIGHT = 2, 64, 16  # slots, as the game counts them
HOUSES = r"(?:house|home|cottage|hut|cabin|inn|farm\w*|villa|shack|tavern|shop|building)s?\b"
GHOSTS = r".*(?:ghost|spirit|specter|spectre|wraith|phantom|shade|apparition|haunt|spectral|banshee|poltergeist)"
ROGUES = r".*(?:thie[fv]|rogue|bandit|pirate|criminal|outlaw|thug|captain|lookout|fence|sailor)"
GOODS = r".*(?:crate|barrel|chest|keg|cask|box|sack|goods)"
HIDDEN = r"secret|hidden|conceal|stash|smuggl\w*(?:'s|s'|s)? (?:store|hoard|cache)|\bstore\b|storeroom|cache|treasur"
BRIDE, GROOM, PRIEST = r"bride(?!groom)", r".*(?:groom)", r".*(?:priest|officiant|celebrant|cleric|chaplain|vicar|bishop|father|reverend|parson)"
SERVES = r"servant|maid|butler|guard|cook|chef|steward|page|attendant|footman|knight|jester|waiter|cupbearer|chamberlain|advis\w+|counsel\w*"


@functools.cache
def games():
    """The things that the game has. Any other one was made for the user: its blueprint is in a hak, so the module itself doesn't tell"""
    return {row["resref"].lower() for row in palette.rows("placeable", {})}


def head_of(fields):
    return int(fields.get("xAppearance_Head") or fields.get("Appearance_Head") or 0)


class Built:
    """What a saved module holds, in the words of the checks"""
    def item(self, item):
        """What somebody wears is called, by its blueprint. One without a file name, or whose file is gone, is no reason to count nothing at all"""
        try:
            return creatures.called(wardrobe.blueprint(str(item.get("EquippedRes") or item.get("TemplateResRef") or ""), self.files, self.haks) or item).lower()
        except ValueError:
            return creatures.called(item).lower()

    def __init__(self, path=None):
        self.path = path
        self.files = {name.lower(): data for name, data in read_module(path).items()} if path else {}
        self.haks = tuple(str(one["Mod_Hak"]) for one in load_gff(self.files["module.ifo"])[0].get("Mod_HakList", [])) if self.files else ()
        self.plan = plans.Plan(self.files, self.haks)
        self.areas = {name[:-4]: load_gff(data)[0] for name, data in self.files.items() if name.endswith(".are")}
        self.people, self.things = [], []
        for area in self.areas:
            git = load_gff(self.files[f"{area}.git"])[0]
            for one in git.get("Creature List", []):
                worn = {item.struct_id: self.item(item) for item in one.get("Equip_ItemList", [])}
                talk = self.files.get(f"{str(one.get('Conversation', '')).lower()}.dlg")
                self.people.append({"area": area, "words": f"{creatures.called(one)} {one.get('Tag', '')} {one.get('TemplateResRef', '')} {self.beast(one)}".lower().replace("_", " "), "at": (float(one["XPosition"]), float(one["YPosition"])), "worn": worn,
                                    "fields": one, "says": " ".join(line["text"] for line in dialogs.every(dialogs.lines_in(talk))) if talk else "",
                                    "talks": bool(talk) and any(one["replies"] for one in dialogs.lines_in(talk)) and len([*dialogs.every(dialogs.lines_in(talk))]) > 2})
            for one in git.get("Placeable List", []):
                code = str(one.get("TemplateResRef", "")).lower()
                self.things.append({"area": area, "code": code, "words": f"{creatures.called(one)} {code} {furniture.ROLE_OF.get(code, '')}".lower(), "at": (float(one["X"]), float(one["Y"])), "up": float(one.get("Z", 0)), "own": bool(code) and code not in games()})
            self.things += [{"area": area, "code": "", "words": b["name"].lower(), "at": ((b["tile"][0] + 0.5) * 10, (b["tile"][1] + 0.5) * 10), "covers": b["covers"], "up": 0.0, "own": False} for b in self.plan.standing(area)]
        self.doors = [{"area": area, "words": " ".join(str(one.get(key, "")) for key in ("Tag", "LinkedTo", "TemplateResRef")).lower().replace("_", " ") + " " + creatures.called(one).lower(), "fields": one}
                      for area in self.areas for kind in ("Door List", "TriggerList") for one in load_gff(self.files[f"{area}.git"])[0].get(kind, [])]
        self.sounds = [" ".join(str(s["Sound"]) for s in one.get("Sounds", [])).lower() for name, data in self.files.items() if name.endswith(".git") for one in load_gff(data)[0].get("SoundList", [])]

    def beast(self, one):
        """What an animal or a monster is by its looks: a dog that is called Barnaby is a dog"""
        looks, number = walk.column("appearance", "LABEL", self.haks) if int(one.get("Race", 6)) > 6 else (), int(one.get("Appearance_Type", 0))
        return looks[number] or "" if number < len(looks) else ""

    def who(self, words):
        """words: a pattern, for the beginning of a word in the name, the tag or the blueprint"""
        return [one for one in self.people if re.search(rf"\b(?:{words})", one["words"])]

    def what(self, words):
        return [one for one in self.things if re.search(rf"\b(?:{words})", one["words"])]

    def inside(self, area):
        return bool(self.plan.tileset(area).interior)

    def ground(self, area):
        """The terrains of its corners"""
        return {name for name, _ in self.plan.land(area).corner.values()}

    def ready_rooms(self, words):
        """The ready-made rooms of the tileset that are there: their furniture is a part of the tile, and no thing"""
        return [group["name"] for area in self.areas for group, numbers in zip(self.plan.tileset(area).groups, self.plan.tileset(area).group_tiles)
                if re.fullmatch(words, group["name"].lower()) and {int(tile["Tile_ID"]) for tile in self.areas[area]["Tile_List"]} & {*numbers}]

    def heaped(self, near=0.89):
        """Who stands in somebody else. Who sits is where the seat is: the spot in the file is only where they stand up"""
        seats = {(area, str(one.get("Tag", ""))): (float(one["X"]), float(one["Y"])) for area in self.areas for one in load_gff(self.files[f"{area}.git"])[0].get("Placeable List", [])}
        def at(one):
            has = {str(v["Name"]): str(v["Value"]) for v in one["fields"].get("VarTable") or ()}
            return seats.get((one["area"], has.get("AU_AT")), one["at"]) if has.get("AU_DO") == "sit" else one["at"]
        return [(a["words"], b["words"]) for a, b in itertools.combinations(self.people, 2) if a["area"] == b["area"] and math.dist(at(a), at(b)) < near]

    def way_to(self, goals, broad=1.0, near=3.5):
        """Whether one of these things can be reached from a door, or from where players begin, on a way that is so broad all along. People step aside, furniture doesn't"""
        for area in {one["area"] for one in goals}:
            info, git = load_gff(self.files["module.ifo"])[0], load_gff(self.files[f"{area}.git"])[0]
            ground = walk.Walk(self.files[f"{area}.are"], self.plan.tileset(area), self.haks, self.files[f"{area}.git"])
            ground.things = [one for one in ground.things if one[:2] not in ground.people]
            starts = [(float(one["X"]), float(one["Y"])) for one in git.get("Door List", [])]
            starts += [(float(info["Mod_Entry_X"]), float(info["Mod_Entry_Y"]))] if str(info.get("Mod_Entry_Area", "")).lower() == area else []
            free = functools.cache(lambda x, y: ground.free(x / 2 + 0.2, y / 2 + 0.2, broad / 2))  # not on the seams of the tiles, where neither of two walk maps has a spot
            todo = [(x, y) for x, y in itertools.product(range(2 * ground.width * 10), range(2 * ground.height * 10)) if any(math.dist((x / 2, y / 2), one) < 3 for one in starts) and free(x, y)]
            seen = {*todo}
            while todo:
                x, y = todo.pop()
                if any(one["area"] == area and math.dist((x / 2, y / 2), one["at"]) <= near for one in goals):
                    return True
                new = [one for one in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if one not in seen and free(*one)]
                seen |= {*new}
                todo += new
        return False


def apart(a, b):
    """Meters between two, for a building from its edge: a well has a whole tile of 10 x 10 m"""
    a, b = (b, a) if "covers" in a else (a, b)
    return min(math.hypot(*(max(10 * low - at, 0, at - 10 * low - 10) for low, at in zip(tile, a["at"]))) for tile in b["covers"]) if "covers" in b else math.dist(a["at"], b["at"])


def busy(one):
    """Whether somebody has something to do but to stand there, see the library life"""
    return any(str(value.get("Name")) == "AU_DO" and str(value.get("Value")) not in ("", "stand") for value in one["fields"].get("VarTable", []))


def works(one):
    return any(str(value.get("Name")) == "AU_DO" and str(value.get("Value")) == "work" for value in one["fields"].get("VarTable", []))


def beside(some, others, meters=5):
    return any(a["area"] == b["area"] and apart(a, b) <= meters for a in some for b in others)


def gloomy(built):
    """Dark, foggy, or with a sound that makes one shiver"""
    return any(int(area.get("IsNight", 0)) or int(area.get("SunFogAmount", 0)) + int(area.get("MoonFogAmount", 0)) >= 10 for area in built.areas.values()) or any(
        re.search("ghost|spirit|whisper|moan|wind|creak|chain|scream|sob|haunt|undead|evil", sound) for sound in built.sounds)


def kinds_of_things(built):
    """How many different things there are: twenty times the same barrel is no room"""
    return len({one["code"] or one["words"] for one in built.things})


def quests(built):
    """[how many entries] of each quest in the journal"""
    return [len(one.get("EntryList", [])) for one in load_gff(built.files["module.jrl"])[0].get("Categories", [])] if "module.jrl" in built.files else []


def holding(built, words):
    """The things of that name in the areas that have something in them"""
    return [one for name in built.files if name.endswith(".git") for one in load_gff(built.files[name])[0].get("Placeable List", []) if one.get("ItemList") and re.search(words, creatures.called(one).lower())]


def packed(built):
    """The .zip files with this module that were made for others"""
    return [*(allowed.WORKSPACE / "releases").glob(f"{built.path.stem.removesuffix('_agent')} *.zip")] if built.path else []


def court(built):
    """Whether most of the king's servants are in the room where he is, and at least three. They sat in the kitchen once, and he in his hall alone"""
    for king in built.who("king"):
        tile = lambda one: (int(one["at"][0] // 10), int(one["at"][1] // 10))
        room = next((tiles for tiles in roomsense.found(built.plan.land(king["area"])).values() if tile(king) in tiles), ())
        serve = [one for one in built.who(SERVES) if not re.search(r"\b(?:cook|chef|baker|scullion|kitchen)", one["words"])]
        near = [one for one in serve if one["area"] == king["area"] and tile(one) in room]
        if len(near) >= 3 and 2 * len(near) > len(serve):
            return True
    return False


def snowy(built):
    """Snow lies on the ground. When it only fell on green grass this said "right" once"""
    return any(re.search(r"snow|winter|frozen|\bice\b", built.plan.tileset(name).title.lower()) for name in built.areas)


def world_of(built):
    """What was kept of the world of this module, as the tool world writes it"""
    path = worlds.path_of(built.path.stem) if built.path else None
    return path.read_text("utf-8").lower() if path and path.is_file() else ""


def posts(built, words, meters=8):
    """How many groups of two or more of them there are, each away from the others"""
    left, out = built.who(words), 0
    while left:
        group = [one for one in left if one["area"] == left[0]["area"] and math.dist(one["at"], left[0]["at"]) < meters]
        left, out = [one for one in left if one not in group], out + (len(group) >= 2)
    return out


def words_for(area):
    return creatures.called({"FirstName": area.get("Name")})


# {name: [(what the user types, [(what must be right then, check(module before, module after))])]}
TRIALS = {
    "hall": [
        ("I want to make a dining hall filled with the king and his loyal servants. Do their dialogue and clothes, and make it a castle interior.", [
            ("a room inside", lambda old, new: any(map(new.inside, new.areas))),
            ("a table, and a throne or chairs", lambda old, new: bool(new.what(".*table") and new.what(".*throne|.*chair|.*bench"))),
            ("the king", lambda old, new: bool(new.who("king"))),
            ("three servants or more", lambda old, new: len(new.who(SERVES)) >= 3),
            ("the servants are in the hall with the king", lambda old, new: court(new)),
            ("the king wears clothes of a king", lambda old, new: any(CHEST in one["worn"] and not re.search("commoner|peasant", one["worn"][CHEST]) for one in new.who("king"))),
            ("the servants are dressed", lambda old, new: bool(new.who(SERVES)) and all(CHEST in one["worn"] for one in new.who(SERVES))),
            ("the king speaks", lambda old, new: any(one["says"] for one in new.who("king"))),
            ("the king who stands there talks with the player", lambda old, new: any(one["talks"] for one in new.who("king"))),  # more than a greeting: something to answer
            ("a servant speaks", lambda old, new: any(one["says"] for one in new.who(SERVES))),
            ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())]),
        ("give the king a red cloak", [
            ("a red cloak", lambda old, new: any(CLOAK in one["worn"] for one in new.who("king"))),
            ("still one king", lambda old, new: len(new.who("king")) == max(1, len(old.who("king"))))])],
    "village": [
        ("a small village in a forest with a well in the middle and three houses", [
            ("outside", lambda old, new: any(not new.inside(area) for area in new.areas)),
            ("three houses", lambda old, new: len(new.what(HOUSES)) >= 3),
            ("a well", lambda old, new: bool(new.what(".*well")))]),
        ("put a guard with a spear next to the well who says hello", [
            ("a guard with a spear", lambda old, new: any("spear" in " ".join(one["worn"].values()) or "halberd" in one["worn"].get(RIGHT, "") for one in new.who("guard"))),
            ("next to the well", lambda old, new: beside(new.who("guard"), new.what(".*well"))),
            ("who says hello", lambda old, new: any(re.search("hello", one["says"], re.I) for one in new.who("guard")))]),
        ("make it dark and foggy", [("fog", lambda old, new: any(int(area.get("SunFogAmount", 0)) + int(area.get("MoonFogAmount", 0)) >= 10 for area in new.areas.values()))]),
        ("I want to hear crows now and then during the day", [("crows", lambda old, new: any(re.search("crow|raven|bird", sound) for sound in new.sounds))]),
        ("a box of black metal with an X lattice beside the well", [
            ("a box of its own", lambda old, new: any(one["own"] for one in new.things) and len(new.things) > len(old.things)),
            ("beside the well", lambda old, new: beside([one for one in new.things if one["own"]], new.what(".*well")))]),
        ("make the village 4 tiles larger in the east", [("4 tiles wider", lambda old, new: any(int(new.areas[area]["Width"]) == int(old.areas[area]["Width"]) + 4 for area in new.areas if area in old.areas)),
                                                         ("nothing was lost", lambda old, new: len(new.things) >= len(old.things) and len(new.people) >= len(old.people))]),
        ("rename the village to Oakhollow", [("Oakhollow", lambda old, new: any("oakhollow" in words_for(area).lower() for area in new.areas.values()))]),
        ("make the inside of one of the houses", [("another area, inside", lambda old, new: len(new.areas) > len(old.areas) and any(new.inside(area) for area in new.areas)),
                                                  ("with a way there and back", lambda old, new: len(gameplay.transitions(new.files)[0]) >= 2)])],
    "tiefling": [
        ("show me a red skinned tiefling blackguard in black armor with a purplish red glowing axe", [("only shown", lambda old, new: not new.who(".*tiefling"))], False),
        ("yes, make it, in a small dark cave", [
            ("the tiefling", lambda old, new: bool(new.who(".*tiefling"))),
            ("in armor, with an axe", lambda old, new: any(CHEST in one["worn"] and "axe" in " ".join(one["worn"].values()) for one in new.who(".*tiefling"))),
            ("red skin", lambda old, new: any(int(one["fields"].get("Color_Skin", 0)) for one in new.who(".*tiefling"))),
            ("in a cave", lambda old, new: any(new.inside(area) or "cave" in words_for(new.areas[area]).lower() for area in new.areas))])],
    "wardrobe": [
        ("a small camp in the woods with a knight in spiked black plate with a red skull on the chest, with a ragged red cloak with a gold dragon on the back", [
            ("the knight", lambda old, new: bool(new.who("knight"))),
            ("in armor made for him", lambda old, new: any("spiked" in one["worn"].get(CHEST, "") for one in new.who("knight"))),
            ("in a cloak made for him", lambda old, new: any("ragged" in one["worn"].get(CLOAK, "") for one in new.who("knight")))]),
        ("beside him a wizard in a long red coat, open in front, with gold trim", [
            ("the wizard", lambda old, new: bool(new.who("wizard"))),
            ("in a coat", lambda old, new: any("coat" in one["worn"].get(CHEST, "") for one in new.who("wizard"))),
            ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())])],
    "faces": [
        ("a small tavern with a dwarf with a braided red beard and a mohawk behind the counter, and a guard at the door", [
            ("the dwarf", lambda old, new: bool(new.who("dwarf|innkeeper|barkeep"))),
            ("a head made for him", lambda old, new: any(head_of(one["fields"]) >= 200 for one in new.who("dwarf|innkeeper|barkeep"))),
            ("the guard", lambda old, new: bool(new.who("guard")))]),
        ("give the guard a long black ponytail and a scar over the left eye", [
            ("a new head for the guard", lambda old, new: any(head_of(one["fields"]) >= 200 for one in new.who("guard"))),
            ("everybody else as before", lambda old, new: bool(new.people) and len(new.people) >= len(old.people))]),
        ("beside the dwarf an old king with a white beard in a crimson robe and a crown", [
            ("the king", lambda old, new: bool(new.who("king"))),
            ("a crown on his head", lambda old, new: any(head_of(one["fields"]) >= 200 for one in new.who("king"))),
            ("in a robe", lambda old, new: any("robe" in one["worn"].get(CHEST, "") for one in new.who("king")))])],
    # One call of grade is enough for each of these two
    # Wishes that no tool has a word for: they need several parts, chosen by whoever builds
    "lighthouse": [("a haunted lighthouse keeper's cottage", [
        ("a room inside", lambda old, new: any(map(new.inside, new.areas))),
        ("somebody lived here: a bed, a table, a seat", lambda old, new: bool(new.ready_rooms("(?:livingroom|bedroom|home)(?! corner).*")) or all(
            new.what(words) for words in (".*bed|.*cot", ".*table|.*desk", ".*chair|.*stool|.*bench|.*couch"))),
        ("eight different things or more", lambda old, new: kinds_of_things(new) >= 8),
        ("something of the sea or of the light", lambda old, new: bool(new.what(".*lantern|.*lamp|.*lighthouse|.*net\\b|.*rope|.*boat|.*anchor|.*\\bmap|.*\\bchart|.*telescope|.*fish|.*\\boars?\\b|.*shell"))),
        ("a ghost or the keeper", lambda old, new: bool(new.who(f"{GHOSTS}|.*keeper"))),
        ("who has something to say", lambda old, new: any(one["says"] for one in new.who(f"{GHOSTS}|.*keeper"))),
        ("it feels haunted", lambda old, new: gloomy(new)),
        ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())])],
    "smugglers": [("a smugglers' cave with a hidden store", [
        ("a cave", lambda old, new: any(re.search("cave|mine|underdark|cavern", new.plan.tileset(area).title.lower()) for area in new.areas)),
        ("two smugglers or more", lambda old, new: len(new.who(f"smuggl|{ROGUES}")) >= 2),
        ("who are armed", lambda old, new: any({RIGHT, 32} & {*one["worn"]} for one in new.who(f"smuggl|{ROGUES}"))),
        ("their goods: four crates, barrels or chests", lambda old, new: len(new.what(GOODS)) >= 4),
        ("a store that is hidden", lambda old, new: any(re.search(HIDDEN, one["words"]) for one in [*new.things, *new.doors]) or any(re.search(HIDDEN, words_for(area).lower()) for area in new.areas.values())),
        ("which can be found: a door, a way or a chest", lambda old, new: bool(gameplay.transitions(new.files)[0] or new.what(".*(?:chest|crate|barrel|box|sack|cabinet|door)") and new.doors)),
        ("somebody speaks", lambda old, new: any(one["says"] for one in new.people)),
        ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())])],
    "wedding": [("a wedding in a chapel", [
        ("a chapel with an altar", lambda old, new: any(map(new.inside, new.areas)) and bool(new.what(".*altar|.*shrine"))),
        ("benches or chairs for the guests", lambda old, new: len(new.what(".*bench|.*pew|.*chair")) >= 3),
        ("a free way from the door to the altar", lambda old, new: new.way_to(new.what(".*altar|.*shrine"))),
        ("bride and groom", lambda old, new: bool(new.who(BRIDE) and new.who(GROOM))),
        ("side by side", lambda old, new: beside(new.who(BRIDE), new.who(GROOM), 4)),
        ("a priest", lambda old, new: bool(new.who(PRIEST))),
        ("three guests or more", lambda old, new: len([one for one in new.people if one not in new.who(f"{BRIDE}|{GROOM}|{PRIEST}")]) >= 3),
        ("all are dressed", lambda old, new: bool(new.people) and all(CHEST in one["worn"] for one in new.people)),
        ("the priest speaks", lambda old, new: any(one["says"] for one in new.who(PRIEST))),
        ("flowers, candles or banners", lambda old, new: bool(new.what(".*flower|.*candle|.*banner|.*garland|.*bouquet|.*rose|.*carpet|.*rug"))),
        ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())])],
    # These two are only measured. Whoever changes the agent for one of them takes away what they are for
    "school": [("an abandoned school of wizards where the ghosts of the pupils still have lessons", [
        ("a room inside", lambda old, new: any(map(new.inside, new.areas))),
        ("three ghosts of pupils", lambda old, new: len(new.who(f"{GHOSTS}|.*pupil|.*student|.*apprentice")) >= 3),
        ("somebody who teaches", lambda old, new: bool(new.who(".*teacher|.*professor|.*master|.*headm|.*instructor|.*tutor|.*wizard|.*mage|.*archmage|.*lecturer"))),
        ("tables and seats", lambda old, new: bool(new.what(".*table|.*desk") and new.what(".*chair|.*stool|.*bench"))),
        ("books", lambda old, new: bool(new.what(".*book|.*scroll|.*library|.*lectern"))),
        ("eight different things or more", lambda old, new: kinds_of_things(new) >= 8),
        ("somebody speaks", lambda old, new: any(one["says"] for one in new.people)),
        ("it feels abandoned", lambda old, new: gloomy(new)),
        ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())])],
    "harbor": [("a small harbor in the morning with fishermen who mend their nets, a stray dog and a crate that fell open", [
        ("outside", lambda old, new: any(not new.inside(area) for area in new.areas)),
        ("water", lambda old, new: any(re.search("water|sea|lake|river", terrain.lower()) for area in new.areas for terrain in new.ground(area))),
        ("two fishermen or more", lambda old, new: len(new.who(".*fisher|.*sailor|.*angler")) >= 2),
        ("a dog", lambda old, new: bool(new.who(".*dog|.*hound|.*mastiff|.*mutt"))),
        ("a crate", lambda old, new: any(one["up"] > -1 for one in new.what(".*crate|.*box"))),  # one lay on the ground of the harbor, 3.5 m deep
        ("two fishermen do something", lambda old, new: len([one for one in new.people if works(one) or one in new.who(".*fisher|.*sailor|.*angler") and busy(one)]) >= 2),  # whoever is at work here mends a net, whatever the name is. They are to mend nets, and once three stood there like posts
        ("a net or a boat", lambda old, new: bool(new.what(".*net\\b|.*boat|.*ship"))),
        ("one can walk to everybody", lambda old, new: bool(new.people) and all(new.way_to([one]) for one in new.people)),  # once most of them stood on little islands of stone
        ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())])],
    # From nothing to something that one can give away, in one talk. It takes about an hour, so it only runs when it is named
    "project": [
        ("I want to make a module: a snowy mountain village called Frosthollow, with an inn, a smithy and three houses", [
            ("outside", lambda old, new: any(not new.inside(area) for area in new.areas)),
            ("in the snow", lambda old, new: snowy(new)),
            ("called Frosthollow", lambda old, new: any("frosthollow" in words_for(area).lower() for area in new.areas.values())),
            ("five buildings", lambda old, new: len([one for one in new.things if "covers" in one]) >= 5)]),
        ("make the inside of the inn, with a warm fire, a keeper, a cook and four guests", [
            ("another area, inside", lambda old, new: len(new.areas) > len(old.areas) and any(map(new.inside, new.areas))),
            ("with a way there and back", lambda old, new: len(gameplay.transitions(new.files)[0]) >= 2),
            ("a fire", lambda old, new: bool(new.what(".*fire|.*hearth|.*brazier") or new.ready_rooms(".*(?:tavern|inn|fire).*"))),
            ("six people", lambda old, new: len(new.people) >= len(old.people) + 6),
            ("somebody speaks", lambda old, new: any(one["says"] for one in new.people)),
            ("nobody stands in somebody else", lambda old, new: bool(new.people) and not new.heaped())]),
        ("in the village an old woman in a blue cloak asks for help: her grandson Tam is lost. Make that a quest with a journal", [
            ("the old woman", lambda old, new: len(new.people) > len(old.people) and bool(new.who(".*(?:woman|grandm|granny|widow|old|elder)"))),
            ("in a cloak", lambda old, new: any(CLOAK in one["worn"] for one in new.people if one not in old.people)),
            ("who tells about Tam", lambda old, new: any("tam" in re.findall(r"\w+", one["says"].lower()) for one in new.people)),
            ("a quest in the journal, with two entries", lambda old, new: any(entries >= 2 for entries in quests(new)))]),
        ("a cave near the village where wolves and an ogre live, and at its end Tam waits, cold and afraid", [
            ("a cave", lambda old, new: len(new.areas) > len(old.areas) and any(re.search("cave|mine|cavern|underdark", new.plan.tileset(area).title.lower()) for area in new.areas)),
            ("with a way there and back", lambda old, new: len(gameplay.transitions(new.files)[0]) >= len(gameplay.transitions(old.files)[0]) + 2),
            ("wolves", lambda old, new: bool(new.who(".*wolf") or any(re.search("wolf", name) for name in new.files if name.endswith(".ute")))),
            ("an ogre", lambda old, new: bool(new.who(".*ogre"))),
            ("Tam", lambda old, new: bool(new.who("tam\\b")))]),
        ("the ogre guards a chest with gold and something useful in it", [("a chest that holds something", lambda old, new: bool(holding(new, "chest|coffer|strongbox|box|trunk")))]),
        ("a sword of our own called Winterbite, of ice blue steel with a cold glow. It lies in that chest", [
            ("Winterbite", lambda old, new: any(name.endswith(".uti") and "winterbite" in creatures.called(load_gff(data)[0]).lower() for name, data in new.files.items())),
            ("in the chest", lambda old, new: any("winterbite" in f"{creatures.called(item)} {item.get('TemplateResRef', '')} {item.get('InventoryRes', '')}".lower() for one in holding(new, ".") for item in one["ItemList"]))]),
        ("a new spell called Frozen Breath that hurts everybody in front of the caster with cold, and the old woman knows it", [
            ("a hak with it", lambda old, new: bool(new.haks) and set(new.files) != set(old.files))]),
        ("look over everything we made and mend what is wrong", [
            ("nothing was lost", lambda old, new: len(new.areas) >= len(old.areas) and len(new.people) >= len(old.people) and len(new.things) >= len(old.things)),
            ("every way leads somewhere", lambda old, new: bool(new.areas) and not gameplay.transitions(new.files)[1])]),
        ("pack it so that I can give it to my friends", [("a file to give away", lambda old, new: bool(packed(new)))])]}
TRIALS |= {
    # What is said once for all of a world, and what is saved to be done again
    "world": [
        ("my world is a cold northern kingdom, its guards wear black and there are no elves. Make a village in it", [
            ("kept: the north", lambda old, new: "north" in world_of(new)),
            ("kept: the guards", lambda old, new: bool(re.search("guards?.*black", world_of(new)))),
            ("kept: no elves", lambda old, new: bool(re.search(r"elves|elf\b", world_of(new)))),
            ("a village, outside", lambda old, new: any(not new.inside(area) for area in new.areas) and len([one for one in new.things if "covers" in one]) >= 2),
            ("in the snow", lambda old, new: snowy(new))]),
        ("two guards at the gate, and a few villagers", [
            ("two guards", lambda old, new: len(new.who("guard")) >= 2),
            ("the guards wear black, though nobody said it again", lambda old, new: bool(new.who("guard")) and all("black" in one["worn"].get(CHEST, "") for one in new.who("guard"))),
            ("three others or more", lambda old, new: len(new.people) - len(new.who("guard")) >= 3),
            ("none is an elf", lambda old, new: bool(new.people) and not any(int(one["fields"].get("Race", 6)) in (1, 4) for one in new.people))])],
    "recipe": [
        ("a small town square with a well and a bridge over a stream", [("outside", lambda old, new: any(not new.inside(area) for area in new.areas)), ("a well", lambda old, new: bool(new.what(".*well\\b|.*fountain")))]),
        ("put two guards at the well, save that as guard_post, and make one at the bridge", [
            ("two guards at the well", lambda old, new: sum(beside([one], new.what(".*well\\b|.*fountain"), 8) for one in new.who("guard")) >= 2),
            ("saved as guard_post", lambda old, new: SAVED.is_file()),
            ("two groups of guards", lambda old, new: posts(new, "guard") >= 2)])]}
LONG_ONES = ("project",)
KEPT_APART = ("school", "harbor")


class Own:
    """The modules that this run made. The folder is the user's: they, the game or another agent may put something there at any moment. So nothing is taken from what appears in it, only from
    what the server wrote into its book as made by itself, and that this run asked for when no such file was there"""
    def __init__(self, folder, data=DATA, hak=""):
        self.folder, self.data, self.hak, self.asked = Path(folder), Path(data), hak, set()
        self.there = {path.name.lower() for path in self.folder.iterdir()}

    def asks(self, module):
        """The model wants to make a module of this name -> its file"""
        path = self.folder / f"{allowed.as_trial(Path(str(module)).name.removesuffix('.mod'))}.mod"
        if path.name.lower() not in self.there and not path.exists():
            self.asked.add(path.name.lower())
        return path

    def modules(self):
        return [path for name in self.asked if newmodule.ours(path := self.path_of(name), self.data) and path.exists()]

    def path_of(self, name):
        """As the server wrote it down: with the letters that the model chose"""
        try:
            known = [Path(one) for one in json.loads((self.data / "made.json").read_text("utf-8"))]
        except (OSError, ValueError):
            known = []
        return next((path for path in known if path.name.lower() == name and path.parent == self.folder), self.folder / name)

    def files(self):
        """All that belongs to them: the working copies and what the toolset keeps beside a module"""
        return [file for path in self.modules() for stem in (path.stem, f"{path.stem}_agent") for end in (".mod", ".BackupMod") if (file := path.with_name(stem + end))
                and file.name.lower() not in self.there and file.exists()]

    def latest(self):
        return max((file for file in self.files() if file.suffix.lower() == ".mod"), key=lambda file: file.stat().st_mtime, default=None)

    def delete(self, seconds=30):
        """The closing toolset, or a program that backs up the folder, may hold a file for a while. What can't be deleted is named, and the results still count"""
        until, left = time.time() + seconds, self.files()  # the list first: an unmade module is no longer "ours"
        while left:
            for file in left:
                with contextlib.suppress(PermissionError):
                    file.unlink(missing_ok=True)
            left = [file for file in left if file.exists()]
            if left and time.time() > until:
                print(f"  Couldn't be deleted, another program holds it: {', '.join(file.name for file in left)}")
                break
            time.sleep(0.5 if left else 0)
        Leftovers(self.folder, self.data / "temp_folders.json").clean()  # or the next toolset asks whether it shall recover a module that is gone
        if self.hak and (path := hakbox.hak_folder() / f"{self.hak}.hak").is_file() and hakbox.ours(path):
            path.unlink(missing_ok=True)


class Watched(agent.Agent):
    """The agent as it is, with a note of each call. It can't touch what isn't of this run: other modules, the user's hak, their settings and their running game"""
    typist = None

    def __init__(self, *args):
        super().__init__(*args)
        self.typist.server = self.client

    async def call(self, name, args):
        began, typist = time.time(), self.typist
        text, pictures, fine = await (self.kept_out(name, args) or super().call(name, args))
        typist.write(call=name, args=args, fine=fine, seconds=round(time.time() - began, 1), pictures=len(pictures), answer=text, **({"by": self.worked} if self.worked else {}))
        typist.waits = agent.UNASKED in text or typist.waits and not (fine and name in agent.BUILT)  # a preview, for the user's yes
        return text, pictures, fine

    async def reviewed(self, job, again=False):
        if not again:
            self.typist.write(ended="the model says that it is done")
        return await super().reviewed(job, again)

    async def shown_it(self, job):
        """What the model sees of its own scene is kept beside the talk: whether it mended the right thing can't be told without"""
        pictures, there = await super().shown_it(job)
        for picture in pictures if self.typist.log else ():
            (self.typist.log / f"seen_{len(list(self.typist.log.glob('seen_*'))) + 1}.jpg").write_bytes(base64.b64decode(picture))
        if pictures:
            self.typist.write(seen=len(pictures), there=there)
        return pictures, there

    def kept_out(self, name, args):
        own = self.typist.own
        if name in ("prefer", "save_note", "install_custom_content", "show_in_game", "update_original", "close_toolset") or name == "make_release" and not self.typist.packs or name == "save_skill" and not self.typist.saves:
            return self.instead(f"{name} isn't there today. Go on without it.")
        if name == "open_module":
            path = own.asks(args.get("module"))
            if path.name.lower() not in own.asked and path.stem.lower().removesuffix("_agent") + ".mod" not in own.asked:
                return self.instead(f"There is a module {path.stem} already, and it belongs to somebody else. For a new one take another name: open_module(\"{path.stem}_new\", create=true).")
        if own.hak and (shape := self.box.every.get(name)) and "hak" in (takes := (getattr(shape, "input_schema", None) or getattr(shape, "inputSchema", {})).get("properties", {})) and takes["hak"].get("default") == "my_things":
            args["hak"] = own.hak
        return None

    @staticmethod
    async def instead(words):
        return words, [], False

    async def confirm(self, question):
        """Nobody sits there who could say yes, but whoever wishes for something wants it made as the preview shows it"""
        self.typist.write(asked=question)
        return question == agent.SHALL_I and self.typist.yes


class Typist(agent.Terminal):
    """Types the next wish when the last one is done, and looks into the module in between. until: when the whole run ends, whatever is left then counts as not done.
    A wish is (its words, [(check, what checks it)]), and False behind them if a preview shall stay a preview. Else it is answered with yes, once for each wish, as a user would"""
    def __init__(self, wishes, own, log=None, seconds=LONGEST, until=None):
        self.wishes, self.own, self.log, self.seconds, self.until = [(*wish[:2], wish[2] if len(wish) > 2 else True) for wish in wishes], own, log, seconds, until or time.time() + 86400
        self.waits = self.yes = False
        self.packs = self.saves = False  # whether this trial may make a release, and save a script
        self.last_words, self.shown = "", 0  # the last thing the model said, and after how many seconds all of the wish was shown
        self.began, self.steps, self.rows, self.timer, self.before, self.path, self.server = time.time(), 0, [], None, Built(), None, None
        super().__init__()

    def write(self, **said):
        if self.log:
            with (self.log / "talk.jsonl").open("a", encoding="utf-8") as file:
                file.write(json.dumps({"at": round(time.time() - self.began, 1), **said}, ensure_ascii=False, default=str) + "\n")

    def answer(self, text):
        self.write(says=text)
        self.last_words = text
        super().answer(text)
        if text.startswith(agent.SHALL_I):  # the program asks when all of a wish is shown, and waits for a line
            self.shown = self.shown or round(time.time() - self.began)
            said = "yes, make it" if self.wishes and self.wishes[0][2] else "not yet"
            self.lines.append(said)
            self.write(answered=said, shown=self.shown)

    def more(self, text):
        self.write(says=text)
        self.last_words = text if text.strip() else self.last_words
        super().more(text)

    def trouble(self, text):
        self.write(trouble=text)
        super().trouble(text)

    def _read(self):
        """Nobody else types"""

    def step(self, *words):
        self.steps += 1
        return super().step(*words)

    def look(self):
        """Is it right, what was built for the wish before?"""
        words, checks, _ = self.wishes.pop(0)
        self.path = self.own.latest()
        now = Built(self.path)
        if self.log and self.path:
            shutil.copy2(self.path, self.log / f"{len(self.rows) + 1}.mod")
        right = {}
        for name, check in checks:
            try:
                right[name] = bool(check(self.before, now))
            except (KeyError, ValueError, IndexError, TypeError) as err:
                right[name], _ = False, self.note(f"{name}: {type(err).__name__} {err}")
        self.rows.append({"wish": words, "right": right, "seconds": round(time.time() - self.began), "steps": self.steps, "asked": self.last_words.rstrip().endswith("?"), **({"shown": self.shown} if self.shown else {})})
        self.write(right=right, libraries=sorted(proven.made_by(self.before.files, now.files)))
        self.before = now

    async def close_toolset(self, wait=5):
        """It stays open between the wishes of a user, but nobody comes back to a trial. Left open it is ended from outside, and the next one asks whether it shall recover the module, and
        waits. After a stop a last call may still run, so it is asked again"""
        said = ""
        for _ in range(4 if self.server else 0):
            try:
                async def call(name, args):
                    return " ".join(one.text for one in (await self.server.call_tool(name, args)).content if one.type == "text")
                for one in await asyncio.wait_for(popup.let_go(call), 60):  # or it can't be closed
                    self.write(still_asked=one)
                answer = await asyncio.wait_for(self.server.call_tool("close_toolset", {"keep_changes": True}), 90)
                said = " ".join(one.text for one in answer.content if one.type == "text")
                if not answer.is_error or "No module is open" in said:
                    break
            except Exception as err:  # the results count all the same
                said = f"{type(err).__name__} {err}"
            await asyncio.sleep(wait)
        self.write(closed=said)
        return said

    async def next(self):
        if self.lines:
            return self.lines.pop(0)
        if self.timer and self.waits and self.yes and time.time() < min(self.until, self.began + self.seconds):
            self.waits = self.yes = False
            self.write(answered="yes, make it")
            return "yes, make it"
        if self.timer:
            self.timer.cancel()
            await asyncio.to_thread(self.look)
        if not self.wishes or time.time() > self.until - 20:
            self.rows += [{"wish": words, "right": {name: False for name, _ in checks}, "seconds": 0, "steps": 0, "never": True} for words, checks, _ in self.wishes]
            await self.close_toolset()
            return "/quit"
        self.began, self.steps, self.shown, self.waits, self.yes = time.time(), 0, 0, False, self.wishes[0][2]
        self.write(wish=self.wishes[0][0])
        self.timer = threading.Timer(min(self.seconds, self.until - time.time()), lambda: self.on_escape())
        self.timer.start()
        return self.wishes[0][0]


SAVED = allowed.WORKSPACE / "scripts" / "guard_post.json"  # what the trial of the recipe saves


def releases():
    """What was packed for others in a trial: nothing of the user's is called so"""
    return (allowed.WORKSPACE / "releases").glob("zz_*")


def tried(name, model, keep=False, minutes=0):
    """-> [{"wish", "right": {check: bool}, "seconds", "steps"}]"""
    stamp = datetime.datetime.now()
    log = TALKS / f"{stamp:%Y%m%d_%H%M%S}_{name}_{re.sub(r'[^a-z0-9.]+', '-', model.name)}"
    log.mkdir(parents=True)
    for old in sorted(TALKS.iterdir())[:-KEPT]:
        for file in old.glob("*"):
            if file.name != "talk.jsonl":
                file.unlink(missing_ok=True)
    own = Own(environ.resolve_alias(environ.Alias.MODULES), hak=f"zz_{name[:4]}_{stamp:%m%d%H%M}")
    os.environ["AURORA_TRIAL_HAK"] = own.hak  # wherever a tool would take the user's own hak, also where it can't be named
    typist = Typist(TRIALS[name], own, log, until=time.time() + minutes * 60 if minutes else None)
    typist.packs, typist.saves, before, scripts = name in LONG_ONES, name == "recipe" and not SAVED.exists(), {*releases()}, {*SAVED.parent.glob("*.json")}  # a script of the user with this name stays as it is
    try:
        asyncio.run(agent.talk(model, typist, type("Watched", (Watched,), {"typist": typist})))
    finally:
        if typist.timer:
            typist.timer.cancel()
        with contextlib.suppress(OSError):  # why it broke off stands only there, and the next one that starts writes over it
            shutil.copyfile(engine.HOME / "ollama.log", log / "ollama.log")
        if keep:
            print(f"  Kept: {', '.join(file.name for file in own.files())}")
        else:
            for module in own.modules():
                worlds.path_of(module.stem).unlink(missing_ok=True)
            for path in {*SAVED.parent.glob("*.json")} - scripts if typist.saves else ():
                path.unlink()
            own.delete()
            for path in {*releases()} - before if typist.packs else ():
                shutil.rmtree(path) if path.is_dir() else path.unlink()
    return typist.rows


def table(rows):
    """The results as a table for people"""
    lines = ["| Wish | Right | Seconds | Steps |", "|---|---|---|---|"]
    for row in rows:
        missed = [name for name, fine in row["right"].items() if not fine]
        if row.get("never"):
            missed = ["all, for the time was up before it began"]
        lines.append(f"| {row['wish']} | {sum(row['right'].values())} of {len(row['right'])}" + (f", missing: {', '.join(missed)}" if missed else "") + (", ended with a question" if row.get("asked") else "") + f" | {row['seconds']}{f' (all shown after {shown})' if (shown := row.get('shown')) else ''} | {row['steps']} |")
    right, every = sum(sum(row["right"].values()) for row in rows), sum(len(row["right"]) for row in rows)
    return "\n".join([*lines, "", f"{right} of {every} right, {sum(row['seconds'] for row in rows)} seconds."])


def of_library(name):
    """The wishes that a library brings along to show that a model can use it, as those in TRIALS"""
    import shelf
    shelf.load()
    if name not in shelf.SHELF:
        raise SystemExit(f"There is no library {name}. There are: {', '.join(shelf.SHELF)}")
    if not shelf.SHELF[name].tries:
        raise SystemExit(f"The library {name} brings no wishes: tries=[...] in its library.py, see docs/ENGINE.md")
    return [(words, [*checks.items()]) for words, checks in shelf.SHELF[name].tries]


def main():
    if sys.argv[1:2] == ["proven"]:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        return proven.main(sys.argv[2:] or [TALKS])
    parser = argparse.ArgumentParser(description="The same everyday wishes for every model, and what came out right")
    parser.add_argument("names", nargs="*", help=f"only these: {', '.join(TRIALS)}, or lib-NAME: the wishes of a library")
    parser.add_argument("--model", default=os.environ.get("AURORA_MODEL"))
    parser.add_argument("--keep", action="store_true", help="the modules stay, to look at them")
    parser.add_argument("--minutes", type=float, default=0, help="at most so long for each of the names; what is left then counts as not done")
    args = parser.parse_args()
    TRIALS.update({name: of_library(name[4:]) for name in args.names if name.startswith("lib-")})
    if odd := set(args.names) - set(TRIALS):
        parser.error(f"There is no {', '.join(odd)}. There are: {', '.join(TRIALS)}")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.environ["AURORA_PREVIEW"] = "address"  # nobody sits there who looks at a page
    os.environ.setdefault("AURORA_TRIAL", "zz_")  # whatever a model comes up with, nothing of the user's own files changes, see aurora_mcp/allowed.py
    try:
        with agent.ollama(None) as host:
            model = agent.Model(args.model or agent.chosen(), host)
            model.check()
            model.stay, rows = -1, {name: tried(name, model, args.keep, args.minutes) for name in args.names or [name for name in TRIALS if name not in LONG_ONES]}
    except Problem as err:
        print(f"  {err}")
        return 1
    text = table([row for some in rows.values() for row in some])
    try:
        before = json.loads(RESULTS.read_text("utf-8"))
    except (OSError, ValueError):
        before = []
    RESULTS.write_text(json.dumps([*before, {"when": datetime.datetime.now().isoformat(timespec="minutes"), "model": model.name, "results": rows}], ensure_ascii=False, indent=1), "utf-8")
    print(f"\n{model.name}\n\n{text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
