"""A conversation, line by line: read as a tree, and changed one line at a time, by the window of our own toolset and by an agent with set_properties("conversation > smith > 1.2", {"Text": "..."}).

A line is called by its way from the top: "2.1.3" is the third one below the first one below the second one with which they begin. So the lines at the top are what they may say first, what is below one of
those are the answers of the player, and so on in turn. A line can lead to another one that stands somewhere else: that is a link, and what is below it is said only once, at the other one.

    changed(files, "smith > 1.2", {"Text": "No.", "Add": "Then farewell."})  -> ({"smith.dlg": bytes}, [what was done], names of files that go)

What there is to set in one line says fieldbook.KINDS["line"], and in the whole talk KINDS["talk"]. What a line has besides, such as words in other languages, stays. Engine."""
import copy
import functools
import itertools
import re
from typing import NamedTuple

import find_game  # noqa: F401  (must come before nwn.environ is used)
from nwn import gff

import allowed
import books
import colortext
import creatures
import dialogs
import fieldbook
import meant
import palette
import release
import tokens
import tongues
from module_check import load_gff, packed

NOBODY = 0xFFFFFFFF
SAID, ANSWERS = "EntryList", "ReplyList"  # what the others say, and what the player says
BELOW = {SAID: "RepliesList", ANSWERS: "EntriesList"}
OTHER = {SAID: ANSWERS, ANSWERS: SAID}
WHOSE = {SAID: "the others", ANSWERS: "the player"}
OF_LINK = ("Active", "ConditionParams")  # what belongs to the way to a line and not to the line: when it is said
MOST = 4000  # lines of one talk that are shown
YES = ("true", "yes", "1", "on")
DOES = {"add": "add", "addbelow": "add", "addbefore": "before", "addafter": "after", "remove": "remove", "delete": "remove", "takeaway": "remove", "move": "move", "moveto": "move", "copyto": "copy",
        "copy": "copy", "leadsto": "link", "linkto": "link", "link": "link", "readin": "page"}


class Spot(NamedTuple):
    links: list   # among which it stands
    n: int        # its number there, from 0
    link: dict    # the way to it
    part: str     # SAID or ANSWERS
    line: dict


