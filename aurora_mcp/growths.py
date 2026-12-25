"""LIBRARY clothes. Tails, wings and horns from words: "a long forked tail with a black tip", "feathered black wings", "ram horns". Understands which of bodyforms.py is meant, makes what the
user's hak doesn't have yet, and tells a person which one to take. Uses the engine files limbs, modelbox, modeltext and hakbox."""
import hashlib
import re
from pathlib import Path
from typing import NamedTuple

import bodyforms
import colors
import hakbox
import limbs
import modelbox
import modeltext

OWN = {"bone": (204, 192, 160), "ivory": (222, 212, 184), "horn": (150, 120, 84), "ebony": (30, 28, 30), "silver": (176, 182, 192), "gold": (206, 160, 54), "golden": (206, 160, 54), "brass": (186, 146, 66),
       "copper": (176, 98, 58), "bronze": (150, 104, 58), "obsidian": (26, 24, 32), "steel": (130, 136, 146), "white": (228, 226, 220), "black": (36, 34, 38)}
SIZES = {r"very long|huge|enormous|gigantic": 1.18, r"long|large|big|great": 1.1, r"small|little|tiny": 0.8, r"short": 0.72}
NOUNS = {"tail": r"tails?|tailed", "wings": r"wings?|winged", "horns": r"horns?|horned"}
FORMS = {"tail": bodyforms.TAILS, "wings": bodyforms.WINGS, "horns": bodyforms.HORNS}
PLAIN = {"tail": "spade", "wings": "", "horns": "swept"}
DYES = {"skin": "skin", "hair": "hair", "tattoo": "tattoo1", "tattoos": "tattoo1"}
FILLS = r"(?:an?|the|one|two|pair|pairs|of|with|and|or|his|her|its|their|very|own|colou?r(?:ed|s)?|new|nice|own-made|matching|same|like|in|on|has|have|having|give|him|it|them|made)"
SHADE = "|".join(sorted({*colors.NAMED, *colors.ISH, *OWN, "dark", "light", "deep", "pale", "bright", "vivid", "grey"}, key=len, reverse=True))
TIP = r"tip(?:s|ped)?|spades?|points?|spikes?|spiked|thorns?|ridges?|plates?|prongs?|end"
GAMES = r"(?:the )?(?:game'?s?|original|standard|vanilla|default|usual|stock)(?: own)?"
ENDS = {"skin": "", "hair": "h", "tattoo1": "t", "tattoo2": "u"}


class Wish(NamedTuple):
    form: str = ""  # a key of bodyforms, "" is the usual one
    color: str = ""  # of all of it: words, or a dye
    tip: str = ""  # of what sits on it
    much: float = 1.0
    games: bool = False  # the one of the game is wanted


# ---- understanding -------------------------------------------------------------------------------------------------------
def form_of(what, word):
    return next((name for name, form in FORMS[what].items() if re.fullmatch(form.words, word)), "")


def taken_out(text, before=None):
    """-> (the text without what it says about tails, wings and horns, {"tail": Wish}). before: what was understood until here, for "with a black tip" stands behind its tail. Places in the text
    stay the same: what was used becomes spaces"""
    out = dict(before or {})
    text = re.sub(r"(\w)'s\b", r"\1  ", text)
    if "tail" in out and (hit := re.search(rf"(?<![\w-])((?:(?:{SHADE}|tattoo|hair|skin|colou?r(?:ed)?)[ -]+)+)(?:{TIP})(?![\w-])", text)) and not re.search(r"\btails?\b", text):
        out["tail"] = out["tail"]._replace(tip=wanted_color(hit[1]))
        text = text[:hit.start()] + " " * len(hit[0]) + text[hit.end():]
    for what, noun in NOUNS.items():
        text = found_in(text, what, noun, out)
    if out and (hit := re.search(r"(?<![\w-])(?:in |of )?(?:the |same )*colou?r of (?:his|her|its|their|the) (skin|hair|tattoos?)(?![\w-])", text)):
        what = list(out)[-1]
        out[what] = out[what]._replace(color=DYES[hit[1]])
        text = text[:hit.start()] + " " * len(hit[0]) + text[hit.end():]
    return text, out


def found_in(text, what, noun, out):
    """The same for one kind of thing"""
    hit = re.search(rf"(?<![\w-])(?:{noun})(?![\w-])", text)
    if not hit or what == "tail" and re.search(r"\b(?:pony|pig|pin)[- ]?$", text[:hit.start()]):
        return text
    words, start, used = list(re.finditer(r"[^\s,;]+", text[:hit.start()])), hit.start(), []
    for word in reversed(words):
        if not known(what, word[0]):
            break
        used.insert(0, word[0])
        start = word.start()
    if what == "horns" and not any(form_of(what, w) or re.fullmatch(SHADE, w) or w in DYES or any(re.fullmatch(p, w) for p in SIZES) for w in used):
        return text  # just horns: the game has heads with them
    said = " ".join(used)
    if re.search(rf"\b{GAMES}\b", said) and re.search(r"\b(?:game|original|standard|vanilla|default|stock)", said):
        out[what] = Wish(games=True)
        return text[:start] + re.sub(GAMES, lambda m: " " * len(m[0]), text[start:hit.start()]) + text[hit.start():]
    out[what] = wish_of(what, said)
    return text[:start] + " " * (hit.end() - start) + text[hit.end():]


