"""Tests of cutscenes: what the words mean, what is put into an area and when it happens, the letters of titles and lines, and what the script does with it. All on paper and with the small game: how a camera glides only
the game can show"""
import re
import sys
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parent), str(HERE.parents[1] / "life")]  # the engine, this library, and the one with the machine for scripts
import test_harness  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import find_game  # noqa: E402, F401
import paper  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402

shelf.load()
import demands  # noqa: E402
import directing  # noqa: E402
import filming  # noqa: E402
import filmtype  # noqa: E402
import scenewish  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import test_scripts  # noqa: E402

NOBODY = test_scripts.NOBODY
HALL = "a hall with a chest and a table"
SCENE = "when they enter for the first time: the camera looks at Marta, who says \"You are too late.\" She bows and walks to the chest. Then the words \"The End\" stand in the middle of the screen. Fade to black."


def moments(words):
    """[(do, who or on, how or text)] of what is understood"""
    script = directing.read(words)
    return [(one.do, one.who or one.on, one.text or one.how) for one in script.moments], script


class Words(unittest.TestCase):
    def test_a_whole_scene_is_read(self):
        some, script = moments(SCENE)
        self.assertEqual(some, [("shot", "Marta", "look"), ("says", "Marta", "You are too late."), ("does", "Marta", "bows"), ("walks", "Marta", "look"), ("text", "", "The End"), ("dark", "", "")])
        self.assertEqual((script.lost, script.starts.when, script.starts.often, script.moments[3].on), ([], "enter", "once", "the chest"))

    def test_a_line_that_ends_a_sentence_ends_it(self):
        """ "He says 'Too late.' He bows": the dot stood within the quotes, so all of it was one piece, and neither the line nor the bow was understood"""
        some, script = moments("The camera looks at the priest, who says \"You are too late.\" He bows and walks to the door.")
        self.assertEqual(some[1:], [("says", "the priest", "You are too late."), ("does", "the priest", "bows"), ("walks", "the priest", "look")])
        self.assertEqual(script.lost, [])

    def test_a_name_with_a_colon_speaks(self):
        some, script = moments("A close-up of Aldric. Aldric: \"Come nearer.\" The words: \"Far too late\". Old Marta: \"Run!\"")
        self.assertEqual(some, [("shot", "Aldric", "look"), ("says", "Aldric", "Come nearer."), ("text", "", "Far too late"), ("says", "Old Marta", "Run!")])
        self.assertEqual(script.lost, [])

    def test_he_is_the_last_single_one(self):
        some, _ = moments("The camera looks at Aldric. The guards salute. He laughs.")
        self.assertEqual(some[1:], [("does", "The guards", "salutes"), ("does", "Aldric", "laughs")])

    def test_how_the_camera_moves(self):
        for said, how, on in (("the camera circles the altar", "circle", "the altar"), ("the camera flies around the altar", "circle", "the altar"), ("the camera zooms in on Marta", "in", "Marta"), ("the camera rises over the village", "up", "the village"), ("the camera slowly rises up over the village", "up", "the village"), ("the camera sinks down to the altar", "down", "the altar"),
                              ("the camera follows the guard", "follow", "the guard"), ("the camera slowly flies from the well to Marta", "travel", "Marta"), ("the camera shows the hall", "look", "the hall")):
            some, script = moments(said)
            self.assertEqual((some, script.lost), ([("shot", on, how)], []), said)
        one = directing.read("a wide shot of the hall from above").moments[0]
        self.assertEqual((one.on, one.near, one.high), ("the hall", "far", "above"))

    def test_what_the_game_has_no_movement_for_is_understood(self):
        some, script = moments("The camera zooms in on Orla, who weeps. The guard shakes his head and points to the well.")
        self.assertEqual(some[1:], [("does", "Orla", "weeps"), ("does", "The guard", "shakes the head"), ("faces", "The guard", "look")])
        self.assertEqual(script.lost, [])

    def test_the_look_of_a_film_and_the_plain_one(self):
        of = lambda words: (lambda script: (script.plain, script.bars, script.fixed, script.lost))(directing.read(f"The camera shows the hall{words}."))
        self.assertEqual(of(""), (False, True, False, []))
        self.assertEqual(of(", without black bars"), (False, False, False, []))
        self.assertEqual(of(" in plain letters"), (True, False, False, []))
        self.assertEqual(of(" with subtitles. It can't be skipped"), (False, True, True, []))

    def test_what_nobody_understands_is_said(self):
        self.assertEqual(directing.read("The camera shows the hall. The moon eats a cheese.").lost, ["The moon eats a cheese"])


