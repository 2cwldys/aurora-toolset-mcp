"""Tests of NWNX for servers: finding its functions by words, what a module's scripts use, the folder of a server from a sentence, and its log. With a made-up NWNX, module and logs: no server, no
Docker and no internet"""
import asyncio
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402  first: it keeps the tests away from the user's own files
from nwn import gff

import allowed
import aurora_mcp
import hakbox
import ingame
import nwnx
import paper
import reference
import shelf

HOME = base.HOME
CORE = 'const string NWNX_Core = "NWNX_Core";\n/// @brief Is this plugin there?\nint NWNX_Core_PluginExists(string sPlugin);\nint NWNX_Core_PluginExists(string sPlugin)\n{\n    NWNXPushString(sPlugin);\n}\n'
EVENTS = '''/// @file nwnx_events.nss
/**
 # Events
_______________________________________
    ## Lantern Events
    - NWNX_ON_LANTERN_LIT_BEFORE
    - NWNX_ON_LANTERN_LIT_AFTER
    - NWNX_ON_LANTERN_OUT_BEFORE

    `OBJECT_SELF` = The one who carries it.

    Event Data Tag        | Type   | Notes
    ----------------------|--------|-------
    OIL                   | int    | How much
    LANTERN               | object | |
_______________________________________
    ## Party Events
    - NWNX_ON_PARTY_*_BEFORE

    `OBJECT_SELF` = The player
*/
const string NWNX_ON_PARTY_LEAVE_BEFORE = "NWNX_ON_PARTY_LEAVE_BEFORE";
const string NWNX_ON_PARTY_KICK_BEFORE = "NWNX_ON_PARTY_KICK_BEFORE";

/// @brief Scripts can subscribe to events.
/// @param evt The event name.
void NWNX_Events_SubscribeEvent(string evt, string script);

/// Skips the event.
/// @note More of it
void NWNX_Events_SkipEvent();
'''
RENAME = '''/// @brief Set the name that others see.
/// @param oTarget Whose name.
void NWNX_Rename_SetPCNameOverride(object oTarget, string sNewName, string sPrefix = "",
                                   object oObserver = OBJECT_INVALID);
struct NWNX_Rename_Name NWNX_Rename_GetPCNameOverride(object oTarget);
'''
FILES = {"Core/NWScript/nwnx_core.nss": CORE, "Plugins/Events/NWScript/nwnx_events.nss": EVENTS, "Plugins/Rename/NWScript/nwnx_rename.nss": RENAME, "Plugins/Rename/NWScript/nwnx_rename_t.nss": "void main() {}",
         "Plugins/WebHook/NWScript/nwnx_webhook.nss": "void NWNX_WebHook_SendWebHookHTTPS(string host, string path);\n",
         "Plugins/WebHook/NWScript/nwnx_webhook_rch.nss": '#include "nwnx_webhook"\n#include "nwnx_events"\nvoid Rich() { NWNX_Events_SkipEvent(); }\n',
         "CMakeLists.txt": "set(TARGET_NWN_BUILD 8193)\nset(TARGET_NWN_BUILD_REVISION 40)\nset(TARGET_NWN_BUILD_POSTFIX 2)\n"}
GREET = b'#include "nwnx_rename"\nvoid main() { NWNX_Rename_SetPCNameOverride(GetEnteringObject(), "A stranger"); }'
CAREFUL = b'#include "my_tools"\n#include "nwnx_rename"\nvoid main() { if (HasPlugin("NWNX_Rename")) NWNX_Rename_SetPCNameOverride(OBJECT_SELF, "X"); }'
TOOLS = b'int HasPlugin(string sPlugin) { return NWNXGetIsAvailable() && NWNX_Core_PluginExists(sPlugin); }'
LOAD = b'#include "nwnx_events"\nvoid main() { if (NWNXGetIsAvailable()) NWNX_Events_SubscribeEvent("NWNX_ON_LANTERN_LIT_BEFORE", "on_lantern"); }'
HANDLER = b'#include "nwnx_events"\nvoid main() { NWNX_Events_SkipEvent(); /* NWNX_SQL_ExecuteQuery("x"); */ }'
SCRIPTS = {"greet.nss": GREET, "careful.nss": CAREFUL, "my_tools.nss": TOOLS, "my_load.nss": LOAD, "on_lantern.nss": HANDLER}


def world():
    """For results that are kept: a module with these scripts, and that NWNX beside the server"""
    return paper.World(module=SCRIPTS, beside={f"submodules/nwnx/{name}": text.encode() for name, text in FILES.items()})


