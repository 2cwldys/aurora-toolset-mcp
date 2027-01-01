<!-- study: feature | 👑 | A module as a nasher project | One folder of text files that builds a module, a hak or both, with nasher and the programs of neverwinter.nim | nasher, use_nasher | flow_nasher.svg -->
# A module as a nasher project

[nasher](https://github.com/squattingmonk/nasher) by Michael A. Sinclair is what many teams build their modules with. The module is a folder with a text file for each area, person, talk and script, and nasher makes the real file out of it. Your agent works with such a folder in plain words. nasher itself does the work, as its makers wrote it.

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_nasher_tall.svg">
  <img src="../../../../docs/images/flow_nasher.svg" alt="Your module becomes a folder of text files, git keeps who changed what in it, nasher packs it, and the result is a module or a hak" width="100%">
</picture>

**Do you need it?** To share a module through git, no: *"save it as a folder for git"* does that alone, see [Working together](../../sharing/study/together.md#with-git-if-you-know-it). It is for you if your team uses nasher already, or if one folder shall give several files.

## Say it like this

| You say | What happens |
|---|---|
| *"Make a nasher project of my module"* | A folder with all of it, and a `nasher.cfg` that says what is built |
| *"Which targets does it have?"* | A list of what the project can build |
| *"Add a target rules: rules.hak from src/rules"* | The same folder now also gives a hak |
| *"Pack it with nasher"* | The scripts are compiled, and the module is built into the folder |
| *"Install it"* | It also goes to where the game looks for modules |
| *"Unpack D:\their.mod into the project"* | What a friend sent you comes into the folder, file by file |

## Step by step

**1. Get nasher, once.** Your agent asks when it is needed the first time. Or double-click `install_nim.cmd` in the folder `tools`: it gets the language Nim, in which nasher is written, and builds nasher and the programs that it calls. That is 108 MB and some minutes. All of it stays in `tools\nim`: nothing goes into Windows, and `install_nim.cmd --remove` deletes it.

A virus scanner may look at each new program when it starts for the first time, and show a window meanwhile. These programs were built on your computer a moment ago, so no scanner has seen them before.

**2. Make the project.** Open your module and say *"make a nasher project of my module"*. It lies in `workspace\git\NAME`. Your name and your address are not written into it. The files look exactly as nasher itself writes them. So git shows your one new word as one line, and not the whole file.

**3. Say what it shall build.** At first there is one target, the module. Each more is one sentence:

<picture>
  <source media="(max-width: 600px)" srcset="../../../../docs/images/flow_nasher_targets_tall.svg">
  <img src="../../../../docs/images/flow_nasher_targets.svg" alt="One folder of files gives two results: the target default builds the module, and the target rules builds a hak out of the files in src/rules" width="100%">
</picture>

The module takes everything in `src`, so what you put there for a hak would be in both. Your agent then shows you two lines for `nasher.cfg` that keep it out of the module.

**4. Pack it.** nasher compiles only the scripts that have changed. If one has a fault, you hear the file and the line, nothing is packed, and the module from before stays.

**5. Put it into the game.** *"Install it"* copies the file to where the game looks. Is there one with that name, it stays, and your agent asks you first.

**6. Take in what a friend sent you.** *"Unpack D:\their.mod into the project."* Where only your friend has changed something, theirs comes in. Where you have changed something since you packed the last time, yours stays. What you had changed and packed before that is replaced by theirs, for nasher takes it as handed on. Nothing is lost: each file that was written over lies in `.nasher\replaced` in the project, with the day and the hour. To bring both changes of one file together, use *"take in the folder"*, see [Working together](../../sharing/study/together.md#with-git-if-you-know-it).

## What it leaves to you

- **It never starts the game or a server,** though nasher could.
- **It never commits and never changes the branch.** That is yours, such as in GitHub Desktop.
- **A folder from somebody else gets no say in what runs.** It could name a program of its own as the compiler. Your agent names the programs itself with each call, and stops if the project leads to places outside of its folder.

## The programs of neverwinter.nim

[neverwinter.nim](https://github.com/niv/neverwinter.nim) by niv has small programs for all files of the game. nasher uses four of them, and you can use any: *"run nwn_gff --help"*. One that isn't built yet is built then.

## New versions

nasher and neverwinter.nim lie in [submodules](../../../../submodules) as their makers publish them, and nothing in them is changed. Each day a small helper on GitHub looks for something newer. When you have the update, the programs are built anew the next time somebody needs them. More: [Projects of others, used as they are](../../../study/projects.md).

## When it goes wrong

| It happens | Why, and what to do |
|---|---|
| *"There is no nasher.cfg"* | The folder is no nasher project yet. Say *"make a nasher project of my module"* |
| *"leads to places outside of the project"* | Its `nasher.cfg` takes files from another folder. If that is right, allow the folder: the answer says where |
| Your own change is gone after an unpack | You had packed since, and your friend's file brought another one. Yours lies in `.nasher\replaced` in the project. Ask your agent to bring it back |
| *"One with that name is in the game's folder already"* | Nothing was replaced. Say *"install it over the old one"* if it may go |
| *"These are in unknown/"* | No rule in `nasher.cfg` says where such files belong. Ask your agent for one |
| Your change isn't in the packed module | The project is a copy. Say *"make a nasher project of my module"* once more, then *"pack it"* |
| *"The list of Nim's packages can't be read"* | No internet just then. Start `install_nim.cmd` again: what is there already isn't fetched twice |
| On Linux: *"Nim comes from your package manager"* | The script is for Windows. There take [choosenim](https://github.com/nim-lang/choosenim), or a finished nasher from [its releases](https://github.com/squattingmonk/nasher/releases) |

## For agents

- `use_nasher("make a project of my module")`, `use_nasher("targets")`, `use_nasher("add a target rules: rules.hak from src/rules")`, `use_nasher("pack rules")`
- `use_nasher("unpack D:\\their.mod", folder="D:\\repo")`. The answer names what is new and what has changed in the folder: tell the user that, not only that it is done.
- `use_nasher("install over it")` only after the user said that the old file may go.
- `use_nasher("nwn_erf --help")` runs a program of neverwinter.nim with its own words.
- `look_up("nasher: rules in its config", where="projects")` for what its manual says.
