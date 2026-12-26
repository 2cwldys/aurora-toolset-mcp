# Update 309: After a stop nothing is made twice, and the right agent stands still

2026-12-26 · follows [update 308](0308-the-wiki-explains-busy-people-textures-a-story-tha.md)

## What changed

**Ctrl+Alt+End was looked at once more by somebody who wanted to get around it.** [Update 302](0302-when-you-stop-it-it-stays-stopped-until-you-have-s.md) had 19 gaps left. They are closed:

- **Stopped in the middle of a step?** You hear what of it is there: *"Placed: two tables"*, and never "nothing was made". **Go on** places the third, and nothing twice. The same holds for scripts.
- **"Go on, but without the barrels"** is your new wish now, and no plain "go on". "Go on when I say so" waits. So do "pause", "no no no" and "let me look first".
- **"No, keep it! I was wrong"** still counts after you have asked for the last step back.
- **Take the last step back** also works at the second try, when another program held your module's file at the first one.
- **Several agents:** the one that works on the stopped module stands still, also after a new start. The others go on.
- **A new start says nothing in your name.** You type "wait, don't touch anything yet" into the local agent, and it waits.
- **Make it** counts for the picture that you see, and not for the larger one that is still being drawn.
- **A slip in `settings.txt`**, such as `yes: buttons`, counts as the strict choice. Your line stays, and your agent tells you about it. `yes button` without its colon is understood.
- **A power cut while everything was stopped** no longer breaks the tools: it still counts as stopped, and you are asked.
- **Every button of the page is heard**, also after a line that holds only "?".
- **Your list of previews can't get lost any more** when another program holds its file for a moment.

## What it does for you

Press the keys whenever you like, also halfway through something. You always hear truly what is there, nothing doubles, and what you write next is taken as you mean it.

## Good to know

- With `yes: button`, a click for work by hand counts for five minutes at most in Claude's programs, for they don't tell where a wish ends. In the local agent it stays one wish.
- The tone comes at once now, also while the page draws something large.
- **Local agents** ask by themselves how it goes on, also when only the server knew of the stop.
- **Pitfalls** twenty new ones, in "The user's words" and "Shown first, then made".
- **Wiki** feature: [Stay in control](../aurora_mcp/study/control.md)

## Commits in it

- A stop tells what is there of a step that was cut off, makes nothing twice, and stands for the right agent
- Whoever asks for the stop key on the stage gets an answer, and a line of the settings needs no colon