class Letters(unittest.TestCase):
    def test_each_slot_is_a_character_of_its_own(self):
        for face in (filmtype.BIG, filmtype.SMALL):
            many = sum(map(int, face.counts))
            self.assertEqual(len(face.counts), len(filmtype.LETTERS) + 2)
            self.assertLessEqual(many, len(filmtype.CODES))
            _, spots = filmtype.drawn(face)
            self.assertEqual((len(spots), len({*spots.values()})), (many, many))
        self.assertEqual(len({*filmtype.CODES}), len(filmtype.CODES))
        self.assertEqual(len(filmtype.CODES.encode("cp1252")), len(filmtype.CODES))
        self.assertFalse({*" \"%<>\\\n"} & {*filmtype.CODES})  # a blank is a blank, and the others mean something to a script or to a text

    def test_a_line_has_the_slots_of_its_letters(self):
        self.assertEqual(len(filmtype.spelled("Too late.", filmtype.BIG)), filmtype.slots("Too late.", filmtype.BIG))
        self.assertEqual(filmtype.spelled("a a", filmtype.BIG).split("  ")[0], filmtype.spelled("a", filmtype.BIG))

    def test_what_is_written_can_be_read_again(self):
        for face in (filmtype.BIG, filmtype.SMALL):
            for said in ("The King of Winter", "So you are the ones? Yes!", "ÄÖÜ (1-2)"):
                self.assertEqual(filmtype.read(face.file, filmtype.spelled(said, face)), said)
        self.assertEqual((filmtype.read(filmtype.BAR, "XXXX"), filmtype.read("fnt_console", "Hm")), ("", None))

    def test_a_long_line_is_broken_into_equal_ones(self):
        some = filmtype.lines("So you are the ones who slew the dragon? I had not thought that anybody would come back from that mountain, least of all you.", filmtype.SMALL)
        self.assertEqual(len(some), 2)
        self.assertTrue(all(filmtype.slots(one, filmtype.SMALL) * filmtype.SMALL.slot <= filmtype.SMALL.wide for one in some))
        self.assertLess(abs(len(some[0]) - len(some[1])), 25)
        self.assertEqual(filmtype.lines("Part one\nThe fall", filmtype.BIG), ["Part one", "The fall"])

    def test_letters_that_are_not_there(self):
        self.assertEqual(filmtype.plain("“Čas”… d’or"), "'Cas'... d'or")
        self.assertEqual([filmtype.readable(one) for one in ("You are too late.", "Всё кончено", "")], [True, False, False])

    def test_what_lies_in_the_hak(self):
        files = filmtype.files()
        self.assertEqual({*files}, {f"{name}.{kind}" for name in ("au_film_big", "au_film_sml", "au_film_bar") for kind in ("tga", "txi")})
        for name, face in (("au_film_big", filmtype.BIG), ("au_film_sml", filmtype.SMALL)):
            page, spots = filmtype.drawn(face)
            text = files[f"{name}.txi"].decode().split("\n")
            up, low = text.index("upperleftcoords 256"), text.index("lowerrightcoords 256")
            code = filmtype.CODES[0]
            (x, y), n = spots[code], code.encode("cp1252")[0] + 1
            self.assertEqual([float(v) for v in text[up + n].split()], [round(x / page.width, 6), round(1 - y / page.height, 6), 0])
            self.assertEqual([float(v) for v in text[low + n].split()], [round((x + face.slot) / page.width, 6), round(1 - (y + face.tall) / page.height, 6), 0])
            self.assertIn(f"fontheight {face.tall / 100:.6f}", text)

    def test_the_script_has_the_same_tables(self):
        script = (filming.SCRIPTS / "au_scene.nss").read_bytes().decode("cp1252")
        for line in filmtype.tables():
            self.assertIn(line, script)
        self.assertIn(f"LINE_AT = {sum(map(int, filmtype.BIG.counts[:-2]))};", script)
        for number, said in ((filmtype.BIG.slot, '"gui_width") / {};'), (filmtype.SMALL.slot, '"gui_width") / {},'), (filmtype.BLOCK[0], '"gui_width") / {} + 2')):
            self.assertIn(said.format(number), script)


