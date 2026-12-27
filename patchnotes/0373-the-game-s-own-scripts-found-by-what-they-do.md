# Update 373: The game's own scripts, found by what they do

2026-12-27 · follows [update 372](0372-take-a-barrel-from-the-palette-and-put-it-down-wit.md)

## What changed

- **Say what shall happen, and the game's own script for it is found.** *"The innkeeper opens his shop in the talk"*, *"a torch that burns only at night"*, *"only elves hear this line"*, *"the trap door leads down to the cellar"*: the game brings about 4,000 scripts that have worked for years. The answer names the one to three that fit, what they need, where they end, and the call that hangs them up. Nothing has to be written.
- **It says so when the game has none.** *"The door closes by itself"*: none of them can. Then you hear what leads on. Some wishes need no script at all, and you are told what does it instead: a door with a key, a creature that is hostile from the start, a guard who walks between waypoints.
- **A script is hung up together with what it needs, in one step.** `set_properties("Red Lantern > TRAPDOOR", {"OnUsed": "nw_o2_trapdoor", "Useable": true, "Variable Destination": "WP_CELLAR"})`. Variables could not be set by a tool before. It works for whatever stands in an area, and for the area itself, and a preview knows it before your yes.
- **The module itself remembers things, too.** *"Remember for all areas that the bridge is broken"*: `set_properties("module", {"Variable BridgeBroken": 1})`. Every script of the module can ask for it.
- **A script that nobody has is told.** The game says nothing when a thing calls a script that isn't there: nothing happens, and that is all. Now the answer warns at once.
- **Your agent writes a new script, and the game has one that does the same?** One line says so. It is rare on purpose: with 29 scripts for which the game has nothing it kept quiet each time.
- **Read a script by what it does:** `read_script("a torch that burns only at night")` finds and shows it. A name with a typing mistake is asked back.
- **`look_up(..., where="game")` works without the optional folder.** The scripts and tables are read from your installed game then.

## What it does for you

Most of what players meet in a module (a shop that opens, a chest that fits the level, people who go home at night) works at once, with scripts that thousands of modules have tried. Your agent invents less, and there is less to mend.

## Good to know

- With 255 sentences that people say, the right script came first 253 times. With 100 wishes that the game has nothing for, none was promised.
- 600 of these scripts were described by hand, and each note was checked against the real script. The others are read from their code on your own computer, at the first question: that takes about three seconds, once. No line of the game's own text is in this repository.
- What was only read from the code says so: "Nobody has described it by hand". Try it before you rely on it.
- Nobody has played all of them. That a script hangs in its place a check can see, that it does what you had in mind only the game shows.
- No tool was added, so no agent reads more than before.
- **Local agents** have `look_up` in front from the first message, and the answer holds the whole call, so a small model only has to copy it.
- For people who write libraries: `lookup.MEETS` answers a whole question, and `reference.MEANT` says which script is meant.
- **Pitfalls** in [the list](../docs/PITFALLS.md), under "Files and haks" and "The user's words".
- **Wiki** feature: [The game's own scripts](../aurora_mcp/libraries/gamescripts/study/game_scripts.md), with an inn in which seven of them work.

## Commits in it

- Engine: the game's own scripts and tables can be searched without the optional files
- Engine: a library can answer a whole question of look_up, and say which script is meant when read_script gets words
- Engine: a script and the variables that it reads are hung up in one step
- The game's own scripts are found by what they do, with the call that hangs them up
- The module itself gets variables like everything in it: "remember for all areas that the bridge is broken"
- Engine: room for more libraries, the last thing that is left out behind a short text is the tool's own name
- Kept as an example: who writes a script that the game has already hears its name
- Kept as an example: behind the game's own script stand the notes that help with it
