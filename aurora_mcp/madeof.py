"""What a piece of furniture is made of: a stone bench is no wooden one. The game has a throne of wood and one of stone, and its chests are all of wood. Only what is told by a look at the models stands here, and of what
isn't here nobody says that it is wrong. Engine."""
import re

import furniture

SAID = {
    "wood": r"wood(?:en)?|timber|oak(?:en)?|pine|birch|walnut|mahogany|ebony|elm|teak|beech|maple", "stone": r"stone|marble|granite|limestone|sandstone|slate|rock", "iron": r"iron|steel|metal", "gold": r"gold(?:en)?|gilded",
    "silver": r"silver", "bronze": r"bronze|brass|copper", "glass": r"glass|crystal", "ice": r"ice", "bone": r"bone|ivory", "obsidian": r"obsidian|onyx|jade|basalt",
}
OF = {  # seen on each of them. One that has two of these is good for both
    "wood": """x0_thronewood plc_chair plc_stool tm_pl_stool01 plc_bench x3_plc_bench001 x3_plc_bench003 plc_couch plc_table x3_plc_table001 x3_plc_table002 tm_pl_tablelong x2_plc_tablernd tm_pl_tablepoor tm_pl_tablefancy
        tm_pl_tablestand plc_cabinet plc_chstdrwrs plc_armoire plc_bookshelf x0_bookcase2 x0_bookcase03 plc_desk x0_librarydesk plc_bed x0_beddouble tm_pl_postbed plc_cot x2_plc_bunkbed x0_brokenchair1 x0_brokenchair2
        x0_brokenchair3 x0_brokenchair4 plc_keg plc_barrel x3_plc_barrel1 x3_plc_barrel2 x3_plc_barrel3 tm_pl_brlstack1 plc_box1 plc_box2 plc_box3 plc_box4 x2_easy_crate2 plc_chest1 plc_chest2 plc_chest4 x3_plc_chest001
        plc_weaponrack x3_plc_srack001 plc_archtarget plc_watertrough plc_sawhorse plc_lecturn x0_loom x0_wheelbarrow plc_footstool plc_wagonwheel x3_plc_cage001""",
    "stone": """plc_thronegood plc_throneevil nw_plc_dwarfchar nw_plc_dwarfbnch nw_plc_dwarftabl nw_plc_dwarfbed plc_altrgood plc_altrevil plc_altrneutral plc_pedestal plc_statue1 x3_plc_statuec x2_plc_statue_la x2_plc_statue_f
        x2_plc_statue_h nw_stat_garg x3_plc_gg001 tm_pl_statdwarfl plc_sarco1 plc_sarco2 x3_plc_sarcoph plc_urn plc_fountain plc_forge x0_bookcase2 tm_pl_fireplace1 tm_pl_fireplace2""",
    "iron": "plc_brazier x3_plc_brazier plc_humancage x3_plc_cage001 plc_anvil x0_cauldron plc_forge",
    "gold": "plc_thronegood plc_throneevil",
}
OF = {what: frozenset(codes.split()) for what, codes in OF.items()}
NO_SHAPE = frozenset(("couch", "sideboard", "drawers", "fireplace", "statue", "great statue", "stove", "forge", "sawhorse", "loom", "footstool", "birdcage", "standing light", "bar", "counter"))  # make_thing has none of these: then the game's own one stands there, and the answer tells of what it is
HOLDS = ("chest", "crate", "barrel", "barrels", "keg", "sacks", "cage", "trough", "urn")  # "a chest of iron" may be full of it
EVERY = "|".join(SAID.values())
BEFORE = re.compile(rf"(?<![\w'’-])(?P<what>{EVERY})(?:\s+(?!(?:and|or|with|of|in|on|at|by|from|for|to|near|beside)\b)[\w'’-]+){{0,2}}\s*$", re.I)
BEHIND = re.compile(rf"\s*,?\s*(?:(?:that|which)\s+(?:is|are)\s+)?(?P<made>(?:made|built|carved|cut|hewn|forged|cast)\s+(?:of|from|out\s+of)|of)\s+(?P<pure>(?:solid|pure)\s+)?(?:(?!(?:the|an?|his|her)\b)[\w'’-]+\s+)?(?P<what>{EVERY})(?![\w'’-])", re.I)


def material(word):
    """Which one of SAID a word means"""
    return next(what for what, said in SAID.items() if re.fullmatch(said, word, re.I))


def told(text, start, end, role, begin=0):
    """What the thing is made of that stands there in a text, or "": "a round stone table", "a table made of oak". begin: where the thing before it ends"""
    if hit := BEFORE.search(re.split(r"[,.;:!?\n]", text[begin:start])[-1]):
        return material(hit["what"])
    if (hit := BEHIND.match(text, end)) and (hit["made"].lower() != "of" or hit["pure"] or role not in HOLDS and material(hit["what"]) not in ("gold", "silver")):
        return material(hit["what"])
    return ""


def named(words):
    """{role: what it shall be made of} of the furniture in these words. What is asked for in two materials has none here"""
    text, out, before = str(words).lower().replace("_", " "), {}, 0
    for start, end, role in furniture.spans(text):
        what, before = told(text, start, end, role, before), end
        if what:  # a "throne room" says nothing of its throne
            out[role] = what if out.get(role, what) == what else ""
    return {role: what for role, what in out.items() if what}


def known(code):
    """All that a blueprint is made of, () if nobody looked at it"""
    return tuple(what for what, codes in OF.items() if code.partition("@")[0].lower() in codes)


def pieces(role, what, style=""):
    """The game's own ones of a role that are made of this, those of the style first: ("plc_thronegood",). () if all of them are made of something else, and None if nobody can tell"""
    those = furniture.ROLES.get(role, {}) if what else {}
    order = [those[name] for name in dict.fromkeys((style, *furniture.LIKE.get(style, ()), "*", *those)) if name in those]
    if fits := next((fits for codes in order if (fits := tuple(code for code in codes if what in known(code)))), ()):
        return fits
    return () if those and all(known(code) for codes in order for code in codes) else None


def lacks(role, what):
    """Whether the game has none that is made of this, and make_thing has a shape for it"""
    return bool(what) and role not in NO_SHAPE and pieces(role, what) == ()


def is_other(code, what):
    """What a blueprint is made of, if that is something else: "wood" of a chest that shall be of iron. "" if it is right, or if nobody can tell"""
    its = known(code)
    return its[0] if what and its and what not in its else ""


def left_over(words):
    """[(role, "an iron chest")] of what these words ask for, the game has only of something else, and make_thing can make"""
    text, out, before = " ".join(str(words).replace("_", " ").split()), [], 0
    those = furniture.spans(text.lower())
    for start, end, role in those:
        if lacks(role, what := told(text.lower(), start, end, role, before)):
            behind = BEHIND.match(text, end)
            begins = max([before, *(hit.end() for hit in re.finditer(r"[,.;:!?\n]\s*|\b(?:and|with|plus|has|holds)\s+", text[:start], re.I))])
            out.append((role, text if len(those) == 1 and not begins else text[begins:behind.end() if behind and material(behind["what"]) == what else end].strip()))
        before = end
    return out


def not_so(words, codes):
    """["LOOK: ..."] of what stands there now in another material, for neither the game nor make_thing has it as it was said. codes: what came"""
    return [f"LOOK: the {role} is of {its}, not of {what}: the game has none, and make_thing has no shape for it" for role, what in named(words).items() if role in NO_SHAPE and pieces(role, what) == ()
            if (its := next((is_other(code, what) for code in codes if furniture.serves(code, role) and is_other(code, what)), ""))]