class Area(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms=HALL)
        self.module.call("make_person", area="Hall", who="Marta, a human innkeeper\ntwo guards")

    def says(self, what):
        return str(self.module.call("make_cutscene", area="Hall", what=what)[0])

    @property
    def git(self):
        return load_gff(self.module.files()["hall.git"])[0]

    def scene(self, n=1):
        return filming.scenes_of(self.git)[n]

    def rows(self, do, n=1):
        return [row for row in self.scene(n)[1] if row["do"] == do]

    def test_a_scene_is_put_into_the_area(self):
        said = self.says(SCENE)
        head, rows = self.scene()
        self.assertEqual([row["do"] for row in rows], ["shot", "says", "does", "walks", "title", "dark"])
        self.assertEqual((head["when"], head["often"], head["bars"], head["many"]), ("enter", "once", "1", "6"))
        self.assertIn("You are too late.", said)
        info = load_gff(self.module.files()["module.ifo"])[0]
        self.assertEqual(str(info[filming.SKIP]), filming.SCRIPT)
        self.assertEqual(str(load_gff(self.module.files()["hall.are"])[0]["OnEnter"]), filming.SCRIPT)
        begins = [float(row["from"]) for row in rows]
        self.assertEqual(begins, sorted(begins))
        self.assertLessEqual(max(float(row["from"]) + float(row["for"]) for row in rows), float(head["lasts"]))

    def test_the_camera_goes_with_whoever_walks(self):
        """It went on looking at the spot from which the priest had walked away"""
        self.says(SCENE)
        shot, = self.rows("shot")
        marta = next(one for one in self.git["Creature List"] if "Marta" in str(one["FirstName"]))
        self.assertEqual((shot["follow"], shot["on"]), ("1", str(variables_of(marta)[filming.ACTOR])))
        self.assertEqual([round(float(v), 1) for v in shot["at"].split(",")[:2]], [round(float(marta[f"{axis}Position"]), 1) for axis in "XY"])

    def test_who_sits_is_seen_on_the_chair(self):
        """A king was placed behind his throne, goes to it and sits there. The camera looked at the spot behind it, and he was at the edge of his own close-up"""
        king = next(one for one in self.git["Creature List"] if "Marta" in str(one["FirstName"]))
        chest = next(one for one in self.git["Placeable List"] if "hest" in str(one["LocName"]) or "hest" in str(one["Tag"]))
        x, y = float(chest["X"]), float(chest["Y"])
        with unittest.mock.patch.object(filming.scenes, "POSERS", [lambda entry, around: ("sit", next(one for one in around if one.get("Tag") == chest["Tag"])) if str(entry.get("FirstName")) == str(king["FirstName"]) else ("", None)]):
            self.assertEqual(filming.seen_at(self.git, king)[:2], (x, y))
            self.says("when they enter: a close-up of Marta. Marta: \"Kneel!\"")
            shot, = self.rows("shot")
            at = [float(v) for v in shot["at"].split(",")]
            self.assertLess(abs(at[0] - x) + abs(at[1] - y), 1.5, "not where she was placed")
            are = load_gff(self.module.files()["hall.are"])[0]
            self.assertEqual(filming.reels(are, self.git)[0]["actors"]["1"][:2], [round(x, 2), round(y, 2)])

    def test_the_camera_is_nearer_to_whoever_speaks(self):
        far = lambda words: (self.says(f"when they enter: {words}"), float(self.rows("shot")[0]["far"]))[1]
        looks, speaks, close = far("the camera looks at Marta. She bows."), far("the camera looks at Marta. She says \"Hm.\""), far("a close-up of Marta. She says \"Hm.\"")
        self.assertGreater(looks, speaks)
        self.assertGreater(speaks, close)
        self.assertEqual(far("the camera looks at Marta from 7 meters. She says \"Hm.\""), 7)

    def test_nobody_speaks_before_the_camera_is_there(self):
        """Her line was over while the camera was still at the other end of the village"""
        self.says("when they enter: the camera flies from the chest to Marta. She says \"At last!\"")
        shot, line = self.rows("shot")[0], self.rows("says")[0]
        if "to" in shot:
            self.assertGreaterEqual(float(line["from"]), float(shot["for"]) - 1.01)

    def test_a_way_that_is_not_there_ends_nothing(self):
        said = self.says("when they enter: the camera shows Marta, then it flies along the golden bridge to the chest")
        self.assertIn("There is no golden bridge here", said)
        self.assertIn("to", self.rows("shot")[1])

    def test_all_guards_salute(self):
        self.says("when they enter: the camera shows the hall. The guards salute.")
        self.assertEqual(len({row["who"] for row in self.rows("does")}), 2)

    def test_lines_and_titles_are_those_of_a_film_or_plain(self):
        self.says(SCENE)
        line, title = self.rows("says")[0], self.rows("title")[0]
        self.assertEqual((line["name"], line["text"], title["at"], title["text"], title["color"]), ("Marta", "You are too late.", "middle", "The End", filming.IVORY))
        self.says(SCENE.replace("Fade to black", "Fade to black, in plain letters"))
        self.assertNotIn("name", self.rows("says")[0])
        self.assertEqual((len(self.rows("title")), len(self.rows("text")), self.scene()[0].get("bars", "")), (0, 1, ""))

    def test_the_letters_come_with_a_hak(self):
        with_letters = lambda: filmtype.known(tuple(self.module.haks()) if hasattr(self.module, "haks") else ())
        said = self.says(SCENE)
        self.assertTrue(with_letters() or ".hak" in said or "my_things" in said, said)

    def test_said_again_it_is_made_anew_and_taken_away_it_is_gone(self):
        before = self.module.files()
        self.says(SCENE)
        self.says(SCENE.replace("too late", "too early"))
        self.assertEqual((len(filming.scenes_of(self.git)), self.rows("says")[0]["text"]), (1, "You are too early."))
        self.says("take the cutscene away")
        self.assertEqual(filming.scenes_of(self.git), {})
        self.assertEqual([variables_of(one).get(filming.ACTOR) for one in self.git["Creature List"]], [None] * 3)
        self.assertEqual(str(load_gff(self.module.files()["module.ifo"])[0][filming.SKIP]), str(load_gff(before["module.ifo"])[0].get(filming.SKIP, "")))

    def test_what_stood_in_the_event_still_runs(self):
        self.module.call("screen_text", area="Hall", what="when somebody enters: \"A cold breath.\"")
        self.says(SCENE)
        are, git = (load_gff(self.module.files()[f"hall.{kind}"])[0] for kind in ("are", "git"))
        self.assertEqual((str(are["OnEnter"]), variables_of(git)["AU_SCENE_NEXT_ENTER"]), (filming.SCRIPT, "au_show"))

    def test_nobody_who_could_do_it(self):
        before = self.module.files()
        for said, why in (("when they enter: the camera shows the hall. The dragon laughs.", "dragon"), ("when they enter", "What happens in it"), ("when they enter: the camera shows the hall. The table bows.", "it is a thing")):
            with self.subTest(said), self.assertRaises(Exception) as told:
                self.says(said)
            self.assertIn(why, str(told.exception))
            self.assertEqual(self.module.files(), before)

    def test_the_page_gets_what_the_game_gets(self):
        self.says(SCENE)
        are, git = (load_gff(self.module.files()[f"hall.{kind}"])[0] for kind in ("are", "git"))
        reel, = filming.reels(are, git)
        self.assertEqual((reel["black"], reel["bars"], [one["do"] for one in reel["moments"]]), (False, True, ["shot", "says", "does", "walks", "title", "dark"]))
        line, title = (next(one["film"] for one in reel["moments"] if one["do"] == do) for do in ("says", "title"))
        self.assertEqual((line["lines"], line["name"]), ([filmtype.spelled("You are too late.", filmtype.SMALL)], filmtype.spelled("Marta", filmtype.SMALL)))
        self.assertEqual((title["lines"], title["at"]), ([filmtype.spelled("The End", filmtype.BIG)], "middle"))
        way, down, away, _ = reel["moments"][0]["view"]
        self.assertTrue(0 <= down <= 90 and 1 <= away <= filming.FARTHEST, (way, down, away))


