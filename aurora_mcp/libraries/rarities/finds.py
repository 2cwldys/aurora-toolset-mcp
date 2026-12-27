"""Makes a find: takes the look of a thing of the game or of the module's haks, gives it the magic of its theme for its level and rarity, a name and a story, and writes on it how rare it is. And puts finds where players come upon
them: into the chests of an area, whose script au_rare draws one now and then. Library "rarities"."""
import collections
import copy
import re
from pathlib import Path
from typing import NamedTuple

from nwn import gff
from nwn.gff import Byte, Dword, ResRef, Word

import colortext
import gifts
import goods
import hoard
import itemeffects
import legends
import meant
import naming
import palette
import reckoning
import tiers
import yardstick
from creatures import text
from legends import METAL, SEWN, SMALL
from module_check import in_front, load_gff, packed, taken_out, variables_of, with_variables

SCRIPTS = Path(__file__).with_name("scripts")
SCRIPT = "au_rare"
NEXT = {"OnOpen": "AU_NEXT_RARE", "OnDeath": "AU_NEXT_RARE_DEATH"}
RARITY, CALLED, TALE, THEME, SAID = "AU_RARITY", "AU_RARITY_NAME", "AU_RARE_TALE", "AU_RARE_THEME", "AU_RARE_SAID"  # of a find: its number, that in words, which story it tells, what its magic is about, and what of it somebody said: "of" that its magic is about this, and to the letter "+3 0:3:4"
LIST, CHANCE, AGAIN, OWN = "AU_RARE_", "AU_RARE", "AU_RARE_AGAIN", "AU_RARE_OWN"  # of an area, and of a container. One with lists of its own holds all that stands there
USUAL_CHANCE = 25
ROOM = 10  # so many places of an area at most hand them out, the best hiding places: a crypt may have forty coffins
GLOWS = 45  # share of the magic from which on something plays around a blade
TAG = 32


class Kind(NamedTuple):
    word: str    # what its story calls it
    many: bool   # "boots" are more than one
    makes: tuple
    end: str     # one of legends.ENDS


# By the name of the row in baseitems.2da, so that the kinds of a hak are known by it, too
KINDS = tuple((re.compile(said, re.I), Kind(*row)) for said, *row in (
    (r"sword$|^katana|rapier|scimitar|falchion|sabre", "sword", False, (METAL,), "blade"), (r"dagger|kukri|knife|sai\b", "dagger", False, (METAL,), "blade"), (r"axe", "axe", False, (METAL,), "blade"), (r"kama|sickle", "sickle", False, (METAL,), "blade"),
    (r"flail", "flail", False, (METAL,), "blunt"), (r"hammer|maul", "hammer", False, (METAL,), "blunt"), (r"mace|morningstar", "mace", False, (METAL,), "blunt"), (r"club", "club", False, (), "blunt"),
    (r"crossbow", "crossbow", False, (), "bow"), (r"bow$", "bow", False, (), "bow"), (r"sling", "sling", False, (), "bow"), (r"halberd|scythe|spear|trident|pike|lance", "spear", False, (METAL,), "pole"),
    (r"staff", "staff", False, (), "pole"), (r"whip", "whip", False, (), "pole"), (r"shield", "shield", False, (METAL,), "shield"), (r"helm", "helmet", False, (METAL,), "head"), (r"armou?r", "armor", False, (METAL,), "armor"),
    (r"amulet", "amulet", False, (METAL, SMALL), "neck"), (r"ring$", "ring", False, (METAL, SMALL), "ring"), (r"belt", "belt", False, (SEWN,), "belt"), (r"boot", "boots", True, (SEWN,), "feet"), (r"glove", "gloves", True, (SEWN,), "hands"),
    (r"bracer", "bracers", True, (METAL,), "hands"), (r"cloak", "cloak", False, (SEWN,), "cloak")))
ALIKE = {"halberd": "halberd", "scythe": "scythe", "trident": "trident"}  # the same way of a name, another word for the story
GROUPS = (r"^Weapons >", r"^Armor > (?!Clothing|NPC)", r"> Jewelry >", r"> Clothing >(?!.*Bracers)|> (?:Boots|Belts|Cloaks|Gauntlet) >")  # of all kinds together: one of each before the second of any
SPIKED = re.compile(r"\bNPC\b|creature|plot|custom", re.I)


