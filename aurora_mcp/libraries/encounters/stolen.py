"""What somebody takes from its pedestal, and what wakes the guardians: a crown, a sword, a skull. It was a thing that one could click, and stood there as before when the fight was won. Now the thief has it in the pack and the
pedestal is empty. au_ambush.nss does that, from two variables of the thing: AU_TAKEN, the blueprint of the item, and AU_BARE, whether only its upper half goes."""
import re

import creatures
import yardstick
from module_check import load_gff, packed
from nwn import gff

WORTH = 300  # gold. Its magic is for whoever builds the module: edit_blueprint
UPON = re.compile(r"^(?P<what>.+?) on (?:an?|the) (?P<its>.+)$", re.I)
LIKE = [(re.compile(rf"\b(?:{said})s?\b", re.I), code) for said, code in (  # what it is in the hand and in the pack: items of the game, without their magic
    (r"two-?handed sword|great ?sword", "nw_wswgs001"), (r"short ?sword", "nw_wswss001"), (r"scimitar", "nw_wswsc001"), (r"katana", "nw_wswka001"), (r"sword|blade", "nw_wswls001"), (r"dagger|knife|knive", "nw_wswdg001"),
    (r"shield", "nw_ashlw001"), (r"amulet|necklace|medallion|talisman|pendant", "nw_it_mneck022"), (r"ring", "nw_it_mring023"), (r"crown|circlet|tiara|diadem|coronet", "nw_armhe010"), (r"mask", "nw_armhe011"),
    (r"skull", "nw_it_msmlmisc14"), (r"scepter|sceptre|rod", "nw_wmgmrd004"), (r"chalice|goblet|cup|grail", "x0_it_mthnmisc14"), (r"ruby|rubies|rubie", "nw_it_gem006"), (r"emerald", "nw_it_gem012"), (r"diamond", "nw_it_gem005"),
    (r"sapphire", "nw_it_gem008"), (r"gem|jewel|gemstone", "nw_it_gem006"), (r"crystal", "nw_it_msmlmisc11"), (r"book|tome", "nw_it_book001"), (r"pearl|orb|egg|idol|heart|relic|treasure|statuette", "nw_it_msmlmisc05"))]


def what_of(thing):
    """-> (what somebody takes from it, whether something is left standing), or None: nobody puts an altar into a pack"""
    name = yardstick.name_of(thing)
    if hit := UPON.match(name):
        return (hit["what"], True) if like(hit["what"]) else None
    return (name, False) if like(name) and not re.search(r"\b(?:statue|stand|rack|shelf|case|chest|pile|heap)s?\b", name, re.I) else None


def like(name):
    return next((code for said, code in LIKE if said.search(name)), None)


def item(thing, yard):
    """-> (the name of its blueprint, its file, what it is called, whether something is left standing), or None"""
    its = what_of(thing)
    data = its and yard.get(f"{like(its[0])}.uti")
    if not data:
        return None
    fields, kind = load_gff(data)
    name, code = its[0][:1].upper() + its[0][1:], ("au_" + re.sub(r"\W+", "_", its[0].lower()))[:16].strip("_")
    fields["LocalizedName"], fields["Tag"], fields["TemplateResRef"] = creatures.text(name), gff.CExoString(code), gff.ResRef(code)
    fields["Description"] = fields["DescIdentified"] = creatures.text(f"{yardstick.an(name.lower()).capitalize()}. Somebody set guardians over it.")
    fields["PropertiesList"], fields["Identified"], fields["Plot"], fields["Cursed"], fields["AddCost"], fields["Cost"] = gff.List(), gff.Byte(1), gff.Byte(0), gff.Byte(0), gff.Dword(WORTH), gff.Dword(WORTH)
    return code, packed(fields, kind), name, its[1]
