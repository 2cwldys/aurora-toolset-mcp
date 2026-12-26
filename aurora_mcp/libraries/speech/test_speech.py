"""Tests of the library speech: what of a line is said, which voice fits, and conversations that get one. A made-up speaker gives a tone as long as the text, so nothing on this computer has to speak"""
import array
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import casting  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import saying  # noqa: E402
import shelf  # noqa: E402
import shelving  # noqa: E402
import speaker  # noqa: E402
import speech  # noqa: E402
import test_smallgame  # noqa: E402
import trips  # noqa: E402
import wavebox  # noqa: E402

def by_tone(lines):
    """A tone as long as the text, as high as the voice: for tests, the same on every computer"""
    out = []
    for line in lines:
        high, fast = speaker.tuned(line)
        turn = 2 * math.pi * (110 if line.voice.sex == "man" else 190) * high / speaker.RATE
        out.append(wavebox.Sound(speaker.RATE, array.array("h", (int(9000 * math.sin(n * turn)) for n in range(int(speaker.RATE * (0.2 + len(line.text) * 0.02) / fast))))))
    return out


TONE = speaker.Speaker("tone", "a tone in place of a voice", lambda: True, by_tone)


def world():
    """The small game, where a tone speaks"""
    return test_smallgame.world()._replace(instead=((speaker, "SPEAKERS", [TONE]),))


class Words(unittest.TestCase):
    def test_what_is_read_aloud(self):
        for line, text, how in (("Welcome!", "Welcome!", ""), ("[whispers] They are *looks around* everywhere...", "They are everywhere...", "whispers"), ("<StartAction>[Bows]</Start>My lord.", "My lord.", ""),
                                ("HALT! WHO GOES THERE?", "Halt! who goes there?", "shouts"), ("(laughs) You? A knight?", "You? A knight?", "cheerful"), ("Good day, <FirstName>!", "Good day!", ""),
                                ("*He says nothing.*", "", ""), ("*laughs*", "", ""), ("*laughs* Good one!", "Good one!", "cheerful"), ("Ha! *laughs*", "Ha!", "cheerful"), ("...", "", ""), ("<CUSTOM1001>", "", ""), ("I saw <StartHighlight>the ring</Start> there.", "I saw the ring there.", "")):
            said = saying.said(line)
            self.assertEqual((said.text, said.way.name), (text, how), line)
        self.assertEqual(saying.said("Good day, <FirstName>!").lost, ("<FirstName>",))
        self.assertEqual(saying.said("Xvim is near. Xvimites, too.", {"Xvim": "Zvim"}).text, "Zvim is near. Xvimites, too.")
        self.assertEqual(saying.said("[whispers] Go.", way=saying.way_of("shouts")).way.name, "shouts")

    def test_what_the_user_says_about_a_voice(self):
        for sentence, who, traits, number, line in (
                ("the king and his servants", ["king", "servants"], [], 0, ""), ("Give the king and his servants a voice", ["king", "servants"], [], 0, ""), ("Give Marta and a guard an old, hoarse voice", ["Marta", "guard"], ["old", "gruff"], 0, ""), ("let me hear what the guard says", ["guard"], [], 0, ""),
                ("Marta sounds older", ["Marta"], ["older"], 0, ""),
                ("Marta: old, hoarse", ["Marta"], ["old", "gruff"], 0, ""), ("the second voice for Marta", ["Marta"], [], 2, ""), ("voice 3 for Old Tom", ["Old Tom"], [], 3, ""), ("Marta: another voice", ["Marta"], [], -1, ""),
                ("everybody", [], [], 0, ""), ("the guard whispers 'Halt!'", ["guard"], [], 0, "Halt!"), ("Marta: silent", ["Marta"], [], 0, ""),
                ("Ysolde: an old man, deep, slow", ["Ysolde"], ["old", "deep", "slow", "man"], 0, ""), ("Marta: slower", ["Marta"], ["slower"], 0, ""), ("Marta sounds sad and speaks slowly", ["Marta"], ["slow"], 0, "")):
            order, unknown = speech.understood(sentence)
            self.assertEqual((order.who, [one.name for one in order.traits], order.number, order.line, unknown), (who, traits, number, line, []), sentence)
        self.assertEqual((speech.understood("the guard whispers 'Halt!'")[0].way.name, speech.understood("Marta: silent")[0].silent), ("whispers", True))
        self.assertEqual(speech.understood("Marta: old and purple")[1], ["purple"])
        for sentence, way in (("Ysolde: an old man, deep, slow", None), ("Marta: slower", None), ("Marta sounds sad and speaks slowly", "sad"), ("Marta says 'Go away' slowly", "slowly"), ("Marta: tired", "tired")):
            self.assertEqual(getattr(speech.understood(sentence)[0].way, "name", None), way, sentence)

    def test_what_is_kept_of_a_voice(self):
        traits = lambda words: casting.heard(words)[0]
        kept = casting.merged("", traits("old and deep"), 0)
        self.assertEqual(kept, "old deep 1")
        kept = casting.merged(casting.merged(kept, traits("deeper"), 0), traits("young, deeper"), 2)
        self.assertEqual(kept, "deep deeper deeper young 2")
        self.assertEqual(casting.merged("deeper 1", traits("higher"), -1), "2")
        self.assertEqual([casting.merged("3", [], -1), casting.merged("2", [], 0)], ["1", "2"])

    def test_a_voice_fits_who_it_is_and_stays(self):
        man, dwarf, maid = casting.voice("Tom", "", sex=0), casting.voice("Tom", "", race=0, sex=0), casting.voice("Ann", "", "a young shy maid", sex=1)
        self.assertEqual((man.sex, maid.sex, casting.voice("Queen Ada", "").sex), ("man", "woman", "woman"))
        self.assertLess(dwarf.high, man.high)
        self.assertGreater(dwarf.large, man.large)
        self.assertEqual(casting.voice("Tom", "", sex=0), man)
        self.assertNotEqual(casting.voice("Tim", "", sex=0), man)  # two guards don't sound alike
        self.assertLess(casting.voice("Tom", "deeper 1", sex=0).high, man.high)
        old, child = casting.voice("Tom", "", "an old man", sex=0), casting.voice("Tom", "", "a child", sex=0)
        self.assertTrue(old.high < man.high * 0.97 and old.fast < man.fast * 0.92 and child.sex == "child" and child.large < man.large, (man, old, child))  # one hears who is who
        self.assertTrue(all(casting.voice(name, "", "a halfling girl", race=3, sex=1).large >= casting.SMALL for name in ("Mia", "Ann", "Liv", "Eda")))  # below that nobody understands her
        self.assertEqual(casting.voice("Tom", "woman 1", sex=0).sex, "woman")  # what the user says goes first


