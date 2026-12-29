"""What is said and written in a quest, where the user gave no words of their own: how somebody asks for it, reminds of it and thanks, and the three entries of the journal. Library "campaigns"."""
import re

KNOWN = r"(?:crypt|tomb|grave|forest|woods?|ruins?|cellar|caves?|cavern|mines?|keep|castle|fortress|tower|inn|tavern|temple|church|shrine|house|hall|halls|sewers?|swamp|marsh|moor|desert|mountains?|hills?|pass|valley|lair|den|dungeon|prison|" \
        r"road|bridge|village|town|city|harbou?r|docks?|market|square|street|camp|farm|mill|library|barrow|glade|lake|river|coast|beach|island|garden|yard|shop|smithy|manor|palace|vault|warrens?|maze|labyrinth|deeps?)"
THEM = ((r"daughter|sister|wife|mother|girl|niece|aunt|queen|princess|lady|priestess|witch|maid|woman|cow|mare", "her"), (r"son|brother|husband|father|boy|nephew|uncle|king|prince|lord|priest|man", "him"))
READY = {"fetch": "I have {it}.", "gather": "Here they are.", "kill": "It is done.", "bring": "It is delivered.", "talk": "I have talked to {to}.", "reach": "I was there.", "home": "Here {them} {is_}, safe and sound."}
HELP, YES, NO, WHAT, BYE, COME, THERE = "Can I help you with anything?", "I will do it.", "Not now.", "What was I to do?", "Farewell.", "Come with me.", "We are there."


def place(title):
    """" in the Old Crypt", " in Fort Elm" """
    if not title:
        return ""
    name = re.sub(r"^The\s+", "the ", title)
    settled = re.search(r"\w\s+(?:Harbou?r|Village|Town|City)$", name)  # Salt Harbor is a name, as Fort Elm is, and an Old Crypt is one of many
    return f" in {'the ' if not name.startswith('the ') and not settled and re.search(rf'{KNOWN}$', name, re.I) else ''}{name}"


def is_place(words):
    return bool(re.search(rf"\b{KNOWN}$", words.strip(), re.I))


def them(what, many=1):
    if many != 1:
        return "them"
    return next((one for words, one in THEM if re.search(rf"\b(?:{words})\b", what, re.I)), "")


def named(who):
    """"the old hermit" -> "the old hermit", "a baker: fat" -> "the baker", "Marta" -> "Marta" """
    return re.sub(r"^(?:an?|some)\s+", "the ", who.split(":")[0].split(",")[0].strip())


KIN = r"\b(?:daughter|son|child(?:ren)?|wife|husband|brother|sister|father|mother|friend|boy|girl|baby|niece|nephew|uncle|aunt|cousin|apprentice|servant|dog|cat|horse|cow|sheep|goat|donkey|pony)s?$"


