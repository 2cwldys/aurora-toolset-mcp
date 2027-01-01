"""What the game has nothing of, and the nearest that it has. "Not used: 'pitchfork'" is true and helps nobody: whoever asked wants to know whether to say it another way, to take something else, or
to have it made. Any tool can lose such a word, so the engine puts these sentences behind the answer of each"""
import re
from typing import NamedTuple

from shelf import Hook


class Gap(NamedTuple):
    words: str
    none: str  # what is said of it: "The game has no pitchfork"
    near: tuple = ()  # names of the palette, the nearest first. Only those that are there get named
    way: str = ""  # what else can be done
    where: str = ""  # only in a sentence with this


MODEL = "For one of its own: model_for_blender('a start for a {}') gives the size and the place"
THINGS = (
    Gap(r"(?:pitch|hay|manure) ?forks?", "The game has no pitchfork", ("Trident",), MODEL.format("spear")),
    Gap(r"rakes?|hoes?|brooms?|broomsticks?|mops?|oars?|fishing rods?|shovels?|spades?", "The game has no such tool to hold", ("Quarterstaff", "Scythe"), MODEL.format("staff")),
    Gap(r"cutlass(?:es)?|sab(?:re|er)s?|falchions?", "The game has no sword of this name", ("Scimitar", "Rapier"), MODEL.format("sword")),
    Gap(r"cleavers?|butcher'?s kni(?:fe|ves)|hatchets?|tomahawks?", "The game has none of this name", ("Handaxe", "Dagger")),
    Gap(r"pick ?axes?|mattocks?|sledge ?hammers?", "The game has no such tool to hold", ("Light Hammer", "Warhammer"), MODEL.format("hammer")),
    Gap(r"javelins?|pikes?|lances?|harpoons?", "The game has none of this name", ("Spear", "Halberd")),
    Gap(r"hats?|caps?|bonnets?|berets?", "The game has no hat as a thing: some heads of people have one on ('an elf with a hat')", ("Pot Helmet",), f"A hood goes with any clothes ('a farmer with a hood'). {MODEL.format('helmet')}"),
)
GAPS = (
    *THINGS,
    Gap(r"silk(?:en)?|satin|velvet|linen|brocade|cotton|woollen|woolen|wool|felt|lace", "The game's cloth has one look, so nobody sees what it is woven of: only its color counts", (), "Say the color, 'a red dress'"),
    Gap(r"sacks?|bags?|baskets?|buckets?|pails?|bundles?|crates?", "Nobody in the game can hold such a thing", (), "furnish puts one beside them", r"^\{\"who\":"),
    Gap(r"(?:[\w-]+ )*?(?:lion|dragon|eagle|griffin|wolf|bear|stag|skull|sun|moon|star|rose|cross|crown|tree|tower|crest|emblem|sign|coat of arms)s?(?: on (?:it|the front))?",
        "A shield of the game takes colors and no sign of its own", (), f"Armor can carry one: 'plate with a golden lion on the chest'. {MODEL.format('shield')}", r"\bshields?\b"),
)
NO_WORD = re.compile(r"\b(?P<it>some(?:thing|body|one)|thing|beast|monster|creature|horror|being)(?P<many>s?)\s+(?:with|of)\s+(?:(?:many|long|slimy|black|green|eight|its|huge|writhing)\s+)*tentacles\b", re.I)

SNAKE = re.compile(r"^(?P<before>(?:[^:\n]{1,40}:\s*)?(?:(?:an?|the|some|two|three|four|five|six|seven|eight|\d+)\s+)?(?:(?:big|large|huge|giant|great|small|black|green|old|venomous|poisonous)\s+){0,2})(?P<it>snakes?|vipers?|pythons?)\b(?!\s*['’-]|\s+(?:m[ae]n|people|folk|(?:charm|catch|hunt|handl|tam|keep|breed|eat)ers?|priests?|priestess(?:es)?|gods?|cults?|cultists?|statues?)\b)", re.I)  # the game's snakes are all cobras


def said_plainly(line):
    """Somebody whom a wish only describes gets the words that name a creature: "something with tentacles" is a tentacled beast. Read as it stands, it was a man called Something"""
    line = SNAKE.sub(lambda hit: f"{hit['before']}cobra{'s' * hit['it'].lower().endswith('s')}", line)
    return NO_WORD.sub(lambda hit: f"tentacled {'beast' if re.match('some|thing', hit['it'], re.I) else hit['it'].lower()}{hit['many']}", line)


