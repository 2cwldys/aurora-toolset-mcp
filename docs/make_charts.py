#!/usr/bin/env python3
"""make_charts.py -- the flow charts of the README and the docs, as pictures.

    runtime\\python.exe docs\\make_charts.py            draw all charts into docs\\images
    runtime\\python.exe docs\\make_charts.py --check    are they there, and as they are described here?

GitHub draws Mermaid charts itself, very small, and lays its own buttons over their right half. These are pictures instead, each in two forms: a wide one, and
an upright one for phones. A light runs through each in the order in which things happen, unless the reader's system asks for less movement.

A chart is boxes with their middle, and ways between their sides: "agent.r" is the middle of the right side, "mcp.r-14" is 14 higher (on top and bottom: further left).
In a page: <picture><source media="(max-width: 600px)" srcset="images/flow_work_tall.svg"><img src="images/flow_work.svg" alt="..." width="100%"></picture>
The one with the shelf, "One engine, many libraries", is drawn by shelf(): a new library that comes along gets a book in BOOKS.
The one with bars, how large the game's own places are, is drawn by sizes(), from the numbers of the library scaling.
Python 3 standard library only.
"""
import argparse
import json
import math
import re
import sys
from html import escape
from pathlib import Path

IMAGES = Path(__file__).resolve().parent / "images"
GOLD, PALE, NIGHT = "#f8e3ac", "#dfe6f7", "#0b0f24"
HEAD = "Palatino Linotype,Palatino,Book Antiqua,Georgia,serif"
PLAIN = "Segoe UI,system-ui,-apple-system,Helvetica,Arial,sans-serif"
CODE = "Consolas,Menlo,Liberation Mono,monospace"
SIGNS = "Segoe UI Emoji,Apple Color Emoji,Noto Color Emoji,sans-serif"
OUTWARD = {"l": (-1, 0), "r": (1, 0), "t": (0, -1), "b": (0, 1)}

# What the boxes say: (sign, title, line below it). A title with a dot in it is a file name
WORK = {"you": ("🧑", "You", ""), "agent": ("🤖", "Claude", "or the local agent"), "mcp": ("🔧", "This MCP", "its tools"), "toolset": ("🏰", "Aurora toolset", "the real one"),
        "module": ("📦", "NAME_agent.mod", "a copy of yours"), "page": ("👀", "Preview", "in your browser")}
COPY = {"mine": ("📦", "Your module", "is never opened"), "copy": ("📦", "NAME_agent.mod", "the copy"), "agent": ("🤖", "The agent", ""), "play": ("🎮", "You play it", "All fine?"),
        "kept": ("💾", "Backup", "of your module"), "done": ("✅", "Replaced", "by the copy")}
PACK = {"mine": ("📦", "Your module", ""), "look": ("🔍", "Looked at", "What does it need?"), "pack": ("🎁", "Sorted in", "with READ ME.txt"), "out": ("🏰", "Stays out", "players have it"),
        "say": ("🔔", "You are told", "before it is packed"), "zip": ("🎒", "Millbrook 1.0.zip", "")}
FAULT = {"fault": ("💥", "A fault", ""), "kind": ("🔍", "Which kind?", ""), "close": ("❎", "Closed", "the work goes on"), "anew": ("🔄", "Started again", "from the last save"),
         "again": ("🔁", "Once more", "the step is repeated"), "ask": ("🌐", "Looked up", "if you allow it"), "book": ("📖", "Remembered", "for the next time")}
STOP = {"see": ("👀", "You see it", "not what you meant"), "key": ("🛑", "Ctrl+Alt+End", "from any program"), "still": ("✋", "Hands off", "all stays open"), "say": ("💬", "You write", "as long as you like"),
        "on": ("▶️", "It goes on", "from there"), "other": ("✏️", "It changes it", "as you said"), "back": ("⏪", "It goes back", "to an earlier time")}
PULL = {"idea": ("💡", "Your idea", ""), "lib": ("📚", "A library", "one theme, one world"), "eng": ("⚙️", "The engine", "helps every library"), "check": ("🔎", "check", "on your computer"),
        "pull": ("📬", "Pull request", "small, with a note"), "hub": ("🤖", "GitHub", "looks once more"), "in": ("🏰", "It is in", "for everybody")}
CLAUDE = {"say": ("💬", "You say it", "what, and for whom"), "plan": ("📋", "A plan", "you read it first"), "make": ("🔨", "Claude builds", "code, test, note"), "look": ("👀", "You look", "in the game, too"),
          "send": ("📬", "Pull request", "with a picture")}
LOCAL = {"try": ("🌙", "It tries", "the same wish, again"), "talk": ("📜", "Its talk", "step by step"), "why": ("🔎", "Why?", "the first wrong call"), "mend": ("✏️", "A better sentence", "in the tool's answer"),
         "all": ("🏰", "Better for all", "small models and large")}
AMBUSH = {"walk": ("🚶", "Somebody comes", "where all have to pass"), "first": ("🏹", "The first attack", "out of the dark"), "dead": ("💀", "All of them dead?", "or 20 seconds later"), "next": ("🧌", "The next ones", "a wave, or their chief"),
          "over": ("🌙", "It is over", "for good, or not")}
SHOP = {"say": ("💬", "Your words", "who sells what"), "look": ("🔎", "The goods", "game, haks, your own"), "level": ("⚖️", "The level", "nothing too dear"), "store": ("🏪", "The store", "beside its keeper"), "click": ("🪙", "A player", "clicks, or asks")}
GAMES = {"wish": ("💬", "Your wish", "in your words"), "look": ("📚", "The game's own", "about 4,000 scripts"), "fit": ("🎯", "One that fits", "tried for years"), "hang": ("🔔", "Hung up", "with what it needs"),
         "own": ("📝", "A new one", "only for what is missing")}
QUEST = {"ask": ("💬", "Marta asks", "with your words or ours"), "yes": ("📜", "In the journal", "after a yes"), "find": ("💍", "The ring is found", "the journal tells it"), "back": ("🎁", "Marta thanks", "and pays once")}
WRIT = {"take": ("📯", "They take it", "what it is, what it pays"), "work": ("⚔️", "They do it", "4 / 10 goblins"), "paid": ("💰", "They are paid", "by level and rank"), "rank": ("🎖️", "They rise", "more to do, better pay")}
RARE = {"open": ("🧰", "A chest", "somebody opens it"), "luck": ("🎲", "Is there one?", "in 25 of 100 cases"), "tier": ("💎", "How rare?", "the rarer, the less often"), "find": ("🗡️", "One of these", "nobody finds it twice")}
DYING = {"dies": ("🕯️", "A player dies", "the body lies there"), "wait": ("⏳", "They wait", "as long as you said"), "wake": ("🌅", "They wake up", "where you said, and pay"),
         "carry": ("🎒", "A friend", "carries the body"), "raise": ("⛪", "The priest", "raises them for gold")}
PIT = {"sign": ("✋", "Two sign up", "on Red and on Blue"), "bet": ("🪙", "Others bet", "on one of them"), "begin": ("⏳", "It begins", "now they all pay"), "fight": ("⚔️", "The fight", "until one side stands"), "pay": ("🏆", "The winners", "share all of it")}
WAR = {"join": ("📯", "The herald", "which side is yours"), "stand": ("🚩", "At the flag", "for a minute"), "taken": ("🎨", "It is yours", "red or blue"), "safe": ("🛡️", "It is safe", "for five minutes"), "all": ("👑", "All of them", "the war is won")}
HUNGER = {"full": ("😊", "Full", "nothing is wrong"), "half": ("🥪", "Below half", "1 less of all"), "low": ("🥵", "A quarter", "2 less of all"), "eats": ("🍞", "They eat", "or drink at a well")}
BANK = {"asks": ("🏦", "The banker", "\"my account\""), "leaves": ("💰", "Left there", "gold and things"), "kept": ("📒", "The book", "kept over restarts"), "back": ("🪙", "Weeks later", "with interest")}
STONES = {"finds": ("🧭", "Found", "after a long way"), "touches": ("🗿", "Touched", "once, for good"), "lists": ("📜", "In the list", "at each other stone"), "goes": ("✨", "There", "in a moment")}
SAIL = {"pays": ("⚓", "At the quay", "a talk and 50 gold"), "sails": ("⛵", "On deck", "cast off!"), "meets": ("☠️", "A sail", "ropes and blades"), "lands": ("🏝️", "Ashore", "land ahead!")}
PARTS = {"read": ("📜", "Its scripts are read", "what each part is for"), "say": ("💬", "You say it", "a home, 500 gold"), "set": ("🏘️", "It is set up", "a number, a key, a sign"), "look": ("🔎", "Looked over", "what can't work")}
GIGA = {"open": ("📂", "Your copy", "of the module"), "area": ("🗺️", "A new area", "with a tag of its own"), "ready": ("⚙️", "Made ready", "the scripts it needs"), "parts": ("🏘️", "Ready parts", "homes, shops, crafts")}
TOWN = {"shops": ("🏪", "Shops and homes", "pay taxes"), "bank": ("💰", "The treasury", "less what decays"), "goods": ("🌾", "Goods are used up", "bought if they lack"), "well": ("✅", "Nothing missing", "the decay is gone"), "decay": ("🍂", "Something missing", "it decays more")}
TOWN_VOTE = {"call": ("📣", "A challenge", "after a year"), "vote": ("🗳️", "Thirty days", "one vote for each"), "count": ("⚖️", "The next who asks", "ends the vote"), "lead": ("🏛️", "In office", "for a year")}
BUILD = {"plot": ("🪧", "A plot", "bought from the town"), "ask": ("🏗️", "The site", "says what is missing"), "bring": ("🧰", "All crafts", "bring their part"), "work": ("🔨", "The builder", "works on the stage"),
         "house": ("🏠", "The house", "upkeep each week")}
CRAFTS = {"rock": ("⛏️", "The rock", "a piece of ore"), "forge": ("🔥", "The forge", "ingots"), "part": ("🔩", "Parts", "of several crafts"), "sword": ("🗡️", "A sword", "with one throw"), "better": ("💎", "Improved", "for gold and skill")}
CLAIM = {"claim": ("🚩", "Claimed", "nobody holds it now"), "guard": ("🛡️", "Guards", "hired for the night"), "chest": ("📦", "The chest", "is filled each minute"), "smith": ("⚒️", "The smiths", "make weapons of it"), "rival": ("⚔️", "The others", "come to take it")}
GIGA_HOUR = {"gods": ("🙏", "The gods", "gain power"), "body": ("🍞", "The players", "hungry, thirsty, tired"), "clean": ("🧹", "Empty areas", "are cleaned"), "save": ("💾", "The time", "is saved")}
GIGA_DEATH = {"dies": ("⚔️", "A player dies", "in a fight"), "god": ("🙏", "Their god", "hears them"), "up": ("🌅", "Up again", "where they fell"), "dead": ("👻", "Area of the dead", "25 xp for each level"),
              "gate": ("🌀", "The soul gate", "50 xp and more for each"), "stone": ("🪦", "The tombstone", "that they used last")}
OWN = {"say": ("💬", "Your world", "in your words"), "again": ("📜", "Your recipes", "one file for each"), "lib": ("📚", "Your library", "what you know"), "new": ("🎁", "Updates", "from here"),
       "eng": ("⚙️", "The engine", "with all its libraries"), "mod": ("🏰", "Your module", "it is yours")}
SHARE = {"same": ("📦", "One module", "both begin with it"), "anna": ("👩", "Anna", "builds the harbor"), "ben": ("🧔", "Ben", "builds the inn"), "pack": ("🎁", "Two packs", "each takes the other's"),
         "join": ("🧩", "Put together", "piece by piece"), "ask": ("⚖️", "A question", "both sides, you decide"), "both": ("🏰", "The same again", "with all of it")}

SENTENCE = {"you": ("\U0001f9d1", "You", "one sentence"), "agent": ("\U0001f916", "The agent", "calls tools"), "stage": ("\U0001f3ad", "On stage", "a copy in memory"),
            "page": ("\U0001f440", "Preview", "you look"), "make": ("\U0001f528", "make_it", "after your yes"), "saved": ("\U0001f4e6", "NAME_agent.mod", "saved"), "check": ("\U0001f50e", "Checks", "read the file")}
DRIVE = {"agent": ("\U0001f916", "The agent", "asks for a step"), "guard": ("\U0001f6e1\ufe0f", "driver.py", "guards and notes it"), "hand": ("\u2709\ufe0f", "background.py", "window messages"),
         "toolset": ("\U0001f3f0", "Aurora toolset", "behind your windows"), "stop": ("\U0001f6d1", "Ctrl+Alt+End", "you, any time"), "eyes": ("\U0001f5bc\ufe0f", "Pictures", "only the toolset")}
FILES = {"plan": ("\U0001f4cb", "A planned area", "as fields in memory"), "over": ("\U0001f91d", "handover.py", "gives it over"), "toolset": ("\U0001f3f0", "Aurora toolset", "imports and saves"),
         "mod": ("\U0001f4e6", "NAME_agent.mod", "areas, blueprints"), "read": ("\U0001f50e", "module_check.py", "only reads"), "hak": ("\U0001f392", "Our own hak", "tables, models, texts")}

EDITORS = {"you": ("\U0001f4ac", "Your words", "and your yes"), "engine": ("\u2699\ufe0f", "The engine", "plans on files"), "aurora": ("\U0001f3f0", "Aurora toolset", "in its windows"),
           "files": ("\U0001f4c4", "Editor for files", "no window"), "mod": ("\U0001f4e6", "NAME_agent.mod", "the same file"), "check": ("\U0001f50e", "Our check", "reads it back"),
           "moon": ("\U0001f319", "Moonglow", "if you have it")}
PAGE = {"tool": ("\U0001f527", "A tool", "has a scene"), "browser": ("\U0001f40d", "browser.py", "writes it down"), "server": ("\U0001f6aa", "server.mjs", "this computer only"),
        "page": ("\U0001f440", "Your page", "shows it"), "files": ("\U0001f5c2\ufe0f", "Scene files", "and models")}
ASSETS = {"words": ("\U0001f4ac", "Your words", "become a scene"), "find": ("\U0001f50e", "found_file", "as the game does"), "game": ("\U0001f3f0", "Your game", "and haks"), "glb": ("\U0001f9f1", "A .glb", "made once"),
          "kept": ("\U0001f5c2\ufe0f", "On your disk", "for next time"), "server": ("\U0001f6aa", "Small server", "this computer"), "draw": ("\U0001f440", "three.js", "draws it")}
