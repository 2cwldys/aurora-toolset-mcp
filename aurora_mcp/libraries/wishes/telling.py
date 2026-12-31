"""What somebody shall tell, ask or decide in a wish, and the quest that comes of it, written out as the calls that make it: short lines from the user's own words, so that a small model or no model at all
can bring them. For demands.PLACED, when all of the wish is heard. Who wants other words has a talk to change then, and none to begin."""
import json
import re

import demands
import dialogs
import cast
import favors
import furniture
import palette
import pasts
import ready
import tasks
import whereto
from demands import Demand

AWAY = r"(?:never (?:arrived|came (?:back|home)|returned)|did(?: not|n't) (?:arrive|come (?:back|home)|return)|(?:is|are|was|were) (?:gone|missing|lost|stolen|kidnapped|abducted)|disappeared|vanished)"
GONE = re.compile(rf"(?P<what>(?:an?|the|his|her|their|our|my)\s+(?:(?!that\b|which\b|who\b)[\w'’-]+\s*){{1,3}}?)(?:,[^,.;]*,)?\s*\b(?:(?:that|which|who)\s+)?(?P<how>{AWAY})\b", re.I)
FOES = favors.FOES
WOMAN = re.compile(r"(?:ess|woman|wife|mother|lady|queen|girl|sister|daughter|widow|maid|\bnun|\bwitch|\bhag)\b", re.I)
BEAST = re.compile(r"\b(?:dogs?|cats?|horses?|chickens?|animals?|birds?|sheep|goats?|cows?|pigs?|hens?|golems?)$", re.I)
CHILD = re.compile(r"\b(?:child|children|boys?|girls?|kids?)$", re.I)
GIVES = re.compile(r"\bgives? (?:the|a|his|her) quest\b", re.I)
GREETS = re.compile(r"\b(?:greets?|invites?|welcomes?)\s+(?:the\s+)?(?:players?|visitors?|guests?|everybody|everyone)\b", re.I)
BEGS = re.compile(r"\bbegs?\s+for\s+(?P<what>[\w' -]+?)(?=\s*(?:[,.;:]|\band\b|$))", re.I)
AFTER = {"the way": "how it happened"}
ASKS_FOR = re.compile(rf"\b(?:asks?|demands?|wants?)\s+(?:(?:(?:the|every)\s+)?(?:players?|visitors?|strangers?|guests?|travell?ers?)\s+|(?:every|any)(?:body|one)\s+)?(?:for\s+|to (?:hear|see)\s+)?(?:the|a|an|your|his|her|their)\s+(?P<what>{demands.LET_IN})\b", re.I)
WORDS_KEPT = ("Black Ladder", "Silver Rat", "Cold Ashes", "Blind Moon", "Third Bell", "Empty Purse")  # passwords, one for each wish
ABOUT = re.compile(r"\b(?:tells?|telling|speaks?|talks?|warns?|says?|explains?|complains?|confess(?:es)?|admits?|reveals?|whispers?|suspects?|knows?|wants?|demands?)\s+(?:(?:to\s+)?(?:(?:the|his|her|their|all|some)\s+(?:[\w'’-]+\s+)?(?!(?:of|about|how|why|when|where|who|what|that)\b)[\w'’-]+(?=\s+(?:of|about|how|why|when|where|who|what|that)\b)|(?:the\s+)?(?:players?|everybody|everyone|him|her|them|visitors?))\s+)?(?:(?P<of>of|about)\s+)?(?P<topic>.+)$", re.I)
SCRIPTS = {
    "quest_at": 'int StartingConditional()\n{\n    // The parameters: quest, the tag in the journal, and step, how far the player is with it. 0: not begun\n    object oPC = GetPCSpeaker();\n'
                '    return GetLocalInt(oPC, "NW_JOURNAL_ENTRY" + GetScriptParam("quest")) == StringToInt(GetScriptParam("step"));\n}\n',
    "quest_reward": 'void main()\n{\n    // The parameters: gold and xp\n    object oPC = GetPCSpeaker();\n    GiveGoldToCreature(oPC, StringToInt(GetScriptParam("gold")));\n    GiveXPToCreature(oPC, StringToInt(GetScriptParam("xp")));\n}\n',
    "quest_gift": 'void main()\n{\n    // The parameters: gold, xp and item, the file name of what they get\n    object oPC = GetPCSpeaker();\n    if (GetScriptParam("item") != "") CreateItemOnObject(GetScriptParam("item"), oPC);\n'
                  '    GiveGoldToCreature(oPC, StringToInt(GetScriptParam("gold")));\n    GiveXPToCreature(oPC, StringToInt(GetScriptParam("xp")));\n}\n',
    "foe_is_dead": 'int StartingConditional()\n{\n    // The parameter: tag, of whoever has to be dead or gone\n    object oFoe = GetObjectByTag(GetScriptParam("tag"));\n    return !GetIsObjectValid(oFoe) || GetIsDead(oFoe);\n}\n',
    "has_it": 'int StartingConditional()\n{\n    // The parameter: name, a part of the name of what they have to carry\n    object oItem = GetFirstItemInInventory(GetPCSpeaker());\n    while (GetIsObjectValid(oItem))\n    {\n'
              '        if (FindSubString(GetStringLowerCase(GetName(oItem)), GetScriptParam("name")) >= 0) return TRUE;\n        oItem = GetNextItemInInventory(GetPCSpeaker());\n    }\n    return FALSE;\n}\n',
    "quest_brought": 'void main()\n{\n    // The parameters: takes, a part of the name of what they hand over, then gold, xp and item, the file name of what they get\n    object oPC = GetPCSpeaker();\n    object oItem = GetFirstItemInInventory(oPC);\n'
                     '    while (GetIsObjectValid(oItem) && FindSubString(GetStringLowerCase(GetName(oItem)), GetScriptParam("takes")) < 0) oItem = GetNextItemInInventory(oPC);\n    if (GetIsObjectValid(oItem)) DestroyObject(oItem);\n'
                     '    if (GetScriptParam("item") != "") CreateItemOnObject(GetScriptParam("item"), oPC);\n    GiveGoldToCreature(oPC, StringToInt(GetScriptParam("gold")));\n    GiveXPToCreature(oPC, StringToInt(GetScriptParam("xp")));\n}\n',
    "let_go": 'void main()\n{\n    // The parameter: tag, of who may go. They leave by the nearest door\n    object oWho = GetNearestObjectByTag(GetScriptParam("tag"));\n    if (!GetIsObjectValid(oWho)) return;\n'
              '    object oDoor = GetNearestObject(OBJECT_TYPE_DOOR, oWho);\n    AssignCommand(oWho, ClearAllActions(TRUE));\n    AssignCommand(oWho, ActionMoveToObject(oDoor, TRUE));\n    DestroyObject(oWho, 8.0);\n}\n'}