class Wish(unittest.TestCase):
    WISH = f"A hall with a chest and an innkeeper named Marta. {SCENE[:1].upper()}{SCENE[1:]}".replace("first time: ", "first time, a cutscene: ")

    def test_all_of_the_scene_is_one_demand(self):
        """What people say and do in it, and the words on the screen, are no demands of their own"""
        some = demands.heard(self.WISH)
        scene, = [one for one in some if one.kind == "scene"]
        self.assertTrue(scene.words.startswith("When they enter") and scene.words.endswith("Fade to black"), scene.words)
        self.assertEqual([one.words for one in some if one.kind != "scene" and one.start >= scene.start], [])

    def test_a_scene_with_a_title_is_made_with_the_area(self):
        """The words 'The End' stand on the screen: the library for such texts claimed the whole scene as well, so neither took it, and not a word was said about it"""
        with paper.opened(test_smallgame.world(), looks_first=False) as module:
            said = str(module.call("new_area", name="Hall", tileset="tkeep", rooms="a hall with a chest. When they enter for the first time, a cutscene: the screen fades in, then the camera circles the chest and the words 'The End' stand in the middle of the screen. Fade to black.")[0])
            self.assertIn("with make_cutscene", said)
            self.assertEqual([row["do"] for row in filming.scenes_of(load_gff(module.files()["hall.git"])[0])[1][1]], ["shot", "bright", "title", "dark"])

    def test_what_the_camera_sees_is_no_place(self):
        """ "A shot of the hall ..., the camera moves along the carpet" gave the throne room a second floor"""
        some = demands.heard("A hall with a table. When the players enter for the first time, show a cutscene: a wide shot of the hall from above, the camera moves along the carpet to the table.")
        self.assertNotIn("Level 2", " ".join(one.how for one in some))

    def test_it_is_looked_for_in_the_files(self):
        with paper.opened(test_smallgame.world(), looks_first=False) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms=HALL)
            module.call("make_person", area="Hall", who="Marta, a human innkeeper")
            scene, = scenewish.hears(self.WISH)
            self.assertEqual(scenewish.checks(scene, module.files(), ["hall"])[0], demands.MISSING)
            module.call("make_cutscene", area="Hall", what=SCENE.replace("too late", "too early"))
            self.assertEqual(scenewish.checks(scene, module.files(), ["hall"])[0], demands.WRONG)
            module.call("make_cutscene", area="Hall", what=scene.words)
            self.assertEqual(scenewish.checks(scene, module.files(), ["hall"]), (demands.THERE, ""))