TURN = {"ask": ("\U0001f9f1", "Heavy work", "Blender, tests"), "ticket": ("\U0001f3ab", "A ticket", "first come"), "place": ("\U0001fa91", "A place", "limits.ini"), "run": ("\u2699\ufe0f", "It runs", "within its share"),
        "done": ("\u2705", "Done", "place is free"), "game": ("\U0001f3ae", "A game runs", "")}
SMALL = {"wish": ("\U0001f4ac", "Your words", ""), "box": ("\U0001f9f0", "toolbox.py", "picks few tools"), "model": ("\U0001f319", "The model", "on your PC"), "calls": ("\U0001fa79", "calls.py", "mends slips"),
         "server": ("\U0001f3f0", "The server", "does it"), "check": ("\U0001f50e", "agent.py", "asks you, checks")}

MENDING = {"say": ("\U0001f4ac", "/mend", "a call went wrong"), "copy": ("\U0001f4c1", "A copy", "it is played again"), "find": ("\U0001f50e", "The program", "finds the place"),
           "write": ("\U0001f319", "Your model", "writes it anew"), "yes": ("\u2705", "Your yes", "makes a commit")}

TABLES = {"game": ("\U0001f4e6", "The game", "its table"), "haks": ("\U0001f5c2\ufe0f", "Haks", "higher wins"), "read": ("\U0001f50e", "read_2da", "what counts"),
          "yours": ("\u270f\ufe0f", "change_2da", "your hak"), "add": ("\u2795", "add_haks", "on top"), "module": ("\U0001f3f0", "Your module", "reads it")}

SCRIPTS = {"want": ("\U0001f4ac", "Your wish", "in words"), "write": ("\U0001f4dd", "make_script", "the whole text"), "compile": ("\u2699\ufe0f", "Compiler", "of the game"),
           "fix": ("\U0001fa79", "change_script", "only a line"), "event": ("\U0001f514", "An event", "or never runs"), "check": ("\U0001f50e", "verify_script", "reads it back")}

HAKWINS = {"top": ("\U0001f4e6", "Top hak", "of the list"), "low": ("\U0001f4e6", "Lower haks", "in their order"), "module": ("\U0001f4dc", "The module", "itself"), "game": ("\U0001f3f0", "The game", "its own files")}
MERGE = {"one": ("\U0001f4e6", "my_lamps", "placeables.2da"), "two": ("\U0001f4e6", "your_lamps", "placeables.2da"), "merge": ("\U0001f9f5", "merge_2da", "rows of both"), "both": ("\U0001f451", "both_lamps", "goes on top")}
FRIENDS = {"say": ("\U0001f4ac", "Your sentence", "friends shall play"), "folder": ("\U0001f4e6", "The folder", "packed, read back"), "web": ("\U0001f310", "Your web space", "hands out the files"), "game": ("\U0001f9dd", "Their game", "gets what it lacks"),
           "server": ("\U0001f3f0", "Your server", "runs the module")}
RELEASE = {"save": ("\U0001f4be", "save_module", "your work"), "check": ("\U0001fa7a", "check_haks", "nothing missing"), "make": ("\U0001f381", "make_release", "folder and .zip"), "try": ("\U0001f9ea", "Somebody tries", "a clean game")}

NWFOLDER = {"say": ("\U0001f4ac", "Run my module", "your words"), "tool": ("\U0001f427", "nwnx_server", "reads the module"), "folder": ("\U0001f4c2", "A server folder", "module and settings"), "start": ("\u25b6\ufe0f", "Start on Linux", "after your yes")}
NASHER = {"module": ("\U0001f3f0", "Your module", "one large file"), "folder": ("\U0001f4c1", "A folder", "of text files"), "git": ("\U0001f465", "git", "who changed what"), "pack": ("\U0001f451", "nasher", "packs it"),
          "file": ("\U0001f3f0", "The new file", "a module or a hak")}
TARGETS = {"folder": ("\U0001f4c1", "One folder", "src and nasher.cfg"), "one": ("\U0001f3af", "Target default", "all of it"), "two": ("\U0001f3af", "Target rules", "only src/rules"), "mod": ("\U0001f3f0", "inn.mod", "the module"),
           "hak": ("\U0001f4e6", "rules.hak", "for several modules")}
PROJECTS = {"they": ("\U0001f465", "Their makers", "add something"), "offer": ("\U0001f916", "A helper on GitHub", "offers the update"), "check": ("\U0001f9ea", "All checks", "run on it"), "agent": ("\U0001f9e9", "Your agent", "knows it")}
LEADS = {"players": ("\U0001f465", "Your players", "speak, walk, fight"), "module": ("\U0001f4dc", "The module", "writes down, carries out"), "agent": ("\U0001f9d9", "Your agent", "decides")}
SERVER = {"line": ("\u25b6\ufe0f", "The start line", "wins over all"), "file": ("\u2699\ufe0f", "settings.tml", "what you wrote"), "game": ("\U0001f3f0", "The game", "what it comes with")}
NWGUARD = {"one": ("\U0001f44b", "The usual part", "says Welcome"), "ask": ("\u2753", "Is NWNX there?", "and the plugin"), "call": ("\U0001f427", "The NWNX call", "a new name"), "on": ("\u2705", "Goes on", "without it")}

SLIP = {"wrong": ("\U0001f6ab", "A call is refused", "Gren: no area"), "right": ("\u2705", "A call works", "Green"), "note": ("\U0001f4d3", "It writes it down", "no names kept"), "told": ("\U0001f4a1", "Next time", "what helped")}
ASK = {"ask": ("\U0001f64b", "You ask", "a tavren in the woods"), "mean": ("\U0001f50e", "It understands", "tavern, inn, forest"), "all": ("\U0001f4da", "All that is known", "6,000 passages"), "told": ("\U0001f4cc", "The best four", "and what opens them"),
       "web": ("\U0001f310", "The web", "only after your yes")}
BROKEN = {"look": ("\U0001f50d", "It looks", "and changes nothing"), "say": ("\U0001f4ac", "You are told", "what it costs"), "yes": ("\u2705", "Your yes", "all, or some of it"), "mend": ("\U0001f527", "Mended", "in a second file"),
          "again": ("\U0001f440", "Looked at again", "worse? Thrown away"), "copy": ("\U0001f4e6", "Your copy", "with a backup")}
HELPER = {"you": ("\U0001f9d9", "Claude", "plans the whole"), "task": ("\U0001f91d", "helper", "one small job"), "local": ("\U0001f4bb", "Local model", "on your computer"), "look": ("\U0001f440", "You look", "a draft only")}
TANK = {"ask": ("\U0001f4ac", "think_tank", "about what"), "roles": ("\U0001f3ad", "Four short rounds", "four roles"), "best": ("\U0001f3c6", "The best three", "with a reason"), "you": ("\u2702\ufe0f", "You pick", "or join them")}
STORY = {"wish": ("\U0001f4ac", "A wish", "in your words"), "file": ("\U0001f4d6", "A story file", "one per module"), "next": ("\U0001f319", "Next talk", "goes on there")}

TESTS = {"commit": ("\U0001f4be", "A commit", "one thing"), "here": ("\U0001f50e", "harness.py", "all checks here"), "try": ("\U0001f9ea", "try/next", "a branch to try"),
         "hub": ("\U0001f916", "GitHub", "without the game"), "main": ("\U0001f3f0", "main", "for everybody"), "red": ("\U0001f6d1", "Red", "mend it")}
NEWS = {"change": ("\U0001f528", "A change", "code and test"), "note": ("\U0001f4dd", "Patch note", "numbered"), "pit": ("\U0001f480", "Pitfall", "if it was a mend"),
        "study": ("\U0001f4d6", "Its page", "aurora_mcp/study"), "make": ("\u2699\ufe0f", "make_wiki.py", "builds it"), "wiki": ("\U0001f37a", "The wiki", "what you read")}