def script(name):
    return f"make_script(name=\"{name}\", code={json.dumps(SCRIPTS[name])})"


def bare(words):
    return hit["name"] if (hit := demands.WHO_IS.match(words.strip())) else re.sub(rf"^(?:{demands.FIRST}\s+)+", "", words.strip(), flags=re.I)


def called(one):
    """By which name the call for somebody makes them: the title before the colon, or else what they are"""
    title = re.search(r'who="([^":\\]{2,40}):', one.how or "")
    words = title[1] if title else furniture.one_of(bare(one.words).lower()) if one.many > 1 else bare(one.words)
    words = re.sub(r"^(?:(?:fat|old|young|tall|thin|big|small|little|loyal|poor|rich|drunk|drunken|friendly)\s+)+(?=\w)", "", words, flags=re.I)
    return re.sub(r"\b((?!half)[\w-]+)\s+(?:wom[ae]n|m[ae]n)$", r"\1", words) if re.search(r"^(?:beggar|servant|priest|farmer|merchant|noble|soldier)\b", words, re.I) else words


def tag_of(name):
    return re.sub(r"\W+", "_", name.strip()).strip("_").upper()[:32]


def capital(words):
    return words[:1].upper() + words[1:]


def with_the(words):
    if demands.WHO_IS.match(words):  # "Marta, a stout innkeeper"
        return demands.the_one(words)
    return re.sub(rf"^(?:(?:an?|his|her|their|our)\s+)", "the ", words.strip(), flags=re.I) if re.match(r"(?:an?|the|his|her|their|our)\s", words, re.I) else words.strip()


def mine(words):
    """"her husband, a trader" in her own mouth"""
    return re.sub(r"\b(?:her|his|their)\b", "my", words, flags=re.I)


def foes(wish, some, but=""):
    """Who in the wish is dangerous: (what all of them are called together, the last one, who is the strongest)"""
    those = [one for one in some if one.kind == "person" and one.many and (FOES.search(one.words) or re.match(r"(?:an?|the)\s+(?:bigger|larger|stronger) one$", one.words, re.I)) and one.words != but]
    if not those:
        return "", None
    names = list(dict.fromkeys(re.sub(r"^(?:\w+\s+)?(?:groups?|bands?|packs?|gangs?) of\s+", "", bare(one.words).lower()) if one.many > 1 else one.words.lower() for one in those))
    if re.search(r" one$", names[-1]) and len(those) > 1:  # "three wolves and a bigger one"
        names[-1] = re.sub(r"one$", furniture.one_of(those[-2].words.lower().split()[-1]), names[-1])
        those[-1] = those[-1]._replace(words=names[-1])
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}", those[-1]


def line(text, *replies, **more):
    return {"text": " ".join(text.split()), **more, **({"replies": [*replies]} if replies else {})}


class Talk:
    """What one of them says, collected from all parts of the wish"""
    def __init__(self, who):
        self.who, self.name, self.starts, self.first, self.replies, self.scripts, self.asks, self.gift, self.hello = who, called(who), [], [], [], [], None, "", ""  # hello: the user's own words for it

    def call(self):
        name = re.sub(r"\W+", "_", f"{self.name.lower()}_talk")
        name = name if len(name) <= 16 else re.sub(r"\W+", "_", self.name.lower())[:11].strip("_") + "_talk"
        if self.asks and self.first == [self.asks[1]] and not self.replies:  # one asks, and they answer: two lines make a talk, one is only a shout
            self.first, self.replies = ["Yes? What do you want to know?"], [line(self.asks[0], line(re.sub(r"^(?:You (?:want to know|ask)[^?]*|The [^?.]*)\?\s+(?=\w)", "", self.asks[1]), line("Thank you. I will remember that.")))]
        lines = [*self.starts, line(" ".join(self.first) or "Good day. Can I help you?", *(self.replies or [line("I see." if self.first else "No, thank you.")]))]
        return ", then ".join([*([self.gift] if self.gift else []), *map(script, dict.fromkeys(self.scripts)), f"write_conversation(name=\"{name}\", speaker=\"{self.name}\", lines={json.dumps(lines, ensure_ascii=False)})"])


A_TALE = re.compile(rf"\b(?:an?|the|some|his|her|their)\s+(?:[\w'’-]+\s+){{0,2}}?{whereto.STORIES}\s+(?=(?:of|about|how|why|when|where|who|that)\b)(?:(?:of|about)\s+)?", re.I)
TO_WHOM = re.compile(rf"\s+to\s+{whereto.LISTENERS}\s*$", re.I)


