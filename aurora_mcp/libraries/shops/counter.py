"""The files of a shop: its blueprint, the store that stands beside its keeper, and the pages on which the wares lie as in a bag, so that none covers another. Library "shops"."""
import collections

from nwn import gff
from nwn.types import FileMagic

from creatures import text
from module_check import packed

PAGES = 0, 4, 2, 3, 1  # armor and clothes, weapons, potions and scrolls, rings and other magic, the rest: in the order in which the toolset saves them
OF_PANEL = {0: 0, 1: 4, 2: 2, 3: 3, 4: 1}  # StorePanel in baseitems.2da: the page on which such a thing lies
WIDE = 10  # fields of a page
USUAL = {"MarkUp": 150, "MarkDown": 35, "BlackMarket": 0, "BM_MarkDown": 25, "IdentifyPrice": 100, "MaxBuyPrice": -1, "StoreGold": -1}  # as in the shops that the game brings along
RESTRICTED = 97869  # the struct of one kind of thing in WillOnlyBuy and WillNotBuy


def sizes(table):
    """{row of baseitems.2da: (its page, how many fields wide, how many high)}"""
    at = [table.column(name) for name in ("StorePanel", "InvSlotWidth", "InvSlotHeight")]
    whole = lambda cell, usual: int(cell) if str(cell or "").isdigit() else usual
    return {n: (OF_PANEL.get(whole(row[at[0]], 4), 1), min(WIDE, max(1, whole(row[at[1]], 1))), max(1, whole(row[at[2]], 1))) for n, row in enumerate(table.rows)}


def laid(rows, size):
    """rows: [(code, its row in baseitems.2da, whether it never runs out)] -> {page: [(code, x, y, never)]}: each at the first place where it fits, from the top left on"""
    taken, out = collections.defaultdict(set), {page: [] for page in PAGES}
    first = collections.Counter()  # above it no field is free
    for code, kind, never in rows:
        page, wide, high = size.get(kind, (1, 1, 1))
        there, y = taken[page], first[page]
        while True:
            x = next((x for x in range(WIDE - wide + 1) if not any((x + a, y + b) in there for a in range(wide) for b in range(high))), None)
            if x is not None:
                break
            y += 1
        there |= {(x + a, y + b) for a in range(wide) for b in range(high)}
        while all((x, first[page]) in there for x in range(WIDE)):
            first[page] += 1
        out[page].append((code, x, y, never))
    return out


def pages(those, known=None):
    """The StoreList of a file. known: these are things in a store that stands somewhere, so each of them is said to be known: many of the game's own would be "unidentified" to whoever wants to buy them"""
    entry = lambda n, code, x, y, never: gff.Struct(n, InventoryRes=gff.ResRef(code), Repos_PosX=gff.Word(x), Repos_Posy=gff.Word(y), **({"Infinite": gff.Byte(1)} if never else {}), **({"Identified": gff.Byte(1)} if known else {}))
    return gff.List([gff.Struct(page, **({"ItemList": gff.List([entry(n, *row) for n, row in enumerate(those[page])])} if those[page] else {})) for page in PAGES])


def code_of(one):
    """The blueprint of a thing in a store"""
    return str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower()


def there(store):
    """What lies in a store -> {code: how many, 0 if it never runs out}"""
    those = [one for page in store.get("StoreList") or () for one in page.get("ItemList") or () if code_of(one)]
    endless = {code_of(one) for one in those if int(one.get("Infinite", 0))}
    return {code: 0 if code in endless else many for code, many in collections.Counter(map(code_of, those)).items()}


def terms(store):
    """What a store asks and pays, as numbers"""
    return {name: int(store.get(name, usual)) for name, usual in USUAL.items()}


def restricted(kinds):
    return gff.List([gff.Struct(RESTRICTED, BaseItem=gff.Int(kind)) for kind in sorted(kinds)])


def fields(title, code, tag, terms, only=None, never=None):
    """What the blueprint and the store in an area have in common"""
    number = {name: (gff.Byte if name == "BlackMarket" else gff.Int)(value) for name, value in terms.items()}
    return {"ResRef": gff.ResRef(code), "LocName": text(title), "Tag": gff.CExoString(tag), **number, "OnOpenStore": gff.ResRef(""), "OnStoreClosed": gff.ResRef(""),
            "WillNotBuy": restricted(never or ()), "WillOnlyBuy": restricted(only or ())}


def blueprint(common, those, said):
    """The .utm. said: the user's words, for its comment"""
    return packed(gff.Struct(0xFFFFFFFF, **common, StoreList=pages(those), ID=gff.Byte(5), Comment=gff.CExoString(said)), FileMagic(b"UTM "))


def standing(common, those, x, y, z, turn=(0.0, 1.0)):
    """The same as it stands in an area, for its StoreList"""
    return gff.Struct(11, **common, XPosition=gff.Float(x), YPosition=gff.Float(y), ZPosition=gff.Float(z), XOrientation=gff.Float(turn[0]), YOrientation=gff.Float(turn[1]), StoreList=pages(those, True))


def put_back(store, entries):
    """Things that somebody put into a store by hand stay as they were, only their place on the page is a new one. entries: {code: [as they lay there]}"""
    left = {code: list(some) for code, some in entries.items()}
    for page in store["StoreList"]:
        for n, one in enumerate(page.get("ItemList") or ()):
            if some := left.get(str(one["InventoryRes"]).lower()):
                old = some.pop(0)
                page["ItemList"][n] = gff.Struct(n, **{**old, "Repos_PosX": one["Repos_PosX"], "Repos_Posy": one["Repos_Posy"]})
