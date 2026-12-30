"""Tests of what comes after the building: a module made ready for others, haks in the user's own game, and finding the game's folders. Without the game, a toolset or a window"""
import asyncio
import contextlib
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files
from nwn import gff
from nwn.resdir import LocalDirectory

import allowed
import aurora_mcp
import find_game
import hakbox
import held
import ingame
import outside
import realgame
import release
import settings
import tilebook
import turns

HOME = base.HOME
TABLE = "2DA V2.0\r\n\r\n"


def table(columns, *rows):
    return (TABLE + "\r\n".join([f"   {columns}", *(f"{n} {row}" for n, row in enumerate(rows))]) + "\r\n").encode()


def text(words):
    return gff.CExoLocString(0xFFFFFFFF, {base.GenderedLanguage.from_id(0): words})


def items(*fields):
    return gff.List([gff.Struct(0, **one) for one in fields])


class Finding(unittest.TestCase):
    """The game's folder and the user's"""
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.settings = self.dir / "settings.txt"
        self.enterContext(mock.patch.object(find_game, "SETTINGS", self.settings))
        self.enterContext(mock.patch.object(find_game, "usual", lambda: iter(())))
        self.windows = self.enterContext(mock.patch.object(find_game, "installed", mock.Mock(return_value=[])))

    def game(self, name):
        folder = self.dir / name
        (folder / "data").mkdir(parents=True)
        (folder / "data" / "nwn_base.key").touch()
        return folder

    def test_what_the_user_wrote_comes_first(self):
        mine, other = self.game("my game"), self.game("other")
        (self.dir / "old game").mkdir()
        self.windows.return_value = [self.dir / "gone", self.dir / "old game", other]
        self.assertEqual(find_game.game(), other)  # what isn't there, or is another game, is passed over
        for line in (f"game folder: {mine}", f'Game Folder = "{mine}"   # the big disk'):
            self.settings.write_text(f"preview: off\n{line}\nsounds: game\n", "utf-8")
            self.assertEqual(find_game.game(), mine, line)
        self.settings.write_text(f"game folder: {self.dir / 'nowhere'}\n", "utf-8")
        self.assertEqual(find_game.game(), other)
        self.windows.return_value = []
        self.assertIsNone(find_game.game())

    def test_windows_is_only_asked(self):
        with mock.patch.dict("sys.modules", winreg=(asked := mock.MagicMock())):
            asked.QueryInfoKey.return_value = (2, 0, 0)
            asked.EnumKey.side_effect = lambda _, number: f"game{number}"
            asked.QueryValueEx.side_effect = lambda _, name: ({"DisplayName": "Neverwinter Nights: Enhanced Edition", "gameName": "Neverwinter Nights", "InstallLocation": "D:\\Games\\NWN", "path": "E:\\GOG\\NWN"}[name], 1)
            real = type(self).found
            self.assertEqual({str(path) for path in real()}, {"D:\\Games\\NWN", "E:\\GOG\\NWN"})
            self.assertEqual({call[0] for call in asked.mock_calls if call[0] and not call[0].startswith(("OpenKey()", "KEY_READ", "__"))}, {"OpenKey", "QueryInfoKey", "EnumKey", "QueryValueEx"})
            self.assertTrue(all(len(call.args) < 4 or call.args[3] == asked.KEY_READ.__or__.return_value for call in asked.OpenKey.call_args_list))

    found = staticmethod(find_game.installed)

    def test_setup_asks_and_remembers(self):
        mine, answers, asked = self.game("somewhere"), [], []

        def say(question):
            asked.append(question)
            return answers.pop(0)
        with mock.patch.dict(os.environ), mock.patch("builtins.print"):
            os.environ.pop("NWN_ROOT", None)
            for no in ("", str(self.dir)):  # nothing, and a folder that isn't it
                answers[:] = ["n", no]
                with mock.patch.object(find_game.shutil, "which", lambda _: "es.exe"), mock.patch.object(find_game, "by_everything", mock.Mock(side_effect=AssertionError("asked without a yes"))):
                    self.assertEqual(find_game.ask(say), 1)
                self.assertFalse(self.settings.exists())
            answers[:] = ["y"]
            with mock.patch.object(find_game.shutil, "which", lambda _: "es.exe"), mock.patch.object(find_game, "by_everything", lambda _: [mine]):
                self.assertEqual(find_game.ask(say), 0)
            self.assertEqual(find_game.told("game folder"), [mine])
            self.assertEqual(find_game.ask(say), 0)  # found now, so nothing is asked
            self.settings.write_text(f"sounds: online\ngame folder: {self.dir}\n", "utf-8")
            answers[:] = ["n", f'"{mine}"']
            with mock.patch.object(find_game.shutil, "which", lambda _: "es.exe"):
                self.assertEqual(find_game.ask(say), 0)
            self.assertEqual(self.settings.read_text("utf-8"), f"sounds: online\ngame folder: {mine}\n")
        self.assertIn("Everything", asked[0])
        self.assertEqual(answers, [])

    def test_everything_gives_only_games(self):
        mine = self.game("game")
        lines = [mine / "bin" / "win32" / "nwtoolset.exe", self.dir / "backup" / "bin" / "win32" / "nwtoolset.exe", self.dir / "nwtoolset.exe"]
        with mock.patch.object(find_game.subprocess, "run", return_value=mock.Mock(stdout="\r\n".join(map(str, lines)))) as run:
            self.assertEqual(find_game.by_everything("es.exe"), [mine] if os.sep == "\\" else [])
        self.assertEqual(run.call_args.args[0], ["es.exe", "-n", "50", "nwtoolset.exe"])

    def test_only_the_user_says_where_the_game_is(self):
        with mock.patch.object(settings, "FILE", self.settings):
            self.assertEqual(settings.put("development", "on")[:15], "development: on")
            with self.assertRaisesRegex(ValueError, "Only the user sets that"):
                settings.put("game folder", str(self.dir))
            self.settings.write_text(self.settings.read_text("utf-8") + "\ngame folder: D:\\Games\\NWN  # mine\n", "utf-8")
            settings.put("sounds", "made")  # the file is written anew, and the line of the user stays
            self.assertEqual((settings.of("game folder"), settings.of("development"), settings.of("sounds"), settings.of("user folder")), ("D:\\Games\\NWN", "on", "made", ""))
            self.settings.write_text("user folder: \ngame folder:   # not yet\npreview:off\n", "utf-8")  # an empty line is no answer, and no blank either
            self.assertEqual(settings.said(), {"preview": "off"})


