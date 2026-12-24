"""Sounds by words, and whatever somebody means by one: the game's own, by the names in its palette, its tables and its files; those that are made here; free ones from the
internet, see online.py; and files of the user"""
import array
import functools
import json
import re
import struct
import time
from collections import defaultdict, namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import allowed  # noqa: F401  finds the game before nwn.environ
from nwn import environ

import hakbox
import noises
import online
import palette
import settings
import voices
import wavebox
from terrain import found_file, load_gff
from tilebook import base as game

# What the beginning of a name says. The rest of it is taken apart into the words below
BEGINS = {"as_an": "animal", "al_an": "animal", "as_pl": "people", "al_pl": "people", "as_cv": "", "al_cv": "", "as_dr": "door", "as_na": "", "al_na": "", "as_wt": "weather", "al_wt": "weather", "as_mg": "magic",
          "al_mg": "magic", "as_hr": "scary", "al_hr": "scary", "as_sw": "", "cb_ht": "hit combat", "cb_sw": "swing whoosh combat", "cb_sh": "shot flies", "cb_bu": "breaks", "cb_pa": "parry blade combat", "it": "item",
          "fs": "footstep walk", "gui": "button menu", "sim": "spell magic impact", "sco": "spell magic conjure", "sca": "spell magic cast", "sff": "spell magic burst", "sdr": "spell magic lasting", "spr": "spell magic flies",
          "sps": "spell magic area", "sar": "spell magic", "scm": "spell magic hit", "bf": "body falls", "jst": "joust", "mus": "music short"}
# Pieces of names -> what they mean. The longest that fits is taken
PIECES = {"woodlg": "wood large", "woodmd": "wood", "woodmed": "wood", "woodsm": "wood small", "wood": "wood", "metl": "metal", "metal": "metal", "met": "metal", "ston": "stone", "stone": "stone", "op": "opens", "cl": "closes",
          "lk": "locked", "locked": "locked", "prtcl": "portcullis closes", "prtop": "portcullis opens", "vlg": "very large", "lg": "large", "med": "medium", "md": "medium", "sml": "small", "sm": "small", "dr": "", "flap": "flaps wings",
          "gust": "wind gust", "guts": "wind gust", "thunder": "thunder", "ds": "far", "strng": "strong", "cavrn": "cave", "forst": "forest", "grass": "grass", "chasm": "chasm", "draft": "wind draft",
          "atk": "attack", "bat": "battle cry", "dead": "death", "hit": "hurt", "slct": "selected", "selct": "selected", "sel": "selected", "yes": "yes", "no": "no", "glass": "glass", "creak": "creaks", "beam": "beam", "bell": "bell",
          "ship": "ship", "tower": "tower", "branchsnp": "branch snaps", "bush": "bush", "move": "moves", "drip": "drips water", "fire": "fire", "smldr": "smolders", "bowl": "bowl", "camp": "campfire", "pit": "pit", "pot": "pot",
          "torch": "torch", "furnace": "furnace", "mill": "mill", "wheel": "wheel", "fountain": "fountain water", "lava": "lava", "stream": "stream water", "cv": "cave", "grate": "grate", "gyser": "geyser", "pillr": "pillar",
          "pool": "pool", "chest": "chest", "crate": "crate", "drawer": "drawer", "cloth": "cloth", "clothl": "cloth", "horn": "horn", "lever": "lever switch", "generic": "", "chain": "chain rattles", "gem": "gem", "coins": "coins gold money", "armor": "armor",
          "leather": "leather", "plate": "plate", "blade": "blade sword", "blunt": "blunt mace", "arrow": "arrow", "crys": "crystal", "leth": "leather", "plat": "plate", "chan": "chain", "potion": "potion", "drink": "drink",
          "scream": "scream", "laugh": "laugh", "whisper": "whisper", "ghost": "ghost", "moan": "moan", "wolf": "wolf", "howl": "howl", "bear": "bear", "bird": "bird", "bats": "bats", "crow": "crow caws", "owl": "owl hoots",
          "cat": "cat meow", "dog": "dog barks", "rat": "rat squeaks", "pick": "lock picked", "lock": "lock", "fail": "fails", "open": "opens", "close": "closes", "break": "breaks", "brk": "breaks", "tele": "teleport", "portal": "portal",
          "soft": "soft", "hard": "hard", "horse": "horse", "hoof": "hoof", "dirt": "dirt", "snow": "snow", "snw": "snow", "snd": "sand", "sand": "sand", "carpt": "carpet", "pudle": "puddle", "water": "water", "squish": "squishy",
          "rain": "rain", "hv": "heavy", "lt": "light", "bubble": "bubbles", "cauldron": "cauldron bubbles", "crystal": "crystal", "evil": "evil", "good": "good", "ic": "ice", "ice": "ice", "holy": "holy", "elec": "lightning electric",
          "acid": "acid", "cold": "cold ice", "sonc": "sonic", "mind": "mind", "natr": "nature", "gong": "gong", "hammer": "hammer smithy", "saw": "saw", "shovel": "shovel", "steam": "steam hisses", "bongo": "drum", "tabla": "drum",
          "f": "woman", "m": "man", "grp": "group crowd", "tavern": "tavern", "market": "market"}
