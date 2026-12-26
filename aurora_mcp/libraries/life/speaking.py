"""What people answer when a player clicks on them: whoever stands in an area without a conversation gets one short line that suits what they are, another one for each of them.
Part of the library "life". Lines that somebody murmurs by itself are in doing.py; whole conversations are written with write_conversation, and stay as they are."""
import re

from nwn import gff

import creatures
import dialogs
import doing
import footprint
from module_check import load_gff

ALL = r"(?:they|every ?(?:body|one)(?: here| there)?|all(?: of them| people| the people)?|each(?: of them| one| person)?|the others)"
SPEECH = r"(?:dialogues?|dialogs?|conversations?|words|lines|something to say|a line|a few words)"
VISITOR = r"(?:when (?:one |you |players? |somebody )?(?:clicks?|speaks?|talks?|spoken|asks?)[^,.;]*|(?:to|with) (?:the )?(?:players?|visitors?))"
WANTED = re.compile(rf"\s*[,;.]?\s*(?:\band\s+)?\b(?:(?:{ALL}|who|that)\s+)?(?:(?:all|each|also|shall|should|can|must)\s+)*(?:"
                    rf"(?:do|write|make|give|add|invent)\s+(?:(?:their|his|her|the|them|him|everybody|everyone|all|each|of|own|some)\s+)*{SPEECH}(?:\s*(?:,|and)\s*{SPEECH})*(?:\s+of (?:their|his|her) own)?"
                    rf"|(?:has|have|having|with|gets?)\s+(?:(?:their|his|her|own|some|a|few|other|different)\s+)*(?:something|words?|lines?|dialogues?|dialogs?|conversations?)(?:\s+of (?:their|his|her) own)?(?:\s+to say)?"
                    rf"|(?<=they )(?:all )?(?:talk|speak)(?=\s*(?:$|[,.;]|(?:to|with) (?:the )?(?:players?|visitors?)))"
                    rf"|(?:talks?|speaks?|answers?)(?=\s+(?:to|with) (?:the )?(?:players?|visitors?)))(?:\s+{VISITOR})?(?=\s*(?:$|[,.;]|and\b))", re.I)
MUTE = {8, 9, 10, 16, 19, 25, 29}  # racialtypes.2da: animals, beasts, constructs, elementals, magical beasts, vermin, oozes
HOSTILE = 1  # repute.fac: who attacks at once

