"""Several people in few words: "a king and queen on their thrones", "an old couple", "a family of four", "a bandit chief and five of his men", "the captain and his crew", "Tom and Marta". told_apart
says the same with each of them for itself, "an old man at the table and an old woman at the table", before anybody is made. One more kind of group is one more entry in the tables"""
import re

import dialogs
import whereto
from naming import singular

HERE = r"(?<![\w'’-])"
END = r"(?![\w'’-])"
FREE = r"(?:(?!(?:and|or|with|of|in|on|at|by|for|from|who|that|which|the|his|her|its|their)\b)[\w'’-]+\s+)"  # what may stand before a word: "old", "royal", "tall"
NUMBER = r"two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d{1,2}"
COUNT = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve")
# "a king flanked by two knights" is a king with two knights
BESIDE = re.compile(r",?\s+(?:(?:who|that|which)\s+)?(?:(?:is|are)\s+)?(?:(?:surrounded|flanked|accompanied|followed|attended|escorted|guarded|protected|served|joined|led|headed|commanded)\s+"
                    r"(?:(?:on|from|at)\s+(?:both|all|each|every)\s+sides?\s+)?by|(?:together|along)\s+with|alongside|in\s+the\s+company\s+of)\s+(?=[^\W\d])", re.I)
# before somebody
MANY = ((rf"(?:a\s+)?half\s+a\s+dozen{END}", "six"), (rf"dozens\s+of{END}", "twelve"), (rf"(?:lots|plenty|a\s+(?:whole\s+)?lot|loads)\s+of{END}", "eight"), (rf"(?:very\s+|so\s+)?many(?=\s+(?!of\b)[a-z])|numerous{END}", "six"),
        (rf"(?:various|multiple|a\s+number\s+of|a\s+handful\s+of){END}", "four"), (rf"both(?:\s+of)?(?:\s+the)?(?=\s+(?!in|on|at|with|and)\w+s{END})", "the two"))
# (what they are called together, how many they are as "a crowd of villagers", who they are if nobody says it)
GATHERED = ((r"crowd|mob|throng|horde|host", 8, "villagers"), (r"army|warband", 8, "soldiers"), (r"congregation", 6, "villagers"), (r"audience", 6, "onlookers"), (r"choir", 6, "singers"), (r"crew", 5, "sailors"), (r"council", 5, "nobles"),
            (r"squad|troop|platoon|garrison|company|regiment", 4, "soldiers"), (r"patrol", 3, "guards"), (r"gang|band", 4, "thugs"), (r"orchestra|music(?:al)? band", 4, "musicians"), (r"hunting party", 4, "hunters"),
            (r"adventuring party", 0, "a fighter, a cleric, a wizard and a rogue"), (r"caravan|(?:trade|merchant|camel) caravan|trade convoy", 0, "two merchants, two guards and three pack camels"),
            (r"circus troupe|circus", 0, "a juggler, an acrobat and a jester"), (r"group|bunch|party|team|circle|ring|row|line|gathering|huddle|cluster|pack|assembly|delegation|procession", 4, ""), (r"herd|flock|swarm", 6, ""))
LARGE = {"small": 0.6, "little": 0.6, "tiny": 0.5, "large": 1.5, "big": 1.5, "huge": 2, "great": 1.5, "enormous": 2, "vast": 2}
# who follows somebody: of whom a trade is said, those have it, too, "a bandit chief and his men" are bandits. Of all others it is the first that fits
MEN = r"men|people|gang|band|crew|pack(?!\s+(?:camel|horse|mule|donkey|pony|ponies|ox|animal|beast|train))|company|troops?|squad|unit|patrol|followers|henchmen|minions|lackeys|underlings|goons|cronies|comrades|mates"
LEADERS = r"leader|chief(?:tain)?|captain|king|queen|boss|lord|warlord|warchief|commander|master|sergeant"
FOLLOWERS = ((r"captain of (?:the|a) (?:ship|boat|vessel)|(?:ship|sea)(?:['’]s)?[- ]?captain|first mate|admiral|skipper", "sailors"), (r"captain|sergeant|lieutenant|commander|sheriff|marshal|constable", "guards"),
             (r"general|knight|paladin|warlord|colonel|major", "soldiers"), (r"(?:high )?priest(?:ess)?|cleric|bishop|abb(?:ot|ess)|prophet|preacher", "pilgrims"), (r"chief(?:tain)?|warchief|shaman", "tribesmen"),
             (r"king|queen|emperor|empress|prince(?:ss)?|lord|lady|duke|duchess|count(?:ess)?|baron(?:ess)?|noble(?:m[ae]n|wom[ae]n)?|merchant|trader|mayor|ruler", "guards"))
PEOPLES = "goblin|hobgoblin|orc|kobold|ogre|bugbear|gnoll|lizardman|troll|giant|minotaur|zombie|skeleton|vampire|demon|devil|imp|rat|wererat|werewolf|spider|wolf|drow|duergar|centaur|harpy|ghoul|mummy"  # they have chiefs, too
CROWNED = {"wife": "queen", "husband": "king", "daughter": "princess", "daughters": "princesses", "son": "prince", "sons": "princes"}  # of a king or a queen
HOUSES = ((r"court", "three courtiers"), (r"retinue|entourage|suite|escort", "two guards and two servants"), (r"parents", "an old man and an old woman"), (r"household|staff", "three servants"))
COMPANIONS = r"(?:guard |hunting |sheep)?dogs?|hounds?|wol(?:f|ves)|cats?|kittens?|pupp(?:y|ies)|horses?|pon(?:y|ies)|donkeys?|mules?|bears?|hawks?|falcons?|ravens?|crows?|parrots?|rats?|goats?|pigs?|cows?|oxen|ox|sheep|chickens?|pets?|panthers?"
HERDING = "herd|tend|feed|milk|shear|graz|groom|lead|driv|walk|water|brush|count|watch|guard|look"
HERDS = re.compile(rf"\s+(?:(?:who|and|that)\s+)?(?:is\s+)?(?:(?:{HERDING})(?:e?s|ing)|(?<=s )(?:{HERDING})e?)(?:\s+(?:over|after|for|to))?\s+(?:(?:an?|the|his|her|their)\s+(?P<flock>flock|herd|pack)\s+of\s+)?(?P<many>(?:{NUMBER})\s+)?"
                   rf"(?P<how>(?:(?!(?:and|with|who|the|his|her|their|an?|{NUMBER})\b)[\w-]+\s+){{0,2}}?)(?P<them>{COMPANIONS}){END}", re.I)  # "a boy herds two goats": they come with him. "The goats" are there already
COUPLES = ((r"royal", ("king", "queen")), (r"noble|aristocratic|wealthy|rich", ("nobleman", "noblewoman")), (r"bridal|wedding", ("bride", "groom")), (r"", ("man", "woman")))
# who belongs to somebody and stays beside them, if nobody says where they are or what they do: family, animals and those who help one. Servants and guards have places of their own, see life
CLOSE = (rf"wi(?:fe|ves)|husbands?|(?:grand|step)?(?:sons?|daughters?|child(?:ren)?|mothers?|fathers?)|parents|sisters?|brothers?|siblings?|twins?|uncles?|aunts?|cousins?|nephews?|nieces?|spouses?|fianc[ée]e?s?|babies|baby|kids?|boys?|girls?|{COMPANIONS}|"
         r"squires?|pages?|apprentices?|pupils?|disciples?|bodyguards?|assistants?|helpers?|friends?|lovers?|companions?|mistress|nurses?|nann(?:y|ies)|maids?|valets?|interpreters?|familiars?")