def told_plainly(words):
    """ "tells the guests a story of the sea" and "tells a story of the sea to the guests" -> "tells of the sea": who listens and that it is a story is nothing that one asks about"""
    tale = A_TALE.search(words)
    return re.sub(r"\b(tells?|telling|speaks?|talks?)\b.*", lambda hit: f"{hit[1]} {'' if re.match('how|why|when|where|who|that', words[tale.end():], re.I) else 'of '}{TO_WHOM.sub('', words[tale.end():])}", words, count=1, flags=re.I | re.S) if tale else words


def answer(topic, wish, some, who):
    """What they say about something: (their words, what the player asks before that)"""
    words = topic.strip(" .")
    if price := re.match(r"(?P<many>[\w-]+)\s+(?P<coin>gold|coins)\s+for\s+(?:his|her|their|the|an?)\s+(?P<what>[\w' -]+)$", words, re.I):
        return f"{capital(price['many'])} {price['coin']} for my {price['what']}, and not one less.", f"What do your {price['what']} cost?"
    if re.match(r"that\s+(?:he|she|they|it)\b", words, re.I):  # "confesses that he took the ring"
        own = "her" if re.match(r"that\s+she\b", words, re.I) else "his"
        own = re.sub(rf"\b{own}\b", "my", re.sub(r"^that\s+(?:he|she|they|it)\s+", "I ", words, flags=re.I))
        return f"I have to tell somebody: {re.sub(r'^I (?:is|has)', lambda hit: {'is': 'I am', 'has': 'I have'}[hit[0][2:]], own)}.", "What weighs on you?"
    enemies, _ = foes(wish, some, who.words)
    if re.match(r"what happened\b", words, re.I):
        fled = re.search(r"\b(?:fled|escaped|ran away|survived)\b", wish[who.start:who.end + 60], re.I)
        return f"You want to know what happened? {capital(enemies)} came out of the dark, more than we could count. {'We fled for our lives, and not all of us got out.' if fled else 'Nobody was ready for them.'}" if enemies else \
            "You want to know what happened? It came over us in the night, and nobody was ready for it.", "What happened here?"
    if hit := re.match(r"(?:the way|how|when|the (?:day|night|time)(?:\s+(?:when|that))?)\s+(?P<did>(?:he|she|they|it)\s+(?!was\b|were\b|got\b|is\b|are\b|can\b|has\b|have\b)\w.*)$", words, re.I):  # "how he lost his leg"
        return f"{capital(pasts.own_words(hit['did'], who))}. I don't like to speak of it, but I will never forget that day.", "What happened to you?"
    if hit := re.match(r"(?:the way|how)\s+(?:he|she|they|it)\s+(?:was|were|got)\s+(?P<what>\w+)\s+by\s+(?P<whom>.+)$", words, re.I):
        return f"I was {hit['what'].lower()} by {pasts.own_words(hit['whom'], who)}. It all went so fast, and nobody was there to help me.", f"How were you {hit['what'].lower()}?"
    if hit := re.match(r"(?:the way|how)\s+(?:he|she|they|it)\s+(?:was|were|got)?\s*(?P<what>\w+)?", words, re.I):
        done = (hit["what"] or "attacked").lower()
        return f"I was {done} on the road. {capital(enemies or 'they')} came at me out of nowhere, and I could not get away.", f"How were you {done}?"
    if hit := re.match(r"who\s+(?P<who>.+?)\s+(?:was|were)$", words, re.I):
        return f"I know who {hit['who']} was. I saw it with my own eyes, and in all this time nobody has asked me.", f"Who was {hit['who']}?"
    if hit := re.match(r"what\s+(?P<who>[\w' -]+?)\s+(?P<does>fears?|hates?|loves?|wants?|needs?|hides?)$", words, re.I):
        return f"I know {words}. Come closer, such things are not said aloud.", f"Do you know {words}?"
    if hit := re.match(r"(?P<gold>\d+\s+(?:gold|coins))\s+from\s+(?:every|any)(?:body|one)\s+who\s+wants?\s+to\s+(?P<do>.+)$", words, re.I):
        return f"{hit['gold']} from everybody who wants to {hit['do']}! Pay, or turn back.", f"What if I want to {hit['do']}?"
    if hit := re.match(r"who\s+(?P<who>.+?)\s+(?:is|are)$", words, re.I):
        place = next((one.words for one in some if one.kind == "area"), "")
        behind = re.search(r"castle|gate|fort\w*|city|town|keep|wall", place, re.I)
        return f"You ask who {hit['who']} is? " + (f"{capital(enemies)}." if enemies else f"All who stand behind those walls. They hold {with_the(place)}, and we will not leave before it falls." if behind else "You will know them when you see them. They come at night."), f"Who is {hit['who']}?"
    if hit := re.match(r"where\s+(?P<what>.+?)\s+(?:is|are|lies?)$", words, re.I):
        leader = next((called(one) for one in some if one.kind == "person" and re.search(r"leader|chief|boss|captain", called(one), re.I) and one is not who), "")
        return f"{capital(hit['what'])}? " + (f"The {leader.lower()} carries it. Take it, and get me out of here." if leader else "Look where nobody looks: it isn't far from here."), f"Where is {hit['what']}?"
    if hit := re.match(r"(?P<how>how|what|why|when|where|who|which)\s+(?P<rest>.+)$", words, re.I):  # what it was, the wish doesn't say
        return f"Yes, I know {hit['how'].lower()} {hit['rest']}. But not here, where everybody hears us.", f"Do you know {hit['how'].lower()} {hit['rest']}?"
    if re.match(r"that\b", words, re.I):
        return f"Listen: {re.sub(r'^that ', '', words, flags=re.I)}.", "What do you know?"
    if demand_warns(some, words):
        return f"Beware of {with_the(words)}! I have seen what comes of it, and I would not wish it on anybody.", "What do you warn me of?"
    its = pasts.own_words(words, who)  # "her brother Hal"
    return f"I can't stop thinking of {its}. Nobody here speaks of it aloud.", f"Tell me about {with_the(re.sub(r'(?i)^my ', 'your ', its)).split(' that ')[0].split(', who ')[0]}."


