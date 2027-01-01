"""Sounds and music in a wish, and whether an area has them: for demands.HEARS and demands.CHECKS. A sound is there in the background of the area or as one that was placed. It reads the .git file of the
module or of a preview"""
import re

import demands
import furniture
import moods
import shelf
from creatures import called
from demands import MISSING, THERE, WRONG, Demand

HEARD = re.compile(r"\b(?:(?:can |shall |should |to )?(?:(?<=\bone )hears|(?<=\bplayer )hears|hear|listen to)|(?:the )?(?:sounds?|noises?|cries|calls?|howling|murmur|crackling|roar) of)\s+(?!(?:the|an?|your|his|her|their)\s+" + demands.LET_IN + r"\b)(?P<what>[^.;:!?\n]+)", re.I)
MUSIC = re.compile(r"\b(?:(?:an?|the|some)\s+)?(?:(?!(?:and|with|to|of|in|the|a|an|plays?|makes?|hears?|for|some|is|or)\b)[\w-]+\s+){0,2}music\b(?! (?:stand|box|room|book))|\bno sounds?\b|\b(?:complete |total )?silence\b", re.I)
FAR = re.compile(r"\b(?:(?:an?|the|some)\s+)?(?:(?!and\b|or\b)\w+\s+)?(?:drums?|bells?|horns?|gulls?|crickets?|owls?|crows?|wol(?:f|ves)|waves|screams?|whispers?|footsteps|chanting|laughter|birds)\s+(?:(?:sound|toll|ring|howl|hoot|cry|chirp|sing|beat|crash|echo|roll)(?:s|ing)?\b(?:\s+(?:far away|in the distance|from afar))?|far away|in the distance|from afar)", re.I)
HOWLS = re.compile(r"\b(?:the\s+)?wind\s+(?:howls|whistles|moans|roars)\b", re.I)  # its weather is in the area, but nobody hears that
SPELLS = re.compile(r"\b(?:magical|eerie|strange)\s+(?:[\w-]+\s+and\s+)?(?P<what>sounds|noises)\b", re.I)  # "soft magical light and sounds"
NOISY = r"(?:crows?|ravens?|owls?|frogs?|toads?|insects?|crickets?|cicadas?|bees|flies|mosquitoe?s|birds?|gulls?|wol(?:f|ves)|dogs?|rats?|bats?|bells?|drums?|horns?|thunder|wind|rain|waves|surf|waterfalls?|rivers?|streams?|brooks?|leaves|floorboards|machines|chains|(?:a |the )?crowds?|gongs?)(?![a-z])"
VOICE = r"(?:croak|buzz|hum|caw|hoot|toll|chirp|howl|screech|squeak|ring|roar|bark|rattle|crash|murmur|cheer|chime|rumble|rustle|sing|creak|crackle|gurgle|splash|hiss|groan|clank)"
SOUNDING = re.compile(rf"\b(?:(?:the|an?|some|many)\s+)?(?:(?!(?:and|or|night|nights|nightfall|day|dawn|dusk|evening|midnight|times|outside|there)\b)[a-z]+\s+)?{NOISY}\s+(?:that\s+)?{VOICE}(?:e?s|ing)?\b(?!\s+(?:at|to|for)\b)", re.I)  # "frogs croak", "a bell that tolls". A dog that barks at strangers is a dog
SWARM = re.compile(rf"\b(?P<all>(?:(?:an?|the)\s+)?(?:swarms?|clouds?)\s+of\s+)?(?P<what>(?:bees|wasps|flies|mosquitoe?s|gnats|insects|crickets|cicadas)\s+(?:{VOICE}|swarm|circle|fly|flutter)(?:e?s|ing)?)\b(?P<where>\s+(?:around|round|over|above|near|beside)\b(?:\s+(?P<it>it|(?:the|his|her|their)\s+(?:[\w'’-]+\s+)??[\w'’-]+)(?=\s*(?:$|[.,;:!?\n]|(?:and|while|who|that)\b)))?)?", re.I)  # "a swarm of bees hums around the hive": no creature of the game is one of them, and one hears them where they are
UNSEEN = re.compile(r"\b(?:something|somebody|someone|a\s+(?:voice|child|woman|man|beast|monster))\s+(?:unseen\s+|invisible\s+|out\s+there\s+)?(?P<does>growl|howl|moan|groan|scream|whisper|scratch|knock|laugh|weep|sob|cr|snarl|hiss|roar|snor|rattl|drip|creak|rumbl|bang|scrap)(?:e?s|ies|ing)?\b"
                    r"(?P<dark>\s+in\s+the\s+dark(?:ness)?(?=\s+\w))?(?P<where>\s+(?:behind|from|under|below|beneath|beyond|near)\s+(?:the|an?)\s+(?:(?!(?:and|while|who|that)\b)[\w'’-]+\s+){0,3}?[\w'’-]+(?=\s*(?:[,.;:!?\n]|$|(?:and|while|when|at|in|every|now|again)\b)))?", re.I)  # "something growls behind a boulder": nobody sees who it is