# name: (size, {box: (middle x, middle y, width, height)}, [(from, to, words of the way, where they stand)]). The ways are in the order of the light.
# Where words stand: "over" or "under" a way to the side, "right" or "left" of a way down, or (x, y, "start", "middle" or "end")
CHARTS = {
    "work": (WORK, "You tell Claude or the local agent in plain words what you want. The agent uses the tools of this MCP. The MCP draws a preview first, and you look and say yes. Then it works in the real "
             "Aurora toolset with its own clicks and keys, and reads the toolset's text and pictures. The toolset saves NAME_agent.mod, a copy of your module, which the MCP reads to check the result", {
                 "": ((830, 300), {"you": (72, 74, 96, 92), "agent": (268, 74, 136, 92), "mcp": (458, 74, 116, 92), "toolset": (738, 74, 140, 92), "page": (268, 228, 136, 92), "module": (594, 228, 144, 92)}, [
                     ("you.r", "agent.l", "plain words", "over"), ("agent.r", "mcp.l", "tools", "over"), ("mcp.b-26", "page.r", "draws it first", (398, 156, "end")),
                     ("page.l", "you.b", "you look,|and say yes", (84, 152, "start")), ("mcp.r-14", "toolset.l-14", "its own clicks and keys", "over"),
                     ("toolset.l+14", "mcp.r+14", "text and pictures", "under"), ("toolset.b", "module.r", "saves", (742, 186, "start")), ("module.l", "mcp.b+26", "is read,|to check it", (498, 152, "start"))]),
                 "tall": ((360, 640), {"you": (198, 52, 116, 72), "agent": (198, 170, 144, 84), "mcp": (198, 300, 124, 84), "page": (80, 444, 130, 84), "toolset": (252, 444, 138, 84), "module": (252, 574, 144, 84)}, [
                     ("you.b", "agent.t", "plain words", "right"), ("agent.b", "mcp.t", "tools", "right"), ("mcp.b-44", "page.t+24", "draws it|first", (102, 368, "end")),
                     ("page.t-44", "you.l", "you look,|and|say yes", (62, 200, "start")), ("mcp.b+4", "toolset.t-28", "clicks,|keys", (190, 372, "end")), ("toolset.t+24", "mcp.b+44", "text and|pictures", (270, 372, "start")),
                     ("toolset.b", "module.t", "saves", "right"), ("module.r", "mcp.r", "is read,|to check it", (276, 262, "start"))])}),
    "copy": (COPY, "Your module is copied to NAME_agent.mod, and the agent builds in that copy. You play it. If something isn't right yet, the agent goes on. If all is fine, your module is backed up and then "
             "replaced by the copy", {
                 "": ((830, 278), {"mine": (70, 72, 112, 88), "copy": (256, 72, 126, 88), "play": (426, 72, 110, 88), "kept": (590, 72, 116, 88), "done": (756, 72, 110, 88), "agent": (339, 212, 116, 84)}, [
                     ("mine.r", "copy.l", "is copied", "over"), ("agent.l", "copy.b", "builds in it", (244, 166, "end")), ("copy.r", "play.l", "", "over"), ("play.b", "agent.r", "not yet", (434, 166, "start")),
                     ("play.r", "kept.l", "yes", "over"), ("kept.r", "done.l", "", "over")]),
                 "tall": ((360, 620), {"mine": (116, 56, 140, 80), "copy": (116, 184, 150, 80), "play": (116, 326, 140, 80), "kept": (116, 450, 140, 80), "done": (116, 562, 140, 80), "agent": (286, 255, 116, 76)}, [
                     ("mine.b", "copy.t", "is copied", "right"), ("agent.t", "copy.r", "builds in it", (218, 166, "start")), ("copy.b", "play.t", "", "right"), ("play.r", "agent.b", "not yet", (250, 356, "start")),
                     ("play.b", "kept.t", "yes", "right"), ("kept.b", "done.t", "", "right")])}),
    "pack": (PACK, "The MCP looks at what your module needs. Its haks, .tlk, music, movies and portraits are sorted into folders, with a READ ME.txt, and packed into Millbrook 1.0.zip. What every player has "
             "with the game stays out. You are told what can't be found anywhere", {
                 "": ((830, 306), {"mine": (74, 152, 116, 80), "look": (234, 152, 136, 88), "pack": (516, 56, 140, 80), "out": (516, 152, 140, 80), "say": (516, 248, 148, 80), "zip": (738, 56, 152, 76)}, [
                     ("mine.r", "look.l", "", "over"), ("look.b", "say.l", "found nowhere", (300, 270, "start")), ("look.r", "out.l", "in the game anyway", "over"),
                     ("look.t", "pack.l", "haks, .tlk, music, movies, portraits", (426, 24, "end")), ("pack.r", "zip.l", "", "over")]),
                 "tall": ((360, 520), {"mine": (180, 50, 130, 72), "look": (180, 158, 146, 84), "pack": (64, 334, 110, 84), "out": (180, 334, 110, 84), "say": (296, 334, 114, 84), "zip": (92, 462, 152, 76)}, [
                     ("mine.b", "look.t", "", "right"), ("look.r", "say.t", "found|nowhere", (306, 180, "start")), ("look.b", "out.t", "in the|game", "right"),
                     ("look.l", "pack.t", "haks,|music,|movies", (54, 164, "end")), ("pack.b", "zip.t-28", "", "right")])}),
    "stop": (STOP, "You see something that you did not mean and press Ctrl+Alt+End, from any program. The agent takes its hands off at once, and everything stays open. You write what you want, as long as you like. "
             "Then it goes on from there, changes it as you said, or goes back to an earlier time", {
                 "": ((830, 306), {"see": (82, 152, 136, 88), "key": (262, 152, 144, 88), "still": (438, 152, 124, 88), "say": (608, 152, 134, 88), "on": (752, 50, 116, 76), "other": (752, 152, 122, 76), "back": (752, 254, 122, 76)}, [
                     ("see.r", "key.l", "", "over"), ("key.r", "still.l", "", "over"), ("still.r", "say.l", "", "over"), ("say.t", "on.l", "\u201cgo on\u201d", (600, 62, "end")), ("say.r", "other.l", "", "over"),
                     ("say.b", "back.l", "\u201cgo back\u201d", (600, 252, "end"))]),
                 "tall": ((360, 620), {"see": (180, 50, 146, 76), "key": (180, 162, 152, 80), "still": (180, 278, 130, 80), "say": (180, 394, 146, 80), "on": (62, 554, 108, 80), "other": (180, 554, 116, 80), "back": (298, 554, 110, 80)}, [
                     ("see.b", "key.t", "", "right"), ("key.b", "still.t", "", "right"), ("still.b", "say.t", "", "right"), ("say.l", "on.t", "\u201cgo on\u201d", (50, 470, "start")), ("say.b", "other.t", "", "right"),
                     ("say.r", "back.t", "\u201cgo back\u201d", (310, 470, "end"))])}),
    "pull": (PULL, "An idea becomes a library if it is about one theme or world, or a change to the engine if it helps every library. You check it on your computer, then send a small pull request with a note. "
             "GitHub looks at it once more, and then it is in, for everybody", {
                 "": ((830, 300), {"idea": (66, 150, 104, 80), "lib": (236, 64, 142, 84), "eng": (236, 236, 142, 84), "check": (404, 150, 130, 84), "pull": (558, 150, 130, 84), "hub": (688, 60, 116, 80), "in": (752, 238, 116, 84)}, [
                     ("idea.t", "lib.l", "", "over"), ("idea.b", "eng.l", "", "over"), ("lib.r", "check.t", "", "over"), ("eng.r", "check.b", "", "over"), ("check.r", "pull.l", "", "over"),
                     ("pull.t", "hub.l", "", "over"), ("hub.b", "in.t", "all green", "right")]),
                 "tall": ((360, 620), {"idea": (180, 46, 120, 68), "lib": (94, 164, 150, 84), "eng": (266, 164, 150, 84), "check": (180, 290, 138, 80), "pull": (180, 398, 138, 80), "hub": (92, 540, 116, 80), "in": (268, 540, 118, 80)}, [
                     ("idea.l", "lib.t", "", "right"), ("idea.r", "eng.t", "", "right"), ("lib.b", "check.l", "", "right"), ("eng.b", "check.r", "", "right"), ("check.b", "pull.t", "", "right"),
                     ("pull.l", "hub.t", "", "right"), ("hub.r", "in.l", "", "over")])}),
    "claude": (CLAUDE, "You say what you want and for whom. Claude makes a plan, and you read it first. Then Claude builds: code, test and note. You look at it, in the game, too. Is it not right yet, Claude goes on. "
               "If it is, it becomes a pull request with a picture", {
                   "": ((830, 236), {"say": (88, 128, 144, 88), "plan": (258, 128, 136, 88), "make": (430, 128, 142, 88), "look": (598, 128, 134, 88), "send": (756, 128, 122, 88)}, [
                       ("say.r", "plan.l", "", "over"), ("plan.r", "make.l", "", "over"), ("make.r", "look.l", "", "over"), ("look.r", "send.l", "", "over"), ("look.t", "make.t", "not yet", (514, 34, "middle"))]),
                   "tall": ((360, 600), {"say": (180, 54, 160, 80), "plan": (180, 172, 150, 80), "make": (180, 290, 156, 80), "look": (180, 408, 150, 80), "send": (180, 538, 150, 84)}, [
                       ("say.b", "plan.t", "", "right"), ("plan.b", "make.t", "", "right"), ("make.b", "look.t", "", "right"), ("look.b", "send.t", "", "right"), ("look.r", "make.r", "not|yet", (306, 346, "start"))])}),
    "local": (LOCAL, "A local model tries the same wish again and again. Its talk shows each step. One looks for the first wrong call and asks why. Often one better sentence in the answer of a tool mends it. "
              "Then it tries once more, and what helps is better for all models, small and large", {
                  "": ((830, 236), {"try": (88, 128, 148, 88), "talk": (250, 128, 110, 88), "why": (405, 128, 140, 88), "mend": (578, 128, 148, 88), "all": (744, 128, 148, 88)}, [
                      ("try.r", "talk.l", "", "over"), ("talk.r", "why.l", "", "over"), ("why.r", "mend.l", "", "over"), ("mend.r", "all.l", "", "over"), ("mend.t", "try.t", "once more", (333, 50, "middle"))]),
                  "tall": ((360, 600), {"try": (180, 54, 176, 80), "talk": (180, 172, 140, 80), "why": (180, 290, 160, 80), "mend": (180, 408, 172, 80), "all": (180, 538, 178, 84)}, [
                      ("try.b", "talk.t", "", "right"), ("talk.b", "why.t", "", "right"), ("why.b", "mend.t", "", "right"), ("mend.b", "all.t", "", "right"), ("mend.r", "try.r", "once|more", (318, 226, "start"))])}),
    "ambush": (AMBUSH, "Somebody comes to where all have to pass, and the first attack out of the dark. When all of them are dead, or some seconds later, the next ones come: a wave, or their chief. Then it is over, for good or "
               "until it begins anew, such as ten minutes later or in the next night", {
                   "": ((830, 236), {"walk": (90, 128, 164, 88), "first": (262, 128, 132, 88), "dead": (426, 128, 148, 88), "next": (596, 128, 144, 88), "over": (754, 128, 124, 88)}, [
                       ("walk.r", "first.l", "", "over"), ("first.r", "dead.l", "", "over"), ("dead.r", "next.l", "", "over"), ("next.r", "over.l", "", "over"), ("over.t", "walk.t", "ten minutes later, or every night", (422, 50, "middle"))]),
                   "tall": ((360, 600), {"walk": (180, 54, 184, 80), "first": (180, 172, 160, 80), "dead": (180, 290, 172, 80), "next": (180, 408, 176, 80), "over": (180, 538, 150, 84)}, [
                       ("walk.b", "first.t", "", "right"), ("first.b", "dead.t", "", "right"), ("dead.b", "next.t", "", "right"), ("next.b", "over.t", "", "right"), ("over.r", "walk.r", "some|time|later", (314, 214, "start"))])}),
    "shop": (SHOP, "You say who sells what. The goods are looked for in the game, the haks and your own module, and those that are too dear for the level of the area are left out. What remains goes into a store beside its keeper, "
             "and a player opens it with a click or a question. Say more, and the same store is changed", {
                 "": ((830, 236), {"say": (90, 128, 152, 88), "look": (262, 128, 152, 88), "level": (430, 128, 140, 88), "store": (596, 128, 144, 88), "click": (754, 128, 128, 88)}, [
                     ("say.r", "look.l", "", "over"), ("look.r", "level.l", "", "over"), ("level.r", "store.l", "", "over"), ("store.r", "click.l", "", "over"), ("store.t", "say.t", "say more, and the same store is changed", (343, 50, "middle"))]),
                 "tall": ((360, 600), {"say": (180, 54, 170, 80), "look": (180, 172, 176, 80), "level": (180, 290, 160, 80), "store": (180, 408, 164, 80), "click": (180, 538, 150, 84)}, [
                     ("say.b", "look.t", "", "right"), ("look.b", "level.t", "", "right"), ("level.b", "store.t", "", "right"), ("store.b", "click.t", "", "right"), ("store.r", "say.r", "say|more", (314, 214, "start"))])}),
    "quest": (QUEST, "Marta asks for her ring. After a yes it stands in the journal, and once the ring is found the journal tells that, too. Then Marta thanks and pays once. After a no she asks again the next time, and whoever found the "
                     "ring before she asked is thanked at once", {
                         "": ((830, 240), {"ask": (106, 132, 184, 88), "yes": (316, 132, 156, 88), "find": (520, 132, 168, 88), "back": (728, 132, 160, 88)}, [
                             ("ask.r", "yes.l", "", "over"), ("yes.r", "find.l", "", "over"), ("find.r", "back.l", "", "over"), ("ask.t-40", "ask.t+40", "no: another time", (106, 54, "middle")), ("ask.b", "back.b", "found before she asked", (417, 224, "middle"))]),
                         "tall": ((360, 540), {"ask": (150, 70, 200, 80), "yes": (150, 200, 170, 80), "find": (150, 330, 180, 80), "back": (150, 460, 170, 84)}, [
                             ("ask.b", "yes.t", "", "right"), ("yes.b", "find.t", "", "right"), ("find.b", "back.t", "", "right"), ("ask.r", "back.r", "found|before|she asked", (290, 256, "start"))])}),
    "writ": (WRIT, "Players take a writ, do what it asks for, and are paid. With each one they rise in the eyes of whoever hands them out, who has more for them then and pays better. And they can take the same one again, as often in a day "
                   "as you say", {
                       "": ((830, 220), {"take": (102, 82, 180, 88), "work": (316, 82, 156, 88), "paid": (520, 82, 160, 88), "rank": (730, 82, 176, 88)}, [
                           ("take.r", "work.l", "", "over"), ("work.r", "paid.l", "", "over"), ("paid.r", "rank.l", "", "over"), ("rank.b", "take.b", "and again, three times a day or as often as you say", (416, 196, "middle"))]),
                       "tall": ((360, 540), {"take": (146, 62, 190, 80), "work": (146, 196, 170, 80), "paid": (146, 330, 170, 80), "rank": (146, 464, 186, 84)}, [
                           ("take.b", "work.t", "", "right"), ("work.b", "paid.t", "", "right"), ("paid.b", "rank.t", "", "right"), ("rank.r", "take.r", "and again,|as often|as you say", (276, 250, "start"))])}),
    "rare": (RARE, "A player opens a chest. In one of four cases a find lies in it, besides what the chest holds anyway. First the rarity is drawn, then one of the finds of that rarity, and nobody finds the same one twice", {
        "": ((830, 220), {"open": (100, 82, 160, 88), "luck": (314, 82, 168, 88), "tier": (532, 82, 176, 88), "find": (738, 82, 164, 88)}, [
            ("open.r", "luck.l", "", "over"), ("luck.r", "tier.l", "yes", "over"), ("tier.r", "find.l", "", "over"), ("luck.b", "open.b", "no: only what it holds anyway", (207, 196, "middle"))]),
        "tall": ((360, 540), {"open": (140, 62, 170, 80), "luck": (140, 196, 176, 80), "tier": (140, 330, 186, 80), "find": (140, 464, 176, 84)}, [
            ("open.b", "luck.t", "", "right"), ("luck.b", "tier.t", "yes", "right"), ("tier.b", "find.t", "", "right"), ("luck.r", "open.r", "no: only|what it|holds|anyway", (284, 100, "start"))])}),
    "dying": (DYING, "A player dies. Either they wait as long as you said, press Respawn, wake up where you said, and pay for it. Or a friend picks up the body and carries it to the priest, who raises them there for gold", {
        "": ((830, 300), {"dies": (120, 150, 190, 88), "wait": (410, 82, 186, 88), "wake": (706, 82, 206, 88), "carry": (410, 226, 176, 88), "raise": (706, 226, 196, 88)}, [
            ("dies.t", "wait.l", "alone", "over"), ("wait.r", "wake.l", "", "over"), ("dies.b", "carry.l", "with help", "under"), ("carry.r", "raise.l", "", "over")]),
        "tall": ((360, 500), {"dies": (180, 62, 190, 80), "wait": (92, 220, 164, 80), "wake": (92, 400, 170, 96), "carry": (270, 220, 160, 80), "raise": (270, 400, 164, 96)}, [
            ("dies.b-30", "wait.t", "", "right"), ("wait.b", "wake.t", "", "right"), ("dies.b+30", "carry.t", "", "right"), ("carry.b", "raise.t", "", "right")])}),
    "pit": (PIT, "Two players sign up, on Red and on Blue, and others bet on one of them. When it begins all of them pay. They fight until only one side stands. The winners share all of it. Whoever dies is only beaten, and can sign up again", {
        "": ((930, 220), {"sign": (98, 82, 168, 88), "bet": (278, 82, 146, 88), "begin": (454, 82, 160, 88), "fight": (644, 82, 174, 88), "pay": (832, 82, 156, 88)}, [
            ("sign.r", "bet.l", "", "over"), ("bet.r", "begin.l", "", "over"), ("begin.r", "fight.l", "", "over"), ("fight.r", "pay.l", "", "over"), ("fight.b", "sign.b", "who dies is only beaten, and can sign up again", (370, 196, "middle"))]),
        "tall": ((360, 660), {"sign": (146, 62, 176, 80), "bet": (146, 190, 170, 80), "begin": (146, 318, 170, 80), "fight": (146, 446, 184, 80), "pay": (146, 580, 170, 80)}, [
            ("sign.b", "bet.t", "", "right"), ("bet.b", "begin.t", "", "right"), ("begin.b", "fight.t", "", "right"), ("fight.b", "pay.t", "", "right"), ("fight.r", "sign.r", "who dies|is only|beaten", (288, 240, "start"))])}),
    "war": (WAR, "A player tells the herald for which side they fight. They stand beside a flag for a minute, with nobody of the other side there, and the flag changes its color. It is safe for five minutes, and then the others can take it back. "
            "The side that holds all of them has won, and it begins anew", {
        "": ((930, 220), {"join": (98, 82, 172, 88), "stand": (288, 82, 152, 88), "taken": (468, 82, 152, 88), "safe": (652, 82, 160, 88), "all": (836, 82, 156, 88)}, [
            ("join.r", "stand.l", "", "over"), ("stand.r", "taken.l", "", "over"), ("taken.r", "safe.l", "", "over"), ("safe.r", "all.l", "", "over"), ("safe.b", "stand.b", "the others take it back", (470, 196, "middle"))]),
        "tall": ((360, 660), {"join": (146, 62, 186, 80), "stand": (146, 190, 170, 80), "taken": (146, 318, 170, 80), "safe": (146, 446, 176, 80), "all": (146, 580, 170, 80)}, [
            ("join.b", "stand.t", "", "right"), ("stand.b", "taken.t", "", "right"), ("taken.b", "safe.t", "", "right"), ("safe.b", "all.t", "", "right"), ("safe.r", "stand.r", "the others|take it|back", (284, 306, "start"))])}),
    "hunger": (HUNGER, "A player begins full. While they play it gets less. Below half all their abilities are 1 less, below a quarter 2 less. They eat something or drink at a well, and are full again", {
        "": ((850, 220), {"full": (104, 82, 178, 88), "half": (320, 82, 176, 88), "low": (534, 82, 176, 88), "eats": (746, 82, 176, 88)}, [
            ("full.r", "half.l", "", "over"), ("half.r", "low.l", "", "over"), ("low.r", "eats.l", "", "over"), ("eats.b", "full.b", "and are well again", (425, 196, "middle"))]),
        "tall": ((360, 540), {"full": (146, 62, 186, 80), "half": (146, 196, 186, 80), "low": (146, 330, 186, 80), "eats": (146, 464, 186, 84)}, [
            ("full.b", "half.t", "", "right"), ("half.b", "low.t", "", "right"), ("low.b", "eats.t", "", "right"), ("eats.r", "full.r", "and are|well again", (278, 268, "start"))])}),
    "bank": (BANK, "A player asks for their account and leaves gold or things there. All of it is kept in the book of the bank over each restart. Weeks later they get it back with interest, at any banker of the world", {
        "": ((850, 220), {"asks": (104, 82, 178, 88), "leaves": (320, 82, 176, 88), "kept": (534, 82, 176, 88), "back": (746, 82, 176, 88)}, [
            ("asks.r", "leaves.l", "", "over"), ("leaves.r", "kept.l", "", "over"), ("kept.r", "back.l", "", "over"), ("back.b", "asks.b", "at any banker of the world", (425, 196, "middle"))]),
        "tall": ((360, 540), {"asks": (146, 62, 186, 80), "leaves": (146, 196, 186, 80), "kept": (146, 330, 186, 80), "back": (146, 464, 186, 84)}, [
            ("asks.b", "leaves.t", "", "right"), ("leaves.b", "kept.t", "", "right"), ("kept.b", "back.t", "", "right"), ("back.r", "asks.r", "at any|banker", (278, 268, "start"))])}),
    "stones": (STONES, "A player finds a stone after a long way and touches it once. From then on it is in their list at each other stone, and they are there in a moment. For the next stone they walk again", {
        "": ((850, 220), {"finds": (104, 82, 178, 88), "touches": (320, 82, 176, 88), "lists": (534, 82, 176, 88), "goes": (746, 82, 176, 88)}, [
            ("finds.r", "touches.l", "", "over"), ("touches.r", "lists.l", "", "over"), ("lists.r", "goes.l", "", "over"), ("goes.b", "finds.b", "on foot to the next one", (425, 196, "middle"))]),
        "tall": ((360, 540), {"finds": (146, 62, 186, 80), "touches": (146, 196, 186, 80), "lists": (146, 330, 186, 80), "goes": (146, 464, 186, 84)}, [
            ("finds.b", "touches.t", "", "right"), ("touches.b", "lists.t", "", "right"), ("lists.b", "goes.t", "", "right"), ("goes.r", "finds.r", "to the|next one", (278, 268, "start"))])}),
    "sail": (SAIL, "A player asks the captain in the port and pays. They stand on deck, and the ship casts off. Another ship may come alongside, and its crew jumps over. Then there is land ahead, and they go ashore", {
        "": ((850, 220), {"pays": (104, 82, 180, 88), "sails": (320, 82, 176, 88), "meets": (534, 82, 178, 88), "lands": (746, 82, 176, 88)}, [
            ("pays.r", "sails.l", "", "over"), ("sails.r", "meets.l", "", "over"), ("meets.r", "lands.l", "", "over"), ("lands.b", "pays.b", "and with the next ship back, or further", (425, 196, "middle"))]),
        "tall": ((360, 540), {"pays": (146, 62, 188, 80), "sails": (146, 196, 186, 80), "meets": (146, 330, 186, 80), "lands": (146, 464, 186, 84)}, [
            ("pays.b", "sails.t", "", "right"), ("sails.b", "meets.t", "", "right"), ("meets.b", "lands.t", "", "right"), ("lands.r", "pays.r", "back, or|further", (278, 268, "start"))])}),
    "parts": (PARTS, "The scripts of your module are read, so each ready part is known by what it does. You say what shall be made of it. It is set up with a number, a key and a sign, and looked over at the end. Then the next one", {
        "": ((850, 220), {"read": (104, 82, 196, 88), "say": (320, 82, 176, 88), "set": (534, 82, 186, 88), "look": (746, 82, 176, 88)}, [
            ("read.r", "say.l", "", "over"), ("say.r", "set.l", "", "over"), ("set.r", "look.l", "", "over"), ("look.b", "say.b", "and the next one", (533, 196, "middle"))]),
        "tall": ((360, 540), {"read": (146, 62, 204, 80), "say": (146, 196, 186, 80), "set": (146, 330, 194, 80), "look": (146, 464, 186, 84)}, [
            ("read.b", "say.t", "", "right"), ("say.b", "set.t", "", "right"), ("set.b", "look.t", "", "right"), ("look.r", "say.r", "and the|next one", (284, 316, "start"))])}),
    "settlement": (TOWN, "Shops and homes pay taxes into the treasury. From it the town buys the goods that it lacks. If something is still missing the town decays, and less of each tax arrives. If nothing is missing, the decay is gone", {
        "": ((850, 300), {"shops": (110, 80, 176, 88), "bank": (380, 80, 176, 88), "goods": (680, 80, 196, 88), "well": (736, 232, 170, 88), "decay": (380, 232, 188, 88)}, [
            ("shops.r", "bank.l", "", "over"), ("bank.r", "goods.l", "", "over"), ("goods.b+56", "well.t", "enough", "right"), ("goods.b-60", "decay.r", "too little", (548, 176, "middle")), ("decay.t", "bank.b", "", "right")]),
        "tall": ((360, 580), {"shops": (180, 62, 184, 84), "bank": (180, 206, 184, 84), "goods": (180, 350, 200, 84), "well": (92, 510, 160, 84), "decay": (268, 510, 160, 84)}, [
            ("shops.b", "bank.t", "", "right"), ("bank.b", "goods.t", "", "right"), ("goods.b-60", "well.t+28", "enough", "left"), ("goods.b+60", "decay.t-28", "too little", "right")])}),
    "settlement_vote": (TOWN_VOTE, "A citizen calls a challenge. For thirty days of the game each citizen has a vote. The next who asks after that ends the vote, and whoever has the most votes is in office for a year", {
        "": ((830, 160), {"call": (110, 80, 160, 92), "vote": (313, 80, 170, 92), "count": (516, 80, 176, 92), "lead": (719, 80, 160, 92)}, [("call.r", "vote.l", "", "over"), ("vote.r", "count.l", "", "over"), ("count.r", "lead.l", "", "over")]),
        "tall": ((360, 540), {"call": (180, 62, 184, 92), "vote": (180, 200, 184, 92), "count": (180, 338, 184, 92), "lead": (180, 476, 184, 92)}, [("call.b", "vote.t", "", "right"), ("vote.b", "count.t", "", "right"), ("count.b", "lead.t", "", "right")])}),
    "building": (BUILD, "A player buys a plot. The building site asks for material, and all crafts bring it. When a stage is full it is worked on, then the next one begins. After the last stage the house stands, and each week it costs upkeep", {
        "": ((830, 236), {"plot": (88, 128, 148, 88), "ask": (252, 128, 148, 88), "bring": (416, 128, 148, 88), "work": (580, 128, 148, 88), "house": (744, 128, 148, 88)}, [
            ("plot.r", "ask.l", "", "over"), ("ask.r", "bring.l", "", "over"), ("bring.r", "work.l", "", "over"), ("work.r", "house.l", "", "over"), ("work.t", "ask.t", "the next stage", (416, 50, "middle"))]),
        "tall": ((360, 600), {"plot": (180, 54, 176, 80), "ask": (180, 172, 176, 80), "bring": (180, 290, 164, 80), "work": (180, 408, 176, 80), "house": (180, 538, 170, 84)}, [
            ("plot.b", "ask.t", "", "right"), ("ask.b", "bring.t", "", "right"), ("bring.b", "work.t", "", "right"), ("work.b", "house.t", "", "right"), ("work.r", "ask.r", "the|next|stage", (314, 276, "start"))])}),
    "crafting": (CRAFTS, "Ore is broken out of the rock, the forge makes ingots of it, parts of several crafts are made, one throw decides whether they become a sword, and at last the sword is improved", {
        "": ((830, 160), {"rock": (88, 80, 148, 88), "forge": (252, 80, 148, 88), "part": (416, 80, 156, 88), "sword": (580, 80, 148, 88), "better": (744, 80, 148, 88)}, [
            ("rock.r", "forge.l", "", "over"), ("forge.r", "part.l", "", "over"), ("part.r", "sword.l", "", "over"), ("sword.r", "better.l", "", "over")]),
        "tall": ((360, 600), {"rock": (180, 54, 176, 80), "forge": (180, 172, 176, 80), "part": (180, 290, 176, 80), "sword": (180, 408, 176, 80), "better": (180, 538, 176, 84)}, [
            ("rock.b", "forge.t", "", "right"), ("forge.b", "part.t", "", "right"), ("part.b", "sword.t", "", "right"), ("sword.b", "better.t", "", "right")])}),
    "claim": (CLAIM, "A side claims a mine and hires guards for the night. Every minute its chest is filled with ore, its smiths make weapons of it, and the other side comes to take the mine", {
        "": ((830, 236), {"claim": (88, 82, 148, 88), "guard": (252, 82, 148, 88), "chest": (416, 82, 156, 88), "smith": (580, 82, 148, 88), "rival": (744, 82, 148, 88)}, [
            ("claim.r", "guard.l", "", "over"), ("guard.r", "chest.l", "", "over"), ("chest.r", "smith.l", "", "over"), ("smith.r", "rival.l", "", "over"), ("rival.b", "claim.b", "and it belongs to somebody else", (416, 212, "middle"))]),
        "tall": ((360, 600), {"claim": (150, 54, 190, 80), "guard": (150, 172, 190, 80), "chest": (150, 290, 200, 80), "smith": (150, 408, 190, 80), "rival": (150, 538, 190, 84)}, [
            ("claim.b", "guard.t", "", "right"), ("guard.b", "chest.t", "", "right"), ("chest.b", "smith.t", "", "right"), ("smith.b", "rival.t", "", "right"), ("rival.r", "claim.r", "it belongs|to somebody|else", (290, 276, "start"))])}),
    "giga": (GIGA, "You open a copy of the module and make a new area with a tag of its own. It gets the scripts that every area there needs, and then the ready parts are set up in it. Then the next area", {
        "": ((850, 220), {"open": (104, 82, 196, 88), "area": (320, 82, 176, 88), "ready": (534, 82, 186, 88), "parts": (746, 82, 176, 88)}, [
            ("open.r", "area.l", "", "over"), ("area.r", "ready.l", "", "over"), ("ready.r", "parts.l", "", "over"), ("parts.b", "area.b", "and the next area", (533, 196, "middle"))]),
        "tall": ((360, 540), {"open": (146, 62, 204, 80), "area": (146, 196, 186, 80), "ready": (146, 330, 194, 80), "parts": (146, 464, 186, 84)}, [
            ("open.b", "area.t", "", "right"), ("area.b", "ready.t", "", "right"), ("ready.b", "parts.t", "", "right"), ("parts.r", "area.r", "and the|next area", (284, 316, "start"))])}),
    "giga_hour": (GIGA_HOUR, "Each hour of the game the gods gain power, players get hungry, thirsty and tired, empty areas are cleaned, and the time is saved. Then the next hour", {
        "": ((850, 220), {"gods": (104, 82, 176, 88), "body": (320, 82, 206, 88), "clean": (534, 82, 176, 88), "save": (746, 82, 176, 88)}, [
            ("gods.r", "body.l", "", "over"), ("body.r", "clean.l", "", "over"), ("clean.r", "save.l", "", "over"), ("save.b", "gods.b", "the next hour of the game", (425, 196, "middle"))]),
        "tall": ((360, 540), {"gods": (146, 62, 186, 80), "body": (146, 196, 210, 80), "clean": (146, 330, 186, 80), "save": (146, 464, 186, 84)}, [
            ("gods.b", "body.t", "", "right"), ("body.b", "clean.t", "", "right"), ("clean.b", "save.t", "", "right"), ("save.r", "gods.r", "the next|hour", (290, 256, "start"))])}),
    "giga_death": (GIGA_DEATH, "A player dies. If their god hears them, they stand up again where they fell. If not, they come to the area of the dead, and their body with their gold stays behind. The soul gate brings them back to the "
                   "tombstone that they used last, and costs experience once more", {
        "": ((850, 330), {"dies": (116, 230, 196, 88), "god": (330, 82, 176, 88), "up": (560, 82, 186, 88), "dead": (330, 230, 196, 88), "gate": (546, 230, 206, 88), "stone": (752, 230, 180, 88)}, [
            ("dies.t", "god.l", "heard", "over"), ("god.r", "up.l", "", "over"), ("dies.r", "dead.l", "", "over"), ("dead.r", "gate.l", "", "over"), ("gate.r", "stone.l", "", "over")]),
        "tall": ((360, 640), {"dies": (180, 62, 196, 80), "god": (270, 210, 160, 80), "up": (270, 350, 164, 80), "dead": (92, 210, 170, 96), "gate": (92, 380, 170, 96), "stone": (92, 550, 170, 96)}, [
            ("dies.b+30", "god.t", "heard", "right"), ("god.b", "up.t", "", "right"), ("dies.b-30", "dead.t", "", "right"), ("dead.b", "gate.t", "", "right"), ("gate.b", "stone.t", "", "right")])}),
    "game_scripts": (GAMES, "Your wish is looked for among the game's own scripts, about 4,000 of them. One that fits is hung up where it works, with what it needs there. If the game has none, the answer says so, and only then a "
                     "new script is written", {
                         "": ((830, 300), {"wish": (86, 90, 144, 88), "look": (298, 90, 176, 88), "fit": (524, 90, 146, 88), "hang": (740, 90, 156, 88), "own": (524, 236, 196, 84)}, [
                             ("wish.r", "look.l", "", "over"), ("look.r", "fit.l", "found", "over"), ("fit.r", "hang.l", "", "over"), ("look.b", "own.l", "the game has none", (300, 252, "middle")), ("own.r", "hang.b", "", "right")]),
                         "tall": ((360, 640), {"wish": (120, 50, 150, 80), "look": (120, 176, 184, 84), "fit": (120, 318, 150, 84), "hang": (120, 460, 164, 84), "own": (232, 584, 210, 84)}, [
                             ("wish.b", "look.t", "", "right"), ("look.b", "fit.t", "found", "right"), ("fit.b", "hang.t", "", "right"), ("look.r", "own.t+40", "the game|has none", (292, 330, "middle")), ("own.t-66", "hang.b+46", "", "right")])}),
    "own": (OWN, "What you say about your world, your recipes and your own library go into the engine with all its libraries, beside the updates that come from here. What comes out is your module, and it is yours", {
        "": ((830, 320), {"say": (110, 58, 158, 80), "again": (110, 160, 158, 80), "lib": (110, 262, 158, 80), "new": (430, 58, 128, 80), "eng": (430, 196, 176, 96), "mod": (716, 196, 144, 92)}, [
            ("say.r", "eng.l", "", "over"), ("again.r", "eng.l", "", "over"), ("lib.r", "eng.l", "", "over"), ("new.b", "eng.t", "whenever|you like", "right"), ("eng.r", "mod.l", "", "over")]),
        "tall": ((360, 560), {"say": (64, 60, 112, 92), "again": (180, 60, 112, 92), "lib": (296, 60, 112, 92), "eng": (180, 262, 176, 92), "new": (64, 400, 112, 84), "mod": (214, 484, 150, 88)}, [
            ("say.b", "eng.t-20", "", "right"), ("again.b", "eng.t", "", "right"), ("lib.b", "eng.t+20", "", "right"), ("new.t", "eng.l", "whenever|you like", (18, 300, "start")), ("eng.b", "mod.t", "", "right")])}),
    "share": (SHARE, "Anna and Ben begin with the same module. Anna builds the harbor, Ben builds the inn, and each gives the other a pack. The packs are put together piece by piece: what only one of them changed comes in by "
              "itself, and what both changed is a question with both sides. In the end both have the same module again, with all of it", {
                  "": ((830, 306), {"same": (80, 152, 144, 88), "anna": (252, 58, 140, 80), "ben": (252, 246, 140, 80), "pack": (418, 152, 146, 88), "join": (588, 152, 134, 88), "ask": (738, 56, 156, 80), "both": (742, 246, 146, 84)}, [
                      ("same.t", "anna.l", "", "over"), ("same.b", "ben.l", "", "over"), ("anna.r", "pack.t", "", "over"), ("ben.r", "pack.b", "", "over"), ("pack.r", "join.l", "", "over"),
                      ("join.t", "ask.l", "both|changed it", (572, 50, "end")), ("join.b", "both.l", "only one|changed it", (572, 238, "end")), ("ask.b", "both.t", "your word", "right")]),
                  "tall": ((360, 640), {"same": (180, 50, 156, 76), "anna": (92, 166, 148, 80), "ben": (268, 166, 148, 80), "pack": (180, 286, 168, 80), "join": (180, 402, 150, 80), "ask": (96, 562, 158, 84), "both": (276, 562, 146, 84)}, [
                      ("same.l", "anna.t", "", "right"), ("same.r", "ben.t", "", "right"), ("anna.b", "pack.l", "", "right"), ("ben.b", "pack.r", "", "right"), ("pack.b", "join.t", "", "right"),
                      ("join.l", "ask.t", "both|changed it", (84, 458, "end")), ("join.r", "both.t", "only one|changed it", (288, 458, "start")), ("ask.r", "both.l", "", "over")])}),
    "fault": (FAULT, "A fault of the toolset is told apart by its kind. A harmless one is closed, and the work goes on. If the toolset is damaged or gone, it is started again from the last save, and the step is "
              "done once more. One that isn't known yet is looked up, if you allow it. Each is remembered for the next time", {
                  "": ((830, 306), {"fault": (64, 152, 96, 80), "kind": (206, 152, 124, 80), "close": (424, 56, 136, 80), "anew": (424, 152, 142, 80), "ask": (424, 248, 136, 80), "again": (596, 152, 146, 80), "book": (756, 152, 122, 80)}, [
                      ("fault.r", "kind.l", "", "over"), ("kind.t", "close.l", "harmless", (212, 78, "start")), ("close.r", "book.t", "", "over"), ("kind.r", "anew.l", "damaged,|or gone", "over"),
                      ("anew.r", "again.l", "", "over"), ("again.r", "book.l", "", "over"), ("kind.b", "ask.l", "not known yet", (214, 232, "start")), ("ask.r", "book.b", "", "over")]),
                  "tall": ((360, 610), {"fault": (180, 48, 116, 72), "kind": (180, 148, 130, 72), "close": (62, 308, 108, 84), "anew": (180, 308, 116, 84), "ask": (298, 308, 108, 84), "again": (180, 430, 142, 80), "book": (180, 552, 136, 80)}, [
                      ("fault.b", "kind.t", "", "right"), ("kind.l", "close.t", "harmless", (54, 178, "start")), ("close.b", "book.l", "", "right"), ("kind.b", "anew.t", "damaged,|or gone", "right"),
                      ("anew.b", "again.t", "", "right"), ("again.b", "book.t", "", "right"), ("kind.r", "ask.t", "not|known|yet", (308, 156, "start")), ("ask.b", "book.r", "", "right")])}),
    "sentence": (SENTENCE, "You say one sentence. The agent calls tools. They play it through on a stage, a copy of the module in memory, and the preview page shows it. After your yes, make_it does it in the toolset, "
                 "the module is saved, and checks read the saved file before anybody says it is done", {
                     "": ((830, 300), {"you": (72, 74, 112, 88), "agent": (254, 74, 130, 88), "stage": (452, 74, 140, 88), "page": (704, 74, 130, 88), "make": (704, 228, 140, 88), "saved": (452, 228, 160, 88), "check": (230, 228, 130, 88)}, [
                         ("you.r", "agent.l", "a wish", "over"), ("agent.r", "stage.l", "tools", "over"), ("stage.r", "page.l", "draws it", "over"), ("page.b", "make.t", "your yes", "right"),
                         ("make.l", "saved.r", "saves", "over"), ("saved.l", "check.r", "is read", "over"), ("check.l", "you.b", "what was found", (84, 196, "start"))]),
                     "tall": ((360, 830), {"you": (180, 50, 136, 80), "agent": (180, 168, 140, 80), "stage": (180, 286, 156, 80), "page": (180, 404, 140, 80), "make": (180, 522, 150, 80), "saved": (180, 640, 170, 80), "check": (180, 764, 140, 80)}, [
                         ("you.b", "agent.t", "a wish", "right"), ("agent.b", "stage.t", "tools", "right"), ("stage.b", "page.t", "draws it", "right"), ("page.b", "make.t", "your yes", "right"),
                         ("make.b", "saved.t", "saves", "right"), ("saved.b", "check.t", "is read", "right"), ("check.l", "you.l", "what|was|found", (16, 400, "start"))])}),
    "drive": (DRIVE, "A step of the agent goes through driver.py, which refuses what would be unsafe and notes what was done. background.py sends it to the toolset as window messages, so your mouse and keyboard stay yours. "
              "The toolset gives back pictures of its own windows only. Ctrl+Alt+End stops it at any time", {
                  "": ((830, 336), {"agent": (82, 170, 130, 88), "guard": (278, 170, 150, 88), "hand": (490, 170, 162, 88), "toolset": (726, 170, 156, 88), "stop": (278, 48, 150, 80), "eyes": (490, 286, 150, 84)}, [
                      ("agent.r", "guard.l", "a step", "over"), ("guard.r", "hand.l", "", "over"), ("hand.r", "toolset.l", "messages", "over"), ("toolset.b", "eyes.r", "shows", (706, 270, "start")),
                      ("eyes.l", "agent.b", "what it sees", (100, 270, "start")), ("stop.b", "guard.t", "stops", "right")]),
                  "tall": ((360, 640), {"agent": (140, 50, 144, 80), "guard": (140, 172, 164, 80), "hand": (140, 294, 176, 80), "toolset": (140, 416, 164, 80), "eyes": (140, 560, 150, 84), "stop": (292, 50, 126, 80)}, [
                      ("agent.b", "guard.t", "a step", "right"), ("guard.b", "hand.t", "", "right"), ("hand.b", "toolset.t", "messages", "right"), ("toolset.b", "eyes.t", "shows", "right"),
                      ("eyes.l", "agent.l", "what|it|sees", (40, 300, "start")), ("stop.b", "guard.r", "stops", (310, 134, "start"))])}),
    "files": (FILES, "An area that is planned outside the toolset is written as files and handed over to it. The toolset imports and saves them in NAME_agent.mod, and module_check.py reads that file to check it. "
              "Tables, models and texts of your own go into a hak of our own", {
                  "": ((830, 300), {"plan": (92, 74, 150, 88), "over": (296, 74, 140, 88), "toolset": (500, 74, 150, 88), "mod": (728, 74, 164, 88), "read": (728, 232, 164, 88), "hak": (500, 232, 160, 88)}, [
                      ("plan.r", "over.l", "", "over"), ("over.r", "toolset.l", "", "over"), ("toolset.r", "mod.l", "saves", "over"), ("mod.b", "read.t", "is read", "right"), ("hak.t", "toolset.b", "used by", "right")]),
                  "tall": ((360, 650), {"plan": (112, 50, 170, 80), "over": (112, 172, 156, 80), "toolset": (112, 294, 164, 80), "mod": (112, 428, 180, 80), "read": (112, 572, 180, 80), "hak": (284, 172, 140, 90)}, [
                      ("plan.b", "over.t", "", "right"), ("over.b", "toolset.t", "", "right"), ("toolset.b", "mod.t", "saves", "right"), ("mod.b", "read.t", "is read", "right"), ("hak.b", "toolset.r", "used by", (300, 280, "start"))])}),
    "editors": (EDITORS, "Your words go to the engine, which plans on files. After your yes one of two hands brings it into the module: the Aurora toolset in its windows, or the editor for files without any. "
                "Both write the same file. Our own check reads it back, and Moonglow looks at it, too, if you have it", {
                    "": ((830, 306), {"you": (76, 152, 128, 88), "engine": (238, 152, 136, 88), "aurora": (400, 58, 156, 80), "files": (400, 246, 164, 80), "mod": (572, 152, 164, 88), "check": (746, 58, 140, 80), "moon": (746, 246, 140, 80)}, [
                        ("you.r", "engine.l", "", "over"), ("engine.t", "aurora.l", "", "over"), ("engine.b", "files.l", "", "over"), ("aurora.r", "mod.t", "", "over"), ("files.r", "mod.b", "", "over"),
                        ("mod.r-14", "check.l", "", "over"), ("mod.r+14", "moon.l", "", "over")]),
                    "tall": ((360, 640), {"you": (180, 50, 140, 76), "engine": (180, 166, 144, 80), "aurora": (92, 286, 156, 80), "files": (268, 286, 164, 80), "mod": (180, 420, 176, 80), "check": (92, 562, 144, 80), "moon": (268, 562, 144, 80)}, [
                        ("you.b", "engine.t", "", "right"), ("engine.l", "aurora.t", "", "right"), ("engine.r", "files.t", "", "right"), ("aurora.b", "mod.l", "", "right"), ("files.b", "mod.r", "", "right"),
                        ("mod.b-14", "check.t", "", "right"), ("mod.b+14", "moon.t", "", "right")])}),
    "page": (PAGE, "A tool hands a scene to browser.py, which writes it into files and tells the small server which one to show. The server gives the page to your browser, on this computer only. What you say and tag on "
             "the page goes back the same way", {
                 "": ((830, 300), {"tool": (72, 74, 108, 88), "browser": (262, 74, 150, 88), "server": (500, 74, 156, 88), "page": (744, 74, 134, 88), "files": (380, 232, 144, 84)}, [
                     ("tool.r", "browser.l", "", "over"), ("browser.r-14", "server.l-14", "show this", "over"), ("server.l+14", "browser.r+14", "you said", "under"), ("server.r-14", "page.l-14", "the scene", "over"),
                     ("page.l+14", "server.r+14", "words, tags", "under"), ("browser.b", "files.l", "writes", (270, 190, "start")), ("files.r", "server.b", "read", (490, 190, "start"))]),
                 "tall": ((360, 650), {"tool": (130, 50, 130, 80), "browser": (130, 184, 160, 84), "server": (130, 354, 164, 84), "page": (130, 530, 150, 84), "files": (300, 270, 110, 80)}, [
                     ("tool.b", "browser.t", "", "right"), ("browser.b", "server.t", "show|this", "left"), ("server.b", "page.t", "the scene", "right"), ("page.l", "server.l", "words,|tags", (16, 440, "start")),
                     ("server.l-20", "browser.l", "you|said", (14, 262, "start")), ("browser.r", "files.t", "writes", (262, 172, "start")), ("files.b", "server.r", "read", (296, 350, "start"))])}),
    "assets": (ASSETS, "Your words become a scene. Each file that it names is looked for as the game would do it, in your haks and your game, which are only read. Each model is turned into a .glb once and kept on your disk. A small server on this "
               "computer hands it to the page, where three.js draws it, in the browser or in the toolset's window", {
                 "": ((830, 300), {"words": (84, 74, 132, 88), "find": (288, 74, 148, 88), "glb": (494, 74, 132, 88), "kept": (726, 74, 150, 88), "game": (288, 232, 132, 84), "server": (726, 232, 150, 84), "draw": (494, 232, 132, 84)}, [
                     ("words.r", "find.l", "", "over"), ("find.r", "glb.l", "", "over"), ("glb.r", "kept.l", "", "over"), ("game.t", "find.b", "only read", "right"), ("kept.b", "server.t", "", "right"), ("server.l", "draw.r", "", "over")]),
                 "tall": ((360, 800), {"words": (130, 50, 150, 80), "find": (130, 180, 150, 84), "game": (298, 180, 108, 84), "glb": (130, 314, 130, 80), "kept": (130, 444, 150, 84), "server": (130, 578, 150, 84), "draw": (130, 720, 150, 84)}, [
                     ("words.b", "find.t", "", "right"), ("game.l", "find.r", "", "over"), ("find.b", "glb.t", "", "right"), ("glb.b", "kept.t", "", "right"), ("kept.b", "server.t", "", "right"), ("server.b", "draw.t", "", "right")])}),
    "turn": (TURN, "Heavy work takes a ticket and waits in line until a place of its kind is free. Then it runs within its share of the processor, and gives the place to the next one. Blender and some other work say no while a game runs", {
                 "": ((830, 300), {"ask": (82, 74, 130, 88), "ticket": (272, 74, 122, 88), "place": (464, 74, 122, 88), "run": (706, 74, 150, 88), "done": (706, 232, 150, 84), "game": (82, 232, 130, 84)}, [
                     ("ask.r", "ticket.l", "", "over"), ("ticket.r", "place.l", "waits", "over"), ("place.r", "run.l", "its turn", "over"), ("run.b", "done.t", "", "right"), ("done.l", "place.b", "for the next", (560, 254, "middle")),
                     ("game.t", "ask.b", "not now", "right")]),
                 "tall": ((360, 640), {"ask": (130, 50, 136, 80), "ticket": (130, 174, 130, 80), "place": (130, 298, 130, 80), "run": (130, 430, 160, 84), "done": (130, 564, 150, 84), "game": (298, 50, 116, 80)}, [
                     ("ask.b", "ticket.t", "", "right"), ("ticket.b", "place.t", "waits", "right"), ("place.b", "run.t", "its turn", "right"), ("run.b", "done.t", "", "right"), ("done.r", "place.r", "for the|next", (262, 440, "start")),
                     ("game.l", "ask.r", "not|now", (219, 30, "middle"))])}),
    "small": (SMALL, "Your words open the tools that they speak of. The model on your computer sees only a few, and calls one. A call with a slip is read anyway, the server does it, and the program asks you before anything is made and "
              "checks what is still missing", {
                  "": ((830, 300), {"wish": (70, 74, 108, 88), "box": (262, 74, 150, 88), "model": (492, 74, 140, 88), "calls": (728, 74, 140, 88), "server": (728, 232, 140, 84), "check": (492, 232, 160, 84)}, [
                      ("wish.r", "box.l", "", "over"), ("box.r", "model.l", "tools", "over"), ("model.r", "calls.l", "a call", "over"), ("calls.b", "server.t", "", "right"), ("server.l", "check.r", "answer", "over"),
                      ("check.t", "model.b", "goes on", "right")]),
                  "tall": ((360, 740), {"wish": (130, 50, 130, 72), "box": (130, 170, 164, 84), "model": (130, 300, 150, 84), "calls": (130, 430, 150, 84), "server": (130, 560, 150, 84), "check": (130, 686, 170, 84)}, [
                      ("wish.b", "box.t", "", "right"), ("box.b", "model.t", "tools", "right"), ("model.b", "calls.t", "a call", "right"), ("calls.b", "server.t", "", "right"), ("server.b", "check.t", "answer", "right"),
                      ("check.r", "model.r", "goes|on", (312, 500, "start"))])}),
    "mending": (MENDING, "A call went wrong and you write /mend. The program plays it again in a copy of the project and finds the place where it lies. Your model writes that one function anew. The call and the tests run again, and if they "
                "aren't right it tries once more. You see what changed, and only your yes makes a commit", {
                    "": ((830, 236), {"say": (88, 128, 152, 88), "copy": (256, 128, 144, 88), "find": (424, 128, 148, 88), "write": (590, 128, 140, 88), "yes": (750, 128, 136, 88)}, [
                        ("say.r", "copy.l", "", "over"), ("copy.r", "find.l", "", "over"), ("find.r", "write.l", "", "over"), ("write.r", "yes.l", "", "over"), ("write.t", "copy.t", "tests red: once more", (423, 50, "middle"))]),
                    "tall": ((360, 600), {"say": (180, 54, 176, 80), "copy": (180, 172, 168, 80), "find": (180, 290, 172, 80), "write": (180, 408, 168, 80), "yes": (180, 538, 164, 84)}, [
                        ("say.b", "copy.t", "", "right"), ("copy.b", "find.t", "", "right"), ("find.b", "write.t", "", "right"), ("write.b", "yes.t", "", "right"), ("write.r", "copy.r", "tests|red", (310, 286, "start"))])}),
    "tables": (TABLES, "A table is read from the haks of your module, the highest first, else from the game. change_2da starts from that version and writes the whole table into a hak of your own. "
               "With add_haks on top, your module reads yours. The files of the game and of others stay as they are", {
                   "": ((830, 280), {"game": (86, 74, 130, 84), "haks": (86, 206, 130, 84), "read": (298, 140, 142, 88), "yours": (490, 140, 142, 88), "add": (662, 74, 120, 84), "module": (744, 206, 136, 84)}, [
                       ("game.r", "read.l-18", "", "over"), ("haks.r", "read.l+18", "", "over"), ("read.r", "yours.l", "", "over"), ("yours.r", "add.l", "", "over"), ("add.r", "module.t", "", "over")]),
                   "tall": ((360, 620), {"game": (94, 46, 130, 80), "haks": (266, 46, 130, 80), "read": (180, 176, 144, 84), "yours": (180, 302, 144, 84), "add": (180, 428, 130, 80), "module": (180, 550, 144, 80)}, [
                       ("game.b", "read.l", "", "right"), ("haks.b", "read.r", "", "right"), ("read.b", "yours.t", "", "right"), ("yours.b", "add.t", "", "right"), ("add.b", "module.t", "", "right")])}),
    "scripts": (SCRIPTS, "Your wish becomes a script that is written and compiled with the game's own compiler. An error is mended by changing only the wrong line, and compiled again. Then the script is set on an event, "
                "or it never runs. At the end what was saved is read back and compared", {
                    "": ((830, 300), {"want": (72, 90, 116, 88), "write": (236, 90, 146, 88), "compile": (416, 90, 130, 88), "event": (600, 90, 138, 88), "check": (760, 90, 124, 88), "fix": (416, 236, 146, 84)}, [
                        ("want.r", "write.l", "", "over"), ("write.r", "compile.l", "", "over"), ("compile.r", "event.l", "compiled", "over"), ("event.r", "check.l", "", "over"),
                        ("compile.b", "fix.t", "error", "right"), ("fix.r", "compile.r+26", "again", (500, 200, "start"))]),
                    "tall": ((360, 640), {"want": (120, 50, 130, 80), "write": (120, 176, 150, 84), "compile": (120, 302, 140, 84), "event": (120, 450, 150, 84), "check": (120, 576, 150, 84), "fix": (302, 302, 108, 84)}, [
                        ("want.b", "write.t", "", "right"), ("write.b", "compile.t", "", "right"), ("compile.b", "event.t", "compiled", "right"), ("event.b", "check.t", "", "right"),
                        ("compile.r-18", "fix.l-18", "error", (206, 262, "start")), ("fix.l+18", "compile.r+18", "again", (206, 356, "start"))])}),
    "haks_win": (HAKWINS, "When several have the same file, the highest hak of the module wins, then the lower haks, then the module itself, and last the game's own files", {
                    "": ((830, 160), {"top": (110, 80, 150, 92), "low": (315, 80, 150, 92), "module": (520, 80, 150, 92), "game": (725, 80, 150, 92)}, [("top.r", "low.l", "else", "over"), ("low.r", "module.l", "else", "over"), ("module.r", "game.l", "else", "over")]),
                    "tall": ((360, 540), {"top": (180, 62, 170, 92), "low": (180, 200, 170, 92), "module": (180, 338, 170, 92), "game": (180, 476, 170, 92)}, [("top.b", "low.t", "else", "right"), ("low.b", "module.t", "else", "right"), ("module.b", "game.t", "else", "right")])}),
    "release": (RELEASE, 'A module is saved, its haks are checked, then make_release writes a folder and a zip with the module and its haks, and somebody tries it in a clean game', {
                    "": ((830, 160), {"save": (110, 80, 150, 92), "check": (315, 80, 150, 92), "make": (520, 80, 150, 92), "try": (725, 80, 150, 92)}, [("save.r", "check.l", "", "over"), ("check.r", "make.l", "", "over"), ("make.r", "try.l", "", "over")]),
                    "tall": ((360, 540), {"save": (180, 62, 170, 92), "check": (180, 200, 170, 92), "make": (180, 338, 170, 92), "try": (180, 476, 170, 92)}, [("save.b", "check.t", "", "right"), ("check.b", "make.t", "", "right"), ("make.b", "try.t", "", "right")])}),
    "friends": (FRIENDS, "Your sentence becomes a folder with the packed files of your haks. You put it on your web space. Whoever joins your server is told the address by it, and their game gets what it lacks from there", {
                    "": ((830, 300), {"say": (110, 80, 150, 92), "folder": (315, 80, 150, 92), "web": (520, 80, 150, 92), "game": (725, 80, 150, 92), "server": (725, 232, 150, 92)}, [
                        ("say.r", "folder.l", "", "over"), ("folder.r", "web.l", "", "over"), ("web.r", "game.l", "", "over"), ("server.t", "game.b", "address", "right")]),
                    "tall": ((360, 540), {"say": (115, 62, 160, 92), "folder": (115, 200, 160, 92), "web": (115, 338, 160, 92), "game": (115, 476, 160, 92), "server": (290, 338, 130, 92)}, [
                        ("say.b", "folder.t", "", "right"), ("folder.b", "web.t", "", "right"), ("web.b", "game.t", "", "right"), ("server.b", "game.r", "address", (290, 440, "middle"))])}),
    "merge": (MERGE, "Two haks that both change the same table: merge_2da puts the rows of both into one table in a new hak, which goes on top of the module's list", {
                    "": ((830, 300), {"one": (130, 70, 170, 90), "two": (130, 230, 170, 90), "merge": (420, 150, 150, 90), "both": (700, 150, 170, 90)}, [
                        ("one.r", "merge.l-16", "", "over"), ("two.r", "merge.l+16", "", "over"), ("merge.r", "both.l", "", "over")]),
                    "tall": ((360, 460), {"one": (92, 60, 150, 90), "two": (268, 60, 150, 90), "merge": (180, 232, 150, 90), "both": (180, 396, 170, 90)}, [
                        ("one.b", "merge.t-30", "", "right"), ("two.b", "merge.t+30", "", "right"), ("merge.b", "both.t", "", "right")])}),
    "nasher": (NASHER, 'Your module becomes a folder of text files, git keeps who changed what in it, nasher packs it, and the result is a module or a hak', {
                    "": ((830, 300), {"module": (110, 80, 160, 92), "folder": (345, 80, 160, 92), "pack": (575, 80, 150, 92), "file": (720, 222, 160, 92), "git": (345, 222, 160, 92)}, [
                        ("module.r", "folder.l", "", "over"), ("folder.r", "pack.l", "", "over"), ("folder.b", "git.t", "", "right"), ("pack.r", "file.t", "", "over")]),
                    "tall": ((360, 540), {"module": (110, 62, 160, 92), "folder": (110, 200, 160, 92), "git": (285, 200, 136, 92), "pack": (110, 338, 160, 92), "file": (110, 476, 160, 92)}, [
                        ("module.b", "folder.t", "", "right"), ("folder.r", "git.l", "", "over"), ("folder.b", "pack.t", "", "right"), ("pack.b", "file.t", "", "right")])}),
    "nasher_targets": (TARGETS, 'One folder gives two files: the target default builds the module inn.mod, the target rules builds rules.hak out of src/rules', {
                    "": ((830, 300), {"folder": (120, 150, 180, 92), "one": (415, 80, 180, 92), "two": (415, 222, 180, 92), "mod": (705, 80, 180, 92), "hak": (705, 222, 180, 92)}, [
                        ("folder.r", "one.l", "", "over"), ("folder.r", "two.l", "", "over"), ("one.r", "mod.l", "", "over"), ("two.r", "hak.l", "", "over")]),
                    "tall": ((360, 402), {"folder": (180, 62, 190, 92), "one": (95, 200, 160, 92), "two": (265, 200, 160, 92), "mod": (95, 338, 160, 92), "hak": (265, 338, 160, 92)}, [
                        ("folder.b", "one.t", "", "right"), ("folder.b", "two.t", "", "right"), ("one.b", "mod.t", "", "right"), ("two.b", "hak.t", "", "right")])}),
    "projects": (PROJECTS, 'The makers of a project add something, a helper on GitHub offers it as an update, all checks run on it, and your agent knows it', {
                    "": ((830, 160), {"they": (110, 80, 150, 92), "offer": (315, 80, 150, 92), "check": (520, 80, 150, 92), "agent": (725, 80, 150, 92)}, [("they.r", "offer.l", "", "over"), ("offer.r", "check.l", "", "over"), ("check.r", "agent.l", "", "over")]),
                    "tall": ((360, 540), {"they": (180, 62, 170, 92), "offer": (180, 200, 170, 92), "check": (180, 338, 170, 92), "agent": (180, 476, 170, 92)}, [("they.b", "offer.t", "", "right"), ("offer.b", "check.t", "", "right"), ("check.b", "agent.t", "", "right")])}),
    "nwnx_folder": (NWFOLDER, 'A sentence such as run my module goes to nwnx_server, which reads the module and prepares a folder for a server; on Linux it starts after your yes', {
                    "": ((830, 160), {"say": (110, 80, 150, 92), "tool": (315, 80, 150, 92), "folder": (520, 80, 150, 92), "start": (725, 80, 150, 92)}, [("say.r", "tool.l", "", "over"), ("tool.r", "folder.l", "", "over"), ("folder.r", "start.l", "", "over")]),
                    "tall": ((360, 540), {"say": (180, 62, 170, 92), "tool": (180, 200, 170, 92), "folder": (180, 338, 170, 92), "start": (180, 476, 170, 92)}, [("say.b", "tool.t", "", "right"), ("tool.b", "folder.t", "", "right"), ("folder.b", "start.t", "", "right")])}),
    "dungeon_master": (LEADS, "The module writes down what your players say and do. Your agent reads it, decides, and gives an order. The module carries it out, and your players see it", {
                    "": ((830, 160), {"players": (110, 80, 170, 92), "module": (415, 80, 190, 92), "agent": (720, 80, 170, 92)}, [
                        ("players.r-16", "module.l-16", "words", "over"), ("module.r-16", "agent.l-16", "news", "over"), ("agent.l+16", "module.r+16", "orders", "under"), ("module.l+16", "players.r+16", "deeds", "under")]),
                    "tall": ((360, 402), {"players": (180, 62, 190, 92), "module": (180, 200, 190, 92), "agent": (180, 338, 190, 92)}, [
                        ("players.b-30", "module.t-30", "words", "left"), ("module.b-30", "agent.t-30", "news", "left"), ("agent.t+30", "module.b+30", "orders", "right"), ("module.t+30", "players.b+30", "deeds", "right")])}),
    "server": (SERVER, "What stands in the line that starts the server counts first. If it says nothing, the file settings.tml counts, and if that says nothing, what the game comes with", {
                    "": ((830, 160), {"line": (110, 80, 170, 92), "file": (415, 80, 170, 92), "game": (720, 80, 170, 92)}, [("line.r", "file.l", "else", "over"), ("file.r", "game.l", "else", "over")]),
                    "tall": ((360, 402), {"line": (180, 62, 190, 92), "file": (180, 200, 190, 92), "game": (180, 338, 190, 92)}, [("line.b", "file.t", "else", "right"), ("file.b", "game.t", "else", "right")])}),
    "nwnx_guard": (NWGUARD, "A script does its usual part first, then asks whether NWNX and the plugin are there. If yes it makes the NWNX call, if not it goes on without it", {
                    "": ((830, 300), {"one": (110, 80, 160, 92), "ask": (345, 80, 160, 92), "call": (600, 80, 160, 92), "on": (345, 232, 160, 92)}, [
                        ("one.r", "ask.l", "", "over"), ("ask.r", "call.l", "yes", "over"), ("ask.b", "on.t", "no", "right")]),
                    "tall": ((360, 470), {"one": (115, 62, 160, 92), "ask": (115, 214, 160, 92), "call": (115, 392, 160, 92), "on": (295, 214, 110, 92)}, [
                        ("one.b", "ask.t", "", "right"), ("ask.b", "call.t", "yes", "right"), ("ask.r", "on.l", "no", "over")])}),
    "broken": (BROKEN, 'A look that changes nothing, then you are told what is broken and what mending it costs. After your yes it is mended in a second file, which is looked at again and only then takes the place of the copy', {
                    "": ((830, 300), {"look": (110, 80, 170, 92), "say": (370, 80, 170, 92), "yes": (630, 80, 170, 92), "mend": (630, 232, 170, 92), "again": (370, 232, 180, 92), "copy": (110, 232, 170, 92)}, [
                        ("look.r", "say.l", "", "over"), ("say.r", "yes.l", "", "over"), ("yes.b", "mend.t", "", "right"), ("mend.l", "again.r", "", "over"), ("again.l", "copy.r", "", "over")]),
                    "tall": ((360, 816), {"look": (180, 62, 190, 92), "say": (180, 200, 190, 92), "yes": (180, 338, 190, 92), "mend": (180, 476, 190, 92), "again": (180, 614, 190, 92), "copy": (180, 752, 190, 92)}, [
                        ("look.b", "say.t", "", "right"), ("say.b", "yes.t", "", "right"), ("yes.b", "mend.t", "", "right"), ("mend.b", "again.t", "", "right"), ("again.b", "copy.t", "", "right")])}),
    "slips": (SLIP, 'A call that was refused and the call that worked afterwards are written down without your names, and when the same goes wrong again the answer says what helped', {
                    "": ((830, 160), {"wrong": (110, 80, 160, 92), "right": (313, 80, 160, 92), "note": (516, 80, 160, 92), "told": (719, 80, 160, 92)}, [("wrong.r", "right.l", "", "over"), ("right.r", "note.l", "", "over"), ("note.r", "told.l", "", "over")]),
                    "tall": ((360, 540), {"wrong": (180, 62, 170, 92), "right": (180, 200, 170, 92), "note": (180, 338, 170, 92), "told": (180, 476, 170, 92)}, [("wrong.b", "right.t", "", "right"), ("right.b", "note.t", "", "right"), ("note.b", "told.t", "", "right")])}),
    "ask": (ASK, 'A question in plain words, with slips and all, is understood, compared with all that is known here, and the few passages that answer it come back. Only if nothing fits, and after your yes, the web is asked', {
                    "": ((830, 300), {"ask": (110, 80, 172, 92), "mean": (313, 80, 160, 92), "all": (516, 80, 160, 92), "told": (719, 80, 166, 92), "web": (516, 232, 166, 92)}, [
                        ("ask.r", "mean.l", "", "over"), ("mean.r", "all.l", "", "over"), ("all.r", "told.l", "", "over"), ("all.b", "web.t", "nothing fits", "right")]),
                    "tall": ((360, 640), {"ask": (124, 62, 180, 92), "mean": (124, 214, 170, 92), "all": (124, 366, 170, 92), "told": (124, 540, 170, 92), "web": (298, 366, 116, 92)}, [
                        ("ask.b", "mean.t", "", "right"), ("mean.b", "all.t", "", "right"), ("all.b", "told.t", "", "right"), ("all.r", "web.l", "", "over")])}),
    "helper": (HELPER, 'Claude gives one small job to the local model on your computer, and what it makes is a draft that you look at', {
                    "": ((830, 160), {"you": (110, 80, 160, 92), "task": (313, 80, 160, 92), "local": (516, 80, 160, 92), "look": (719, 80, 160, 92)}, [("you.r", "task.l", "", "over"), ("task.r", "local.l", "", "over"), ("local.r", "look.l", "", "over")]),
                    "tall": ((360, 540), {"you": (180, 62, 170, 92), "task": (180, 200, 170, 92), "local": (180, 338, 170, 92), "look": (180, 476, 170, 92)}, [("you.b", "task.t", "", "right"), ("task.b", "local.t", "", "right"), ("local.b", "look.t", "", "right")])}),
    "thinktank": (TANK, 'think_tank runs four short rounds with four roles and gives the best three ideas, from which you pick', {
                    "": ((830, 160), {"ask": (110, 80, 160, 92), "roles": (313, 80, 160, 92), "best": (516, 80, 160, 92), "you": (719, 80, 160, 92)}, [("ask.r", "roles.l", "", "over"), ("roles.r", "best.l", "", "over"), ("best.r", "you.l", "", "over")]),
                    "tall": ((360, 540), {"ask": (180, 62, 170, 92), "roles": (180, 200, 170, 92), "best": (180, 338, 170, 92), "you": (180, 476, 170, 92)}, [("ask.b", "roles.t", "", "right"), ("roles.b", "best.t", "", "right"), ("best.b", "you.t", "", "right")])}),
    "story": (STORY, 'Each wish is written into a story file of the module, so that the next talk goes on where this one ended', {
                    "": ((830, 160), {"wish": (110, 80, 160, 92), "file": (415, 80, 160, 92), "next": (720, 80, 160, 92)}, [("wish.r", "file.l", "", "over"), ("file.r", "next.l", "", "over")]),
                    "tall": ((360, 402), {"wish": (180, 62, 170, 92), "file": (180, 200, 170, 92), "next": (180, 338, 170, 92)}, [("wish.b", "file.t", "", "right"), ("file.b", "next.t", "", "right")])}),
    "tests": (TESTS, "A commit is checked on your computer with the same jobs as on GitHub. Then it goes to a branch to try, GitHub checks it without the game, and only what is green goes to main. What is red is mended and checked again", {
                  "": ((830, 300), {"commit": (72, 74, 112, 88), "here": (240, 74, 136, 88), "try": (420, 74, 136, 88), "hub": (600, 74, 140, 88), "main": (758, 74, 110, 88), "red": (420, 232, 120, 84)}, [
                      ("commit.r", "here.l", "", "over"), ("here.r", "try.l", "green", "over"), ("try.r", "hub.l", "pushed", "over"), ("hub.r", "main.l", "green", "over"),
                      ("here.b", "red.l", "red", (270, 232, "start")), ("hub.b", "red.r", "red", (578, 232, "end")), ("red.t", "try.b", "mended", "right")]),
                  "tall": ((360, 640), {"commit": (120, 50, 130, 80), "here": (120, 176, 150, 84), "try": (120, 302, 150, 84), "hub": (120, 428, 150, 84), "main": (120, 564, 140, 84), "red": (302, 302, 100, 84)}, [
                      ("commit.b", "here.t", "", "right"), ("here.b", "try.t", "green", "right"), ("try.b", "hub.t", "pushed", "right"), ("hub.b", "main.t", "green", "right"),
                      ("here.r", "red.t", "red", (296, 188, "start")), ("hub.r", "red.b", "red", (296, 420, "start")), ("red.l", "try.r", "", "over")])}),
    "news": (NEWS, "A change gets a numbered patch note. If something was mended, it is written down as a pitfall, and what is new goes onto a study page. make_wiki.py builds the wiki from all of them", {
                 "": ((830, 300), {"change": (82, 152, 130, 88), "note": (300, 58, 140, 84), "pit": (300, 152, 140, 84), "study": (300, 246, 140, 84), "make": (540, 152, 156, 88), "wiki": (740, 152, 130, 88)}, [
                     ("change.t", "note.l", "", "over"), ("change.r", "pit.l", "", "over"), ("change.b", "study.l", "", "over"), ("note.r", "make.t", "", "over"), ("pit.r", "make.l", "", "over"),
                     ("study.r", "make.b", "", "over"), ("make.r", "wiki.l", "", "over")]),
                 "tall": ((360, 620), {"change": (180, 50, 150, 80), "note": (64, 214, 110, 84), "pit": (180, 214, 110, 84), "study": (296, 214, 110, 84), "make": (180, 390, 160, 84), "wiki": (180, 540, 140, 84)}, [
                     ("change.l", "note.t", "", "right"), ("change.b", "pit.t", "", "right"), ("change.r", "study.t", "", "right"), ("note.b", "make.l", "", "right"), ("pit.b", "make.t", "", "right"),
                     ("study.b", "make.r", "", "right"), ("make.b", "wiki.t", "", "right")])}),
}