class Talk:
    def __init__(self, data):
        self.root, self.form = load_gff(data)
        for name in (SAID, ANSWERS, "StartingList"):
            self.root.setdefault(name, gff.List())

    def packed(self):
        return packed(self.root, self.form)

    # ---- finding ------------------------------------------------------------------------------
    def line(self, link, part):
        rows, n = self.root[part], int(link["Index"])
        if n >= len(rows):
            raise ValueError(f"This conversation is broken: a line of {WHOSE[part]} is missing. triage() says more. Nothing was changed.")
        return rows[n]

    def under(self, way):
        """(the links below this line, whose lines those are). "" is the top"""
        if not way:
            return self.root["StartingList"], SAID
        spot = self.at(way)
        if int(spot.link.get("IsChild", 0)):
            raise ValueError(f"Line {way} only leads to {self.first()[spot.part, int(spot.link['Index'])]}, and what follows stands there. Nothing was changed.")
        return spot.line.setdefault(BELOW[spot.part], gff.List()), OTHER[spot.part]

    def at(self, way):
        *above, n = [int(one) for one in re.findall(r"\d+", way)] or [0]
        links, part = self.under(".".join(map(str, above)))
        if not 1 <= n <= len(links):
            there = f"below {'.'.join(map(str, above))}" if above else "at the top"
            raise ValueError(f"There is no line {way}: {there} {'is one line' if len(links) == 1 else f'are {len(links) or chr(110) + chr(111)} lines'}. Nothing was changed.")
        return Spot(links, n - 1, links[n - 1], part, self.line(links[n - 1], part))

    def leads(self, way):
        """Where a line only leads to, or "" if it stands here itself"""
        spot = self.at(way)
        there = self.first()[spot.part, int(spot.link["Index"])]
        return "" if there == ".".join(re.findall(r"\d+", way)) else there

    def walk(self):
        """(way, link, whose it is, the line, whether it is only a link) of all, as one reads them"""
        seen, rows = set(), [(str(n), link, SAID) for n, link in enumerate(self.root["StartingList"], 1)]
        while rows:
            way, link, part = rows.pop(0)
            line, key = self.line(link, part), (part, int(link["Index"]))
            leads = bool(int(link.get("IsChild", 0))) or key in seen
            yield way, link, part, line, leads
            if not leads:
                seen.add(key)
                rows[:0] = [(f"{way}.{n}", one, OTHER[part]) for n, one in enumerate(line.get(BELOW[part], ()), 1)]

    def first(self):
        """{(whose it is, its number): the way to where it stands}. What nothing but links leads to stands at the first of those"""
        ways, only = {}, {}
        for way, link, part, _, leads in self.walk():
            (only if leads else ways).setdefault((part, int(link["Index"])), way)
        return only | ways

    # ---- changing -----------------------------------------------------------------------------
    def fresh(self, part):
        """A line that says nothing yet, with every field that the toolset writes -> its number"""
        rows = self.root[part]
        rows.append(gff.Struct(len(rows), **({"Speaker": gff.CExoString("")} if part == SAID else {}), Animation=gff.Dword(0), AnimLoop=gff.Byte(1), Text=creatures.text(""), Script=gff.ResRef(""),
                               ActionParams=gff.List(), Delay=gff.Dword(NOBODY), Comment=gff.CExoString(""), Sound=gff.ResRef(""), Quest=gff.CExoString(""), **{BELOW[part]: gff.List()}))
        return len(rows) - 1

    def put(self, links, number, at=None, leads=False):
        """A way to a line, among these. The top has none that says whether it is a link: a line of the top that is one stands elsewhere, too"""
        link = gff.Struct(0, Index=gff.Dword(number), Active=gff.ResRef(""), ConditionParams=gff.List())
        if links is not self.root["StartingList"]:
            link["IsChild"] = gff.Byte(leads)
            if leads:
                link["LinkComment"] = gff.CExoString("")
        links.insert(len(links) if at is None else at, link)
        return link

    def without(self, spot):
        """It goes, and all below it that nothing else leads to. What another line leads to goes on, there"""
        del spot.links[spot.n]
        self.tidied()

    def tidied(self):
        """Lines that nothing leads to any more are gone, and each line stands somewhere: if only links are left, the first of them is where it stands now"""
        found, rows = {}, [(link, SAID, links) for links in (self.root["StartingList"],) for link in links]
        later = []
        while rows or later:
            link, part, links = rows.pop(0) if rows else later.pop(0)
            key = part, int(link["Index"])
            leads = bool(int(link.get("IsChild", 0)))
            if leads and rows:
                later.append((link, part, links))
                continue
            if key in found:
                continue
            if leads:
                link["IsChild"] = gff.Byte(0)
                link.pop("LinkComment", None)
            found[key] = True
            line = self.line(link, part)
            below = line.setdefault(BELOW[part], gff.List())
            rows += [(one, OTHER[part], below) for one in below]
        new = {part: {old: n for n, old in enumerate(old for old in range(len(self.root[part])) if (part, old) in found)} for part in (SAID, ANSWERS)}
        for part in (SAID, ANSWERS):
            kept = [self.root[part][old] for old in new[part]]
            for line in kept:
                for link in line[BELOW[part]]:
                    link["Index"] = gff.Dword(new[OTHER[part]][int(link["Index"])])
            self.root[part] = self.numbered(kept)
        for link in self.root["StartingList"]:
            link["Index"] = gff.Dword(new[SAID][int(link["Index"])])

    def numbered(self, rows):
        return gff.List(gff.Struct(n, **one) for n, one in enumerate(rows))

    def counted(self):
        """What the toolset writes beside the lines: their numbers, and how many words there are"""
        for part in (SAID, ANSWERS):
            for line in self.root[part]:
                line[BELOW[part]] = self.numbered(line.get(BELOW[part], ()))
        self.root["StartingList"] = self.numbered(self.root["StartingList"])
        self.root["NumWords"] = gff.Dword(sum(len(says(line).split()) for part in (SAID, ANSWERS) for line in self.root[part]))

    def twin(self, part, number, done=None):
        """The line once more with all below it -> the number of the new one. A link to a line that is copied, too, leads to the new one"""
        top, done = done is None, {} if done is None else done
        done[part, number] = len(self.root[part])
        line = gff.Struct(done[part, number], **copy.deepcopy(self.root[part][number]))
        self.root[part].append(line)
        for link in line.get(BELOW[part], ()):
            if not int(link.get("IsChild", 0)) and (OTHER[part], int(link["Index"])) not in done:
                link["Index"] = gff.Dword(self.twin(OTHER[part], int(link["Index"]), done))
        if top:
            for (its, _), new in [*done.items()]:
                for link in self.root[its][new].get(BELOW[its], ()):
                    link["Index"] = gff.Dword(done.get((OTHER[its], int(link["Index"])), int(link["Index"]))) if int(link.get("IsChild", 0)) else link["Index"]
        return done[part, number]

    def fits(self, part, way):
        """The links below this line, if a line of these can stand there"""
        links, takes = self.under(way)
        if takes != part:
            raise ValueError(f"{'Below ' + way if way else 'At the top'} {WHOSE[takes]} speak{'s' if takes == ANSWERS else ''}, and this is a line of {WHOSE[part]}. Nothing was changed.")
        return links


