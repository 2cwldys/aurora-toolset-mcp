"""Tails, wings and horns: what this library brings along. It has no tool of its own: make_person asks it. bodyforms.py holds the forms, one more is one more entry there; growths.py the words;
limbs.py builds them"""
import re

import faceshape
import growths
import heads
import kidwear
import races
import shelf
import skins
import wardrobe
from shelf import Giver, Library, Shape

here = Library(__file__, "1.0", "tails, wings, horns and crowns for people, in the colors of their skin and hair, with movements of their own",
               tries=[("a small cave with a red skinned sorceress who has a dragon's tail and wings", {
                       "the sorceress": lambda old, new: bool(new.who(".*sorceress")),
                       "a tail": lambda old, new: any(int(one["fields"].get("Tail_New", 0)) for one in new.who(".*sorceress")),
                       "wings": lambda old, new: any(int(one["fields"].get("Wings_New", 0)) for one in new.who(".*sorceress"))}),
                      ("a swamp with a camp, a new race of lizardfolk with green scales, a long tail, a snout and clawed feet, and a lizardfolk guard in chainmail with a sword and a shield", {
                       "the guard": lambda old, new: bool(new.who(".*(?:guard|lizard)")),
                       "the body of a lizard": lambda old, new: any(int(one["fields"].get("Phenotype", 0)) >= races.FIRST for one in new.who(".*(?:guard|lizard)")),
                       "chainmail": lambda old, new: any("chain" in worn for one in new.who(".*(?:guard|lizard)") for worn in one["worn"].values())})])
NO = r"\b(?:no|not|without(?: an?| any| the)?|remove (?:the|his|her|its)|the game'?s|original|standard)\s+(?:[\w-]+\s+){0,2}?(?:tails?|wings?|horns?)\b"
BARE = r"\b(?:no|not|without(?: an?| any| the| his| her)?|remove (?:the|his|her|its)|takes? off (?:the|his|her|its))\s+(?:[\w-]+\s+){0,2}?(?:crown|circlet|tiara|diadem|coronet)s?\b"

OURS = "|".join(growths.NOUNS.values())
SAME = re.compile(r"\b(?:two |a pair of )?horns (?:in|of) (?:the )?(?:same )?colou?r of (?:his|her|its|their|the) (skin|hair|tattoos?)\b")


def only_ours(text):
    """The text with # for each piece that is about something else: "with black hair, blue tattoos, ram horns". A tip belongs to the tail just before it"""
    out, after = [], False
    for piece in re.split(r"(\s*[,;.]\s*|\s+(?:and|with|but)\s+)", text):
        mine = bool(re.search(rf"(?<![\w-])(?:{OURS})(?![\w-])", piece)) or after and re.search(rf"(?:{growths.TIP})\s*$", piece)
        joint = re.fullmatch(r"\s*[,;.]\s*|\s+(?:and|with|but)\s+", piece)
        out.append(piece if mine or joint else "#" * len(piece))
        after = bool(mine and re.search(r"\btails?\b", piece)) or after and bool(joint)
    return "".join(out)


def heard(line, haks=()):
    """What the sentence says about tails, wings and horns, and who has a body of another kind -> (the line without it, {"tail": growths.Wish} or None)"""
    line, body = races.somebody(line, haks)
    line, found = grown(line)
    return line, (found or {}) | {"body": body} if body else found


def grown(line):
    start = len(named[0]) if (named := re.match(r"[^:\"“]{1,60}:\s", line)) else 0  # "Old Horn: a smith"
    text = line[start:].lower()
    if len(text) != len(line) - start:  # a letter that is two when it is small
        return line, None
    kept = re.sub(NO, lambda hit: "#" * len(hit[0]) if not re.search(r"game|original|standard", hit[0]) else hit[0], text)
    bare = re.search(BARE, kept)
    kept = only_ours(growths.pictures_hidden(re.sub(BARE, lambda hit: "#" * len(hit[0]), kept)))
    left, found = growths.taken_out(kept)
    if "horns" not in found and (hit := SAME.search(left)):
        found["horns"] = growths.Wish(color=growths.DYES[hit[1]])
        left = left[:hit.start()] + " " * len(hit[0]) + left[hit.end():]
    if "tail" in found and not found["tail"].games:
        left, found = growths.taken_out(left, found)  # "with a black tip" stands behind it
    if bare and "crown" not in found:
        found["crown"] = growths.Wish("none")
        left = left[:bare.start()] + " " * len(bare[0]) + left[bare.end():]
        kept = kept[:bare.start()] + "x" * len(bare[0]) + kept[bare.end():]
    more = heads.heard(line[start:], growths.SIZES, growths.wanted_color)
    if not found:
        return line, more or None  # a Folk reads the same words, and looks for a head of the game first
    out = [" " if new == " " and old != " " else said for said, old, new in zip(line[start:], re.sub(r"(\w)'s\b", r"\1  ", kept), left)]
    out = re.sub(r"(?<=\s)['’]s\b", "  ", "".join(out))
    out = re.sub(r"(?:,|\b(?:with|and|has|have|having|also|who wears|who is wearing|wears|wearing)\b(?:\s+(?:an?|the|his|her|its)\b)?)(?=[\s,]*(?:[,.;]|\b(?:with|and|in|who|at|next)\b|$))", lambda hit: " " * len(hit[0]), out, flags=re.I)
    if "horns" in found and not found["horns"].games:
        out = out.rstrip(" .,") + ", without horns"  # they grow on a head that has none. A piece of its own, or it would take away what stands before it
    return line[:start] + re.sub(r"  +", " ", out).strip(), found | more


