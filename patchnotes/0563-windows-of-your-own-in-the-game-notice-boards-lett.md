# Update 563: Windows of your own in the game: notice boards, letters, questions

2026-12-28 · follows [update 562](0562-models-made-ready-for-the-game.md)

## What changed

- **Make a window that your players see in the game:** a notice board with buttons, a letter, a question, a field for a password. It has the game's own frame and letters.
- **Draw it with the mouse.** Under *Windows in the game* you click a part, change its words, and put in texts, pictures, buttons, fields and choices.
- **Try it at once.** *Try it* lets you type and press as a player does, and a line says what each button would do.
- **Anything can open it:** a sign that somebody clicks, a trigger that somebody steps on, a line of a conversation, or a button of another window.

## What it does for you

The Aurora toolset has nothing for this, and by script it is a long list of functions before the first button stands.

## Good to know

- No script is needed. A button closes the window, opens another one, or runs a script of yours, which finds what the player has filled in.
- The preview page shows these windows too, on the PC and on the phone, before anything is made.
- They come along everywhere: in the search of the whole module, when you copy a part into another module, and when two builders put their work together.
- Your players need no hak for it.
- **Local agents** read `guide("own_windows")`. Two calls are enough: `set_properties("window > board", {"New": "notice"})` and `set_properties("Village > SIGN", {"Opens A Window": "board"})`.
- **Pitfalls** six new ones, among them on a list of functions that holds a name twice, on addresses in style sheets, and on a new kind of file that all who follow names have to know.
- **Wiki** feature: [A toolset of our own](../aurora_mcp/study/toolset.md), under "A window of your own in the game"

## Commits in it

- Windows of one's own in the game: drawn, tried, and opened by a sign, a trigger or a line
