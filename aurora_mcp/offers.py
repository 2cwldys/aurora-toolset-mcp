"""What a library can do besides, if the user likes it, such as pictures of how something could look before it is made. It stays off until they turn it on: with its switch on the preview page, in the
chat, or in settings.txt. Once in each talk the page asks whether they want it, in a small card beside what is shown, where it stands in nobody's way. Whoever says no is told how to turn it on later"""
import sys

import settings
import shelf

ASK, ON, LATER, OFF = "ask", "on", "later", "off"
asked = {}  # {the setting: (the tool, what it got)} for which the user was asked in this talk


def named(setting):
    return next((one for one in shelf.OFFERS if one.setting == setting), None)


def switches():
    """What the page needs for the switch of each"""
    return [{"name": one.setting, "title": one.title, "on": settings.of(one.setting) == ON, "about": one.about} for one in shelf.OFFERS]


def card(tool, given):
    """What the page asks beside a preview, or None: the user has decided already, was asked in this talk, or no library can help with this"""
    for one in shelf.OFFERS:
        if settings.of(one.setting) != ASK or one.setting in asked:
            continue
        try:
            text = one.fits(tool, given) or next(filter(None, (fits(tool, given) for setting, fits, _ in shelf.HELPED if setting == one.setting)), "")
        except Exception as err:  # the card comes at the end of an answer, and what was just made must not be lost for it
            text, asked[one.setting] = "", (tool, given)
            print(f"{one.title} can't be offered: {type(err).__name__}: {err}", file=sys.stderr)
        if text:
            asked[one.setting] = tool, given
            back = f"The switch {one.title} on this page turns it on whenever you like."
            return {"id": f"offer {one.setting}", "title": f"{one.title}?", "text": text, "beside": True, "words": "",
                    "answers": [[ON, one.yes, f"{one.title}: on. The same switch turns it off again."], [LATER, "Not now", f"Not now. {back}"], [OFF, "Don't ask again", f"It won't ask again. {back}"]]}
    return None


def answered(setting, answer):
    """The user pressed a button of the card, or the switch -> what their agent has to know about it, or "" """
    one = named(setting)
    if not one or answer not in (ON, LATER, OFF):
        return ""
    asked.setdefault(setting, ("", {}))  # whoever has used the switch needs no card any more
    if answer != LATER or answer in settings.KNOWN.get(setting, ({}, ""))[0]:  # a not now is only kept where somebody would be asked again with each start
        settings.put(setting, answer)
    then = next((then for its, fits, then in shelf.HELPED if its == setting and asked[setting][0] and fits(*asked[setting])), one.then)  # the card was about that
    return then(*asked[setting]) if answer == ON else f"{one.title}: off. Go on without it, and don't ask for it again." if answer == OFF else ""
