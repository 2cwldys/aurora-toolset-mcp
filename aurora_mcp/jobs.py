"""Whole jobs in one call: the steps between are always the same, so no model has to think about each of them.

Every step still goes through Driver.act, so the stop key, the log and the questions of the toolset work as always."""
import collections
import contextlib
import copy
import difflib
import functools
import io
import json
import math
import random
import re
import time

from nwn import erf, gff
from nwn.types import FileMagic

import allof
import arrange
import barelooks
import books
import castables
import colors
import colortext
import content
import creatures
import dialogs
import enclosing
import fixed
import footprint
import furniture
import gameplay
import gfftree
import guests
import hakbox
import haklist
import handover
import hanging
import itemeffects
import journal
import levels
import lining
import meant
import modeltext
import moods
import naming
import ontop
import onground
import openair
import outlines
import palette
import pieces
import placed
import popups
import popwords
import progress
import rawfields
import reckoning
import riding
import roomsense
import shelf
import space
import stage
import talkbook
import tilebook
import tilelook
import tilesense
import tokens
import tongues
import walk
import wardrobe
import ways
import whereto
import windowbook
import whole
from copies import back_up
from driver import Halted
from land import Land, shape as land_shape
from module_check import LISTS, keeps_in, load_gff, objects_in, packed
from palette import FILES
from scenes import adjusted
from shelf import Hook
from terrain import TILE, buildings, door_slots, doors_near, found_file, turned_by, wet as its_waters

# kind: (icon above the palette, folder in the module's list)
KINDS = {"creature": ("tbCreatures", "Creatures"), "door": ("tbDoors", "Doors"), "item": ("tbItems", "Items"),
         "merchant": ("tbStores", "Merchants"), "placeable": ("tbPlaceables", "Placeables"), "sound": ("tbSounds", "Sounds"),
         "waypoint": ("tbWaypoints", "Waypoints")}


COUNTED = re.compile(r"\s*(\w+)/(\d+)\s*")  # "placeable/12": what stands there by its number in its list, as a window of our own counts them (panels.py). Not everything has a tag or a name
COMPASS = {"north": 0, "northwest": 45, "west": 90, "southwest": 135, "south": 180, "southeast": 225, "east": 270, "northeast": 315}  # degrees as the toolset counts them
SUNKEN = {"rock", "statue", "great statue", "fish", "plant", "skeleton", "bones", "skulls", "treasure", "mushrooms", "crystal", "pedestal", "fountain"}  # what may be meant to lie or stand in deep water
FLIES = re.compile(r"\bfire[- _]?fl(?:y|ies)|\bglow[- _]?worms?", re.I)  # over the water, if there is some close by
FLOATS = re.compile(r"\bwater[ _]?lil|\blotus|\blily[ _]?pads?", re.I)  # nobody wants it on dry land
BOATS = re.compile(r"\b(?:boats?|rowboats?|dingh(?:y|ies)|skiffs?|canoes?|punts?|rafts?)\b", re.I)  # these float where they are put on water, and lie on land else
AT_A_PIER = re.compile(r"\s+(?:(?:lies?|is|are|floats?|docked|moored|tied up|waits?)\s+)*(?:at|by|beside|next to)?\s*(?P<pier>(?:the|an?)\s+(?:(?:old|wooden|stone|long)\s+)?(?:piers?|jett(?:y|ies)|docks?|whar(?:f|fs|ves)|quays?))\b", re.I)
LARGE = 5  # meters: what is larger doesn't fit on each spot where somebody can stand
WADES = re.compile(r"\b(?:octopus|kraken|squid|cuttlefish)", re.I)  # it stands in the water if there is any where one can stand
WATERSIDE = re.compile(r"(?:(?:the|a|an|wooden|old|stone|fishing)\s+)*(?:piers?|docks?|quays?|whar(?:f|fs|ves)|jett(?:y|ies)|shores?|banks?|harbou?rs?|waterfront|waterside|sea|lake|river|pond|water|stream|brook|creek|canal|ford)(?:['’]?s? edge)?", re.I)
A_TREE = re.compile(r"\b(?:trees?|oaks?|pines?|firs?|birch(?:es)?|willows?|beech(?:es)?|spruces?)\b", re.I)
FLOWS = re.compile(r"\b(?:streams?|brooks?|creeks?|rivers?|canals?|ford)\b", re.I)  # a tileset lays them across its land, from tile to tile. A lake is land of its own kind
CAME = "Doors came along: "
LOOKS = {"scale": "eScale", **{f"{word} {axis}": f"e{word.capitalize()}{axis.upper()}" for word in ("rotation", "translation") for axis in "xyz"}}
NOT_STILL = "{}: not static any more, for the game can't scale or tilt static scenery"
FLAT = ("trigger", "encounter", "sound")  # pieces of ground, and what is only heard: they have no front and no size
SPOT = {"x": "ePositionX", "y": "ePositionY", "z": "ePositionZ", "facing": "eBearing", **LOOKS}  # what its window Adjust Location has
ENDINGS = {"creature": "utc", "door": "utd", "encounter": "ute", "item": "uti", "merchant": "utm", "placeable": "utp", "sound": "uts",
           "trigger": "utt", "waypoint": "utw"}
TRAPPED = "located in invalid locations"
SOME = 12  # names an answer lists when none fits: the closest ones, for eight wrong names with all 80 each hid what was wrong
NEARLY = 0.45  # meters that a click may be off, for in a large area a dot of the view is that wide
WHOLE = ("size", "tileset")  # steps for the ground that make another area of it, with all that is in it
DYED = {"TdlgCreatureEdit": colors.BODY, "TdlgItemEdit": colors.WORN}  # the windows with a chart of colors, and what it is for there
SAVED = {"Skin": "Color_Skin", "Hair": "Color_Hair", "Tattoo 1": "Color_Tattoo1", "Tattoo 2": "Color_Tattoo2", **{name: f"{name.replace(' ', '')}Color" for name in colors.WORN}}
# settings of a creature that the toolset asks for in a window of their own
CHOSEN = {"portrait": "portrait", "picture": "portrait", "soundset": "voice", "voice": "voice", "voiceset": "voice", "category": "folder", "palettecategory": "folder", "template": "template", "applytemplate": "template",
          "specialabilities": "abilities", "specialability": "abilities", "comment": "comment"}
# the windows of the other blueprints, and the tab with the button for their place in the palette. The box beside it can only be read
IN_FOLDERS = {"TdlgItemEdit": "General", **dict.fromkeys(("TdlgPlaceableEdit", "TdlgDoorEdit", "TdlgStoreEdit", "TdlgWaypointEdit", "TdlgSoundEdit", "TdlgTriggerEdit", "TdlgEncounterEdit"), "Basic")}
# half-dragons: alignment, breath, and what protects them. The toolset's template for the red one does nothing, and the others have none
DRAGONS = {"red": ("Chaotic Evil", "Fire"), "gold": ("Lawful Good", "Fire"), "brass": ("Chaotic Good", "Fire"), "silver": ("Lawful Good", "Frost"), "white": ("Chaotic Evil", "Frost"), "black": ("Chaotic Evil", "Acid"),
           "copper": ("Chaotic Good", "Acid"), "green": ("Lawful Evil", "Poison"), "blue": ("Lawful Evil", "Lightning"), "bronze": ("Lawful Good", "Lightning")}
HIDES = {"Fire": "nw_creitemhdr", "Frost": "nw_creitemhd2"}  # items of the game that make immune against it
AGAINST = {"Acid": (20, 6, 7), "Poison": (20, 6, 7), "Lightning": (20, 9, 7)}  # the same as properties, for the breaths without such an item
CALLED = {  # what people say, or what stands in the window beside a box to which no label belongs, or to which another one does: the label there, or the box itself
    "TdlgItemEdit": {"name": "Item Name", "description": "Identified Description"},
    "TdlgCreatureEdit": {"name": "First Name", "fortitudebonus": "eSaveFortitudeBonus", "reflexbonus": "eSaveReflexBonus", "willbonus": "eSaveWillBonus"},
    "TdlgStoreEdit": {"buymarkdown": "eMarkDown", "blackmarketmarkdown": "eBMMarkDown"}, "TfrmIFOProp": {"xpscale": "eXPScale"},
    "TdlgSoundEdit": {"north-southrandomrange(m)": "eRandomRangeY", "height(m)": "eElevation", "pitchvariation(octaves)": "ePitchVariation"}}
BOX = re.compile(r"(?:e|m|cb|xb|rb|tb)[A-Z]")  # how the toolset itself calls a box
HIDE = wardrobe.SLOTS["creature hide"][1]
ON_TAB = {}  # (kind of window, setting): the tab it was seen on, to go there directly next time


def plain(name):
    return str(name).replace(" ", "").strip(":.").lower()


def worn_by(fields):
    """The slots in which somebody has something"""
    return {one.struct_id for one in fields.get("Equip_ItemList", ())}


def dragon_of(wish):
    """"red" of "Half-Dragon, Red", or "" """
    named = re.fullmatch(r"half[- ]?dragon\W*(\w+)?\W*", str(wish).strip().lower())
    return "" if not named else named[1] if named[1] in DRAGONS else "red" if not named[1] else ""


NOT_COPIED = {"ItemList", "StoreList", "Comment", "PaletteID", "Priority", "TemplateResRef", "VisTransformList"}  # what the copies of a blueprint have for themselves, or not at all
SAID = {"Equip_ItemList": "what it wears", "Conversation": "its conversation", "FirstName": "its name", "LocName": "its name", "LocalizedName": "its name", "Appearance_Type": "its look", "FactionID": "its faction",
        "StackSize": "how many there are", "Charges": "its charges", "VarTable": "its variables", "LinkedTo": "where it leads to", "OnUsed": "what a click does", "HasInventory": "what is in it"}
OPENS = {"HasInventory", "Static", "Useable", "OnUsed", "AnimationState"}  # what makes a chest of a thing, or takes that away
FINISHES = Hook("jobs.FINISHES")  # what libraries still do to each area that was made or changed, before it comes into the module: finish(plan, area, {name: bytes} of the module before) -> [what is told]
ALIKE = Hook("jobs.ALIKE")  # libraries that know another building for a name that a tileset doesn't have: alike(land, name, the buildings that stand there) -> an entry of its palette or None
MORE = Hook("jobs.MORE", True)  # libraries that find more in the words for a new area than rooms and mood: more(plan, area, words) -> [what is told]
NO_FIELDS = (".nss", ".ncs", ".jui")  # scripts and windows of one's own
BOOKS = ("journal", "faction", "conversation", "script", "file", "window")  # what set_properties calls "journal > RATS", and is in no area
TALKS = Hook("jobs.TALKS")  # what libraries still do once somebody has another conversation: talks(the Jobs, its name) -> [what is told]
LACKS = Hook("jobs.LACKS", True)  # libraries that know what a wish names and an area doesn't have: lacks(the user's words, area, the Jobs) -> [a line for each, with the call that brings it]


def lacking(wish, area, work):
    """What all of them say"""
    return [line for lacks in LACKS for line in lacks(wish, area, work)]


@contextlib.contextmanager
def blamed(code):
    """A ValueError in here tells whose it is, as .about: of five people the other four can be made then"""
    try:
        yield
    except ValueError as err:
        err.about = code
        raise


class NotAsPlanned(RuntimeError):
    """All of it came into the module, but something is not as it was planned"""


class NotListed(RuntimeError):
    """A thing of the saved module that the toolset's own list doesn't show at its place"""


A_POOL = re.compile(r"\b(?:pool|bath ?tub|hot tub)\b", re.I)
A_FIGURE = re.compile(r"\b(?:statues?|sculptures?|(?:armou?r )?suits?)\b", re.I)  # "of armor" is cut off before it is looked at
A_STAGE = re.compile(r"\b(?:stage|podium|dais)\b", re.I)  # it stands in the largest room, before the seats, and not at the door