class WithNWNX(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(dir=HOME))
        self.source = self.dir / "nwnx"
        for name, text in FILES.items():
            (self.source / name).parent.mkdir(parents=True, exist_ok=True)
            (self.source / name).write_text(text, "utf-8")
        self.lib = nwnx.Library(self.source)
        self.enterContext(mock.patch.object(nwnx, "library", lambda: self.lib))
        self.enterContext(mock.patch.object(nwnx, "on_linux", lambda: False))
        self.enterContext(mock.patch.object(nwnx, "native", mock.Mock(side_effect=AssertionError("a program was started"))))
        self.addCleanup(allowed.once.clear)
        self.addCleanup(shutil.rmtree, allowed.WORKSPACE / "servers", ignore_errors=True)
        base.pack(HOME / "hak" / "inn_looks.hak", b"HAK ", {"wall.tga": b"wall"})
        (HOME / "tlk" / "ceptext.tlk").write_bytes(b"TLK V3.0")

    def module(self, files=None, name="inn_agent", game="1.89", haks=("inn_looks",)):
        path = self.dir / f"{name}.mod"
        base.write_mod(path, SCRIPTS if files is None else files, haks)
        every = base.module_check.read_module(path)
        info = base.module_check.load_gff(every["module.ifo"])[0]
        info |= {"Mod_MinGameVer": gff.CExoString(game)}
        base.pack(path, b"MOD ", {**every, "module.ifo": base.as_gff(info, b"IFO ")})
        return path

    def without(self):
        self.lib = nwnx.Library(self.dir / "nowhere")


class Knowing(WithNWNX):
    def test_what_stands_in_the_source_is_read(self):
        self.assertEqual((self.lib.version, self.lib.image), ("8193.40.2", "nwnxee/unified:build8193.40.2"))
        names = {one.name: one for one in self.lib.functions}
        rename = names["NWNX_Rename_SetPCNameOverride"]
        self.assertEqual((rename.plugin, rename.include, rename.about), ("Rename", "nwnx_rename", "Set the name that others see."))
        self.assertIn('string sPrefix = "", object oObserver', rename.line)
        self.assertIn("NWNX_Rename_GetPCNameOverride", names)  # it gives a struct
        self.assertEqual(names["NWNX_Events_SkipEvent"].about, "Skips the event.")
        self.assertEqual(names["NWNX_Core_PluginExists"].plugin, "Core")
        self.assertNotIn("nwnx_rename_t", self.lib.paths)
        lantern, party = self.lib.events
        self.assertEqual((lantern.title, lantern.self, lantern.data), ("Lantern Events", "The one who carries it.", (("OIL", "int"), ("LANTERN", "object"))))
        self.assertEqual(party.names, ("NWNX_ON_PARTY_KICK_BEFORE", "NWNX_ON_PARTY_LEAVE_BEFORE"))

    def test_the_image_is_that_of_the_commit(self):
        commit = "0123456789abcdef0123456789abcdef01234567"
        inside = self.dir / "modules" / "nwnx"
        (inside / "refs").mkdir(parents=True)
        (self.source / ".git").write_text("gitdir: ../modules/nwnx\n")
        for head, more in ((commit, None), ("ref: refs/main", commit)):
            (inside / "HEAD").write_text(head + "\n")
            if more:
                (inside / "refs" / "main").write_text(more)
            self.assertEqual(nwnx.Library(self.source).image, "nwnxee/unified:0123456")
        (inside / "refs" / "main").unlink()  # packed away
        self.assertEqual(nwnx.Library(self.source).image, "nwnxee/unified:build8193.40.2")

    def test_words_find_it(self):
        text = nwnx.about("rename players")
        self.assertRegex(text, r"Plugins: Rename: .*\n(?:.*\n)*void NWNX_Rename_SetPCNameOverride\(")
        text = nwnx.about("when somebody lights a lantern")
        self.assertRegex(text, r"Event NWNX_ON_LANTERN_LIT_BEFORE, NWNX_ON_LANTERN_LIT_AFTER.*\. OBJECT_SELF: The one who carries it\. Data: OIL \(int\), LANTERN \(object\)\.")
        self.assertIn("SubscribeEvent", text)
        self.assertIn("NWNX_Events_SkipEvent()", nwnx.about("NWNX_Events_SkipEvent"))
        self.assertIn("No function or event", nwnx.about("own damage types"))
        self.assertIn("Damage: ", nwnx.about("own damage types"))  # the plugin is known in any case
        with self.assertRaisesRegex(ValueError, "Say what"):
            nwnx.found("the player of my")

    def test_without_the_source_it_says_how_to_get_it(self):
        self.without()
        text = nwnx.about("rename players")
        self.assertRegex(text, r"(?s)Rename: .*submodule update --init --depth 1 submodules/nwnx")
        with self.assertRaisesRegex(ValueError, "submodules/nwnx.*Nothing was changed"):
            nwnx.answer("get the includes", self.module(), print, "inn_agent")

    def test_every_need_is_a_plugin(self):
        self.assertLessEqual({one for needs in nwnx.NEEDS.values() for one in needs} | {*nwnx.NEEDS} | {name for _, name in nwnx.EVENT_OF}, {*nwnx.PLUGINS})

    def test_the_other_tools_find_it_too(self):
        with mock.patch.dict(reference.PLACES, nwnx=shelf.Place(str(self.source), ".", ".nss", "")):
            self.assertRegex(aurora_mcp.look_up("SetPCNameOverride", "nwnx"), r"nwnx_rename:\d+  void NWNX_Rename_SetPCNameOverride")
            self.assertIn("GPLv3", aurora_mcp.read_script("nwnx_rename"))
        with mock.patch.dict(reference.PLACES, nwnx=shelf.Place("nwnx", "nothing", ".nss", "")), self.assertRaisesRegex(Exception, "submodules/nwnx"):
            aurora_mcp.look_up("SetPCNameOverride", "nwnx")


