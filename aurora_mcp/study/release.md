<!-- study: journey | 🎁 | Ready for others | From a finished village to a zip that somebody else can open and play | make_release, module, show_in_game | release_village.webp -->
# Ready for others

You built a village. Somebody else should walk through it. This journey goes from your finished module to a folder and a `.zip` with all they need.

<div align="center">
<img src="../../docs/images/release_village.webp" alt="A village square with a well, a bench, two cottages and an old woman, seen from above" width="90%">
</div>

## Before you begin

- A module that opens and whose areas you have walked through, ideally in the game.
- A minute for Build > Build Module in the toolset: it compiles all scripts and reports what is missing.

## 1. Play it

Ask somebody to walk through the village and talk to Mother Ansa. Only the game shows whether doors open and people answer. A rule or a script that compiles has not been tried.

<div align="center">
<img src="../../docs/images/release_ansa.webp" alt="Mother Ansa, an old woman with gray hair in a brown dress, standing on the grass" width="60%">
</div>

To see changes of your haks while your game runs, `show_in_game("now")` puts them into the game's `development` folder. **Turn it off when you are done**, with `show_in_game("off")`: what lies there wins over every module and server.

## 2. Check it

`review_area` for the areas, `check_haks()` for the files. The latter also says what the module itself points to and is missing.

## 3. Pack it

<div align="center">
<picture>
<source media="(max-width: 600px)" srcset="../../docs/images/flow_release_tall.svg">
<img src="../../docs/images/flow_release.svg" alt="Save, check the haks, make the release, and let somebody try it" width="100%">
</picture>
</div>

```python
save_module()
make_release(about="A village with a herbalist and two new lamps.")
```

You get a folder and a `.zip` called after the module and a version, `1.0` first, then `1.1`. Inside are the module, its haks where players put them, and a `READ ME.txt`:

> 1. Close the game.
> 2. Open your folder "Neverwinter Nights".
> 3. Copy these folders into it: modules, hak.
> 4. Start the game: New Game, Other Modules.

## 4. Read the answer

- **MISSING OR BROKEN.** Repair it, save, and pack again with the same `version`.
- **Haks somebody else made.** Ask whether they may be passed on. Large packs such as CEP: `leave_out=["cep3_core"]`, players get them from their makers.
- **A note about tables.** It appears when two haks have the same table, and the upper one lacks rows of the lower one. Join them with `merge_2da` and put the new hak on top: then nothing is lost, and the note is gone.
- **Private words.** Names of folders or mail addresses in scripts and texts are read by everybody.

## 5. Hand it over

Say where the `.zip` is, and that one person tries it in a clean game before many do.

## Where to go from here

[Haks, your own and others'](haks.md) explains the files that travel with the module. `guide('module')` also covers the start of the game, factions, the journal and variables.

## For agents

- `guide('module')` holds the list of checks before a release.
- Report only what `make_release` says. Don't say that the module works until somebody has played it.
- Never write into the user's `development` folder without turning it off again.
