<!-- wiki: 👑 | nasher projects | A module as a folder of text files that nasher builds: targets, pack, unpack, install, and the programs of neverwinter.nim | The whole module -->
# nasher projects
For teams that use [nasher](https://github.com/squattingmonk/nasher), and for whoever wants one folder that gives several files: a module, a hak, an .erf. `use_nasher` calls nasher itself, as it lies in `submodules/nasher`.
Is it only about git, or about bringing the work of two people together? Then `share_work("save as a folder for git")` is enough and needs no nasher: guide('sharing').

**A project:** `use_nasher("make a project of my module")` writes `workspace/git/NAME` with a text file for each area, person, talk and script, and a `nasher.cfg` with one target. It is the same folder that `share_work` writes and reads, with the text written as nasher writes it: so git shows only what somebody has changed, whichever of the two wrote last. Neither the user's name nor their address goes into it.
With `folder="D:\\repo"` it is that folder, and so is a project that somebody else made.

| what | What happens |
|---|---|
| "targets" | Lists what the project can build, and from which files |
| "add a target rules: rules.hak from src/rules" | One more target at the end of nasher.cfg. All else in it stays. The module takes all of src, so the answer names two lines that keep these files out of it: ask the user whether they want that |
| "compile" | Compiles the scripts that are new or changed, with the compiler of neverwinter.nim. Faults come with file and line |
| "pack", "pack rules", "pack all targets" | Builds the file into the project's folder. If a script has a fault, nothing is packed, and the old file stays |
| "install" | The same, and copies the file to where the game looks for it. One that is there already stays, unless what says "over it": ask the user first, for it may be their own module |
| "unpack D:\\their.mod" | Takes a file apart into the folder, each part to where it belongs. What somebody changed in the folder since the last pack or unpack stays. What was changed before that is written over, if the file brings another one: how it was lies in `.nasher/replaced`, and the answer says so. Tell the user |
| "help pack" | nasher's own help. `look_up("nasher: rules in its config", where="projects")` searches its manual |
| "nwn_gff -i src/areas/inn.are.json -k gff -o inn.are" | One of the programs of neverwinter.nim with its own words. `use_nasher("nwn_gff --help")` names them |

**The first time** nasher has to be built: the user is asked, 108 MB are fetched, and it takes some minutes. Meanwhile go on with something else. After an update of nasher it is built anew by itself.

**It never** starts the game or a server, commits, or changes the branch, also when nasher.cfg names one. Which programs run is said with each call, whatever `.nasher/user.cfg` in the folder says: a folder may come from anybody.

What often goes wrong:
- *"leads to places outside of the project":* nasher.cfg takes files from another folder, or writes there. Show the user the lines. They can allow that folder.
- *"These are in unknown/":* no rule in nasher.cfg says where such files belong. Add a rule below `[package.rules]`, or move them, and unpack again.
- *A change in the module isn't in the packed file:* the project is a copy. First `use_nasher("make a project of my module")` once more, which writes only what is new, then pack.
