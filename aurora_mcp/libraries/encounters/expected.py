"""Ambushes, nests and waves of enemies in a wish, and whether an area has them: for demands.WHOLE and demands.CHECKS. What the words mean ambushes.py reads, here as in make_encounter. Nobody else hears these words:
the bandits of an ambush are nobody who stands there. Library "encounters"."""
import re

import ambushes
import demands
import furniture
import naming
import roomsense
import waves
import yardstick
from demands import MISSING, THERE, WRONG, Demand

SPEAKS = re.compile(r"\b(?:ambush(?:es|ed|ing)?|waylay(?:s|ing)?|waylaid|encounters?|spawn(?:s|ers?|ing)?|re-?spawn(?:s|ing)?|reinforcements?|waves?\s+of\s+(?!(?:heat|sound|light|water|the\s+sea)\b)[\w'-]+"
                    r"|until\s+(?:the|their|its|that)\s+[\w'-]+\s+(?:is|are|gets?)\s+(?:destroyed|burn(?:ed|t)|smashed|broken|gone))\b", re.I)
# "A ghost wakes when somebody takes the crown": nobody said ambush, and nobody else knows what happens then
WAKES = re.compile(rf"\b(?:{ambushes.ALIVE}|ris(?:es?|ing)|appears?|emerges?|(?:climb|burst|crawl|creep|step|jump|leap|break|com)(?:e?s)?\s+(?:out|forth|up)|materiali[sz]es?)\b", re.I)
MONSTER = re.compile(r"\b(?:ghosts?|spirits?|specters?|spectres?|phantoms?|wraiths?|undead|skeletons?|zombies?|mumm(?:y|ies)|ghouls?|ghasts?|wights?|vampires?|lich(?:es)?|shadows?|golems?|gargoyles?|constructs?|guardians?|horrors?|elementals?|demons?|devils?|fiends?|imps?|dragons?|wyrmlings?"
                     r"|spiders?|scorpions?|beetles?|snakes?|serpents?|rats?|bats?|wol(?:f|ves)|worgs?|bears?|trolls?|ogres?|giants?|goblins?|hobgoblins?|bugbears?|orcs?|kobolds?|gnolls?|minotaurs?|medusas?|harp(?:y|ies)|slimes?|oozes?|bandits?|robbers?|cultists?|assassins?|monsters?|beasts?|creatures?|enem(?:y|ies))\b", re.I)
SAID = re.compile(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'(?:[^']|(?<=\w)'(?=\w))*'(?!\w)")  # a guard may well speak of an ambush
NO = re.compile(r"\b(?:no|without(?:\s+any)?)\s+(?:[\w'-]+\s+)?$", re.I)
WHERE = re.compile(r"\b(?:where|in\s+which|on\s+which|at\s+which)\s+", re.I)
JOINT = re.compile(r"\b(?:and|with|but|then|plus)\s+", re.I)
SEVERAL = re.compile(rf"(?:^|[,.;:]|\b(?:where|which)\b)\s*(?!(?:an?|one|single)\b)(?:{ambushes.N}|some|several)\s+[^,.;:]*$", re.I)  # "four skeletons" and a ghoul: both of them
A_SPOT_FOR = re.compile(r"\b(?:places?|spots?|perfect|ideal|good|great)\s+for\s+(?=an?\s)", re.I)
A_COMMA = re.compile(r"\s*,\s*(?:(?:and|then|but)\s+)?")
OF_A_PLACE = re.compile(r"\b(?:camp|village|town|city|den|lair|cave|crypt|fort(?:ress)?|castle|keep|tower|house|hut|hideout|nest|hive)s?\s+(?:full\s+)?of\s+", re.I)  # "a camp of bandits who ambush travellers": the camp stands there
A_ROOM = re.compile(r"\b(?:in|into|inside)\s+(?:the|its)\s+[\w-]+(?:\s+but\s+one)?(?:\s+one)?(?=\s*(?:$|[,.;:!?]|(?:and|or|when|with|who|that|from|at|by|only|but|two|three|four|five|six|some|an?|\d+)\b))", re.I)
IN_THERE = re.compile(r"\b(?:in\s+(?:it|there|that\s+(?:one|room|chamber|cave|hall))|(?<!is )(?<!are )there(?!\s+(?:is|are|will|should|shall|must)\b|'))", re.I)
OPENS_IT = re.compile(rf"\b(?P<does>{ambushes.DOES})\s+(?:it|them)\b", re.I)
CAN_BE_USED = re.compile(r"\b(?:levers?|switch(?:es)?|gates?|doors?|portals?|bells?|gongs?|horns?|tombs?|graves?|coffins?|sarcophagus|crystals?|gems?|idols?|swords?|crowns?)\b", re.I)
SO_FAR = "\ue110"
A_ROOMS_NAME = re.compile(rf"(?:^|[.;!?\n])[\s*-]*(?:and\s+|then\s+)*(?P<room>(?:(?P<at>in|at)\s+)?(?P<the>the\s+)?(?:(?!(?:in|at|on|by|of|from|an?|and|with|for|to|near|ambush\w*|encounters?|fights?|waves?|spawns?)\b)[\w-]+\s+){{0,2}}(?:{roomsense.ANY}|{roomsense.NAMED}|(?:{ambushes.A_WAY.pattern}))(?P<n>\s+\d+)?)\s*:(?P<rest>[^.;!?\n]*)$", re.I)  # "Second chamber: a chest, four goblins ambush the party"
# ---- who only speaks of an ambush, was in one or hunts those who lie there, asks for none ----
TELLS = (r"(?:says?|said|saying|tells?|told|telling|talks?|talking|speaks?|spoke|speaking|warn(?:s|ed|ing)?|sings?|sang|singing|knows?|knew|whispers?|gossips?|complain(?:s|ed|ing)?|boasts?|reports?|thinks?|believes?|hears?|heard|reads?|asks?|dream(?:s|ed|t)?"
         r"|worr(?:y|ies|ied))")