def demand_warns(some, words):
    return any(one.kind == "talk" and words.lower() in one.words.lower() and re.search(r"\bwarns?\b", one.words, re.I) for one in some)


def at_the_door(talk, what, wish):
    """Somebody asks everybody who comes for the password or the papers. One answer is right, one is wrong, and one can say that one has none"""
    if "word" in what or what == "passphrase":
        n = sum(map(ord, wish)) % len(WORDS_KEPT)
        right, wrong = WORDS_KEPT[n], WORDS_KEPT[(n + 1) % len(WORDS_KEPT)]
        talk.first.append(f"Not one step further. What is the {what}?")
        answers = [line(f"{wrong}.", line(f"Wrong. That is not the {what}. Turn around while you still can.")), line(f"{right}.", line("Go on in. And keep your hands where we can see them.")),
                   line(f"I don't know any {what}.", line("Then you have no business here.", line("Who would know it?", line("Somebody who already belongs to us. Now go."))))]
    else:
        those = "them" if what.endswith("s") else "it"
        talk.first.append(f"Halt! Your {what}, if you please.")
        answers = [line("Here you are.", line(f"Let me see {those}. Good, all is in order. You may pass.")), line(f"I have no {what}.", line(f"Then you stay out. Nobody comes in here without {'an' if what[0] in 'aeiou' and not what.endswith('s') else '' if what.endswith('s') else 'a'} {what}.".replace("  ", " ")))]
    talk.replies += answers


def choice(talk, wish, demand, some, spoken):
    """The player may say something for somebody, and it counts"""
    before = [one for one in some if one.kind == "person" and one.start < demand.start and one.many == 1 and one.words != talk.who.words]
    goes = re.search(r"\b(?:lets?\s+(?:him|her|them)\s+go|frees?|spares?|pardons?|releases?)\b", wish[demand.start:demand.start + 160], re.I)
    if talk.replies:  # "the player may speak for him: the king lets him go or not" is one choice
        return
    if goes and before:
        him = before[-1]
        name, her = called(him), "her" if WOMAN.search(him.words) else "him"
        she = {"her": "she", "him": "he"}[her]
        chains = " in chains" if re.search(rf"{re.escape(him.words)}[^.;]*\bin\s+(?:chains|shackles|irons)", wish, re.I) else ""
        talk.starts.append(line(f"The {name.lower()} is gone. I hope I will not regret it.", **{"if": "foe_is_dead", "if_values": {"tag": tag_of(name)}}))
        talk.first.append(f"Here is {with_the(him.words)}{chains}. You may speak for {her}. Shall I let {her} go, or does {she} stay in my dungeon?")
        talk.replies += [line(f"Let {her} go. Everybody deserves a second chance.", line(f"So be it. {capital(name)}, you are free. Go, before I think better of it!", do="let_go", do_values={"tag": tag_of(name)})),
                         line(f"{capital(she)} is guilty. Keep {her} here.", line(f"Then the dungeon it is. Guards, watch {her} well!")), line("I have nothing to say about that.", line("Then stand aside, and let me think."))]
        talk.scripts += ["let_go", "foe_is_dead"]
    else:
        talk.first.append("It is for you to decide, and I will do as you say.")
        talk.replies += [line("Do it.", line("So it shall be.")), line("Don't do it.", line("Then we leave it at that."))]