UNSEEN_IS = {"cr": "weeping", "sob": "weeping", "weep": "weeping", "snor": "snoring", "rattl": "rattling", "rumbl": "rumbling", "scrap": "scratching"}
AROUND_IT = re.compile(r"\s+(?:around|round|over|above|near|beside)\b.*$", re.I)
OWNED = re.compile(r"(?:their|his|her|our|its|my)\s+", re.I)
ONE_OF = rf"\b(?:(?:the|an?|some|many)\s+)?(?:(?!and\b|or\b)[a-z]+\s+)?{NOISY}(?:\s+(?:that\s+)?{VOICE}(?:e?s|ing)?)?"
ONLY = re.compile(rf"(?:^|(?<=[.;!?\n]))\s*(?P<list>{ONE_OF}(?:\s*,\s*(?:and\s+)?{ONE_OF})*(?:\s*,?\s+and\s+{ONE_OF})?)(?:\s+(?:far away|in the distance))?(?=\s*(?:[.;!?\n]|$))", re.I)  # "Crows, an owl, and a bell that tolls.": nobody does anything there, one only hears them
UTTERED = re.compile(r"\b(?:(?:an?|the|some)\s+)?(?:(?!(?:and|or|of|with|who|that|which|they|to)\b)[a-z]+\s+)?(?:laughter|applause|groans?|moans?|sobbing|weeping|cheering)\b(?=\s*(?:[.,;!?\n]|$|\s(?:in|now|from|and|every|far|out)\b))", re.I)
CROWD = re.compile(r"\b(?:people|(?:the|a)\s+crowds?|everybody|everyone|guests|villagers|spectators|the audience|children|onlookers|folk)\s+(?P<does>(?:laugh|clap|cheer|applaud|giggle)s?(?:(?:\s*,\s*|\s+and\s+|\s*,\s*and\s+)(?:laugh|clap|cheer|applaud|giggle)s?)*)(?=\s*(?:[.,;!?\n]|$)|\s+(?:and|when|while|at|as)\b)", re.I)  # they do it, and one hears them, too
NOISE = (r"(?:(?:bubbl|hammer|sing|whisper|rumbl|hiss|creak|drip|squeak|crackl|howl|chant|humm|buzz|rattl|clank|clatter|scream|moan|groan|chirp|splash|gurgl|roar|scratch|snor|sobb|weep|giggl|laugh|cough|knock|rustl|growl|snarl|bark|screech|murmur|thunder)ing"
         r"|footsteps|waves|whispers|screams|splashes)")