class Want(NamedTuple):
    """What somebody asks for, once or several times"""
    many: int = 1
    good: goods.Good | None = None  # None: whatever it may be
    tier: int | None = None         # the number of its rarity from 0, None: by chance
    themes: tuple = ()
    plus: int = 0
    name: str = ""
    seen: str = ""
    told: str = ""
    level: int = 0
    exact: tuple = ()  # ((effect, about, how much)): "+4 int"
    anew: tuple = ()   # "story", "name": another one for what is there already
    step: int = 0      # "stronger": so many rarities up


class Find(NamedTuple):
    code: str
    name: str
    tier: tiers.Tier
    level: int
    fields: gff.Struct
    worth: int
    most: int
    can: tuple  # what it can do, as the toolset lists it
    what: str = ""  # "sword"
    less: tuple = ()    # (a theme that somebody named, what it would be known for): that isn't on it
    cannot: tuple = ()  # and what they said to the letter, which such a thing can't have
    plus: int = 0       # what it has instead of the "+25" that somebody said


class Put(NamedTuple):
    """Finds that containers hand out"""
    many: int      # so many containers
    names: str
    chance: int    # in so many of 100 cases
    again: int     # seconds, 0: never
    own: bool      # they hold these finds for certain, and no others
    waiting: int   # so many wait there now
    instead: str = ""  # "barrel": nothing that is called so can be opened, so it is something else


def kind_of(label, lies=""):
    kind = next((kind for said, kind in KINDS if said.search(label)), Kind(re.sub(r"[^a-z ]", "", label.lower()) or "thing", False, (), "blade"))
    if kind.word == "armor" and re.search(r"\b(?:Clothing|Light)\b", lies):
        return kind._replace(word="robe" if "Clothing" in lies else "armor", makes=(SEWN,))
    return kind._replace(word=next((word for word in ALIKE if word in label.lower()), kind.word))