# Words for the same: who says one of them may mean the others
ALIKE = [line.split() for line in """creak squeak groan
door gate portal
thunder storm lightning
howl wail
growl snarl grunt
roar growl
scream shriek yell cry
whisper murmur mutter
laugh giggle cackle
fire flame burn crackle campfire fireplace bonfire
stream river brook creek
drip drop
waterfall cascade
wind gust breeze draft
rain rainstorm
sea ocean surf wave
bird songbird chirp tweet
crow raven caw
cricket insect bug
bee wasp buzz
wolf hound
dog bark
horse neigh gallop hoof
chicken hen rooster cluck
bell gong chime ring
hammer smithy anvil forge blacksmith
rattle jingle clank
metal iron steel
wood wooden timber
stone rock rubble gravel
glass bottle
break smash shatter crash crack
crumble collapse rubble
magic spell arcane magical
teleport portal vanish
crowd people group mob
tavern inn pub
drum bongo tabla
horn trumpet fanfare
ghost spirit spooky eerie scary haunted
footstep step walk
sword blade
hit punch blow thud impact
explosion explode boom blast burst
lever switch click
chest box lid trunk
lock locked unlock
coin gold money
mill windmill
steam hiss
bubble boil simmer
heartbeat heart
far distant
sheep goat
pig boar
cave cavern underground tunnel
splash plunge""".splitlines()]
LITTLE = {"a", "an", "the", "of", "in", "on", "at", "and", "or", "to", "with", "sound", "noise", "sounds", "noises", "some", "from", "for", "is", "it", "that", "very", "like", "my", "his", "her", "one", "now", "then", "being"}
KINDS = ("game", "made", "online")
MANY, OLD = 8, 45 * 24 * 3600  # so many are fetched for one search; and seconds that something found and not used is kept


def stem(word):
    """creaking, creaks, creaky and creaked are the same"""
    word = word.lower()
    for ending in ("ings", "ing", "ies", "ed", "es", "s", "y"):
        if word.endswith(ending) and len(word) - len(ending) >= (2 if ending == "ies" else 3):
            word = word[:-len(ending)] + ("y" if ending == "ies" else "")
            break
    return word[:-1] if len(word) > 3 and (word.endswith("e") or word[-1] == word[-2]) else word


SAME = defaultdict(set)
for _line in ALIKE:
    for _word in _line:
        SAME[stem(_word)] |= {stem(other) for other in _line}


def words_of(text):
    return [stem(word) for word in re.findall(r"[a-z]+", str(text).lower()) if word not in LITTLE and len(word) > 1]