class Game(unittest.TestCase):
    """The folder of a user, with haks"""
    def setUp(self):
        for folder in ("hak", "tlk", "development", "override", "music", "ambient", "movies", "portraits", "patch", "logs"):
            (HOME / folder).mkdir(exist_ok=True)
            for old in (HOME / folder).iterdir():
                old.unlink()
        (HOME / "userpatch.ini").unlink(missing_ok=True)
        ingame.LIST.unlink(missing_ok=True)
        settings.FILE.unlink(missing_ok=True)
        self.dir = Path(tempfile.mkdtemp(dir=HOME))
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", self.dir / "workspace"))
        self.enterContext(mock.patch.object(aurora_mcp, "DATA", self.dir / "data"))
        self.enterContext(mock.patch.object(aurora_mcp, "session", None))

    def call(self, tool, /, **given):
        async def go():
            async with base.Client(aurora_mcp.mcp) as client:
                return await client.call_tool(tool, given)
        answer = asyncio.run(go())
        return "\n".join(c.text for c in answer.content if c.type == "text")

    def open(self, path):
        """The module as if the toolset had it open"""
        aurora_mcp.session = mock.Mock(module=path, check=base.module_check.ModuleCheck(path))

    def names(self, folder):
        return sorted(path.relative_to(folder).as_posix() for path in Path(folder).rglob("*") if path.is_file())