class Jobs:
    skins = ()  # hides that the toolset mixed while the last window was open, see template()
    unmoved = ("sound",)  # what no window of the toolset says the place of, so that only its mouse moves it
    compiled_later = False  # in a preview only the toolset compiles, after the yes

    def __init__(self, driver, tileset, fit):
        """tileset: gives an area's Tileset. fit: looks straight down on an area and calibrates."""
        self.drv, self.desk, self.tileset, self.fit = driver, driver.desktop, tileset, fit
        self.notes = []  # what had to be done besides
        self.made = {}  # {file name: bytes} of items that are written, but not in the module yet
        self.dyes = {}  # {layer: number} of the colors that the last window was given
        self.last_at = None  # (x, y) of what was placed last
        self.heard = ""  # the user's own words, if the client tells them: what they don't name was the model's idea
        self.new_ones, self.claimed = [], []  # what was placed by this call, and which of it was found again, see put_right
        self.somebody = []  # whom place shall put there though the palette doesn't have them: make_person makes them

    # ---- small helpers -----------------------------------------------------
    def do(self, name, **data):
        self.drv.act(name, data)
        if name in ("button", "menu", "popup", "choose", "wear") and self.desk.fast:
            self.desk.panic.sleep(0.02)  # a window that opens or closes now also changes the one behind it
        self.drv.rest(0.15)
        self.stumbled()

    def stumbled(self):
        """The toolset trips over faults of its own now and then, over a cloak it draws for example, and says so: question() closes that and keeps it in mind"""
        self.drv.question()

    def area(self, name):
        """The file name of an area, also from the name people see."""
        if (said := name.lower().strip().removesuffix(".are")) in self.drv.areas():
            return said
        shown = {area: self.shown(area) for area in self.drv.areas()}
        if (area := whereto.area_called(name, shown)) is None:
            raise ValueError(whereto.no_area(name, shown))
        return area

    def several(self, words):
        """The file names of the areas that are meant by "Castle Hall, the crypt" or "everywhere\""""
        if re.fullmatch(r"(?:all|every|each)(?: (?:of them|(?:of )?(?:the |my )?(?:areas?|places?|one)))?|every(?:where|thing)|the whole module", words.strip(" .!"), re.I):
            return sorted(self.drv.areas())
        try:
            return [self.area(words)]
        except ValueError:
            for joint in (r"[,;\n]\s*(?:and\s+)?", r"\s+and\s+"):  # first at the commas, for an area may be called "Fire and Ice"
                if len(parts := [one for one in re.split(joint, words) if one.strip()]) > 1:
                    return list(dict.fromkeys(area for one in parts for area in self.several(one)))
            raise

    def shown(self, area):
        """The name of an area as people see it"""
        return colortext.plain(self.listed(area))

    def listed(self, area):
        """The same as it stands in the toolset's list, which knows no colors and shows the signs for them"""
        return str(self.drv.check.fields(f"{area}.are", "Name"))

    def view(self, area):
        """Set up the view, unless it still is."""
        drv = self.drv
        if not (drv.view and drv.view_area == area == drv.front_area()) or self.desk.view_moved(drv.view_mark):
            self.fit(area)

    def tree(self, module):
        """The module's list on the left, or the palette on the right."""
        for hwnd, kind, _ in self.desk.lists():
            if kind == "TTreeView":
                top = [row[-1] for row in self.desk.branch(hwnd, [])]
                if ("Areas" in top) == module and "Plot Wizard" not in top:
                    return hwnd
        raise RuntimeError("The list isn't there. Is another window open? Look.")

    def waiting(self):
        self.stumbled()
        if asked := self.drv.question():
            raise RuntimeError(f"Not finished. {popups.describe(asked)}")

    def saved(self):
        passed, why = self.drv.save()
        if not passed and popups.without_area(why):  # nor will it ever: what lies in its folder goes into the file while the toolset is closed
            return self.renewed()
        if not passed and TRAPPED in why:
            return self.free_creatures(why)
        if not passed:
            raise RuntimeError(f"Built, but NOT SAVED: {why}")

    def free_creatures(self, why):
        """New ground can leave a creature in trees or a wall, and then the toolset saves the area no more. Move it to the nearest free tile."""
        area = self.drv.front_area()
        land, haks = self.land(area), self.haks()
        middle = lambda tile: ((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)
        self.view(area)

        def free(x, y, turns=range(4)):
            """In how many turns of the tile that is there now a creature could stand there. In the middle, all are the same."""
            tile = middle((int(x // TILE), int(y // TILE)))
            model = self.desk.tile_at(self.drv.view.pixel(x, y, self.meters_up(land, x, y)))
            return sum(walk.stands(model or "", haks, x - tile[0], y - tile[1], t) is not False for t in turns)
        root, stuck = load_gff(self.drv.check.files()[f"{area}.git"])[0], []
        for entry in root.get("Creature List", []):
            x, y = float(entry["XPosition"]), float(entry["YPosition"])
            if self.drv.stuck and not ({str(entry["Tag"]).lower()} | names_of(entry)) & set(self.drv.stuck):
                continue  # the toolset said which ones it means
            if (ways := free(x, y)) < 4 or self.drv.stuck:
                stuck.append((ways, x, y, entry))
        for _, x, y, entry in sorted(stuck, key=lambda s: s[:3]):
            around = sorted(land.tiles(), key=lambda t: math.dist(middle(t), (x, y)))
            spot = next((middle(t) for t in around if free(*middle(t), turns=[0])), None)
            if not spot or not self.relocate(area, names_of(entry) | {str(entry["Tag"]).lower()}, (x, y), spot):
                continue
            passed, now = self.drv.save()
            if passed or TRAPPED not in now or now != why:  # one less is stuck
                self.notes.append(f"MOVED {entry['Tag']} from ({x:g}, {y:g}) to ({spot[0]:g}, {spot[1]:g}) m: nobody can stand on the new ground there. Tell the user.")
            else:
                self.relocate(area, names_of(entry) | {str(entry["Tag"]).lower()}, spot, (x, y))  # it was another one
            if passed:
                return
            why = now
        raise RuntimeError(f"Built, but NOT SAVED: {why}")

    def relocate(self, area, called, old, new):
        """Move the creature at one spot to another. The list shows only names, so its position tells which one it is."""
        path = ["Areas", self.listed(area), "Creatures"]
        rows = [name for name, _ in self.desk.branch_rows(self.tree(True), path)]
        for n, name in enumerate(rows):
            if colortext.plain(name).lower() not in called:
                continue
            self.do("choose", path=[*path, name], then="Adjust Location", **({"number": rows[:n].count(name) + 1} if rows.count(name) > 1 else {}))
            self.opened()
            at = [float(next(f["value"] for f in self.desk.fields() if f.get("part") == part).replace(",", ".")) for part in ("ePositionX", "ePositionY")]
            if math.dist(at, old) < 0.1:
                self.do("field", id="ePositionX", value=f"{new[0]:.2f}")
                self.do("field", id="ePositionY", value=f"{new[1]:.2f}")
                self.do("button", text="OK")
                return True
            self.do("button", text="Cancel")
        return False

    def choose_building(self, entry):
        """Put a feature or group of the tileset on the brush: an entry of its palette, in whatever folder it is."""
        self.do("button", text="sbTerrain")
        rows = self.desk.branch(self.tree(False), entry["path"][:-1])
        if entry["path"] not in rows:
            raise RuntimeError(f"{tilebook.shown(entry)} isn't in the palette on the right. Nothing was placed. Look.")
        self.do("choose", path=entry["path"], **({"number": entry["number"]} if entry["number"] else {}))
        return entry["path"][-1]

    def blueprints(self, kind):
        new = [{"path": ["New", next(iter(full_names(load_gff(data)[0])), code)], "resref": code, "tab": "Custom"} for code, data in self.made.items()] if kind == "item" else []
        return palette.rows(kind, self.drv.check.files(), self.haks()) + new

    def files(self):
        """Those of the saved module, and the items that will be in it soon"""
        return {**self.drv.check.files(), **{f"{code}.uti": data for code, data in self.made.items()}}

    def bring_in(self, more=None):
        """Imports what is written, all in one go. more: {file name: bytes} of creatures"""
        files = {**{f"{code}.uti": data for code, data in self.made.items()}, **(more or {})}
        if files:
            self.imported(files, self.drv.log_file.parent / "import")
        self.made = {}

    def right_kind(self, kind, what):
        """People and models say item for a barrel. If only one other kind has exactly this name, that is meant."""
        named = lambda k: any(what.strip().lower() in (r["resref"].lower(), r["path"][-1].lower()) for r in self.blueprints(k))
        if best(self.blueprints(kind), [part.strip() for part in what.split(">")], lambda r: r["path"]) or named(kind):
            return kind
        others = [k for k in KINDS if k != kind and named(k)]
        return others[0] if len(others) == 1 else kind

    def choice(self, kind, what):
        """The one row of the palette that is meant by a name, 'Folder > Name' or blueprint name"""
        rows = self.blueprints(kind)
        exact = [r for r in rows if r["resref"].lower() == what.strip().lower()]
        found = exact or best(rows, [part.strip() for part in what.split(">")], lambda r: r["path"])
        spots = {(r["tab"], *r["path"]) for r in found}
        if not found:
            words = [w for w in what.lower().split() if len(w) > 2]
            near = [r for r in rows if any(w in r["path"][-1].lower() for w in words)]
            raise ValueError(f"No {kind} is called {what!r}. Nothing was placed. " + (guests.whose(self.haks(), self.files(), what, [ENDINGS[kind]]) or (
                f"Similar: {listed(near)}" if near else "find_blueprints lists them.")))
        if len(spots) > 1:
            raise ValueError(f"Several fit {what!r}: {listed(found)}. Nothing was placed. Name one, or give its blueprint name.")
        return found[0]

    def choose_blueprint(self, kind, what, then=None):
        """Put an object on the brush"""
        choice = self.choice(kind, what)
        same = [r for r in self.blueprints(kind) if (r["tab"], r["path"]) == (choice["tab"], choice["path"])]
        self.do("button", text=KINDS[kind][0])
        if any("Custom" in names for _, names, _ in self.desk.tabs()):
            self.do("tab", tab=choice["tab"])
        self.do("choose", path=choice["path"], number=same.index(choice) + 1 if len(same) > 1 else None, **({"then": then} if then else {}))
        return choice["path"][-1]

    # ---- blueprints ------------------------------------------------------------
    def called(self, kind, name, copy=False):
        """(kind, file name) of a blueprint of the module, from its file name or the name people see. kind can be empty if no other kind has one of this name.
        copy: a standard one will do, too"""
        said, files = name.strip().lower(), self.drv.check.files()
        every = [(k, row) for k in ([kind] if kind else KINDS) for row in self.blueprints(k) if copy or f"{row['resref'].lower()}.{ENDINGS[k]}" in files]
        found = [(k, said) for k in ([kind] if kind else KINDS) if f"{said}.{ENDINGS[k]}" in files]
        for fits in (lambda row: row["resref"].lower() == said, lambda row: row["path"][-1].lower() == said):
            found = found or list(dict.fromkeys((k, row["resref"].lower()) for k, row in every if fits(row)))
        if copy and len({k for k, _ in found}) == 1:
            return found[0]
        if len(found) == 1:
            return found[0]
        if found:
            raise ValueError(f"{len(found)} blueprints are called {name!r}: {', '.join(f'{k} {code}' for k, code in found)}. Nothing was changed. Give kind, and its file name as name.")
        other = guests.whose(self.haks(), files, said, [ENDINGS[k] for k in ([kind] if kind else KINDS)])
        if copy:
            words = [w for w in re.findall(r"\w{3,}", said)]
            near = sorted((row for _, row in every), key=lambda row: -sum(w in " ".join(row["path"]).lower() for w in words))[:12]
            raise ValueError(f"No {kind or 'blueprint'} is called {name!r}. Nothing was changed. {other or f'Similar: {listed(near)}'}")
        ends = {ENDINGS[k]: k for k in ([kind] if kind else KINDS)}
        if len(tagged := [(ends[n[-3:]], n[:-4]) for n, data in files.items() if n[-3:] in ends and said == str(load_gff(data)[0].get("Tag", "")).lower()]) == 1:
            return tagged[0]
        if standard := next(((k, row) for k in ends.values() for row in self.blueprints(k) if said in (row["resref"].lower(), row["path"][-1].lower())), None):
            k, row = standard
            raise ValueError(f"{name!r} is a standard {k} of the game, which stays as it is. Nothing was changed. Your own copy of it: edit_blueprint(name=\"my_{meant.file_name(row['path'][-1])[:13]}\", "
                             f"copy_of={row['resref']!r}, values={{...}}). Only one that is placed: set_properties(\"AREA > TAG\", {{...}})")
        raise ValueError(f"The module has no {kind + ' ' if kind else ''}blueprint {name!r}. Nothing was changed. {other or ('make_person makes people from a sentence. ' if kind in ('', 'creature') else '')}There are: "
                         + (", ".join(f"{row['resref'].lower()}" + (f" ({row['path'][-1]})" if row["path"][-1].lower() != row["resref"].lower() else "") for _, row in every[:60]) or "none yet"))

    def blueprint(self, kind, name, values, copy_of=None, effects=(), remove=(), wears=(), look=False):
        """Change a blueprint of the module, or make one as a copy of any other. look: keep a picture of a creature in self.seen"""
        ending = ENDINGS[kind]
        if (effects or remove) and kind != "item":
            raise ValueError("Only items have effects")
        if wears and kind != "creature":
            raise ValueError("Only creatures wear something")
        name, values = name.strip().lower(), dict(values)
        files = self.drv.check.files()
        if copy_of:
            if not re.fullmatch(r"\w{1,16}", name):
                raise ValueError("A blueprint's name has 1 to 16 letters, digits and _")
            if f"{name}.{ending}" in files:
                raise ValueError(f"{name} is there already. Nothing was changed. Leave out copy_of to change it, or take another name.")
        else:
            name = self.called(kind, name)[1]
        before = None if copy_of else load_gff(files[f"{name}.{ending}"])[0]
        self.folder_known(kind, values)
        self.any_area()
        source = self.source(kind, copy_of or name) if kind in ("creature", "item") else None
        climb = None
        if kind == "item":
            values = self.item_values(values, source)
        elif kind == "creature":
            values, climb = self.classes(self.of_parts(values, wears, source), source)
            wears = [*([wears] if isinstance(wears, str) else wears), *self.hide(values)]
        values, spells = self.spelled(values, source if kind == "creature" else None, climb)
        puts, worn = self.outfit(wears, source, values) if wears else ({}, {})
        self.choose_blueprint(kind, copy_of or name, then="Edit Copy" if copy_of else "Edit")
        self.opened(new_name=bool(copy_of))
        try:
            listed_now = self.effects(*self.all_of(source, effects, remove)) if effects or remove else []
        except (ValueError, RuntimeError):
            if not self.drv.question():
                self.do("button", text="Cancel")
            raise
        done = self.fill({**({"Blueprint ResRef" if kind != "item" else "eResRef": name} if copy_of else {}), **values}, save=True, puts=puts, worn=worn, climb=climb, look=look)
        after = self.drv.check.files().get(f"{name}.{ending}")
        if after is None:
            raise RuntimeError(f"{name} is not in the saved module. Look.")
        if spells:
            fields, form = load_gff(after)
            done.append(self.cast(fields, spells))
            self.bring_in({f"{name}.utc": packed(fields, form)})
        self.as_wanted(load_gff(after)[0], puts, self.dyes, climb)
        if self.skins and HIDE not in worn_by(load_gff(after)[0]):
            self.bring_in(self.in_its_skin(name, self.skins[-1], self.drv.check.files()))
            done.append(f"creature hide: {self.skins[-1]}, which has what its old skin could do and what this one can")
        if before:
            self.notes += self.renew({name: before}, kind)
        return [*done, *(["Its effects: " + ("; ".join(listed_now) or "none")] if effects or remove else [])]

    def spelled(self, values, source, climb):
        """(the settings without what somebody shall cast, that). In the toolset's window it is a table for each class and level, so it goes into the saved file afterwards. What can't be is refused here,
        before anything is done: on paper they have their new levels already"""
        label = next((name for name in values if plain(name) == "spells"), None)
        if label is None or source is None or not getattr(self.drv, "windows", True):
            return values, None
        rest, one, haks = {name: value for name, value in values.items() if name != label}, copy.deepcopy(source), self.haks()
        first = {name: value for name, value in rest.items() if plain(name) == "race" or plain(name) in creatures.SCORES}
        creatures.written(one, FileMagic(b"UTC "), "nobody", first, climb, {}, None, self.files(), haks)
        if climb:
            reckoning.Book(haks).climb(one, climb)
        castables.put(one, values[label], reckoning.Book(haks))
        return rest, {label: values[label]}

    def folder_known(self, kind, values):
        """The toolset lists a folder of the module's own only if the template of its palettes has it, see folders.py. One that came in without it gets it here, before any window is open"""
        import folders  # it needs this module
        said = next((value for name, value in (values or {}).items() if CHOSEN.get(plain(name)) == "folder"), None)
        if said is not None and getattr(self.drv, "windows", True):
            folders.known(self, kind, str(said))

    def cast(self, fields, spells):
        """Writes what somebody shall cast into their fields -> what was set"""
        book = reckoning.Book(self.haks())
        for wish in spells.values():
            self.notes += castables.put(fields, wish, book)
        book.finish(fields, whole.finder(self.files(), tuple(self.haks())))
        return ", ".join(f"{label} = {wish}" for label, wish in spells.items())

    def drafted(self, wanted):
        """Writes the files of creatures, and does not bring them in yet. wanted: see people() -> ({file name: bytes}, [(file name, what is left to be set by the toolset or None if
        it is like that already, the plan of its levels, {slot: palette row}, {layer: color})]). What they need besides stands in self.made"""
        files, haks, ready, later = self.files(), self.haks(), {}, []
        for one in wanted:
            with blamed(one[0]):
                self.draft_of(*one, files, haks, ready, later)
        return ready, later

    def draft_of(self, code, values, base, wears, files, haks, ready, later):
        """One of them, see drafted()"""
        if base and f"{code}.utc" in files:
            raise ValueError(f"{code} is there already. Nothing was changed.")
        data = files.get(f"{(base or code).lower()}.utc") or found_file(f"{(base or code).lower()}.utc", haks)[0]
        now = load_gff(data)[0]
        rest, climb = self.classes(self.of_parts(dict(values), wears, now), now)
        puts, _ = self.outfit([*wears, *self.hide(rest)], now, rest, later=True)
        fields, kind = load_gff(data)
        turned = any(CHOSEN.get(plain(name)) == "template" for name in rest)  # it would mix the skin it brings with one that is there, and ask for a name
        ready[f"{code}.utc"], left = creatures.written(fields, kind, code, rest, climb, {slot: row and row["resref"] for slot, row in puts.items() if not (turned and slot in wardrobe.NATURAL)},
                                                       lambda name: wardrobe.blueprint(name, self.files(), haks), self.files(), haks)
        dyes, _ = colors.numbers(rest, haks, colors.BODY)
        if climb or "Template" in left:  # both raise abilities on their way. What somebody said is what stands there in the end
            left |= {name: value for name, value in rest.items() if creatures.plain(name) in creatures.SCORES}
        if climb and climb.alignment and "Template" in left:
            left["Alignment"] = climb.alignment
        plain_one = lambda fields: {k: v for k, v in fields.items() if k != "Comment"}
        if not base and not left and not climb and plain_one(load_gff(ready[f"{code}.utc"])[0]) == plain_one(load_gff(files[f"{code}.utc"])[0]):
            del ready[f"{code}.utc"]  # the same wish once more
            later.append((code, None, None, {}, {}))
            return
        later.append((code, left, climb, puts, dyes))

    def people(self, wanted, look=True, more=None):
        """Creatures in one go. Their files are written and brought in with the new things of theirs, which stand in self.made; the toolset's own windows do the
        rest: templates, levels, hit points, challenge rating. wanted: [(file name, {setting: value}, blueprint to begin with or "" to change the one that is
        there, [what it wears])], more: other files that come along, {file name: bytes}. -> [(what was set, or None if it is like that already, its picture or None)]"""
        for _, values, *_ in wanted:
            self.folder_known("creature", values)
        self.any_area()
        files = self.files()
        ready, later = self.drafted(wanted)
        self.bring_in({**ready, **(more or {})})
        return self.trained(later, ready, files, look)

    def trained(self, later, ready, files, look=True, go_on=False):
        """What only the toolset's own windows do for creatures whose files were just brought in. later and ready: see drafted(), files: those of the module before. Without look nobody
        opens a window for who has no levels to climb and nothing left to set. go_on: if it fails for one of them, that is said, and the others get theirs -> as people()"""
        out, haks, first, twins, begun, skins = [], self.haks(), {}, {}, {}, {}  # begun: {who climbs: (their fields before, the Climb)}, first: {print: (who, their fields before, what was told)}, twins: {who gets the same levels: the first one}
        for n, (code, left, climb, puts, dyes) in enumerate(later, 1):
            if left is None:
                out.append((None, None))
                continue
            progress.say(f"Levels of {code}", n, len(later))
            now, told, kept = load_gff(self.drv.check.files()[f"{code}.utc"])[0], [], list(self.notes)
            goes_on = climb and {n: level for _, n, level in climb.levels} != {int(c["Class"]): int(c["ClassLevel"]) for c in now.get("ClassList", [])}
            self.seen = None
            if not (left or goes_on or look):
                out.append(([], None))
                continue
            try:
                again = levels.plan(", ".join(f"{name} {level}" for name, _, level in climb.levels), now, haks) if goes_on else None
                same = levels.print_of(now, again) if goes_on and not left and not look else None
                if goes_on and "Template" not in left:  # what a template brings can't be told from what the wizard chose
                    begun[code] = now, again
                if same in first:  # four guards of one kind: the window is slow, and would write the same once more
                    twins[code] = first[same]
                    out.append((first[same][2], None))
                    continue
                self.choose_blueprint("creature", code, then="Edit")
                told = self.fill(left, climb=again, look=look)
                skins |= {code: skin for skin in self.skins}
            except (ValueError, RuntimeError) as err:
                if self.drv.question():
                    raise
                if go_on:
                    kept.append(f"NOT FINISHED: {code} has not all of its levels and settings yet. {err}")
                    self.notes, later = kept, [one for one in later if one[0] != code]
                    out.append((None, None))
                    continue
                old = {name: files[name] for name in ready if name in files}
                if old:
                    self.bring_in(old)
                new = [name[:-4] for name in ready if name not in files]
                raise type(err)(f"{str(err).replace('Nothing was changed.', '').strip().rstrip('.')}. " + (f"Still as before: {', '.join(n[:-4] for n in old)}. " if old else "") + (
                    f"Not finished, but in the palette: {', '.join(new)}. make_person with the name changes them." if new else "")) from None
            if same:
                first[same] = code, now, told
            out.append((told, self.seen))
        self.saved()
        there, again = self.drv.check.files(), {}
        later = [one for one in later if one[1] is not None]
        for code, left, _, puts, _ in later:  # a template puts on things of its own
            has = {i.struct_id: str(i.get("EquippedRes") or "").lower() for i in load_gff(there[f"{code}.utc"])[0].get("Equip_ItemList", [])}
            if "Template" in left and any(row and has.get(wardrobe.SLOTS[slot][1]) != row["resref"].lower() for slot, row in puts.items()):
                fields, kind = load_gff(there[f"{code}.utc"])
                again[f"{code}.utc"] = creatures.written(fields, kind, code, {}, None, {slot: row["resref"] for slot, row in puts.items() if row}, lambda name: wardrobe.blueprint(name, there, haks), there, haks)[0]
        for code, skin in skins.items():
            if HIDE not in worn_by(load_gff(again.get(f"{code}.utc") or there[f"{code}.utc"])[0]):
                again |= self.in_its_skin(code, skin, {**there, **again})
        for code, (one, was, _) in twins.items():
            fields, kind = load_gff(there[f"{code}.utc"])
            again[f"{code}.utc"] = packed(levels.like(was, load_gff(there[f"{one}.utc"])[0], fields), kind)
        settle = levels.Feats(haks)
        for code, (was, climb) in begun.items():
            if code in {one[0] for one in later}:
                fields, kind = load_gff(again.get(f"{code}.utc") or there[f"{code}.utc"])
                if (feats := settle.settled(was, fields, climb)) != (given := [int(one["Feat"]) for one in fields.get("FeatList", [])]):
                    if more := ((levels.TOUGH in feats) - (levels.TOUGH in given)) * sum(level for _, _, level in climb.levels):  # the toolset counted it already, or didn't
                        most = int(fields.get("MaxHitPoints", 0))
                        fields |= {name: gff.Short(most + more) for name in ("MaxHitPoints", "CurrentHitPoints") if name in fields and int(fields[name]) == most}
                    fields["FeatList"] = creatures.feat_list(feats)
                    again[f"{code}.utc"] = packed(fields, kind)
        if again:
            self.bring_in(again)
        for code, _, climb, puts, dyes in later:
            self.as_wanted(load_gff(self.drv.check.files()[f"{code}.utc"])[0], puts, dyes, climb)
        return out

    def spots_for(self, wishes, grounds=None):
        """[[(x, y, what it faces or None)]] in meters for [(Where or None, how many, the room each of them needs around its middle, are they people, the blueprint if it is a thing)]: from a spot, beside
        something, or in the middle of the area, in rows of four, and never where something stands. next_to can be (number of a wish before it, words), for what is
        not placed yet. What needs no room, such as a sound, is right where the other thing is. grounds: the same dict for calls after each other, of which nothing is placed yet"""
        grounds, out, before, gits, paths, hung = {} if grounds is None else grounds, [], set(), {}, {}, {}
        for where, many, room, people, *code in wishes:
            if not where or not many:
                out.append([])
                continue
            area, x, y, next_to, around, facing, _, rooms, lies, among = where
            lies = lies or ("wall" if code and x is None and not next_to and self.at_a_wall(area, code[0]) else "") or (
                "rows 2" if code and x is None and not next_to and many > 3 and self.is_called(area, code[0], furniture.CARRIES) else "")
            lies = lies or ("wall" if code and x is None and not next_to and many > 1 and self.is_called(area, code[0], A_FIGURE) else "")  # four statues stood in a heap in the middle of the temple
            lies = lies or ("stage" if code and x is None and not next_to and self.is_called(area, code[0], A_STAGE) else "")
            if code and x is None and not next_to and not rooms and self.is_called(area, code[0], A_POOL):
                rooms = self.bathing_hall(area)
            if isinstance(next_to, tuple):
                number, next_to = next_to
                if out[number]:
                    area, (x, y), next_to = wishes[number][0].area, out[number][-1][:2], whereto.THERE
            if area not in grounds:
                grounds[area] = self.ground(area)
            ground, told = grounds[area], x is not None and y is not None and not next_to and where not in before
            before.add(where)
            if code and (half := self.overhead(code[0])):  # the garlic hung inside of the chandelier: what stops nobody was in nobody's way
                room = max(room, half)
                if area not in hung:  # and over a table there is room for it
                    hung[area], those = self.ground(area), load_gff(self.drv.check.files()[f"{area}.git"])[0].get("Placeable List", ())
                    hung[area].things = []
                    for one in those:
                        if far := self.overhead(str(one.get("TemplateResRef", ""))):
                            hung[area].fill([spot_of(one)[:2]], far)
                ground = hung[area]
            if told and people and any(math.dist((x, y), spot) < 0.5 for spot in ground.people):
                told = False
            try:
                halls = self.halls(area, rooms) if rooms or lies else {}
                if halls and next_to and x is None:  # the altar in that room, if there are several
                    x, y = roomsense.middle(next(iter(halls.values())))
                if not room:
                    told = x is not None and y is not None and not next_to
                    out.append([(*roomsense.middle(halls[n]), None) for n, its in roomsense.shares(many, halls, among).items() for _ in range(its)] if halls and not next_to and x is None else
                               [(*((x, y) if told else middle_of(self.meant(area, next_to, x, y, ground)) if next_to else (ground.width * TILE / 2, ground.height * TILE / 2)), None)] * many)
                    continue
                if next_to and around == whereto.ALL_AROUND and code:
                    out.append(self.all_around(area, ground, next_to, x, y, code[0]))
                    ground.fill([spot[:2] for spot in out[-1]], room)
                    continue
                if next_to:
                    thing = self.meant(area, next_to, x, y, ground)
                    spots = ground.beside(thing, room, many, people and not around)
                    if around and not facing or isinstance(facing, tuple) and isinstance(facing[0], int):
                        facing = middle_of(thing)
                elif halls and x is None:
                    stands = functools.partial(self.stands, area, gits, code[0], lies) if code and shelf.PLANNERS and shelf.planner().stands else None
                    out.append(self.in_rooms(area, ground, halls, roomsense.shares(many, halls, among), room, facing, people, stands))
                    continue
                elif people and x is None and not ground.people and (by := self.at_the_oasis(area, ground)):
                    spots = ground.row(many, *by, room, False) or ground.somewhere(many, room)
                elif x is None and code and (spots := self.under_the_sky(area, ground, many, room, code[0])):
                    out.append(spots)
                    ground.fill([spot[:2] for spot in spots], room)
                    continue
                else:
                    if people and x is None and ground.people and not self.tileset(area).interior:  # of whom no place is told: not alone at the other end of a desert, where nobody meets them
                        x, y = max(ground.people, key=lambda one: sum(math.dist(one, other) < 15 for other in ground.people))[:2]
                        spots = [spot for spot in ground.row(many, x, y, room, False) if ground.free(*spot, room)]  # it fills up with taken ones
                        spots, x, y = spots if len(spots) == many else ground.somewhere(many, room), None, None
                    else:
                        spots = ground.somewhere(many, room) if x is None or y is None else ground.row(many, x, y, room, told)
                    if x is None and code and self.tileset(area).interior and self.in_a_passage(area, spots) and (halls := self.halls(area, ())):  # the middle of a temple may be a dead end between its rooms: nobody finds the pearl there
                        spots = ground.somewhere(many, room, next(iter(halls.values()))) or spots
                    if not spots:
                        raise ValueError(f"{self.no_room(area, ground, room)} Then the same call once more")
                    self.notes += [f"Only {len(spots)} of {many} found room in {area}"] if len(spots) < many else []
            except ValueError as err:
                self.notes += [why] if (why := f"Not placed: {err}") not in self.notes else []  # once is enough for all that this call makes
                spots = []
            out.append([(*spot, facing or (self.comes_from(area, spot, paths) if people else None)) for spot in spots])
            ground.fill(spots, room, people)
        return out

    def at_the_oasis(self, area, ground):
        """(x, y) at the water of an oasis, or None: where else in a desert would a caravan rest"""
        its = next((one["covers"] for one in self.standing(area) if "oasis" in one["name"].lower()), None) if self.is_outside(area) else None
        middle = its and [(sum(tile[axis] for tile in its) / len(its) + 0.5) * TILE for axis in (0, 1)]
        return next(iter(onground.around_it(ground, middle, its, False)), None) if its else None

    def overhead(self, code):
        """Half of how wide something is that hangs over all heads, in meters, or 0 for what stands on the ground"""
        try:
            piece = furniture.Store(self.haks(), self.drv.check.files())(code.lower())
        except (KeyError, ValueError, OSError, AttributeError):
            return 0
        return max(piece.wide, piece.deep) / 2 if piece and piece.box[2] > 1.8 and max(piece.wide, piece.deep) < 6 else 0

    def at_a_wall(self, area, code):
        return self.is_called(area, code, furniture.AT_WALL)

    def is_called(self, area, code, words):
        """Whether a blueprint is something that has its back to a wall, or a pillar, in an area with walls. Its name may be "Old Bess", so what it was made of counts, too"""
        if not self.tileset(area).interior or not (data := self.drv.check.files().get(f"{code.lower()}.utp")):
            return False
        fields = load_gff(data)[0]
        return any(words.search(re.split(r"\b(?:with|of|on|that|which|and|for|before|beside)\b|[,.;:]", str(fields.get(name) or ""))[0]) for name in ("LocName", "Comment"))

    def all_around(self, area, ground, name, x, y, code):
        """[(x, y, where its front looks to)] of a hedge, a fence or a wall that closes a place in: a room or a garden, the whole area, a house or a thing. Its gap is where one comes to it"""
        files = self.drv.check.files()
        piece, root = furniture.Store(self.haks(), files)(code), load_gff(files[f"{area}.git"])[0]
        deep, its = piece.deep, [[n, thing] for n, thing in self.all_in(area)]
        whole = self.settlement_box(area, name, root)
        tiles = None if whole or name == whereto.THERE or self.called_so(area, name, its) else self.tiles_called(area, name)
        if tiles:
            left, low, right, high = min(t[0] for t in tiles) * TILE, min(t[1] for t in tiles) * TILE, (max(t[0] for t in tiles) + 1) * TILE, (max(t[1] for t in tiles) + 1) * TILE
            boxes = [(left + in_, low + in_, right - in_, high - in_) for in_ in (deep / 2 + 0.3 + n for n in range(6))]
            goal = roomsense.middle(tiles)
        elif whole:
            left, low, right, high = whole
            boxes = [(left - far, low - far, right + far, high + far) for far in (deep / 2 + more for more in (3.0, 2.2, 4.0, 1.5, 5.0, 6.5, 8.0))]
            goal = (left + right) / 2, (low + high) / 2
        else:
            at_x, at_y, turn, (a, b, c, d) = self.meant(area, name, x, y, ground)
            corners = [(at_x + p * math.cos(turn) - q * math.sin(turn), at_y + p * math.sin(turn) + q * math.cos(turn)) for p in (a, c) for q in (b, d)]
            left, right, low, high = (pick(corner[n] for corner in corners) for n in (0, 1) for pick in (min, max))
            boxes = [(left - far, low - far, right + far, high + far) for far in (deep / 2 + more for more in (1.8, 2.4, 3.2, 1.2, 4.2, 5.4))]
            goal = next((spot[:2] for spot in map(spot_of, root.get("Door List", ())) if left - 1 < spot[0] < right + 1 and low - 1 < spot[1] < high + 1), ((left + right) / 2, (low + high) / 2))  # of a house: its door
        paths = self.ways(area)
        way, middle = [] if paths.guessed else [*paths.way(*goal), goal], (ground.width * TILE / 2, ground.height * TILE / 2)
        name = name if re.match(r"(?:the|an?|his|her|their|its|my|our)\s|[A-Z(]", name) else f"the {name}"
        land = self.land(area)
        crossed = {tile: [bool(what) and bool(enclosing.ROAD.search(f"{land.set.called.get(what, what)} {what}")) for what in land.edges_of(*tile)] for tile in land.tiles()} if whole else {}
        roads = [((x + 0.5) * TILE, (y + 0.5) * TILE, north or south, east or west) for (x, y), (north, east, south, west) in crossed.items() if any((north, east, south, west))]
        same = [spot_of(one)[:2] for one in root.get("Placeable List", ()) if str(one.get("TemplateResRef", "")).lower() == code.lower()]
        nature = (lambda x, y: ground.stands(x, y) is False and all(walk.away(thing, x, y) >= 0.35 for thing in ground.things)) if whole else None
        if any(2 * sum(any(math.dist(one[:2], spot) < 1.5 for spot in same) for one in bare.pieces) > len(bare.pieces)
               or whole and len(same) > 2 and 1.3 * sum(any(math.dist(one[:2], spot) < 1.5 for one in bare.pieces) for spot in same) > len(same) for bare in (enclosing.ring(enclosing.wide_enough(box, piece.wide, deep), piece.wide, deep, way, middle, lambda x, y: True, roads) for box in boxes) if same):
            raise ValueError(f"It goes around {name} in {area} already")  # the same call again made a second one outside of the first
        wanted = enclosing.side_said(footprint.wish_in(load_gff(files[f"{code.lower()}.utp"])[0].get("Comment", "")) or "") if f"{code.lower()}.utp" in files else None
        found = enclosing.best(boxes, piece.wide, deep, way, middle, lambda x, y: ground.free(x, y, 0.35), roads, nature, wanted)
        for _ in range(4 * bool(whole and found and not paths.guessed)):  # who comes through the gap has to get out of it on the other side, too
            lost = enclosing.cut_off(paths, found.pieces, piece.wide, deep)
            if len(lost) * paths.step ** 2 < 12:
                break
            steps = paths.way(*paths.spot(max(lost, key=lambda cell: paths.far[cell])))
            shut = next(((one, spot) for spot in steps for one in found.pieces if math.dist(one[:2], spot) < 0.75 * piece.wide), None)
            if not shut:
                break
            (px, py, (_, to_y)), spot = shut
            flat = to_y != py  # it stands on the south or north side
            roads = [*roads, (spot[0] if flat else px, py if flat else spot[1], flat, not flat)]
            found = enclosing.best(boxes, piece.wide, deep, way, middle, lambda x, y: ground.free(x, y, 0.35), roads, nature, wanted) or found
        if not found:
            raise ValueError(f"No ring of it finds room around {name} in {area}: too much stands there")
        wide = enclosing.ROAD_GAP if any(math.dist(found.gap, spot[:2]) < 5.1 for spot in roads) else enclosing.GAP
        self.notes.append(f"It goes all around {name}, {len(found.pieces)} pieces. One comes in through a gap of {wide:g} m on the {found.side} side, at ({found.gap[0]:g}, {found.gap[1]:g}) m"
                          + (". Rocks, trees or water close the rest of it" if found.shut else "") + (f". {found.left_out} more had no room, for something stands there" if found.left_out else ""))
        return found.pieces

    def settlement_box(self, area, name, root):
        """The box around a whole village or camp: around its houses, or around all that belongs to its fire and its tents. None if no such place is meant or nothing stands there"""
        if not (hit := enclosing.SETTLED.fullmatch(name.strip())) or self.tileset(area).interior:
            return None
        houses = [thing[3] for _, thing in ((one["name"], (0, 0, 0, (min(c for c, _ in one["covers"]) * TILE, min(r for _, r in one["covers"]) * TILE, (max(c for c, _ in one["covers"]) + 1) * TILE,
                                                                     (max(r for _, r in one["covers"]) + 1) * TILE))) for one in self.standing(area) if not re.search(r"exit|entrance|ramp|stairs", one["name"], re.I))]
        things, haks = [], self.haks()
        for one in root.get("Placeable List", ()):
            if re.search(r"hedge|fence|palisade|railing|\bwall$", " ".join(names_of(one)), re.I):
                continue  # what goes around it already is no part of it: the second ring stood outside of the first
            x, y = spot_of(one)[:2]
            a, b, c, d = walk.ground_of("placeable", one, haks) or (-0.5, -0.5, 0.5, 0.5)
            far = max(map(abs, (a, b, c, d)))
            things.append((" ".join(names_of(one)), (x - far, y - far, x + far, y + far)))
        if hit["camp"]:
            first = [box for called, box in things if re.search(r"camp|tent|bed ?roll", called, re.I)]
            return enclosing.all_of(enclosing.together([box for _, box in things], first[:1], 7.0)) if first else enclosing.all_of(houses) if houses else None
        return enclosing.all_of(enclosing.together([box for _, box in things], houses, 6.0)) if houses else None

    def under_the_sky(self, area, ground, many, room, code):
        """[(x, y, where its front looks to)] for a thing outside of which nobody said where: with all the rest that stands there, see openair.py, and not somewhere else. [] if the area is no such place"""
        if self.tileset(area).interior or not (called := self.room_called(area, ""))[0]:
            return []
        files, store = self.drv.check.files(), furniture.Store(self.haks(), self.drv.check.files())
        root, bare = load_gff(files[f"{area}.git"])[0], walk.Walk(files[f"{area}.are"], self.tileset(area), self.haks())
        try:
            piece = store(code)
        except ValueError:  # nothing is seen of it
            return []
        there, busy = placed.standing(files[f"{area}.git"], bare, store)
        doors = [spot_of(door)[:2] for door in root.get("Door List", ())]
        layout = arrange.Layout(openair.opened(space.Room(space.Space(bare), called[1], doors), doors), "plain", random.Random(1), store, there, busy)
        sky, out = openair.Scene(layout, openair.names_in(root)), []
        title = next((row["path"][-1] for row in self.blueprints("placeable") if row["resref"].lower() == code.lower()), code)
        while len(out) < many and (spot := sky.spot_for(title, piece.wide, piece.deep, lambda x, y: ground.free(x, y, min(room, 1.5)))):
            layout.put(piece, *spot, "")
            out.append((*spot[:2], (spot[2] + 180) % 360))
        return out if len(out) == many else []

    def comes_from(self, area, spot, paths):
        """Where somebody looks if nobody said it: a few steps back on the way on which one comes to them. Who stands right at the way in looks to the middle, as all do while nobody knows a way in, and
        whoever is there already to the south, from where the toolset and most pictures look. paths: {area: its ways}, for the next one"""
        if area not in paths:
            try:
                paths[area] = self.ways(area)
            except (KeyError, ValueError):  # nobody knows how one gets there
                paths[area] = None
        if not paths[area]:
            return None
        ground, back = paths[area].ground, [] if paths[area].guessed else reversed(paths[area].way(*spot))
        middle = ground.width * TILE / 2, ground.height * TILE / 2
        return next((step for step in back if math.dist(step, spot) > 4), None) or (middle if math.dist(middle, spot) > 1 else (spot[0], spot[1] - 5))

    def no_room(self, area, ground, room=0.0):
        """Why nothing finds a place in an area, and the call that makes one"""
        if not ground.bare():
            return f"No free spot is left in {area} for something {2 * room:.1f} m wide. Take away what stands there, or make {area} larger: shape_terrain(\"{area}\", [{{\"do\": \"size\", \"what\": \"...\"}}])."
        if self.tileset(area).interior:
            return f"There is no floor in {area} yet, all of it is wall. shape_terrain(\"{area}\", [{{\"do\": \"rooms\", \"what\": \"an empty hall\"}}]) makes a hall of it, other words make other rooms."
        return f"There is no ground in {area} on which anybody can stand, only water or air. Place a building first, such as a ship, or paint ground: shape_terrain. describe_tileset names what there is."

    def in_a_passage(self, area, spots):
        """Whether one of these spots lies in none of the rooms of an area that has some"""
        rooms = [tiles for tiles, _ in self.rooms_in(area).values()]
        return bool(rooms) and any(all((int(x // TILE), int(y // TILE)) not in tiles for tiles in rooms) for x, y, *_ in spots)

    def passages(self, area):
        """The tiles between the rooms of an area on which one can walk, and those of rooms that are called a corridor"""
        rooms, ground = self.rooms_in(area).values(), self.ground(area)
        rows = [spot for spot in self.land(area).tiles() if ground.some_floor(*spot)]
        return {*rows} - {tile for tiles, _ in rooms for tile in tiles} | {tile for tiles, kind in rooms if re.search(rf"\b{roomsense.PASSAGE}\b", kind or "", re.I) for tile in tiles}

    def in_the_passage(self, area, sentence, room):
        """"Something in the dark passage" -> "Something at 25, 15": in the middle of what lies between the rooms, at its freest spot. As it was where there is none, and where a room is called so"""
        if not (hit := roomsense.IN_A_PASSAGE.search(roomsense.unspoken(sentence))) or not self.tileset(area).interior or not self.rooms_in(area):
            return sentence
        tiles, ground = self.passages(area), self.ground(area)
        spots = tiles and sorted(ground.somewhere(12, room, tiles), key=lambda spot: -min([2.5, *(math.dist(spot[:2], one) for one in ground.small)]))  # not in the boards of a broken bridge, though nobody bumps into them
        return f"{sentence[:hit.start()]}at {spots[0][0]:g}, {spots[0][1]:g}{sentence[hit.end():]}" if spots else sentence

    def bathing_hall(self, area):
        """(the number of the room for a pool,) or (): the one that is called so, and only then one that is furnished like that, for a changing room has a wardrobe and a bench as well"""
        every = self.rooms_in(area) if self.tileset(area).interior else {}
        names = getattr(every, "names", None) or {}
        return tuple([*(n for n in every if re.search(r"\bbath", names.get(n) or "", re.I)), *(n for n, one in every.items() if re.match("bath", one[1] or "", re.I))][:1])

    def halls(self, area, rooms):
        """{number: its tiles} of these rooms, or of the largest one if none is told"""
        if not rooms:
            n, tiles, _ = self.room_called(area, "", anew=True)
            return {n: tiles} if n else {}
        every = self.rooms_in(area)
        return {n: every[n][0] for n in rooms if n in every}

    def stands(self, area, gits, code, lies, n, many):
        """Where things stand well in a room, as the library for rooms knows it, see shelf.Planner. gits: {area: its .git with what this call has put there}"""
        spots, gits[area] = shelf.planner().stands(self.plan(), area, gits.get(area) or self.drv.check.files()[f"{area}.git"], n, code, many, lies)
        return spots

    def in_rooms(self, area, ground, halls, many, room, facing, people, stands=None):
        """So many as many {number: how many} says in each of these rooms {number: tiles}: things where stands(number, how many) says, others on open floor. Of whom nobody said where they
        look, they look to where one comes in -> [(x, y, what it faces)]"""
        out, paths, wanted = [], self.ways(area) if not facing else None, many
        for n, tiles in halls.items():
            many = wanted[n]
            good = stands(n, many) if stands else []
            out += [(x, y, facing or turn) for x, y, turn in good]
            ground.fill([spot[:2] for spot in good], room, people)
            spots = ground.somewhere(many - len(good), room, tiles) if len(good) < many else []
            ground.fill(spots, room, people)
            if len(good) + len(spots) < many:
                self.notes.append(f"Only {len(good) + len(spots)} of {many} found room at ({', '.join(f'{v:.0f}' for v in roomsense.middle(tiles))}) m")
            for spot in spots:
                come = next((step for step in paths.way(*spot) if (int(step[0] // TILE), int(step[1] // TILE)) in tiles), None) if paths else None
                out.append((*spot, facing or (come if come and math.dist(come, spot) > 1 else None)))
        return out

    def anew(self, before, signed=False, kind="creature"):
        """The placed copies of these blueprints, field by field: what is still as in the old blueprint becomes as in the new one, and what is different stays, for they sit, serve or were
        changed by hand. before: {file name: its old fields}, signed: see brought -> [what to say]"""
        plan, said = self.plan(), {}
        kept, haks = plan.drv.check.kept, plan.haks()
        find = whole.finder(kept, tuple(haks))
        saved = lambda fields: whole.as_saved(kind, gff.Struct(0, **fields), find)  # what a blueprint of old lacks isn't something that its copy has of its own
        for name in [one for one in kept if one.endswith(".git")]:
            (root, form), touched = load_gff(kept[name]), False
            for its_kind, entry in copies_in(root):
                if its_kind != kind or not (old := before.get(code := str(entry.get("TemplateResRef") or entry.get("ResRef") or "").lower())):
                    continue
                now, old = saved(entry), saved(old)
                entry.clear()
                entry.update(now)
                alike = all(entry.get(key) == old.get(key) for key in ("BaseItem", "AddCost", "PropertiesList"))  # all that a price comes from
                new, stays, mine = saved(load_gff(kept[f"{code}.{ENDINGS[kind]}"])[0]), [], {}
                if face := shelf.face_given(entry, old, haks) if kind == "creature" else None:  # one of a crowd, each with a face and clothes that came by themselves: they follow, too, as far as nobody changed them since
                    its = shelf.another(old, face, haks, kept)
                    first = lambda key: key[1:] if key[0] == "x" and key[1:] in its else key  # the second number of a head goes with the first, also where only the first was given once
                    mine = {key: value for key, value in its.items()
                            if (carried(entry) == carried({key: value}) if key == "Equip_ItemList" else entry.get(first(key)) == its[first(key)])}
                    entry.update({key: old[key] for key in mine if key in old})
                for key, value in new.items():
                    worn = key == "Equip_ItemList"
                    if key in NOT_COPIED or key == "Cost" or (carried(new) == carried(old) if worn else value == old.get(key)):
                        continue
                    if carried(entry) == carried(old) if worn else entry.get(key, old.get(key)) == old.get(key):
                        entry[key] = value
                    elif (carried(new) != carried(entry) if worn else value != entry.get(key)) and key != "Tag":
                        stays.append(key)
                if "Cost" in entry and alike:  # nobody gives it, it is worked out: a stack of three costs three times as much
                    entry["Cost"] = gff.Dword(round(price_of_one(new) * max(1, int(entry.get("StackSize", 1)))))
                entry.update({key: value for key, value in shelf.another(new, face, haks, kept).items() if key in mine} if face else {})
                said.setdefault(code, []).append((str(entry.get("Tag", "")), stays))
                touched = True
            if touched:
                plan.kept(name, root, form)
        if said:
            self.brought(plan, signed=signed)
        out = []
        for code, copies in said.items():
            out.append(f"{len(copies)} placed {'copy' if len(copies) == 1 else 'copies'} of {code} changed, too")
            out += [f"But {tag} of its own keeps {', '.join(SAID.get(key, key) for key in stays)}: set_properties changes that" for tag, stays in copies if stays]
        return out

    def go_along(self, before):
        """What stands in the areas goes with its blueprint, once that was made anew and is in the module. before: {file: bytes} of these blueprints as they were -> [what to say]"""
        plan = self.plan()
        copies, said = followed(plan.drv.check.files(), before)
        if copies:
            plan.drv.check.kept |= copies
            self.brought(plan)
        return said

    def renew(self, before, kind="creature"):
        """Changes the copies of blueprints, those in the areas and those that somebody carries, sells or keeps in a chest. before: {file name: the old fields of the blueprint} -> what to say.
        The toolset's own Update Instances does it. It replaces everything of a copy but its place, its size and where it looks to, and of what somebody holds how it lies there: so where a copy
        has something of its own, a tag, a chair, another cloak, a stack of ten or a variable, that stays, and it gets the rest: see anew()"""
        same, others = {}, {}
        own = {"Equip_ItemList", *NOT_COPIED, *(("Dropable", "Pickpocketable", "Infinite", "Cost") if kind == "item" else ())}  # what it costs is worked out for each copy, nobody gives it
        files = self.drv.check.files()
        find = functools.cache(lambda: whole.finder(files, tuple(self.haks())))
        apart = lambda old, its: {key for key, value in old.items() if key in its and key not in own and its[key] != value} or its.get("VarTable", []) != old.get("VarTable", []) or carried(its) != carried(old)
        for name, data in files.items():
            for its_kind, entry in copies_in(load_gff(data)[0]) if name.endswith(".git") else ():
                code = str(entry.get("TemplateResRef") or entry.get("ResRef") or "").lower()
                if its_kind != kind or (old := before.get(code)) is None:
                    continue
                alone = apart(old, entry) and apart(*(whole.as_saved(kind, gff.Struct(0, **one), find()) for one in (old, entry)))  # see anew()
                (others if alone else same).setdefault(code, []).append(str(entry.get("Tag", "")))
        same = {code: tags for code, tags in same.items() if code not in others}  # its list would have to be ticked one by one, and equal tags look alike there
        said = []
        if same:
            self.any_area()  # without an open area there is no palette
        for code, tags in same.items():
            self.choose_blueprint(kind, code, then="Update Instances")
            last = ""
            for _ in range(1200):
                if (asked := self.drv.question()) and asked[1] != last:  # it stays there for a moment after its answer
                    last = asked[1]
                    self.do("button", text="Yes" if re.search("all areas|inside a container", last, re.I) else "No" if "see a list" in last else "OK")
                    if "Finished" in last:
                        break
                self.desk.panic.sleep(0.05)
            else:
                raise RuntimeError("The toolset is still updating the copies. Look.")
            said.append(f"{len(tags)} placed {'copy' if len(tags) == 1 else 'copies'} of {code} changed, too")
        if said:
            self.waiting()
            self.saved()
        return said + (self.anew({code: before[code] for code in others}, kind=kind) if others else [])

    def hide(self, values):
        """What a half-dragon has to wear besides, if its template is wanted: a skin that is safe from what it breathes"""
        color = next((dragon_of(value) for name, value in values.items() if CHOSEN.get(plain(name)) == "template"), "")
        if not color:
            return []
        breath = DRAGONS[color][1]
        if breath in HIDES:
            return [f"creature hide: {HIDES[breath]}"]
        code = f"halfdragon_{breath.lower()}"[:16]
        if f"{code}.uti" not in self.files():
            self.made[code] = wardrobe.copied(HIDES["Frost"], code, f"{color.title()} Half-Dragon Properties", {}, None, self.haks(), instead={(20, 7): AGAINST[breath]})
        return [f"creature hide: {code}"]

    def source(self, kind, what):
        """The fields of a blueprint, by its name in the palette or its file name"""
        rows, name = self.blueprints(kind), what.strip().lower()
        hits = [r for r in rows if r["resref"].lower() == name] or best(rows, [part.strip() for part in what.split(">")], lambda r: r["path"])
        name = f"{hits[0]['resref'].lower() if hits else name}.{ENDINGS[kind]}"
        return load_gff(self.drv.check.files().get(name) or found_file(name, self.haks())[0])[0]

    # ---- classes and levels ----------------------------------------------------------
    def classes(self, values, creature):
        """-> (the other values, the plan for "Classes": "Fighter 6, Blackguard 4" or None)"""
        if not (names := [name for name in values if name.strip().lower() in levels.ASKED]):
            return values, None
        rest = {name: value for name, value in values.items() if name not in names}
        plan = levels.plan(", ".join(str(values[name]) for name in names), creature, self.haks(), rest)
        self.notes += plan.notes
        return rest, plan

    def climb(self, plan):
        """In the open window of a creature: first what its classes ask for, then the levels through the toolset's Levelup Wizard. It adds hit points, feats, skills
        and spells, which a number typed into the box for the level does not."""
        self.cells({**{name: ("Skills", "Rank", rank) for name, rank in plan.skills.items()}, **{name: ("Feats", "Assigned", True) for name in plan.feats}})
        if plan.scores or plan.fresh:
            self.do("tab", tab="Statistics")
            for name, value in {**plan.scores, **({"Base Hit Points": plan.points} if plan.fresh else {})}.items():
                self.do("field", id=name, value=str(value))
        self.do("tab", tab="Classes")
        if plan.alignment:
            self.do("field", id="Alignment", value=plan.alignment)
        if plan.fresh:
            has = {f.get("label"): str(f.get("value") or "").strip() for f in self.desk.fields()}
            for n in range(8, 1, -1):
                if has.get(f"Class{n}"):
                    self.do("field", id=f"Class{n} Level", value="1")  # or the toolset still counts them, and says that 180 levels are too many
                    self.do("field", id=f"Class{n}", value=" ")
            self.do("field", id="Class1", value=plan.levels[0][0])
            self.do("field", id="Class1 Level", value="1")
        self.do("button", text="Levelup Wizard")
        boxes = {f.get("part"): str(f.get("value") or "") for f in self.desk.fields()}
        there = [boxes.get(f"eClass{n}", "").strip() for n in range(1, 9)]
        for name, _, level in plan.levels:
            if name not in there:
                self.do("choose", path=[name])
                self.do("button", text="Add Class")
                there[there.index("")] = name
            self.do("field", id=f"eClass{there.index(name) + 1}Level", value=str(level))
        self.do("button", text="OK")
        for _ in range(60):
            if self.drv.question() or self.desk.form()["class"] == "TdlgCreatureEdit":
                break
            self.desk.panic.sleep(0.1)
        if asked := self.drv.question():
            self.do("button", text="OK")
            self.do("button", text="Cancel")
            raise ValueError(f"The toolset refused: {' '.join(asked[1].split())} Nothing was changed.")

    def cells(self, wanted):
        """Skills and feats of the open creature. wanted: {name: (tab, column, value)}"""
        for name, (tab, column, value) in sorted(wanted.items(), key=lambda one: one[1][0]):
            tabs, front = next(iter(self.desk.tabs()), (0, [None], 0))[1:]
            if not (0 <= front < len(tabs)) or tabs[front] != tab:
                self.do("tab", tab=tab)
            self.do("cell", row=name, column=column, value=str(value).lower())

    # ---- colors and equipment --------------------------------------------------------
    def of_parts(self, values, wears, creature):
        """Skin, hair, head, gender and clothes only show on a look that is made of parts. Many of the game's people have a ready-made one: they get that of their
        race. For monsters there is none."""
        dyed = [name for name in values if set(colors.layers_of(name)) & set(colors.BODY)]
        into = lambda wish: wish.slot or next(iter(wardrobe.kind_of(wardrobe.blueprint(wish.row["resref"], self.files(), self.haks()), self.haks())[2]), "")
        dressed = any(cut or (wish.row or wish.dyes) and into(wish) in wardrobe.CLOTHES for wish, cut in self.wishes(wears))
        if not dyed and not dressed and not {name.strip().lower() for name in values} & {"head", "gender", "phenotype"}:
            return values
        look, parts, _ = wardrobe.body(creature, values, self.haks())
        if parts:
            return values
        race = int(creature.get("Race", -1))
        if 0 <= race <= 6 and not any(name.strip().lower() == "appearance" for name in values):
            whole = look
            look, _, _ = wardrobe.body({"Appearance_Type": race}, {}, self.haks())
            self.notes.append(f"its look is now {look}, made of parts. {whole} is one whole model, on which no color and no clothes show")
            return {"Appearance": look, **values}
        if dyed:
            raise ValueError(f"{look} is one whole model, and the toolset can't color it. Looks made of parts can be colored: set Appearance to Human, Elf, Dwarf, Gnome, Halfling, "
                             "Half-Elf or Half-Orc in the same call. For a color of its own on a whole model: make_monster with textures. Nothing was changed.")
        if dressed:
            self.notes.append(f"{look} is one whole model: what it wears works, but does not show. Weapons do")
        return values

    def haks(self):
        return tuple(content.in_module(self.drv.check)[0])

    def item_values(self, values, item):
        """Colors of an item by words. Armor, helmets and cloaks have a chart with six dyes, which fill() uses. The three parts of a weapon come in a few
        ready-made colors, each a choice of its own; all other things only have pictures."""
        parts = {name: values[name] for name in values if name.strip().capitalize() in wardrobe.HAFT and not str(values[name]).strip().isdigit()}
        dyes = {name: values[name] for name in values if colors.layers_of(name)}
        if not dyes and not parts:
            return values
        label, model, _ = wardrobe.kind_of(item, self.haks())
        if model in (wardrobe.LAYERED, wardrobe.ARMOR) and not parts:
            return {**{name: value for name, value in values.items() if name not in dyes}, **wardrobe.spread(dyes, item, self.haks())}
        if model != wardrobe.THREE:
            raise ValueError(f"A {label} has no colors in the toolset, only ready-made looks: read_choices on its Appearance tab. make_thing makes one in any color: 'a red {label}'.")
        wish = {**({"Color": next(iter(dyes.values()))} if dyes else {}), **{name.strip().capitalize(): text for name, text in parts.items()}}
        return {**{name: value for name, value in values.items() if name not in dyes and name not in parts}, **wardrobe.weapon_fields(item, wish, self.haks())}

    def wishes(self, wears, who=None):
        """[(Wear, (wardrobe.Cut, its wish))]: one of them for each phrase, both if a color may be meant for what is worn or for a new one. who: the fields of whoever wears it"""
        out, rows, haks, who = [], self.blueprints("item"), self.haks(), who or {}
        for phrase in [wears] if isinstance(wears, str) else wears:
            cut, wear = wardrobe.cut_for(phrase), None
            fits = lambda one: (cut[0], cut[0].fitted(cut[1], one)) if cut and cut[0].fitted else cut
            cut = fits(who)
            try:
                wear = wardrobe.understood(phrase, rows)
            except ValueError:
                if not cut:
                    raise
            if cut and wear and wear.dyes:
                wear = wear._replace(row=None, slot=cut[1].slot)  # "a blue cloak" is not the red one that somebody else wears
            elif cut and wear and wear.row:
                item = wardrobe.blueprint(wear.row["resref"], self.files(), haks)
                others = cut[0].fitted and not cut[0].same(item, cut[1], haks) and any(cut[0].same(item, fits({**who, "Gender": other})[1], haks) for other in (0, 1))
                if others or cut[1].slot not in wardrobe.kind_of(item, haks)[2]:
                    wear = None  # those that were made for a woman aren't for a man, and the "Rags" of the palette are something to carry
            out.append((wear, None if wear and not wear.dyes else cut))
        return out

    def outfit(self, wears, creature, values=None, later=False):
        """-> ({slot: palette row, or None to empty it}, {slot: what is worn there now}). Things in colors of their own become blueprints of the module first,
        or, later, only stand ready in self.made"""
        rows, haks = self.blueprints("item"), self.haks()
        worn = {gameplay.SLOTS.get(i.struct_id): str(i.get("EquippedRes") or i.get("TemplateResRef") or "").lower() for i in creature.get("Equip_ItemList", [])}
        plan, puts, lost = [], {}, ()
        for wish, new in self.wishes(wears, {**creature, **({"Gender": str(values["Gender"]).lower() == "female"} if "Gender" in (values or {}) else {})}):  # everything is looked up before anything is made
            cut, own = new or (None, None)
            if cut and not own.said and worn.get(own.slot):  # one of its own keeps its shape, and its trim unless that is meant
                mine = wardrobe.blueprint(worn[own.slot], self.files(), haks)
                if again := next(filter(None, (cut.changed(name, own, mine) for name in names_of(mine))), None):
                    puts[own.slot] = self.cut_anew(cut, again)
                    continue
            if cut and (own.said or not wish or not worn.get(own.slot)):
                puts[own.slot] = self.cut_anew(cut, own)
                continue
            row = wish.row
            if not row and not wish.dyes:
                puts[wish.slot] = None
                continue
            if not row:
                if not worn.get(wish.slot):
                    raise ValueError(f"It wears nothing there ({wish.slot}): name the item, such as 'black full plate'. Nothing was changed.")
                row = wardrobe.found(worn[wish.slot], rows)
                if not row:
                    raise ValueError(f"What it wears there ({worn[wish.slot]}) is in no palette, so it can't be copied and dyed. Name another item. Nothing was changed.")
            item = wardrobe.blueprint(row["resref"], self.files(), haks)
            label, _, slots = wardrobe.kind_of(item, haks)
            free = [s for s in slots if s not in puts]
            slot = wish.slot or next(iter(free or slots), None)
            if slot not in slots:
                raise ValueError(f"A {label} can't be worn there ({slot or 'anywhere'})." + (f" It goes to: {', '.join(slots)}." if slots else "") + " Nothing was changed.")
            title = wish.title if wish.row else wardrobe.renamed(row["path"][-1], wish.title, rows)
            lost += wish.lost
            puts[slot] = row
            plan.append((slot, row, item, wish.dyes, title))
        right, left = (puts[hand]["resref"] if puts.get(hand) else None if hand in puts else worn.get(hand) for hand in ("right hand", "left hand"))
        if right and left and wardrobe.both_hands(held := wardrobe.blueprint(right, self.files(), haks), wardrobe.body(creature, values or {}, haks)[2], haks):
            if puts.get("left hand") and puts.get("right hand"):
                raise ValueError(f"It needs both hands for the {wardrobe.kind_of(held, haks)[0]} in its right one ({right}), so nothing fits into the left one. Nothing was changed.")
            gone, code = ("right hand", right) if puts.get("left hand") else ("left hand", left)  # what was asked for stays: "a kobold with a torch" has a crossbow of its own
            puts[gone] = None
            self.notes.append(f"{gone}: emptied ({code}), for the {wardrobe.kind_of(held, haks)[0]} needs both")
        for slot, row, item, dyes, title in plan:
            if dyes:
                puts[slot] = self.dyed(row, item, dyes, title)
        if lost:
            self.notes.append(f"not used: {', '.join(map(repr, lost))}, for the clothes of the game have no gems")
        if self.made and not later:
            self.bring_in()
            rows = self.blueprints("item")
            puts = {slot: row and wardrobe.found(row["resref"], rows) for slot, row in puts.items()}
        return puts, worn

    def cut_anew(self, cut, wish):
        """The palette row of clothes that a library makes, see wardrobe.Cut. If they are new, they stand in self.made now"""
        files, haks = self.files(), self.haks()
        for name, data in files.items():
            if name.endswith(".uti") and wish.title.lower() in names_of(e := load_gff(data)[0]) and cut.same(e, wish, haks):
                if again := wardrobe.found(name[:-4], self.blueprints("item")):
                    return again
        code = wardrobe.code_of(wish.title, {n[:-4] for n in files if n.endswith(".uti")})
        self.made[code] = cut.item(wish, code, haks)
        self.notes.append(f"new item {code} ({wish.title}), {cut.about}" + (f". Not used: {', '.join(wish.unused)}" if wish.unused else "") + cut.after)
        return wardrobe.found(code, self.blueprints("item"))

    def dyed(self, row, item, dyes, title):
        """The palette row of an item in other colors: the module's own copy of it. If there is none yet, it stands in self.made now"""
        files, haks = self.files(), self.haks()
        fields, told, like = self.colored(item, dyes)
        for name, data in files.items():
            if name.endswith(".uti") and (e := load_gff(data)[0]) and int(e["BaseItem"]) == int(item["BaseItem"]) and like(e) and title.lower() in names_of(e):
                if again := wardrobe.found(name[:-4], self.blueprints("item")):
                    return again
        code = wardrobe.code_of(title, {n[:-4] for n in files if n.endswith(".uti")})
        self.made[code] = wardrobe.copied(row["resref"], code, title, fields, files, haks)
        self.notes.append(f"new item {code} ({title}): {told}")
        return wardrobe.found(code, self.blueprints("item"))

    def colored(self, item, dyes):
        """-> ({field of its file: number}, what to say, whether another item of this kind has these colors) for an item in other colors"""
        haks, wanted = self.haks(), self.item_values(dyes, item)
        if wardrobe.kind_of(item, haks)[1] in (wardrobe.LAYERED, wardrobe.ARMOR):
            found, _ = colors.numbers(wanted, haks, colors.WORN)
            return ({SAVED[layer]: n for layer, n in found.items()}, ", ".join(colors.told(found, haks)),
                    lambda e: all(int(e.get(SAVED[layer], -1)) == n for layer, n in found.items()))
        fields, said = {}, []
        for part, n in wardrobe.PLACE.items():
            shape, color = (int(wanted.get(f"cbWeapon{part}{word}", now)) for word, now in zip(("", "Color"), divmod(int(item.get(f"ModelPart{n}", 11)), 10)))
            if any(f"cbWeapon{part}{word}" in wanted for word in ("", "Color")):
                fields[f"ModelPart{n}"] = shape * 10 + color
                said.append(f"{part.lower()} {next((dyes[name] for name in (part, part.lower(), 'Color', 'Metal') if name in dyes), f'{shape * 10 + color}')}")
        return fields, ", ".join(said), lambda e: all(int(e.get(name, 0)) % 10 == value % 10 for name, value in fields.items())

    def dye(self, found):
        """Chooses squares in the color chart of the open window. found: {layer: number}"""
        self.do("tab", tab="Appearance")
        try:
            self.do("button", text="Color ...")
        except ValueError as err:
            if "greyed out" not in str(err):
                raise
            raise ValueError("The toolset can't color this look. Set Appearance to one that is made of parts, such as Human, in the same call. Nothing was changed.") from None
        for layer, number in found.items():
            self.do("color", part=layer, number=number)
        self.do("button", text="OK")

    def dress(self, puts, worn):
        """In the open window of a creature: takes off what is in the way, and puts on what is wanted"""
        self.do("button", text="Inventory ...")
        for _ in range(100):  # first it warns that the game may take things off again that somebody can't use
            if self.desk.form()["class"] == "TdlgInventory":
                break
            if self.drv.question():
                self.do("button", text="OK")
            self.desk.panic.sleep(0.1)
        else:
            raise RuntimeError("The inventory didn't open. Look.")
        side = None
        for slot, row in sorted([*((slot, None) for slot in puts if worn.get(slot)), *((slot, row) for slot, row in puts.items() if row)],
                                key=lambda both: (bool(both[1]), both[0] in wardrobe.NATURAL)):  # first everything off: a greatsword would put the shield into the backpack
            wanted = "Natural Equipment" if slot in wardrobe.NATURAL else "Standard Equipment"
            if wanted != side:
                self.do("tab", tab=wanted)
                side = wanted
            picture = wardrobe.SLOTS[slot][0]
            if not row:
                self.do("wear", slot=picture)
                self.answered(slot)
            else:
                self.do("tab", tab=f"{row['tab']} Items")
                same = [r for r in self.blueprints("item") if (r["tab"], r["path"]) == (row["tab"], row["path"])]
                self.do("wear", slot=picture, path=row["path"], number=[r["resref"] for r in same].index(row["resref"]) + 1 if len(same) > 1 else None)
                self.answered(slot)
        self.do("button", text="OK")
        for _ in range(60):
            if asked := self.drv.question():  # every other time it stumbles over a cloak here. It has taken over everything by then, and what is saved gets compared
                raise RuntimeError(f"Not finished. {popups.describe(asked)}")
            if self.desk.form()["class"] == "TdlgCreatureEdit":
                break
            self.desk.panic.sleep(0.1)

    def answered(self, slot):
        """What the toolset asks when something is put on: a feat that is needed for it is added"""
        for _ in range(8):
            if not (asked := self.drv.question()):
                return
            if re.search(r"\bfeats?\b|proficien", asked[1], re.I) and any(b.lower() == "yes" for b in asked[2]):
                self.do("button", text="Yes")
                self.notes.append(f"{slot}: it got the feat it needs for that")
            else:
                raise RuntimeError(f"Nothing was saved. {popups.describe(asked)}")

    def as_wanted(self, entry, puts, dyes, climb=None):
        """Compares what was saved with what was wanted. entry: the creature's or item's fields"""
        has = {gameplay.SLOTS.get(i.struct_id): str(i.get("EquippedRes") or i.get("TemplateResRef") or "").lower() for i in entry.get("Equip_ItemList", [])}
        wrong = [f"{slot} has {has.get(slot) or 'nothing'}" for slot, row in puts.items() if has.get(slot, "") != (row["resref"].lower() if row else "")]
        wrong += [f"{layer} is {entry.get(SAVED[layer])}, not {n}" for layer, n in dyes.items() if int(entry.get(SAVED[layer], -1)) != n]
        if climb and (got := {int(c["Class"]): int(c["ClassLevel"]) for c in entry.get("ClassList", [])}) != (want := {n: level for _, n, level in climb.levels}):
            wrong.append(f"its classes are {got}, not {want}")
        if wrong:
            raise RuntimeError(f"Saved, but not as wanted: {', '.join(wrong)}. Look at it.")

    def needs_area(self):
        """For what the toolset only does in a window that needs an open area, such as levels: said before anything is written, and before somebody says yes to it"""
        if not self.drv.areas():
            raise ValueError("The toolset shows blueprints only while an area is open, and this module has none yet. Make one with new_area.")

    def any_area(self):
        """The palette with the blueprints is only there while an area is open: open the smallest."""
        if not self.drv.front_area():
            size = lambda area: math.prod(int(self.drv.check.fields(f"{area}.are", side)) for side in ("Width", "Height"))
            self.needs_area()
            self.drv.show_area(min(self.drv.areas(), key=size))

    def in_tree(self, tree, path, last=False):
        """How to choose a row of one certain tree, if others on screen have the same."""
        rows = [(hwnd, row) for hwnd, kind, _ in self.desk.lists() if kind == "TTreeView" for _, row in self.desk.follow(hwnd, path)]
        mine = [n for n, (hwnd, _) in enumerate(rows, 1) if hwnd == tree]
        return {"path": path, **({"number": mine[-1 if last else 0]} if len(rows) > 1 and mine else {})}

    def all_of(self, item, add, remove):
        """What the window has to be told, row by row, so that all comes and goes that belongs to a property of our own"""
        return itemeffects.Effects(item, reckoning.Book(self.haks())).whole(add, remove)

    def effects(self, add, remove):
        """Add and remove effects of the item whose window is open. -> all it has then, as the toolset shows them"""
        self.do("tab", tab="Properties")
        trees = [hwnd for hwnd, kind, _ in self.desk.lists() if kind == "TTreeView"]
        offered = max(trees, key=lambda h: len(self.desk.branch_rows(h, [])))
        has = next(h for h in trees if h != offered)
        for name in remove:
            rows = [n for n, _ in self.desk.branch_rows(has, [])]
            hit = [[n] for n in rows if n.lower() == name.lower()] or [[n] for n in rows if n.lower().startswith(name.lower())]
            if len(hit) != 1:
                raise ValueError(f"{len(hit)} effects are called {name!r}. Nothing was changed. It has: {'; '.join(rows) or 'none'}")
            self.do("choose", **self.in_tree(has, hit[0]))
            self.do("button", text="bRemove")
        for effect in add:
            path = [part.strip() for part in str(effect["effect"]).split(">")]
            for depth in range(len(path)):
                rows = [n for n, _ in self.desk.branch_rows(offered, path[:depth])]
                if path[depth].lower() not in [n.lower() for n in rows]:
                    raise ValueError(f"No effect {' > '.join(path[:depth + 1])} for this kind of item. Nothing was changed. There are: {'; '.join(rows[:120])}")
            if rows := [n for n, _ in self.desk.branch_rows(offered, path)]:
                raise ValueError(f"{' > '.join(path)} needs one of these after it: {'; '.join(rows[:120])}. Nothing was changed.")
            before = {row for _, row in self.desk.branch_rows(has, [])}
            self.do("choose", **self.in_tree(offered, path))
            self.do("button", text="bAdd")
            new = self.desk.until(lambda: [n for n, row in self.desk.branch_rows(has, []) if row not in before], 1)
            if len(new) != 1:
                raise ValueError(f"{' > '.join(path)} was not added. This kind of item may not take it, or has it already.")
            wishes = [(str(effect[part]), button) for part, button in (("value", "bCostSelect"), ("extra", "bParam1Select")) if effect.get(part)]
            if not wishes:
                continue
            self.do("choose", **self.in_tree(has, [new[0]], last=True))
            self.do("button", text="Edit Property")
            try:
                for value, button in wishes:
                    rows = [n for hwnd, kind, _ in self.desk.lists() if kind == "TTreeView" for n, _ in self.desk.branch_rows(hwnd, [])]
                    if len(hit := best([[n] for n in rows], [value])) != 1:
                        raise ValueError(f"{new[0]} has no single value {value!r}. Nothing was changed. There are: {'; '.join(rows[:80])}")
                    self.do("choose", path=hit[0])
                    self.do("button", text=button)
            except ValueError:
                self.do("button", text="Cancel")
                raise
            self.do("button", text="OK")
            self.desk.until(lambda: new[0] not in [n for n, _ in self.desk.branch_rows(has, [])], 0.3)  # it says the value there now. Only a value that it had already changes nothing
        return [n for n, _ in self.desk.branch_rows(has, [])]

    # ---- placing -------------------------------------------------------------
    def blueprints_for(self, things):
        """The same things, with a blueprint for whoever is only a look of a hak, "look:1234" -> (the things, {file: bytes} of those that the module lacks)"""
        files, haks, out, new = self.drv.check.files(), tuple(self.haks()), [], {}
        for thing in things:
            if barelooks.CALLED.fullmatch(str(thing.get("what") or "")):
                if (kind := thing.get("kind")) not in barelooks.KINDS:
                    raise ValueError(f"{thing['what']} needs its kind: {', '.join(barelooks.KINDS)}. Nothing was placed.")
                try:
                    code, data = barelooks.blueprint(kind, thing["what"], {**files, **new}, haks)
                except ValueError as err:
                    raise ValueError(f"{err} Nothing was placed.") from None
                new |= {f"{code}.{ENDINGS[kind]}": data} if data else {}
                thing = {**thing, "what": code}
            out.append(thing)
        return out, new

    def with_looks(self, area, things):
        """The same things, and what the module lacks for them comes into it first -> (the things, what is told about it)"""
        out, new = self.blueprints_for(things)
        if not new:
            return out, []
        self.area(area)  # or a wrong name would leave blueprints that nobody asked for
        plan = self.plan()
        plan.drv.check.kept |= new
        told = f"The module has {'this blueprint' if len(new) == 1 else 'these blueprints'} for it now, and place takes {'it' if len(new) == 1 else 'them'} from there: {', '.join(new)}"
        return out, [told, *plan.notes, *self.brought(plan)]

    def place(self, area, things):
        """Places what can be placed, and says what can't and why -> [what the answer says]. Whom the palette doesn't have stands in self.somebody"""
        area, done, self.new_ones, self.claimed = self.area(area), [], [], []
        todo, lost, self.somebody = meant.Sorting(self, area).sort(things)
        before = getattr(self.drv, "half", None) or ("", [])  # what a call placed that couldn't place all: who sends all of it again means the rest
        if before[0] == area and before[2:]:  # the user had stopped it, and nothing could be saved any more. What stands there has to be in the file, or the same would be placed once more
            self.saved()
        before, called = list(before[1]) if before[0] == area else [], {}
        houses = [thing["kind"] == "building" for _, thing in todo]
        doors, standing = (self.objects(area, "door"), len(self.standing(area))) if any(houses) else (None, 0)
        houses = []
        for asked, thing in meant.in_order(todo):
            if asked in before:
                before.remove(asked)
                self.notes.append(f"{asked['what']} stands there already, from the call before")
                continue
            try:
                if thing.get("next_to") or thing["kind"] == "building" and None in (thing.get("x"), thing.get("y")):
                    if done:
                        self.saved()  # it may stand next to something from this same call
                    if thing.get("next_to") and thing["kind"] != "building":
                        thing = {**thing, "next_to": called.get(meant.words(thing["next_to"]), thing["next_to"])}
                done.append((asked, thing, *self.place_one(area, thing)))
                houses.append(thing["kind"] == "building")
                if spot := re.search(r" at \((-?[\d.]+), (-?[\d.]+)\) m", done[-1][2]):
                    self.last_at = float(spot[1]), float(spot[2])
                    called[meant.words(asked["what"])] = f"{whereto.THERE} at {spot[1]}, {spot[2]}"  # beside it, and not where it stands
            except ValueError as err:
                lost.append((asked, str(err)))
            except Exception as err:
                kept, self.drv.half = "", (area, [asked for asked, *_ in done], "not saved")  # first of all: after a stop saving is refused, too
                with contextlib.suppress(Exception):
                    if done:
                        self.saved()
                        kept, self.drv.half = " and saved", self.drv.half[:2]
                if done:
                    raise RuntimeError(f"Placed{kept}: {'; '.join(text for _, _, text, _ in done)}. Then: {err}") from err
                raise
        lost = [(asked, " ".join(why.replace("Nothing was placed.", " ").replace("Nothing was placed there.", " ").split())) for asked, why in lost]
        if lost and not done and not self.somebody:
            raise ValueError("Nothing was placed. " + " ".join(f"{asked.get('what')!r}: {why}" for asked, why in lost))
        rest = (area, [asked for asked, *_ in done]) if lost else None
        if not done:
            self.drv.half = rest
            return self.not_placed(lost) + self.notes
        self.drv.half = area, [asked for asked, *_ in done], "not saved"  # until it is: the user may stop everything right here, and then all of it stands there and is in no file
        try:
            self.saved()
        except Halted as err:
            raise Halted(f"Placed: {'; '.join(text for _, _, text, _ in done)}. Then: {err}") from err
        if any([self.put_right(area, *new) for new in self.new_ones]):  # all of them, not only the first
            self.saved()
        gone = [n for n, (*_, check) in enumerate(done) if houses[n] and not check()]
        if gone and len(self.standing(area)) == standing + sum(houses) - len(gone):  # it stands nowhere else either, so the click went by
            self.drv.view = None
            for n in gone:
                done[n] = *done[n][:2], *self.place_one(area, done[n][1])
            self.saved()
        self.drv.half = rest
        if doors is not None and not any(thing["kind"] == "door" for _, thing in todo):
            if came := [one for one in self.objects(area, "door") if one not in doors]:
                tag, x, y = came[0]
                self.notes.append(f"{CAME}{', '.join(f'{tag} at ({x:g}, {y:g}) m' for tag, x, y in came)}. What lies behind one: new_area(inside_of={f'{area} > {tag} at {x:g}, {y:g}'!r}). "
                                  f"To link one to an area that is there, first give it a tag of its own: set_properties {area + ' > ' + tag!r}")
        return [f"{check() or 'NOT FOUND in the saved module, look at it'}: {text}" for _, _, text, check in done] + self.not_placed(lost) + self.notes

    def not_placed(self, lost):
        """What the answer says about these. The next call is written out, for small models would send all of it once more"""
        again = json.dumps([asked for asked, _ in lost], ensure_ascii=False)
        return [f"NOT PLACED: {asked.get('what')!r}. {why}" for asked, why in lost] + ([f"All else is there. Call place again for these only, once put right: {again}"] if lost and len(again) < 900 else [])

    def standing_there(self, area):
        """The objects of the saved area, as objects_in has them"""
        return objects_in(self.drv.check.files()[f"{area}.git"])

    def outlined(self, area, thing):
        """A trigger or an encounter, which is an outline on the ground. It comes in with the file of its area, so nothing that stands there is in the way of a click -> (what is told about it, whether it is there)"""
        plan = self.plan()
        text, there = plan.outlined(area, thing)
        self.notes += plan.notes + self.brought(plan, area)
        return text, lambda: there(self.standing_there(area))

    def place_one(self, area, thing):
        kind = thing.get("kind", "building")
        if kind in outlines.KINDS:
            return self.outlined(area, thing)
        beside, *spot, up = whereto.handle(thing.get("next_to") or "") if kind != "building" else ("", None, None, 0)
        if beside and (up_there := self.set_on(area, thing["next_to"], thing["what"], thing.get("x"), thing.get("y")) if kind == "placeable" else None):
            (x, y, up, looks), = up_there
            thing = {**thing, "z": up + float(thing.get("z") or 0)} | ({"facing": looks} if looks is not None and thing.get("facing") in (None, "") else {})
        elif beside:
            x, y = self.next_to(area, thing["next_to"], thing.get("x"), thing.get("y"), self.room_of(kind, thing["what"]))
        elif spot[0] is not None:  # "30.5, 41.2, 0.8 m up": exactly there
            (x, y), thing = spot, {**({"z": up} if up else {}), **thing}
        elif thing.get("x") is None or thing.get("y") is None:
            if kind != "building":
                raise ValueError(f"{thing['what']} needs x and y, or next_to")
            what, x, y, turns = self.site(area, thing["what"], thing.get("next_to"))
            thing = {**thing, "what": what, "turns": turns}
        else:
            x, y = float(thing["x"]), float(thing["y"])
        wishes = {**({"Tag": thing["tag"]} if thing.get("tag") else {}), **(thing.get("set") or {})}
        size = [self.drv.check.fields(f"{area}.are", side) for side in ("Width", "Height")]
        if kind == "building":
            if not (0 <= x < size[0] and 0 <= y < size[1]):
                raise ValueError(f"Tile ({x:g}, {y:g}) is outside {area}, which has {size[0]} x {size[1]} tiles, counted from 0")
            turns, land = int(thing.get("turns") or 0) % 4, self.land(area)
            entry = self.building(land, thing["what"])
            group = entry["group"]
            why, before = land.group_problem(group, int(x), int(y), turns), ""
            if why and thing.get("prepare") and (goal := self.ready_for(land, group, int(x), int(y), turns)):
                changed = len(goal.differs(land))
                if not (said := self.shape_as(area, goal, []))[0].startswith("OK"):
                    raise RuntimeError(f"The ground for {thing['what']} could not be prepared. {said[0]}")
                land, why = self.land(area), None
                before = f". The ground was prepared for it in {changed} places"
            if why:
                raise ValueError(f"{thing['what']} can't stand at tile ({x:g}, {y:g}) with {turns} turns: {why}. Nothing was placed. "
                                 + self.fitting(land, group, x, y)
                                 + (' With "prepare": true the ground there would be raised or painted for it first.'
                                    if not thing.get("prepare") and self.ready_for(land, group, int(x), int(y), turns) else ""))
            follows = "" if thing.get("first") else land.comes_along(group, int(x), int(y), turns)
            name = self.build(area, land, entry, int(x), int(y), turns)
            return f"{name} at tile ({x:g}, {y:g})" + (f", turned {turns}x" if turns else "") + (
                f". The tiles around went with it: {follows}" if follows else "") + before, lambda: any(
                b["tile"] == [int(x), int(y)] and b["turns"] == turns and same_look(land.set, b["group"], group) for b in self.standing(area)) and "OK"
        if kind not in KINDS:
            raise ValueError(f"kind is building, trigger, {', '.join(KINDS)}, not {kind!r}")
        if not (0 <= x <= size[0] * TILE and 0 <= y <= size[1] * TILE):
            if not (spot := self.from_outside(area, x, y, size)):
                raise ValueError(f"({x:g}, {y:g}) m is outside {area}, which is {size[0] * TILE:g} x {size[1] * TILE:g} m. Nothing was placed.")
            self.notes.append(f"({x:g}, {y:g}) m is outside {area}, which is {size[0] * TILE:g} x {size[1] * TILE:g} m, so {thing['what']} is at ({spot[0]:g}, {spot[1]:g}) m, the nearest free spot inside.")
            x, y = spot
        kind = self.right_kind(kind, thing["what"])
        if not beside and kind != "door" and (same := self.the_same(area, kind, thing, x, y)):
            return f"{kind} {same} at ({x:g}, {y:g}) m, which stood there already", lambda: "OK"
        # where four tiles meet the toolset finds no ground now and then, and places nothing: a hand's breadth beside it does
        near = [(0, 0), (0.2, 0.15), (-0.25, -0.2)] if min(x % TILE, -x % TILE) > 0.1 or min(y % TILE, -y % TILE) > 0.1 else [(0.2, 0.15), (-0.25, -0.2), (0.3, -0.25)]
        spots = [(x + dx, y + dy, self.on_ground(area, x, y)) for dx, dy in near]
        if kind == "door":
            slot = self.free_slot(area, x, y)
            x, y, spots = slot["x"], slot["y"], into_doorway(slot)
        if kind == "creature":
            ground = self.ground(area)
            if WADES.search(self.known_as(kind, thing["what"])) and not ground.wet(x, y):
                if there := self.wading(area, x, y):
                    x, y = there
                    spots = [(x, y, self.on_ground(area, x, y))] * 2
                else:
                    self.notes.append(f"No water in {area} is so shallow that anybody can stand in it, so {thing['what']} is on dry ground")
            if not (spot := ground.nearest(x, y)):
                free = ground.somewhere(1)
                raise ValueError(f"Nobody can stand at ({x:g}, {y:g}) m or near it. {f'There is open floor at ({free[0][0]:g}, {free[0][1]:g}) m.' if free else self.no_room(area, ground, walk.ROOM)} Nothing was placed there.")
            if spot != (x, y):
                self.notes.append(f"At ({x:g}, {y:g}) m nobody can stand, so {thing['what']} is at the nearest free spot.")
                x, y = spot
                spots = [(x, y, self.on_ground(area, x, y))] * 2
        if kind == "placeable" and thing.get("z") is None and thing["what"].lower() in furniture.ROLE_OF and furniture.ROLE_OF[thing["what"].lower()] not in SUNKEN and (
                spot := self.above_water(area, x, y)):
            self.notes.append(f"At ({x:g}, {y:g}) m {thing['what']} would lie deep below the ground beside it, as under water, so it is at the nearest spot where one can stand. To have it down there: give z as well.")
            x, y = spot
            spots = [(x, y, self.on_ground(area, x, y))] * 2
        if kind == "placeable" and thing.get("z") is None and FLIES.search(self.known_as(kind, thing["what"])):
            if (spot := self.afloat(area, x, y, 1.2)) and math.dist(spot[:2], (x, y)) < 1.5 * TILE:
                x, y, thing = *spot[:2], {**thing, "z": spot[2]}
                spots = [(x, y, self.on_ground(area, x, y))] * 2
        elif kind == "placeable" and thing.get("z") is None and FLOATS.search(self.known_as(kind, thing["what"])):
            if spot := self.afloat(area, x, y):
                x, y, thing = *spot[:2], {**thing, "z": spot[2]}
                spots = [(x, y, self.on_ground(area, x, y))] * 2
            else:
                self.notes.append(f"No open water was found in {area}, so {thing['what']} lies on the ground")
        elif kind == "placeable" and thing.get("z") is None and BOATS.search(self.known_as(kind, thing["what"])):
            if spot := self.of_the_boats(area, self.tag_of(kind, thing["what"]), x, y):
                x, y, thing = *spot[:2], {**thing, "z": spot[2]}
                spots = [(x, y, self.on_ground(area, x, y))] * 2
        if second := self.tag_beside(self.tag_of(kind, thing["what"])) if kind == "creature" and "Tag" not in wishes else "":
            wishes["Tag"] = second
        old, exact = self.objects(area, kind), {key: thing[key] for key in ("facing", "scale", "z") if thing.get(key) is not None}
        if thing.get("tilt"):
            exact |= {name: value for name, value in self.leaning(kind, self.source(kind, thing["what"]), thing["tilt"], exact.get("scale", 1)).items() if value}
        name = self.put_down(area, kind, thing["what"], spots, wishes, exact, (x, y))
        if second:
            self.notes.append(f"{name} at ({x:g}, {y:g}) m has the tag {second}: the game finds a post by the tag, and that one belongs to the {name} who is there already.")
        if kind not in ("door", "sound"):  # the slot of a door says where it goes, and a sound has no window for it
            self.new_ones.append((kind, (x, y), float(exact.get("z", 0)), old, wishes.get("Tag") or self.tag_of(kind, thing["what"])))
        return f"{kind} {name} at ({x:g}, {y:g}) m" + (f", {json.dumps(wishes | exact)}" if wishes or exact else ""), lambda: landed(
            old, self.objects(area, kind), (x, y), wishes.get("Tag"))

    def afloat(self, area, x, y, room=0.8, apart=1.7, shut=()):
        """shut: tiles on which it shall not be. (x, y, meters above the ground) of the nearest open water, where something floats that is no wider than twice this room and that far from what was put there before. None if there is no water"""
        ground = self.ground(area)
        taken = [(one["x"], one["y"]) for one in self.standing_there(area)] + [new[1] for new in self.new_ones]

        def level(a, b):
            over, floor = ground.surface(a, b, walk.lakes)
            return over if over is not None and (floor is None or over > floor + 0.05) else None
        tiles = sorted(((col + 0.5) * TILE, (row + 0.5) * TILE) for col in range(ground.width) for row in range(ground.height) if (col, row) not in shut)
        for middle in sorted(tiles, key=lambda at: math.dist(at, (x, y))):
            here = [(middle[0] + a, middle[1] + b) for a in range(-4, 5) for b in range(-4, 5)]
            if math.dist(middle, (x, y)) < 0.8 * TILE and (x // TILE, y // TILE) not in shut:
                here.insert(0, (x, y))
            for a, b in sorted(here, key=lambda at: math.dist(at, (x, y))):
                if min((math.dist(spot, (a, b)) for spot in taken), default=apart) >= apart and (up := level(a, b)) is not None and all(
                        level(a + room * math.cos(n), b + room * math.sin(n)) is not None for n in range(6)):
                    return a, b, round(up - self.on_ground(area, a, b) + 0.02, 3)
        return None

    def wading(self, area, x, y):
        """The nearest spot where somebody stands in water, if there is one with water all around, or None: where it is deep nobody can be, not even a fish"""
        ground = self.ground(area)
        spots = ((col * TILE + a, row * TILE + b) for col in range(ground.width) for row in range(ground.height) for a in range(1, 10, 2) for b in range(1, 10, 2))
        those = [spot for spot in sorted(spots, key=lambda at: math.dist(at, (x, y))) if ground.wet(*spot) and ground.free(*spot)]
        return next((spot for spot in those if all(ground.wet(spot[0] + a, spot[1] + b) for a, b in ((1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3)))), those[0] if those else None)

    def above_water(self, area, x, y):
        """The nearest spot where one can stand, if nobody can stand here and the ground here is more than a meter lower, else None"""
        ground = self.ground(area)
        here = ground.up(x, y)
        if here is None or ground.up(x, y, free=True) is not None or not (spot := ground.nearest(x, y)):
            return None
        return spot if (ground.up(*spot) or 0) - here > 1 else None

    def from_outside(self, area, x, y, size):
        """The free spot inside that is closest to one a little outside of an area: somebody took it for larger. None for one that is far away"""
        wide, high = size[0] * TILE, size[1] * TILE
        if not (-wide / 2 <= x <= 1.5 * wide and -high / 2 <= y <= 1.5 * high):
            return None
        ground = self.ground(area)
        near = ground.nearest(min(max(x, 1.5), wide - 1.5), min(max(y, 1.5), high - 1.5))
        return near and ground.row(1, *near, told=False)[0]

    def the_same(self, area, kind, thing, x, y):
        """The name of what this call would only put into itself once more, or "" """
        for one in self.standing_there(area):
            if one["resref"].lower() == thing["what"].lower() and math.dist((one["x"], one["y"]), (x, y)) < 0.1 and abs(one["z"] - self.on_ground(area, x, y) - float(thing.get("z") or 0)) < 0.1:
                return self.choice(kind, thing["what"])["path"][-1]
        return ""

    def build(self, area, land, entry, x, y, turns):
        """Clicks a building into an area where it fits -> its name"""
        return self.click(area, lambda: self.choose_building(entry), [{"x": x, "y": y, "z": self.meters_up(land, (x + 0.5) * TILE, (y + 0.5) * TILE)}], mode="tile", turns=turns or None)

    def put_down(self, area, kind, what, spots, wishes, exact, at):
        """Clicks an object into an area, at the first of these spots that takes it -> its name. wishes: {setting: value}, exact: see locate"""
        self.view(area)
        rows = ["Areas", self.listed(area), KINDS[kind][1]]
        before = self.desk.branch_rows(self.tree(True), rows)
        for spot in spots:
            name = self.click(area, lambda: self.choose_blueprint(kind, what), [dict(zip("xyz", spot))], mode="meters")
            self.waiting()
            if self.one_more(rows, before):
                break
            self.drv.view = None  # the brush may be stuck, and setting up the view again frees it
        after = self.desk.branch_rows(self.tree(True), rows) if wishes or exact else []
        if new := [row for row in after if row not in before]:
            if len(new) != 1:
                raise RuntimeError(f"{name} was placed, but {', '.join([*wishes, *exact])} not set: {len(new)} rows are new in the list of {KINDS[kind][1]}")
            same = [row for row in after if row[0].lower() == new[0][0].lower()]
            row = [*rows, new[0][0]], same.index(new[0]) + 1 if len(same) > 1 else None
            if exact.keys() & LOOKS.keys() and kind == "placeable" and int((its := self.source(kind, what)).get("Static", not its.get("Useable"))):  # an old blueprint doesn't say it
                self.edit(row[0], {"Static": False}, number=row[1])
                self.notes += [note for note in [NOT_STILL.format(name)] if note not in self.notes]
            if exact:
                self.locate(area, kind, *row, exact if kind == "door" else {"x": at[0], "y": at[1], "z": 0, **exact}, at, 0.06)
            if wishes:
                self.edit(row[0], wishes, number=row[1])
        return name

    def tag_of(self, kind, what):
        """The tag that things of a blueprint get, or None"""
        try:
            return str(self.source(kind, what).get("Tag") or "") or None
        except Exception:  # it was placed, so this only helps to tell it from the others
            return None

    def known_as(self, kind, what):
        """What was asked for and its name in the palette. One that isn't there is told of when it is placed, not here"""
        try:
            return f"{what} {self.choice(kind, what)['path'][-1]}"
        except Exception:
            return what

    def tag_beside(self, tag):
        """A tag of its own for one more creature with this one, or "" if it needs none. The game finds somebody's post and rounds by the tag, so two with the same share them"""
        its = [load_gff(data)[0] for name, data in self.drv.check.files().items() if tag and name.endswith(".git") and tag.encode("cp1252", "replace") in data]
        marks, there = ({str(one.get("Tag", "")) for root in its for one in root.get(kind, ())} for kind in ("WaypointList", "Creature List"))
        there |= {new[-1] for new in self.new_ones if new[0] == "creature"}  # by this call, and not saved yet
        if tag not in there or not marks & {f"POST_{tag}", f"NIGHT_{tag}", f"WP_{tag}_01", f"WN_{tag}_01"}:
            return ""
        return next(one for one in (f"{tag}_{n}" for n in range(2, 10 ** 6)) if one not in there and not marks & {f"POST_{one}", f"NIGHT_{one}", f"WP_{one}_01", f"WN_{one}_01"})

    def put_right(self, area, kind, spot, up, old, tag=None):
        """A click may meet the leaves of a tree in front of the spot, and then the new thing hangs there: it is set on the ground of its spot. -> whether it had to be.
        Each thing is taken once: a torch and a banner side by side on a wall were mixed up, and the second was looked for where the first had just been moved away"""
        now = [(o["tag"], o["x"], o["y"], o["z"]) for o in objects_in(self.drv.check.files()[f"{area}.git"]) if o["kind"] == kind or kind == "merchant"]
        ground = walk.Walk(self.drv.check.files()[f"{area}.are"], self.tileset(area), self.haks())
        old = [*old, *self.claimed]
        plain = lambda text: re.sub(r"\W", "", str(text)).lower()
        tag = next((its for its, *_ in now if tag and plain(its) == plain(tag)), None)  # its window may have written it in another way
        if not (new := newest(old, now, spot, tag)):
            return False
        self.claimed.append(new[:3])
        if ground.up(*spot, free=True) is None:
            return False
        its_tag, x, y, z = new
        if math.dist((x, y), spot) < NEARLY and (kind == "creature" or abs(z - up - (ground.up(x, y) or 0)) < NEARLY):  # people go down to the ground by themselves
            return False
        self.drv.show_area(area)
        try:
            row = self.find_object(area, f"{its_tag} at {x}, {y}")
        except NotListed as err:  # all is placed and saved: one that hangs a little wrong is no reason to call it failed
            self.notes.append(f"{its_tag} at ({x:.1f}, {y:.1f}) m may stand {math.dist((x, y), spot):.1f} m beside its spot or not on the ground: look at it. {err}")
            return False
        self.locate(area, kind, *row, {"x": spot[0], "y": spot[1], "z": up}, (x, y))
        return True

    def locate(self, area, kind, path, number, values, at, near=0.005):
        """Exactly where a placed object stands, where its front looks to, and how large it is: {"x": 3.5, "facing": "south", "scale": 1.5}. at: where it is now.
        z counts from the ground. near: how many meters off its spot are fine"""
        at = float(values.get("x", at[0])), float(values.get("y", at[1]))
        if "facing" in values:
            values = {**values, "facing": self.bearing(area, kind, values["facing"], at)}
        if "z" in values:
            values = {**values, "z": float(values["z"]) + self.on_ground(area, *at)}
        where = {"path": path, **({"number": number} if number else {})}
        self.do("choose", **where, then="Adjust Location")
        self.opened()
        if (look := next((LOOKS[name] for name in values if name in LOOKS), None)) and not self.desk.field_hits(look):
            self.do("button", text="Cancel")
            self.edit(path, {"Static": False}, number=number)
            self.notes.append(NOT_STILL.format(path[-1]))
            self.do("choose", **where, then="Adjust Location")
            self.opened()
        boxes = lambda: {f.get("part"): str(f.get("value")) for f in self.desk.fields()}
        is_so = lambda name, off: abs(float(re.sub(r"[^\d.-]", "", has.get(SPOT[name], "").replace(",", ".")) or "nan") - float(values[name])) <= off
        try:
            has = boxes()
            for name in [name for name in values if not is_so(name, near if name in "xyz" else 0.005)]:  # each box takes a moment
                self.do("field", id=SPOT[name], value=f"{float(values[name]):.2f}")
            has = boxes()
            for name, value in values.items():
                if not is_so(name, 0.06):
                    raise ValueError(f"The toolset doesn't take {value} for {name} of {path[-1]}: {has.get(SPOT[name])} stays there")
        except ValueError:
            self.do("button", text="Cancel")
            raise
        self.do("button", text="OK")
        self.waiting()

    def leaning(self, kind, fields, tilt, times=1):
        """The settings of Adjust Location for something that leans so many degrees [to its front, to its left]. A placeable is raised as far as it takes to lie on the
        ground and not in it"""
        ahead, left = [float(n) for n in [*(re.findall(r"-?\d+(?:\.\d+)?", tilt) if isinstance(tilt, str) else tilt if isinstance(tilt, (list, tuple)) else [tilt]), 0, 0][:2]]
        up = 0
        if kind == "placeable":
            try:
                model = modeltext.read(found_file(f"{walk.model_of(fields, self.haks())}.mdl", self.haks())[0])
                up = (stage.lowest(model) - stage.lowest(model, ahead, left)) * float(times)
            except (ValueError, KeyError, IndexError):  # a look that isn't there
                pass
        else:  # the others look to the north at first
            ahead, left = -ahead, -left
        return {"rotation y": ahead, "rotation z": left, "translation z": round(up, 2)}

    def bearing(self, area, kind, facing, at):
        """The toolset's degrees for something at a spot that shall look to the south, to 90 (counterclockwise from north), to (x, y), to "30, 41", or to a thing by its name"""
        word = re.sub(r"[\s_-]|\bthe\b", "", str(facing).lower())
        if word in COMPASS:
            turn = COMPASS[word]
        elif re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", str(facing)):
            turn = float(facing)
        else:
            if isinstance(facing, str):
                name, *spot, _ = whereto.handle(facing)
                facing = middle_of(self.meant(area, facing, *at)) if name else spot
            turn = math.degrees(math.atan2(at[0] - facing[0], facing[1] - at[1]))
        return round((turn + (180 if kind == "placeable" else 0)) % 360, 1)  # the front of a model looks to the south, but people look to the north at first

    def click(self, area, brush, spots, **how):
        """Choose what is on the brush, and click in the area. While an area is still opening its view can change by itself: then nothing was clicked yet,
        and the view is set up again. -> what brush() says"""
        for last in (False, True):
            self.view(area)
            name = brush()
            if not self.desk.until(lambda: "Paint" in self.desk.status(), 1):  # it says so as soon as something is on the brush
                name = brush()
            try:
                self.do("click_world", spots=spots, **how)
                return name
            except RuntimeError as err:
                if last or not re.search("Nothing was clicked|isn't calibrated", str(err)) or getattr(self.drv, "damaged", None):
                    raise
                self.drv.view = None

    def one_more(self, rows, before):
        """Whether the module's list has a new row there, as soon as it does"""
        return self.desk.until(lambda: len(self.desk.branch_rows(self.tree(True), rows)) > len(before), 1)

    def ground(self, area):
        """Where somebody can stand in the saved area, and what stands there already"""
        files = self.drv.check.files()
        return walk.Walk(files[f"{area}.are"], self.tileset(area), self.haks(), files[f"{area}.git"])

    def ways(self, area):
        """How one walks through the saved area from where one comes in, see ways.py. While a module is only shown its plan knows where that will be"""
        files = self.drv.check.files()
        return ways.Ways(self.ground(area), ways.entrances(load_gff(files[f"{area}.git"])[0], area, files, getattr(self, "entry", None)))

    def ground_without(self, area, spot):
        """The same without what stands at this spot, for it goes away from there"""
        ground = self.ground(area)
        ground.things = [thing for thing in ground.things if math.dist(thing[:2], spot) > 0.01]
        return ground

    def room_like(self, kind, entry):
        ground = walk.ground_of(kind, entry, self.haks())
        return max(map(abs, ground)) + 0.1 if ground else 0.1

    def room_of(self, kind, what):
        """How many meters from others the middle of a creature or placeable of this name has to be"""
        ending = {"creature": "utc", "placeable": "utp"}.get(kind)
        row = ending and next((r for r in self.blueprints(kind) if what.split(">")[-1].strip().lower() in (r["resref"].lower(), r["path"][-1].lower())), None)
        try:
            file = f"{row['resref'].lower()}.{ending}" if row else ""
            fields = row and load_gff(self.files().get(file) or found_file(file, self.haks())[0])[0]
            if row and kind == "creature" and riding.rides(fields):
                return riding.ROOM
            ground = row and walk.ground_of(kind, fields, self.haks())
        except ValueError:
            ground = None
        return max(map(abs, ground)) + 0.1 if ground else walk.ROOM if row else 0.1

    def all_in(self, area, used=False):
        """[(name, (x, y, turn, (left, bottom, right, top) around it))] in meters of the buildings and objects of an area. An object is there with its tag and its name. used: instead of those with
        what furnish calls it: to that the game's "Chair" is an "armchair" as well"""
        found = [] if used else [(b["name"], (0, 0, 0, (min(c for c, _ in b["covers"]) * TILE, min(r for _, r in b["covers"]) * TILE,
                                        (max(c for c, _ in b["covers"]) + 1) * TILE, (max(r for _, r in b["covers"]) + 1) * TILE))) for b in self.standing(area)]
        found += [] if used else [("Bridge", (0, 0, 0, (min(c for c, _ in those) * TILE, min(r for _, r in those) * TILE, (max(c for c, _ in those) + 1) * TILE, (max(r for _, r in those) + 1) * TILE))) for those in self.bridges(area)]
        git, haks = self.drv.check.files()[f"{area}.git"], self.haks()
        root = load_gff(git)[0]
        entries = [entry for key in LISTS for entry in root.get(key, [])]
        for one, entry in zip(objects_in(git), entries):
            thing = one["x"], one["y"], float(entry.get("Bearing", 0)), walk.ground_of(one["kind"], entry, haks) or (-0.5, -0.5, 0.5, 0.5)
            found += [(name, thing) for name in (furniture.ROLES_OF.get(str(one["resref"]).lower(), ()) if used else dict.fromkeys((one["tag"], *names_of(entry)))) if name]
        return found

    def bridges(self, area):
        """[the tiles of each bridge] that crosses the edges of tiles, as a road does, and so is neither a building nor an object. Without one of its own, that is where the road crosses the stream"""
        land, out = self.land(area), []
        sides = {tile: [side for side, what in enumerate(land.edges_of(*tile)) if "bridge" in str(what).lower()] for tile in land.tiles()} if land.edge and not land.set.interior else {}
        left = {tile for tile, those in sides.items() if len(those) > 1}
        beyond = lambda tile: next(((tile[0] + dx, tile[1] + dy) for side, (dx, dy) in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))) if side in sides[tile]), None)
        left |= {tile for tile, those in sides.items() if len(those) == 1 and beyond(tile) not in left and len(sides.get(beyond(tile), ())) == 1}  # over a small lake it has two ends and no middle
        left |= land.crossings() if sides else set()
        while left:
            those = [left.pop()]
            for x, y in those:  # it grows meanwhile
                near = {(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)} & left
                left -= near
                those += near
            out.append(sorted(those))
        return sorted(out)

    def called_so(self, area, name, rows):
        """The rows (name, ...) of what stands in an area that have this name. If none has, what furnish calls so, or the buildings that libraries take for the word: for "tavern" the inn that stands there"""
        if not best(rows, [name], lambda row: row[:1], as_said=True):  # nothing is really called "The Bar", so it is about a bar
            name = re.sub(r"^\s*(?:the|an?|this|that|my|our|his|her|their)\s+(?=\S)", "", name, flags=re.I)
        asked = set(re.findall(r"\w+", name.lower()))
        hits = best(rows, [name], lambda row: row[:1]) or [row for row in rows if len(asked) > 1 and asked <= set(re.findall(r"\w+", row[0].lower()))]  # a long table is a "Table, Long"
        if any(asked <= set(re.findall(r"[^\W_]+", row[0].lower())) for row in hits) or f"{area}.are" not in self.drv.check.files():
            return hits
        roles = {name.lower(), name.lower().removesuffix("s")} | {role for start, end, role in furniture.spans(name.lower()) if name.lower()[start:end] == name.lower().strip()}  # a hearth is a fireplace
        if used := [thing for role, thing in self.all_in(area, True) if role in roles]:  # before parts of words: a barrel begins with "bar"
            return [row for row in rows if row[1] in used]
        if hits:
            return hits
        land, kin = self.land(area), {}
        while (entry := next(filter(None, (alike(land, name, [{"name": one} for one in kin]) for alike in ALIKE)), None)) and (one := land.set.groups[entry["group"]]["name"]) not in kin:
            kin[one] = entry["path"][-1]
        return [row for row in rows if row[0] in kin or row[0] in kin.values()]

    def finds(self, area, name):
        """Whether next_to finds something by these words, see meant: what is called so, the building that a library knows by another name, the edge of the water, or that of a path"""
        return bool(self.called_so(area, name, [[n, thing] for n, thing in self.all_in(area)]) or WATERSIDE.fullmatch(name.strip()) and self.shore(area) or self.place_called(area, name)
                    or onground.A_ROAD.fullmatch(name.strip()) and self.roadside(area) or whereto.IS_GREEN.fullmatch(name.strip()) and self.green(area))

    def is_outside(self, area):
        return f"{area}.are" in self.drv.check.files() and not self.land(area).set.interior

    def place_called(self, area, name):
        """The number of the place in a village or a wood that is called so, "the smithy" with its forge and anvil, or 0. What the plan has furnished has such a name outdoors, and what the user called one:
        "the camp", "the bridge" for this side of it"""
        if not self.is_outside(area):
            return 0
        if own := openair.called(name, getattr(self.as_told(area), "names", {})):
            return own
        if not (like := shelf.planner().like if shelf.PLANNERS else None) or not (wanted := like(re.sub(r"^\s*(?:the|an?)\s+", "", name.lower()).strip())):
            return 0
        return next((n for n, (_, kind) in sorted(self.rooms_in(area).items()) if kind and like(kind) is wanted), 0)

    def stands_there(self, area, name, n):
        """Whether place n of an area has something of that very name, so that "at the camp" is beside it. A bridge lies between two places, and "at the bridge" is where one comes to it"""
        tiles = self.rooms_in(area)[n][0]
        named = openair.called(name, getattr(self.as_told(area), "names", {})) == n
        return any(not named or name.lower() in str(title).lower() and (int(thing[1] // TILE), int(thing[2] // TILE)) in tiles for title, thing in self.called_so(area, name, [[title, thing] for title, thing in self.all_in(area)]))

    def next_to(self, area, name, x=None, y=None, room=walk.ROOM):
        """A free spot beside a building or object, on the side of the middle of the area if there is one"""
        return self.ground(area).beside(self.meant(area, name, x, y, spread=True), room)[0]

    def shore(self, area, name=""):
        """Where land and water meet, in meters, what is nearest to the middle of the area first: for "next to the pier" where no pier has that name, and for whoever mends a net. name: what it was called,
        for an area with a lake and a stream"""
        if f"{area}.are" not in self.drv.check.files():
            return []
        land = self.land(area)
        waters = its_waters(land.set)
        wet = {at for at, (name, _) in land.corner.items() if name.lower() in waters}
        middle = [max(at[axis] for at in land.corner) / 2 for axis in (0, 1)]
        shore = [(x + dx / 2, y + dy / 2) for x, y in wet for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) in land.corner and (x + dx, y + dy) not in wet]
        flows = [(x + 0.5, y) if side == "h" else (x, y + 0.5) for (x, y, side), what in land.edge.items() if FLOWS.search(what) or "water" in what.lower()]
        those = flows or shore if FLOWS.search(name) else shore or flows
        return [(TILE * x, TILE * y) for x, y in sorted(sorted(set(those)), key=lambda at: math.dist(at, middle))]

    def roadside(self, area):
        """Beside the paths of an area, in meters, what is nearest to its middle first: for "by the path". They cross the edges of tiles, so nothing there has a name"""
        return onground.beside(self, area, onground.BY.search("by the path")) if self.is_outside(area) else []

    def roads(self, area):
        """([(x, y, the way to its middle)] beside the paths of an area, [(x, y)] along them from one end to the other), both empty where none is"""
        beside = self.roadside(area)
        if not beside:
            return [], []
        down = onground.down_the_road(self.land(area))
        middle = lambda x, y: min((onground.middle_of(tile) for tile in onground.ways(self.land(area), "road")), key=lambda at: math.dist(at, (x, y)), default=None)
        return [(x, y, 0.0 if at is None else math.degrees(math.atan2(x - at[0], at[1] - y)) % 360) for x, y in beside for at in (middle(x, y),)], down

    def on_the_ground(self, area, sentence):
        """"A statue in the stream" -> ("A statue at 75, 57", ""), and so by a path or a lake, and before or behind a house. For a lake, in which nobody can stand, a spot at its shore and what to say of that. As it was if nobody speaks of
        such ground, if none is there, or if it is only on a picture"""
        if (pier := AT_A_PIER.search(sentence)) and BOATS.search(sentence[:pier.start()]) and self.is_outside(area) and (spot := self.on_open_water(area, pier["pier"])):
            return f"{sentence[:pier.start()].rstrip()} at {spot[0]:g}, {spot[1]:g} facing {spot[2]}{sentence[pier.end():]}", ""
        if gap := enclosing.IN_THE_GAP.search(sentence):
            return self.in_the_gap(area, sentence, gap), ""
        said = roomsense.unspoken(sentence)
        hit = onground.IN.search(said) or onground.BY.search(said)
        if not hit and (house := onground.AT_HOUSE.search(said) or onground.BY_HOUSE.search(said)) and self.is_outside(area) and (spot := self.at_the_house(area, house)):
            return f"{sentence[:house.start()].rstrip()} at {spot[0]:g}, {spot[1]:g}{sentence[house.end():]}", ""
        if not hit or not self.is_outside(area) or any(start <= hit.start() <= end + 1 for start, end in furniture.on_pictures(said)):
            return sentence, ""
        ground, inside, told = self.ground(area), hit.re is onground.IN, ""
        if inside and not hit["road"] and (boat := BOATS.search(said[:hit.start()])) and not re.search(r"\b(?:with|of|on|in|for)\b", said[:boat.start()], re.I) and (spot := self.on_open_water(area, hit["how"] + (hit["stream"] or hit["lake"]))):
            return f"{sentence[:hit.start()].rstrip()} at {spot[0]:g}, {spot[1]:g} facing {spot[2]}{sentence[hit.end():]}", ""
        broad = shelf.broad(said[:hit.start()])
        free = (lambda spots: self.with_room(area, ground, spots, broad)) if broad > LARGE else lambda spots: next((spot for spot in spots if all(walk.away(thing, *spot) >= 1.5 for thing in ground.things)), None)
        spot = free(onground.within(self, area, hit) if inside else onground.beside(self, area, hit))
        if spot and inside and hit["road"]:
            looks = "east" if onground.on_the_road(self, area).get(tuple(spot)) else "north"
            return f"{sentence[:hit.start()].rstrip()} at {spot[0]:g}, {spot[1]:g} facing {looks}{sentence[hit.end():]}", ""
        if not spot and inside and not hit["road"] and (spot := free(onground.beside(self, area, onground.BY.search("by the water")))):
            told = f"NOT {hit['how'].strip()}: the water here is too deep to stand in, so it is at the shore"
        return (f"{sentence[:hit.start()].rstrip()} at {spot[0]:g}, {spot[1]:g}{sentence[hit.end():]}", told) if spot else (sentence, "")

    def with_room(self, area, ground, spots, broad):
        """The spot around which a large thing has the most open ground, away from doors and from what stands there: a shipwreck of 12 m lay across the door of the lighthouse. At a shore a part of it may lie in the water"""
        doors = [(float(one["X"]), float(one["Y"])) for one in load_gff(self.drv.check.files()[f"{area}.git"])[0].get("Door List", [])]
        half = broad / 2
        around = [(half * r * math.cos(math.radians(a)), half * r * math.sin(math.radians(a))) for r in (0.35, 0.7, 1.0) for a in range(0, 360, 30)]
        best, most = None, 0
        for x, y in spots:
            if any(math.dist((x, y), door) < half + 3 for door in doors) or any(walk.away(thing, x, y) < 0.7 * half for thing in ground.things):
                continue
            open_ = sum(bool(ground.stands(x + a, y + b) or ground.wet(x + a, y + b)) for a, b in around)
            if open_ > most:  # of two alike the first: they are in order
                best, most = (x, y), open_
        return best

    def of_the_boats(self, area, tag, x, y):
        """(x, y, meters above the ground) of a boat that is put on water, or None on land. The second of two lies beside the first, and not in a row that ends on land"""
        on_water = lambda at: spot if (spot := self.afloat(area, *at, 0.5, 0)) and math.dist(spot[:2], at) < 0.1 else None
        first = next((new[1] for new in reversed(self.new_ones) if new[0] == "placeable" and new[4] == tag and on_water(new[1])), None)
        return first and self.afloat(area, *first, 1.6, 3.5, {tuple(tile) for one in self.standing(area) for tile in one["covers"]}) or on_water((x, y))

    def on_open_water(self, area, name):
        """(x, y, "north" or "east") for a boat of 4 m: where it has water all around, or else along a stream that is narrower than it is long. None if there is no such water"""
        standing = self.standing(area)
        pier = self.called_so(area, re.sub(r"^.*\b(?:the|an?)\s+", "", name, flags=re.I), [(one["name"], one["covers"]) for one in standing]) if AT_A_PIER.search(f" {name}") else ()
        start = next((((sum(x for x, _ in covers) / len(covers) + 0.5) * TILE, (sum(y for _, y in covers) / len(covers) + 0.5) * TILE) for _, covers in pier), None) or next(iter(self.shore(area, name)), None)
        shut = {tuple(tile) for one in standing for tile in one["covers"]}  # there lies a ship of the game already
        if not start:
            return None
        wet = lambda x, y: (spot := self.afloat(area, x, y, 0.3, 0)) and math.dist(spot[:2], (x, y)) < 0.1
        for room in (2.4, 1.6, 0.9):
            if spot := self.afloat(area, *start, room, 3.0, shut):
                x, y = spot[:2]
                return x, y, max(("north", "east"), key=lambda way: sum(bool(wet(x + far * (way == "east"), y + far * (way == "north"))) for far in (-2.4, -1.6, 1.6, 2.4)))
        return None

    def in_the_gap(self, area, sentence, hit):
        """"An open gate in the gap of the palisade" -> "An open gate at 40, 12.5 facing south": where one comes in, and as wide as that is"""
        those = [one for one in load_gff(self.drv.check.files()[f"{area}.git"])[0].get("Placeable List") or () if re.search(rf"\b{hit['what']}", " ".join(names_of(one)), re.I)]
        ground = self.ground(area)
        ways = [way for way in onground.gaps_of(those, self.haks()) if ground.stands(*way[:2])]
        if not ways:
            raise ValueError(f"No {hit['what']} goes around anything in {self.shown(area)} yet, so it has no gap. Make that first: a {hit['what']} around the camp")
        side = enclosing.side_said(f"a gap {sentence[hit.end():].strip()}")
        x, y, looks, wide = next((one for one in ways if one[2] == side), ways[0])
        rest = re.sub(rf"^\s*{enclosing.SIDE}", "", sentence[hit.end():], flags=re.I)
        size = f", {round(wide + 0.6, 1):g} m wide" if wide > 2.5 and not re.search(r"\d\s*m\b", sentence) else ""
        return f"{sentence[:hit.start()].rstrip()}{size} at {x:.4g}, {y:.4g} facing {looks}{rest}"

    def at_the_house(self, area, hit):
        """A free spot before the inn or behind it, as far from its wall as a cart needs -> (x, y), or None: "beside" it has more sides, and there is none if no such building stands there"""
        if re.match(r"beside|next to|near|by", hit["how"], re.I) or not (those := self.called_so(area, hit["who"], [(one["name"], one["covers"]) for one in self.standing(area)])):
            return None
        (name, covers), ground = those[0], self.ground(area)
        one = {"Tag": name, "Covers": covers, "X": (sum(x for x, _ in covers) / len(covers) + 0.5) * TILE, "Y": (sum(y for _, y in covers) / len(covers) + 0.5) * TILE}
        stands = onground.ground_of(self, area).stands
        spots = [(round(x + a, 1), round(y + b, 1)) for x, y in onground.spots_at(self, area, one, hit["how"]) for a, b in ((0, 0), *((a * far, b * far) for far in (1, 2.5, 4) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))))]
        good = [at for at in spots if onground.on_that_side(self, area, one, hit["how"], at) and onground.from_building(one, at) < 5 and stands(*at) and all(walk.away(thing, *at) >= 1.5 for thing in ground.things if min(thing[3][2] - thing[3][0], thing[3][3] - thing[3][1]) < TILE - 1)]
        return next((at for at in good if all(stands(at[0] + a, at[1] + b) for a in (-1.5, 0, 1.5) for b in (-1.5, 0, 1.5))), good[0] if good else None)

    def woods(self, area):
        """Where the trees begin, in meters, what is nearest to the middle of the area first: for "at the edge of the wood". A spot lies on open ground, two steps before a tile that shows trees.
        Where no tile does, the trees that stand there as things count"""
        if not self.is_outside(area):
            return []
        land = self.land(area)
        spots = tilesense.where_trees_begin(self.drv.check.files()[f"{area}.are"], land.set) or [(thing[0], thing[1]) for name, thing in self.all_in(area) if A_TREE.search(name)]
        return sorted(sorted(set(spots)), key=lambda at: math.dist(at, [side * TILE / 2 for side in land.size]))

    def green(self, area):
        """The open middle between the houses of a village, in meters, for "on the green": the free tile nearest to all of them, with no road, no water and no furnished place on it. None inside"""
        if not self.is_outside(area):
            return None
        land = self.land(area)
        houses = {tuple(tile) for one in self.standing(area) for tile in one["covers"]}
        taken = houses | {tile for tiles, kind in self.rooms_in(area).values() if kind for tile in tiles}
        usual = collections.Counter(corner for tile in houses or land.tiles() for corner in land.corners_of(*tile) if not re.search(r"water|tree|forest|wood", str(corner[0]).lower())).most_common(1)  # what the houses stand on, for the forest around may be larger
        free = {tile for tile in land.tiles() if usual and tile not in taken and not any(land.edges_of(*tile)) and set(land.corners_of(*tile)) == {usual[0][0]}}
        x, y = (sum(tile[n] for tile in houses) / len(houses) for n in (0, 1)) if houses else (side / 2 - 0.5 for side in land.size)
        around = lambda tile: sum((tile[0] + a, tile[1] + b) in free for a in (-1, 0, 1) for b in (-1, 0, 1))
        best_ = min(free, key=lambda tile: (math.dist(tile, (x, y)) - around(tile) / 4, tile), default=None)
        return best_ and tuple((at + 0.5) * TILE for at in best_)

    def meant(self, area, name, x=None, y=None, ground=None, spread=False, newest=False):
        """The building or object of this name, as (x, y, turn, its ground). ground: what will stand there, too. With it nobody can be asked any more: of several
        with this name the newest counts. spread: the one with the least around it, so that three fishermen at three boats stand at one each.
        newest: the one that came last, for cards and coins "on the round table" belong on one and the same"""
        middle = middle_of
        name, *spot, _ = whereto.handle(name)
        x, y = (x, y) if spot[0] is None else spot
        name = name or whereto.THERE
        if name == whereto.THERE:
            thing = min((ground or self.ground(area)).things, key=lambda one: math.dist(one[:2], (x, y)), default=None)
            return thing if thing and math.dist(thing[:2], (x, y)) < 0.5 else (x, y, 0, (-0.5, -0.5, 0.5, 0.5))
        boxes = self.all_in(area)
        called = lambda name: list({thing: [n, thing] for n, thing in self.called_so(area, name, [[n, thing] for n, thing in boxes])}.values())
        some = re.match(r"(?:an?|any|one)\s+(?=\w)", name.strip(), re.I)  # "a table" is any of them
        hits = called(name) or (called(name.strip()[some.end():]) if some else [])
        if not hits and whereto.IS_GREEN.fullmatch(name.strip()) and (green := self.green(area)):
            self.notes.append(f"The green is the open middle between the houses, ({green[0]:.0f}, {green[1]:.0f}) m")
            return *green, 0, (-0.5, -0.5, 0.5, 0.5)
        if not hits and (room := self.middle_of_room(area, name)):
            self.notes.append(f"{name} is a room and no thing, so its middle was taken, ({room[0]:.0f}, {room[1]:.0f}) m")
            return *room, 0, (-0.5, -0.5, 0.5, 0.5)
        if not hits and WATERSIDE.fullmatch(name.strip()) and (shore := self.shore(area, name)):
            self.notes.append(f"Nothing is called {name}, so the edge of the water was taken, ({shore[0][0]:.0f}, {shore[0][1]:.0f}) m")
            return *shore[0], 0, (-0.5, -0.5, 0.5, 0.5)
        if not hits and onground.A_ROAD.fullmatch(name.strip()) and (side := self.roadside(area)):
            self.notes.append(f"Nothing is called {name}, so the side of the road was taken, ({side[0][0]:.0f}, {side[0][1]:.0f}) m")
            return *side[0], 0, (-0.5, -0.5, 0.5, 0.5)
        if not hits:
            every = sorted({n for n, _ in boxes if n})
            if len(every) > SOME:
                every.sort(key=lambda n: -difflib.SequenceMatcher(None, name.lower(), n.lower()).ratio())
            raise ValueError(f"Nothing in {area} is called {name!r}, so nothing was placed next to it. If it is still to be built, build it first. "
                             f"There are: {', '.join(every[:SOME])}" + (f" and {len(every) - SOME} more, inspect_module '{area}.git' lists them" if len(every) > SOME else ""))
        if len(hits) > 1 and (ground or newest) and (x is None or y is None):
            self.notes.append(f"{len(hits)} are called {name!r}. The one at ({middle(hits[-1][1])[0]:.0f}, {middle(hits[-1][1])[1]:.0f}) m was taken")
            hits = hits[-1:]
        if len(hits) > 1 and spread and (x is None or y is None):
            self.chosen = getattr(self, "chosen", None) or collections.Counter()  # what this call has placed is in no file yet
            those, near = [box for _, box in hits], collections.Counter(min((box for _, box in hits), key=lambda box: math.dist(middle(box), middle(one))) for one in {one for _, one in boxes}
                                                                       if min(math.dist(middle(box), middle(one)) for _, box in hits) < TILE)
            box = min(those, key=lambda box: near[box] + self.chosen[area, box])
            self.chosen[area, box] += 1
            self.notes.append(f"{len(hits)} are called {name!r}: " + ", ".join(f"({middle(b)[0]:.0f}, {middle(b)[1]:.0f})" for b in those)
                              + f" m. The one at ({middle(box)[0]:.0f}, {middle(box)[1]:.0f}) m was taken, with the least beside it. For another give x and y as well")
            return box
        if len(hits) > 1 and (x is None or y is None) and some:  # the one where somebody is rather than an empty one
            folk = [(float(one["XPosition"]), float(one["YPosition"])) for one in load_gff(self.drv.check.files()[f"{area}.git"])[0].get("Creature List", ())]
            box = max((box for _, box in hits), key=lambda box: sum(math.dist(middle(box), one) < 3 for one in folk))
            self.notes.append(f"{len(hits)} fit {name!r}. The one at ({middle(box)[0]:.0f}, {middle(box)[1]:.0f}) m was taken")
            return box
        if len(hits) > 1 and (x is None or y is None):
            raise ValueError(f"{area} has {len(hits)} that fit {name!r}: " + ", ".join(f"{n} at ({middle(b)[0]:.0f}, {middle(b)[1]:.0f}) m" for n, b in hits)
                             + ". Nothing was placed. Give x and y in meters as well: the nearest one counts.")
        return min((b for _, b in hits), key=lambda b: math.dist(middle(b), (x, y)) if x is not None and y is not None else 0)

    def set_on(self, area, said, what, x=None, y=None, many=1):
        """Small things stand on something: "on the altar", and what is beside somebody with a table before them on that -> [(x, y, meters up, where its front looks to, or None if that is all the same)], or None if it belongs on the floor"""
        asked, name = whereto.says_on(said), whereto.handle(said)[0]
        files = self.drv.check.files()
        try:
            store, row = furniture.Store(self.haks(), files), self.choice("placeable", what)
            piece = store(row["resref"].lower())
        except ValueError:  # nothing is seen of it
            return None
        if not asked and not ontop.is_small(piece):
            return None
        spot = middle_of(self.meant(area, said, x, y, newest=bool(asked)))
        somebody = any(one["kind"] == "creature" and math.dist((one["x"], one["y"]), spot) < 0.05 for one in self.standing_there(area))
        if not asked and not somebody:
            return None
        ground = self.ground(area)
        things = placed.standing(files[f"{area}.git"], ground, store)[0]
        on, near = (ontop.table_of(things, spot, piece) or (None, None)) if somebody else (
            min((one for one in things if math.dist((one.x, one.y), spot) < 1), key=lambda one: (not ontop.top_of(one), math.dist((one.x, one.y), spot)), default=None), None)  # not the rug under the desk
        floats = bool(re.match(r"floating\b", row["path"][-1], re.I))
        out = ontop.put(on, piece, things, near, many, floats) if on else []
        many = len(out) if floats else many
        if len(out) < many:
            self.notes += [f"There is no free place on {name} for {row['path'][-1]}, so it is beside it"] if asked else []
            return None
        where = [one.told() for one in out]
        before = f"the {on.role or 'table'} before " if somebody else ""
        self.notes.append(f"{row['path'][-1]} {'floats over' if floats else 'stands on'} {before}{name}")
        return [(one["x"], one["y"], round(one["z"] - self.on_ground(area, one["x"], one["y"]), 2), (one["turn"] + 180) % 360 if on.role in ontop.FRONT else None) for one in where]

    def middle_of_room(self, area, name):
        """The middle in meters of the room that is called so, or of the largest one if the whole area is, else None"""
        return roomsense.middle(tiles) if (tiles := self.tiles_called(area, name)) else None

    def tiles_called(self, area, name):
        """The tiles of that room, else None"""
        if f"{area}.are" not in self.drv.check.files():
            return None
        land, every = self.land(area), self.rooms_in(area)
        said, like = " ".join(name.lower().split()).removeprefix("the "), shelf.planner().like
        wanted, asked = like(said), self.room_meant(area)(f"the {said}")
        tiles = every[asked[0][0]][0] if asked and asked[0] else every[there][0] if (there := self.place_called(area, name)) else next((tiles for tiles, kind in every.values() if kind and (kind == said or wanted and like(kind) is wanted)), None) if land.set.interior else None
        if not tiles and f" {said} " in f" {self.shown_name(area).lower()} ":
            tiles = max((tiles for tiles, _ in every.values()), key=len, default=None) if land.set.interior else set(land.tiles())
        return tiles or None

    def indoors(self, area):
        """The rooms of an area as rooms_in tells them. Outside there are none"""
        return self.rooms_in(area) if self.land(area).set.interior else {}

    def shown_name(self, area):
        """The name people see of an area, or "" if it has none"""
        try:
            return self.shown(area)
        except ValueError:
            return ""

    def room_meant(self, area):
        """-> what tells which rooms of this area some words begin with, "the last chamber" or "each cell", see roomsense.meant. Outside only a number means one, for "the hall" is a building there"""
        every, numbered = functools.cache(lambda: self.indoors(area)), functools.cache(lambda: self.rooms_in(area))
        like = shelf.planner().like if shelf.PLANNERS else lambda words: None
        return lambda words, named=False: roomsense.meant(words, numbered if roomsense.NUMBERS.match(words) else every, functools.cache(lambda by_way: self.in_order(area, every(), by_way)), like, self.shown_name(area), named)

    def in_order(self, area, every, by_way=True):
        """The numbers of the rooms as one comes to them, without stairs and other pieces that only lead elsewhere. Those of a planned area were numbered like that. by_way False: in no such order"""
        land = self.land(area)
        leads = lambda tiles: tiles <= land.fixed.keys() and any(roomsense.WAY.search(land.fixed[tile]) for tile in tiles)
        own = [n for n, (tiles, _) in every.items() if not leads(tiles)] or list(every)
        if not by_way or self.as_told(area) or len(own) < 2:
            return sorted(own)
        paths = self.ways(area)
        return sorted(own, key=lambda n: (min(paths.meters((x + 0.5) * TILE, (y + 0.5) * TILE) for x, y in every[n][0]), n))

    def objects(self, area, kind):
        """(tag, x, y) of everything of a kind in the saved area."""
        return [(o["tag"], o["x"], o["y"]) for o in objects_in(self.drv.check.files()[f"{area}.git"])
                if o["kind"] == kind or kind == "merchant"]

    def names(self, path):
        return [row[-1] for row in self.desk.branch(self.tree(True), path)]

    # ---- ground --------------------------------------------------------------
    def land(self, area):
        return Land(self.drv.check.files()[f"{area}.are"], self.tileset(area))

    def meters_up(self, land, x, y):
        size = [side * TILE for side in land.size]
        return round(land.high_at(min(max(x, 0), size[0]), min(max(y, 0), size[1])) * land.set.step, 2)

    def on_ground(self, area, x, y):
        """How high the ground is at a spot: by the walk map there, or else from the corners of the tile. 0 if its tileset is in no hak that is there: then what is moved stays as high as it was"""
        try:
            its = self.tileset(area)
        except ValueError as err:
            if (line := f"LOOK: {str(err).rstrip('.')}, so nobody knows how high the ground is there") not in self.notes:
                self.notes.append(line)
            return 0.0
        up = walk.Walk(self.drv.check.files()[f"{area}.are"], its, self.haks()).up(x, y)
        return round(self.meters_up(self.land(area), x, y) if up is None else up, 2)

    def site(self, area, what, near=""):
        """-> (its full name, x, y, turns): a tile where a building fits, near a thing or the middle of the area, with a way between it and others, on ground that nothing stands on, its door to the middle"""
        land, there = self.land(area), self.standing(area)
        entry = self.building(land, what, there)
        info, middle = land.set.groups[entry["group"]], (land.width / 2 - 0.5, land.height / 2 - 0.5)
        if near:
            x, y, _, (left, low, right, high) = self.meant(area, near)
            middle = ((x + (left + right) / 2) / TILE - 0.5, (y + (low + high) / 2) / TILE - 0.5)
        taken, things = [tuple(spot) for one in there for spot in one["covers"]], [(int(one["x"] // TILE), int(one["y"] // TILE)) for one in self.standing_there(area)]
        usual = land.set.usual["default"].lower()

        def cost(spot):
            covers = land.covers(entry["group"], *spot)
            close = min((math.dist(a, b) for a in covers for b in taken), default=9)
            around = {(a + i, b + k) for a, b in covers for i, k in ((0, 1), (0, -1), (1, 0), (-1, 0))} - {*covers, *taken}
            open_ = sum(land.inside(*one) and all(name == usual for name, _ in land.corners_of(*one)) for one in around)  # nobody gets to a house in the middle of the trees
            edge = min(min(a, b, land.width - 1 - a, land.height - 1 - b) for a, b in covers)
            doors = [(a + to[0] / TILE, b + to[1] / TILE) for (a, b), number in covers.items() for slot in land.set.doors.get(number, ()) for to in [turned_by(*slot[:2], spot[2])]]
            changed, pond = land.moved(entry["group"], *spot)  # a lighthouse stands at the sea that is there, and not beside a pond of its own in the woods
            return (40 * pond + changed + min(math.dist(one, middle) for one in covers) + 5 * max(0, 2 - open_) + 4 * max(0, 3 - close) + 3 * (edge < 1) + 20 * sum(one in covers for one in things)
                    + 0.3 * min((math.dist(door, middle) for door in doors), default=0))
        bridges = {tile for tiles in self.bridges(area) for tile in tiles}  # where nothing fits as the ground is, a bridge counts as ground that can be changed, and was gone then
        spots = [spot for spot in land.spots_for(entry["group"]) if not bridges & {*land.covers(entry["group"], *spot)}]
        if not spots and bridges and land.spots_for(entry["group"]):
            raise ValueError("it would only fit where a bridge is, and the bridge stays. Nothing was placed.")
        if not spots:
            raise ValueError(f"{info['name']} fits nowhere in this area as the ground is. It needs: {tilebook.needs(land.set, entry['group']) or 'more free room'}. Nothing was placed.")
        return " > ".join(entry["path"]) + (f"#{entry['number']}" if entry["number"] else ""), *min(spots, key=lambda spot: (round(cost(spot), 3), spot))

    def building(self, land, what, standing=None):
        """The one feature or group of the tileset's palette with this name. standing: the buildings that are there; then any of that kind will do, and another one each time"""
        found = tilebook.find(land.set, what)
        if len(found) == 1:
            return found[0]
        if not found or standing is not None:
            if entry := next(filter(None, (alike(land, what, standing or ()) for alike in ALIKE)), None):
                note = f"This tileset has no {what!r}, so it is {entry['path'][-1]!r}"
                self.notes += [note] if not found and note not in self.notes else []
                return entry
        if found:
            raise ValueError(f"{len(found)} are called {what!r} in this tileset. Nothing was placed. Name one: " + "; ".join(map(tilebook.shown, found[:40])))
        names = [e["path"][-1] for e in land.set.entries]
        near = difflib.get_close_matches(what.split(">")[-1].strip(), names, 12, 0.5) or sorted(set(names))[:60]
        raise ValueError(f"Nothing is called {what!r} in this tileset. Nothing was placed. "
                         + (f"The nearest names: {'; '.join(near)}" if near else "It has no buildings and features") + ". describe_tileset lists and shows them.")

    def ready_for(self, land, group, x, y, turns):
        """The land with the ground this building needs there, if the tileset has tiles for all of it"""
        return land.ready(group, x, y, turns)

    def fitting(self, land, group, x=None, y=None, most=8):
        """Where a building fits, the nearest first, in words."""
        spots = land.spots_for(group)
        if x is not None and y is not None:
            spots.sort(key=lambda s: math.dist(s[:2], (x, y)))
        if not spots:
            return f"It fits nowhere in this area as the ground is. It needs: {tilebook.needs(land.set, group) or 'more free room'}."
        return ("It fits at (x, y, turns): " if x is None else "Nearest places where it fits, as (x, y, turns): ") + ", ".join(
            f"({a}, {b}, {t})" for a, b, t in spots[:most]) + (f" and {len(spots) - most} more" if len(spots) > most else "")

    def shape(self, area, steps, plan_only=False):
        """Change ground, heights and roads as planned. All of it is checked against the tileset before the first click."""
        area = self.area(area)
        if any(step.get("do") in WHOLE for step in steps):
            return self.resize(area, steps, plan_only)
        walled = not plan_only and self.start_in_wall(area)
        goal = self.shaped = self.land(area)
        notes = goal.plan(steps)
        first, later = ([thing for thing in goal.extras if bool(thing.get("first")) == early] for early in (True, False))
        placed = self.furnish(area, first) if first and not plan_only and not goal.missing() else []  # chambers whose ground no brush can paint
        said = self.shape_as(area, goal, notes, plan_only) + placed
        if goal.mood:
            said.append(f"Mood: {'; '.join(self.mood_of(area, goal).told)}")
        if not plan_only and said[0].startswith(("OK", "The ground is")):
            if later:
                said += self.furnish(area, later)
            air = []
            if goal.doors:
                said += self.hang_doors(area, goal.doors, (lambda: air.extend(self.atmosphere(area, goal))) if goal.mood or goal.lights else None)
            elif goal.mood or goal.lights:
                air = self.atmosphere(area, goal)
            said += air
            if goal.rooms:
                plain = roomsense.plainly({n: getattr(kind, "said", "") for n, kind in goal.kinds.items()}) if goal.set.interior else {}
                self.drv.rooms[area] = roomsense.Rooms(goal.rooms, {n: plain.get(n) or roomsense.name_in(getattr(kind, "called", "")) or ("" if goal.set.interior else openair.name_of(getattr(kind, "called", "") or getattr(kind, "said", ""))) for n, kind in goal.kinds.items()})
                said += self.furnished(area, goal)
                said.append(self.on_foot(area, goal.rooms, next((hit[1] for line in said if (hit := re.search(r"bridge over it is broken.* Beyond it lie ([\d, ]+),", line))), "")))
            if walled and not self.ground(area).bare():
                plan = self.plan()
                plan.shaped = goal
                said += self.start_moved(plan.entry(area))
        return said

    def furnished(self, area, goal):
        """Furniture into the planned rooms of an area, see Plan.furnished"""
        plan = self.plan()
        if said := plan.furnished(area, goal):
            said = said + self.brought(plan, area)
        return said

    # ---- the rooms of an area that is there --------------------------------------
    def as_told(self, area):
        """{number of a room: its tiles} as they were told when the area was planned, as long as it is like that, else None"""
        known = self.drv.rooms.get(area) or {}
        return known if known and set().union(*known.values()) <= set().union(set(), *roomsense.found(self.land(area)).values()) else None

    def name_room(self, area, n, name):
        """From now on room n goes by this name, too, and all keep their numbers"""
        every = self.as_told(area) or roomsense.found(self.land(area))
        self.drv.rooms[area] = roomsense.Rooms(every, {**getattr(every, "names", {}), n: name})

    def rooms_in(self, area, things=None):
        """The rooms of an area: {number: (its tiles, what it is or "")}, numbered as when it was planned, as long as it is like that"""
        land = self.land(area)
        told = self.as_told(area)
        known = told or roomsense.found(land)
        if things is None:
            files = self.drv.check.files()
            things = placed.standing(files[f"{area}.git"], walk.Walk(files[f"{area}.are"], self.tileset(area), self.haks()), furniture.Store(self.haks(), files))[0]
        return roomsense.Rooms({n: (tiles, shelf.planner().kind(thing.role for thing in things if (int(thing.x // TILE), int(thing.y // TILE)) in tiles) or roomsense.ready(land, tiles)) for n, tiles in known.items()},
                               getattr(told, "names", None))

    def room_called(self, area, where, recipe=None, anew=False, homes=()):
        """Which room is meant: by its number, what it is, a spot in meters or a thing that stands in it; else the one that suits the recipe, or the largest, first of all one
        without furniture if it isn't to be done anew. homes: recipes of the rooms where such a thing belongs, the best first
        -> (its number, or 0 for a place outside, its tiles, a spot near which it shall be, or None)"""
        goal, every = self.land(area), self.rooms_in(area)
        said, spot = " ".join(str(where).lower().split()), None
        if hit := re.search(r"(-?\d+(?:\.\d+)?)\s*(?:m\s*)?[,;/ ]\s*(?:y\s*)?(-?\d+(?:\.\d+)?)", said):
            spot = float(hit[1]), float(hit[2])
        elif hit := re.fullmatch(r"(?:the )?(?:room )?(?:number |no\.? |#)?(\d+)", said):
            if int(hit[1]) not in every:
                raise ValueError(f"No room {hit[1]} in {self.shown(area)}. {self.rooms_told(every)}. Nothing was changed.")
            return int(hit[1]), every[int(hit[1])][0], None
        elif said:
            said = re.sub(r"^(?:in|into|inside|within|at|of) ", "", said)
            if got := self.room_meant(area)(said if re.match(r"(?:the|an?|its|rooms?) ", said) else f"the {said}"):
                if not got[0]:
                    raise ValueError(f"{self.shown(area)} has no {roomsense.missing(said)}. {self.rooms_told(every)}. Nothing was changed.")
                return got[0][0], every[got[0][0]][0], None
            like = shelf.planner().like
            wanted = like(said)
            if hits := [n for n, (_, kind) in every.items() if kind and (kind in said or wanted and like(kind) is wanted)]:
                return hits[0], every[hits[0]][0], None
            names = {name.lower(): thing for name, thing in self.all_in(area)}
            if not (called := next((name for name in sorted(names, key=len, reverse=True) if re.search(rf"\b{re.escape(name)}\b", said)), None)):
                raise ValueError(f"No room {where!r} in {self.shown(area)}. Give its number, or x, y in meters, or something that stands there. {self.rooms_told(every)}. Nothing was changed.")
            x, y, _, (x1, y1, x2, y2) = names[called]
            spot = (x, y) if x or y else ((x1 + x2) / 2, (y1 + y2) / 2)
        if spot:
            tile = int(spot[0] // TILE), int(spot[1] // TILE)
            if not goal.inside(*tile):
                raise ValueError(f"{spot[0]:g}, {spot[1]:g} is outside of {self.shown(area)}, which is {goal.width * TILE:g} x {goal.height * TILE:g} m. Nothing was changed.")
            if goal.set.interior and (hits := [n for n, (tiles, _) in every.items() if tile in tiles]):
                return hits[0], every[hits[0]][0], spot
            return 0, {(x, y) for x, y in goal.tiles() if abs((x + 0.5) * TILE - spot[0]) <= 1.5 * TILE and abs((y + 0.5) * TILE - spot[1]) <= 1.5 * TILE}, spot
        if not every:
            return 0, set(goal.tiles()), None
        own = {n: one for n, one in every.items() if not one[0] <= goal.fixed.keys()} or {n: every[n] for n in self.in_order(area, every, False)}  # stairs and the way out are rooms of one piece
        suits = [n for n, (_, kind) in own.items() if recipe and shelf.planner().like(kind) is recipe] or not anew and [n for n, (_, kind) in own.items() if not kind] or list(own)
        if not recipe and not anew and (names := getattr(every, "names", {})):  # chairs for the Abandoned Theater stand in its theater, and not in a dressing room that is larger
            title = f" {self.shown(area).lower()} "
            called = lambda n: [words for words in (" ".join(names[n].lower().split()[at:]) for at in range(len(names[n].split()))) if words not in ("room", "chamber", "hall", "place")] if names.get(n) else []  # "small theater" is a theater
            suits = [n for n in own if any(f" {words} " in title for words in called(n))] or suits
        if goal.set.interior and homes and not recipe:  # an anvil comes to the smithy, be it drawn or a ready-made one
            like, those_in = shelf.planner().like, self.in_order(area, every, False)
            suits = next((those for home in homes if (those := [n for n in those_in if any(words and like(words) is home for words in (every[n][1], getattr(every, "names", {}).get(n)))])), suits)
        if not goal.set.interior and not recipe and not anew:  # under the open sky a second table comes to the first one, and not to a clearing that is still empty
            there = collections.Counter(n for name, _ in self.stood(area) for n in own if name in own[n][0])
            suits = [n for n in own if there[n] == max(there.values())] if there else suits
        n = max(suits, key=lambda n: (len(every[n][0]), -n))
        return n, every[n][0], None

    def stood(self, area):
        """[(its tile, the entry)] of all things that were placed in an area"""
        root = load_gff(self.drv.check.files()[f"{area}.git"])[0]
        return [((int(spot_of(one)[0] // TILE), int(spot_of(one)[1] // TILE)), one) for one in root.get("Placeable List", ())]

    @staticmethod
    def rooms_told(every):
        """The rooms of an area in words, by the names that the user gave them, with their middles in meters"""
        names = getattr(every, "names", {})
        middle = lambda tiles: ", ".join(f"{(sum(v) / len(tiles) + 0.5) * TILE:.0f}" for v in zip(*tiles))
        return "Rooms, their middle in meters: " + "; ".join(f"{n}{f' {names.get(n) or kind}' if names.get(n) or kind else ''} at {middle(tiles)} ({len(tiles)} tiles)" for n, (tiles, kind) in every.items()) if every else "It has no rooms"

    # ---- the size of a finished area ---------------------------------------------
    def resize(self, area, steps, plan_only=False):
        """Makes an area larger or smaller with all that is in it, or turns it, see growing.py, or lays it in another tileset, see otherset.py. Other steps may follow, for the new ground"""
        import growing
        import otherset
        from plans import Plan
        if steps[0].get("do") not in WHOLE or any(step.get("do") in WHOLE for step in steps[1:]):
            raise ValueError('"size" or "tileset" is there once, as the first step: the others count in tiles of the new ground. Nothing was changed.')
        if not plan_only:
            self.saved()  # what isn't saved yet belongs to the area, too
            self.drv.safe_point = self.drv.last_save
        files = dict(self.drv.check.files())
        try:
            words = str(steps[0].get("what") or "")
            if steps[0]["do"] == "tileset":
                name, wanted = otherset.understood(words)
                (made, land, said), goes = otherset.laid(files, area, self.land(area), tilebook.by_name(name, self.haks()), wanted, self.haks()), lambda x, y, facing: (x, y, facing)
            elif (times := growing.quarters(words)) is None:
                made, land, at, said = growing.grown(files, area, self.land(area), words)
                goes = lambda x, y, facing: (x + at[0] * TILE, y + at[1] * TILE, facing)
            else:
                made, land, goes, said = growing.turned(files, area, self.land(area), times)
        except ValueError as err:
            raise ValueError(f"{err}. Nothing was changed.") from None
        self.planned = land, {}
        if rest := steps[1:]:  # tried on the new ground before anything happens
            plan = Plan({**files, **made}, self.haks(), getattr(self, "set", None))
            later = plan.shape(area, rest, plan_only=True)
            self.planned = plan.planned
            if plan_only:
                return [later[0], *said, *later[1:]]
        if plan_only:
            return ["This is possible. Nothing was changed yet.", *said, land.picture()]
        start = self.start_in(area)
        told = self.taken_in(area, made, start and goes(*start))
        wrong = growing.compared(made, self.drv.check.files(), area)
        if steps[0]["do"] == "tileset":  # what it says of the old ground isn't true here
            told = told and ["Checked in the saved module: every tile and every object is as planned. It is the same area, so its links, scripts and variables go on working.", *told[1:]]
        said = [f"{'SAVED, BUT NOT AS PLANNED' if wrong else 'OK, saved'}: {self.shown(area)} has {said[0]}", *said[1:], *told]
        if wrong:
            return [*said, f"{len(wrong)} things differ, look at them: " + "; ".join(wrong[:8])]
        return said + (self.shape(area, rest) if rest else [])

    def taken_in(self, area, made, start=None):
        """Brings a whole area into the module in the place of the one there is, which must not be open meanwhile. start: where players begin in it then. Two pitfalls of the
        toolset lie here, see CAUSES in pitfalls.py: it stumbles if no area is open, and it breaks if the start location goes with the old area"""
        kept = back_up(self.drv.module, self.drv.log_file.parent / "backups")
        before = self.desk.area_tabs(self.drv.areas())[0]
        size = lambda one: (one not in before, self.drv.check.fields(f"{one}.are", "Width") * self.drv.check.fields(f"{one}.are", "Height"))
        others = sorted((one for one in self.drv.areas() if one != area), key=size)
        helper = others[0] if others and before in ([], [area]) else None
        if start:  # it waits in another area meanwhile
            spots = ((one, self.ground(one).nearest(*(side * TILE / 2 for side in self.land(one).size), 200)) for one in others)
            helper, spot = next(((one, spot) for one, spot in spots if spot), (None, None))
            if helper and not self.drv.start_lost():
                self.drv.show_area(helper)
                self.start_at(helper, *spot)
            else:
                helper = None
                if area in before:
                    self.renewed()
        elif helper:
            self.drv.show_area(helper)
        if area in self.desk.area_tabs(self.drv.areas())[0]:
            self.do("tab", tab=area, then="Close")
            self.waiting()
        self.drv.view = None
        paint = lambda: self.start_at(area, *start)
        self.imported(made, self.drv.log_file.parent / "import", first=paint if start and helper else None)
        if start and not helper:
            self.drv.replaced.add(area)
            if math.dist(start[:2], self.start_in(area)[:2]) > 0.1:
                paint()  # in a toolset that is started anew for it
                self.saved()
        self.drv.show_area(area)
        if helper and helper not in before:
            self.do("tab", tab=helper, then="Close")
        return ["Checked in the saved module: every tile of the old ground, every object and every property is as it was. It is the same area, so its links, scripts and variables go on working."
                + (" Players begin at the same place in it." if start else ""), f"The module as it was before: {kept}"]

    def renewed(self, between=None):
        """Starts the toolset anew, with everything saved. Some things it can only do once. between: what is to be done while no program has the module open"""
        self.drv = self.drv.anew(between) if between else self.drv.anew()
        self.desk = self.drv.desktop

    def start_in(self, area):
        """Where in this area players begin: (x, y, degrees counterclockwise from north), or None"""
        own = self.drv.check.fields("module.ifo") if "module.ifo" in self.drv.check.files() else {}
        if str(own.get("Mod_Entry_Area", "")).lower() == area:
            return float(own["Mod_Entry_X"]), float(own["Mod_Entry_Y"]), math.degrees(math.atan2(-float(own["Mod_Entry_Dir_X"]), float(own["Mod_Entry_Dir_Y"]))) % 360

    def start_in_wall(self, area):
        """Whether players begin in this area, and it is all wall: it was made before its rooms, and no spot in it was any better. Without its tileset nobody can tell"""
        with contextlib.suppress(ValueError):
            return bool(self.start_in(area)) and self.ground(area).bare()
        return False

    def start_moved(self, there):
        """They begin on its floor now that it has one. there: what Plan.entry says -> [what to say]"""
        area, x, y, _, east, north = there
        self.start_at(area, x, y, math.degrees(math.atan2(-east, north)) % 360)
        self.saved()
        if math.dist(self.start_in(area)[:2], (x, y)) > 1:
            return [f'LOOK: players begin in the wall of {area}. set_properties("module", {{"Start": "{self.shown(area)} at {x:.1f}, {y:.1f}"}}) puts them on its floor']
        return [f"Players begin in {self.shown(area)} at {x:.1f}, {y:.1f} now, looking {way_of(east, north)}, for nobody could stand where they began"]

    def start_at(self, area, x, y, facing=0.0):
        """Players begin there: paints the start location, which looks north then, and turns it as the mouse does it, by a 32nd of a full turn for each step to the side"""
        if self.drv.start_lost():
            self.renewed()
        up = self.on_ground(area, x, y)
        self.click(area, lambda: self.do("button", text="Paint Start Location"), [{"x": x, "y": y, "z": up}], mode="meters")
        self.waiting()
        steps, spot = round(((facing + 180) % 360 - 180) / 11.25), tuple(map(round, self.drv.view.pixel(x, y, up)))
        while steps:
            some = max(-12, min(12, steps))
            self.desk.drag(spot, (spot[0] + some, spot[1]), held="shift", button="right")
            steps -= some

    def start(self, words):
        """ "Millbrook Village at 40, 12, facing south", "... at the WELL", "Millbrook Village > WELL", or only the area: where players begin -> [what was done]"""
        found = re.fullmatch(r"\s*(?:in\s+)?(.+?)(?:(?:\s+at\s+|\s*>\s*)(.+?))?(?:\s*,?\s*\b(?:facing|looking|looks|to the)\s+(.+?))?\s*", words)
        if not found:
            raise ValueError("Where? Say it like \"Millbrook Village at 40, 12, facing south\" or \"Millbrook Village at the Well\". Nothing was changed.")
        area, spot = self.area(found[1]), None
        middle = [side * TILE / 2 for side in self.land(area).size]
        if not found[2]:
            x, y = self.ground(area).nearest(*middle, 200) or middle
        elif spot := re.fullmatch(r"\(?\s*([\d.]+)\s*,\s*([\d.]+)\s*\)?\s*m?(?:\s*,\s*(north|south|east|west|\d+)\w*)?", found[2]):
            x, y = float(spot[1]), float(spot[2])
        else:
            x, y = self.ground(area).beside(self.meant(area, re.sub(r"^the\s+", "", found[2], flags=re.I), *middle))[0]
        if not self.ground(area).free(x, y):
            near = self.ground(area).nearest(x, y, 200)
            raise ValueError(f"Nobody can stand at {x:g}, {y:g} in {self.shown(area)}. Nothing was changed." + (f" The next free spot: \"{self.shown(area)} at {near[0]:g}, {near[1]:g}\"." if near else ""))
        facing = self.bearing(area, "creature", found[3] or spot and spot[3] or "north", (x, y))
        self.start_at(area, x, y, facing)
        self.saved()
        there = self.start_in(area)
        if not there or math.dist(there[:2], (x, y)) > 1:
            raise RuntimeError(f"The start location isn't there in the saved module: {there}. Look.")
        return [f"Players begin in {self.shown(area)} at {there[0]:.1f}, {there[1]:.1f}, looking {round(there[2])} degrees counterclockwise from north"]

    def on_foot(self, area, rooms, beyond=""):
        """Whether one can walk to each room of the saved area. beyond: "4, 5", those behind a bridge that shall be broken"""
        tiles, wide, deep = tilesense.tiles_of(self.drv.check.files()[f"{area}.are"], self.tileset(area))
        lost = tilesense.cut_off(tiles, self.tileset(area), wide, deep, rooms)
        if beyond and ", ".join(map(str, lost)) == beyond:
            return "Every room can be reached on foot from its own side."
        return f"NOBODY CAN WALK to {'room' if len(lost) == 1 else 'rooms'} {', '.join(map(str, lost))}. Look at it" if lost else "Every room can be reached on foot."

    def open_doorways(self, area, wanted):
        """Places for a door without one, in these tiles: {blueprint: [slot]}. A doorway belongs to the tiles on both sides: the more special door counts"""
        slots = doors_near(door_slots(self.drv.check.files()[f"{area}.are"], self.tileset(area)), self.drv.check.fields(f"{area}.git", "Door List"))
        usual, places, out = max(sorted(set(wanted.values())), key=list(wanted.values()).count, default=None), {}, {}
        for slot in slots:
            place, door = (round(slot["x"]), round(slot["y"])), wanted.get(tuple(slot["tile"]))
            door = door and self.door_for(slot, door)
            if door and not slot["door"] and (place not in places or places[place][0] == usual):
                places[place] = door, slot
        for door, slot in places.values():
            out.setdefault(door, []).append(slot)
        return out

    def door_for(self, slot, usual):
        """The blueprint of the door for a doorway: some are made for one door only"""
        rows = moods.table("doortypes", tuple(self.haks())) if slot["type"] else []
        own = rows[slot["type"]].get("TemplateResRef") if slot["type"] < len(rows) else None
        return own.lower() if own and own != "****" else usual

    def hang_doors(self, area, wanted, saving=None):
        """Puts a door into each free doorway of these tiles, all of one kind in one go. wanted: {tile: blueprint}. saving: what else is to be done before
        the area is saved, and saves it"""
        first = todo = self.open_doorways(area, wanted)
        for step in range(3):
            for blueprint, slots in todo.items():
                self.click(area, functools.partial(self.choose_blueprint, "door", blueprint), [dict(zip("xyz", into_doorway(slot)[step])) for slot in slots], mode="meters", keep_active=True)
                self.waiting()
            if not todo and not saving:
                break
            (saving or self.saved)()
            saving, todo = None, self.open_doorways(area, wanted)
        many, left = sum(map(len, first.values())), sum(map(len, todo.values()))
        return [f"Doors: {many - left} hang in {many} doorways ({', '.join(sorted(first))})" + ("" if not left else f". NOT in {[(slot['x'], slot['y']) for slots in todo.values() for slot in slots]}")] if many else []

    def mood_of(self, area, goal):
        """What the words of a plan make of this area: a Mood, with the lights of its tiles dealt"""
        are, outside = self.drv.check.fields(f"{area}.are"), not goal.set.interior and not int(self.drv.check.fields(f"{area}.are", "Flags") or 0) & 3
        words = " ".join(goal.mood.split())
        if name := re.fullmatch(r"(?:the mood |the light |light |mood )?(?:like|as in|of) (.+)", words, re.I):
            mood = self.mood_like(goal.set, name[1])
        else:
            mood = moods.mood(words, outside, are, self.haks(), goal.place)
        mood.dealt, mood.outside = {}, outside
        if mood.lights and not outside:
            mood.dealt = moods.deal(mood.lights, goal.tiles(), f"{area}{words}", [tiles for _, tiles in sorted((goal.rooms or roomsense.found(goal)).items())])
        return mood

    def mood_like(self, tileset, name):
        """The mood of another area of this module, or of one in the game's own modules"""
        if (known := whereto.area_called(name, {a: self.shown(a) for a in self.drv.areas()})) is not None:
            return moods.like(load_gff(self.drv.check.files()[f"{known}.are"])[0], load_gff(self.drv.check.files()[f"{known}.git"])[0], self.shown(known), self.haks())
        every = [tileset.file, *(n for n in tilebook.originals() if n != tileset.file)]
        said = name.strip().lower()
        if not (hits := [a for file in every for a in tilebook.original(file) if said in (a["name"].lower(), a["file"])] or [a for file in every for a in tilebook.original(file) if len(said) > 3 and said in a["name"].lower()]):
            near = difflib.get_close_matches(name.lower(), [a["name"].lower() for a in tilebook.original(tileset.file)], 8, 0.4) or sorted({a["name"].lower() for a in tilebook.original(tileset.file)})[:12]
            raise ValueError(f"No area {name!r} in this module or in the game's own ones. Original ones with this tileset: {', '.join(near)}")
        are, git = tilebook.parts(hits[0])
        return moods.like(load_gff(are)[0], load_gff(git)[0] if git else None, f"{hits[0]['name']} ({hits[0]['module'].stem})", self.haks())

    def atmosphere(self, area, goal):
        """Light, fog, weather, sky, sounds and the lights of tiles, in the toolset's own windows -> [what the saved area says about it]"""
        wanted, out = dict(goal.lights), []
        if goal.mood:
            mood = self.mood_of(area, goal)
            wanted = self.whole(area, mood.dealt) | wanted
            self.mood_window(area, mood)
        if wanted:
            out += self.light_up(area, wanted, bool(goal.mood))
        else:
            self.saved()
        if goal.mood:
            are = self.drv.check.fields(f"{area}.are")
            if left := [f"{field} is {are.get(field)}, not {value}" for field, value in self.settable(are, mood.fields).items() if are.get(field) is not None and abs(float(are[field]) - float(value)) > 0.01]:
                out.append(f"NOT set as wished: {'; '.join(left)}")
        return out or ["Light and sounds are saved."]

    def boxes(self, area):
        """The tiles of the rectangle that each building and ready-made room takes up, also those it leaves as they are"""
        groups, out = self.tileset(area).groups, []
        for one in self.standing(area):
            its = groups[one["group"]]
            out.append([(one["tile"][0] + dx, one["tile"][1] + dy) for x in range(its["columns"]) for y in range(its["rows"]) for dx, dy in [turned_by(x, y, one["turns"])]])
        return out

    def whole(self, area, lights):
        """The same, with one light for all of each building and ready-made room"""
        out = dict(lights)
        for tiles in self.boxes(area) if lights else ():
            if lit := collections.Counter(out[tile] for tile in tiles if tile in out).most_common(1):
                out |= dict.fromkeys(tiles, lit[0][0])
        return out

    @staticmethod
    def settable(are, fields):
        """Those of these fields that the window lets one change: at eternal night there is no sun, and in a house no weather"""
        always = None if fields.get("DayNightCycle", are.get("DayNightCycle")) else "Moon" if fields.get("IsNight", are.get("IsNight")) else "Sun"
        inside = int(are.get("Flags") or 0) & 1
        return {name: value for name, value in fields.items() if not (always and name.startswith(("Sun", "Moon")) and not name.startswith(always)) and not (inside and name in ("WindPower", "ChanceSnow", "ChanceRain", "ChanceLightning"))}

    def mood_window(self, area, mood):
        """Sets a mood in the properties of the area: the light scheme, what is different from it, and the sounds"""
        haks, are = self.haks(), self.drv.check.fields(f"{area}.are")
        self.drv.show_area(area)
        self.do("menu", command="area properties")
        self.opened()
        try:
            start = dict(are)
            if mood.chosen is not None:  # it deals lights to all tiles, which costs no time
                self.do("tab", tab="Visual")
                row = moods.table("environment", tuple(haks))[mood.chosen]
                self.do("cell", row=palette.text_of(int(row["STRREF"])))
                start |= moods.scheme(mood.chosen, haks)
            changed = {name: value for name, value in self.settable(are, {**are, **mood.fields}).items() if name in ("DayNightCycle", "IsNight", *moods.WINDOW) and value != start.get(name)}
            values = {}
            if changed.keys() & {"DayNightCycle", "IsNight"}:
                goal = {**start, **changed}
                values["rbDayNightCycle" if goal["DayNightCycle"] else "rbAlwaysNight" if goal["IsNight"] else "rbAlwaysDay"] = "True"
            for name, value in changed.items():
                if part := moods.WINDOW.get(name):
                    values[part] = moods.shown(int(value)) if part.startswith("p") else str(bool(value)) if part.startswith("xb") else f"{float(value):g}"
            if values:
                self.environment(values)
            if mood.sounds:
                self.do("tab", tab="Audio")
                for name, row in mood.sounds.items():
                    self.do("field", id=moods.AUDIO[name], value=str(row))
            self.waiting()
        except (ValueError, RuntimeError):
            self.back_out("TdlgAreaProperties")
            raise
        self.do("button", text="OK")
        self.waiting()

    def sky(self, left):
        """Of the settings of an area those that lie behind other windows: its light scheme, and all of Customize Environment. Takes them out of left -> what was set"""
        done = []
        if name := next((name for name in left if plain(name) in ("lightscheme", "lightingscheme")), None):  # before the others, for it sets all of them
            self.do("tab", tab="Visual")
            self.do("cell", row=str(left[name]))
            done.append(f"{name} = {left.pop(name)}")
        behind = {name: found for name, value in left.items() if (found := moods.control(name, value))}
        if behind:
            self.environment(dict(behind.values()))
            done += [f"{name} = {left.pop(name)}" for name in behind]
        return done

    def environment(self, values):
        """Fills in the window Customize Environment of an area's properties. values: {control: value}"""
        self.do("tab", tab="Visual")
        self.do("button", text="bCustomize")
        self.expect("TdlgEnvironment")
        for part, value in sorted(values.items(), key=lambda one: not one[0].startswith("rb")):  # day or night first: it decides what else can be changed
            self.do("field", id=part, value=str(value))
        self.do("button", text="OK")
        self.expect("TdlgAreaProperties")

    def back_out(self, window):
        """Closes the windows up to this one with Cancel, unless the toolset asks something"""
        for _ in range(4):
            front = self.desk.form()["class"]
            if self.drv.question():
                break
            self.do("button", text="Cancel")
            if front == window:
                break

    def lights_in(self, area):
        """{tile: its four lights} in the saved area"""
        are = self.drv.check.fields(f"{area}.are")
        return {(n % are["Width"], n // are["Width"]): tuple(int(tile.get(f"Tile_{part}", 0)) for part in ("MainLight1", "MainLight2", "SrcLight1", "SrcLight2")) for n, tile in enumerate(are["Tile_List"])}

    def light_up(self, area, wanted, changed=False):
        """Gives tiles their lights: selects them as rectangles, and sets the colors for all of them at once -> [how it went]. changed: a light scheme has dealt
        others since the last save"""
        chart, said, joined = moods.chart(self.haks()), [], moods.links(self.boxes(area))
        for last in (False, True):
            now = self.lights_in(area)
            now = {tile: (-1, -1, *lit[2:]) for tile, lit in now.items()} if changed and not last else now
            keep = {tile: (*lit[:2], *now[tile][2:]) for tile, lit in wanted.items()} if last else wanted  # a tile without lamps keeps what it has
            todo = moods.blocks(keep, now, joined)
            if not todo:
                break
            land = self.land(area)
            self.view(area)
            self.do("button", text="sbModeTerrain")
            for x1, y1, x2, y2, lit in todo:
                ends = [self.drv.view.pixel(*at, self.meters_up(land, *at)) for at in (((x1 + 0.5) * TILE, (y1 + 0.5) * TILE), ((x2 + 0.5) * TILE, (y2 + 0.5) * TILE))]
                ends = [tuple(round(c) for c in end) for end in ends]
                self.desk.drag(*ends, quick=True) if ends[0] != ends[1] else self.desk.click(ends[0])
                self.desk.click(ends[1], "right")
                self.do("popup", command="Tile Properties")
                self.expect("TdlgTileProperties")
                fields = {f.get("part"): f for f in self.desk.fields()}  # solid rock has no lights: there they are grey and have no color
                for part, row in zip(("pMainLight1", "pMainLight2", "pSourceLight1", "pSourceLight2"), (*lit[:2], 2 * lit[2], 2 * lit[3])):  # lamps have every second color
                    if fields[part].get("value") and fields[part]["value"].upper() != chart[row]:
                        self.do("field", id=part, value=chart[row])
                self.do("button", text="OK")
                self.expect("TfrmFrame", 120)  # for each tile it needs up to a sixth of a second
            self.drv.view_mark = self.desk.view_mark(self.drv.view_mark["points"])
            self.saved()
        now = self.lights_in(area)
        wrong = sorted(tile for tile, lit in wanted.items() if now[tile][:2] != lit[:2])
        lit = sum(any(now[tile][:2]) for tile in wanted)
        said.append(f"Lights of {len(wanted)} tiles are set, {lit} of them lit" + (f", BUT NOT as wished on {wrong[:12]}" if wrong else ""))
        return said

    def furnish(self, area, things):
        """Puts the stairs, doors and ready-made rooms of a plan onto its ground"""
        self.notes = []
        return self.place(area, things)

    def shape_as(self, area, goal, notes, plan_only=False):
        """Make the ground of an area as in this Land"""
        if missing := goal.missing():
            raise ValueError("Nothing was changed: the tileset can't show this. " + "; ".join(f"tile {spot}: {why}" for spot, why in missing[:8])
                             + (f"; and {len(missing) - 8} more" if len(missing) > 8 else "")
                             + ". Leave more room between different kinds of ground, heights and roads, or choose another place.")
        clicks = sum(len(spots) for _, _, spots in goal.clicks())
        if goal.clear:
            notes.append(f"{len(goal.clear)} tiles get their plainest look, without rocks, bushes and such")
        wanted = {tile: self.plainest(goal, tile) for tile in goal.clear}
        wanted |= {tile: looks for tile, looks in goal.passages.items() if tile not in goal.fixed and tile not in wanted and looks & {n for n, _ in goal.set.shapes.get(land_shape(goal.corners_of(*tile), goal.edges_of(*tile)), ())}}
        if goal.wear:
            chosen, without = tilesense.choose(goal)
            wanted.update(chosen)
            alone = without.pop("another", [])
            if chosen or without:
                notes.append(f"{len(chosen)} tiles get a look of their own" + "".join(f"; {what}: no such look for {len(spots)} tiles, as {spots[0]}" for what, spots in without.items()))
            if alone:
                notes.append(f"No other tile fits on {alone[0] if len(alone) == 1 else f'{len(alone)} tiles, as {alone[0]}'}: NOT changed")
        if plan_only:
            self.planned = goal, {tile: next((n, t) for n, t in goal.set.shapes[land_shape(goal.corners_of(*tile), goal.edges_of(*tile))] if n in numbers)
                                  for tile, numbers in wanted.items() if numbers}
            return [f"This is possible, with {clicks + len(goal.extras)} clicks. Nothing was changed yet.", *notes, goal.finished().picture()]
        if not clicks and not wanted:
            return ["The ground is like that already.", *notes]
        for attempt in range(3):  # painting can change what is next to it: compare with the plan, and do the rest again
            now = self.land(area)
            if attempt:  # now and then the toolset's brush stays where it last painted. Setting up the view again frees it
                self.drv.view = None
            now.corner, now.edge = dict(goal.corner), dict(goal.edge)
            now.remove = [t for t in goal.remove if t in now.fixed]
            for brush, button, spots in now.clicks():
                def chosen(brush=brush):
                    self.do("button", text="sbTerrain")
                    hwnd = self.tree(False)
                    row = best(self.desk.branch(hwnd, ["Terrain"]), [now.set.called.get(brush, brush)])
                    if len(row) != 1:
                        raise RuntimeError(f"No brush {brush!r} in the palette. There are: {', '.join(r[-1] for r in self.desk.branch(hwnd, ['Terrain']))}")
                    self.do("choose", path=row[0])
                for start in range(0, len(spots), 100):
                    self.click(area, chosen, [{"x": within(x, now.width), "y": within(y, now.height), "z": high * now.set.step} for x, y, high in spots[start:start + 100]],
                               mode="meters", button=button if button != "left" else None)
            self.waiting()
            if wanted and (clicks or not attempt):
                if now.clicks():
                    self.saved()  # what lies there now decides how to clear it
                left_over = self.sweep(area, wanted)
                if left_over:
                    notes.append(f"NOT changed to the look: {left_over}")
            self.saved()
            after = self.land(area)
            if not (left := goal.differs(after) + [t for t in goal.remove if t in after.fixed]):
                return [f"OK, saved, and it is exactly as planned ({clicks} clicks).", *notes, *self.notes]
        done = self.land(area)
        return [f"SAVED, BUT NOT AS PLANNED in {len(left)} places, first {left[:10]}. The toolset refused some of it. Look at it, and use Undo or "
                "another plan.", *notes, done.picture()]

    def plainest(self, land, tile):
        """The versions of a tile's look without rocks, bushes and such: the smallest models with a simple floor."""
        numbers = {n for n, _ in land.set.shapes.get(land_shape(land.corners_of(*tile), land.edges_of(*tile)), ())}
        haks = self.haks() if len(numbers) > 1 else ()
        weights = {n: look_of(land.set.models[n], tuple(haks)) for n in numbers}
        size, faces = min(weights.values(), default=(0, 0))[0], min((f for _, f in weights.values()), default=0)
        return {n for n, (bytes_, floor) in weights.items() if bytes_ <= 1.3 * size and floor <= max(8, faces)} or numbers

    def sweep(self, area, wanted):
        """Shift+right-click without a brush shows the next look of a single tile: each version in its turns, by number. The saved file says
        what is there now, so it can be counted how often to click until a wanted one comes. wanted: {tile: numbers}. -> the tiles where it didn't work"""
        for attempt in range(5):
            land, todo = self.land(area), []
            for (x, y), plain in wanted.items():
                looks = sorted(set(land.set.shapes.get(land_shape(land.corners_of(x, y), land.edges_of(x, y)), ())))
                if (now := land.looks.get((x, y))) in looks and now[0] not in plain:
                    if ahead := next((k for k in range(1, len(looks)) if looks[(looks.index(now) + k) % len(looks)][0] in plain), 0):
                        todo.append((x, y, ahead))
            if not todo or attempt == 4:
                return [(x, y) for x, y, _ in todo]
            self.view(area)
            self.do("button", text="sbModeTerrain")
            for x, y, ahead in todo:
                at = (x + 0.5) * TILE, (y + 0.5) * TILE
                self.desk.click(self.drv.view.pixel(*at, self.meters_up(land, *at)), "right", 1, "shift", times=ahead)
            self.drv.view_mark = self.desk.view_mark(self.drv.view_mark["points"])
            self.saved()

    def standing(self, area):
        return buildings(self.drv.check.files()[f"{area}.are"], self.tileset(area))

    def free_slot(self, area, x, y):
        """Doors stand only where a building or wall has a place for one: the nearest free one."""
        slots = doors_near(door_slots(self.drv.check.files()[f"{area}.are"], self.tileset(area)),
                           self.drv.check.fields(f"{area}.git", "Door List"))
        near = sorted((math.dist((s["x"], s["y"]), (x, y)), n) for n, s in enumerate(slots) if not s["door"])
        if not near or near[0][0] > 1.5 * TILE:
            raise ValueError(f"No free place for a door within 15 m of ({x:g}, {y:g}). " + (f"Free ones: {[(slots[n]['x'], slots[n]['y']) for _, n in near]}" if near else
                             f"Each of the {len(slots)} doorways has its door already, so there is nothing to do" if slots else "This area has no doorway: doors hang only in buildings and between rooms"))
        return slots[near[0][1]]

    # ---- properties ------------------------------------------------------------
    def properties(self, what, values, wears=()):
        """what: 'module', 'area NAME', or an object as 'AREA > TAG', or by its tag or name alone if only one area has it."""
        if (many := self.all_those(what)) is not None:
            return self.every_one(what, many, values, wears)
        if (each := lining.several(what)) and (each[0].lower() not in BOOKS or each[0].lower() in self.drv.areas()):
            return self.together(self.area(each[0]), each[1], values, wears)
        what = self.in_full(what)
        if wears and ">" not in what:
            raise ValueError("Only a creature wears something: 'AREA > TAG'")
        if what.strip().lower() == "module":
            if key := next((name for name in values if plain(name) in ("start", "startlocation", "startarea")), None):
                told = self.start(str(values[key]))
                if not (values := {name: value for name, value in values.items() if name != key}):
                    return told
                self.notes += told
            if key := next((name for name in values if plain(name) in ("haks", "hak", "hakpaks")), None):
                told = self.haks_are(str(values[key]))
                if not (values := {name: value for name, value in values.items() if name != key}):
                    return told
                self.notes += told
            _, variables, left = hanging.taken("module", values)
            if variables:  # its file is written anew with each save, so it is read right before
                self.notes += hanging.slips(variables)
                self.saved()
                root, form = load_gff(self.drv.check.files()["module.ifo"])
                told = hanging.hang(root, {}, variables)
                self.while_closed({"module.ifo": packed(root, form)})
                if not (values := left):
                    return told
                self.notes += told
            self.window_of("module")
        elif (book := what.partition(">")[0].strip().lower()) in BOOKS and book not in self.drv.areas():
            if book == "conversation":
                new, told, gone = talkbook.changed(self.drv.check.files(), what.partition(">")[2], values, self.haks())
            elif book == "window":
                new, told, gone = windowbook.changed(self.drv.check.files(), what.partition(">")[2], values)
            elif book == "script":
                new, told, gone = pieces.script_changed(self.drv.check.files(), what.partition(">")[2], values)
            elif book == "file":  # each value as it stands there
                self.saved()
                [new, told], gone = rawfields.changed(self.drv.check.files(), what.partition(">")[2], values), ()
            else:
                [new, told], gone = books.changed(book, what.partition(">")[2], values, self.drv.check.files()), ()
            self.while_closed(new, gone)
            self.notes += [one for one in told if one.startswith("LOOK")]  # on a line of its own: what is said beside "saved" nobody reads in our window
            return [one for one in told if not one.startswith("LOOK")]
        elif ">" not in what:
            area = self.area(what.strip().removeprefix("area "))
            if whole := next((name for name in values if plain(name) in (*pieces.GONE, *pieces.LIKE)), None):
                if len(values) > 1 or plain(whole) in pieces.GONE and str(values[whole]).lower() not in ("true", "yes", "1"):
                    raise ValueError(f'{{"{whole}": {"true" if plain(whole) in pieces.GONE else chr(34) + "its name" + chr(34)}}} stands alone for an area. Nothing was changed.')
                done = pieces.area_gone(self, area) if plain(whole) in pieces.GONE else pieces.area_like(self, area, values[whole])
                self.saved()
                return done
            same = next((name for name, value in values.items() if plain(name) == "tileset" and str(value).strip().lower() == str(load_gff(self.drv.check.files()[f"{area}.are"])[0].get("Tileset", "")).lower()), None)
            if same and not (values := {name: value for name, value in values.items() if name != same}):  # the window gives back what it has shown
                return [f"{self.shown(area)} has this tileset already"]
            for step in ("tileset", "size", "turn", "mood"):  # these are more than a setting in its window
                if key := next((name for name in values if plain(name) == step), None):
                    told = self.shape(area, [{"do": "size", "what": f"turned {values[key]}"} if step == "turn" else {"do": step, "what": str(values[key])}])[step == "mood":]
                    if not (values := {name: value for name, value in values.items() if name != key}):
                        return told
                    self.notes += told
            _, variables, left = hanging.taken("area", values)
            if variables:
                self.notes += hanging.slips(variables)
                told = self.hang(area, None, {}, variables)
                if not (values := left):
                    return told
                self.notes += told
            self.drv.show_area(area)
            self.window_of("area")
        else:
            area, tag = (part.strip() for part in what.split(">", 1))
            area = self.area(area)
            if ground := tilelook.box(tag):
                if wears:
                    raise ValueError("A tile wears nothing. Nothing was changed.")
                data, told, more = tilelook.changed(self.drv.check.files()[f"{area}.are"], ground, values, self.haks())
                self.while_closed({f"{area}.are": data})
                self.notes += more
                return [f"{self.shown(area)}, {told[0]}"]
            kind, listed, entry = self.one_of(area, tag)
            if why := fixed.refused(entry, creatures.called(entry) or str(entry.get("Tag", "")), {plain(name): value for name, value in values.items()}):
                raise ValueError(why)
            if gone := next((name for name in values if plain(name) in pieces.GONE), None):
                if len(values) > 1 or wears or str(values[gone]).lower() not in ("true", "yes", "1"):
                    raise ValueError(f'{{"{gone}": true}} takes it away, and stands alone. Nothing was changed.')
                done = pieces.taken_away(self, area, kind, listed, entry, creatures.called(entry) or str(entry.get("Tag", "")))
                self.saved()
                return done
            if like := next((name for name in values if plain(name) in pieces.LIKE), None):
                before = dict(self.drv.check.files())
                done, to, n = pieces.another(self, area, kind, listed, entry, creatures.called(entry) or str(entry.get("Tag", "")), values[like])
                rest = {name: value for name, value in values.items() if name != like}
                if rest or wears:
                    try:
                        return done + self.properties(f"{to} > {kind}/{n}", rest, wears)
                    except Exception:  # half a step is none: a setting was refused, and the other one doesn't stay behind
                        self.put_back(before)
                        raise
                self.saved()
                return done
            if (mark := next((name for name in values if plain(name) in fixed.CALLED), None)) and fixed.meant(values[mark]) and (len(values) > 1 or wears):  # it is moved first, and stays there then
                before, n = dict(self.drv.check.files()), pieces.number(self.drv.check.files(), area, listed, entry)
                try:
                    done = self.properties(f"{area} > {kind}/{n}", {name: value for name, value in values.items() if name != mark}, wears)
                    return done + self.properties(f"{area} > {kind}/{n}", {mark: True})
                except Exception:  # half a step is none
                    self.put_back(before)
                    raise
            if found := next(((name, does) for called, does in pieces.ALONE for name in values if plain(name) in called), None):
                alone, does = found
                before = dict(self.drv.check.files())
                done, n = does(self, area, listed, kind, entry, creatures.called(entry) or str(entry.get("Tag", "")), values[alone])
                if rest := {name: value for name, value in values.items() if name != alone}:
                    try:
                        return done + self.properties(f"{area} > {kind}/{n}", rest, wears)
                    except Exception:
                        self.put_back(before)
                        raise
                self.saved()
                return done
            if lies := {name: next((key for key in values if plain(key) in names), None) for name, names in (("corners", pieces.ROUND), ("spawns", pieces.COME)) if any(plain(key) in names for key in values)}:
                before = dict(self.drv.check.files())
                done, n = pieces.drawn_anew(self, area, kind, listed, entry, creatures.called(entry) or str(entry.get("Tag", "")), **{name: values[key] for name, key in lies.items()})
                if rest := {name: value for name, value in values.items() if name not in lies.values()}:
                    try:
                        return done + self.properties(f"{area} > {kind}/{n}", rest, wears)
                    except Exception:
                        self.put_back(before)
                        raise
                self.saved()
                return done
            counted, tag, spot = tag if COUNTED.fullmatch(tag) else "", str(entry.get("Tag", "")), spot_of(entry)
            fields, variables, left = hanging.taken(kind, values)
            self.notes += self.missing(hanging.scripts_in(fields)) + hanging.slips(variables)
            if by_file := self.by_file(fields, variables, area, [listed, counted or tag, spot]):  # then all that hangs on it comes in one piece
                if not (values := left) and not wears:
                    return self.hang(area, [listed, counted or tag, spot], fields, variables)
            exact = {name.strip().lower(): value for name, value in values.items() if kind not in self.unmoved and name.strip().lower() in (*SPOT, "next to", "tilt")}
            values = {name: value for name, value in values.items() if name.strip().lower() not in exact}
            if kind in FLAT and exact.keys() & {"facing", "tilt", *LOOKS}:
                raise ValueError(f"A {kind} has no front and no size of its own{', for it is a piece of ground' if kind != 'sound' else ''}. X and Y move it. Nothing was changed.")
            if (tilt := exact.pop("tilt", None)) is not None:
                exact |= self.leaning(kind, entry, tilt, exact.get("scale", adjusted(entry).get("scale", [1])[0]))
            if (beside_it := exact.pop("next to", None)) and not (there := whereto.handle(beside_it))[0]:  # "30.5, 41.2, 0.8 m up": exactly there, else on the ground
                exact |= dict(zip("xyz", there[1:]))
            elif beside_it:
                exact["x"], exact["y"] = self.ground_without(area, spot).beside(self.meant(area, str(beside_it), *spot), self.room_like(kind, entry))[0]
            climb = None
            if "ClassList" in entry:
                values, climb = self.classes(self.of_parts(values, wears, entry), entry)
            values, spells = self.spelled(values, entry if "ClassList" in entry else None, climb)
            puts, worn = self.outfit(wears, entry, values) if wears else ({}, {})
            if "BaseItem" in entry:
                values = self.item_values(values, entry)
            self.drv.show_area(area)
            path, number = self.find_object(area, counted or f"{tag} at {spot[0]}, {spot[1]}")
            done = []
            if exact:
                there, z = (float(exact.get("x", spot[0])), float(exact.get("y", spot[1]))), float(entry.get("ZPosition", entry.get("Z", 0)))
                over = {"z": round(z - self.on_ground(area, *spot), 2)} if there != spot else {}  # up and down the hills with it
                self.locate(area, kind, path, number, {**over, **exact}, spot)
                spot = there
                done = [f"{name} {value if isinstance(value, str) else format(value, 'g')}" for name, value in exact.items()]
            tag = str(values.get("Tag", tag))
            if values or puts or climb:  # the levels alone are a change, too
                done += self.edit(path, values, save=True, number=number, puts=puts, worn=worn, climb=climb)
                its = self.placed(area, counted or f"{tag} at {spot[0]}, {spot[1]}")
                self.as_wanted(its, puts, self.dyes, climb)
                if self.skins and HIDE not in worn_by(its):
                    self.notes.append(f"The toolset made one hide of the one they had and that of the template, {self.skins[-1]}, and didn't put it on. This does: "
                                      f"set_properties(\"{area} > {tag}\", wears=[\"creature hide: {self.skins[-1]}\"])")
            else:
                self.saved()
            if spells:
                plan = self.plan()
                root, form = load_gff(plan.drv.check.files()[f"{area}.git"])
                done.append(self.cast(self.its_entry(root, [listed, counted or tag, spot]), spells))
                plan.kept(f"{area}.git", root, form)
                done += self.brought(plan)
            return done + (self.hang(area, [listed, counted or tag, spot], fields, variables) if by_file else [])
        return self.fill(values, save=True)

    def by_file(self, fields, variables, area, which):
        """Whether what hangs on a thing is written into its area: the window of the thing has no labels for variables, and on paper there is no window. Nor does it know that a script of ours is there which
        runs the one before it: it would write over that"""
        if variables or fields and not getattr(self.drv, "windows", True):
            return True
        its = self.its_entry(load_gff(self.plan().drv.check.files()[f"{area}.git"])[0], which) if fields else {}
        return any(keeps_in(str(its.get(name) or "").lower(), name) for name in fields)

    @staticmethod
    def its_entry(root, which):
        """The fields of a thing in a .git. which: as hang() takes it"""
        number = COUNTED.fullmatch(which[1])
        return root[which[0]][int(number[2])] if number else min(root[which[0]], key=lambda one: (math.dist(spot_of(one), which[2]), str(one.get("Tag", "")) != which[1]))

    def missing(self, scripts):
        """A line about those that nobody has, for the game says nothing when it runs one of them"""
        files, haks, gone = self.drv.check.files(), self.haks(), []
        for name in scripts:
            if f"{name}.ncs" not in files:
                try:
                    found_file(f"{name}.ncs", haks)
                except ValueError:
                    gone.append(name)
        return [f"LOOK: there is no compiled script called {' or '.join(gone)} in the module, its haks or the game, so nothing happens there. make_script writes it, or look_up(\"what shall happen\") names one of the game."] if gone else []

    def hang(self, area, which, fields, variables):
        """Writes the scripts at the events of a placed thing, and variables, into the saved area. which: [the list it is in, its tag or number, where it stands], None: the area itself -> what is to be told"""
        plan = self.plan()
        root, form = load_gff(plan.drv.check.files()[f"{area}.git"])
        its = self.its_entry(root, which) if which else root
        said = hanging.hang(its, fields, variables)
        plan.kept(f"{area}.git", root, form)
        return said + self.brought(plan)

    def window_of(self, what):
        """Opens the settings of the module, or of the area that is in front"""
        if what == "module" and not self.drv.areas():
            raise ValueError("The module has no area yet, and before its first one the toolset keeps none of its settings. Nothing was changed. new_area first, then this call again.")
        self.do("menu", command=f"{what} properties")

    def while_closed(self, files, gone=()):
        """Files that the toolset holds in its memory as long as it has the module open, such as the journal, go in while it is closed. gone: names of those that go out"""
        self.renewed(lambda: handover.into_module(self.drv.module, files, gone=gone))

    def put_back(self, before):
        """Half a step is none: the module is as it was before it, also on the disk, for each part of a step was saved by itself"""
        now = self.drv.check.files()
        self.while_closed({name: before[name] for name in before if before[name] != now.get(name)}, [name for name in now if name not in before])
        self.saved()

    def together(self, area, names, values, wears=()):
        """The same settings for several things of an area, or how they stand to each other, see lining.py. All of it is done or nothing"""
        if len(names) > lining.MOST:
            raise ValueError(f"{len(names)} things are too many for one call, {lining.MOST} at most. Nothing was changed.")
        root, those = load_gff(self.drv.check.files()[f"{area}.git"])[0], []
        for name in dict.fromkeys(names):
            kind, listed, entry = self.one_of(area, name)
            number = COUNTED.fullmatch(name)
            n = int(number[2]) if number else next((n for n, one in enumerate(root[listed]) if one == entry and (kind, n) not in those), None)
            if n is None or (kind, n) in those:
                raise ValueError(f"{name} in {self.shown(area)} is named twice: each of them once. Nothing was changed.")
            those.append((kind, n))
        found = [root[next(name for name, its in LISTS.items() if its == kind)][n] for kind, n in those]
        each, stay = [{} for _ in those], []
        if how := next((name for name in values if plain(name) in lining.CALLED), None):
            if stays := next((one for (kind, _), one in zip(those, found) if kind == "door"), None):
                raise ValueError(f"{creatures.called(stays) or stays.get('Tag', 'A door')} stays in its doorway: leave doors out. Nothing was changed.")
            title = lambda one: creatures.called(one) or str(one.get("Tag", ""))
            free = [n for n, one in enumerate(found) if not fixed.refused(one, "", {"arrange": True, **{plain(name): value for name, value in values.items()}})]
            stay = [f"{title(one)} is fixed in place and stays as it stands" for n, one in enumerate(found) if n not in free]
            if stay and len(free) < 2:
                raise ValueError(f"{'; '.join(stay)}. It takes two others or more to arrange them. Nothing was changed.")
            ways = lining.arranged(values[how], [spot_of(found[n]) for n in free], [None if those[n][0] in FLAT else lining.facing(those[n][0], found[n]) for n in free])
            for n, own in zip(free, ways):
                each[n] = own
            values = {name: value for name, value in values.items() if name != how}
            if not any(each) and not values and not wears:
                return ["They stand like that already", *stay]
        for one, own in zip(found, each):
            if why := fixed.refused(one, creatures.called(one) or str(one.get("Tag", "")), {plain(name): value for name, value in {**own, **values}.items()}):
                raise ValueError(why)
        before, said = dict(self.drv.check.files()), []
        try:
            for (kind, n), own in sorted(zip(those, each), key=lambda one: -one[0][1]):  # the highest number first: if they go, the others keep theirs
                if own or values or wears:
                    said.append(f"{creatures.called(found[those.index((kind, n))]) or kind}: {', '.join(self.properties(f'{area} > {kind}/{n}', {**own, **values}, wears))}")
        except Exception:
            self.put_back(before)
            raise
        return said[::-1] + stay

    def all_those(self, what):
        """{area: ["placeable/3", ..]} for "Hall > every chest" or "everywhere > all doors", see allof.py. None if what names one thing, or each of several"""
        area, words = allof.asked(what) or ("", "")
        if not words or area.lower() in BOOKS and area.lower() not in self.drv.areas():
            return None
        out, files = {}, self.drv.check.files()
        for one in self.several(area):
            root = load_gff(files[f"{one}.git"])[0]
            things = [(kind, n, entry) for name, kind in LISTS.items() for n, entry in enumerate(root.get(name, []))]
            if any(words.lower() in (str(entry.get("Tag", "")).lower(), *names_of(entry)) for _, _, entry in things):
                return None  # somebody called their shop "Everything for a Copper"
            try:
                out[one] = [f"{kind}/{n}" for kind, n in allof.found(words, things, names_of, spot_of, lambda one=one: self.rooms_in(one), TILE)]
            except ValueError as err:
                raise ValueError(f"{self.shown(one)}: {err}. Nothing was changed.") from err
        if not any(out.values()):
            raise ValueError(f"Nothing there is meant by {words!r}. " + " ".join(f"{self.who_is_there(one)}." for one in [*out][:3]) + " Nothing was changed.")
        return {one: those for one, those in out.items() if those}

    def every_one(self, what, many, values, wears):
        """The same settings for all that are meant, area by area. What is fixed in place stays, and so does what players use if the others become static. All of it is done or nothing"""
        before, said, stay = dict(self.drv.check.files()), [], {}
        still = any(plain(name) == "static" and hanging.is_on(value) for name, value in values.items())
        for area, those in many.items():
            for one in [*those]:
                entry = self.one_of(area, one)[2]
                why = "are fixed in place" if fixed.refused(entry, "", {plain(name): value for name, value in values.items()}) else "are used by players, or do something themselves" if still and allof.in_use(entry) else ""
                if why:
                    those.remove(one)
                    stay.setdefault(why, []).append(creatures.called(entry) or str(entry.get("Tag", "")))
        kept = [f"{len(names)} {why} and stay as they are: {allof.counted(names)}" for why, names in stay.items()]
        if not any(many.values()):
            raise ValueError(f"{'; '.join(kept)}. Nothing was changed.")
        try:
            for area, those in many.items():
                those.sort(key=lambda one: -int(one.partition("/")[2]))  # the highest number first: if they go, the others keep theirs
                size = len(those) if any(plain(name) in lining.CALLED for name in values) else lining.MOST  # a row is one row, or refused for its length
                for n in range(0, len(those), size or 1):
                    said += self.together(area, those[n:n + size], values, wears)
        except Exception:
            self.put_back(before)
            raise
        return allof.in_short(said) + kept

    def in_full(self, what):
        """'AREA > TAG' for the tag or the name of a placed object alone"""
        if ">" in what or what.strip().lower() in BOOKS or (said := what.strip().removeprefix("area ").strip()).lower() == "module" or said.lower() in {name.lower() for area in self.drv.areas() for name in (area, self.shown(area))}:
            return what
        homes = [area for area in self.drv.areas() if any(said.lower() in (str(one.get("Tag", "")).lower(), *names_of(one)) for name in LISTS for one in load_gff(self.drv.check.files()[f"{area}.git"])[0].get(name, []))]
        if len(homes) != 1:
            raise ValueError(f"{len(homes) or 'No'} areas have something called {said!r}" + (f": {', '.join(homes)}. Say which: '{homes[0]} > {said}'." if homes else ", and no area is called so. Areas: "
                             + ", ".join(f"{a} ({self.shown(a)})" for a in self.drv.areas()) + f". {self.who_is_there()}.") + " Nothing was changed.")
        return f"{homes[0]} > {said}"

    def fields_of(self, what):
        """The saved fields of a placed object, {} for the module or an area. Of several those of the first"""
        if many := self.all_those(what):
            area = next(iter(many))
            return self.one_of(area, many[area][0])[2]
        if each := lining.several(what):
            what = f"{each[0]} > {each[1][0]}"
        area, _, tag = self.in_full(what).partition(">")
        return self.one_of(self.area(area.strip()), tag.strip())[2] if tag and area.strip().lower() not in BOOKS and not tilelook.box(tag) else {}

    def placed(self, area, tag):
        """The fields of the object with this tag in the saved area"""
        return self.one_of(area, tag)[2]

    def one_of(self, area, what):
        """(kind, name of its list, fields) of an object in the saved area, by its tag or the name people see. "GUARD at 30, 31.5" is one of several"""
        root = load_gff(self.drv.check.files()[f"{area}.git"])[0]
        if (row := COUNTED.fullmatch(what)) and (name := next((name for name, kind in LISTS.items() if kind == row[1].lower()), "")) and int(row[2]) < len(root.get(name, ())):
            return LISTS[name], name, root[name][int(row[2])]
        said, *spot = re.fullmatch(r"\s*(.+?)(?:\s+at\s+\(?\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)?\s*m?)?\s*", what).groups()
        every = [(kind, name, entry) for name, kind in LISTS.items() for entry in root.get(name, [])]
        found = [one for one in every if str(one[2].get("Tag", "")).lower() == said.lower()] or [one for one in every if said.lower() in names_of(one[2])]
        if not found and (plain := re.sub(r"\W", "", said).lower()):  # its window makes "Chest1" of the tag "Chest - 1", when it is closed
            found = [one for one in every if re.sub(r"\W", "", str(one[2].get("Tag", ""))).lower() == plain]
        if spot[0] and found:
            found = [min(found, key=lambda one: math.dist(spot_of(one[2]), tuple(map(float, spot))))]
        if len(found) != 1:
            raise ValueError(f"{len(found)} objects in {area} have the tag {said!r}. " + (
                f"Say which: {', '.join(f'{said} at {x:.4g}, {y:.4g}' for x, y in (spot_of(one[2]) for one in found[:12]))}" if found else f"{self.who_is_there(area)}. inspect_module '{area}.git' lists all things."))
        return found[0]

    def find_object(self, area, tag):
        """(path, number among equal names) of the object with a tag. The toolset lists names, not tags, so with several of the same name
        their windows are opened until the place or the tag fits."""
        root = load_gff(self.drv.check.files()[f"{area}.git"])[0]
        kind, listed_in, entry = self.one_of(area, tag)
        tag = str(entry.get("Tag", ""))
        called = {tag.lower(), *names_of(entry)}
        path = ["Areas", self.listed(area), {"store": "Merchants"}.get(kind, f"{kind.capitalize()}s")]
        rows = [name for name, _ in self.desk.branch_rows(self.tree(True), path)]
        hits = [(name, rows[:n].count(name) + 1 if rows.count(name) > 1 else None) for n, name in enumerate(rows) if colortext.plain(name).lower() in called]  # the list shows the signs of a colored name
        same = [e for e in root[listed_in] if names_of(e) & names_of(entry)]
        if len(same) == len(hits):  # most likely in the file's order
            hits.insert(0, hits.pop(same.index(entry)))
        seen = []
        for name, number in hits:
            if len(hits) == 1:
                return [*path, name], number
            if kind not in ("trigger", "encounter"):
                self.do("choose", path=[*path, name], then="Adjust Location", number=number)
                self.opened()
                at = [float(next(f["value"] for f in self.desk.fields() if f.get("part") == SPOT[side]).replace(",", ".")) for side in "xy"]
                self.do("button", text="Cancel")
                if math.dist(at, spot_of(entry)) < 0.02:
                    return [*path, name], number
                seen.append(f"{at[0]:.2f}, {at[1]:.2f}")
                continue
            self.do("choose", path=[*path, name], then="Properties", number=number)
            self.opened()
            hits_here = self.desk.field_hits("Tag")
            fields = [f for f in self.desk.fields(hits_here[0]) if f["id"] == hits_here[0]] if hits_here else []
            self.do("button", text="Cancel")
            if fields and str(fields[0].get("value", "")).lower() == tag.lower():
                return [*path, name], number
        raise NotListed(f"{tag} is in the saved module at {', '.join(f'{v:.2f}' for v in spot_of(entry))}, but not found in the toolset's list under {' > '.join(path)}"
                        + (f": those of this name stand at {'; '.join(seen)}" if seen else "") + ". Look.")

    def edit(self, path, values, save=False, number=None, **more):
        self.do("choose", path=path, then="Properties", **({"number": number} if number else {}))
        return self.fill(values, save, **more)

    def opened(self, new_name=False):
        """Wait for the properties window. new_name: it is a copy, so the toolset's warning that a hak has the original means nothing."""
        if not self.desk.until(lambda: self.desk.form()["class"] != "TfrmFrame", 10):  # it may still be opening
            raise RuntimeError("No properties window opened. Look.")
        if new_name and (asked := self.drv.question()) and "Hak Paks attached" in asked[1]:
            self.do("button", text="OK")
            return self.opened()
        self.waiting()

    # ---- settings with a window of their own ------------------------------------------------------
    def expect(self, kind, seconds=10):
        def there():
            return self.desk.form()["class"] == kind or self.waiting()
        if not self.desk.until(there, seconds):
            raise RuntimeError("The window for that didn't open. Look.")

    def portrait(self, wish):
        """Its picture, by its name or number in portraits.2da"""
        _, row = creatures.picture_row(wish, self.haks())
        self.do("tab", tab="Basic")
        self.do("button", text="bPortrait")
        self.expect("TdlgPortrait")
        if row["Plot"] == "1":
            self.do("field", id="rbPlotCharacters", value="True")
        elif row["InanimateType"]:
            self.do("field", id="rbInanimate", value="True")
        else:  # its race and sex may be others than the creature's
            for box in ("xbRace", "xbGender"):
                self.do("field", id=box, value="False")
        self.do("cell", row=row["BaseResRef"])
        self.do("button", text="OK")
        return row["BaseResRef"]

    def voice(self, wish):
        """Its voice, by its name in the toolset ("Human, Male, Guard, Gruff"), its number in soundset.2da, or words that only one has"""
        _, name = creatures.voice_row(wish, self.haks())
        self.do("tab", tab="Advanced")
        self.do("button", text="bEditSoundSet")
        self.expect("TdlgSoundSetSelect")
        self.do("choose", path=[name], number=1)
        self.do("button", text="OK")
        return name

    def folder(self, wish):
        """Where it is in the palette: "NPCs > Dwarves" """
        path = [part.strip() for part in wish.split(">") if part.strip()]
        self.do("tab", tab=IN_FOLDERS.get(self.desk.form()["class"], "Basic"))
        self.do("button", text="bPaletteCategory")
        self.expect("TdlgPaletteChooser")
        try:
            self.do("choose", path=path)
        except ValueError:
            self.do("button", text="Cancel")
            raise
        self.do("button", text="OK")
        return " > ".join(path)

    def template(self, wish):
        """What the toolset itself makes of somebody: Vampire, Lich, Half-Fiend, Half-Dragon, Red ..."""
        color = dragon_of(wish)
        self.do("tab", tab="Advanced")
        self.do("button", text="bChooseTemplates")
        try:
            self.do("choose", path=["Half-Dragon, Silver" if color else wish.strip()])
        except ValueError:
            names = [row[-1] for hwnd, kind, _ in self.desk.lists() if kind == "TListBox" for row, _ in self.desk.list_rows(hwnd)]
            self.do("button", text="bCancelTemplates")
            raise ValueError(f"There is no template {wish!r}. There are: {'; '.join(names)}; and Half-Dragon, {', '.join(DRAGONS)}. Nothing was changed.") from None
        self.do("button", text="bApplySelectedTemplates")
        while self.desk.form()["class"] == "TInputQueryForm":  # it mixed the skin of the template with the one that was there, and asks for a file name
            files = self.files()
            self.skins.append(wardrobe.code_of(f"{wish.split(',')[0]} skin", {n[:-4] for n in files if n.endswith(".uti")}))
            self.do("field", id=self.desk.fields()[0]["id"], value=self.skins[-1])
            self.do("button", text="OK")
        if not color:
            return wish.strip()
        side, breath = DRAGONS[color]
        self.do("field", id="Subrace", value=f"Half-Dragon, {color.title()}")
        if side != "Lawful Good":
            self.do("tab", tab="Classes")
            self.do("field", id="Alignment", value=side)
        if breath != "Frost":
            self.abilities(f"no Cone of Frost, Cone of {breath}")
        return f"Half-Dragon, {color.title()}"

    def in_its_skin(self, code, skin, files):
        """{file name: bytes}: somebody wears the hide that the toolset mixed of the one they had and that of a template. It makes the item, with the name of the old one in it, and then leaves them without any"""
        (fields, kind), (hide, its) = load_gff(files[f"{code}.utc"]), load_gff(files[f"{skin}.uti"])
        hide["TemplateResRef"] = gff.ResRef(skin)
        fields["Equip_ItemList"] = gff.List([*(one for one in fields.get("Equip_ItemList", ()) if one.struct_id != HIDE), gff.Struct(HIDE, EquippedRes=gff.ResRef(skin))])
        return {f"{code}.utc": packed(fields, kind), f"{skin}.uti": packed(hide, its)}

    def abilities(self, wish):
        """What it can do like a spell, so often a day: "Cone of Fire 2, Fireball 1 (level 9), no Fear" """
        found, names = levels.abilities_in(wish, self.haks()), levels.Rules(self.haks()).rows("spells")
        self.do("tab", tab="Special Abilities")
        columns, rows = self.desk.table_rows(self.desk.table(None)[0])
        for spell, uses, level in found:
            name = palette.text_of(int(names[spell]["Name"]))
            same = [cells[columns.index("Uses")] for cells in rows.values() if cells[0].lower() == name.lower()]  # a few names are there twice
            number = next((n for n, now in enumerate(same, 1) if now not in ("", "0")), 1)
            self.do("cell", row=name, column="Uses", value=str(uses), number=number)
            if level and [cells for cells in rows.values() if cells[0].lower() == name.lower()][number - 1][columns.index("Caster Level")]:  # what monsters can do has none: their own levels count
                self.do("cell", row=name, column="Caster Level", value=str(level), number=number)
        return " ".join(wish.split())

    def comment(self, text):
        self.do("tab", tab="Comments")
        self.do("field", id="mComments", value=text)
        return "noted"

    def fill(self, values, save=False, puts=None, worn=None, climb=None, look=False):
        """Fill in the open properties window, tab by tab, and close it with OK. All of it or nothing. Colors are chosen in its chart, puts goes into the inventory,
        climb are the levels of a creature, and its skills and feats go by their names"""
        if other := next((name for name in values if tongues.asked(name)[1] is not None), None):  # "Name in German" may not end up in "Name"
            raise ValueError(f"{other!r}: the window of the Aurora toolset is only asked for the main words. Nothing was changed. The editor for files writes each language: prefer(\"editor\", \"files\"), open the module again, and "
                             "then the same call. prefer(\"editor\", \"aurora\") goes back")
        self.opened()
        seen, done, window, self.skins = {}, [], self.desk.form()["class"], []
        said = {box: name for name in values if BOX.match(box := CALLED.get(window, {}).get(plain(name), name))}  # it is told as it was said
        values = left = {CALLED.get(window, {}).get(plain(name), name): value for name, value in values.items()}
        try:
            dyes, plain_ones = colors.numbers(values, self.haks(), DYED[window]) if window in DYED else ({}, list(values))
            left, self.dyes = {name: values[name] for name in plain_ones}, dyes
            own = {CHOSEN[plain(name)]: name for name in left if plain(name) in CHOSEN and (window == "TdlgCreatureEdit" or CHOSEN[plain(name)] == "folder" and window in IN_FOLDERS)}
            if "template" in own:  # before all others, for it changes what they set
                done.append(f"{own['template']} = {self.template(str(left.pop(own.pop('template'))))}")
                if side := next((name for name in left if plain(name) == "alignment"), ""):  # its classes may ask for another one than the template gives
                    self.do("tab", tab="Classes")
                    self.do("field", id="Alignment", value=str(left[side]))
                    done.append(f"{side} = {left.pop(side)}")
            own = {how: (name, left.pop(name)) for how, name in own.items()}
            if window == "TdlgAreaProperties":
                done += self.sky(left)
            if window == "TdlgCreatureEdit":
                if climb:
                    if race := next((name for name in left if name.strip().lower() == "race"), None):  # some classes ask for one
                        self.do("field", id="Race", value=str(left[race]))
                    self.climb(climb)
                    done.append("classes: " + ", ".join(f"{name} {level}" for name, _, level in climb.levels))
                if skilled := levels.cells([name for name in left if (window, plain(name)) not in ON_TAB], self.haks()):
                    self.cells({name: (*place, left[name]) for name, place in skilled.items()})
                    done += [f"{name} = {left.pop(name)}" for name in skilled]
            _, tabs, front = next(iter(self.desk.tabs()), (0, [None], 0))
            known = {ON_TAB.get((window, plain(name))) for name in left}
            for tab in sorted(tabs, key=lambda t: (t not in known, t != tabs[front] if 0 <= front < len(tabs) else False)):  # sorted keeps the order
                if tab and next(iter(self.desk.tabs()), (0, tabs, -1))[2] != tabs.index(tab):
                    self.do("tab", tab=tab)
                names = {f.get("name") or f.get("label") or f.get("part") for f in self.desk.fields(False) if f["kind"] != "button"}
                seen[tab] = sorted(names - {"", None})
                ON_TAB.update({(window, plain(name)): tab for name in seen[tab]})
                grey = {f.get("id") for f in self.desk.fields(False) if f.get("disabled")}
                for name in sorted((name for name in left if len(self.desk.field_hits(name)) == 1), key=lambda name: self.desk.field_hits(name)[0] in grey):  # those last, for a tick may open them
                    value = left.pop(name)
                    try:
                        self.do("field", id=name, value=str(value))
                    except ValueError as err:
                        raise ValueError(f"{said.get(name, name)} = {value!r}: {str(err).rstrip('.')}. Nothing was changed." + (
                            f" Something else on its tab opens it: {', '.join(sorted(names - {'', None}))}." if "greyed out" in str(err) else "")) from None
                    done.append(f"{said.get(name, name)} = {value}")
                if not left:
                    break
            if left:
                raise ValueError(f"No setting called {', '.join(map(repr, left))}. Nothing was changed. There are: " + "; ".join(
                    f"{tab}: {', '.join(names)}" for tab, names in seen.items() if names) + (
                        f"; light and weather: Light Scheme, Mood, {', '.join(moods.LABELS)}" if window == "TdlgAreaProperties" else "") + (f"; colors: {', '.join(DYED[window])}" if window in DYED else ""))
            done += [f"{name} = {getattr(self, how)(str(value))}" for how, (name, value) in own.items()]
            if dyes:
                self.dye(dyes)
                done += [text for text in colors.told(dyes, self.haks())]
            if puts:
                self.dress(puts, worn or {})
                done += [f"{slot}: {row['path'][-1] if row else 'nothing'}" for slot, row in puts.items()]
            self.waiting()  # or the OK would answer a message that nobody read
            if look:
                self.desk.panic.sleep(0.3)
                self.seen = self.desk.figure()
        except (ValueError, RuntimeError):
            for _ in range(4):  # a smaller window may be in front of it
                front = self.desk.form()["class"]
                if self.drv.question():
                    break
                self.do("button", text="Cancel")
                if front == window:
                    break
            raise
        self.do("button", text="OK")
        self.waiting()
        if save:
            self.saved()
        return done

    # ---- areas -----------------------------------------------------------------
    def add_haks(self, haks, on_top=False):
        """Add installed haks to the module, below the ones it has or above them. -> the haks that were new"""
        there = [h.lower() for h in self.haks()]
        new = [h for h in dict.fromkeys(h.lower().removesuffix(".hak") for h in haks) if h not in there]
        missing = [h for h in new if not (content.destination("x.hak") / f"{h}.hak").is_file()]
        if missing:
            raise ValueError(f"Not in the game's hak folder: {', '.join(missing)}. Copy them there with install_custom_content first.")
        if not new:
            return []
        wanted, backups = new + there if on_top else there + new, self.drv.log_file.parent / "backups"

        def closed():
            for hak in wanted:
                guests.leave(hak, backups=backups)
            content.use_haks(self.drv.module, wanted)
            if mine := self.lodging(wanted):
                handover.into_module(self.drv.module, footprint.marked(mine))
        try:
            if self.drv.areas():
                for hak in new:  # the toolset has it open from then on
                    guests.leave(hak, backups=backups)
                self.haks_by_window(new, there, on_top)
            else:  # that window keeps nothing then
                self.renewed(closed)
            if (now := [h.lower() for h in self.haks()]) != wanted:
                raise RuntimeError(f"The saved module uses {now}, not {wanted}")
        except Exception:
            for hak in new:
                guests.back(hak, backups)
            raise
        return new

    def haks_are(self, words):
        """The module has these haks from now on, the highest first, and no others -> [what was done]"""
        there = [hak.lower() for hak in self.haks()]
        haks, backups = haklist.wanted(words, self.drv.check.files(), there), self.drv.log_file.parent / "backups"
        if haks == there:
            if hasattr(self.drv, "palettes") and (its := self.drv.in_haks()):  # one of the files may be a newer one by now, and the module's own lists have the names of the old one
                self.drv.palettes({*its})
                return ["its haks are as they were, and what lies in them now is listed"]
            return ["its haks are as they were"]
        if not hasattr(self.drv, "anew") and not hasattr(self.drv, "came_in"):  # on paper: what is only shown so far stands in the haks of now
            raise ValueError("Other haks are a step of their own: make_it first what is shown, or drop it. Then this. Nothing was changed.")
        new = [hak for hak in haks if hak not in there]
        mine = {*self.drv.in_haks()} if (files_only := hasattr(self.drv, "palettes")) else set()

        def closed():
            for hak in new:
                guests.leave(hak, backups=backups)
            content.use_haks(self.drv.module, haks)
            if lodgers := self.lodging(haks):
                handover.into_module(self.drv.module, footprint.marked(lodgers))
        try:
            self.renewed(closed)
            if files_only:  # what came is listed, what went is not, and what another hak has under the same name is called as it is there
                self.drv.palettes({*mine, *self.drv.in_haks()})
            if (now := [hak.lower() for hak in self.haks()]) != haks:
                raise RuntimeError(f"The saved module uses {now}, not {haks}")
        except Exception:
            for hak in new:
                guests.back(hak, backups)
            raise
        return [f"haks {', '.join(haks) or 'none'}"]

    def lodging(self, haks=None):
        """{file: bytes} of the blueprints that wait in the module's haks until they can come into it, see guests.py. haks: it will have these, the highest first"""
        there, out = self.drv.check.files(), {}
        for hak in reversed(self.haks() if haks is None else haks):
            out |= guests.due(hak, there)
        return out

    def settled(self):
        """Whoever waited in one of its haks and is in the module by now leaves that hak"""
        there = self.drv.check.files()
        for hak in self.haks():
            due = guests.due(hak, there)
            guests.arrived(hak, [file for file in there if file not in due], self.drv.module.stem.removesuffix("_agent"))
        guests.let_go(self.drv.log_file.parent / "backups")

    def haks_by_window(self, new, there, on_top):
        self.do("menu", command="module properties")
        try:
            self.do("tab", tab="Custom Content")
            for hak in new:
                self.do("field", id="cbHakFile", value=hak)
                self.do("button", text="Add")
            for hak in reversed(new) if there and not on_top else ():  # the toolset puts them on top, where they would win over the ones before
                self.do("choose", path=[hak])
                for _ in there:
                    self.do("button", text="Move Down")
        except Exception:
            self.do("button", text="Cancel")
            raise
        self.do("button", text="OK")
        if (asked := self.drv.question()) and "change the list of Hak" in asked[1]:  # it builds the whole module again
            self.do("button", text="Yes")
            self.desk.settle(900)
            self.drv.rest(0.5)
            if "Build" in self.desk.form()["title"]:
                self.do("button", text="Done")
        self.waiting()
        self.saved()

    def show_blueprints(self, folder):
        """The palettes show the blueprints in haks, but only since the module was last built. Importing one makes the toolset read all of them
        anew, in seconds. The module gets no copy of it. Those that only wait in a hak come into it with that. Without an area there is no palette yet, and brought() comes back to this. -> the names that
        were missing"""
        self.settled()
        if not self.drv.areas():
            return []
        listed_now = {r["resref"].lower() for kind in FILES for r in self.blueprints(kind) if r["tab"] == "Custom"}
        missing, kinds = {}, {f".{ending}" for ending in ENDINGS.values()}
        for hak in self.haks():
            path = hakbox.hak_path(hak)
            if path.is_file() and hakbox.ours(path):
                missing |= {n: path for n in hakbox.files_of(path) if n[-4:] in kinds and n[:-4] not in listed_now}
        waits = self.lodging()
        if not (missing or waits):
            return []
        name = min(missing, default="")
        self.imported(waits or {name: hakbox.contents(missing[name])[name]}, folder, replace=bool(waits))
        self.settled()
        there = {r["resref"].lower() for kind in FILES for r in self.blueprints(kind)}
        if lost := [n for n in {**missing, **waits} if n[:-4] not in there]:
            raise RuntimeError(f"The palette doesn't show {', '.join(lost)}")
        return sorted({**missing, **waits})

    def imported(self, files, folder, replace=True, first=None, ours=True):
        """Brings blueprints or a whole area into the module through the toolset's own import, in place of those with the same name, or leaving those as they are.
        It reads all blueprints of the haks anew then, too. first: what is to be done before it is saved. ours: False for what others made, which gets no line of ours.
        A module without an area can't be saved by the toolset: there the files go into the closed module"""
        files = footprint.marked(files) if replace and ours else files
        if self.drv.areas() or any(name.endswith(".are") for name in files):
            return self.by_import(files, folder, replace, first, ours)
        new = {name: data for name, data in files.items() if replace or not ours and name not in self.drv.check.files()}  # of our own somebody only wants the palettes read anew then
        if new:
            self.renewed(lambda: handover.into_module(self.drv.module, new))

    def by_import(self, files, folder, replace, first, ours):
        folder.mkdir(parents=True, exist_ok=True)
        file = folder / "blueprints.erf"
        progress.say(f"{len(files)} files go into the module at once" if len(files) > 1 else f"{next(iter(files), 'A file')} goes into the module")
        with file.open("wb") as handle, erf.Writer(handle, FileMagic(b"ERF ")) as out:
            for name, data in files.items():
                out.add_file_data(name, data)
        self.do("menu", command="fileimport")
        self.desk.until(self.desk.file_window, 30)
        self.drv.act("file", {"name": file.name, "folder": str(folder), "replace": False})
        self.through_import(replace)
        self.desk.settle(60)
        self.waiting()
        try:
            file.unlink(missing_ok=True)
        except PermissionError:
            pass  # the toolset still holds it; the next time it is written anew
        if first:
            self.drv.check.ahead = dict(files)
            first()
        self.drv.check.took = dict(files) if replace else {}
        self.saved()
        if replace:
            there, wanted = self.drv.check.files(), {n: {} if n.endswith(NO_FIELDS) else load_gff(data)[0] for n, data in files.items()}
            if lost := [n for n, fields in wanted.items() if n not in there or fields and load_gff(there[n])[0].get("PropertiesList") != fields.get("PropertiesList")]:
                raise RuntimeError(f"Not in the saved module as wanted: {', '.join(lost)}. Look.")

    def through_import(self, replace):
        """Answers the pages of an import: which of those that are there already to replace, if some are, and then the remarks of whoever packed the file. That page always comes, and is the last one. Before
        it there are moments in which the main window is alone and takes input, as if all was done. Who goes on then saves a module without them, and the page stands in the way of what comes next"""
        def page():
            self.stumbled()
            return self.desk.form()["title"] == "Import Resources" and [str(f.get("name", "")).strip(" .<") for f in self.desk.fields()]
        before = []
        while "Back" not in before:
            if not (names := self.desk.until(lambda: (now := page()) and now != before and now, 30)):  # the page before this one can still be there for a moment
                self.waiting()
                raise RuntimeError(f"Nothing came in: the toolset doesn't show its window for it, {self.desk.form()['title']!r} is in front. Look.")
            if replace and "Select All" in names:
                self.do("button", text="Select All")
            self.do("button", text="OK")
            before = names
        self.desk.until(lambda: not self.drv.nothing_to_save(0.05), 30)  # as soon as they are in, the module counts as changed

    def new_area(self, name, tileset, width, height):
        """-> its file name. What it is stands in self.made_as"""
        if not (2 <= width <= 32 and 2 <= height <= 32):
            raise ValueError("Width and height are 2 to 32 tiles of 10 m")
        before = set(self.drv.areas())
        self.do("menu", command="area wizard")
        self.do("field", id="eName", value=name)
        names = [row[-1] for hwnd, kind, _ in self.desk.lists() if kind == "TListBox" for row, _ in self.desk.list_rows(hwnd)]
        hit = best([[n] for n in names], [tileset])
        if not hit and re.fullmatch(r"\w{3,16}", tileset):  # its file name, such as ttr01
            try:
                known = set_name(found_file(f"{tileset.lower()}.set", self.haks())[0])
                hit = best([[n] for n in names], [known]) if known else []
            except ValueError:
                pass  # there is no such file: the list below helps
        if len(hit) != 1:
            self.do("button", text="Cancel")
            raise ValueError(f"No single tileset {tileset!r}. Nothing was made. Tilesets: {', '.join(names)}")
        self.do("choose", path=hit[0])
        self.do("button", text="Next")
        self.do("field", id="Width", value=str(width))
        self.do("field", id="Height", value=str(height))
        self.do("button", text="Next")
        self.do("button", text="Finish")
        self.desk.until(lambda: self.desk.form()["class"] == "TfrmFrame" and not self.desk.in_progress(), 20)
        self.drv.rest(1)
        self.waiting()
        self.saved()
        new = sorted(set(self.drv.areas()) - before)
        if not new:
            raise RuntimeError("The wizard finished, but the saved module has no new area. Look.")
        size = [self.drv.check.fields(f"{new[0]}.are", side) for side in ("Width", "Height")]
        self.made_as = f"{new[0]} ({name}), {hit[0][0]}, {size[0]} x {size[1]} tiles"
        return new[0]

    # ---- insides --------------------------------------------------------------------
    def doorway(self, where):
        """What a door belongs to, from 'AREA > BUILDING' or 'AREA > tag of a door' -> (area, what it is called, its doorway with the tag of the door in it)"""
        if ">" not in where:
            raise ValueError("Say it as 'AREA > BUILDING', such as 'millbrook > Cave at 3, 4', or 'AREA > tag of the door'. Nothing was made.")
        area, said = (part.strip() for part in where.split(">", 1))
        area, (called, at) = self.area(area), name_and_spot(said)
        called, whichever = re.subn(r"^any\s+(?=\w)", "", called, flags=re.I)  # "any house": a wish for a smithy doesn't say which of the houses it is
        tileset, doors, files = self.tileset(area), self.drv.check.fields(f"{area}.git", "Door List"), self.drv.check.files()
        slots = doors_near(door_slots(files[f"{area}.are"], tileset), doors)
        standing = [[next((e["path"][-1] for e in tileset.entries if e["group"] == b["group"]), b["name"]), b] for b in self.standing(area)]
        if hits := [d for d in doors if called.lower() in (str(d.get("Tag", "")).lower(), *names_of(d))]:
            if len(hits) > 1 and not at:
                raise ValueError(f"{len(hits)} doors in {area} are called {called!r}: " + "; ".join(f"{called} at {d['X']:g}, {d['Y']:g}" for d in hits) + ". Say which. Nothing was made.")
            door = min(hits, key=lambda d: math.dist((d["X"], d["Y"]), at) if at else 0)
            near = [slot for slot in slots if math.dist((slot["x"], slot["y"]), (door["X"], door["Y"])) < 1.5]
            of = next(((name, slot) for slot in near for name, b in standing if tuple(slot["tile"]) in {tuple(t) for t in b["covers"]}), None)
            alone = {"x": door["X"], "y": door["Y"], "z": door["Z"], "facing": round(math.degrees(door["Bearing"])) % 360, "tile": [int(door["X"] // TILE), int(door["Y"] // TILE)], "door": str(door["Tag"])}  # it stands in no doorway
            return area, *(of or (called, near[0] if near else alone))
        size, linked = self.land(area).size, {way["tag"]: way["to_area"] for way in gameplay.transitions(files)[0] if way["from_area"] == area and way["to_area"]}
        own = []
        for name, b in self.called_so(area, called, standing):
            cover = {tuple(t) for t in b["covers"]}
            if those := [s for s in slots if tuple(s["tile"]) in cover]:  # one with a door first
                own.append((name, b["tile"], min(those, key=lambda s: (not s["door"], s["door"] in linked)), next((linked[s["door"]] for s in those if s["door"] in linked), None)))
        if not own:
            raise ValueError(f"{area} has no building or door {called!r} with a doorway. There are: {', '.join(sorted({n for n, _ in standing})) or 'no buildings'}"
                             + (f"; doors {', '.join(sorted({str(d['Tag']) for d in doors}))}" if doors else "") + ". Nothing was made.")
        if at:  # in tiles, as place says it, or in meters
            at = at if at[0] < size[0] and at[1] < size[1] else [v // TILE for v in at]
            own = [min(own, key=lambda one: math.dist(one[1], at))]
        elif len(own) > 1:
            free = [one for one in own if not one[3]]
            if whichever and len(free) > 1:
                self.notes.append(f"Of the houses that are free it is {free[0][0]} at {free[0][1][0]}, {free[0][1][1]}")
                free = free[:1]
            if len(free) != 1:
                raise ValueError(f"{area} has several{'' if free else ', and each leads somewhere already'}: " + "; ".join(f"{name} at {tile[0]}, {tile[1]}" + (f" to {to}" if to else "") for name, tile, _, to in own)
                                 + (". Say which, as here." if free else ". Place another one first.") + " Nothing was made.")
            own = free
        return area, own[0][0], own[0][2]

    def look_at(self, area, said):
        """From where a player sees 'BUILDING', 'BUILDING at x, y', a door or anything else of the area well: as Walk.look_out says it"""
        called, at = name_and_spot(said)
        if at and at[0] < self.land(area).size[0] and at[1] < self.land(area).size[1]:  # a tile, as place says it
            at = [(v + 0.5) * TILE for v in at]
        boxes = self.all_in(area)
        found = self.called_so(area, called, [[name, thing] for name, thing in boxes])
        things = list(dict.fromkeys(thing for _, thing in [row for row in found if row[1][:3] == (0, 0, 0)] or found))  # a building before its door
        if not things:
            raise ValueError(f"Nothing in {area} is called {called!r}. There are: {', '.join(sorted({name for name, _ in boxes if name})) or 'only the ground'}")
        if len(things) > 1 and not at:
            raise ValueError(f"{area} has several: {'; '.join('%s at %d, %d' % (called, *middle_of(thing)) for thing in things)}. Say which")
        thing = min(things, key=lambda one: math.dist(middle_of(one), at) if at else 0)
        x, y, (left, low, right, high) = *middle_of(thing), thing[3]
        files, tileset = self.drv.check.files(), self.tileset(area)
        slots = doors_near(door_slots(files[f"{area}.are"], tileset), self.drv.check.fields(f"{area}.git", "Door List"))
        built = thing[:3] == (0, 0, 0)  # else a door or something that stands there
        its = [slot for slot in slots if (left - 1 <= slot["x"] <= right + 1 and low - 1 <= slot["y"] <= high + 1 if built else math.dist((slot["x"], slot["y"]), thing[:2]) < 0.5)]
        ground = walk.Walk(files[f"{area}.are"], tileset, self.haks())
        if door := min(its, key=lambda slot: (not slot["door"], math.dist((slot["x"], slot["y"]), (x, y))), default=None):
            return ground.look_at(door["x"], door["y"], door["facing"])
        return ground.look_at(x, y, room=max(right - left, high - low) / 2)

    def begin(self, *what, **more):
        """A new area, with rooms and mood from words, or what lies behind a door: name, tileset, width, height, rooms, mood, inside_of. All of it is planned here first, with
        what stands in it, and comes into the module as a whole -> (its file name, [what was done])"""
        plan = self.plan()
        area, said = plan.begin(*what, **more)
        self.made_as, self.shaped = plan.made_as, plan.shaped
        return area, said + self.brought(plan, area)

    def fitted_out(self, area, *what, **more):
        """Furniture into a room that is there already, see Plan.fitted_out"""
        plan, area = self.plan(), self.area(area)
        said = plan.fitted_out(area, *what, **more)
        return said + self.brought(plan, area)

    # ---- what was planned comes into the module -------------------------------------
    def plan(self):
        """A Plan of the module as it is now"""
        from plans import Plan
        if not self.drv.nothing_to_save(0.4):
            self.saved()
        made = Plan(self.drv.check.files(), self.haks(), getattr(self, "set", None))
        made.drv.rooms = self.drv.rooms  # what one of them learns, both know
        return made

    def brought(self, plan, show="", signed=False):
        """Brings what was made and changed in a plan into the open module, and looks whether it is there: new areas and blueprints by the toolset's import, areas that are
        there already through its working folder, and the first area, or what comes before it, with the file of the module. show: the area that is to be seen then, signed: each file has the line of the library that
        made it already, see footprint.py -> [what is to be told]"""
        before, said, locked = self.drv.check.files(), [], []
        for area in [name[:-4] for name, data in plan.drv.check.files().items() if name.endswith(".git") and before.get(name) != data]:
            locked += [line for finish in FINISHES for line in finish(plan, area, before)]
        after = plan.drv.check.files()
        changed = {name: data for name, data in after.items() if not footprint.same(before.get(name), data)}
        with footprint.by_the_last():
            changed = footprint.marked(changed, again=not signed, before=before)
        scripts = {name: changed.pop(name) for name in [*changed] if name.endswith(NO_FIELDS)}  # the import knows only blueprints and areas
        areas = list(dict.fromkeys(name[:-4] for name in changed if name[-4:] in (".are", ".git")))
        book = changed.pop(journal.FILE, None)
        files = {name: data for name, data in changed.items() if name[-4:] not in (".are", ".git", ".gic")}
        after = after | {f"{area}.gic": whole.in_step(before[f"{area}.gic"], before[f"{area}.git"], after[f"{area}.git"]) for area in areas  # or a chest had the note about the bed that was taken away
                         if {f"{area}.git", f"{area}.gic"} <= {*before} and after.get(f"{area}.gic") == before[f"{area}.gic"] and after[f"{area}.git"] != before[f"{area}.git"]}
        find = whole.finder(after, tuple(plan.haks()))
        with footprint.by_the_last():
            those = {area: footprint.marked(whole.area_files(after, area, find), again=not signed, before=before) for area in areas}  # last: what reads a file takes its line out
        new, old = ({area: made for area, made in those.items() if (f"{area}.are" in before) == known} for known in (False, True))
        if not (areas or self.drv.areas()):  # own things before the first area: nobody can begin anywhere yet, and what the palette lacks comes into it with that area
            if files or scripts:
                self.imported({**files, **scripts}, self.drv.log_file.parent / "import")
        elif not self.drv.areas():
            start = plan.entry(areas[0])
            self.renewed(lambda: handover.into_module(self.drv.module, {**files, **scripts, **{name: data for made in new.values() for name, data in made.items()}}, start))
            said.append(f"Players begin in {self.shown(start[0])} at {start[1]:.1f}, {start[2]:.1f}, looking {way_of(*start[4:])}")
            if prints := {name: data for name, data in {**self.lodging(), **before, **files}.items() if name[-3:] in ENDINGS.values()}:  # they are in the file, but the toolset lists only what it imported
                self.any_area()  # itself: without that nobody finds these people in its palette, and they keep their first level
                self.imported(prints, self.drv.log_file.parent / "import", ours=False)
                self.settled()
            elif self.haks():
                self.any_area()
                self.show_blueprints(self.drv.log_file.parent / "import")
        else:
            if scripts:
                self.slipped_in(scripts)
            for made in ({**files, **next(iter(new.values()), {})}, *list(new.values())[1:]):
                if made:
                    self.any_area()
                    self.imported(made, self.drv.log_file.parent / "import")
            if old:
                walled = [area for area in old if self.start_in_wall(area)]
                self.handed({name: data for made in old.values() for name, data in made.items()})
                said += [line for area in walled if not self.ground(area).bare() for line in self.start_moved(plan.entry(area))]
        if book:  # last: its talks are there by then
            self.keep_journal(book)
        if show:
            self.to_front(show)
        now = self.drv.check.files()
        wrong = [f"{name}: {one}" for made in those.values() for name, data in made.items() if not name.endswith(".gic") for one in (whole.differences(data, now[name], 3) if name in now else ["missing"])]
        wrong += [f"{name}: missing" for name, data in scripts.items() if now.get(name) != data]
        if wrong:
            raise NotAsPlanned(f"It is in the module, but {len(wrong)} things are not as planned. Look at them: {'; '.join(wrong[:6])}")
        return said + locked

    def to_front(self, area):
        """Shows an area whose files are in place already: if it takes too long to open, that is told, and nothing that still has to be saved is left behind for it"""
        try:
            self.drv.show_area(area)
        except RuntimeError as err:
            self.notes.append(f"LOOK: {err}")

    def slipped_in(self, files):
        """Puts files that no import knows, such as scripts, into the folder where the toolset has the module unpacked: the next save packs them"""
        if not (folder := handover.folder_of(self.drv.module, self.drv.check.files())):
            raise RuntimeError("The folder where the toolset has the module unpacked wasn't found. Nothing was changed.")
        handover.put(folder, files)

    def handed(self, files):
        """Gives changed areas to the toolset while it runs: {name: bytes} of the .are, .git and .gic files of areas that are there"""
        areas = list(dict.fromkeys(name[:-4] for name in files))
        if self.drv.started in areas:  # it can't be closed any more, see pitfalls.py
            self.renewed()
        front, open_ = self.drv.front_area(), self.desk.area_tabs(self.drv.areas())[0]
        folder = handover.folder_of(self.drv.module, self.drv.check.files())
        if not folder:
            raise RuntimeError("The folder where the toolset has the module unpacked wasn't found. Nothing was changed.")
        for area in areas:
            if area in open_:
                self.do("tab", tab=area, then="Close")
                self.waiting()
        self.drv.view = None
        handover.put(folder, files)
        self.drv.replaced |= {area for area in areas if self.start_in(area)}
        self.to_front(front if front in areas else areas[0])
        self.packs()

    def packs(self):
        """The module gets what lies in the folder of the toolset. With a click on OK in its properties the module counts as changed: it saves nothing else"""
        self.do("menu", command="module properties")
        self.do("button", text="OK")
        self.waiting()
        self.saved()

    def give_back(self):
        """What the toolset has never heard of it leaves out of each area that it saves. Here that comes into the module, with one more save: once after a call of a tool, for it takes three seconds"""
        files = self.drv.check.files()
        if (lost := self.drv.owed or handover.left_out(files, files)) and (folder := handover.folder_of(self.drv.module, files)):
            handover.put(folder, lost)
            self.drv.owed = {}
            self.packs()

    def roomy(self, name, tileset, rooms):
        """How many tiles a side these rooms need, with some air around them"""
        trouble, start = None, self.space_for(tileset, rooms)
        for side in dict.fromkeys((start or 4, *(side for side in (4, 5, 6, 7, 8, 10, 12, 14, 16, 20, 24, 28, 32) if side > start))):
            for more in (side,) if start else ((max(side + 1, round(side * 1.3)), side) if trouble is None or side > 4 else (side,)):
                try:
                    self.tried(name, tileset, min(more, 32), min(more, 32), [{"do": "rooms", "what": rooms}])
                    return min(more, 32)
                except ValueError as err:
                    trouble = err
        raise trouble

    def space_for(self, tileset, words):
        """How many tiles a side rooms need that are called by what they are for, or 0"""
        try:
            return min(32, shelf.planner().side(words, tilebook.load(tileset, self.haks())))
        except ValueError:
            return 0

    def one_piece(self, area, building):
        """A building that is one piece of its tileset, over the whole area, with its furniture and doors"""
        entry = self.building(self.land(area), building)
        return entry, [*self.furnish(area, [{"what": building, "x": 0, "y": 0}]),
                       *self.hang_doors(area, dict.fromkeys(self.land(area).tiles(), roomsense.DOORS.get(self.tileset(area).file.lower(), "nw_door_normal")))]

    def tried(self, name, tileset, width, height, steps):
        """What can't work in a new area is told before it is made"""
        from plans import Plan
        plan = Plan(self.drv.check.files(), self.haks(), getattr(self, "set", None))  # a plan may be tried within a plan
        plan.shape(plan.new_area(name, tileset, width, height), steps, plan_only=True)

    def own_tag(self, area, slot, wanted):
        """(the door in a doorway, the tag it should have): its own if others have the same one, for a link finds its goal by it"""
        door = min(self.drv.check.fields(f"{area}.git", "Door List"), key=lambda d: math.dist((d["X"], d["Y"]), (slot["x"], slot["y"])), default=None)
        if door is None or math.dist((door["X"], door["Y"]), (slot["x"], slot["y"])) > 1.5:
            raise RuntimeError(f"No door hangs at ({slot['x']:g}, {slot['y']:g}) m in {area}. Place one there")
        tag, files = str(door["Tag"]), self.drv.check.files()
        taken = [str(o.get("Tag", "")).lower() for one in self.drv.areas() for rows in ("Door List", "WaypointList", "TriggerList") for o in self.drv.check.fields(f"{one}.git").get(rows, [])]
        if taken.count(tag.lower()) == 1 and tag != self.first_tag(door, "utd"):
            return door, tag
        return door, next(one for n in range(1, 999) if (one := f"{wanted[:29]}{n if n > 1 else ''}").lower() not in taken)

    def renamed(self, area, thing, tag):
        self.drv.show_area(area)
        path, number = self.find_object(area, f"{thing['Tag']} at {thing['X']:g}, {thing['Y']:g}")
        self.edit(path, {"Tag": tag}, number=number)

    # ---- conversations ----------------------------------------------------------
    def conversation(self, name, lines, speaker=""):
        """Writes a whole conversation in one go and gives it to its speaker. lines as in write_conversation, speaker: who says it, by name, tag or blueprint"""
        files, haks = self.drv.check.files(), self.haks()
        lines, said = dialogs.understood(lines)
        said += dict.fromkeys(note for line in dialogs.every(lines) for note in tokens.told(str(line["text"]), haks))
        for line in dialogs.every(lines):
            if line.get("quest_entry") and not line.get("quest"):
                books.entry_of("", line["quest_entry"], files)  # says which quests there are
        book, lines, told = journal.entered(files.get(journal.FILE), lines)
        said += told
        gone = {}
        for line in dialogs.every(lines):
            for key in ("if", "do"):
                script = str(line.get(key) or "").strip().lower()
                if script and f"{script}.ncs" not in files and not (self.compiled_later and f"{script}.nss" in files):
                    try:
                        found_file(f"{script}.ncs", haks)
                    except ValueError:  # small models think of a script "greeting" that nobody wrote
                        gone.setdefault((key, script), []).append(line["text"][:30])
                        line[key] = line[f"{key}_values"] = None
        if gone:  # one sentence for all: eight talks with four such names each filled the head of a small model
            said.append(f"There is no compiled script {', '.join(sorted({repr(script) for _, script in gone}))}, so the line{'s' if sum(map(len, gone.values())) > 1 else ''} {', '.join(repr(text) for texts in gone.values() for text in texts)} "
                        f"stay{'' if sum(map(len, gone.values())) > 1 else 's'} without \"if\" and \"do\". A line needs none. Only if something shall happen there: first make_script, then this conversation with its name")
        asked, name = name, meant.file_name(name)
        kind, code, spot = self.speaks(speaker or asked, sure=bool(speaker))
        grows = code and dialogs.writable(lines) and self.greets_only(name, code, files)  # what make_person let them say becomes the talk, and is no second one that nobody has
        if f"{name}.dlg" in files and not dialogs.differs(lines, dialogs.lines_in(files[f"{name}.dlg"])):
            said.append(f"{name} says exactly that already")
        elif f"{name}.dlg" in files and not grows:
            name = meant.file_name(name, {n[:-4] for n in files if n.endswith(".dlg")})
            said.append(f"There is another {asked!r} already, which stays as it is. This one is called {name}")
        if f"{name}.dlg" in files and grows:
            dialogs.carried(lines, files[f"{name}.dlg"])
        more = {}
        if book:
            self.keep_journal(book)
        if (f"{name}.dlg" not in files or grows) and dialogs.writable(lines):
            more[f"{name}.dlg"] = dialogs.written(lines)
        alike, others = self.of_that_name(kind, code, speaker), {}
        for each in filter(None, [code, *alike]):
            fields, form = load_gff(files[f"{each}.{ENDINGS[kind]}"])
            others[each] = load_gff(files[f"{each}.{ENDINGS[kind]}"])[0]
            fields["Conversation"], out = gff.ResRef(name), io.BytesIO()
            how, notes = popwords.wakes(kind, fields)  # a sign says nothing by itself
            fields |= how
            said += [note for note in notes if note not in said]
            gfftree.write(out, fields, form)
            more[f"{each}.{ENDINGS[kind]}"] = out.getvalue()
        before = others.get(code)
        if f"{name}.dlg" not in files and f"{name}.dlg" not in more:
            self.in_the_editor(name, lines)
            if (saved := self.drv.check.files().get(f"{name}.dlg")) and (sounds := dialogs.sounds_of(lines, saved)):  # its list has only those sounds that it has read already
                more[f"{name}.dlg"] = dialogs.sounding(saved, sounds)
        if more:
            self.any_area()
            self.bring_in(more)
        data = self.drv.check.files().get(f"{name}.dlg")
        if data is None:
            raise RuntimeError(f"{name} is not in the saved module. Look.")
        if wrong := dialogs.differs(lines, dialogs.lines_in(data)):
            return [f"SAVED as {name}, BUT NOT AS WANTED: {'; '.join(wrong[:6])}", *said]
        if before:
            whose = f"all {len(others)} kinds of {creatures.called(before)}" if alike else creatures.called(before) or code
            said = [f"It belongs to {whose} now", *self.renew(others, kind), *said]
        elif spot:
            how, notes = popwords.wakes(kind, self.fields_of(spot))
            self.properties(spot, {"Conversation": name, **{field: str(value) if isinstance(value, str) else bool(value) for field, value in how.items()}})
            said += notes
            said.insert(0, f"It belongs to {spot} now")
        elif speaker:
            said.insert(0, f"NOBODY HAS IT YET: nobody is called {speaker!r}. {self.who_is_there()}. set_properties(\"AREA > NAME\", {{\"Conversation\": {name!r}}}) gives it to one of them")
        else:
            said.insert(0, f"Nobody has it yet. set_properties(\"AREA > NAME\", {{\"Conversation\": {name!r}}}) gives it to somebody")
        if before or spot:
            said += [line for talks in TALKS for line in talks(self, name)]
        return [f"OK: the conversation {name} is saved, with all {sum(1 for _ in dialogs.every(lines))} lines as wanted.", *said]

    def keep_journal(self, data):
        """The journal has no import: it goes into the folder where the toolset has the module unpacked, and the next save packs it. If the toolset wrote its own one over it, the module gets it while it is closed"""
        before = self.drv.check.files()
        if folder := handover.folder_of(self.drv.module, before):
            handover.put(folder, {journal.FILE: data})
            self.do("menu", command="module properties")  # as in handed: with a click on OK there is something to save
            self.do("button", text="OK")
            self.waiting()
            self.saved()
        if self.drv.check.files().get(journal.FILE) != data:
            self.renewed(lambda: handover.into_module(self.drv.module, {journal.FILE: data}))

    def greets_only(self, name, code, files):
        """Whether a conversation is one line without an answer, and belongs to this blueprint alone"""
        if f"{name}.dlg" not in files or len([*dialogs.every(dialogs.lines_in(files[f"{name}.dlg"]))]) != 1:
            return False
        whose = {n[:-4] for n, data in files.items() if n[-4:] in (".utc", ".utp", ".utd") and str(load_gff(data)[0].get("Conversation") or "").lower() == name}
        for data in (data for n, data in files.items() if n.endswith(".git")):
            root = load_gff(data)[0]
            whose |= {str(one.get("TemplateResRef") or "").lower() for part in ("Creature List", "Placeable List", "Door List") for one in root.get(part, ()) if str(one.get("Conversation") or "").lower() == name}
        return whose == {code}

    def speaks(self, who, sure=True):
        """-> (kind, file name of the blueprint, "AREA > TAG at x, y" if it has none in the module) of who is meant. sure: they were named, else it is the name of the conversation, and
        only somebody without one is meant"""
        files, said = self.drv.check.files(), meant.words(who)
        hits = [(kind, code, fields) for kind in ("creature", "placeable", "door") for code, fields in ((n[:-4], load_gff(d)[0]) for n, d in files.items() if n.endswith(f".{ENDINGS[kind]}"))
                if said in (meant.words(code), meant.words(creatures.called(fields)), meant.words(fields.get("Tag", "")))]
        if not sure:
            hits = [one for one in hits if one[0] == "creature" and not str(one[2].get("Conversation") or "")]
        if hits:
            return (*hits[0][:2], "") if len(hits) == 1 or sure else ("", "", "")
        for area in self.drv.areas() if sure else ():
            root = load_gff(files[f"{area}.git"])[0]
            for kind, one in ((LISTS[name], one) for name in ("Creature List", "Placeable List", "Door List") for one in root.get(name, [])):
                if said in (meant.words(one.get("Tag", "")), meant.words(creatures.called(one))):
                    x, y = spot_of(one)
                    return kind, "", f"{area} > {str(one['Tag']) or creatures.called(one)} at {x:g}, {y:g}"
        if sure:  # "King Alaric" is the King, as long as there is only one whose name fits into the other
            words, every = {*said.split()}, {n[:-4]: {*meant.words(creatures.called(load_gff(d)[0])).split()} - {"the"} for n, d in files.items() if n.endswith(".utc")}
            near = [code for code, its in every.items() if its and (its <= words or words <= its)]
            if len(near) == 1:
                return "creature", near[0], ""
            if (one := naming.singular(re.sub(r"^the ", "", said))) != said:  # "the children" are those who are called Child
                return self.speaks(one)
        return "", "", ""

    def of_that_name(self, kind, code, who):
        """"The children" are all of them, also those with another blueprint -> the others of the same name that have no talk yet"""
        if not code or not who or naming.singular(meant.words(who)) == meant.words(who):
            return []
        files, end = self.drv.check.files(), f".{ENDINGS[kind]}"
        name = meant.words(creatures.called(load_gff(files[f"{code}{end}"])[0]))
        if name != naming.singular(re.sub(r"^the ", "", meant.words(who))):
            return []
        return [n[:-4] for n, data in files.items() if n.endswith(end) and n[:-4] != code and meant.words(creatures.called(its := load_gff(data)[0])) == name and not str(its.get("Conversation") or "")]

    def who_is_there(self, area=""):
        """The people of the module, for an answer to a name that nobody has"""
        out = {}
        for where in [area] if area else self.drv.areas():
            for one in load_gff(self.drv.check.files()[f"{where}.git"])[0].get("Creature List", []):
                x, y = spot_of(one)
                out.setdefault(f"{creatures.called(one) or one['Tag']} (tag {one['Tag']})", f"{'' if area else f'{where} '}at {x:.4g}, {y:.4g}")
        return f"There are: {', '.join(f'{name} {spot}' for name, spot in list(out.items())[:14])}" if out else "There is nobody yet: make_person makes people"

    def in_the_editor(self, name, lines):
        """What only the toolset's own editor may know: another gesture. It lists those that there are"""
        self.do("menu", command="conversation editor")
        self.waiting()
        try:
            for line in lines:
                self.add_line(["Root"], None, line)
            self.do("choose", path=["Root"], then="#8")
            self.do("field", id="cbResRef", value=name)
            self.do("button", text="Save")
            self.waiting()
            self.do("button", text="Done")
        except Exception as err:
            raise RuntimeError(f"{err} The conversation editor is still open with what was written so far. Look: finish it there, or close it.") from err
        self.waiting()
        self.saved()

    def talk_tree(self):
        for _ in range(100):  # it may still be opening
            for hwnd, kind, _ in self.desk.lists():
                if kind == "TTreeView" and [row[0] for row in self.desk.branch_rows(hwnd, [])][:1] == ["Root"]:
                    return hwnd
            self.desk.panic.sleep(0.1)
        raise RuntimeError("The conversation editor isn't in front.")

    def add_line(self, path, parent, line):
        """Add a line under a row, and all that follows it. path: the rows on the way as they are shown, parent: the row's handle."""
        tree = self.talk_tree()

        def spot(way, handle):
            rows = [row for _, row in self.desk.follow(tree, way)]
            return {"path": way, **({"number": rows.index(handle) + 1} if len(rows) > 1 else {})}
        before = {handle for _, handle in self.desk.branch_rows(tree, path)} if parent is None else {
            handle for _, handle in self.desk.rows_below(tree, parent)}
        self.do("choose", **spot(path, parent), then="#1")
        if line["text"]:
            self.do("type", text=line["text"])
        self.do("button", text="OK")
        after = self.desk.branch_rows(tree, path) if parent is None else self.desk.rows_below(tree, parent)
        new = [row for row in after if row[1] not in before]
        if len(new) != 1:
            raise RuntimeError(f"The line {line['text'][:60]!r} was not added.")
        way, handle = [*path, new[0][0]], new[0][1]
        settings = [(tab, box, line.get(key), line.get(values)) for tab, box, key, values in (
            ("Text Appears When", "cbCondition", "if", "if_values"), ("Actions Taken", "cbActionScript", "do", "do_values"),
            ("Other Actions", "cbAnimation", "animation", None), ("Other Actions", "cbQuest", "quest", None),
            ("Other Actions", "cbQuestEntry", "quest_entry", None)) if line.get(key)]
        if settings:
            self.do("choose", **spot(way, handle))
        for tab, box, value, values in settings:
            tabs = next(t for _, t, _ in self.desk.tabs() if any("Actions" in name for name in t))
            self.do("tab", tab=next(name for name in tabs if name.lower().startswith(tab.lower())))
            self.do("field", id=box, value=str(value))
            if values:
                self.do("parameters", values={str(k): str(v) for k, v in values.items()})
        for reply in line["replies"]:
            self.add_line(way, handle, reply)

    # ---- links -------------------------------------------------------------------
    def link(self, area, tag, to_area, to_tag, door=None):
        """door: the one here as it is saved, if a door hangs at both ends for certain. It gets its tag in the same window"""
        area, to_area = self.area(area), self.area(to_area)
        ways = [one for here, mine in ((area, tag), (to_area, to_tag)) for rows in ("Door List", "TriggerList") for one in self.drv.check.fields(f"{here}.git").get(rows, ()) if str(one.get("Tag")) == mine]
        if not door and (any(outlines.side_of(mine) is not None for mine in (tag, to_tag)) and len(ways) < 2 or any("Geometry" in one and int(one.get("Type", 0)) != 1 for one in ways)):
            plan = self.plan()  # a side of an area where there is nothing yet, or a trigger that is no way so far, and has no window for it
            plan.link(area, tag, to_area, to_tag)
            self.notes += plan.notes + self.brought(plan, area)
            return
        kind, other = ("door", "door") if door else (self.passage(area, tag), self.passage(to_area, to_tag))
        ways = {(way["from_area"], way["tag"], way["to_area"], way["to_tag"].removeprefix("WP_")) for way in gameplay.transitions(self.drv.check.files())[0]}
        if {(area, tag, to_area, to_tag), (to_area, to_tag, area, tag)} <= ways:
            return  # it is done already
        self.drv.show_area(area)
        path, number = self.find_object(area, f"{door['Tag']} at {door['X']:g}, {door['Y']:g}" if door else tag)
        self.do("choose", path=path, then="Properties", **({"number": number} if number else {}))
        if door and str(door["Tag"]) != tag:
            self.do("field", id="Tag", value=tag)
        self.do("tab", tab="Area Transition")
        self.do("button", text="Setup Area Transition")
        self.do("field", id="Target Area", value=self.shown(to_area))
        self.do("field", id="rbTargetTrigger" if other == "trigger" else "rbTargetDoor", value="true")
        self.do("field", id="rbBothWays", value="true")
        self.do("choose", path=[to_tag])
        self.do("button", text="OK")
        self.waiting()
        self.do("button", text="OK")
        self.waiting()
        self.saved()
        moved = [self.move_out(a, t) for a, t, k in ((area, tag, kind), (to_area, to_tag, other)) if k == "trigger"]
        if any(moved):
            self.saved()

    def first_tag(self, thing, ending):
        """The tag its blueprint gives. None if the blueprint can't be found."""
        name = f"{str(thing.get('TemplateResRef', '')).lower()}.{ending}"
        files = self.drv.check.files()
        try:
            data = files.get(name) or found_file(name, self.haks())[0]
        except ValueError:
            return None
        return str(load_gff(data)[0].get("Tag", ""))

    def passage(self, area, tag):
        for kind, rows in (("door", "Door List"), ("trigger", "TriggerList")):
            found = [o for o in self.drv.check.fields(f"{area}.git", rows) if str(o["Tag"]) == tag]
            if len(found) > 1:
                raise ValueError(f"{len(found)} {kind}s in {area} have the tag {tag}. Give each its own first.")
            if found:
                if tag == self.first_tag(found[0], "utd" if kind == "door" else "utt"):
                    raise ValueError(f"{area} > {tag} still has the tag that every {kind} of its kind gets. Nothing was linked. Give it one of its own "
                                     f"first: set_properties {area + ' > ' + tag!r} with a new Tag.")
                return kind
        tags = [str(one["Tag"]) for rows in ("Door List", "TriggerList") for one in self.drv.check.fields(f"{area}.git", rows)]
        raise ValueError(f"{area} has no door or trigger with the tag {tag} in the saved module. " + (f"There are: {', '.join(tags[:12])}" if tags else "It has none at all") + ". Nothing was linked. new_area(inside_of=...) builds a "
                         "new area behind a door and links both by itself")

    def move_out(self, area, tag):
        """The toolset puts the arrival waypoint into the trigger, which would send players straight back."""
        way = next((w for w in self.drv.check.fields(f"{area}.git", "WaypointList") if str(w["Tag"]) == f"WP_{tag}"), None)
        zone = next(t for t in self.drv.check.fields(f"{area}.git", "TriggerList") if str(t["Tag"]) == tag)
        if not way:
            return False
        xs = [zone["XPosition"] + p["PointX"] for p in zone["Geometry"]]
        ys = [zone["YPosition"] + p["PointY"] for p in zone["Geometry"]]
        spot = beside((min(xs), min(ys), max(xs), max(ys)), (way["XPosition"], way["YPosition"]),
                      [TILE * self.drv.check.fields(f"{area}.are", side) for side in ("Width", "Height")])
        if not spot:
            return False
        self.drv.show_area(area)
        self.do("choose", path=["Areas", self.listed(area), "Waypoints", f"WP_{tag}"], then="Adjust Location")
        self.do("field", id="ePositionX", value=f"{spot[0]:.2f}")
        self.do("field", id="ePositionY", value=f"{spot[1]:.2f}")
        self.do("button", text="OK")
        return True


def carried(one):
    """{slot: blueprint} of what somebody wears"""
    return {item.struct_id: str(item.get("EquippedRes") or item.get("TemplateResRef") or "").lower() for item in one.get("Equip_ItemList", [])}


def price_of_one(item):
    return int(item.get("Cost", 0)) / max(1, int(item.get("StackSize", 1)))


def copies_in(root):
    """[(kind, its fields)] of all copies of blueprints in a saved area, with what people carry and what chests and shops hold"""
    out = []

    def add(kind, entry):
        out.append((kind, entry))
        for holder in (entry, *entry.get("StoreList", [])):
            for key in ("Equip_ItemList", "ItemList"):
                for item in holder.get(key, []):
                    if "BaseItem" in item:
                        add("item", item)
    for name, kind in LISTS.items():
        for entry in root.get(name, []):
            add({"store": "merchant"}.get(kind, kind), entry)
    return out


def followed(files, before):
    """The placed copies of things and monsters whose blueprint was made anew, field by field: what is still as in the old one becomes as in the new one, and what is different stays, for somebody changed
    it there. files: those of a module, with the new blueprints. before: {file: bytes} of the old ones -> ({an area's .git: bytes}, [what to say])"""
    news = {}
    for name, data in before.items():
        if name[-4:] in (".utp", ".utc"):
            old, new = load_gff(data)[0], load_gff(files[name])[0]
            if its := {field: value for field, value in new.items() if field not in NOT_COPIED and field != "Equip_ItemList" and value != old.get(field)}:
                news[name] = old, its
    out, many, stays = {}, collections.Counter(), []
    for name, data in files.items() if news else ():
        if not name.endswith(".git") or not any(code[:-4].encode() in data.lower() for code in news):  # most areas of a large module have none of them
            continue
        (root, form), touched = load_gff(data), False
        for key, ending in (("Placeable List", ".utp"), ("Creature List", ".utc")):
            for entry in root.get(key, ()):
                if (code := f"{str(entry.get('TemplateResRef', '')).lower()}{ending}") not in news:
                    continue
                (old, its), kept = news[code], []
                if entry.get("ItemList") and its.get("HasInventory") == 0:  # nobody would get at it any more
                    its, kept = {field: value for field, value in its.items() if field not in OPENS}, ["HasInventory"]
                goes = {field: value for field, value in its.items() if entry.get(field, old.get(field)) == old.get(field) and not (field == "Static" and entry.get("VisTransformList"))}
                kept += [field for field, value in its.items() if field not in goes and value != entry.get(field) and field not in ("Tag", "Static")]
                entry.update(goes)
                touched |= bool(goes)
                many[code] += bool(goes)
                stays += [(str(entry.get("Tag", "")) or code[:-4], name[:-4], kept)] if kept else []
        if touched:
            out[name] = packed(root, form)
    return out, [*(f"{n} placed {'copy' if n == 1 else 'copies'} of {code[:-4]} changed, too" for code, n in many.items() if n),
                 *(f"But {tag} in {area} keeps {', '.join(dict.fromkeys(SAID.get(field, field) for field in kept))}: set_properties changes that" for tag, area, kept in stays)]


def way_of(east, north):
    """A direction in words"""
    return ("north", "northwest", "west", "southwest", "south", "southeast", "east", "northeast")[round(math.degrees(math.atan2(-east, north)) / 45) % 8]


def middle_of(thing):
    """(x, y) of a thing: (x, y, turn, its ground)"""
    x, y, turn, (left, low, right, high) = thing
    a, b = (left + right) / 2, (low + high) / 2
    return x + a * math.cos(turn) - b * math.sin(turn), y + a * math.sin(turn) + b * math.cos(turn)


def into_doorway(slot):
    """Three spots to click for the door of a doorway: a step before it, for in some of them the toolset finds no ground and places nothing, in it, and behind it.
    All clearly on the side of the tile it belongs to, for in the middle of a wide gate two tiles meet"""
    way = math.radians(slot["facing"] - 90)
    x, y = (at + max(-0.4, min(0.4, (tile + 0.5) * TILE - at)) for at, tile in zip((slot["x"], slot["y"]), slot["tile"]))
    return [(x + step * math.cos(way), y + step * math.sin(way), slot["z"]) for step in (0.7, 0, -0.7)]


def name_and_spot(said):
    """'Cave at 3, 4' -> ('Cave', [3, 4]), and 'Cave' -> ('Cave', [])"""
    called, *at = re.fullmatch(r"(.+?)(?:\s+at\s+(?:tile\s+)?\(?\s*([\d.]+)\s*,\s*([\d.]+)\s*\)?(?:\s*m)?)?", said.strip()).groups()
    return called, [float(v) for v in at if v]


def spot_of(entry):
    """(x, y) of an object in the saved file"""
    return float(entry.get("XPosition", entry.get("X", 0))), float(entry.get("YPosition", entry.get("Y", 0)))


def full_names(entry):
    """What an object in the saved file may be called in the toolset's list, as somebody wrote it, its whole name first"""
    parts = []
    for field in ("FirstName", "LastName", "LocName", "LocalizedName"):
        value = entry.get(field)
        own = colortext.title(value) if hasattr(value, "entries") else ""
        parts.append(str(own or palette.text_of(int(getattr(value, "strref", -1)))).strip())
    first, last, *others = parts
    return [name for name in dict.fromkeys((f"{first} {last}".strip(), first, *others)) if name]


def names_of(entry):
    """The same in small letters, to compare"""
    return {name.lower() for name in full_names(entry)}


def made_as(files, entry):
    """What somebody is by the words that they were made from, in small letters and the newest first: "Berta: a stout baker with a broom" is a stout baker, and the name Berta doesn't say so. What was
    said of them later, "| with gray hair", takes nothing away. What a builder wrote about them in the toolset is none of these words. files: of the module"""
    file = f"{str(entry.get('TemplateResRef', '')).lower()}.utc"
    said = footprint.own_words(load_gff(files[file])[0].get("Comment", "")) if file in files else ""
    words = [one for part in reversed(re.sub(r"^make_\w+:\s*", "", said).split(" | ")) for one in whereto.called_by(part)] if said.startswith("make_") else []
    return [one for one in dict.fromkeys(re.sub(rf"^(?:(?:{whereto.COUNTS}|an?|the|one|now|is|are)\s+)+", "", one.lower()).strip() for one in words) if one]


def set_name(data):
    """What a tileset file calls itself in plain words."""
    own, number = (re.search(rb"(?im)^[ \t]*" + key + rb"[ \t]*=[ \t]*(\S.*?)[ \t]*\r?$", data) for key in (b"UnlocalizedName", b"DisplayName"))
    return (palette.text_of(int(number[1])) if number and number[1].isdigit() else "") or (own[1].decode("latin1") if own else "")


@functools.cache
def look_of(model, haks):
    """(size of a tile's model, faces of its floor): the plain ones have the least of both."""
    try:
        size, floor = len(found_file(f"{model}.mdl", haks)[0]), found_file(f"{model}.wok", haks)[0].decode("latin1")
    except ValueError:
        return 10 ** 9, 10 ** 9
    faces = re.search(r"faces\s+(\d+)", floor)
    return size, int(faces[1]) if faces else 10 ** 6


def same_look(tileset, one, other):
    """Two names in the palette can stand for the same tiles."""
    return tileset.group_tiles[one] == tileset.group_tiles[other]


def within(at, tiles):
    """A little inside the area: a click exactly on its border may miss the ground."""
    return min(max(at, 1.5), tiles * TILE - 1.5)


def newest(old, now, spot, tag=None):
    """The object that was not there before and is nearest to a spot, or None. (tag, x, y, more)"""
    left = list(old)
    new = [o for o in now if not (o[:3] in left and not left.remove(o[:3])) and tag in (None, o[0])]
    return min(new, key=lambda o: math.dist(o[1:3], spot), default=None)


def landed(old, now, spot, tag=None):
    """Whether the newly placed object stands where it was meant to, or None if there is none."""
    if not (new := newest(old, now, spot, tag)):
        return None
    _, x, y = new
    away = math.dist((x, y), spot)
    return "OK" if away < 1 else f"OK, but it stands at ({x:.1f}, {y:.1f}), {away:.1f} m away, because something is in the way"


def beside(box, at, size, gap=2.5):
    """A spot next to the box, on the side of the middle of the area. None if the point is outside already."""
    left, low, right, high = box
    if not (left <= at[0] <= right and low <= at[1] <= high):
        return None
    middle = (size[0] / 2, size[1] / 2)
    spots = [(left - gap, at[1]), (right + gap, at[1]), (at[0], low - gap), (at[0], high + gap)]
    return min((s for s in spots if 1 < s[0] < size[0] - 1 and 1 < s[1] < size[1] - 1), key=lambda s: math.dist(s, middle), default=None)


def listed(rows, most=40):
    """Blueprints in words, for the model."""
    text = "; ".join(f"{' > '.join(r['path'])} [{r['resref']}{', CR ' + format(r['cr'], 'g') if 'cr' in r else ''}]" for r in rows[:most])
    return text + (f"; and {len(rows) - most} more" if len(rows) > most else "")


def best(rows, path, names=lambda row: row, as_said=False):
    """The rows whose end fits the path best: the same words, then the same beginning, then containing it as a word, then as part of one: "King" is no "Crow - Walking". as_said: with its article, or not
    at all, for whoever has better words for a thing than the beginning of another one: "the bar" is no barrel"""
    plain = lambda text: " ".join(re.sub(r"0*(\d+)", r" \1 ", text.lower().replace("_", " ")).split())  # Garden01 is Garden 1
    wanted, folders = plain(path[-1]), [plain(p) for p in path[:-1]]
    rows = [r for r in rows if all(f in [plain(n) for n in names(r)[:-1]] for f in folders)]
    for fits in (lambda n: n == wanted, lambda n: n.startswith(wanted + " "), lambda n: f" {wanted} " in f" {n} ", lambda n: f" {wanted}" in f" {n}", lambda n: len(wanted) > 4 and wanted in n):
        if hits := [r for r in rows if fits(plain(names(r)[-1]))]:
            return hits
    bare = re.sub(r"^(?:an?|the|one|some) (?=\D)", "", wanted)  # people say "a cocoon", and it is called Cocoon
    return best(rows, [bare], names) if bare != wanted and not as_said else []


def ready(desk, areas, name, seconds=90):
    """Wait until the toolset has the module open and lists its areas. It lists them a moment before it is done. Whoever acts in
    that moment makes it forget the file, and it asks for a name when saving. The file's name in its title comes last."""
    end, again, tries = time.time() + seconds, time.time() + 6, 0
    while time.time() < end:
        try:
            desk.settle()
            if desk.question():  # such as "did not close properly": it opens nothing until that is answered
                return False
            if not desk.shows_module(name):
                desk.panic.sleep(0.1)
                continue
            if tries < 4 and time.time() > again and not any(kind == "TTreeView" for _, kind, _ in desk.lists()):
                # The panel was switched off, and the toolset remembers that. It ignores the first command after starting.
                desk.choose_menu("modulecontents", anyway=True)
                again, tries = time.time() + 2, tries + 1
                continue
            for hwnd, kind, _ in desk.lists():
                if kind == "TTreeView" and "Areas" in [row[-1] for row in desk.branch(hwnd, [])]:
                    if len(desk.branch(hwnd, ["Areas"])) >= areas:
                        return True
        except RuntimeError:
            pass
        desk.panic.sleep(0.25)
    return False