# The shelf: (sign, title, color of its back). The last book is still to be written
BOOKS = (("🏠", "Rooms", "#7a3b2e"), ("🧑", "People", "#2f5d8a"), ("👘", "Equipment", "#7b4a8f"), ("🪓", "Weapons", "#6b2437"), ("🪑", "Things", "#8a5a24"), ("🐺", "Monsters", "#2f6b46"),
         ("🧱", "Tilesets", "#4a5568"), ("🔊", "Sounds", "#1f6f78"), ("➕", "Yours", ""))
PARTS = (("🏰", "Toolset"), ("📦", "Files"), ("💾", "Backups"), ("🔒", "Safety"), ("👀", "Preview"), ("✅", "Checks"))
SHELF = ("A shelf with a book for each library: rooms, people, equipment, weapons, things, monsters, tilesets, sounds, and an empty one for yours. Libraries know what to build. They all stand on the engine, which knows "
         "how to build: it has the toolset, files, backups, safety, preview and checks")


def port(boxes, spot):
    """"mcp.r-14" -> (x, y, its way outward)"""
    name, side, along = re.fullmatch(r"(\w+)\.([lrtb])([+-]\d+)?", spot).groups()
    x, y, wide, high = boxes[name]
    dx, dy = OUTWARD[side]
    along = int(along or 0)
    return x + dx * wide / 2 + (along if dy else 0), y + dy * high / 2 + (along if dx else 0), (dx, dy)


