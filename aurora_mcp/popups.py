"""What the toolset's questions and messages mean, so that they are noticed and answered sensibly.

Most of them stand in the game's own table of texts. Their number there gives the exact words, so no two of them are mixed up; the pattern is for the rest, and for a computer without the game.
A question that is harmless and only in the way is answered by the program itself, which tells about it: Driver.question. Met a new one? Give it a line in ASKS."""
import functools
import re
from typing import NamedTuple

import palette
import pitfalls


class Ask(NamedTuple):
    numbers: tuple       # of its texts in the game's table
    words: str           # a pattern for its English words
    button: str          # the answer that fits nearly always, or "": it depends on what the user wants
    means: str
    alone: bool = False  # the program answers it


ASKS = (
    Ask((8098,), r"did not close properly", "", "A backup of a session that was cut off. If everything was saved, No. If unsaved work is missing, Yes. Not sure: ask the user, because No deletes that backup."),
    # --- creatures ---
    Ask((67093, 67095), r"spells assigned to it that are too high|maximum of \d+ .*spells", "Yes", "many standard creatures have more or higher spells than their class allows, and keep them", True),
    Ask((67094,), r"assigned spells that it cannot use because", "Yes", "the spells stay, but it can't cast them until that ability is high enough: raise it with set_properties, or take the spells away", True),
    Ask((9069,), r"cannot equip the selected item because the creature is missing", "Yes", "Yes gives it the first of these feats, and it asks again for the next one. No leaves the item in its inventory."),
    Ask((66722,), r"allows only 3 distinct classes", "No", "Yes takes away every class after the third."),
    Ask((3652, 3685), r"set to a hostile faction|Faction is not hostile", "Yes", "Yes puts them into the faction that fits."),
    # --- areas ---
    Ask((67375, 67376), r"located in invalid locations", "OK", "THE AREA IS NOT SAVED: a creature stands where nobody can walk, such as in trees, in a wall or in deep water. OK, then move it: its right-click command 'Adjust Location'."),
    Ask((67379,), r"start location in this area is placed in an invalid", "OK", 'Players would begin where nobody can walk. OK, then set_properties("module", {"Start": "AREA at X, Y, facing south"}) with a free spot.'),
    Ask((67050, 67412), r"requires that the current area be saved|must save the current area", "Yes", "the area had to be saved first", True),
    Ask((7991, 67397), r"requires the current area to change|starting location is located in a different area", "Yes", "another area opened for it", True),
    Ask((66911,), r"original link will be overwritten", "", "One of the two leads somewhere already, and that way would be lost. Yes only if the user wants it changed. Otherwise No, and take another door or trigger."),
    Ask((66908, 66909), r"has not been given a tag", "No", "Its tag is the one every object of its kind gets, so the link could lead to the wrong one. No, then Cancel until the area is back, give it a tag of its own with set_properties, and link again."),
    Ask((67337, 67339, 67341), r"tile painting operation will delete", "No", "Doors or sounds that somebody made stand on that ground, and Yes deletes them. No, then paint beside them, unless the user wants them gone."),
    Ask((66902,), r"new ambient sound bed", "Yes", "Yes keeps the sounds that somebody changed."),
    Ask((67413,), r"same filename as the currently open area", "OK", "An area can't be imported in place of one that is open. OK, open another one, close its tab (choose_tab, right-click: Close), and import again."),
    Ask((67402,), r"permanently remove the area", "", "The area and everything in it would be gone for good. Ask the user, unless they asked for exactly this."),
    # --- blueprints and their copies ---
    Ask((67189,), r"update all instances in all areas", "", "Yes changes each copy that stands in the module, No only those in the open area, Cancel none."),
    Ask((67191,), r"update all items, even those inside a container", "Yes", "Yes also changes those that creatures, chests and shops hold."),
    Ask((67194,), r"list of instances that would be affected", "No", "No changes them all at once. Yes shows a list to choose from."),
    Ask((67347,), r"modified inventory items that would also need to be added", "Yes", "What it carries and somebody changed becomes blueprints, too. That can't be cut off once it runs."),
    Ask((67311,), r"reserved namespace", "No", "Names that begin with nw_, plc_ or x and a digit are the game's own, and an update may bring the same one. No, then a name of your own."),
    Ask((67085, 67090), r"ResRef contains invalid characters", "Yes", "Yes makes a valid name of it. Read it afterwards: scripts and lists need the exact one."),
    Ask((57960, 66898, 67071, 67165), r"ResRef (is )?already (exists|being used)|Duplicate resref", "OK", "That name is taken. OK, then another one: at most 16 small letters, digits or underscores."),
    Ask((67139, 67142, 67420, 67421), r"remove (all )?references", "", "It would also be taken out of everything that uses it. Ask the user, unless they asked for exactly this."),
    # --- scripts, conversations and the journal ---
    Ask((67243,), r"no .?void main", "", "Fine only for an include file or a conditional script (StartingConditional: Yes). For any other script its text is broken: No, look at the code, and write it again."),
    Ask((), r"script resource .* not found", "OK", "An #include names a file that doesn't exist. OK, then correct the name, or write and save that include first."),
    Ask((66501,), r"give this link a different condition", "Yes", "Fine if the link shall have a condition of its own. From then on it doesn't follow the original any more."),
    Ask((53015,), r"conversation file could not be saved", "Yes", "Yes, then another name: at most 16 small letters, digits or underscores."),
    Ask((3633,), r"changes to this plot", "Yes", "Yes keeps the work."),
    Ask((9060, 10433), r"delete this plot node|destroy all links", "", "What hangs on it would be gone, too. Ask the user, unless they asked for exactly this."),
    # --- the module and files ---
    Ask((67400,), r"must have at least one area", "OK", "NOT SAVED: the toolset saves no module that has no area yet, however often it is told to. Make one with new_area: blueprints and scripts that are there already go along, "
                                                        "settings of the module, quests and factions don't, so make those after it. Don't save again before that."),
    Ask((67422,), r"this module uses one or more Hak Files", "Yes", "that is only a general word of caution about haks", True),
    Ask((67258,), r"change the list of Hak", "Yes", "Normal when adding a hak: Yes. The toolset then builds the whole module again, which can take minutes."),
    Ask((83724,), r"report the hak paks being used", "Yes", "Nothing is changed. With many files it takes long."),
    Ask((40036,), r"could not delete the temporary", "OK", "Harmless: OK. The folder is removed when the toolset closes."),
    Ask((67395, 2616), r"save (your|the) changes to (the|your) (module|resource)", "Yes", "Yes keeps the work. No throws it away: only if the user said so."),
    Ask((68714,), r"already an NWM file", "No", "The game would load that .nwm instead of this module. No, then another name."),
    Ask((67399,), r"read only mode", "No", "The file is write-protected, or another program holds it. No, and tell the user."),
    Ask((85585,), r"Could not create backup file", "Yes", "Yes tries once more. Does it ask again? No, and tell the user: the disk is full, or another program holds the file."),
    Ask((58285,), r"backup of the file .* load that instead", "", "Ask the user which of the two counts: the backup may be older."),
    Ask((67277,), r"normal extension for this type", "No", "No, then the file's usual ending."),
    Ask((2379,), r"already exists.*append to it", "Cancel", "Yes adds to that file, but NO OVERWRITES IT. Cancel, then another name, unless the user wants one of the two."),
    Ask((3632,), r"add the new object or replace", "Yes", "Yes adds it. No puts it in the place of the one that is chosen in the list."),
    Ask((2419,), r"Replace the current object", "No", "Yes puts it in the place of the one that is chosen."),
    Ask((67301, 2624, 3041), r"lose your (changes|current)", "No", "Yes throws away what isn't saved yet. No, save first, then once more."),
    # --- by their English words only, from here on in ever wider terms ---
    Ask((), r"save.*(changes|modified)|(changes|modified).*save", "Yes", "Yes keeps the work. No throws it away: only if the user said so."),
    Ask((10388, 2640, 2380, 7822), r"already exists|overwrite|replace", "", "Yes only if it is the thing you are changing on purpose. Otherwise No, and use another name."),
    Ask((58003, 67138, 67201, 67407), r"delete|remove|undone|destroy|lose|lost", "", "Something would be gone for good. Ask the user, unless they asked for exactly this."),
    Ask((), r"is not a valid|invalid (numeric )?input", "OK", "The box takes only a number of that kind. OK, then type it again: digits, and a point for decimals."),
    Ask((57994, 57995, 67087), r"resref|invalid|illegal|must be|cannot be empty|not valid", "OK", "The value isn't allowed. OK, then correct it. Resource names: at most 16 characters, lowercase letters, digits, underscore."),
)