def says(line):
    return fieldbook.in_lines(line.get("Text"))


def short(line, most=40):
    text = " ".join(re.sub(r"<[^<>]*>", "", says(line)).split())
    return f"\"{text[:most - 3].rstrip()}...\"" if len(text) > most else f"\"{text}\"" if text else "a line without words"


def rows(data):
    """[[way, whose it is, words, who says it, where it leads or "", {what else it has}]] of all lines, for a window"""
    talk = Talk(data)
    first, out = talk.first(), []
    for way, link, part, line, leads in talk.walk():
        has = {name: there for name, there in (("when", str(link.get("Active", ""))), ("does", str(line.get("Script", ""))), ("sound", str(line.get("Sound", ""))), ("comment", str(line.get("Comment", ""))),
                                               ("quest", f"{line['Quest']}, entry {int(line.get('QuestEntry', 0))}" if str(line.get("Quest", "")) else "")) if there}
        out.append([way, "npc" if part == SAID else "player", colortext.shown(says(line)), str(line.get("Speaker", "")), first[part, int(link["Index"])] if leads else "", has])
        if len(out) == MOST:
            break
    return out


# ---- as a text, to be proofread or translated somewhere else --------------------------------------
BEFORE_IT = re.compile(r"^\s*\[\s*(\d+(?:\.\d+)*)\b([^\]\n]*)\](?: (.*)|(.*))$")  # "[1.2 Berta] No."
HOW = """Change the words behind the brackets, and leave the numbers as they are. > is what the player says.
{} A line that is missing here stays as it is.
Then read this file in again, where you wrote it out."""
ADDED = "A line with a new number is added, such as [1.3] below [1.2]."


NOT_YET = "A line that nobody has translated yet stands here in its first language. Leave it so, and nothing is written for it."  # and what is new is said in that one before
OF = re.compile(r"\s*The conversation \w+ (in .+)")


def in_tongue(line, number):
    """What it says in this language, and in its first one where nobody has translated it"""
    return number is not None and tongues.own(line.get("Text"), number) or says(line)


def page(data, name, number=None):
    """The whole talk as a text that people can read, and that changed() takes in again: {"Read In": text}. number: of the language that it shall be told in, see tongues.py"""
    out = [f"The conversation {name}{'' if number is None else f' in {tongues.called(number)}'}", *HOW.format(ADDED if number is None else NOT_YET).splitlines(), ""]
    talk = Talk(data)
    for way, whose, _, speaker, leads, _ in rows(data):
        deep = "    " * way.count(".")
        if leads:
            out.append(f"{deep}[{way} goes on at {leads}]")
            continue
        first, *more = colortext.read(in_tongue(talk.at(way).line, number)).split("\n")
        out.append(f"{deep}[{way}{f' {plain}' if (plain := re.sub(r'[^\w -]', '', speaker)) else ''}] {'> ' if whose == 'player' else ''}{first}".rstrip())
        out += [f"{deep}{'| ' if not one.strip() or one.startswith('| ') or BEFORE_IT.match(one) else ''}{one}" for one in more]
        if not way.count("."):
            out.insert(-1 - len(more), "")
    return "\n".join([*out, ""])