def way(boxes, start, end):
    """The path from one box to the other: straight between facing sides, else a bow. -> (path, its middle)"""
    (x1, y1, (ax, ay)), (x2, y2, (bx, by)) = port(boxes, start), port(boxes, end)
    x2, y2 = x2 + bx * 5, y2 + by * 5  # room for the arrow
    if (ax, ay) == (-bx, -by) and (abs(y1 - y2) < 1 if ax else abs(x1 - x2) < 1):
        return f"M{x1:g} {y1:g}L{x2:g} {y2:g}", ((x1 + x2) / 2, (y1 + y2) / 2)
    reach = max(26, 0.62 * abs(x2 - x1)), max(26, 0.62 * abs(y2 - y1))
    a = x1 + ax * reach[0], y1 + ay * reach[1]
    b = x2 + bx * reach[0], y2 + by * reach[1]
    if (ax, ay) == (bx, by) and ax:  # both on one side: around the outside
        a, b = ((max(x1 * ax, x2 * ax) + 40) * ax, y1), ((max(x1 * ax, x2 * ax) + 40) * ax, y2)
    middle = tuple((p + 3 * q + 3 * r + s) / 8 for p, q, r, s in zip((x1, y1), a, b, (x2, y2)))
    return f"M{x1:g} {y1:g}C{a[0]:g} {a[1]:g} {b[0]:g} {b[1]:g} {x2:g} {y2:g}", middle


