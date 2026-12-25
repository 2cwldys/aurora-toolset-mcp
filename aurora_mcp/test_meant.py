"""Tests of what a call most likely means, as small local models write them: names the palette doesn't have or has several times, clothes among the settings, and conversations of
every shape. The cases are what a 9B model really sent while it built "a dining hall filled with the king and his loyal servants". Neither the game nor the toolset is needed."""
import io
import json
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff
from nwn.types import Gender, GenderedLanguage, Language

import creatures
import dialogs
import furniture
import jobs
import meant
import wanted
from module_check import load_gff

PALETTE = {
    "placeable": [("Furniture > Table", "plc_table_a"), ("Furniture > Table", "x0_table_b"), ("Containers > Barrel", "plc_barrel1"), ("Containers > Barrel", "plc_barrel2"), ("Containers > Chest 1", "plc_chest1"),
                  ("Furniture > Chair - Wood", "plc_chair"), ("Trades > Wagon, Empty", "plc_emptywagon"), ("Furniture > Candelabra", "plc_candelabra"), ("Outside > Campfire", "plc_campfr"), ("Outside > Statue", "plc_statue1")],
    "creature": [("Humans > Commoner, Male", "nw_commale"), ("Birds > Crow - Walking", "nw_crow"), ("Humans > House Guard", "nw_guard"), ("Module > Old Marta", "marta")],
    "door": [("Doors > Wooden Door", "nw_door_normal"), ("Doors > Metal Door", "nw_door_metal")], "waypoint": [("Waypoints > Waypoint", "nw_waypoint001")], "item": [("Weapons > Torch", "nw_it_torch001")]}


def rows(kind):
    return [{"path": path.split(" > "), "resref": code, "tab": "Standard"} for path, code in PALETTE.get(kind, ())]


def a_file(kind, **fields):
    out = io.BytesIO()
    gff.write(out, gff.Struct(0xFFFFFFFF, **fields), kind)
    return out.getvalue()


def somebody(name, tag, conversation="", **more):
    return dict(FirstName=creatures.text(name), LastName=creatures.text(""), Tag=gff.CExoString(tag), Conversation=gff.ResRef(conversation), **more)


def an_area(*people):
    """The .git of an area where these stand: (name, tag, blueprint, x, y)"""
    return a_file(b"GIT ", **{"Creature List": gff.List([gff.Struct(4, TemplateResRef=gff.ResRef(code), XPosition=gff.Float(x), YPosition=gff.Float(y), **somebody(name, tag)) for name, tag, code, x, y in people]),
                              "Placeable List": gff.List([])})


class Pretend(jobs.Jobs):
    """The jobs without a toolset: what they bring in stands in the files at once, and who is placed in the list placed"""
    def __init__(self, files=None, interior=True):
        self.kept, self.placed_here, self.set_there, self.in_front, self.renewed_there = dict(files or {}), [], [], 0, []
        tiles = types.SimpleNamespace(interior=interior, entries=[])
        driver = types.SimpleNamespace(desktop=None, half=None, check=types.SimpleNamespace(files=lambda: self.kept), areas=lambda: [name[:-4] for name in self.kept if name.endswith(".git")])
        super().__init__(driver, None, None)
        self.land, self.shown = lambda area: types.SimpleNamespace(set=tiles), lambda area: "Castle Dining Hall"
        self.odd, self.trouble = {}, {}

    blueprints = staticmethod(rows)

    def haks(self):
        return ()

    def area(self, name):
        return name

    def any_area(self):
        self.in_front += 1

    def saved(self):
        pass

    def bring_in(self, more=None):
        self.kept |= more or {}

    def renew(self, before, kind="creature"):
        self.renewed_there += before
        return [f"1 placed copy of {code} changed, too" for code in before]

    def properties(self, what, values, wears=()):
        self.set_there.append((what, values))

    def objects(self, area, kind):
        return []

    def place_one(self, area, thing):
        """Placing itself is tested in test_harness.py"""
        if why := self.trouble.get(thing["what"]):
            raise why
        x, y = (thing["x"], thing["y"]) if not thing.get("next_to") else (0, 0)
        self.placed_here.append((thing["kind"], thing["what"], thing.get("next_to") or (x, y)))
        return f"{thing['kind']} {thing['what']} at ({x:g}, {y:g}) m", lambda: "OK"