def taken_apart(name):
    """as_dr_woodlgop1 -> "door wood large opens" """
    begin = next((b for b in sorted(BEGINS, key=len, reverse=True) if name.startswith(f"{b}_")), None)
    out, rest = [BEGINS[begin]] if begin else [], re.sub(r"[\d_.]+", " ", re.sub(r"^x[0-2]|(?<=_)x[0-2]", "", name[len(begin) + 1:] if begin else name))
    for piece in rest.split():
        while piece:
            hit = next((piece[:n] for n in range(len(piece), 0, -1) if piece[:n] in PIECES and (n > 1 or n == len(piece))), None)
            if hit is None:  # the letters up to something known are a word of their own
                far = next((n for n in range(3, len(piece)) if any(piece[n:].startswith(p) for p in PIECES if len(p) > 1)), len(piece))
                out.append(piece[:far])
                piece = piece[far:]
            else:
                out.append(PIECES[hit])
                piece = piece[len(hit):]
    return " ".join(filter(None, out))


@functools.lru_cache(1)
def lying():
    """{name: path} of the long sounds and the music, which lie in folders of their own"""
    try:
        root = Path(environ.get_install_directory()) / "data"
        return {path.stem.lower(): path for folder in ("amb", "mus") for path in sorted((root / folder).glob("*")) if path.suffix.lower() in (".wav", ".bmu")}
    except (OSError, ValueError):
        return {}


def data_of(name, haks=()):
    """The file of a sound with this name, from the haks or the game, or None"""
    name = str(name).lower().removesuffix(".wav")
    if name in lying():
        return lying()[name].read_bytes()
    try:
        return found_file(f"{name}.wav", haks)[0] if re.fullmatch(r"[\w.]{1,16}", name) else None
    except ValueError:
        return None


@functools.lru_cache(1)
def music():
    """[(row of ambientmusic.2da, its title, its file)]"""
    table = hakbox.read_table("ambientmusic", ())[0]
    say, file = table.column("Description"), table.column("Resource")
    return [(n, palette.text_of(int(row[say])) if str(row[say] or "").isdigit() else row[file], str(row[file]).lower()) for n, row in enumerate(table.rows) if row[file]]


@functools.lru_cache(1)
def of_the_game():
    """{name without its number: (a title, {word: how sure it is}, [the names])} of everything but the voices of the campaigns"""
    files, heads, titles, sure = game(), defaultdict(list), {}, defaultdict(dict)

    def tell(name, text, much):
        for word in words_of(text):
            sure[name][word] = max(much, sure[name].get(word, 0))
    for name in sorted({*(n[:-4] for n in files if n.endswith(".wav") and not n.startswith("vs_")), *(n for n, path in lying().items() if path.suffix.lower() == ".wav")}):
        head = re.sub(r"[\d.]+$", "", name)
        heads[head].append(name)
        tell(head, taken_apart(name), 0.8)
    for row in palette.rows("sound", {}, ()):  # each name there stands for the files it plays
        data = files.get(f"{row['resref'].lower()}.uts")
        used = {re.sub(r"[\d.]+$", "", str(one["Sound"]).lower()) for one in load_gff(data)[0].get("Sounds", ())} if data else ()
        for head in used:
            if head in heads:
                title = re.sub(r"\s*\((?:new|old)\)$", "", row["path"][-1])
                titles.setdefault(head, title)
                tell(head, title, 1.0 if len(used) == 1 else 0.7)
                tell(head, " ".join(row["path"][:-1]), 0.4)
    long = hakbox.read_table("ambientsound", ())[0]
    for row in long.rows:
        head, number = re.sub(r"[\d.]+$", "", str(row[long.column("Resource")] or "").lower()), str(row[long.column("Description")] or "")
        if head in heads and number.isdigit():
            title = palette.text_of(int(number))
            titles.setdefault(head, title)
            tell(head, title, 0.9)
    sets = hakbox.read_table("soundset", ())[0]
    for row in sets.rows:
        code, label = str(row[sets.column("RESREF")] or "").lower(), str(row[sets.column("LABEL")] or "")
        if code.startswith("c_") and f"{code}.ssf" in files:
            for entry, (name, _) in voices.read_set(files[f"{code}.ssf"]).items():
                head, kind = re.sub(r"[\d.]+$", "", name), next((k for k, numbers in voices.KINDS.items() if entry in numbers), "")
                if head in heads and kind:
                    beast = re.sub(r"(?<=[a-z])(?=[A-Z])|_", " ", label)
                    titles.setdefault(head, f"{beast}, {kind}")
                    tell(head, f"{beast} {kind} creature", 0.9)
    looks = hakbox.read_table("visualeffects", ())[0]
    for row in looks.rows:
        label = re.sub(r"^(VFX|FNF|IMP|DUR|COM|BEAM|EYES)_|_", " ", str(row[looks.column("Label")] or ""))
        for column in ("SoundImpact", "SoundDuration", "SoundCessastion"):
            head = re.sub(r"[\d.]+$", "", str(row[looks.column(column)] or "").lower())
            if head in heads:
                tell(head, label, 0.6)
    return {head: (titles.get(head) or taken_apart(names[0]), sure[head], names) for head, names in heads.items()}