def said(words, middle, where):
    """The words of a way"""
    lines = words.split("|")
    if isinstance(where, tuple):
        x, y, anchor = where
    else:
        x, y = middle
        x, y, anchor = {"over": (x - 2, y - 8 - 15 * (len(lines) - 1), "middle"), "under": (x + 2, y + 18, "middle"), "right": (x + 9, y + 2 - 7.5 * (len(lines) - 1), "start"),
                        "left": (x - 9, y + 2 - 7.5 * (len(lines) - 1), "end")}[where]
    return f'<text class="w" text-anchor="{anchor}">' + "".join(f'<tspan x="{x:g}" y="{y + 15 * i:g}">{escape(line)}</tspan>' for i, line in enumerate(lines)) + "</text>"


def box(at, sign, title, line):
    x, y, wide, high = at
    file = "." in title
    top = y - high / 2
    rows = 26 + (19 if title else 0) + (15 if line else 0)  # the sign, the title, the line
    first = top + (high - rows) / 2
    out = [f'<rect class="b" x="{x - wide / 2:g}" y="{top:g}" width="{wide:g}" height="{high:g}" rx="11"/>',
           f'<text x="{x:g}" y="{first + 12:g}" font-size="21" text-anchor="middle" dominant-baseline="central" font-family="{SIGNS}">{sign}</text>',
           f'<text x="{x:g}" y="{first + 41:g}" class="{"f" if file else "t"}">{escape(title)}</text>']
    if line:
        out.append(f'<text x="{x:g}" y="{first + 57:g}" class="s">{escape(line)}</text>')
    return "".join(out)