STAY = r"play|talk|speak|chat|laugh|smile|cry|weep|giggle|watch|listen|look|whisper|sell|wait|stand|hold|carry|wear"  # what they do right there
# of two under one "a" these are never the same one: "a knight and squire", "a father and son"
YOUNGER = r"squires?|pages?|apprentices?|pupils?|students?|acolytes?|novices?|disciples?|sons?|daughters?|child|kid|baby|infant|boy|girl|(?:grand)(?:son|daughter|child)|nephew|niece"
SERVING = r"servants?|maids?|slaves?|jesters?|bodyguards?|prisoners?|hostages?|captives?|butlers?|attendants?|advis[eo]rs?|cook"
SERVED = r"kings?|queens?|emperors?|empress|princes?|princess|lords?|lad(?:y|ies)|dukes?|duchess|counts?|countess|barons?|baroness|nobles?|noblem[ae]n|noblewom[ae]n|masters?|mistress|merchants?|mayors?|knights?|generals?|captains?|jailers?|gaolers?"
# what is said of all of them: with a verb for several, with "their", or with something of which one has one
DEEDS = (r"sit|stand|dance|talk|speak|chat|argue|quarrel|fight|sleep|rest|wait|sing|play|drink|eat|dine|feast|walk|run|kneel|pray|work|guard|watch|patrol|serve|cook|read|lean|lie|laugh|cry|weep|greet|bow|cheer|clap|train|spar|"
         r"meditate|beg|smoke|gamble|bring|give|buy|sell|bark|howl|growl|paint|write|count|carve|bless|brew|polish|smile|frown|nod|wave|yawn|snore|cough|scream|moan|grin|applaud|toast|juggle|perform|preach|chant|hammer|sew|knit|chop|shovel|dig|fish|hunt|ride|lead|help|whisper|shout|celebrate|mourn|listen|stare|look|wear|hold|carry|live|gather|meet|kiss|hug|embrace|face|follow|sweep|clean|trade|haggle|warm|enjoy|share|have|are|were|"
         r"pour|offer|feed|fetch|push|pull|protect|defend|attack|hide|sneak|steal|rob|bleat|moo|neigh|whinny|cluck|meow|purr|squabble|quarrel|bicker|search|gaze|yell|complain|mend|repair|wash|scrub|bake|stir|roast|sharpen|forge|tend|study|teach|march|salute|linger|cross|wander|stroll|roam|lounge|doze|practi[cs]e|rehearse|worship|bring|"
         r"roll|peel|pluck|taste|haul|drag|stack|mop|grind|knead|churn|spin|weave|gossip|boast|crawl|swim|climb|hammer|cower|"
         r"unload|load|lift|harvest|milk|build|beat|chase|play|throw|sort|tell|recite|inspect|question|prepare|decorate|light|open|close|clear|collect|deliver")
SINGLE = r"robes|cloaks|capes|hats|hoods|masks|helmets|helms|crowns|dresses|gowns|tunics|coats|aprons|vests|shirts|uniforms|clothes|clothing|garments|attire|garb|rags|finery|costumes|outfits|regalia|liver(?:y|ies)|chains|tabards|scarves|scarfs|veils"
OF_ALL = re.compile(rf"\s+(?:(?:both|all|each)\s+)?(?:(?:who|that)\s+)?(?:(?:{DEEDS}){END}|[a-z]{{2,}}ing{END}(?!\s+(?:of|room|hall)\b)|(?:on|in|at|with|beside|behind|near|by|around)\s+their\s|(?:in|with|wearing)\s+(?:(?!an?\b|his\b|her\b|one\b)[\w'’-]+,?\s+){{0,4}}?(?:{SINGLE}){END})", re.I)
# where a sentence ends: not behind "St. Mary", and also behind what somebody says
SENTENCE = re.compile(rf"(?<!\bSt)(?<!\bDr)(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\bLt)(?<=[^\s.,;:])\s*[.!]+\s+(?=[^\W_])|(?<={dialogs.MARK})\s+(?=[A-ZÀ-Þ])")
THE_OTHERS = re.compile(rf"\s*(?:[,;.]\s*(?:(?:and|while|but)\s+)?|\s(?:and|while|but)\s+|^)(?:the\s+(?:(?:other|remaining)\s+(?:ones?|{NUMBER})|{NUMBER}\s+others|others?|rest)|others)\s+(?=\w)", re.I)
AND_TWO = re.compile(rf"\s*(?:,|\b(?:and|while|but)\b)(?:\s*(?:and|while|but)\b)?\s+({NUMBER}|one)\s+(?:of\s+them\s+)?(?=(?:(?:{DEEDS})(?:e?s)?|are|is|have|has){END})", re.I)  # "two sweep the floor, one cooks and one bows"
ASKS = re.compile(r"(?:(?:please|and|then|also|now)\s+)*(?:there\s+(?:is|are|stands?|sits?|lives?)\s+|(?:put|place|add|make|create|i\s+want|i\s+need|dress)\s+(?=\w))", re.I)
BEHIND = r"^\s*(?:[,;.]\s*(?:and\s+)?|(?:and|with|while|plus)\s+)"  # what joins a list, where the rest of it goes on alone
THEY_DO = re.compile(r"(?:(?:and|then|but)\s+)?(he|she|they)\s+(?=\S)", re.I)
THE_SAME = re.compile(r"(?:(?:both|all)\s+(?:of\s+)?)?(?:the|these|those|both|all)\s", re.I)  # "the baker", of whom an earlier line told
NO_NAME = "|".join(("The|These|Those|This|That|He|She|It|They|His|Her|Their|All|Both|Each|Every|One|Some|Many|There|Here|An|Another|Everybody|Everyone|Nobody|Half|Most", *(word.title() for word in NUMBER.split("|")[:-1])))
AT = r"at|by|near|beside|behind|under|around|next to|in front of|in|on|inside|outside|between|among|opposite"
NAME = r"[A-ZÀ-Þ][\w’'-]*[^\W\d_](?:\s+(?:(?:of|the|von|van|de)\s+)?[A-ZÀ-Þ][\w’'-]*[^\W\d_]){0,3}(?:\s+the\s+[a-zà-þ][\w-]+)?"


A_NAME = rf"(?!(?i:{NO_NAME})\b)[A-ZÀ-Þ][\w'’-]*[^\W\d_](?:\s+[A-ZÀ-Þ][\w'’-]*[^\W\d_])*"
WORN_BY = r"(?:wears|(?:is\s+)?(?:dressed|clad)\s+in|in|with)"
DRESSED = re.compile(rf"(?:^|(?<=[.!?;\n]))\s*(?:{A_NAME}\s+(?=(?P<verb>{WORN_BY})\s)|(?:{A_NAME}|(?i:the|an?)\s[a-z'’ -]+?(?:\s{A_NAME})?)(?:,\s+an?\s[^,.!?;:\n]+,)?\s+(?=(?P<wears>wears|is\s+(?:dressed|clad)\s+in)\s))(?:{WORN_BY})\s+(?P<what>(?:an?|his|her)\s[^.!?;:\n]*)")
NEXT_ONE = re.compile(rf"(?P<joint>\s*,\s*(?:(?:and|while)\s+)?|\s+(?:and|while)\s+)(?P<name>{A_NAME})\s+(?:(?P<verb>{WORN_BY})\s+)?(?=(?:an?|his|her)\s)")
THEY_ALL = re.compile(rf"\s+(?=(?:{DEEDS})\s)[^.!?;:\n]*$")


def each_dressed(text):
    """"Mira wears a green dress, Jorin a blue coat" are two, each with clothes of their own -> [(start, end, [what stands there instead: new words, or (start, end) of words of the text])], the last first"""
    out = []
    for hit in DRESSED.finditer(text):
        verb, end = hit["verb"] or hit["wears"], hit.end("what")
        joints = [one for one in NEXT_ONE.finditer(text, hit.start("what"), end) if one["verb"] or verb not in ("in", "with")]
        if not joints:
            continue
        says = lambda verb: "has" if verb == "with" else "wears" if verb == "in" else re.sub(r"^(?=dressed|clad)", "is ", verb)
        they = THEY_ALL.search(text, joints[-1].end(), end) if verb in ("in", "with") else None  # "Mira in green and Jorin in blue sit at a table": both do
        tail = [f" and{of_one(they[0])}"] if they else []
        out += [(they.start(), they.end(), tail)] if they else []
        for one in joints:
            out.append((*one.span(), [*tail, ". ", one.span("name"), f" {says(one['verb'] or verb)} "]))
        out += [(*hit.span("verb"), [says(verb)])] if says(verb) != verb else []
    return sorted(out, key=lambda one: -one[0])


