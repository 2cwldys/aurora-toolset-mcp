# Update 44: Ready for others, and changes in the running game

2026-12-24 · follows [update 43](0043-sounds-you-choose-by-listening.md)

## What changed

- **"Pack it for my players."** You get a folder and a .zip with your module, its haks, texts, music, movies and portraits, each where the game looks for it.

  ```text
  Millbrook 1.0
  ├── READ ME.txt    how to install it, what is in it, who made what
  ├── modules        your module
  ├── hak            its haks
  └── music ...      only what it needs
  ```

- **It looks for everything the module points to,** also inside scripts, and names what is missing, broken or private. `check_haks` does this for the open module at any time.
- **"Show it in my game."** The files of your haks go into the game's folder `development`. A game that is running takes them at once. "Take it away again" removes these files, and only these.
- **"I want this in every module."** Puts a hak with looks or sounds into `userpatch.ini`.
- **A warning when an old file hides a new one:** if something in `development` differs from the haks of your module, you hear it when the module opens.
- **The game is found in more places:** from Steam, GOG and Beamdog on any drive. If that doesn't help, `setup.cmd` asks you, and remembers it in `settings.txt`.
- **Two new tools:** `make_release` and `show_in_game`. The local agent has them, too, and asks you before it touches your game.

## What it does for you

Nobody writes to you that the music is missing or the trees are white. And while you work on a sword or a monster, you see each change in the game without closing it.

## Good to know

- Haks of others, such as the CEP, can be left out. The text then tells players where they get them.
- What lies in `development` counts in every module and on every server. Say when you are done.
- The Windows registry is only read, and no disk is searched.
- Let somebody try the .zip who has none of your files.
- Start a new Claude session to get the new tools.
