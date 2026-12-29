"""What somebody says in a voice set: the 49 places that the game has for it, what each is called, how it is said, and lines for it. All lines here are our own, none is the game's. A new one is one
more text in its row, and whoever makes a set can say their own instead. Also the book of the sets of a module, which lies in the hak beside them: with it one can be made anew in the same voice"""
import hashlib
import json
import re
from typing import NamedTuple

import hakbox

BOOK = "voicesets.txt"


class Cry(NamedTuple):
    name: str
    numbers: tuple  # its places in the file (.ssf). The game picks one of several by itself
    words: str      # a pattern of what people call it
    way: str        # the name of a saying.Way, or ""
    lines: tuple    # () for a noise: a grunt or a laugh is no word, so it comes from a set of the game, or from the user


CRIES = [
    Cry("battle cry", (1, 2, 3), r"battle ?cr(?:y|ies)|war ?cr(?:y|ies)|charge", "shouts", (
        "Stand and face me!", "Now you will learn to fear us!", "No step back!", "To arms, and hold nothing back!", "Your luck has run out!", "This ends here!", "For hearth and home!", "Come on, then, all of you!", "Steel will settle it!")),
    Cry("attack", (0,), r"attack(?: order| command)?|order to attack", "shouts", ("Bring them down!", "On them, now!", "Strike, and strike hard!")),
    Cry("taunt", (8,), r"taunts?|mock\w*|insults?", "angry", ("Is that all you have?", "My grandmother hits harder than you!", "You hold that blade like a broom!")),
    Cry("help", (5,), r"help(?: me)?", "shouts", ("I need help here!", "Over here, quickly!", "I can't hold them alone!")),
    Cry("heal me", (4,), r"heal(?: me|ing)?", "tired", ("I am bleeding. Can someone see to it?", "A healer, please, before I fall over.", "This wound needs tending.")),
    Cry("enemies", (6,), r"enem(?:y|ies)(?: sighted)?|danger", "shouts", ("Weapons out, we have company!", "There, ahead of us! Enemies!", "Eyes open, they have found us!")),
    Cry("flee", (7,), r"flee|run(?: away)?|retreat", "shouts", ("Back, everyone, back!", "Run, and don't look behind you!", "We can't win this. Away from here!")),
    Cry("guard me", (9,), r"guard me|protect me|cover me", "", ("Watch my back for a moment.", "Stay close and keep them off me.", "Cover me, will you?")),
    Cry("hold", (10,), r"hold(?: (?:your )?(?:position|ground))?", "", ("Hold here.", "Stay where you are, all of you.", "We make our stand on this spot.")),
    Cry("grunt", (11, 12, 13), r"(?:attack )?grunts?|swings?", "", ()),
    Cry("pain", (14, 15, 16), r"pain|hurt|wounded|hit", "", ()),
    Cry("near death", (17,), r"near(?:ly)? (?:death|dead)|dying|badly hurt", "tired", ("Not here. Not like this.", "I can barely stand.", "My strength is going.")),
    Cry("death", (18,), r"death|dies", "", ()),
    Cry("poisoned", (19,), r"poison(?:ed)?", "tired", ("Something burns in my blood.", "That was poison, I can feel it.", "I feel sick. That blade was poisoned.")),
    Cry("spell failed", (20,), r"spell (?:fails|failed|failure)|magic (?:fails|failed)", "angry", ("The magic slipped away from me!", "No! The words came out wrong.", "Nothing. The spell is gone.")),
    Cry("no effect", (21,), r"no effect|(?:weapon )?(?:ineffective|useless)", "angry", ("My weapon does nothing to it!", "I might as well hit a wall!", "We need something else against this one!")),
    Cry("follow me", (22,), r"follow(?: me)?", "", ("This way, with me.", "Follow, and stay together.", "Come along, I know the way.")),
    Cry("look here", (23,), r"look(?: here)?", "", ("Have a look at this.", "Come here, I have found something.", "Now what do we have here?")),
    Cry("group up", (24,), r"group(?: up)?|gather", "", ("Gather round, everyone.", "Together now, nobody wanders off.", "Close up, we stay as one.")),
    Cry("move over", (25,), r"move(?: over)?|out of the way", "", ("Step aside, please.", "You are standing in my way.", "Make some room there.")),
    Cry("pick the lock", (26,), r"(?:pick (?:the |this )?)?lock", "", ("Someone with nimble fingers should see to this lock.", "It is locked. Who has the picks?", "This lock won't open by itself.")),
    Cry("search", (27,), r"search", "", ("Look around, there may be more here.", "Search every corner.", "Something is hidden here, I am sure of it.")),
    Cry("sneak", (28,), r"sneak|stealth(?:y)?|hide|go quiet", "whispers", ("Quiet now, not a sound.", "Into the shadows, all of you.", "Soft steps from here on.")),
    Cry("can do", (29,), r"can do|consider it done", "", ("Leave that to me.", "I can manage that.", "Consider it done.")),
    Cry("can't do", (30,), r"can(?:no|')t do|impossible", "", ("That is beyond me.", "I can't do that.", "No, that won't work.")),
    Cry("done", (31,), r"(?:task )?(?:done|complete[d]?|finished)", "", ("There, that is done.", "Finished. What is next?", "Good, one worry less.")),
    Cry("overloaded", (32,), r"overload(?:ed)?|encumbered|too heavy", "tired", ("I am carrying far too much.", "One more thing, and my back breaks.", "I am no pack mule, you know.")),
    Cry("ready", (33,), r"ready|select(?:ed)?", "", ("Yes? I am listening.", "Ready when you are.", "What shall we do?")),
    Cry("hello", (34,), r"hello|greeting|greets?", "", ("Well met, friend.", "Good day to you.", "Greetings, traveler.")),
    Cry("yes", (35,), r"yes", "", ("Yes.", "Aye, so be it.", "Of course.")),
    Cry("no", (36,), r"no", "", ("No.", "Certainly not.", "I think not.")),
    Cry("stop", (37,), r"stop|wait", "shouts", ("Stop right there!", "Wait, not a step further!", "Halt, all of you!")),
    Cry("rest", (38,), r"rest|sleep|camp", "tired", ("Let us rest a while.", "My feet beg for a fire and a blanket.", "We should make camp soon.")),
    Cry("bored", (39,), r"bored|waiting", "", ("Are we waiting for something?", "I have seen stones move faster.", "Nothing happens. How lovely.")),
    Cry("goodbye", (40,), r"good ?bye|farewell|leaving", "", ("Farewell, and safe roads.", "Until we meet again.", "I must be going now.")),
    Cry("thanks", (41,), r"thanks?(?: you)?", "", ("You have my thanks.", "That was kind of you.", "I am in your debt.")),
    Cry("laugh", (42,), r"laugh(?:s|ter)?", "", ()),
    Cry("curse", (43,), r"curses?|cuss|swears?", "angry", ("Rot and ruin!", "Blast it all!", "By every broken blade!")),
    Cry("cheer", (44,), r"cheers?|victory|hurra[hy]", "cheerful", ("We did it! We really did it!", "Victory is ours!", "Drinks for everyone tonight!")),
    Cry("may I speak", (45,), r"(?:may i )?speak|something to say", "", ("Hear me out for a moment.", "I have something to say.", "May I have a word?")),
    Cry("good idea", (46,), r"good idea", "cheerful", ("Now that is a plan I like.", "Good thinking.", "Yes, let us do just that.")),
    Cry("bad idea", (47,), r"bad idea", "", ("I have a bad feeling about that.", "That will end in tears.", "I have heard better plans from a goblin.")),
    Cry("threat", (48,), r"threat(?:s|en\w*)?|warning", "angry", ("One more word, and you will regret it.", "Think very carefully about your next step.", "You don't want me for an enemy."))]