SHIP = "The sea gives, and the sea takes.", "Mind the ropes, they bite.", "Red sky this morning. I don't like it.", "Three weeks out, and not one decent meal.", "Ask the captain. I only pull what I'm told to pull.", "I can't swim. Don't tell the others.", "Once around the cape, and you will know every knot."
# By what somebody is called, asked before their trade: trades are about what one does in a room, and a sailor does the same there as a farmer
ROLES = (
    (r"captains?|skippers?|first mates?|boatswains?|bosuns?|helmsm[ae]n|quartermasters?", ("My ship, my rules. Remember that, and we get along.", "We sail with the tide, with you or without you.", "Keep out of the crew's way and you'll keep your fingers.", "I have seen worse storms. Not many.", "Every plank here has a story, and most are true.")),
    (r"sailors?|deck ?hands?|seam[ae]n|crewm[ae]n|crew|pirates?|cabin boys?|fisherm[ae]n|dock ?workers?", SHIP),
    (r"acolytes?|novices?|altar (?:boys?|girls?)", ("I have only been here since spring.", "Quietly, please. The others are praying.", "I still mix up the second and the third verse.", "Shall I light a candle for you?", "The high priest sees everything. Everything.")),
)
WORDS = {
    "ruler": ("Speak, but be brief. The day is short.", "You stand before the throne. What do you want?", "Those who serve me well are not forgotten.", "Rise. I have seen enough bent backs today."),
    "consort": ("Welcome. You must be tired from the road.", "Don't let the court frighten you. Half of it is only hats.", "Speak to me first, if the matter is delicate.", "I am glad to see a new face here."),
    "couple": ("Isn't it a wonderful day?", "I hardly slept last night!", "Thank you for coming. It means a lot to us.", "Have you seen my ring? No, wait, here it is."),
    "witness": ("I promised not to cry. I lied.", "The flowers were my idea.", "We have known each other since we were children.", "Shh, it is about to begin!"),
    "guard": ("Halt. State your business.", "No trouble on my watch, understood?", "All quiet so far. Keep it that way.", "Hands where I can see them, friend.", "Twelve hours on my feet, and nobody brings a chair.", "I would rather be bored than sorry."),
    "servant": ("How may I serve you?", "The feast is nearly ready, if you will be patient.", "Please, not on the clean floor!", "I have served this house since I was a child.", "If you need anything, just ring.", "I hear nothing and I see nothing. It is safer.", "Forgive me, I must see to the guests.",
                "Have you eaten? You look as if you hadn't.", "The good silver is out today. Somebody important must be here.", "One more tray, and then I sit down. That's what I say every day."),
    "cook": ("Out of my kitchen, unless you can peel!", "Taste this. No, not that one!", "The secret is butter. The other secret is more butter.", "Who took my good knife?", "Hungry people first, curious people later."),
    "jester": ("Knock, knock! No? Nobody ever plays along.", "I am the only one here who may tell the truth.", "What is the difference between you and a turnip? Take your time.", "Laugh now. It costs the same."),
    "bard": ("Any song you like, as long as I know it.", "I am working on a ballad. Do something heroic, would you?", "The strings are damp. That is my excuse today.", "Every tavern pays differently. This one pays in soup."),
    "innkeeper": ("Sit down, stranger! What will it be?", "A bed, a meal, or gossip? The last one is free.", "Pay first. Nothing personal.", "We have stew. We always have stew."),
    "smith": ("Need an edge on that blade?", "Good steel takes time. Bad steel takes your life.", "Don't touch that, it's hot.", "If it is broken, I have seen worse."),
    "priest": ("Peace be with you, traveller.", "All who come in good faith are welcome here.", "You carry a burden. Set it down for a moment.", "The bell rings at dusk. Stay, if you like.", "Even the gods need somebody to sweep the steps."),
    "worshipper": ("I have walked nine days to be here.", "Please, I am praying.", "It is so quiet here. One hears oneself think.", "I asked for a sign. Are you the sign?"),
    "prisoner": ("It wasn't me. Ask anybody!", "Have you got some bread? Or a file?", "What day is it?", "You learn to count stones in here."),
    "drunk": ("You there! Yes, both of you!", "I am not drunk. The floor is.", "Tell my wife I went home. Hours ago.", "This is the best ale in the world. What was it called?", "Shh. The chair moved. I saw it."),
    "beggar": ("A coin, kind stranger?", "I had a house once, you know.", "I see everything from down here.", "Bless you, bless you. Even for nothing."),
    "merchant": ("Look as long as you like. Buying is better, though.", "For you, a special price. The same one as for everybody.", "Fresh in this morning, and gone by tonight!", "I buy, I sell, I never ask where from."),
    "scholar": ("Careful, those pages are older than your family.", "Hm? Oh. A visitor. How unusual.", "Do you know what everybody gets wrong about dragons?", "I had a thought just now, and you walked right through it."),
    "child": ("Are you a real adventurer?", "I'm not supposed to talk to strangers.", "Do you want to see my frog?", "When I'm big, I'll have a sword, too!"),
    "farmer": ("The work doesn't do itself.", "Too much rain, too little rain. It's always one of them.", "My back tells the weather better than any sage.", "You're standing on my good patch."),
    "guest": ("Have we met? I never forget a hat.", "Try the wine, before the others find it.", "I only came for the food, between you and me.", "They say the northern road is closed again.", "What a splendid evening, don't you think?", "My cousin saw a dragon once. He says.",
              "I was promised music. Where is the music?", "You must tell me who made your boots."),
    "": ("Good day to you.", "I don't think I have seen you here before.", "Strange times, aren't they?", "I can't complain. Well, I can, but nobody listens.", "Watch your step out there.", "They say all sorts of things. I only listen."),
}
ROLES += (r"servers?|cup ?bearers?|(?:kitchen )?helpers?|valets?", WORDS["servant"]),