class Using(WithNWNX):
    def test_what_scripts_use(self):
        uses = nwnx.Uses(SCRIPTS)
        self.assertEqual({name: {*scripts} for name, scripts in uses.plugins.items()}, {"Rename": {"greet", "careful"}, "Events": {"my_load", "on_lantern"}})  # not SQL: that is a comment
        self.assertEqual(uses.bare, ["greet"])  # careful asks through its include, on_lantern is only called by NWNX
        self.assertEqual((uses.missing, dict(uses.unknown)), ({"nwnx_rename", "nwnx_events"}, {}))
        text = "\n".join(uses.told())
        self.assertRegex(text, r"NOT GUARDED: greet\.")
        self.assertIn("NWNXGetIsAvailable() && NWNX_Core_PluginExists", text)

    def test_the_includes_in_a_module_are_no_use_of_it(self):
        uses = nwnx.Uses({"nwnx_events.nss": EVENTS.encode(), "nwnx_rename.nss": RENAME.replace("\n", "\r\n").encode()})
        self.assertEqual((uses.on(), uses.versions), ([], []))
        self.assertEqual(nwnx.Uses({"nwnx_rename.nss": b"void NWNX_Rename_Old();"}).versions, ["nwnx_rename"])

    def test_what_this_version_does_not_have(self):
        uses = nwnx.Uses({"a.nss": b'void main() { if (NWNX_Util_PluginExists("X")) NWNX_Rename_SetPCNameOveride(OBJECT_SELF, "x"); NWNX_Lua_Eval("x"); }',
                          "b.nss": b'void NWNX_Rename_Mine(object o) { }\nvoid main() { NWNX_Rename_Mine(OBJECT_SELF); NWNX_Events_SubscribeEvent("NWNX_ON_LANTERN_LOST_BEFORE", "c"); }'})
        self.assertEqual({*uses.unknown}, {"NWNX_Util_PluginExists", "NWNX_Rename_SetPCNameOveride", "NWNX_Lua_Eval", "NWNX_ON_LANTERN_LOST_BEFORE"})
        text = "\n".join(uses.told())
        self.assertIn("It is NWNX_Core_PluginExists now", text)
        self.assertIn("Do you mean NWNX_Rename_SetPCNameOverride?", text)
        self.without()
        self.assertEqual({*nwnx.Uses({"a.nss": b"void main() { NWNX_Rename_Whatever(); NWNX_Lua_Eval(); }"}).unknown}, {"NWNX_Lua_Eval"})  # it can't know more

    def test_events_and_helpers_bring_their_plugins(self):
        uses = nwnx.Uses({"a.nss": b'#include "nwnx_webhook_rch"\nvoid main() { Rich(); }', "b.nss": b'string s = "NWNX_ON_WEBHOOK_SUCCESS";',
                          "c.ncs": b"NCS V1.0..NWNX_SQL..NWNX_ON_HTTPCLIENT_FAILED..NWNX_Unknown"})
        self.assertEqual(uses.on(["MaxLevel"]), ["ELC", "Events", "HTTPClient", "MaxLevel", "SQL", "WebHook"])

    def test_the_includes_come_into_the_module(self):
        came, path = {}, self.module()
        said = nwnx.answer("get the includes", path, came.update, "inn_agent")
        self.assertEqual({*came}, {"nwnx_core.nss", "nwnx_events.nss", "nwnx_rename.nss"})
        self.assertIn("8193.40.2", said)
        with self.assertRaisesRegex(ValueError, "isn't open. open_module"):
            nwnx.answer("get the includes", path, came.update, "another")
        path = self.module({**SCRIPTS, **came, "nwnx_rename.nss": b"void NWNX_Rename_Old();"})
        came.clear()
        self.assertIn("Compile these again, they use an include that changed: careful, greet.", nwnx.answer("get the includes", path, came.update, "inn_agent"))
        self.assertEqual({*came}, {"nwnx_rename.nss"})
        came.clear()
        nwnx.answer("get the includes for nwnx_webhook_rch", self.module({}), came.update, "inn_agent")
        self.assertEqual({*came}, {"nwnx_core.nss", "nwnx_events.nss", "nwnx_webhook.nss", "nwnx_webhook_rch.nss"})  # with what it includes itself
        with self.assertRaisesRegex(ValueError, "has no nwnx_lua"):
            nwnx.answer("get the include nwnx_lua", path, came.update, "inn_agent")

    def test_the_includes_go_into_development(self):
        folder = ingame.place("DEVELOPMENT")
        folder.mkdir(exist_ok=True)
        (folder / "nwnx_rename.nss").write_bytes(b"// my own")
        said = nwnx.answer("get the includes for Rename into development", None)
        self.assertIn("Left alone, because they weren't put there by this tool: nwnx_rename.nss", said)
        self.assertEqual((folder / "nwnx_core.nss").read_bytes(), (self.source / "Core/NWScript/nwnx_core.nss").read_bytes())
        self.assertEqual(ingame.away(), (["nwnx_core.nss"], []))
        (folder / "nwnx_rename.nss").unlink()

    def test_check(self):
        said = nwnx.answer("check my scripts", self.module())
        self.assertRegex(said, r"NWNX plugins in use: Events, Rename\.")
        self.assertIn("works without it, too", nwnx.answer("check my scripts", self.module({"my_load.nss": LOAD, "nwnx_events.nss": EVENTS.encode()})))
        self.assertIn("no script uses NWNX", nwnx.answer("check it", self.module({})))