TOLD = re.compile(rf"\b(?:{TELLS}(?:\s+(?:you|us|me|them|him|her|people|players|travell?ers|every(?:body|one)|any(?:body|one)|the\s+(?:party|players?|heroes)))?\s+(?:of|about|that|how|where|why|who|what|against)|(?:afraid|scared|terrified)\s+(?:of|that|to)|fears?\s+(?:the|that|those|an?)"
                  rf"|(?:stor(?:y|ies)|tales?|rumou?rs?|news|songs?|legends?|maps?|paintings?|pictures?|memor(?:y|ies))\s+(?:of|about|that)|because|since|find(?:s|ing)?\s+out|hunt(?:s|ing)?\s+(?!{ambushes.THE_PARTY})(?:the|those|down)|(?:look|search)(?:s|es|ing)?\s+for|about\s+(?!\d|{ambushes.N}\b))\b", re.I)
WRITTEN = re.compile(rf"\b(?:{TELLS}|signs?|notes?|letters?|posters?|boards?|books?|inscriptions?|texts?|words|lines?|quests?|rumou?rs?|journals?|entr(?:y|ies))\s*:\s*$", re.I)
OF_ONE = re.compile(rf"\b(?:(?<!kind )(?<!sort )(?<!type )of|about|after|since|before|during|at|against|despite|surviv(?:es?|ed|ing)|escaped(?:\s+from)?|remembers?|for(?=\s+the\b)|(?:places?|spots?|perfect|ideal|good|great)\s+for"
                    rf"|(?:killed|slain|died|dead|wounded|hurt|injured|lost|caught|fell)\s+(?:in|by|during|after))\s+(?:(?:an?|the|that|this|those|these|his|her|their|our|its|any|{ambushes.N})\s+)+(?:[\w'-]+\s+){{0,2}}$", re.I)
IS = re.compile(r"\b(?:is|are|be|being|gets?|getting)\s+(?:(?:then|suddenly|also|always|often|sometimes|regularly)\s+)*$", re.I)
NO_FIGHT = re.compile(r"\b(?:chance|close|brief|romantic|friendly|peaceful)\s+$|\b(?:her|his|their|its)\s+(?:own\s+)?$", re.I)
PLAYERS = r"(?:(?:the|all|new|a|any)\s+)*(?:players?|party|heroes|characters?|everybody|everyone|i|we|you|me|us)"
ARRIVES = re.compile(rf"\b{PLAYERS}(?:'s)?\s+(?:(?:will|should|shall|can|must|first|always|also|to)\s+)*$", re.I)  # "where the players spawn", "the player's spawn point"
FOR_PLAYERS = re.compile(rf"\s+(?:point|location|area|place|room)?s?\s*(?:for|of)\s+{PLAYERS}\b", re.I)
BEARS = re.compile(r"\s+(?!(?:at|in|on|near|by|from|when|whenever|if|every|each|after|only|again|behind|around|here|there|once|with|out|and|or|until|while|during|points?|areas?|spots?)\b)[\w'-]+", re.I)  # "a dragon who spawns wyrmlings"
MORE_AND_MORE = re.compile(r"\b(?:every|each|keeps?|more|again|comes?|coming|come|new|endless(?:ly)?|waves?|appears?|crawls?|pours?)\b", re.I)


