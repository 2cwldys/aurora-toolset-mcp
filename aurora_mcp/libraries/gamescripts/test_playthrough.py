"""Tests of playthrough.py: somebody plays a small module from the first step to the reward, and it goes on when the module is changed meanwhile"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import test_harness  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import aurora_mcp  # noqa: E402,F401  it opens the shelf
import playthrough  # noqa: E402
from creatures import text as in_words  # noqa: E402
from nwn import gff  # noqa: E402
from test_enacting import CALLS, GAME, comp, gff_of  # noqa: E402
from test_talking import MORE, SCRIPTS, bed  # noqa: E402

OTHERS = """void OpenStore(object oStore, object oPC, int nBonusMarkUp=0, int nBonusMarkDown=0);
object GetEnteringObject();
object GetWaypointByTag(string sWaypointTag);
void JumpToObject(object oToJumpTo, int nWalkStraightLineToPoint=1);
void DestroyObject(object oDestroy, float fDelay=0.0f);
void PlaySound(string sSoundName);
void PlayVoiceChat(int nVoiceChatID, object oTarget=OBJECT_SELF);
"""
THEIRS = {
    "sells": 'void main() { OpenStore(GetObjectByTag("GOODS"), GetPCSpeaker()); }',
    "warns": 'void main() { SetLocalInt(GetEnteringObject(), "warned", 1); SpeakString("Mind the step!"); }',
    "falls": 'void main() { object oPC = GetEnteringObject(); AssignCommand(oPC, JumpToObject(GetWaypointByTag("BELOW"))); }',
    "fills": 'void main() { CreateItemOnObject("zz_potion", OBJECT_SELF); }',
    "loops": 'void main() { while (TRUE) { SetLocalInt(OBJECT_SELF, "n", 1); } }',
}


ALL_AROUND = b"int IsInConversation(object oObject);\nobject GetFirstArea();\nobject GetNextArea();\nstring GetResRef(object oObject);\n"
PLACES = b"location GetLocation(object oObject);\nobject CreateObject(int nObjectType, string sTemplate, location lLocation, int bUseAppearAnimation=FALSE, string sNewTag=\"\");\n"


def thing(tag, x=5.0, y=5.0, **more):
    return gff.Struct(4, Tag=gff.CExoString(tag), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0), XPosition=gff.Float(x), YPosition=gff.Float(y), ZPosition=gff.Float(0), **more)


def rooms(greets="bed", **more):
    """The hall with Hulda, a chest, a shop, a door to the cellar and two spots on its floor; and the cellar"""
    named, res = (lambda words: in_words(words)), gff.ResRef
    hall = {"Creature List": [thing("KEEPER", FirstName=named("Hulda"), Conversation=res(greets)), thing("CAT", 7, FirstName=named("Tom"))],
            "Placeable List": [thing("CHEST", LocName=named("Chest"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), Locked=gff.Byte(1), KeyName=gff.CExoString("KEY"), OnOpen=res("fills")),
                               thing("SHELF", LocName=named("Shelf"), Useable=gff.Byte(1))],
            "Door List": [thing("DOWN", LocName=named("Cellar door"), LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2)), thing("BLIND", LocName=named("Old door"), LinkedTo=gff.CExoString("NOWHERE"), LinkedToFlags=gff.Byte(1))],
            "TriggerList": [thing("STEP", ScriptOnEnter=res("warns")), thing("HOLE", ScriptOnEnter=res("falls"))],
            "Encounter List": [thing("RATS", LocalizedName=named("Rats"), Active=gff.Byte(1), RecCreatures=gff.Int(2), CreatureList=gff.List([gff.Struct(0, ResRef=res("zz_rat"))]),
                                     SpawnPointList=gff.List([gff.Struct(0, X=gff.Float(2), Y=gff.Float(3), Z=gff.Float(0))]))],
            "List": [thing("THE_KEY", LocalizedName=named("Rusty key"))],
            "StoreList": [thing("GOODS", LocName=named("Hulda's shop"), MarkUp=gff.Int(200), StoreList=gff.List([gff.Struct(0, ItemList=gff.List([gff.Struct(n, InventoryRes=res("zz_potion"), Infinite=gff.Byte(1 - n)) for n in range(2)]))]))]}
    hall["List"][0]["Tag"] = gff.CExoString("KEY")
    hall.update(more)
    cellar = {"WaypointList": [thing("BELOW", 3, 4, XOrientation=gff.Float(0), YOrientation=gff.Float(1))]}
    return {**{f"{name}.git": gff_of(b"GIT ", **{title: gff.List(those) for title, those in its.items()}) for name, its in (("hall", hall), ("cellar", cellar))},
            **{f"{name}.are": gff_of(b"ARE ", Name=named(title), Tag=gff.CExoString(name.upper())) for name, title in (("hall", "The hall"), ("cellar", "The cellar"))},
            "zz_potion.uti": gff_of(b"UTI ", LocalizedName=named("Healing draught"), Tag=gff.CExoString("DRAUGHT"), Cost=gff.Dword(30)), "zz_rat.utc": gff_of(b"UTC ", FirstName=named("Rat"), Tag=gff.CExoString("RAT"))}


@unittest.skipUnless(comp, "needs the compiler")
class Plays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        entry = gff.Struct(0, ID=gff.Dword(2), End=gff.Word(1), Text=in_words("The mill is safe."))
        journal = gff_of(b"JRL ", Categories=gff.List([gff.Struct(0, Tag=gff.CExoString("mill"), Name=in_words("The old mill"), EntryList=gff.List([entry]))]))
        cls.files = {**rooms(), "nwscript.nss": (GAME + CALLS + MORE + OTHERS).encode(), "bed.dlg": bed(), "module.jrl": journal}
        for name, text in {**SCRIPTS, **THEIRS}.items():
            cls.files[f"{name}.nss"] = text.encode()
        for name in (*SCRIPTS, *THEIRS):
            cls.files[f"{name}.ncs"] = comp.Compiler(cls.files.get, debug_info=False).compile(name)[0]

    def setUp(self):
        self.enterContext(mock.patch.dict(playthrough.GAMES, clear=True))
        self.done, self.now = 0, {**self.files}

    def play(self, *deeds, begins=True, **more):
        """begins: whether they come into the hall first, if nothing was done yet"""
        new = [*([["begins", "hall", 1, 1]] if begins and not self.done else []), *map(list, deeds)]
        said = playthrough.played(self.now, self.now.get, {"id": "me", "at": self.done, "deeds": new, **more})
        self.done = said.get("deeds", self.done)
        return said

    def words(self, said):
        return [words for _, words, _ in said["lines"]]

    def test_what_happened_once_stays_so(self):
        first = self.play(["uses", "hall/creature/0", 5, 4])
        self.assertEqual((first["title"], first["gold"], first["talk"]["key"], first["talk"]["says"]["words"]), ("The hall", 100, "hall/creature/0", "A bed? It is 60 gold."))
        self.assertEqual(([one["words"] for one in first["talk"]["open"]], first["talk"]["hidden"]), (["Yes.", "Who are you?"], 1))
        paid = self.play(["says", first["talk"]["open"][0]["way"]])
        self.assertEqual((paid["gold"], paid["quests"]), (40, [["The old mill", "The mill is safe.", True]]))
        self.assertIn("New in your journal: The old mill", self.words(paid))
        self.assertEqual([at for at, words, _ in paid["lines"] if "Upstairs!" in words], [2.0])  # she says it two seconds later
        self.play(["ends"])
        self.assertEqual([one["words"] for one in self.play(["uses", "hall/creature/0", 5, 4])["talk"]["open"]], ["Who are you?"])  # 40 gold are too few by now

    def runs(self, name, code):
        """Another script in the place of one that hangs somewhere already"""
        self.now["nwscript.nss"] = self.files["nwscript.nss"] + ALL_AROUND
        self.now[f"{name}.nss"] = code.encode()
        self.now[f"{name}.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile(name)[0]

    def test_a_script_knows_who_is_in_a_talk(self):
        """au_life lets nobody walk away while somebody speaks with them, and here they walked"""
        self.runs("sells", 'void main() { if (IsInConversation(OBJECT_SELF) && IsInConversation(GetPCSpeaker()) && !IsInConversation(GetObjectByTag("CAT"))) SpeakString("Only we two talk."); }')
        self.runs("warns", 'void main() { if (!IsInConversation(GetObjectByTag("KEEPER"))) SpeakString("Nobody talks."); }')
        self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=gff.List([gff.Struct(0, Text=in_words("Look around."), Script=gff.ResRef("sells"), RepliesList=gff.List([]))]), ReplyList=gff.List([]),
                                     StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))
        self.assertIn("Hulda says: Only we two talk.", self.words(self.play(["uses", "hall/creature/0", 5, 4])))
        self.assertTrue(any("Nobody talks." in words for words in self.words(self.play(["steps", "hall/trigger/0", 5, 5]))))

    def test_a_script_goes_through_all_areas(self):
        self.runs("warns", 'void main() { object o = GetFirstArea(); while (o != OBJECT_INVALID) { SpeakString("There is " + GetResRef(o)); o = GetNextArea(); } }')
        said = self.words(self.play(["steps", "hall/trigger/0", 5, 5]))
        self.assertEqual([words.rpartition(" ")[2] for words in said if "There is" in words], ["cellar", "hall"])

    def test_a_chest_stays_locked_until_one_has_its_key(self):
        shut = self.play(["uses", "hall/placeable/0", 5, 4])
        self.assertEqual((shut["holds"], self.words(shut)), (None, ['Chest is locked. The key has the tag "KEY"']))
        self.assertIn("You take Rusty key", self.words(self.play(["uses", "hall/item/0", 5, 4])))
        full = self.play(["uses", "hall/placeable/0", 5, 4])
        self.assertEqual((full["holds"]["items"], full["things"]["hall/placeable/0"]), ([["Healing draught", 1]], {"open": True, "locked": False}))
        self.assertEqual(self.play(["takes", None])["items"], [["Rusty key", 1], ["Healing draught", 1]])
        self.assertEqual(self.play(["closes"])["things"]["hall/placeable/0"]["open"], False)

    def test_a_shop_takes_gold_and_nobody_buys_what_they_cannot_pay(self):
        self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=gff.List([gff.Struct(0, Text=in_words("Look around."), Script=gff.ResRef("sells"), RepliesList=gff.List([]))]), ReplyList=gff.List([]),
                                     StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))
        shop = self.play(["uses", "hall/creature/0", 5, 4])["shop"]
        self.assertEqual((shop["name"], shop["goods"]), ("Hulda's shop", [["Healing draught", 60], ["Healing draught", 60]]))  # twice its worth
        once = self.play(["buys", 1])
        self.assertEqual((once["gold"], once["shop"]["goods"]), (40, [["Healing draught", 60]]), "what she has once is sold once, and of the other there is always more")
        poor = self.play(["buys", 0])
        self.assertEqual((poor["gold"], self.words(poor), poor["items"]), (40, ["Healing draught costs 60 gold, and you have 40"], [["Healing draught", 1]]))

    def test_a_pile_of_coins_is_gold_and_a_stack_says_how_many(self):
        self.now[f"{playthrough.COINS}.uti"] = gff_of(b"UTI ", LocalizedName=in_words("Gold Piece"), Tag=gff.CExoString("NW_IT_GOLD001"))
        for name, code in {"fills": f'void main() {{ CreateItemOnObject("{playthrough.COINS}", OBJECT_SELF, 30); CreateItemOnObject("zz_potion", OBJECT_SELF, 3); }}',
                           "warns": f'void main() {{ CreateItemOnObject("{playthrough.COINS}", GetEnteringObject(), 5); }}'}.items():
            self.now[f"{name}.nss"] = code.encode()
            self.now[f"{name}.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile(name)[0]
        self.play(["uses", "hall/item/0", 5, 4])
        self.assertEqual(self.play(["uses", "hall/placeable/0", 5, 4])["holds"]["items"], [["Gold Piece", 30], ["Healing draught", 3]])
        taken = self.play(["takes", None])
        self.assertEqual((taken["gold"], taken["items"], self.words(taken)), (130, [["Rusty key", 1], ["Healing draught", 3]], ["You take 30 gold", "You take Healing draught"]))
        given = self.play(["steps", "hall/trigger/0", 5, 5])
        self.assertEqual((given["gold"], self.words(given)), (135, ["You get 5 gold"]))

    def test_a_door_leads_on_and_a_blind_one_says_so(self):
        blind = self.play(["uses", "hall/door/1", 5, 4])
        self.assertEqual((blind["area"], blind["lines"][-1][1:]), ("hall", ['Old door leads nowhere: there is no door with the tag "NOWHERE"', "wrong"]))
        there = self.play(["uses", "hall/door/0", 5, 4])
        self.assertEqual((there["area"], there["at"], there["turn"], self.words(there)), ("cellar", [3, 4, 0], 90, ["You open Cellar door", "You come to The cellar"]))
        self.assertIsNotNone(there["went"])
        late = self.play(["steps", "hall/trigger/0", 5, 5])  # the page had told it before it heard of the cellar
        self.assertEqual((late["area"], late["at"], late["lines"], late["went"]), ("cellar", [3, 4, 0], [], None))

    def sounds(self, said):
        return [key for _, key, *_ in said["sounds"]]

    def test_what_happens_is_heard_where_it_happens(self):
        met = self.play(["uses", "hall/creature/0", 5, 4])
        self.assertEqual(met["sounds"], [[0.0, "thing:hall/creature/0~34", [5.0, 5.0, 0.0], "hall"]], "who is spoken to greets")
        paid = self.play(["says", met["talk"]["open"][0]["way"]])
        self.assertEqual(sorted(self.sounds(paid)), ["file:gui_quest_done.wav", "file:it_coins.wav"])
        self.assertEqual({(place, area) for _, _, place, area in map(tuple, paid["sounds"])}, {(None, "")}, "coins and the journal are in the ear of whoever plays")
        self.assertEqual(self.sounds(self.play(["ends"], ["uses", "hall/placeable/0", 5, 4])), ["thing:hall/placeable/0~locked"])
        self.assertEqual(self.sounds(self.play(["uses", "hall/item/0", 5, 4])), ["file:it_pickup.wav"])
        self.assertEqual(self.sounds(self.play(["uses", "hall/placeable/0", 5, 4])), ["thing:hall/placeable/0~opens"])
        self.assertEqual(self.sounds(self.play(["closes"])), ["thing:hall/placeable/0~closes"])
        self.assertEqual(self.sounds(self.play(["uses", "hall/placeable/1", 5, 4])), ["thing:hall/placeable/1~used"])
        self.assertEqual(self.sounds(self.play(["uses", "hall/door/0", 5, 4])), ["thing:hall/door/0~opens"])
        self.assertEqual(self.play(begins=False)["sounds"], [], "whoever only asks how all stands hears nothing twice")

    def test_a_line_with_a_voice_of_its_own_has_no_greeting_before_it(self):
        line = gff.Struct(0, Text=in_words("Halt!"), Sound=gff.ResRef("zz_halt"), RepliesList=gff.List([]))
        self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=gff.List([line]), ReplyList=gff.List([]), StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))
        self.assertEqual(self.sounds(self.play(["uses", "hall/creature/0", 5, 4])), ["file:zz_halt.wav"])

    def test_a_script_makes_a_noise_and_one_that_nobody_has_is_said(self):
        for does, heard, said in (('PlaySound("ZZ_Bell")', ["file:zz_bell.wav"], ["A sound is heard", "does"]), ('PlaySound("zz_none")', [], ['No sound is heard: there is no "zz_none"', "wrong"]),
                                  ('PlayVoiceChat(42, GetObjectByTag("KEEPER"))', ["thing:hall/creature/0~42"], None), ("PlayVoiceChat(42, OBJECT_INVALID)", [], ["Nobody calls out: PlayVoiceChat is given somebody who isn't there", "wrong"])):
            with self.subTest(does):
                self.done = 0
                self.now["zz_bell.wav"] = b"RIFF"
                self.now["warns.nss"] = f"void main() {{ {does}; }}".encode()
                self.now["warns.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile("warns")[0]
                got = self.play(["steps", "hall/trigger/0", 5, 5])
                self.assertEqual(self.sounds(got), heard)
                if said:
                    self.assertEqual([one[1:] for one in got["lines"]], [said])

    def test_a_script_can_lead_them_away(self):
        fell = self.play(["steps", "hall/trigger/1", 5, 5])
        self.assertEqual((fell["area"], fell["at"]), ("cellar", [3, 4, 0]))

    def hangs(self, **scripts):
        for name, code in scripts.items():
            self.now[f"{name}.nss"] = f"void main() {{ {code} }}".encode()
            self.now[f"{name}.ncs"] = comp.Compiler(self.now.get, debug_info=False).compile(name)[0]

    def test_whoever_is_led_away_by_a_script_leaves_and_arrives_like_through_a_door(self):
        self.hangs(goes='SpeakString("They are gone");', comes='SpeakString("They are here");')
        for name, title, event in (("hall", "The hall", "OnExit"), ("cellar", "The cellar", "OnEnter")):
            self.now[f"{name}.are"] = gff_of(b"ARE ", Name=in_words(title), **{event: gff.ResRef("goes" if event == "OnExit" else "comes")})
        for deed in (["steps", "hall/trigger/1", 5, 5], ["uses", "hall/door/0", 5, 4]):
            self.done = 0
            said = self.words(self.play(deed))
            self.assertEqual([one for one in said if "They are" in one or "come to" in one], [next(one for one in said if "gone" in one), "You come to The cellar", next(one for one in said if "They are here" in one)])

    def test_a_script_at_the_click_takes_the_place_of_the_way(self):
        self.hangs(clicks='SpeakString("Not today");')
        door = lambda **more: {"Door List": [thing("DOWN", LocName=in_words("Cellar door"), LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2), **more)],
                               "TriggerList": [thing("WAY", Type=gff.Int(1), LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2), **more)]}
        for script, area in (("clicks", "hall"), ("nw_g0_transition", "cellar"), ("", "cellar")):
            for deed in (["uses", "hall/door/0", 5, 4], ["steps", "hall/trigger/0", 5, 4]):
                self.done = 0
                self.now.update(rooms(**door(OnClick=gff.ResRef(script))))
                self.assertEqual(self.play(deed)["area"], area, (script, deed))
        self.now.update(rooms(**door(OnClick=gff.ResRef("zz_nobody"))))
        self.done = 0
        self.assertIn(['The script "zz_nobody" isn\'t there, so nothing happens', "wrong"], [one[1:] for one in self.play(["uses", "hall/door/0", 5, 4])["lines"]])

    def test_what_hangs_at_an_item_at_a_chest_and_at_a_shop_happens(self):
        self.now["nwscript.nss"] += b"object GetModuleItemAcquired();\nobject GetInventoryDisturbItem();\nstring GetTag(object oObject);\n" if b"string GetTag(" not in self.now["nwscript.nss"] else b"object GetModuleItemAcquired();\nobject GetInventoryDisturbItem();\n"
        self.hangs(gets='SpeakString("got " + GetTag(GetModuleItemAcquired()));', stirs='SpeakString("without " + GetTag(GetInventoryDisturbItem()));', greets='SpeakString("Welcome in");', waves='SpeakString("Come again");')
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnAcquirItem=gff.ResRef("gets"))
        chest = thing("CHEST", LocName=in_words("Chest"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), OnInvDisturbed=gff.ResRef("stirs"), OnClosed=gff.ResRef("waves"), ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"))]))
        store = thing("GOODS", LocName=in_words("Shop"), OnOpenStore=gff.ResRef("greets"), OnStoreClosed=gff.ResRef("waves"))
        self.now.update(rooms(**{"Placeable List": [chest], "StoreList": [store], "TriggerList": [thing("STEP", ScriptOnEnter=gff.ResRef("warns"))]}))
        self.hangs(warns='OpenStore(GetObjectByTag("GOODS"), GetEnteringObject());')
        heard = lambda *deeds: [words.split(": ", 1)[1] for words in self.words(self.play(*deeds)) if ": " in words]
        self.assertEqual(heard(["uses", "hall/item/0", 5, 4]), ["got KEY"])
        self.assertEqual(heard(["uses", "hall/placeable/0", 5, 4], ["takes", 0]), ["without DRAUGHT", "got DRAUGHT"])
        self.assertEqual(heard(["steps", "hall/trigger/0", 5, 4]), ["Come again", "Welcome in"], "who goes on closes the chest")
        self.assertEqual(heard(["closes"]), ["Come again"])

    def of_the_bag(self, **more):
        """Three things lie in the hall: one used on oneself, one on somebody else and only once, and the key, which is only looked at"""
        casts = lambda what, often: gff.List([gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(what), CostValue=gff.Word(often))])
        its = lambda tag, name, **own: thing(tag, LocalizedName=in_words(name), **own)
        self.now["nwscript.nss"] += b"object GetItemActivated();\nobject GetItemActivator();\nobject GetItemActivatedTarget();\nobject GetItemPossessor(object oItem);\nstring GetDescription(object o, int bOriginal=FALSE);\nvoid SetDescription(object o, string s=\"\");\n"
        self.now["nwscript.nss"] += b"" if b"string GetName(" in self.now["nwscript.nss"] else b"string GetName(object o, int bOriginal=FALSE);\n"
        self.now.update(rooms(List=[its("BELL", "Little bell", PropertiesList=casts(335, 13), DescIdentified=in_words("It calls the cat.")), its("DUST", "Fairy dust", PropertiesList=casts(329, 1)), its("KEY", "Rusty key")], **more))
        self.play(*(["uses", f"hall/item/{n}", 5, 4] for n in range(3)))

    def test_a_thing_of_the_bag_is_used_and_the_module_hears_of_it(self):
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnActvtItem=gff.ResRef("rings"))
        self.of_the_bag()
        self.hangs(rings="""object o = GetItemActivated(); SpeakString(GetName(o) + (GetItemPossessor(o) == GetItemActivator() ? " is theirs, " : " is nobody's, ") + (GetItemActivatedTarget() == GetItemActivator() ? "at themselves" : "at " + GetName(GetItemActivatedTarget())));
                            SetDescription(o, GetDescription(o) + " It has rung.");""")
        had = self.play()
        self.assertEqual(([name for name, _ in had["items"]], had["uses"]), (["Little bell", "Fairy dust", "Rusty key"], [["self", "It calls the cat."], ["other", ""], ["", ""]]))
        said = self.play(["employs", 0])
        self.assertIn("Little bell is theirs, at themselves", " ".join(self.words(said)))
        self.assertEqual(said["uses"][0], ["self", "It calls the cat. It has rung."])
        said = self.play(["employs", 1, "hall/creature/1"])
        self.assertIn("Fairy dust is theirs, at Tom", " ".join(self.words(said)))
        self.assertEqual([name for name, _ in said["items"]], ["Little bell", "Rusty key"], "it can be used once")
        self.assertIn("can't be used", " ".join(self.words(self.play(["employs", 1]))))
        self.assertEqual(self.words(self.play(["employs", 7])), [])

    def test_what_no_script_hears_of_says_so(self):
        self.of_the_bag()
        self.assertIn("no script of the module hangs at OnActivateItem", " ".join(self.words(self.play(["employs", 0]))))

    def test_a_book_opens_a_talk_with_oneself(self):
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnActvtItem=gff.ResRef("reads"))
        self.of_the_bag()
        self.now["nwscript.nss"] += b"void ActionStartConversation(object o, string s=\"\", int bPrivate=FALSE, int bHello=TRUE);\n" if b"void ActionStartConversation(" not in self.now["nwscript.nss"] else b""
        self.hangs(reads='object oPC = GetItemActivator(); AssignCommand(oPC, ActionStartConversation(oPC, "bed", TRUE, FALSE));')
        said = self.play(["employs", 0])
        self.assertEqual((said["talk"]["who"], said["talk"]["says"]["words"]), ("you", "A bed? It is 60 gold."))

    def test_what_a_script_puts_into_a_shop_is_for_sale_and_the_talk_goes_on_beside_it(self):
        self.hangs(sells='CreateItemOnObject("zz_potion", GetObjectByTag("GOODS")); OpenStore(GetObjectByTag("GOODS"), GetPCSpeaker());')
        self.now.update(rooms(StoreList=[thing("GOODS", LocName=in_words("Shop"))]))
        lines = [gff.Struct(0, Text=in_words("Look around."), Script=gff.ResRef("sells"), RepliesList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))]
        self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=gff.List(lines), ReplyList=gff.List([gff.Struct(0, Text=in_words("Thanks."), EntriesList=gff.List([]))]), StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))
        both = self.play(["uses", "hall/creature/0", 5, 4])
        self.assertEqual((both["talk"]["says"]["words"], both["shop"]["goods"]), ("Look around.", [["Healing draught", 30]]))
        bought = self.play(["buys", 0])
        self.assertEqual((bought["gold"], bought["items"], bought["shop"]["goods"]), (70, [["Healing draught", 1]], []))

    def test_who_is_gone_says_no_more(self):
        self.hangs(sells="DestroyObject(OBJECT_SELF);")
        lines = [gff.Struct(0, Text=in_words("Farewell!"), Script=gff.ResRef("sells"), RepliesList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))]
        self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=gff.List(lines), ReplyList=gff.List([gff.Struct(0, Text=in_words("Wait!"), EntriesList=gff.List([]))]), StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))]))
        last = self.play(["uses", "hall/creature/0", 5, 4])
        self.assertEqual((last["talk"]["says"]["words"], last["talk"]["open"], self.words(last)[-1]), ("Farewell!", [], "The talk ends here, for Hulda is gone"))

    def test_who_goes_with_an_answer_does_not_say_the_next_line(self):
        ways = lambda title: {title: gff.List([gff.Struct(0, Index=gff.Dword(0), Active=gff.ResRef(""))])}
        told = {"0.0f": (None, "The talk ends here, for Hulda is gone"), "5.0f": ("Still here.", "")}  # who goes in a while still says it
        for wait, (says, note) in told.items():
            self.done = 0
            self.hangs(sells=f"DestroyObject(OBJECT_SELF, {wait});")
            both = gff.List([gff.Struct(0, Text=in_words("Go away!"), **ways("RepliesList")), gff.Struct(1, Text=in_words("Still here."), RepliesList=gff.List([]))])
            reply = gff.Struct(0, Text=in_words("As you wish."), Script=gff.ResRef("sells"), EntriesList=gff.List([gff.Struct(0, Index=gff.Dword(1), Active=gff.ResRef(""))]))
            self.now["bed.dlg"] = gff_of(b"DLG ", EntryList=both, ReplyList=gff.List([reply]), **ways("StartingList"))
            met = self.play(["uses", "hall/creature/0", 5, 4])
            last = self.play(["says", met["talk"]["open"][0]["way"]])
            self.assertEqual((last["talk"] and last["talk"]["says"]["words"], not note or note in self.words(last)), (says, True), self.words(last))

    def test_a_door_whose_own_script_makes_the_usual_jump(self):
        """"The place to jump to isn't there", and the door works in the game: GetTransitionTarget found nothing"""
        self.now["nwscript.nss"] += b"object GetTransitionTarget(object oTransition);\nobject GetClickingObject();\n"
        self.hangs(jumps="object oThere = GetTransitionTarget(OBJECT_SELF); AssignCommand(GetClickingObject(), JumpToObject(oThere));", mixes="AssignCommand(GetClickingObject(), JumpToObject(GetTransitionTarget(OBJECT_SELF)));")
        self.now.update(rooms(**{"Door List": [thing("DOWN", LocName=in_words("Cellar door"), LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2), OnClick=gff.ResRef("jumps"))]}))
        gone = self.play(["uses", "hall/door/0", 5, 4])
        self.assertEqual(gone["area"], "cellar", self.words(gone))
        for more in ({"OnClick": gff.ResRef("jumps")}, {"OnClick": gff.ResRef("mixes"), "LinkedTo": gff.CExoString("BELOW"), "LinkedToFlags": gff.Byte(2)}):  # in the second one OBJECT_SELF is the player, in the game, too
            self.done = 0
            self.now.update(rooms(**{"Door List": [thing("DOWN", LocName=in_words("Cellar door"), **more)]}))
            stays = self.play(["uses", "hall/door/0", 5, 4])
            self.assertEqual((stays["area"], [(words, kind) for _, words, kind in stays["lines"] if "stay" in words]), ("hall", [("You stay: the place to jump to isn't there. In AssignCommand, OBJECT_SELF is whoever gets the command: a variable before it keeps the place", "wrong")]))

    def test_what_happens_in_another_area_is_not_heard_here(self):
        """A lever in the hall opened a door in the cellar, and it creaked in the hall"""
        self.now["nwscript.nss"] += b"void ActionOpenDoor(object oDoor);\n"
        self.hangs(pulls='object oDeep = GetObjectByTag("DEEP"); ActionOpenDoor(oDeep); AssignCommand(oDeep, SpeakString("FROM BELOW")); AssignCommand(oDeep, PlaySound("zz_bell")); AssignCommand(oDeep, SpeakString("FIRE!", 2)); PlayVoiceChat(42, oDeep);')
        self.now["zz_bell.wav"] = b"RIFF"
        self.now.update(rooms(**{"Placeable List": [thing("LEVER", LocName=in_words("Lever"), Useable=gff.Byte(1), OnUsed=gff.ResRef("pulls"))]}))
        self.now["cellar.git"] = gff_of(b"GIT ", **{"Door List": gff.List([thing("DEEP", LocName=in_words("Deep door"))])})
        said = self.play(["uses", "hall/placeable/0", 5, 4])
        self.assertEqual(self.sounds(said), ["thing:hall/placeable/0~used"])
        deep = [(words, kind) for _, words, kind in said["lines"] if "Deep door" in words and "opens" not in words or "sound" in words]
        self.assertEqual(deep, [("Deep door calls out: 42 (in The cellar, where you don't hear it)", "note"), ("Deep door says: FROM BELOW (in The cellar, where you don't hear it)", "note"), ("A sound is heard in The cellar, where you don't hear it", "note"), ("Deep door shouts: FIRE!", "says")])

    def test_coins_ring_when_they_are_paid(self):
        """Hulda's 60 gold were gone at once, and the coins rang two seconds later, after her last words"""
        met = self.play(["uses", "hall/creature/0", 5, 4])
        paid = self.play(["says", met["talk"]["open"][0]["way"]])
        self.assertTrue(any(at >= 2 for at, _, _ in paid["lines"]), "she says something later")
        self.assertEqual([at for at, key, *_ in paid["sounds"] if "coins" in key], [0.0])

    def test_no_recipe_of_ours_mixes_them_up(self):
        """rc_respawn asked for GetResRef(OBJECT_SELF) in a command for the module, so nobody ever came back"""
        engine, mixed = Path(playthrough.__file__).parents[2], []
        for page in (*engine.glob("guides/*.md"), *engine.glob("libraries/*/guides/*.md")):  # those of study/ are read by workflow_harness/test_docs.py alone
            mixed += [f"{page.name}: {hit[0]}" for hit in re.finditer(r"AssignCommand\((?!OBJECT_SELF)[^;]*,[^;]*\bOBJECT_SELF\b[^;]*;", "\n".join(re.findall(r"(?s)```c\n(.*?)```", page.read_text("utf-8"))))]
        self.assertEqual(mixed, [])

    def test_each_thing_is_got_before_the_next_and_a_lost_one_is_told(self):
        self.now["nwscript.nss"] += b"object GetModuleItemAcquired();\nobject GetInventoryDisturbItem();\nstring GetTag(object oObject);\nobject GetItemPossessedBy(object oCreature, string sItemTag);\n"
        self.hangs(got='SpeakString("got " + GetTag(GetModuleItemAcquired()));', taken='SpeakString("taken " + GetTag(GetInventoryDisturbItem()));', lost='SpeakString("lost");', falls='DestroyObject(GetItemPossessedBy(GetEnteringObject(), "A"));')
        self.now["module.ifo"] = gff_of(b"IFO ", Mod_OnAcquirItem=gff.ResRef("got"), Mod_OnUnAqreItem=gff.ResRef("lost"))
        lies = [gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), Tag=gff.CExoString(tag)) for tag in "AB"]
        self.now.update(rooms(**{"Placeable List": [thing("CHEST", LocName=in_words("Chest"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), OnInvDisturbed=gff.ResRef("taken"), ItemList=gff.List(lies))]}))
        self.play(["uses", "hall/placeable/0", 5, 4])
        said = " ".join(self.words(self.play(["takes", None])))
        self.assertEqual([word for word in ("taken A", "got A", "taken B", "got B") if word in said], sorted(("taken A", "got A", "taken B", "got B"), key=said.find), said)
        self.assertLess(said.find("got A"), said.find("taken B"), said)
        note = '"lost", which the module has at OnUnAcquireItem, isn\'t played here'
        self.assertIn(note, self.words(self.play(["steps", "hall/trigger/1", 5, 5])))
        self.assertNotIn(note, said)

    def test_an_enemy_does_not_talk(self):
        foe = lambda **more: rooms(**{"Creature List": [thing("KEEPER", FirstName=in_words("Hulda"), Conversation=gff.ResRef("bed"), **more)]})
        thinks = gff_of(b"FAC ", RepList=gff.List([gff.Struct(0, FactionID1=gff.Dword(0), FactionID2=gff.Dword(side), FactionRep=gff.Dword(rep)) for side, rep in ((1, 100), (7, 5))]))
        for more, says in (({"FactionID": gff.Word(1)}, "is an enemy"), ({"FactionID": gff.Word(2)}, ""), ({"FactionID": gff.Word(7)}, ""), ({"IsDead": gff.Byte(1)}, "is dead")):
            self.done = 0
            self.now.update(foe(**more))
            said = self.play(["uses", "hall/creature/0", 5, 4])
            self.assertEqual((said["talk"] is None, says in " ".join(self.words(said))), (bool(says), True), more)
        self.now["repute.fac"] = thinks
        for side, talks in ((1, True), (7, False)):
            self.done = 0
            self.now.update(foe(FactionID=gff.Word(side)))
            self.assertEqual(self.play(["uses", "hall/creature/0", 5, 4])["talk"] is not None, talks, "what the factions of the module think counts")

    def test_a_trap_goes_off_once_and_is_no_fault(self):
        for once, times in ((1, 1), (0, 2)):
            self.done = 0
            self.now.update(rooms(TriggerList=[thing("SPIKES", Type=gff.Int(2), TrapFlag=gff.Byte(1), TrapOneShot=gff.Byte(once), OnTrapTriggered=gff.ResRef("warns"))]))
            said = self.play(["steps", "hall/trigger/0", 5, 5], ["steps", "hall/trigger/0", 5, 5])["lines"]
            self.assertEqual((sum(words.startswith("The trap SPIKES goes off") for _, words, _ in said), any(kind == "wrong" for _, _, kind in said)), (times, False))
        self.done = 0
        self.now.update(rooms(**{"Placeable List": [thing("CHEST", LocName=in_words("Chest"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), TrapFlag=gff.Byte(1))]}))
        self.assertIn("The trap of Chest goes off", self.words(self.play(["uses", "hall/placeable/0", 5, 4])))

    def test_a_key_that_somebody_can_have_is_not_missing(self):
        held = lambda tag: gff.List([gff.Struct(0, InventoryRes=gff.ResRef("zz_potion"), Tag=gff.CExoString(tag))])
        chest = lambda **more: thing("CHEST", LocName=in_words("Chest"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), Locked=gff.Byte(1), KeyName=gff.CExoString("ODD_KEY"), **more)
        kind = lambda: [one[2] for one in self.play(["uses", "hall/placeable/0", 5, 4])["lines"] if "is locked" in one[1]]
        for where in ({"Placeable List": [chest(), thing("BOX", ItemList=held("ODD_KEY"))]}, {"Placeable List": [chest()], "Creature List": [thing("KEEPER", ItemList=held("ODD_KEY"))]},
                      {"Placeable List": [chest()], "StoreList": [thing("GOODS", StoreList=gff.List([gff.Struct(0, ItemList=held("ODD_KEY"))]))]}):
            self.done = 0
            self.now.update(rooms(**where))
            self.assertEqual(kind(), ["no"], [*where])
        self.done = 0
        self.now.update(rooms(**{"Placeable List": [chest()]}))
        self.assertEqual(kind(), ["wrong"])
        self.done = 0
        self.hangs(fills='CreateItemOnObject("zz_potion", GetEnteringObject(), 1, "ODD_KEY");')
        self.assertEqual(kind(), ["no"], "a script makes it")

    def test_an_ambush_comes_once(self):
        met = self.play(["steps", "hall/encounter/0", 5, 5])
        self.assertEqual([(one["name"], one["code"], one["kind"]) for one in met["came"]], [("Rat", "zz_rat", "creature")] * 2)
        self.assertTrue(any("Rat appears at 2, 3" in one for one in self.words(met)), self.words(met))
        self.assertEqual(len(self.play(["steps", "hall/encounter/0", 5, 5])["came"]), 2)

    def rats_wake(self, **scripts):
        """The rats of the ambush have a script at OnSpawn"""
        self.now["nwscript.nss"] = self.now["nwscript.nss"].replace(b"STRUCTURES 1\n", b"STRUCTURES 2\n").replace(b"STRUCTURE_0 effect\n", b"STRUCTURE_0 effect\n#define ENGINE_STRUCTURE_1 location\n") + PLACES
        self.now["zz_rat.utc"] = gff_of(b"UTC ", FirstName=in_words("Rat"), Tag=gff.CExoString("RAT"), ScriptSpawn=gff.ResRef("wakes"))
        self.hangs(**scripts)

    def test_whoever_is_brought_begins_as_the_game_begins_them(self):
        """Their OnSpawn ran only for those who stood there from the beginning, so nobody dressed, counted or named a rat of an ambush"""
        self.rats_wake(wakes='SetLocalInt(OBJECT_SELF, "AWAKE", 1); SpeakString("Squeak!");',
                       warns='object oRat = CreateObject(1, "zz_rat", GetLocation(GetEnteringObject())); SetLocalInt(oRat, "FIRST", 1); SpeakString("Look there!");')
        self.assertEqual([words for words in self.words(self.play(["steps", "hall/encounter/0", 5, 5])) if "Squeak" in words], ["Rat says: Squeak!"] * 2)
        told = [words for words in self.words(self.play(["steps", "hall/trigger/0", 5, 5])) if "!" in words]
        self.assertEqual([words.split(": ")[-1] for words in told], ["Look there!", "Squeak!"], "after the script that brings them")

    def test_creatures_that_bring_creatures_come_to_an_end(self):
        self.rats_wake(wakes='CreateObject(1, "zz_rat", GetLocation(OBJECT_SELF));')
        self.assertIn("without an end", self.play(["steps", "hall/encounter/0", 5, 5])["wrong"])

    def test_what_is_changed_meanwhile_is_there_and_all_that_was_done_stays(self):
        self.play(["uses", "hall/item/0", 5, 4], ["steps", "hall/trigger/0", 5, 5])
        self.now.update(rooms(**{"Creature List": [thing("DOG", FirstName=in_words("Rex")), thing("KEEPER", FirstName=in_words("Berta"), Conversation=gff.ResRef("bed"))]}))
        said = self.play()  # nothing new was done
        self.assertEqual((said["anew"], said["items"], said["lines"]), (True, [["Rusty key", 1]], []))
        self.assertEqual(self.play(["uses", "hall/creature/1", 5, 4])["talk"]["who"], "Berta")
        self.assertFalse(self.play(["ends"])["anew"])
        # Berta is the first again, and she who was talked to is still the one who was meant
        self.now.update(rooms(**{"Creature List": [thing("KEEPER", FirstName=in_words("Berta"), Conversation=gff.ResRef("bed"))]}))
        self.play(["uses", "hall/creature/0", 5, 4])
        self.now.update(rooms(**{"Creature List": [thing("DOG", FirstName=in_words("Rex")), thing("KEEPER", FirstName=in_words("Berta"), Conversation=gff.ResRef("bed"))]}))
        self.assertEqual(self.play()["talk"]["key"], "hall/creature/1")

    def test_a_change_in_the_very_same_files_is_seen_too(self):
        self.play()
        self.now["module.jrl"] = gff_of(b"JRL ")  # the dict is the same one
        self.assertTrue(self.play()["anew"])

    def test_all_that_happened_since_the_last_answer_is_told(self):
        said = self.play(["uses", "hall/item/0", 5, 4], ["uses", "hall/placeable/0", 5, 4], ["steps", "hall/trigger/0", 5, 5])
        words = self.words(said)
        self.assertEqual(words[:2], ["You take Rusty key", "Rusty key unlocks Chest"])
        self.assertTrue(any("Mind the step!" in one for one in words))
        self.assertEqual([key for _, key, _ in said["changes"]], ["hall/item/0", "hall/placeable/0", "hall/placeable/0", "hall/placeable/0"])  # whoever goes on closes it

    def test_an_engine_that_was_started_anew_asks_for_all_of_it(self):
        self.play(["uses", "hall/item/0", 5, 4])
        playthrough.GAMES.clear()
        self.assertEqual(playthrough.played(self.now, self.now.get, {"id": "me", "at": 2, "deeds": []}), {"lost": 0})

    def test_what_if_one_was_rich(self):
        asked = self.play()["asked"]
        key = next(one["key"] for one in asked if one["words"] == "With how much gold do you begin?")
        self.assertEqual(self.play(**{"what if": {key: 5000}})["gold"], 5000)

    def test_a_script_without_an_end_is_said_and_the_game_goes_on(self):
        self.now.update(rooms(TriggerList=[thing("STEP", ScriptOnEnter=gff.ResRef("loops"))]))
        self.assertTrue(self.play(["steps", "hall/trigger/0", 5, 5])["wrong"])
        self.assertIn("You take Rusty key", self.words(self.play(["uses", "hall/item/0", 5, 4])))

    def test_only_what_a_player_can_do_is_done(self):
        self.assertIn("nothing that a player does", self.play(["_init__", {}])["wrong"])
        self.assertIn("isn't there any more", self.play(["uses", "hall/creature/9", 5, 4])["wrong"])
        self.assertEqual([one[1:] for one in self.play(["uses", "hall/creature/1", 5, 4])["lines"]], [["Tom has nothing to say", "no"]], "whoever clicked is told, and not only behind the scenes")

    def test_somebody_on_their_rounds_opens_a_door(self):
        """toolset/page/rounds.js. It is no deed of the player: a talk goes on beside it, and nobody is led anywhere"""
        self.play(["uses", "hall/creature/0", 5, 4])
        got = self.play(["opens", "hall/door/0", "hall/creature/1"])
        self.assertEqual([one[1:] for one in got["lines"]], [["Tom opens Cellar door", "note"]])
        self.assertEqual((got["area"], got["things"]["hall/door/0"]["open"], bool(got["talk"]), self.sounds(got)), ("hall", True, True, ["thing:hall/door/0~opens"]))
        self.assertEqual(self.play(["opens", "hall/door/0", "hall/creature/1"])["lines"], [], "it is open already")
        self.now.update(rooms(**{"Door List": [thing("DOWN", LocName=in_words("Cellar door"), Locked=gff.Byte(1))]}))
        self.done = 0
        shut = self.play(["opens", "hall/door/0", "hall/creature/1"], id="another")
        self.assertEqual((shut["lines"][1:], shut["things"].get("hall/door/0", {}).get("open", False)), ([], False), "nor one that is locked")

    def test_words_are_said_to_whoever_plays(self):
        for words, said in {"You gets 5 gold": "You get 5 gold", "You goes": "You go", "You carries it": "You carry it", "You has it": "You have it", "You passes": "You pass", 'The chest "Box" opens': 'The chest "Box" opens', 'the door "Oak" opens': "Oak opens"}.items():
            self.assertEqual(playthrough.plainly(words), said)


if __name__ == "__main__":
    unittest.main()
