"""Tests of what happens when a player dies: what a sentence says about it, what is written into the module and taken out again, and whether it comes out so: the script of the finished module is played here with two players, a
priest and an altar, without the game, by the machine for scripts of the library "life"."""
import hashlib
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "systems"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript import Effect, Location, Object, Vector  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import deathwords  # noqa: E402
import demands  # noqa: E402
import dying  # noqa: E402
import dyingheard  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import terrain  # noqa: E402
import test_scripts  # noqa: E402
import test_shops  # noqa: E402
import test_smallgame  # noqa: E402
import whole  # noqa: E402
from deathwords import NEVER  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
SCRIPTS, NOBODY = HERE / "scripts", Object.INVALID
ENTERS, LEAVES, USES_ITEM, LOSES, DIES, BUTTON, USED, SPELL, TALK = 3004, 3005, 3006, 3008, 3009, 3011, 9012, 9009, 5007


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


def as_said(words, old=None):
    """What a sentence says, without all that it doesn't say"""
    rule, lost = deathwords.read(words, old)
    return {name: value for name, value in rule._asdict().items() if value != rule._field_defaults[name]} | ({"lost": len(lost)} if lost else {})


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        for words, means in (
                ("when players die, they wake up in the temple, for 10 % of their gold", {"where": "in the temple", "gold": 10}),
                ("when somebody dies they respawn at the altar in the chapel after 30 seconds", {"where": "at the altar in the chapel", "wait": 30}),
                ("when players die they wake up beside the well after a minute and lose 100 gold", {"where": "beside the well", "coins": 100, "wait": 60}),
                ("after two minutes dead players can respawn at the graveyard", {"where": "at the graveyard", "wait": 120}),
                ("players who die wake up in front of the temple in Millbrook", {"where": "in front of the temple in Millbrook"}),
                ("dead players are brought back to the inn, and it costs them 5% of their gold", {"where": "to the inn", "gold": 5}),
                ("I want players to respawn at the campfire when they die, and lose 20 gold", {"where": "at the campfire", "coins": 20}),
                ("when a player dies, they lose half of their gold and 50 xp per level and wake up at the inn", {"where": "at the inn", "gold": 50, "xp": 50}),
                ("death costs 100 xp for each level, but never a level", {"xp": 100}),
                ("players wake up at the shrine when they die but they can lose a level", {"where": "at the shrine", "levels": True}),
                ("when players die they lose 10% of their xp and 10% of their gold", {"gold": 10, "share": 10}),
                ("Dying costs 1,500 gold and never a level", {"coins": 1500}),
                ("players respawn in the Temple of Dawn, it costs nothing", {"where": "in the Temple of Dawn"}),
                ("nobody can respawn by themselves, only the priest can raise them", {"wait": NEVER, "body": True, "raiser": "the priest"}),
                ("when players die they stay dead until somebody raises them", {"wait": NEVER}),
                ("dead players have to be carried to the temple altar", {"wait": NEVER, "body": True, "raiser": "the temple altar"}),
                ("no respawn. The priest raises the dead for 200 gold", {"wait": NEVER, "body": True, "raiser": "The priest", "price": 200}),
                ("Players who die leave a body. A friend can carry it to the priest, who raises them for 500 gold", {"body": True, "raiser": "the priest", "price": 500}),
                ("if you die, your body stays there and others can carry it to the altar in the crypt", {"body": True, "raiser": "the altar in the crypt"}),
                ("make it so that dead players can be brought to the healer for 1,000 gold", {"body": True, "raiser": "the healer", "price": 1000}),
                ("the bodies of dead players can be carried to any priest, raising costs 250 gold", {"body": True, "raiser": "any priest", "price": 250}),
                ("when players die, their body stays and Brother Anselm raises them for 300 gold", {"body": True, "raiser": "Brother Anselm", "price": 300}),
                ("a permadeath server: death is final", {"wait": NEVER})):
            with self.subTest(words):
                self.assertEqual(as_said(words), means)
                self.assertTrue(deathwords.IS_ABOUT.search(words))

    def test_what_is_there_changes_only_where_something_is_said(self):
        old = deathwords.Rule("in the temple", gold=10, body=True, raiser="the priest", price=200)
        for words, changes in (("make it cost 50 gold instead", {"gold": 0, "coins": 50}), ("they wait two minutes", {"wait": 120}), ("raising costs nothing", {"price": 0}), ("and now without a body", {"body": False, "raiser": "", "price": 0}),
                               ("they wake up at the inn", {"where": "at the inn"}), ("nobody can respawn", {"wait": NEVER}), ("raising costs 500 gold", {"price": 500}), ("dying costs nothing", {"gold": 0})):
            with self.subTest(words):
                self.assertEqual(deathwords.read(words, old), (old._replace(**changes), []))
        self.assertEqual(deathwords.read("they can respawn again", old._replace(wait=NEVER))[0].wait, 0)

    def test_what_cannot_be_made_is_named(self):
        for words, lost in (("when players die, a ghost of them walks around", 1), ("when players die they respawn where they last rested", 1), ("raising costs 200 gold", 1)):
            with self.subTest(words):
                self.assertEqual(as_said(words), {"lost": lost})
        self.assertIn("only for those who die in the arena: it counts in the whole module", deathwords.read("a player who dies in the arena wakes up at the gate and loses nothing")[1])

    def test_every_sentence_of_the_guide_is_understood(self):
        """Whoever takes the words of the guide gets what stands there"""
        guide = (HERE / "guides" / "dying.md").read_text(encoding="utf-8")
        said = dict(re.findall(r"- \*\*([^*:]+):\*\* (.+)", guide)) | {"Change it": re.search(r"## Change it\n(.+)", guide)[1]}
        there = deathwords.Rule("in the temple", 10, body=True, raiser="the priest", price=200)
        for part, before, old, many in (("Where they wake up", "when players die they wake up ", None, 4), ("How long they wait", "when players die they wake up ", None, 3), ("What it costs them", "when players die they lose ", None, 5), ("A body", "when players die ", None, 1),
                                        ("Who raises them", "", there, 5), ("Only with help", "", None, 2), ("Change it", "", there, 6)):
            quoted = re.findall(r'"([^"]+)"', said[part])
            self.assertGreaterEqual(len(quoted), many, part)
            for words in quoted:
                whole = f"{words} raises the dead" if part == "Who raises them" and not words.startswith("for") else f"raising costs {words[4:]}" if part == "Who raises them" else words if words.startswith("they ") else before + words
                with self.subTest(whole):
                    rule, lost = deathwords.read(whole, old)
                    self.assertEqual(lost, [])
                    self.assertTrue(rule != (old or deathwords.Rule()) or not deathwords.says_nothing(whole) or whole.startswith(("raising", "the priest")))

    def test_other_words_are_not_about_it(self):
        for words in ("when the ogre dies, the door opens", "a dead tree at the door", "a body in the well", "the captain wants the goblin chief dead", "the monsters respawn after five minutes", "a priest who raises pigs", "she wakes up at dawn",
                      "when somebody dies the bell rings", "a cemetery with many dead", "a chest that respawns its loot"):
            with self.subTest(words):
                self.assertIsNone(deathwords.IS_ABOUT.search(words))
        for words, off in (("take the death system off", True), ("death is normal again", True), ("the game's own respawn", True), ("take 10 % of their gold when they die", False), ("players wake up in the temple", False)):
            with self.subTest(words):
                self.assertEqual(bool(deathwords.AWAY.search(words)), off)


