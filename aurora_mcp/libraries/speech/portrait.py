"""What a voice is like, in words, for a speaker that makes one from its description (tools/extra_actors.py), and the first line that somebody says. That first line is what their voice is from then on: it is
kept as sound codes with the person, and each new line goes on from there. So whoever comes back in a year gets the same voice, and only who asks for another one gets another one.
A new kind of people is one more line in KINDS. All of it is made up: say how somebody sounds, never whom they sound like"""
import base64
import hashlib
import json
import zlib
from typing import NamedTuple

KINDS = {  # the name of a casting.Trait -> (what they are like, what they say first, written as they speak: the accent comes from there, too)
    "dwarf": ("a hearty dwarf with a thick Glaswegian Scottish accent, deep bass voice, growling, loud and full of life", "Halt, ye wee scunner! Naebody passes this gate after dark. No' withoot the king's seal!"),
    "elf": ("an elf with a clear, melodious voice and a refined British accent, graceful and a little distant", "The forest remembers every step you take, traveler. Walk softly, and it will let you pass."),
    "halfling": ("a small, nimble halfling with a light, bright voice and a West Country English accent, quick and curious", "Ooh, now that smells like supper! Come on then, sit yerself down before it's all gone."),
    "half-orc": ("a half-orc with a very deep, rough, heavy voice and short, blunt words", "You talk too much. Fight, or go. I have no time for little men."),
    "giant": ("a huge creature with an enormous, slow, rumbling bass voice", "Little feet on my mountain. I hear them. I always hear them."),
    "goblin": ("a sneaky little goblin with a high, scratchy, nasal voice, gleeful and greedy", "Hee hee! Shiny, shiny! Give it here, give it here, or we bites!"),
    "ghost": ("a ghost with a hollow, breathy, cold voice, slow and full of sorrow", "I stood at this window when the city burned. And I stand here still."),
}
TRAITS = {"old": "very old, with a cracked, weathered voice", "child": "a child of about ten years, with a high, clear voice", "young": "young, with a fresh voice", "deep": "with a very deep voice", "high": "with a high voice",
          "gruff": "gruff, hoarse and gravelly", "gentle": "soft-spoken, gentle and warm", "slow": "speaking slowly, taking every word its time", "quick": "speaking quickly and lively"}
STEPS = {"older": "older", "younger": "younger", "deeper": "deeper", "higher": "higher", "rougher": "rougher and hoarser", "slower": "slower", "faster": "faster"}
SO_MUCH = ("", "clearly", "much", "extremely")
ACCENTS = ("a warm Yorkshire accent", "a London accent", "a soft Irish accent", "a Welsh accent", "a West Country English accent", "a plain British accent")
TEMPERS = ("dry and witty", "warm and talkative", "stern and proud", "weary but kind", "full of mischief", "blunt and honest", "solemn and thoughtful", "cheerful and loud")
SAY = ("Well met, traveler! Come closer to the fire, and tell me what brings you to our town at this hour.", "I have seen many a stranger come down that road, my friend, and not all of them went back up again.",
       "Now listen well, for I shall say this only once. When the bell rings, you had better be inside.")
MOODS = {"whispers": "whispers now, breathy and close to the ear", "mutters": "mutters this under their breath", "shouts": "calls this out loudly, from the chest", "angry": "is furious now",
         "cheerful": "laughs now, merry and warm", "sad": "is close to tears now, slow and quiet", "tired": "is worn out now and can hardly keep awake", "afraid": "is afraid now, hurried and trembling", "slowly": "says this slowly, word by word"}


class Portrait(NamedTuple):
    how: str     # what the voice is like
    said: str    # the first line
    seed: int
    of: str      # what the user has said of this voice until now (casting.merged). As soon as that is something else, it is another voice
    codes: str = ""  # the first line as sound codes, once it was spoken

    @property
    def name(self):
        return hashlib.sha1(repr((self.how, self.said, self.seed)).encode()).digest().hex()[:16]

    def kept(self):
        """As one short text, for a variable of the person"""
        return base64.b64encode(zlib.compress(json.dumps(self, ensure_ascii=False).encode(), 9)).decode()


def read(text):
    """Portrait.kept, the other way round, or None if it is none: whatever stands in a module may be anything"""
    try:
        how, said, seed, of, codes = json.loads(zlib.decompressobj().decompress(base64.b64decode(text, validate=True), 100_000))
    except (ValueError, TypeError, zlib.error):
        return None
    return Portrait(how, said, seed, of, codes) if all(isinstance(one, str) for one in (how, said, of, codes)) and type(seed) is int and codes else None


def drawn(name, sex, traits, steps, own, kept, about=""):
    """The Portrait of somebody who has none yet. traits: names of casting.TRAITS that fit, steps: such as ["deeper", "deeper"], own: what the user has said in words of their own, which counts most"""
    dice = hashlib.sha256(f"{name.lower()} {kept.partition(' ~ ')[0].split(' ')[-1]}".encode()).digest()
    kind = next((one for one in traits if one in KINDS), "")
    whom = {"man": "Male", "woman": "Female"}.get(sex, "")
    like = KINDS[kind][0] if kind else "a child" if sex == "child" else f"somebody from a fantasy tale, with {ACCENTS[dice[0] % len(ACCENTS)]}"
    like = like.replace("deep bass voice", "low, full voice") if sex != "man" else like
    parts = [f"{whom}, {like}" if whom else like, *(TRAITS[one] for one in traits if one in TRAITS), f"by nature {TEMPERS[dice[1] % len(TEMPERS)]}",
             *(f"{SO_MUCH[min(3, steps.count(one))]} {STEPS[one]} than usual" for one in dict.fromkeys(steps) if one in STEPS)]
    how = ", ".join(parts) + "."
    how = how[0].upper() + how[1:]
    if about := " ".join(about.split()).strip(" .,"):
        how += f" That is {about}."
    if own:
        how += f" Most important: {own}."
    return Portrait(how, KINDS[kind][1] if kind else SAY[dice[2] % len(SAY)], int.from_bytes(dice[3:6], "big"), kept)


def in_mood(how, way):
    """The same for one line. way: the name of a saying.Way"""
    return f"{how} This voice {MOODS[way]}." if way in MOODS else how