def written_out(data, name, folder, number=None):
    """That text as a file for a proofreader or a translator -> (the text, its path). One that is there already and says something else may be their work, so it stays, and this one gets the next number"""
    text, called_ = page(data, name, number), f"{name}{'' if number is None else f' {tongues.called(number)}'}"
    its = ("\ufeff" + text.replace("\n", "\r\n")).encode("utf-8")  # so that old programs for texts know its letters, too
    folder.mkdir(parents=True, exist_ok=True)
    path = next(one for n in itertools.count(1) if not (one := folder / f"{called_}{f' {n}' if n > 1 else ''}.txt").exists() or one.read_bytes() == its)
    path.write_bytes(its)
    return text, path


def out_of(words, files, folder):
    """"inn.dlg as text in German" -> what to tell the agent about the file that was written, or "" if that isn't what the words ask"""
    if not (said := re.fullmatch(r"(?:conversation\s*>\s*)?(\w+)(?:\.dlg)?\s+as\s+(?:a\s+)?text(?:\s+in\s+(.+))?", words.strip(), re.I)):
        return ""
    file, number = called(said[1], files), tongues.asked(f"x in {said[2]}")[1] if said[2] else None
    if said[2] and number is None:
        raise ValueError(f"No language is known as {said[2]!r}. There are: {', '.join(tongues.NAMES.values())}. Nothing was written.")
    text, path = written_out(files[file], file[:-4], folder, number)
    return (f"{path}\nGive the user this path. When its words are changed: set_properties(\"conversation > {file[:-4]}\", {{\"Read In\": \"talks/{path.name}\"}}) takes in what is other then.\n\n"
            + (text if len(text) <= 12000 else f"{text[:12000]} ...(the rest is in the file)"))


def brought(said):
    """The text itself, or what stands in the file that is named instead of it: "talks/inn German.txt" in the workspace, or a whole path"""
    if "\n" in said.strip() or not said.strip().lower().endswith(".txt") or BEFORE_IT.match(said):
        return said
    if not (path := allowed.file(said)):
        raise ValueError(f"There is no file {said.strip()!r}. A name alone is looked for in {allowed.WORKSPACE}. Nothing was changed.")
    data = path.read_bytes()
    for code in ("utf-16",) if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252"):  # as programs for texts save it
        try:
            return data.decode(code)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"{path.name} is no text. Save it as a text file (.txt, UTF-8). Nothing was changed.")


def lines_in(text):
    """{way: words} of such a text. What stands before the first number is for people"""
    out, now, deep = {}, None, 0
    for row in text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff").split("\n"):
        if its := BEFORE_IT.match(row):
            now, deep = its[1], len(row) - len(row.lstrip())
            if now in out:
                raise ValueError(f"[{now}] stands twice in this text, so it isn't clear which words count. Nothing was changed.")
            out[now] = None if re.match(r" goes on at \d", its[2]) else [(its[3] or its[4] or "").strip()]
        elif now and out[now] is not None and row.strip():
            row = row[deep:] if not row[:deep].strip() else row.lstrip()
            out[now].append(row.removeprefix("| ").rstrip() if row.rstrip() != "|" else "")
    if not out:
        raise ValueError('No line with its number in brackets is in this text, such as "[1.2] No." Write a conversation out first: then you see how it looks. Nothing was changed.')
    return {way: "\n".join(rows) for way, rows in out.items() if rows is not None}


def even(words):
    """Without the blanks at the end of a line, which programs for texts take away"""
    return "\n".join(row.rstrip() for row in words.split("\n")).strip()


