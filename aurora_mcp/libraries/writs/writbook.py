"""What a player carries of their writs: a paper for each one, which says what is to be done and how far they are, and one book in which all of them stand, from whomever they are. It opens anywhere, and a writ can be given up in it.
Nothing depends on them: scripts/au_writ.nss gives and takes them, and a writ without its paper counts and pays as well. Library "writs"."""
import re

from nwn import gff
from nwn.types import FileMagic

import dialogs
import meant
import questlines
import writtalk
from creatures import text
from module_check import load_gff, packed, variables_of, with_variables

TALK = "au_writ_book"
BOOK, BOOK_TAG = "au_writ_book", "AU_WRIT_BOOK"  # as in au_writ.nss
FILES, BARE = "AU_WRITS_BOOK", "AU_WRITS_BARE"
OF_PLAYERS = r"(?:papers?|items?|things?(?:\s+(?:one\s+carries|to\s+carry))?|books?|journals?)"
WITHOUT = re.compile(rf"[\s,;.]*(?:\band\s+)?\b(?P<no>without|with\s+no|with(?=\s+(?:items|papers|things)\b))\s+(?:an?\s+|any\s+|the\s+|their\s+)?{OF_PLAYERS}(?:\s+(?:or|and)\s+(?:an?\s+|the\s+)?{OF_PLAYERS})*(?:\s+to\s+carry)?(?=\s*(?:[.,;:]|$))", re.I)
MEDIUM, BOOKS = 29, 74  # baseitems.2da
FOLDER = {MEDIUM: 23, BOOKS: 60}  # of the palette: Miscellaneous > Other, and Books
SEALED, GILDED = 44, 3  # how they look there: a parchment with a seal, a book with golden clasps


def said_of(what):
    """-> (the sentence without that, True: nobody shall carry anything, False: they shall, None: nothing was said of it)"""
    if not (hit := WITHOUT.search(what)):
        return what, None
    return " ".join(f"{what[:hit.start()]}{what[hit.end():]}".split()).strip(" ,;"), hit["no"].lower() != "with"


def paper_tag(tag):
    return f"{tag}_WR"


def thing(code, tag, name, about, comment, base, looks, uses=False):
    """Nobody can drop, sell or lose it: cursed and plot, as the game calls that"""
    opens = gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(335), CostTable=gff.Byte(3), CostValue=gff.Word(13), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))  # used on oneself, as often as one likes
    return packed(gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(tag), BaseItem=gff.Int(base), LocalizedName=text(name), Description=text(about), DescIdentified=text(about), Charges=gff.Byte(0), Cost=gff.Dword(0),
                             AddCost=gff.Dword(0), Cursed=gff.Byte(1), Plot=gff.Byte(1), Stolen=gff.Byte(0), Identified=gff.Byte(1), StackSize=gff.Word(1), ModelPart1=gff.Byte(looks), PropertiesList=gff.List([opens] if uses else []), PaletteID=gff.Byte(FOLDER[base]),
                             Comment=gff.CExoString(comment)), FileMagic(b"UTI "))


def about(writ, writer, where):
    """What stands on the paper, with the numbers that the script puts in for whoever carries it"""
    said = writtalk.all_of(writ).replace("bring me", f"bring {questlines.named(writer.name)}")
    pays = writtalk.pay(writ).replace("my thanks", "thanks")
    return f"{said[:1].upper()}{said[1:]}.\n\nGo to {questlines.named(writer.name)}{f' in {questlines.goal_place(where)}' if where else ''} when it is done. {pays}"


def talk_of_all(rows):
    """The book as a talk with oneself. rows: [(tag, Writ, Writer, title of the area)]"""
    when = lambda what, tag="": {"if": writtalk.IF, "if_values": {"is": what} | ({"writ": tag} if tag else {})}
    says = lambda text, *replies, **more: {"text": text, "replies": [*replies], **more}
    asks = []
    for tag, writ, writer, where in rows:
        gives_up = says("I give it up.", says(f"\"{writ.title}\": what was done for it so far is lost. Is it to be given up?",
                                              says("Yes, strike it out.", says("It is struck out."), do=writtalk.DO, do_values={"writ": tag, "does": "drops"}), says("No, I go on with it.")))
        asks.append(says(f"{writ.title}", says(f"{about(writ, writer, where)} It is done: {writtalk.FAR}.", says("I go and hand it in."), gives_up, **when("done", tag)),
                         says(f"{about(writ, writer, where)} So far: {writtalk.FAR}.", says("I go on with it."), gives_up), **when("held", tag)))
    return dialogs.written([dialogs.line_of(says("These are the writs that you have taken. Which one do you want to look at?", *asks, says("Close the book."), **when("held")), 0),
                            dialogs.line_of(says("Its pages are empty: you have no writ at the moment.", says("Close the book.")), 0)], ends="")  # what others do at the end would send the player along waypoints


def into(module, root, rows, ours, bare=None):
    """Writes the paper of each writ, the book and its talk into the module -> what is told, "" if nobody carries anything. rows: as for talk_of_all, of all who hand out any. root: of module.ifo, whose variables say what each pays"""
    if bare is not None:
        with_variables(root, {BARE: 1 if bare else None})
    if not rows:
        with_variables(root, {FILES: None, BARE: None})
        return ""
    there = {str(load_gff(data)[0].get("Tag", "")): name[:-4] for name, data in module.files.items() if name.endswith(".uti") and ours.encode() in data and b"_WR" in data}
    new, taken = {}, {name[:-4] for name in (*module.files, *module.new) if name.endswith(".uti")}
    had = variables_of(root)
    for tag, writ, writer, where in rows:
        code = there.get(paper_tag(tag)) or meant.file_name(f"writ {writ.title}", taken)
        taken.add(code)
        said = about(writ, writer, where)
        each = " for each level" * bool(had.get(f"AU_WRIT_{tag}_EACH"))
        plain = said.replace(f"{writtalk.GOLD} gold", f"{had.get(f'AU_WRIT_{tag}_GOLD', 0)} gold{each}").replace(f"{writtalk.XP} XP", f"{had.get(f'AU_WRIT_{tag}_XP', 0)} XP{each}")
        new[f"{code}.uti"] = thing(code, paper_tag(tag), f"{writtalk.one_of(writer.noun).capitalize()}: {writ.title}", plain, f"{ours}{tag}", MEDIUM, SEALED)
        with_variables(root, {f"AU_WRIT_{tag}_PAPER": code, f"AU_WRIT_{tag}_SAYS": said})
    with_variables(root, {FILES: BOOK})
    new[f"{BOOK}.uti"] = thing(BOOK, BOOK_TAG, "Book of Writs", "All that you have promised to do stands in it, and how far you are. Use it to look at a writ or to give one up.", f"{ours}the book", BOOKS, GILDED, uses=True)
    new[f"{TALK}.dlg"] = talk_of_all(rows)
    module.new |= {name: data for name, data in new.items() if module.files.get(name) != data}
    if had.get(BARE):
        return "Nobody carries a paper or a book for them."
    return "Whoever takes one gets it as a paper that says how far they are, and a Book of Writs: used anywhere it shows all of theirs, and one can be given up in it."