def asked_for(wish, first, hit):
    """Whether these words ask for an ambush: "a merchant who was ambushed on the road" and "a guard who warns of ambushes" don't. first: where this part of the sentence begins"""
    word, before, after = hit[0].lower(), wish[first:hit.start()], wish[hit.end():]
    if TOLD.search(before) or first and WRITTEN.search(wish[:first]):
        return False
    if word in ("ambushed", "waylaid"):
        return bool(IS.search(before))
    if word.startswith("until"):  # "a farmer who won't sleep until the wolves are gone"
        return bool(MORE_AND_MORE.search(wish[max(wish.rfind(sign, 0, hit.start()) + 1 for sign in ".;!?\n"):hit.start()]))
    if "spawn" in word and (ARRIVES.search(before) or FOR_PLAYERS.match(after) or re.search(r"\b(?:who|that|which)\s+$", before, re.I) and BEARS.match(after)):
        return False
    if re.match(rf"\s+{ambushes.THE_PARTY}", after, re.I):  # they do it
        return True
    return not NO_FIGHT.search(before) and (not (one := OF_ONE.search(before)) or bool(re.search(r"\bfor\b", one[0], re.I) and re.match(r"\s+(?:by|of|with)\s", after, re.I)))  # "a good place for an ambush by four goblins"


def within(words, room):
    """The same in this room, "in the last chamber" or "at the bridge", if they don't name one: what else they name stands there then, "the chest in the last chamber" """
    if not room or roomsense.place_in(words) or ambushes.IN_ROOM.search(words):
        return words
    if not ambushes.read(words).place:
        return f"{room}, {words}"
    at = next((hit.end() for hit in ambushes.WHERE.finditer(words) if hit["at"]), 0)
    return f"{words[:at]} {room}{words[at:]}" if at and room.startswith("in ") else words


def in_full(words, before=""):
    """The same with the room that "in the second one" and "there" mean, or whose name stands before a colon. before: what was said before these words"""
    own = (it := ambushes.OPENS_IT.search(words)) and ambushes.NAMED_LAST.search(words[:it.start()])  # "a skeleton climbs out of a coffin when somebody opens it"
    if not own and (hit := OPENS_IT.search(words)):  # "a chest, two ghouls ambush whoever opens it"
        things = sorted([*((a, b) for a, b, _ in furniture.spans(before.lower())), *(one.span() for one in CAN_BE_USED.finditer(before))])
        words = f"{words[:hit.end('does')]} the {' '.join(before[slice(*things[-1])].split()[-2:])}{words[hit.end():]}" if things else words
    colon = words.find(":") + 1
    if name := A_ROOMS_NAME.search(words[:colon]):
        words = words[colon:].strip()
    if name := name or A_ROOMS_NAME.search(before):
        at = "" if name["at"] else "at " if ambushes.A_WAY.search(name["room"]) else "in "
        return within(words, f"{at}{'' if name['at'] or name['the'] or name['n'] else 'the '}{name['room'][0].lower()}{name['room'][1:]}")
    if A_ROOM.search(words):
        words = roomsense.spelled_out(f"{before}{SO_FAR}{words}").rpartition(SO_FAR)[2]
    if roomsense.place_in(words) or not (hit := IN_THERE.search(words)):
        return words
    rooms = [place.room for clause in re.split(r"[.,;:!?\n]+", roomsense.spelled_out(before)) if (place := roomsense.place_in(clause))]
    ways = [f"at the {way[0]}" for way in ambushes.A_WAY.finditer(before)]
    where = f"in {rooms[-1]}" if rooms else ways[-1] if ways else ""
    return f"{words[:hit.start()]}{where}{words[hit.end():]}" if where else words


def leads(clause):
    """Whether what stands before a comma only says where or when: "in the second chamber, four goblins ambush the party" """
    *when, rest = ambushes.comes(clause)
    said = ambushes.read(rest, True)
    return bool(clause.strip()) and (bool(when[0]) or bool(said.place)) and not (said.groups or said.lost)


def begins(before):
    """Where the words about an ambush begin in what stands before the word that says so: "a crypt where four skeletons and a ghoul ambush the party" """
    if where := [*WHERE.finditer(before), *A_SPOT_FOR.finditer(before)]:
        return where[-1].end()
    ends = [hit.end() for hit in OF_A_PLACE.finditer(before)]
    for hit in JOINT.finditer(before):  # not between two who come together, but "two guards at the gate and four goblins" don't
        if not SEVERAL.search(before[:hit.start()]) or any(where["at"] for where in ambushes.WHERE.finditer(before[:hit.start()])):
            ends.append(hit.end())
    return max(ends, default=0)


