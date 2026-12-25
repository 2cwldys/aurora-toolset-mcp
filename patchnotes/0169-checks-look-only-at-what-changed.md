# Update 169: Checks look only at what changed

2026-12-25 · follows [update 168](0168-trials-and-checks-count-to-their-end.md)

## What changed

- **A changed sentence in the docs no longer has Windows and Linux test the whole tool.** A small first job looks which files are others now, and only what looks at those files runs. The rest is skipped, and says so.
- **The same commit isn't tested twice.** What was green as a trial isn't tested once more when it becomes the new version.
- **A skipped check always stands for one that ran.** What was red or was stopped halfway counts for nothing: whatever it looked at is looked at again.
- **When in doubt, everything runs:** after a change of the checks themselves, for a file that no check names, and if there is nothing to compare with. The search for secrets and the look at the patch notes always run.
- **No check falls out by mistake.** Each one says which folders it looks at, and a test compares that with every file that its tests really open. That found two at once.

## What it does for you

Whoever sends a change hears sooner whether it is fine. For a changed page the two long checks, Windows and Linux with 17 minutes together, don't even start. On your own computer the harness is done with it in half a minute instead of seven.

## Good to know

- The workflow harness skips the same on your own computer, by the same list. `harness.py check --all` looks at everything.
- `runtime\python.exe workflow_harness\what_changed.py look` tells which checks your changes take, and why.
- Do you want to see all checks of a commit on GitHub once more? Start its run again there: then nothing is skipped.
- **Local agents** notice nothing of it.

## Commits in it

- GitHub checks only what a change touches, and no commit twice
- The harness skips the same checks as GitHub, and is red if a test opens a file that its job doesn't name
- A check that is skipped always stands for one that ran: what was red or was stopped counts for nothing
