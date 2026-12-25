# Update 63: Each thing that is made has its own patch note

2026-12-25 · follows [update 62](0062-every-push-is-checked-by-itself.md)

## What changed

- **Each thing that is made has a patch note of its own,** which names its commits at the end.
- **The notes are held against the history from both sides.** A change that is in no note, or in two, is refused, and so is a note that names something that isn't there.
- **Nothing slips in with a merge any more,** not even work that is older than the newest note.
- **One note tells about one thing.** Two libraries in one note are refused, too.
- `notes.py look` shows which change is in which note, and what is still missing.

## What it does for you

You can trust the list of updates: everything that was changed since update 60 is in it, once.

## Good to know

- For people who change the tool: `notes.py new "Short title" COMMIT ...` starts a note with these commits in it, and `add` puts more into it.
- Something that nobody notices, such as a comment, says so in its commit message: `Patch-Notes: skip the reason`.
- The notes up to 60 were written before this rule and stay as they are.
- **Local agents** are part of it: each note still says how they use what is new.

## Commits in it

- The patch note harness: each commit that changes code stands in exactly one note, also after a merge
