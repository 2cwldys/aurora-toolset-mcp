"""Spells, feats, classes and races of the user's own, from a sentence: what this library brings along. It uses the library sounds."""
import functools

from nwn import gff

import ancestry
import callings
import content
import creatures
import hakbox
import ownskills
import owntext
import rulebench
import rulebook
import rulelist
import rules
import shelf
import spellbook
import spelllist
import spellstage
import switcher
from copies import back_up
from module_check import load_gff
from shelf import Giver, Library, bench

here = Library(
    __file__, "1.0", "spells, feats, skills, classes and races of the user's own, from a sentence", needs=("sounds",),
    words=r"\b(?:(?:own|new|custom|make|add|invent) (?:an? |the |my |some )?(?:\w+ )?(?:rules|spells?|feats?|skills?|class(?:es)?|races?|subraces?)|a (?:spell|feat|skill|race|(?:prestige )?class) (?:of|that|which|like|for|called))\b",
    tries=[("a tower room with a wizard, and a new spell called Frost Ring that hurts everybody around the caster with cold", {
            "the wizard": lambda old, new: bool(new.who(".*(?:wizard|mage)")),
            "a hak with the spell": lambda old, new: bool(new.haks)})])


def planned(what, name, hak):
    path, haks, own = hakbox.hak_path(hak), tuple(bench.module_haks()), bench.own_files()
    if path.is_file() and hakbox.ours(path) and path.stem not in [h.lower() for h in haks]:
        haks = (path.stem, *haks)
    return rules.made(what, name, hak, functools.partial(bench.table_for, hak), own, haks, bench.module_tlk(), load_gff(own["module.ifo"])[0] if "module.ifo" in own else None)


def meant(line, haks=()):
    """Which kind of rule a line is, "" for none. "other": another library knows it, and surely"""
    return rules.kind_of(line, haks) or "other" * bool(rules.asked(line, haks))


def seen(what, name="", hak="my_things"):
    """For preview: the light of a spell, who has it, and the text that players read"""
    own, others = rules.parted(what, name, bench.module_haks())
    theirs = [one.sees(its, hak) for one, its in others]
    if theirs and not own:
        return *theirs[0][:2], [line for *_, told in theirs for line in told]
    one = planned(own or what, name, hak)
    on, title = bench.stage_for(one.files), ", ".join(made.title for made in one.made)
    pieces = [on.effect(model, moment) for made in one.made for moment, model in made.looks if on.pictures.find(f"{model}.mdl")]
    for made, person in zip(one.made, one.people):
        if person and (made.kind == "race" or not pieces):  # who has it looks like this
            pieces += [piece._replace(thing=piece.thing | {"name": made.title}) for piece in bench.seen_people(person, "", hak)[0]]
    also, first = [line for *_, told in theirs for line in told], one.made[0]
    about = {"number": bench.next_preview(), "magic": True, "facts": first.facts, "notes": [*(made.story for made in one.made), *also]}
    try:
        cast = spellstage.played(on, on.row("spells", first.row), first.scripts.values()) if len(one.made) == 1 and first.kind == "spell" else None
    except (ValueError, KeyError, IndexError):  # nobody can be dressed where tables of the game are missing: its light is seen all the same
        cast = None
    scene = on.acted(title, title, *cast, "; ".join(rules.lines_of(what)), **about, **spellstage.SEEN) if cast else on.together(title, title, pieces, "; ".join(rules.lines_of(what)), **about)
    return scene, title, [*(made.told.replace("Made ", "Shown: ", 1) for made in one.made), *also]