class Meant(unittest.TestCase):
    def setUp(self):
        import people
        for where, what, new in ((meant.tilebook, "find", lambda tiles, what: []), (people, "is_somebody", lambda words, *_: any(word in meant.words(words).split() for word in ("king", "servant", "jester", "crow")))):
            patch = mock.patch.object(where, what, new)
            patch.start()
            self.addCleanup(patch.stop)

    # ---- names -----------------------------------------------------------------------------------------
    def test_a_name_means_the_piece_that_suits(self):
        find = lambda what, inside=True: (row := meant.piece(rows("placeable"), what, "plain", inside, jobs.best)[0]) and row["resref"]
        self.assertEqual([find(what) for what in ("plc_chest1", "Statue", "Containers > Barrel", "Candelabra")], ["plc_chest1", "plc_statue1", "plc_barrel1", "plc_candelabra"])
        self.assertEqual([find("cart", False), find("a campfire", False), find("xyzzy")], ["plc_emptywagon", "plc_campfr", None])
        self.assertIn(find("Table"), ("plc_table_a", "x0_table_b"))
        for words, code in (("King", None), ("Crow", "nw_crow"), ("Marta", "marta")):  # "King" is no "Crow - Walking"
            self.assertEqual([row["resref"] for row in jobs.best(rows("creature"), [words], lambda row: row["path"])], [code] if code else [], words)

    def test_furniture_has_a_role_and_a_style(self):
        self.assertEqual([meant.role_of(what) for what in ("a long wooden table", "Long Table 2", "Throne", "a small barrel", "King")], ["long table", "long table", "throne", "barrel", ""])
        self.assertIn(meant.suited("a long table", "royal"), {code.partition("@")[0] for codes in furniture.ROLES["long table"].values() for code in codes})
        self.assertEqual([meant.suited(what, inside=False) for what in ("carts", "a wooden door", "way point", "nonsense")], ["plc_emptywagon", "nw_door_normal", "nw_waypoint001", ""])

    def test_a_title_becomes_a_file_name(self):
        self.assertEqual([meant.file_name(title) for title in ("King Nobleman of the North", "Señor Müller's Gruß", "  ", "bess")], ["king_nobleman_of", "senor_mullers_gr", "new", "bess"])
        self.assertEqual((meant.file_name("King", {"king"}), meant.file_name("King Nobleman of the North", {"king_nobleman_of"})), ("king2", "king_nobleman_o2"))

    def test_clothes_among_the_settings_are_worn(self):
        self.assertEqual(meant.worn({"Armor": "black plate", "Level": 5, "Tag": "KING"}), ({"Classes": 5, "Tag": "KING"}, ["black plate armor"]))
        self.assertEqual(meant.worn({"Clothes": "a purple robe with gold trim", "Head": "no helmet", "Name": "Harald"}, ["boots"]), ({"First Name": "Harald"}, ["boots", "a purple robe with gold trim", "no helmet"]))
        self.assertEqual(meant.worn({"Helmet": "none", "Left Hand": "Torch", "Shield": "oak", "Equipped Items": "red cloak, no belt", "Head": 12}), ({"Head": 12}, ["no helmet", "left hand: Torch", "oak shield", "red cloak", "no belt"]))

    # ---- placing -----------------------------------------------------------------------------------------
    def test_each_thing_is_sorted(self):
        work = Pretend({"hall.git": an_area()})
        out, lost, people = meant.Sorting(work, "hall").sort([{"what": "Barrel", "x": 1, "y": 2}, {"what": "King", "kind": "creature", "x": 3, "y": 4}, {"what": "House Guard", "x": 5, "y": 5}, {"what": "Table"}, {"x": 1},
                                                              {"what": "Wooden Door", "x": 1, "y": 1}, {"what": "Waypoint", "kind": "placeable", "x": 2, "y": 2}])
        self.assertEqual([(thing["kind"], thing["what"]) for _, thing in out], [("placeable", "plc_barrel1"), ("creature", "nw_guard"), ("door", "nw_door_normal"), ("waypoint", "nw_waypoint001")])
        self.assertEqual([asked["what"] for asked in people], ["King"])
        self.assertIn("furnish('Castle Dining Hall', 'Table')", lost[0][1])
        self.assertIn('no "what"', lost[1][1])
        self.assertIn("'Barrel': took Barrel (plc_barrel1). There are also: Barrel (plc_barrel2)", "\n".join(work.notes))

    def test_what_can_be_placed_is_placed_and_the_rest_is_named(self):
        work = Pretend({"hall.git": an_area()})
        work.trouble["plc_statue1"] = ValueError("(999, 5) m is outside hall, which is 40 x 40 m. Nothing was placed.")
        things = [{"what": "Barrel", "x": 1, "y": 2}, {"what": "Statue", "x": 999, "y": 5}, {"what": "Chair", "next_to": "Barrel"}, {"what": "King", "x": 3, "y": 4}]
        said = work.place("hall", things)
        self.assertEqual(work.placed_here, [("placeable", "plc_barrel1", (1, 2)), ("placeable", "plc_chair", "1, 2")])  # beside the barrel of the same call
        self.assertEqual([one["what"] for one in work.somebody], ["King"])
        text = "\n".join(said)
        self.assertIn("NOT PLACED: 'Statue'. (999, 5) m is outside hall, which is 40 x 40 m.", text)
        self.assertIn(f"All else is there. Call place again for these only, once put right: {json.dumps(things[1:2])}", text)
        # small models send all of it once more: what stands there is left alone
        work.trouble.clear()
        work.notes, again = [], [things[0], {**things[1], "x": 9}, things[2]]
        said = "\n".join(work.place("hall", again))
        self.assertEqual(work.placed_here[2:], [("placeable", "plc_statue1", (9, 5))])
        self.assertIn("Barrel stands there already, from the call before", said)
        self.assertNotIn("NOT PLACED", said)
        work.place("hall", things[:1])  # but the next call means what it says
        self.assertEqual(len(work.placed_here), 4)

    def test_if_nothing_can_be_placed_it_is_an_error(self):
        work = Pretend({"hall.git": an_area()})
        with self.assertRaisesRegex(ValueError, "Nothing was placed. 'Statue': It needs a place: x and y in meters, or next_to"):
            work.place("hall", [{"what": "Statue"}])
        work.trouble["plc_barrel1"] = RuntimeError("The toolset asks something.")
        with self.assertRaisesRegex(RuntimeError, r"Placed and saved: placeable plc_statue1 at \(1, 1\) m. Then: The toolset asks something."):
            work.place("hall", [{"what": "Statue", "x": 1, "y": 1}, {"what": "Barrel", "x": 2, "y": 1}])

    # ---- conversations --------------------------------------------------------------------------------------
    def texts(self, lines):
        return [line["text"] for line in dialogs.every(lines)]

    def test_lines_are_read_as_models_write_them(self):
        lines, said = dialogs.understood(["Hello!", "Go away."])  # only the first of them would ever be heard
        self.assertEqual((self.texts(lines), len(lines), len(said)), (["Hello!", "", "Go away."], 1, 1))
        lines, said = dialogs.understood([{"speaker": "King", "text": "Kneel!"}, {"speaker": "Player", "text": "No."}, {"speaker": "Player", "text": "Yes."}, {"speaker": "King", "text": "Good."}])
        self.assertEqual((lines[0]["text"], [reply["text"] for reply in lines[0]["replies"]], lines[0]["replies"][1]["replies"][0]["text"], said), ("Kneel!", ["No.", "Yes."], "Good.", []))
        lines, _ = dialogs.understood({"say": "Hi", "options": [{"player": "Bye", "next": "Bye bye.", "action": "au_give"}]})
        self.assertEqual((self.texts(lines), lines[0]["replies"][0]["do"]), (["Hi", "Bye", "Bye bye."], "au_give"))
        lines, said = dialogs.understood([{"text": "We met.", "if": "met"}, {"text": "Who are you?"}])
        self.assertEqual((len(lines), said), (2, []))  # these two are right as they are
        for lines, why in (([{"text": "Hi", "smell": "bad"}], "not smell"), ([], "at least one line"), ([{"if": "met"}], "An NPC line needs a text")):
            with self.assertRaisesRegex(ValueError, why):
                dialogs.understood(lines)

    def test_a_conversation_is_written_and_read_back(self):
        lines, _ = dialogs.understood([{"text": "We  met.", "if": "Met", "if_values": {"n": 1}}, {"text": "A bed?", "replies": [{"text": "Yes.", "do": "inn_rent", "do_values": {"gold": 5}, "replies": ["Sleep well."]}, "No."]}])
        data = dialogs.written(lines)
        self.assertEqual(dialogs.differs(lines, dialogs.lines_in(data)), [])
        root, kind = load_gff(data)
        self.assertEqual((bytes(kind)[:3], int(root["NumWords"]), [len(root[name]) for name in ("StartingList", "EntryList", "ReplyList")]), (b"DLG", 8, [2, 3, 2]))
        lines[1]["replies"][0]["text"] = "Farewell."
        self.assertRegex(dialogs.differs(lines, dialogs.lines_in(data))[0], "Farewell.*'Yes.'")
        self.assertEqual([dialogs.writable([dialogs.line_of(line)]) for line in ({"text": "Hi", "animation": "Greeting"}, {"text": "Hi", "animation": "Somersault"}, {"text": "Hi", "replies": [{"text": "x", "quest": "Q"}]})], [True, False, False])
        gestures = [int(load_gff(dialogs.written([dialogs.line_of({"text": "Ha!", "animation": name})]))[0]["EntryList"][0]["Animation"]) for name in ("Talk Laughing", "laugh", "Victory 2", "No Animation", "Bow")]
        self.assertEqual(gestures, [41, 41, 45, 88, 35])

    def test_what_somebody_says_is_taken_out_of_the_sentence(self):
        for sentence, rest, says in (("a guard with a spear next to the well who says hello", "a guard with a spear next to the well", ["Hello!"]), ("Old Bess: a fat innkeeper, says 'What shall it be?'", "Old Bess: a fat innkeeper", ["What shall it be?"]),
                                     ("a king who says 'Kneel, a bed and a chair are ready' next to the throne", "a king next to the throne", ["Kneel, a bed and a chair are ready."]),
                                     ("a servant saying “The soup, my lord.” and \"Careful, it's hot!\"", "a servant", ["The soup, my lord.", "Careful, it's hot!"]), ("a priest who says that the mine is closed, in white robes", "a priest, in white robes", ["The mine is closed."]),
                                     ("a man called \"Old Tom\" with a red beard", "a man called \"Old Tom\" with a red beard", []), ("a cook who shouts at everybody", "a cook who shouts at everybody", []),
                                     ("a guard who says nothing", "a guard who says nothing", []), ("a bard who says 'I'm the king's bard, aren't I?'", "a bard", ["I'm the king's bard, aren't I?"]), ("says 'Halt!'", "", ["Halt!"])):
            heard = []
            self.assertEqual(dialogs.taken(dialogs.spoken(sentence, heard), heard), (rest, says), sentence)

    def test_the_file_for_what_somebody_says(self):
        name, files = dialogs.file_for("Old Bess", ["Hello!"], {})
        self.assertEqual((name, list(files)), ("old_bess", ["old_bess.dlg"]))
        self.assertEqual(dialogs.file_for("Old Bess", ["Hello!"], files), ("old_bess", {}))  # the same once more
        self.assertEqual(dialogs.file_for("Old Bess", ["Bye."], files, now="old_bess")[0], "old_bess")  # hers alone, and nothing but such a line
        self.assertEqual(dialogs.file_for("Old Bess", ["Bye."], files, now="old_bess", shared=True)[0], "old_bess2")
        real = {"old_bess.dlg": dialogs.written(dialogs.understood([{"text": "Hi", "replies": ["A bed, please."]}])[0])}
        self.assertEqual(dialogs.file_for("Old Bess", ["Bye."], real, now="old_bess")[0], "old_bess2")  # a real conversation stays

    def test_a_conversation_goes_to_its_speaker(self):
        files = {"king.utc": a_file(b"UTC ", **somebody("King Harald", "KING")), "hall.git": an_area(("King Harald", "KING", "king", 5, 5), ("House Guard", "NW_GUARD", "nw_guard", 9, 5))}
        work = Pretend(files)
        said = "\n".join(work.conversation("The King's great Speech", [{"text": "Kneel!", "replies": ["No."]}], "king harald"))
        self.assertIn("OK: the conversation the_kings_great is saved, with all 2 lines as wanted", said)
        self.assertIn("It belongs to King Harald now", said)
        self.assertEqual((str(load_gff(work.kept["king.utc"])[0]["Conversation"]), work.renewed_there), ("the_kings_great", ["king"]))
        self.assertIn("says exactly that already", "\n".join(work.conversation("the_kings_great", [{"text": "Kneel!", "replies": ["No."]}], "KING")))
        said = "\n".join(work.conversation("the_kings_great", ["Stand up."], "House Guard"))  # another talk of this name stays, and he has no blueprint of his own
        self.assertIn("This one is called the_kings_great2", said)
        self.assertEqual(work.set_there, [("hall > NW_GUARD at 9, 5", {"Conversation": "the_kings_great2"})])
        said = "\n".join(work.conversation("marta", ["Hello."], "Marta"))
        self.assertIn("NOBODY HAS IT YET: nobody is called 'Marta'. There are: King Harald (tag KING) hall at 5, 5, House Guard (tag NW_GUARD) hall at 9, 5", said)

    def test_scripts_that_nobody_wrote_are_left_out(self):
        work = Pretend({"king.utc": a_file(b"UTC ", **somebody("King", "KING")), "met.ncs": b""})
        with mock.patch.object(jobs, "found_file", mock.Mock(side_effect=ValueError("not there"))):
            said = "\n".join(work.conversation("king", [{"text": "Again you.", "if": "met"}, {"text": "Kneel!", "do": "greeting", "replies": ["No."]}]))
        self.assertIn("There is no compiled script 'greeting', so the action of 'Kneel!' is left out", said)
        lines = dialogs.lines_in(work.kept["king.dlg"])
        self.assertEqual(([line["if"] for line in lines], lines[1]["do"]), (["met", ""], ""))
        self.assertIn("It belongs to King now", said)  # the only one of this name without a conversation