def flat(text):
    return " ".join(text.replace("\\n", " ").split())


def without_area(words):
    """Whether these words say that a module can't be saved, for it has no area yet"""
    return re.search(r"must have at least one area|saves no module that has no area", words) is not None


@functools.cache
def looks(number):
    """How the game's own text of this number looks in a window: its gaps are filled there. None without the game"""
    parts = re.split(r"%+\w", flat(palette.game_text(number)))
    return re.compile(".+?".join(map(re.escape, parts)), re.I) if sum(map(len, parts)) > 20 else None


@functools.lru_cache(64)
def known(words):
    """The Ask that these words of a window are, or None"""
    words = flat(words)
    return next((ask for ask in ASKS for number in ask.numbers if (text := looks(number)) and text.search(words)), None) or next((ask for ask in ASKS if re.search(ask.words, words, re.I)), None)


def advice(words):
    if fault := pitfalls.read(words):
        return f"A fault of the toolset itself. {pitfalls.TYPES[fault.type].means} {pitfalls.TYPES[fault.type].helps}"
    if ask := known(words):
        return ask.means
    return ("Not a known question. Choose the answer that keeps the user's work. If an answer could delete or overwrite something "
            "they didn't mention, ask them.")


def describe(question):
    """What a window asks, what that means, and the exact call for each answer: small models copy it"""
    title, words, buttons = question
    ask, meaning = known(words), advice(words)
    if len(buttons) == 1 and not ask:
        meaning = f"Only a message: {buttons[0]}, then deal with what it says."
    call = 'press_button("{}")'.format
    best = f" Best: {call(ask.button)}." if ask and ask.button in buttons and len(buttons) > 1 else ""
    said = words or "(its text can't be read: see the picture)"
    return f"A WINDOW IS WAITING FOR AN ANSWER: {title!r}: {said}\nButtons: {', '.join(map(call, buttons))}\nMeaning: {meaning}{best}"
