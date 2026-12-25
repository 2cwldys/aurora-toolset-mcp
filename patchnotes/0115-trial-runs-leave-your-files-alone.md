# Update 115: Trial runs leave your files alone

2026-12-25 · follows [update 114](0114-people-are-a-library.md)

## What changed

- **A trial run can't touch your files any more.** While something is being tested, the program can only write, rename or remove what is named as a trial in the folders of the game.
- It holds for every tool and every library, and for whatever a small model comes up with.
- The trials of the local agent switch it on by themselves, and the modules they make get a trial's name.
- **A trial has a hak and a text file of its own** wherever a tool would take yours, also where nobody can name one.
- **The pictures that a local model saw** of its own scene are kept beside the talk of its trial.

## What it does for you

Your haks, modules and texts stay as they are, even if a test goes wrong.

## Good to know

- Before this, a tool that was given no name for its hak took `my_things.hak`, also during a trial.
- For your own trials: set `AURORA_TRIAL=zz_` and begin the names of your trial modules and haks with `zz_`.
- In everyday use nothing changes: your things go where they always went.
- **Local agents** are held by the same lock, because it sits in the server and not in the model.

## Commits in it

- Engine: a trial run can't change a file of the user, whichever tool or library wants to
- A module that is made in a trial gets a trial's name by itself, also when a small model names it
- A trial run gets a hak of its own wherever a tool would take the user's, also where no hak can be named
- The pictures that the local model saw of its own scene stay beside the talk of a trial
- Engine: the hak of a trial run is named without looking for the game
