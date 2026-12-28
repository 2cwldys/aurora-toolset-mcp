# Windows of the module's own in the game
A notice board with buttons, a letter, a question, a field for a password: a window that a sign, a step or a line of a talk opens. **Only a text that shall appear?** That is `screen_text`, see guide('messages').

## One call makes it
```
set_properties("window > board", {"New": "notice", "Title": "Notice board"})
set_properties("Village > SIGN", {"Opens A Window": "board"})
```
It begins as `notice`, `question`, `letter`, `password`, `choice`, `picture` or `empty`. The user sees it on the preview page as the game draws it, and presses its buttons there. In our own toolset it is under *Windows in the game*.

## All of it as lines
`"Content"` says the whole window. What stands farther in lies in the row, column or frame above it, and settings follow behind `|`:
```
set_properties("window > hunt", {"New": "empty", "Title": "The hunt", "Width": 460, "Content": """long text: Wolves at the mill! 100 gold for whoever drives them away. | height 80
options: A blade, A bow, A spell | name weapon | across
input: Sign with your name | name who | most 20
row
  space
  button: I will go | runs hunt_begins | closes
  button: Who else signed? | opens names
  space"""})
```
- **Parts:** text (one line), long text, button, picture button, picture, input, tick, choice, options, tabs, switch (a button that stays down), slider, bar, color, space, row, column, frame.
- **Settings:** name, width, height, color, tip (when the mouse is over it), side (left, middle, right), start (what stands in it at first), most (letters), lines (several), across, from, to, step, border. `\n` begins a new line in a long text.
- **What a button does:** `runs SCRIPT`, `opens WINDOW`, `closes`. All three can stand together. Without any nothing happens, and the answer says so.
- **Pictures** are those of the game, a hak or the module: `picture: ls_altar_01 | height 200`. Icons of items (`iit_book_001`) fit beside a text.
- **Height:** it fits by itself as long as nobody sets another one. `{"Height": "auto"}` makes it fit again.

## Change it
`read_fields("window > hunt")` gives the lines and who opens it. One part by its way from the top or by its name:
```
set_properties("window > hunt > 4.2", {"Words": "I'll do it", "Closes": true})
set_properties("window > hunt > who", {"Add": "text: It costs nothing."})
set_properties("window > hunt > who", {"Move": "up"})
set_properties("window > hunt", {"Copy To": "hunt_2"})
```
- `Add` puts it behind that part. There are also `Add Before`, and `Add Into` for a row. `Move` knows up and down, and `{"Remove": true}` takes a part or a window away.
- Of the whole window: `Name`, `Place` (middle, mouse or `40, 60`), `Has A Cross`, `Can Be Made Larger`, `Border`, `See Through`.

## Who opens it
- **A thing** when a player uses it, **a trigger** when a player steps in: the setting `Opens A Window`. The script that stood there before runs first. `""` takes it off.
- **A line of a talk:** `"do": "au_window", "do_values": {"AU_WINDOW": "board"}` in `write_conversation`, once the module has the window.
- **Another window:** `opens` of a button.
- **A script of your own:** `SetScriptParam("AU_WINDOW", "board"); ExecuteScript("au_window", oPC);`

## What a script knows of it
The script of a button runs with the player as OBJECT_SELF. What they filled in is kept on them under the name of the part: `GetLocalString(OBJECT_SELF, "who")` for an input, `GetLocalInt(OBJECT_SELF, "weapon")` for a tick (0, 1), the place in a choice or in options (from 0) or a slider, `GetLocalJson` for a color. `GetLocalObject(OBJECT_SELF, "AU_WINDOW_OF")` is the sign, `GetScriptParam("AU_PART")` the button. Never believe what a player typed: compare it, and bind it in SQL.
A password: `make_script("say_word", ...)` with `if (GetStringLowerCase(GetLocalString(OBJECT_SELF, "word")) == "mellon")`, and the door by its tag.

**Words that change:** `text: {gold} | start 0 gold` alone in its part. A script sets it with `NuiSetBind(oPC, nWindow, "gold", JsonString("12 gold"))`, and `NuiFindWindow(oPC, "board")` gives the number.

## Good to know
- The file is `board.jui`, which is JSON. Our two small scripts `au_window` and `au_windowdo` open it and hear its buttons; what a button does stands in it under `au`. The server reads it, so players need no hak for it.
- A window that somebody else made stays whole: parts that lines can't say, such as a chart, are left as they are, and the others are changed one by one.
- It stays open until a button or its cross closes it, also when the player walks on. Give each window one of the two.
