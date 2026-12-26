"""Work handed over to others who work on the same module, and taken in from them, in the user's words: what "all since yesterday" is, which one "the harbor", what stands in the page beside a pack, what
is asked when both changed the same, and what the answer means"""
import html
import json
import re
import time
from pathlib import Path

import allowed
import content
import copies
import crew
import dialogs
import exchange
import footprint
import merging
import parcel
import release
import rulebook
import settings
import store
from module_check import load_gff
from nwn import gff
from shelf import bench

ALL = re.compile(r"(?:all|everything|(?:all of )?it all|the (?:whole|entire|complete) (?:module|thing)|(?:all|the whole) of (?:it|the module)|(?:the|my) module)", re.I)
SINCE = re.compile(r"^(?:(?:all|everything|what|whatever)\b.*?)?\bsince\s+(?:the\s+)?(.+)$|^(?:all |everything )?(?:that is |what is |what's )?(new)$", re.I)
LAST = re.compile(r"(?:my |our )?last (?:pack|time|one|hand-?over)\b.*|i (?:last )?(?:gave|handed|shared|packed).*|new", re.I)
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
SMALL = r"(?:the|a|an|my|our|area|module)\s+"
KINDS = {**parcel.PARTS, "utc": "somebody", "utp": "a thing that stands", "utt": "trigger", "are": "area", "git": "area", "dlg": "conversation", "nss": "script", "ncs": "script"}
ONE = {"repute.fac": "the factions", "module.jrl": "the journal", "module.ifo": "the settings of the module", exchange.WORDS: "texts of your own .tlk"}
THEIRS, MINE = r"their(?:s|\s+(?:one|version|way))?|hers?|his|them", r"mine|ours?|my(?:\s+(?:one|version|way))?|yours?|keep"
MOST = 14  # lines of a kind that an answer names
NOTHING = {"the", "a", "my", "his", "her", "their", "it", "this", "that", "new", "newest", "latest", "last", "pack", "file", "work", "part", "version", "changes"}  # words that name no pack


def folder(write=False):
    """Where packs lie: in the folder that all of them share, if there is one"""
    return crew.shared(write) if crew.folder() else allowed.WORKSPACE / "together"


def log():
    """What is known of earlier versions of the open module"""
    module = bench.now().module
    out = exchange.History(bench.data / "together" / module.stem.removesuffix("_agent").lower())
    out.begun(module, bench.data / "backups")
    return out


def saved():
    """What counts is the file, and the toolset may hold changes that aren't in it yet"""
    opened()
    bench.jobs().saved()


def opened():
    if not (bench.open_now() and bench.open_now().module.exists()):
        raise ValueError("It is about the module that is open: open_module first. Nothing was done.")


def state():
    opened()
    return exchange.gathered(bench.own_files(), bench.module_haks(), bench.module_tlk())


def plural(count, what):
    return f"{count} {what}{'s' * (count != 1)}"


def few(rows, most=MOST):
    rows = [*rows]
    return ", ".join(rows[:most]) + (f" and {len(rows) - most} more" if len(rows) > most else "")


# ---- which part of it ---------------------------------------------------------------------------------------------------------------------
def moment(words, now=None):
    """The seconds of "yesterday", "monday", "this morning", "2 hours ago", or None"""
    words, now = " ".join(words.lower().strip(" .!?").split()), now or time.time()
    today = time.mktime((*time.localtime(now)[:3], 0, 0, 0, 0, 0, -1))
    if words in ("today", "this morning"):
        return today
    if words == "yesterday":  # the whole day of it
        return today - 24 * 3600
    if hit := re.fullmatch(rf"(?:last |on )?({'|'.join(DAYS)})", words):
        return today - ((time.localtime(now).tm_wday - DAYS.index(hit[1]) - 1) % 7 + 1) * 24 * 3600
    if hit := re.fullmatch(r"(?:last|a|one|(\d+)) weeks?(?: ago)?", words):
        return now - int(hit[1] or 1) * 7 * 24 * 3600
    return copies.ago(words, now)