MANY = 49
FIRST = ("battle cry", "hello", "heal me", "taunt", "near death", "sneak")  # what is heard before somebody says yes: enough to know a voice by, and the others follow in the same one
OF_KIND = {  # battle cries that only fit some
    "dwarf": ("Stone and steel!", "By the deep halls!", "My axe is thirsty!"), "elf": ("The old woods stand with us!", "Swift and silent!", "Under star and leaf!"), "half-orc": ("Crush them!", "Blood and bone!", "Me first!"),
    "goblin": ("Bite them! Bite them all!", "Shiny things are ours!", "Many of us, few of you!"), "giant": ("I will grind you to dust!", "Little ones break easily!", "The ground shakes for you!"),
    "halfling": ("Mind your knees, big one!", "Small, but quick!", "Not in my garden!"), "ghost": ("Join us in the dark.", "Your breath will be mine.", "The grave is patient.")}


def book(*haks):
    """{file name of a set: {"name", "sex", "race", "kept", "first", "own": {number: line}, "sounds": {number: file}}} of all that were made here for this module, the first hak wins"""
    out = {}
    for hak in reversed(haks):
        try:
            out |= json.loads(hakbox.all_files(hak, like=re.escape(BOOK)).get(BOOK, b"{}"))
        except (ValueError, TypeError):  # somebody wrote into it: the sets still sound, only nobody knows any more how they were made
            pass
    return out


def of_race(number, female, haks=()):
    """What is kept of the voice that all of a race have (casting.merged), or "" """
    return next((str(one.get("kept", "")) for one in book(*haks).values() if one.get("race") == number and one.get("sex") == ("woman" if female else "man")), "")


def cry_of(words):
    """The Cry that is called so, or None"""
    words = re.sub(r"^(?:the|a|an|his|her|their)\s+|\s+(?:line|sound|noise)s?$", "", words.strip().lower())
    return next((cry for cry in CRIES if words == cry.name or re.fullmatch(cry.words, words)), None)


def lines_for(name, traits=()):
    """{number of the place: its line} for somebody of this name. Two sets don't say the same, and the same one says the same each time"""
    out = {}
    for cry in CRIES:
        those = next((OF_KIND[kind] for kind in traits if kind in OF_KIND), cry.lines) if cry.name == "battle cry" else cry.lines
        if those:
            at = hashlib.sha1(f"{name.lower()} {cry.name}".encode()).digest()[0] % len(those)
            out |= {number: those[(at + n) % len(those)] for n, number in enumerate(cry.numbers)}
    return out