@here.tool(sees=seen, means=meant, looks=lambda given: rules.only_asks(given, bench.module_haks()))
def make_rule(what: str, name: str = "", hak: str = "my_things") -> str:
    """Own spells, feats, skills, classes, races, item properties. QUICKEST way to one, from the user's words, with its scripts: "Ice Burst: a ball of blue fire,
    wizard 3, 5d6 cold damage, reflex half", "a storm knight: a class like a fighter with lightning powers", "a race of frost dwarves, +2 constitution". Several: one in
    each line. preview shows it first.

    name: a spell made here, to change it: "8d6 and green". All others are said again as a whole, under the same name.
    Then people can have it: make_person("a frost dwarf storm knight, level 8, who knows Ice Burst")."""
    own, others = rules.parted(what, name, bench.module_haks())
    text = [ruled(own or what, name, hak)] if own or not others else []
    for one, its in others:
        try:
            text.append(one.made(its, hak))
        except ValueError as err:
            if not text or bench.trying() is not None:
                raise
            text.append(f"NOT DONE: {err}")  # the rest is made already
    return "\n".join(text)


def ruled(what, name, hak):
    """The spells, feats, skills, classes, races and properties of a call -> what to say"""
    trying = bench.trying()
    if trying is None and not (bench.open_now() and bench.open_now().module.exists()):
        raise ValueError("Scripts go into a module: open_module first. preview needs none.")
    one = planned(what, name, hak)
    if trying is not None:
        trying.update(one.files | ({f"{one.talk.name}.tlk": one.talk.data()} if one.talk.changed else {}))  # with their names, for "a wizard who knows Ice Burst" may come next
        return "\n".join(made.told for made in one.made)
    path = hakbox.hak_path(hak)
    if lost := owntext.speechless(hakbox.all_files(hak) | one.files, one.talk.texts):
        raise ValueError(f"{path.stem}.hak was made for a module with another .tlk: nobody finds the names in {owntext.where(lost)} here, and the toolset stops at such a row. "
                         f"Give another name in hak, such as {path.stem[:12]}_2. Nothing was made.")

    def meanwhile(module):
        if one.fields:
            back_up(module, bench.data / "backups")
            content.info_written(module, lambda info: info.update({field: gff.ResRef(script) for field, script in one.fields.items()}))
        one.talk.save(bench.data / "backups")
        if one.talk.new_to_module:
            back_up(module, bench.data / "backups")
            content.use_tlk(module, one.talk.name)
    text = [made.told for made in one.made]
    text.append(bench.brought_in(hak, one.files, meanwhile=meanwhile))
    text[:0] = bench.said_first([path.stem])
    failed = bench.scripts_made(one.scripts)
    if one.talk.new_to_module:
        text.append(f"The texts are in {one.talk.name}.tlk, which the module uses now" + (f"; it holds all of {one.talk.copy_of}.tlk, too" if one.talk.copy_of else "") + ". Players need it besides the hak: make_release packs both.")
    files, own = rulebook.Shelf(bench.module_haks()), bench.own_files()
    text += [f"CHECK {made.title}: {fault}" for made in one.made for fault in rules.checker(made.kind)(made.row, functools.cache(functools.partial(bench.table_for, hak)), files.get, own)]
    text += failed or ([f"All {len(one.scripts)} scripts are compiled and saved."] if one.scripts else [])
    return "\n".join(text)


# ---- somebody who belongs to an own race or knows a spell ----
def heard(line, haks):
    (line,), (spells,) = spellbook.known_by([line], haks)
    line, race = ancestry.meant_in(line, haks)
    return line, (race, tuple(spells)) if race is not None or spells else None


def give(fields, gift, files, haks, title):
    race, spells = gift or (None, ())
    if race is not None:
        ancestry.born(fields, race, haks)
        creatures.at_home(fields)
    note = rulebench.woken(fields, files, title)
    return [f"{title} {words}." for words in spellbook.taught(fields, spells, haks)] + [note] * bool(note)


switcher.SHOWS.extend([spelllist.KIND, *rulelist.KINDS])
shelf.GIVERS.append(Giver(callings.heard, callings.give, callings.told))  # before the next one, which wakes what own feats do all the time
shelf.GIVERS.append(Giver(heard, give, lambda gift: f"will know {', '.join(name for _, name in gift[1])}" if gift and gift[1] else "", means=ancestry.known_in))
shelf.GIVERS.append(Giver(ownskills.heard, ownskills.give, ownskills.told))
