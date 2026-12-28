"""Tests of uses.py: where something is used, on files that are made here. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
import uses
import whole
from module_check import packed
from nwn import gff

NOTHING = 0xFFFFFFFF
text, ref, words = gff.CExoString, gff.ResRef, whole.words
SCRIPT = b'''#include "inc_inn"
// "guard" in a comment is nobody
void main()
{
    object oGuard = CreateObject(OBJECT_TYPE_CREATURE, "guard", l);
    AssignCommand(oGuard, JumpToObject(GetWaypointByTag("WP_HALL")));
    AddJournalQuestEntry("RATS", 10, oPC);
    SpeakString("guard the door");
    DelayCommand(1.0, ActionSpeakString("guard"));
}
'''


def made(kind, **fields):
    return packed(gff.Struct(NOTHING, **fields), kind)


def yard():
    guard = dict(TemplateResRef=ref("guard"), Tag=text("GUARD"), FirstName=words("Bran"), Conversation=ref("guard"), ScriptSpawn=ref("greet"), FactionID=gff.Word(5),
                 ItemList=gff.List([gff.Struct(0, InventoryRes=ref("key"))]))
    hall = {"Creature List": gff.List([gff.Struct(4, **guard), gff.Struct(4, TemplateResRef=ref("cook"), Tag=text("COOK"), FirstName=words("Marta"), FactionID=gff.Word(2),
                                                                         VarTable=gff.List([gff.Struct(0, Name=text("friends"), Type=gff.Dword(3), Value=text("GUARD;COOK"))]))]),
            "Door List": gff.List([gff.Struct(8, TemplateResRef=ref("gate"), Tag=text("GATE"), LocName=words("The gate"), KeyName=text("IRON_KEY"), LinkedTo=text("WP_YARD"))]),
            "WaypointList": gff.List([gff.Struct(5, TemplateResRef=ref("wp"), Tag=text("WP_HALL"), LocalizedName=words("By the fire"))])}
    line = gff.Struct(0, Text=words("Kill the rats."), Quest=text("RATS"), QuestEntry=gff.Dword(10), Script=ref("greet"), RepliesList=gff.List(), Speaker=text(""))
    return {"module.ifo": made(b"IFO ", Mod_Entry_Area=ref("hall"), Mod_OnModLoad=ref("greet"), Mod_Area_list=gff.List([gff.Struct(6, Area_Name=ref("hall")), gff.Struct(6, Area_Name=ref("yard"))])),
            "hall.are": made(b"ARE ", Name=words("The hall"), Tag=text("HALL")), "hall.git": made(b"GIT ", **hall),
            "yard.are": made(b"ARE ", Name=words("The yard"), Tag=text("YARD")),
            "yard.git": made(b"GIT ", **{"WaypointList": gff.List([gff.Struct(5, TemplateResRef=ref("wp"), Tag=text("WP_YARD"), LocalizedName=words("At the well"))]),
                                         "StoreList": gff.List([gff.Struct(11, TemplateResRef=ref("shop"), Tag=text("SHOP"), LocName=words("The stall"), StoreList=gff.List([gff.Struct(0, ItemList=gff.List([gff.Struct(0, TemplateResRef=ref("key"))]))]))])}),
            "guard.utc": made(b"UTC ", **guard), "key.uti": made(b"UTI ", TemplateResRef=ref("key"), Tag=text("IRON_KEY"), LocalizedName=words("Iron key")),
            "pack.ute": made(b"UTE ", TemplateResRef=ref("pack"), Tag=text("PACK"), LocalizedName=words("A patrol"), CreatureList=gff.List([gff.Struct(0, ResRef=ref("guard"))])),
            "guard.dlg": made(b"DLG ", EntryList=gff.List([line]), ReplyList=gff.List(), StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0), Active=ref(""))])),
            "module.jrl": made(b"JRL ", Categories=gff.List([gff.Struct(0, Tag=text("RATS"), Name=words("Rats in the cellar"), EntryList=gff.List())])),
            "repute.fac": made(b"FAC ", FactionList=gff.List([gff.Struct(n, FactionName=text(one)) for n, one in enumerate(("PC", "Hostile", "Commoner", "Merchant", "Defender", "Guards"))]), RepList=gff.List()),
            "greet.nss": SCRIPT, "inc_inn.nss": b"void Nothing() {}\n"}


class Uses(unittest.TestCase):
    def setUp(self):
        self.files = yard()

    def used(self, key):
        return [(who, how) for _, who, how, _ in uses.used(self.files, key)["rows"]]

    def test_a_blueprint_stands_somewhere_comes_out_of_something_and_is_made_by_a_script(self):
        rows = uses.used(self.files, "blueprint:guard.utc")["rows"]
        self.assertEqual([(key, how) for key, _, how, _ in rows if not key.startswith("script")],
                         [("thing:hall/creature/0", "stands in The hall"), ("thing:hall/creature/1", "its variable friends, in The hall"), ("blueprint:pack.ute", "sends it out")])
        self.assertEqual([how for key, _, how, _ in rows if key == "script:greet.nss"], ['line 5: object oGuard = CreateObject(OBJECT_TYPE_CREATURE, "guard", l);'])  # neither the comment nor a sentence

    def test_the_same_name_of_another_kind_is_somebody_else(self):
        """A variable or a script doesn't say of which kind a name is, so those two are told for each"""
        self.assertEqual(self.used("talk:guard.dlg"), [("Bran", "says it, in The hall"), ("Marta", "its variable friends, in The hall"), ("Bran", "says it"), ("greet", 'line 5: object oGuard = CreateObject(OBJECT_TYPE_CREATURE, "guard", l);')])

    def test_a_key_is_carried_sold_and_opens_a_door(self):
        self.assertEqual(self.used("blueprint:key.uti"), [("Bran", "has it, in The hall"), ("The gate", "opens with it, in The hall"), ("The stall", "sells it, in The yard"), ("Bran", "has it")])

    def test_what_leads_into_an_area(self):
        self.assertEqual(self.used("area:yard"), [("The gate", "leads there, in The hall")])
        hall = self.used("area:hall")
        self.assertEqual(hall[0][1], "players begin there")
        self.assertEqual([how for _, how in hall[1:]], ['line 6: AssignCommand(oGuard, JumpToObject(GetWaypointByTag("WP_HALL")));'])

    def test_who_runs_a_script_and_who_takes_it_in(self):
        self.assertEqual(sorted(self.used("script:greet.nss")), sorted([("Bran", "OnSpawn, in The hall"), ("Bran", "OnSpawn"), ("guard", "with a line of the talk"), ("module", "OnModLoad")]))
        self.assertEqual(self.used("script:inc_inn.nss"), [("greet", "takes it in")])
        ring = made(b"UTI ", TemplateResRef=ref("ring"), Tag=text("inc_inn"), LocalizedName=words("Ring"))
        self.files["ring.uti"] = ring
        self.assertIn(("Ring", "runs it when somebody uses the item"), self.used("script:inc_inn.nss"))

    def test_a_quest_a_faction_and_a_thing(self):
        self.assertEqual(self.used("quest:RATS"), [("guard", "a line is about it"), ("greet", 'line 7: AddJournalQuestEntry("RATS", 10, oPC);')])
        self.assertEqual(self.used("faction:5"), [("Bran", "belongs to it, in The hall"), ("Bran", "belongs to it")])
        self.assertEqual(self.used("thing:hall/waypoint/0"), [("greet", 'line 6: AssignCommand(oGuard, JumpToObject(GetWaypointByTag("WP_HALL")));')])

    def test_an_agent_says_it_in_its_own_words(self):
        for said, key in (("guard.utc", "blueprint:guard.utc"), ("The Yard", "area:yard"), ("rats", "quest:RATS"), ("greet", "script:greet.nss"), ("the gate", "thing:hall/door/0"), ("Marta", "thing:hall/creature/1"), ("yard.are", "area:yard")):
            with self.subTest(said):
                self.assertEqual(uses.key_of(self.files, said), key)
        self.assertIn("There are guard.dlg, guard.utc", str(self.fails("gUARD", drop="hall.git")))
        self.assertIn("Nothing in the module is called 'dragon'", str(self.fails("dragon")))
        said = uses.told(self.files, "yard.are")
        self.assertEqual(said.splitlines(), ["The yard is used in 1 places:", "- The gate (hall.git): leads there, in The hall"])
        self.assertIn("Nothing in the module names", uses.told(self.files, "pack.ute"))

    def fails(self, said, drop=""):
        with self.assertRaises(ValueError) as hit:
            uses.key_of({name: data for name, data in self.files.items() if name != drop}, said)
        return hit.exception

    def test_what_is_gone_says_so(self):
        for key in ("thing:hall/creature/9", "blueprint:none.utc", "area:none"):
            self.assertRaises(ValueError, uses.used, self.files, key)


if __name__ == "__main__":
    unittest.main()
