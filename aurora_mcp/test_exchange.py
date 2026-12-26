"""Tests of working together: two people change the same module at once, and after both have taken in the other's work both have the same, and nothing is lost. Without the game"""
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import dialogs
import exchange
import merging
from creatures import text
from exchange import HAK, WORDS
from module_check import load_gff
from test_takeover import USUAL, compiled, file, sides, standing

LOOKS = HAK + "placeables.2da"
STORIES = 5, 9, 10, 13  # of 200 random ones those that notice each fault that the others have found


def talk(*lines):
    return dialogs.written(dialogs.understood([*lines])[0])


def said(words, *replies, **more):
    return {"text": words, "replies": [*replies], **more}


def begun():
    """The module that both begin with"""
    thing = lambda tag, x, **more: standing(tag, TemplateResRef=gff.ResRef(tag.lower()), X=gff.Float(x), Y=gff.Float(5), Z=gff.Float(0), **more)
    return {
        "module.ifo": file("IFO", Mod_ID=gff.VOID(b"\x07" * 16), Mod_Name=text("The Mill"), Mod_Area_list=gff.List([gff.Struct(6, Area_Name=gff.ResRef("mill"))]), Mod_Entry_Area=gff.ResRef("mill")),
        "repute.fac": sides(*USUAL),
        "module.jrl": file("JRL", Categories=gff.List([gff.Struct(0, Tag=gff.CExoString("mill"), Name=text("The broken mill"), EntryList=gff.List([]))])),
        "mill.are": file("ARE", Name=text("Old Mill"), Tag=gff.CExoString("mill"), Tileset=gff.ResRef("ttx01"), Width=gff.Int(2), Height=gff.Int(1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(n)) for n in (3, 4)])),
        "mill.git": file("GIT", **{"Placeable List": gff.List([thing("CHEST", 3, Locked=gff.Byte(0)), thing("BENCH", 9)])}),
        "bob.utc": file("UTC", FirstName=text("Bob"), TemplateResRef=gff.ResRef("bob"), Tag=gff.CExoString("BOB"), Conversation=gff.ResRef("bob"), HitPoints=gff.Short(5), Str=gff.Byte(10)),
        "bob.dlg": talk(said("Hello", said("A bed?", said("Two gold.")), said("Bye"))),
        "mill_go.nss": b"void main()\r\n{\r\n    int a = 1;\r\n    int b = 2;\r\n    int c = 3;\r\n}", "mill_go.ncs": compiled("one"),
    }


def changed(files, name, change):
    fields, kind = load_gff(files[name])
    change(fields)
    from module_check import packed
    files[name] = packed(fields, kind)


class Person:
    """Somebody with a copy of the module on a computer of their own"""
    def __init__(self, home, name):
        self.name, self.files, self.home = name, begun(), Path(home) / name
        self.log().note(self.files)
        self.count = 0
        log = self.log()
        log.first = {*self.files}
        log.note(self.files)
        log.save()

    def log(self):
        return exchange.History(self.home / "history")

    def state(self):
        info = load_gff(self.files["module.ifo"])[0]
        return exchange.State({**self.files}, bytes(info["Mod_ID"]).hex(), "The Mill", ["my_things"], [], {key[len(HAK):]: "my_things" for key in self.files if key.startswith(HAK)})

    def gives(self, *names):
        self.count += 1
        state, path = self.state(), self.home / f"{self.count}.zip"
        exchange.write(path, state, self.log(), exchange.part(state, names) if names else state.items, not names, self.name)
        return exchange.read(path)

    def takes(self, pack, choose=None):
        log = self.log()
        log.note(self.state().items)
        came = exchange.Join(self.state(), log, pack, choose).taken()
        self.files = {key: data for key, data in {**self.files, **came.items}.items() if key not in came.gone}  # as sharing.take_in does it
        log.taken(came, self.files)
        return came


def rows(**more):
    return json.dumps({"columns": [], "rows": {number.lstrip("n"): {"label": label, "modelname": label.lower()} for number, label in more.items()}}).encode()