def named(words, files):
    """The names that parcel.chosen knows, for what somebody calls "the harbor": areas, people, things, scripts"""
    known, out = parcel.titles(files), []
    for piece in filter(None, (one.strip(" .") for one in re.split(r"[,;\n]|\band\b(?![^,;\n]*\bin one\b)", words))):
        bare = re.sub(rf"^{SMALL}", "", piece.lower())
        bare = re.sub(r"\s+(?:area|map)$", "", bare) if bare not in known else bare
        if hit := next((one for one in (piece.lower(), bare) if one in known), None):
            out.append(hit)
            continue
        near = [one for one, those in known.items() if {*re.findall(r"\w+", bare)} <= {*re.findall(r"\w+", one)}]
        areas = [one for one in near if any(file.endswith(".are") for file in known[one])]
        near = areas or near
        if len({tuple(sorted(known[one])) for one in near}) != 1:
            there = few(sorted({parcel.title(data) for name, data in files.items() if name.endswith(".are")}))
            raise ValueError(f"{f'{piece!r} can be {few(near)}: which one is meant?' if near else f'The module has nothing called {piece!r}. Its areas: {there or 'none'}.'} Nothing was written.")
        out.append(near[0])
    return out


def picked(what, one, known):
    """-> (the items that are meant, whether that is all there is, what to call it)"""
    what = " ".join(what.split()).strip(" .\"'")
    if not what or ALL.fullmatch(what):
        return one.items, True, "all of it"
    if hit := SINCE.search(what):
        said = hit[1] or hit[2]
        if LAST.fullmatch(said):
            keys = exchange.not_given(one, known)
            if not known.given:
                raise ValueError("Nothing was handed over from this module yet, so there is no last pack. Say since when, such as \"all since yesterday\", or \"everything\". Nothing was written.")
            title = "all that is new since the last pack"
        else:
            if (when := moment(said)) is None:
                raise ValueError(f"Since when is {said!r}? Say it as in \"since yesterday\", \"since monday\", \"since 2 hours ago\" or \"since 2026-12-24 14:30\". Nothing was written.")
            keys, then = exchange.changed_since(one, known, when, bench.now().module, bench.data / "backups")
            title = f"all that is new since {copies.spoken(then)[:16]}"
        if not keys:
            raise ValueError("Nothing in the module is different since then. Nothing was written.")
        return exchange.part(one, keys), False, title
    names = named(what, {key: data for key, data in one.items.items() if "/" not in key and key != exchange.WORDS})
    return exchange.part(one, names), False, what


# ---- what it is called ------------------------------------------------------------------------------------------------------------------------
def title(key, data):
    """What a file is, as people know it"""
    stem, kind = exchange.stem_of(key), exchange.kind_of(key)
    if key in ONE:
        return ONE[key]
    if key.startswith(exchange.HAK):
        name = key[len(exchange.HAK):]
        return f"{plural(len(json.loads(data)['rows']), 'row')} of the table {name[:-4]}" if kind == "2da" and data else name
    called = parcel.title(data) if data and kind in (*parcel.PARTS, "are") and kind != "dlg" else ""
    return f"{called or stem} ({KINDS.get(kind, kind)}{f' {stem}' if called and re.sub(r'\W', '', called.lower())[:14] != stem[:14] else ''})"