LISTED = re.compile(rf"(?:(?<=[.;:!?\n,])|^|\band\b)\s*(?:(?:an?|the|some)\s+)?(?:(?:far|distant|low|deep|loud|soft|faint|constant|steady)\s+)?(?P<what>{NOISE}|{VOICE}ing\s+{NOISY})(?=\s*(?:[.,;!?\n]|$)|\s+(?:and|out of|from|everywhere|in the (?:distance|dark(?:ness)?|walls?)|far away)\b)", re.I)  # "Bubbling, hammering and singing.": nobody is said to do it
UNEARTHLY = re.compile(r"\b(?:magic\w*|enchant\w*|haunted|ghosts?|spirits?|fey|fair(?:y|ies)|elven temple|crystals?)\b", re.I)  # there it is no choir of men that sings
PLAYED = {"singing": 'singing, everywhere", name="Singing", sounds=["al_mg_chntmagic1"]', "clattering": 'clanking, everywhere"', "sobbing": 'moaning, everywhere"', "weeping": 'moaning, everywhere"', "scratching": 'a scrape, everywhere"', "gurgling": 'bubbling, everywhere"'}  # the nearest thing that the game has
ONLY_PLACED = r"bubbl|bird|applau|drum|bell|horn|gull|wolf|owl|drip|drop|howl|crowd|scream|step|chime"  # no background of the game is only this, so it has to be placed: "a battle" plays no war drums
DRIPS = re.compile(r"\b(?:dripping(?: water)?|water drips|birdsong|bird ?song|(?:crackling|howling) \w+)\b", re.I)
ALSO = {"singing": "chant|song", "clattering": "clank", "sobbing": "moan", "weeping": "moan", "scratching": "scrape", "gurgling": "bubbl", "hammering": "hammer", "bubbling": "bubbl", "squeaking": "squeak", "rumbling": "rumbl", "dripping": "drip|drop", "whispering": "whisper", "wave": "sea(?! ?gull)|surf|wtr|water|beach", "gull": "seagull", "bird": "chirp|robin", "wolf": "howl", "drip": "drop", "drum": "drum", "sea": "wave|surf|ocean", "fire": "flame|crackl", "bell": "gong", "laughter": "laugh|giggle|haha|yay|crowd", "applause": "clap|yay|cheer", "clap": "yay|cheer", "applaud": "clap|yay|cheer", "laugh": "laugh", "cheering": "yay|cheer|crowd", "insect": "bug|cricket|cicad", "groan": "grn|moan|pain", "moan": "groan|pain", "crowd": "city|market|talk|people|yay"}  # words of the names of sounds
NOT_NAMES = r"(?:far|away|in|the|distance|from|afar|and|now|then|a|an|some|of|by|at|near|always|softly|quietly|loud|soft|quiet|sound|noise|water|hear|sounds)"


def by_name(words, wish):
    """The words by which a sound is found: laughter is that of a crowd, and what squeaks is the rats of whom the wish speaks"""
    words = re.sub(r"\blaughter\b", "laughing crowd", re.sub(r"\bapplause\b", "clapping crowd", words, flags=re.I), flags=re.I)
    words = re.sub(r"\bbirds?\s+(?:that\s+)?(?:sings?|singing|twitter\w*)\b|\bbird ?song\b", "songbirds chirp", words, flags=re.I)
    beast = re.search(r"\b(?:rats?|mice|mouse)\b", wish, re.I)
    return "squeaking rats" if beast and re.fullmatch(r"(?:the\s+)?squeak(?:s|ing)?", words.strip(), re.I) else words


