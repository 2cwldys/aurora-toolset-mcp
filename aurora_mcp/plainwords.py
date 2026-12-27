"""What people say, and what it is called here: the forms of a word (wolves, wolf), a slip of the finger (tavren), one word or two (tile set), a name in its parts (GetIsPC), and words that mean the same (shop, store).
look_up understands a question with it, see catalog.py. Which words mean the same stands in synonyms.txt, one group in each line: whoever misses a word adds it there. Engine: it knows no library."""
import functools
import re
from pathlib import Path

SYNONYMS = Path(__file__).with_name("synonyms.txt")
WORD = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")
TOKEN = re.compile(r"[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*")
PART = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")
# They say nothing about what is asked for
STOP = frozenset("a an the to of on in at is am are was were be been it its my i im me we us our ours you your yours he his him she her hers they them their theirs how do does did can could should would will this that these "
                 "those with for from into and or some any when what which who whom where why way want wants need needs please something someone there if so not but as by about without within get gets got let make makes making use "
                 "using have has had help find know tell say says error wrong work works working doesn don isn won cannot cant dont doesnt isnt wont aurora toolset nwn neverwinter nights game only every each all more than then after "
                 "before while just also too very new own first again still even one two up out off anything nothing everything everybody nobody somebody call called ive id youre hes shes theyre whats thats theres wheres hows lets "
                 "whos couldnt shouldnt wouldnt didnt hasnt havent wasnt arent s t d ll ve re m oh ok okay pls plz thx wanna gonna gotta gimme lemme hi hello thanks thank maybe perhaps really actually quite rather such already else instead both either neither".split())
# They say a little: "put a lamp near the door" is about a lamp and a door
WEAK = frozenset("put puts through become becomes happen happens happened start starts many much big large little long short old good bad better best nice look looks looking come comes came coming go goes "
                 "going went take takes took taking give gives gave giving see seen turn turns turned set sets keep keeps kept show shows bring brings add adds change changes changed changing run runs "
                 "running open opens opened close closes closed name names thing things stuff ways place places time times part parts bit kind sort lot lots few several other others another same different "
                 "next last near inside outside between around along over under above below behind front back side end away here everywhere somewhere elsewhere able possible right left whole full once twice "
                 "now today soon always never ever yet fast slow like must may might shall ought number numbers stand stands standing stay stays done finished finish ready real try tries created create made "
                 "doing getting used uses build builds built play plays playing three four five second day world games user mean means said tells ask asks knows think finds found write writes calls ones well mine "
                 "annoying weird strange cool awesome terrible awful horrible stupid silly funny great fine perfect lovely amazing totally completely suddenly immediately somehow simply easily basically slightly exactly properly "
                 "correctly certain certainly probably typical especially instantly constantly continuously automatically manually finally hardly barely almost nearly week year son daughter love hope believe guess understand "
                 "seem seems feel feels six seven eight nine ten hundred thousand dozen couple pair quarter".split())
# They say that something isn't as it should be, one like the other: "nobody can open it" is the same trouble as "it cannot be opened"
NOT = frozenset("cannot cant dont doesnt didnt isnt arent wasnt wont wouldnt couldnt shouldnt hasnt havent nobody nothing never not no".split())
IRREGULAR = {"wolves": "wolf", "elves": "elf", "dwarves": "dwarf", "thieves": "thief", "knives": "knife", "shelves": "shelf", "halves": "half", "scarves": "scarf", "hooves": "hoof", "men": "man", "women": "woman",
             "children": "child", "feet": "foot", "teeth": "tooth", "mice": "mouse", "sat": "sit", "ran": "run", "stole": "steal", "stolen": "steal", "broke": "break", "spoke": "speak", "spoken": "speak", "lost": "lose",
             "fought": "fight", "slept": "sleep", "wore": "wear", "worn": "wear", "bought": "buy", "sold": "sell", "died": "die", "dies": "die", "dying": "die", "written": "write", "wrote": "write", "driven": "drive",
             "threw": "throw", "thrown": "throw", "hidden": "hide", "hid": "hide", "drawn": "draw", "drew": "draw", "shot": "shoot", "armour": "armor", "colour": "color", "colours": "color", "coloured": "color", "grey": "gray"}
# As stem leaves them: able is abl, ity is iti
ENDS = ("abiliti", "ibiliti", "ation", "ition", "ment", "ness", "abl", "ibl", "alli", "tion", "sion", "less", "ful", "ous", "ion", "iv", "iti", "ant", "ent", "at", "er", "or", "li", "al", "ic", "i")
# Keys that lie side by side, and letters that sound alike
NEAR = frozenset(map(frozenset, "qw we er rt ty yu ui io op as sd df fg gh hj jk kl zx xc cv vb bn nm qa ws ed rf tg yh uj ik ol az sx dc fv gb hn jm wa es rd tf gy hu ji ko lp sz xd cf vg bh nj mk ae ei ou ai eo au yi ck cs kq dt gj pb td vw".split()))