def words_of(quest, where, goal_at, giver, spot=("", "")):
    """{"asks", "waits", "thanks", "later", "goes", "10", "20", "30", "ready", "them": text}. The user's own words stand before ours. where: the title of the area of who asks, goal_at: of what they ask for, giver: their name,
    spot: what stands before that place, see questing.in_words"""
    own = quest.what.startswith(f"{giver}'s ") or bool(re.match(r"[\w' -]+?['’]s\s", quest.what))
    thing = quest.what.split("'s ", 1)[-1] if own else quest.what
    short = re.split(r"['’]s\s+", thing)[-1]  # for others Marta has lost a ring, and not a mother's ring
    kin = quest.goal == "home" and bool(re.search(KIN, quest.what, re.I))
    number = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 12: "twelve"}.get(quest.many, str(quest.many))
    proper = quest.what[:1].isupper() and not own
    full = f"{number} {quest.what}" if quest.many > 1 else quest.what if proper or own else f"{named(giver)}'s {thing}" if kin else f"the {quest.what}"  # for others: Marta's ring, the silver amulet, ten wolf pelts
    mine = f"my {thing}" if own or kin and not proper else f"a{'n' * (thing[:1] in 'aeiou')} {thing}" if quest.goal == "bring" and quest.many == 1 and not proper else full
    to, at, lost = named(quest.to), *(one + place(goal_at) for one in spot)
    it = {"home": them(quest.what) or "them", "kill": "them" if quest.many != 1 else "it"}.get(quest.goal, "them" if quest.many != 1 else "it")
    here = {"giver": named(giver), "Giver": named(giver)[:1].upper() + named(giver)[1:], "home": place(where), "at": at, "lost": lost, "thing": full, "Thing": full[:1].upper() + full[1:], "mine": mine,
            "Mine": mine[:1].upper() + mine[1:], "to": to, "To": to[:1].upper() + to[1:], "it": it, "is_": "is" if quest.many == 1 else "are", "has": "has" if quest.many == 1 else "have", "place": goal_place(goal_at)}
    said = {
        "fetch": ("I have lost {mine}{lost}. Will you find it and bring it back to me?" if own else "I am looking for {mine}. It must be{at}. Will you bring it to me?" if at else "I am looking for {mine}. Will you bring it to me?",
                  "Have you found {mine} yet?", "You have found {mine}! Thank you.", ("{Giver}{home} has lost a" + "n" * (short[:1].lower() in "aeiou") + " " + short + " and asks for it back." if own else "{Giver}{home} is looking for {thing}.") + (" It must be{at}." if at else ""),
                  "{Thing} is found. {Giver}{home} is waiting for it.", "{Giver} has the " + short + " back." if own else "{Giver} has {thing} now."),
        "gather": ("I need {mine}{at}. Will you bring them to me?" if not at else "I need {mine}. You find them{at}. Will you bring them to me?", "Do you have them all yet?", "That is all of them. Thank you!", "{Giver}{home} needs {thing}." + (" They are{at}." if at else ""),
                   "There are {thing} in my bag. {Giver}{home} is waiting for them.", "{Giver} has {thing}."),
        "kill": ("{Mine}{at} {has} to die. Will you see to it?", "Are they dead yet?" if quest.many != 1 else "Is it done yet?", "So it is done. Thank you, we can sleep again.", "{Giver}{home} wants {thing}{at} dead.", "{Thing}{at} {is_} dead. {Giver}{home} will be glad to hear it.",
                 "{Thing}{at} {is_} dead, and {giver} knows it."),
        "bring": ("I have something here that must get to {to}{at}: {mine}. Will you take it there?", "Does {to} have it yet?", "It has arrived? Thank you!", "{Giver}{home} gave me {mine} for {to}{at}.", "{To} has {thing}. {Giver}{home} is waiting for the news.", "{Giver} knows that {to} has {thing}."),
        "talk": ("Somebody has to talk to {to}{at}. Will you go there for me?", "Have you talked to {to} yet?", "So {to} knows. Thank you!", "{Giver}{home} wants me to talk to {to}{at}.", "I have talked to {to}. {Giver}{home} wants to hear of it.", "{Giver} knows what {to} said."),
        "reach": ("Nobody has been{at} for a long time. Will you go there and tell me what you find?", "Have you been there yet?", "So that is how it looks there. Thank you!", "{Giver}{home} wants to know what is{at}.", "I was{at}. {Giver}{home} wants to hear of it.", "{Giver} knows what is{at}."),
        "home": ("{Mine} is{at} and can't come back alone. Will you bring {it} to me?" if at else "Will you bring {mine} to me?", "Where is {mine}?", "{Mine}! You are back! Thank you, stranger.", "{Giver}{home} asks me to bring {thing} home." + (" We should look{at}." if at else ""),
                 "{Thing} is coming with me. {Giver}{home} is waiting.", "{Thing} is home again."),
    }[quest.goal]
    out = dict(zip(("asks", "waits", "thanks", "10", "20", "30"), said))
    if quest.goal == "home" and quest.to:  # they walk along to another area, and it is they who thank there. Whoever asks may be somebody else
        alone = re.sub(r'^(?:the|an?) ', '', named(giver)).lower() == quest.what.lower()
        out |= {"asks": f"{'I have' if alone else '{Mine} has'} to get to {{place}}, and the way is no good for one alone. Will you {'come with me' if alone else 'go along'}?", "waits": "How far is it still?" if alone else "Are they{at} yet?",
                "thanks": "We are there! I would not have made it alone.", "10": "{Giver}{home} wants to get to {place}, and not alone." if alone else "{Giver}{home} asks me to bring {thing} to {place}.", "20": "We are{at}. {Thing} wants to say something.",
                "30": "{Thing} is safe{at}."}
    out = {name: text.format(**here) for name, text in out.items()} | {"later": "Thank you again for your help.", "goes": "Thank you! I will wait here.", "ready": READY[quest.goal].format(**here | {"them": {"her": "she", "him": "he"}.get(it, "they"), "is_": "is" if it in ("her", "him") else "are"}),
                                                                         "given": {"bring": f"{'This is' if quest.many == 1 else 'These are'} for me? Thank you.", "talk": "So that is why you came. Tell them that I have heard it."}.get(quest.goal, ""), "joins": "I am ready. Shall we go?" if quest.to else "Did somebody send you? Please, take me with you!"}
    pays = " and ".join(filter(None, (f"{quest.gold:,} gold" if quest.gold else "", f"a{'n' * (quest.gives[:1].lower() in 'aeiou')} {quest.gives}" if quest.gives else "")))
    if pays:
        out["asks"] = re.sub(r"\s*(?=[^.!?:]*\?$)", f" I will give you {pays} for {'them' if quest.goal == 'gather' else 'it'}. ", out["asks"], count=1).strip()
    return out | quest.says


def goal_place(title):
    return place(title)[4:]