class Heard(unittest.TestCase):
    def test_what_is_about_dying_in_a_whole_wish(self):
        """All of it goes to make_system, up to the last part that is about dying. Only "when players die" did at first, and the price was lost"""
        for wish, words in (
                ("a hall with a priest. When players die, they wake up at the altar and lose 10 % of their gold", ["When players die, they wake up at the altar and lose 10 % of their gold"]),
                ("a village with a temple, and when players die they respawn there after a minute, a well in the middle", ["when players die they respawn there after a minute"]),
                ("A crypt. Players who die leave a body. A friend can carry it to the priest, who raises them for 200 gold. Two skeletons guard the door.",
                 ["Players who die leave a body. A friend can carry it to the priest, who raises them for 200 gold"]),
                ("a chapel where players wake up when they die, and an old nun", ["players wake up when they die"]),
                ("an inn, their body stays there when players die, and a cook", ["their body stays there when players die"]),
                ("a priest who raises the dead", []), ("a dead tree, and when the ogre dies the door opens", []), ("two guards at a door. They wake up at dawn.", [])):
            with self.subTest(wish):
                some = dyingheard.hears(wish)
                self.assertEqual([one.words for one in some], words)
                self.assertEqual([wish[one.start:one.start + len(one.words)] for one in some], words)
                self.assertEqual([one.words for one in demands.heard(wish) if one.kind == "rule"], words)  # a fault in it would not be told anywhere
        self.assertEqual(dyingheard.takes(["when players die they wake up in the temple"], {}), {"what": "when players die they wake up in the temple"})
        self.assertIsNone(dyingheard.takes(["a priest"], {}))
        self.assertIsNone(dyingheard.takes(["raises dead players for 200 gold"], {}))
        place = shelf.Where(area="chapel")
        place.before = "a chapel where "
        self.assertEqual(deathwords.read(dyingheard.takes(["players wake up when they die"], place)["what"]), (deathwords.Rule("in chapel"), []))
        self.assertEqual(deathwords.read(dyingheard.takes(["when players die they respawn there after a minute"], shelf.Where(area="chapel"))["what"]), (deathwords.Rule("in chapel", wait=60), []))