def listed(items):
    """What is in a pack -> [(a kind, [names])]"""
    out = {}
    for key, data in items.items():
        kind = exchange.kind_of(key)
        if kind in ("git", "ncs") or key == "repute.fac":
            continue
        if key == "module.jrl":
            out.setdefault("Quests", []).extend(merging.worded(quest.get("Name")) or str(quest.get("Tag")) for quest in load_gff(data)[0].get("Categories", ()))
        elif key == exchange.WORDS:
            out.setdefault("Texts", []).append(plural(len(json.loads(data)), "text"))
        elif key.startswith(exchange.HAK):
            name = key[len(exchange.HAK):]
            out.setdefault("Rows of tables" if kind == "2da" else "Models, pictures and sounds", []).append(f"{name[:-4]}: {few(json.loads(data)['rows'], 8)}" if kind == "2da" else name)
        elif key != "module.ifo":
            said = {"are": "Areas", "nss": "Scripts", "dlg": "Conversations", "utc": "People and creatures", "uti": "Items", "utd": "Doors", "utm": "Stores"}.get(kind, "Things")
            out.setdefault(said, []).append(parcel.title(data) or exchange.stem_of(key) if kind in (*parcel.PARTS, "are") and kind != "dlg" else exchange.stem_of(key))
    first = ("Areas", "People and creatures", "Conversations", "Quests", "Scripts")
    return sorted(((kind, [name for name in names if name]) for kind, names in out.items()), key=lambda row: first.index(row[0]) if row[0] in first else len(first))


def hooked(items):
    """Which scripts are started by what -> ["Old Harbor, OnEnter: harbor_in"]"""
    out = {}
    for key, data in items.items():
        if data[4:8] != b"V3.2" or exchange.kind_of(key) in ("fac", "jrl", "dlg"):
            continue
        fields = load_gff(data)[0]
        whose = "The module" if key == "module.ifo" else parcel.title(data) or exchange.stem_of(key)
        for name, value in fields.items():
            if isinstance(value, gff.ResRef) and f"{str(value).lower()}.nss" in items and re.match(r"On[A-Z]|Script|Mod_On", name):
                out.setdefault(f"{whose}, {re.sub(r'^(?:Mod_|Script)', '', name)}: {str(value).lower()}", None)
    return [*out]


# ---- handing it over ----------------------------------------------------------------------------------------------------------------------------
def handed_over(what):
    """Writes a pack and the page beside it -> what to say. what: "pack the harbor for Anna" """
    give = re.sub(r"^(?:please\s+)?(?:pack|hand over|give|share)\s+(?:up\s+)?", "", what.strip(" ."), flags=re.I)
    hit = re.search(r"^(.*\S)\s+(?:for|to|with)\s+([A-Z][\w' -]{0,30})$", give)
    give, to = (hit[1], " ".join(hit[2].split())) if hit else (give, "")
    if bench.open_wish():
        raise ValueError("Something is only shown so far and not made yet. First make_it or drop it: a pack holds what is in the module. Nothing was written.")
    saved()
    one, known = state(), log()
    items, full, what = picked(give, one, known)
    known.note(one.items)
    first = not known.given
    fresh = [key for key in items if known.given.get(key) != known.marks[key][0]] if known.given else []
    module = {key: data for key, data in items.items() if "/" not in key and key != exchange.WORDS}
    lines = [("In it", [f"{kind}: {few(names)}" for kind, names in listed(items)])]
    if fresh and len(fresh) < len(items):
        lines.append(("New or changed since the last pack", [few(dict.fromkeys(title(key, items[key]) for key in fresh if exchange.kind_of(key) != "ncs"))]))
    if one.others:
        lines.append(("It needs these haks of others, which are not in it", [few(f"{hak}.hak" for hak in one.others)]))
    lost, _ = release.lacking({name: data for name, data in module.items()}, rulebook.Shelf(bench.module_haks(), module), bench.module_tlk())
    if lost:
        lines.append(("Missing already here", lost))
    if away := exchange.leads_out(items, one):
        called = lambda stem: parcel.title(one.items[f"{stem}.are"]) or stem if stem else "a place that is not here either"
        ways = dict.fromkeys((area, to) for area, _, to in away)
        lines.append(("Doors to places that are not in it: they lead nowhere until those are there too", [f"from {called(area)} to {called(to)}" for area, to in ways][:8]))
    if theirs := release.from_others(module):
        lines.append(("Made by others: ask them before it goes on to somebody", [f"{plural(count, 'file')} from {name}" for name, count in theirs.items()]))
    if secret := release.private(module):
        lines.append(("Names of folders or mail addresses that everybody can read there", secret[:6]))
    if hooks := hooked(items):
        lines.append(("Scripts, and what starts them", [few(hooks)]))
    (place := folder(write=True)).mkdir(parents=True, exist_ok=True)
    stem = "_".join(filter(None, (plain(one.title), plain(what if not full else "all")[:30], f"for_{plain(to)}" if to else "")))
    path = next(path for n in range(1, 1000) if not (path := place / f"{stem}{f'_{n}' if n > 1 else ''}{exchange.ENDING}").exists())
    said = page(f"{one.title}: {what}", " ".join(filter(None, (f"From {name}" if (name := settings.of("my name")) else "", f"for {to}" if to else "", time.strftime("%Y-%m-%d")))), lines)
    exchange.write(path, one, known, items, full, name, to, what, said)
    path.with_suffix(".html").write_text(said, "utf-8")
    size = path.stat().st_size / 1e6
    return "\n".join([f"Written: {path}{f' ({size:.1f} MB)' if size > 1 else ''}",
                      f"{'That is the folder you share, so they find it there. ' if crew.folder() else ''}Beside it {path.stem}.html, a short page about it. {to or 'Whoever gets it'} says to their agent: take in {path.name}", *(f"{head}: {'; '.join(rows)}" for head, rows in lines),
                      *(["They need the same module to begin with: a copy of it, or make_release"] if first and full else []),
                      *([] if name else ["Nobody's name is in it. If the user wants theirs in there: prefer(\"my name\", \"...\")"])])