def quest(wish, some, talks, talk_of, demand):
    """Makes a quest of what somebody tells: it begins with them, leads to somebody else, and ends where it began, with a reward"""
    folk = [one for one in some if one.kind == "person" and one.many and not BEAST.search(one.words) and not FOES.search(one.words)]
    gives = next((one for hit in [GIVES.search(wish)] if hit for one in reversed(folk) if one.start < hit.start()), None)
    ones = [one for one in folk if one.many == 1 and not CHILD.search(one.words)]
    told = [one for one in ones for each in some if each.kind == "talk" and each.about == one.words and each.many == 1]
    lost = GONE.search(wish)
    his = lambda one: bool(lost) and bool(re.search(rf"\b{re.escape(furniture.one_of(one.words.split()[-1]))}\b", lost["what"], re.I))  # who is lost asks nobody to look for him
    near = [one for one in told if lost and one.start <= lost.start() and not his(one)] or told
    giver = gives or (near[-1] if near else None) or next((one for one in ones if GREETS.search(wish[one.end:one.end + 160].split(".")[0])), ones[0] if ones else None)
    if not giver:
        return None
    level = next((int(hit[1]) for hit in [re.search(r"\blevel\s+(\d+)", wish, re.I)] if hit), 1)
    start, name = talk_of(giver), called(giver).lower()
    enemies, chief = foes(wish, some)
    found = next((one for one in folk if one is not giver and his(one)), None)
    if lost:
        what, how = lost["what"].strip(), lost["how"].lower()
        noun = bare(re.sub(r"^(?:his|her|their|our|my)\s+", "", what, flags=re.I))
        title = f"The Lost {' '.join(map(capital, noun.split()))}" if not re.search(r"\b(?:lost|missing)\b", noun, re.I) else " ".join(map(capital, f"the {noun}".split()))
        person = mine(what) if re.match(r"(?:his|her|their)\s", what, re.I) else what.lower()
        more = re.search(rf"{re.escape(what)}\s*,\s*([^,.;]+),", wish)
        if start.first and not found:
            pass  # they have told of it already
        else:
            start.first.append(f"Please help me! {capital(person)}{f', {more[1]},' if more else ''} {how}." if found else f"{'Welcome! ' if start.greets else ''}You come at the right time. {capital(person)} {how}, and nobody knows where to look.")
        task, entry = ("I'll look for " + ("her" if found and WOMAN.search(found.words) else "him" if found else "it") + "."), f"{capital(with_the(giver.words))} told me: {what.lower().replace('her ', 'the ').replace('his ', 'the ')} {how}. I promised to find out more."
    elif enemies:
        title, person = " ".join(map(capital, bare(chief.words).split())), ""
        start.first.append(f"{capital(enemies)} have taken what is ours. Somebody has to go down there and end it: kill {with_the(chief.words)}, and the others will run.")
        task, entry = f"I'll deal with {with_the(chief.words)}.", f"{capital(with_the(giver.words))} asked me to kill {with_the(chief.words)}."
    else:
        words = re.search(r"\bquests?\b\s*(?::|about|of|to)\s*(?P<what>[^.;:!?\n]+)", wish[demand.start:], re.I)
        if not words:
            return None
        title, person = " ".join(map(capital, bare(words["what"]).split()[:4])), ""
        start.first.append(f"There is something you could do for us: {words['what'].strip()}.")
        task, entry = "I'll see what I can do.", f"{capital(with_the(giver.words))} asked me for help: {words['what'].strip()}."
    tag = re.sub(r"\W+", "_", title.lower()).strip("_")[:32]
    at = lambda step: {"if": "quest_at", "if_values": {"quest": tag, "step": str(step)}}
    goes = lambda step, words, end="": {"quest": title, "quest_entry": f"{step}{end}: {words}"}
    promised = re.search(r"\b(?:pay|give|offer|promise|reward)\w*\b[^.;:!?\n]{0,60}?\b(\d{1,6})\s+(?:gold|gp|coins?)\b", wish, re.I)  # not the toll that a troll demands
    gold = promised or re.search(r"\b(\d{1,6})\s+(?:gold|gp|coins?)\b", wish, re.I)
    if promised:
        start.first.append(f"It is worth {gold[1]} gold to us.")
    reward = {"do": "quest_reward", "do_values": {"gold": gold[1] if gold else str(60 * level), "xp": str(100 * level)}}
    start.scripts += ["quest_at", "quest_reward"]
    witness = found or next((one for one in reversed(ones) if one is not giver and one.words not in [each.about for each in some if each.kind == "talk"]), None) if lost or not enemies else None
    if witness:
        his = called(witness).lower()
        told_of = "alive" if found else ""
        start.starts += [line(f"Have you found {with_the(person) if lost else 'anything'}?", line("Not yet."), **at(1)),
                         line(f"You are back! What about {with_the(person) if lost else 'our trouble'}?", line(f"{capital(with_the(person).replace('my ', 'your ')) if found else 'I know what happened'}{' is alive.' if found else '. Here is all that I heard.'}",
                              line("Thank you, with all my heart. Take this, you have earned it.", **reward), **goes(3, f"I brought the news to {with_the(giver.words).lower()} and got my reward.", " end")), **at(2)),
                         line("I will not forget what you did for us.", **at(3))]
        other = talk_of(witness)
        other.scripts.append("quest_at")
        if found:
            other.starts.append(line(f"{' '.join(other.first) or 'Help me, please.'} Who sent you?", line(f"{capital(with_the(giver.words))} sent me. You are safe now.", line("Then there is hope! Tell them that I am alive.",
                                     **goes(2, f"I found {with_the(what if not re.match('(?:his|her|their)', what, re.I) else 'the ' + noun)}{', attacked by ' + enemies if enemies else ''}, but alive. {capital(with_the(giver.words))} has to hear of it."))), **at(1)))
        else:
            other.starts.append(line(f"You ask about {with_the(what) if lost else 'that'}? I saw something, that night. Tell {with_the(giver.words).lower()} that it was no accident.", line("I will.", **goes(2, f"{capital(with_the(witness.words))} saw what happened to {with_the(what).lower() if lost else 'us'}. I should go back to {with_the(giver.words).lower()}.")), **at(1)))
        hint = "" if found else f" Ask {with_the(witness.words).lower()} first: nothing escapes those eyes."
    else:
        dead = {"if": "foe_is_dead", "if_values": {"tag": tag_of(called(chief)) if chief else ""}}
        start.scripts.append("foe_is_dead")
        start.starts += [line("I will not forget what you did for us.", **at(2)), line("Is it done?", line("It is done.", line("Then we can go back to work. Here, you have earned it.", **reward), **dead, **goes(2, f"{capital(with_the(chief.words))} is dead, and I got my reward." if chief else "It is done.", " end")), line("Not yet."), **at(1))]
        hint = " Be careful down there."
    start.replies = [line(task, line(f"Thank you!{hint}"), **goes(1, entry)), *start.replies, line("I have no time for that.", line("Then somebody else has to."))]
    return start


def who_asks(wish, start, folk):
    """Whose favor it is: "the old man asks ..", "he pays ..", or, when nobody is said, who speaks to the player"""
    begin = max((hit.end() for hit in re.finditer(r"[.;!?\n]", wish[:start])), default=0)
    before = wish[begin:start]
    those = [one for one in folk if one.start < start and not BEAST.search(one.words) and not FOES.search(one.words)]
    noun = lambda one: rf"\b(?:{'|'.join(re.escape(furniture.one_of(word.lower())) for word in demands.known_by(one.words))})"  # "Osgar begs", "the bride asks"
    named = [(max(hit.start() for hit in hits), one) for one in those if (hits := [*re.finditer(noun(one), before, re.I)]) and not CHILD.search(one.words)] or [(hits[-1].start(), one) for one in those if (hits := [*re.finditer(noun(one), before, re.I)])]
    if named:
        return min(named, key=lambda one: one[0])[1] if len(re.findall(r",|\band\b", before)) == 0 else max(named, key=lambda one: one[0])[1]
    said = re.search(r"\b(he|she)\s+(?:\w+\s+)?$", before, re.I)
    fits = [one for one in those if one.many == 1 and (not said or bool(WOMAN.search(f"{one.words} {(one.how or '')[:90]}")) == (said[1].lower() == "she"))]
    speaks = [one for one in fits if re.search(r"\b(?:players?|you)\b", re.split(r"[.;!?\n]", wish[one.end:])[0], re.I)]
    return (speaks or fits or those or [None])[-1]