def make(one, what, who, at=1):
    """Something new and what belongs to it. Whoever makes it, it has the same name and takes the same number"""
    files, name, look = one.files, text(who), dict(XPosition=gff.Float(at), YPosition=gff.Float(2))
    put = lambda part, thing: changed(files, "mill.git", lambda it: it.update({part: gff.List([*it.get(part, ()), thing])}))
    if what == "guard":  # has something to say, and stands in the mill
        files |= {"guard.utc": file("UTC", FirstName=name, TemplateResRef=gff.ResRef("guard"), Conversation=gff.ResRef("guard")), "guard.dlg": talk(said(f"I am {who}"))}
        put("Creature List", standing(who, TemplateResRef=gff.ResRef("guard"), **look))
    elif what == "seat":  # its look is a row of a table
        table = json.loads(files.get(LOOKS, rows()))
        table["rows"][number := str(max([15099, *map(int, table["rows"])]) + 1)] = {"label": who}
        files |= {LOOKS: json.dumps(table).encode(), "seat.utp": file("UTP", LocName=name, TemplateResRef=gff.ResRef("seat"), Appearance=gff.Dword(int(number)))}
    elif what == "yard":  # a door leads there
        tag = "WP_IN" if not any(str(door["LinkedTo"]).lower() == "wp_in" for door in load_gff(files["mill.git"])[0].get("Door List", ())) else f"WP_{who}"
        files |= {"yard.are": file("ARE", Name=name), "yard.git": file("GIT", WaypointList=gff.List([standing(tag, XPosition=gff.Float(3), YPosition=gff.Float(3))]))}
        put("Door List", standing(who, LinkedTo=gff.CExoString(tag), X=gff.Float(at), Y=gff.Float(9)))
    elif what == "group":  # somebody belongs to it
        number = len(load_gff(files["repute.fac"])[0]["FactionList"])
        changed(files, "repute.fac", lambda it: it["FactionList"].append(gff.Struct(number, FactionName=gff.CExoString(who), FactionParentID=gff.Dword(0xFFFFFFFF), FactionGlobal=gff.Word(0))))
        files["member.utc"] = file("UTC", FirstName=name, TemplateResRef=gff.ResRef("member"), FactionID=gff.Word(number))
    else:  # what stands in it is a text of the module
        texts = json.loads(files.get(WORDS, b"{}"))
        texts[number := str(max([16777216, *map(int, texts)]) + 1)] = f"By {who}"
        files |= {WORDS: json.dumps(texts).encode(), "book.uti": file("UTI", LocalizedName=name, TemplateResRef=gff.ResRef("book"), DescIdentified=gff.CExoLocString(gff.Dword(int(number)), {}))}


def there(one):
    """[who made it] of all that somebody has, where it still goes with what belongs to it. If it doesn't: "guard7.utc of Ben: ..." """
    files, out = one.files, []
    each = lambda kind: [(key, load_gff(data)[0]) for key, data in sorted(files.items()) if key.endswith(kind)]
    table, texts = {int(n): row["label"] for n, row in json.loads(files.get(LOOKS, rows()))["rows"].items()}, json.loads(files.get(WORDS, b"{}"))
    groups, mill = [str(group["FactionName"]) for group in load_gff(files["repute.fac"])[0]["FactionList"]], load_gff(files["mill.git"])[0]
    def tell(key, who, belongs):
        out.append(who if belongs == who else f"{key} of {who}: {belongs}")
    for key, it in each(".utc"):
        if key != "bob.utc":
            who = str(it["FirstName"])
            tell(key, who, dialogs.lines_in(files[f"{it['Conversation']}.dlg"])[0]["text"].removeprefix("I am ") if "Conversation" in it else groups[int(it["FactionID"])])
    for key, it in each(".utp"):
        tell(key, str(it["LocName"]), table.get(int(it["Appearance"])))
    for key, it in each(".uti"):
        tell(key, str(it["LocalizedName"]), texts.get(str(it["DescIdentified"].strref), "").removeprefix("By "))
    ways = {}
    for key, it in each(".git"):
        for way in it.get("WaypointList", ()):
            ways.setdefault(str(way["Tag"]).lower(), []).append(str(load_gff(files[f"{key[:-4]}.are"])[0]["Name"]))
    for door in mill.get("Door List", ()):
        tell("door", str(door["Tag"]), ",".join(ways.get(str(door["LinkedTo"]).lower(), ())))
    out += [f"{guard['Tag']} stands there as {name}" for guard in mill.get("Creature List", ()) if (name := str(load_gff(files[f"{guard['TemplateResRef']}.utc"])[0]["FirstName"])) != str(guard["Tag"])]
    return sorted(out) + [f"a group without a name: {groups}"] * ("" in groups)