def world():
    return test_shops.world()


def altar(files, area):
    """An altar at 20, 20 m, as it stands in many a module: nobody can use it. And the priest talks as everybody in the game does"""
    root, kind = load_gff(files[f"{area}.git"])
    root["Creature List"][0]["ScriptDialogue"] = gff.ResRef("nw_c2_default4")
    root["Placeable List"] = gff.List([*(root.get("Placeable List") or ()), gff.Struct(9, Tag=gff.CExoString("ALTAR"), LocName=whole.words("Stone Altar"), Appearance=gff.Dword(8), X=gff.Float(20), Y=gff.Float(20), Z=gff.Float(0), Bearing=gff.Float(0),
                                                                                           Static=gff.Byte(1), Useable=gff.Byte(0), HasInventory=gff.Byte(0), OnUsed=gff.ResRef("my_bell"))])
    return {f"{area}.git": packed(root, kind)}


class Magic(Effect):
    """An effect: what it does, and the word it was marked with"""
    def __init__(self, what="", tag=""):
        self.what, self.tag = what, tag

    def __eq__(self, other):
        return isinstance(other, Magic) and (self.what, self.tag) == (other.what, other.tag)

    __hash__ = None

    def __repr__(self):
        return f"Magic({self.what!r}, {self.tag!r})"


def spot(place, x):
    return Location(Vector(float(x), 0.0, 0.0), 0.0, place)


def kept(then, now, at=""):
    """What isn't as it was. What the import adds because it was missing, such as the hardness of an altar, was always so in the game"""
    if isinstance(then, dict):
        return [line for name, value in then.items() for line in kept(value, now.get(name), f"{at}.{name}")] + [f"{at}.{name}" for name in now if name in ("VarTable", "WaypointList") and now[name] and not then.get(name)]
    if isinstance(then, list) and len(then) == len(now or ()):
        return [line for n, value in enumerate(then) for line in kept(value, now[n], f"{at}[{n}]")]
    return [] if then == now else [f"{at}: {then!r}, now {now!r}"[:160]]