STAYS = "sit|stand|sleep|wait|kneel|lean|lie|rest|work|pray|dance|sing|drink|eat|dine|read|talk|beg|doze|crouch|lounge|linger|hide|lurk"
DOES_IT = "play|guard|watch|sweep|clean|read|cook|carry|hold|repair|mend|sell|count|feed|polish|scrub|tend|write|paint|stir|bake"
A_ONE = rf"(?:{A_NAME}|(?i:an?|the|his|her)\s(?:[a-z'’-]+\s){{0,2}}?[a-z'’-]+(?:\s{A_NAME})?)"
STAYS_THERE = re.compile(rf"(?:^|(?<=[.!?;\n]))\s*(?P<who>(?:{A_NAME}|(?i:the|an?|two|three|four|five|six|some)\s[a-z'’ -]+?(?:\s{A_NAME})?)(?:,\s+an?\s[^,.!?;:\n]+,)?)\s+(?P<verb>(?:{STAYS}|{DOES_IT})(?:e?s)?)\s+(?P<rest>[^.!?;:\n\"“”]+)")
NEXT_THERE = re.compile(rf"(?P<joint>\s*,\s*(?:(?:and|while)\s+)?|\s+(?:and|while)\s+)(?P<name>{A_ONE})\s+(?=(?P<at>{AT})\s+(?:[\w'’-]+\s+){{0,3}}?[\w'’-]|(?P<what>the|an?|his|her)\s+[\w'’-])")
OWN_VERB = re.compile(rf"\s(?:(?:{DEEDS})(?:e?s)|is|has|wears|holds|carries)\s", re.I)


def each_placed(text, somebody):
    """"Mira sits at the bar, Jorin at the table", "Mira plays the lute and Jorin the drum": the second one does the same, somewhere else or with something else -> as each_dressed. somebody(noun) says whether that is a
    trade or a kind of people, for in "a knight stands at the gate, a sword at his belt" nobody else comes"""
    out = []
    for hit in STAYS_THERE.finditer(text):
        verb, begin, end = hit["verb"].lower(), hit.start("rest"), hit.end("rest")
        verb = verb if verb.endswith("s") else of_one(f" {verb}").strip()
        goes = re.fullmatch(rf"(?:{STAYS})(?:e?s)?", verb) and re.match(rf"(?:{AT})\s", hit["rest"]), re.fullmatch(rf"(?:{DOES_IT})(?:e?s)?", verb) and re.match(r"(?:the|an?|his|her)\s", hit["rest"])
        for one in NEXT_THERE.finditer(text, begin, end):
            name = one["name"]
            if re.match(r"(?:an?|one)\s", name, re.I) and (re.search(rf"\s(?:{DEEDS})(?:e?s)$", name, re.I) or re.search(r"\s(?:guards|cooks|nurses|judges|watches|counts|tutors)$", name, re.I)):
                continue  # "a cook stirs the soup, a maid guards the door": that is her own verb, and not two guards who stir the door
            who = name if re.fullmatch(A_NAME, name) else "" if not somebody(name.split()[-1]) and not re.search(rf"\s{A_NAME}$", name) else name
            there = re.split(r",|\s(?:and|while)\s", text[one.end():end])[0]
            if who and goes[0 if one["at"] else 1] and not OWN_VERB.search(f" {there} "):
                out.append((*one.span("joint"), [". "]))
                out.append((one.end("name"), one.end(), [f" {verb} "]))
    return sorted(out, key=lambda one: -one[0])


def each_apart(text, somebody):
    """The two together: what stands nowhere twice"""
    first = each_dressed(text)
    return sorted([*first, *(one for one in each_placed(text, somebody) if not any(one[0] < b and a < one[1] for a, b, _ in first))], key=lambda one: -one[0])


def dressed_apart(text, somebody=lambda noun: False):
    """The same text with a sentence for each of them"""
    for start, end, pieces in each_apart(text, somebody):
        text = text[:start] + "".join(one if isinstance(one, str) else text[slice(*one)] for one in pieces) + text[end:]
    return text


def several(word):
    """"thieves" of a thief"""
    for one, many in ((r"m[ae]n$", "men"), (r"(thie|wol|el|dwar|hal)f$", r"\1ves"), (r"(s|x|ch|sh)$", r"\1es"), (r"([^aeiou\W])y$", r"\1ies"), (r"(\w)$", r"\1s")):
        if re.search(one, word, re.I):
            return re.sub(one, many, word, count=1, flags=re.I)
    return word


def beside(words, joint=""):
    """"her daughter" of "a merchant with her daughter" is "her daughter beside her": the two stood in different rooms. joint: what comes before, "with", "and" or "," """
    hit = re.match(rf"(?:(?P<whose>his|her|its|their)\s+)?(?:(?:an?|one|some|several|{NUMBER})\s+)?{FREE}{{0,3}}?(?:{CLOSE}){END}(?:\s+(?-i:{NAME}))?", words, re.I)
    if not hit or not hit["whose"] and joint != "with":
        return words
    rest = words[hit.end():]
    does = re.match(rf"\s*,?\s*(?:(?:who|that)\s+)?(?:(?:is|are)\s+)?({DEEDS}|[a-z]+(?=ing{END}))(?:e?s|ing)?{END}", rest, re.I)
    if does and not re.match(rf"(?:{STAY}){END}", does[1], re.I) or re.search(rf"{HERE}(?:(?!in{END}|with)(?:{AT}|against|along|over)|in\s+front\s+of|in(?=\s+(?:the|room|each|every|his|her|its|their|front)\s))\s+(?!(?:his|her|its|their)\s+(?:heads?|shoulders?|backs?|arms?|hands?|belts?|necks?|face){END})", rest, re.I):
        return words
    return f"{words[:hit.end()]} beside {({'his': 'him', 'its': 'it', 'their': 'them'}.get(hit['whose'].lower(), 'her') if hit['whose'] else 'them')}{rest}"


def is_plural(word):
    return bool(re.fullmatch(r"\w*(?:children|people|folk)", word, re.I)) or singular(word.lower()) != word.lower()


def counted(text):
    return COUNT.index(text.lower()) if text.lower() in COUNT else int(text)


def is_single(one):
    """Whether "a king" or "Queen Mira" is one, and "two guards" or "the servants" aren't"""
    head = re.split(r"[,.;:]|\s(?:with|in|on|at|of|who|that|which)\s", one.strip())[0]
    if re.match(rf"(?:(?:his|her|its|their|the)\s+)?(?:{NUMBER}|some|several|many)\s", head, re.I):
        return False
    return not head or bool(re.match(r"(?:an?|one|another)\s", head, re.I) or re.match(r"[A-ZÀ-Þ]", head)) or not is_plural(head.split()[-1])


def of_one(shared):
    """" sit on their thrones" of a king and a queen is " sits on a throne" of each of them"""
    does = re.match(rf"(\s+(?:(?:both|all|each|who|that)\s+)*)({DEEDS}){END}(.*)$", shared, re.I | re.S)
    if does:
        ends = {"are": "is", "were": "was", "have": "has"}.get(does[2].lower()) or re.sub(r"(?<=[^aeiou])y$", "i", does[2]) + ("es" if re.search(r"(?:s|x|ch|sh|[^aeiou]y)$", does[2]) else "s")
        shared = f"{re.sub(rf'(?:both|all|each)\s+', '', does[1])}{ends}{does[3]}"
    return re.sub(rf"\btheir\s+((?:[\w'’-]+\s+)?)([\w'’-]+[^s\W]s){END}", lambda hit: hit[0] if re.fullmatch(r"backs|hands|arms|faces|heads|eyes|legs|feet|knees|clothes", hit[2], re.I) else with_article(f"{hit[1]}{singular(hit[2])}", "a"), shared, flags=re.I)


# "him", "her" and "them" behind a word for a place, and no "her daughter"
WHOM = re.compile(rf"{HERE}(?P<how>(?:right\s+)?(?:before|behind|in\s+front\s+of|opposite|all\s+around|around|round|on\s+both\s+sides\s+of|near|beside|next\s+to|close\s+to))\s+(?P<whom>him|her|them){END}"
                  rf"(?=\s*(?:$|[,.;:]|(?:and|while|but|in|with|on|at|by|who|as|from|again|now|too|there|under|until|after|every|during|all){END}))", re.I)