def called(name, files):
    """The file of a conversation, by its name"""
    code = name.strip().lower().removesuffix(".dlg")
    if f"{code}.dlg" not in files:
        there = sorted(file[:-4] for file in files if file.endswith(".dlg"))
        raise ValueError(f"There is no conversation {name.strip()!r}. {'There are: ' + ', '.join(there[:60]) if there else 'The module has none yet'}. write_conversation makes one. Nothing was changed.")
    return f"{code}.dlg"


def fields_of(data, way):
    """All that is set in one line, with when it is said, or in the whole talk"""
    talk = Talk(data)
    if not way:
        return dict(talk.root)
    spot = talk.at(way)
    return {**spot.line, **{name: spot.link[name] for name in OF_LINK if name in spot.link}}


def set_in(kind, fields, values, on):
    try:
        return fieldbook.set_in(kind, fields, values, on)
    except ValueError as err:
        if "No setting called" not in str(err):
            raise
        raise ValueError(f"{err}. And what one does with a line: Add, Add Before, Add After, Move, Copy To, Leads To, Remove") from None


def changed(files, name, values, haks=()):
    """-> ({its file: bytes}, [what was done], [files that go]). A ValueError changes nothing"""
    name, _, way = (part.strip() for part in name.partition(">"))
    file, way = called(name, files), re.sub(r"\s", "", way).strip(".")
    if way and not re.fullmatch(r"\d+(\.\d+)*", way):
        raise ValueError(f"A line is called by its way from the top, such as \"1.2\": the second one below the first. {way!r} is none. Nothing was changed.")
    talk, told, on = Talk(files[file]), [], fieldbook.On(files, haks)
    bare = lambda key: re.sub(r"[\W_]", "", str(key)).lower()
    steps = {key: DOES[plain] for key in values if (plain := bare(key)) in DOES}
    for key in values:
        what, on.tongue = tongues.asked(key)
        if on.tongue is not None and DOES.get(bare(what)) == "page":  # "Read In (German)"
            steps[key] = "page"
            break
    if any(does == "remove" for does in steps.values()):
        key = next(iter(values))
        if len(values) > 1 or str(values[key]).lower() not in YES:
            raise ValueError(f'{{"{key}": true}} takes it away, and stands alone. Nothing was changed.')
        if not way:
            asks = sorted(release.references({one: data for one, data in files.items() if one != file}).get(("dlg", file[:-4]), ()))
            return {}, [f"the conversation {file[:-4]} is gone", *([f"LOOK: {', '.join(asks[:6])} still ask{'s' if len(asks) == 1 else ''} for it"] if asks else [])], [file]
        spot = talk.at(way)
        told.append(f"{way}, {short(spot.line)}, is gone")
        talk.without(spot)
    if not way and (key := next((key for key, does in steps.items() if does == "copy"), None)):
        new = meant.file_name(str(values[key]), {one[:-4] for one in files if one.endswith(".dlg")})
        if len(values) > 1 or not new:
            raise ValueError(f'{{"{key}": "its name"}} stands alone for a whole conversation. Nothing was changed.')
        return {f"{new}.dlg": files[file]}, [f"the conversation {new} is there, as {file[:-4]} is. Nobody has it yet"], []
    if others := {key: value for key, value in values.items() if key not in steps}:
        if way:
            spot = talk.at(way)
            if (leads := talk.leads(way)) and any((one := fieldbook.setting("line", key)) and one.field not in OF_LINK for key in others):
                told.append(f"LOOK: {way} only leads to {leads}, so this is what {leads} is now")
            both = gff.Struct(0, **{**spot.line, **{key: spot.link[key] for key in OF_LINK if key in spot.link}})
            told += set_in("line", both, others, on)
            for key in OF_LINK:
                if key in both:
                    spot.link[key] = both.pop(key)
            spot.line.clear()
            spot.line.update(both)
        else:
            told += set_in("talk", talk.root, others, on)
    for key, does in steps.items():
        if does != "remove":
            told.append(getattr(talk_steps, does)(talk, way, str(values[key]).strip(), on))
    talk.counted()
    return {file: talk.packed()}, told + on.notes, []


