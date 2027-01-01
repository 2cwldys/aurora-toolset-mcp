"""What lies in one chest because somebody said so: gold, gems, a letter with what it says, a weapon with a name of its own; the lock on it, and who has the key. "a locked chest holds gold and a letter that says
that the mill burns tonight; the miller has the key", "a chest beside the troll holds a magic sword called Frostbite". And which trap is the hardest to find. grade hears it before the loot and the traps for a
level, and demands.PLACED gets the calls for it. Library "levels"."""
import io
import math
import random
import re

from nwn import gff

import creatures
import demands
import gfftree
import hoard
import inchests
import itemeffects
import keyholes
import naming
import palette
import reckoning
import yardstick
from demands import MISSING, THERE, Demand
from meant import file_name
from module_check import load_gff

BOX = r"(?:(?:[a-z]+-bound|iron|old|big|large|small|heavy|wooden|golden|hidden|dusty|rusty|oaken|oak|carved|plain|painted|ancient|little|sea)\s+)*(?:chests?|coffers?|strongbox(?:es)?|safes?|treasure chests?)"
OTHER = inchests.OTHER_BOX
ANY_BOX = rf"(?:{BOX}|{OTHER}(?=\s+(?:(?:in|on|under|behind|at|beside|near|next to)\s[\w' -]{{3,40}}?)?(?:(?:that|which)\s+)?(?:holds?|contains?|holding)\b))"  # "a barrel with iron hoops" and "a crate full of fish" are things of their own
AT = r"(?:\s+(?:in|on|under|behind|at)\s+(?:the|an?|his|her|its)\s+(?:[\w'-]+\s+){0,2}?[\w'-]+)?"
OWN = r"(?:an?|the)\s+(?P<magic>magic(?:al)?\s+)?(?P<kind>[a-z]+(?: [a-z]+)?)(?:\s+of (?:our|my|his|her|its) own)?\s+(?:called|named)\s+(?P<name>[A-Z][\w'’-]*(?:\s+(?:of|the|and|[A-Z][\w'’-]*))*)"
VALUED = r"(?:an?|the)\s+(?P<look>[a-z-]+\s+)?(?P<thing>ring|amulet|necklace|crown|goblet|dagger|sword|blade|axe|hammer|mace|spear|bow|staff|wand|shield|helmet|helm|cloak|boots|belt|gloves|horn|cup)\b" + inchests.OF
LIKE = {"blade": "sword", "helm": "helmet", "cup": "goblet"}  # as the palette calls them
PAPERS = r"(?:letter|note|deed|ledger|diary|contract|will|map|journal|book|spell ?book)"
OPENS = keyholes.OPENS.replace("?P<lock>", "?:")
THINGS = rf"(?:(?P<many>\d+\s+)?gold(?: coins| pieces)?|(?:\d+\s+)?coins|gems?|jewels?|(?:an?|the)\s+(?:[a-z]+\s+)?{PAPERS}\b(?:\s+(?:that|which|from|to|about|of)\s+(?:(?!;|,?\s+for\s+level\s+\d|,?\s+and\s+{inchests.SAID}\s*(?:[.;!?\n]|$|,\s+for\s+level))[^.;!?\n])+)?|(?:an?|the)\s+(?:[a-z]+\s+)?{OPENS}|(?:an?|the)\s+key|(?:an?|the)\s+(?:potion|scroll)s?(?!\s+of\b)|potions|scrolls|{OWN}|{VALUED}|(?P<goods>{inchests.SAID}))"
OWNS = re.sub(r"\?P<\w+>", "?:", THINGS)
HOLDS = re.compile(rf"(?:(?:an?|the|its|one)\s+)?(?P<lock>locked\s+)?(?P<box>{ANY_BOX})(?:\s+(?:beside|near|next to)\s+(?:the|an?)\s+(?P<by>(?:(?!holds?\b|has\b|with\b)[\w'-]+\s*)+?))?\s+(?:holds?|has|with|contains?)\s+(?P<list>{OWNS}(?:\s*(?:,\s*(?:and\s+)?|and\s+){OWNS})*)", re.I)
KEY = re.compile(r"(?:[;,.]\s*(?:and\s+)?)?(?:the\s+)?(?P<who>(?:(?!has\b|carries\b)[\w'-]+\s+){1,4})(?:has|carries|holds)\s+(?:the|its)\s+key\b", re.I)
HARDEST = re.compile(r"(?:[;,.]\s*(?:and\s+)?)?(?:the trap |that |the one )(?:of|at|by|before)\s+(?:the\s+)?(?P<at>(?:(?!is\b|shall\b)[\w'-]+\s+){1,5})(?:is|shall be)\s+(?:the\s+)?hardest(?:\s+(?:one|to find|of all))*", re.I)
LISTED = re.compile(rf"{OWNS}(?:\s*(?:,\s*(?:and\s+)?|and\s+){OWNS})*", re.I)
SEVERAL = rf"{OWNS}(?:\s*(?:,\s*(?:and\s+)?|and\s+){OWNS})*"
THEM = r"(?:him|her|them|it|himself|herself|themselves)"
BEARS = r"(?:has|have|carries|carry|keeps?|hides?)"
ON_THEM = re.compile(rf"(?:^|(?<=[.;,!?]))\s*(?:and\s+)?(?P<who>(?:(?!{BEARS}\b|holds?\b)[\w'-]+\s+){{1,6}}){BEARS}\s+(?P<list>{SEVERAL})\s+(?:on|with)\s+{THEM}\b", re.I)
ALIKE = ("trunk|chest(?! of)|coffer", "box|crate|chest(?! of)", "cupboard|cabinet|dresser|drawer|wardrobe|sideboard|chest of drawers|armoire", "book ?shelf|book ?case|shelves", "desk|table", "sarcophagus|coffin|tomb|grave", "urn|jar|vase|pot", "sack|bag", "basket|crate", "barrel|keg|cask")  # what furnish puts there for the word may have another name
AT_IT = 10  # meters between a door and its trap
OWN_ONE = re.compile(OWN, re.I)
GEMS = 3


