"""What has turned a workflow red so far, and what helps. The first one that fits counts, so put the exact ones first. Met a new one? Add a line, with the words it was known by as example."""
import re
from typing import NamedTuple


class Cause(NamedTuple):
    looks: str    # a pattern for the message
    means: str
    helps: str
    example: str  # as it was written once; a test looks whether the pattern still finds it
    outside: bool = False  # somebody else's server had trouble. The same work can be green a moment later, so the line of pushes counts it as no try


CAUSES = [
    Cause(r"rate limit exceeded", "GitHub answers 60 questions an hour without a key, and they are used up.", "Wait, or set GITHUB_TOKEN to a key of your own. The harness waits by itself.",
          "urllib.error.HTTPError: HTTP Error 403: rate limit exceeded"),
    Cause(r"SECRET SCAN, ", "Something would get out that is nobody's business: a key, an address, a private name, or data hidden in a picture.",
          "runtime\\python.exe workflow_harness\\leaks.py fix mends folders, addresses, pictures and files, and says what helps with the rest. A key that was public once is no longer one: make it invalid first.",
          "SECRET SCAN, key of GitHub:\n  notes/a.txt:3: ghp... (40 characters)"),
    Cause(r"No note tells about these commits|without a patch note", "Something was made, and no patch note tells about it.",
          'notes.py look shows which commit is in which note. One note for each thing: patchnotes\\notes.py new "Short title" COMMIT ..., fill it in, and commit it.', "No note tells about these commits:\n  77dab09 Heavy work waits in one line"),
    Cause(r"names a commit that isn't there|belongs into one$|names no commit under", "A patch note and the history don't say the same.",
          "Each commit that changes code stands in exactly one note, with the title it has now: patchnotes\\notes.py look. A new title or another commit goes into the note's list.", "Update 63 names a commit that isn't there: 'Sound is a library'. Was its title changed?"),
    Cause(r"The chain has a gap or a number twice", "A patch note doesn't follow the one before it. Most likely somebody else's note took its number in the meantime.",
          'Give yours the next free number, in the name of its file and in its first line, let its second line link to the note before it, and run patchnotes\\notes.py index.',
          "0063-sound-is-a-library.md: number 0062 was expected here. The chain has a gap or a number twice."),
    Cause(r"What works already loses its test", "A test that was there is gone, checks less, or can be skipped now.",
          'Put it back. If it is meant so, a commit message says why, on a line of its own: "Tests: test_name is gone, because ..."', "What works already loses its test:\n  test_wind (aurora_mcp/test_cloaks.py) is gone"),
    Cause(r"Code was changed without a test", "A commit changes code, and no test would notice if that breaks later.",
          'Add a test that fails without the change. If there is nothing to test, the commit message says why: "Tests: none, because ..."', "Code was changed without a test:\n  1a2b3c4 Faster"),
    Cause(r"is not what was kept", "An old wish has another result than the one that was kept: something that worked is different now.",
          'If nobody wanted that, mend it. If it is wanted, runtime\\python.exe aurora_mcp\\kept.py look NAME shows both side by side, and kept.py accept NAME "why" keeps the new one.',
          "FAIL: villages/cottages is not what was kept\n  (Three cottages around a well)\n  said 1: 2 doors, was 3 doors"),
    Cause(r"opens files that the lines covers|its line # covers: doesn't say so|no line # covers: names", 'A job looks at files that its line "covers" in the workflow doesn\'t name, so GitHub would skip it when only those change.',
          'Add the folder or the file to the line "# covers:" of that job in .github/workflows/checks.yml.', "FAIL: aurora_mcp/test_x.py opens files that the lines covers of its jobs don't name in .github/workflows/checks.yml: lamps/brass.txt"),
    Cause(r"skips tests although the game is here", "A test that needs the game is skipped on GitHub, and here as well, although the game is installed. So nobody runs it at all.",
          "Look at the condition in its skipUnless or before its skipTest: what does it ask for, and why isn't that found?", "FAIL: aurora_mcp/test_x.py skips tests although the game is here, so nobody runs them at all: Lamps.test_brass"),
    Cause(r"Yes\. .+, was [\d.]+ m?s \(\+\d+ %\)", "Something that people wait for takes much longer now, and did so in two runs.",
          'runtime\\python.exe workflow_harness\\harness.py speed measures it here. Is there a good reason? Say it on a line of its own in the message of a commit: "Slower: the lamps cast shadows now".', "Yes. A hall: planned, furnished and made: 1.50 s, was 1.00 s (+50 %)"),
    Cause(r"Something doesn't work any more\.", "A wish that the version before could make ends with an error now.", "Call the same tool in a module on paper: workflow_harness/speed.py has its values, and aurora_mcp/paper.py says how.",
          "Something doesn't work any more. A winding cave with a lake: ValueError: no lake"),
    Cause(r"No signatures: ", "The virus scanner got no signatures, so it looked at nothing.", "The words behind it are freshclam's own. On Ubuntu it may only use /etc/clamav and /var/lib/clamav (AppArmor). If its server "
          "refuses, run the job again later.", "No signatures: ERROR: Can't open/parse the config file"),
    Cause(r"no kept result shows its", "A library has something new, and nobody would notice when it breaks.",
          "Keep the result of a wish that needs it: the message has the command. Then read the file that it made: is all of it right?", "no kept result shows its jobs.MORE (add), so nobody would notice when it breaks."),
    Cause(r"test_the_tools_cost_little|\d+ not less than 56000", "The texts of all tools together got too long, and every talk pays for them before anything is done.",
          "Say it shorter, or put the details behind an empty line in the tool's description, where guide(tool) finds them.", "AssertionError: 56025 not less than 56000 : [('edit_blueprint', 1359)"),
    Cause(r"Error: never: ", "A page in the browser without a window never showed what the test waits for.",
          "Run that test alone a few times. Red now and then: a wait of a fixed time, or an event that a browser doesn't always send. Mend the page first, a finger or a slow computer meets the same.",
          'AssertionError: 1 != 0 : Error: never: [...document.querySelectorAll(".tag.own")].some((one) => one.n === 7)'),
    Cause(r"nothing came for \d+ s|The page crashed|The browser ended by itself|The browser didn't start", "A browser without a window never answered, or crashed, and the second one that was tried as well.",
          "The words before it say what was waited for, and in the brackets stand the browser and what it said last. Was it the same place twice? Then that is what this browser can't do any more: try it in the same version. If it was all of it together, the computer had too much else to do: give the file more parts, harness.PARTS.",
          "Input.dispatchTouchEvent {\"type\":\"touchStart\"}: nothing came for 45 s (Edg/159.0.4402.78: DevTools listening on ws://127.0.0.1:5/)"),
    Cause(r"each change was saved once", "A file was read or changed in the very moment in which another program put a new one in its place, or had it open.",
          "On Windows that is refused for a moment. Read and swap such a file with stage.patient, or write it with stage.keep.", "AssertionError: '19' != '20'\n- 19\n+ 20\n : each change was saved once"),
    Cause(r"is run by nobody", "A test file lies where nobody looks for one.", "Put it beside the other tests: aurora_mcp, a library's own folder, local_agent, tools, toolset, window or workflow_harness.",
          "tools/lamps/test_oil.py is run by nobody: all_tests.py finds what lies in FOLDER/test_x.py, and below such a folder"),
    Cause(r"That file belongs to the engine, which works without any library", "The engine leans on a library: without that one nothing would work any more.",
          "Let the library hang itself up in one of the hooks of docs/ENGINE.md, or hand over what the engine needs as an argument. Is the file only about one theme? Then move it into aurora_mcp/libraries/NAME/.",
          "FAIL: aurora_mcp/jobs.py\n  the library lamps: jobs.py imports oils from it. That file belongs to the engine, which works without any library: hang it up"),
    Cause(r"it takes names that are there already", "Two files, tools or guides have the same name, and only one of them would count.", "Give the new one another name.",
          "FAIL: aurora_mcp/libraries/lamps/library.py\n  the library lamps: it takes names that are there already: tool make_lamp of the library oils."),
    Cause(r"(?m)^\s*(?:the engine|the library \w+): ", "A library isn't whole, or a file of the engine has a fault. The sentence says what it is.",
          "runtime\\python.exe aurora_mcp\\shelf.py check NAME says the same before you send it.", "FAIL: aurora_mcp/libraries/lamps/library.py\n  the library lamps: it has no tests: test_lamps.py is missing"),
    Cause(r"tells about \d+ libraries at once", "One patch note tells about several libraries.", "Start a note for each: patchnotes\\notes.py new \"Short title\" COMMIT ...", "Update 61 tells about 2 libraries at once: rules, sounds."),
    Cause(r"/home/\S+ is outside of what the agent may|[\\/]home[\\/]\S*dosdevices", "A test, or the code, takes a file name of Linux for one of Windows.",
          "On Linux the server runs through Wine, but Node.js and Blender are those of Linux and get names from outside.name_of. A test that stands in for such a program sets tilesets.node_there.",
          "allowed.NotAllowed: /home/runner/work/x/aurora_mcp/agent_data/temp/tileset_/0.glb is outside of what the agent may open."),
    Cause(r"Could not locate NWN|NWN_ROOT|There is no \w+\.2da in the module's haks or the game|is neither in the module's haks nor in the game|The game has no picture|own files weren't found",
          "A test, or the code before it, needs the installed game. GitHub has none.",
          "Give the test a made-up table, picture or blueprint (mock.patch.object). If the code only looks up words there, let it go on without them.", "ValueError: There is no classes.2da in the module's haks or the game."),
    Cause(r'does not match "The module has no \w+ blueprint|There are: none yet', "A test counts on a blueprint of the installed game. GitHub has none.",
          "Give the test a made-up row (mock.patch.object of blueprints).", """AssertionError: "Your own copy of it" does not match "The module has no item blueprint 'nw_wswls001'. Nothing was changed. There are: none yet\""""),
    Cause(r"win32ui|DLL load failed", "Wine lacks a part of Windows.", "Do without it, or look for it only when it is needed.", "ImportError: DLL load failed while importing win32ui: Module not found."),
    Cause(r"symbolic link|WinError 1314", "A test makes a link between folders. Wine and plain Windows users can't.", "Skip that test where links aren't possible.", "OSError: [WinError 1314] A required privilege is not held by the client"),
    Cause(r"WinError 32|being used by another process", "Two tests share a file, or one was not closed.", "Give each test a folder of its own, and close what it opens.",
          "PermissionError: [WinError 32] The process cannot access the file because it is being used by another process"),
    Cause(r"doesn't ask before whether it is there", "A test starts a program that isn't on every computer. Under Wine there is no git, and the job for Linux turns red.",
          'Before that test: @unittest.skipUnless(shutil.which("git"), "needs git").', "tools/test_oil.py starts git in Lamps.test_oil, and doesn't ask before whether it is there"),
    Cause(r"No such file or directory: '?git|not a git repository", "Git is missing there, as under Wine.", "Let the code do without it.", "FileNotFoundError: [Errno 2] No such file or directory: 'git'"),
    Cause(r"FileNotFoundError: \[WinError 2\]", "A program that the test starts isn't there. Under Wine there is no git.", 'Before that test: @unittest.skipUnless(shutil.which("git"), "needs git"), or let the code do without it.',
          "FileNotFoundError: [WinError 2] File not found."),
    Cause(r"ValueError: '.+' is not in the subpath of '.+as_github_", "A program of the copy that is checked took a module of the original project: the bundled Python knows that folder by itself, and looked there first.",
          "sys.path.insert(0, ...) with the program's own folder, instead of append.", "ValueError: 'C:\\work\\aurora\\aurora_mcp\\study\\mill.md' is not in the subpath of 'C:\\temp\\as_github_ab12\\copy'"),
    Cause(r"doesn't say so to sys\.path before", "A program needs a file that lies beside it, and the bundled Python doesn't look there by itself: test.cmd would stop at once.",
          "Before that import: sys.path.insert(0, str(Path(__file__).resolve().parent)).", "tools/oil.py imports lamps, which lies beside it, and doesn't say so to sys.path before"),
    Cause(r"ModuleNotFoundError|No module named", "A file is missing: not committed, or a package that isn't in vendor. Or it is there, and the program doesn't look in that folder.",
          "git status shows what isn't committed. A new package goes into vendor/requirements.lock and vendor/wheels. Is the file there, beside the program? Then it has to say so to sys.path.",
          "ModuleNotFoundError: No module named 'growths'"),
    Cause(r"isn't in requirements\.lock", "A bundled package has another checksum than the locked one.", "Fetch it again, or write its checksum into vendor/requirements.lock.", "x-1.0.whl isn't in requirements.lock"),
    Cause(r"npm ERR!|npm error", "npm could not install the locked packages.", "Run npm ci in nwntilemaker, and commit package-lock.json together with package.json.", "npm error code EUSAGE"),
    Cause(r"is not executable|Permission denied", "A script lost its permission to run.", "git update-index --chmod=+x FILE, and commit.", "/usr/bin/bash: linux/aurora.sh: Permission denied"),
    Cause(r"SC\d{4}", "shellcheck found a trap in a shell script.", "Its number has a page: https://www.shellcheck.net/wiki/SC2086", "SC2086 (info): Double quote to prevent globbing and word splitting."),
    Cause(r'after "Run actions/checkout[^"]*" had taken', "GitHub took nearly all of the time only to hand out the project to that computer.", "Nothing of yours is wrong. Run it anew. "
          "Does that workflow lack GIT_HTTP_LOW_SPEED_LIMIT and GIT_HTTP_LOW_SPEED_TIME? With them git gives up on a slow transfer, and the checkout begins anew.",
          'Stopped in its step "Tests", after "Run actions/checkout@v7" had taken 19 of 20 minutes.\nThe job has exceeded the maximum execution time of 20m0s', True),
    Cause(r'Stopped in its step "(?:Install|Set up|Get) ', "The job waited for a server that it loads something from, and that never answered.", "Nothing of yours is wrong. Push the same once more. "
          "Does that step happen without a limit of its own and a second try? Give it both, as the step Install Wine has them.", 'Stopped in its step "Install Wine".\nThe job has exceeded the maximum execution time of 25m0s', True),
    Cause(r"\d not less than \d+|\[0-\d\] s\b|gives something only \d+ s", "A test looks at the clock, and GitHub's computer was busy with the other tests.",
          "Let it wait for something that would take ten minutes, and give it 30 s at least. Or check that it didn't wait by what it answers.", "AssertionError: 6.21 not less than 5"),
    Cause(r"subprocess\.TimeoutExpired: ", "A program that a test had started wasn't done in time, and the computer may have been busy with something else.",
          "Give it two minutes: that costs nothing, for the test goes on as soon as the program ends. If it never ends, that is the fault.",
          "subprocess.TimeoutExpired: Command '['bash.exe', 'outside.sh']' timed out after 20 seconds"),
    Cause(r"exceeded the maximum execution time|timed out after", "A job took longer than it may.", "Look for a test that waits for something that never comes, before you raise timeout-minutes.",
          "The job running on runner GitHub Actions 5 has exceeded the maximum execution time of 15 minutes."),
    Cause(r"operation was canceled|higher priority waiting request", "A newer push to the same branch took its place.", "Nothing is wrong. Look at the newer run.", "The operation was canceled."),
    Cause(r"lost communication with the server|Unable to resolve host|Failed to fetch (?:https?:|the packages)|502 Bad Gateway|503 Service", "GitHub, or a site it loads from, had trouble.", "Run the job again: on the page of the run, Re-run failed jobs.",
          "E: Failed to fetch http://azure.archive.ubuntu.com/ubuntu/pool/main/w/wine 503 Service Unavailable", True),
]


def cause_of(text):
    return next((cause for cause in CAUSES if re.search(cause.looks, text)), None)


def outside(text):
    """Whether nothing of the project was at fault"""
    return bool((cause := cause_of(text)) and cause.outside)


def explained(text):
    """What a message means and what helps, or how it becomes known"""
    if cause := cause_of(text):
        return f"{cause.means} {cause.helps}"
    return "Not known yet. Once you have found out why: a line in workflow_harness/causes.py."