class Server(test_scripts.World):
    """The finished module, with two players in it, a priest and an altar"""
    ANNA, BERT = Object(500), Object(501)

    def __init__(self, files):
        test_scripts.built.setdefault("au_death", Compiler(source, debug_info=True).compile("au_death.nss")[:2])
        super().__init__({"name": "Module", "tag": "MODULE"})
        self.module, self.next, self.files, self.root = Object(1), 900, files, load_gff(files["module.ifo"])[0]
        self.beings = {self.module: self.beings[Object(1)], Object(2): {"name": "Old Crypt", "tag": "", "items": []}}
        self.vars = {(self.module, name): value for name, value in variables_of(self.root).items()}
        for who, name in ((self.ANNA, "Anna"), (self.BERT, "Bert")):
            self.beings[who] = {"name": name, "tag": "", "pc": True, "at": spot("Old Crypt", 5), "items": [], "gold": 1000, "xp": 3500, "level": 3, "effects": [], "area": Object(2)}
        for name in sorted(files):
            if name.endswith(".git"):
                root = load_gff(files[name])[0]
                for kind in ("Creature List", "Placeable List", "WaypointList"):
                    for one in root.get(kind) or ():
                        who = self.new(name=dying.questing.name_of(one), tag=str(one.get("Tag", "")), at=spot(name[:-4], 1), fields=one)
                        self.vars |= {(who, key): value for key, value in variables_of(one).items()}

    def new(self, **about):
        self.next += 1
        self.beings[who := Object(self.next)] = {"items": [], "area": Object(2), **about}
        return who

    def called(self, name):
        return next(who for who, one in self.beings.items() if one["name"] == name)

    def runs(self, event, me=None, **about):
        """An event of the module, of a thing or of somebody, if the script stands there -> what was done"""
        fields = {DIES: "Mod_OnPlrDeath", BUTTON: "Mod_OnSpawnBtnDn", ENTERS: "Mod_OnClientEntr", LEAVES: "Mod_OnClientLeav", USES_ITEM: "Mod_OnActvtItem", LOSES: "Mod_OnUnAqreItem", USED: "OnUsed", SPELL: "OnSpellCastAt", TALK: "ScriptDialogue"}
        script, begun = str((self.beings[me]["fields"] if me else self.root).get(fields[event]) or ""), len(self.did)
        if script != "au_death":
            self.did.append(("script", script))
            return self.did[begun:]
        before, self.event = self.event, {"event": event, **about}
        test_scripts.Machine("au_death", self, me or self.module).run()
        self.event = before
        return self.did[begun:]

    # ---- what players do
    def dies(self, who):
        self.beings[who]["dead"] = True
        return self.runs(DIES, who=who)

    def presses(self, who):
        """Respawn, if the window has the button"""
        assert self.panel(who)[0], "there is no button"
        return self.runs(BUTTON, who=who)

    def panel(self, who):
        return next(((may, text) for what, *rest in reversed(self.did) if what == "panel" for one, may, text in [rest] if one == who), None)

    def told(self, who):
        return [one[2] for one in self.did if one[0] == "told" and one[1] == who]

    def bodies(self):
        """Where each body is: [("lies", its name, its place) or ("carried", its name, by whom)]"""
        return [("lies", one["name"], one["at"]) for one in self.beings.values() if one.get("code") == "au_body" and "at" in one] + [
                ("carried", self.beings[it]["name"], one["name"]) for one in self.beings.values() for it in one["items"] if self.beings[it].get("code") == "au_body"]

    def body(self):
        return next(who for who, one in self.beings.items() if one.get("code") == "au_body" and "at" in one)

    def takes(self, who):
        return self.runs(USED, me=self.body(), who=who)

    def drops(self, who):
        it = self.beings[who]["items"].pop()
        self.beings[it]["at"] = self.beings[who]["at"]
        return self.runs(LOSES, item=it)

    # ---- what the script asks for
    GetLastPlayerDied = GetLastRespawnButtonPresser = GetEnteringObject = GetExitingObject = GetLastUsedBy = GetLastSpeaker = GetItemActivator = lambda self: self.event["who"]
    GetModuleItemLost = GetItemActivated = lambda self: self.event["item"]
    GetItemActivatedTarget = lambda self: self.event.get("at", NOBODY)
    GetLastSpell = lambda self: self.event["spell"]
    GetModule = lambda self: self.module
    GetGold = lambda self, who: self.beings[who]["gold"]
    GetXP = lambda self, who: self.beings[who]["xp"]
    GetMaxHitPoints = lambda self, who: 30
    GetLocation = lambda self, who: self.beings[who]["at"]
    GetStartingLocation = lambda self: spot("the start", 0)
    GetObjectUUID = lambda self, who: self.beings[who].get("uuid", f"u{who.id}")
    GetObjectByUUID = lambda self, uuid: next((who for who in self.beings if self.GetObjectUUID(who) == uuid), NOBODY)
    GetObjectByTag = GetWaypointByTag = lambda self, tag, *_: next((who for who, one in self.beings.items() if one["tag"] == tag), NOBODY)
    GetItemPossessor = lambda self, it, *_: next((who for who, one in self.beings.items() if it in one["items"]), NOBODY)
    SetName = lambda self, who, name: self.beings[who].__setitem__("name", name)
    SetXP = lambda self, who, n: self.beings[who].__setitem__("xp", n)
    TakeGoldFromCreature = lambda self, n, who, _: self.beings[who].__setitem__("gold", self.beings[who]["gold"] - n)
    PopUpDeathGUIPanel = lambda self, who, may, wait, number, text: self.did.append(("panel", who, bool(may), text))
    SendMessageToPC = lambda self, who, text: self.did.append(("told", who, text))
    DeleteLocalString = lambda self, who, name: self.vars.pop((who, name), None) and None
    EffectResurrection, EffectHeal, EffectDeath, EffectVisualEffect = (lambda self, *_, what=what: Magic(what) for what in ("alive", "heal", "death", "looks"))
    TagEffect = lambda self, effect, tag: Magic(effect.what, tag)
    GetEffectTag = lambda self, effect: effect.tag
    GetEffectType = lambda self, effect, _: {"poison": 31, "curse": 33}.get(effect.what, 0)
    GetIsEffectValid = lambda self, effect: int(effect.what != "")
    RemoveEffect = lambda self, who, effect: self.beings[who]["effects"].remove(effect)
    JumpToLocation = lambda self, where: self.beings[self.machine.object_self].__setitem__("at", where)

    def GetFirstEffect(self, who):
        self.effects = [*self.beings[who]["effects"]]
        return self.GetNextEffect(who)

    def GetNextEffect(self, who):
        return self.effects.pop(0) if self.effects else Magic()

    def ApplyEffectToObject(self, how, effect, who, *_):
        if effect.what == "alive":
            self.beings[who]["dead"] = False
        elif effect.what == "death":
            self.dies(who)
        elif how == 2:
            self.beings[who]["effects"].append(effect)

    def CreateObject(self, kind, code, where, *_):
        root = load_gff(self.files[f"{code}.utp"])[0]
        return self.new(name=dying.questing.name_of(root), tag=str(root["Tag"]), code=code, at=where, fields=root)

    def CreateItemOnObject(self, code, who, *_):
        root = load_gff(self.files[f"{code}.uti"])[0]
        self.beings[who]["items"].append(it := self.new(name=dying.questing.name_of(root), tag=str(root["Tag"]), code=code))
        return it

    def DestroyObject(self, it, *_):
        self.waits.append((self.now, lambda: self.destroyed(it)))  # at the end of the script, as in the game

    def destroyed(self, it):
        for one in self.beings.values():
            one["items"] = [other for other in one["items"] if other != it]
        self.beings.pop(it, None)