class Bench:
    """All that is needed to make finds for one module. files: {name: bytes}, seed: the same words for the same module give the same finds"""
    def __init__(self, files, haks, draw, ways=None):
        self.ways = ways  # ways(area) -> how far each spot is on foot, for the best hiding places
        self.files, self.haks, self.draw = dict(files), tuple(haks), draw
        self.tiers = tiers.of_module(load_gff(files["module.ifo"])[0]) if "module.ifo" in files else [*tiers.USUAL]
        self.yard, self.book = yardstick.Yard(self.haks), reckoning.Book(self.haks)
        self.forge, self.wares, self.own = gifts.Forge(self.book), goods.of_the_game(self.haks), tuple(goods.of_the_module(files))
        self.codes = {name[:-4] for name in files} | {ware.code for ware in self.wares}
        self.teller = legends.Teller(draw, [ware.name for ware in (*self.wares, *self.own)], [str(tale) for fields in self.ours().values() if (tale := variables_of(fields).get(TALE))],
                                    before=[self.said(fields.get("DescIdentified")) for fields in self.ours().values()])
        self.bases, self.groups = set(), collections.Counter()  # what this wish has had already
        self.never = ()  # what it shall not be, or be about: [Theme or goods.Good]
        self.dark = False  # "no light"

    def ours(self):
        """{code: the fields} of the finds that the module has"""
        return {name[:-4]: fields for name, data in sorted(self.files.items()) if name.endswith(".uti") and RARITY.encode() in data and RARITY in variables_of(fields := load_gff(data)[0])}

    # ---- which thing -------------------------------------------------------------------------------
    def base(self, good, level):
        """The ware whose look a find gets"""
        every = [ware for ware in self.wares if self.forge.kind(ware.kind) and not SPIKED.search(ware.lies)]
        some = every
        if good:
            those = goods.those_of(good, every)
            if len(good.codes) == 1 and those:  # "longsword" is one plain thing of the palette, and any other of its kind lends its look as well
                those = [ware for ware in every if ware.kind == those[0].kind and (those[0].kind != 16 or ware.lies == those[0].lies)]
            if not those:
                raise ValueError(f"A find can't be {good.said!r}: magic like this is for weapons, armor, shields and what is worn. Nothing was made.")
            word = kind_of(naming.singular(good.title)).word
            some = [ware for ware in those if self.word(ware) == word] or those  # the folder "Armor" has shields and helmets, too, and among the bows are crossbows
        else:
            no = [thing for thing in self.never if isinstance(thing, goods.Good)]
            unwanted = {ware.kind for thing in no for ware in goods.those_of(thing, every)} | {ware.kind for ware in every if any(thing.title == "weapons" for thing in no) and self.forge.kind(ware.kind) != gifts.WORN}  # a wizard's staff has a folder of its own
            every = [ware for ware in every if ware.kind not in unwanted] or every
            groups = {said: group for said in GROUPS if (group := [ware for ware in every if re.search(said, ware.lies + " >")])}
            if groups:
                turn = min(groups, key=lambda said: (self.groups[said], self.draw.random()))
                self.groups[turn] += 1
            some = groups[turn] if groups else every
        if not some:
            raise ValueError("The palette has no weapon, no armor and nothing to wear, so there is no look to go by. Nothing was made.")
        kinds = {ware.kind for ware in some}
        kind = self.draw.choice(sorted(kinds - self.bases or kinds))
        self.bases.add(kind)
        some = [ware for ware in some if ware.kind == kind]
        dear = [ware for ware in some if ware.magic and ware.price <= 2 * self.yard.dearest(level)]  # what is magic already looks like it, and no beginner finds the armor of an archlich
        return self.draw.choice(dear or some)

    def word(self, ware):
        return kind_of(str(self.book.row("baseitems", ware.kind).get("label") or "")).word

    def kind(self, fields):
        """What its story calls an item that is there. Of armor only its breast says whether it was forged or sewn"""
        base = int(fields.get("BaseItem", -1))
        guards = str(self.book.row("parts_chest", int(fields.get("ArmorPart_Torso", 0))).get("ACBONUS") or "") if "ArmorPart_Torso" in fields else ""
        return kind_of(str(self.book.row("baseitems", base).get("label") or ""), "" if not re.match(r"\d", guards) else "Clothing" if float(guards) < 1 else "Light" if float(guards) < 4 else "")

    def about(self, want):
        """What its magic is about: what somebody said, or something that this wish has not had yet"""
        shunned = {thing.key for thing in self.never if isinstance(thing, gifts.Theme)}
        return want.themes or (self.teller.one_of([theme for theme in gifts.THEMES if theme.key not in shunned] or gifts.THEMES),)

    def enchanted(self, fields, want, themes, tier, level, named):
        """Gives it the magic of these themes. named: somebody said what it is about -> what was wanted of it and can't be, for Find"""
        its, theme = self.tiers[tier], gifts.both(themes)
        if self.dark:
            theme = theme._replace(gifts=tuple(gift for gift in theme.gifts if gift.effect != 44), glow=None)
        cannot = self.forge.give(fields, theme, self.yard.dearest(level), its, self.draw, want.plus, want.exact, named)
        less = [(theme, "; ".join(itemeffects.Effects(fields | {"PropertiesList": gff.List([entry])}, self.book).told()) if entry else "") for theme, entry in self.forge.without(fields, themes if named else ())]
        if its.share >= GLOWS:
            self.forge.glows(fields, theme)
        reckoning.priced(fields, self.book)
        with_variables(fields, {THEME: keys_of(themes), SAID: " ".join([*(["of"] if named else []), *([f"+{want.plus}"] if want.plus else []), *(":".join(map(str, one)) for one in want.exact)]) or None})
        highest = max((int(one["CostValue"]) for one in fields["PropertiesList"] if int(one["PropertyName"]) in (6, 56, 1)), default=0) if want.plus else 0
        return {"less": tuple(less), "cannot": tuple(cannot), "plus": highest if highest != want.plus else 0}

    def by_chance(self, many, level):
        """The rarities of so many finds: more of the plainer ones, and some of the better ones as soon as there are enough. Who asks for a single one wants it to be something"""
        there = [n for n, tier in enumerate(self.tiers) if tier.level <= level] or [0]
        there = there[1:] if len(there) > 1 else there  # a find that everybody has is none
        if many == 1:
            return [there[min(1, len(there) - 1)]]
        out = []
        for n in range(many):
            out.append(there[min(len(there) - 1, next((k for k in range(len(there)) if (n + 1) % 2 ** (k + 1)), len(there) - 1))])
        return sorted(out, reverse=True)

    # ---- one find ----------------------------------------------------------------------------------
    def make(self, want, tier, level, lies=""):
        """-> Find"""
        ware = self.base(want.good, level)
        data = self.yard.get(f"{ware.code}.uti")
        fields = copy.deepcopy(load_gff(data)[0])
        themes = self.about(want)
        for name in ("VarTable", "PropertiesList", "xPropertiesList"):
            fields.pop(name, None)
        fields |= {"PropertiesList": gff.List(), "AddCost": Dword(0), "Charges": Byte(0), "StackSize": Word(1), "Plot": Byte(0), "Cursed": Byte(0), "Stolen": Byte(0), "Identified": Byte(0), "Comment": gff.CExoString("")}
        more = self.enchanted(fields, want, themes, tier, level, bool(want.themes))
        kind = kind_of(str(self.book.row("baseitems", ware.kind).get("label") or ""), ware.lies)
        story = self.teller.tell(kind.word, kind.many, kind.makes, kind.end, themes[0].key, want.name, lies)
        code = meant.file_name(story.name, self.codes)
        self.codes.add(code)
        fields |= {"TemplateResRef": ResRef(code), "Tag": gff.CExoString(re.sub(r"\W+", "_", story.name).strip("_").upper()[:TAG]), "Description": text(want.seen or story.seen), "DescIdentified": text(want.told or story.told)}
        with_variables(fields, {yardstick.OURS: level, TALE: story.tale})
        self.mark(fields, tier, story.name)
        self.files[f"{code}.uti"] = packed(fields, b"UTI ")
        return self.found(code, fields)._replace(**more)

    def mark(self, fields, tier, name=""):
        """Writes on a blueprint how rare it is: the color of its name, a line at the end of its story, and what a script can read"""
        its = self.tiers[tier]
        name = name or colortext.title(fields.get("LocalizedName")) or str(fields.get("Tag") or "")
        fields["LocalizedName"] = text(its.of(name))
        was = str(variables_of(fields).get(CALLED) or "")
        story = self.said(fields.get("DescIdentified"))
        lines = story.split("\n\n")
        if lines and colortext.plain(lines[-1]).strip().lower() in {was.lower(), *(tier.name.lower() for tier in self.tiers)}:
            lines.pop()
        fields["DescIdentified"] = text("\n\n".join([*filter(None, lines), its.of(its.name)]))
        with_variables(fields, {RARITY: tier + 1, CALLED: its.name})

    def said(self, field):
        """A text of a blueprint in words, also if only its number stands there"""
        return colortext.read(next(iter(field.entries.values()), "") or palette.text_of(int(field.strref))) if field is not None else ""

    def found(self, code, fields):
        tier = min(int(variables_of(fields).get(RARITY, 1)), len(self.tiers)) - 1
        level = int(variables_of(fields).get(yardstick.OURS) or self.yard.level_of(int(fields.get("Cost", 0))))
        return Find(code, colortext.title(fields.get("LocalizedName")), self.tiers[tier], level, fields, int(fields.get("Cost", 0)) + int(fields.get("AddCost", 0)), self.yard.dearest(level) * self.tiers[tier].share // 100,
                    tuple(itemeffects.Effects(fields, self.book).told()), self.kind(fields).word)

    def retold(self, code, want, tier=None, level=0):
        """An item that is there gets a rarity, another name or story, and magic if it has none -> Find"""
        fields = load_gff(self.files[f"{code}.uti"])[0]
        had = variables_of(fields)
        tier = max(0, min(len(self.tiers) - 1, (tier if tier is not None else int(had.get(RARITY, 1)) - 1) + want.step))
        level = want.level or level or int(had.get(yardstick.OURS) or 0) or self.yard.level_of(int(fields.get("Cost", 0)))
        base, more, was = int(fields.get("BaseItem", -1)), {}, str(had.get(SAID) or "").split()
        themes = want.themes or gifts.of_marks(str(had.get(THEME) or "")) or self.about(want)
        stronger = RARITY in had and (tier + 1 != int(had[RARITY]) or level != int(had.get(yardstick.OURS) or 0))  # its magic is ours, so it goes along
        if self.forge.kind(base) and (stronger or not fields.get("PropertiesList") or want.themes or want.plus or want.exact):
            exact = {one[:2]: one for one in (*(tuple(map(int, word.split(":"))) for word in was if ":" in word), *want.exact)}  # "+3" holds, also when it becomes epic later
            more = self.enchanted(fields, want._replace(plus=want.plus or next((int(word) for word in was if word.startswith("+")), 0), exact=tuple(exact.values())), themes, tier, level, bool(want.themes) or "of" in was)
        name = want.name or colortext.title(fields.get("LocalizedName"))
        if want.anew:
            kind = self.kind(fields)
            story = self.teller.tell(kind.word, kind.many, kind.makes, kind.end, themes[0].key, want.name)
            name = story.name if "name" in want.anew else name
            if "story" in want.anew:
                fields |= {"Description": text(want.seen or story.seen), "DescIdentified": text(want.told or story.told)}
                with_variables(fields, {TALE: story.tale})
        if want.seen or not self.said(fields.get("Description")) or want.told or not self.said(fields.get("DescIdentified")):
            kind = self.kind(fields)
            story = self.teller.tell(kind.word, kind.many, kind.makes, kind.end, themes[0].key, name)
            fields["Description"] = text(want.seen or self.said(fields.get("Description")) or story.seen)
            told = self.said(fields.get("DescIdentified"))
            fields["DescIdentified"] = text(want.told or told or story.told)
            if not told and not want.told:
                with_variables(fields, {TALE: story.tale})
        with_variables(fields, {yardstick.OURS: level})
        self.mark(fields, tier, name)
        self.files[f"{code}.uti"] = packed(fields, b"UTI ")
        return self.found(code, fields)._replace(**more)

    # ---- where players find them ---------------------------------------------------------------------
    def into_chests(self, area, codes, chance=None, again=None, said="", single=0):
        """The containers of an area hand out these finds now and then, besides what they hold already. said: what the user calls them, single: "in a chest", so many of them and no others, and those hold the finds for certain -> Put"""
        root, kind = load_gff(self.files[f"{area}.git"])
        those = [one for one in root.get("Placeable List") or () if yardstick.opened(one)]
        if not those:
            raise ValueError("No chest and no other thing there can be opened by players. Put some there first: furnish(area, \"three chests\"). Nothing was changed.")
        word = naming.singular(said.lower().split()[-1]) if said and not re.search("container", said, re.I) else ""  # "the chests" are no sarcophagi, if there is a chest
        called = [one for one in those if word and word in yardstick.name_of(one).lower()]
        rich = called or [one for one in those if hoard.RICH.search(yardstick.name_of(one))] or those  # nobody looks for a legend in a flower pot
        if single:
            free = [one for one in rich if CHANCE not in variables_of(one)]  # what hands out finds of the area already goes on doing so, if there is another one
            free = free if len(free) >= single else rich
            chosen = hoard.spread(free, min(single, len(free)), self.ways(area))
            rich = [one for one in free if id(one) in chosen]
        elif len(rich) > ROOM and "container" not in said.lower():
            chosen = hoard.spread(rich, ROOM, self.ways(area))
            rich = [one for one in rich if id(one) in chosen]
        if not single:
            rich = [one for one in rich if OWN not in variables_of(one)] or rich
            codes = [*codes, *(code for one in rich if OWN in variables_of(one) for code in self.listed_in(one))]
        for one in rich:
            had = variables_of(one)
            for event in NEXT:
                in_front(one, event, SCRIPT)
            with_variables(one, {CHANCE: chance if chance is not None else int(had.get(CHANCE) or USUAL_CHANCE), AGAIN: (again if again is not None else int(had.get(AGAIN) or had.get("AU_LOOT_AGAIN") or 0)) or None})
            with_variables(one, {OWN: 1 if single else None})
            if not single:
                self.listed(one, [])
        if single:
            for n, one in enumerate(rich):  # three finds in two chests are shared out, and one find in two chests lies in the one that is opened first
                self.listed(one, [*self.listed_in(one), *(codes[n::len(rich)] or codes)])
        else:
            self.listed(root, [*self.listed_in(root), *codes])
        self.files[f"{area}.git"] = packed(root, kind)
        names = [name for name, _ in collections.Counter(map(yardstick.name_of, rich)).most_common(2)]
        had = variables_of(rich[0])
        return Put(len(rich), " and ".join(names), int(had[CHANCE]), int(had.get(AGAIN) or 0), bool(single), len(self.listed_in(root)), "" if called or word == "chest" else word)

    @staticmethod
    def listed_in(holder):
        """The codes of the finds that wait in the lists of an area, or of a container with lists of its own"""
        return [code for name, value in variables_of(holder).items() if re.fullmatch(rf"{LIST}\d", name) for code in str(value).split()]

    def waiting(self, root):
        """And all of an area together"""
        return [*dict.fromkeys(code for holder in holders(root) for code in self.listed_in(holder))]

    def listed(self, holder, codes):
        """Writes these lists, each find by how rare it is now"""
        by = {}
        for code in dict.fromkeys(codes):
            if f"{code}.uti" in self.files:
                by.setdefault(int(variables_of(load_gff(self.files[f"{code}.uti"])[0]).get(RARITY, 1)), []).append(code)
        with_variables(holder, {f"{LIST}{n}": " ".join(some) for n, some in by.items()}, gone=lambda name: bool(re.fullmatch(rf"{LIST}\d", name)))

    def sorted(self):
        """Finds have another rarity now: in the lists of all areas each stands where it belongs"""
        for name in [name for name in self.files if name.endswith(".git") and LIST.encode() in self.files[name]]:
            root, kind = load_gff(self.files[name])
            for holder in holders(root):
                self.listed(holder, self.listed_in(holder))
            self.files[name] = packed(root, kind)

    def out_of_chests(self, area):
        """The chests of an area hand out no finds any more, and do again what they did before -> how many"""
        root, kind = load_gff(self.files[f"{area}.git"])
        those = [one for one in root.get("Placeable List") or () if [event for event in NEXT if taken_out(one, event, SCRIPT)]]
        for one in those:
            with_variables(one, dict.fromkeys((CHANCE, AGAIN, OWN)))
            self.listed(one, [])
        self.listed(root, [])
        self.files[f"{area}.git"] = packed(root, kind)
        return len(those)

    def renamed(self, new, names):
        """The module has these rarities from now on: every find, every list and the module go along. names: {the old name: the new one} -> how many finds are others now"""
        root, kind = load_gff(self.files["module.ifo"])
        numbers, before, changed = {tier.name.lower(): n for n, tier in enumerate(new)}, self.tiers, 0
        tiers.into_module(root, new)
        self.files["module.ifo"] = packed(root, kind)
        for code, fields in self.ours().items():
            name = str(variables_of(fields).get(CALLED) or before[0].name)
            at = numbers.get(names.get(name, name).lower())
            if at is None:  # all of them have other names now: the one that is as good
                at = round((int(variables_of(fields).get(RARITY, 1)) - 1) * (len(new) - 1) / max(1, len(before) - 1))
            self.tiers, was = [*new], packed(fields, b"UTI ")
            self.mark(fields, at)
            data = packed(fields, b"UTI ")
            changed += data != was
            self.files[f"{code}.uti"] = data
        self.tiers = [*new]
        self.sorted()
        return changed


def holders(root):
    """Whatever has lists of finds in an area: itself, and containers with lists of their own"""
    return [root, *(one for one in root.get("Placeable List") or () if OWN in variables_of(one))]


def keys_of(themes):
    return " ".join(theme.mark for theme in themes)


def script_files():
    source, code = ((SCRIPTS / f"{SCRIPT}{end}").read_bytes() for end in (".nss", ".ncs"))
    return {f"{SCRIPT}.nss": source.replace(b"\r\n", b"\n"), f"{SCRIPT}.ncs": code}


def tells(entry):
    """scenes.TELLS: what stands beside the picture of a find"""
    had = variables_of(entry)
    if RARITY not in had:
        return []
    said = lambda field: " ".join(colortext.plain(yardstick.store.spoken(entry.get(field)) or "").split())
    story = said("DescIdentified")
    return [("Rarity", f"{had.get(CALLED)}, for level {had.get(yardstick.OURS, '?')}, worth {int(entry.get('Cost', 0)):,} gold"), ("Before it is identified", said("Description")), ("Its story", story.removesuffix(str(had.get(CALLED))).strip())]
