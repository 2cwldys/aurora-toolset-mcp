"""Tails, wings and horns: what this library brings along. It has no tool of its own: make_person asks it. bodyforms.py holds the forms, one more is one more entry there; growths.py the words;
limbs.py builds them"""
import re

import growths
import heads
import shelf
from shelf import Giver, Library

here = Library(__file__, "1.0", "tails, wings, horns and crowns for people, in the colors of their skin and hair, with movements of their own",
               tries=[("a small cave with a red skinned sorceress who has a dragon's tail and wings", {
                       "the sorceress": lambda old, new: bool(new.who(".*sorceress")),
                       "a tail": lambda old, new: any(int(one["fields"].get("Tail_New", 0)) for one in new.who(".*sorceress")),
                       "wings": lambda old, new: any(int(one["fields"].get("Wings_New", 0)) for one in new.who(".*sorceress"))})])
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
    """What the sentence says about tails, wings and horns -> (the line without it, {"tail": growths.Wish} or None)"""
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
    wishes, values = dict(wishes or {}), person.values
    if "horns" in person.unused:  # the game has no such head
        wishes.setdefault("horns", growths.Wish())
        person = person._replace(unused=[word for word in person.unused if word != "horns"])
    if not growths.concerns(wishes, values, old, person.wears):
        return person, {}, {}, []
    one = growths.Shelf(tools.hak, tools.table, tools.find, tools.folder / "sway", tools.also)
    more, told = growths.dressed(wishes, values, old, person.wears, one, person.unused)
    values = values | more
    if "said" in wishes:
        person = person._replace(unused=heads.left_of(person.unused, wishes, "Head" in more))
    return person._replace(values=one.numbered(values) if tools.trying else values, ready=False, named=False), one.files, {}, told


def told(wishes):
    return ""


shelf.GIVERS.append(Giver(heard, lambda fields, gift, files, haks, title: [], told, growths.given_to, before))