def known(what, word):
    parts = word.split("-") if not form_of(what, word) else [word]
    return all(form_of(what, w) or re.fullmatch(rf"{SHADE}|{FILLS}|{GAMES}|{TIP}|own", w) or w in DYES or any(re.fullmatch(p, w) for p in SIZES) for w in parts if w)


def wish_of(what, said):
    tip = ""
    if what == "tail" and (hit := re.search(rf"((?:(?:{SHADE}|tattoo|hair|skin|colou?red)[ -]+)+)(?:{TIP})\b", said)):  # "a black tipped tail"
        tip, said = wanted_color(hit[1]), said[:hit.start(1)] + said[hit.end(1):]
    much = next((size for words, size in SIZES.items() if re.search(rf"\b(?:{words})\b", said)), 1.0)
    clear = [w for w in said.split() if not any(re.fullmatch(p, w) for p in SIZES)]
    form = next(filter(None, (form_of(what, w) for w in reversed(clear))), "") or next(filter(None, (form_of(what, w) for w in said.split())), "")
    if form in ("short", "stubs"):
        much = 1.0
    return Wish(form, wanted_color(re.sub(rf"\b(?:{FORMS[what][form].words})\b", " ", said) if form else said), tip, much)


def wanted_color(words):
    """The dye, or the words of the color, or "" """
    if dye := next((DYES[w] for w in re.split(r"[\s-]+", words) if w in DYES), ""):
        return dye
    return " ".join(re.findall(rf"(?<![\w-])(?:{SHADE})(?![\w])", words))


def paint_of(words, plain):
    """-> (dye, None) or (dye, (red, green, blue))"""
    if not words:
        return plain if isinstance(plain, tuple) else (plain, None)
    if words in DYES.values():
        return words, None
    if words in OWN:
        return "skin", OWN[words]
    return "skin", tuple(max(0, min(255, round(v))) for v in colors.rgb(colors.meant(words)))


# ---- making ------------------------------------------------------------------------------------------------------------------
class Shelf:
    """What the user's hak has already, and what comes to it. tables: gives a table as the module will have it; find: the bytes of a file of the module's haks or the game"""
    def __init__(self, hak, tables, find, folder):
        path = hakbox.hak_path(hak)
        self.there = {name.lower() for name in hakbox.files_of(path, missing=())}
        self.contents = hakbox.contents(path) if self.there else {}
        self.tables, self.find, self.folder, self.files, self.rows = tables, find, Path(folder), {}, {}

    def has(self, file):
        return file in self.there or file in self.files

    def get(self, file):
        return self.files.get(file) or self.contents.get(file) or self.find(file)

    def model(self, name):  # as stage.moves_of asks for them
        if (data := self.get(f"{name.lower()}.mdl")) is None:
            raise ValueError(f"There is no model {name}")
        return modeltext.read(data)

    def numbered(self, values):
        """The rows instead of their labels, for tables that are nowhere yet"""
        out = dict(values)
        for kind, table in (("Wings", "wingmodel"), ("Tail", "tailmodel")):
            if table in self.rows and kind in out:
                labels = [row[self.rows[table].column("LABEL")] for row in self.rows[table].rows]
                out[kind] = str(labels.index(out[kind])) if out[kind] in labels else out[kind]
        return out

    def row(self, table, model, label):
        """The label of the row for a model: the one that is there, or a new one"""
        if table not in self.rows:
            self.rows[table] = self.tables(table)
        now = self.rows[table]
        at, name = now.column("MODEL"), now.column("LABEL")
        if old := next((row[name] for row in now.rows if (row[at] or "").lower() == model), None):
            return old
        taken = {(row[name] or "").lower() for row in now.rows}
        label = next(text for text in (label, *(f"{label} {n}" for n in range(2, 99))) if text.lower() not in taken)
        modelbox.put_row(now, "MODEL", model, {"LABEL": label, "MODEL": model})
        self.files[f"{table}.2da"] = now.data()
        return label


def mark(*parts):
    """Three letters for what makes it different from others of its form"""
    return hashlib.sha1(repr(parts).encode()).hexdigest()[:3]