def goes_on(piece):
    """Whether what stands behind a comma is still about it: "two archers behind the rocks", "only at night" """
    said = ambushes.read(piece, True)
    if said.lost or said.gone or furniture.spans(piece.lower()) and not said.groups:
        return False
    if said.groups:
        return all((group.where or group.when or group.boss) and not any(role for *_, role in furniture.spans(group.who.lower())) for group in said.groups)
    return not said.place and bool(said.only or said.again is not None or said.every or said.most or said.until or said.level)


SMALL = re.compile(r"\b(?:crowns?|gems?|jewels?|rub(?:y|ies)|diamonds?|emeralds?|sapphires?|pearls?|rings?|amulets?|orbs?|skulls?|idols?|chalices?|goblets?|cups?|grails?|books?|tomes?|swords?|daggers?|scepters?|sceptres?|masks?|eggs?|crystals?|hearts?|treasures?|relics?)$", re.I)  # nobody finds such a thing on the floor
THEY = re.compile(rf"(?P<they>\b(?:they(?:\s+(?:all|both))?|all\s+of\s+them|both\s+of\s+them|it)\s+)(?={ambushes.ALIVE}\b)", re.I)
THINGS = re.compile(rf"(?:\b(?P<many>{ambushes.N}|an?|the)\s+)?(?P<what>\b(?:[\w'-]+\s+)?(?:statues?|idols?|sculptures?|suits?\s+of\s+armou?r)(?:\s+of\s+(?:(?:an?|the)\s+)?[\w'-]+)?|\b(?:stone|marble|bronze|granite)\s+(?!(?:floors?|walls?|stairs?|tables?|bench(?:es)?|altars?|pillars?|columns?|steps|blocks?|bridges?)\b)[\w'-]+)", re.I)


def on_a_sign(said):
    """Whether something wakes because somebody does something to a thing: then it is a fight, although nobody called it so"""
    return bool(said.groups) and any(group.when in ("used", "taken", "broken") for group in said.groups) and all(group.stood or MONSTER.search(group.who) for group in said.groups)


def touched(wish, words, start, said):
    """The things on which all of it depends, each one that was not named before: without them there is nothing to take"""
    for what, makes in [*((group.what, True) for group in said.groups), *((group.stood, False) for group in said.groups)]:
        name = what.split(" ", 1)[-1]
        noun = name.split(" of ")[0].split()[-1] if what else ""
        if noun and not re.search(rf"\b{re.escape(naming.singular(noun))}", wish[:start], re.I) and (at := words.lower().find(name.lower())) >= 0:
            thing, many = words[at:at + len(name)], 1 if makes else max(1, sum(group.many for group in said.groups if group.stood == what), 2 * (naming.singular(noun) != noun))
            asked = f"{many} {thing}" if many > 1 else yardstick.an(thing)
            small = makes and SMALL.search(thing)
            how, made = f'furnish(area="AREA", what="{asked}")', f'make_thing(what="{asked}{" on a pedestal" if small else ""}", area="AREA")'
            yield Demand(thing, "thing", many, start=start + at, how=f"{made}\n{how}" if small or not furniture.spans(thing.lower()) else f"{how}\n{made}")


