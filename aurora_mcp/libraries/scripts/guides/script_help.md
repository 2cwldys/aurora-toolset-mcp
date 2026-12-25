<!-- wiki: 🔎 | Script help | Every function and our own notes, without the internet | Stories and scripts -->
# Script help
`search_scripts(text, where="functions")` answers with our own short note that fits (what it does, what goes wrong, an
example that compiles) and with the functions from the nwscript.nss of the user's own game, so exact for their version.
Notes exist for events, conversations, delays, AssignCommand, waypoints, spawning, effects, items, doors, locals and more.
- "NAME more": the whole note.
- A name ("CreateObject"): signature, comment, the constants each parameter takes, related functions.
- Plain words ("make a creature sit", "open a door"), a part of a name, or a family ("VFX_IMP_*"): the best matches.
- A wrong name gives the right ones. compile_script adds the right signature or name to the error.
- The text "html" writes a page with all of them for the user: workspace/nwscript_reference.html. It is never opened by
  itself, and it holds the game makers' texts: for the user only. People can also run `runtime\python.exe aurora_mcp\libraries\scripts\scriptdocs.py`.
- What you checked (it compiled, a fault is understood): save_note("script TOPIC: ..."), no names or texts of the module.
  It stays on this computer and is found from then on, also by the local agent. When the user asks to contribute it,
  search_scripts("contribute TOPIC", where="functions") gives a draft: show all of it, the user sends it.
- After a compile, "Hint, line N: ..." names a mistake that a line you wrote or changed shows for certain. The script is
  saved as it is: change it if the hint is right.
Never write a function or constant from memory when this can be asked.

## More to read (for people; an agent needs the user's yes to go online)
`guide("web")` lists pages about the toolset, tables, tilesets and more, by topic.

- [NWScript, nwn.wiki](https://nwn.wiki/display/NWN1/NWScript): short overview, NWN:EE.
- [NWN Lexicon](https://nwnlexicon.com): every function with notes, faults and examples. It refuses programs: a person opens it.
- [NWScript Basics, Neverwinter Vault](https://neverwintervault.org/article/reference/nwscript-basics-scripting-tutorial): a first
  lesson (2016). [NWN Scripting Guide](https://neverwintervault.org/project/nwn1/other/nwn-scripting-guide): a PDF of collected
  tutorials from 2006, without what Enhanced Edition added.
- [NWNX:EE](https://nwnxee.github.io/unified/): extra functions that exist only on a server that runs NWNX.
- [NWScript on nwn.wiki's NWN2 part](https://nwn.wiki/spaces/NWN2/pages/7962696/NWScript): about Neverwinter Nights 2. The language
  is alike, its functions and constants are not: don't take any from there.

