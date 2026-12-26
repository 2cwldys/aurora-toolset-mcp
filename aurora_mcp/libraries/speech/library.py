"""Conversations that are spoken aloud: what this library brings along. speech.py knows who says what, casting.py which voice fits, saying.py how a line is said, speaker.py what speaks"""
import shelf
import speaker
import speech
from shelf import Library

here = Library(__file__, "1.0", "conversations spoken aloud: a voice for each person that fits who they are, made on this computer",
               words=r"\b(?:voices?|spoken|aloud|out loud|voice-?over)\b", parts=[["a voice", r"\b(?:voices?|aloud|out loud)\b", "give_voice, the names of those who shall speak"]],
               traps={"give_voice": "It speaks what stands in their conversation, so that comes first: make_person(\"... who says 'Welcome!'\") or write_conversation"},
               tries=[("an old innkeeper who says 'Come in, the soup is hot!', and I want to hear his voice", {
                   "the innkeeper": lambda old, new: bool(new.who(".*innkeeper")),
                   "his voice": lambda old, new: any(line.sound for name, data in new.files.items() if name.endswith(".dlg") for line in speech.dialogs.said_in(data))})])


@here.tool(doing="Gives a voice: {who}", whole=True, sees=speech.seen, looks=lambda given: not speaker.now())  # shown first in any case, unless nothing can speak here: then it only says so
def give_voice(who: str, area: str = "", hak: str = "my_things"):
    """Speaks conversations aloud: "the king", "Marta: older".

    "the king and his servants": each person gets a voice that fits them. One sentence in each line, also "everybody", "voice 2 for Marta". Whom you name must have a conversation; all that they say in it is spoken, brackets and *gestures* aren't: [whispers], [shouts], [laughs], [sad], [tired] tell how it is said. "the guard whispers 'Halt!'" is for one line.
    What can be said of a voice: old, young, child, deep, high, gruff, gentle, slow, quick, a dwarf, a giant, a ghost, a man, a woman, and older, younger, deeper, higher, rougher, slower, faster than now.
    The voice stays with the person. Call it again after their conversation has changed: only new lines are spoken. "Marta: silent" takes it away, and "say Xvim as Zvim" teaches a name for good.
    A line that has a sound of the user's own keeps it, unless you add "instead of their own". area: only those who stand there."""
    return speech.given(who, area, hak)


shelf.LOOSE.append(speech.loose)
shelf.ALOUD.append(speech.aloud)
