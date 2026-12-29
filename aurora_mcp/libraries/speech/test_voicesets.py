"""Tests of voice sets of one's own: what a sentence asks for, which places a set has, who gets it, and what players of a race get. A tone speaks here, and the made-up game has two sets with a grunt"""
import hashlib
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import gamesounds  # noqa: E402
import hakbox  # noqa: E402
import module_check  # noqa: E402
import owntext  # noqa: E402
import paper  # noqa: E402
import setlines  # noqa: E402
import speaker  # noqa: E402
import terrain  # noqa: E402
import test_smallgame  # noqa: E402
import test_speech  # noqa: E402
import voicesets  # noqa: E402
import wavebox  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import test_scripts  # noqa: E402

NOISES = (0, *setlines.cry_of("grunt").numbers, *setlines.cry_of("pain").numbers, 18, 42)
SOURCE = "au_racevoice.nss"


def noisy():
    """The small game of test_speech, where the voices "b" and "c" have a file with grunts, as nearly all have in the real one"""
    world = test_speech.world()
    sets = {f"{name}.ssf": gamesounds.write_set({n: (f"{name}_noise{n}", 0xFFFFFFFF) for n in NOISES[1:]}) for name in "bc"}
    sound = next(data for name, data in sorted(test_smallgame.sounds().items()) if name.endswith(".wav"))
    return world._replace(files=world.files | sets | {f"{name}_noise{n}.wav": sound for name in "bc" for n in NOISES[1:]})


class Words(unittest.TestCase):
    def test_every_place_is_there_once(self):
        self.assertEqual(sorted(number for cry in setlines.CRIES for number in cry.numbers), [*range(setlines.MANY)])
        for cry in setlines.CRIES:
            self.assertIs(setlines.cry_of(cry.name), cry)
            self.assertGreaterEqual(len(cry.lines), 0 if not cry.lines else 3)
        self.assertEqual(len({line for cry in setlines.CRIES for line in cry.lines}), sum(len(cry.lines) for cry in setlines.CRIES))
        self.assertNotEqual(setlines.lines_for("Brunhild"), setlines.lines_for("Oda"))
        self.assertEqual(setlines.lines_for("Brunhild"), setlines.lines_for("Brunhild"))

    def test_what_asks_for_a_set(self):
        for words in ('voice set "Brunhild": a gruff dwarf woman', "a voice for players: old and hoarse", "a deep voice that players can choose", "the race of frost dwarves: deep, slow", "a voice for the race of elves", "Marta: a voice set of her own"):
            self.assertTrue(voicesets.begins(words), words)
        for words in ("the king: deeper", "everybody", "Marta whispers 'All players are welcome, choose a race!'", 'the herald: "The race is on!"', "give Marta an old voice", "voice 2 for Marta", "the guards of the players' inn"):
            self.assertFalse(voicesets.begins(words), words)

    def test_lines_below_a_set_belong_to_it(self):
        (order,), rest = voicesets.parted('voice set "Brunhild" for players: a gruff dwarf woman\nbattle cry: "Now; or never!", "Stone!"\nlaugh: C:/my/laugh.wav\nyodel: "Hollodrio!"\nthe king: deeper')
        self.assertEqual((order.name, order.who, [(cry.name, value) for cry, value in order.cries], order.lost, rest),
                         ("Brunhild", "voice set for players: a gruff dwarf woman", [("battle cry", '"Now; or never!", "Stone!"'), ("laugh", "C:/my/laugh.wav")], ("yodel",), "the king: deeper"))
        self.assertEqual(voicesets.parted("the king: deeper\nthe servant"), ([], "the king: deeper\nthe servant"))
        self.assertEqual(voicesets.parted("a voice for players called Old Tom: hoarse")[0][0].name, "Old Tom")