KILLS = re.compile(r"(?:kill|slay|defeat|drive|stop|fight|hunt|destroy)\b", re.I)


FETCHES = re.compile(r"(?:bring|fetch|find|return|recover|retrieve|get|give|steal|deliver)\b(?:\s+(?:back|me|us|him|her|them))*\s+(?:back\s+)?(?P<what>(?:an?|the|my|our|his|her|their)\s+[\w'’ -]+?)(?=\s+(?:from|out|in|that|which|to|back|before|for)\b|\s*[,.;:]|\s*$)", re.I)
IN_A_CHEST = re.compile(r"\b(?:an?|the)\s+(?P<what>[\w'’-]+(?:\s+(?!(?:and|that|which|from|to|about|of|lies?|lay|is|are|rests?|waits?|hidden)\b)[\w'’-]+)*)", re.I)


def lies_ready(task, some):
    """What the player has to bring, by the name under which it lies in a chest of the same wish: "the blade lies in a chest" makes a Blade, and who asks for the broken blade wants to see that one"""
    its = FETCHES.match(task)
    noun = its and furniture.one_of(its["what"].lower().split()[-1])
    loot = [hit["what"].lower() for one in some if its and one.kind == "loot" and one.many and " holds " in one.how for hit in IN_A_CHEST.finditer(one.words)]
    return next((what for what in loot if furniture.one_of(what.split()[-1]) == noun), "")


def favor(wish, some, talk_of, folk, one):
    """The quest of a favor that somebody asks: what they want, yes or no, "is it done?", and what one gets for it"""
    said = next(iter(favors.favor(wish, one.start)), None)
    giver = who_asks(wish, one.start, folk) if said else None
    if said and not giver:  # "Whoever brings the priest the candle gets a potion": he is told of in the task. And "The players must find out .." somebody has to say
        inside = [other for other in folk if other.many == 1 and not BEAST.search(other.words) and not FOES.search(other.words)]
        giver = next((other for other in inside if re.search(rf"\b(?:{'|'.join(map(re.escape, demands.known_by(other.words)))})\b", said.task, re.I) and not KILLS.match(said.task)), None) or next((other for other in inside if not talk_of(other).starts), None)
    if not giver or talk_of(giver).starts:  # one errand for each of them
        return None
    talk, woman = talk_of(giver), bool(WOMAN.search(f"{giver.words} {(giver.how or '')[:90]}") or re.match(r"[a-z]+\s+her\s+(?:the|an?|some|one|two|three|\d+)\s", said.task, re.I))
    task, title = favors.spoken(re.sub(rf"(?<=\s)(?:(?:the|an?)\s+)?(?:{'|'.join(map(re.escape, demands.known_by(giver.words)))})(?=\s+(?:the|an?|his|her|some|\d)\b|$)", "me", said.task, flags=re.I), woman), favors.title_of(said.task)
    if title.lower().startswith(f"{called(giver).lower()} "):  # "bring Hedda the broken blade" is about the blade
        title = favors.title_of(task)
    level = next((int(hit[1]) for hit in [re.search(r"\blevel\s+(\d+)", wish, re.I)] if hit), 1)
    tag = re.sub(r"\W+", "_", title.lower()).strip("_")[:32]
    at = lambda step: {"if": "quest_at", "if_values": {"quest": tag, "step": str(step)}}
    him = with_the(giver.words)
    told = re.sub(r"\bme\b", "her" if woman else "him", re.sub(r"\bmy\b", "the", re.sub(r"^((?:bring|fetch|get)(?:\s+back)?)\s+me(?=\s+(?:the|an?|some|my|two|three|\d+)\b)", r"\1", task, flags=re.I)))
    his = him[:1].lower() + him[1:] if him.startswith("The ") else him  # and Hedda keeps her name
    prize = {"gold": str(said.gold or (0 if said.gift else 60 * level)), "xp": str(100 * level)}
    if said.gift:
        name, talk.gift = gift(said.gift)
        prize["item"] = re.sub(r"\W+", "_", name.lower()).strip("_")[:16]
    do, takes = "quest_gift" if talk.gift else "quest_reward", lies_ready(task, some)
    foe = next((other for other in some if KILLS.match(said.task) and other.kind == "person" and other.many and other is not giver
                and re.search(rf"\b{re.escape(furniture.one_of(other.words.lower().split()[-1]))}", said.task, re.I)), None)
    ready = {"if": "foe_is_dead", "if_values": {"tag": tag_of(called(foe))}} if foe else {}
    if takes and not foe:  # they see it before they pay, and they keep it
        do, prize, ready = "quest_brought", {"takes": takes, **prize}, {"if": "has_it", "if_values": {"name": takes}}
    talk.scripts += ["quest_at", do] + ["foe_is_dead"] * bool(foe) + ["has_it"] * (do == "quest_brought")
    prizes = [with_the(mine(said.gift)) if re.match("(?:his|her|their)", said.gift, re.I) else said.gift] * bool(said.gift) + [f"{said.gold} gold"] * bool(said.gold)
    pays = f" I will give you {' and '.join(prizes)} for it." if prizes else ""
    talk.starts += [line("I will not forget what you did.", **at(2)),
                    line("Do you have it?" if do == "quest_brought" else "Is it done?", line("Here it is." if do == "quest_brought" else "It is done.", line("Then take this, with all my thanks.", do=do, do_values=prize), **ready, quest=title, quest_entry=f"2 end: I did what {his} asked of me, and got my reward."), line("Not yet."), **at(1))]
    talk.first.append(f"I need your help: {task}.{pays}")
    talk.replies = [line("I will do it.", line("Thank you! I will wait here."), quest=title, quest_entry=f"1: {capital(him)} asked me to {told}."), *talk.replies, line("I have no time for that.", line("Then somebody else has to."))]
    return talk


