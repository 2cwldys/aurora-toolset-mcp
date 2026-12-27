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
import colortext  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import portrait  # noqa: E402
import saying  # noqa: E402
import shelf  # noqa: E402
import shelving  # noqa: E402
import speaker  # noqa: E402
import speech  # noqa: E402
import test_smallgame  # noqa: E402
import trips  # noqa: E402
import wavebox  # noqa: E402

REAL = {one.name: one for one in speaker.SPEAKERS}


def by_tone(lines):
    """A tone as long as the text, as high as the voice: for tests, the same on every computer"""
    out = []
    for line in lines:
        high, fast = speaker.tuned(line)
        turn = 2 * math.pi * (110 if line.voice.sex == "man" else 190) * high / speaker.RATE
        out.append(wavebox.Sound(speaker.RATE, array.array("h", (int(9000 * math.sin(n * turn)) for n in range(int(speaker.RATE * (0.2 + len(line.text) * 0.02) / fast))))))
    return out


TONE = speaker.Speaker("tone", "a tone in place of a voice", lambda: True, by_tone)


class Kokoro:
    """What tools/extra_voices.py would do"""
    title, mixed, nature = "The speaker", staticmethod(lambda sex, who, born, whispers: {f"{sex} {who} {born} {whispers}": 1.0}), staticmethod(lambda voice, born: 0.9 if born < 0.95 else 1.0)

    def __init__(self):
        self.here, self.fails, self.kept, self.wanted = False, "", {}, []

    def installed(self):
        return self.here

    def unfit(self):
        return ""

    def to_download(self):
        return 379_000_000

    def costs(self):
        return "379 MB from files.pythonhosted.org and huggingface.co"

    def install(self, tells):
        if self.fails:
            raise ValueError(self.fails)
        self.here = True

    def notes(self):
        return self.kept

    def is_due(self):
        return False

    def speak(self, lines):
        self.wanted += lines
        return [wavebox.written(wavebox.Sound(24000, array.array("h", [900, -900] * 12000))) for _ in lines]


class NoCard:
    """The lively voices on a computer whose graphics card can't carry them"""
    installed, unfit = staticmethod(lambda: False), staticmethod(lambda: "no card")
    notes = staticmethod(dict)


class Actors(Kokoro):
    """What tools/extra_actors.py would do: a first line becomes codes, and who has codes keeps them"""
    title = "The voice actors"

    def __init__(self):
        super().__init__()
        self.here, self.voices = True, []

    def costs(self):
        return "6.4 GB from download-r2.pytorch.org, files.pythonhosted.org and huggingface.co"

    def speak(self, voices, lines):
        self.voices.append(voices)
        return super().speak(lines), {name: one | {"codes": one["codes"] or f"codes {len(self.voices)}"} for name, one in voices.items()}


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
        for line, text, how in (("<emote>laughs</emote> Mind the <red>forge</red>, <FirstName>.", "Mind the forge.", "cheerful"), ("<emote>*bows*</emote> My lord.", "My lord.", ""), ("<whisper>Come closer.</whisper>", "Come closer.", "whispers"),
                                ("<shout>To arms!</shout>", "To arms!", "shouts"), ("Hand me the <c\xfe  >sword</c>.", "Hand me the sword.", "")):  # in color, as words and as the game has them
            for written in (line, colortext.written(line), colortext.within(line)):
                said = saying.said(written)
                self.assertEqual((said.text, said.way.name), (text, how), written)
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

    def test_what_was_spoken_before_keeps_its_name(self):
        """A .wav is called after the voice, among others. A new field of it would have renamed all that users have in their haks"""
        self.assertEqual(repr(casting.Voice("woman", 1.05, 0.95, 1.0, 0.2, 3, "abc", 1.1)), "Voice(sex='woman', high=1.05, large=0.95, fast=1.0, rough=0.2, number=3)")

    def test_who_gets_deeper_stays_the_same_person(self):
        dwarf, deeper, other = casting.voice("Tom", "", race=0, sex=0), casting.voice("Tom", "deeper 1", race=0, sex=0), casting.voice("Tom", "2", race=0, sex=0)
        self.assertEqual((dwarf.who, dwarf.born), (deeper.who, deeper.born))
        self.assertLess(deeper.high, dwarf.high)
        self.assertLess(dwarf.born, 1)
        self.assertNotEqual(dwarf.who, other.who)  # "another voice" is another one

    def test_what_kokoro_is_told(self):
        kokoro = Kokoro()
        with mock.patch.object(speaker.NATURAL, "extra", kokoro):
            sounds = speaker.by_kokoro([speaker.Line("Little people.", casting.Voice(high=0.8, large=1.25, who="grom", born=0.8), saying.USUAL), speaker.Line("Hush.", casting.Voice("woman", who="sera"), saying.way_of("whispers"))])
        self.assertEqual([one["voice"] for one in kokoro.wanted], [{"man grom 0.8 False": 1.0}, {"woman sera 1.0 True": 1.0}])
        self.assertAlmostEqual(kokoro.wanted[0]["high"], 0.8 * 1.25 / 0.9)  # his voice is deep already, and his large body makes it deeper afterwards
        self.assertEqual({one.rate for one in sounds}, {24000})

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