def plain(words):
    return re.sub(r"\W+", "_", words.lower()).strip("_")


def page(head, below, lines):
    body = "".join(f"<h2>{html.escape(title_)}</h2><ul>{''.join(f'<li>{html.escape(row)}</li>' for row in rows)}</ul>" for title_, rows in lines)
    return ("<!doctype html><meta charset=utf-8><title>" + html.escape(head) + "</title><style>body{font:16px/1.5 Georgia,serif;max-width:46em;margin:2em auto;padding:0 1em;color:#2b2118;background:#f6efe2}h2{font-size:1.1em;margin:1.2em 0 .2em}</style>"
            f"<h1>{html.escape(head)}</h1><p>{html.escape(below)}</p>{body}<p>Whoever works on the same module takes it in with share_work: say to your agent \"take in this pack\" and name the file.</p>")


# ---- taking it in ---------------------------------------------------------------------------------------------------------------------------------
def taking(what):
    """(the file, whose it shall be) for "take in bens.zip: his for 1", () if nothing is to be taken in"""
    if not (hit := re.match(rf"\s*(?:please\s+)?(?:(?:take|bring|put|merge|get)\s+(?:in|over)?\s*)?(?P<file>\"[^\"]+\"|'[^']+'|.*?\{exchange.ENDING}\b)(?P<rest>.*)$", what, re.I | re.S)) and not (
            hit := re.match(r"\s*(?:please\s+)?(?:take|bring|merge)\s+in\s+(?P<file>[^:]+)(?P<rest>.*)$", what, re.I | re.S)):
        return ()
    return hit["file"].strip(" \"'"), hit["rest"].strip(" :,;.")


def found(words):
    """The file that is meant: by its name, by who made it, or by what is in it"""
    words = re.sub(r"(?i)^(?:(?:the|my|his|her|their)\s+)?(?:pack|file)\s+(?!from\b|of\b|by\b)", "", words.strip()) or words
    path = allowed.opened(words) if re.search(r"[\\/:]", words) else None
    if path and path.is_dir():
        there = sorted(path.glob(f"*{exchange.ENDING}"), key=lambda one: one.stat().st_mtime)
        path = there[-1] if there else path
    there = []
    if not path:
        there = sorted((one for place in {folder(), allowed.WORKSPACE / "together", allowed.WORKSPACE} for one in place.glob(f"*{exchange.ENDING}")), key=lambda one: (-one.stat().st_mtime, one.name))
        path = next((one for one in there if words.lower() in (one.name.lower(), one.stem.lower())), None) or meant(words, there)
    if not path or not path.is_file():
        are = few([f"{one.name}{f' by {by}' if (by := exchange.about(one).get('by')) else ''}" for one in there], 6)
        raise ValueError(f"There is no pack {words!r}{f', only {are}' if there else ''}. The user can put it into {folder()}, or tell its whole path. Nothing was taken.")
    return path