def written(fields, kind=b"UTI "):
    out = io.BytesIO()
    gfftree.write(out, fields, kind)
    return out.getvalue()


def spoken_of(root, words, key="Creature List"):
    """Those of an area whom or what these words mean"""
    want = {word for word in re.findall(r"[a-z]{3,}", words.lower()) if word not in ("the", "chief")} or {*re.findall(r"[a-z]{3,}", words.lower())}
    plain = lambda one: f"{creatures.called(one)} {one.get('Tag', '')}".lower().replace("_", " ")
    score = lambda one: 2 * len(want & {*re.findall(r"[a-z]{3,}", plain(one))}) + (sum(word in plain(one) for word in want) if key != "Creature List" else 0)  # a door is called cellar_to_secretwayout
    return [one for one in root.get(key) or () if score(one) and score(one) == max(map(score, root[key]))]


class Stash:
    """What is said of chests in a sentence for grade, and what is left of that sentence"""
    def __init__(self, what):
        self.scripts, self.on_them = {}, [*ON_THEM.finditer(what)]
        what = ON_THEM.sub(" ", what)
        self.holds, self.keys, self.hardest = [*HOLDS.finditer(what)], [], []
        rest = HOLDS.sub(" ", what)
        if self.holds:
            self.keys, rest = [*KEY.finditer(rest)], KEY.sub(" ", rest)
        self.hardest, rest = [*HARDEST.finditer(rest)], HARDEST.sub(" ", rest)
        self.rest = re.sub(r"\s+", " ", re.sub(r"^[\s,.;]+|[\s,;]+$|\b(?:and|with)\s*$", "", rest)).strip() if self else what

    def __bool__(self):
        return bool(self.holds or self.keys or self.hardest or self.on_them)

    def pockets(self, root, code, title, files, haks, level):
        """What somebody has on them, and leaves behind when they fall -> ({file: bytes}, [what was done])"""
        new, said = {}, []
        for hit in self.on_them:
            those = spoken_of(root, hit["who"])
            if not those:
                raise ValueError(f"Nobody in {title} is called {re.sub(r'^(?:the|an?) ', '', hit['who'].strip(), flags=re.I)!r}. make_person makes them. Nothing was changed.")
            inside, told, more = [], [], []
            for one in re.finditer(THINGS, hit["list"], re.I):
                things, words = self.thing(one, code, files | new, haks, level, root)
                inside += [ref for ref, _ in things]
                new |= {f"{ref}.uti": data for ref, data in things if data}
                told.append(words.split("\n")[0])
                more += words.split("\n")[1:]
            for one in those if re.match(r"(?:all|both|two|three|four|five|six|the \w+s)\b", hit["who"], re.I) else those[:1]:
                have = [item for item in one.get("ItemList") or () if str(item.get("InventoryRes", item.get("TemplateResRef", ""))).lower() not in inside]
                one["ItemList"] = gff.List([*have, *(gff.Struct(len(have) + n, InventoryRes=gff.ResRef(ref), Repos_PosX=gff.Word((len(have) + n) % 6), Repos_Posy=gff.Word((len(have) + n) // 6), Dropable=gff.Byte(1)) for n, ref in enumerate(inside))])
                said.append(f"- {creatures.called(one)} has {', '.join(told)}. Whoever defeats them finds it")
            said += more
        return new, said

    def put(self, root, code, title, files, haks, level):
        """-> ({file: bytes} of new things, [what was done])"""
        (new, said), locked = self.pockets(root, code, title, files, haks, level), None
        for hold in self.holds:
            box = self.box(root, hold, title)
            inside = []
            for one in re.finditer(THINGS, hold["list"], re.I):
                things, told = self.thing(one, code, files | new, haks, level, root)
                inside += [ref for ref, _ in things]
                new |= {f"{ref}.uti": data for ref, data in things if data}
                said.append(told.replace("\n  It", ". It").replace("\n", ". "))
            have = [one for one in box.get("ItemList") or ()]
            have = [one for one in have if str(one.get("InventoryRes", one.get("TemplateResRef", ""))).lower() not in {*inside}]
            box["ItemList"] = gff.List([*have, *(gff.Struct(len(have) + n, InventoryRes=gff.ResRef(ref), Repos_PosX=gff.Word(n % 8), Repos_Posy=gff.Word(n // 8)) for n, ref in enumerate(inside))])
            box["HasInventory"], box["Useable"], box["Static"] = gff.Byte(1), gff.Byte(1), gff.Byte(0)
            said[-len(inside or [1]):] = [f"- {yardstick.name_of(box)} at {float(box['X']):.0f}, {float(box['Y']):.0f} holds {', '.join(line for line in dict.fromkeys(said[-len([*re.finditer(THINGS, hold['list'], re.I)]):]))}"]
            if hold["lock"]:
                locked = box
                box["Locked"], box["Lockable"], box["OpenLockDC"], box["KeyName"], box["AutoRemoveKey"] = gff.Byte(1), gff.Byte(1), gff.Byte(min(100, 18 + 2 * level)), gff.CExoString(f"KEY_{code}"[:32].upper()), gff.Byte(0)
                said.append(f"  It is locked: lock {18 + 2 * level}, or the key {f'KEY_{code}'[:32].upper()}")
        if locked is None:
            locked = next((one for one in root.get("Placeable List") or () if int(one.get("Locked", 0)) and str(one.get("KeyName", ""))), None)
        for key in self.keys:
            those = spoken_of(root, key["who"])
            if not those or locked is None:
                raise ValueError(f"Nobody in {title} is called {key['who'].strip()!r}, who shall have the key. make_person makes them. Nothing was changed." if locked is not None else "There is no locked chest for that key: \"a locked chest holds gold; NAME has the key\". Nothing was changed.")
            ref, tag = file_name(f"key {code}")[:16], str(locked["KeyName"])
            fields = plain_thing("Key", tag, "It fits a chest.", files, haks, base=65)
            new[f"{ref}.uti"] = written(fields)
            for one in those[:1]:
                have = [item for item in one.get("ItemList") or () if str(item.get("InventoryRes", item.get("TemplateResRef", ""))).lower() != ref]
                one["ItemList"] = gff.List([*have, gff.Struct(len(have), InventoryRes=gff.ResRef(ref), Repos_PosX=gff.Word(len(have) % 6), Repos_Posy=gff.Word(len(have) // 6), Dropable=gff.Byte(1))])
                said.append(f"- {creatures.called(one)} has the key")
        return new, said

    def after(self, root, title):
        """The trap that is the hardest to find, once all of them lie there"""
        out = []
        every = [one for key in ("TriggerList", "Door List", "Placeable List") for one in root.get(key) or () if int(one.get("TrapFlag", 0))]
        for hit in self.hardest:
            goal = [one for key in ("Door List", "Placeable List", "TriggerList") for one in spoken_of(root, hit["at"], key) if not int(one.get("TrapFlag", 0)) or key != "TriggerList"]
            if not goal or not every:
                raise ValueError(f"{title} has no trap at {hit['at'].strip()!r}. \"a trap before each way out\" puts one there. Nothing was changed.")
            x, y = yardstick.spot(goal[0])
            every_ = [one for one in every if math.dist(yardstick.spot(one), (x, y)) <= AT_IT]
            if not every_:
                raise ValueError(f"{title} has no trap at {hit['at'].strip()!r}. \"a trap before each way out\" puts one there. Nothing was changed.")
            one = min(every_, key=lambda one: (yardstick.spot(one)[0] - x) ** 2 + (yardstick.spot(one)[1] - y) ** 2)
            top = max(int(other.get("TrapDetectDC", 0)) for other in every)
            one["TrapDetectDC"], one["TrapDetectable"] = gff.Byte(min(250, top + 5)), gff.Byte(1)
            out.append(f"- The trap at {', '.join(f'{at:.0f}' for at in yardstick.spot(one))} is the hardest to find: {min(250, top + 5)}, all others {top} at most")
        return out

    def box(self, root, hold, title):
        if not re.fullmatch(BOX, hold["box"], re.I):  # a barrel, a desk: whatever is called so, and from now on it can be opened
            word = naming.singular(hold["box"].split()[-1].lower())
            called = lambda names: [one for one in root.get("Placeable List") or () if re.search(rf"(?:{names})(?:s|es)?\b(?! tree)", yardstick.name_of(one), re.I)]
            those = called(re.escape(word)) or called(next((names for names in ALIKE if re.fullmatch(names, word)), "^$"))
            if not those:
                raise ValueError(f"{title} has no {word}. furnish(area, \"a {word}\") puts one there, then say this again. Nothing was changed.")
            if near := hold["by"] and (spoken_of(root, hold["by"]) or spoken_of(root, hold["by"], "Placeable List")):
                those.sort(key=lambda one: math.dist(yardstick.spot(one), yardstick.spot(near[0])))
                one = those[0]
                one["HasInventory"], one["Useable"], one["Static"] = gff.Byte(1), gff.Byte(1), gff.Byte(0)
                return one
            one = next((one for one in those if yardstick.opened(one) and not one.get("ItemList")), None) or next((one for one in those if yardstick.opened(one)), those[0])
            one["HasInventory"], one["Useable"], one["Static"] = gff.Byte(1), gff.Byte(1), gff.Byte(0)
            return one
        those = [one for one in root.get("Placeable List") or () if hoard.RICH.search(yardstick.name_of(one))]
        if not those:
            raise ValueError(f"{title} has no chest. furnish(area, \"a chest\") puts one there, then say this again. Nothing was changed.")
        those = [one for one in those if re.search(rf"\b{BOX}$", yardstick.name_of(one).strip(), re.I)] or those  # "a chest" is no chest of drawers, as long as there is one
        if hold["by"]:
            near = spoken_of(root, hold["by"]) or spoken_of(root, hold["by"], "Placeable List")
            if not near:
                raise ValueError(f"Nobody in {title} is called {hold['by'].strip()!r}. Nothing was changed.")
            x, y = yardstick.spot(near[0])
            return min(those, key=lambda one: (yardstick.spot(one)[0] - x) ** 2 + (yardstick.spot(one)[1] - y) ** 2)
        lock = [one for one in those if bool(int(one.get("Locked", 0))) == bool(hold["lock"])]
        return next((one for one in those if hold["lock"] and str(one.get("KeyName", ""))), None) or (lock or those)[-1]

    def thing(self, one, code, files, haks, level, root=None):
        """-> ([(blueprint, its bytes if it is a new one)], in words)"""
        words, low = one[0], one[0].lower()
        draw = random.Random(f"{code} {low}")
        yard = yardstick.Yard(haks)
        if one["goods"]:
            some, told = inchests.things(words, tuple(haks), level, draw) or ([], f"no {inchests.title_of(words).lower()}: nobody knows what that is")
            return [(ref, written(fields) if fields else None) for ref, fields in some], told
        if one["name"]:
            name, kind = one["name"].strip(), one["kind"].lower()
            rows = [row for row in hoard.of_the_palette(tuple(haks)) if any(re.search(rf"(?:\b|(?<=[a-z]{{3}})){re.escape(kind.split()[-1])}s?\b", part.lower()) for part in (row[1], row[2])) and not re.search(r"creature|scroll|ammunition", row[2], re.I)]
            if not rows:
                raise ValueError(f"The palette has no {kind} that {name} could be made from. make_thing makes one, then put it there. Nothing was changed.")
            fits = [row for row in rows if row[3] <= yard.dearest(level)] or rows[:1]
            base = max([row for row in fits if row[4]] or ([row for row in rows if row[4]][:1] if one["magic"] else fits), key=lambda row: row[3])
            fields = load_gff(yard.get(f"{base[0]}.uti"))[0]
            ref = file_name(name)[:16]
            fields["LocalizedName"], fields["Tag"], fields["TemplateResRef"], fields["Identified"] = creatures.text(name), gff.CExoString(ref.upper()), gff.ResRef(ref), gff.Byte(1)
            return [(ref, written(fields))], f"{name}, a {kind} like {base[1]}"
        if re.match(r"(?:\d+\s+)?(?:gold|coins)\b", low):
            return self.gold(code, yard, level, files, haks, int(re.match(r"\d+", low)[0]) if re.match(r"\d", low) else 0)
        if re.match(r"gems?|jewels?", low):
            rows = [row for row in hoard.of_the_palette(tuple(haks)) if re.search(r"gems?$", row[2], re.I) and row[3] <= max(50, yard.dearest(level) // 4)]
            some = draw.sample(rows, min(GEMS, len(rows)))
            return [(row[0], None) for row in some], ", ".join(row[1] for row in some)
        if hit := re.match(rf"(?:an?|the)\s+(?P<kind>(?:[a-z]+\s+)?{PAPERS})\b\s*(?P<says>.*)", words, re.I | re.S):
            title = hit["kind"].capitalize()
            says = hit["says"].strip()
            text = f"This {hit['kind'].lower()} {re.sub(r'^(?:that|which) ', '', says)}." if re.match(r"(?:that|which)\s", says) else f"A {hit['kind'].lower()} {says}.".replace(" .", ".")
            ref = file_name(f"{title} {code}")[:16]
            return [(ref, written(plain_thing(title, ref.upper(), text, files, haks)))], f"{title.lower()}: {text}"
        if one["thing"]:  # "a silver ring": like the cheapest of its kind, with the name that the wish gives it
            its = LIKE.get(one["thing"].lower(), one["thing"].lower())
            name = re.sub(r"(?<= )(?:Of|The|An?|His|Her|My|Our|Its)(?= )", lambda hit: hit[0].lower(), re.sub(r"^(?:an?|the)\s+", "", words, flags=re.I).title())
            if rows := [row for row in hoard.of_the_palette(tuple(haks)) if re.search(rf"(?:\b|(?<=[a-z]{{3}})){its}s?\b", f"{row[1]} {row[2]}".lower()) and not re.search(r"creature|books?$", row[2], re.I)]:
                base = min([row for row in rows if re.search(rf"\b{its}s?\b", f"{row[1]} {row[2]}", re.I)] or rows, key=lambda row: row[3])  # the word ring is in "Adventuring", too
                fields, ref = load_gff(yard.get(f"{base[0]}.uti"))[0], file_name(name)[:16]
                fields["LocalizedName"], fields["Tag"], fields["TemplateResRef"], fields["Identified"] = creatures.text(name), gff.CExoString(ref.upper()), gff.ResRef(ref), gff.Byte(1)
                curse = cursed(fields, haks) if (one["look"] or "").strip().lower() == "cursed" else ""
                return [(ref, written(fields))], f"{name}, like {base[1]}{curse}"
        if hit := re.match(rf"(?:an?|the)\s+(?:[a-z]+\s+)?{keyholes.OPENS}$", words, re.I):
            tag, told = keyholes.lock(root or {}, hit["lock"], code, level, self.scripts)
            name = f"Key of the {hit['lock']}".title().replace(" Of The ", " of the ")[:32]
            ref = file_name(f"key {hit['lock']} {code}")[:16]
            fields = plain_thing(name, tag, f"It opens the {hit['lock']}.", files, haks, base=65)
            fields["TemplateResRef"] = gff.ResRef(ref)
            return [(ref, written(fields))], f"the key of the {hit['lock']}\n{told}"
        if re.match(r"(?:an?|the)\s+key$", low):  # it fits what is locked here
            ref, fields = file_name(f"key {code}")[:16], plain_thing("Key", f"KEY_{code}"[:32].upper(), "It fits a lock not far from here.", files, haks, base=65)
            return [(ref, written(fields))], "the key"
        folder = re.sub(r"^(?:an?|the)\s+", "", low).rstrip("s")
        rows = [row for row in hoard.of_the_palette(tuple(haks)) if folder in row[2].lower() and row[3] <= yard.dearest(level)]
        some = draw.sample(rows, min(3 if low.endswith("s") else 1, len(rows)))
        return [(row[0], None) for row in some], ", ".join(row[1] for row in some) or f"no {folder}: the palette has none"

    def gold(self, code, yard, level, files, haks, many=0):
        many = many or hoard.gold(yard, level, "best") * 2
        ref = file_name(f"gold {code}")[:16]
        fields = load_gff(yard.get("nw_it_gold001.uti"))[0]
        fields["StackSize"], fields["TemplateResRef"] = gff.Word(many), gff.ResRef(ref)
        fields["LocalizedName"] = creatures.text("Gold")
        return [(ref, written(fields))], f"{many} gold"


def cursed(fields, haks):
    """Who takes it can't lay it down again, and it does worse than nothing -> what to say"""
    fields["Cursed"], fields["Identified"] = gff.Byte(1), gff.Byte(0)
    item = itemeffects.Effects(fields, reckoning.Book(tuple(haks)))
    for effect in ("Decreased Attack Modifier", "Decreased AC"):  # a ring has no attack
        try:
            item.changed([{"effect": effect, "value": "-2"}])
            return f" (cursed: nobody can lay it down, {effect} -2)"
        except ValueError:
            continue
    return " (cursed: nobody can lay it down)"


def plain_thing(name, tag, text, files, haks, base=None):
    """A thing that is only there to be read or to open something: made from the first book of the palette"""
    yard = yardstick.Yard(haks)
    row = next((row for row in palette.rows("item", {}, tuple(haks)) if row["tab"] == "Standard" and any(re.search("book", part, re.I) for part in row["path"][:-1]) and yard.get(f"{row['resref'].lower()}.uti")), None)
    if not row:
        raise ValueError("The palette has no book that a letter could be made from. Nothing was changed.")
    fields = load_gff(yard.get(f"{row['resref'].lower()}.uti"))[0]
    fields["LocalizedName"], fields["Tag"], fields["Description"], fields["DescIdentified"] = creatures.text(name), gff.CExoString(tag[:32]), creatures.text(text), creatures.text(text)
    fields["PropertiesList"], fields["Plot"], fields["Identified"], fields["Cost"] = gff.List(), gff.Byte(1), gff.Byte(1), gff.Dword(0)
    fields["TemplateResRef"] = gff.ResRef(file_name(name if base is None else f"key {tag[4:]}")[:16])
    if base:
        fields["BaseItem"], fields["ModelPart1"] = gff.Int(base), gff.Byte(1)
    return fields


# ---- in a wish ----------------------------------------------------------------------------------------
LIES_IN = re.compile(rf"\bin\s+(?:an?|the)\s+(?P<lock>locked\s+)?(?P<box>{BOX}|{OTHER})\s+(?:lies?|lay|is|are|there\s+(?:is|are|lies?))\s+(?P<list>{OWNS}(?:\s*(?:,\s*(?:and\s+)?|and\s+){OWNS})*)", re.I)
LYING = re.compile(rf"(?<!\bwith )(?<!\bhas )(?P<list>{OWNS}(?:\s*(?:,\s*(?:and\s+)?|and\s+){OWNS})*)\s+(?P<state>(?:lies?|lay|is|are|rests?|waits?)(?:\s+(?:hidden|locked|kept|buried|safe))?)\s+(?:in|inside)\s+(?:an?|the)\s+(?P<lock>locked\s+)?(?P<box>{BOX}|{OTHER})\b", re.I)
HELD = re.compile(rf"\b(?:an?|the)\s+(?P<lock>locked\s+)?(?P<box>{ANY_BOX})(?:(?:{AT}|\s+(?P<by>(?:beside|near|next to)\s+(?:the|an?)\s+(?:[\w'-]+\s+){{0,2}}?[\w'-]+))\s+(?:holds?|contains?)|\s+(?:(?:in|on|under|beside|behind)\s+(?:the|an?)\s+[\w-]+\s*)?(?:with|,?\s*(?:that|which)\s+(?:holds?|contains?)|holding|full of|,?\s*in which lies?))\s+(?P<list>{OWNS}(?:\s*(?:,\s*(?:and\s+)?|and\s+){OWNS})*)", re.I)
FINDS = re.compile(rf"\b(?:the best(?:\s+(?:one|chest|loot))?|one|the last(?: one)?)\s+(?:with|beside|near|next to)\s+(?P<by>(?:the|an?)\s+[\w'-]+(?:\s+(?!holds?\b|has\b)[\w'-]+)?)\s*(?::|,|\bholds?\b|\bhas\b)\s*(?P<own>{OWNS})", re.I)
ASKED_KEY = re.compile(r"\bwhere the key is\b|\bthe key (?:of|to|for) (?:it|the chest)\b", re.I)
LEADS = re.compile(r"\b(?:leader|chief|boss|captain|master|mistress)\b", re.I)
WAYS_OUT = re.compile(r"\b(?P<what>ways? out|exits?|doors?|entrances?)\b[^.;!?]*(?:[.;:,]\s*)(?:and\s+)?(?:each|every one|all) of them (?:has|have|is|are)\s+(?P<trap>a trap|traps|trapped)(?:[^.;!?]*?\b(?P<hard>that|the one|the trap)\s+(?:of|at|by|before)\s+(?P<at>[^.;!?,]+?)\s+is\s+the hardest(?: one)?(?: to find)?)?", re.I)


ENDS = re.compile(r"\s+(?:holds?|contains?)$", re.I)
ENDS_IN = re.compile(r"\s+(?:holds?|contains?)(?=\")", re.I)
HAS_IT = re.compile(r"\b(?:with|has|have|wears?|wearing|carries|carrying)\s+(?:[\w'-]+\s+){0,3}$", re.I)  # "a knight with a sword is in a chest"
BESIDE_IT = re.compile(r"\b(?:at|beside|near|by|behind|before|next to|in front of|on|from)\s+$", re.I)  # "a guard beside the chest holds a spear"
STATE = re.compile(r"\s+(?:lies?|lay|is|are|rests?|waits?)(?:\s+(?:hidden|locked|kept|buried|safe))?$", re.I)


def quoted(words):
    return " ".join(words.replace('"', "'").replace("\\", "").split())


def named(one):
    """By which name the call for somebody makes them"""
    title = re.search(r'who="([^":\\]{2,40}):', one.how or "")
    return title[1] if title else re.sub(r"^(?:the|an?|his|her)\s+", "", one.words, flags=re.I)


VICTIM = r"(?P<who>(?:(?!(?:finds?|gets?|takes?|wins?|you|they|he|she)\b)[\w'-]+\s*){1,6}?)"
WINS = r"(?:finds?|gets?|takes?|wins?|will find|can take)"
FELLED = re.compile(rf"\b(?:who(?:so)?ever|(?:if|when|once)\s+(?:you|somebody|someone|(?:the|a)\s+players?|players))\s+(?:kills?|slays?|defeats?|beats?|fells?)\s+{VICTIM},?\s*(?:(?:you|they|he|she)\s+)?{WINS}\s+(?P<list>{SEVERAL})"
                    rf"(?:\s+(?:on|with|from)\s+{THEM}\b|\s+(?:on|in|from)\s+(?:his|her|its|their)\s+(?:body|bodies|corpses?|pockets?|bags?|belt)\b)?", re.I)
DROPS = re.compile(rf"(?P<who>(?:(?!drops?\b|leaves?\b)[\w'-]+\s+){{1,6}})(?:drops?|leaves?)\s+(?P<list>{SEVERAL})(?:\s+behind)?\s+(?:when|if|as soon as|once)\s+(?:he|she|it|they)\s+(?:dies?|falls?|(?:is|are)\s+(?:dead|defeated|killed|slain|beaten))\b", re.I)
IN_WISH = re.compile(ON_THEM.pattern.replace(r"(?:^|(?<=[.;,!?]))\s*(?:and\s+)?", r"(?:(?:^|(?<=[.;,!?\n]))\s*(?:and\s+)?)"), re.I)
HE = {"he": "him", "she": "her", "it": "it", "they": "them"}
WITH_THEM = re.compile(rf"\s+(?:with|and\s+{BEARS}|{BEARS})\s+{SEVERAL}\s+(?:on|with)\s+{THEM}\b", re.I)


def owner(words, start, some):
    """The person demand whom these words mean, or for "he" the last one before them"""
    those = [one for one in some if one.kind == "person"]
    said = {word.rstrip("s") for word in re.findall(r"[a-z]{3,}", words.lower())} - {"the", "and", "chief" if len(words.split()) > 1 else ""}
    if words.strip().lower() in HE:
        return max((one for one in those if one.start < start), key=lambda one: one.start, default=None)
    fits = lambda one: len(said & {word.rstrip("s") for word in re.findall(r"[a-z]{3,}", f"{one.words} {named(one)}".lower())})
    best = max(those, key=fits, default=None)
    return best if best is not None and fits(best) else None


def on_somebody(wish, some):
    """Who has something on them that others find when they fall: "whoever kills Gorbag finds the key of the cage and a cursed axe on him". It lay somewhere on the ground, and the key was heard by nobody"""
    for hit in (*FELLED.finditer(wish), *DROPS.finditer(wish), *IN_WISH.finditer(wish)):
        who = owner(hit["who"], hit.start("list"), some)
        if who is None:
            continue
        name = re.sub(r"\s+", " ", named(who)).strip()
        start = hit.start() if hit.re is FELLED else hit.start("list") if hit.start("who") <= who.start < hit.start("list") else hit.start("who")
        what = f"{name if name[0].isupper() else f'the {name}'} has {re.sub(r'^(?:The|An?)(?= )', lambda one: one[0].lower(), quoted(hit['list']))} on them"
        some = [one for one in some if one is who or not (start <= one.start < hit.end() and (one.kind != "person" or one.start >= hit.start("list")))]
        some = [one._replace(how=WITH_THEM.sub("", one.how)) if one.kind in ("person", "doing") else one for one in some]  # it is no part of how they look
        some.append(Demand(wish[start:hit.end()], "loot", start=start, place=who.place, how=f'grade(area="AREA", what="{what}")'))
    return some


def settles(wish, some):
    """demands.PLACED: the one call for a chest whose things are named, for the key to it, for what somebody has on them, and for a trap at each way out"""
    some = on_somebody(wish, list(some))
    lies = lambda one, start, end: one.start < end and start < one.start + len(one.words)
    level = next((hit for hit in re.finditer(r"\blevel\s+(\d+)", wish, re.I)), None)
    fit = f", for level {level[1]}" if level else ""

    def instead(start, end, one, kinds=("thing", "loot", "looks", "area", "room", "text")):
        gone = [other for other in some if other.kind in kinds and lies(other, start, end)]
        some[:] = [other for other in some if other not in gone] + [one._replace(place=next((other.place for other in gone if other.place), one.place))]
    for hit in (*(hit for hit in HELD.finditer(wish) if not BESIDE_IT.search(wish[:hit.start()])), *LIES_IN.finditer(wish), *(hit for hit in LYING.finditer(wish) if not HAS_IT.search(wish[:hit.start()]))):
        by = hit["by"] if "by" in hit.re.groupindex else None
        if by and OWN_ONE.fullmatch(hit["list"]):
            continue  # below
        if by:  # "beside the fire holds" is no place
            some = [one._replace(words=ENDS.sub("", one.words), how=ENDS_IN.sub("", one.how)) if one.kind == "thing" and lies(one, hit.start("box"), hit.end("by") + 2) else one for one in some]
        by = f" {quoted(by)}" if by else ""
        what = f"{'a' if hit['lock'] or hit['box'][0].lower() not in 'aeiou' else 'an'} {(hit['lock'] or '').lower()}{hit['box'].lower()}{by} holds {re.sub(r'^(?:The|An?)(?= )', lambda one: one[0].lower(), quoted(hit['list']))}"
        who = next((named(one) for one in some if one.kind == "person" and LEADS.search(named(one))), "") if hit["lock"] and ASKED_KEY.search(wish) else ""
        key = KEY.search(wish, hit.end()) if hit["lock"] and not who else None
        his = key and len(re.findall(r"[.;!?]", wish[hit.end():key.start("who")])) < 2 and next((one for one in some if one.kind == "person" and set(re.findall(r"[a-z]{3,}", key["who"].lower())) - {"the"} <= set(re.findall(r"[a-z]{3,}", f"{one.words} {named(one)}".lower()))), None)
        who = re.sub(r"^the\s+", "", key["who"].strip(), flags=re.I) if his else who
        box = next((one for one in some if one.kind == "thing" and one.start <= hit.end("box") and lies(one, *hit.span("box"))), None)
        if not box and not re.fullmatch(BOX, hit["box"], re.I):  # "a box" is a part of many words, and alone it was heard by nobody
            its = naming.singular(hit["box"].lower())
            box = Demand(hit["box"], "thing", start=hit.start("box"), place=next((one.place for one in reversed(some) if one.place and one.start <= hit.start()), ""), how=f'furnish(area="AREA", what="a {its}")\nmake_thing(what="a {its}", area="AREA")')
            some.append(box)
        till = hit.end("state") if "state" in hit.re.groupindex else hit.end("list")
        within = [(hit.start("list") + one.start(), hit.start("list") + one.end()) for one in re.finditer(THINGS, hit["list"], re.I) if one["goods"]]
        some[:] = [one for one in some if not (one.kind == "" and lies(one, *hit.span("box")))]
        some[:] = [one for one in some if not (one.kind in ("person", "doing", "") and any(a <= one.start < b for a, b in within))]  # "three wolf hides" are no wolves
        its = hit["box"].lower() if not re.fullmatch(BOX, hit["box"], re.I) else ""
        instead(hit.start("list"), till, Demand(wish[hit.start("list"):till], "loot", start=hit.start("list"), place=box.place if box else "", how=f'grade(area="AREA", what="{what}{f"; {who} has the key" if his and who[0].isupper() else f"; the {who.lower()} has the key" if who else ""}")' + ("" if who else f'\nfurnish(area="AREA", what="a {its.split()[-1] if its else "chest"}"), then grade(area="AREA", what="{what.replace(f"{by} holds", " holds") if its else re.sub(rf"{BOX}{re.escape(by)} holds", "chest holds", what)}{fit or ", for level 3"}")')))
        if his:
            start, end = key.start("who"), key.end()
            some[:] = [one for one in some if not (one.kind in ("doing", "looks", "thing", "loot") and start <= one.start < end)]
            some.append(some[-1]._replace(words=wish[start:end], start=start, place=his.place, how=f'grade(area="AREA", what="{what}; {who if who[0].isupper() else f"the {who.lower()}"} has the key")'))
    for hit in [*FINDS.finditer(wish), *(hit for hit in HOLDS.finditer(wish) if hit["by"] and OWN_ONE.fullmatch(hit["list"]))]:
        own = "own" if "own" in hit.re.groupindex else "list"
        by = re.sub(r"^(?:the|an?)\s+", "", hit["by"], flags=re.I)
        who = next((one for one in some if one.kind == "person" and re.search(rf"\b{re.escape(by.split()[-1])}", one.words, re.I)), None)
        name = named(who).lower() if who else by.lower()
        chest = f'furnish(area="AREA", what="a chest", where="beside the {name}")'
        some[:] = [one for one in some if not (one.kind == "thing" and one.about and lies(one, hit.start(), hit.start(own)))]  # "beside the troll holds"
        instead(*hit.span(own), Demand(hit[own], "loot", start=hit.start(own), place=who.place if who else "", how=f'{chest}, then grade(area="AREA", what="a chest beside the {name} holds {quoted(hit[own])}")'))
        if own == "list":  # "the troll holds a sword" is about the chest beside it
            some[:] = [one._replace(how=chest) if one.kind == "thing" and lies(one, *hit.span("box")) else one._replace(how=re.sub(r"\s+(?:holds?|has|with|contains?)\s[^\"]*", "", one.how)) if one is who else one for one in some]
        some[:] = [one._replace(place=who.place) if who and who.place and one.kind == "loot" and lies(one, hit.start(), hit.start("by")) else one for one in some]
    for hit in WAYS_OUT.finditer(wish):
        start = max(wish.rfind(mark, 0, hit.start("trap")) + 1 for mark in ".;!?:,\n")
        clause = quoted(wish[start:next((k for k in range(hit.end(), len(wish)) if wish[k] in ".;!?\n"), len(wish)) + 1])
        some = [one._replace(how=one.how.replace(clause, "").replace('="  ', '="').replace('=" ', '="')) if one.kind in ("loot", "trap") and clause in one.how else one for one in some]  # one call is enough for them
        many = next((one.many for one in some if one.kind in ("way", "area") and one.start <= hit.start("what") < one.end), 0) or demands.number(wish[max(0, hit.start() - 12):hit.start("what")] + " x", "x")
        those = {one.place for one in some if one.kind == "area" and one.place}
        home = min((one for one in some if one.kind == "area" and one.place), key=lambda one: one.start, default=None)
        hard = next((one.place for one in some if one.kind == "area" and hit["at"] and home and one.place != home.place and set(re.findall(r"[a-z]{4,}", hit["at"].lower())) & set(re.findall(r"[a-z]{4,}", one.words.lower()))), "")
        end = f", and the one before the {hard.lower()} is the hardest to find" if hard and len(those) > 1 else ""
        instead(*hit.span("trap"), Demand(hit["trap"], "trap", max(2, many), start=hit.start("trap"), place=home.place if home else "", how=f'grade(area="AREA", what="a trap before each way out{fit}{end}")'), ("trap",))
        some[:] = [one for one in some if not (one.kind in ("loot", "trap", "") and hit["hard"] and lies(one, hit.start("hard"), hit.end()))]
        if end:
            some.append(Demand(wish[hit.start("hard"):hit.end()], "trap", start=hit.start("hard"), place=home.place, how=f'grade(area="AREA", what="the one before the {hard.lower()} is the hardest to find")'))
    return for_a_level(wish, each_its_own(wish, some, fit))


def for_a_level(wish, some):
    """Traps and loot need a level. A call that names none gets that of the wish. A wish without one, and has nobody to fight, gets those for level 3 when the first call finds none: the user sees it in the preview. And where no trap of that kind is so easy, any trap is better than none"""
    out, level = [], its[1] if (its := re.search(r"\blevels?\s+(\d+)", wish, re.I)) else 3
    for one in some:
        if one.kind in ("loot", "trap") and not on_them(one) and (hit := re.match(r'grade\(area="AREA", what="([^"]*)"\)$', one.how)) and not re.search(r"\blevels?\s+\d", hit[1], re.I):
            easy = f"{'a trap' if one.kind == 'trap' and one.many < 2 else hit[1].rstrip(' .;,')}, for level {level}"
            one = one._replace(how=f'{one.how}\ngrade(area="AREA", what="{easy}")')
        out.append(one)
    return out


def each_its_own(wish, some, fit):
    """Six traps on the second level are not six on the first one, too: in the call for a place stands only what is said of it, and for which level"""
    said = [part.strip() for part in re.split(r"(?<=[.;!?])\s+|\n", wish)]
    spots = [(at := wish.index(part), at + len(part), quoted(part)) for part in said if part]
    of = {}
    for one in some:
        if one.kind in ("loot", "trap"):
            of.setdefault(next((text for a, b, text in spots if a <= one.start < b), ""), set()).add(one.place)
    if len(set().union(*of.values())) < 2:
        return some
    out = []
    for one in some:
        if one.kind in ("loot", "trap") and (hit := re.match(r'grade\(area="AREA", what="([^"]*)"\)', one.how)):
            left = " ".join(text for _, _, text in spots if text in hit[1] and (one.place in of.get(text, ()) or text not in of))
            if left and left != hit[1]:
                left = left.rstrip(" .;,") + (fit if not re.search(r"\blevel\s+\d", left, re.I) else "")
                one = one._replace(how=one.how.replace(hit[1], left, 1))
        out.append(one)
    return out


def on_them(demand):
    """The sentence of a call that gives somebody what they have on them, taken apart, or None"""
    hit = re.search(r'what="([^"]* on them)"', demand.how or "")
    return hit and ON_THEM.fullmatch(hit[1])


def whose(demand):
    """Whether only this file can tell if a demand came true"""
    return demand.kind == "loot" and bool(on_them(demand) or not re.search(r"\bown\b", demand.words, re.I) and LISTED.fullmatch(STATE.sub("", demand.words)) or KEY.fullmatch(demand.words)) or demand.kind == "trap" and (bool(re.search(r"\bhardest\b", demand.words, re.I)) or "a trap before each way out" in demand.how)


def guarded(roots):
    """How many doors and ways out have a trap on them or before them"""
    out = 0
    for root in roots:
        traps = [yardstick.spot(one) for key in ("TriggerList", "Door List", "Placeable List") for one in root.get(key) or () if int(one.get("TrapFlag", 0))]
        ways = [yardstick.spot(one) for one in root.get("Door List") or () if str(one.get("LinkedTo", "")) or int(one.get("Locked", 0))]
        out += sum(any(math.dist(way, trap) <= AT_IT for trap in traps) for way in ways)
    return out


def lacking(words, lying):
    """What of these things is in none of these names, in small letters"""
    out = []
    for one in re.finditer(THINGS, words, re.I):
        if one["goods"]:
            out += filter(None, [inchests.lacks(one[0], lying)])
            continue
        want = one["name"] or re.sub(r"^(?:an?|the)\s+", "", one[0].lower()).split()[0].rstrip("s")
        if re.match(r"\d", one[0]):
            want = "gold"
        elif re.search(rf"\b{OPENS}$", one[0], re.I):
            want = "key"
        elif one["thing"] or re.match(rf"(?:an?|the)\s+(?:[a-z]+\s+)?{PAPERS}\b", one[0], re.I):
            want = one["thing"] or re.search(PAPERS, one[0], re.I)[0]
        if want in ("gem", "jewel"):  # the palette calls each by its own name
            there = any(re.search(r"\bgem|_gem|it_gem|jewel", text) for text in lying)
        else:
            there = any(want.lower() in text or want.startswith("coin") and "gold" in text for text in lying)
        out += [] if there else [want]
    return out


def held(hit, files, roots):
    """Whether they have it on them, so that it stays behind when they fall, and whether a key fits what it is for"""
    those = [one for root in roots for one in spoken_of(root, hit["who"])]
    if not those:
        return MISSING, "nobody of that name is there"
    opens = {str(its.get("KeyName", "")).lower() for root in roots for part in ("Placeable List", "Door List") for its in root.get(part) or () if int(its.get("Locked", 0))} - {""}
    why = ""
    for one in those:
        having = [(ref, demands.opened(files[f"{ref}.uti"]) if f"{ref}.uti" in files else item) for item in one.get("ItemList") or () if int(item.get("Dropable", 0)) for ref in [str(item.get("InventoryRes") or item.get("TemplateResRef") or "").lower()]]
        lacks = lacking(hit["list"], [f"{creatures.called(fields)} {ref}".lower() for ref, fields in having])
        if not lacks and (not re.search(OPENS, hit["list"], re.I) or opens & {str(fields.get("Tag", "")).lower() for _, fields in having}):
            return THERE, ""
        why = why or (f"{creatures.called(one)} doesn't have {', '.join(lacks)}" if lacks else "the key fits nothing that is locked")
    return MISSING, why


def checks(demand, files, areas):
    """demands.CHECKS: whether what is named lies in a chest, whether each way out has its trap, and whether one trap is harder to find than all others"""
    if not whose(demand):
        return None
    roots = [demands.opened(files[f"{area}.git"]) for area in areas if f"{area}.git" in files]
    if demand.kind == "trap" and re.search(r"\bhardest\b", demand.words, re.I):
        every = sorted((int(one.get("TrapDetectDC", 0)) for root in roots for key in ("TriggerList", "Door List", "Placeable List") for one in root.get(key) or () if int(one.get("TrapFlag", 0))), reverse=True)
        return (THERE, "") if len(every) > 1 and every[0] > every[1] else (MISSING, "no trap is harder to find than all others")
    if demand.kind == "trap":
        have = guarded(roots)
        return (THERE, "") if have >= demand.many else (MISSING, f"{have} of {demand.many} ways out have a trap before them")
    if hit := on_them(demand):
        return held(hit, files, roots)
    if key := KEY.fullmatch(demand.words):
        those = [(root, one) for root in roots for one in spoken_of(root, key["who"])]
        opens = {str(one.get("KeyName", "")).lower() for root in roots for one in root.get("Placeable List") or () if int(one.get("Locked", 0))} - {""}
        tags = lambda one: {str(demands.opened(files[f"{ref}.uti"]).get("Tag", "")).lower() for item in one.get("ItemList") or () if f"{(ref := str(item.get('InventoryRes') or item.get('TemplateResRef') or '').lower())}.uti" in files}
        return (THERE, "") if any(tags(one) & opens for _, one in those) else (MISSING, "the key to the chest is missing" if those else "nobody of that name is there")
    lying = []
    for root in roots:
        for thing in [*(root.get("List") or ()), *(thing for one in root.get("Placeable List") or () if yardstick.opened(one) for thing in one.get("ItemList") or ())]:  # on the ground, too
            ref = str(thing.get("InventoryRes") or thing.get("TemplateResRef") or "").lower()
            fields = demands.opened(files[f"{ref}.uti"]) if f"{ref}.uti" in files else thing
            lying.append(f"{creatures.called(fields)} {ref}".lower())
    lacks = lacking(demand.words, lying)
    return (THERE, "") if not lacks else (MISSING, f"no chest holds {', '.join(lacks)}")