@functools.lru_cache(1)
def vocabulary():
    """All words that say something about a sound that is there"""
    known = {word for _, sure, _ in of_the_game().values() for word in sure} | {word for name, words in HERE.items() for word in (stem(name), *words_of(words))}
    return known | {word for word, others in SAME.items() if others & known}


def sorted_out(text, fillers=()):
    """-> ([the words that name a sound], [those that nothing is known for])"""
    words = [word for word in dict.fromkeys(re.findall(r"[a-z]+", text.lower())) if len(word) > 1 and word not in LITTLE and word not in fillers]
    return [word for word in words if stem(word) in vocabulary()], [word for word in words if stem(word) not in vocabulary()]


def endless(what):
    """Whether a sound goes on without end when it is played over and over"""
    name = str(what).lower().removesuffix(".wav")
    if name in HERE:
        return name in noises.KINDS and noises.KINDS[name][2]
    if number := re.fullmatch(r"\d+", name):
        row = shelf.get(int(name))
        return bool(row) and ("evenly" in row["like"] or float(row["like"].split()[0]) > 12 and len(row["takes"]) < 2)
    return name.startswith("al_") or name in lying()


def chosen(text, loop=None):
    """What fits best, if nobody listened: ([what taken() takes, all variants of it], does it go on without end, [the words that say nothing about it]), or ([], None, []).
    loop: whether it shall"""
    wanted, first = words_of(text), settings.of("sounds")
    much = lambda sure, name, more: (fits(wanted, sure), fits(wanted, sure) + (0.25 if loop is not None and endless(name) == loop else 0) + more)
    hits = [(*much(sure, names[0], 0.1 if head.startswith(("as_", "al_")) else 0), names, sure) for head, (_, sure, names) in of_the_game().items()]
    here = {name: {**dict.fromkeys(words_of(words), 0.8), stem(name): 1.0} for name, words in HERE.items()}
    hits += [(*much(sure, name, 0.3 if first == "made" else -0.05), [name], sure) for name, sure in here.items()]
    hits += [(1, 3, [str(row["number"])], dict.fromkeys(wanted, 1)) for row in shelf.before(asked_for(text))[:1] if first == "online"]
    fit, _, names, sure = max((hit for hit in hits if hit[0] >= 0.45), key=lambda hit: hit[1], default=(0, 0, [], {}))
    missed = [word for word in re.findall(r"[a-z]+", text.lower()) if word not in LITTLE and len(word) > 1 and not fits([stem(word)], sure)]
    return (names[:8], endless(names[0]), missed) if names else ([], None, [])


def fits(wanted, sure):
    """How well something fits to the words, from 0 to 1"""
    return sum(max([sure.get(word, 0), *(0.75 * sure.get(other, 0) for other in SAME.get(word, ()))]) for word in wanted) / len(wanted) if wanted else 0