class talk_steps:
    """What can be done with a line besides setting it: each gives what to say"""
    @staticmethod
    def new(talk, links, part, words, on, at=None):
        number = talk.fresh(part)
        talk.put(links, number, at)
        fieldbook.set_in("line", talk.root[part][number], {"Text": words}, on)
        return next(way for way, link, _, _, _ in talk.walk() if link is links[len(links) - 1 if at is None else at])

    @staticmethod
    def add(talk, way, words, on):
        links, part = talk.under(way)
        return f"{talk_steps.new(talk, links, part, words, on)} is there"

    @staticmethod
    def beside(talk, way, words, on, by):
        if not way:
            raise ValueError("Before or after which line? Nothing was changed.")
        spot = talk.at(way)
        return f"{talk_steps.new(talk, spot.links, spot.part, words, on, spot.n + by)} is there"

    @staticmethod
    def before(talk, way, words, on):
        return talk_steps.beside(talk, way, words, on, 0)

    @staticmethod
    def after(talk, way, words, on):
        return talk_steps.beside(talk, way, words, on, 1)

    @staticmethod
    def goal(way, said):
        """The way that is meant: "top" is the top"""
        said = re.sub(r"\s", "", said.lower().removeprefix("to ")).strip(".")
        if not way or not re.fullmatch(r"top|\d+(\.\d+)*", said):
            raise ValueError(f"To which line? {said!r} is no way from the top, such as \"1.2\". \"top\" is where they begin. Nothing was changed.")
        return "" if said == "top" else said

    @staticmethod
    def move(talk, way, said, _):
        spot = talk.at(way) if way else None
        if said.lower() in ("up", "down"):
            if not spot:
                raise ValueError("Which line? Nothing was changed.")
            to = spot.n + (1 if said.lower() == "down" else -1)
            if not 0 <= to < len(spot.links):
                raise ValueError(f"{way} is the {'last' if said.lower() == 'down' else 'first'} one there. Nothing was changed.")
            spot.links[spot.n], spot.links[to] = spot.links[to], spot.links[spot.n]
            return f"{way} is {'.'.join([*way.split('.')[:-1], str(to + 1)])} now"
        goal = talk_steps.goal(way, said)
        if f"{goal}.".startswith(f"{way}."):
            raise ValueError(f"{way} can't stand below itself. Nothing was changed.")
        links = talk.fits(spot.part, goal)
        link = spot.links.pop(spot.n)
        if links is talk.root["StartingList"]:
            for name in ("IsChild", "LinkComment"):
                link.pop(name, None)
        else:
            link.setdefault("IsChild", gff.Byte(0))
        links.append(link)
        return f"{way} is {next(its for its, one, *_ in talk.walk() if one is link)} now"

    @staticmethod
    def copy(talk, way, said, _):
        goal = talk_steps.goal(way, said)
        spot = talk.at(way)
        links = talk.fits(spot.part, goal)
        link = talk.put(links, talk.twin(spot.part, int(spot.link["Index"])))
        link |= {name: copy.deepcopy(spot.link[name]) for name in OF_LINK if name in spot.link}
        return f"{next(its for its, one, *_ in talk.walk() if one is link)} is there, as {way} is, with all below it"

    @staticmethod
    def page(talk, way, text, on):
        """All words of a text as page() writes it. Only what is other than now is set"""
        if way:
            raise ValueError("A text is read into the whole conversation, and not into one line. Nothing was changed.")
        text = brought(text)
        other, new, lost, number = [], [], [], getattr(on, "tongue", None)
        if (its := OF.match(text.lstrip("\ufeff"))) and (says_so := tongues.asked(f"x {its[1]}")[1]) is not None:  # the file knows it best
            number = says_so
        for at, words in lines_in(text).items():
            above, _, n = at.rpartition(".")
            try:
                links, part = talk.under(above)
            except (ValueError, IndexError):
                lost.append(at)
                continue
            words = words.removeprefix(">").strip() if part == ANSWERS else words
            if not 1 <= int(n) <= len(links):
                if int(n) == len(links) + 1 and number is None:
                    new.append(talk_steps.new(talk, links, part, words, on))
                else:
                    lost.append(at)
            elif not talk.leads(at) and even(words) != even(colortext.read(in_tongue(line := talk.at(at).line, number))):
                fieldbook.set_in("line", line, {"Text" if number is None else f"Text in {tongues.called(number)}": words}, on)
                other.append(at)
        some = lambda those: ", ".join(those[:12]) + (f" and {len(those) - 12} more" if len(those) > 12 else "")
        told = [f"{len(those)} line{'s' * (len(those) != 1)} {'is' if len(those) == 1 else 'are'} {what}: {some(those)}" for those, what in ((other, "in other words now" if number is None else f"in {tongues.called(number)} now"), (new, "new")) if those] or ["all words are as they were"]
        return "; ".join(told) + (f". LOOK: {some(lost)} {'has' if len(lost) == 1 else 'have'} no place in this talk and {'was' if len(lost) == 1 else 'were'} left out. {'A new line takes the next free number' if number is None else 'A new line is written in the first language of the talk before it is translated'}" if lost else "")

    @staticmethod
    def link(talk, way, said, _):
        goal = talk_steps.goal(way, said)
        links, part = talk.under(way)
        spot = talk.at(goal) if goal else None
        if not spot or spot.part != part:
            raise ValueError(f"Below {way} {WHOSE[part]} speak{'s' if part == ANSWERS else ''}, and {goal or 'the top'} is no line of {WHOSE[part]}. Nothing was changed.")
        talk.put(links, int(spot.link["Index"]), leads=True)
        return f"{way} leads on to {goal}, {short(spot.line)}"