@functools.lru_cache(100000)
def stem(word):
    """A word without its ending: doors, wolves and moved are door, wolf and mov"""
    if word in IRREGULAR:
        return IRREGULAR[word]
    if len(word) <= 3 or not word.isalpha():
        return word.replace("_", "")
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith(("sses", "shes", "ches", "xes", "zes")):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for end in ("ing", "ed"):
        if word.endswith(end) and len(word) - len(end) >= 3 and re.search("[aeiouy]", word[:-len(end)]):
            word = word[:-len(end)]
            word = word[:-1] if word[-1] == word[-2] and word[-1] not in "lsz" else word
            break
    word = word[:-1] if len(word) > 3 and word.endswith("e") else word
    return word[:-1] + "i" if len(word) > 3 and word.endswith("y") else word


@functools.lru_cache(100000)
def root(stemmed):
    """What stays of a word without its last syllable, too: moving, movement and mover are one"""
    return next((stemmed[:-len(end)] for end in ENDS if stemmed.endswith(end) and len(stemmed) - len(end) >= 4), stemmed)


def parts(token):
    """A word of a text as people may write it: SetLocalInt or nw_c2_default7 as a whole and in its parts"""
    some = PART.findall(token) if "_" in token or re.search("[a-z0-9][A-Z]", token) else ()
    return (token.lower(), *map(str.lower, some)) if len(some) > 1 else (token.lower(),)


def split(text):
    """The words of a text in their order, with the parts of names"""
    return [word for token in TOKEN.findall(text) for word in parts(token)]


def stems(text):
    return {stem(word) for word in split(text)}


def plain(text):
    """A question in small letters, without the signs that some leave out: "don't" is dont"""
    return re.sub("['\u2019]", "", text.lower())


def telling(question):
    """The words of a question that say what it is about, as they are written"""
    return [*dict.fromkeys(word for word in WORD.findall(plain(question)) if word not in STOP and (len(word) > 1 or word.isdigit()))]


def weak(word):
    """Whether it says little: "20 zombies" is about zombies"""
    return word in WEAK or word.isdigit()


def small(words):
    """The stems of the small words among these. All that say "not" are one"""
    return {"not" if word in NOT else stem(word) for word in words if word in STOP or word in NOT}


@functools.lru_cache(2)
def synonyms(path=SYNONYMS):
    """-> ({word: what it is called here}, [(several words, what they are called here)])"""
    single, several = {}, []
    for line in Path(path).read_text("utf-8").splitlines():
        said, colon, here = line.partition(":")
        for one in said.split(",") if colon and not line.startswith("#") else ():
            words = WORD.findall(plain(one))
            if len(words) > 1:
                several.append((f" {' '.join(words)} ", here.split()))
            else:
                single.setdefault(words[0], []).extend(here.split())
    return single, several


def others(word, names):
    """The stems of what else a word is called. names: [{"shop": "store"}], each with a text or a list of words"""
    found = (some.get(word) or some.get(word.removesuffix("s")) or () for some in names)
    return {stem(other) for there in found for other in (there.split() if isinstance(there, str) else there)} - {stem(word)}


def slips(a, b):
    """How many slips of the finger lead from one word to the other: a letter too many or too few, two in the wrong order, or the key beside it. Any other letter counts twice"""
    before, row = None, [*range(len(b) + 1)]
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            cost = min(row[j] + 1, new[j - 1] + 1, row[j - 1] + (0 if x == y else 1 if frozenset((x, y)) in NEAR else 2))
            new.append(min(cost, before[j - 2] + 1) if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y else cost)
        before, row = row, new
    return row[-1]


@functools.lru_cache(50000)
def letters(word):
    """Which letters a word has, as bits: two words that differ in many of them need no closer look"""
    return sum(1 << ord(one) - 97 for one in {*word} if "a" <= one <= "z")


class Speller:
    """What a word that nobody here knows was meant to be"""
    def __init__(self, known):
        """known: {word: how often it is said here}"""
        self.known, self.shelf = known, {}
        for word in known:
            if len(word) > 2 and word.isalpha():
                self.shelf.setdefault((word[0], len(word)), []).append(word)

    def meant(self, word):
        """-> the known word that is nearest, or "". A short word has room for one slip and a long one for two"""
        if len(word) < 3 or not word.isalpha():
            return ""
        most, mask, found = 1 if len(word) < 8 else 2, letters(word), []
        for n in range(len(word) - most, len(word) + most + 1):
            for first in {word[0], word[1]}:
                for other in self.shelf.get((first, n), ()):
                    if (mask ^ letters(other)).bit_count() > 2 * most or first != word[0] and other[1:2] != word[0]:
                        continue
                    if (len(word) == 3 or len(word) < 5 and n == len(word)) and sorted(word) != sorted(other):  # of so few letters another one makes another word: bed, bad, bid
                        continue
                    if (far := slips(word, other)) <= most:
                        found.append((far - 0.3 * (sorted(word) == sorted(other)), -self.known[other], other))
        return min(found)[2] if found else ""
