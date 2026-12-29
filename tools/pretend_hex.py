"""Stands for Hex in tests: it answers its two commands as the readme of Hex says, and hears nothing. No test needs Hex, its model or a microphone.

    pretend_hex.py ANSWERS.json transcribe FILE      prints "says", or "fails" and ends with 1, after "waits" seconds
    pretend_hex.py ANSWERS.json status               prints "status", or ends with 1 if there is none: then it isn't open
    pretend_hex.py ANSWERS.json model install        says that the speech model is there, or "no model" and ends with 1
    pretend_hex.py ANSWERS.json --version            prints "version"

What it was asked it writes beside its answers, into asked.json: [[command, how large the recording was, how it begins], ...]. command(answers) is what AURORA_HEX holds then.

For the pages in a real browser servers(folder) gives what the environment of their servers holds: aurora_mcp/dictation.py as it is, but Hex is there as soon as answers.json lies in this folder, a yes fetches nothing
and only says that something is on its way, and the settings are kept in there, too."""
import json
import os
import sys
import time
from pathlib import Path


def command(answers, **said):
    """Writes the answers -> the words for AURORA_HEX. The same ones aren't written again: one that runs already may be reading them, and would find an empty file"""
    if not Path(answers).is_file() or Path(answers).read_text("utf-8") != json.dumps(said):
        Path(answers).write_text(json.dumps(said), "utf-8")
    return json.dumps(words(answers))


def words(answers):
    return [sys.executable, "-X", "utf8", str(Path(__file__).resolve()), str(answers)]


def servers(folder):
    """-> {name: value} for the environment"""
    (Path(folder) / "dictates.py").write_text(f"import sys\nsys.path.insert(0, {str(Path(__file__).resolve().parent)!r})\nimport pretend_hex\npretend_hex.dictates({str(folder)!r}).main(sys.argv[1:])\n", "utf-8")
    return {"AURORA_DICTATION": str(Path(folder) / "dictates.py"), "AURORA_HEX_HOME": str(Path(folder) / "hex"), "AURORA_VOICE_INPUT": "", "AURORA_PYTHON": sys.executable}


def dictates(folder):
    """The dictation of this project, with all that it keeps in this folder"""
    sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "aurora_mcp")]
    import dictation
    import settings
    folder, hexed = Path(folder), dictation.EAR.it
    settings.FILE, hexed.home, hexed.unfit = folder / "settings.txt", folder / "hex", lambda: ""
    hexed.program = lambda: words(folder / "answers.json") if (folder / "answers.json").is_file() else None
    os.environ["AURORA_HEX"] = "made up"  # so it is started like any other program also where Linux is behind Wine
    dictation.begins = lambda: dictation.keeps(words="Hex is being fetched: 10 of 35 MB") or "It is on its way."
    hexed.uninstaller, hexed.gathers, hexed.version = lambda: ["unins000.exe"], lambda: "742 MB", lambda: "3.9.1"
    dictation.leaves = lambda word: dictation.keeps(words=f"The uninstaller of Hex is open: {word}", leaves=True)
    return dictation