# ---- the script -------------------------------------------------------------------------------------------------------------
ENTERS, SKIPS = 4002, 3014
HEAD = "name=Scene 1 | when=enter | often=once | lasts=10 | many={} | bars=1 | id=aa"


def source(name):
    file = filming.SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Stage(test_scripts.World):
    """The area with a scene of these moments, a player and an actor"""
    def __init__(self, *rows, head=HEAD, **more):
        test_scripts.built.setdefault(filming.SCRIPT, Compiler(source, debug_info=True).compile(f"{filming.SCRIPT}.nss")[:2])
        area = {"AU_SCENE_HERE": "1", "AU_SCENE_1": head.format(len(rows))} | {f"AU_SCENE_1_{n}": row for n, row in enumerate(rows, 1)}
        super().__init__({"vars": area, "area": Object(1)}, {"name": "Hero", "pc": True, "area": Object(1), "x": 3.0}, {"name": "Marta", "area": Object(1), "x": 7.0}, **more)
        self.hero, self.marta, self.shown = Object(2), Object(3), []
        self.vars[self.marta, "AU_ACTOR"] = 1

    def plays(self, seconds, event=ENTERS):
        begun = len(self.did)
        self.happens(event, filming.SCRIPT, who=self.hero)
        self.passes(seconds)
        return self.did[begun:]

    GetEnteringObject = GetLastPCToCancelCutscene = lambda self, *_: self.event.get("who", NOBODY)
    GetScriptParam = lambda self, name: self.event.get("said", "") if name == "AU_SCENE" else ""
    GetStringUpperCase = lambda self, text: text.upper()
    StringToFloat = lambda self, text: float(text or 0)
    GetFactionEqual = lambda self, *_: 1
    GetModule = lambda self: Object(950)
    GetPlayerDeviceProperty = lambda self, who, what: {"gui_width": 1920, "gui_height": 1080, "gui_scale": 100}[what]
    GetEventScript = lambda self, who, event: ""
    GetIsEffectValid = lambda self, _: 0
    GetAreaFromLocation = lambda self, where: Object(1)
    GetLocalLocation = Location = lambda self, *args: args
    VectorMagnitude = lambda self, v: (v[0] ** 2 + v[1] ** 2) ** 0.5
    Vector = lambda self, x, y, z: (x, y, z)
    GetObjectType = lambda self, who: 1
    SpeakString = lambda self, text, *_: self.did.append(("says", self.machine.object_self, text))
    ActionPlayAnimation = lambda self, move, *_: self.did.append(("moves", self.machine.object_self, move))

    def GetFirstPC(self, *_):
        self.players = [who for who, one in self.beings.items() if one.get("pc")]
        return self.GetNextPC()

    def GetNextPC(self, *_):
        return self.players.pop(0) if self.players else NOBODY

    def GetFirstObjectInArea(self, *_):
        self.things = [self.hero, self.marta]
        return self.GetNextObjectInArea()

    def GetNextObjectInArea(self, *_):
        return self.things.pop(0) if self.things else NOBODY


