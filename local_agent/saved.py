"""What a saved module holds, in the words of whoever wants to know whether a wish came true: who is there, what they wear and do, what stands beside what. It only reads files,
so it says the same of the work of any model, and of a person's."""
import functools
import itertools
import math
import re

import find_game  # noqa: F401  must come before nwn.environ is used

import allowed
import creatures
import dialogs
import furniture
import palette
import plans
import roomsense
import terrain
import walk
import wardrobe
import worlds
from module_check import load_gff, read_module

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
        self.people, self.things, self.loose = [], [], []  # loose: what lies on the ground to be picked up
        for area in self.areas:
            git = load_gff(self.files[f"{area}.git"])[0]
            for one in git.get("Creature List", []):
                worn = {item.struct_id: self.item(item) for item in one.get("Equip_ItemList", [])}
                talk = self.files.get(f"{str(one.get('Conversation', '')).lower()}.dlg")
                self.people.append({"area": area, "words": f"{creatures.called(one)} {one.get('Tag', '')} {one.get('TemplateResRef', '')} {self.beast(one)}".lower().replace("_", " "), "at": (float(one["XPosition"]), float(one["YPosition"])), "worn": worn,
                                    "fields": one, "says": " ".join(line["text"] for line in dialogs.every(dialogs.lines_in(talk))) if talk else "",
                                    "talks": bool(talk) and any(one["replies"] for one in dialogs.lines_in(talk)) and len([*dialogs.every(dialogs.lines_in(talk))]) > 2})
            self.loose += [{"area": area, "words": f"{self.item(one)} {one.get('TemplateResRef', '')}".lower(), "at": (float(one["XPosition"]), float(one["YPosition"]))} for one in git.get("List", [])]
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
        return [one for one in self.people if re.search(rf"(?:^|\b)(?:{words})", one["words"])]

    def what(self, words):
        return [one for one in self.things if re.search(rf"(?:^|\b)(?:{words})", one["words"])]

    def inside(self, area):
        return bool(self.plan.tileset(area).interior)

    def ground(self, area):
        """The terrains of its corners. In the sewers the "pit" is water"""
        land = self.plan.land(area)
        return {"water" if name in terrain.wet(land.set) else name for name, _ in land.corner.values()}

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
        """Whether one of these things can be reached"""
        return bool(self.reached(goals, broad, near, 1))

    def reached(self, goals, broad=1.0, near=3.5, enough=None):
        """The numbers of those that can be reached from a door, or from where players begin, on a way that is so broad all along. People step aside, furniture doesn't. enough: so many will do"""
        out, enough = set(), enough or len(goals)
        for area in {one["area"] for one in goals}:
            info, git = load_gff(self.files["module.ifo"])[0], load_gff(self.files[f"{area}.git"])[0]
            ground = walk.Walk(self.files[f"{area}.are"], self.plan.tileset(area), self.haks, self.files[f"{area}.git"])
            ground.things = [one for one in ground.things if one[:2] not in ground.people]
            starts = [(float(one["X"]), float(one["Y"])) for one in git.get("Door List", [])]
            starts += [(float(info["Mod_Entry_X"]), float(info["Mod_Entry_Y"]))] if str(info.get("Mod_Entry_Area", "")).lower() == area else []
            free = functools.cache(lambda x, y: ground.free(x / 2 + 0.2, y / 2 + 0.2, broad / 2))  # not on the seams of the tiles, where neither of two walk maps has a spot
            todo = [(x, y) for x, y in itertools.product(range(2 * ground.width * 10), range(2 * ground.height * 10)) if any(math.dist((x / 2, y / 2), one) < 3 for one in starts) and free(x, y)]
            seen = {*todo}
            left = {n: one["at"] for n, one in enumerate(goals) if one["area"] == area}
            while todo and left:
                x, y = todo.pop()
                for n in [n for n, at in left.items() if math.dist((x / 2, y / 2), at) <= near]:
                    out.add(n)
                    del left[n]
                if len(out) >= enough:
                    return out
                new = [one for one in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if one not in seen and free(*one)]
                seen |= {*new}
                todo += new
        return out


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