def in_the_game(text, most=6):
    """[(title, [names], does it fit all words)], the best first"""
    wanted = words_of(text)
    hits = [(fits(wanted, sure), title, names) for title, sure, names in of_the_game().values()]
    best = max((hit[0] for hit in hits), default=0)
    hits = sorted((hit for hit in hits if hit[0] > max(0.3, best * 0.7)), key=lambda hit: (-round(hit[0], 2), len(hit[1]), hit[1]))
    return [(title, names, much > 0.55) for much, title, names in hits[:most]]


HERE = {**{name: words for name, words in (("growl", "growls beast animal wolf bear monster"), ("roar", "roars beast lion dragon monster bear"), ("grunt", "grunts ogre orc pig troll"),
                                          ("screech", "screeches harpy bird bat monster shriek"), ("hiss", "hisses snake lizard spider"), ("moan", "moans zombie ghost undead"),
                                          ("squeal", "squeals rat pig goblin"), ("rumble", "rumbles golem elemental stone earth giant"), ("chitter", "chitters insect beetle spider"))},
        **{name: words for name, (_, words, _) in noises.KINDS.items()}}  # what is made here, and what else it could be called


def made_here(text, most=3):
    """[(name, does it go on without end)] of those that fit"""
    wanted = words_of(text)
    hits = [(fits(wanted, {**dict.fromkeys(words_of(words), 0.8), stem(name): 1.0}), name) for name, words in HERE.items()]
    return [(name, name in noises.KINDS and noises.KINDS[name][2]) for much, name in sorted(hits, key=lambda hit: -hit[0]) if much > 0.45][:most]


def own(name, seed="", large=1.0):
    """The .wav of a sound that is made here"""
    if name in voices.VOICES:
        return voices.made(name, seed, large)
    return wavebox.written(wavebox.Sound(noises.RATE, array.array("h", (round(v * 32767) for v in noises.made(name, seed, large)))))


# ---- what somebody means ----------------------------------------------------------
Taken = namedtuple("Taken", "data name said credit")  # data: None if the game has it under this name. credit: who has to be named, or ""


def taken(what, seed="", large=1.0, loop=False, haks=(), most=20.0):
    """The sound that is meant: the number of one that was found (14, or 14.2 for its second part), a name of the game, one that is made here, or a file"""
    text = str(what).strip()
    name = text.lower().removesuffix(".wav")
    if number := re.fullmatch(r"(?:(?:sound|number|nr\.?|no\.?)\s*)?#?(\d+)(?:\.(\d))?", name):
        row, part = shelf.get(int(number[1])), int(number[2] or 0)
        if not row or not shelf.path(row).is_file() or part > len(row["takes"]):
            raise ValueError(f"There is no sound {text}. find_sounds gives the numbers." if not row or part == 0 else f"Sound {row['number']} has {len(row['takes'])} parts")
        sound = wavebox.read(shelf.path(row).read_bytes())
        sound = wavebox.fitted(wavebox.part(sound, *row["takes"][part - 1]) if part else sound, most, loop, None)
        shelf.used(row["number"])
        return Taken(wavebox.written(sound), "", f"{row['name']!r} by {row['by']}" + (f", part {part}" if part else ""),
                     f"{row['name']!r} by {row['by']} | {row['license']} | {row['page']} | one channel, cut to length")
    if name in HERE:
        return Taken(own(name, seed or name, large), "", f"a {name} made here", "")
    if data_of(name, haks) is not None:
        return Taken(None, name, name, "")
    if path := allowed.file(text):
        return Taken(from_file(path, most, loop), "", path.name, "")
    raise ValueError(f"{text!r} is no number of find_sounds, no sound of the game, no file and nothing that is made here ({', '.join(HERE)})")


def from_file(path, most=20.0, loop=False):
    """A sound of the user as the game wants it, as loud as it is"""
    path = allowed.opened(path)
    data = path.read_bytes()
    try:
        return wavebox.written(wavebox.fitted(wavebox.read(data), most, loop, None))
    except wavebox.NoSound as error:
        if path.suffix.lower() == ".mp3" or data[:8] == wavebox.MARK:  # the game reads these by itself
            return wavebox.MARK + data.removeprefix(wavebox.MARK)
        raise ValueError(f"{path.name}: {error}") from None