class Serving(WithNWNX):
    def test_sentences(self):
        for text, wanted in (("run my module on a server with NWNX", "run"), ("start my server", "run"), ("stop", "stop"), ("stop the server", "stop"), ("shut it down", "stop"), ("restart it", "restart"),
                             ("is the server running?", "status"), ("what went wrong?", "log"), ("why doesn't my server start?", "log"), ("the server crashed", "log"), ("get the includes for Events", "includes"),
                             ("which function renames players?", "find"), ("when a player drops an item", "find"), ("rename players", "find"), ("how do I stop the server from a script", "find"),
                             ("check my scripts", "check"), ("when a player logs in", "find"), ("how do I run a script when a player starts to fight", "find"), ("prepare a server for 10 players", "run")):
            self.assertEqual(nwnx.wish(text), wanted, text)

    def test_settings_by_words(self):
        settings, secrets, plugins, said, rest = nwnx.understood('Run my module for up to 20 players on port 5122, called "The Old Harbor", no pvp, levels 5 to 15, very hard, DM password "a b", password xyz, purple')
        self.assertEqual(settings, {"NWN_SERVERNAME": "The Old Harbor", "NWN_PORT": "5122", "NWN_MAXCLIENTS": "20", "NWN_MINLEVEL": "5", "NWN_MAXLEVEL": "15", "NWN_PVP": "0", "NWN_DIFFICULTY": "4"})
        self.assertEqual(secrets, {"NWN_DMPASSWORD": "a b", "NWN_PLAYERPASSWORD": "xyz"})
        self.assertEqual((plugins, rest), ([], ["purple"]))
        self.assertNotRegex(" ".join(said), "xyz|a b")
        for text, key, value in (("a public server", "NWN_PUBLICSERVER", "1"), ("a server that is not public", "NWN_PUBLICSERVER", "0"), ("a private server", "NWN_PUBLICSERVER", "0"), ("full pvp", "NWN_PVP", "2"),
                                 ("a server named Winter of the Wolf for 8 players", "NWN_SERVERNAME", "Winter of the Wolf"), ("levels up to 30", "NWN_MAXLEVEL", "30"), ("reload it when empty", "NWN_RELOADWHENEMPTY", None)):
            self.assertEqual(nwnx.understood(text)[0].get(key), value, text)
        self.assertEqual(nwnx.understood("run it with the Tweaks plugin and Profiler")[2], ["Profiler", "Tweaks"])
        self.assertEqual(nwnx.understood("a server for players up to level 50, max level 50")[2], ["MaxLevel"])
        for text in ("port 80", "0 players", "levels 20 to 10"):
            with self.assertRaisesRegex(ValueError, "Nothing was made"):
                nwnx.understood(text)

    def test_values_that_shells_read_right(self):
        self.assertEqual([nwnx.quoted(text) for text in ("a $b \"c\"", "Ann's Inn")], ["'a $b \"c\"'", '"Ann\'s Inn"'])
        for text in ("a\nb", "Ann's $5"):
            with self.assertRaises(ValueError):
                nwnx.quoted(text)

    def test_the_folder_of_a_server(self):
        path = self.module(haks=("Inn_Looks",))
        said = nwnx.answer('run my module for 12 players, called "Harbor", DM password s3cret', path)
        folder = allowed.WORKSPACE / "servers" / "inn"
        env = nwnx.read_settings(folder / "server.env")[0]
        self.assertEqual((env["NWN_MODULE"], env["NWN_MAXCLIENTS"], env["NWN_SERVERNAME"], env["NWNX_CORE_SKIP_ALL"]), ("inn", "12", "Harbor", "y"))
        self.assertEqual({key for key in env if key.endswith("_SKIP")}, {"NWNX_EVENTS_SKIP", "NWNX_RENAME_SKIP", "NWNX_SERVERLOGREDIRECTOR_SKIP"})
        self.assertEqual((folder / "home/modules/inn.mod").read_bytes(), path.read_bytes())
        self.assertEqual((folder / "home/hak/inn_looks.hak").read_bytes(), (HOME / "hak/inn_looks.hak").read_bytes())
        self.assertEqual((folder / "home/names.txt").read_bytes(), b"hak/inn_looks.hak hak/Inn_Looks.hak\n")
        self.assertIn("image: nwnxee/unified:build8193.40.2", (folder / "docker-compose.yml").read_text())
        for name in ("server.sh", "server.env", "passwords.env", "docker-compose.yml", ".gitignore"):
            data = (folder / name).read_bytes()
            self.assertNotIn(b"\r", data, name)
            self.assertEqual(b"s3cret" in data, name == "passwords.env", name)
        self.assertIn("passwords.env\n", (folder / ".gitignore").read_text())
        self.assertNotIn("s3cret", said)
        self.assertRegex(said, r"(?s)plugins switched on: Events, Rename\..*NOT GUARDED: greet.*scp -r .*bash server\.sh start.*5121/udp")

        # again, after somebody changed things there
        (folder / "home/servervault/ann").mkdir(parents=True)
        (folder / "home/servervault/ann/hero.bic").write_bytes(b"BIC")
        text = (folder / "server.env").read_text("utf-8").replace("NWN_PVP='1'", "NWN_PVP='2'") + "NWNX_TWEAKS_DISABLE_PAUSE='y'\n"
        (folder / "server.env").write_text(text, "utf-8")
        said = nwnx.answer("run my module on port 5130 with the Tweaks plugin", self.module({}, haks=()))
        env = nwnx.read_settings(folder / "server.env")[0]
        self.assertEqual((env["NWN_PVP"], env["NWN_PORT"], env["NWN_MAXCLIENTS"], env["NWNX_TWEAKS_DISABLE_PAUSE"]), ("2", "5130", "12", "y"))
        self.assertEqual({key for key in env if key.endswith("_SKIP")}, {"NWNX_TWEAKS_SKIP", "NWNX_SERVERLOGREDIRECTOR_SKIP"})
        self.assertIn('"5130:5130/udp"', (folder / "docker-compose.yml").read_text())
        self.assertIn("s3cret", (folder / "passwords.env").read_text())
        self.assertTrue((folder / "home/servervault/ann/hero.bic").is_file())
        self.assertFalse((folder / "home/hak/inn_looks.hak").exists())  # the module doesn't need it any more
        nwnx.answer("run my module", self.module({}, haks=()))
        self.assertIn("NWNX_TWEAKS_SKIP", nwnx.read_settings(folder / "server.env")[0])  # somebody asked for it once

    def test_a_server_with_anvil(self):
        """C# for those who want it: the image of its makers, what was built here beside the module, and the way back"""
        source = self.dir / "submodules"
        for name, text in {"dockerfile": "FROM nwnxee/unified:73cf6ab as nwnx\n\nRUN rm -rf /nwn/nwnx/NWNX_Ruby.so \\\n    /nwn/nwnx/NWNX_Redis.so\n\nFROM debian\n", "CHANGELOG.md": "## Unreleased\n## 8193.37.3\n",
                           "NWN.Anvil/NWN.Anvil.csproj": "<TargetFramework>net8.0</TargetFramework>"}.items():
            (file := source / "anvil" / name).parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, "utf-8")
        for name in ("bin/Bells/Bells.dll", "bin/Bells/en/Bells.resources.dll", "obj/Bells.dll"):
            (file := allowed.WORKSPACE / "anvil/Bells" / name).parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"MZ")
        path, folder = self.module({"a.nss": b"void main() { NWNX_Redis_GET(); }"}), allowed.WORKSPACE / "servers" / "inn"
        with mock.patch.object(nwnx.anvil.reference, "HOME", source):
            said = nwnx.answer("run my module with Anvil for 12 players", path)
            self.assertRegex(said, r"(?s)With Anvil 8193\.37\.3.*Bells.*340 MB.*Its NWNX is nwnxee/unified:73cf6ab.*MISSING: Anvil's server has no Redis")
            self.assertNotIn("Not understood", said)
            image = lambda: re.search(r"image: (\S+)", (folder / "docker-compose.yml").read_text())[1]
            there = lambda: sorted(file.relative_to(folder / "home/anvil").as_posix() for file in (folder / "home/anvil").rglob("*") if file.is_file())
            self.assertEqual((image(), there()), ("nwndotnet/anvil:8193.37.3", ["Plugins/Bells/Bells.dll", "Plugins/Bells/en/Bells.resources.dll"]))
            nwnx.answer("run my module on port 5130", path)
            self.assertEqual(image(), "nwndotnet/anvil:8193.37.3")  # chosen once, it stays
            nwnx.answer("run my module without Anvil", path)
            self.assertEqual((image(), there()), ("nwnxee/unified:build8193.40.2", []))
            self.assertNotIn("ANVIL", (folder / "server.env").read_text("utf-8"))

    def test_plugins_with_settings(self):
        path = self.module({"a.nss": b"void main() { NWNX_SQL_ExecuteQuery(); }"})
        nwnx.answer("run my module with levels up to 50", path)
        env = nwnx.read_settings(allowed.WORKSPACE / "servers/inn/server.env")[0]
        self.assertEqual((env["NWNX_SQL_TYPE"], env["NWNX_SQL_DATABASE"], env["NWNX_MAXLEVEL_MAX"], env["NWN_MAXLEVEL"]), ("SQLITE", "inn", "50", "50"))
        self.assertLessEqual({"NWNX_MAXLEVEL_SKIP", "NWNX_ELC_SKIP", "NWNX_SQL_SKIP"}, {*env})

    def test_what_does_not_fit_is_said(self):
        said = nwnx.answer("run my module, purple", self.module(game="1.89.8193.41", haks=("not_there",)))
        self.assertRegex(said, r"(?s)MISSING OR BROKEN: haks that aren't installed: not_there.*wants game 1\.89\.8193\.41 or later.*Not understood, so not used: purple")
        self.assertEqual([nwnx.later(*one) for one in (("8193.40", "8193.40.2"), ("8193.40-3", "8193.40.2"), ("1.89", "8193.40.2"), ("", "8193.40.2"))], [False, True, False, False])

    def test_only_the_user_starts_it(self):
        path, runs = self.module(), []
        run = lambda folder, *words, wait=0: runs.append(words[0]) or {"status": "  It doesn't run.\nended 0\n", "start": "  It is starting.\nended 0\n"}.get(words[0], "ended 0\n")
        with mock.patch.object(nwnx, "on_linux", lambda: True), mock.patch.object(nwnx, "native", run), mock.patch.object(nwnx, "as_linux", str):
            said = nwnx.answer("run my module", path)
            self.assertRegex(said, r"(?s)Prepared: .*not started.*add this line to .*start game server.*Only the user changes")
            self.assertEqual(runs, ["status"])

            async def ask(answer, what="run my module"):
                from mcp_types import ElicitResult
                asked = []

                async def user(_, params):
                    asked.append(params.message)
                    return ElicitResult(action="accept", content={"answer": answer})
                async with base.Client(aurora_mcp.mcp, elicitation_callback=user) as client:
                    done = await client.call_tool("nwnx_server", {"what": what, "module": str(path)})
                    return asked, done.content[0].text
            asked, said = asyncio.run(ask("Only now"))
            self.assertRegex(asked[0], "start a server .* downloads .* opens a port")
            self.assertIn("It is starting.", said)
            self.assertFalse(allowed.may_go_online("server"))  # it was for this time
            runs.clear()
            asked, said = asyncio.run(ask("No"))
            self.assertRegex(said, "(?s)Prepared.*The user said no")
            self.assertNotIn("start", runs)
            self.assertEqual(asyncio.run(ask("No", "which function renames players?"))[0], [])  # nothing to ask for
            self.assertEqual(asyncio.run(ask("No", "only prepare a server"))[0], [])

    def test_starting_that_fails_is_explained(self):
        folder = nwnx.prepare(self.module(), "")[0]
        with mock.patch.object(nwnx, "on_linux", lambda: True), mock.patch.object(nwnx, "native", lambda *_, **__: "Error: Bind for 0.0.0.0:5121 failed: port is already allocated\nended 1\n"):
            allowed.go_online(what="server")
            self.assertRegex(nwnx.operate(folder, "start"), r"(?s)NOT DONE.*STOPPED IT: Another program has this port already")
        with mock.patch.object(nwnx, "on_linux", lambda: True), mock.patch.object(nwnx, "native", lambda *_, **__: ""):
            self.assertIn("still at work", nwnx.operate(folder, "start"))

    def test_questions_without_a_module(self):
        with self.assertRaisesRegex(ValueError, "Which module"):
            nwnx.answer("run my module")
        with self.assertRaisesRegex(ValueError, "No server was prepared"):
            nwnx.answer("stop")
        nwnx.prepare(self.module(), "")
        self.assertIn("bash server.sh stop", nwnx.answer("stop"))  # the one that was prepared last

    @unittest.skipIf(sys.platform == "win32" and not Path("Z:/bin/bash").exists(), "only through Wine or on Linux")
    def test_a_program_of_linux_answers(self):
        folder = self.dir / "with space"
        folder.mkdir()
        (folder / "server.sh").write_text('#!/usr/bin/env bash\ncd "$(dirname "$0")"\nshift\necho "did $*" >logs/told.partial\necho "ended 0" >>logs/told.partial\nmv logs/told.partial logs/told.txt\n', "utf-8", newline="\n")
        self.assertEqual(NATIVE(folder, "status", wait=30), "did status\nended 0\n")