class Wanted(unittest.TestCase):
    """What a wish names, and what of it an area lacks"""
    def names(self, wish):
        return [(what, many) for what, _, many, _ in wanted.named(wish, rows("creature"), rows("placeable"))]

    def test_what_a_wish_names(self):
        for wish, names in (("a hall with the king and three servants", [("king", 1), ("servants", 3)]), ("two dwarves in a dwarven smithy with an anvil", [("dwarves", 2), ("anvil", 1)]),
                            ("a tavern called The Rusty Anvil, without guards", []), ("put a guard with a spear next to the barrel", [("guard", 1), ("barrel", 1)]),
                            ("the king's throne", [("throne", 1)]), ("a witch's hut", [("witch", 1)]), ("the tomb of a king, guarded by four crows", [("crows", 4)]),
                            ("I want to hear crows", []), ("make it dark and foggy", []), ("a black campfire-like glow", [])):
            self.assertEqual(self.names(wish), names, wish)
        self.assertEqual([wanted.one_of(w) for w in "guards wolves thieves fishermen priestess ladies witches boss dwarves".split()],
                         "guard wolf thief fisherman priestess lady witch boss dwarf".split())

    def test_what_the_game_has_ready(self):
        for said, has in (("a weathered logbook with strange marks on the pages", "books"), ("an old crow", ""), ("a dusty portrait of the keeper", "portrait"), ("a brass sextant", ""),
                          ("two chairs", "chairs"), ("a harpoon in a barrel", "")):
            self.assertEqual(wanted.ready_made(said, rows("placeable")), has, said)

    def test_what_an_area_lacks(self):
        def git(folk, things):
            root = gff.Struct(0xFFFFFFFF)
            def one(name, code, where):
                text = gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): name})
                return gff.Struct(4, **({"FirstName": text} if where == "c" else {"LocName": text}), Tag=gff.CExoString("T"), TemplateResRef=gff.ResRef(code))
            root["Creature List"], root["Placeable List"] = gff.List([one(*w, "c") for w in folk]), gff.List([one(*w, "p") for w in things])
            out = io.BytesIO()
            gff.write(out, root, b"GIT ")
            return out.getvalue()
        wish = "a hall with a king, two guards, servants, an anvil and a barrel"
        with mock.patch.object(wanted.palette, "rows", lambda kind, own, haks=(): rows(kind)):
            lacks = lambda *there: [(what, have, many) for what, _, have, many in wanted.missing(wish, git(*there), {})]
            self.assertEqual(lacks([], []), [("king", 0, 1), ("guards", 0, 2), ("servants", 0, 2), ("anvil", 0, 1), ("barrel", 0, 1)])
            self.assertEqual(lacks([("The Old King", "a"), ("House Guard", "nw_guard")], [("Something", "plc_anvil")]), [("guards", 1, 2), ("barrel", 0, 1)])
            self.assertEqual(lacks([("The Old King", "a"), ("Guard Tom", "b"), ("Guard Bob", "c")], [("Barrel", "x"), ("Anvil", "y")]), [])
            people, things = wanted.told("hall", wanted.missing(wish, git([("House Guard", "nw_guard")], []), {}))
        self.assertIn("king, guards (1 of 2)", people)
        self.assertIn('make_person(who=', people)
        self.assertIn('furnish(area="hall", what="anvil, barrel")', things)


if __name__ == "__main__":
    unittest.main()