class InAModule(unittest.TestCase):
    """On paper: no toolset and no window"""
    def opened(self, **more):
        module = self.enterContext(paper.opened(noisy(), **more))
        module.call("new_area", name="Royal Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
        return module

    def said(self, module, tool, **given):
        return "\n".join(part for part in module.call(tool, **given) if isinstance(part, str))

    def rows(self, hak):
        table = hakbox.Table(hak["soundset.2da"])
        return {row[1]: dict(zip(table.columns, row)) | {"row": n} for n, row in enumerate(table.rows) if str(row[1]).startswith("vs_")}

    def fields(self, module, name):
        return module_check.load_gff(module.files()[f"{name}.utc"])[0]

    def test_players_can_choose_it(self):
        module = self.opened()
        told = self.said(module, "give_voice", who='voice set "Brunhild" for players: a gruff dwarf woman\nbattle cry: "Now; or never!"\nhello: "[whispers] Who is there?"')
        self.assertIn("in the list when a player makes a character", told)
        hak = module.haks()["my_things"]
        (code, row), = self.rows(hak).items()
        texts = owntext.read(aurora_mcp.module_tlk())
        self.assertEqual((row["GENDER"], row["TYPE"], owntext.text(aurora_mcp.module_tlk(), int(row["STRREF"]))), ("1", "0", "Female, Brunhild"))
        entries = gamesounds.read_set(hak[f"{code}.ssf"])
        self.assertEqual((len(entries), entries[11], entries[42]), (49, ("b_noise11", 0xFFFFFFFF), ("b_noise42", 0xFFFFFFFF)))  # the one woman of that game who grunts
        read = lambda n: str(texts[entries[n][1] - owntext.FIRST])
        self.assertEqual((read(1), read(2), read(34)), ("Now; or never!", "Now; or never!", "Who is there?"))
        for number, (name, _) in entries.items():
            if number not in NOISES[1:]:
                self.assertIn(f"{name}.wav", hak, number)
                self.assertGreater(wavebox.seconds(wavebox.read(hak[f"{name}.wav"])), 0.1)
        # said again in another way it is the same set in the same row, and the user's lines stay
        self.assertIn("deeper", self.said(module, "give_voice", who='voice set "Brunhild": deeper'))
        after = module.haks()["my_things"]
        self.assertEqual({name: one["row"] for name, one in self.rows(after).items()}, {code: row["row"]})
        again = gamesounds.read_set(after[f"{code}.ssf"])
        self.assertEqual({n: text for n, (_, text) in again.items()}, {n: text for n, (_, text) in entries.items()})
        self.assertNotEqual(again[1][0], entries[1][0])
        self.assertEqual(len(owntext.read(aurora_mcp.module_tlk())), len(texts))

    def test_a_voice_without_a_sex_is_one_for_men_and_one_for_women(self):
        module = self.opened()
        self.said(module, "give_voice", who="a voice for players: old and hoarse")
        rows = [*self.rows(module.haks()["my_things"]).values()]
        self.assertEqual([(row["GENDER"], row["LABEL"]) for row in rows], [("0", "Male_Old_Gruff"), ("1", "Female_Old_Gruff")])
        self.assertRaisesRegex(Exception, "says neither", module.call, "give_voice", who="a voice for players")

    def test_all_of_a_race_have_it(self):
        module = self.opened()
        self.said(module, "make_person", who="Hild: a dwarf woman who says 'Aye!'\nTorben: a human man", area="Royal Hall", x=20, y=20)
        before = int(self.fields(module, "torben")["SoundSetFile"])
        told = self.said(module, "give_voice", who="the race of dwarves: deep, slow")
        self.assertIn("1 of the module has that voice now: Hild", told)
        hak = module.haks()["my_things"]
        rows = {row["GENDER"]: row["row"] for row in self.rows(hak).values()}
        self.assertEqual((int(self.fields(module, "hild")["SoundSetFile"]), int(self.fields(module, "torben")["SoundSetFile"])), (rows["1"], before))
        self.assertEqual(hakbox.Table(hak["race_voices.2da"]).rows[0], ["Dwarf", str(rows["0"]), str(rows["1"]), None])
        self.assertNotIn("au_racevoice.ncs", hak)  # what players chose stays, until the user wants it otherwise
        # whoever comes later has it, too, and speaks their conversations like that
        self.assertIn("has the voice of their people", self.said(module, "make_person", who="Bror: a dwarf man who says 'Hm.'", area="Royal Hall", x=22, y=20))
        self.assertEqual(int(self.fields(module, "bror")["SoundSetFile"]), rows["0"])
        self.assertIn("deep, slow", self.said(module, "give_voice", who="Bror"))
        self.assertRaisesRegex(Exception, "No race of this module", module.call, "give_voice", who="the race of moon rabbits: high")

    def test_whoever_has_a_set_of_their_own_keeps_it(self):
        """All dwarves got the voice of their people, and the set that the user had made for one of them was gone"""
        module = self.opened()
        self.said(module, "make_person", who="Marta: a dwarf woman who says 'Eat!'\nHild: a dwarf woman who says 'Aye!'", area="Royal Hall", x=20, y=20)
        self.said(module, "give_voice", who="a voice set for Marta: high")
        hers = int(self.fields(module, "marta")["SoundSetFile"])
        told = self.said(module, "give_voice", who="the race of dwarves: deep, slow")
        its = int(self.fields(module, "hild")["SoundSetFile"])
        self.assertEqual((int(self.fields(module, "marta")["SoundSetFile"]), its == hers), (hers, False))
        self.assertIn("1 of the module has that voice now: Hild", told)
        self.assertIn(f'Marta keeps the voice set that was made for them. If they shall sound like their people, too: edit_blueprint("marta", "creature", {{"Sound Set": {its}}})', told)
        self.said(module, "edit_blueprint", name="marta", kind="creature", values={"Sound Set": its})  # what it says works
        self.assertEqual(int(self.fields(module, "marta")["SoundSetFile"]), its)
        told = self.said(module, "give_voice", who="the race of dwarves: high\na voice set for Hild: slow")
        self.assertNotIn("keeps", told)  # both in one call: the one for herself is newer
        self.assertNotIn(int(self.fields(module, "hild")["SoundSetFile"]), (hers, its))

    def test_players_of_a_race_get_it_if_the_user_wants(self):
        module = self.opened()
        self.said(module, "give_voice", who="the race of dwarves, players too: deep")
        hak, info = module.haks()["my_things"], module_check.load_gff(module.files()["module.ifo"])[0]
        self.assertEqual((str(info["Mod_OnClientEntr"]), hakbox.Table(hak["race_voices.2da"]).rows[0][3]), ("au_racevoice", "1"))
        self.assertTrue({"au_racevoice.ncs", "au_racevoice.nss"} <= {*hak})

    def test_somebody_calls_out_in_the_voice_they_talk_with(self):
        module = self.opened()
        self.said(module, "make_person", who="Marta: an old cook, a woman who says 'Eat!'", area="Royal Hall", x=20, y=20)
        self.said(module, "give_voice", who="Marta: deeper")
        told = self.said(module, "give_voice", who="a voice set for Marta\nlaugh: b_noise42")
        (row,) = self.rows(module.haks()["my_things"]).values()
        self.assertEqual((row["TYPE"], row["GENDER"], int(self.fields(module, "marta")["SoundSetFile"])), ("2", "1", row["row"]))
        self.assertIn("deeper", told)

    def test_a_line_may_stand_in_the_quotes_of_any_keyboard(self):
        """A phone writes round ones, and a ; between those parted the line in two: "“Now' is no number of find_sounds" """
        for line in ('"Now; or never!"', "\u201cNow; or never!\u201d", "\u201eNow; or never!\u201c", "\u00abNow; or never!\u00bb", "'Now; or never!'"):
            with self.subTest(line):
                (order,), rest = voicesets.parted(f"voice set \u201cBrunhild\u201d: a gruff dwarf woman; battle cry: {line}; hello: {line}\nyodel: {line}")
                self.assertEqual((order.name, [(cry.name, value) for cry, value in order.cries], order.lost, rest), ("Brunhild", [("battle cry", line), ("hello", line)], ("yodel",), ""))
                self.assertEqual(voicesets.own_ones(order, "vs_brunh1234_f", ())[0], {1: "Now; or never!", 2: "Now; or never!", 3: "Now; or never!", 34: "Now; or never!"})

    def test_a_line_that_says_nothing_is_refused_with_the_reason(self):
        for line in ('""', ",", '" "', "?!"):
            with self.subTest(line), self.assertRaisesRegex(ValueError, "^hello: .* says nothing. Give what they say in quotes"):
                voicesets.own_ones(voicesets.parted(f'voice set "Brunhild": a gruff dwarf woman\nhello: {line}')[0][0], "vs_brunh1234_f", ())

    def test_a_line_that_is_no_place_is_told(self):
        module = self.opened()
        self.assertIn("NO PLACE in a set is called 'yodel'", self.said(module, "give_voice", who='voice set "Sepp", a man\nyodel: "Hollodrio!"'))

    def test_it_is_heard_first(self):
        """Some lines and two other voices on the page, and all others only after the yes"""
        module = self.opened(looks_first=True)
        module.yes()
        before = module.files()
        self.assertIn("NOTHING WAS MADE YET", self.said(module, "give_voice", who='voice set "Brunhild" for players: a gruff dwarf woman\ngoodbye: "Off with you."'))
        self.assertEqual((module.files(), module.haks()), (before, {}))
        self.assertEqual(module.on_page()[-1]["title"], "Voices of Brunhild")
        read = module.on_page()[-1]["read"]
        self.assertEqual([part["by"] for part in read], ["In the list for players: Female, Brunhild", *setlines.FIRST, "goodbye", "attack", "pain", "death", "laugh", "Voice 2 for Female, Brunhild", "Voice 3 for Female, Brunhild",
                                                         f"{49 - 8 - 7} more lines, spoken after your yes in the same voice"])
        heard = {part["by"]: (aurora_mcp.page.folder / part["hear"]).read_bytes() for part in read if "hear" in part}
        module.yes()
        hak = module.haks()["my_things"]
        (code,) = self.rows(hak)
        self.assertEqual(hak[f"{gamesounds.read_set(hak[f'{code}.ssf'])[34][0]}.wav"], heard["hello"])

    def test_the_same_voice_later(self):
        """With voices that are made from a description the first line stays in the hak, and a new line goes on from there"""
        actors = test_speech.Actors()
        with mock.patch.object(speaker.ACTORS, "extra", actors):
            world = noisy()._replace(instead=((speaker, "SPEAKERS", [test_speech.REAL["Actors"]]),))
            module = self.enterContext(paper.opened(world))
            module.call("new_area", name="Royal Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            self.said(module, "give_voice", who='voice set "Brunhild": a dwarf woman with a Norwegian accent')
            book = lambda: json.loads(module.haks()["my_things"][setlines.BOOK])
            (first,) = book().values()
            self.assertTrue(first["first"] and "Norwegian" in first["kept"], first)
            self.said(module, "give_voice", who='voice set "Brunhild"\nhello: "Hei!"')
            (second,) = book().values()
            self.assertEqual((second["first"], second["own"]), (first["first"], {"34": "Hei!"}))


class Player(test_scripts.World):
    """Somebody who enters. voices: race_voices.2da"""
    def __init__(self, race, female=False, now=7, voices=None, before=""):
        find = lambda name: voicesets.SCRIPTS.joinpath(name).read_bytes().replace(b"\r\n", b"\n") if name == SOURCE else test_smallgame.functions().get(name)
        test_scripts.built.setdefault("au_racevoice", Compiler(find, debug_info=True).compile(SOURCE)[:2])
        super().__init__({"tag": "MODULE"})
        self.who, self.race, self.female, self.now_voice, self.voices = Object(20), race, female, now, voices or {}
        self.vars[Object(1), "AU_NEXT_VOICE"] = before

    GetModule = lambda self: Object(1)
    GetEnteringObject = lambda self: self.who
    GetIsPC = lambda self, who: 1
    GetRacialType = lambda self, who: self.race
    GetGender = lambda self, who: int(self.female)
    GetSoundset = lambda self, who: self.now_voice
    Get2DAString = lambda self, table, column, row: self.voices.get((column, row), "") if table == "race_voices" else ""

    def enters(self):
        test_scripts.Machine("au_racevoice", self, Object(1)).run()
        return self.did


class AtTheDoor(unittest.TestCase):
    """What au_racevoice.nss does, run here without the game"""
    VOICES = {("Man", 0): "5100", ("Woman", 0): "5101", ("Players", 0): "1", ("Man", 1): "5102"}

    def test_a_player_of_the_race_gets_it(self):
        self.assertEqual(Player(0, voices=self.VOICES).enters(), [("SetSoundset", Object(20), 5100)])
        self.assertEqual(Player(0, True, voices=self.VOICES).enters(), [("SetSoundset", Object(20), 5101)])
        self.assertEqual(Player(0, now=5100, voices=self.VOICES).enters(), [])  # they have it already

    def test_all_others_keep_theirs(self):
        self.assertEqual([Player(race, voices=self.VOICES).enters() for race in (1, 6)], [[], []])

    def test_what_stood_there_before_runs_first(self):
        self.assertEqual([one[0] for one in Player(0, voices=self.VOICES, before="old_enter").enters()], ["script", "SetSoundset"])

    def test_the_script_was_compiled_as_it_is(self):
        source = (voicesets.SCRIPTS / SOURCE).read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual((voicesets.SCRIPTS / "compiled.txt").read_text("utf-8").split()[-1], hashlib.sha256(source).hexdigest(), "The source was changed: compile it, and put its fingerprint into compiled.txt")
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        self.assertEqual(Compiler({"nwscript.nss": nwscript, SOURCE: source}.get, debug_info=False).compile(SOURCE)[0], (voicesets.SCRIPTS / "au_racevoice.ncs").read_bytes())


if __name__ == "__main__":
    unittest.main()
