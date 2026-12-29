"""Conversations that are spoken aloud: what this library brings along. speech.py knows who says what, casting.py which voice fits, saying.py how a line is said, speaker.py what speaks, voicesets.py what they
call and cry out beside that"""
import shelf
import speaker
import speech
import voicesets
from shelf import Giver, Library, Net, Offer

here = Library(__file__, "1.0", "conversations spoken aloud: a voice for each person that fits who they are, made on this computer",
               words=r"\b(?:voices?|spoken|aloud|out loud|voice-?over)\b", parts=[["a voice", r"\b(?:voices?|aloud|out loud)\b", "give_voice, the names of those who shall speak"]],
               settings={speaker.SETTING: ({"ask": "the plain voice of this computer speaks, and the preview page asks once in a talk whether you want natural ones", "on": "natural voices, another one for each person, in English: lively ones with accents and moods on a graphics card of NVIDIA, else smaller ones",
                                            "off": "the plain voice of this computer, and no question about it"}, "Which voices speak the conversations. The switch Natural voices on the preview page changes this, too"),
                         speaker.UPDATES: ({"on": "once a week they look for newer programs, try them, and take them only if they speak as well", "off": "they stay as they are"}, "Whether the natural voices keep themselves up to date")},
               online={speaker.NET: Net("fetch the voice actors", "fetch natural voices once, about 6.4 GB for a graphics card of NVIDIA with 6 GB or more, else about 380 MB",
                                        "The Aurora agent wants to fetch natural voices once, from huggingface.co, files.pythonhosted.org and download.pytorch.org: about 6.4 GB for a graphics card of NVIDIA with 6 GB or more, else about 380 MB. "
                                        "They speak on your computer, and nothing you write is sent anywhere. Is that all right?",
                                        instead="the plain voice of this computer"),
                       speaker.NATURAL.net: Net("fetch the voices", "fetch the smaller natural voices once, about 380 MB, and look once a week for newer programs",
                                                "The Aurora agent wants to fetch natural voices from huggingface.co and files.pythonhosted.org, about 380 MB, once. They speak on your computer, and nothing you write is sent anywhere. Is that all right?",
                                                instead="the plain voice of this computer")},
               traps={"give_voice": "It speaks what stands in their conversation, so that comes first: make_person(\"... who says 'Welcome!'\") or write_conversation"},
               tries=[("an old innkeeper who says 'Come in, the soup is hot!', and I want to hear his voice", {
                   "the innkeeper": lambda old, new: bool(new.who(".*innkeeper")),
                   "his voice": lambda old, new: any(line.sound for name, data in new.files.items() if name.endswith(".dlg") for line in speech.dialogs.said_in(data))})])


shelf.OFFERS.append(Offer(speaker.SETTING, "Natural voices", "The people of your module speak with natural voices, another one for each of them. They are made on your computer, in English.",
                          speaker.offered, "Yes, fetch them", speaker.wanted))
shelf.NEWS.append(speaker.NATURAL.told)


def seen(who, area="", hak="my_things"):
    """shelf.Tool.sees: one page to listen to, for conversations and voice sets"""
    orders, rest = voicesets.parted(who)
    if not orders:
        return speech.seen(who, area, hak)
    parts, titles, said = voicesets.parts_of(orders)
    more = speech.parts_of(rest, area) if rest else ([], [], [])
    return speech.shown(who, parts + more[0], titles + more[1], said + more[2])


@here.tool(asks=(speaker.NET, lambda given: speaker.lacking() and not speaker.allowed.may_go_online(speaker.best().net)), doing="Gives a voice: {who}", whole=True, sees=seen,
           goes_by=lambda given: speaker.now().name if speaker.now() else "", looks=lambda given: speaker.lacking() or not speaker.now())  # shown first in any case, unless nothing can speak yet: then it only says so
def give_voice(who: str, area: str = "", hak: str = "my_things"):
    """Speaks conversations aloud: "the king", "Marta: older".

    "the king and his servants": each person gets a voice that fits them. One sentence in each line, also "everybody", "voice 2 for Marta". Whom you name must have a conversation; all that they say in it is spoken, brackets and *gestures* aren't: [whispers], [shouts], [laughs], [sad], [tired] tell how it is said. "the guard whispers 'Halt!'" is for one line.
    What can be said of a voice: old, young, child, deep, high, gruff, gentle, slow, quick, a dwarf, a giant, a ghost, a man, a woman, and older, younger, deeper, higher, rougher, slower, faster than now. The lively natural voices understand any words: "Grom: with a Norwegian accent, tired of life".
    Somebody shall say more in the voice they have? Give their name alone: each word about a voice makes another one.
    The voice stays with the person. Call it again after their conversation has changed: only new lines are spoken. "Marta: silent" takes it away, and "say Xvim as Zvim" teaches a name for good.
    A voice set is what somebody calls, answers and cries out beside their conversation: 'voice set "Brunhild" for players: a gruff dwarf woman' is one that players can choose when they make a character, "the race of frost dwarves: deep, slow" one for all of a race, "a voice set for Marta" one in the voice she talks with. Lines below it are for single places: 'battle cry: "For the deep halls!"', "laugh: C:/my/laugh.wav". See guide("speech").
    A line that has a sound of the user's own keeps it, unless you add "instead of their own". area: only those who stand there."""
    orders, rest = voicesets.parted(who)
    if not orders or speaker.lacking() or not speaker.now():
        return speech.given(who, area, hak)
    return "\n".join([voicesets.given(orders, hak), *([speech.given(rest, area, hak)] if rest else [])])


shelf.LOOSE.append(speech.loose)
shelf.ALOUD.append(speech.aloud)
shelf.GIVERS.append(Giver(lambda line, haks: (line, None), voicesets.give, lambda gift: "", before=voicesets.before, seen=voicesets.seen))