def made_tail(shelf, wish, small, close):
    form = wish.form or PLAIN["tail"]
    kind, size = bodyforms.TAILS[form], (0.66 if small else 1.0) * wish.much
    (skin, own), (tip, tint) = paint_of("" if wish.color in ("skin", "") and kind.tip or wish.color == "hair" and not kind.tip else wish.color, "skin"), paint_of(wish.tip, "hair")
    if wish.color in DYES.values():
        own, skin = None, wish.color
    ends = f"{ENDS[tip] or 's'}" if not own and not tint and wish.much == 1 and skin in ("skin", "") else mark(skin, own, tip, tint, wish.much)
    where = f"{'s' if small else ''}{'c' if close else ''}"
    name, sway = f"tl_{form}_{ends}{where}", f"tw_{form}{mark(wish.much) if wish.much != 1 else ''}{where}"
    said = " ".join(filter(None, (f"Tail, {form}", f"{wish.color} all over" if own else "", f"{wish.tip} tip" if wish.tip else "", {1.0: ""}.get(wish.much, "long" if wish.much > 1 else "small"),
                                  "small folk" if small else "", "under a cloak" if close else "")))
    if not shelf.has(f"{name}.mdl"):
        if not shelf.has(f"{sway}.mdl"):
            path = bodyforms.path_of(form, size, close)
            thick = [limbs.through(bodyforms.thick_of(form, close), (n + 1) / bodyforms.SEVEN)[0] * size for n in range(bodyforms.SEVEN)]
            joints = [f"tailb{n + 1}" for n in range(bodyforms.SEVEN)]
            body = "pmd0" if small else "pmh0"
            shelf.files[f"{sway}.mdl"] = limbs.kept_file(shelf.folder, (2, form, path, thick, kind.stiff, kind.alive, body, close), lambda: limbs.sway_model(sway, path, joints, "tail", limbs.swung(
                limbs.Gait(body, shelf, "tail"), path, thick, stiff=kind.stiff, alive=kind.alive * (0.4 if close else 1), cloak=close)))
        grown = bodyforms.tail(form, size, tip, tint, own, close, skin)
        shelf.files |= limbs.limb_files(name, grown, "tail", sway)
    return shelf.row("tailmodel", name, said)


def made_wings(shelf, wish, form):
    kind = bodyforms.WINGS[form]
    dye, tint = paint_of(wish.color, kind.dye or "hair")
    name = f"wg_{form[:9]}_{mark(tint) if tint else ENDS[dye] or 's'}"
    if not shelf.has(f"{name}.mdl"):
        shelf.files |= limbs.recolored(kind.model, name, shelf.get, dye, tint, kind.middle, kind.wide)
    of = {"skin": "color of the skin", "hair": "color of the hair", "tattoo1": "color of the tattoos"}
    return shelf.row("wingmodel", name, f"Wings, {form}, {wish.color if tint else of[dye]}")


def head_file(body, number):
    return f"{body}_head{number:03}.mdl"


def made_horns(shelf, wish, body, base):
    """-> the number of the head. base: the head they grow on"""
    form = wish.form or PLAIN["horns"]
    dye, tint = paint_of(wish.color, ("skin", OWN["bone"]))
    key, bodies = f"horns {form} {tint or dye} {wish.much}", [f"{body[:3]}{build}" for build in (0, 2)]
    note = re.compile(rb"# (horns .+) on (\d+)\n")
    mine = {name: found for name, data in {**shelf.contents, **shelf.files}.items() if name.startswith(f"{body[:3]}0_head") and name.endswith(".mdl") and (found := note.match(data[:200]))}
    if old := mine.get(head_file(f"{body[:3]}0", base)):  # it has horns of ours: the new ones grow on the head it had before
        base = int(old[2])
    if same := next((name for name, found in mine.items() if found[1].decode() == key and int(found[2]) == base), None):
        return int(same[-7:-4])
    if not shelf.get(head_file(f"{body[:3]}0", base)):
        raise ValueError(f"There is no head {base} for this body")
    number = next((n for n in range(200, 255) if not any(shelf.get(head_file(b, n)) for b in bodies)), None)
    if number is None:
        raise ValueError("No number is free for another head with horns. Nothing was changed.")
    picture = f"hn_{form}_{mark(tint) if tint else ENDS[dye] or 's'}"
    for one in bodies:
        if data := shelf.get(head_file(one, base)):
            model = modeltext.read(data)
            model.more = []
            parts = [(sheet, part, picture) for sheet, part in bodyforms.horns(form, limbs.surface(model), dye, tint, wish.much)]
            shelf.files |= limbs.with_more(model, head_file(one, number)[:-4], parts, f"{key} on {base}")
    return number


# ---- for a person -------------------------------------------------------------------------------------------------------------------
SMALL = {"Dwarf": "d", "Gnome": "g", "Halfling": "a"}
LETTERS = {"Human": "h", "Half-Elf": "h", "Elf": "e", "Half-Orc": "o"} | SMALL
NUMBERS = {0: "d", 1: "e", 2: "g", 3: "a", 4: "h", 5: "o", 6: "h"}  # of appearance.2da
CLOAKED = r"\b(?:cloak|cape|mantle)\b"