class Sounds(unittest.TestCase):
    def test_lines_are_as_the_game_wants_them(self):
        with mock.patch.object(speaker, "SPEAKERS", [TONE]):
            loud, quiet, large = (wavebox.read(speaker.speak("Nobody enters the castle after dark.", casting.Voice(large=size, rough=0.5), way))
                                  for size, way in ((1.0, saying.USUAL), (1.0, saying.way_of("whispers")), (1.25, saying.USUAL)))
        self.assertEqual({one.rate for one in (loud, quiet, large)}, {speaker.RATE})
        top = lambda one: max(wavebox.louder(one))
        self.assertLess(top(quiet), top(loud) * 0.6)
        self.assertAlmostEqual(wavebox.seconds(large), wavebox.seconds(loud), delta=0.05)  # a large body doesn't make somebody slow
        self.assertGreater(wavebox.louder(loud)[2], 0.02)  # no silence at its beginning

    def test_each_speaker_says_what_it_costs(self):
        for one in speaker.SPEAKERS:
            self.assertTrue(one.license and one.about, one.name)
            self.assertFalse(one.size and "ask" not in one.about, f"{one.name} has to be fetched, so what the user hears about it says that they are asked")

    def test_what_windows_is_told(self):
        """One start for all lines, and no text of a user becomes a part of the program"""
        calls = []

        def run(command, who, timeout, folder, kind):
            wanted = speaker.json.loads(Path(folder, "lines.json").read_text("utf-8"))
            calls.append((command, wanted))
            for one in wanted:
                Path(one["file"]).write_bytes(wavebox.written(by_tone([speaker.Line("Hello there", casting.Voice(), saying.USUAL)])[0]))
            return speaker.subprocess.CompletedProcess(command, 0, "", "")
        with mock.patch.object(speaker.turns, "run", run):
            got = speaker.by_windows([speaker.Line("Salt & <bread>'; exit", casting.Voice(high=0.9), saying.USUAL), speaker.Line("Yes.", casting.Voice("woman", number=2), saying.USUAL)])
        (command, wanted), = calls
        self.assertEqual((len(got), [one["sex"] for one in wanted], [one["number"] for one in wanted]), (2, ["Male", "Female"], [1, 2]))
        self.assertEqual(wanted[0]["said"], '<prosody pitch="-10%" rate="+0%">Salt &amp; &lt;bread&gt;\'; exit</prosody>')
        self.assertNotIn("bread", " ".join(command))


    def test_a_voice_that_nobody_understands_is_told(self):
        text = "The soup is hot and the beds are clean."
        ear = TONE._replace(hear=lambda sounds: ["The soup is hot in the beds are clean", "who is a clean bat", "yes"][:len(sounds)])
        with mock.patch.object(speaker, "SPEAKERS", [ear]):
            self.assertEqual(speaker.unclear([(text, b"1"), ("Nobody enters the castle after dark.", b"2"), ("Halt!", b"3")]), ["Nobody enters the castle after dark."])
        with mock.patch.object(speaker, "SPEAKERS", [ear._replace(hear=lambda sounds: [])]):  # a Windows without one for English
            self.assertEqual(speaker.unclear([(text, b"1")]), [])


