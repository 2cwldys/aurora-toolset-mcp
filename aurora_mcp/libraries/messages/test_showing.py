"""Tests of the script that shows a text for a moment: it is compiled from its source and run here, without the game, by the machine of the library "life". What a text looks like on the screen only the game
can show: here it is seen what is shown, to whom, where, for how long, and how often"""
import json
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1] / "life")]  # the engine, and the library with the machine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import terrain  # noqa: E402
import test_smallgame  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import test_scripts  # noqa: E402

SCRIPTS, SCRIPT, NOBODY = Path(__file__).with_name("scripts"), "au_show", test_scripts.NOBODY
ENTERS, LEAVES, STEPS, STEPS_OFF, USED, OPENED, BROKEN, DOOR_OPENS, DOOR_BREAKS, DIES = 4002, 4003, 7001, 7002, 9012, 9008, 9002, 10000, 10003, 5010
RED, WHITE = 0xCC3030FF, 0xFFFFFFFF


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Stage(test_scripts.World):
    """rows: those of the thing, the area or the trigger on which the script hangs. One player is there, and another one of the same party"""
    def __init__(self, *rows, talk="", **more):
        test_scripts.built.setdefault(SCRIPT, Compiler(source, debug_info=True).compile(f"{SCRIPT}.nss")[:2])
        super().__init__({"vars": {"AU_SHOWS": len(rows)} | {f"AU_SHOW_{n}": row for n, row in enumerate(rows, 1)} | more.pop("vars", {})}, {"name": "Hero", "pc": True}, {"name": "Friend", "pc": True},
                         {"name": "Stranger", "pc": True, "party": 2}, {"name": "Far away", "pc": True, "area": Object(901)}, {"name": "Wolf", "master": Object(2)}, **more)
        self.hero, self.wolf, self.talk, self.stored = Object(2), Object(6), talk, {}

    def comes(self, event=ENTERS, who=None, wait=60):
        """What is shown until so many seconds later -> [(kind, to whom, the rest)]"""
        self.happens(event, SCRIPT, who=who or self.hero)
        begun = len(self.did)
        self.passes(wait)
        return [(one[0], self.one(one[1]).get("name"), *one[2:]) for one in self.did[begun:]]

    def texts(self, *args, **more):
        """[(to whom, text, x, y, anchor, seconds, color, color in the end)] of what stands on the screen"""
        return [one[1:8] + (one[8],) for one in self.comes(*args, **more) if one[0] == "PostString" and one[2]]

    # ---- what the script asks --------------------------------------------------------------------------
    GetEnteringObject = GetExitingObject = GetLastUsedBy = GetPCSpeaker = lambda self, *_: self.event.get("who", NOBODY)
    GetLastOpenedBy = GetLastKiller = lambda self, *_: self.event.get("who", NOBODY)
    GetScriptParam = lambda self, name: self.talk
    GetMaster = lambda self, who, *_: self.one(who).get("master", NOBODY)
    GetFactionEqual = lambda self, a, b: int(self.one(a).get("party", 1) == self.one(b).get("party", 1))
    GetCampaignInt = lambda self, base_, name, who, *_: self.stored.get((name, who), 0)
    GetStringUpperCase = lambda self, text: text.upper()
    StringToFloat = lambda self, text: float(text or 0)
    JsonParse = lambda self, text, *_: json.loads(text)
    JsonString = lambda self, text: text
    JsonArray = lambda self: []
    JsonArrayInsert = lambda self, those, one, *_: [*those, one]
    JsonObjectSet = lambda self, whole, key, value: {**whole, key: value}

    def SetCampaignInt(self, base_, name, value, who, *_):
        self.stored[name, who] = value

    def GetFirstPC(self, *_):
        self.players = [who for who, one in self.beings.items() if one.get("pc")]
        return self.GetNextPC()

    def GetNextPC(self, *_):
        return self.players.pop(0) if self.players else NOBODY