def hears(wish, so_far=()):
    mine = lambda one: one.kind == "mood" and (one.how.startswith("make_sound(") or MUSIC.fullmatch(one.words))  # what was heard here in the round before is nobody else's
    taken, out = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk", "mood") and not mine(one)], []
    place = next((one.words for one in so_far if one.kind in ("area", "room")), "")

    folk = [(one.start, one.end) for one in so_far if one.kind == "person"]  # "wolves howl" are heard, and nobody saw one

    def add(start, end, how):
        if all(end <= a or start >= b or (a, b) in folk and b < end for a, b in taken):
            taken.append((start, end))
            out.append(Demand(wish[start:end], "mood", start=start, how=how))

    for hit in MUSIC.finditer(wish):
        begin = max((stop.end() for stop in re.finditer(r"[.;!?\n]", wish[:hit.start()])), default=0)
        if hit[0].lower().endswith("silence") and re.search(r"\bin\s+$", wish[:hit.start()], re.I) and any(begin <= a < hit.start() for a, _ in folk):  # "a crowd watches in silence": they say nothing, and the place may be heard
            continue
        add(*hit.span(), f'shape_terrain(area="AREA", steps=[{{"do": "mood", "what": "{hit[0]}{", " + place if place else ""}"}}])\nshape_terrain(area="AREA", steps=[{{"do": "mood", "what": "castle music"}}])')
    for hit in HEARD.finditer(re.sub(r"\b(?:every )?now and then\b|\b(?:again and again|from time to time)\b", lambda one: " " * len(one[0]), wish)):
        for n, one in enumerate(re.finditer(r"(?:(?!\s*,|\s+and\b).)+", hit["what"])):
            words = re.sub(r"^\s*(?:and\s+)?", "", one[0])
            if hit[0].lower().startswith("listen") and (any(hit.start("what") <= at < hit.end("what") for at, _ in folk) or shelf.folk().is_somebody(words, [], [], {}, ())):  # "three men listen to a preacher": he speaks, and it is no sound of the place
                continue
            if words and len(words.split()) < 6 and not re.search(r"\b(?:who|that|what|which|him|her|them|you|me|story|tale)\b", words, re.I):
                end = hit.start("what") + one.end()
                add(hit.start() if n == 0 else end - len(words), end, f'make_sound(area="AREA", what="{by_name(words, wish)}, everywhere")')
    for hit in (*FAR.finditer(wish), *DRIPS.finditer(wish)):
        add(*hit.span(), f'make_sound(area="AREA", what="{hit[0]}, everywhere")')
    for hit in ONLY.finditer(wish):
        if any(one.start < hit.end() and hit.start("list") < one.start + len(one.words) for one in out):
            continue
        if len(re.findall(rf"\b{NOISY}\b", hit["list"], re.I)) > 1 or SOUNDING.search(hit["list"]) and not CROWD.search(hit["list"]):
            for one in re.finditer(ONE_OF, hit["list"], re.I):
                if re.fullmatch(r"rain|thunder|wind", one[0], re.I) or OWNED.match(one[0]):
                    continue  # that is weather, and has its call from there. "Their dog barks" comes below
                out.append(Demand(one[0], "mood", start=hit.start("list") + one.start(), how=f'make_sound(area="AREA", what="{one[0]}, everywhere")'))
                taken.append((hit.start("list") + one.start(), hit.start("list") + one.end()))
    for hit in SWARM.finditer(wish):
        if hit["all"] or hit["where"]:
            noun = lambda words: re.split(r"\s+(?:with|of|in|on|at|from|full)\b", words)[0].split()[-1].lower()
            named = [one for one in so_far if one.kind in ("thing", "person") and not one.about and one.start >= 0]
            near = hit["it"] if hit["it"] and hit["it"].lower() != "it" else next((one.words for one in reversed(sorted(named, key=lambda one: one.start)) if one.start < hit.start()), "") if hit["it"] else next((one.words for one in named if hit["where"] and 0 <= one.start - hit.end() <= 1), "")
            add(*hit.span(), f'make_sound(area="AREA", what="{hit["what"]}{f" around the {noun(near)}" if near else ", everywhere"}")')
    for hit in UNSEEN.finditer(wish):
        does = hit["does"].lower()
        if hit[0].lower().startswith("a ") and not (hit["where"] and re.search(r"\b(?:behind|from|beyond|below|beneath)\b", hit["where"], re.I)) and "voice" not in hit[0].lower():
            continue  # "a child laughs" is there and can be seen
        noise = UNSEEN_IS.get(does, f"{does}ing")
        who = next((f"{one} " for one in ("child", "woman", "man") if re.match(rf"a\s+{one}\b", hit[0], re.I)), "")
        near = re.sub(r"^\s*(?:behind|from|under|below|beneath|beyond|near)\s+(?:the|an?)\s+", " near the ", hit["where"] or "", flags=re.I)
        near = re.sub(r"^ near the ((?:[\w'’-]+ )?(?:cellar|basement|attic|kitchen|pantry|crypt|library|ballroom|bedroom|study|nursery|chapel|storeroom|dungeon|vault))(?: door)?$", r" in the \1", near, flags=re.I)  # behind a cellar door lies the cellar, see rooms/sites.py
        noise, who = (played, "") if (played := PLAYED.get(noise, "").partition(",")[0]) else (noise, who)
        for start, end in [hit.span()] if not hit["dark"] else [(hit.start(), hit.start("dark")), *([hit.span("where")] if near else [])]:  # the dark is that of the place
            add(start + len(wish[start:end]) - len(wish[start:end].lstrip()), end, f'make_sound(area="AREA", what="{who}{noise}{near or ", everywhere"}, now and then")')
    for hit in SOUNDING.finditer(wish):
        if CROWD.search(hit[0]):
            continue  # "the crowd cheers": they stand there, and what one hears of them comes below
        if whose := OWNED.match(hit[0]):  # "their dog barks": a dog that belongs to somebody is there, too, and only its bark is heard
            verb = hit.end() - len(hit[0].split()[-1])
            add(verb, hit.end(), f'make_sound(area="AREA", what="{hit[0][whose.end():]}, everywhere")')
            continue
        if all(hit.end() <= a or hit.start() >= b for a, b in taken) or not any(one.start <= hit.start() < one.start + len(one.words) for one in out) and any(one.kind == "person" and one.start == hit.start() and one.end < hit.end() for one in so_far):
            taken.append(hit.span())
            out.append(Demand(hit[0], "mood", start=hit.start(), how=f'make_sound(area="AREA", what="{hit[0]}, everywhere")'))
    for hit in UTTERED.finditer(wish):
        add(*hit.span(), f'make_sound(area="AREA", what="{re.sub(r"laughter", "a laughing crowd", re.sub(r"applause", "a clapping crowd", re.sub(r"cheering", "a cheering crowd", hit[0], flags=re.I), flags=re.I), flags=re.I)}, everywhere")')
    for hit in CROWD.finditer(wish):
        for one in re.finditer(r"[a-z]+", re.sub(r"\band\b", "   ", hit["does"], flags=re.I), re.I):
            crowd = "a laughing crowd" if re.match("laugh|giggle", one[0], re.I) else "a clapping crowd" if re.match("clap|applaud", one[0], re.I) else "a cheering crowd"
            out.append(Demand(one[0], "mood", start=hit.start("does") + one.start(), how=f'make_sound(area="AREA", what="{crowd}, everywhere")'))
    for hit in LISTED.finditer(wish):
        begin = max((stop.end() for stop in re.finditer(r"[.;!?\n]", wish[:hit.start("what")])), default=0)
        if not any(begin <= a < hit.start("what") for a, _ in folk):  # "two smiths, hammering and singing"
            said = hit["what"].lower()
            its = 'singing, everywhere", name="Singing", sounds=["as_pl_chantingm1", "as_pl_chantingm2"]' if said == "singing" and not UNEARTHLY.search(wish) else PLAYED.get(said, by_name(said, wish) + ', everywhere"')
            add(*hit.span("what"), f'make_sound(area="AREA", what="{its})')
    for hit in HOWLS.finditer(wish):
        verb = hit[0].split()[-1]
        out.append(Demand(verb, "mood", start=hit.end() - len(verb), how='make_sound(area="AREA", what="howling wind, everywhere")'))
    for hit in SPELLS.finditer(wish):
        out.append(Demand(hit["what"], "mood", start=hit.start("what"), how=f'make_sound(area="AREA", what="{"magical chimes" if hit[0].lower().startswith("magical") else "whispers"}, everywhere")'))
    return [one._replace(how=re.sub(r"[ ]{2,}(?=,)", "", one.how)) for one in out]