def gift(words):
    """("Silver Dagger", the call that makes it): like the thing of the palette that is called so"""
    name = " ".join(capital(word) for word in bare(re.sub(r"^(?:his|her|their|the|an?)\s+", "", words, flags=re.I)).split()[:4])
    noun = furniture.one_of(name.lower().split()[-1])
    rows = [row for row in palette.rows("item", {}, ()) if re.search(rf"{re.escape(noun)}$|^{re.escape(noun)}\b", row["path"][-1].lower()) and row.get("tab", "Standard") == "Standard"]
    if not rows:
        return name, ""
    like = min(rows, key=lambda row: (not re.match(r"nw_(?:w|it|a)", row["resref"]), len(row["path"][-1]), row["path"][-1]))
    return name, f'edit_blueprint(name="{name}", kind="item", copy_of="{like["resref"]}", values={json.dumps({"Item Name": name})})'


WILD = re.compile(r"\b(?:trolls?|ogres?|giants?|orcs?|goblins?|hobgoblins?|bugbears?|kobolds?|gnolls?|minotaurs?|medusas?|dragons?|demons?|devils?|vampires?|harp(?:y|ies)|lizardfolk|bandits?|robbers?)\b", re.I)
AT_ONCE = re.compile(r"\b(?:hostile|attacks?\s+(?:(?:every|any)(?:one|body)(?!\s+who\b)|at once|on sight))\b", re.I)
NOT_SAID = re.compile(r"\s*,?\s+(?:and|but|or)\s+(?:then\s+)?(?:attacks?|fights?|kills?|eats?|robs?|throws?|chases?|arrests?)\b.*$", re.I | re.S)  # "demands 50 gold and attacks everybody who does not pay": what they do, and no words of theirs


def with_another(how, line):
    """Whether this call says with whom they do it, and their own line doesn't: "the trader bargains with the dwarf over a sword" beside "a trader bargains over a sword" """
    mate = re.search(r'who="[^"]*?\s(?:with|against|to|at) (?P<whom>the [\w\'’-]+)', how)
    return bool(mate) and mate["whom"].removeprefix("the ").lower() not in line.lower()


def calm(wish, some, talks):
    """A troll who demands gold has to be heard first: whoever talks, and who stands with them, attacks nobody at sight. And "the smaller ones" are the smaller trolls -> the same demands"""
    folk = [one for one in some if one.kind == "person" and one.many]
    speak = [one for one in folk if one.start in talks and WILD.search(one.words)]
    near = [one for one in folk if WILD.search(one.words) and one not in speak and any(re.search(rf"\b(?:behind|beside|next to|with|near|around)\s+(?:the\s+)?(?:[\w-]+\s+)?{re.escape(called(boss))}\b", one.how) for boss in speak)]
    if not AT_ONCE.search(wish):
        for one in [*speak, *near]:
            some = [other._replace(how=other.how.replace(one.how, re.sub(r'(who="[^"]+)"', r'\1, not hostile"', one.how, count=1))) if one.how and "\\n" not in one.how else other for other in some]
    for one in folk:
        size = re.search(r"\b(small|smaller|big|bigger|young|younger|old|older|other)\s+([\w-]+)$", one.words, re.I)
        some = [other._replace(how=re.sub(rf"\bthe {size[1]} ones\b", f"the {size[1]} {size[2]}", other.how, flags=re.I)) if size and other.kind == "doing" else other for other in some]
    return some


PRIZE = re.compile(r"\b(?:gives?|pays?|offers?|promises|rewards?|gets?|receives?|earns?|wins?|forges?|makes?|brews?)\b(?:(?!\b(?:if|when|once|for)\b)[^.;!?\n])*$", re.I)  # "gives a silver ring to whoever finds the bell": it doesn't lie there