def gear(x, y, reach, teeth=10):
    """A gear wheel that turns slowly"""
    spots = []
    for i in range(teeth):
        for part, far in ((-.30, .78), (-.19, 1), (.19, 1), (.30, .78)):
            turn = 2 * math.pi * (i + part) / teeth
            spots.append(f"{reach * far * math.cos(turn):.1f} {reach * far * math.sin(turn):.1f}")
    return (f'<g transform="translate({x:g} {y:g})"><g class="r"><path d="M{"L".join(spots)}Z" fill="#c99a3b" stroke="#f8e3ac" stroke-width="1"/><circle r="{reach * .5:g}" fill="#1b2550"/>'
            f'<circle r="{reach * .22:g}" fill="#c99a3b"/></g></g>')


def book(x, low, wide, high, sign, title, color, size):
    """The back of a book. One without a color isn't written yet"""
    top, left = low - high, x - wide / 2
    rect = f'<rect x="{left:g}" y="{top:g}" width="{wide:g}" height="{high:g}" rx="5"'
    back = (f'{rect} fill="{color}"/>{rect} fill="url(#k)"/>' + "".join(f'<rect x="{left:g}" y="{y:g}" width="{wide:g}" height="3" fill="#e2b85c"/>' for y in (top + 12, low - 17)) if color else
            f'{rect} fill="#10162f" fill-opacity=".55" stroke="#f8e3ac" stroke-width="1.8" stroke-dasharray="6 5"/>')
    return (f'{back}<text x="{x:g}" y="{top + high * .42:g}" font-size="{size * 1.75:g}" text-anchor="middle" dominant-baseline="central" font-family="{SIGNS}">{sign}</text>'
            f'<text x="{x:g}" y="{top + high * .74:g}" class="t" style="font-size:{size if len(title) < 9 else size * .84:g}px">{title}</text>')  # a long word would stick out of its book


