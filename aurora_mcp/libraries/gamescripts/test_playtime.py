"""Tests of what takes longer while somebody plays without the game: a ship that sails for minutes, a screen that gets dark, and what a module writes into its databases. On the made-up game"""
import inspect
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402,F401  it opens the shelf
import browser  # noqa: E402
import enacting  # noqa: E402
import playbase  # noqa: E402
import playsteps  # noqa: E402
import playthrough  # noqa: E402
import test_playthrough  # noqa: E402
import test_smallgame  # noqa: E402
from nwn import gff  # noqa: E402

comp, PAGE = test_playthrough.comp, Path(__file__).resolve().parents[3] / "toolset" / "page"
SAILS = """void main() {
    object oPC = GetLastUsedBy();
    FadeToBlack(oPC, FADE_SPEED_FAST);
    AssignCommand(oPC, DelayCommand(1.5, JumpToObject(GetObjectByTag("BELOW"))));
    object oRat = GetObjectByTag("CAT");
    AssignCommand(oRat, DelayCommand(9.0, SpeakString("Far away", 2)));
    AssignCommand(oRat, DelayCommand(70.0, SpeakString("Land ahead!", 2)));
    DelayCommand(3.0, FadeFromBlack(oPC, FADE_SPEED_SLOW));
}"""
BANK = """void Asks(string sWords, string sWhat = "") {
    sqlquery q = SqlPrepareQueryCampaign("bank", sWords);
    if (sWhat != "") SqlBindString(q, "@what", sWhat);
    while (SqlStep(q)) SpeakString("row " + SqlGetString(q, 0) + ", " + IntToString(SqlGetInt(q, 0)));
}
void main() {
"""