def settles(wish, some):
    """demands.PLACED: the calls for all talks and quests, one for each who speaks"""
    tasks_ = [(one.start, one.end) for one in some if one.kind == "quest"]
    some, talks = [one for one in some if one.kind != "thing" or not any(a <= one.start and one.end <= b and PRIZE.search(wish[a:one.start]) for a, b in tasks_)], {}

    def talk_of(one):
        if one.start not in talks:
            talks[one.start] = Talk(one)
            talks[one.start].greets = bool(GREETS.search(re.split(r"[.;!?\n]", wish[one.end:])[0]))
        return talks[one.start]
    told = pasts.heard(wish, some)
    own = {one.start: text for one, text in told}  # what they say of themselves
    had = {one.start: one.words for one in some if one.kind == "talk" and one.start in own}
    for one, _ in told:
        some = [other._replace(how=pasts.without(other.how, one.words, had.get(one.start, ""))) if other.how.startswith("make_person(") and one.about in (other.words, other.about) else other for other in some]
    some = [*(one for one in some if one.kind != "talk" or one.start not in own), *(one for one, _ in told)]
    folk = [one for one in some if one.kind == "person" and one.many]
    who = lambda words, at=None: next((one for one in folk if one.words == words), None)
    lost = GONE.search(wish)
    mine_ = {}
    for n, one in enumerate(some):
        speaker = who(one.about) if one.about else None
        if one.kind == "talk" and speaker:
            talk = talk_of(speaker)
            mine_[n] = speaker
            if one.start in own:
                talk.first.append(own[one.start])
            elif re.match(r"(?:(?:he|she)\s+)?(?:greet|welcom|invit)", one.words, re.I) and (said := re.search(dialogs.QUOTED, one.words)):
                talk.hello = dialogs.whole(said[0][1:-1])
            elif one.many > 1:
                choice(talk, wish, one, some, talk.first)
            elif asks := ASKS_FOR.search(one.words):
                at_the_door(talk, asks["what"].lower(), wish)
            elif said := ABOUT.search(told_plainly(one.words)):
                if re.match(r"what happened\b", said["topic"], re.I) or "topic" in said.groupdict() and not re.search(r"\bwho (?:fled|escaped|survived)\b", said["topic"], re.I):
                    words, asks = answer(NOT_SAID.sub("", said["topic"]), wish, some, speaker)
                    talk.first.append(words)
                    talk.asks = asks, words
        elif one.kind == "doing" and speaker and (begs := BEGS.search(one.words)):
            talk = talk_of(speaker)
            talk.first.append(f"{capital(begs['what'].strip())}! Please, only a little {begs['what'].strip()}!")
            talk.replies.append(line("I'll see what I can do.", line("Bless you.")))
    for one in folk:
        if (hello := GREETS.search(re.split(r"[.;!?\n]", wish[one.end:])[0])) and demands.the_doer(wish, folk, one.end + hello.start()) is one:
            talk_of(one)
    asked = {n: favor(wish, some, talk_of, folk, one) for n, one in enumerate(some) if one.kind == "quest" and not tasks.QUEST.search(one.words)}
    quests = [n for n, one in enumerate(some) if one.kind == "quest" and n not in asked and not ready.calls(one.how)]  # one that is all in its own words has its call already
    giver = quest(wish, [one for one in some if one.kind != "talk" or one.start not in own], talks, talk_of, some[quests[0]]) if quests else None
    for talk in talks.values():
        if talk.hello:
            talk.first.insert(0, talk.hello)
        elif talk.greets and not talk.first:
            talk.first.append("Welcome! Look around as long as you like, and ask if you need anything.")
        elif talk.greets and not talk.first[0].startswith("Welcome"):
            talk.first.insert(0, "Welcome!")
    some = calm(wish, some, talks)
    folk = [one for one in some if one.kind == "person" and one.many]
    lines = {one.words: one.how for one in folk if one.how}
    for n, one in enumerate(some):
        if one.kind == "doing" and re.search(r' (?:at night|by day)"\)', one.how) and not one.how.startswith(lines.get(one.about, "-")):
            continue  # "In the evening Tobin sleeps in the hut": it comes to what he does by day
        if one.kind == "doing" and one.about in lines and not with_another(one.how, lines[one.about]) and not ((new := re.search(r'who="the ([^"]+)"', one.how)) and not any(" ".join(said.lower().split()[-3:]) in lines[one.about].lower() for said in (new[1], cast.plainer(new[1])))):  # "the baker runs away when ..." is said of who is there. the whole sentence about them again: a part of it, such as "the old woman sits near the inn", would be somebody new
            some[n] = one._replace(how=lines[one.about] + ("\n" + demands.way(one, 1) if demands.way(one, 1).startswith("furnish(") else ""))
        elif one.kind == "doing" and "\\n" in lines.get(one.about, "") and not re.search(r"\b(?:when|if|while|until|night|day)\b", one.words, re.I):  # "four carry gold, four guard the entrance": said of all of them it would take the others from their places
            some[n] = one._replace(how=lines[one.about])
        elif one.kind == "looks" and one.about in lines and "the name of" in one.how:
            name = called(who(one.about))
            dead = re.search(rf'who="(?:an?|the)\s+((?:ghost|spirit|spect(?:er|re)|skeleton|zombie)\s+{re.escape(name)})\b', lines[one.about], re.I)  # "the ghosts of five actors: a king ...": he stands there as Ghost King
            some[n] = one._replace(how=one.how.replace(f"the name of {one.about} who is there", dead[1] if dead else name))
        if n in mine_:
            some[n] = one._replace(how=talks[mine_[n].start].call(), place=mine_[n].place)
        elif asked.get(n):
            some[n] = one._replace(how=asked[n].call(), place=asked[n].who.place)
        elif n in quests and giver:
            some[n] = one._replace(how=", then ".join(talk.call() for talk in talks.values() if "quest_at" in talk.scripts))
    whole = ", then ".join(talk.call() for talk in talks.values() if "quest_at" in talk.scripts)
    some = [one._replace(how=whole) if n in mine_ and "quest_at" in talks[mine_[n].start].scripts else one for n, one in enumerate(some)]  # whoever is looked for has to know of it as well
    greets = {talk.who.words for talk in talks.values() if talk.greets}
    some = [one for one in some if not (one.kind == "doing" and one.about in greets and re.fullmatch(r"(?:and\s+)?greets?\s+the\s+players?", one.words, re.I))]  # their talk does that, see cast.DROPPED
    done = {speaker.start for speaker in mine_.values()}
    for start, talk in talks.items():  # what no library heard as a talk, such as "greets the player" and "begs for water"
        if start not in done and (hit := GREETS.search(wish, talk.who.end) if talk.greets else BEGS.search(wish, talk.who.end, cast.sentence(wish, talk.who.end)[1])):
            some.append(Demand(hit[0], "talk", about=talk.who.words, start=hit.start(), place=talk.who.place, how=talk.call()))
    return some