class Together(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.anna, self.ben = Person(folder.name, "Anna"), Person(folder.name, "Ben")

    def assertSame(self):
        self.assertEqual({*self.anna.files}, {*self.ben.files})
        for key, data in self.anna.files.items():
            self.assertEqual(exchange.mark_of(key, data), exchange.mark_of(key, self.ben.files[key]), key)

    def at_once(self, **choose):
        """Both hand over what they have, and then each takes in what the other has given"""
        one, other = self.anna.gives(), self.ben.gives()
        return self.anna.takes(other, choose.get("anna")), self.ben.takes(one, choose.get("ben"))

    def test_both_change_the_same_module_at_once_and_have_the_same_afterwards(self):
        a, b = self.anna.files, self.ben.files
        changed(a, "mill.git", lambda it: it["Placeable List"][0].update(Locked=gff.Byte(1)))
        changed(a, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9)))
        changed(a, "mill.are", lambda it: it["Tile_List"][0].update(Tile_ID=gff.Int(7)))
        changed(a, "module.jrl", lambda it: it["Categories"].append(gff.Struct(1, Tag=gff.CExoString("rats"), Name=text("Rats"))))
        a["bob.dlg"] = talk(said("Hello there", said("A bed?", said("Two gold.")), said("Bye")))
        a["mill_go.nss"] = a["mill_go.nss"].replace(b"a = 1", b"a = 10")
        a |= {"yard.are": file("ARE", Name=text("Yard"), Tileset=gff.ResRef("ttx01")), "yard.git": file("GIT")}
        changed(b, "mill.git", lambda it: (it["Placeable List"][0].update(X=gff.Float(4)), it["Placeable List"].append(standing("LAMP", X=gff.Float(1), Y=gff.Float(1)))))
        changed(b, "bob.utc", lambda it: it.update(Str=gff.Byte(16)))
        changed(b, "mill.are", lambda it: it["Tile_List"][1].update(Tile_ID=gff.Int(8)))
        changed(b, "module.jrl", lambda it: it["Categories"].append(gff.Struct(1, Tag=gff.CExoString("ghost"), Name=text("Ghost"))))
        b["bob.dlg"] = talk(said("Hello", said("A bed?", said("Two gold.")), said("Bye"), said("News?", said("None."))))
        b["mill_go.nss"] = b["mill_go.nss"].replace(b"c = 3", b"c = 30")
        b |= {"cave.are": file("ARE", Name=text("Cave"), Tileset=gff.ResRef("ttx01")), "cave.git": file("GIT")}
        came, _ = self.at_once()
        self.assertEqual(came.clashes, [])
        self.assertSame()
        there = self.anna.files
        chest, _, lamp = load_gff(there["mill.git"])[0]["Placeable List"]
        self.assertEqual((int(chest["Locked"]), float(chest["X"]), str(lamp["Tag"])), (1, 4.0, "LAMP"))
        self.assertEqual([int(one["Tile_ID"]) for one in load_gff(there["mill.are"])[0]["Tile_List"]], [7, 8])
        bob = load_gff(there["bob.utc"])[0]
        self.assertEqual((int(bob["HitPoints"]), int(bob["Str"])), (9, 16))
        self.assertEqual([one["text"] for one in dialogs.every(dialogs.lines_in(there["bob.dlg"]))], ["Hello there", "A bed?", "Two gold.", "Bye", "News?", "None."])
        self.assertTrue(b"a = 10" in there["mill_go.nss"] and b"c = 30" in there["mill_go.nss"])
        self.assertEqual((came.loose, "mill_go.ncs" in there), (["mill_go"], False))
        self.assertEqual({str(one["Tag"]) for one in load_gff(there["module.jrl"])[0]["Categories"]}, {"mill", "rats", "ghost"})
        self.assertEqual({str(one["Area_Name"]) for one in load_gff(there["module.ifo"])[0]["Mod_Area_list"]}, {"mill", "yard", "cave"})
        self.anna.files["module.ifo"] += b"\0"  # the toolset writes the same in other bytes
        came, other = self.at_once()  # and once more: nothing is left to do
        self.assertEqual((came.items, came.news, other.items, other.news), ({}, [], {}, []))

    def test_the_same_number_and_the_same_name_for_different_things(self):
        a, b = self.anna.files, self.ben.files
        look = lambda number: file("UTP", LocName=text("Box"), TemplateResRef=gff.ResRef("box"), Appearance=gff.Dword(number))
        person = lambda name, side: file("UTC", FirstName=text(name), TemplateResRef=gff.ResRef("guard"), FactionID=gff.Word(side))
        a |= {LOOKS: rows(n15100="Throne"), "throne.utp": look(15100), "guard.utc": person("Aldo", 5), "repute.fac": sides(*USUAL, ("Millers", 4))}
        b |= {LOOKS: rows(n15100="Altar", n15101="Throne"), "altar.utp": look(15100), "guard.utc": person("Berta", 5), "repute.fac": sides(*USUAL, ("Bandits", 1))}
        changed(a, "mill.git", lambda it: it.update({"Creature List": gff.List([standing("GUARD", TemplateResRef=gff.ResRef("guard"), FactionID=gff.Word(5))])}))
        a[WORDS], b[WORDS] = (json.dumps({"16777217": words}).encode() for words in ("Mill rat", "Cave bear"))
        changed(b, "altar.utp", lambda it: it.update(Description=gff.CExoLocString(gff.Dword(16777217), {})))
        came, other = self.at_once()
        self.assertEqual((came.clashes, other.clashes), ([], []))
        self.assertSame()
        there = self.anna.files
        table = {int(n): row["label"] for n, row in json.loads(there[LOOKS])["rows"].items()}
        self.assertEqual(sorted(table.values()), ["Altar", "Throne"])
        self.assertEqual([table[int(load_gff(there[name])[0]["Appearance"])] for name in ("throne.utp", "altar.utp")], ["Throne", "Altar"])
        guards = {str(load_gff(data)[0]["FirstName"]): (key[:-4], int(load_gff(data)[0].get("FactionID", 0))) for key, data in there.items() if key.endswith(".utc")}
        self.assertEqual({*guards}, {"Bob", "Aldo", "Berta"})
        group = [str(one["FactionName"]) for one in load_gff(there["repute.fac"])[0]["FactionList"]]
        self.assertEqual((group[guards["Aldo"][1]], group[guards["Berta"][1]], len(group)), ("Millers", "Bandits", len(USUAL) + 2))
        stands = load_gff(there["mill.git"])[0]["Creature List"][0]
        self.assertEqual((str(stands["TemplateResRef"]), int(stands["FactionID"])), guards["Aldo"])  # whoever stands somewhere goes along
        self.assertEqual(json.loads(there[WORDS])[str(load_gff(there["altar.utp"])[0]["Description"].strref)], "Cave bear")
        self.assertTrue(came.said and any("guard" in one for one in came.said))
        came, other = self.at_once()
        self.assertEqual((came.items, other.items), ({}, {}))

    def test_one_after_the_other_it_comes_to_the_same(self):
        person = lambda name: file("UTC", FirstName=text(name), TemplateResRef=gff.ResRef("guard"), Conversation=gff.ResRef("guard"))
        for names in (("Aldo", "Berta"), ("Berta", "Aldo"), ("Carl", "Dora")):
            with self.subTest(names):
                self.setUp()
                for one, name in zip((self.anna, self.ben), names):
                    one.files |= {"guard.utc": person(name), "guard.dlg": talk(said(f"I am {name}")), LOOKS: rows(n15100=name)}
                self.anna.takes(self.ben.gives())
                came = self.ben.takes(self.anna.gives())
                self.assertEqual(came.clashes, [])
                self.assertSame()
                self.assertEqual(len([key for key in self.ben.files if key.endswith(".utc")]), 3)
                self.assertEqual((self.anna.takes(self.ben.gives()).items, self.ben.takes(self.anna.gives()).items), ({}, {}))

    def test_the_next_evening_counts_from_the_last_one(self):
        """Both have worked on Bob and have the same now. If one of them changes the same field once more, that is no question"""
        for hits, strength in ((9, 16), (12, 18), (15, 20)):
            changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(hits)))
            changed(self.ben.files, "bob.utc", lambda it: it.update(Str=gff.Byte(strength)))
            came, other = self.at_once()
            self.assertEqual((came.clashes, other.clashes), ([], []))
            self.assertSame()
            bob = load_gff(self.anna.files["bob.utc"])[0]
            self.assertEqual((int(bob["HitPoints"]), int(bob["Str"])), (hits, strength))

    def three(self):
        """Anna, Ben and Cleo have each made a guard, a seat and a yard, all with the same names and numbers"""
        self.cleo = Person(self.anna.home.parent, "Cleo")
        people = self.anna, self.ben, self.cleo
        for n, one in enumerate(people):
            for what in ("guard", "seat", "yard"):
                make(one, what, f"{one.name}'s {what}", n + 1)
        return people

    def evening(self, people):
        """Each hands over all, and takes in the packs of the others, everybody in another order"""
        packs = [one.gives() for one in people]
        return [one.takes(packs[(n + more) % len(people)]) for n, one in enumerate(people) for more in range(1, len(people))]

    def differ(self, people):
        """The files that aren't the same for all of them"""
        return sorted({key for one in people for key in (*people[0].files, *one.files) if len({exchange.mark_of(key, who.files[key]) if key in who.files else "" for who in (people[0], one)}) > 1})

    def assertAllThere(self, people, made=None):
        """Everybody has what all of them have made, and each thing goes with what belongs to it"""
        for one in people:
            self.assertEqual(there(one), sorted((f"{who.name}'s {what}" for who in people for what in ("guard", "seat", "yard")) if made is None else made), one.name)

    def test_three_of_them_come_to_the_same(self):
        """Whoever comes first gives a third thing its name. If that depends on the order, two of them have the same two guards the other way round, and the next evening there are five"""
        people = self.three()
        self.assertEqual([came.clashes for came in self.evening(people)], [[]] * 6)
        self.assertAllThere(people)
        self.assertEqual([key for key in self.differ(people) if key not in (LOOKS, "module.ifo") and not key.endswith(".utp")], [])  # the numbers of rows and the order of the areas settle the next time
        self.assertEqual([came.clashes for came in self.evening(people)], [[]] * 6)
        self.assertAllThere(people)
        self.assertEqual(self.differ(people), [])
        self.assertEqual([came.items for came in self.evening(people)], [{}] * 6)

    def test_the_same_thing_under_two_names(self):
        """As it was before the names depended on the thing: Cleo has two of them the other way round, and a third one changes hers meanwhile"""
        people = self.three()
        with mock.patch.object(exchange.takeover, "free", lambda stem, taken, *more, real=exchange.takeover.free, **_: real(stem, taken)):
            self.evening(people)
        names = [{str(load_gff(data)[0]["FirstName"]): key for key, data in one.files.items() if key.endswith(".utc")} for one in people]
        self.assertGreater(len({tuple(sorted(one.items())) for one in names}), 1)  # else this test shows nothing
        changed(self.cleo.files, names[2]["Anna's guard"], lambda it: it.update(HitPoints=gff.Short(33)))
        for _ in range(2):
            self.assertEqual([came.clashes for came in self.evening(people)], [[]] * 6)
        self.assertAllThere(people)
        self.assertEqual(self.differ(people), [])
        self.assertEqual([int(load_gff(data)[0].get("HitPoints", 0)) for one in people for data in one.files.values() if data[:4] == b"UTC " and str(load_gff(data)[0]["FirstName"]) == "Anna's guard"], [33] * 3)

    def test_whatever_they_do(self):
        """Evenings of two to four people. Each makes things that have the names and numbers of the others' things, gives a seat another light or somebody other hit points, hands over all or a part, and takes in
        what the others have given in any order, or forgets one. Nobody is asked, nothing is lost or mixed up, and in the end all have the same"""
        for seed in STORIES:
            with self.subTest(seed):
                self.setUp()
                rnd, made, lit, hurt = random.Random(seed), [], {}, {}
                people = [self.anna, self.ben, *(Person(self.anna.home.parent, name) for name in ("Cleo", "Dora")[:rnd.randint(0, 2)])]
                for evening in range((busy := rnd.randint(1, 3)) + 4):
                    last = evening >= busy  # nobody makes anything more. The numbers of rows and the order of lists settle after some evenings
                    for one in people if not last else ():
                        for what in rnd.sample(("guard", "seat", "yard", "group", "book"), rnd.randint(0, 3)):
                            if not any(key.startswith((what, "member")[what == "group"] + ".") for key in one.files):
                                make(one, what, who := f"{one.name} {evening} {what}", rnd.randint(1, 90))
                                made.append(who)
                        table = json.loads(one.files.get(LOOKS, rows()))
                        if dark := [row for row in table["rows"].values() if row["label"] not in lit][:rnd.randint(0, 1)]:
                            dark[0]["lightcolor"] = lit[dark[0]["label"]] = str(rnd.randint(1, 30))
                            one.files[LOOKS] = json.dumps(table).encode()
                        for key in [key for key, data in one.files.items() if key.endswith(".utc") and str(load_gff(data)[0]["FirstName"]) not in hurt][:rnd.randint(0, 1)]:
                            changed(one.files, key, lambda it: it.update(HitPoints=gff.Short(hurt.setdefault(str(it["FirstName"]), rnd.randint(2, 200)))))
                    part = lambda one: rnd.sample(sorted({key[:-4] for key in one.files if key.endswith((".utc", ".utp", ".are"))}), 1) if not last and rnd.random() < .3 else ()
                    packs = [one.gives(*part(one)) for one in people]
                    for one in people:
                        others = rnd.sample([pack for pack in packs if pack.about["by"] != one.name], len(people) - 1)
                        for pack in others[:-1] if not last and rnd.random() < .25 else others:
                            self.assertEqual(one.takes(pack).clashes, [])
                self.assertAllThere(people, made)
                self.assertEqual(self.differ(people), [])
                self.assertEqual({row["label"]: row["lightcolor"] for row in json.loads(people[0].files.get(LOOKS, rows()))["rows"].values() if "lightcolor" in row}, lit)
                people_ = {str(it["FirstName"]): int(it.get("HitPoints", 0)) for it in (load_gff(data)[0] for key, data in people[0].files.items() if key.endswith(".utc"))}
                self.assertEqual({who: people_[who] for who in hurt}, hurt)

    def test_the_very_same_row_twice_stays_two(self):
        self.anna.files[LOOKS], self.ben.files[LOOKS] = rows(n15100="Altar", n15101="Throne", n15102="Throne"), rows(n15100="Throne", n15101="Throne")
        self.at_once()
        self.assertSame()
        self.assertEqual(sorted(row["label"] for row in json.loads(self.anna.files[LOOKS])["rows"].values()), ["Altar", "Throne", "Throne"])

    def test_what_both_changed_is_a_question_and_the_answer_counts_for_both(self):
        changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9), Str=gff.Byte(12)))
        changed(self.ben.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(20)))
        pack = self.ben.gives()
        came = self.anna.takes(pack, lambda key, clash: merging.THEIRS)
        (key, clash), = came.clashes
        self.assertEqual((key, clash.what, int(clash.mine), int(clash.theirs)), ("bob.utc", "HitPoints", 9, 20))
        other = self.ben.takes(self.anna.gives())
        self.assertEqual(other.clashes, [])  # nobody is asked twice
        self.assertSame()
        self.assertEqual([int(load_gff(self.ben.files["bob.utc"])[0][name]) for name in ("HitPoints", "Str")], [20, 12])

    def test_undecided_ours_stays(self):
        changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9)))
        changed(self.ben.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(20)))
        for field in ("Str", "Str", "Dex"):  # the question comes again with the same pack and with the next one, for nobody has answered it
            changed(self.ben.files, "bob.utc", lambda it: it.update({field: gff.Byte(12)}))
            new = field not in load_gff(self.anna.files["bob.utc"])[0] or int(load_gff(self.anna.files["bob.utc"])[0][field]) != 12
            came = self.anna.takes(self.ben.gives())
            self.assertEqual([(clash.what, clash.mine, clash.theirs) for _, clash in came.clashes], [("HitPoints", 9, 20)])
            self.assertEqual((int(load_gff(self.anna.files["bob.utc"])[0]["HitPoints"]), [*came.items]), (9, ["bob.utc"] * new))
        self.anna.takes(self.ben.gives(), lambda key, clash: exchange.THEIRS)
        self.assertEqual((int(load_gff(self.anna.files["bob.utc"])[0]["HitPoints"]), self.anna.takes(self.ben.gives()).clashes), (20, []))

    def test_what_is_taken_away(self):
        """What the other has taken away goes, but not what I have worked on meanwhile, and not because a part of a module doesn't mention it"""
        self.ben.files.pop("bob.dlg")
        self.anna.takes(self.ben.gives("Old Mill"))
        self.assertIn("bob.dlg", self.anna.files)
        came = self.anna.takes(self.ben.gives())
        self.assertEqual((came.gone, "bob.dlg" in self.anna.files), (["bob.dlg"], False))
        self.ben.files.pop("bob.utc")
        changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9)))
        came = self.anna.takes(self.ben.gives())
        self.assertEqual((came.gone, [clash.what for _, clash in came.clashes]), ([], ["gone on one side, changed on the other"]))
        self.assertIn("bob.utc", self.anna.files)

    def test_a_part_brings_what_belongs_to_it_and_leaves_the_rest(self):
        b = self.ben.files
        b |= {LOOKS: rows(n15100="Throne", n15101="Altar"), HAK + "throne.mdl": b"newmodel throne\nbitmap gold01\n", HAK + "gold01.tga": b"gold", HAK + "other.tga": b"other",
              "throne.utp": file("UTP", LocName=text("Throne"), TemplateResRef=gff.ResRef("throne"), Appearance=gff.Dword(15100))}
        changed(b, "mill.git", lambda it: it["Placeable List"].append(standing("THRONE", TemplateResRef=gff.ResRef("throne"), Appearance=gff.Dword(15100), X=gff.Float(1), Y=gff.Float(2))))
        changed(b, "bob.utc", lambda it: it.update(Str=gff.Byte(3)))
        pack = self.ben.gives("Old Mill")
        self.assertEqual({*pack.items} - {"repute.fac"}, {"mill.are", "mill.git", "throne.utp", LOOKS, HAK + "throne.mdl", HAK + "gold01.tga"})
        self.assertEqual([*json.loads(pack.items[LOOKS])["rows"]], ["15100"])
        before = self.anna.files["bob.utc"]
        self.anna.takes(pack)
        self.assertEqual((self.anna.files["bob.utc"], len(load_gff(self.anna.files["mill.git"])[0]["Placeable List"])), (before, 3))
        self.anna.takes(self.ben.gives())
        self.assertSame()

    def test_a_way_leads_where_it_led(self):
        """Both made a door that leads to a new waypoint, and both called it WP_IN"""
        for one, area in ((self.anna, "yard"), (self.ben, "cave")):
            one.files |= {f"{area}.are": file("ARE", Name=text(area)), f"{area}.git": file("GIT", WaypointList=gff.List([standing("WP_IN", XPosition=gff.Float(3), YPosition=gff.Float(3))]))}
            changed(one.files, "mill.git", lambda it: it.update({"Door List": gff.List([*it.get("Door List", ()), standing(f"to_{area}", LinkedTo=gff.CExoString("WP_IN"), X=gff.Float(len(area)), Y=gff.Float(ord(area[0])))])}))
        came, _ = self.at_once()
        self.assertSame()
        there = self.anna.files
        led = {str(one["Tag"]): str(one["LinkedTo"]).lower() for one in load_gff(there["mill.git"])[0]["Door List"]}
        self.assertEqual(led, {f"to_{area}": str(load_gff(there[f"{area}.git"])[0]["WaypointList"][0]["Tag"]).lower() for area in ("yard", "cave")})
        self.assertEqual(len({*led.values()}), 2)
        came, other = self.at_once()
        self.assertEqual((came.items, other.items), ({}, {}))

    def test_a_door_to_a_place_that_comes_later(self):
        """Ben hands over the mill alone, and its new door leads to his yard. Anna has a yard too, with the same tag: the door must not lead there, but to his as soon as it has come"""
        make(self.anna, "yard", "Anna's yard"), make(self.ben, "yard", "Ben's yard", 5)
        self.assertEqual(exchange.leads_out(exchange.part(self.ben.state(), ["Old Mill"]), self.ben.state()), [("mill", "Ben's yard at 5, 9", "yard")])
        self.anna.takes(self.ben.gives("Old Mill"))
        self.assertEqual(there(self.anna), ["Anna's yard", "door of Ben's yard: "])
        self.assertEqual(self.anna.takes(self.ben.gives()).clashes, [])
        self.ben.takes(self.anna.gives())
        self.assertAllThere((self.anna, self.ben), ["Anna's yard", "Ben's yard"])
        self.assertSame()

    def test_nobody_knows_how_it_began(self):
        """Without an earlier version an area that both have is still one area, and not two with the same name"""
        changed(self.anna.files, "mill.git", lambda it: it["Placeable List"].append(standing("LAMP", X=gff.Float(1), Y=gff.Float(1))))
        for one in (self.anna, self.ben):
            log = one.log()
            log.marks, log.first = {}, set()
            log.note(one.files)
            log.save()
        came = self.ben.takes(self.anna.gives())
        self.assertEqual([key for key in self.ben.files if key.endswith(".are")], ["mill.are"])
        self.assertEqual((came.clashes, len(load_gff(self.ben.files["mill.git"])[0]["Placeable List"])), ([], 3))

    def test_a_remark_of_the_builder_goes_along(self):
        notes = lambda *said: file("GIC", **{"Placeable List": gff.List([gff.Struct(9, Comment=gff.CExoString(one)) for one in said])})
        items = exchange.of_module({**self.anna.files, "Mill.gic": notes("", "from the inn")})
        self.assertEqual([str(one.get("Comment", "")) for one in load_gff(items["mill.git"])[0]["Placeable List"]], ["", "from the inn"])
        self.assertNotIn("mill.gic", items)

    def test_a_file_from_somebody_is_not_believed(self):
        import zipfile
        path = Path(self.anna.home) / "bad.zip"
        with zipfile.ZipFile(path, "w") as out:
            out.writestr("about.json", json.dumps({"format": 1}))
            out.writestr("now/../../evil.nss", "x")
            out.writestr("now/good.nss", "x")
        self.assertEqual([*exchange.read(path).items], ["good.nss"])
        for broken in ({"x": "y"}, None, {"format": 1, "marks": {"a.utc": 5}}, {"format": 1, "where": {"a.2da": ["x"]}}, {"format": 1, "things": {"a": {"1": "row"}}}, {"format": 1, "places": {"wp_in": ["there", "wp_in"]}}):
            with zipfile.ZipFile(path, "w") as out:
                if broken:
                    out.writestr("about.json", json.dumps(broken))
            with self.assertRaises(ValueError):
                exchange.read(path)


if __name__ == "__main__":
    unittest.main()