NATIVE = nwnx.native
SOUND = "I [10:00:00] [NWNX_ServerLogRedirector] [ServerLogRedirector.cpp:29] (Server) "


class Reading(WithNWNX):
    def told(self, *lines):
        return nwnx.told_of("\n".join(lines))

    def test_the_causes(self):
        for line, words in (
                ("NWNX: Expected build 8193.37, got build 8193.36.", r"STOPPED IT: .*made for build 8193\.37 .* server is build 8193\.36"),
                ("NWNX: WARNING: POSTFIX VERSION MISMATCH: EXPECTED: 17, GOT: 15", "17 .* has 15"),
                ("E [10:00:00] [NWNX_Core] [ScriptAPI.cpp:78] Plugin 'NWNX_Rename' is not loaded but NWScript 'greet' tried to call function 'SetPCNameOverride'.", "greet calls NWNX_Rename_SetPCNameOverride.*switched off"),
                ("E [10:00:00] [NWNX_Core] [ScriptAPI.cpp:82] Plugin 'NWNX_Util' does not have an event 'Old' registered. (NWScript: 'a', are your nwnx_*.nss files up to date?)", "a calls NWNX_Util_Old"),
                ("E [10:00:00] [NWNX_Core] [Plugin.cpp:51] Unable to load plugin 'NWNX_SQL.so': libmysqlclient.so.21: cannot open shared object file: No such file or directory", "NWNX_SQL.so needs the library libmysqlclient"),
                ("E [NWNX_Core] Unable to load plugin 'NWNX_X.so': /lib/libc.so.6: version `GLIBC_2.38' not found (required by x)", r"needs a newer system \(GLIBC_2\.38\)"),
                ("E [10:00:00] [NWNX_Core] [ScriptAPI.cpp:55] Plugin 'NWNX_Object' failed event 'Serialize'. Error: bad object", "NWNX_Object_Serialize gave up: bad object"),
                ("W [10:00:00] [NWNX_Item] [Item.cpp:9] SetArmorClassOverride: needs NWNX_ITEM_ARMOR_AC_OVERRIDE=true", "Put NWNX_ITEM_ARMOR_AC_OVERRIDE=true into server.env"),
                (" NWNX 8193.37-17 (abc) has crashed. Fatal error: Segmentation fault (11).", "STOPPED IT: The server crashed: Segmentation fault"),
                (SOUND + "Unable to load module \"inn\"", "didn't load the module. inn"),
                (SOUND + "Missing hak: inn_looks", "inn_looks isn't there"),
                (SOUND + "ERROR: TOO MANY INSTRUCTIONS", "too much at once"),
                ("ERROR: ld.so: object '/x/NWNX_Core.so' from LD_PRELOAD cannot be preloaded (cannot open shared object file): ignored.", "runs without NWNX"),
                ("Cannot connect to the Docker daemon at unix:///var/run/docker.sock.", "Docker isn't running"),
                ("nwserver  | E [10:00:00] [NWNX_SQL] [SQL.cpp:8] Reconnect attempt 1 out of 3 failed: Access denied", "no connection to its database. Access denied")):
            self.assertRegex(self.told(line).replace("\n", " "), words, line)

    def test_the_grave_ones_come_first_and_each_once(self):
        call = "E [10:00:0{}] [NWNX_Core] [ScriptAPI.cpp:78] Plugin 'NWNX_Rename' is not loaded but NWScript 'greet' tried to call function 'X'."
        text = self.told("I [10:00:00] [NWNX_Core] [Plugin.cpp:70] Loaded plugin NWNX_Events", call.format(1), call.format(2), "\x1b[31mE [10:00:03] [NWNX_Foo] [Foo.cpp:1] something new\x1b[0m",
                         " NWNX 8193.37-17 (abc) has crashed. Fatal error: Program aborted (6).", "I [10:00:04] [NWNX_Rename] [R.cpp:1] a player is called error")
        self.assertRegex(text, r"(?s)^STOPPED IT: The server crashed.*\(2 times\).*Not known here.*NWNX_Foo: something new\n.*Plugins that were loaded: Events\.$")
        self.assertNotIn("a player is called", text)
        self.assertEqual(self.told("I [10:00:00] [NWNX_Core] [NWNXCore.cpp:1] Loading NWNX.", "hello"), "")

    def test_every_cause_can_be_told(self):
        for cause in nwnx.CAUSES:
            groups = [f"g{n}" for n in range(4)]
            self.assertNotRegex(cause.means.format(*groups) + cause.helps.format(*groups), r"[{}]")

    def test_where_the_log_is(self):
        folder = nwnx.prepare(self.module(), "")[0]
        with self.assertRaisesRegex(ValueError, "no log of inn yet"):
            nwnx.answer("what went wrong?")
        (folder / "logs/nwnx.txt").write_text("NWNX: Expected build 8193.37, got build 8193.36.\n")
        self.assertRegex(nwnx.answer("what went wrong?"), r"From nwnx\.txt of [\d-]+ [\d:]+:\nSTOPPED IT")
        allowed.WORKSPACE.mkdir(exist_ok=True)
        (allowed.WORKSPACE / "mine.log").write_text("all is well\n")
        self.assertRegex(nwnx.answer("what went wrong in mine.log?"), "(?s)No fault in it.*all is well")
        far = Path(tempfile.mkdtemp()) / "far.log"
        far.write_text("x")
        with self.assertRaises(allowed.NotAllowed):
            nwnx.answer(f'what went wrong in "{far}"')
        self.assertIn("crashed", nwnx.answer("I [10:00:00] [NWNX_Core] [a.cpp:1] x\n" * 9 + " NWNX 8193.37-17 (abc) has crashed. Fatal error: Program aborted (6)."))


class Script(unittest.TestCase):
    """server.sh"""
    def test_it_is_a_shell_script(self):
        data = nwnx.SCRIPT.read_bytes()
        self.assertTrue(data.startswith(b"#!/usr/bin/env bash\n"))
        self.assertNotIn(b"\r", data)
        bash = next((path for path in ("/bin/bash", r"C:\Program Files\Git\bin\bash.exe") if Path(path).is_file()), None) if os.sep == "/" or not Path("Z:/bin/bash").exists() else None
        if bash:
            done = subprocess.run([bash, "-n", str(nwnx.SCRIPT)], capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_it_knows_every_setting(self):
        script = nwnx.SCRIPT.read_text("utf-8")
        self.assertLessEqual({*nwnx.PLAIN, *nwnx.SECRETS, "NWN_MODULE", "NWN_SERVERNAME"} - {*re.findall(r"NWN_[A-Z]+", script)}, set())
        for word in ("start", "stop", "restart", "status", "log"):
            self.assertRegex(script, rf"(?m)^\t{word}\) ")


if __name__ == "__main__":
    unittest.main()