def pack_of(what):
    """The name of the pack that is to be taken in, however it is said: with their answer an agent says "take in bens.zip" where it has said "take in Ben's pack" before. "" if none is"""
    words = (taking(what) or ("",))[0]
    if not words or re.search(r"[\\/]", words):
        return re.split(r"[\\/]", words)[-1].lower()
    try:
        return found(words).name.lower()
    except (ValueError, OSError):
        return words.lower()


def meant(words, there):
    """The newest of these packs that is meant with "Ben's pack", "the harbor from Ben" or "the pack". What the user has packed FOR Ben is none of his, though the file is called so"""
    hit = re.fullmatch(r"(?i)(?P<who>[^'\u2019]+)['\u2019]s?\s+(?P<what>.+)|(?P<what_>.*?)\s*\b(?:from|of|by)\s+(?P<who_>.+)", words)
    who, what = (plain(hit[name] or hit[f"{name}_"] or "") for name in ("who", "what")) if hit else ("", plain(words))
    what, me = "_".join(word for word in what.split("_") if word not in NOTHING), plain(settings.of("my name") or "")
    about = {one: said for one in there if (said := exchange.about(one))}
    by = {one: plain(said.get("by", "")) for one, said in about.items()}
    made = lambda one, name: by[one] == name or by[one].startswith(f"{name}_")
    has = lambda one: what in plain(one.stem) or what in plain(about[one].get("what", ""))
    theirs, said = [one for one in about if by[one] != me] + [one for one in about if not me and not by[one]], who or what
    return (next((one for one in about if who and made(one, who) and has(one)), None) or next((one for one in about if what and not who and made(one, what)), None)
            or next((one for one in theirs if said in plain(one.stem) and has(one) and (not said or plain(about[one].get("for", "")) != said)), None))  # whoever made it has not said their name


def choices(words, asked):
    """[MINE, THEIRS or None] for each of the questions. words: "theirs for 1 and 3, mine for the rest", "the chest: theirs" """
    out, words = [None] * len(asked), words.strip()
    if not words:
        return out
    side = re.compile(rf"\b(?:(?P<theirs>{THEIRS})|(?P<mine>{MINE}))\b", re.I)
    hits = [*side.finditer(words)]
    if not hits:
        raise ValueError(f"Whose shall it be? Say it as in \"theirs for 1 and 3, mine for the rest\", not {words!r}. Nothing was taken.")
    leads = not re.sub(r"[\s,;.]|\b(?:take|use|always|the)\b", "", words[:hits[0].start()])  # "theirs for 1", or "1 theirs"
    for n, hit in enumerate(hits):
        piece = words[hit.end():hits[n + 1].start() if n + 1 < len(hits) else len(words)] if leads else words[hits[n - 1].end() if n else 0:hit.start()]
        whose = merging.THEIRS if hit["theirs"] else merging.MINE
        numbers = {int(one) for one in re.findall(r"\d+", piece)}
        numbers |= {n for a, b in re.findall(r"(\d+)\s*(?:-|to)\s*(\d+)", piece) for n in range(int(a), int(b) + 1)}
        rest = re.search(r"\b(?:rest|others?|all|everything|everywhere)\b", piece) or not re.search(r"\w", re.sub(r"\b(?:for|is|are|and|please)\b", "", piece))
        if wrong := [one for one in numbers if not 1 <= one <= len(asked)]:
            raise ValueError(f"There is no question {wrong[0]}: there are {len(asked)}. Nothing was taken.")
        meant = {*re.findall(r"[a-z]{3,}", piece.lower())} - {"for", "the", "and", "with", "please", "version", "one"}
        for at, question in enumerate(asked):
            if at + 1 in numbers or not numbers and meant and not rest and meant & {*re.findall(r"[a-z]{3,}", question.lower())} or rest and out[at] is None and not numbers:
                out[at] = whose
        if not numbers and not rest and not any(meant & {*re.findall(r"[a-z]{3,}", question.lower())} for question in asked):
            raise ValueError(f"None of the questions is about {piece.strip(' :,;')!r}. Use their numbers. Nothing was taken.")
    return out


