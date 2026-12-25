# Update 216: Does everything old still come out as it did? A pull request gets the answer in words

2026-12-25 · follows [update 215](0215-a-knight-with-a-sword-of-his-own-is-tried-with-eac.md)

## What changed

- **"Nothing old breaks" is a check of its own on GitHub.** It makes each wish anew whose result is kept, and looks whether every test is still there.
- **The page of a run answers a third question:** does everything old still come out as it did? If not, it names the old wish and what is different now, there and at the file: *"Two traps on the ground and one on a chest"
  turns out differently now: TrapDetectDC 13, was 10*. Below it stand the two lines that show both side by side, and that keep the new one if it is wanted.
- **What somebody wanted to be different stands there, too, with the reason.** Whoever looks at a pull request sees at once which old wishes are other ones now, and why.
- **Mended:** the old wishes of the helper came out differently for as long as somebody played a game on the same computer.

## What it does for you

An update brings you something new, and doesn't quietly take away what you liked before. And if you send something of your own, you know after some minutes whether anything of the others still works as it did.

## Good to know

- Wishes that need the installed game are made before each push, on a computer that has it. The page says how many those are.
- On your own computer: `runtime\python.exe workflow_harness\old_stays.py check`.
- **Local agents** notice nothing of it.
- **Pitfalls** none that is new: results that depend on what runs on the computer stand in the list already.

## Commits in it

- Does everything old still come out as it did? One check answers that for a pull request
- A game that runs on your computer no longer changes how a kept wish turns out