BRINGS = Hook("nearest.BRINGS", tools=False)  # what a library can make for such a gap: brings(words, the names of all creatures there are) -> [(code, name)] for make_monster
OURS = "make_monster(hak=\"my_things\", code=\"{}\", name=\"{}\") makes one of our own that {}, walks and flees. After that these words mean it"
THEIRS = r"(?:bells?|baskets?|bridles?|leash(?:es)?|troughs?|bowls?|hats?|boots|sized?|(?:collars?|saddles?|harness(?:es)?)(?!\s+(?:the|an?|his|her|their|its|up|two|three|all)\b))"  # "a cow bell" is no cow, but "grooms saddle the horses"
ANIMALS = (
    Gap(r"cats?|kittens?|tomcats?", "The game has no cat", (), OURS.format("cat", "Cat", "sits and washes")), Gap(r"sheep|lambs?|rams?|ewes?", "The game has no sheep", (), OURS.format("sheep", "Sheep", "grazes")),
    Gap(r"goats?", "The game has no goat", (), OURS.format("goat", "Goat", "grazes")), Gap(r"doves?|pigeons?", "The game has no pigeon", (), OURS.format("pigeon", "Pigeon", "pecks")),
    Gap(r"camels?|dromedar(?:y|ies)", "The game has no camel", (), OURS.format("camel", "Camel", "chews, lies down and gets up")), Gap(r"scorpions?", "The game has no scorpion", (), 'make_monster(hak="my_things", code="scorpion", name="Giant Scorpion") makes one of our own that grabs with its claws and stings. After that these words mean it'),
    Gap(r"frogs?|bullfrogs?|toads?", "The game has no frog", (), OURS.format("frog", "Frog", "sits and breathes, hops")),
    Gap(r"octopus(?:es)?|octopi|squids?|krakens?|cuttlefish", "The game has none of these", (), 'make_monster(hak="my_things", code="octopus", name="Giant Octopus") makes one of our own that lashes with its arms. After that these words mean it'),
    Gap(r"pigs?|piglets?|sows?|hogs?|swine", "The game has no pig", (), OURS.format("pig", "Pig", "roots in the earth")), Gap(r"donkeys?|mules?|pon(?:y|ies)", "The game has none of these", ("Horse", "Ox")), Gap(r"unicorns?", "The game has no unicorn", ("Horse",)), Gap(r"fox(?:es)?", "The game has no fox", ("Dog", "Wolf")),
    Gap(r"ducks?|gee?se|goose|swans?|hens?|roosters?|cocks?", "The game has none of these", ("Chicken", "Seagull", "Penguin")), Gap(r"rabbits?|hares?|squirrels?|hedgehogs?|mouse|mice", "The game has nothing that small", ("Rat", "Badger")),
    Gap(r"eagles?|hawks?|owls?|vultures?", "The game has none of these", ("Falcon", "Raven", "Seagull")), Gap(r"snakes?|vipers?|pythons?", "The game has none of this name", ("Great Cobra", "Black Cormyrian Cobra")),
    Gap(r"fish(?:es)?|whales?|dolphins?", "The game has no such fish", ("Mako Shark", "Hammerhead Shark")), Gap(r"monkeys?|apes?|gorillas?|elephants?|crocodiles?|alligators?|turtles?|tortoises?", "The game has none of these"),
)
UNUSED = re.compile(r"\(I did not use these words: ([^()]*)\)|No shape is known in (?:'([^'\n]*)'|\"([^\"\n]*)\")")


def gap_of(phrase, sentence="", gaps=GAPS):
    """The Gap that words are about, by their last word or words: "a straw hat" and "hat of straw", but not "a hat stand" """
    said = re.sub(r"^(?:an?|the|his|her|their|some|two)\s+", "", " ".join(str(phrase).lower().split()))
    for one in gaps:
        if (not one.where or re.search(one.where, sentence, re.I)) and (re.search(rf"(?:^|\s)(?:{one.words})(?=$|\s(?:of|on|with|in)\s)", said) or one.words.startswith("silk") and re.search(rf"\b(?:{one.words})\b", said)):
            return one
    return None


def in_words(gap, names=None):
    """names: what the palettes have, in small letters, or None if nobody knows"""
    near = [name for name in gap.near if names is None or name.lower() in names]
    return ". ".join([gap.none, *([f"The nearest in the palette: {', '.join(near)}"] if near else []), *([gap.way] if gap.way else [])]) + "."


def told(lost, sentence, names=lambda: None):
    """[a sentence for each thing that the game has nothing of]. lost: the words that a tool made nothing of, sentence: all that was said, names: gives those of the palettes"""
    found = [gap for gap in dict.fromkeys(gap_of(one, sentence) for one in lost) if gap]
    known = names() if any(gap.near for gap in found) else None
    return [in_words(gap, known) for gap in found]


def unused_in(text):
    """The words that make_thing says it made nothing of"""
    return [next(filter(None, hit)) for hit in UNUSED.findall(text) if any(hit)]