def words_of(name, files):
    """bob2 "Good morning, traveler.": a file name alone tells people nothing"""
    data = files.get(f"{str(name).lower()}.dlg")
    first = next((line.text for line in dialogs.said_in(data) if line.text), "") if data else ""
    return f"{name} \"{first[:80]}\"" if first else value(name)


def value(it):
    if isinstance(it, gff.CExoLocString):
        return repr(merging.worded(it))
    if it is merging.NONE or it == "":
        return "nothing"
    return plural(len(it), "entry").replace("entrys", "entries") if isinstance(it, (list, dict)) else f"{it:g}" if isinstance(it, float) else " / ".join(str(it).split("\n"))[:300]


def spelled(field):
    """HitPoints -> hit points"""
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", field.replace("_", " ")).lower() if re.fullmatch(r"\w+", field) else field


def question(key, clash, items):
    where = title(key, items.get(key))
    return ", ".join(filter(None, (where, clash.where, spelled(clash.what))))


def settled(data):
    return merging.plain({name: value for name, value in load_gff(data)[0].items() if name not in ("Mod_Area_list", "Mod_ID")}) if data else ""


def news_of(came, after, before):
    """[(what it is, what happened to it)] of all that comes, an area only once"""
    out = {}
    for key, how, details in came.news:
        if key == "module.ifo" and settled(after[key]) == settled(before.get(key)):  # that new areas are in its list goes without saying
            continue
        its = f"{key[:-4]}.are" if key.endswith(".git") else key
        name = title(its, (after if how != "gone" else before).get(its))
        said = [f"{'+' if what == 'new' else '-' if what == 'gone' else 'changed:'} {it}" for _, what, it in details]
        was = out.setdefault(name, [how, []])
        was[0] = "new" if "new" in (was[0], how) else "both" if "both" in (was[0], how) else how
        was[1] += said if was[0] != "new" else []
    return [(name, how, said) for name, (how, said) in out.items()]


HOW = {"new": "New", "changed": "Changed by them", "both": "Changed by both of you, and both changes are in it", "gone": "Taken away by them"}