SHOT, LINE, TITLE = "do=shot | from=0 | for=4 | at=7,0,0 | high=1.5 | way=90 | far=5 | pitch=80", "do=says | from=1 | for=3 | who=1 | move=8 | name=Marta | text=Too late.", "do=title | from=5 | for=3 | at=middle | color=f0c458 | text=The End"
posts = lambda did, font: [one for one in did if one[0] == "PostString" and one[-1] == font and one[2]]


class Played(unittest.TestCase):
    def test_the_scene_begins_and_ends(self):
        stage = Stage(SHOT, LINE)
        did = stage.plays(30)
        modes = [one[2] for one in did if one[0] == "SetCutsceneMode"]
        self.assertEqual(modes[0], 1)
        self.assertEqual(modes[-1], 0)
        self.assertEqual(stage.GetLocalInt(stage.hero, "AU_SCENE_RUN"), 0)
        self.assertEqual([one for one in stage.plays(30) if one[0] == "SetCutsceneMode"], [])  # once for each player

    def test_a_line_stands_above_the_lower_bar(self):
        did = Stage(SHOT, LINE).plays(6)
        name, line = (next(one for one in posts(did, "au_film_sml") if one[2] == filmtype.spelled(said, filmtype.SMALL)) for said in ("Marta", "Too late."))
        self.assertEqual((name[5], line[5], line[4] - name[4]), (2, 2, 1))  # counted from below, the name one row higher
        self.assertLess(line[4] * filmtype.SMALL.tall, -len({one[4] for one in posts(did, "au_film_bar") if one[5] == 2}) * filmtype.BLOCK[1])
        middle = line[3] + len(line[2]) / 2
        self.assertAlmostEqual(middle, 1920 / filmtype.SMALL.slot / 2, delta=1)
        self.assertEqual([one for one in did if one[0] == "says"], [])  # and not over her head as well
        plain = Stage(SHOT, LINE.replace(" | name=Marta", "")).plays(6)
        self.assertEqual([one[2] for one in plain if one[0] == "says"], ["Too late."])

    def test_a_title_comes_out_of_nothing_and_goes_again(self):
        some = [one for one in posts(Stage(SHOT, TITLE).plays(9), "au_film_big") if one[2] == filmtype.spelled("The End", filmtype.BIG)]
        seen = [one[7] & 255 for one in some]
        self.assertEqual((seen, seen[-1], some[-1][8] & 255), (sorted(seen), 255, 0))
        self.assertEqual({one[7] & 0xFFFFFF00 for one in some}, {0xF0C45800})
        self.assertEqual({one[9] for one in some}.__len__(), 1)  # each takes the place of the one before
        self.assertEqual(some[-1][3], -(len(some[-1][2]) // 2))

    def test_black_bars_reach_over_the_whole_screen(self):
        some = posts(Stage(SHOT).plays(2), "au_film_bar")
        self.assertEqual(({one[5] for one in some}, {one[7] & 0xFFFFFFFF for one in some}), ({0, 2}, {255}))
        self.assertGreaterEqual(min(len(one[2]) for one in some) * filmtype.BLOCK[0], 1920)
        self.assertEqual([one for one in posts(Stage(SHOT, head=HEAD.replace(" | bars=1", "")).plays(2), "au_film_bar")], [])

    def test_escape_ends_it_and_wipes_the_screen(self):
        stage = Stage(SHOT, LINE, TITLE)
        stage.plays(2)
        did = stage.happens(SKIPS, filming.SCRIPT, who=stage.hero)
        self.assertIn(0, [one[2] for one in did if one[0] == "SetCutsceneMode"])
        self.assertGreaterEqual(len([one for one in did if one[0] == "PostString" and not one[2]]), 38)
        self.assertEqual([one for one in stage.passes(20) if one[0] == "PostString" and one[2]], [])  # nothing of it comes later

    def test_a_camera_that_travels_begins_where_it_is_told(self):
        """It began at once at whoever it was to come to"""
        def jumps(row):
            return [one[1][1][0] for one in Stage(row).plays(3) if one[0] == "JumpToLocation"][0]
        self.assertAlmostEqual(jumps("do=shot | from=0 | for=6 | to=7,0,0 | meters=20 | on=1 | at=27,0,0 | way=90 | far=5 | pitch=80"), 27.0)
        self.assertAlmostEqual(jumps(SHOT.replace("do=shot", "do=shot | on=1").replace("at=7,0,0", "at=1,0,0")), 7.0)  # else they count, wherever they are by now

    def test_a_line_of_a_talk_starts_it(self):
        for said, begins in (("Scene 1", True), ("1", True), ("scene 1", True), ("Another one", False)):
            stage = Stage(SHOT, head=HEAD.replace("when=enter | ", ""))
            stage.me = stage.hero  # the talk runs it on the player
            stage.happens(0, filming.SCRIPT, said=said)
            self.assertEqual(bool([one for one in stage.passes(2) if one[0] == "SetCutsceneMode"]), begins, said)

    def test_the_source_is_what_was_compiled(self):
        import hashlib
        said = dict(line.split() for line in (filming.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        data = (filming.SCRIPTS / "au_scene.nss").read_bytes().replace(b"\r\n", b"\n")
        self.assertTrue(any(said["au_scene"] == getattr(hashlib, kind)(data).hexdigest()[:len(said["au_scene"])] for kind in ("sha256", "sha1", "md5")))


if __name__ == "__main__":
    unittest.main()