def dressed(wishes, values, before, wears, shelf):
    """What somebody gets -> ({"Tail": label, "Wings": label, "Head": number}, [what to say]). wishes: of taken_out; values: as edit_blueprint takes them, with the game's names for what is usual
    for its race; before: the fields of who is there already, or None; wears: phrases"""
    out, told, before = {}, [], before or {}
    letter = LETTERS.get(values.get("Appearance")) or NUMBERS.get(int(before.get("Appearance_Type", 6)), "")
    if not letter:
        return out, ["it has a body in one piece, on which no tail, wings or horns can be put"] if wishes else []
    small, close = letter in SMALL.values(), any(re.search(CLOAKED, w, re.I) for w in wears) or any(getattr(i, "struct_id", 0) == 64 for i in before.get("Equip_ItemList", []))
    tail, wings, horns = (wishes.get(what) for what in ("tail", "wings", "horns"))
    if tail and not tail.games or not tail and values.get("Tail") == "Devil":
        wish = tail or Wish()
        form = wish.form or PLAIN["tail"]
        kind = bodyforms.TAILS[form]
        out["Tail"] = made_tail(shelf, wish, small, close)
        body = f"{wish.color} all over" if wish.color and wish.color not in DYES.values() else f"in the color of its {({'hair': 'hair', 'tattoo1': 'tattoos'}.get(wish.color) or ('skin' if kind.tip else 'hair'))}"
        sits = {"spade": "spade", "forked": "points", "spiked": "spikes", "ridged": "ridge"}.get(form)
        told.append(f"its tail is {kind.title}, {body}" + (f", the {sits} {'in the color of its ' + {'hair': 'hair', 'tattoo1': 'tattoos', 'skin': 'skin'}[wish.tip or 'hair'] if not wish.tip or wish.tip in DYES.values() else wish.tip}"
                                                                 if sits else "") + (", hanging close under the cloak" if close else ""))
        if not tail:
            told.append(f"other tails: {', '.join(name for name in bodyforms.TAILS if name != form)}, or \"the game's devil tail\", which is brown on everybody")
    usual = {form.label: name for name, form in bodyforms.WINGS.items()}
    if (wings and not wings.games or not wings and values.get("Wings") == "Demon"):
        wish = wings or Wish()
        form = wish.form or usual.get(str(values.get("Wings", "")).partition(",")[0], "dragon" if str(values.get("Wings", "")).startswith("Dragon") else "demon")
        kind = bodyforms.WINGS[form]
        if not wish.color and (not kind.dye or str(values.get("Wings", "")).startswith("Dragon Wing,")) or form == "angel" and wish.color == "white":
            out["Wings"] = values["Wings"] if str(values.get("Wings", "")).startswith("Dragon Wing,") and form == "dragon" else kind.label  # the game has just that
        else:
            out["Wings"] = made_wings(shelf, wish, form)
            told.append(f"it has {kind.title}, " + (wish.color if wish.color and wish.color not in DYES.values() else f"in the color of its {({'hair': 'hair', 'tattoo1': 'tattoos'}.get(wish.color) or 'skin')}"))
    if horns and not horns.games:
        female = str(values.get("Gender") or ("Female" if int(before.get("Gender", 0) or 0) == 1 else "Male")) == "Female"
        base = int(values.get("Head") or before.get("xAppearance_Head") or before.get("Appearance_Head") or 1)
        out["Head"] = made_horns(shelf, horns, f"p{'f' if female else 'm'}{letter}0", base)
        kind = bodyforms.HORNS[horns.form or PLAIN["horns"]]
        told.append(f"it has {kind.title}, {horns.color if horns.color and horns.color not in DYES.values() else 'of bone' if not horns.color else 'in the color of its ' + {'tattoo1': 'tattoos'}.get(horns.color, horns.color)}, "
                    f"which made the new head {out['Head']}")
    return out, told


def given_to(sentence, names):
    """"give the guard a spiked tail" -> ("Guard", "a spiked tail"), or None. names: of the creatures that are there"""
    if not (hit := re.match(r"\s*(?:please\s+)?(?:give|put(?: on)?|grow|let)\s+(.+)$", sentence, re.I)):
        return None
    rest = hit[1]
    for name in sorted(names, key=len, reverse=True):
        if name and (found := re.match(rf"(?:the\s+)?{re.escape(name)}\s+(?:have\s+|get\s+|grow\s+)?(?=\S)", rest, re.I)):
            left = rest[found.end():]
            _, wishes = taken_out(left.lower())
            if wishes or re.search(r"\b(?:tail|wings|horns)\b", left, re.I):
                return name, left
    return None