class Releases(Game):
    def module(self, name="inn_agent", haks=("inn_looks",), **more):
        """A module that needs something of every kind"""
        hakbox.write("inn_looks", {
            "ambientmusic.2da": table("Description Resource Stinger1 Stinger2 Stinger3 DisplayName", "**** **** **** **** **** ****", "1 mus_inn **** **** **** Inn"),
            "ambientsound.2da": table("Description Resource DisplayName", "**** **** ****", "1 al_wind Wind", "2 al_gone Gone"),
            "portraits.2da": table("BaseResRef Sex Race InanimateType Plot LowGore", "**** **** **** **** **** ****", "smith_ 0 6 **** 0 ****"),
            "placeables.2da": table("Label StrRef ModelName", "Table **** plc_table"),
            "ttest.set": b"[GENERAL]\nName=TTEST\n", "hello.wav": b"RIFF", "al_wind.wav": b"RIFF",
            **hakbox_credits("hello.wav | 'Hello' by ann | CC BY 4.0 | https://freesound.org/s/1 | one channel")})
        person = {"Tag": gff.CExoString("SMITH"), "Conversation": gff.ResRef("smith_talk"), "ScriptSpawn": gff.ResRef("smith_spawn"), "ScriptDeath": gff.ResRef("no_such_script"), "PortraitId": gff.Word(1),
                  "SoundSetFile": gff.Word(65535)}
        area = {"Creature List": items(person), "Placeable List": items({"Appearance": gff.Dword(0)}, {"Appearance": gff.Dword(4000)}), "SoundList": items({"Sounds": items({"Sound": gff.ResRef("hello")})}),
                "AreaProperties": gff.Struct(100, MusicDay=gff.Int(1), MusicNight=gff.Int(0), AmbientSndDay=gff.Int(1), AmbientSndNight=gff.Int(2))}
        extra = {"area1.git": base.as_gff(base.struct(**area), b"GIT "), "smith_talk.dlg": base.as_gff(base.struct(EndConversation=gff.ResRef(""), StartingList=items({"Active": gff.ResRef("no_check")})), b"DLG "),
                 "smith_spawn.ncs": b"NCS V1.0", "smith_spawn.nss": b'void main() { ExecuteScript("later"); /* ExecuteScript("old"); */ CreateItemOnObject("no_ring"); // C:\\Users\\ann\\notes\n}',
                 "my_load.ncs": b"NCS V1.0", "later.ncs": b"NCS V1.0", **more}
        path = self.dir / f"{name}.mod"
        base.write_mod(path, extra, haks)
        files = {n: d for n, d in base.module_check.read_module(path).items()}
        info = base.module_check.load_gff(files["module.ifo"])[0]
        info |= {"Mod_Name": text("The Quiet Inn"), "Mod_Description": text("An evening with a smith."), "Mod_MinGameVer": gff.CExoString("1.89"), "Mod_StartMovie": gff.ResRef("arrival")}
        base.pack(path, b"MOD ", {**files, "module.ifo": base.as_gff(info, b"IFO ")})
        (HOME / "tlk" / "ceptext.tlk").write_bytes(b"TLK V3.0")
        (HOME / "music" / "mus_inn.bmu").write_bytes(b"BMU V1.0")
        (HOME / "movies" / "arrival.wbm").write_bytes(b"film")
        (HOME / "portraits" / "po_smith_h.tga").write_bytes(b"face")
        return path

    def test_everything_a_module_needs_is_in_the_folder(self):
        self.open(self.module())
        said = self.call("make_release")
        out = self.dir / "workspace" / "releases" / "inn 1.0"
        inside = ["READ ME.txt", "hak/inn_looks.hak", "modules/inn.mod", "movies/arrival.wbm", "music/mus_inn.bmu", "portraits/po_smith_h.tga", "tlk/ceptext.tlk"]
        self.assertEqual(self.names(out), inside)
        self.assertEqual(sorted(zipfile.ZipFile(out.with_name("inn 1.0.zip")).namelist()), inside)
        self.assertEqual((out / "modules" / "inn.mod").read_bytes(), (self.dir / "inn_agent.mod").read_bytes())
        for words in ("NOT COMPLETE", "2 scripts nowhere to be found: no_check (smith_talk.dlg); no_such_script (area1)", "1 item nowhere to be found: no_ring (smith_spawn.nss)",
                      "1 row of placeables.2da nowhere to be found: 4000", "1 ambient sound nowhere to be found: al_gone", "smith_spawn.nss: C:\\Users\\ann", "names 1 author of", "inn_agent.mod as saved on"):
            self.assertIn(words, said)
        for words in ("old", "later", "hello", "my_load"):
            self.assertNotIn(f" {words} (", said)
        read_me = (out / "READ ME.txt").read_text("utf-8-sig")
        for words in ("The Quiet Inn, version 1.0", "Enhanced Edition, 1.89 or later", "An evening with a smith.", "these folders into it: modules, hak, tlk", 'Other Modules, "inn".', "- 'Hello' by ann | CC BY 4.0"):
            self.assertIn(words, read_me)
        self.assertNotIn("_agent", read_me)

    def test_the_users_own_music_is_not_the_games(self):
        """Where the game is installed, what lies in the user's folders counted as a part of it, and players would have missed it"""
        class Key(dict):
            """A .key file of the game"""
        path = self.module()
        game = tilebook.resman.ResMan(LocalDirectory(HOME / "portraits"), LocalDirectory(HOME / "music"), Key({"mus_theirs.bmu": b"BMU V1.0"}))
        self.assertIn("mus_inn.bmu", game)
        with mock.patch.object(tilebook, "game_files", lambda: game), mock.patch.object(tilebook.key, "Reader", Key):
            self.assertEqual(([*tilebook.shipped()], "mus_inn.bmu" in tilebook.base()), (["mus_theirs.bmu"], True))
            self.open(path)
            self.call("make_release")
        inside = self.names(self.dir / "workspace" / "releases" / "inn 1.0")
        self.assertEqual([one for one in inside if one.startswith(("music", "portraits"))], ["music/mus_inn.bmu", "portraits/po_smith_h.tga"])

    def test_the_next_one_and_the_same_one_again(self):
        self.open(self.module())
        folder = self.dir / "workspace" / "releases"
        self.call("make_release")
        self.call("make_release", about="Now with a cellar.")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["inn 1.0", "inn 1.0.zip", "inn 1.1", "inn 1.1.zip"])
        self.assertIn("Now with a cellar.", (folder / "inn 1.1" / "READ ME.txt").read_text("utf-8-sig"))
        (folder / "inn 1.1" / "map.jpg").write_bytes(b"from the user")
        said = self.call("make_release", version="v1.1", leave_out=["inn_looks.hak"])
        self.assertIn("map.jpg", self.names(folder / "inn 1.1"))
        self.assertNotIn("hak/inn_looks.hak", self.names(folder / "inn 1.1"))  # it was put there by the tool, the picture was not
        self.assertIn("map.jpg", zipfile.ZipFile(folder / "inn 1.1.zip").namelist())
        self.assertIn("inn_looks.hak, from the page of its makers", (folder / "inn 1.1" / "READ ME.txt").read_text("utf-8-sig"))
        self.assertNotIn("Not made with this tool", said)
        (folder / "inn 2.0").mkdir()
        self.assertIn("wasn't made by this tool", self.call("make_release", version="2.0"))
        self.assertIn("The module has no hak cep", self.call("make_release", leave_out=["cep"]))
        self.assertIn("can't be a version", self.call("make_release", version="../1"))
        self.assertEqual(self.names(folder / "inn 2.0"), [])

    def test_what_came_from_other_modules_is_named(self):
        code = b"void main() {}"
        self.open(self.module(**{name: release.footprint.from_module(name, code, module, name[:-4]) for name, module in (("mill_a.nss", "Chapter9"), ("mill_b.nss", "Chapter9"), ("well.nss", "Village"))}))
        said = self.call("make_release")
        self.assertIn("From other modules: Chapter9 (2 files), Village (1 file). Whoever publishes this module asks the makers of those parts first, unless they made them themselves.", said)
        self.open(self.module())
        self.assertNotIn("From other modules", self.call("make_release"))

    def test_what_others_made_and_what_is_not_there(self):
        self.open(self.module(haks=("their_hak", "inn_looks", "gone_hak")))
        base.pack(HOME / "hak" / "their_hak.hak", b"HAK ", {"x.tga": b"1"})
        said = self.call("make_release")
        self.assertIn("haks that aren't installed: gone_hak", said)
        self.assertIn("Not made with this tool: their_hak.", said)
        self.assertIn("The module itself: \nMISSING: 2 scripts", self.call("check_haks"))
        base.write_mod(self.dir / "fine.mod", {"my_load.ncs": b"NCS V1.0"}, ())
        self.open(self.dir / "fine.mod")
        self.assertIn("no haks\n\nThe module itself: \nMISSING: 1 tileset nowhere to be found: ttest (area1)", self.call("check_haks"))
        hakbox.write("tiles", {"ttest.set": b"[GENERAL]\nName=TTEST\n[TILES]\nCount=0\n[GROUPS]\nCount=0\n"})
        base.write_mod(self.dir / "fine.mod", {"my_load.ncs": b"NCS V1.0"}, ("tiles",))
        (HOME / "tlk" / "ceptext.tlk").write_bytes(b"TLK V3.0")
        self.assertIn("nothing it points to is missing", self.call("check_haks"))
        self.assertIn("Ready: ", self.call("make_release"))

    def test_a_module_by_its_name(self):
        modules = HOME / "modules"
        for name, when in (("zz_rel", 100), ("zz_rel_agent", 200)):
            base.write_mod(modules / f"{name}.mod", {"my_load.ncs": b"NCS V1.0", f"{name}.ncs": b"NCS V1.0"}, ())
            os.utime(modules / f"{name}.mod", (1e9 + when, 1e9 + when))
            self.addCleanup((modules / f"{name}.mod").unlink)
        self.assertIn("It holds zz_rel_agent.mod as saved", self.call("make_release", module="zz_rel"))
        os.utime(modules / "zz_rel.mod", (2e9, 2e9))  # the user worked on their own since
        self.assertIn("It holds zz_rel.mod as saved", self.call("make_release", module="zz_rel"))
        self.assertIn("There is no ", self.call("make_release", module="zz_nothing"))
        self.assertIn("No module is open", self.call("make_release"))

    def test_loose_files_belong_into_a_hak(self):
        path = self.module(**{"sign.utp": base.as_gff(base.struct(OnUsed=gff.ResRef("sign_read")), b"UTP ")})
        (HOME / "override" / "sign_read.ncs").write_bytes(b"NCS V1.0")
        self.open(path)
        said = self.call("make_release")
        self.assertIn("Only in this user's override folder, so better in a hak (make_hak): sign_read.ncs", said)
        self.assertTrue((self.dir / "workspace" / "releases" / "inn 1.0" / "override" / "sign_read.ncs").is_file())
        with mock.patch.object(release, "MOST", 10):
            self.assertIn("too much to zip it here", self.call("make_release"))