def before(person, wishes, old, tools):
    """Makes what somebody shall have and isn't in the hak yet, also in other colors when their skin or hair changes"""
    wishes, values, files, body = dict(wishes or {}), person.values, {}, {}
    if kind := wishes.pop("body", None):
        body, files = races.given(kind, person, wishes, old, tools)
        person = person._replace(unused=[word for word in person.unused if not re.fullmatch(races.KINDS[kind.form].signs, word)])
        values = values | body
    if "horns" in person.unused:  # the game has no such head
        wishes.setdefault("horns", growths.Wish())
        person = person._replace(unused=[word for word in person.unused if word != "horns"])
    small = growths.is_child(values, old, person.wears)
    if not small and not kidwear.is_needed(values, old, person.wears) and not growths.concerns(wishes, values, old, person.wears):
        return person._replace(values=values), files, {}, []
    tools.also.update(files)
    one = growths.Shelf(tools.hak, tools.table, tools.find, tools.folder / "sway", tools.also)
    if small or kidwear.is_needed(values, old, person.wears):
        kidwear.ready(one)
    monster = tools.find(f"{person.base}.utc") if person.base and "Appearance" not in values else None  # "a skeleton with a long white beard" has no head of its own to choose
    more, told = growths.dressed(wishes, values, old, person.wears, one, person.unused, tools.opened(monster) if monster else None)
    if person.many > 1 and not old and small:
        growths.playmates(wishes, values, person.many, person.title, person.wears, one, person.unused)
    values = values | more
    if kind:
        person, told = person._replace(ready=False), [f"it has {races.KINDS[kind.form].title}", *told]
    if "said" in wishes:
        person = person._replace(unused=heads.left_of(person.unused, wishes, "Head" in more))
    return person._replace(values=one.numbered(values) if tools.trying else values, ready=False, named=False), files | one.files, {}, told


def shaped(meant, name, row, bench):
    """shelf.Shape.made: the body of a race, and tails for the colors that its players can choose"""
    before, own = {*bench.files}, re.compile(r"p[mf]h\d+|tl_|tw_")
    said = races.made(meant, name, row, bench)
    kind = races.KINDS[meant.kind] if meant else None
    if kind and kind.tail and not bench.find(f"{races.TAILS}.2da"):
        one = growths.Shelf("", bench.tables, bench.find, shelf.bench.data / "stage" / "sway", bench.files)
        usual = growths.dyes_of({"Skin": kind.colors["skin"]}, {})["skin"]
        rows = growths.tails_for_all(one, growths.Wish(kind.tail, much=kind.long), usual)
        bench.files.update(one.files | races.tails_kept(meant.kind, rows, bench.find))
        said.append(f"Its tail has one of {len(set(rows))} colors, the one that is nearest to the skin somebody chooses, for the game can't dye tails. Who is made with make_person gets the exact one")
    if new := [data for file, data in bench.files.items() if file not in before and own.match(file)]:
        said.append(races.size_of(new))
    return said


def told(wishes):
    return ""


def give(fields, wishes, files, haks, title):
    """shelf.Giver.give: a child that has something else on gets clothes from here"""
    was = kidwear.fitted(fields, files, tuple(shelf.bench.module_haks()))  # not haks: those are from before the first child brought its clothes along
    return [] if was is None else [f"{title} wears clothes for a child{f' instead of {was}' if was else ''}: what the game has for the body is made for grown people"]


def seen(fields, wishes, on):
    """shelf.Giver.seen: the same for a preview"""
    if kidwear.fitted(fields, {**on.own, **on.pictures.files}, on.haks) is not None:
        on.own.update(kidwear.needed(fields, on.haks))


wardrobe.CUTS.insert(0, kidwear.CUT)  # before those that would take "blue child's" for a color
shelf.SLIDERS.append(faceshape.SLIDERS)
shelf.HELPED.append(("image help", skins.fits, skins.then))
shelf.SHAPES.append(Shape(races.heard, shaped))
shelf.GIVERS.append(Giver(heard, give, told, growths.given_to, before, seen=seen, needs=lambda fields: kidwear.needed(fields, tuple(shelf.bench.module_haks()))))