class Told:
    """One line about people. beings: what people are called, a pattern. plain(word) -> whether a word with a capital letter is no name. mother(line) -> the line, with a word that says that it is a woman.
    introduced(line) -> [the sentences], "Tom: a miller" for "Tom, a miller". ladies: the first names of women, a pattern"""
    def __init__(self, beings, women, men, plain, mother=None, introduced=lambda line: [line], ladies=r"(?!)"):
        self.beings, self.women, self.men, self.plain, self.mother = rf"(?!(?:he|she|his|hers?|him){END})(?:{beings})", women, men, plain, mother
        self.introduced, self.ladies = introduced, ladies
        self.left = ""  # those of a group of whom nothing was said yet
        self.anybody = rf"(?!(?:he|she|his|hers?|him){END})(?:{beings}|{COMPANIONS}|(?:{PEOPLES})s?|lizardmen|harpies|mummies)"
        self.one = rf"(?:(?:an?|the|one|another|his|her|its|their|my|our|{NUMBER})\s+{FREE}{{0,3}}?{self.anybody}{END})"
        # each who is told of as somebody of their own: "the king" and "two guards" in "the king with two guards"
        last = rf"(?!\s+{self.anybody}{END}(?!\s+(?:the|an?|his|her|its|their|this|that)\s))"  # "a bandit chief" is a chief, and "the guards cook a meal" are guards
        self.mention = re.compile(rf"(?P<joint>^(?:[^\W\d_][^,.;:]{{0,39}}:\s+)?|\s*[,;]\s*(?:and\s+)?|\s+(?:and|with|while|plus)\s+)(?:(?:(?P<many>{NUMBER})|an?|the|one|his|her|its|their|some|several)\s+(?:(?P<own>{NUMBER})\s+)?|)(?P<how>{FREE}{{0,3}}?)(?P<name>{self.anybody}){END}{last}", re.I)
        self.next = re.compile(rf"\s*[,;]\s*(?:and\s+)?(?={self.one}|{FREE}{{0,2}}?{self.anybody}{END})|\s+while\s+(?={self.one}|{FREE}{{0,2}}?{self.anybody}{END})|\s+(?:and|with|plus)\s+(?={self.one}|{FREE}{{0,2}}?(?:[\w'’-]+s|men|women|children){END}(?<=s|n)\b)|\.\s+(?=\S)", re.I)

    def till(self, rest):
        """What is said behind some people -> (what is about all of them, the others behind that)"""
        for hit in self.next.finditer(rest):
            if hit[0].strip().startswith(".") or self.somebody(rest[hit.end():]):
                return rest[:hit.start()], rest[hit.start():]
        return rest, ""

    def somebody(self, words):
        head = re.split(r"[,.;:]|\s(?:with(?:out)?|in|on|of|at|by|for|from|next|near|beside|who|that|which|and|wearing|holding|carrying)\s", words, maxsplit=1)[0].strip()
        return bool(re.search(rf"{HERE}{self.anybody}$", head, re.I) or re.search(rf"{HERE}{self.anybody}\s+(?:{DEEDS}|[a-z]+(?:s|ing)){END}", head, re.I))

    def each(self, ones, shared=""):
        whole = [f"{one}{of_one(shared) if is_single(one) else shared}" for one in ones]
        return f"{', '.join(whole[:-1])} and {whole[-1]}"

    def begins(self, words):
        """Whether somebody stands right at the beginning: "guards", "old men at the bar", but not "years ago he was a king" """
        return bool(re.match(rf"\s*{FREE}{{0,2}}?{self.anybody}{END}", words, re.I))

    # ---- him, her and them ---------------------------------------------------------------------------------------
    def head(self, line):
        """Whom a line is about -> (what others call them, whether they are several, whether it is a woman or None if nothing says so, where that ends), or None"""
        if named := re.match(r"\s*([^\W\d_][^,.;:\"“”]{1,39}):\s", line):
            hit = self.mention.match(line)
            return named[1], False, self.female(hit[0] if hit else line[named.end():]), hit.end() if hit else named.end()
        if self.names_in(line):
            called = re.match(NAME, line)[0]
            return called, False, None, len(called)
        if not (hit := self.mention.match(line)):
            return None
        return f"the {hit['name'].lower()}", bool(hit["many"] or hit["own"]) or is_plural(hit["name"]), self.female(hit[0]), hit.end()

    def female(self, words):
        """True, False, or None if the words don't say it: a merchant may be either"""
        return True if re.search(rf"{HERE}(?:{self.women}){END}", words, re.I) else False if re.search(rf"{HERE}(?:{self.men}){END}", words, re.I) else None

    def spoken_of(self, out, said):
        """"She smiles" behind "Marta, a stout barkeep, and two dwarves" is about Marta -> the sentence with the word for whom it is about, if that isn't whoever was told of last"""
        one = self.whose(out, hit[1]) if (hit := THEY_DO.match(said)) else None
        return said if not one or one[1] else f"{one[0]} {said[hit.end():]}"

    def whose(self, out, who):
        """Whom "she" means behind these lines -> (what one calls them, whether the last line is about that one alone), or None if it can be nobody of them"""
        who, all_ = who.lower(), []  # [(what one calls them, whether they are several, whether it is a woman, their name)], the last first
        lady = lambda name: True if any(re.fullmatch(self.ladies, word, re.I) for word in re.findall(r"[^\W\d_][\w'’-]*", name) if not self.plain(word)) else None
        for line in reversed(out):
            whose = None  # "a ranger and her wolf"
            for one in reversed([*self.mention.finditer(line)]):
                name, sex = one["joint"].partition(":")[0] if ":" in one["joint"] else "", self.female(f"{one['how']}{one['name']}")
                all_.append((f"the {one['name']}", bool(one["many"] or one["own"]) or is_plural(one["name"]), next((told for told in (sex, whose, lady(name)) if told is not None), None), name))
                whose = {"her": True, "his": False}.get(one[0][len(one["joint"]):].split()[0].lower())
            if self.names_in(line):
                all_.append((name := re.match(NAME, line)[0], False, lady(name) if whose is None else whose, name))
        fits = lambda one: one[1] if who == "they" else not one[1] and one[2] in (None, who == "she")
        less = lambda one: 2 if re.fullmatch(rf"the\s+(?:{COMPANIONS})", one[0], re.I) else int(who == "she" and one[2] is None and bool(one[3]))  # "Marta and Tom, a smith. She ...": Tom could be one, but Marta is
        one = min(filter(fits, all_), key=less, default=None)
        return one and (one[0], one is all_[0] and len([*self.mention.finditer(out[-1])]) < 2)

    def again(self, lines):
        """A list that goes on about somebody of an earlier line: "Berta: a baker", "two guards" and then "the baker greets everybody", or "she sweeps the floor", which goes to Berta. A line that begins
        with "the king" itself is about somebody who is there already, and "the guard at the door" and "the guard at the throne" are two of a list: nothing is added to those"""
        out, todo = [], [*lines]
        while todo:
            line = todo.pop(0)
            one = self.whose(out, hit[1]) if (hit := THEY_DO.match(line)) else None
            rows = [f"\0{n}" if not one and re.match(r"\W*the\s", said, re.I) else said for n, said in enumerate(out)]
            names = [] if re.match(r"[^:,]{2,40}:\s", line) else self.names_in(line)  # all of them: Anna Miller is not Tom Miller
            its = len(out) - 1 if one and one[1] else next((n for n in reversed(range(len(out))) if names and all(re.search(rf"(?:^|\s){re.escape(name)}{END}", re.split(r"[.,:]|\s(?:with|and|in|is|for)\s", out[n])[0]) for name in names)), None)
            if its is not None:
                out[its] += f". {line}"
            elif (one or THE_SAME.match(line)) and self.known(rows, f"{one[0]} {line[hit.end():]}" if one else line, todo):
                out = [out[int(row[1:])] if row[0] == "\0" else row for row in rows]
            else:
                out.append(line)
        return out

    def whom(self, lines):
        """"A jester dances before him" behind "the king sits on the throne" is "a jester dances before the king": each line is read alone later, and nobody would know then who that is. "Beside him"
        stays if it is the one of the line right before, for whereto.taken_out knows that one; only who sits there needs the name of the one with the seat"""
        heads = [self.head(line) for line in lines]

        def meant(n, line, hit):
            its = heads[n][3] if heads[n] else 0
            if re.search(self.one, line[its:hit.start()], re.I):  # "an old man talks to a boy next to him"
                return hit[0]
            before = [heads[k] for k in reversed(range(n)) if heads[k] and hit["whom"].lower() not in [other["whom"].lower() for other in WHOM.finditer(lines[k]) if k]]  # "a jester dances before him, two guards stand behind him": both times the king
            close = re.match(r"near|beside|next|close", hit["how"], re.I) and not re.search(rf"{HERE}(?:sits?|sitting|seated){END}", line, re.I)
            if hit["whom"].lower() == "them":
                one = next((one for one in before if one[1]), before[1] if len(before) > 1 else None)  # the king and the queen: before the king
            else:
                one = next((one for one in before if not one[1] and one[2] in (None, hit["whom"].lower() == "her")), None)
            return f"{hit['how']} {one[0]}" if one and not (close and one is heads[n - 1]) else hit[0]
        return [WHOM.sub(lambda hit, n=n, line=line: meant(n, line, hit), line) if n else line for n, line in enumerate(lines)]

    # ---- several sentences ---------------------------------------------------------------------------------------
    def sentences(self, line):
        """"The king sits on his throne. Two guards stand at the door. The guards wear red cloaks." -> ["The king sits on his throne", "Two guards stand at the door, in red cloaks"]: what goes on about somebody
        stays with them, also "He is old" and "Two of them hold torches", and whoever is new begins a line"""
        out, todo = [], [one.strip() for one in SENTENCE.split(line) if one and one.strip()]
        if len(todo) < 2:
            return [line]
        todo = [each for one in todo for some in self.introduced(one) for each in self.named(self.gathered(self.of_somebody(some)))]
        while todo:
            said = todo.pop(0)
            if out:
                said = self.spoken_of(out, said)
                said = re.sub(rf"^(?:please\s+)?give\s+((?:(?:all|both)\s+)?(?:the|his|her|their)\s+{FREE}{{0,2}}?{self.anybody}){END}", r"\1 with", ASKS.sub("", said, count=1) if ASKS.match(said) else said, flags=re.I)
            if not out or not re.search(rf"{HERE}{self.anybody}{END}", out[-1], re.I) and not re.match(NAME, out[-1]):
                out = [*out[:-1], f"{out[-1]}. {said}"] if out else [said]  # "It is evening" is nobody
            elif not (self.part_of(out, said) or self.known(out, said, todo)):
                if self.is_new(out, said):
                    if re.match(r"her\s", said, re.I) and self.mother:
                        out[-1] = self.mother(out[-1])
                    out.append(self.on_its_own(self.how_many(out, said)))
                else:
                    out[-1] += f". {said}"
        return out

    @staticmethod
    def on_its_own(words):
        """"his squire bows" is "the squire bows" in a line of its own, and "her two sons" are "two sons beside her" """
        words = beside(words)
        return re.sub(r"^(?:his|her|its|their)\s+", lambda hit: "" if re.match(rf"(?:{NUMBER})\s", words[hit.end():], re.I) else "the ", words, flags=re.I)

    def ended(self, before):
        """"the king, his queen" was a list that went on: now the last of them has an "and" before it"""
        hits = [*self.mention.finditer(before)]
        return f"{before[:hits[-1].start()]} and {before[hits[-1].end('joint'):]}" if len(hits) > 1 and hits[-1]["joint"].strip() == "," and not any("and" in hit["joint"] for hit in hits) else before

    def how_many(self, out, said):
        """"The guards stand in a row" behind "Captain Rolf commands six guards" is about six of them"""
        hit = re.match(rf"the\s+(?P<how>{FREE}{{0,2}}?)(?P<name>{self.anybody}){END}", said, re.I)
        many = [number for one in out for number, name in re.findall(rf"{HERE}({NUMBER})\s+{FREE}{{0,3}}?({self.anybody}){END}", one, re.I) if singular(name.lower()) == singular(hit["name"].lower())] if hit and is_plural(hit["name"]) else []
        return f"{many[-1]} {said[hit.start('how'):]}" if many else said

    def is_new(self, out, said):
        """Whether a sentence is about somebody of whom nothing was said yet: "his wife Marta sells eggs", "a cook works there", "Marta sings", but not "he is old", "the throne is golden" or "the man is old" """
        if re.match(rf"(?:his|her|its|their)\s+(?:[\w'’-]+\s+){{0,2}}?{self.anybody}{END}", said, re.I):
            return True
        if re.match(r"(?:the|this|that)\s+(?:\w+\s+)?(?:man|woman|person|fellow|guy|creature|beast|boy|girl)\s", said, re.I) and not re.search(r"(?:,|\band)\s", out[-1]):
            return False
        if self.names_in(said):
            return True
        return bool(re.match(self.one, said, re.I) or not re.match(r"(?:he|she|it|they)\s", said, re.I) and self.begins(said) and self.somebody(said))

    def names_in(self, said):
        """["Tom"] of "Old Tom sits by the fire", if a sentence begins with a name"""
        hit = re.match(rf"(?!(?:{NO_NAME})\b){NAME}{END}", said)
        return [word for word in re.findall(r"[A-ZÀ-Þ][\w’'-]+", hit[0]) if not self.plain(word)] if hit else []

    def mentions(self, out, name="", several=None):
        """[(number of the line, hit)], the last first, of those who are told of as somebody of their own: "the king" in "the king and a cook", but not in "a cook for the king". name: only these, several: only
        more than one, or only one"""
        those = [(n, hit) for n in reversed(range(len(out))) for hit in reversed([*self.mention.finditer(out[n])])
                 if several in (None, bool(hit["many"] or hit["own"]) or is_plural(hit["name"]))]
        named = [one for one in those if not name or singular(one[1]["name"].lower()) == singular(name.lower())] or [one for one in those if whereto.in_short(singular(name.lower()), singular(one[1]["name"].lower()))]
        return named or [one for one in those if singular(name.lower()) in one[1]["how"].lower().split()]  # "the dwarf" is the dwarf smith

    def part_of(self, out, said):
        """"Two of the servants sweep the floor and the others bow", "Two of them hold torches", "The others sleep": a part of those who were told of. Changes out -> whether it was that"""
        hit = re.match(rf"(?P<part>{NUMBER}|one|some|half|most)\s+(?:of\s+(?:them|these|those|(?:the|his|her|their|these|those)\s+{FREE}{{0,2}}?(?P<name>{self.anybody}))\s+|(?<=one\s)(?=(?:is|has|carries|(?:{DEEDS})e?s){END})|(?<!one\s)(?=(?:are|have|carry|{DEEDS}){END}))(?P<say>\S.*)$", said, re.I | re.S)  # "two guard the door", but "two guards" are new
        those = self.mentions(out, hit and hit["name"] or "", True)
        others = None if hit else THE_OTHERS.match(said)
        if others and self.left in out:  # "Two of them sing." was said before
            out[out.index(self.left)] = f"{self.left} {said[others.end():].rstrip(' .')}"
            return True
        if not those or not hit and not others:
            return False
        n, group = those[0]
        of_whom = re.search(rf",\s+(?:and\s+)?(?:{NUMBER}|one|some|half|most)\s+of\s+(?:them|whom)\s[^.]*$", out[n], re.I)
        if of_whom if not hit else re.match(rf"one\s+[^;.]*?(?:,|\band)\s+(?:one|another|the\s+(?:other|second|third|last))\s", said, re.I):  # some_of knows both
            out[n] = f"{out[n]}, {said[:1].lower()}{said[1:]}"
            return True
        if not hit:
            return False
        many = counted(group["many"] or group["own"]) if group["many"] or group["own"] else 3
        part = {"some": max(1, round(many / 3)), "half": many // 2, "most": many - max(1, many // 4)}.get(hit["part"].lower()) or counted(hit["part"])
        if not 0 < part <= many:
            return False
        say, *left = THE_OTHERS.split(hit["say"].rstrip(" .,"), maxsplit=1)
        first, *more = AND_TWO.split(say)
        more = [(counted(number), does) for number, does in zip(more[::2], more[1::2])]
        if more and (used := part + sum(number for number, _ in more)) <= many:
            say = first
        else:
            used, more = part, []
        before, (shared, behind) = out[n][:group.start()], self.till(out[n][group.end():])
        place = shared if re.match(rf"\s+(?:{AT}|with|who|from)\s", shared, re.I) else f"{shared} and" if re.match(r"\s+(?:sit|stand|kneel|lie|lean|wait|gather)s?\s", shared, re.I) else ""  # they still sit there
        if before.strip() and OF_ALL.match(shared) and group["joint"].strip() != "with":  # "the king and his servants stand in the hall": he does, too
            before += of_one(shared) if is_single(before) else shared

        def called(some, does, how=""):
            return with_article(f"{how}{group['how']}{singular(group['name'])}{of_one(does)}", "a") if some == 1 else f"{COUNT[some]} {how}{group['how']}{several(singular(group['name']))}{does}"
        who = re.fullmatch(r"(?:is|are)\s+(?:an?\s+)?((?:[\w'’-]+\s+)?[\w'’-]+)", say, re.I)  # "one of them is an old dwarf"
        new = called(part, shared, f"{singular(who[1])} ") if who and not re.match(rf"(?:{AT}|with|from|not)\s|\w+ing\b", who[1], re.I) else called(part, f"{place} {say}")
        self.left = "" if left or many == used else called(many - used, shared)
        rest = [*(called(number, f"{place} {does}") for number, does in more), *([called(many - used, f"{place} {left[0]}")] if left and many > used else [self.left] if self.left else [])]
        kept = re.sub(BEHIND, "", f"{self.ended(before) if not behind.strip(' .') else before}{behind}").strip()
        out[n:n + 1] = [*([kept] if kept else []), new, *rest]
        return True

    def known(self, out, said, todo):
        """"The guards wear red cloaks", of whom something was said already: it goes to them. Changes out, and todo if the sentence goes on about others -> whether it was that"""
        if names := self.names_in(said):  # "Tom cuts wood", of whom something was said already
            n = next((n for n in reversed(range(len(out))) if any(re.search(rf"(?:^|\s){re.escape(name)}{END}", re.split(r"[.,:]|\s(?:with|and|in|is|for)\s", out[n])[0]) for name in names)), None)
            if n is not None:
                out[n] += f". {said}"
            return n is not None
        no_more = rf"(?!\s+{self.anybody}(?<![^s]s){END})"  # "the dwarf smith" is a smith, but in "the chief counts coins" and "the cook cooks" that is what they do
        hit = re.match(rf"(?:(?:both|all)\s+(?:of\s+)?)?(?:the|these|those|his|her|their|both|all)\s+(?:(?:{NUMBER})\s+)?(?P<how>{FREE}{{0,2}}?)(?P<name>{self.anybody}){END}(?!['’]){no_more}\s*(?P<say>.*)$", said, re.I | re.S)
        if not hit:
            return False
        many, how, whole_of = is_plural(hit["name"]), (hit["how"] or "").strip().lower(), [self.of_all(self.pairs(line)) for line in out]  # both of "a king and a queen sit on their thrones" do so, before one of them gets a line
        those = self.mentions(whole_of, hit["name"], None if many else False)
        some = [one for one in those if how in one[1]["how"].lower()] or (those if len(those) == 1 else [])
        if not some or not many and len(some) > 1:
            return False
        say, others = self.till(f" {hit['say']}")
        whole, place = f"{said[:hit.start('say')]}{say.strip(' .,')}", re.match(rf"\s*(?:{AT})\s", say, re.I)  # but no "in red cloaks" of "wear red cloaks"
        say = whereto.described(say.strip(" .,"))
        if any(place and re.match(rf"\s+(?:{AT})\s", self.till(whole_of[n][one.end():])[0], re.I) for n, one in some):
            return False  # "the guard at the gate" and "the guard at the tower" are two
        for n in {n for n, _ in some}:
            out[n] = whole_of[n]
        for n, one in some:  # the last ones first, so what stands before them keeps its place
            shared, behind = self.till(out[n][one.end():])
            does = re.match(rf"(?:{DEEDS})(?:e?s)?{END}", say, re.I)
            busy = re.match(rf"\s+(?:{DEEDS})(?:e?s)?{END}", shared, re.I) or re.search(rf",\s+(?:who\s+)?(?:{DEEDS})(?:e?s)?{END}", shared, re.I)  # "Marta: a cook in a red apron, stands behind the bar"
            bare = not does and re.fullmatch(r"(?:(?:very|quite|so|too)\s+)?[\w'’-]+(?:(?:\s*,\s*|\s+and\s+)[\w'’-]+)*", say)  # "a baker, thin"
            joint = " and " if does and busy else " " if does or not shared.strip() and not bare else ", "
            before, those = out[n][:one.start()], out[n][one.end("joint"):one.start("name")]
            old = "" if how in one["how"].lower() else f"{how} "  # "a king. The old king greets everybody"
            more = f"{shared.rstrip()}{joint if say else ''}{say}"
            if behind.lstrip().startswith("."):  # more sentences are about them already, and this is one more
                more, behind = f"{shared}{behind.rstrip(' .')}. {whole}", ""
            those = f"{re.sub(r'(?<![^ ])(a) $', r'\1n ', those, flags=re.I) if old[:1] in tuple('aeiou') else those}{old}{one['name']}{more}"
            if one.start("joint") == 0:
                before, those = "", f"{one['joint']}{those}"
            behind = re.sub(BEHIND, "", behind) if behind.strip(" .") else ""
            if before and re.match(r"her\s", those, re.I) and self.mother:
                before = self.mother(before)
            if re.match(r"her\s", behind, re.I) and self.mother:  # "the ranger, and her wolf"
                those = self.mother(those)
            # each in a line of their own: "a mother and her two children play" would be about her, too
            out[n:n + 1] = [*([self.ended(before)] if before.strip() else []), self.on_its_own(those), *([self.on_its_own(behind)] if behind else [])]
        if others.strip():
            todo.insert(0, re.sub(BEHIND, "", others))
        return True

    # ---- a group in one word -------------------------------------------------------------------------------------
    def leader(self, before):
        """Who the men of the one before are: "a goblin chief" has goblins, "the captain" guards"""
        head = re.split(r"[,.;:]|\s(?:with|in|on|at|and|who|that|which)\s", before)[-1] if not re.search(rf"{HERE}{self.beings}\s*$|captain of", before, re.I) else before
        if hit := re.search(rf"{HERE}((?:{PEOPLES}|{self.beings}))\s+(?:{LEADERS}){END}", head, re.I):
            if not re.fullmatch(rf"{LEADERS}|guard|old|young", hit[1], re.I) and singular(hit[1]) == hit[1]:
                return several(hit[1].lower())
        if hit := re.search(rf"{HERE}(gang|cult|clan|guild)\s+(?:{LEADERS}){END}", head, re.I):
            return {"gang": "thugs", "cult": "cultists", "clan": "tribesmen", "guild": "merchants"}[hit[1].lower()]
        for words, those in FOLLOWERS:
            if re.search(rf"{HERE}(?:{words}){END}", head, re.I):
                return those
        trades = [hit[0] for hit in re.finditer(rf"{HERE}{self.beings}{END}", head, re.I)]
        trade = singular(trades[-1].lower()) if trades else ""
        return several(trade) if trade and not re.fullmatch(rf"{self.women}|{self.men}|(?:half-)?(?:elf|orc)|dwarf|gnome|halfling|human", trade, re.I) else "men"

    def of_somebody(self, line):
        """"his men", "five of his men", "his family", "their court": who that is"""
        line = re.sub(rf"{HERE}({NUMBER})\s+of\s+(?:his|her|its|their)\s+(?=\w)", r"\1 ", line, flags=re.I)
        said = re.compile(rf"{HERE}(?:(?P<whose>his|her|its|their)\s+)?(?:(?P<many>{NUMBER})\s+)?(?P<how>{FREE}{{0,2}}?)(?:(?P<men>{MEN})|(?P<family>family)|(?P<house>{'|'.join(words for words, _ in HOUSES)})){END}(?!\s+of\b)", re.I)

        def put(hit):
            before = line[:hit.start()]
            joint = re.search(r"(?:,|\b(?:and|with|plus))\s*$", before)
            if not joint or not (hit["whose"] or hit["many"]) or not self.somebody(re.sub(r"^.*(?:,|\band)\s+(?=\S)", "", before[:joint.start()])) and not re.search(rf"{HERE}{self.anybody}{END}", before, re.I):
                return hit[0]
            if hit["men"]:
                those = self.leader(before[:joint.start()])
                return f"{hit['many'] + ' ' if hit['many'] else ''}{hit['how']}{those}"
            if hit["family"]:
                race = re.search(rf"{HERE}(?:half-)?(?:elf|elven|dwarf|dwarven|gnome|halfling|orc){END}", before, re.I)
                return f"a {race[0] + ' ' if race else ''}{'husband' if self.is_woman(before[:joint.start()]) else 'wife'} and two children"
            return next(those for words, those in HOUSES if re.fullmatch(words, hit["house"], re.I))
        line = said.sub(put, line)
        return re.sub(rf"{HERE}(his|her|their)\s+({'|'.join(CROWNED)}){END}(?!\s+[A-ZÀ-Þ])", lambda hit: f"{hit[1]} {CROWNED[hit[2].lower()]}" if re.search(r"\b(?:king|queen|emperor|empress)\b", line[:hit.start()], re.I) else hit[0], line)

    def is_woman(self, words):
        said = [(hit.start(), n) for n, sex in enumerate((self.men, self.women)) for hit in re.finditer(rf"{HERE}(?:{sex}){END}", words, re.I) if hit[0].lower() not in ("his", "her", "he", "she")]
        return bool(said and max(said)[1])

    def gathered(self, line):
        """"a crowd of villagers", "an angry mob", "a family of four", "a noble couple" """
        for words, many in MANY:
            line = re.sub(rf"{HERE}(?:{words})(?=\s+(\S.*))", lambda hit, many=many: many if self.begins(hit[1]) else hit[0], line, flags=re.I)

        def together(hit):
            words, many, who = next(row for row in GATHERED if re.fullmatch(row[0], hit["what"], re.I))
            if not many or re.search(r"\bof\s+$", line[:hit.start()], re.I) or hit["of"] and not self.begins(line[hit.end():]):  # "the leader of the band", "a circle of stones"
                return hit[0]
            if hit["what"].lower() == "band" and re.search(r"\b(?:play|music|song|danc|tune)", line, re.I):
                who = "musicians"
            how = [word for word in hit["how"].split()]
            many = max([many, *(round(many * LARGE[word.lower()]) for word in how if word.lower() in LARGE)], key=lambda n: abs(n - many))
            how = " ".join(word for word in how if word.lower() not in LARGE)
            if hit["of"]:
                return f"{hit['many'] or COUNT[min(12, max(2, many))]} {how + ' ' if how else ''}"
            if not who:
                return hit[0]
            many = counted(hit["just"]) if hit["just"] else many
            return who if not many else f"{COUNT[min(12, max(2, many))]} {how + ' ' if how else ''}{who}"
        for words, many, who in GATHERED:  # those of whom each is somebody else, and all of them do it: "a caravan waits at the gate"
            while not many and (hit := re.search(rf"{HERE}(?<!\bof )(?:an?|the|one)\s+(?:{FREE}{{0,2}}?)(?:{words}){END}(?!\s+of\b|['’\w-]|\s+(?:masters?|leaders?|guards?|wagons?|drivers?|owners?|directors?|captains?|members?|camps?|sites?|routes?|tents?|animals?|people)\b)", line, re.I)):
                shared, others = self.till(line[hit.end():])
                shared = re.sub(rf"^(\s+(?:{DEEDS}))(?:(?<=ch|sh)es|(?<=ss)es|s){END}", r"\1", shared, flags=re.I)  # camels are no people, so the last line here doesn't know them
                line = line[:hit.start()] + self.each(re.split(r",\s+|\s+and\s+", who), shared) + others
        kinds = "|".join(words for words, *_ in GATHERED)
        line = re.sub(rf"{HERE}(?:an?|the|one)\s+(?P<how>{FREE}{{0,2}}?)(?P<what>{kinds}){END}(?:\s+of\s+(?P<just>{NUMBER})(?!\s+{self.anybody}{END}(?!\s+(?:the|an?|their)\s))(?=\s*(?:$|[,.;:!?]|(?:{AT}|with|who|that|and|(?:{DEEDS})(?:e?s|ing)?)\b))|(?P<of>\s+of\s+)(?:(?P<many>{NUMBER})\s+)?(?!the\b|his\b|her\b)(?=\w)|(?!\s+of\b))", together, line, flags=re.I)

        while hit := re.search(rf"{HERE}(?:an?|the|one)\s+(?P<how>{FREE}{{0,2}}?)family{END}(?:\s+of\s+(?:(?P<many>{NUMBER}){END}|(?P<who>{self.beings}){END}))?(?!['’\w-])", line, re.I):
            shared, others = self.till(line[hit.end():])
            how, many = hit["how"], counted(hit["many"]) if hit["many"] else 4
            pair = [f"two {how}{several(singular(hit['who']))}"] if hit["who"] else [with_article(f"{how}{one}", "a") for one in ("man", "woman")]
            left = [f"{COUNT[min(12, many - 2)]} {'children' if many > 3 else 'child'}"] if many > 2 else []
            line = line[:hit.start()] + self.each([*pair, *left], shared) + others
        line = re.sub(rf"{HERE}(?P<many>{NUMBER}|some|several)\s+(?P<how>{FREE}{{0,2}}?)couples{END}(?P<rest>[^,;.]*)", lambda hit: self.each([f"{hit['many']} {hit['how']}{sex}" for sex in ("men", "women")], hit["rest"]), line, flags=re.I)
        while hit := re.search(rf"{HERE}(?P<a>an?|the|one)\s+(?P<how>{FREE}{{0,2}}?)couple{END}(?!\s+of\b)", line, re.I):
            shared, others = self.till(line[hit.end():])
            words, pair = next(row for row in COUPLES if re.search(rf"{HERE}(?:{row[0]}){END}" if row[0] else "", hit["how"], re.I))
            how = re.sub(rf"{HERE}(?:{words or 'married|loving|happy|young married'}|married|loving){END}\s*", "", hit["how"], flags=re.I)
            line = line[:hit.start()] + self.each([with_article(f"{how}{one}", hit["a"]) for one in pair], re.sub(r"^\s+in\s+love\b", "", shared)) + others
        # "a patrol walks through the market" are three guards who walk
        return re.sub(rf"({HERE}(?:{NUMBER})\s+{FREE}{{0,3}}?(?={self.anybody}{END})[\w'’-]+(?:s|n|folk|people)\s+(?:{DEEDS}))(?:(?<=ch|sh)es|(?<=ss)es|s){END}", r"\1", line, flags=re.I)

    # ---- two under one "a", and what is said of all of them ------------------------------------------------------
    def are_two(self, one, other):
        """Whether "a king and queen" are two: nobody is both. "A soldier and drunk" is one"""
        sex = lambda word: next((n for n, words in enumerate((self.women, self.men)) if re.fullmatch(words, word, re.I)), None)
        fits = lambda words, word: bool(re.fullmatch(words, word, re.I))
        return None not in (sex(one), sex(other)) and sex(one) != sex(other) or fits(YOUNGER, other) and not fits(YOUNGER, one) or fits(COMPANIONS, other) or fits(SERVING, other) and fits(SERVED, one)

    def pairs(self, line):
        """"a king and queen on their thrones" -> "a king on their thrones and a queen on their thrones", and "a man, woman and child" are three"""
        bare = rf"(?!(?:an?|the|one|another|his|her|its|their|{NUMBER})\s){FREE}{{0,2}}?{self.anybody}{END}"
        said, at = re.compile(rf"{HERE}(an?|the|his|her|their|my|our)\s+({FREE}{{0,3}}?{self.beings}{END})((?:(?:\s*,\s*(?:and\s+)?|\s+(?:and|&)\s+){bare})+)", re.I), 0
        last = lambda words: re.search(rf"{HERE}{self.anybody}$", words.strip(), re.I)[0]
        while hit := said.search(line, at):
            at = hit.start() + 1
            ones = [hit[2], *(one for one in re.split(r"\s*,\s*(?:and\s+)?|\s+(?:and|&)\s+", hit[3]) if one)]
            if all(singular(last(one)) == last(one) for one in ones) and all(self.are_two(last(a), last(b)) for a, b in zip(ones, ones[1:])):
                shared, others = self.till(line[hit.end():])
                new = line[:hit.start()] + self.each([with_article(one, hit[1]) for one in ones], shared if len(ones) == 2 or OF_ALL.match(shared) else "") + ("" if len(ones) == 2 or OF_ALL.match(shared) else shared)
                line, at = new + others, len(new)
        return line

    # ---- some of them --------------------------------------------------------------------------------------------
    def some_of(self, line):
        """"six guards, two of them with crossbows" -> "four guards and two guards with crossbows", "two guards, one with a bow and the other with a sword" -> "a guard with a bow and a guard with a sword" """
        those = rf"{HERE}(?P<many>{NUMBER})\s+(?P<how>{FREE}{{0,3}}?)(?P<who>{self.beings}){END}(?P<at>[^,;.:]*?)\s*,\s+(?:and\s+)?"
        while hit := re.search(rf"{those}(?P<part>{NUMBER}|one|some|half|most)\s+of\s+(?:them|whom|these|those)\s+", line, re.I):
            many = counted(hit["many"])
            part = min(many - 1, {"some": max(1, round(many / 3)), "half": many // 2, "most": many - max(1, many // 4)}.get(hit["part"].lower()) or counted(hit["part"]))
            if part < 1:
                break
            rest, *left = THE_OTHERS.split(line[hit.end():], maxsplit=1)  # "and the others bow"
            (rest, others), (does, more) = self.till(rest), self.till(left[0]) if left else ("", "")
            others += more
            rest = re.sub(r"^(?:is|are|wears?(?=\s))\s+", lambda verb: "in " if verb[0].lower().startswith("wear") else "", rest)
            called = lambda n, how="", after="": f"{COUNT[n]} {how}{hit['how']}{singular(hit['who']) if n == 1 else hit['who']}{of_one(hit['at']) if n == 1 else hit['at']}{after}"
            who = re.fullmatch(r"(?:an?\s+)?((?:[\w'’-]+\s+){0,1}[\w'’-]+)", rest)
            line = line[:hit.start()] + self.each([called(many - part, "", f" {does.rstrip(' .')}" if does else ""), called(part, f"{singular(who[1])} ") if who and not re.match(rf"(?:with|in|on|at|from|who)\b|\w+ing\b|(?:{DEEDS}|carry|carries|have|has|holds?|gets?)(?:e?s)?\b", rest) else called(part, "", f" {rest}")]) + others
        one = r"(?:one|another|the\s+(?:other|second|third|fourth|last)(?:\s+one)?)"
        if hit := re.search(rf"{those[:-len('(?:and' + chr(92) + 's+)?')]}(?P<each>one\s+[^;.]*?(?:,|\band)\s+{one}\s+[^;.]*)", line, re.I):
            each = [re.sub(rf"^{one}\s+", "", piece, flags=re.I) for piece in re.split(rf"\s*,\s*(?:and\s+)?(?={one}\s)|\s+and\s+(?={one}\s)", hit["each"], flags=re.I)]
            many, others = counted(hit["many"]), ""
            each[-1], others = self.till(each[-1])
            if 1 < len(each) <= many:
                sex = next((f"{sex} " for sex, words in (("female", self.women), ("male", self.men)) if re.fullmatch(words, singular(hit["who"]), re.I)), "")
                each = [re.sub(r"^is\s+(?!\w+ing\b)", "", how) for how in each]
                who = lambda how: re.sub(r"^(an?)\s+", lambda one: f"a {sex}" if sex else one[0], how) if re.match(r"an?\s", how) and self.somebody(how) else f"{with_article(hit['how'] + singular(hit['who']), 'a')}{hit['at']} {how}" if re.match(rf"(?:{DEEDS})(?:e?s){END}", how, re.I) else with_article(f"{hit['how']}{singular(hit['who'])}{hit['at']} {how}", "a") if re.match(r"(?:with(?:out)?|in|on|at|from|who|near|by)\b|\w+ing\b", how) else with_article(f"{how} {hit['how']}{singular(hit['who'])}{hit['at']}", "a") \
                    if len(how.split()) == 1 else with_article(f"{how.split(' ', 1)[0]} {hit['how']}{singular(hit['who'])}{hit['at']} {how.split(' ', 1)[1]}", "a")
                left = [f"{COUNT[many - len(each)]} {hit['how']}{hit['who'] if many - len(each) > 1 else singular(hit['who'])}{hit['at']}"] if many > len(each) else []
                line = line[:hit.start()] + self.each([*map(who, each), *left]) + others
        return line

    def of_all(self, line):
        """"a king and a queen sit on their thrones" is about both, and "a king with two guards at the door" isn't"""
        said, at = re.compile(rf"{HERE}{self.one}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+){self.one})+(?={OF_ALL.pattern})", re.I), 0
        while hit := said.search(line, at):
            shared, others = self.till(line[hit.end():])
            ones = [one for one in re.split(rf"\s*,\s*(?:and\s+)?|\s+and\s+(?={self.one})", hit[0], flags=re.I) if one]
            new = line[:hit.start()] + self.each(ones, shared)
            line, at = new + others, len(new)
        return line

    def named(self, line):
        """"Tom and Marta sit at the table" -> ["Tom sit at the table", "Marta sit at the table"], and "a smith and Marta" -> ["a smith", "Marta"]"""
        real = lambda name: not re.search(r"['’]s\b", name) and any(not self.plain(word) for word in re.findall(r"[A-ZÀ-Þ][\w’'-]+", name))
        if (hit := re.match(rf"\s*({NAME}(?:\s*,\s*{NAME})*)\s*,?\s+(?:and|&)\s+({NAME}){END}(?!\s*:)(.*)$", line, re.S)) and all(map(real, ones := [*re.split(r"\s*,\s*", hit[1]), hit[2]])):
            shared, others = self.till(hit[3])
            return [*(f"{one}{of_one(shared)}" for one in ones), *([re.sub(r"^\s*(?:[,;.]\s*(?:and\s+)?|(?:and|with|plus)\s+)", "", others)] if others else [])]
        if (hit := re.match(rf"\s*(\S.*?)\s*,?\s+and\s+({NAME}){END}(?!\s*:)(.*)$", line, re.S)) and real(hit[2]) and re.fullmatch(rf"(?:.*[,\s])?{self.one}", hit[1], re.I | re.S):
            shared = hit[3] if OF_ALL.match(hit[3]) else ""
            return [f"{hit[1]}{of_one(shared) if is_single(hit[1]) else shared}", f"{hit[2]}{of_one(hit[3]) if shared else hit[3]}"]
        return [line]


def with_article(words, article):
    """"an old man" of "old man" and "a" """
    return f"{('an' if words[:1].lower() in 'aeiou' else 'a') if article.lower() in ('a', 'an', 'one') else article} {words}"


def with_somebody(line, anybody):
    """"A farmer with a dog stands at the door": the verb is the farmer's, and it was the dog's -> [the farmer with what they do, who is with them]. "A king with two guards at the door" stays as it is"""
    hit = re.match(rf"(?P<one>(?:(?!\b(?:with|and|who|that|which|{DEEDS})\b)[^,.;:])*?{HERE}(?:{anybody}))\s+with\s+(?P<other>(?:an?|the|his|her|their|{NUMBER})\s+(?:(?!(?:in|on|at|of)\b)[\w'’-]+\s+){{0,2}}?(?:{anybody})){END}"
                   rf"(?P<at>(?:\s+(?:in\s+front\s+of|at|by|near|beside|before|behind)\s+(?:the|an?|his|her|their)\s+[\w'’-]+)?)(?P<does>\s+(?P<verb>{DEEDS})(?P<s>e?s)?{END}.*)$", line, re.I | re.S)
    if not hit or bool(hit["s"]) != is_single(hit["one"]) or not hit["s"] and not is_single(hit["other"]):
        return None
    return [f"{hit['one']}{hit['at']}{hit['does']}", f"{re.sub(r'^(?:his|her|their)[ ]', lambda own: own[0] if is_plural(hit['other'].split()[-1]) else 'the ', hit['other'], flags=re.I)} beside them"]


def told_apart(line, beings, women, men, plain):
    """-> [the sentences], with each of a group for itself. What somebody says and a line that begins with a name and a colon stay as they are"""
    if re.match(r"[^:,]{1,40}:\s", line) or not HERDS.search(line) and not re.search(rf"\s(?:and|&|with|by|while|of)\s|{HERE}(?:{'|'.join(words for words, *_ in GATHERED)}|couples?|family|both|many|half|dozens|lots|plenty|loads|numerous|various|multiple){END}|,\s+one\s", line, re.I):
        return [line]
    told = Told(beings, women, men, plain)
    if (herd := HERDS.search(line)) and herd.start() and (herd["many"] or herd["flock"] or is_plural(herd["them"])):
        first, them, rest = line[:herd.start()].rstrip(" ,"), f" with {herd['many'] or ('five ' if herd['flock'] else 'three ')}{herd['how']}{herd['them']}", line[herd.end():]
        line = f"{first} who {rest[5:]}{them}" if re.match(r" and [a-z]+s\b[^,.;:]*$", rest) else first + them + rest  # "herds two goats and hums": it is the boy who hums
    if two := with_somebody(line, told.anybody):
        return [each for one in two for each in told_apart(one, beings, women, men, plain)]
    line = re.sub(r"\s*,?\s+while\s+(?=(\S.*))", lambda hit: " and " if told.begins(re.sub(rf"^(?:an?|the|one|his|her|its|their|{NUMBER})\s+", "", hit[1], flags=re.I)) else hit[0], line, flags=re.I)
    if (hit := BESIDE.search(line)) and told.somebody(line[hit.end():]) and re.search(rf"{HERE}(?:{told.anybody}|{'|'.join(words for words, *_ in GATHERED)}){END}", line[:hit.start()], re.I):
        line = f"{line[:hit.start()]} and {line[hit.end():]}"
    line = told.of_all(told.some_of(told.pairs(told.gathered(told.of_somebody(line)))))
    return told.named(line)