class InAModule(unittest.TestCase):
    """On paper: no toolset and no window"""
    def opened(self, **more):
        module = self.enterContext(paper.opened(world(), **more))
        module.call("new_area", name="Royal Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
        return module

    def said(self, module, tool, **given):
        return "\n".join(part for part in module.call(tool, **given) if isinstance(part, str))

    def lines(self, module, talk):
        return {line.text: line for line in dialogs.said_in(module.files()[f"{talk}.dlg"])}

    def test_a_king_and_his_servants(self):
        module = self.opened()
        self.said(module, "make_person", who="King Aldric, an old king who says 'Kneel!'\na servant who says 'The soup, my lord.'", area="Royal Hall", x=20, y=20)
        self.said(module, "write_conversation", name="king_aldric", lines=[{"text": "Kneel!", "replies": [{"text": "Never!", "replies": ["[shouts] Guards!", "*He turns away.*"]}]}], speaker="King Aldric")
        told = self.said(module, "give_voice", who="the king and his servants")
        self.assertIn("King Aldric: voice 1: a man's, 2 lines", told)
        self.assertIn("a tone in place of a voice", told)
        king, servant = self.lines(module, "king_aldric"), self.lines(module, "servant")
        hak = module.haks()["my_things"]
        self.assertTrue(all(f"{line.sound}.wav" in hak for line in (king["Kneel!"], king["[shouts] Guards!"], servant["The soup, my lord."])))
        self.assertEqual(king["*He turns away.*"].sound, "")
        self.assertEqual(module_check.variables_of(module_check.load_gff(module.files()["king_aldric.utc"])[0])[speech.HAS], "1")
        self.assertIn("all of it is spoken already", self.said(module, "give_voice", who="everybody"))
        # one voice is changed, and only his lines are spoken again
        with mock.patch.object(speaker, "spoken", wraps=speaker.spoken) as spoken:
            self.assertIn("deeper", self.said(module, "give_voice", who="the king sounds deeper"))
            self.assertEqual([len(call.args[0]) for call in spoken.call_args_list], [2])
        self.assertNotEqual(self.lines(module, "king_aldric")["Kneel!"].sound, king["Kneel!"].sound)
        self.assertEqual(self.lines(module, "servant"), servant)
        # one line is whispered, and stays so
        self.said(module, "give_voice", who="the king whispers 'Kneel!'")
        whispered = self.lines(module, "king_aldric")["Kneel!"]
        self.assertEqual(whispered.note, "[voice: whispers]")
        self.said(module, "give_voice", who="everybody")
        self.assertEqual(self.lines(module, "king_aldric")["Kneel!"], whispered)
        # nobody's voice is lost when it is taken away and given back
        self.said(module, "give_voice", who="the king: silent")
        self.assertEqual(self.lines(module, "king_aldric")["Kneel!"].sound, "")
        self.assertEqual(speech.loose(module.files()), ["new lines that nobody has spoken yet: 2 of King Aldric: give_voice(\"King Aldric\")"])
        self.said(module, "give_voice", who="the king")
        self.assertEqual(self.lines(module, "king_aldric")["Kneel!"].sound, whispered.sound)

    def test_a_line_that_says_how_it_is_meant_stays_so(self):
        """"Ysolde: an old man, deep, slow" made each line a tired one, and [whispers] and [laughs] were lost. So did "a cheerful cook": what is said of a whole voice counts for the lines that say nothing themselves"""
        module = self.opened()
        self.said(module, "make_person", who="Bess: a cook who says 'Eat!'", area="Royal Hall", x=20, y=20)
        talk = next(name[:-4] for name in module.files() if name.endswith(".dlg"))
        self.said(module, "write_conversation", name=talk, lines=[{"text": "Eat!", "replies": [{"text": "Why?", "replies": ["[whispers] It is poison.", "*laughs* It is soup."]}]}], speaker="Bess")
        for words, plain, tells in (("Bess: old, deep, slow", "", ""), ("Bess: tired", "tired", "each line tired, but not the 2 that say themselves how they are meant")):
            with mock.patch.object(speaker, "spoken", wraps=speaker.spoken) as spoken:
                told = self.said(module, "give_voice", who=words)
            self.assertEqual({line.text: line.way.name for call in spoken.call_args_list for line in call.args[0]} | {"It is poison.": "whispers", "It is soup.": "cheerful"}, {"Eat!": plain, "It is poison.": "whispers", "It is soup.": "cheerful"}, words)
            self.assertIn(tells, told)
            self.assertEqual("each line" in told, bool(plain), told)
        self.assertEqual([line.note for line in self.lines(module, talk).values() if line.text != "Why?"], ["[voice: tired]", "", ""])

    def test_a_computer_without_a_voice_goes_on_without_sound(self):
        module = self.opened(looks_first=True)
        self.said(module, "make_person", who="Bess: a cook who says 'Eat!'", area="Royal Hall", x=20, y=20)
        module.yes()
        before = module.files()
        with mock.patch.object(speaker, "SPEAKERS", []):
            told = self.said(module, "give_voice", who="Bess")
        self.assertIn(speaker.MUTE, told)
        self.assertNotIn("NOTHING WAS MADE YET", told)  # there is nothing to say yes to
        self.assertEqual((module.files(), module.haks()), (before, {}))

    def test_what_the_user_has_stays(self):
        module = self.opened()
        self.said(module, "make_person", who="Bess: a cook who says 'Eat!'", area="Royal Hall", x=20, y=20)
        talk = next(name[:-4] for name in module.files() if name.endswith(".dlg"))
        module.files()  # as it was saved
        module.check.kept[f"{talk}.dlg"] = dialogs.sounding(module.files()[f"{talk}.dlg"], {0: "my_own_eat"})
        self.assertIn("has a sound of the user's own, which stays", self.said(module, "give_voice", who="Bess"))
        self.assertEqual(self.lines(module, talk)["Eat!"].sound, "my_own_eat")
        self.said(module, "give_voice", who="Bess instead of her own")
        self.assertTrue(dialogs.is_spoken(self.lines(module, talk)["Eat!"].sound, talk))
        told = self.said(module, "give_voice", who="Zoe\nsay Eat as Eet")
        self.assertIn("NOBODY with a conversation is called 'Zoe'. There are: Bess", told)
        self.assertIn("Eat is said 'Eet' from now on", told)

    def test_what_is_said_in_passing_has_the_same_voice(self):
        module = self.opened()
        self.said(module, "make_person", who="Bess: a cook who says 'Eat!'", area="Royal Hall", x=20, y=20)
        bess = lambda: speech.load_gff(next(data for name, data in module.files().items() if name.endswith(".utc")))[0]
        self.assertEqual(shelf.aloud("bess", bess(), ["Eat!"]), {})  # she has no voice yet
        self.said(module, "give_voice", who="Bess")
        said = shelf.aloud("bess", bess(), ["Eat!", "*yawns*", "[whispers] Not that one."])
        self.assertEqual(list(said), ["Eat!", "[whispers] Not that one."])
        hak = module.haks()["my_things"]
        self.assertIn(said["Eat!"][1], hak.values())  # as she says it in her conversation
        self.assertTrue(all(len(name) <= 16 and data[:4] == b"RIFF" for name, data in said.values()))
        with mock.patch.object(speaker, "SPEAKERS", []):
            self.assertEqual(shelf.aloud("bess", bess(), ["Eat!"]), {})

    def test_it_is_heard_first(self):
        """A page with each line and two other voices, and nothing in the module before the yes. What was heard is what is made"""
        module = self.opened(looks_first=True)
        self.said(module, "make_person", who="Bess: a cook who says 'Eat!'", area="Royal Hall", x=20, y=20)
        module.yes()
        talk, before = next(name for name in module.files() if name.endswith(".dlg")), module.files()
        self.assertIn("NOTHING WAS MADE YET", self.said(module, "give_voice", who="Bess"))
        self.assertEqual((module.files(), module.haks()), (before, {}))
        scene = module.on_page()[-1]
        self.assertEqual((scene["title"], [part["by"] for part in scene["read"]]), ("Voices of Bess", ["Bess", "Bess", "Voice 2 for Bess", "Voice 3 for Bess"]))
        heard = [(aurora_mcp.page.folder / part["hear"]).read_bytes() for part in scene["read"] if "hear" in part]
        self.assertEqual(len(set(heard)), 3)
        self.said(module, "give_voice", who="voice 2 for Bess")  # instead of the first one
        with mock.patch.object(speaker, "spoken", side_effect=AssertionError("spoken again")):
            module.yes()
        self.assertEqual(module.haks()["my_things"][f"{dialogs.said_in(module.files()[talk])[0].sound}.wav"], heard[1])

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("speech"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, once docs/SPEED.md has them: trips.py write"""
        self.assertEqual(trips.too_many("speech"), [])


if __name__ == "__main__":
    unittest.main()