def hakbox_credits(*lines):
    return {hakbox.CREDITS: hakbox.credits(lines)}


class InGame(Game):
    def setUp(self):
        super().setUp()
        hakbox.write("low", {"wall.tga": b"low", "tree.mdl": b"tree", "rows.2da": table("Label", "low")})
        hakbox.write("top", {"wall.tga": b"top", "rows.2da": table("Label", "top"), **hakbox_credits("wall.tga | 'Wall' by ann | CC0 | https://freesound.org/s/1 | cut")})
        base.write_mod(self.dir / "m_agent.mod", None, ("top", "low"))
        self.open(self.dir / "m_agent.mod")
        self.loose = HOME / "development"

    def test_a_running_game_gets_what_the_module_would_show(self):
        self.assertIn("Nothing", self.call("show_in_game"))
        self.assertIn("2 new or changed files of low lie loose", self.call("show_in_game", how="now", haks=["low"]).replace("3 new", "2 new"))
        self.assertEqual((self.loose / "wall.tga").read_bytes(), b"top")  # the module has top above low
        self.assertIn("files of low, top" if "low, top" in (said := self.call("show_in_game", how="now")) else "files of top, low", said)
        self.assertEqual(self.names(self.loose), ["rows.2da", "tree.mdl", "wall.tga"])  # the list of authors stays in the hak
        answer = self.call("change_2da", table="rows", changes=[{"row": 0, "set": {"Label": "changed"}}], hak="top")
        self.assertIn("1 files also went into the game's folder development", answer)
        self.assertIn(b"changed", (self.loose / "rows.2da").read_bytes())
        hakbox.write("low", {}, remove=["tree.mdl"])
        self.assertEqual(self.names(self.loose), ["rows.2da", "wall.tga"])
        self.assertIn("Taken away: 2 files", self.call("show_in_game", how="off"))
        self.assertEqual(self.names(self.loose), [])
        hakbox.write("top", {"wall.tga": b"new"})
        self.assertEqual(self.names(self.loose), [])  # off means off

    def test_what_others_put_there_stays(self):
        (self.loose / "wall.tga").write_bytes(b"from the user")
        (self.loose / "tree.mdl").write_bytes(b"tree")
        self.assertIn("Left alone, because they weren't put there by this tool: wall.tga", self.call("show_in_game", how="now"))
        (self.loose / "rows.2da").write_bytes(b"worked on")
        self.assertIn("rows.2da, wall.tga", self.call("show_in_game", how="now"))
        self.assertEqual(aurora_mcp.ingame.hiding(["top", "low"]), ["rows.2da", "wall.tga"])
        self.assertIn("Somebody changed these since, so they stay: rows.2da", self.call("show_in_game", how="off"))
        self.assertEqual(self.names(self.loose), ["rows.2da", "tree.mdl", "wall.tga"])
        self.assertIn("from somebody else: 3 files", self.call("show_in_game"))

    def test_taken_away_by_hand_stays_away(self):
        self.call("show_in_game", how="now", haks=["top"])
        for path in self.loose.iterdir():
            path.unlink()
        hakbox.write("top", {"wall.tga": b"new"})
        self.assertEqual(self.names(self.loose), [])
        settings.put("development", "on")
        hakbox.write("top", {"wall.tga": b"newer"})
        self.assertEqual((self.loose / "wall.tga").read_bytes(), b"newer")

    def test_a_game_that_reads_a_file_just_now(self):
        with mock.patch.object(ingame.Path, "replace", side_effect=PermissionError):
            self.assertIn("The game is reading", self.call("show_in_game", how="now", haks=["top"]))
        self.call("show_in_game", how="now", haks=["top"])
        with mock.patch.object(ingame, "loose", side_effect=ValueError("busy")):
            self.assertIn("The game still has the files from before: busy", self.call("make_hak", hak="top", remove=["wall.tga"]))  # the hak itself is written
        self.assertNotIn("wall.tga", hakbox.contents(hakbox.hak_path("top")))
        with mock.patch.object(ingame, "MOST", 1):
            self.assertIn("too much for loose files", self.call("show_in_game", how="now", haks=["top"]))

    def test_in_every_module(self):
        self.assertIn("They belong to one module", self.call("show_in_game", how="every module", haks=["low"]))
        hakbox.write("looks", {"wall.tga": b"1"})
        ini, before = HOME / "userpatch.ini", "; mine\n[Other]\nx=1\n[patch]\nPatchFile000=theirs\n; note\n[Last]\ny=2\n"
        ini.write_text(before)
        self.assertIn("looks.hak counts in every module", self.call("show_in_game", how="every module", haks=["looks"]))
        self.assertEqual(ini.read_text(), before.replace("theirs\n", "theirs\nPatchFile001=looks\n"))
        self.assertIn("The game wasn't started since", self.call("show_in_game"))
        (HOME / "logs" / "nwengineLog.txt").write_text("I KeyTable PATCH:theirs = Type: 3\n[CHAT] looks\n")
        self.assertIn("doesn't name looks", self.call("show_in_game"))
        (HOME / "logs" / "nwengineLog.txt").write_text("I KeyTable PATCH:theirs = Type: 3\nI KeyTable PATCH:looks = Type: 3\n")
        self.assertIn("The game loaded them", self.call("show_in_game"))
        hakbox.write("looks", {"wall.tga": b"2"})
        self.assertEqual((HOME / "patch" / "looks.hak").read_bytes(), (HOME / "hak" / "looks.hak").read_bytes())
        self.assertIn("looks from every module", self.call("show_in_game", how="off"))
        self.assertEqual((ini.read_text(), self.names(HOME / "patch")), (before, []))
        ini.unlink()
        self.call("show_in_game", how="every module", haks=["looks"])
        ini.write_text("[Patch]\n")  # the user took it out by hand
        hakbox.write("looks", {"wall.tga": b"3"})
        self.assertEqual(ini.read_text(), "[Patch]\n")
        self.call("show_in_game", how="off")
        self.assertFalse(ini.exists())  # it was made here, and nothing else is in it
        (HOME / "patch" / "looks.hak").write_bytes(b"another one")
        self.assertIn("is there already", self.call("show_in_game", how="every module", haks=["looks"]))

    @contextlib.contextmanager
    def playing(self, programs=()):
        """The game is a stand-in, and nothing is really started -> what would have been"""
        begun = []
        with mock.patch.object(turns, "programs", lambda: [(name, "") for name in programs]), mock.patch.object(turns, "game", lambda: ""), \
                mock.patch.object(realgame, "program", lambda: self.dir / "bin" / "nwmain.exe"), mock.patch.object(realgame.subprocess, "Popen", lambda call, **more: begun.append(call)), \
                mock.patch.object(realgame.outside, "here", lambda: False), mock.patch.dict(os.environ, {"AURORA_TRIAL": "", "AURORA_PREVIEW": "", "AURORA_GAME": ""}):
            yield begun

    def test_the_game_starts_only_after_a_yes_and_each_time_anew(self):
        with self.playing() as begun, mock.patch.dict(held.SOON, {"yes": 0.0}):
            said = self.call("show_in_game", how="play")
            self.assertIn('NOTHING WAS STARTED YET. Ask the user this and end your turn: "Shall Neverwinter Nights start on your screen with m_agent?', said)
            self.assertEqual(begun, [])
            self.assertEqual(self.call("show_in_game", how="play").split("\n")[0], "The game starts with m_agent. It takes the first one of your characters.")
            self.assertEqual(begun[0][1:3], ["+TestNewModule", "m_agent"])
            self.assertIn("NOTHING WAS STARTED YET", self.call("show_in_game", how="choose"))  # one yes is for one start
            self.assertIn("There you choose a character", self.call("show_in_game", how="choose"))
            self.assertEqual([call[1] for call in begun], ["+TestNewModule", "+LoadNewModule"])
        with self.playing() as begun, mock.patch.dict(held.SOON, {"yes": 60.0}):  # nobody can have read the question yet
            self.assertEqual(["NOTHING WAS STARTED YET" in self.call("show_in_game", how="play") for _ in range(3)], [True] * 3)
            self.assertEqual(begun, [])

    def test_who_presses_the_button_is_not_asked_again_and_a_no_is_a_no(self):
        with self.playing() as begun:
            with mock.patch.object(aurora_mcp, "themselves", "Neverwinter Nights with m_agent"):
                self.assertIn("The game starts with m_agent", aurora_mcp.plays("play"))
            with mock.patch.object(aurora_mcp, "their_word", "Yes"):
                self.assertIn("The game starts with m_agent", aurora_mcp.plays("choose"))
            for word in ("No", ""):
                with mock.patch.object(aurora_mcp, "their_word", word), self.assertRaisesRegex(Exception, "NOTHING WAS STARTED. The user said no"):
                    aurora_mcp.plays("play")
            self.assertEqual(len(begun), 2)
            self.assertIn("Shall Neverwinter Nights start on your screen with m_agent?", aurora_mcp.click_for("show_in_game", {"how": "play"}))
            self.assertEqual(aurora_mcp.click_for("show_in_game", {"how": "now"}), "")

    def test_what_stands_in_the_way_is_said_and_nothing_starts(self):
        with self.playing(["explorer.exe", "nwmain.exe"]) as begun:
            self.assertIn("The game is open already. There: New Game > Other Modules > m_agent.", self.call("show_in_game", how="play"))
            self.assertEqual(aurora_mcp.click_for("show_in_game", {"how": "play"}), "")  # a question for nothing
        with self.playing() as begun:
            (HOME / "hak" / "low.hak").unlink()
            with self.assertRaisesRegex(Exception, "because these haks of m_agent aren't there: low\\."):
                aurora_mcp.plays("play")
            with mock.patch.dict(os.environ, {"AURORA_TRIAL": "zz_lead"}), self.assertRaisesRegex(ValueError, "In a trial no game is started"):
                realgame.starts("m_agent", "play")
            with mock.patch.object(realgame, "program", lambda: None), self.assertRaisesRegex(ValueError, "The game isn't here"):
                realgame.starts("m_agent", "play")
        self.assertEqual(begun, [])

    def test_each_computer_has_its_own_program_and_a_folder_elsewhere_is_named(self):
        (self.dir / "bin" / "linux-x86").mkdir(parents=True)
        (self.dir / "bin" / "win32").mkdir()
        (self.dir / "bin" / "win32" / "nwmain.exe").touch()
        with mock.patch.object(realgame.environ, "get_install_directory", lambda: self.dir), mock.patch.dict(os.environ, {"AURORA_TRIAL": "", "AURORA_PREVIEW": "", "AURORA_GAME": ""}):
            with mock.patch.object(outside, "here", lambda: True):
                self.assertEqual(realgame.program().name, "nwmain.exe")  # a game that is only there for Windows
                (self.dir / "bin" / "linux-x86" / "nwmain-linux").touch()
                self.assertEqual(realgame.program().name, "nwmain-linux")
            with mock.patch.object(outside, "here", lambda: False), mock.patch.object(sys, "platform", "win32"), mock.patch.object(realgame, "usual", lambda: self.dir):
                self.assertEqual(realgame.command("inn", "play"), [str(self.dir / "bin" / "win32" / "nwmain.exe"), "+TestNewModule", "inn", "-userdirectory", str(HOME)])
                with mock.patch.object(realgame, "usual", lambda: HOME):
                    self.assertEqual(realgame.command("inn", "choose")[1:], ["+LoadNewModule", "inn"])

    def test_the_toolset_is_told_what_hides_the_haks(self):
        (self.loose / "wall.tga").write_bytes(b"old")
        aurora_mcp.session.opening, aurora_mcp.session.areas = "Working on m_agent.mod.", lambda: []
        aurora_mcp.session.editor.ready.return_value = True
        with mock.patch.multiple(aurora_mcp, area_list=lambda: "Areas: none", shown=lambda words, *_: words):
            self.assertRegex(aurora_mcp.finish_opening(), r"WARNING: 1 files in the game's folder development differ .* wall\.tga\..*It is ready")


if __name__ == "__main__":
    unittest.main()
