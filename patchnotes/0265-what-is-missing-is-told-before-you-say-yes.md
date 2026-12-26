# Update 265: What is missing is told before you say yes

2026-12-25 · follows [update 264](0264-a-tick-for-each-thing-that-you-asked-for.md)

## What changed

- **The end of each preview counts your wish:** how much of it is there, and what is missing, by name.
- **With the call for it:** the first missing thing that a tool can make comes with the call that makes it.
- **It joins the same preview.** Your agent adds it before it asks you for the yes.
- **Nothing is said when all is there.**

## What it does for you

You say yes to a finished scene. The cook doesn't come an hour later.

## Good to know

- **For who builds libraries:** a kept result can say what the user asked for, with `--user`. Then it shows what the preview tells of it. [QUALITY.md](../docs/QUALITY.md) has more.
- **Local agents** read the same line, and it is short enough for a small model.
- **Pitfalls** none: no fault was mended. The call that is named must be one that works, so a thing that nobody has a call for is passed over.

## Commits in it

- The end of a preview says how much of what was asked for is there, and what is missing before the yes
- A kept result can say what the user asked for, and then shows what the preview tells of it
- A preview names the call for the first missing thing that has one
- The kept result about a wish has the red metal and the feats of updates 242 and 261
