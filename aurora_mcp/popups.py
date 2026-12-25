"""What the toolset's question and error windows mean, so that they are noticed and answered sensibly."""
import re

import pitfalls

KNOWN = (
    (r"did not close properly", "A backup of a session that was cut off. If everything was saved, No. If unsaved work is missing, Yes. "
                                "Not sure: ask the user, because No deletes that backup."),
    (r"no .?void main", "Fine only for an include file or a conditional script (StartingConditional: Yes). For any other script "
                        "its text is broken: No, look at the code, and write it again."),
    (r"invalid locations", "THE AREA IS NOT SAVED: a creature stands where nobody can walk, such as in trees, in a wall or in deep water. "
                           "OK, then move it: its right-click command 'Adjust Location'."),
    (r"original link will be overwritten", "One of the two leads somewhere already, and that way would be lost. Yes only if the user wants "
                                           "it changed. Otherwise No, and take another door or trigger."),
    (r"has not been given a tag", "Its tag is the one every object of its kind gets, so the link could lead to the wrong one. No, then Cancel until "
                                  "the area is back, give it a tag of its own with set_properties, and link again."),
    (r"requires that the current area be saved", "Normal when linking two areas: Yes."),
    (r"script resource .* not found", "An #include names a file that doesn't exist. OK, then correct the name, or write and save that "
                                      "include first."),
    (r"maximum of \d+ .*spells", "Many standard creatures have more spells than their class allows. Yes keeps them."),
    (r"change the list of Hak", "Normal when adding a hak: Yes. The toolset then builds the whole module again, which can take minutes."),
    (r"could not delete the temporary", "Harmless: OK. The folder is removed when the toolset closes."),
    (r"save.*(changes|modified)|(changes|modified).*save", "Yes keeps the work. No throws it away: only if the user said so."),
    (r"already exists|overwrite|replace", "Yes only if it is the thing you are changing on purpose. Otherwise No, and use another name."),
    (r"delete|remove|undone|destroy|lose|lost", "Something would be gone for good. Ask the user, unless they asked for exactly this."),
    (r"is not a valid|invalid (numeric )?input", "The box takes only a number of that kind. OK, then type it again: digits, and a point for decimals."),
    (r"same filename as the currently open area", "An area can't be imported in place of one that is open. OK, open another one, close its tab (choose_tab, right-click: Close), and import again."),
    (r"resref|invalid|illegal|must be|cannot be empty|not valid", "The value isn't allowed. OK, then correct it. Resource names: at most 16 "
                                                                  "characters, lowercase letters, digits, underscore."),
)


def advice(words):
    if fault := pitfalls.read(words):
        return f"A fault of the toolset itself. {pitfalls.TYPES[fault.type].means} {pitfalls.TYPES[fault.type].helps}"
    for pattern, meaning in KNOWN:
        if re.search(pattern, words, re.I | re.S):
            return meaning
    return ("Not a known question. Choose the answer that keeps the user's work. If an answer could delete or overwrite something "
            "they didn't mention, ask them.")


def describe(question):
    title, words, buttons = question
    meaning = advice(words)
    if len(buttons) == 1 and meaning.startswith("Not a known"):
        meaning = f"Only a message: {buttons[0]}, then deal with what it says."
    said = words or "(its text can't be read: see the picture)"
    return f"A WINDOW IS WAITING FOR AN ANSWER: {title!r}: {said}\nButtons: {', '.join(buttons)}\nMeaning: {meaning}"