# ---- what a line can have, for fieldbook.KINDS ------------------------------------------------------------------
def pairs(said, on, fields, field):
    """"nGold = 5" on each line: what its script is told"""
    out = gff.List()
    for row in filter(None, (one.strip() for one in re.split(r"[\n;]", str(said)))):
        name, sign, value = (one.strip() for one in row.partition("="))
        if not sign or not name:
            raise ValueError(f"{row!r} is no value for a script. Write each on a line of its own: sItem = my_sword")
        out.append(gff.Struct(len(out), Key=gff.CExoString(name), Value=gff.CExoString(value)))
    return out


def in_pairs(fields, field, _):
    return "\n".join(f"{one.get('Key', '')} = {one.get('Value', '')}" for one in fields.get(field, ()))



POSES = {0: "Default", 88: "None", 28: "Taunt", 29: "Greeting", 30: "Listen", 33: "Worship", 34: "Salute", 35: "Bow", 37: "Steal", 38: "Talk Normal", 39: "Talk Pleading", 40: "Talk Forceful",
         41: "Talk Laughing", 44: "Victory 1", 45: "Victory 2", 46: "Victory 3", 48: "Look Far", 70: "Drink", 71: "Read"}


def pose(said, *_):
    """By the toolset's name for it, or by one of the words that write_conversation takes, too"""
    word = dialogs.plain(said)
    return gff.Dword(dialogs.ANIMATIONS[word] if word in dialogs.ANIMATIONS else fieldbook.pick(said, [(n, [name]) for n, name in POSES.items()], "animation"))


def of_quests(on):
    return [("", ["(none)"]), *((str(one.get("Tag", "")), [palette.spoken(one.get("Name")) or str(one.get("Tag", ""))]) for one in books.quests(on.files))]


def entries_of(tag, on):
    return next((sorted(int(entry["ID"]) for entry in one.get("EntryList", ())) for one in books.quests(on.files) if str(one.get("Tag", "")).lower() == tag.lower()), None)