def shelf(form):
    """One engine, many libraries"""
    tall = form == "tall"
    w, h = (360, 590) if tall else (830, 408)
    words = lambda y, name, does: (f'<text x="{w / 2:g}" y="{y}" class="t" style="font-size:20px">{name}<tspan style="font:13.5px {PLAIN}" fill="{PALE}" dx="9">{does}</tspan></text>')
    heights, out, ways = (150, 162, 143, 156, 147, 164, 152, 145, 158), [words(33, "Libraries", "know what to build")], []
    if tall:
        rows = [(178, [(48 + 66 * i, 60) for i in range(5)]), (320, [(48 + 66 * i, 60) for i in range(3)] + [(279, 126)])]
        front, size, part = (12, 366, 336, 212), 12.5, .72
    else:
        rows = [(222, [(67 + 87 * i, 80) for i in range(9)])]
        front, size, part = (14, 278, 802, 116), 15, 1
    books = iter(zip(BOOKS, heights))
    for low, spots in rows:
        for (x, wide), ((sign, title, color), high) in zip(spots, books):
            out.append(book(x, low, wide, high * part, sign, title, color, size))
        out.append(f'<rect x="12" y="{low}" width="{w - 24}" height="11" rx="2" fill="#5b3a1e"/><rect x="12" y="{low}" width="{w - 24}" height="2" fill="#c99a3b"/>')
    low, spots = rows[-1]
    x, y, wide, high = front
    ways = [f"M{at:g} {low + 12}V{y - 6}" for at, _ in spots]
    cycle = len(ways) * .7 + 1.4
    lights = [f'<g class="d" opacity="0"><circle r="9" fill="url(#g)"/><circle r="3" fill="#fff6d8"/><animateMotion dur="{cycle:.1f}s" repeatCount="indefinite" calcMode="linear" keyPoints="0;0;1;1" '
              f'keyTimes="0;{i * .7 / cycle:.4f};{(i * .7 + .8) / cycle:.4f};1" path="{path}"/><animate attributeName="opacity" dur="{cycle:.1f}s" repeatCount="indefinite" calcMode="discrete" '
              f'keyTimes="0;{(i * .7 + .01) / cycle:.4f};{(i * .7 + .8) / cycle:.4f}" values="0;1;0"/></g>' for i, path in enumerate(ways)]
    out += [f'<path class="l" marker-end="url(#p)" d="{path}"/>' for path in ways] + lights
    out.append(f'<rect x="{x}" y="{y}" width="{wide}" height="{high}" rx="14" fill="url(#e)" stroke="#e2b85c" stroke-width="2.2"/>')
    if tall:
        out += [gear(50, y + 40, 25), gear(310, y + 40, 25), f'<text x="180" y="{y + 36}" class="t" style="font-size:20px">The engine</text>', f'<text x="180" y="{y + 57}" class="s" style="font-size:13.5px">knows how to build</text>']
        chips = [(102 + 156 * (i % 2), y + 94 + 42 * (i // 2), 144) for i in range(6)]
    else:
        out += [gear(66, y + 58, 38), gear(764, y + 58, 38), words(y + 38, "The engine", "knows how to build")]
        chips = [(165 + 100 * i, y + 78, 92) for i in range(6)]
    for (cx, cy, across), (sign, title) in zip(chips, PARTS):
        out.append(f'<rect x="{cx - across / 2:g}" y="{cy - 16}" width="{across}" height="32" rx="16" fill="#0b0f24" fill-opacity=".72" stroke="#c99a3b" stroke-opacity=".7"/>'
                   f'<text x="{cx:g}" y="{cy + 4.5:g}" class="s"><tspan font-family="{SIGNS}">{sign}</tspan><tspan dx="5">{title}</tspan></text>')
    return canvas(w, h, SHELF, "".join(out))


MEASURES = IMAGES.parents[1] / "aurora_mcp" / "libraries" / "scaling" / "measures.json"
PLACES = (("house", "Houses, inns"), ("castle", "Castles"), ("ruins", "Ruins"), ("crypt", "Crypts"), ("cave", "Caves, mines"), ("dungeon", "Dungeons"), ("wild", "Forests, roads"), ("town", "Towns"))
PANELS = (("side", "Size: tiles of 10 m a side", 15, 5), ("fights", "Fights", 15, 5), ("chests", "Chests, barrels, crates", 35, 10))


def sizes(form):
    """How large the game's own places are, and what is in them: for each kind a bar in which half of them lie, and a dot for the one in the middle"""
    its, tall = json.loads(MEASURES.read_text("utf-8"))["kinds"], form == "tall"
    w, left, step, wide = (360, 116, 22, 204) if tall else (830, 124, 25, 196)
    high = step * len(PLACES)
    out, spots = [], [(left, 98 + i * (high + 62)) for i in range(3)] if tall else [(left + i * (wide + 36), 98) for i in range(3)]
    plain = lambda x, y, words, anchor="middle", more="": f'<text x="{x:g}" y="{y:g}" class="s" style="text-anchor:{anchor}{more}">{escape(words)}</text>'
    out.append(f'<text x="{w / 2:g}" y="30" class="t" style="font-size:{18 if tall else 20}px">How large the game\'s own places are</text>')
    about = ("Half of them lie within the bar. The dot", "and the number are the one in the middle") if tall else ("Half of them lie within the bar. The dot and the number are the one in the middle",)
    out += [plain(w / 2, 49 + 15 * i, line) for i, line in enumerate(about)]
    for n, ((x0, y0), (key, title, most, tick)) in enumerate(zip(spots, PANELS)):
        at = lambda value: x0 + wide * value / most
        out.append(plain(x0, y0 - 12, title, "start", ";font-weight:600"))
        out += [f'<path d="M{at(value):g} {y0}V{y0 + high}" stroke="#dfe6f7" stroke-opacity="{.4 if not value else .14}" stroke-width="1"/>' + plain(at(value), y0 + high + 15, str(value), more=";font-size:11px;fill-opacity:.75")
                for value in range(0, most + 1, tick)]
        for row, (kind, name) in enumerate(PLACES):
            y, (low, middle, top) = y0 + step * (row + .5), its[kind][key]
            if tall or not n:
                out.append(plain(x0 - 10, y + 4, name, "end"))
            out.append(f'<rect x="{at(low):g}" y="{y - 5:g}" width="{at(top) - at(low):g}" height="10" rx="4" fill="#c99a3b"/><circle cx="{at(middle):g}" cy="{y:g}" r="5" fill="#fff6d8" stroke="#141b3a" stroke-width="2"/>'
                       + plain(at(top) + 9, y + 4, str(middle), "start", ";font-weight:600"))
    return canvas(w, spots[-1][1] + high + 28, "How large the game's own places are, how many fights and how many containers they have. " + ". ".join(
        f"{name}: {its[kind]['side'][1]} tiles a side, {its[kind]['fights'][1]} fights, {its[kind]['chests'][1]} containers" for kind, name in PLACES), "".join(out))


def drawn(name, form):
    """One chart as .svg"""
    texts, about, forms = CHARTS[name]
    (w, h), boxes, ways = forms[form]
    found = [(way(boxes, start, end), words, where) for start, end, words, where in ways]
    count = len(found)
    cycle, step = count * 1.1 + 1.4, 1.1
    lights = []
    for i, ((path, _), _, _) in enumerate(found):
        a, b = i * step / cycle, (i * step + step * 0.92) / cycle
        lights.append(f'<g class="d" opacity="0"><circle r="9" fill="url(#g)"/><circle r="3" fill="#fff6d8"/><animateMotion dur="{cycle:.1f}s" repeatCount="indefinite" calcMode="linear" '
                      f'keyPoints="0;0;1;1" keyTimes="0;{a:.4f};{b:.4f};1" path="{path}"/><animate attributeName="opacity" dur="{cycle:.1f}s" repeatCount="indefinite" calcMode="discrete" '
                      f'keyTimes="0;{a:.4f};{b:.4f}" values="0;1;0"/></g>' if i else
                      f'<g class="d"><circle r="9" fill="url(#g)"/><circle r="3" fill="#fff6d8"/><animateMotion dur="{cycle:.1f}s" repeatCount="indefinite" calcMode="linear" keyPoints="0;1;1" '
                      f'keyTimes="0;{b:.4f};1" path="{path}"/><animate attributeName="opacity" dur="{cycle:.1f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="0;{b:.4f}" values="1;0"/></g>')
    return canvas(w, h, about, "".join(f'<path class="l" marker-end="url(#p)" d="{path}"/>' for (path, _), _, _ in found) + "".join(lights)
                  + "".join(box(at, *texts[key]) for key, at in boxes.items()) + "".join(said(words, middle, where) for (_, middle), words, where in found if words))


def canvas(w, h, about, inside):
    """The night sky that all of them are drawn on"""
    more = "" if "class=\"r\"" not in inside else (
        '<linearGradient id="e" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#33447f"/><stop offset="1" stop-color="#161e42"/></linearGradient>'
        '<linearGradient id="k" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#000" stop-opacity=".35"/><stop offset=".25" stop-color="#fff" stop-opacity=".16"/>'
        '<stop offset=".6" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".4"/></linearGradient>')
    turning = "" if not more else "@keyframes r{to{transform:rotate(360deg)}}.r{animation:r 30s linear infinite}@media (prefers-reduced-motion:reduce){.r{animation:none}}"
    stars = "".join(f'<circle cx="{(i * 137 + 41) % w}" cy="{(i * 89 + 13) % h}" r="{.6 + i % 3 * .3:.1f}"/>' for i in range(w * h // 5200))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(about)}">'
        '<defs><linearGradient id="n" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#0b0f24"/><stop offset="1" stop-color="#1c2650"/></linearGradient>'
        '<linearGradient id="a" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#2fb487" stop-opacity=".1"/><stop offset=".3" stop-color="#2fb487" stop-opacity=".3"/>'
        '<stop offset=".65" stop-color="#7b5cc4" stop-opacity=".38"/><stop offset="1" stop-color="#2fb487" stop-opacity=".2"/></linearGradient>'
        '<linearGradient id="v" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".4" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="g"><stop offset="0" stop-color="#ffd977" stop-opacity=".9"/><stop offset="1" stop-color="#ffd977" stop-opacity="0"/></radialGradient>'
        f'<mask id="m"><rect width="{w}" height="{h}" fill="url(#v)"/></mask><clipPath id="c"><rect width="{w}" height="{h}" rx="12"/></clipPath>'
        '<marker id="p" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse"><path d="M0 .8 9 5 0 9.2 2.4 5Z" fill="#e2b85c"/></marker>' + more + '</defs>'
        f'<style>.b{{fill:#10162f;fill-opacity:.93;stroke:#c99a3b;stroke-width:1.4}}.l{{fill:none;stroke:#c99a3b;stroke-width:1.8;stroke-opacity:.85}}'
        f'.t{{font:700 16.5px {HEAD};fill:{GOLD};text-anchor:middle}}.f{{font:700 13.5px {CODE};fill:{GOLD};text-anchor:middle}}.s{{font:12.5px {PLAIN};fill:{PALE};text-anchor:middle}}'
        f'.w{{font:600 13px {PLAIN};fill:#fff;stroke:{NIGHT};stroke-width:3.5px;paint-order:stroke;stroke-linejoin:round}}@media (prefers-reduced-motion:reduce){{.d{{display:none}}}}{turning}</style>'
        f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="url(#n)"/><path mask="url(#m)" fill="url(#a)" d="M0 {h*.25:.0f}C{w*.2:.0f} {-h*.15:.0f} {w*.3:.0f} {h*.45:.0f} {w*.5:.0f} {h*.15:.0f}'
        f'S{w*.8:.0f} {h*.4:.0f} {w} {h*.05:.0f}V{h*.7:.0f}C{w*.8:.0f} {h*.95:.0f} {w*.7:.0f} {h*.55:.0f} {w*.5:.0f} {h*.75:.0f}S{w*.2:.0f} {h*.6:.0f} 0 {h*.85:.0f}Z"/>'
        f'<g fill="#fff" opacity=".45">{stars}</g><rect y="{h-3}" width="{w}" height="3" fill="#c99a3b"/>' + inside + "</g></svg>\n")


def pictures():
    """{file name: svg}"""
    return {f"flow_{name}{'_' if form else ''}{form}.svg": drawn(name, form) for name, (_, _, forms) in CHARTS.items() for form in forms} | {
        f"flow_engine{end}.svg": shelf(form) for end, form in (("", ""), ("_tall", "tall"))} | {f"flow_sizes{end}.svg": sizes(form) for end, form in (("", ""), ("_tall", "tall")) if MEASURES.is_file()}


def wrong():
    """What is missing or old"""
    wanted = pictures()
    out = [f"docs/images/{name} is {'old' if (IMAGES / name).is_file() else 'missing'}. Run: runtime\\python.exe docs\\make_charts.py" for name, text in wanted.items()
           if not (IMAGES / name).is_file() or (IMAGES / name).read_text("utf-8") != text]
    return out + [f"docs/images/{path.name} belongs to no chart" for path in IMAGES.glob("flow_*.svg") if path.name not in wanted]


def main():
    parser = argparse.ArgumentParser(description="Draws the flow charts of the README and the docs")
    parser.add_argument("--check", action="store_true", help="draw nothing, only say what is old or missing")
    if parser.parse_args().check:
        print("\n".join(faults := wrong()) or f"{len(CHARTS) + 1 + MEASURES.is_file()} charts, all in order")
        return 1 if faults else 0
    wanted = pictures()
    for name, text in wanted.items():
        (IMAGES / name).write_text(text, "utf-8", newline="\n")
    for path in IMAGES.glob("flow_*.svg"):
        if path.name not in wanted:
            path.unlink()
    print(f"{len(wanted)} pictures, {sum(map(len, wanted.values())) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