class Showing(unittest.TestCase):
    ROW = "when=enter | how=screen | at=top | for=5 | color=cc3030 | often=once | after=1 | id=aa | text=You feel a cold breath."

    def test_it_stands_on_the_screen_and_goes_away(self):
        stage = Stage(self.ROW)
        (who, text, x, y, anchor, seconds, color, end), = stage.texts()
        self.assertEqual((who, text, seconds), ("Hero", "You feel a cold breath.", 5.0))
        self.assertEqual((color & 0xFFFFFFFF, end & 0xFFFFFFFF), (RED, 0xCC303000))  # it fades, for in the end one looks through it
        self.assertEqual((x, anchor), (-11, 4))
        self.assertLess(y, 0)  # above the middle

    def test_once_is_once_for_each_player(self):
        stage = Stage(self.ROW)
        self.assertEqual([len(stage.texts()), len(stage.texts()), len(stage.texts(who=Object(3)))], [1, 0, 1])
        self.assertEqual(len(Stage(self.ROW.replace("once", "always")).texts()), 1)


    def test_where_it_stands(self):
        """Counted in letters from the middle of the screen or from an edge, and never out of it"""
        places = {}
        for at in ("top", "middle", "bottom", "top left", "top right", "bottom left", "bottom right"):
            lines = Stage(f"how=screen | at={at} | for=4 | text=Beware\nof the dog").texts()
            self.assertEqual([one[1] for one in lines], ["Beware", "of the dog"], at)
            self.assertEqual(lines[1][3] - lines[0][3], 1, at)  # one below the other
            places[at] = [one[2:5] for one in lines]
        self.assertEqual([places[at][0][1] for at in ("top", "middle", "bottom")], [-12, -1, 8])
        self.assertEqual({one[2] for at in ("top", "middle", "bottom") for one in places[at]}, {4})
        self.assertEqual((places["top left"][0], places["bottom right"][0], places["bottom right"][1]), ((2, 2, 0), (-8, -4, 0), (-12, -4 + 1, 0)))

    def test_a_new_text_takes_the_place_of_the_old_one(self):
        """The old one had three lines and the new one has one: the other two are wiped away"""
        stage = Stage("text=One\nTwo\nThree")
        numbers = [one[9] for one in stage.comes() if one[0] == "PostString"]
        self.assertEqual((len(numbers), len(set(numbers))), (6, 6))
        other = Stage("text=New")
        self.assertEqual([one[9] for one in other.comes() if one[0] == "PostString"], numbers)
        self.assertEqual([one[2] for one in other.comes() if one[0] == "PostString"], ["New", "", "", "", "", ""])
        self.assertFalse(set(numbers) & {one[9] for one in Stage("at=top left | text=New").comes() if one[0] == "PostString"})

    def test_who_sees_it(self):
        seen = lambda who: [one[0] for one in Stage(f"who={who} | text=Hush!").texts()]
        self.assertEqual([seen(who) for who in ("one", "party", "area", "all")], [["Hero"], ["Hero", "Friend"], ["Hero", "Friend", "Stranger"], ["Hero", "Friend", "Stranger", "Far away"]])

    def test_over_the_head_in_the_chat_and_in_a_window(self):
        self.assertEqual(Stage("how=above | chat=1 | text=I should not be here.").comes(), [("FloatingTextStringOnCreature", None, Object(2), 0, 1)])
        self.assertEqual(Stage("how=above | text=Hm.").comes()[0][-1], 0)  # not in the chat
        self.assertEqual(Stage("how=chat | text=You feel watched.").comes(), [("SendMessageToPC", "Hero", "You feel watched.")])
        self.assertEqual([one[0] for one in Stage("how=screen | chat=1 | text=Hm.").comes()][-1], "SendMessageToPC")
        (kind, who, window, *_), = Stage("how=window | title=A letter | text=Meet me | at midnight.\nB.").comes()
        self.assertEqual((kind, who, window["title"], window["root"]["children"][0]["value"]), ("NuiCreate", "Hero", "A letter", "Meet me | at midnight.\nB."))  # a text may hold what parts the rest

    def test_over_somebody_else_they_say_it(self):
        """Once, though there are four players, and nobody says anything who is dead or no longer there"""
        row = "when=enter | how=above | over=T5 | after=2 | text=Welcome!"
        for more, says in (({}, [("says", "Welcome!")]), ({"dead": True}, []), ({"tag": "GONE"}, [])):
            stage = Stage(row)
            stage.beings[Object(5)] |= {"pc": False, "area": stage.beings[Object(1)]["area"]} | more
            stage.happens(ENTERS, SCRIPT, who=stage.hero)
            self.assertEqual([one for one in stage.did if one[0] == "says"], [])
            stage.passes(3)
            self.assertEqual([one for one in stage.did if one[0] in ("says", "FloatingTextStringOnCreature")], says, more)

    def test_black_goes_away_again(self):
        """Whoever stays in the dark for ever can't play on"""
        stage = Stage("how=black | for=6 | text=Three days later")
        stage.happens(ENTERS, SCRIPT, who=stage.hero)
        at = lambda: [one[0] for one in stage.did if "Black" in one[0]]
        stage.passes(5)
        self.assertEqual(at(), ["BlackScreen"])
        stage.passes(2)
        self.assertEqual(at(), ["BlackScreen", "FadeFromBlack"])

    def test_once_for_ever_is_kept(self):
        """Once: until the game is left. For ever: also after it was loaded or the server began anew"""
        row = "often=ever | id=x1 | text=The gate opens."
        stage = Stage(row)
        self.assertEqual(len(stage.texts()), 1)
        again = Stage(row)
        again.stored = stage.stored
        self.assertEqual(again.texts(), [])

    def test_it_waits_for_its_event(self):
        """Used, opened, broken, died, left: each row for its own"""
        rows = [f"when={when} | text={when}" for when in ("enter", "leave", "used", "opened", "broken", "dies")]
        for event, when in ((ENTERS, "enter"), (LEAVES, "leave"), (STEPS, "enter"), (STEPS_OFF, "leave"), (USED, "used"), (OPENED, "opened"), (DOOR_OPENS, "opened"), (BROKEN, "broken"), (DOOR_BREAKS, "broken"), (DIES, "dies")):
            self.assertEqual([one[1] for one in Stage(*rows).texts(event)], [when], event)
        self.assertEqual(Stage(*rows).texts(who=Object(6)), [])  # a wolf that walks in reads nothing
        self.assertEqual([one[0] for one in Stage(*rows).texts(DIES, who=Object(6))], ["Hero"])  # but what it kills, its master has killed

    def test_what_was_there_before_still_runs(self):
        stage = Stage("when=used | text=Click.", vars={"AU_SHOW_NEXT_USED": "my_lever"})
        stage.happens(USED, SCRIPT, who=stage.hero)
        self.assertIn(("script", "my_lever"), stage.did)

    def test_two_scripts_that_call_each_other_come_to_an_end(self):
        """A text at the chest, and later an ambush at the same chest: that script keeps this one as what was there before, and this one keeps that one"""
        class Ring(Stage):
            calls = 0

            def ExecuteScript(self, name, *_):
                self.calls += 1
                if self.calls < 9:
                    test_scripts.Machine(SCRIPT, self, self.me).run()

        stage = Ring("when=used | text=Click.", vars={"AU_SHOW_NEXT_USED": "au_ambush"})
        self.assertEqual([one[0] for one in stage.texts(USED)], ["Hero"])  # shown, and once
        self.assertEqual(stage.calls, 1)
        self.assertEqual(len(stage.texts(USED)), 1)  # and the next time again

    def test_at_night_and_after_a_while(self):
        row = "only=night | after=3 | text=An owl cries."
        self.assertEqual((Stage(row).texts(), len(Stage(row, night=1).texts())), ([], 1))
        stage = Stage(row, night=1)
        self.assertEqual((stage.comes(wait=2), len(stage.comes(who=Object(3), wait=2)) > 0), ([], True))

    def test_in_a_talk(self):
        """It is one row, given with the line that somebody says"""
        stage = Stage(talk="how=screen | color=ffd700 | text=You have been knighted!")
        self.assertEqual([one[:2] for one in stage.texts()], [("Hero", "You have been knighted!")])


if __name__ == "__main__":
    unittest.main()
