"""Sounds and music in a wish, and whether an area has them: for demands.HEARS and demands.CHECKS. A sound is there in the background of the area or as one that was placed. It reads the .git file of the
module or of a preview"""
import re

import demands
import furniture
import moods
from creatures import called
from demands import MISSING, THERE, WRONG, Demand

HEARD = re.compile(r"\b(?:(?:can |shall |should |to )?(?:hear|listen to)|(?:the )?(?:sounds?|noises?|cries|calls?|howling|murmur|crackling|roar) of)\s+(?P<what>[^.;:!?\n]+)", re.I)
MUSIC = re.compile(r"\b(?:(?:an?|the|some)\s+)?(?:(?!(?:and|with|to|of|in|the|a|an|plays?|makes?|hears?|for|some|is|or)\b)[\w-]+\s+){0,2}music\b(?! (?:stand|box|room|book))|\bno sounds?\b|\b(?:complete |total )?silence\b", re.I)
FAR = re.compile(r"\b(?:(?:an?|the|some)\s+)?(?:\w+\s+)?(?:drums?|bells?|horns?|gulls?|crickets?|owls?|crows?|wol(?:f|ves)|waves|screams?|whispers?|footsteps|chanting|laughter|birds)\s+(?:(?:sound|toll|ring|howl|hoot|cry|chirp|sing|beat|crash|echo|roll)(?:s|ing)?\b(?:\s+(?:far away|in the distance|from afar))?|far away|in the distance|from afar)", re.I)
HOWLS = re.compile(r"\b(?:the\s+)?wind\s+(?:howls|whistles|moans|roars)\b", re.I)  # its weather is in the area, but nobody hears that
SPELLS = re.compile(r"\b(?:magical|eerie|strange)\s+(?:[\w-]+\s+and\s+)?(?P<what>sounds|noises)\b", re.I)  # "soft magical light and sounds"
ONLY_PLACED = r"drum|bell|horn|gull|wolf|owl|drip|howl|crowd|scream|step|chime"  # no background of the game is only this, so it has to be placed: "a battle" plays no war drums
DRIPS = re.compile(r"\b(?:dripping(?: water)?|water drips|birdsong|bird ?song|(?:crackling|howling) \w+)\b", re.I)
ALSO = {"wave": "sea(?! ?gull)|surf|wtr|water|beach", "gull": "seagull", "bird": "chirp|robin", "wolf": "howl", "crowd": "city|market|talk|people", "drip": "drop", "drum": "drum", "sea": "wave|surf|ocean", "fire": "flame|crackl", "bell": "gong"}  # words of the names of sounds
NOT_NAMES = r"(?:far|away|in|the|distance|from|afar|and|now|then|a|an|some|of|by|at|near|always|softly|quietly|loud|soft|quiet|sound|noise|water|hear|sounds)"


def hears(wish, so_far=()):
    taken, out = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk")], []
    place = next((one.words for one in so_far if one.kind in ("area", "room")), "")

    def add(start, end, how):
        if all(end <= a or start >= b for a, b in taken):
            taken.append((start, end))
            out.append(Demand(wish[start:end], "mood", start=start, how=how))

    for hit in MUSIC.finditer(wish):
        add(*hit.span(), f'shape_terrain(area="AREA", steps=[{{"do": "mood", "what": "{hit[0]}{", " + place if place else ""}"}}])')
    for hit in HEARD.finditer(wish):
        for n, one in enumerate(re.finditer(r"(?:(?!\s*,|\s+and\b).)+", hit["what"])):
            words = re.sub(r"^\s*(?:and\s+)?", "", one[0])
            if words and len(words.split()) < 6 and not re.search(r"\b(?:who|that|what|which|him|her|them|you|me|story|tale)\b", words, re.I):
                end = hit.start("what") + one.end()
                add(hit.start() if n == 0 else end - len(words), end, f'make_sound(area="AREA", what="{words}, everywhere")')
    for hit in (*FAR.finditer(wish), *DRIPS.finditer(wish)):
        add(*hit.span(), f'make_sound(area="AREA", what="{hit[0]}, everywhere")')
    for hit in HOWLS.finditer(wish):
        verb = hit[0].split()[-1]
        out.append(Demand(verb, "mood", start=hit.end() - len(verb), how='make_sound(area="AREA", what="howling wind, everywhere")'))
    for hit in SPELLS.finditer(wish):
        out.append(Demand(hit["what"], "mood", start=hit.start("what"), how=f'make_sound(area="AREA", what="{"magical chimes" if hit[0].lower().startswith("magical") else "whispers"}, everywhere")'))
    return out


def rows(entries, words):
    """The rows of a table of background sounds or music that these words could mean"""
    return {moods.INDOORS.get(n, n) if inside else n for said, *numbers in entries if re.search(rf"\b(?:{said})\b", words) for n in numbers if n for inside in (False, True)}


def placed(git):
    """The placed sounds in words: their names, tags and files"""
    return [" ".join((called(one), str(one.get("Tag", "")), *(str(part.get("Sound", "")) for part in one.get("Sounds", ())))).lower().replace("_", " ") for one in git.get("SoundList", ())]


def checks(demand, files, areas):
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
        return (MISSING, "no music plays there") if not playing else (THERE, "") if not wanted or wanted & playing else (WRONG, "other music plays there")
    words = [furniture.one_of(word) for word in re.findall(r"[a-z]{3,}", low) if not re.fullmatch(NOT_NAMES, word)]
    if not words:
        return None
    if re.fullmatch(r"howls|whistles|moans|roars", low):
        words = ["wind", "gust"]
    if re.fullmatch(r"sounds|noises", low):
        words = ["magic", "chime", "whisper"]
    said = "|".join([re.escape(word) for word in words[-2:]] + [ALSO[word] for word in words if word in ALSO])
    background = rows(moods.SOUNDS, low) & {one[name] for one in has for name in ("AmbientSndDay", "AmbientSndNight")} if not re.search(ONLY_PLACED, low) else set()
    return (THERE, "") if background or any(re.search(said, one) for git in gits for one in placed(git)) else (MISSING, "nobody hears it there")