def holds(test, saw):
    """What aurora_mcp/page_speak.mjs saw, and what is so on every page with a microphone"""
    asks = lambda **more: {"does": "", "pressed": "false", "hidden": False} | more
    part = lambda name, *keys: {key: saw[name][key] for key in keys or ("does", "pressed", "hidden")}
    with test.subTest("whoever was never asked is asked once, without a press, and nothing is taken out of their hands"):
        test.assertEqual((saw["itself"]["words"], saw["itself"]["on"], saw["itself"]["seen"]), (saw["offer"]["words"], "box", True))
        test.assertIn("the microphone stays here", saw["itself"]["notice"])
        test.assertEqual([saw["once"][key] for key in ("choice", "asks", "here")], ["later", False, False])
        test.assertFalse(saw["once"]["card"])
    with test.subTest("nothing is fetched before a yes, and all of it can be done by keys alone"):
        test.assertEqual((saw["errors"], saw["offer"]["on"], saw["offer"]["seen"], saw["offer"]["words"][0], saw["offer"]["words"][3:]),
                         ([], "card", True, "Speak instead of typing?", ["Yes, fetch it", "Not now", "No, take the microphone away"]))
        test.assertRegex(" ".join(saw["offer"]["words"]), r"what you say stands in the box as text.*Hex by anomalyco \(MIT\).*35 MB from github\.com.*puts it into Windows.*731 MB.*never leaves this computer")
        test.assertEqual((saw["later"]["card"], saw["later"]["on"]), (False, "microphone"))
        test.assertEqual((part("comes"), part("here")), (asks(does="comes"), asks()))
        test.assertIn("Hex is here. Press the microphone", saw["here"]["notice"])
    with test.subTest("one sees that it listens, and the words stand in the box where the cursor was"):
        test.assertEqual((saw["tab"], part("hears"), saw["hears"]["live"], saw["hears"]["border"]), ("microphone", asks(does="hears", pressed="true"), 1, "rgb(179, 38, 30)"))
        test.assertRegex(saw["hears"]["time"], r"^0:0\d$")
        test.assertEqual((saw["written"]["said"], saw["written"]["on"], part("written"), saw["written"]["live"]), ("Put two old sailors at the window", "box", asks(), 0))
        what, size, begins = saw["written"]["asked"]
        test.assertEqual((what, begins), ("transcribe", "1a45dfa3"))  # a WebM
        test.assertGreater(size, 200)  # a quick computer hears the first beep at once, and that is short
        test.assertEqual(saw["undone"], "Put  at the window")
    with test.subTest("it is red only while somebody is heard, and not yet while the browser asks"):
        test.assertEqual((part("asks"), saw["asks"]["live"]), (asks(does="asks"), 0))
        test.assertNotEqual(saw["asks"]["border"], saw["hears"]["border"])
    with test.subTest("Esc forgets it, and nobody writes it down"):
        test.assertEqual((saw["forgotten"]["said"], part("forgotten"), saw["forgotten"]["live"], saw["forgotten"]["asked"]), ("", asks(), 0, 1))
    with test.subTest("what goes wrong is said in words, and the box stays as it was"):
        test.assertIn("Hex wrote nothing down: No model is chosen", saw["fails"]["notice"])
        test.assertIn("Hex heard no words in that", saw["nothing"]["notice"])
        test.assertIn("Hex isn't here yet", saw["gone"]["notice"])
        test.assertEqual([saw[name]["said"] for name in ("fails", "nothing", "gone")], [""] * 3)
        test.assertEqual(len(saw["much"]["said"]), saw["much"]["most"])
        test.assertRegex(saw["much"]["notice"], r"^Not all of it had room in this box\. The rest: .*word$")
    with test.subTest("Hex itself goes only after a yes, and what it has gathered only with a tick"):
        test.assertEqual((saw["leave"]["words"][0], saw["leave"]["words"][3:], saw["leave"]["seen"], saw["leave"]["on"], saw["leave"]["ticked"]), ("Remove Hex?", ["Yes, remove Hex", "No, keep it"], True, "card", False))
        test.assertIn("Also delete what it has gathered, 742 MB: its speech model, its settings and its history", saw["leave"]["also"])
        test.assertEqual((saw["leave"]["kept"], saw["leaves"]), (True, "The uninstaller of Hex is open: leave-all"))
        test.assertIn("Hex is gone from this computer", saw["left"]["notice"])
        test.assertTrue(saw.get("options", {"seen": True})["seen"])
        test.assertEqual((saw["left"]["hidden"], saw["left"]["card"]), (False, False))
        test.assertRegex(saw["left"]["tip"], "it needs Hex, 35 MB from github.com, and its speech model of 731 MB")
    with test.subTest("a no takes it away, and the settings bring it back"):
        test.assertEqual((saw["no"]["hidden"], saw["back"]["hidden"]), (True, False))


def asked(answers):
    file = Path(answers).with_name("asked.json")
    return json.loads(file.read_text("utf-8")) if file.is_file() else []


def main(answers, what, recording=""):
    said, data = json.loads(Path(answers).read_text("utf-8")), Path(recording).read_bytes() if recording and what == "transcribe" else b""
    Path(answers).with_name("asked.json").write_text(json.dumps([*asked(answers), [what, len(data), data[:4].hex()]]), "utf-8")
    time.sleep(said.get("waits", 0))
    if what in ("model", "--version"):
        sys.exit(said.get("no model")) if what == "model" else print(said.get("version", ""))
        return
    if fault := said.get("fails", "") if what == "transcribe" else "" if said.get("status") else "Hex isn't running":
        sys.exit(fault)
    print(said.get("says", "") if what == "transcribe" else said["status"])


if __name__ == "__main__":
    main(*sys.argv[1:])
