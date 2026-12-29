<!-- study: system | 🎫 | The line for heavy work | One line for everything that needs the computer, however many agents there are, and what gives way to a game | none | flow_turn.svg -->
# The line for heavy work

Blender, a texture upscaler and all the tests at once would bring a computer to its knees. So heavy work stands in one line, takes a place when one is free, and may use only its share.

<picture>
  <source media="(max-width: 600px)" srcset="../../docs/images/flow_turn_tall.svg">
  <img src="../../docs/images/flow_turn.svg" alt="Heavy work takes a ticket, waits for a free place of its kind, runs within its share of the processor and gives the place to the next. Blender and some other work say no while a game runs" width="100%">
</picture>

## Why it is like that

Several talks and agents may work in this project on one computer, and none of them knows the others. A line in the file system needs no program that has to run: a **ticket** is a file that its owner keeps locked. A program that crashed or was closed no longer holds its lock, so its ticket is thrown away and nobody waits for it.

## How it works

The numbers stand in `limits.ini`. Each kind has its own line:

| Kind | At once | Share of the processor, each |
|---|:---:|:---:|
| Big tasks: the upscaler, the tile maker, Blender, all tests | 2 | 25 % |
| The check before a push | 1 | 50 %, and 10 % as soon as a game runs |
| Small tasks | 3 | 5 % |
| The graphics card | 1 | 25 % |
| The local model | 1 | 50 % |

These are the numbers as the project comes. Put your own into `limits.local.ini` beside it: they win, and no update touches them.

- **First come, first served.** Who waits is told who is in front.
- **All worktrees of the project share one line,** so two copies of the code don't run over each other.
- **The share is real:** Windows holds the program and all that it starts to it. Through Wine it can't.

**A game goes first, where the work knows to ask.** A game is Neverwinter Nights, a program from a folder where Steam, Epic, GOG or Xbox put games, one that fills a whole screen, or one that you name under `[games]`. A browser with a film is no game. Then:

- Blender does not start, so sculpting waits.
- The local model that is lent to Claude is refused, and unloaded if it is there.
- The tests that need the game's files are put off and made up later.
- The preview page makes no small pictures. On Windows a game that fills the screen also keeps it from opening a window.

The line itself does not look for a game. Only the check before a push does, all the time, and slows down for it. A kind of work that is not in this list starts beside one, within its share.

## Add to it

```
turns.run(command, "my tool")                 in its turn, within its limit
with turns.turn(turns.BIG, "my tool"): ...    for work within this program
if turns.game(): ...                          say no, and say why
```

A library that starts a heavy program uses `turns.run` and nothing else, and asks `turns.game()` first if a player would feel it.

## When it goes wrong

| What you see | Why | What helps |
|---|---|---|
| "Waiting for a place. In front: ..." | All places of this kind are taken | Wait, or raise "at once" in `limits.local.ini` |
| "This computer is busy with other ..." | It waited as long as it may. Nothing was started | Try again in a few minutes |
| "A game runs (...), and nothing heavy works beside it" | A game is open, also in a window | Close it, then ask again |
| Something counts as a game that is none | It lies in a folder of a game shop | Report it, with its folder's name |

## For agents

- Don't start a heavy program beside the line, and don't end another one's.
- "Nothing was started" means just that. Say it to the user, don't try in a loop.
- A run of all tests takes a turn of its own, as a big task.