def quest(said, on, fields, _):
    """The quest whose entry is written into the journal with this line. Its first entry, if none of its entries was meant so far"""
    if str(said).strip().lower() in fieldbook.NOTHING:
        return fieldbook.Fields(Quest=gff.CExoString(""), QuestEntry=None)
    tag = next((tag for tag, names in of_quests(on) if tag and fieldbook.plain(said) in (fieldbook.plain(tag), fieldbook.plain(names[0]))), None)
    if tag is None:
        raise ValueError(f"there is no such quest. {books.there(on.files, 'journal')}")
    there, now = entries_of(tag, on), int(fields.get("QuestEntry", 0) or 0)
    return fieldbook.Fields(Quest=gff.CExoString(tag), QuestEntry=gff.Dword(now if now in there else there[0] if there else 0))


def entry(said, on, fields, _):
    tag = str(fields.get("Quest", ""))
    if not tag:
        raise ValueError("choose the quest first")
    n, there = fieldbook.number(gff.Dword, 0, 0x7FFFFFFF)(said), entries_of(tag, on) or []
    if int(n) not in there:
        raise ValueError(f"the quest {tag} has no entry {int(n)}. It has: {', '.join(map(str, there)) or 'none'}")
    return n


def hears(said, on):
    """The names in it that the game fills in, see tokens.py"""
    on.notes += tokens.told(str(said), on.haks)


def spoken(said, on, fields, field):
    """What is said"""
    hears(said, on)
    return fieldbook.paragraphs(said, on, fields, field)


spoken.hears = hears


def wait(said, *_):
    """Seconds, or nothing: then the next line comes as soon as somebody clicks"""
    return gff.Dword(NOBODY) if str(said).strip().lower() in fieldbook.NOTHING else fieldbook.number(gff.Dword, 0, 600)(said)


def waits(fields, field, _):
    return "" if int(fields.get(field, NOBODY)) == NOBODY else str(int(fields[field]))


ask, Setting = fieldbook.asked, fieldbook.Setting
sound = fieldbook.named(".wav", what="sound", maker="make_sound")
LINE = {
    "Text": {"Text": Setting("Text", ask(spoken, "long", fieldbook.paragraphs.asks.now, colors=True, names=True), ("line", "says", "words")), "Speaker": Setting("Speaker", ask(fieldbook.tag, "text", fieldbook.its_words, most=32), ("speaker tag", "who"))},
    "Text Appears When": {"Appears When": Setting("Active", fieldbook.script, ("if", "condition", "text appears when")),
                          "Its Values": Setting("ConditionParams", ask(functools.partial(pairs), "long", in_pairs), ("if values", "condition values"))},
    "Actions Taken": {"Action": Setting("Script", fieldbook.script, ("do", "does", "actions taken", "action taken")), "Action Values": Setting("ActionParams", ask(functools.partial(pairs), "long", in_pairs), ("do values",))},
    "Other Actions": {"Animation": Setting("Animation", ask(pose, "list", fieldbook.whole_number, rows=lambda on: [(n, [name]) for n, name in POSES.items()])), "Sound": Setting("Sound", sound),
                      "Quest": Setting("Quest", ask(quest, "list", fieldbook.its_words, rows=of_quests)), "Quest Entry": Setting("QuestEntry", ask(entry, "number", fieldbook.whole_number, low=0, high=0x7FFFFFFF, step=1), ("entry",)),
                      "Delay": Setting("Delay", ask(wait, "text", waits, most=3), ("wait",))},
    "Comments": {"Comments": Setting("Comment", fieldbook.text, ("comment", "notes"))}}
TALK = {"At its end": {"Normal End": Setting("EndConversation", fieldbook.script, ("end script", "ends")), "Aborted": Setting("EndConverAbort", fieldbook.script, ("aborted script", "abort"))},
        "Current File": {"Prevent Zoom": Setting("PreventZoomIn", fieldbook.yes, ("no zoom", "keep the camera")), "Delay Before Their Lines": Setting("DelayEntry", fieldbook.number(gff.Dword, 0, 600), ("delay entry",)),
                         "Delay Before Answers": Setting("DelayReply", fieldbook.number(gff.Dword, 0, 600), ("delay reply",))}}
fieldbook.KINDS |= {"line": LINE, "talk": TALK}