def asked(lines):
    """shelf.Life.asked: whether people shall have something to say -> (the lines without that, "all" if a line says nothing else, "new" if it is about those of this call, "" if nobody said it)"""
    out, who = [], ""
    for line in lines:
        rest = WANTED.sub(" ", line)
        if " ".join(rest.split()) == " ".join(line.split()):
            out.append(line)
        elif len(re.sub(rf"\b(?:{ALL}|and|who|please|also)\b|\W", "", rest, flags=re.I)) < 3:
            who = "all"
        else:
            out.append(" ".join(re.sub(r"\s+([,.;])", r"\1", rest).split()).strip(" ,;"))
            who = who or "new"
    return out, who


def words_for(text):
    """All the lines that suit somebody, by what is said about them"""
    head = re.sub(r"^(?:[^:]{0,40}:\s+)+", "", str(text).rpartition(" | ")[2] or str(text)).lower()
    return next((said for words, said in ROLES if re.search(rf"\b(?:{words})\b", re.split(r"\b(?:with|who|that|in|of)\b", head)[0])), None) or (WORDS[trade] if (trade := doing.trade_of(text)) in WORDS and trade else "")


def silent(files, area, before=None):
    """[the number of each creature of an area who could speak and has no conversation]. before: the .git as it was, for only those who are new since then"""
    there = lambda data: load_gff(data)[0].get("Creature List", ())
    key = lambda one: (str(one.get("Tag", "")), round(float(one.get("XPosition", 0)), 1), round(float(one.get("YPosition", 0)), 1))
    old = {key(one) for one in there(before)} if before else set()
    return [n for n, one in enumerate(there(files[f"{area}.git"])) if not str(one.get("Conversation", "")).strip() and int(one.get("Race", 6)) not in MUTE and int(one.get("FactionID", 2)) != HOSTILE and key(one) not in old]


def voiced(work, area, who, before=None):
    """shelf.Life.voiced: those who are silent get a line of their own, see asked. before: the .git before this call -> [what is told]. If nobody asked for it, only who is silent"""
    if who:
        plan = work.plan()
    kept = plan.drv.check.kept if who else work.drv.check.files()
    if f"{area}.git" not in kept:  # nothing was saved yet, so nobody stands there
        return []
    mute = silent(kept, area, None if who == "all" else before)
    root, kind = load_gff(kept[f"{area}.git"])
    name_of = lambda one: creatures.called(one) or str(one.get("Tag", ""))
    if not who:
        names = list(dict.fromkeys(name_of(root["Creature List"][n]) for n in mute))
        return [f"Silent when a player clicks on them: {', '.join(names[:6])}{f' and {len(names) - 6} more' if len(names) > 6 else ''}. Shall they speak? make_person(\"everybody has something to say\", area=\"{area}\")"] if len(mute) > 2 else []
    used, told = {}, []
    for n in mute:
        one = root["Creature List"][n]
        code = str(one.get("TemplateResRef", "")).lower()
        print_, its = load_gff(kept[f"{code}.utc"]) if f"{code}.utc" in kept else (None, None)
        name = name_of(one)
        pool = words_for(footprint.own_words((print_ or {}).get("Comment", ""))) or words_for(name) or WORDS[""]
        count = used.setdefault(pool, {})
        first = sum(map(ord, name)) % len(pool)  # not all guards of the world begin with the same one
        line = min(pool[first:] + pool[:first], key=lambda one_: count.get(one_, 0))
        count[line] = count.get(line, 0) + 1
        talk, files = dialogs.file_for(name, [line], kept)
        kept.update(files)
        one["Conversation"] = gff.ResRef(talk)
        if print_ is not None and not str(print_.get("Conversation", "")).strip():  # the first of them speaks for the blueprint, so that a talk written later reaches them both
            print_["Conversation"] = gff.ResRef(talk)
            plan.kept(f"{code}.utc", print_, its)
        told.append(f"{name}: '{line}'")
    if not told:
        return ["Everybody there has something to say already."]
    plan.kept(f"{area}.git", root, kind)
    return [f"A line for each who had none, when a player clicks on them: {'; '.join(told[:30])}. For a whole conversation: write_conversation", *work.brought(plan, area)]