class Played(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One module for all of it: each test says its rule, and takes it off again"""
        opened = paper.opened(world())
        cls.module = opened.__enter__()
        cls.addClassCleanup(opened.__exit__, None, None, None)
        for name in ("Temple of Dawn", "Old Crypt"):
            cls.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")
        cls.module.call("make_person", who="Brother Anselm: a priest", area="Temple of Dawn")
        cls.module.check.kept |= altar(cls.module.files(), "templeofdawn")

    def setUp(self):
        self.before = {name: data for name, data in self.module.files().items() if name.endswith((".git", ".ifo"))}
        self.addCleanup(lambda: self.module.check.kept.update(self.before))

    def says(self, words):
        return "\n".join(self.module.call("make_system", what=words))

    def server(self, words):
        self.said = self.says(words)
        return Server(self.module.files())

    # ---- what is written
    def test_it_is_told_and_taken_off_without_a_trace(self):
        self.assertIn("nw_o0_respawn runs when a dead player presses Respawn", self.says("how is it when a player dies?"))
        self.assertIn("one uses it.", self.says("players who die leave a body that others can carry to the altar in the temple, which raises them"))  # an altar that nobody could use before
        self.assertEqual([(int(one["Static"]), int(one["Useable"])) for one in load_gff(self.module.files()["templeofdawn.git"])[0]["Placeable List"] if str(one["Tag"]) == "ALTAR"], [(0, 1)])
        self.says("players who die leave a body that others can carry to the priest, who raises them for 200 gold. They wake up at the altar in the temple after a minute, for 10 % of their gold")
        said = self.says("how is it now?")
        for part in ("They wake up in Temple of Dawn at", "1 minute later at the earliest. It costs 10 % of their gold.", "Their body stays where they died", "Brother Anselm in Temple of Dawn raises whom one brings there, for 200 gold: with the body in one's bag one talks to them."):
            self.assertIn(part, said)
        root = load_gff(self.module.files()["module.ifo"])[0]
        self.assertEqual({str(root[event]) for event in (*dying.ALWAYS, *dying.CARRIED, dying.BUTTON)}, {"au_death"})
        self.assertIn("as it was before", self.says("take the death system off"))
        plain = lambda files: {name: load_gff(files[name])[0] for name in self.before}
        now, then = plain(self.module.files()), plain(self.before)
        for one in (now, then):
            module_check.with_variables(one["module.ifo"], {}, lambda name: name == "aurora_mcp")
        self.assertEqual(kept(then, now), [])

    def test_a_second_sentence_changes_the_first_and_not_the_place(self):
        self.says("when players die, they wake up in the temple, for 10 % of their gold")
        files = self.module.files()
        root, kind = load_gff(files["templeofdawn.git"])
        next(one for one in root["WaypointList"] if str(one["Tag"]) == "AU_WAKE")["XPosition"] = gff.Float(33.5)  # the user moved it
        self.module.check.kept |= {"templeofdawn.git": packed(root, kind)}
        self.assertIn("in Temple of Dawn at 34,", self.says("and they lose 50 xp per level"))
        self.assertEqual(sum(str(one["Tag"]) == "AU_WAKE" for one in load_gff(self.module.files()["templeofdawn.git"])[0]["WaypointList"]), 1)
        self.says("they wake up in the crypt")
        there = {name: sum(str(one["Tag"]) == "AU_WAKE" for one in load_gff(self.module.files()[f"{name}.git"])[0].get("WaypointList") or ()) for name in ("templeofdawn", "oldcrypt")}
        self.assertEqual(there, {"templeofdawn": 0, "oldcrypt": 1})
        self.assertEqual({name: variables_of(load_gff(self.module.files()["module.ifo"])[0]).get(f"AU_DEATH_{name}") for name in ("GOLD", "XP", "WHERE")}, {"GOLD": 10, "XP": 50, "WHERE": "in the crypt"})

    def test_what_is_not_there_is_named_and_nothing_changes(self):
        for words, said in (("when players die they wake up at the inn", "is called 'the inn'"), ("when players die they wake up at the well in the temple", "called 'the well' in Temple of Dawn"),
                            ("the healer raises dead players", "called 'healer', who could raise the dead"), ("when players die, a ghost of them walks around", "a ghost of them walks around"), ("when players die, they wake up", "nothing about dying that can be made")):
            with self.subTest(words), self.assertRaisesRegex(Exception, re.escape(said)):
                self.says(words)
        self.assertEqual({name: self.module.files()[name] for name in self.before}, self.before)
        self.assertIn("NOT DONE, not understood: their ghost walks around.", self.says("when players die, they wake up in the temple, their ghost walks around"))

    def test_a_script_of_the_user_s_own_is_named(self):
        root, kind = load_gff(self.module.files()["module.ifo"])
        root["Mod_OnSpawnBtnDn"] = gff.ResRef("my_respawn")
        self.module.check.kept |= {"module.ifo": packed(root, kind)}
        self.assertIn("The module's own script for Respawn, my_respawn, doesn't run", self.says("when players die they wake up in the temple"))
        self.says("and it costs 20 gold")
        self.says("take the death system off")
        self.assertEqual(str(load_gff(self.module.files()["module.ifo"])[0]["Mod_OnSpawnBtnDn"]), "my_respawn")

    # ---- what players see of it
    def test_who_presses_respawn_wakes_up_there_and_pays(self):
        server = self.server("when players die, they wake up in the temple, for 10 % of their gold and 500 xp for each level")
        self.assertIn(("script", "nw_o0_death"), server.dies(server.ANNA))  # what stood there before runs first
        server.passes(3)
        self.assertEqual(server.panel(server.ANNA), (True, "You have died. If you respawn: you wake up in Temple of Dawn. It costs 10 % of your gold and 500 experience for each level."))
        server.beings[server.ANNA]["effects"] = [Magic("poison"), Magic("bless")]
        server.presses(server.ANNA)
        anna = server.beings[server.ANNA]
        self.assertEqual((anna["dead"], anna["at"].area, anna["gold"], anna["xp"], anna["effects"]), (False, "templeofdawn", 900, 3000, [Magic("bless")]))  # 2000 would be level 2
        self.assertEqual(server.bodies(), [])
        server.passes(20)
        self.assertFalse(any("AU_DEAD_" in name for _, name in server.vars))

    def test_a_level_is_lost_only_if_somebody_said_so(self):
        for more, left in (("", 3000), (", and they can lose a level", 2000)):
            with self.subTest(more):
                server = self.server(f"when players die, they lose 500 xp for each level{more}")
                server.dies(server.ANNA)
                server.passes(3)
                server.presses(server.ANNA)
                self.assertEqual((server.beings[server.ANNA]["xp"], server.beings[server.ANNA]["at"]), (left, spot("the start", 0)))

    def test_one_waits_as_long_as_the_user_said(self):
        server = self.server("when players die, they wake up in the temple after 30 seconds")
        server.dies(server.ANNA)
        server.passes(29)
        self.assertEqual(server.panel(server.ANNA), (False, "You have died. You can respawn in 30 seconds."))
        server.runs(BUTTON, who=server.ANNA)  # the window of the game's own script had the button for a moment
        self.assertTrue(server.beings[server.ANNA]["dead"])
        server.passes(2)
        self.assertTrue(server.panel(server.ANNA)[0])
        server.presses(server.ANNA)
        self.assertFalse(server.beings[server.ANNA]["dead"])
        server.dies(server.ANNA)
        server.passes(20)
        server.beings[server.ANNA]["dead"] = False  # a friend's spell, and the next death
        server.passes(6)
        server.dies(server.ANNA)
        server.passes(10)
        self.assertFalse(server.panel(server.ANNA)[0], "the time of the death before opened it")

    BODY = "players who die leave a body that others can carry to the priest, who raises them for 200 gold. Nobody can respawn by themselves"

    def test_a_friend_carries_the_body_to_the_priest(self):
        server = self.server(self.BODY)
        server.dies(server.ANNA)
        server.passes(3)
        self.assertEqual((server.bodies(), server.panel(server.ANNA)[0]), ([("lies", "The body of Anna", spot("Old Crypt", 5))], False))
        server.takes(server.BERT)
        server.passes(0)
        self.assertEqual((server.bodies(), server.beings[server.ANNA]["effects"]), ([("carried", "The body of Anna", "Bert")], [Magic("looks", "AU_DEATH")]))
        priest = server.called("Brother Anselm")
        self.assertNotIn(("script", "nw_c2_default4"), server.runs(TALK, me=priest, who=server.BERT))  # he doesn't begin to talk
        server.passes(0)
        anna = server.beings[server.ANNA]
        self.assertEqual((anna["dead"], anna["at"].area, anna["gold"], anna["effects"], server.beings[server.BERT]["gold"], server.bodies()), (False, "templeofdawn", 1000, [], 800, []))
        self.assertEqual(server.runs(TALK, me=priest, who=server.BERT), [("script", "nw_c2_default4")])  # and with nobody in the bag he talks as ever

    def test_who_cannot_pay_keeps_the_body(self):
        server = self.server(self.BODY)
        server.beings[server.BERT]["gold"] = 199
        server.dies(server.ANNA)
        server.takes(server.BERT)
        server.passes(0)
        server.runs(TALK, me=server.called("Brother Anselm"), who=server.BERT)
        self.assertEqual((server.told(server.BERT), server.beings[server.ANNA]["dead"], server.beings[server.BERT]["gold"], len(server.bodies())), (["To raise the dead costs 200 gold."], True, 199, 1))

    def test_two_bodies_in_one_bag_are_both_raised(self):
        """The search through the bag was begun before another one went through the same bag, and the first body was all that it found"""
        server = self.server(self.BODY.replace("the priest", "the altar"))
        third = Object(502)
        server.beings[third] = {**server.beings[server.BERT], "name": "Cid", "items": [], "effects": []}
        for who in (server.ANNA, server.BERT):
            server.dies(who)
            server.takes(third)
            server.passes(0)
        server.beings[third]["items"].insert(1, server.new(name="a rope", tag="ROPE"))
        self.assertEqual(len(server.bodies()), 2)
        self.assertIn(("script", "my_bell"), server.runs(USED, me=server.called("Stone Altar"), who=third))
        server.passes(0)
        self.assertEqual(([server.beings[who]["dead"] for who in (server.ANNA, server.BERT)], server.bodies(), server.beings[third]["gold"]), ([False, False], [], 600))
        server.runs(USED, me=server.called("Stone Altar"), who=third)
        self.assertEqual(server.told(third)[-1], "You carry nobody who could be raised.")

    def test_a_body_that_is_dropped_or_left_behind_lies_there(self):
        server = self.server(self.BODY)
        server.dies(server.ANNA)
        server.takes(server.BERT)
        server.passes(0)
        server.beings[server.BERT]["at"] = spot("Old Crypt", 40)
        server.drops(server.BERT)
        server.passes(0)
        self.assertEqual(server.bodies(), [("lies", "The body of Anna", spot("Old Crypt", 40))])
        server.takes(server.BERT)
        server.passes(0)
        kept = [*server.beings[server.BERT]["items"]]
        server.runs(LEAVES, who=server.BERT)
        self.assertEqual(server.bodies()[0], ("lies", "The body of Anna", spot("Old Crypt", 40)))
        server.beings[server.BERT]["items"] = kept  # his character was saved with it
        server.runs(ENTERS, who=server.BERT)
        server.passes(0)
        self.assertEqual(server.bodies(), [("lies", "The body of Anna", spot("Old Crypt", 40))])

    def test_of_two_who_bend_down_one_gets_it(self):
        server = self.server(self.BODY)
        server.dies(server.ANNA)
        body = server.body()
        server.runs(USED, me=body, who=server.BERT)
        server.runs(USED, me=body, who=server.BERT)
        server.passes(0)
        self.assertEqual(server.bodies(), [("carried", "The body of Anna", "Bert")])

    def test_a_spell_raises_them_too(self):
        for spell in (142, 153):  # on the body, wherever it was carried
            server = self.server(self.BODY)
            server.dies(server.ANNA)
            server.runs(SPELL, me=server.body(), spell=spell)
            server.passes(0)
            self.assertEqual((server.beings[server.ANNA]["dead"], server.bodies()), (False, []))
        server.dies(server.ANNA)
        server.runs(SPELL, me=server.body(), spell=100)  # another spell does nothing
        self.assertTrue(server.beings[server.ANNA]["dead"])
        server.takes(server.BERT)
        server.passes(0)
        server.beings[server.ANNA]["dead"] = False  # and on themselves: the script finds out
        server.passes(7)
        self.assertEqual((server.bodies(), server.beings[server.ANNA]["effects"]), ([], []))

    def test_the_body_is_used_on_the_priest_or_on_somebody_else(self):
        server = self.server(self.BODY)
        server.dies(server.ANNA)
        server.takes(server.BERT)
        server.passes(0)
        it = server.beings[server.BERT]["items"][0]
        server.runs(USES_ITEM, who=server.BERT, item=it, at=server.ANNA)
        self.assertEqual(server.told(server.BERT), ["Bring the body to Brother Anselm in Temple of Dawn."])
        server.runs(USES_ITEM, who=server.BERT, item=it, at=server.called("Brother Anselm"))
        self.assertFalse(server.beings[server.ANNA]["dead"])

    def test_who_leaves_dead_comes_back_dead(self):
        server = self.server(self.BODY)
        server.dies(server.ANNA)
        server.passes(3)
        gone = server.beings.pop(server.ANNA)
        server.takes(server.BERT)
        server.passes(10)
        server.runs(TALK, me=server.called("Brother Anselm"), who=server.BERT)
        self.assertIn("their soul is far away", server.told(server.BERT)[-1])
        again = Object(503)
        server.beings[again] = {**gone, "dead": False, "uuid": f"u{server.ANNA.id}", "effects": []}
        server.runs(ENTERS, who=again)
        server.passes(4)
        self.assertEqual((server.beings[again]["dead"], server.bodies()), (True, [("carried", "The body of Anna", "Bert")]))
        server.runs(TALK, me=server.called("Brother Anselm"), who=server.BERT)
        server.passes(0)
        self.assertEqual((server.beings[again]["dead"], server.bodies()), (False, []))
        server.runs(ENTERS, who=again)  # and alive they stay alive
        server.passes(4)
        self.assertFalse(server.beings[again]["dead"])


class Compiled(unittest.TestCase):
    def test_the_script_is_compiled_as_it_is(self):
        rows = dict(line.split() for line in (SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(rows, {"au_death": hashlib.sha256(source("au_death.nss")).hexdigest()}, "The source was changed: compile it and put its fingerprint into compiled.txt")
        self.assertFalse(re.search(r"[^\x00-\x7f]", source("au_death.nss").decode()))
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        self.assertEqual(Compiler(lambda one: nwscript if one == "nwscript.nss" else source(one)).compile("au_death.nss")[0], (SCRIPTS / "au_death.ncs").read_bytes())

    def test_the_body_lies_in_a_folder_that_the_palette_has(self):
        def folders(rows):
            for one in rows:
                yield from [int(one["ID"])] if "ID" in one else ()
                yield from folders(one.get("LIST") or ())
        for kind, number in dying.FOLDERS.items():
            try:
                rows = load_gff(terrain.found_file(f"{kind}palstd.itp")[0])[0]["MAIN"]
            except (ValueError, OSError):
                self.skipTest("needs the installed game")
            self.assertIn(number, [*folders(rows)])
        self.assertEqual({name[-3:]: int(load_gff(data)[0]["PaletteID"]) for name, data in dying.blueprints().items()}, {"uti": dying.FOLDERS["item"], "utp": dying.FOLDERS["placeable"]})


if __name__ == "__main__":
    unittest.main()