def rows(entries, words):
    """The rows of a table of background sounds or music that these words could mean"""
    return {moods.INDOORS.get(n, n) if inside else n for said, *numbers in entries if re.search(rf"\b(?:{said})\b", words) for n in numbers if n for inside in (False, True)}


def placed(git):
    """The placed sounds in words: their names, tags and files"""
    return [" ".join((called(one), str(one.get("Tag", "")), *(str(part.get("Sound", "")) for part in one.get("Sounds", ())))).lower().replace("_", " ") for one in git.get("SoundList", ())]


def checks(demand, files, areas):
    if demand.kind == "mood" and "), then make_sound(" in demand.how and re.search(r"\bwinds?$", demand.words, re.I):  # that the grass moves, others see
        gits = [demands.opened(files[f"{area}.git"]) for area in areas if files.get(f"{area}.git")]
        return None if any(re.search("wind|gust", one) for git in gits for one in placed(git)) else (MISSING, "it blows there, and nobody hears it", True, demand.how.partition(", then ")[2])
    if demand.kind != "mood" or not (MUSIC.fullmatch(demand.words) or HEARD.match(demand.words) or FAR.fullmatch(demand.words) or DRIPS.fullmatch(demand.words) or demand.how.startswith("make_sound")):
        return None
    gits = [demands.opened(files[f"{area}.git"]) for area in areas if files.get(f"{area}.git")]
    if not gits:
        return MISSING, "there is no area yet"
    low = demand.words.lower()
    has = [{name: int((git.get("AreaProperties") or {}).get(name) or 0) for name in moods.AUDIO} for git in gits]
    if re.search(r"^no (?:music|sounds?)$|silence$", low):
        names = [name for name in ("MusicDay", "MusicNight", "AmbientSndDay", "AmbientSndNight") if not name.startswith("AmbientSnd" if "music" in low else "MusicDay" if "sound" in low else "-")]
        return (THERE, "") if any(not any(one[name] for name in names) for one in has) else (WRONG, "one hears something there")
    if MUSIC.fullmatch(demand.words):
        wanted, playing = rows(moods.MUSIC, low), {one[name] for one in has for name in ("MusicDay", "MusicNight") if one[name]}
        if not playing:
            return MISSING, "no music plays there"
        # a row behind the game's is a tune from a hak. Nothing here says what it sounds like, and nobody has one who didn't wish for it
        return (THERE, "") if not wanted or wanted & playing or max(playing) >= len(moods.table("ambientmusic")) else (WRONG, "other music plays there")
    words = [furniture.one_of(word) for word in re.findall(r"[a-z]{3,}", re.sub(r"^.*\b(?:swarm|cloud)s?\s+of\s+", "", AROUND_IT.sub("", low)) if SWARM.fullmatch(low) else low) if not re.fullmatch(NOT_NAMES, word)]
    if UNSEEN.fullmatch(demand.words.strip()) and (noise := re.search(r'what="([^",]+?)(?:\s(?:near|in|from)\s[^",]*)?[",]', demand.how)):
        words = re.findall(r"[a-z]{3,}", noise[1].lower())  # "something scratches behind the cellar door": it is the scratching that one hears, and no door
    if not words:
        return None
    if re.fullmatch(r"howls|whistles|moans|roars", low) and "wind" in demand.how:  # and not the ghost's
        words = ["wind", "gust"]
    if re.fullmatch(r"sounds|noises", low):
        words = ["magic", "chime", "whisper"]
    said = "|".join([re.escape(word) for word in words[-2:]] + [ALSO[word] for word in words if word in ALSO])
    background = rows(moods.SOUNDS, low) & {one[name] for one in has for name in ("AmbientSndDay", "AmbientSndNight")} if not re.search(ONLY_PLACED, low) else set()
    return (THERE, "") if background or any(re.search(said, one) for git in gits for one in placed(git)) else (MISSING, "nobody hears it there")