class Portraits(unittest.TestCase):
    """What a voice is like, in words"""
    def test_everybody_is_somebody_else_and_stays_so(self):
        one = lambda name, about="", race=6, sex=0, kept="1": casting.voice(name, kept, about, race, sex).like
        self.assertEqual(one("Grom", race=0), one("Grom", race=0))
        self.assertEqual(len({(like.how, like.seed) for like in (one(f"Guard {n}") for n in range(40))}), 40)
        self.assertIn("Female, a hearty dwarf with a thick Glaswegian Scottish accent, low, full voice", one("Helga", race=0, sex=1).how)
        self.assertIn("a child of about ten years", one("Tim", "a little boy who says 'Hello!'").how)
        self.assertTrue(one("Bess", "a plump cook who says 'Eat!'").how.endswith("That is a plump cook."))
        self.assertEqual({*portrait.TRAITS, *portrait.KINDS, *portrait.STEPS, "man", "woman"}, {trait.name for trait in casting.TRAITS})  # none without words
        self.assertEqual({*portrait.MOODS}, {way.name for _, way in saying.WAYS})

    def test_whatever_stands_in_a_module_does_no_harm(self):
        like = portrait.Portrait("a dwarf", "Halt!", 3, "1", "codes")
        self.assertEqual(portrait.read(like.kept()), like)
        for text in ("", "no", "AAAA", like._replace(codes="").kept(), like._replace(seed="3").kept(), like.kept()[:-6]):
            self.assertIsNone(portrait.read(text), text)

    def test_the_newest_words_of_the_user_stay(self):
        kept = casting.merged("dwarf 2", [], 0, "with a French accent")
        self.assertEqual(kept, "dwarf 2 ~ with a French accent")
        kept = casting.merged(kept, casting.heard("deeper")[0], 0, "as if he had a cold")
        self.assertEqual(kept, "dwarf deeper 2 ~ with a French accent; as if he had a cold")
        self.assertEqual(casting.told(kept, casting.voice("Grom", kept)), "voice 2: a man's, dwarf, deeper, with a French accent; as if he had a cold")
        for n in range(40):
            kept = casting.merged(kept, [], 0, f"wish {n}")
        self.assertTrue(kept.endswith("wish 39") and len(kept) < 330)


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

    def test_natural_voices_come_once_the_user_wants_them(self):
        """Until then the plain voice speaks. Then they are fetched, and heard before anything is made"""
        module, kokoro = self.opened(looks_first=True), Kokoro()
        self.enterContext(mock.patch.object(speaker.ACTORS, "extra", NoCard))
        self.said(module, "make_person", who="Bess: a cook who says 'Eat!'", area="Royal Hall", x=20, y=20)
        module.yes()
        self.enterContext(mock.patch.multiple(speaker.NATURAL, extra=kokoro, download=None))
        self.enterContext(mock.patch.object(speaker, "given_up", []))
        self.enterContext(mock.patch.object(speaker, "SPEAKERS", [REAL["Kokoro"]._replace( there=speaker.natural, speak=speaker.by_kokoro), TONE]))
        self.enterContext(mock.patch.object(speaker.allowed, "online", lambda what: None))
        self.assertEqual((speaker.now().name, speaker.lacking()), ("tone", False))
        self.assertIn("The plain voice of this computer speaks here.", speaker.offered("give_voice", {"who": "Bess"}))
        self.assertIn("379 MB from files.pythonhosted.org and huggingface.co", speaker.offered("give_voice", {"who": "Bess"}))
        self.assertEqual(speaker.offered("make_thing", {"what": "a lamp"}), "")
        speaker.os.environ["AURORA_NATURAL_VOICES"] = "on"  # paper.opened puts it back
        kokoro.fails = "huggingface.co does not answer"
        self.assertIn("The speaker isn't ready: huggingface.co does not answer\nUntil that works, the plain voice of this computer speaks", self.said(module, "give_voice", who="Bess"))
        self.assertIn("NOTHING WAS MADE YET", self.said(module, "give_voice", who="Bess"))  # and so it does
        self.assertEqual(kokoro.wanted, [])
        kokoro.fails = ""
        speaker.given_up.clear()
        self.assertIn("The natural voices are here now. Call this again", self.said(module, "give_voice", who="Bess"))
        self.assertIn("NOTHING WAS MADE YET", self.said(module, "give_voice", who="Bess"))
        self.assertEqual(({one["text"] for one in kokoro.wanted}, speaker.offered("give_voice", {})), ({"Eat!"}, ""))
        kokoro.kept = {"fault": "DLL load failed"}  # they are here and don't work: nobody has to be silent for that
        self.assertEqual(speaker.now().name, "tone")
        kokoro.kept = {}
        speaker.os.environ["AURORA_NATURAL_VOICES"] = "off"
        self.assertEqual(speaker.now().name, "tone")

    def test_a_yes_on_the_card_is_a_yes_to_what_it_names(self):
        allowed, kokoro = [], Kokoro()
        with mock.patch.object(speaker.allowed, "go_online", lambda *given: allowed.append(given)), mock.patch.object(speaker.NATURAL, "extra", kokoro), mock.patch.object(speaker.ACTORS, "extra", NoCard), mock.patch.object(speaker, "given_up", ["no network"]):
            self.assertIn("Call give_voice again with the same words", speaker.wanted("give_voice", {"who": "Bess"}))
            self.assertEqual((allowed, speaker.given_up), ([("speaker", True)], []))
            speaker.wanted("", {})  # the switch alone names no size, so they are asked for that when it is needed
            self.assertEqual(len(allowed), 1)

    def acted(self):
        """A module with a dwarf in it, on a computer with the lively voices -> (module, the voices)"""
        module, actors = self.opened(), Actors()
        self.said(module, "make_person", who="Grom: an old dwarf who says 'Halt! Who goes there?'", area="Royal Hall", x=20, y=20)
        self.enterContext(mock.patch.object(speaker.ACTORS, "extra", actors))
        self.enterContext(mock.patch.object(speaker, "SPEAKERS", [REAL["Actors"]._replace(there=lambda: True), TONE]))
        return module, actors

    def kept_first(self, module):
        return portrait.read(str(module_check.variables_of(module_check.load_gff(module.files()["grom.utc"])[0]).get(speech.FIRST, "")))

    def test_whoever_comes_back_later_gets_the_same_voice(self):
        """The owner: three lines of one dwarf mustn't sound like three people. The first line lies with the person, so another computer goes on from it, too"""
        module, actors = self.acted()
        self.said(module, "give_voice", who="Grom")
        first = self.kept_first(module)
        self.assertEqual((first.codes, first.said), ("codes 1", portrait.KINDS["dwarf"][1]))
        self.assertIn("Male, a hearty dwarf with a thick Glaswegian Scottish accent", first.how)
        self.assertIn("very old", first.how)
        self.assertTrue(first.how.endswith("That is an old dwarf."), first.how)
        # another computer: nothing is left there of what was spoken before, and he has more to say
        for file in (speech.folder() / "voices").iterdir():
            file.unlink()
        self.said(module, "write_conversation", name="grom", lines=[{"text": "[whispers] The king is dead."}, {"text": "Halt! Who goes there?"}], speaker="Grom")
        self.said(module, "give_voice", who="Grom")
        self.assertEqual([one["codes"] for one in actors.voices[-1].values()], ["codes 1"])
        self.assertEqual(self.kept_first(module), first)
        self.assertIn("whispers now", next(one["how"] for one in actors.wanted if one["text"] == "The king is dead."))

    def test_a_voice_is_adjusted_until_the_user_likes_it(self):
        """In any words, which only these voices understand. Each time that is another first line, and who takes the old one again gets the old one"""
        module, actors = self.acted()
        self.said(module, "give_voice", who="Grom")
        first, sound = self.kept_first(module), self.lines(module, "grom")["Halt! Who goes there?"].sound
        told = self.said(module, "give_voice", who="Grom: with a Norwegian accent, much more tired of life")
        self.assertNotIn("NOT KNOWN", told)
        second = self.kept_first(module)
        self.assertIn("Most important: with a Norwegian accent, much more tired of life.", second.how)
        self.assertNotEqual((second.codes, self.lines(module, "grom")["Halt! Who goes there?"].sound), (first.codes, sound))
        self.said(module, "give_voice", who="Grom: deeper")  # what was said before stays
        third = self.kept_first(module)
        self.assertTrue("Norwegian" in third.how and "clearly deeper than usual" in third.how, third.how)
        self.said(module, "give_voice", who="Grom: another voice")
        self.assertNotEqual(self.kept_first(module).seed, third.seed)
        self.assertEqual(len({one for voices in actors.voices for one in voices}), 4)

    def test_what_was_heard_in_the_preview_is_what_goes_in(self):
        module, actors = self.acted()
        heard = speech.sound_of(speech.Plan("Grom").lines)
        self.said(module, "give_voice", who="Grom")
        self.assertEqual((self.kept_first(module).codes, len(actors.voices), {*heard}), ("codes 1", 1, {self.lines(module, "grom")["Halt! Who goes there?"].sound}))

    def test_whoever_has_the_smaller_voices_keeps_them_and_hears_once_of_the_others(self):
        """6 GB never come by themselves, not even for somebody who has said yes to 380 MB"""
        small, large = Kokoro(), Actors()
        small.here, large.here = True, False
        with mock.patch.object(speaker.NATURAL, "extra", small), mock.patch.object(speaker.ACTORS, "extra", large), mock.patch.object(speaker, "told_once", []), mock.patch.object(speaker, "SPEAKERS", [*REAL.values()]), mock.patch.dict(speaker.os.environ, AURORA_NATURAL_VOICES="on"):
            self.assertEqual((speaker.now().name, speaker.lacking(), speaker.offered("give_voice", {})), ("Kokoro", False, ""))
            self.assertIn("6.4 GB", speaker.livelier())
            self.assertEqual(speaker.livelier(), "")
            large.here = True
            self.assertEqual(speaker.now().name, "Actors")
            large.kept = {"fault": "the driver is too old"}
            self.assertEqual((speaker.now().name, speaker.best()), ("Kokoro", speaker.NATURAL))

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("speech"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, once docs/SPEED.md has them: trips.py write"""
        self.assertEqual(trips.too_many("speech"), [])


if __name__ == "__main__":
    unittest.main()