def taken_in(take, choose=""):
    """What a pack brings, and what becomes of the module with it. On the stage it is only shown -> what to say"""
    opened()
    path = found(take)
    pack = exchange.read(path)
    who = str(pack.about.get("by") or "")[:40] or "them"
    shown = bench.trying() is not None
    if not shown:
        saved()
    one, known = state(), log()
    known.note(one.items)
    names = {str(hak).lower() for hak in pack.about.get("haks", ())}
    if pack.about.get("whole") and (lost := sorted({str(hak).lower() for hak in pack.about.get("others", ())} - {*one.haks} - {hak for hak in names if there(hak)})):
        raise ValueError(f"Their module uses {few(f'{hak}.hak' for hak in lost)}, which isn't in the hak folder here, and somebody else made it. The user has to put it there first. Nothing was taken.")
    join = lambda decide=None: exchange.Join(one, known, pack, decide, lambda stem: any(store.game_has(f"{stem}.{kind}") for kind in ("utc", "uti", "utp", "dlg", "ncs"))).taken()
    came = join()
    asked = [question(key, clash, {**pack.items, **one.items}) for key, clash in came.clashes]
    decided = choices(choose, asked)
    if any(decided):
        by = {(key, clash.where, clash.what): whose for (key, clash), whose in zip(came.clashes, decided)}
        came = join(lambda key, clash: by.get((key, clash.where, clash.what)))
    after = {key: data for key, data in {**one.items, **came.items}.items() if key not in came.gone}
    new = news_of(came, after, one.items)
    said = [f"{path.name}, from {who}: {str(pack.about.get('what') or 'all of it')[:80]}"]
    if not came.items and not came.gone and not came.clashes:
        if not shown:
            known.taken(came, one.items)
        return "\n".join([*said, "All of it is in this module already. Nothing to do."])
    for how, head in HOW.items():
        if rows := [f"{name}{f' ({few(more, 6)})' if more else ''}" for name, its, more in new if its == how]:
            said.append(f"{head}: {few(rows)}")
    said += came.said
    if theirs := release.from_others({key: data for key, data in pack.items.items() if key in came.items and "/" not in key and key != exchange.WORDS}):
        said.append(f"LOOK, some of it was made by others, so ask {who} whether it may be used: {few(f'{plural(count, 'file')} from {name}' for name, count in theirs.items())}")
    if missing := sorted({str(hak).lower() for hak in pack.about.get("others", ())} - {*one.haks}):
        said.append(f"LOOK, their module has haks of others that yours hasn't: {few(f'{hak}.hak' for hak in missing)}. What needs them isn't seen here")
    says = lambda clash: [(words_of(it, after) if clash.what == "Conversation" else value(it)) for it in (clash.mine, clash.theirs)]
    sides = [says(clash) for _, clash in came.clashes]
    open_ = [n for n, whose in enumerate(decided) if whose is None]
    for n, ((my, their), text, whose) in enumerate(zip(sides, asked, decided), 1):
        said.append(f"{n}. BOTH CHANGED {text}: yours {my} | theirs {their}" + (f" -> {'theirs' if whose == merging.THEIRS else 'yours'}" if whose else ""))
    if open_:
        said.append(f"Ask the user about {plural(len(open_), 'question')}, both sides of each, then share_work(\"take in {path.name}: theirs for {open_[0] + 1}, mine for the rest\"). Until then theirs is left out there, and nothing of it is lost.")
    if shown:
        seen(path, who, str(pack.about.get("when", ""))[:10], new, came.said, sides, asked, decided)
    told = bench.brought_whole(exchange.written(one, came, bench.module_tlk(), pack))
    if not shown:
        known.taken(came, state().items)
        said.append("If you hand it all back to them now, both of you have the same" if pack.about.get("whole") and not open_ else "")
    return "\n".join(filter(None, [*said, *told]))


def there(hak):
    return (content.destination(f"{hak}.hak") / f"{hak}.hak").is_file()


def seen(path, who, when, new, said, sides, asked, decided):
    """The page: what comes, and what both changed with the two sides beside each other"""
    on, parts = bench.stage_for(), []
    for (my, their), text, whose, n in zip(sides, asked, decided, range(1, len(asked) + 1)):
        parts.append({"by": f"{n}. {text}", "text": f"yours: {my}{'  (this one)' if whose == merging.MINE else ''}"})
        parts.append({"by": who if who != "them" else "theirs", "side": 1, "text": f"{their}{'  (this one)' if whose == merging.THEIRS else ''}"})
    parts += [{"by": HOW[how], "text": f"{name}{': ' + few(more, 12) if more else ''}"} for how in HOW for name, its, more in new if its == how]
    parts += [{"by": "Out of each other's way", "text": line} for line in said]
    title_ = f"What {who} did" if who != "them" else "What the others did"
    bench.open_now().pages.append((title_, on.written("sharing", {"title": title_, "said": f"{path.name}, {when}", "read": parts, "state": "preview", "number": bench.next_preview()})))