def set_of(name, haks=()):
    """The entries of a sound set, see voices.read_set"""
    try:
        return voices.read_set(found_file(f"{name.lower()}.ssf", haks)[0]) if name else {}
    except ValueError:
        return {}


def sound_set(code, wanted, donor=None, large=1.0, haks=()):
    """wanted {"attack": [14, "growl"], "death": "C:/a.wav"}; donor: the entries of another set for all others -> ({file: bytes}, [what was made])"""
    entries, files, said, credits = dict(donor or {}), {}, [], []
    for kind, given in wanted.items():
        if kind not in voices.KINDS:
            raise ValueError(f"No sound {kind!r}. There are: {', '.join(voices.KINDS)}; and like: another creature for all others")
        given = list(given) if isinstance(given, (list, tuple)) else [given]
        if not given or len(given) > len(voices.KINDS[kind]):
            raise ValueError(f"{kind} takes 1 to {len(voices.KINDS[kind])} sounds")
        names = []
        for n, what in enumerate(given, 1):
            name = f"{code[:16 - len(voices.SHORT[kind]) - 2]}_{voices.SHORT[kind]}{n}"
            one = taken(what, name, large, haks=haks, most=6.0)
            if one.data:
                files[f"{name}.wav"] = one.data
                credits += [f"{name}.wav | {one.credit}"] if one.credit else []
            names.append(one.name or name)
            said.append(f"{kind}: {one.said}")
        for n, entry in enumerate(voices.KINDS[kind]):
            entries[entry] = names[n % len(names)], 0xFFFFFFFF
    files[f"{code}.ssf"] = voices.write_set(entries)
    return files | credited(credits), said


def goes_online(words, where=""):
    """Whether find() would have to ask on the internet"""
    return (where == "online" or not where and settings.of("sounds") == "online") and settings.of("sounds") != "offline" and not shelf.before(asked_for(words))