@unittest.skipUnless(comp, "needs the compiler")
class Longer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {**test_playthrough.rooms(), **test_smallgame.functions()}

    def setUp(self):
        self.enterContext(mock.patch.dict(playthrough.GAMES, clear=True))
        self.now, self.done = {**self.files}, 0
        root, form = test_playthrough.playthrough.load_gff(self.now["hall.git"])
        for one in root["Placeable List"]:
            one["OnUsed"], one["Locked"], one["HasInventory"] = gff.ResRef("does"), gff.Byte(0), gff.Byte(0)
        root["TriggerList"], root["Encounter List"] = gff.List([]), gff.List([])
        from module_check import packed
        self.now["hall.git"] = packed(root, form)

    def script(self, text):
        self.now["does.nss"] = text.encode()
        self.now["does.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile("does")[0]

    def play(self, *deeds):
        new = [*([["begins", "hall", 1, 1]] if not self.done else []), *map(list, deeds)]
        said = playthrough.played(self.now, self.now.get, {"id": "me", "at": self.done, "deeds": new})
        self.assertEqual(said["wrong"], "")
        self.done = said["deeds"]
        return said

    def uses(self):
        return self.play(["uses", "hall/placeable/1", 5, 4])

    def words(self, said):
        return [words for _, words, _ in said["lines"]]

    def test_what_is_still_to_come_waits_for_them_in_the_other_place(self):
        """A passage of minutes ended after 60 seconds, for what came later was only named and then forgotten"""
        self.script(SAILS)
        on = self.uses()
        self.assertEqual((on["area"], on["went"]), ("cellar", 1.5))
        self.assertFalse([one for one in self.words(on) if "Land" in one or "Far" in one or "isn't played" in one])
        self.assertAlmostEqual(on["more"] + on["lasted"], 9, delta=0.1)
        near = self.play(["waits", on["more"]])
        self.assertTrue([one for one in self.words(near) if "Far away" in one], near["lines"])
        self.assertAlmostEqual(near["more"], 61, delta=0.2)
        self.assertFalse(self.words(self.play(["waits", 30])))
        last = self.play(["waits", 60])
        self.assertTrue([one for one in self.words(last) if "Land ahead!" in one], last["lines"])
        self.assertNotIn("more", last)
        self.assertNotIn("more", self.play(["waits", 5]))

    def test_a_camera_that_glides_is_one_thing(self):
        """A cutscene turns the camera twenty-five times in each second. That were more things than Play tells, so it broke off in the middle of it"""
        self.script('''void Turns(object oPC, float fWay) { AssignCommand(oPC, SetCameraFacing(fWay, 5.0, 70.0)); }
void Says(object oPC, string s, int nSeen) { PostString(oPC, s, 0, 0, 0, 1.0, nSeen, nSeen, 7700); }
void main() {
    object oPC = GetLastUsedBy();
    int n;
    SetCutsceneMode(oPC, TRUE);
    for (n = 1; n <= 500; n++) DelayCommand(n * 0.02, Turns(oPC, n * 0.5));
    for (n = 1; n <= 5; n++) DelayCommand(n * 0.07, Says(oPC, "The End", n * 50));
    DelayCommand(5.0, Says(oPC, "", 0));
    DelayCommand(12.0, Turns(oPC, 10.0));
    DelayCommand(13.0, SetCutsceneMode(oPC, FALSE));
}''')
        said = [one for one in self.words(self.uses()) + self.words(self.play(["waits", 14])) if "utscene" in one or "camera" in one or "You read:" in one]
        self.assertEqual(said, ["A cutscene begins for you", "The camera moves", "You read: The End", "The camera moves", "The cutscene is over for you"])

    def beating(self, text):
        self.script(text)
        self.now["module.ifo"] = test_playthrough.gff_of(b"IFO ", Mod_OnHeartbeat=gff.ResRef("does"))

    def test_the_heart_of_the_module_beats_every_six_seconds(self):
        """Hunger, undead that rise, a storm that comes: each system that lives in OnHeartbeat of the module did nothing in Play"""
        self.beating('void main() { SetLocalInt(GetModule(), "n", GetLocalInt(GetModule(), "n") + 1); SpeakString("beat " + IntToString(GetLocalInt(GetModule(), "n"))); }')
        self.play()
        said = [one for one in self.words(self.play(["waits", 20])) if "beat" in one]
        self.assertEqual(len(said), 3, said)
        self.assertEqual(len([one for one in self.words(self.play(["waits", 13])) if "beat" in one]), 2)

    def hearing(self, text, **more):
        self.script(text)
        self.now["module.ifo"] = test_playthrough.gff_of(b"IFO ", Mod_OnPlrChat=gff.ResRef("does"), **more)

    def test_what_they_type_is_heard_by_the_module(self):
        """A command such as "/roll" did nothing in Play: whatever hangs at OnPlayerChat never ran"""
        self.hearing('''void main() {
    string s = GetPCChatMessage();
    if (s == "/roll") { SetPCChatMessage(""); SpeakString("rolls for " + GetName(GetPCChatSpeaker())); }
    else SetPCChatMessage(s + ", loud " + IntToString(GetPCChatVolume()));
}''')
        self.assertEqual(self.words(self.play(["chats", "Hello"]))[-1:], ["you say: Hello, loud 0"])
        self.assertIn("you say: Hello, loud 2", self.words(self.play(["chats", "Hello", "SHOUT"])))
        said = self.words(self.play(["chats", "/roll"]))
        self.assertIn("nobody reads what you say, for a script takes it away", said)
        self.assertTrue([one for one in said if "rolls for" in one], said)

    def test_words_that_nobody_waits_for_are_said_aloud(self):
        self.hearing('void main() { SpeakString("heard " + GetPCChatMessage()); }', Mod_Entry_Area=gff.ResRef("hall"), Mod_Entry_X=gff.Float(1), Mod_Entry_Y=gff.Float(1), Mod_OnClientLeav=gff.ResRef("does"))
        said = playsteps.told(self.now, self.now.get, 'play: say "Is anybody there?", whisper Psst, leave the game', None)
        for words in ("you say: Is anybody there?", "heard Is anybody there?", "you say: Psst", "heard Psst", "You leave the game"):
            self.assertIn(words, said)
        self.assertNotIn("NOT DONE", said)

    def test_words_are_no_answer_where_nothing_hears_them(self):
        self.now["module.ifo"] = test_playthrough.gff_of(b"IFO ", Mod_Entry_Area=gff.ResRef("hall"), Mod_Entry_X=gff.Float(1), Mod_Entry_Y=gff.Float(1))
        self.assertIn("NOT DONE", playsteps.told(self.now, self.now.get, "play: say Hello", None))

    def test_a_script_that_another_one_hangs_somewhere_runs(self):
        """SetEventScript changed nothing in Play, and GetEventScript was a question to the user"""
        self.beating('''void main() {
    object oCat = GetObjectByTag("CAT");
    int nEvent = GetCurrentlyRunningEvent();
    if (nEvent == 5010) SpeakString("I fall");
    else if (nEvent == 5004) SpeakString(GetDamageDealtByType(64) > 0 ? "It burns" : "Only steel");
    else { SetEventScript(oCat, 5010, "does"); SetEventScript(oCat, 5004, "does"); SpeakString("now " + GetEventScript(oCat, 5010)); }
}''')
        key = next(key for key, one in self.world().places.items() if one.tag == "CAT")
        said = self.play(["fights", key, 5, 4, 0, True])
        words = self.words(said)
        self.assertTrue(any("now does" in one for one in words) and any("Only steel" in one for one in words) and any("I fall" in one for one in words), words)
        self.assertTrue(any(one["words"] == "Does your weapon deal divine damage?" for one in said["asked"]), said["asked"])

    def test_who_will_rise_lies_there_long_enough_to_be_stopped(self):
        """Undead that rise ten seconds after they fell rose within the same deed: nobody could use a stake on them, for there was no time at which they lay there"""
        self.beating('''void main() {
    object oCat = GetObjectByTag("CAT");
    if (GetCurrentlyRunningEvent() == 5010) { DelayCommand(1.0, SpeakString("I fall")); DelayCommand(10.0, SpeakString("I rise")); }
    else if (GetEventScript(oCat, 5010) != "does") { SetEventScript(oCat, 5010, "does"); SetIsDestroyable(FALSE, TRUE, TRUE, oCat); }
}''')
        key = next(key for key, one in self.world().places.items() if one.tag == "CAT")
        said = self.words(self.play(["fights", key, 5, 4, 0, True]))
        self.assertEqual((any("I fall" in one for one in said), any("I rise" in one for one in said)), (True, False), said)
        self.assertTrue(any("I rise" in one for one in self.words(self.play(["waits", 12]))))

    def test_who_stands_near_is_no_question(self):
        """"Is there another creature near it?", "Appearance type (Zombie)": it stands in the module what they are, and whether they are dead Play knows as well"""
        self.beating("""void main() {
    object o = GetNearestCreature(0, 6, GetFirstPC(), 1, 4, TRUE);
    SpeakString(GetName(o) + " of " + IntToString(GetAppearanceType(o)) + " " + GetSubRace(o) + "."); }""")
        self.now["hall.git"] = test_playthrough.rooms(**{"Creature List": [test_playthrough.thing("CAT", 7, FirstName=test_playthrough.in_words("Tom"), Race=gff.Byte(8)),
            test_playthrough.thing("MAN", 8, FirstName=test_playthrough.in_words("Udo"), Race=gff.Byte(6), Appearance_Type=gff.Word(288), Subrace=gff.CExoString("Vampire"))]})["hall.git"]
        self.play()
        said = self.play(["waits", 7])
        self.assertTrue(any("Udo of 288 Vampire." in one for one in self.words(said)), self.words(said))
        self.assertEqual([one["words"] for one in said["asked"] if "gold" not in one["words"]], [])

    def test_a_click_is_no_word_that_somebody_listens_for(self):
        """Each shop that opens with a click stayed shut in Play: a script asked for the number of the word that was heard, and got 0, as if somebody had said something"""
        self.script('void main() { if (GetListenPatternNumber() == -1) SpeakString("A click"); else SpeakString("A word"); }')
        self.now["hall.git"] = test_playthrough.rooms(**{"Creature List": [test_playthrough.thing("CAT", 7, FirstName=test_playthrough.in_words("Tom"), ScriptDialogue=gff.ResRef("does"))]})["hall.git"]
        said = self.play(["uses", "hall/creature/0", 5, 4])
        self.assertIn("Tom says: A click", self.words(said))
        self.assertFalse(any("pattern" in one["words"].lower() for one in said["asked"]), said["asked"])

    def world(self):
        return playthrough.Played(self.now, self.now.get)

    def test_time_goes_on_with_what_they_do_meanwhile(self):
        self.script(SAILS)
        self.uses()
        said = [self.play(["closes"]) for _ in range(5)]
        self.assertTrue(any("Far away" in one for row in said for one in self.words(row)))
        self.assertLess(said[-1]["more"], 61)

    def test_the_screen_gets_dark_and_bright_again(self):
        self.script(SAILS)
        on = self.uses()
        self.assertEqual([one[1] for one in on["veils"]], [True, False])
        self.assertEqual([round(one[0], 1) for one in on["veils"]], [0, 3])
        self.assertLess(on["veils"][0][2], on["veils"][1][2])  # FAST and SLOW
        self.assertEqual([one for one in self.words(on) if "screen" in one], ["The screen gets dark", "The screen gets bright again"])
        self.assertEqual(self.play(["waits", 1])["veils"], [])

    def test_nobody_waits_for_ever(self):
        self.script('void Tick() { SpeakString("tick"); DelayCommand(6.0, Tick()); } void main() { Tick(); }')
        self.assertEqual(len(self.words(self.uses())), 11)
        long = self.play(["waits", 1e9])
        self.assertAlmostEqual(long["lasted"], playthrough.PATIENT, delta=6)
        self.assertLessEqual(long["more"], 6)

    def test_an_agent_says_it_in_words(self):
        self.script(SAILS)
        told = playsteps.told(self.now, self.now.get, "play: in the hall, use Shelf, wait 10 seconds")
        self.assertIn("Far away", told)
        self.assertIn('More comes, the next in ', told)
        self.assertIn("Land ahead!", playsteps.told(self.now, self.now.get, "play on: wait two minutes"))
        for words, long in {"wait": 60, "wait a while": 60, "wait for 20 seconds": 20, "wait half a minute": 30, "wait 3 minutes": 180, "wait another 5 s": 5, "let time pass": 60, "wait until the ship arrives": 60}.items():
            does, given = playsteps.understood(words)
            asked = []
            with mock.patch.object(playsteps.Steps, "deed", lambda self, *deed: asked.append(deed)):
                getattr(playsteps.Steps.__new__(playsteps.Steps), does)(*given)
            self.assertEqual(asked, [("waits", long)], words)

    def test_a_module_keeps_what_it_writes_into_its_database(self):
        self.script(BANK + """
            Asks("CREATE TABLE IF NOT EXISTS boxes (what TEXT, many INTEGER DEFAULT 3)");
            Asks("INSERT INTO boxes (what) VALUES (@what)", "12 pears");
            Asks("SELECT what FROM boxes"); Asks("SELECT SUM(many) FROM boxes"); }""")
        self.assertEqual([one for one in self.words(self.uses()) if "row" in one], ["Shelf says: row 12 pears, 12", "Shelf says: row 3, 3"])
        self.assertIn("Shelf says: row 6, 6", self.words(self.uses()))  # both are in it now

    def test_a_mistake_in_a_question_is_told_and_no_question_leads_out(self):
        for sql, says in {"SELECT what FROM nowhere": "no such table: nowhere", "ATTACH DATABASE 'c:/more.db' AS more": "not authorized", "PRAGMA max_page_count = 9999999": "not authorized", "SELECT load_extension('x')": "not authorized to use function: load_extension",
                          "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n": "it takes too long", "SELECT LENGTH(ZEROBLOB(90000000))": "string or blob too big"}.items():
            with self.subTest(sql):
                self.now, self.done = {**self.now}, 0
                self.script(BANK + f'Asks("{sql}"); }}')
                with mock.patch.dict(playthrough.GAMES, clear=True), mock.patch.object(playbase, "STEPS", 200_000):
                    said = self.uses()
                self.assertEqual([one for _, one, kind in said["lines"] if kind == "wrong"], [f'The database "bank" says: {says}'])

    def test_each_function_takes_what_the_game_hands_to_it(self):
        """The compiler puts what nobody wrote, such as OBJECT_SELF, into the script. "Who opened this?" fell over it, and with it each chest whose script asks so"""
        rows, wrong = re.findall(r"^\w+ (\w+)\((.*?)\);", test_smallgame.functions()["nwscript.nss"].decode(), re.M), []
        for name, takes in rows:
            does = getattr(playthrough.Played, f"_{name}", None)
            if does is None or name in enacting.PLAIN:
                continue
            many = 2 + len([one for one in takes.split(",") if one.strip()])
            try:
                inspect.signature(does).bind(*range(many))
            except TypeError:
                wrong.append(name)
        self.assertEqual(wrong, [])

    def test_a_thing_that_was_given_to_the_bank_comes_back(self):
        self.script("""void main() {
            object oPC = GetLastUsedBy(), oItem = CreateItemOnObject("zz_potion", oPC, 1, "MINE");
            SetLocalInt(oItem, "old", 7);
            sqlquery q = SqlPrepareQueryCampaign("bank", "CREATE TABLE box (item TEXT)"); SqlStep(q);
            q = SqlPrepareQueryCampaign("bank", "INSERT INTO box VALUES (@item)"); SqlBindObject(q, "@item", oItem, TRUE); SqlStep(q);
            DestroyObject(oItem);
            q = SqlPrepareQueryCampaign("bank", "SELECT item FROM box"); SqlStep(q);
            object oNew = SqlGetObject(q, 0, GetLocation(oPC), oPC, TRUE);
            SpeakString(GetTag(oNew) + IntToString(GetLocalInt(oNew, "old")) + (oNew == oItem ? "the same" : "a new one")); }""")
        said = self.uses()
        self.assertIn("Shelf says: MINE7a new one", self.words(said))
        self.assertEqual(said["items"], [["Healing draught", 1]])


@unittest.skipUnless(shutil.which("node"), "Node.js is not here")
class InTheWindow(unittest.TestCase):
    """toolset/page/passing.js without a browser: a clock that is moved on by hand"""
    def of(self, script):
        code = f"""
const {{ Passing }} = await import({json.dumps((PAGE / "passing.js").as_uri())});
globalThis.document = {{ createElement: () => ({{ style: {{}}, on: false, classList: {{ toggle(name, on) {{ veil.on = on; }} }}, remove() {{ veil.gone = true; }} }}) }};
const veil = {{ on: false }}, deeds = [], said = [], play = {{ wait: new Set(), says: (...words) => said.push(words), deed: (...what) => deeds.push(what), later(seconds, run) {{ if (seconds < 0.05) {{ run(); return undefined; }} const one = {{ seconds, run }}; this.wait.add(one); return one; }} }};
const goes = () => {{ const [one] = [...play.wait].sort((a, b) => a.seconds - b.seconds); play.wait.delete(one); one.run(); return one.seconds; }};
const passing = new Passing(play, {{ before() {{}} }});
console.log(JSON.stringify((() => {{ {script} }})()));"""
        got = subprocess.run([shutil.which("node"), "--input-type=module", "-e", code], capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=60, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.returncode, got.stderr), (0, ""))
        return json.loads(got.stdout)

    def test_the_window_asks_when_the_next_thing_is_due(self):
        self.assertEqual(self.of("passing.goesOn({ more: 9, lasted: 3 }); const first = goes(); passing.goesOn({ more: 5, lasted: 0 }); passing.goesOn({ more: 4, lasted: 0 }); const many = play.wait.size, next = goes(); passing.goesOn({}); "
                                 "return [first, many, next, deeds, play.wait.size];"), [12, 1, 4, [["waits", 9], ["waits", 4]], 0])

    def test_nobody_is_asked_for_ever_while_they_are_away(self):
        many, again = self.of("let many = 0; passing.goesOn({ more: 6 }); while (play.wait.size) { goes(); many += 1; passing.goesOn({ more: 6 }); } passing.does(); passing.goesOn({ more: 6 }); return [many, play.wait.size];")
        self.assertEqual((many, again), (101, 1))

    def test_what_has_been_waited_for_happens_at_once(self):
        said = '{ lines: [[0.4, "old", "says"], [9.5, "new", "says"]], changes: [[9, "key", {}]], sounds: [], veils: [[9.2, true, 1]], came: [{ key: "a", since: 9.1 }], went: 10.5, lasted: 9.5 }'
        now = self.of(f'return Passing.since({said}, [["waits", 9]]);')
        self.assertEqual((now["lines"], now["changes"], now["veils"], now["came"][0]["since"], now["went"], now["lasted"]), ([[0, "old", "says"], [0.5, "new", "says"]], [[0, "key", {}]], [[0.2, True, 1]], 0.1, 1.5, 0.5))
        self.assertEqual(self.of(f'return Passing.since({said}, [["uses", "a"]]).went;'), 10.5)

    def test_a_dark_screen_gets_bright_again_at_the_latest_after_a_while(self):
        """Else whoever plays would sit before a black picture, and wouldn't know why"""
        self.assertEqual(self.of("passing.shows([[0, true, 1]]); const dark = veil.on; goes(); return [dark, veil.on, said.length, said[0][1]];"), [True, False, 1, "wrong"])
        self.assertEqual(self.of("passing.shows([[0, true, 1], [2, false, 1]]); goes(); passing.over(); return [veil.on, play.wait.size, said.length, veil.gone];"), [False, 0, 0, True])


if __name__ == "__main__":
    unittest.main()