def hears(wish, so_far=()):
    out, done = [], 0
    bare = SAID.sub(lambda said: "_" * len(said[0]), wish)
    for hit in sorted([*SPEAKS.finditer(bare), *WAKES.finditer(bare)], key=lambda one: one.start()):
        if hit.start() < done:
            continue
        first = max(done, *(wish.rfind(sign, 0, hit.start()) + 1 for sign in ".;:!?\n,"))
        if not asked_for(wish, first, hit):
            continue
        start = first + begins(wish[first:hit.start()])
        while start == first > done and wish[first - 1] == "," and leads(wish[(sooner := max(done, *(wish.rfind(sign, 0, first - 1) + 1 for sign in ".;:!?\n,"))):first - 1]):
            start = first = sooner
        start += len(wish[start:]) - len(wish[start:].lstrip())
        no = NO.search(wish[start:hit.start()])
        end = hit.end() if no else next((n for n in range(hit.end(), len(wish)) if wish[n] in ".;!?\n,"), len(wish))
        while not no and (comma := A_COMMA.match(wish, end)):
            more = next((n for n in range(comma.end(), len(wish)) if wish[n] in ".;!?\n,"), len(wish))
            if more == comma.end() or not goes_on(wish[comma.end():more]):
                break
            end = more
        words, before = wish[start:end].rstrip(), done
        done = end
        try:
            said = ambushes.read(full := in_full(words, wish[:start]))
        except ValueError:  # a level of 900: the tool says so
            continue
        if they := THEY.search(full) if hit.re is WAKES else None:  # "two suits of armor. They come to life when .."
            if its := [*THINGS.finditer(wish[:start])]:
                full = f"{full[:they.start()]}{its[-1]['many'] or 'the'} {its[-1]['what']} {full[they.end():]}"
                said = ambushes.read(full)
                if stone := re.match(r"(?:stone|marble|bronze|granite)\s", its[-1]["what"], re.I):  # "a stone dragon" was one that lives
                    many, whom = ambushes.number(its[-1]["many"] or "") or 1, its[-1]["what"][stone.end():]
                    out.append(Demand(its[-1][0], "thing", many, start=its[-1].start(), how=f'make_thing(what="{many} {stone[0].strip()} statues of {yardstick.an(naming.singular(whom))}", area="AREA")' if many > 1 else f'make_thing(what="a {stone[0].strip()} statue of {yardstick.an(whom)}", area="AREA")'))
        elif hit.re is WAKES and (stood := next((group.stood for group in said.groups if group.stood and not group.many), "")) and (
                its := next((one for one in reversed([*THINGS.finditer(wish[:start])]) if (ambushes.number(one["many"] or "") or 1) > 1 and one["what"].lower() == re.sub(r"^the\s+", "", stood, flags=re.I).lower()), None)):
            full = re.sub(rf"\b(?:the\s+)?{re.escape(its['what'])}", f"the {its['many']} {its['what']}", full, count=1, flags=re.I)  # "a gallery with two suits of armor": six stood there already, and all of them woke
            said = ambushes.read(full)
        if hit.re is WAKES:
            if not on_a_sign(said):
                done = before
                continue
            out += touched(wish, words, start, said)
        about = ""
        if (does := re.search(r"\s(?:who|that)\s+(?:[\w'-]+\s+){0,2}$", wish[start:hit.start()])) and len(said.groups) == 1 and said.groups[0].many < 2:
            about = wish[start:start + does.start()].strip()
            if not (wish[:start].rstrip().endswith(":") or ambushes.LOOKS.search(about)):  # "Old Grim: a bandit who ambushes travellers" and "a bandit in black leather who .." are somebody of their own: only what they do is heard
                about = ""
            start, words = (start + does.start() + 1, wish[start + does.start() + 1:end].rstrip()) if about else (start, words)
        out.append(Demand(words, "fight", 0 if no else max(1, sum(max(1, group.many) for group in said.groups)), about, start, how="" if no else "make_encounter(area=\"AREA\", what=\"{}\")".format((f"{re.sub(r'^an? ', 'the ', about)} {words.split(None, 1)[1]}" if about else full).replace('"', "'"))))
    return out


def comes(root, who):
    """Whether somebody of that name comes out of an encounter that was made by hand"""
    word = naming.singular(who.lower().split()[-1])
    return any(word in f"{one.get('Tag', '')} {yardstick.name_of(one)} {' '.join(str(row.get('ResRef', '')) for row in one.get('CreatureList') or ())}".lower() for one in waves.by_hand(root))


def checks(demand, files, areas):
    if demand.kind != "fight":
        return None
    roots = [demands.opened(files[f"{area}.git"]) for area in areas if f"{area}.git" in files]
    if not roots:
        return MISSING, "there is no area yet"
    those = [old for root in roots for old in waves.ours(root).values()]
    by_hand = sum(len(waves.by_hand(root)) for root in roots)
    if not demand.many:
        return (WRONG, f"{len(those) + by_hand} still there") if those or by_hand else (THERE, "")
    if not those and not by_hand:
        return MISSING, "nobody lies in wait there"
    asked = [group.who for group in ambushes.read(demand.words).groups if group.who]
    for old in those:
        come = [group.who for group in ambushes.all_of(old.said.split(waves.NEXT)).groups if group.who]
        if all(any(ambushes.alike(one, who) for one in come) for who in asked):
            return THERE, ""
    if by_hand and all(any(comes(root, who) for root in roots) for who in asked):
        return THERE, ""
    return MISSING, f"others lie in wait there, but no {' and '.join(asked)}"