def asked_for(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def find(text, where="", haks=()):
    """-> ([what fits, as rows for the page], [what to say]). Row: take: what a tool gets, name, from, like, data, wave, loop, parts of this file, variants: names of others like it"""
    first, said, rows = settings.of("sounds"), [], []
    places = [where] if where else {"game": ["game", "made"], "made": ["made", "game"], "online": ["online", "game", "made"], "offline": ["game", "made"]}[first]
    if where == "online" and first == "offline":
        raise ValueError("The user wants no sounds from the internet (settings.txt, sounds: offline). They can change that, or tell you: prefer('sounds', 'game')")
    for place in places:
        if place == "game":
            for title, names, whole in in_the_game(text):
                if data := data_of(names[0], haks):
                    rows.append({"take": names[0], "name": title, "from": "the game's own", "data": data, "near": not whole, "variants": names if len(names) > 1 else []})
        elif place == "made":
            for name, loop in made_here(text):
                rows.append({"take": name, "name": name.capitalize(), "from": "made here", "data": own(name), "loop": loop})
        else:
            try:
                found = shelf.search(text)
            except (PermissionError, ConnectionError) as err:
                said.append(str(err))
                continue
            for row in found:
                rows.append({"take": str(row["number"]), "name": row["name"], "from": f"by {row['by']}, {row['license']}, {row['from']}", "data": shelf.path(row).read_bytes(), "like": row["like"], "parts": row["takes"]})
            if online.left.get("Openverse", 99) < 4:
                said.append(f"Without an account only {online.left['Openverse']} more searches on the internet are allowed today. Those done before are free.")
    for row in rows:
        try:
            sound = wavebox.read(row["data"])
        except ValueError:
            continue
        row |= {"wave": wavebox.shape(sound), "like": row.get("like") or wavebox.about(sound)}
    rows = [row for row in rows if "wave" in row]
    return rows, said


def credited(lines):
    """The list of authors for a hak, or nothing"""
    return {hakbox.CREDITS: hakbox.credits(lines)} if lines else {}


# ---- found on the internet --------------------------------------------------------
class Shelf:
    """What was found, each with its number, its author and its license"""
    def __init__(self, folder):
        self.folder, self.file = Path(folder), Path(folder) / "found.json"

    def all(self):
        try:
            return json.loads(self.file.read_text("utf-8"))
        except (OSError, ValueError):
            return []

    def keep(self, rows):
        self.folder.mkdir(parents=True, exist_ok=True)
        fresh = self.file.with_suffix(".new")  # the list is whole at any time
        fresh.write_text(json.dumps(rows, ensure_ascii=False), "utf-8")
        fresh.replace(self.file)

    def get(self, number):
        return next((row for row in self.all() if row["number"] == number), None)

    def path(self, row):
        return self.folder / f"{row['number']}.wav"

    def tidy(self):
        """Takes away what nobody used for some weeks"""
        rows, now = self.all(), time.time()
        gone = [row for row in rows if not row.get("used") and now - row["time"] > OLD]
        for row in gone:
            self.path(row).unlink(missing_ok=True)
        if gone:
            self.keep([row for row in rows if row not in gone])

    def before(self, words):
        """What the same search found earlier: the search on the internet is only allowed a few times a day"""
        return [row for row in self.all() if words in row["words"] and self.path(row).is_file()]

    def search(self, text):
        """Looks on the internet -> [rows], also of an earlier search with the same words"""
        words = asked_for(text)
        if rows := self.before(words):
            return rows
        self.tidy()
        wanted = words_of(text)
        hits = sorted(online.search(words, settings.said().get("freesound key", "")), key=lambda hit: -worth(hit, wanted))
        there = {row["page"] for row in self.all() if self.path(row).is_file()}
        new = [hit for hit in hits if hit["page"] not in there][:MANY]
        with ThreadPoolExecutor(MANY) as many:
            files = list(many.map(fetched, new))
        rows = self.all()
        known, number = {row["page"]: row for row in rows}, max((row["number"] for row in rows), default=0)
        for hit, sound in zip(new, files):
            if not sound:
                continue
            number += 1
            row = {"number": number, "words": [], "time": time.time(), **{key: hit[key] for key in ("name", "by", "license", "page", "from")}, "like": wavebox.about(sound),
                   "takes": [[round(a, 2), round(b, 2)] for a, b in wavebox.takes(sound)][:9]}
            self.folder.mkdir(parents=True, exist_ok=True)
            self.path(row).write_bytes(wavebox.written(sound))
            rows.append(row)
            known[hit["page"]] = row
        out = [known[hit["page"]] for hit in hits if hit["page"] in known][:MANY]
        for row in out:
            row["words"] = [*row["words"], words]
        self.keep(rows)
        return out

    def used(self, number):
        rows = self.all()
        for row in rows:
            if row["number"] == number:
                row["used"] = True
        self.keep(rows)


def worth(hit, wanted):
    """What to listen to first: what is called so, needs no author named, and is no recording of minutes"""
    named = words_of(hit["name"])
    return (sum(word in named or bool(SAME.get(word, set()) & set(named)) for word in wanted) / max(1, len(wanted)) + 0.35 * hit["free"] + 0.1 * bool(hit.get("liked", 0) > 4)
            - (0.5 if hit["seconds"] > 40 else 0.15 if hit["seconds"] > 12 else 0) - (0.3 if hit["seconds"] < 0.15 else 0))


def fetched(hit):
    """The sound itself as the game wants it, or None"""
    try:
        sound = wavebox.read(online.fetch(hit["url"], online.LARGE))
        sound = wavebox.fitted(sound, most=60.0)
        return sound if max(wavebox.louder(sound)) > 0.01 and wavebox.seconds(sound) > 0.05 else None
    except (OSError, ValueError, struct.error):
        return None


shelf = Shelf(Path(__file__).resolve().parent / "agent_data" / "sounds")
